"""
Life Manager Web Application

This Flask web application provides a mobile-friendly interface for managing:
- Tasks (recurring and one-time, with priorities and due dates)
- Knowledge base (reference information like lightbulb types, paint colors, etc.)
- Expenses (bills, utilities, and other recurring costs)

The app is designed to be accessed from a phone, with a responsive design
that works well on mobile screens.
"""

from flask import Flask, render_template, request, redirect, url_for, flash, jsonify
from life_manager import LifeManager
from datetime import datetime, timedelta
import os

# Initialize Flask application
app = Flask(__name__)

# Secret key for flash messages (change this to a random string in production)
app.secret_key = os.environ.get('SECRET_KEY', 'dev-secret-key-change-in-production')

# Initialize the LifeManager with the database
manager = LifeManager(db_path="life_manager.db")


# ===== UTILITY FUNCTIONS =====

def parse_date(date_string):
    """
    Parse a date string in YYYY-MM-DD format to a datetime object.
    Returns None if the string is empty or invalid.
    """
    if not date_string:
        return None
    try:
        return datetime.strptime(date_string, '%Y-%m-%d')
    except ValueError:
        return None


# ===== DASHBOARD / HOME =====

@app.route('/')
def index():
    """Redirect to tasks page (main page)."""
    return redirect(url_for('tasks'))


# ===== TASK ROUTES =====

@app.route('/tasks')
def tasks():
    """
    Display all tasks sorted by due date.
    Shows annual tasks, overdue tasks, upcoming tasks (all future, sorted by date), and tasks without due dates.
    """
    # Get once-a-year tasks (annual reminders)
    annual_tasks = manager.get_once_a_year_tasks()

    # Add last completion notes, eligibility info, linked knowledge, units, and family members to each annual task
    for category in ['unscheduled', 'scheduled', 'past_due']:
        for task in annual_tasks[category]:
            task['last_notes'] = manager.get_last_completion_notes(task['id'])
            task['eligible_after'] = manager.get_eligible_after_date(task['id'])
            task['linked_knowledge'] = manager.get_linked_knowledge_for_task(task['id'])
            task['units'] = manager.get_units_for_task(task['id'])
            task['family_members'] = manager.get_family_members_for_task(task['id'])

    # Get all regular tasks (non-annual)
    all_tasks = manager.get_all_tasks()

    # Categorize tasks: overdue, upcoming (all future tasks sorted by date), and needs scheduling
    today = datetime.now().strftime('%Y-%m-%d')

    overdue = []
    upcoming = []  # All tasks with future due dates, sorted by date (includes scheduled annual tasks)
    needs_scheduling = []  # Regular tasks without due dates (will be shown with annual unscheduled tasks)

    for task in all_tasks:
        if task['next_due_date']:
            if task['next_due_date'] < today:
                overdue.append(task)
            else:
                upcoming.append(task)
        else:
            # Task has no due date - needs scheduling
            # BUT only if it's not a completed one-time task
            if task['recurrence_rule'] == 'one-time' and task['last_completed_date']:
                # This is a completed one-time task - skip it here, will be in completed list
                pass
            else:
                needs_scheduling.append(task)

    # Add scheduled annual tasks to the upcoming list (they have scheduled_date instead of next_due_date)
    for task in annual_tasks['scheduled']:
        # Add a next_due_date field for sorting (use scheduled_date)
        task['next_due_date'] = task['scheduled_date']
        task['is_annual'] = True  # Mark as annual so template can show appropriate info
        upcoming.append(task)

    # Add past-due annual tasks to overdue list (scheduled but date has passed)
    for task in annual_tasks['past_due']:
        # Add a next_due_date field for sorting (use scheduled_date)
        task['next_due_date'] = task['scheduled_date']
        task['is_annual'] = True  # Mark as annual so template can show appropriate info
        overdue.append(task)

    # Sort upcoming tasks by due date
    upcoming.sort(key=lambda x: x['next_due_date'])

    # Get completed one-time tasks
    completed = manager.get_completed_tasks()

    # Add linked knowledge, units, and family members to all regular tasks
    for task in overdue + upcoming + needs_scheduling + completed:
        task['linked_knowledge'] = manager.get_linked_knowledge_for_task(task['id'])
        task['units'] = manager.get_units_for_task(task['id'])
        task['family_members'] = manager.get_family_members_for_task(task['id'])

    return render_template('tasks.html',
                         annual_tasks=annual_tasks,
                         overdue=overdue,
                         upcoming=upcoming,
                         needs_scheduling=needs_scheduling,
                         completed=completed)


