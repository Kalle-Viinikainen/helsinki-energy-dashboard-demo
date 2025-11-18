import sqlite3

def create_schema():
    conn = sqlite3.connect("energy.db")
    cur = conn.cursor()

    cur.execute("""
    CREATE TABLE IF NOT EXISTS city (
        id      INTEGER PRIMARY KEY,
        name    TEXT NOT NULL UNIQUE
    );
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS energy_sector (
        id      INTEGER PRIMARY KEY,
        code    TEXT NOT NULL UNIQUE,  -- e.g. 'DISTRICT_HEATING'
        name    TEXT NOT NULL          -- e.g. 'District heating'
    );
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS energy_consumption (
        id              INTEGER PRIMARY KEY,
        year            INTEGER NOT NULL,
        city_id         INTEGER NOT NULL REFERENCES city(id),
        sector_id       INTEGER NOT NULL REFERENCES energy_sector(id),
        consumption_gwh REAL NOT NULL
    );
    """)

    conn.commit()
    conn.close()

if __name__ == "__main__":
    create_schema()
    print("Schema created.")
