#!/usr/bin/env python3
"""
Add sample data to demonstrate the annual task reminder system.

This script creates:
1. A "Health" category
2. A "Self" family member
3. An "Annual PCP Checkup" task
4. A completion record from last year with reminder notes

Run this to see how once-a-year tasks appear in the dashboard with:
- Last completed date
- Eligible after date (365 days from last completion)
- Reminder notes from previous visit
"""

from datetime import datetime, timedelta
from life_manager import LifeManager

def add_sample_pcp_appointment():
    """Add sample PCP appointment data."""
    manager = LifeManager()

    # 1. Create or find "Health" category
    print("Creating 'Health' category...")
    categories = manager.get_all_categories()
    health_category = next((c for c in categories if c['name'] == 'Health'), None)

    if not health_category:
        category_id = manager.add_category(name="Health", type="task")
        print(f"✓ Created 'Health' category (ID: {category_id})")
    else:
        category_id = health_category['id']
        print(f"✓ Using existing 'Health' category (ID: {category_id})")

    # 2. Create or find "Self" family member
    print("\nCreating 'Self' family member...")
    members = manager.get_all_family_members()
    self_member = next((m for m in members if m['name'] == 'Self'), None)

    if not self_member:
        member_id = manager.add_family_member(
            name="Self",
            relationship="Self",
            notes="Your own health appointments and tasks"
        )
        print(f"✓ Created 'Self' family member (ID: {member_id})")
    else:
        member_id = self_member['id']
        print(f"✓ Using existing 'Self' family member (ID: {member_id})")

    # 3. Create "Annual PCP Checkup" task
    print("\nCreating 'Annual PCP Checkup' task...")

    # Calculate last year's date (approximately 10 months ago to show advance scheduling need)
    last_completion_date = datetime.now() - timedelta(days=300)
    last_completion_str = last_completion_date.strftime('%Y-%m-%d')

    task_id = manager.add_once_a_year_task(
        title="Annual PCP Checkup",
        description="Schedule yearly physical exam with primary care physician",
        category_id=category_id,
        unit_id=None,  # Not property-related
        family_member_id=None  # Will use many-to-many link instead
    )
    print(f"✓ Created task 'Annual PCP Checkup' (ID: {task_id})")

    # 4. Link task to "Self" family member
    print("\nLinking task to family member...")
    manager.link_family_members_to_task(task_id, [member_id])
    print(f"✓ Linked task to 'Self' family member")

    # 4.5. Create "Steph's PCP" knowledge item and link it to the task
    print("\nCreating 'Steph's PCP' knowledge item...")
    knowledge_content = """Dr. Sarah Johnson, MD
Community Health Center
123 Medical Plaza, Suite 200
Phone: (555) 123-4567
Fax: (555) 123-4568

Office Hours:
Monday - Friday: 8:00 AM - 5:00 PM
Saturday: 9:00 AM - 1:00 PM

Insurance: Accepts most major insurance plans
Portal: www.communityhealthportal.com

Notes:
- Usually books 2-3 months out, schedule early
- Annual physical typically takes 30-45 minutes
- Fasting not required unless blood work ordered
- Bring current medication list and insurance card"""

    knowledge_id = manager.add_knowledge(
        title="Steph's PCP - Dr. Sarah Johnson",
        content=knowledge_content,
        category_id=category_id,
        location="Community Health Center"
    )
    print(f"✓ Created knowledge item (ID: {knowledge_id})")

    # Link knowledge to task
    print("Linking knowledge to task...")
    manager.link_knowledge_to_task(task_id, knowledge_id)

    # Also link knowledge to Self family member
    manager.link_family_members_to_knowledge(knowledge_id, [member_id])
    print(f"✓ Linked knowledge to task and family member")

    # 5. Add completion record from last year with helpful notes
    print(f"\nAdding completion record from {last_completion_str}...")
    completion_notes = """Last visit notes:
- Dr. Sarah Johnson at Community Health Center
- Bring: Insurance card, photo ID, list of current medications
- Fasting required: No (unless blood work ordered)
- Parking: Lot B behind building, validate at front desk
- Appointment usually takes 30-45 minutes
- Remember to ask about flu shot availability"""

    # Insert completion record directly with past date AND update tasks table
    import sqlite3
    conn = sqlite3.connect(manager.db_path)
    cursor = conn.cursor()

    # Insert into task_completions
    cursor.execute(
        "INSERT INTO task_completions (task_id, completed_date, notes) VALUES (?, ?, ?)",
        (task_id, last_completion_str, completion_notes)
    )

    # Update tasks table with last_completed_date (needed for eligibility calculation)
    cursor.execute(
        "UPDATE tasks SET last_completed_date = ? WHERE id = ?",
        (last_completion_str, task_id)
    )

    conn.commit()
    conn.close()
    print(f"✓ Added completion record with reminder notes")
    print(f"✓ Updated task with last completed date")

    # 6. Show summary
    print("\n" + "="*60)
    print("SAMPLE DATA ADDED SUCCESSFULLY!")
    print("="*60)
    print(f"\nTask Details:")
    print(f"  • Title: Annual PCP Checkup")
    print(f"  • Category: Health")
    print(f"  • Family Member: Self")
    print(f"  • Linked Knowledge: Steph's PCP - Dr. Sarah Johnson")
    print(f"  • Last Completed: {last_completion_str}")

    # Calculate eligible after date
    eligible_after = last_completion_date + timedelta(days=365)
    eligible_after_str = eligible_after.strftime('%Y-%m-%d')
    print(f"  • Eligible After: {eligible_after_str}")

    # Check if it's eligible now
    if datetime.now() >= eligible_after:
        print(f"  • Status: ✓ ELIGIBLE NOW - Ready to schedule!")
    else:
        days_until = (eligible_after - datetime.now()).days
        print(f"  • Status: ⏳ Eligible in {days_until} days")

    print(f"\nThis task should now appear in your dashboard under:")
    print(f"  • 'Needs Scheduling' section (if eligible)")
    print(f"  • Shows last completion date and reminder notes")
    print(f"\nGo to http://localhost:5000 to see it!")
    print("="*60)

if __name__ == '__main__':
    add_sample_pcp_appointment()
