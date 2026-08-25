"""
Activity Tracker Module for CyberUndo
-------------------------------------
Logs and retrieves file lifecycle activities and audit events in chronological order.
"""

from datetime import datetime
from my_module.database import get_db_connection, init_db

# Set of permitted event types in the CyberUndo lifecycle
VALID_EVENT_TYPES = {
    "FILE_SHARED",
    "LINK_OPENED",
    "FILE_VIEWED",
    "FILE_DOWNLOADED",
    "ACCESS_REVOKED"
}


def log_activity(
    file_id: str,
    file_name: str,
    actor: str = None,
    event_type: str = "FILE_VIEWED",
    details: str = "",
    user_id: str = None,
    timestamp: str = None,
    db_path: str = None
) -> dict:
    """
    Logs an activity event for a file to the SQLite database.
    
    Args:
        file_id (str): Unique identifier of the file.
        file_name (str): Name of the file.
        actor (str, optional): Identity (email/username/ID) of the person or system performing the action.
        event_type (str): Type of event ('FILE_SHARED', 'LINK_OPENED', 'FILE_VIEWED', 'FILE_DOWNLOADED', 'ACCESS_REVOKED').
        details (str, optional): Additional context or description about the event.
        user_id (str, optional): Alias for actor if other team members use user_id.
        timestamp (str, optional): ISO timestamp string. Defaults to current local time.
        db_path (str, optional): Custom path to database file.
        
    Returns:
        dict: The recorded activity log entry.
        
    Raises:
        ValueError: If event_type is not one of the allowed types.
    """
    # Initialize DB if not already initialized
    init_db(db_path)
    
    # Standardize actor identifier
    effective_actor = actor or user_id or "anonymous"
    
    # Standardize and validate event type
    clean_event = str(event_type).strip().upper()
    if clean_event not in VALID_EVENT_TYPES:
        raise ValueError(
            f"Invalid event_type: '{event_type}'. Must be one of: {sorted(list(VALID_EVENT_TYPES))}"
        )
    
    # Generate timestamp in ISO format (e.g. 2026-08-23T10:30:00) if not provided
    event_time = timestamp if timestamp else datetime.now().isoformat(timespec="seconds")
    
    conn = get_db_connection(db_path)
    cursor = conn.cursor()
    
    cursor.execute("""
        INSERT INTO activity_logs (file_id, file_name, actor, event_type, timestamp, details)
        VALUES (?, ?, ?, ?, ?, ?)
    """, (str(file_id), str(file_name), str(effective_actor), clean_event, event_time, str(details or "")))
    
    activity_id = cursor.lastrowid
    conn.commit()
    conn.close()
    
    return {
        "activity_id": activity_id,
        "file_id": str(file_id),
        "file_name": str(file_name),
        "actor": str(effective_actor),
        "event_type": clean_event,
        "timestamp": event_time,
        "details": str(details or "")
    }


def get_file_activity(file_id: str, db_path: str = None) -> dict:
    """
    Retrieves all logged activities for a specific file in chronological order,
    including the most recent event.
    
    Args:
        file_id (str): Unique identifier of the file.
        db_path (str, optional): Custom path to database file.
        
    Returns:
        dict: Chronological list of events with metadata and latest event pointer.
    """
    init_db(db_path)
    
    conn = get_db_connection(db_path)
    cursor = conn.cursor()
    
    # Query all activities for file_id ordered chronologically (oldest first)
    cursor.execute("""
        SELECT activity_id, file_id, file_name, actor, event_type, timestamp, details
        FROM activity_logs
        WHERE file_id = ?
        ORDER BY activity_id ASC
    """, (str(file_id),))
    
    rows = cursor.fetchall()
    conn.close()
    
    activities = []
    file_name = "Unknown"
    for row in rows:
        record = {
            "activity_id": row["activity_id"],
            "file_id": row["file_id"],
            "file_name": row["file_name"],
            "actor": row["actor"],
            "event_type": row["event_type"],
            "timestamp": row["timestamp"],
            "details": row["details"]
        }
        activities.append(record)
        file_name = row["file_name"]
        
    latest_event = activities[-1] if activities else None
    
    return {
        "file_id": str(file_id),
        "file_name": file_name if activities else "",
        "total_events": len(activities),
        "latest_event": latest_event,
        "activities": activities
    }