@app.route('/tasks/add', methods=['GET', 'POST'])
def add_task():
    """
    Add a new task.
    GET: Show the form with category dropdown
    POST: Process the form and create the task
    """
    if request.method == 'POST':
        # Extract form data
        title = request.form.get('title')
        description = request.form.get('description', '')
        category_id = request.form.get('category_id')
        unit_ids = request.form.getlist('unit_ids')
        family_member_ids = request.form.getlist('family_member_ids')
        recurrence = request.form.get('recurrence', 'one-time')
        priority = request.form.get('priority', 'medium')
        lead_time = int(request.form.get('lead_time_days', 7))
        due_date_str = request.form.get('due_date')

        # Convert IDs to int
        category_id = int(category_id) if category_id else None
        unit_ids = [int(uid) for uid in unit_ids if uid]
        family_member_ids = [int(fid) for fid in family_member_ids if fid]

        # Parse the due date
        due_date = parse_date(due_date_str)

        # Weather trigger checkbox
        is_weather_triggered = request.form.get('is_weather_triggered') == 'on'
        weather_condition = request.form.get('weather_condition') if is_weather_triggered else None

        # Add the task to the database (without unit/family member - using many-to-many instead)
        task_id = manager.add_task(
            title=title,
            description=description,
            category_id=category_id,
            unit_id=None,  # Using many-to-many relationship instead
            family_member_id=None,  # Using many-to-many relationship instead
            recurrence=recurrence,
            lead_time_days=lead_time,
            next_due_date=due_date,
            priority=priority,
            is_weather_triggered=is_weather_triggered,
            weather_condition=weather_condition
        )

        # Link selected units and family members to the task
        if unit_ids:
            manager.link_units_to_task(task_id, unit_ids)
        if family_member_ids:
            manager.link_family_members_to_task(task_id, family_member_ids)

        # Link selected knowledge items to the task
        knowledge_item_ids = request.form.getlist('knowledge_items')
        for knowledge_id in knowledge_item_ids:
            if knowledge_id:  # Skip empty values
                manager.link_knowledge_to_task(task_id, int(knowledge_id))

        # Check if user clicked "Mark as Done Now"
        action = request.form.get('action', 'save')
        if action == 'done_now':
            # Immediately complete the task
            manager.complete_task(task_id, notes=f"Completed on creation")
            flash(f'Task "{title}" created and marked as complete!', 'success')
        else:
            # Flash a success message
            flash(f'Task "{title}" added successfully!', 'success')

        # Redirect back to the task list
        return redirect(url_for('tasks'))

    # GET request: show the form
    categories = manager.get_all_categories()
    units = manager.get_all_units()
    family_members = manager.get_all_family_members()
    knowledge_items = manager.get_all_knowledge()

    # Enrich knowledge items with their linked units and family members
    for item in knowledge_items:
        item['units'] = manager.get_units_for_knowledge(item['id'])
        item['family_members'] = manager.get_family_members_for_knowledge(item['id'])

    return render_template('add_task.html',
                         categories=categories,
                         units=units,
                         family_members=family_members,
                         knowledge_items=knowledge_items)


