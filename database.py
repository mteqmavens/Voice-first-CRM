#!/usr/bin/env python3
"""
Database operations for Voice-first CRM
Handles SQLite CRUD operations for leads
"""

import sqlite3
import streamlit as st
from typing import List, Dict, Optional, Tuple
from datetime import datetime

class CRMDatabase:
    def __init__(self, db_path: str = "crm.db"):
        """Initialize CRM database connection"""
        self.db_path = db_path
    
    def get_connection(self):
        """Get database connection"""
        try:
            conn = sqlite3.connect(self.db_path)
            conn.row_factory = sqlite3.Row  # Enable column access by name
            return conn
        except Exception as e:
            st.error(f"Database connection error: {e}")
            return None
    
    def get_all_leads(self) -> List[Dict]:
        """Get all leads from database"""
        conn = self.get_connection()
        if not conn:
            return []
        
        try:
            cursor = conn.cursor()
            cursor.execute('''
                SELECT id, name, status, notes, created_at, updated_at
                FROM leads
                ORDER BY updated_at DESC
            ''')
            
            leads = []
            for row in cursor.fetchall():
                leads.append(dict(row))
            
            return leads
            
        except Exception as e:
            st.error(f"Error fetching leads: {e}")
            return []
        finally:
            conn.close()
    
    def get_lead_by_name(self, name: str) -> Optional[Dict]:
        """Get lead by name (case-insensitive)"""
        conn = self.get_connection()
        if not conn:
            return None
        
        try:
            cursor = conn.cursor()
            cursor.execute('''
                SELECT id, name, status, notes, created_at, updated_at
                FROM leads
                WHERE LOWER(name) = LOWER(?)
            ''', (name,))
            
            row = cursor.fetchone()
            return dict(row) if row else None
            
        except Exception as e:
            st.error(f"Error fetching lead by name: {e}")
            return None
        finally:
            conn.close()
    
    def update_lead_status(self, lead_name: str, new_status: str) -> Tuple[bool, str]:
        """Update lead status"""
        conn = self.get_connection()
        if not conn:
            return False, "Database connection failed"
        
        try:
            cursor = conn.cursor()
            cursor.execute('''
                UPDATE leads
                SET status = ?, updated_at = CURRENT_TIMESTAMP
                WHERE LOWER(name) = LOWER(?)
            ''', (new_status, lead_name))
            
            if cursor.rowcount == 0:
                return False, f"No lead found with name: {lead_name}"
            
            conn.commit()
            return True, f"Successfully updated {lead_name} status to {new_status}"
            
        except Exception as e:
            conn.rollback()
            return False, f"Error updating status: {e}"
        finally:
            conn.close()
    
    def add_lead_note(self, lead_name: str, note: str) -> Tuple[bool, str]:
        """Add note to lead (append to existing notes)"""
        conn = self.get_connection()
        if not conn:
            return False, "Database connection failed"
        
        try:
            cursor = conn.cursor()
            
            # Get existing notes
            cursor.execute('''
                SELECT notes FROM leads WHERE LOWER(name) = LOWER(?)
            ''', (lead_name,))
            
            row = cursor.fetchone()
            if not row:
                return False, f"No lead found with name: {lead_name}"
            
            existing_notes = row['notes'] or ""
            timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            
            # Append new note with timestamp
            if existing_notes:
                new_notes = f"{existing_notes}\n\n[{timestamp}] {note}"
            else:
                new_notes = f"[{timestamp}] {note}"
            
            # Update notes
            cursor.execute('''
                UPDATE leads
                SET notes = ?, updated_at = CURRENT_TIMESTAMP
                WHERE LOWER(name) = LOWER(?)
            ''', (new_notes, lead_name))
            
            conn.commit()
            return True, f"Successfully added note to {lead_name}"
            
        except Exception as e:
            conn.rollback()
            return False, f"Error adding note: {e}"
        finally:
            conn.close()
    
    def update_lead_status_and_note(self, lead_name: str, new_status: str, note: str) -> Tuple[bool, str]:
        """Update both status and add note to lead"""
        conn = self.get_connection()
        if not conn:
            return False, "Database connection failed"
        
        try:
            cursor = conn.cursor()
            
            # Check if lead exists
            cursor.execute('''
                SELECT notes FROM leads WHERE LOWER(name) = LOWER(?)
            ''', (lead_name,))
            
            row = cursor.fetchone()
            if not row:
                return False, f"No lead found with name: {lead_name}"
            
            existing_notes = row['notes'] or ""
            timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            
            # Append new note with timestamp
            if existing_notes:
                new_notes = f"{existing_notes}\n\n[{timestamp}] {note}"
            else:
                new_notes = f"[{timestamp}] {note}"
            
            # Update both status and notes
            cursor.execute('''
                UPDATE leads
                SET status = ?, notes = ?, updated_at = CURRENT_TIMESTAMP
                WHERE LOWER(name) = LOWER(?)
            ''', (new_status, new_notes, lead_name))
            
            conn.commit()
            return True, f"Successfully updated {lead_name} status to {new_status} and added note"
            
        except Exception as e:
            conn.rollback()
            return False, f"Error updating status and note: {e}"
        finally:
            conn.close()
    
    def search_leads(self, query: str) -> List[Dict]:
        """Search leads by name, status, or notes"""
        conn = self.get_connection()
        if not conn:
            return []
        
        try:
            cursor = conn.cursor()
            search_term = f"%{query.lower()}%"
            
            cursor.execute('''
                SELECT id, name, status, notes, created_at, updated_at
                FROM leads
                WHERE LOWER(name) LIKE ? OR LOWER(status) LIKE ? OR LOWER(notes) LIKE ?
                ORDER BY updated_at DESC
            ''', (search_term, search_term, search_term))
            
            leads = []
            for row in cursor.fetchall():
                leads.append(dict(row))
            
            return leads
            
        except Exception as e:
            st.error(f"Error searching leads: {e}")
            return []
        finally:
            conn.close()
    
    def get_lead_count_by_status(self) -> Dict[str, int]:
        """Get count of leads by status"""
        conn = self.get_connection()
        if not conn:
            return {}
        
        try:
            cursor = conn.cursor()
            cursor.execute('''
                SELECT status, COUNT(*) as count
                FROM leads
                GROUP BY status
                ORDER BY count DESC
            ''')
            
            status_counts = {}
            for row in cursor.fetchall():
                status_counts[row['status']] = row['count']
            
            return status_counts
            
        except Exception as e:
            st.error(f"Error getting status counts: {e}")
            return {}
        finally:
            conn.close()
