#!/usr/bin/env python3
"""Upgrade database to support cloud deployment"""

import sqlite3
from pathlib import Path

DB_PATH = Path.home() / ".ai_assistant" / "database.db"

def add_cloud_features():
    conn = sqlite3.connect(str(DB_PATH))
    cursor = conn.cursor()
    
    # Add device tracking
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS devices (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            device_name TEXT,
            device_id TEXT UNIQUE,
            last_active TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users (id)
        )
    ''')
    
    # Add sync timestamps
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS sync_log (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            action TEXT,
            timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users (id)
        )
    ''')
    
    # Add user preferences for personalized experience
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS user_preferences (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER UNIQUE NOT NULL,
            preferred_name TEXT,
            greeting_style TEXT DEFAULT 'casual',
            interests TEXT,
            custom_shortcuts TEXT,
            FOREIGN KEY (user_id) REFERENCES users (id)
        )
    ''')
    
    conn.commit()
    conn.close()
    print("✅ Cloud features added!")
    print("📱 Multi-device sync ready")
    print("👤 Personalized greetings active")

add_cloud_features()