@app.route('/tasks/<int:task_id>/edit', methods=['GET', 'POST'])
def edit_task(task_id):
    """
    Edit an existing task.
    GET: Show the form pre-populated with current task data
    POST: Process the form and update the task
    """
    # Get the task
    task = manager.get_task_by_id(task_id)

    if not task:
        flash('Task not found.', 'error')
        return redirect(url_for('tasks'))

    if request.method == 'POST':
        # Extract form data
        title = request.form.get('title')
        description = request.form.get('description', '')
        category_id = request.form.get('category_id')
        unit_ids = request.form.getlist('unit_ids')
        family_member_ids = request.form.getlist('family_member_ids')
        recurrence = request.form.get('recurrence', 'one-time')
        priority = request.form.get('priority', 'medium')
        lead_time = int(request.form.get('lead_time_days', 7))
        due_date_str = request.form.get('due_date')

        # Convert IDs to int
        category_id = int(category_id) if category_id else None
        unit_ids = [int(uid) for uid in unit_ids if uid]
        family_member_ids = [int(fid) for fid in family_member_ids if fid]

        # Parse the due date
        due_date = parse_date(due_date_str)

        # Weather trigger checkbox
        is_weather_triggered = request.form.get('is_weather_triggered') == 'on'
        weather_condition = request.form.get('weather_condition') if is_weather_triggered else None

        # Update the task in the database
        success = manager.update_task(
            task_id=task_id,
            title=title,
            description=description,
            category_id=category_id,
            unit_id=None,  # Using many-to-many relationship instead
            family_member_id=None,  # Using many-to-many relationship instead
            recurrence=recurrence,
            lead_time_days=lead_time,
            next_due_date=due_date,
            priority=priority,
            is_weather_triggered=is_weather_triggered,
            weather_condition=weather_condition
        )

        if success:
            # Remove all existing unit and family member links, then add new ones
            # (Simpler than trying to diff what changed)
            manager.unlink_all_units_from_task(task_id)
            manager.unlink_all_family_members_from_task(task_id)
            manager.unlink_all_knowledge_from_task(task_id)

            # Link selected units and family members to the task
            if unit_ids:
                manager.link_units_to_task(task_id, unit_ids)
            if family_member_ids:
                manager.link_family_members_to_task(task_id, family_member_ids)

            # Link selected knowledge items to the task
            knowledge_item_ids = request.form.getlist('knowledge_items')
            for knowledge_id in knowledge_item_ids:
                if knowledge_id:  # Skip empty values
                    manager.link_knowledge_to_task(task_id, int(knowledge_id))

            # Flash a success message
            flash(f'Task "{title}" updated successfully!', 'success')
        else:
            flash('Failed to update task.', 'error')

        # Redirect back to the task list
        return redirect(url_for('tasks'))

    # GET request: show the form with current data
    categories = manager.get_all_categories()
    units = manager.get_all_units()
    family_members = manager.get_all_family_members()
    knowledge_items = manager.get_all_knowledge()

    # Enrich knowledge items with their linked units and family members
    for item in knowledge_items:
        item['units'] = manager.get_units_for_knowledge(item['id'])
        item['family_members'] = manager.get_family_members_for_knowledge(item['id'])

    # Get currently linked units, family members, and knowledge
    linked_units = manager.get_units_for_task(task_id)
    linked_family_members = manager.get_family_members_for_task(task_id)
    linked_knowledge = manager.get_linked_knowledge_for_task(task_id)

    return render_template('edit_task.html',
                         task=task,
                         categories=categories,
                         units=units,
                         family_members=family_members,
                         knowledge_items=knowledge_items,
                         linked_units=linked_units,
                         linked_family_members=linked_family_members,
                         linked_knowledge=linked_knowledge)


@app.route('/tasks/<int:task_id>/complete', methods=['POST'])
def complete_task(task_id):
    """
    Mark a task as complete.
    For recurring tasks, this will calculate and set the next due date.
    """
    notes = request.form.get('notes', '')

    try:
        manager.complete_task(task_id, notes)
        flash('Task marked as complete!', 'success')
    except ValueError as e:
        flash(str(e), 'error')

    # Redirect back to the referring page, or tasks page if no referrer
    return redirect(request.referrer or url_for('tasks'))


@app.route('/tasks/<int:task_id>/delete', methods=['POST'])
def delete_task(task_id):
    """
    Delete a task permanently.
    This also deletes all completion history for the task.
    """
    if manager.delete_task(task_id):
        flash('Task deleted successfully.', 'success')
    else:
        flash('Task not found.', 'error')

    return redirect(url_for('tasks'))


@app.route('/tasks/<int:task_id>')
def task_detail(task_id):
    """
    Show detailed view of a task including its completion history.
    """
    task = manager.get_task_by_id(task_id)

    if not task:
        flash('Task not found.', 'error')
        return redirect(url_for('tasks'))

    # Get completion history
    history = manager.get_task_history(task_id)

    return render_template('task_detail.html', task=task, history=history)


# ===== ONCE-A-YEAR TASK ROUTES =====

