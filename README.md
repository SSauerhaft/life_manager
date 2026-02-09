# Life Manager

A mobile-friendly web application for managing all the "life stuff" that people need to track every day: tasks, reminders, home maintenance, bills, appointments, and reference information.

## Features

### 📋 Task Management
- **Recurring Tasks**: Set up tasks that repeat (daily, weekly, monthly, quarterly, yearly, or custom intervals)
- **One-time Tasks**: Track one-off tasks and to-dos
- **Smart Reminders**: Set lead time for advance notifications
- **Priority Levels**: Low, medium, high, and critical priorities
- **Weather Triggers**: Tasks that activate based on weather conditions (e.g., winterize pipes when freezing)
- **Categories**: Organize tasks by category (Home Maintenance, Health, Financial, etc.)
- **Completion History**: Track when tasks were completed with optional notes

### 📚 Knowledge Base
- Store reference information you need to remember
- Examples: lightbulb types, paint colors, HVAC filter sizes, warranty info, model numbers
- Search by title, content, location, or tags
- Organize by location (Living Room, Kitchen, etc.)
- Tag items for easy discovery

### 💰 Expense Tracking
- Track recurring bills and expenses
- Categories: Utility, Insurance, Tax, Subscriptions, etc.
- Mark as paid/unpaid
- Compare expenses over time
- Month-over-month analysis
- Identify trends and anomalies

### 📱 Mobile-Optimized
- Responsive design that works great on phones
- Access from anywhere on your home network
- Touch-friendly interface
- Quick actions for common tasks

## Installation & Setup

### Prerequisites
- Python 3.8 or higher
- pip (Python package manager)

### Step 1: Clone or Download the Project
```bash
cd /Users/stephaniesauerhaft/Repos/life_manager
```

### Step 2: Create a Virtual Environment (Recommended)
```bash
python3 -m venv venv
source venv/bin/activate  # On Mac/Linux
# or
venv\Scripts\activate  # On Windows
```

### Step 3: Install Dependencies
```bash
pip install -r requirements.txt
```

The required packages are:
- **Flask**: Web framework for building the UI
- **python-dateutil**: Advanced date handling for recurring tasks

### Step 4: Initialize the Database
The database will be created automatically when you first run the application. It uses SQLite, which is file-based and requires no separate database server.

### Step 5: Run the Application
```bash
python app.py
```

You should see output like:
```
 * Serving Flask app 'app'
 * Debug mode: on
 * Running on http://0.0.0.0:5000
 * Running on http://192.168.1.xxx:5000
```

### Step 6: Access from Your Phone

#### Option A: Access on the Same Device
Open a web browser and go to:
```
http://localhost:5000
```

#### Option B: Access from Your Phone (Same Network)
1. Find your computer's local IP address:
   - **Mac**: System Preferences → Network, or run `ifconfig` in terminal
   - **Windows**: Settings → Network, or run `ipconfig` in command prompt
   - Look for something like `192.168.1.xxx`

