"""Render a static PNG mock-up of the report's Overview page (for the README / portfolio)."""
from pathlib import Path
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.gridspec import GridSpec

ROOT = Path(__file__).resolve().parent.parent
D = ROOT / "data"
f = pd.read_csv(D / "fact_energy.csv", dtype={"site_id": str}, parse_dates=["date"])
fac = pd.read_csv(D / "dim_facility.csv", dtype={"site_id": str})
et = pd.read_csv(D / "dim_energy_type.csv")
m = f.merge(fac, on="site_id").merge(et, on="energy_type_id")
m["year"] = m.date.dt.year
last = m.date.max()
FULL = last.year - 1 if last.month < 12 else last.year      # latest complete year
cur, prev = m[m.year == FULL], m[m.year == FULL - 1]

INK, INK2, MUTED, GRID, BG, CARD = "#0B0B0B", "#52514E", "#8A8F98", "#E4E7EB", "#F4F6F8", "#FFFFFF"
COL = {"Electricity": "#2A78D6", "Natural Gas": "#EB6834", "District Energy": "#1BAF7A", "Solar Power": "#EDA100"}
plt.rcParams.update({"font.family": "DejaVu Sans", "axes.edgecolor": GRID, "axes.labelcolor": INK2,
                     "xtick.color": INK2, "ytick.color": INK2, "axes.spines.top": False, "axes.spines.right": False})

fig = plt.figure(figsize=(16, 9), facecolor=BG)
gs = GridSpec(4, 6, figure=fig, height_ratios=[0.5, 0.9, 2.2, 2.2], hspace=0.55, wspace=0.45,
              left=0.05, right=0.98, top=0.95, bottom=0.06)

h = fig.add_subplot(gs[0, :]); h.axis("off")
h.text(0, 0.75, "Calgary Corporate Energy Use", fontsize=22, weight="bold", color=INK, va="center")
h.text(0, 0.05, f"City of Calgary facilities · data through {last:%b %Y} · KPIs for {FULL} vs {FULL-1}",
       fontsize=11, color=INK2, va="center")

def tj(df): return df.consumption_gj.sum() / 1e3
def kind(df, k): return df[df.energy_type == k].consumption.sum()
kpis = [
    ("Total energy", tj(cur), tj(prev), "{:,.0f} TJ"),
    ("Electricity", kind(cur, "Electricity") / 1e3, kind(prev, "Electricity") / 1e3, "{:,.0f} MWh"),
    ("Natural gas", kind(cur, "Natural Gas") / 1e3, kind(prev, "Natural Gas") / 1e3, "{:,.0f} TJ"),
    ("Solar generated", kind(cur, "Solar Power") / 1e3, kind(prev, "Solar Power") / 1e3, "{:,.0f} MWh"),
    ("Reporting sites", cur.site_id.nunique(), prev.site_id.nunique(), "{:,.0f}"),
    ("GJ per site", cur.consumption_gj.sum() / cur.site_id.nunique(),
     prev.consumption_gj.sum() / prev.site_id.nunique(), "{:,.0f}"),
]
for i, (lab, v, p, fmt) in enumerate(kpis):
    a = fig.add_subplot(gs[1, i]); a.set_facecolor(CARD)
    a.set_xticks([]); a.set_yticks([]); [s.set_visible(True) or s.set_color(GRID) for s in a.spines.values()]
    a.text(0.07, 0.75, lab, fontsize=10, color=INK2, transform=a.transAxes)
    a.text(0.07, 0.38, fmt.format(v), fontsize=16, weight="bold", color=INK, transform=a.transAxes)
    ch = (v - p) / p
    a.text(0.07, 0.1, f"{'▲' if ch > 0 else '▼'} {abs(ch):.1%} vs {FULL-1}", fontsize=9, color=INK2, transform=a.transAxes)

def card(ax, title):
    ax.set_facecolor(CARD); ax.set_title(title, loc="left", fontsize=12, weight="bold", color=INK, pad=10)
    ax.grid(axis="y", color=GRID, lw=0.8); ax.set_axisbelow(True)

# Annual stacked columns by energy type
a = fig.add_subplot(gs[2:, 0:3]); card(a, "Annual energy by type (TJ)")
yr = m[m.year <= FULL].pivot_table(index="year", columns="energy_type", values="consumption_gj", aggfunc="sum").fillna(0) / 1e3
bottom = 0
for k in ["Natural Gas", "Electricity", "District Energy", "Solar Power"]:
    a.bar(yr.index, yr[k], bottom=bottom, color=COL[k], width=0.72, label=k, edgecolor=CARD, linewidth=1.5)
    bottom = bottom + yr[k]
a.set_xticks(yr.index); a.tick_params(axis="x", labelsize=9)
a.legend(frameon=False, ncol=4, loc="upper left", fontsize=9, bbox_to_anchor=(0, 1.0))
a.set_ylim(0, bottom.max() * 1.18)
a.annotate("Calgary Housing sites\njoin mid-2018", xy=(2018.6, bottom[2019] * 0.93), xytext=(2014.6, bottom.max() * 0.97),
           fontsize=9, color=INK2, arrowprops=dict(arrowstyle="-", color=MUTED))

# Seasonality
a = fig.add_subplot(gs[2, 3:]); card(a, f"Monthly profile, {FULL} (TJ)")
mo = cur.pivot_table(index=cur.date.dt.month, columns="energy_type", values="consumption_gj", aggfunc="sum").fillna(0) / 1e3
for k in ["Natural Gas", "Electricity"]:
    a.plot(mo.index, mo[k], color=COL[k], lw=2, marker="o", ms=4)
    a.text(12.25, mo[k].iloc[-1], k, color=INK2, fontsize=9, va="center")
a.set_xticks(range(1, 13)); a.set_xticklabels(list("JFMAMJJASOND")); a.set_xlim(0.6, 14)

# Business units
a = fig.add_subplot(gs[3, 3:5]); card(a, f"By business unit, {FULL} (TJ)"); a.grid(False); a.grid(axis="x", color=GRID)
bu = (cur.groupby("business_unit").consumption_gj.sum() / 1e3).sort_values().tail(7)
a.barh([b.replace("Waste and Recycling Srvcs", "Waste & Recycling") for b in bu.index], bu.values, color="#2A78D6", height=0.62)
for y, v in enumerate(bu.values): a.text(v + 15, y, f"{v:,.0f}", va="center", fontsize=8.5, color=INK2)
a.tick_params(axis="y", labelsize=8.5); a.set_xlim(0, bu.max() * 1.2)

# Top facilities table
a = fig.add_subplot(gs[3, 5]); a.axis("off"); a.set_title("Top 5 sites (TJ)", loc="left", fontsize=12, weight="bold", color=INK, pad=10)
top = (cur.groupby("facility_name").consumption_gj.sum() / 1e3).sort_values(ascending=False).head(5)
for i, (n, v) in enumerate(top.items()):
    y = 0.9 - i * 0.2
    a.text(0, y, (n[:19] + "…") if len(n) > 20 else n, fontsize=8.5, color=INK, transform=a.transAxes)
    a.text(1, y, f"{v:,.0f}", fontsize=8.5, color=INK2, ha="right", transform=a.transAxes)

fig.text(0.04, 0.015, "Source: City of Calgary Open Data, Corporate Energy Consumption (crbp-innf). kWh converted at 1 kWh = 0.0036 GJ.",
         fontsize=8, color=MUTED)
out = ROOT / "preview" / "overview_page.png"
fig.savefig(out, dpi=130, facecolor=BG); print(out)
