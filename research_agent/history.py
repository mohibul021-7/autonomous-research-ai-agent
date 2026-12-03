
import sqlite3
import json
from datetime import datetime
from pathlib import Path


# Database location: main project directory
DATABASE = (
    Path(__file__).resolve().parent.parent
    / "research_history.db"
)


# ----------------------------------
# 1. INITIALIZE DATABASE
# ----------------------------------

def initialize_database():

    connection = sqlite3.connect(DATABASE)
    cursor = connection.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS research_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            topic TEXT NOT NULL,
            created_at TEXT NOT NULL,
            report TEXT NOT NULL
        )
    """)

    connection.commit()
    connection.close()


# ----------------------------------
# 2. SAVE RESEARCH REPORT
# ----------------------------------

def save_research(result):

    initialize_database()

    report = result["report"]

    # Convert Pydantic report into JSON
    report_data = json.dumps(
        report.model_dump(),
        ensure_ascii=False
    )

    connection = sqlite3.connect(DATABASE)
    cursor = connection.cursor()

    cursor.execute("""
        INSERT INTO research_history
        (topic, created_at, report)
        VALUES (?, ?, ?)
    """, (
        result["topic"],
        datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        report_data
    ))

    connection.commit()
    connection.close()


# ----------------------------------
# 3. GET PREVIOUS RESEARCH
# ----------------------------------

def get_research_history():

    initialize_database()

    connection = sqlite3.connect(DATABASE)
    cursor = connection.cursor()

    cursor.execute("""
        SELECT id, topic, created_at
        FROM research_history
        ORDER BY id DESC
    """)

    history = cursor.fetchall()

    connection.close()

    return history


# ----------------------------------
# 4. GET A SAVED REPORT
# ----------------------------------

def get_saved_report(record_id):

    connection = sqlite3.connect(DATABASE)
    cursor = connection.cursor()

    cursor.execute("""
        SELECT report
        FROM research_history
        WHERE id = ?
    """, (record_id,))

    record = cursor.fetchone()

    connection.close()

    if record:
        return json.loads(record[0])

    return None