@app.route('/tasks/<int:task_id>/schedule', methods=['GET', 'POST'])
def schedule_task(task_id):
    """
    Schedule a once-a-year task with a specific date and time.
    """
    task = manager.get_task_by_id(task_id)

    if not task or not task.get('is_once_a_year'):
        flash('Task not found or is not a once-a-year task.', 'error')
        return redirect(url_for('index'))

    if request.method == 'POST':
        scheduled_date_str = request.form.get('scheduled_date')
        scheduled_time = request.form.get('scheduled_time', '')

        scheduled_date = parse_date(scheduled_date_str)

        if not scheduled_date:
            flash('Please provide a valid date.', 'error')
            return redirect(url_for('schedule_task', task_id=task_id))

        # Schedule the task
        manager.schedule_once_a_year_task(task_id, scheduled_date, scheduled_time)

        flash(f'"{task["title"]}" scheduled for {scheduled_date_str}!', 'success')
        return redirect(url_for('index'))

    # GET request: show the form with eligibility info
    eligible_after = manager.get_eligible_after_date(task_id)
    last_notes = manager.get_last_completion_notes(task_id)
    return render_template('schedule_task.html',
                         task=task,
                         eligible_after=eligible_after,
                         last_notes=last_notes)


@app.route('/tasks/<int:task_id>/complete-annual', methods=['POST'])
def complete_annual_task(task_id):
    """
    Mark a once-a-year task as complete for this year.
    """
    notes = request.form.get('notes', '')

    try:
        manager.complete_once_a_year_task(task_id, notes)
        flash('Annual task marked as complete!', 'success')
    except Exception as e:
        flash(f'Error completing task: {str(e)}', 'error')

    return redirect(url_for('index'))


@app.route('/annual-tasks/add', methods=['GET', 'POST'])
def add_annual_task():
    """
    Add a new once-a-year task (annual reminder).
    """
    if request.method == 'POST':
        title = request.form.get('title')
        description = request.form.get('description', '')
        category_id = request.form.get('category_id')
        unit_ids = request.form.getlist('unit_ids')
        family_member_ids = request.form.getlist('family_member_ids')

        # Convert IDs to int
        category_id = int(category_id) if category_id else None
        unit_ids = [int(uid) for uid in unit_ids if uid]
        family_member_ids = [int(fid) for fid in family_member_ids if fid]

        task_id = manager.add_once_a_year_task(
            title, description, category_id, None, None  # Using many-to-many for units/family members
        )

        # Link selected units and family members to the task
        if unit_ids:
            manager.link_units_to_task(task_id, unit_ids)
        if family_member_ids:
            manager.link_family_members_to_task(task_id, family_member_ids)

        # Link selected knowledge items to the task
        knowledge_item_ids = request.form.getlist('knowledge_items')
        for knowledge_id in knowledge_item_ids:
            if knowledge_id:  # Skip empty values
                manager.link_knowledge_to_task(task_id, int(knowledge_id))

        flash(f'Annual task "{title}" added successfully!', 'success')
        return redirect(url_for('index'))

    # GET request: show the form
    categories = manager.get_all_categories()
    units = manager.get_all_units()
    family_members = manager.get_all_family_members()
    knowledge_items = manager.get_all_knowledge()
    return render_template('add_annual_task.html',
                         categories=categories,
                         units=units,
                         family_members=family_members,
                         knowledge_items=knowledge_items)


# ===== KNOWLEDGE BASE ROUTES =====

@app.route('/knowledge')
def knowledge():
    """
    Display all knowledge base items.
    Supports search functionality via query parameter.
    """
    query = request.args.get('q', '')

    if query:
        # Search for items matching the query
        items = manager.search_knowledge(query)
    else:
        # Show all knowledge items
        items = manager.get_all_knowledge()

    # Add units and family members to each knowledge item
    for item in items:
        item['units'] = manager.get_units_for_knowledge(item['id'])
        item['family_members'] = manager.get_family_members_for_knowledge(item['id'])

    return render_template('knowledge.html', items=items, query=query)


