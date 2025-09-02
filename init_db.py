#!/usr/bin/env python3
"""
Database initialization script for Voice-first CRM
Creates SQLite database with leads table and sample data
"""

import sqlite3
import os

def init_database():
    """Initialize the CRM database with schema and sample data"""
    
    # Remove existing database if it exists
    if os.path.exists('crm.db'):
        os.remove('crm.db')
        print("Removed existing crm.db")
    
    # Create new database
    conn = sqlite3.connect('crm.db')
    cursor = conn.cursor()
    
    # Create leads table
    cursor.execute('''
        CREATE TABLE leads (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            status TEXT DEFAULT 'New',
            notes TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # Insert sample leads
    sample_leads = [
        ('John Smith', 'New', 'Interested in enterprise solution'),
        ('Sarah Johnson', 'Qualified', 'Budget approved, technical review scheduled'),
        ('Mike Chen', 'Proposal', 'Sent proposal, waiting for response'),
        ('Lisa Rodriguez', 'Negotiation', 'Final contract terms discussion'),
        ('David Kim', 'Closed Won', 'Deal closed for $50K'),
        ('Emma Wilson', 'New', 'Reached out via LinkedIn'),
        ('Alex Thompson', 'Qualified', 'Demo completed, very interested'),
        ('Maria Garcia', 'Proposal', 'Custom solution proposal in progress')
    ]
    
    cursor.executemany('''
        INSERT INTO leads (name, status, notes) VALUES (?, ?, ?)
    ''', sample_leads)
    
    # Commit changes and close connection
    conn.commit()
    conn.close()
    
    print("Database initialized successfully!")
    print(f"Created {len(sample_leads)} sample leads")
    print("Database file: crm.db")

if __name__ == "__main__":
    init_database()
