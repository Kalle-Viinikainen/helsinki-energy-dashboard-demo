from fastapi.middleware.cors import CORSMiddleware
from typing import Optional
import sqlite3
from fastapi import FastAPI

DB_PATH = "energy.db"  # assumes energy.db is in the same folder as api.py
CITY_NAMES = ["Helsinki", "Espoo", "Vantaa", "Kauniainen"]

app = FastAPI()

# 👇 Add this *right after* app = FastAPI()
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],      # allow all origins (localhost:5500, etc.)
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def query_db(query: str, params: tuple = ()) -> list[dict]:
    """Run a SELECT query and return a list of dicts."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    cols = [c[0] for c in cur.description]
    rows = [dict(zip(cols, r)) for r in cur.fetchall()]
    conn.close()
    return rows


@app.get("/ping")
def ping():
    return {"status": "ok"}


@app.get("/api/years")
def get_years():
    """
    Return distinct years available in the dataset.
    """
    q = """
        SELECT DISTINCT year
        FROM energy_consumption
        ORDER BY year
    """
    return query_db(q)


@app.get("/api/overview")
def overview():
    """
    Total energy consumption per year (all sectors, all cities).
    Used for the main line chart.
    """
    q = """
        SELECT
            year,
            SUM(consumption_gwh) AS total_gwh
        FROM energy_consumption
        GROUP BY year
        ORDER BY year
    """
    return query_db(q)


@app.get("/api/cities")
def cities():
    """
    List all cities/regions in the database.
    """
    q = """
        SELECT id, name
        FROM city
        WHERE name != 'PKS'
        ORDER BY name
    """

    return query_db(q)



@app.get("/api/city-comparison")
def city_comparison(year: int):
    """
    Compare total consumption between cities in a given year,
    plus an 'All cities' total at the end.
    """

    # Per-city totals (Helsinki, Espoo, Vantaa, Kauniainen – PKS excluded)
    q = """
        SELECT
            c.name AS city,
            SUM(e.consumption_gwh) AS total_gwh
        FROM energy_consumption e
        JOIN city c ON e.city_id = c.id
        WHERE e.year = ?
          AND c.name != 'PKS'
        GROUP BY c.name
    """

    rows = query_db(q, (year,))

    # All cities combined
    q_total = """
        SELECT
            SUM(e.consumption_gwh) AS total_gwh
        FROM energy_consumption e
        JOIN city c ON e.city_id = c.id
        WHERE e.year = ?
          AND c.name != 'PKS'
    """
    total_row = query_db(q_total, (year,))[0]
    rows.append({
        "city": "All cities",
        "total_gwh": total_row["total_gwh"],
    })

    # Optional: sort so 'All cities' is last
    rows.sort(key=lambda r: (r["city"] == "All cities", r["city"]))

    return rows




from typing import Optional   # make sure this is at the top

from typing import Optional

@app.get("/api/sector-breakdown")
def sector_breakdown(year: int, city: Optional[str] = None):
    """
    Sector breakdown for a given year.
    - If 'city' is provided: only that city
    - If 'city' is omitted: all cities combined
    (Using only the energy-form sectors we imported.)
    """
    if city:
        q = """
            SELECT
                s.name AS sector,
                SUM(e.consumption_gwh) AS total_gwh
            FROM energy_consumption e
            JOIN city c ON e.city_id = c.id
            JOIN energy_sector s ON e.sector_id = s.id
            WHERE e.year = ?
              AND c.name = ?
            GROUP BY s.name
            ORDER BY total_gwh DESC
        """
        params = (year, city)
    else:
        q = """
            SELECT
                s.name AS sector,
                SUM(e.consumption_gwh) AS total_gwh
            FROM energy_consumption e
            JOIN energy_sector s ON e.sector_id = s.id
            WHERE e.year = ?
            GROUP BY s.name
            ORDER BY total_gwh DESC
        """
        params = (year,)

    return query_db(q, params)