@app.route('/knowledge/add', methods=['GET', 'POST'])
def add_knowledge():
    """
    Add a new knowledge base item.
    GET: Show the form
    POST: Process the form and create the item
    """
    if request.method == 'POST':
        # Extract form data
        title = request.form.get('title')
        content = request.form.get('content', '')
        category_id = request.form.get('category_id')
        parent_id = request.form.get('parent_id')
        unit_ids = request.form.getlist('unit_ids')
        family_member_ids = request.form.getlist('family_member_ids')
        location = request.form.get('location', '')
        tags_str = request.form.get('tags', '')

        # Convert IDs to int
        category_id = int(category_id) if category_id else None
        parent_id = int(parent_id) if parent_id else None
        unit_ids = [int(uid) for uid in unit_ids if uid]
        family_member_ids = [int(fid) for fid in family_member_ids if fid]

        # Parse tags (comma-separated)
        tags = [tag.strip() for tag in tags_str.split(',') if tag.strip()]

        # Add to database (without unit/family member - using many-to-many instead)
        knowledge_id = manager.add_knowledge(
            title=title,
            content=content,
            category_id=category_id,
            parent_id=parent_id,
            unit_id=None,  # Using many-to-many relationship instead
            family_member_id=None,  # Using many-to-many relationship instead
            location=location,
            tags=tags
        )

        # Link selected units and family members to the knowledge item
        if unit_ids:
            manager.link_units_to_knowledge(knowledge_id, unit_ids)
        if family_member_ids:
            manager.link_family_members_to_knowledge(knowledge_id, family_member_ids)

        flash(f'Knowledge item "{title}" added successfully!', 'success')
        return redirect(url_for('knowledge'))

    # GET request: show the form
    categories = manager.get_all_categories()
    units = manager.get_all_units()
    family_members = manager.get_all_family_members()
    knowledge_items = manager.get_all_knowledge()  # For parent selection

    # Add units and family members to each knowledge item for better display in dropdown
    for item in knowledge_items:
        item['units'] = manager.get_units_for_knowledge(item['id'])
        item['family_members'] = manager.get_family_members_for_knowledge(item['id'])

    return render_template('add_knowledge.html',
                         categories=categories,
                         units=units,
                         family_members=family_members,
                         knowledge_items=knowledge_items)


@app.route('/knowledge/<int:knowledge_id>')
def knowledge_detail(knowledge_id):
    """
    Show detailed view of a knowledge item.
    """
    item = manager.get_knowledge_by_id(knowledge_id)

    if not item:
        flash('Knowledge item not found.', 'error')
        return redirect(url_for('knowledge'))

    # Get parent item if exists
    parent = None
    if item.get('parent_id'):
        parent = manager.get_knowledge_by_id(item['parent_id'])

    # Get child items
    children = manager.get_child_knowledge_items(knowledge_id)

    return render_template('knowledge_detail.html', item=item, parent=parent, children=children)


@app.route('/knowledge/<int:knowledge_id>/edit', methods=['GET', 'POST'])
def edit_knowledge(knowledge_id):
    """Edit a knowledge item."""
    if request.method == 'POST':
        # Extract form data
        title = request.form.get('title')
        content = request.form.get('content', '')
        category_id = request.form.get('category_id')
        parent_id = request.form.get('parent_id')
        unit_ids = request.form.getlist('unit_ids')
        family_member_ids = request.form.getlist('family_member_ids')
        location = request.form.get('location', '')
        tags_str = request.form.get('tags', '')

        # Convert IDs to int
        category_id = int(category_id) if category_id else None
        parent_id = int(parent_id) if parent_id else None
        unit_ids = [int(uid) for uid in unit_ids if uid]
        family_member_ids = [int(fid) for fid in family_member_ids if fid]

        # Parse tags (comma-separated)
        tags = [tag.strip() for tag in tags_str.split(',') if tag.strip()]

        # Update the knowledge item
        if manager.update_knowledge(
            knowledge_id=knowledge_id,
            title=title,
            content=content,
            category_id=category_id,
            parent_id=parent_id,
            location=location,
            tags=tags
        ):
            # Update many-to-many relationships
            if unit_ids:
                manager.link_units_to_knowledge(knowledge_id, unit_ids)
            if family_member_ids:
                manager.link_family_members_to_knowledge(knowledge_id, family_member_ids)

            flash(f'Knowledge item "{title}" updated successfully!', 'success')
        else:
            flash('Knowledge item not found.', 'error')

        return redirect(url_for('knowledge'))

    # GET request - show edit form
    item = manager.get_knowledge_by_id(knowledge_id)
    if not item:
        flash('Knowledge item not found.', 'error')
        return redirect(url_for('knowledge'))

    # Get units and family members for the knowledge item
    item['units'] = manager.get_units_for_knowledge(knowledge_id)
    item['family_members'] = manager.get_family_members_for_knowledge(knowledge_id)

    # Get all categories, units, and family members for the form
    categories = manager.get_all_categories()
    units = manager.get_all_units()
    family_members = manager.get_all_family_members()
    knowledge_items = manager.get_all_knowledge()  # For parent selection

    # Add units and family members to each knowledge item for better display in dropdown
    for knowledge_item in knowledge_items:
        knowledge_item['units'] = manager.get_units_for_knowledge(knowledge_item['id'])
        knowledge_item['family_members'] = manager.get_family_members_for_knowledge(knowledge_item['id'])

    return render_template('edit_knowledge.html',
                          item=item,
                          categories=categories,
                          units=units,
                          family_members=family_members,
                          knowledge_items=knowledge_items)


