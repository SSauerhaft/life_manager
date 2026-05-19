import sqlite3
from datetime import datetime, timedelta
from dateutil.relativedelta import relativedelta
from typing import List, Optional, Dict, Any

class LifeManager:
    def __init__(self, db_path: str = "life_manager.db"):
        self.db_path = db_path
        self.init_database()
    
    def init_database(self):
        """Initialize database with schema if it doesn't exist."""
        conn = sqlite3.connect(self.db_path)
        with open('schema.sql', 'r') as f:
            conn.executescript(f.read())
        conn.commit()
        conn.close()
    
    # ===== CATEGORY MANAGEMENT =====
    
    def add_category(self, name: str, type: str = 'both', parent_id: Optional[int] = None) -> int:
        """Add a new category."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO categories (name, type, parent_id) VALUES (?, ?, ?)",
            (name, type, parent_id)
        )
        category_id = cursor.lastrowid
        conn.commit()
        conn.close()
        return category_id

    def update_category(self, category_id: int, name: str, type: str) -> bool:
        """
        Update a category's name and type.
        Returns True if updated, False if not found.
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute(
            "UPDATE categories SET name = ?, type = ? WHERE id = ?",
            (name, type, category_id)
        )
        updated = cursor.rowcount > 0
        conn.commit()
        conn.close()
        return updated

    def delete_category(self, category_id: int) -> bool:
        """
        Delete a category.
        Returns True if deleted, False if not found.
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute("DELETE FROM categories WHERE id = ?", (category_id,))
        deleted = cursor.rowcount > 0
        conn.commit()
        conn.close()
        return deleted

    def get_category_by_id(self, category_id: int) -> Optional[Dict[str, Any]]:
        """Get a specific category by ID."""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM categories WHERE id = ?", (category_id,))
        category = cursor.fetchone()
        conn.close()
        return dict(category) if category else None

    # ===== TASK MANAGEMENT =====
    
    def add_task(
        self,
        title: str,
        description: str = "",
        category_id: Optional[int] = None,
        unit_id: Optional[int] = None,
        family_member_id: Optional[int] = None,
        recurrence: str = "one-time",
        lead_time_days: int = 7,
        next_due_date: Optional[datetime] = None,
        priority: str = "medium",
        is_weather_triggered: bool = False,
        weather_condition: Optional[str] = None
    ) -> int:
        """Add a new task with optional unit and family member assignment."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        due_date_str = next_due_date.strftime('%Y-%m-%d') if next_due_date else None

        cursor.execute("""
            INSERT INTO tasks
            (title, description, category_id, unit_id, family_member_id,
             recurrence_rule, lead_time_days, next_due_date, priority,
             is_weather_triggered, weather_condition)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (title, description, category_id, unit_id, family_member_id,
              recurrence, lead_time_days, due_date_str, priority,
              is_weather_triggered, weather_condition))

        task_id = cursor.lastrowid
        conn.commit()
        conn.close()
        return task_id
    
    def complete_task(self, task_id: int, notes: str = "") -> None:
        """Mark a task as complete and calculate next due date."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Get task details
        cursor.execute("SELECT recurrence_rule, next_due_date FROM tasks WHERE id = ?", (task_id,))
        task = cursor.fetchone()
        
        if not task:
            conn.close()
            raise ValueError(f"Task {task_id} not found")
        
        recurrence, current_due = task
        completed_date = datetime.now().strftime('%Y-%m-%d')
        
        # Log completion
        cursor.execute(
            "INSERT INTO task_completions (task_id, completed_date, notes) VALUES (?, ?, ?)",
            (task_id, completed_date, notes)
        )

        # Calculate next due date from ACTUAL completion date (not original due date)
        # This ensures recurring tasks are based on when you actually did them
        # Example: Complete "Change filter" on March 15 → next due is June 15 (not June 1)
        next_due = self._calculate_next_due_date(recurrence, datetime.now())
        next_due_str = next_due.strftime('%Y-%m-%d') if next_due else None
        
        # Update task
        cursor.execute("""
            UPDATE tasks 
            SET last_completed_date = ?, next_due_date = ?
            WHERE id = ?
        """, (completed_date, next_due_str, task_id))
        
        conn.commit()
        conn.close()
    
    def _calculate_next_due_date(self, recurrence: str, from_date: datetime) -> Optional[datetime]:
        """Calculate next due date based on recurrence rule."""
        if recurrence == "one-time":
            return None
        elif recurrence == "yearly":
            return from_date + relativedelta(years=1)
        elif recurrence == "monthly":
            return from_date + relativedelta(months=1)
        elif recurrence == "quarterly":
            return from_date + relativedelta(months=3)
        elif recurrence == "weekly":
            return from_date + timedelta(weeks=1)
        elif recurrence.startswith("every_"):
            # e.g., "every_6_months"
            parts = recurrence.split("_")
            if len(parts) == 3 and parts[2] == "months":
                months = int(parts[1])
                return from_date + relativedelta(months=months)
        return None

    def update_task(
        self,
        task_id: int,
        title: str,
        description: str = "",
        category_id: Optional[int] = None,
        unit_id: Optional[int] = None,
        family_member_id: Optional[int] = None,
        recurrence: str = "one-time",
        lead_time_days: int = 7,
        next_due_date: Optional[datetime] = None,
        priority: str = "medium",
        is_weather_triggered: bool = False,
        weather_condition: Optional[str] = None
    ) -> bool:
        """
        Update an existing task's details.
        Returns True if updated, False if task not found.
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        due_date_str = next_due_date.strftime('%Y-%m-%d') if next_due_date else None

        cursor.execute("""
            UPDATE tasks
            SET title = ?, description = ?, category_id = ?, unit_id = ?, family_member_id = ?,
                recurrence_rule = ?, lead_time_days = ?, next_due_date = ?, priority = ?,
                is_weather_triggered = ?, weather_condition = ?
            WHERE id = ?
        """, (title, description, category_id, unit_id, family_member_id,
              recurrence, lead_time_days, due_date_str, priority,
              is_weather_triggered, weather_condition, task_id))

        updated = cursor.rowcount > 0
        conn.commit()
        conn.close()
        return updated

    def get_completed_tasks(self) -> List[Dict[str, Any]]:
        """
        Get all completed one-time tasks.
        These are tasks with recurrence_rule='one-time', next_due_date IS NULL,
        and last_completed_date IS NOT NULL.
        Returns list of completed tasks with enriched metadata.
        """
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()

        cursor.execute("""
            SELECT t.*, c.name as category_name,
                   u.name as unit_name,
                   fm.name as family_member_name
            FROM tasks t
            LEFT JOIN categories c ON t.category_id = c.id
            LEFT JOIN units u ON t.unit_id = u.id
            LEFT JOIN family_members fm ON t.family_member_id = fm.id
            WHERE t.recurrence_rule = 'one-time'
            AND t.next_due_date IS NULL
            AND t.last_completed_date IS NOT NULL
            ORDER BY t.last_completed_date DESC
        """)

        tasks = [dict(row) for row in cursor.fetchall()]
        conn.close()
        return tasks

    def get_upcoming_tasks(self, days_ahead: int = 30) -> List[Dict[str, Any]]:
        """Get tasks due within the specified number of days."""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        future_date = (datetime.now() + timedelta(days=days_ahead)).strftime('%Y-%m-%d')
        today = datetime.now().strftime('%Y-%m-%d')
        
        cursor.execute("""
            SELECT t.*, c.name as category_name,
                   u.name as unit_name,
                   fm.name as family_member_name
            FROM tasks t
            LEFT JOIN categories c ON t.category_id = c.id
            LEFT JOIN units u ON t.unit_id = u.id
            LEFT JOIN family_members fm ON t.family_member_id = fm.id
            WHERE t.next_due_date IS NOT NULL 
            AND t.next_due_date <= ?
            AND t.is_weather_triggered = 0
            ORDER BY t.next_due_date ASC, t.priority DESC
        """, (future_date,))
        
        tasks = [dict(row) for row in cursor.fetchall()]
        conn.close()
        return tasks
    
    def get_overdue_tasks(self) -> List[Dict[str, Any]]:
        """Get tasks that are overdue."""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        today = datetime.now().strftime('%Y-%m-%d')
        
        cursor.execute("""
            SELECT t.*, c.name as category_name,
                   u.name as unit_name,
                   fm.name as family_member_name
            FROM tasks t
            LEFT JOIN categories c ON t.category_id = c.id
            LEFT JOIN units u ON t.unit_id = u.id
            LEFT JOIN family_members fm ON t.family_member_id = fm.id
            WHERE t.next_due_date < ?
            AND t.is_weather_triggered = 0
            ORDER BY t.next_due_date ASC, t.priority DESC
        """, (today,))
        
        tasks = [dict(row) for row in cursor.fetchall()]
        conn.close()
        return tasks
    
    # ===== KNOWLEDGE BASE =====
    
    def add_knowledge(
        self,
        title: str,
        content: str,
        category_id: Optional[int] = None,
        parent_id: Optional[int] = None,
        unit_id: Optional[int] = None,
        family_member_id: Optional[int] = None,
        location: Optional[str] = None,
        tags: Optional[List[str]] = None
    ) -> int:
        """
        Add a knowledge base entry.

        Args:
            title: Title of the knowledge item
            content: Main content/details
            category_id: Optional category for organization
            parent_id: Optional parent knowledge item (e.g., "Refrigerator" -> "Water Filter")
            unit_id: Optional unit assignment (e.g., "Unit 1 Water Filter Type")
            family_member_id: Optional family member (e.g., "John's Allergies")
            location: Physical location reference
            tags: List of tags for searching

        Returns:
            ID of the created knowledge item
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        tags_str = ",".join(tags) if tags else ""

        cursor.execute("""
            INSERT INTO knowledge_items (title, content, category_id, parent_id, unit_id, family_member_id, location, tags)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (title, content, category_id, parent_id, unit_id, family_member_id, location, tags_str))

        knowledge_id = cursor.lastrowid
        conn.commit()
        conn.close()
        return knowledge_id

    def update_knowledge(
        self,
        knowledge_id: int,
        title: str,
        content: str,
        category_id: Optional[int] = None,
        parent_id: Optional[int] = None,
        location: Optional[str] = None,
        tags: Optional[List[str]] = None
    ) -> bool:
        """
        Update a knowledge item's details.
        Returns True if updated, False if not found.
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        tags_str = ",".join(tags) if tags else ""

        cursor.execute("""
            UPDATE knowledge_items
            SET title = ?, content = ?, category_id = ?, parent_id = ?, location = ?, tags = ?
            WHERE id = ?
        """, (title, content, category_id, parent_id, location, tags_str, knowledge_id))

        updated = cursor.rowcount > 0
        conn.commit()
        conn.close()
        return updated

    def search_knowledge(self, query: str) -> List[Dict[str, Any]]:
        """Search knowledge base by title, content, location, or tags."""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()

        search_pattern = f"%{query}%"

        cursor.execute("""
            SELECT
                k.*,
                c.name as category_name,
                u.name as unit_name,
                fm.name as family_member_name
            FROM knowledge_items k
            LEFT JOIN categories c ON k.category_id = c.id
            LEFT JOIN units u ON k.unit_id = u.id
            LEFT JOIN family_members fm ON k.family_member_id = fm.id
            WHERE k.title LIKE ?
            OR k.content LIKE ?
            OR k.location LIKE ?
            OR k.tags LIKE ?
        """, (search_pattern, search_pattern, search_pattern, search_pattern))

        results = [dict(row) for row in cursor.fetchall()]
        conn.close()
        return results
    
    # ===== EXPENSE TRACKING =====
    
    def add_expense(
        self,
        title: str,
        amount: float,
        category: str,
        due_date: Optional[datetime] = None,
        paid_date: Optional[datetime] = None,
        notes: str = ""
    ) -> int:
        """Log an expense/bill."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        due_str = due_date.strftime('%Y-%m-%d') if due_date else None
        paid_str = paid_date.strftime('%Y-%m-%d') if paid_date else None
        
        cursor.execute("""
            INSERT INTO expenses (title, amount, category, due_date, paid_date, notes)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (title, amount, category, due_str, paid_str, notes))
        
        expense_id = cursor.lastrowid
        conn.commit()
        conn.close()
        return expense_id
    
    def get_expenses_by_category(self, category: str, months_back: int = 6) -> List[Dict[str, Any]]:
        """Get expenses for a category over the past N months."""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()

        start_date = (datetime.now() - relativedelta(months=months_back)).strftime('%Y-%m-%d')

        cursor.execute("""
            SELECT * FROM expenses
            WHERE category = ?
            AND due_date >= ?
            ORDER BY due_date DESC
        """, (category, start_date))

        expenses = [dict(row) for row in cursor.fetchall()]
        conn.close()
        return expenses

    # ===== ADDITIONAL RETRIEVAL METHODS FOR WEB UI =====

    def get_all_tasks(self) -> List[Dict[str, Any]]:
        """
        Get all tasks with their category names.
        Returns tasks ordered by next due date (nulls last), then by priority.
        Used by the web UI to display the full task list.
        """
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()

        cursor.execute("""
            SELECT t.*, c.name as category_name,
                   u.name as unit_name,
                   fm.name as family_member_name
            FROM tasks t
            LEFT JOIN categories c ON t.category_id = c.id
            LEFT JOIN units u ON t.unit_id = u.id
            LEFT JOIN family_members fm ON t.family_member_id = fm.id
            ORDER BY
                CASE WHEN t.next_due_date IS NULL THEN 1 ELSE 0 END,
                t.next_due_date ASC,
                CASE t.priority
                    WHEN 'critical' THEN 1
                    WHEN 'high' THEN 2
                    WHEN 'medium' THEN 3
                    WHEN 'low' THEN 4
                END
        """)

        tasks = [dict(row) for row in cursor.fetchall()]
        conn.close()
        return tasks

    def get_task_by_id(self, task_id: int) -> Optional[Dict[str, Any]]:
        """
        Get a specific task by its ID.
        Returns task details including category name, or None if not found.
        """
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()

        cursor.execute("""
            SELECT t.*, c.name as category_name,
                   u.name as unit_name,
                   fm.name as family_member_name
            FROM tasks t
            LEFT JOIN categories c ON t.category_id = c.id
            LEFT JOIN units u ON t.unit_id = u.id
            LEFT JOIN family_members fm ON t.family_member_id = fm.id
            WHERE t.id = ?
        """, (task_id,))

        task = cursor.fetchone()
        conn.close()
        return dict(task) if task else None

    def get_all_categories(self) -> List[Dict[str, Any]]:
        """
        Get all categories.
        Returns list of all categories with their IDs, names, and types.
        Used in dropdown menus for selecting categories.
        """
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()

        cursor.execute("SELECT * FROM categories ORDER BY name ASC")

        categories = [dict(row) for row in cursor.fetchall()]
        conn.close()
        return categories

    def get_all_knowledge(self) -> List[Dict[str, Any]]:
        """
        Get all knowledge items with their category, unit, and family member names.
        Returns knowledge items ordered by title.
        """
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()

        cursor.execute("""
            SELECT
                k.*,
                c.name as category_name,
                u.name as unit_name,
                fm.name as family_member_name
            FROM knowledge_items k
            LEFT JOIN categories c ON k.category_id = c.id
            LEFT JOIN units u ON k.unit_id = u.id
            LEFT JOIN family_members fm ON k.family_member_id = fm.id
            ORDER BY k.title ASC
        """)

        items = [dict(row) for row in cursor.fetchall()]
        conn.close()
        return items

    def get_knowledge_by_id(self, knowledge_id: int) -> Optional[Dict[str, Any]]:
        """
        Get a specific knowledge item by its ID.
        Returns knowledge item details or None if not found.
        """
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()

        cursor.execute("""
            SELECT
                k.*,
                c.name as category_name,
                u.name as unit_name,
                fm.name as family_member_name
            FROM knowledge_items k
            LEFT JOIN categories c ON k.category_id = c.id
            LEFT JOIN units u ON k.unit_id = u.id
            LEFT JOIN family_members fm ON k.family_member_id = fm.id
            WHERE k.id = ?
        """, (knowledge_id,))

        item = cursor.fetchone()
        conn.close()
        return dict(item) if item else None

    def get_child_knowledge_items(self, parent_id: int) -> List[Dict[str, Any]]:
        """
        Get all child knowledge items for a given parent.
        Returns list of child items.
        """
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()

        cursor.execute("""
            SELECT id, title
            FROM knowledge_items
            WHERE parent_id = ?
            ORDER BY title ASC
        """, (parent_id,))

        children = [dict(row) for row in cursor.fetchall()]
        conn.close()
        return children

    def get_all_expenses(self, months_back: int = 6) -> List[Dict[str, Any]]:
        """
        Get all expenses from the past N months.
        Returns expenses ordered by due date (most recent first).
        """
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()

        start_date = (datetime.now() - relativedelta(months=months_back)).strftime('%Y-%m-%d')

        cursor.execute("""
            SELECT * FROM expenses
            WHERE due_date >= ?
            ORDER BY due_date DESC
        """, (start_date,))

        expenses = [dict(row) for row in cursor.fetchall()]
        conn.close()
        return expenses

    def delete_task(self, task_id: int) -> bool:
        """
        Delete a task and its completion history.
        Returns True if task was deleted, False if not found.
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        # First delete completion history
        cursor.execute("DELETE FROM task_completions WHERE task_id = ?", (task_id,))

        # Then delete the task
        cursor.execute("DELETE FROM tasks WHERE id = ?", (task_id,))

        deleted = cursor.rowcount > 0
        conn.commit()
        conn.close()
        return deleted

    def delete_knowledge(self, knowledge_id: int) -> bool:
        """
        Delete a knowledge item.
        Returns True if item was deleted, False if not found.
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute("DELETE FROM knowledge_items WHERE id = ?", (knowledge_id,))

        deleted = cursor.rowcount > 0
        conn.commit()
        conn.close()
        return deleted

    def get_task_history(self, task_id: int) -> List[Dict[str, Any]]:
        """
        Get completion history for a specific task.
        Returns list of completions ordered by date (most recent first).
        """
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()

        cursor.execute("""
            SELECT * FROM task_completions
            WHERE task_id = ?
            ORDER BY completed_date DESC
        """, (task_id,))

        completions = [dict(row) for row in cursor.fetchall()]
        conn.close()
        return completions

    def get_last_completion_notes(self, task_id: int) -> Optional[str]:
        """
        Get notes from the most recent completion of a task.
        Returns the notes string or None if no completions or no notes.
        Useful for showing reminders like "Remember to drain ice before changing filter"
        """
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()

        cursor.execute("""
            SELECT notes, completed_date FROM task_completions
            WHERE task_id = ? AND notes IS NOT NULL AND notes != ''
            ORDER BY completed_date DESC
            LIMIT 1
        """, (task_id,))

        result = cursor.fetchone()
        conn.close()

        if result:
            return f"Last time ({result['completed_date']}): {result['notes']}"
        return None

    def get_eligible_after_date(self, task_id: int, days_required: int = 365) -> Optional[str]:
        """
        Calculate when a task is eligible to be completed again.
        For annual tasks, typically need 365 days from last completion.
        Returns date string (YYYY-MM-DD) or None if never completed.

        Useful for insurance requirements (PCP must be 365+ days apart).
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute("""
            SELECT last_completed_date FROM tasks WHERE id = ?
        """, (task_id,))

        result = cursor.fetchone()
        conn.close()

        if result and result[0]:
            last_date = datetime.strptime(result[0], '%Y-%m-%d')
            eligible_date = last_date + timedelta(days=days_required)
            return eligible_date.strftime('%Y-%m-%d')

        return None

    # ===== ONCE-A-YEAR TASK METHODS =====

    def get_once_a_year_tasks(self) -> Dict[str, List[Dict[str, Any]]]:
        """
        Get all once-a-year tasks categorized by status.
        Returns dict with keys: 'unscheduled', 'scheduled', 'past_due'

        - unscheduled: Haven't been scheduled yet this year
        - scheduled: Have a scheduled date in the future
        - past_due: Scheduled date has passed but not marked complete
        """
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()

        today = datetime.now().strftime('%Y-%m-%d')
        current_year = datetime.now().year

        # Get all once-a-year tasks
        cursor.execute("""
            SELECT t.*, c.name as category_name,
                   u.name as unit_name,
                   fm.name as family_member_name
            FROM tasks t
            LEFT JOIN categories c ON t.category_id = c.id
            LEFT JOIN units u ON t.unit_id = u.id
            LEFT JOIN family_members fm ON t.family_member_id = fm.id
            WHERE t.is_once_a_year = 1
            ORDER BY t.title ASC
        """)

        all_annual_tasks = [dict(row) for row in cursor.fetchall()]
        conn.close()

        # Categorize them
        unscheduled = []
        scheduled = []
        past_due = []

        for task in all_annual_tasks:
            # If completed this year, skip it
            if task['last_completed_year'] == current_year:
                continue

            # If no scheduled date, it's unscheduled
            if not task['scheduled_date']:
                unscheduled.append(task)
            # If scheduled date is in the future, it's scheduled
            elif task['scheduled_date'] > today:
                scheduled.append(task)
            # If scheduled date has passed, it's past due
            else:
                past_due.append(task)

        return {
            'unscheduled': unscheduled,
            'scheduled': scheduled,
            'past_due': past_due
        }

    def schedule_once_a_year_task(
        self,
        task_id: int,
        scheduled_date: datetime,
        scheduled_time: str = ""
    ) -> None:
        """
        Schedule a once-a-year task with a specific date and time.

        Args:
            task_id: ID of the task to schedule
            scheduled_date: Date of the appointment/task
            scheduled_time: Optional time (e.g., "10:30 AM")
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        date_str = scheduled_date.strftime('%Y-%m-%d')

        cursor.execute("""
            UPDATE tasks
            SET scheduled_date = ?, scheduled_time = ?
            WHERE id = ? AND is_once_a_year = 1
        """, (date_str, scheduled_time, task_id))

        conn.commit()
        conn.close()

    def complete_once_a_year_task(self, task_id: int, notes: str = "") -> None:
        """
        Mark a once-a-year task as complete.
        This records the completion and marks it complete for the current year.
        The task will reappear next year as unscheduled.
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        completed_date = datetime.now().strftime('%Y-%m-%d')
        current_year = datetime.now().year

        # Log the completion
        cursor.execute(
            "INSERT INTO task_completions (task_id, completed_date, notes) VALUES (?, ?, ?)",
            (task_id, completed_date, notes)
        )

        # Update the task to mark it complete for this year and clear scheduled date
        cursor.execute("""
            UPDATE tasks
            SET last_completed_date = ?,
                last_completed_year = ?,
                scheduled_date = NULL,
                scheduled_time = NULL
            WHERE id = ? AND is_once_a_year = 1
        """, (completed_date, current_year, task_id))

        conn.commit()
        conn.close()

    def add_once_a_year_task(
        self,
        title: str,
        description: str = "",
        category_id: Optional[int] = None,
        unit_id: Optional[int] = None,
        family_member_id: Optional[int] = None
    ) -> int:
        """
        Add a new once-a-year task (annual reminder).
        These tasks need to be scheduled each year and completed.

        Examples: annual checkups, inspections, form filings
        Can be assigned to a specific unit or family member.
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute("""
            INSERT INTO tasks
            (title, description, category_id, unit_id, family_member_id,
             is_once_a_year, priority)
            VALUES (?, ?, ?, ?, ?, 1, 'medium')
        """, (title, description, category_id, unit_id, family_member_id))

        task_id = cursor.lastrowid
        conn.commit()
        conn.close()
        return task_id

    # ===== UNIT MANAGEMENT (PROPERTY UNITS) =====

    def add_unit(self, name: str, address: str = "", notes: str = "") -> int:
        """
        Add a new property unit.

        Args:
            name: Unit identifier (e.g., "Unit 3A", "Building B")
            address: Optional address
            notes: Optional notes
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute("""
            INSERT INTO units (name, address, notes)
            VALUES (?, ?, ?)
        """, (name, address, notes))

        unit_id = cursor.lastrowid
        conn.commit()
        conn.close()
        return unit_id

    def get_all_units(self) -> List[Dict[str, Any]]:
        """Get all property units."""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()

        cursor.execute("SELECT * FROM units ORDER BY name ASC")

        units = [dict(row) for row in cursor.fetchall()]
        conn.close()
        return units

    def get_unit_by_id(self, unit_id: int) -> Optional[Dict[str, Any]]:
        """Get a specific unit by ID."""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM units WHERE id = ?", (unit_id,))
        unit = cursor.fetchone()
        conn.close()
        return dict(unit) if unit else None

    def update_unit(self, unit_id: int, name: str, address: str = "", notes: str = "") -> bool:
        """
        Update a unit's details.
        Returns True if updated, False if not found.
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute(
            "UPDATE units SET name = ?, address = ?, notes = ? WHERE id = ?",
            (name, address, notes, unit_id)
        )
        updated = cursor.rowcount > 0
        conn.commit()
        conn.close()
        return updated

    def delete_unit(self, unit_id: int) -> bool:
        """
        Delete a unit.
        Returns True if deleted, False if not found.
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute("DELETE FROM units WHERE id = ?", (unit_id,))

        deleted = cursor.rowcount > 0
        conn.commit()
        conn.close()
        return deleted

    # ===== FAMILY MEMBER MANAGEMENT =====

    def add_family_member(
        self,
        name: str,
        relationship: str = "",
        notes: str = ""
    ) -> int:
        """
        Add a new family member.

        Args:
            name: Person's name (e.g., "John", "Sarah", "Rex (Dog)")
            relationship: Relationship (e.g., "Self", "Spouse", "Child", "Pet")
            notes: Optional notes
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute("""
            INSERT INTO family_members (name, relationship, notes)
            VALUES (?, ?, ?)
        """, (name, relationship, notes))

        member_id = cursor.lastrowid
        conn.commit()
        conn.close()
        return member_id

    def get_all_family_members(self) -> List[Dict[str, Any]]:
        """Get all family members."""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()

        cursor.execute("SELECT * FROM family_members ORDER BY name ASC")

        members = [dict(row) for row in cursor.fetchall()]
        conn.close()
        return members

    def get_family_member_by_id(self, member_id: int) -> Optional[Dict[str, Any]]:
        """Get a specific family member by ID."""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM family_members WHERE id = ?", (member_id,))
        member = cursor.fetchone()
        conn.close()
        return dict(member) if member else None

    def update_family_member(self, member_id: int, name: str, relationship: str = "", notes: str = "") -> bool:
        """
        Update a family member's details.
        Returns True if updated, False if not found.
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute(
            "UPDATE family_members SET name = ?, relationship = ?, notes = ? WHERE id = ?",
            (name, relationship, notes, member_id)
        )
        updated = cursor.rowcount > 0
        conn.commit()
        conn.close()
        return updated

    def delete_family_member(self, member_id: int) -> bool:
        """
        Delete a family member.
        Returns True if deleted, False if not found.
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute("DELETE FROM family_members WHERE id = ?", (member_id,))

        deleted = cursor.rowcount > 0
        conn.commit()
        conn.close()
        return deleted

    # ===== TASK-KNOWLEDGE LINKING =====

    def link_knowledge_to_task(
        self,
        task_id: int,
        knowledge_item_id: int,
        notes: str = ""
    ) -> bool:
        """
        Link a knowledge item to a task.

        Args:
            task_id: ID of the task
            knowledge_item_id: ID of the knowledge item to link
            notes: Optional context about why this knowledge is relevant

        Returns:
            True if link created, False if already exists

        Example:
            # Link "Unit 3A Water Filter Specs" knowledge to "Change Water Filter - Unit 3A" task
            manager.link_knowledge_to_task(task_id=5, knowledge_item_id=12)
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        try:
            cursor.execute("""
                INSERT INTO task_knowledge_links (task_id, knowledge_item_id, notes)
                VALUES (?, ?, ?)
            """, (task_id, knowledge_item_id, notes))

            conn.commit()
            conn.close()
            return True
        except sqlite3.IntegrityError:
            # Link already exists (UNIQUE constraint violation)
            conn.close()
            return False

    def unlink_knowledge_from_task(
        self,
        task_id: int,
        knowledge_item_id: int
    ) -> bool:
        """
        Remove a link between a task and a knowledge item.

        Returns:
            True if link removed, False if link didn't exist
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute("""
            DELETE FROM task_knowledge_links
            WHERE task_id = ? AND knowledge_item_id = ?
        """, (task_id, knowledge_item_id))

        deleted = cursor.rowcount > 0
        conn.commit()
        conn.close()
        return deleted

    def unlink_all_units_from_task(self, task_id: int) -> int:
        """
        Remove all unit links from a task.

        Returns:
            Number of links removed
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute("""
            DELETE FROM task_units
            WHERE task_id = ?
        """, (task_id,))

        deleted_count = cursor.rowcount
        conn.commit()
        conn.close()
        return deleted_count

    def unlink_all_family_members_from_task(self, task_id: int) -> int:
        """
        Remove all family member links from a task.

        Returns:
            Number of links removed
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute("""
            DELETE FROM task_family_members
            WHERE task_id = ?
        """, (task_id,))

        deleted_count = cursor.rowcount
        conn.commit()
        conn.close()
        return deleted_count

    def unlink_all_knowledge_from_task(self, task_id: int) -> int:
        """
        Remove all knowledge links from a task.

        Returns:
            Number of links removed
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute("""
            DELETE FROM task_knowledge_links
            WHERE task_id = ?
        """, (task_id,))

        deleted_count = cursor.rowcount
        conn.commit()
        conn.close()
        return deleted_count

    def get_linked_knowledge_for_task(self, task_id: int) -> List[Dict[str, Any]]:
        """
        Get all knowledge items linked to a specific task.

        Args:
            task_id: ID of the task

        Returns:
            List of knowledge items with their link notes

        Example result:
            [
                {
                    'id': 12,
                    'title': 'Unit 3A Water Filter Specs',
                    'content': 'Uses Whirlpool WHR-F123 filter...',
                    'link_notes': 'This unit requires a special filter',
                    'linked_at': '2025-02-09'
                },
                ...
            ]
        """
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()

        cursor.execute("""
            SELECT
                ki.id,
                ki.title,
                ki.content,
                ki.location,
                ki.tags,
                tkl.notes as link_notes,
                tkl.created_at as linked_at
            FROM knowledge_items ki
            INNER JOIN task_knowledge_links tkl ON ki.id = tkl.knowledge_item_id
            WHERE tkl.task_id = ?
            ORDER BY ki.title ASC
        """, (task_id,))

        items = [dict(row) for row in cursor.fetchall()]
        conn.close()
        return items

    def get_tasks_using_knowledge(self, knowledge_item_id: int) -> List[Dict[str, Any]]:
        """
        Get all tasks that reference a specific knowledge item.

        Args:
            knowledge_item_id: ID of the knowledge item

        Returns:
            List of tasks that link to this knowledge item

        Useful for:
            - Seeing which tasks need this information
            - Finding all tasks that might be affected if you update the knowledge
        """
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()

        cursor.execute("""
            SELECT
                t.id,
                t.title,
                t.description,
                t.next_due_date,
                u.name as unit_name,
                fm.name as family_member_name,
                tkl.notes as link_notes,
                tkl.created_at as linked_at
            FROM tasks t
            INNER JOIN task_knowledge_links tkl ON t.id = tkl.task_id
            LEFT JOIN units u ON t.unit_id = u.id
            LEFT JOIN family_members fm ON t.family_member_id = fm.id
            WHERE tkl.knowledge_item_id = ?
            ORDER BY t.title ASC
        """, (knowledge_item_id,))

        tasks = [dict(row) for row in cursor.fetchall()]
        conn.close()
        return tasks

    # ===== TASK-UNIT/FAMILY MEMBER MANY-TO-MANY LINKING =====

    def link_units_to_task(self, task_id: int, unit_ids: List[int]) -> None:
        """
        Link multiple units to a task (replaces any existing links).

        Args:
            task_id: ID of the task
            unit_ids: List of unit IDs to link to this task
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        # Remove existing links
        cursor.execute("DELETE FROM task_unit_links WHERE task_id = ?", (task_id,))

        # Add new links
        for unit_id in unit_ids:
            try:
                cursor.execute("""
                    INSERT INTO task_unit_links (task_id, unit_id)
                    VALUES (?, ?)
                """, (task_id, unit_id))
            except sqlite3.IntegrityError:
                # Link already exists, skip
                pass

        conn.commit()
        conn.close()

    def link_family_members_to_task(self, task_id: int, family_member_ids: List[int]) -> None:
        """
        Link multiple family members to a task (replaces any existing links).

        Args:
            task_id: ID of the task
            family_member_ids: List of family member IDs to link to this task
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        # Remove existing links
        cursor.execute("DELETE FROM task_family_member_links WHERE task_id = ?", (task_id,))

        # Add new links
        for family_member_id in family_member_ids:
            try:
                cursor.execute("""
                    INSERT INTO task_family_member_links (task_id, family_member_id)
                    VALUES (?, ?)
                """, (task_id, family_member_id))
            except sqlite3.IntegrityError:
                # Link already exists, skip
                pass

        conn.commit()
        conn.close()

    def get_units_for_task(self, task_id: int) -> List[Dict[str, Any]]:
        """
        Get all units linked to a specific task.

        Returns:
            List of unit dictionaries with id and name
        """
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()

        cursor.execute("""
            SELECT u.id, u.name
            FROM units u
            INNER JOIN task_unit_links tul ON u.id = tul.unit_id
            WHERE tul.task_id = ?
            ORDER BY u.name ASC
        """, (task_id,))

        units = [dict(row) for row in cursor.fetchall()]
        conn.close()
        return units

    def get_family_members_for_task(self, task_id: int) -> List[Dict[str, Any]]:
        """
        Get all family members linked to a specific task.

        Returns:
            List of family member dictionaries with id and name
        """
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()

        cursor.execute("""
            SELECT fm.id, fm.name
            FROM family_members fm
            INNER JOIN task_family_member_links tfml ON fm.id = tfml.family_member_id
            WHERE tfml.task_id = ?
            ORDER BY fm.name ASC
        """, (task_id,))

        members = [dict(row) for row in cursor.fetchall()]
        conn.close()
        return members

    # ===== KNOWLEDGE-UNIT/FAMILY MEMBER MANY-TO-MANY LINKING =====

    def link_units_to_knowledge(self, knowledge_item_id: int, unit_ids: List[int]) -> None:
        """
        Link multiple units to a knowledge item (replaces any existing links).

        Args:
            knowledge_item_id: ID of the knowledge item
            unit_ids: List of unit IDs to link to this knowledge item
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        # Remove existing links
        cursor.execute("DELETE FROM knowledge_unit_links WHERE knowledge_item_id = ?", (knowledge_item_id,))

        # Add new links
        for unit_id in unit_ids:
            try:
                cursor.execute("""
                    INSERT INTO knowledge_unit_links (knowledge_item_id, unit_id)
                    VALUES (?, ?)
                """, (knowledge_item_id, unit_id))
            except sqlite3.IntegrityError:
                # Link already exists, skip
                pass

        conn.commit()
        conn.close()

    def link_family_members_to_knowledge(self, knowledge_item_id: int, family_member_ids: List[int]) -> None:
        """
        Link multiple family members to a knowledge item (replaces any existing links).

        Args:
            knowledge_item_id: ID of the knowledge item
            family_member_ids: List of family member IDs to link to this knowledge item
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        # Remove existing links
        cursor.execute("DELETE FROM knowledge_family_member_links WHERE knowledge_item_id = ?", (knowledge_item_id,))

        # Add new links
        for family_member_id in family_member_ids:
            try:
                cursor.execute("""
                    INSERT INTO knowledge_family_member_links (knowledge_item_id, family_member_id)
                    VALUES (?, ?)
                """, (knowledge_item_id, family_member_id))
            except sqlite3.IntegrityError:
                # Link already exists, skip
                pass

        conn.commit()
        conn.close()

    def get_units_for_knowledge(self, knowledge_item_id: int) -> List[Dict[str, Any]]:
        """
        Get all units linked to a specific knowledge item.

        Returns:
            List of unit dictionaries with id and name
        """
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()

        cursor.execute("""
            SELECT u.id, u.name
            FROM units u
            INNER JOIN knowledge_unit_links kul ON u.id = kul.unit_id
            WHERE kul.knowledge_item_id = ?
            ORDER BY u.name ASC
        """, (knowledge_item_id,))

        units = [dict(row) for row in cursor.fetchall()]
        conn.close()
        return units

    def get_family_members_for_knowledge(self, knowledge_item_id: int) -> List[Dict[str, Any]]:
        """
        Get all family members linked to a specific knowledge item.

        Returns:
            List of family member dictionaries with id and name
        """
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()

        cursor.execute("""
            SELECT fm.id, fm.name
            FROM family_members fm
            INNER JOIN knowledge_family_member_links kfml ON fm.id = kfml.family_member_id
            WHERE kfml.knowledge_item_id = ?
            ORDER BY fm.name ASC
        """, (knowledge_item_id,))

        members = [dict(row) for row in cursor.fetchall()]
        conn.close()
        return members