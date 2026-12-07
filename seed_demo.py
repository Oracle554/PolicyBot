"""Fill missing Urban Threads demo policies while preserving existing rows."""
import json
from contextlib import closing

import database

SAMPLE = {
    "returns": {"return_window_days": 30, "receipt_required": True},
    "return_conditions": {"unused_only": True, "final_sale_excluded": True},
    "refund": {"method": "Original payment method"},
    "shipping": {"estimate": "3–5 business days"},
    "hours": {"schedule": "Mon–Sat 10 AM–7 PM"},
}


def seed():
    with closing(database.connect_db()) as db, db:
        db.execute("BEGIN IMMEDIATE")
        ids = db.execute("SELECT business_id FROM businesses WHERE name = ?", ("Urban Threads",)).fetchall()
        if len(ids) != 1:
            raise ValueError("Expected exactly one Urban Threads demo business.")
        for topic, settings in SAMPLE.items():
            db.execute("""
                INSERT INTO policies (business_id, policy_type, settings)
                SELECT ?, ?, ? WHERE NOT EXISTS (
                    SELECT 1 FROM policies WHERE business_id = ? AND policy_type = ?
                )
            """, (ids[0][0], topic, json.dumps(settings), ids[0][0], topic))
        return db.total_changes


if __name__ == "__main__":
    print(f"Added {seed()} demo policy rows.")
