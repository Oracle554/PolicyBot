import json
import sqlite3

DATABASE = "policybot.db"


def connect_db():
    connection = sqlite3.connect(DATABASE)
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def create_businesses_table():
    connection = connect_db()

    connection.execute("""
        CREATE TABLE IF NOT EXISTS businesses (
            business_id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            description TEXT
        )
    """)

    connection.commit()
    connection.close()

    print("Businesses table created successfully!")


def add_business(name, description):
    connection = connect_db()

    connection.execute("""
        INSERT INTO businesses (name, description)
        VALUES (?, ?)
    """, (name, description))

    connection.commit()
    connection.close()

    print(f"Added business: {name}")

def get_businesses():
    connection = connect_db()

    cursor = connection.execute("""
        SELECT business_id, name, description
        FROM businesses
        ORDER BY business_id
    """)

    businesses = cursor.fetchall()
    connection.close()
    return businesses

def create_policies_table():
    connection = connect_db()

    connection.execute("""
        CREATE TABLE IF NOT EXISTS policies (
            policy_id INTEGER PRIMARY KEY AUTOINCREMENT,
            business_id INTEGER NOT NULL,
            policy_type TEXT NOT NULL,
            settings TEXT NOT NULL,
            FOREIGN KEY (business_id) REFERENCES businesses (business_id)
        )
    """)

    connection.commit()
    connection.close()
    print("Policies table created successfully!")

def add_policy(business_id, policy_type, settings):
    settings_json = json.dumps(settings)
    connection = connect_db()

    try:
        connection.execute("""
            INSERT INTO policies (business_id, policy_type, settings)
            VALUES (?, ?, ?)
        """, (business_id, policy_type, settings_json))
        connection.commit()
    finally:
        connection.close()

    print(f"Added {policy_type} policy for business {business_id}")

def get_policies(business_id):
        connection = connect_db()

        try:
            cursor = connection.execute("""
                                        SELECT policy_type, settings
                                        FROM policies
                                        WHERE business_id = ?
                                        ORDER BY policy_id
                                        """, (business_id,))
            rows = cursor.fetchall()
        finally:
            connection.close()

        policies = []
        for policy_type, settings_json in rows:
            policies.append({
                "policy_type": policy_type,
                "settings": json.loads(settings_json),
            })

        return policies

if __name__ == "__main__":
    create_policies_table()

    businesses = get_businesses()
    for business_id, name, description in businesses:
        print(f"{business_id}. {name} — {description}")

def save_policy_field(business_id, topic, key, value):
    """Merge one setting into this store's policy atomically."""
    connection = connect_db()
    try:
        with connection:
            connection.execute("BEGIN IMMEDIATE")
            rows = connection.execute(
                "SELECT policy_id, settings FROM policies WHERE business_id=? AND policy_type=? ORDER BY policy_id DESC",
                (business_id, topic),
            ).fetchall()
            if rows:
                policy_id, raw = rows[0]
                settings = json.loads(raw)
                settings[key] = value
                connection.execute(
                    "UPDATE policies SET settings=? WHERE policy_id=? AND business_id=?",
                    (json.dumps(settings), policy_id, business_id),
                )
            else:
                connection.execute(
                    "INSERT INTO policies (business_id, policy_type, settings) VALUES (?, ?, ?)",
                    (business_id, topic, json.dumps({key: value})),
                )
    finally:
        connection.close()