@app.route('/knowledge/<int:knowledge_id>/delete', methods=['POST'])
def delete_knowledge(knowledge_id):
    """
    Delete a knowledge item permanently.
    """
    if manager.delete_knowledge(knowledge_id):
        flash('Knowledge item deleted successfully.', 'success')
    else:
        flash('Knowledge item not found.', 'error')

    return redirect(url_for('knowledge'))


# ===== EXPENSE ROUTES =====

@app.route('/expenses')
def expenses():
    """
    Display all expenses with filtering and comparison features.
    """
    # Get expenses from the last 12 months by default
    months = int(request.args.get('months', 12))
    all_expenses = manager.get_all_expenses(months_back=months)

    return render_template('expenses.html', expenses=all_expenses, months=months)


@app.route('/expenses/add', methods=['GET', 'POST'])
def add_expense():
    """
    Add a new expense/bill.
    GET: Show the form
    POST: Process the form and create the expense
    """
    if request.method == 'POST':
        # Extract form data
        title = request.form.get('title')
        amount = float(request.form.get('amount', 0))
        category = request.form.get('category', '')
        due_date_str = request.form.get('due_date')
        paid_date_str = request.form.get('paid_date')
        notes = request.form.get('notes', '')

        # Parse dates
        due_date = parse_date(due_date_str)
        paid_date = parse_date(paid_date_str)

        # Add to database
        expense_id = manager.add_expense(
            title=title,
            amount=amount,
            category=category,
            due_date=due_date,
            paid_date=paid_date,
            notes=notes
        )

        flash(f'Expense "{title}" added successfully!', 'success')
        return redirect(url_for('expenses'))

    # GET request: show the form
    return render_template('add_expense.html')


@app.route('/expenses/compare')
def compare_expenses():
    """
    Compare expenses over time for a specific category.
    Shows month-over-month trends.
    """
    category = request.args.get('category', 'utility')
    months = int(request.args.get('months', 12))

    # Get expenses for the category
    category_expenses = manager.get_expenses_by_category(category, months_back=months)

    return render_template(
        'expense_comparison.html',
        expenses=category_expenses,
        category=category,
        months=months
    )


# ===== CATEGORY ROUTES =====

@app.route('/categories')
def categories():
    """
    Display and manage categories.
    """
    all_categories = manager.get_all_categories()
    return render_template('categories.html', categories=all_categories)


@app.route('/categories/add', methods=['POST'])
def add_category():
    """
    Add a new category via AJAX or form submission.
    """
    name = request.form.get('name')
    cat_type = request.form.get('type', 'both')

    category_id = manager.add_category(name, cat_type)

    flash(f'Category "{name}" added successfully!', 'success')
    return redirect(url_for('categories'))


@app.route('/categories/<int:category_id>/edit', methods=['GET', 'POST'])
def edit_category(category_id):
    """Edit a category."""
    if request.method == 'POST':
        name = request.form.get('name')
        cat_type = request.form.get('type', 'both')

        manager.update_category(category_id, name, cat_type)
        flash(f'Category "{name}" updated successfully!', 'success')
        return redirect(url_for('categories'))

    # GET request: show the form
    category = manager.get_category_by_id(category_id)
    if not category:
        flash('Category not found', 'error')
        return redirect(url_for('categories'))

    return render_template('edit_category.html', category=category)


@app.route('/categories/<int:category_id>/delete', methods=['POST'])
def delete_category(category_id):
    """Delete a category."""
    manager.delete_category(category_id)
    flash('Category deleted successfully!', 'success')
    return redirect(url_for('categories'))


# ===== UNIT MANAGEMENT ROUTES =====

@app.route('/units')
def manage_units():
    """Display and manage property units."""
    all_units = manager.get_all_units()
    return render_template('units.html', units=all_units)


