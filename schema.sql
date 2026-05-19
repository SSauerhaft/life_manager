-- Units (for property management)
CREATE TABLE IF NOT EXISTS units (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE,  -- e.g., "Unit 3A", "Building B", "Common Area"
    address TEXT,
    notes TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Family members (for personal/health tasks)
CREATE TABLE IF NOT EXISTS family_members (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE,  -- e.g., "Self", "John", "Sarah", "Rex (Dog)"
    relationship TEXT,  -- e.g., "Self", "Spouse", "Child", "Pet"
    notes TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Categories for organizing tasks and knowledge
CREATE TABLE IF NOT EXISTS categories (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    type TEXT NOT NULL CHECK(type IN ('task', 'knowledge', 'both')),
    parent_id INTEGER,
    FOREIGN KEY (parent_id) REFERENCES categories(id)
);

-- Recurring and one-time tasks
CREATE TABLE IF NOT EXISTS tasks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    description TEXT,
    category_id INTEGER,
    unit_id INTEGER,  -- For property-related tasks
    family_member_id INTEGER,  -- For personal/health tasks
    recurrence_rule TEXT,  -- 'yearly', 'monthly', 'quarterly', 'one-time', or rrule format
    lead_time_days INTEGER DEFAULT 7,  -- How many days before to remind
    last_completed_date DATE,
    next_due_date DATE,
    is_weather_triggered BOOLEAN DEFAULT 0,
    weather_condition TEXT,  -- 'freeze', 'heat', 'storm', etc.
    priority TEXT CHECK(priority IN ('low', 'medium', 'high', 'critical')) DEFAULT 'medium',
    -- Once-a-year task fields
    is_once_a_year BOOLEAN DEFAULT 0,  -- Flag for annual reminder tasks
    scheduled_date DATE,  -- When the appointment/task is scheduled for
    scheduled_time TEXT,  -- Time of the appointment (e.g., "10:30 AM")
    last_completed_year INTEGER,  -- Track which year it was last completed
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (category_id) REFERENCES categories(id),
    FOREIGN KEY (unit_id) REFERENCES units(id),
    FOREIGN KEY (family_member_id) REFERENCES family_members(id)
);

-- Static reference information
CREATE TABLE IF NOT EXISTS knowledge_items (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    category_id INTEGER,
    parent_id INTEGER,  -- For parent-child relationships (e.g., "Refrigerator" -> "Water Filter")
    unit_id INTEGER,  -- For property-specific knowledge (e.g., "Unit 1 Water Filter Type")
    family_member_id INTEGER,  -- For person-specific knowledge (e.g., "John's Allergies")
    content TEXT,
    location TEXT,  -- e.g., "Living Room", "Kitchen", etc.
    tags TEXT,  -- comma-separated for easy searching
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (category_id) REFERENCES categories(id),
    FOREIGN KEY (parent_id) REFERENCES knowledge_items(id),
    FOREIGN KEY (unit_id) REFERENCES units(id),
    FOREIGN KEY (family_member_id) REFERENCES family_members(id)
);

-- Track when tasks are completed
CREATE TABLE IF NOT EXISTS task_completions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    task_id INTEGER NOT NULL,
    completed_date DATE NOT NULL,
    notes TEXT,
    FOREIGN KEY (task_id) REFERENCES tasks(id)
);

-- Junction table to link tasks with relevant knowledge items
-- Allows each task to reference multiple knowledge items (e.g., filter specs, vendor info)
-- and each knowledge item can be referenced by multiple tasks
CREATE TABLE IF NOT EXISTS task_knowledge_links (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    task_id INTEGER NOT NULL,
    knowledge_item_id INTEGER NOT NULL,
    notes TEXT,  -- Optional context about why this knowledge is linked
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (task_id) REFERENCES tasks(id) ON DELETE CASCADE,
    FOREIGN KEY (knowledge_item_id) REFERENCES knowledge_items(id) ON DELETE CASCADE,
    UNIQUE(task_id, knowledge_item_id)  -- Prevent duplicate links
);

-- Junction table for many-to-many: tasks to units
CREATE TABLE IF NOT EXISTS task_unit_links (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    task_id INTEGER NOT NULL,
    unit_id INTEGER NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (task_id) REFERENCES tasks(id) ON DELETE CASCADE,
    FOREIGN KEY (unit_id) REFERENCES units(id) ON DELETE CASCADE,
    UNIQUE(task_id, unit_id)  -- Prevent duplicate links
);

-- Junction table for many-to-many: tasks to family members
CREATE TABLE IF NOT EXISTS task_family_member_links (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    task_id INTEGER NOT NULL,
    family_member_id INTEGER NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (task_id) REFERENCES tasks(id) ON DELETE CASCADE,
    FOREIGN KEY (family_member_id) REFERENCES family_members(id) ON DELETE CASCADE,
    UNIQUE(task_id, family_member_id)  -- Prevent duplicate links
);

-- Junction table for many-to-many: knowledge items to units
CREATE TABLE IF NOT EXISTS knowledge_unit_links (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    knowledge_item_id INTEGER NOT NULL,
    unit_id INTEGER NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (knowledge_item_id) REFERENCES knowledge_items(id) ON DELETE CASCADE,
    FOREIGN KEY (unit_id) REFERENCES units(id) ON DELETE CASCADE,
    UNIQUE(knowledge_item_id, unit_id)  -- Prevent duplicate links
);

-- Junction table for many-to-many: knowledge items to family members
CREATE TABLE IF NOT EXISTS knowledge_family_member_links (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    knowledge_item_id INTEGER NOT NULL,
    family_member_id INTEGER NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (knowledge_item_id) REFERENCES knowledge_items(id) ON DELETE CASCADE,
    FOREIGN KEY (family_member_id) REFERENCES family_members(id) ON DELETE CASCADE,
    UNIQUE(knowledge_item_id, family_member_id)  -- Prevent duplicate links
);

-- Track recurring expenses/bills
CREATE TABLE IF NOT EXISTS expenses (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    category TEXT,  -- 'utility', 'tax', 'insurance', etc.
    unit_id INTEGER,  -- Track expenses per property unit
    amount DECIMAL(10,2),
    due_date DATE,
    paid_date DATE,
    notes TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (unit_id) REFERENCES units(id)
);