2. On your phone, open a web browser and go to:
   ```
   http://192.168.1.xxx:5000
   ```
   (Replace `xxx` with your computer's IP address)

3. **Important**: Your phone must be on the same WiFi network as your computer!

## Project Structure

```
life_manager/
├── app.py                      # Flask web application (main server)
├── life_manager.py             # Core business logic and database operations
├── schema.sql                  # Database schema definition
├── requirements.txt            # Python dependencies
├── README.md                   # This file
├── test_manager.py             # Test script with example data
├── templates/                  # HTML templates (Jinja2)
│   ├── base.html              # Base template with navigation
│   ├── dashboard.html         # Dashboard/home page
│   ├── tasks.html             # All tasks list
│   ├── add_task.html          # Add new task form
│   ├── task_detail.html       # Task detail view with history
│   ├── knowledge.html         # Knowledge base list/search
│   ├── add_knowledge.html     # Add knowledge item form
│   ├── knowledge_detail.html  # Knowledge item detail view
│   ├── expenses.html          # Expenses list
│   ├── add_expense.html       # Add expense form
│   ├── expense_comparison.html # Compare expenses over time
│   └── categories.html        # Manage categories
├── static/                     # Static files (CSS, JS, images)
│   └── style.css              # Mobile-responsive stylesheet
└── life_manager.db            # SQLite database (created automatically)
```

## Usage Guide

### Dashboard
The dashboard shows:
- **Overdue tasks** that need immediate attention
- **Upcoming tasks** (next 30 days)
- **Recent expenses** (last 3 months)
- **Quick search** for knowledge base

### Adding a Task
1. Click "Add Task" from the dashboard or tasks page
2. Fill in the form:
   - **Title**: Short description (e.g., "Change HVAC filter")
   - **Description**: Additional details (e.g., "16x25x1 filter, basement")
   - **Category**: Optional organization (create categories first)
   - **Recurrence**: How often it repeats (one-time, monthly, yearly, etc.)
   - **Due Date**: When it should be completed
   - **Priority**: Low, medium, high, or critical
   - **Lead Time**: Days before due date to show reminders (default: 7)
   - **Weather Trigger**: Optional weather-based activation
3. Click "Create Task"

### Completing a Task
- Click the ✓ button next to any task
- For recurring tasks, the next due date is calculated automatically
- Add optional notes about the completion
- View completion history in the task detail page

### Knowledge Base
**Examples of what to store:**
- Lightbulb types (60W LED, A19 base, soft white)
- Paint colors (Benjamin Moore Classic Gray #1548)
- HVAC filter size (16x25x1)
- WiFi password, router location
- Where the water shutoff valve is
- Appliance model numbers and purchase dates
- Contractor contact information

**How to use:**
1. Click "Add Knowledge Item"
2. Enter title, content, location, and tags
3. Search anytime using the search bar

### Tracking Expenses
1. Click "Add Expense"
2. Enter details:
   - Title (e.g., "Electric Bill - January")
   - Amount
   - Category (Utility, Insurance, Tax, etc.)
   - Due date and paid date
   - Optional notes
3. View all expenses or compare by category

### Comparing Expenses
- Go to Expenses → "View month-over-month trends"
- Select category and time range
- See average, highest, lowest
- Identify unusual bills (>10% above/below average)
- Track if bills are increasing or decreasing

## Database Schema

The application uses SQLite with the following tables:

### Categories
- Organize tasks and knowledge items
- Types: task, knowledge, or both
- Supports hierarchical categories (parent_id)

### Tasks
- Title, description, category
- Recurrence rules (one-time, weekly, monthly, etc.)
- Due dates and completion tracking
- Priority levels
- Weather triggers
- Lead time for reminders

### Task Completions
- History of when tasks were completed
- Optional notes for each completion
- Used to calculate next due date for recurring tasks

### Knowledge Items
- Title, content, category
- Location (e.g., Living Room, Kitchen)
- Tags for searching
- Timestamps for created/updated dates

### Expenses
- Title, amount, category
- Due date and paid date
- Optional notes
- Used for tracking and comparison

## Advanced Features

### Recurring Tasks
The application supports various recurrence patterns:
- **One-time**: Task happens once and is done
- **Weekly**: Repeats every 7 days
- **Monthly**: Repeats every month
- **Quarterly**: Every 3 months
- **Every 6 months**: Twice per year
- **Yearly**: Once per year
- **Custom**: Use format like "every_4_months" for custom intervals

When you complete a recurring task, the next due date is automatically calculated.

### Weather-Triggered Tasks
Some tasks should only happen when certain weather conditions occur:
- **Freeze Warning**: Winterize pipes, drain outdoor faucets
- **Heat Warning**: Check A/C, water plants more frequently
- **Storm Warning**: Secure outdoor items
- **Snow**: Prep snow blower, salt walkways
- **Heavy Rain**: Check gutters, sump pump

These tasks appear when conditions are met (feature requires weather API integration).

### Categories
Create categories to organize your tasks and knowledge:
- **Home Maintenance** (tasks): HVAC, plumbing, lawn care
- **Health** (tasks): Doctor appointments, prescriptions
- **Financial** (both): Tax deadlines, account info
- **Home Reference** (knowledge): Paint, bulbs, filters
- **Pet Care** (tasks): Vet appointments, vaccinations

## Deployment Options

### Option 1: Run on Your Home Computer (Simplest)
**Pros**: Free, keeps data local, no ongoing costs
**Cons**: Computer must be running, only accessible on home network

Just follow the installation steps above!

### Option 2: Deploy to Cloud (Most Flexible)
Deploy to a cloud service for access from anywhere:

#### Railway (Recommended - Free Tier Available)
1. Create account at [railway.app](https://railway.app)
2. Install Railway CLI: `npm install -g @railway/cli`
3. Login: `railway login`
4. Initialize: `railway init`
5. Deploy: `railway up`
6. Add domain in Railway dashboard

#### Render (Free Tier)
1. Create account at [render.com](https://render.com)
2. Create new Web Service
3. Connect GitHub repo
4. Set build command: `pip install -r requirements.txt`
5. Set start command: `gunicorn app:app` (requires adding gunicorn to requirements.txt)

#### DigitalOcean App Platform ($5/month)
1. Create account at [digitalocean.com](https://digitalocean.com)
2. Create new App
3. Connect GitHub repo
4. Deploy with default settings

**Security Note**: For cloud deployment, add authentication! The app currently has no login system.

### Option 3: Raspberry Pi (Best of Both Worlds)
Run 24/7 on a low-power device at home:
1. Install Raspberry Pi OS
2. Follow installation steps above
3. Set up SSH for remote management
4. Use Tailscale or ngrok for secure remote access
5. Total cost: ~$35-75 one-time

## Troubleshooting

### Can't Access from Phone
1. **Check WiFi**: Phone and computer must be on same network
2. **Check Firewall**: Allow port 5000 in your firewall settings
3. **Find IP Address**: Use `ifconfig` (Mac) or `ipconfig` (Windows)
4. **Try Different Browser**: Some browsers cache aggressively

### Database Errors
- Delete `life_manager.db` and restart app to rebuild
- Check file permissions (must be writable)
- Don't edit the database file while app is running

### App Won't Start
- Make sure virtual environment is activated
- Run `pip install -r requirements.txt` again
- Check Python version: `python --version` (need 3.8+)
- Look for error messages in the terminal

### Port 5000 Already in Use
Change the port in `app.py`:
```python
app.run(host='0.0.0.0', port=8080, debug=True)  # Use 8080 instead
```

## Future Enhancements

### AI Integration (Coming Soon!)
Add natural language queries:
- "When did I last change the HVAC filter?"
- "What lightbulbs do I need for the kitchen?"
- "How does this month's electric bill compare to last month?"
- "Remind me to schedule my annual checkup"

### Weather API Integration
- Automatic triggering of weather-based tasks
- Integration with OpenWeather or Weather.gov
- Local weather alerts

### Notifications
- Email or SMS reminders for upcoming tasks
- Daily digest of what's due
- Configurable notification preferences

### Calendar Integration
- Sync with Google Calendar or Apple Calendar
- iCal export
- Calendar view of tasks

### Mobile App
- Native iOS/Android apps
- Push notifications
- Offline support

### Photos & Attachments
- Attach photos to knowledge items (e.g., paint swatch)
- Store receipts and warranty documents
- Before/after photos for maintenance tasks

## Contributing

This is a personal project, but suggestions and improvements are welcome!

## License

MIT License - Feel free to use and modify for your own needs.

## Support

For questions or issues:
1. Check the Troubleshooting section above
2. Review error messages in the terminal
3. Make sure all dependencies are installed
4. Try deleting the database and starting fresh

## Credits

Built with:
- [Flask](https://flask.palletsprojects.com/) - Web framework
- [SQLite](https://www.sqlite.org/) - Database
- [python-dateutil](https://dateutil.readthedocs.io/) - Date handling

Enjoy managing your life! 🎉
