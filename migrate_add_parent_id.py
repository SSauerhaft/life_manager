#!/usr/bin/env python3
"""
Migration script to add parent_id column to knowledge_items table.
This allows hierarchical relationships between knowledge items.
"""

import sqlite3

def migrate():
    """Add parent_id column to knowledge_items table."""
    conn = sqlite3.connect('life_manager.db')
    cursor = conn.cursor()

    try:
        # Check if column already exists
        cursor.execute("PRAGMA table_info(knowledge_items)")
        columns = [column[1] for column in cursor.fetchall()]

        if 'parent_id' not in columns:
            print("Adding parent_id column to knowledge_items table...")
            cursor.execute("""
                ALTER TABLE knowledge_items
                ADD COLUMN parent_id INTEGER REFERENCES knowledge_items(id)
            """)
            conn.commit()
            print("✓ Successfully added parent_id column!")
        else:
            print("✓ parent_id column already exists, no migration needed.")

    except Exception as e:
        print(f"✗ Error during migration: {e}")
        conn.rollback()
    finally:
        conn.close()

if __name__ == '__main__':
    migrate()
