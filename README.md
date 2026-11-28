# Calgary Corporate Energy Dashboard (Power BI)

A Power BI dashboard on **City of Calgary open data**: monthly electricity, natural gas, district energy and solar readings for about 5,450 City-owned sites from **January 2014 to August 2026** (510,027 readings).

![Overview page preview](preview/overview_page.png)

*The image above is a static preview made with Python. It shows the planned layout of page 1 with real numbers. You build the actual report in Power BI by following the steps below.*

---

## Key findings (2025, the latest full year)

| | 2025 | vs 2024 |
|---|---|---|
| Total energy | **4,259 TJ** | +0.9% |
| Electricity | 440,828 MWh | −0.6% |
| Natural gas | 2,573 TJ | +1.7% |
| Solar generated on City sites | 7,149 MWh | +3.8% |
| Reporting sites | 4,494 | −0.3% |

- **Natural gas makes up 60% of energy use.** It peaks in Dec–Feb at about 3.5× the summer level, because it's used for heating. Electricity stays nearly flat all year.
- **Transit (1,172 TJ) and Water Services (1,171 TJ) are the two largest users.** Bonnybrook Wastewater Treatment Plant alone used 487 TJ.
- **Mobility's energy use fell 41% between 2014 and 2025** (520 → 309 TJ). This group includes street lighting, so the drop probably reflects the City's switch to LED streetlights.
- **2026 so far (Jan–Aug) is 0.6% below the same months of 2025.**
- ⚠️ **Data caveat:** Calgary Housing's ~2,600 sites start reporting in mid-2018, which more than doubled the site count. Totals from before 2019 can't be compared directly with later years. Use the `Reporting Since` slicer for like-for-like trends.

---

## Project structure

```
calgary-energy-powerbi/
├── data/                       # model-ready CSVs (star schema)
│   ├── fact_energy.csv         # site × energy type × month (510k rows)
│   ├── dim_facility.csv        # 5,454 sites: name, address, business unit
│   └── dim_energy_type.csv     # 5 energy types, renewable flag, native unit
├── powerbi/
│   ├── PowerQuery.m            # M queries to load + type the CSVs (and an optional live API query)
│   ├── measures.dax            # Date table, relationships, calculated column, 16 measures
│   └── calgary-energy-theme.json
├── scripts/
│   ├── prepare_data.py         # download + clean + model the open data
│   └── render_preview.py       # makes preview/overview_page.png
└── preview/overview_page.png
```

**Data model:** a star schema. `Energy` (fact) links to `Facility`, `Energy Type` and `Date`. All readings are also converted to **GJ** (1 kWh = 0.0036 GJ), so electricity and gas can be added together.

---

## ⚠️ Mac users

**Power BI Desktop runs only on Windows.** On a Mac you have three options:
1. **Power BI Service (browser):** go to app.powerbi.com and sign in with your university or work account. Create a workspace, then choose *New → Semantic model → Upload file* and upload the 3 CSVs. Build the report in the browser. You can also add DAX measures in the web model editor.
2. **Windows VM:** Parallels on Apple Silicon runs Windows 11 ARM, and Power BI Desktop works there.
3. **A campus or library Windows computer:** open the files from a USB drive or OneDrive.

The full guide below assumes Power BI Desktop.

---

## Build it in Power BI Desktop (about 45 min)

### 1. Refresh the data (optional)
The CSVs in `data/` are current to Aug 2026. To pull the latest data:
```bash
python3 scripts/prepare_data.py
```

### 2. Load the data
1. Choose *Home → Transform data*. Then *Manage Parameters → New*: name it `DataFolder`, type Text, and set the value to the full path of the `data\` folder, ending with `\`.
2. For each query in `powerbi/PowerQuery.m` (`Energy`, `Facility`, `Energy Type`): *New Source → Blank Query → Advanced Editor*, then paste it and rename the query to match.
3. Click *Close & Apply*.

### 3. Model
1. *Modeling → New table*: paste the `Date` table from `measures.dax`. Then *Mark as date table* on `Date[Date]`, and sort `Month` by `Month No`.
2. In Model view, create the 3 relationships listed in `measures.dax` (many-to-one, single direction).
3. Add the `Reporting Since` calculated column to `Facility`.
4. *Enter data* → create an empty table named `_Measures`, then add every measure from `measures.dax` to it.
5. Hide the key columns (`site_id`, `energy_type_id`, `Energy[date]`) from report view.
6. Choose *View → Themes → Browse for themes* and select `calgary-energy-theme.json`.

### 4. Report pages

**Page 1: Overview** (matches the preview)
| Visual | Fields |
|---|---|
| Text box + card | Title. Card bound to `[Report Subtitle]` |
| 6 × Card (new) | `Total Energy (TJ)`, `Electricity (MWh)`, `Natural Gas (GJ)`, `Solar Generation (MWh)`, `Active Sites`, `GJ per Site`. Reference label = `Total Energy YoY %`, coloured with `[YoY Colour]` |
| Stacked column | X: `Date[Year]` · Y: `Total Energy (TJ)` · Legend: `Energy Type[energy_type]` |
| Line chart | X: `Date[Month]` · Y: `Total Energy (GJ)` · Legend: `energy_type` |
| Clustered bar | Y: `Facility[business_unit]` · X: `Total Energy (TJ)` |
| Table | `Facility[facility_name]`, `Total Energy (GJ)`. Filter: Top N = 10 by `Total Energy (GJ)` |
| Slicers (top row) | `Date[Year]` (dropdown), `Facility[business_unit]`, `Energy Type[energy_type]` |

**Page 2: Trends**
- Line: `Date[Year-Month]` × `Rolling 12M Energy (GJ)`. This smooths out seasonality, so the long-term direction is visible.
- Line: `Date[Year]` × `Solar Generation (MWh)`. Card: `Renewable Share %`.
- Matrix: rows `business_unit`, columns `Date[Year]`, values `Total Energy (TJ)`, with a background-colour scale.
- Slicer: `Facility[Reporting Since]`. Set it to ≤ 2017 to compare only sites that have reported since before Calgary Housing joined.

**Page 3: Facility drill-down**
- Map (or Azure Map): Location = `Facility[Location]`, bubble size = `Total Energy (GJ)`.
- Table: facility, business unit, `Total Energy (GJ)`, `Total Energy YoY %` (with icons), `Facility Rank`.
- Set up a **drill-through** page on `facility_name` with that site's monthly gas and electricity line chart.

### 5. Publish (optional)
*Home → Publish* to a workspace. If you want scheduled refresh without a gateway, swap the CSV queries for the `Energy (live)` web query in `PowerQuery.m`.

---

## Source & licence
City of Calgary Open Data – [Corporate Energy Consumption](https://data.calgary.ca/d/crbp-innf), published under the Open Government Licence – City of Calgary. Each value is a monthly reading per site and energy type, as reported by the City.
