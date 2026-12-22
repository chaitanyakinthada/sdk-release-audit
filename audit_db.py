
import sqlite3
import json

from pathlib import Path
from datetime import datetime, timezone
from contextlib import closing


DB_PATH = Path(__file__).resolve().parent / "sdkguard.db"


# Create the database table
def init_db():

    with closing(sqlite3.connect(DB_PATH)) as conn:

        with conn:

            conn.execute("""
                CREATE TABLE IF NOT EXISTS audits (
                    audit_id TEXT PRIMARY KEY,
                    sdk_name TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    total_snippets INTEGER,
                    valid INTEGER,
                    discrepancies INTEGER,
                    human_review INTEGER,
                    report TEXT NOT NULL
                )
            """)


# Save a completed audit
def save_audit(audit_id, report):

    summary = report["summary"]

    created_at = datetime.now(timezone.utc).isoformat()

    with closing(sqlite3.connect(DB_PATH)) as conn:

        with conn:

            conn.execute("""
                INSERT INTO audits (
                    audit_id,
                    sdk_name,
                    created_at,
                    total_snippets,
                    valid,
                    discrepancies,
                    human_review,
                    report
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                audit_id,
                report["sdk_name"],
                created_at,
                summary["total_snippets"],
                summary["valid"],
                summary["discrepancies"],
                summary["human_review"],
                json.dumps(report)
            ))


# Retrieve audit history
def list_audits():

    with closing(sqlite3.connect(DB_PATH)) as conn:

        conn.row_factory = sqlite3.Row

        rows = conn.execute("""
            SELECT
                audit_id,
                sdk_name,
                created_at,
                total_snippets,
                valid,
                discrepancies,
                human_review
            FROM audits
            ORDER BY created_at DESC
        """).fetchall()

        return [dict(row) for row in rows]


# Retrieve an individual audit
def get_audit(audit_id):

    with closing(sqlite3.connect(DB_PATH)) as conn:

        conn.row_factory = sqlite3.Row

        row = conn.execute("""
            SELECT audit_id, report
            FROM audits
            WHERE audit_id = ?
        """, (audit_id,)).fetchone()

        if row is None:
            return None

        return {
            "audit_id": row["audit_id"],
            "status": "completed",
            "report": json.loads(row["report"])
        }


if __name__ == "__main__":

    init_db()

    print("SDKGuard database initialized!")
