"""
Database Module for CyberUndo Activity Tracking
------------------------------------------------
Provides SQLite database connection management and schema initialization
for recording and retrieving file activity events.
"""

import sqlite3
import os

# Default database file path (located in the same directory as this file)
DEFAULT_DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "cyberundo.db")


def get_db_connection(db_path=None):
    """
    Creates and returns a connection to the SQLite database.
    
    Args:
        db_path (str, optional): Custom path to the SQLite database file.
                                 Defaults to DEFAULT_DB_PATH.
                                 
    Returns:
        sqlite3.Connection: SQLite connection object configured with Row factory
                            so query results can be accessed like dictionaries.
    """
    path = db_path if db_path is not None else DEFAULT_DB_PATH
    conn = sqlite3.connect(path, check_same_thread=False)
    conn.row_factory = sqlite3.Row  # Enables column access by name
    return conn


def init_db(db_path=None):
    """
    Initializes the database schema if it doesn't already exist.
    Creates the 'activity_logs' table for tracking file lifecycle events.
    
    Args:
        db_path (str, optional): Custom path to the SQLite database file.
    """
    conn = get_db_connection(db_path)
    cursor = conn.cursor()
    
    # Create activity_logs table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS activity_logs (
            activity_id INTEGER PRIMARY KEY AUTOINCREMENT,
            file_id TEXT NOT NULL,
            file_name TEXT NOT NULL,
            actor TEXT NOT NULL,
            event_type TEXT NOT NULL,
            timestamp TEXT NOT NULL,
            details TEXT
        )
    """)
    
    # Index file_id for faster chronological history retrieval
    cursor.execute("""
        CREATE INDEX IF NOT EXISTS idx_file_id ON activity_logs (file_id)
    """)
    
    conn.commit()
    conn.close()


# Automatically initialize the database table when module is imported
init_db()
