#!/usr/bin/env python3
"""
Sample data script: Water Filter Change Task
Creates a recurring water filter change task with historical completion data.
Demonstrates:
- Recurring tasks with completion history
- Parent-child knowledge relationships (Refrigerator -> Water Filter)
- Task-knowledge linking
- Unit-specific tasks
"""

from life_manager import LifeManager
from datetime import datetime, timedelta

def add_water_filter_sample():
    """Add sample water filter change task with history."""
    manager = LifeManager()

    print("="*60)
    print("ADDING WATER FILTER SAMPLE DATA")
    print("="*60)

    # 1. Create or get "Home Maintenance" category
    print("\nSetting up 'Home Maintenance' category...")
    categories = manager.get_all_categories()
    maintenance_category = next((c for c in categories if c['name'] == 'Home Maintenance'), None)

    if not maintenance_category:
        category_id = manager.add_category('Home Maintenance', 'both')
        print(f"✓ Created 'Home Maintenance' category (ID: {category_id})")
    else:
        category_id = maintenance_category['id']
        print(f"✓ Using existing 'Home Maintenance' category (ID: {category_id})")

    # 2. Create or get "Apt 1" unit
    print("\nSetting up 'Apt 1' unit...")
    units = manager.get_all_units()
    apt1_unit = next((u for u in units if u['name'] == 'Apt 1'), None)

    if not apt1_unit:
        unit_id = manager.add_unit('Apt 1', 'First rental property')
        print(f"✓ Created 'Apt 1' unit (ID: {unit_id})")
    else:
        unit_id = apt1_unit['id']
        print(f"✓ Using existing 'Apt 1' unit (ID: {unit_id})")

    # 3. Create parent knowledge item: Refrigerator
    print("\nCreating 'Refrigerator' knowledge item...")
    refrigerator_content = """Whirlpool French Door Refrigerator
Model: WRF555SDFZ
Serial: VF12345678
Purchase Date: 2022-03-15
Warranty: 5 years (until 2027-03-15)

Purchased from: Home Depot
Price: $1,899.99

Features:
- 25 cu. ft. capacity
- French door style
- Bottom freezer
- Ice maker and water dispenser
- Energy Star rated

Manual: https://www.whirlpool.com/manuals/WRF555SDFZ
Customer Service: 1-866-698-2538"""

    refrigerator_id = manager.add_knowledge(
        title="Refrigerator",
        content=refrigerator_content,
        category_id=category_id,
        location="Kitchen"
    )
    print(f"✓ Created 'Refrigerator' knowledge item (ID: {refrigerator_id})")

    # Link refrigerator to Apt 1
    manager.link_units_to_knowledge(refrigerator_id, [unit_id])
    print(f"✓ Linked refrigerator to Apt 1")

    # 4. Create child knowledge item: Water Filter
    print("\nCreating 'Water Filter' knowledge item (child of Refrigerator)...")
    water_filter_content = """Whirlpool Water Filter - EveryDrop Filter 1
Part Number: EDR1RXD1
Compatible Models: WRF555SDFZ and similar

Replacement Schedule: Every 6 months
Filter Capacity: 200 gallons

Where to Buy:
- Home Depot: $49.99 (SKU: 1000414356)
- Amazon: ~$45.00 (search "EDR1RXD1")
- Whirlpool Direct: $54.99

Installation Instructions:
1. Locate filter in upper right corner of fridge interior
2. Turn old filter counterclockwise 1/4 turn
3. Pull straight out to remove
4. Remove caps from new filter
5. Insert new filter and turn clockwise 1/4 turn until it locks
6. Run 2-3 gallons of water through dispenser to flush system
7. Reset filter indicator light (hold "Filter Reset" button for 3 seconds)

Notes:
- Keep one spare filter on hand
- Check indicator light monthly
- Mark installation date on filter with permanent marker"""

    water_filter_id = manager.add_knowledge(
        title="Water Filter",
        content=water_filter_content,
        category_id=category_id,
        parent_id=refrigerator_id,  # Child of Refrigerator
        location="Kitchen"
    )
    print(f"✓ Created 'Water Filter' knowledge item (ID: {water_filter_id})")
    print(f"✓ Set as child of 'Refrigerator' (parent-child relationship)")

    # Link water filter to Apt 1
    manager.link_units_to_knowledge(water_filter_id, [unit_id])
    print(f"✓ Linked water filter to Apt 1")

    # 5. Create recurring task for water filter change
    print("\nCreating 'Change Water Filter - Apt 1' task...")

    # Calculate last change date (4 months ago, so it's getting close to 6 months)
    last_change_date = datetime.now() - timedelta(days=120)
    last_change_str = last_change_date.strftime('%Y-%m-%d')

    # Next due date should be 6 months from last change
    next_due_date = last_change_date + timedelta(days=180)
    next_due_str = next_due_date.strftime('%Y-%m-%d')

    task_id = manager.add_task(
        title="Change Water Filter - Apt 1",
        description="Replace refrigerator water filter every 6 months",
        recurrence="every-6-months",
        category_id=category_id,
        unit_id=unit_id,
        next_due_date=next_due_date,  # Pass datetime object, not string
        priority="medium"
    )
    print(f"✓ Created task 'Change Water Filter - Apt 1' (ID: {task_id})")
    print(f"  Next due: {next_due_str}")

    # 6. Link task to knowledge items
    print("\nLinking task to knowledge items...")
    manager.link_knowledge_to_task(task_id, water_filter_id)
    manager.link_knowledge_to_task(task_id, refrigerator_id)
    print(f"✓ Linked task to both water filter and refrigerator knowledge")

    # 7. Add completion record from last time
    print(f"\nAdding completion record from {last_change_str}...")
    completion_notes = """Filter changed successfully!

What I did:
- Purchased filter from Home Depot ($49.99)
- Old filter was quite dirty/brown - definitely needed replacing
- Installation took about 5 minutes
- Ran 3 gallons through dispenser to flush
- Reset filter indicator light (held button for 3 seconds)
- Marked new filter with installation date using Sharpie

Reminder for next time:
- Buy filter 1-2 weeks before due date
- Have bucket ready to catch any drips when removing old filter
- The filter is in the UPPER RIGHT corner of fridge interior
- Turn counterclockwise to remove, clockwise to install
- Don't forget to reset the indicator light!

Next change due: ~6 months from now
Current spare on hand: No (need to buy one for backup)"""

    # Insert completion record directly with past date
    import sqlite3
    conn = sqlite3.connect(manager.db_path)
    cursor = conn.cursor()

    # Insert into task_completions
    cursor.execute(
        "INSERT INTO task_completions (task_id, completed_date, notes) VALUES (?, ?, ?)",
        (task_id, last_change_str, completion_notes)
    )

    # Update tasks table with last_completed_date
    cursor.execute(
        "UPDATE tasks SET last_completed_date = ? WHERE id = ?",
        (last_change_str, task_id)
    )

    conn.commit()
    conn.close()
    print(f"✓ Added completion record with detailed notes")
    print(f"✓ Updated task with last completed date")

    # 8. Show summary
    print("\n" + "="*60)
    print("SAMPLE DATA ADDED SUCCESSFULLY!")
    print("="*60)
    print(f"\nTask Details:")
    print(f"  • Title: Change Water Filter - Apt 1")
    print(f"  • Category: Home Maintenance")
    print(f"  • Unit: Apt 1")
    print(f"  • Recurrence: Every 6 months")
    print(f"  • Priority: Medium")
    print(f"  • Last Completed: {last_change_str}")
    print(f"  • Next Due: {next_due_str}")

    print(f"\nKnowledge Items:")
    print(f"  • Refrigerator (parent) - ID: {refrigerator_id}")
    print(f"  • Water Filter (child) - ID: {water_filter_id}")
    print(f"  • Both linked to task and Apt 1 unit")

    # Check if task is upcoming or overdue
    days_until_due = (next_due_date - datetime.now()).days
    if days_until_due < 0:
        print(f"\n⚠️  Task is OVERDUE by {abs(days_until_due)} days!")
        print(f"  Should appear in 'Overdue Tasks' section")
    elif days_until_due <= 30:
        print(f"\n📅 Task is DUE SOON (in {days_until_due} days)")
        print(f"  Should appear in 'Upcoming Tasks' section")
    else:
        print(f"\n✓ Task is coming up in {days_until_due} days")

    print(f"\nGo to http://localhost:5000 to see it!")
    print(f"  • View task details and completion history")
    print(f"  • See parent-child knowledge relationship")
    print(f"  • Click knowledge links to view filter details")
    print("="*60)

if __name__ == '__main__':
    add_water_filter_sample()