@app.route('/units/add', methods=['POST'])
def add_unit():
    """Add a new property unit."""
    name = request.form.get('name')
    address = request.form.get('address', '')
    notes = request.form.get('notes', '')

    manager.add_unit(name, address, notes)

    flash(f'Unit "{name}" added successfully!', 'success')
    return redirect(url_for('manage_units'))


@app.route('/units/<int:unit_id>/edit', methods=['GET', 'POST'])
def edit_unit(unit_id):
    """Edit a property unit."""
    if request.method == 'POST':
        name = request.form.get('name')
        address = request.form.get('address', '')
        notes = request.form.get('notes', '')

        if manager.update_unit(unit_id, name, address, notes):
            flash(f'Unit "{name}" updated successfully!', 'success')
        else:
            flash('Unit not found.', 'error')

        return redirect(url_for('manage_units'))

    # GET request - show edit form
    unit = manager.get_unit_by_id(unit_id)
    if not unit:
        flash('Unit not found.', 'error')
        return redirect(url_for('manage_units'))

    return render_template('edit_unit.html', unit=unit)


@app.route('/units/<int:unit_id>/delete', methods=['POST'])
def delete_unit(unit_id):
    """Delete a property unit."""
    if manager.delete_unit(unit_id):
        flash('Unit deleted successfully.', 'success')
    else:
        flash('Unit not found.', 'error')

    return redirect(url_for('manage_units'))


# ===== FAMILY MEMBER MANAGEMENT ROUTES =====

@app.route('/family-members')
def manage_family_members():
    """Display and manage family members."""
    all_members = manager.get_all_family_members()
    return render_template('family_members.html', members=all_members)


@app.route('/family-members/add', methods=['POST'])
def add_family_member():
    """Add a new family member."""
    name = request.form.get('name')
    relationship = request.form.get('relationship', '')
    notes = request.form.get('notes', '')

    manager.add_family_member(name, relationship, notes)

    flash(f'Family member "{name}" added successfully!', 'success')
    return redirect(url_for('manage_family_members'))


@app.route('/family-members/<int:member_id>/edit', methods=['GET', 'POST'])
def edit_family_member(member_id):
    """Edit a family member."""
    if request.method == 'POST':
        name = request.form.get('name')
        relationship = request.form.get('relationship', '')
        notes = request.form.get('notes', '')

        if manager.update_family_member(member_id, name, relationship, notes):
            flash(f'Family member "{name}" updated successfully!', 'success')
        else:
            flash('Family member not found.', 'error')

        return redirect(url_for('manage_family_members'))

    # GET request - show edit form
    member = manager.get_family_member_by_id(member_id)
    if not member:
        flash('Family member not found.', 'error')
        return redirect(url_for('manage_family_members'))

    return render_template('edit_family_member.html', member=member)


@app.route('/family-members/<int:member_id>/delete', methods=['POST'])
def delete_family_member(member_id):
    """Delete a family member."""
    if manager.delete_family_member(member_id):
        flash('Family member deleted successfully.', 'success')
    else:
        flash('Family member not found.', 'error')

    return redirect(url_for('manage_family_members'))


# ===== ERROR HANDLERS =====

@app.errorhandler(404)
def page_not_found(e):
    """Handle 404 errors with a friendly message."""
    return '''
    <!DOCTYPE html>
    <html>
    <head><title>404 - Not Found</title></head>
    <body style="font-family: sans-serif; text-align: center; padding: 50px;">
        <h1>404 - Page Not Found</h1>
        <p>The page you're looking for doesn't exist.</p>
        <a href="/">Go to Dashboard</a>
    </body>
    </html>
    ''', 404


@app.errorhandler(500)
def internal_error(e):
    """Handle 500 errors with a friendly message."""
    return '''
    <!DOCTYPE html>
    <html>
    <head><title>500 - Server Error</title></head>
    <body style="font-family: sans-serif; text-align: center; padding: 50px;">
        <h1>500 - Server Error</h1>
        <p>Something went wrong. Please try again.</p>
        <a href="/">Go to Dashboard</a>
    </body>
    </html>
    ''', 500


# ===== MAIN =====

if __name__ == '__main__':
    # Run the Flask development server
    # host='0.0.0.0' allows access from other devices on your local network
    # Use your computer's local IP address (e.g., 192.168.1.x:5000) from your phone
    app.run(host='0.0.0.0', port=5000, debug=True)
