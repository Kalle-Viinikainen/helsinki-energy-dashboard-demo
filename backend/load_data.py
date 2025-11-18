import sqlite3
import math
import pandas as pd

DB_PATH = "energy.db"
XLSX_PATH = "data.xlsx"

CITY_HEADERS = ["PKS", "Helsinki", "Espoo", "Vantaa", "Kauniainen"]

# We will only use this block to avoid double counting:
ENERGY_FORM_SECTORS = [
    "Kaukolämpö",
    "Öljylämmitys",
    "Sähkölämmitys",
    "Kulutussähkö",
    "Liikenne",
    "Teollisuus ja työkoneet",
]

def get_or_create_city(cur, name: str) -> int:
    cur.execute("SELECT id FROM city WHERE name = ?", (name,))
    row = cur.fetchone()
    if row:
        return row[0]
    cur.execute("INSERT INTO city (name) VALUES (?)", (name,))
    return cur.lastrowid


def get_or_create_sector(cur, name: str) -> int:
    cur.execute("SELECT id FROM energy_sector WHERE name = ?", (name,))
    row = cur.fetchone()
    if row:
        return row[0]
    code = name.upper().replace(" ", "_")
    cur.execute("INSERT INTO energy_sector (name, code) VALUES (?, ?)", (name, code))
    return cur.lastrowid


def main():
    # Read without header row, we’ll parse manually
    df = pd.read_excel(XLSX_PATH, header=None)

    # --- locate usable year columns (left block only) ---
    per_capita_col_idx = None
    for col_idx, value in enumerate(df.iloc[0]):
        if str(value).strip() == "Asukasta kohti (kWh)":
            per_capita_col_idx = col_idx
            break

    if per_capita_col_idx is None:
        raise RuntimeError("Could not find 'Asukasta kohti (kWh)' in row 0.")

    first_data_col = 1
    last_data_col = per_capita_col_idx - 1

    year_row_idx = 1
    year_row = df.iloc[year_row_idx]

    year_by_col = {}
    for col_idx in range(first_data_col, last_data_col + 1):
        val = year_row[col_idx]
        try:
            year = int(val)
        except (TypeError, ValueError):
            continue
        year_by_col[col_idx] = year

    if not year_by_col:
        raise RuntimeError("Did not find any numeric years in the expected columns.")

    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()

    current_city = None
    start_row = 2

    for row_idx in range(start_row, len(df)):
        label = df.iloc[row_idx, 0]

        if label is None or (isinstance(label, float) and math.isnan(label)):
            continue

        label = str(label).strip()
        if not label:
            continue

        # Top title, ignore
        if label == "Energiankulutus (GWh)":
            continue

        # City header row: PKS / Helsinki / Espoo / Vantaa / Kauniainen
        if label in CITY_HEADERS:
            current_city = label
            continue

        # Skip totals, we'll compute from components
        if label == "Yhteensä":
            continue

        # If we don't know the city yet, ignore
        if current_city is None:
            continue

        # Only import the energy-form breakdown (Kaukolämpö, Öljylämmitys, ...)
        if label not in ENERGY_FORM_SECTORS:
            # this skips the second block (Asuminen, Palvelut, Teollisuus)
            continue

        city_id = get_or_create_city(cur, current_city)
        sector_id = get_or_create_sector(cur, label)

        for col_idx, year in year_by_col.items():
            val = df.iloc[row_idx, col_idx]
            if val is None or (isinstance(val, float) and math.isnan(val)):
                continue

            try:
                consumption = float(val)
            except (TypeError, ValueError):
                continue

            cur.execute(
                """
                INSERT INTO energy_consumption (year, city_id, sector_id, consumption_gwh)
                VALUES (?, ?, ?, ?)
                """,
                (year, city_id, sector_id, consumption),
            )

    conn.commit()
    conn.close()
    print("Data loaded with cities + energy-form sectors.")


if __name__ == "__main__":
    main()
