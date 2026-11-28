"""
Prepare City of Calgary "Corporate Energy Consumption" open data for Power BI.

Source : https://data.calgary.ca/d/crbp-innf  (Open Government Licence - City of Calgary)
Output : star schema CSVs in ../data/
    fact_energy.csv      one row per site x energy type x month
    dim_facility.csv     one row per site
    dim_energy_type.csv  one row per energy type

Usage  : python prepare_data.py [path/to/raw.csv]
         (with no argument it downloads the latest data from the Socrata API)
"""
import sys
from pathlib import Path

import pandas as pd

URL = "https://data.calgary.ca/resource/crbp-innf.csv?$limit=2000000"
OUT = Path(__file__).resolve().parent.parent / "data"
KWH_TO_GJ = 0.0036  # 1 kWh = 3.6 MJ

MONTHS = {m: i for i, m in enumerate(
    ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
     "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"], start=1)}

ENERGY = pd.DataFrame([
    # energy_type,      category,     renewable, native unit
    ("Electricity",     "Electricity", False, "kWh"),
    ("Natural Gas",     "Fuel",        False, "GJ"),
    ("District Energy", "Heat",        False, "GJ"),
    ("Solar Power",     "Electricity", True,  "kWh"),
    ("Solar Thermal",   "Heat",        True,  "GJ"),
], columns=["energy_type", "energy_category", "is_renewable", "native_unit"])
ENERGY.insert(0, "energy_type_id", range(1, len(ENERGY) + 1))


def main(src: str | None) -> None:
    raw = pd.read_csv(src or URL, dtype={"site_id": str})
    print(f"raw rows: {len(raw):,}")

    df = raw.rename(columns={
        "business_unit_desc": "business_unit",
        "facilityname": "facility_name",
        "facilityaddress": "facility_address",
        "energy_description": "energy_type",
        "total_consumption": "consumption",
    })
    for c in ["business_unit", "facility_name", "facility_address", "energy_type", "unit"]:
        df[c] = df[c].astype("string").str.strip()

    df["month_num"] = df["month"].map(MONTHS)
    df = df.dropna(subset=["site_id", "year", "month_num", "consumption"])
    df["date"] = pd.to_datetime(dict(year=df["year"].astype(int),
                                     month=df["month_num"].astype(int), day=1))

    # Normalise to a common unit so electricity and gas can be added up
    df["consumption_gj"] = df["consumption"].where(
        df["unit"].eq("GJ"), df["consumption"] * KWH_TO_GJ)

    # ---- dim_facility: latest known name / address / business unit per site
    fac = (df.sort_values("date")
             .groupby("site_id", as_index=False)
             .agg(facility_name=("facility_name", "last"),
                  facility_address=("facility_address", "last"),
                  business_unit=("business_unit", "last"),
                  first_reading=("date", "min"),
                  last_reading=("date", "max")))
    fac["facility_name"] = fac["facility_name"].fillna("(unnamed site)").str.title()

    # ---- fact table (aggregate any duplicate meter rows)
    fact = (df.merge(ENERGY[["energy_type", "energy_type_id"]], on="energy_type", how="left")
              .groupby(["site_id", "energy_type_id", "date"], as_index=False)
              .agg(consumption=("consumption", "sum"),
                   consumption_gj=("consumption_gj", "sum")))
    fact["consumption_gj"] = fact["consumption_gj"].round(4)

    OUT.mkdir(exist_ok=True)
    fact.to_csv(OUT / "fact_energy.csv", index=False, date_format="%Y-%m-%d")
    fac.to_csv(OUT / "dim_facility.csv", index=False, date_format="%Y-%m-%d")
    ENERGY.to_csv(OUT / "dim_energy_type.csv", index=False)

    print(f"fact rows: {len(fact):,} | facilities: {len(fac):,} | "
          f"range: {fact['date'].min():%Y-%m} to {fact['date'].max():%Y-%m}")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else None)
