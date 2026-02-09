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
    """
    Dashboard home page showing:
    - Overdue tasks (tasks that should have been completed)
    - Upcoming tasks (tasks due in the next 30 days)
    - Once-a-year tasks (annual reminders)
    - Recent expenses (last 3 months)
    """
    # Get tasks that need attention
    overdue = manager.get_overdue_tasks()
    upcoming = manager.get_upcoming_tasks(days_ahead=30)

    # Add linked knowledge, units, and family members to overdue and upcoming tasks
    for task in overdue:
        task['linked_knowledge'] = manager.get_linked_knowledge_for_task(task['id'])
        task['units'] = manager.get_units_for_task(task['id'])
        task['family_members'] = manager.get_family_members_for_task(task['id'])
    for task in upcoming:
        task['linked_knowledge'] = manager.get_linked_knowledge_for_task(task['id'])
        task['units'] = manager.get_units_for_task(task['id'])
        task['family_members'] = manager.get_family_members_for_task(task['id'])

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

    # Get recent expenses for quick overview
    recent_expenses = manager.get_all_expenses(months_back=3)

    return render_template(
        'dashboard.html',
        overdue_tasks=overdue,
        upcoming_tasks=upcoming,
        annual_tasks=annual_tasks,
        recent_expenses=recent_expenses
    )


# ===== TASK ROUTES =====

@app.route('/tasks')
def tasks():
    """
    Display all tasks with filtering options.
    Shows tasks grouped by status (overdue, upcoming, future, completed).
    """
    all_tasks = manager.get_all_tasks()

    # Categorize tasks by status
    today = datetime.now().strftime('%Y-%m-%d')
    upcoming_date = (datetime.now() + timedelta(days=30)).strftime('%Y-%m-%d')

    overdue = []
    upcoming = []
    future = []
    no_date = []

    for task in all_tasks:
        if task['next_due_date']:
            if task['next_due_date'] < today:
                overdue.append(task)
            elif task['next_due_date'] <= upcoming_date:
                upcoming.append(task)
            else:
                future.append(task)
        else:
            no_date.append(task)

    # Add linked knowledge, units, and family members to all tasks
    for task in overdue + upcoming + future + no_date:
        task['linked_knowledge'] = manager.get_linked_knowledge_for_task(task['id'])
        task['units'] = manager.get_units_for_task(task['id'])
        task['family_members'] = manager.get_family_members_for_task(task['id'])

    return render_template('tasks.html',
                         overdue=overdue,
                         upcoming=upcoming,
                         future=future,
                         no_date=no_date)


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

        # Flash a success message
        flash(f'Task "{title}" added successfully!', 'success')

        # Redirect back to the task list
        return redirect(url_for('tasks'))

    # GET request: show the form
    categories = manager.get_all_categories()
    units = manager.get_all_units()
    family_members = manager.get_all_family_members()
    knowledge_items = manager.get_all_knowledge()
    return render_template('add_task.html',
                         categories=categories,
                         units=units,
                         family_members=family_members,
                         knowledge_items=knowledge_items)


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
        unit_ids = request.form.getlist('unit_ids')
        family_member_ids = request.form.getlist('family_member_ids')
        location = request.form.get('location', '')
        tags_str = request.form.get('tags', '')

        # Convert IDs to int
        category_id = int(category_id) if category_id else None
        unit_ids = [int(uid) for uid in unit_ids if uid]
        family_member_ids = [int(fid) for fid in family_member_ids if fid]

        # Parse tags (comma-separated)
        tags = [tag.strip() for tag in tags_str.split(',') if tag.strip()]

        # Add to database (without unit/family member - using many-to-many instead)
        knowledge_id = manager.add_knowledge(
            title=title,
            content=content,
            category_id=category_id,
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
    return render_template('add_knowledge.html',
                         categories=categories,
                         units=units,
                         family_members=family_members)


@app.route('/knowledge/<int:knowledge_id>')
def knowledge_detail(knowledge_id):
    """
    Show detailed view of a knowledge item.
    """
    item = manager.get_knowledge_by_id(knowledge_id)

    if not item:
        flash('Knowledge item not found.', 'error')
        return redirect(url_for('knowledge'))

    return render_template('knowledge_detail.html', item=item)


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
