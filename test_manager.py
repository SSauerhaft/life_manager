from life_manager import LifeManager
from datetime import datetime, timedelta
import os

# Clean up old test database if it exists
if os.path.exists("test_life_manager.db"):
    os.remove("test_life_manager.db")

# Initialize with test database
manager = LifeManager(db_path="test_life_manager.db")

# Add some categories
home_cat = manager.add_category("Home Maintenance", "task")
health_cat = manager.add_category("Health", "task")
reference_cat = manager.add_category("Home Reference", "knowledge")

# Add some tasks
manager.add_task(
    title="Change HVAC filter",
    description="Replace 16x25x1 filter",
    category_id=home_cat,
    recurrence="every_3_months",
    next_due_date=datetime.now() + timedelta(days=5),
    lead_time_days=3
)

manager.add_task(
    title="Schedule dentist checkup",
    description="6-month cleaning",
    category_id=health_cat,
    recurrence="every_6_months",
    next_due_date=datetime.now() + timedelta(days=10)
)

manager.add_task(
    title="Winterize outdoor faucets",
    description="Disconnect hoses and drain lines",
    category_id=home_cat,
    recurrence="yearly",
    is_weather_triggered=True,
    weather_condition="freeze",
    priority="high"
)

# Add some knowledge
manager.add_knowledge(
    title="Living Room Paint",
    content="Benjamin Moore 'Classic Gray' #1548, Eggshell finish",
    category_id=reference_cat,
    location="Living Room",
    tags=["paint", "living room"]
)

manager.add_knowledge(
    title="Kitchen Ceiling Light Bulbs",
    content="60W equivalent LED, Soft White (2700K), Standard A19 base",
    category_id=reference_cat,
    location="Kitchen",
    tags=["lightbulb", "kitchen", "ceiling"]
)

# Add an expense
manager.add_expense(
    title="Electric Bill",
    amount=145.50,
    category="utility",
    due_date=datetime(2026, 1, 15),
    paid_date=datetime(2026, 1, 14)
)

# Query some data
print("=== UPCOMING TASKS ===")
upcoming = manager.get_upcoming_tasks(days_ahead=30)
for task in upcoming:
    print(f"- {task['title']} (Due: {task['next_due_date']}, Priority: {task['priority']})")

print("\n=== SEARCH KNOWLEDGE: paint ===")
paint_info = manager.search_knowledge("paint")
for item in paint_info:
    print(f"- {item['title']}: {item['content']}")

print("\n=== RECENT ELECTRIC BILLS ===")
electric = manager.get_expenses_by_category("utility", months_back=6)
for expense in electric:
    print(f"- {expense['due_date']}: ${expense['amount']}")