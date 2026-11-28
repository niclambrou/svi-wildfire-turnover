"""
Step 3. Population turnover measures and recovery trajectories.

Uses ACS 5-year Table B25038 (tenure by year householder moved into unit)
for all California tracts, 2014-2018 and 2018-2022, area-weighted to each
fire footprint as in Step 2.

Measures
- relative_retention_pre2000_hh: (householders who moved in before 2000,
  2018-2022 / 2014-2018) divided by the same ratio statewide
- recent_arrival_share: householders who moved in recently (2015 or later in
  the 2014-2018 data; 2018 or later in the 2018-2022 data); change is
  reported relative to the statewide change
- owner_share: owner-occupied share of occupied units

Trajectory: SVI falls if the overall score decreased; a fire "largely
retained" its pre-fire households if relative retention >= 0.8.

Requires a free Census API key in the CENSUS_API_KEY environment variable
(https://api.census.gov/data/key_signup.html).

Outputs: data/derived/fires59_turnover.csv and printed statistics.
"""
import os, json, pathlib, urllib.request
import pandas as pd, geopandas as gpd
from scipy.stats import spearmanr, mannwhitneyu

ROOT = pathlib.Path(__file__).resolve().parents[1]
RAW, DER = ROOT / "data" / "raw", ROOT / "data" / "derived"
KEY = os.environ.get("CENSUS_API_KEY")
if not KEY: raise SystemExit("Set CENSUS_API_KEY first.")
V = [f"B25038_{i:03d}E" for i in range(1, 16)]

def acs(year):
    p = RAW / f"B25038_{year}.csv"
    if not p.exists():
        u = (f"https://api.census.gov/data/{year}/acs/acs5?get={','.join(V)}"
             f"&for=tract:*&in=state:06&in=county:*&key={KEY}")
        d = json.load(urllib.request.urlopen(u))
        df = pd.DataFrame(d[1:], columns=d[0]); df["FIPS"] = df.state + df.county + df.tract
        df.to_csv(p, index=False)
    a = pd.read_csv(p, dtype={"FIPS": str}); a[V] = a[V].apply(pd.to_numeric).clip(lower=0)
    a["tot"], a["own"] = a.B25038_001E, a.B25038_002E
    a["recent"] = a[["B25038_003E", "B25038_004E", "B25038_010E", "B25038_011E"]].sum(axis=1)
    a["pre2000"] = a[["B25038_007E", "B25038_008E", "B25038_014E", "B25038_015E"]].sum(axis=1)
    return a[["FIPS", "tot", "own", "recent", "pre2000"]]

F = gpd.read_file(DER / "fire_footprints.geojson").to_crs(3310)
D = pd.read_csv(DER / "svi_by_fire.csv", index_col=0)
state = {}
for y in (2018, 2022):
    a = acs(y); state[y] = a[["tot", "own", "recent", "pre2000"]].sum()
    gdb = next((RAW / f"gdb{y}").rglob("*.gdb"))
    T = gpd.read_file(gdb, columns=["FIPS"]).to_crs(3310); T["tarea"] = T.area
    T = T.merge(a, on="FIPS", how="left")
    ov = gpd.overlay(F[["fire_id", "geometry"]], T, how="intersection", keep_geom_type=True)
    ov["w"] = ov.area / ov.tarea
    for c in ["tot", "own", "recent", "pre2000"]: ov[c] = ov[c].fillna(0) * ov.w
    D = D.join(ov.groupby("fire_id")[["tot", "own", "recent", "pre2000"]].sum().add_suffix(f"_{y}"))

s_ret = state[2022].pre2000 / state[2018].pre2000
s_rec = state[2022].recent / state[2022].tot - state[2018].recent / state[2018].tot
s_own = state[2022].own / state[2022].tot - state[2018].own / state[2018].tot
D["relative_retention_pre2000_hh"] = (D.pre2000_2022 / D.pre2000_2018) / s_ret
D["recent_arrival_share_2014_18"] = D.recent_2018 / D.tot_2018
D["recent_arrival_share_2018_22"] = D.recent_2022 / D.tot_2022
D["recent_arrival_change_vs_state"] = D.recent_arrival_share_2018_22 - D.recent_arrival_share_2014_18 - s_rec
D["owner_share_2014_18"] = D.own_2018 / D.tot_2018
D["owner_share_2018_22"] = D.own_2022 / D.tot_2022
D["owner_share_change"] = D.owner_share_2018_22 - D.owner_share_2014_18
falls = D.delta_RPL_THEMES > 0; kept = D.relative_retention_pre2000_hh >= 0.8
D["trajectory"] = [("Recovery in place" if k else "Turnover read as recovery") if f else
                   ("Decline in place" if k else "Turnover toward higher vulnerability") for f, k in zip(falls, kept)]
D.round(6).to_csv(DER / "fires59_turnover.csv")

print(f"Statewide: pre-2000 householder ratio {s_ret:.3f}; recent-arrival share "
      f"{state[2018].recent/state[2018].tot:.3f} -> {state[2022].recent/state[2022].tot:.3f}; owner share change {s_own:+.3f}")
n, early = D.res_structures_damaged_destroyed, D[D.year <= 2019]
def rho(x, y): r = spearmanr(x, y); return f"rho={r.statistic:.2f}, p={r.pvalue:.3f}"
print("Table 1 check, loss vs delta SES:", rho(n, D.delta_RPL_THEME1))
print("Loss vs recent-arrival change (all):", rho(n, D.recent_arrival_change_vs_state))
print("Loss vs recent-arrival change (2018-19):", rho(early.res_structures_damaged_destroyed, early.recent_arrival_change_vs_state))
q = n.quantile(0.75); hi, lo = D[n >= q], D[n < q]
print(f"Top-quartile loss (>= {q:.0f}): median recent-arrival change {hi.recent_arrival_change_vs_state.median()*100:+.1f} pts vs "
      f"{lo.recent_arrival_change_vs_state.median()*100:+.1f} pts; Mann-Whitney p={mannwhitneyu(hi.recent_arrival_change_vs_state, lo.recent_arrival_change_vs_state).pvalue:.3f}")
for c in ["relative_retention_pre2000_hh", "recent_arrival_change_vs_state", "owner_share_change"]:
    print(f"{c} vs delta SVI:", rho(D[c], D.delta_RPL_THEMES))
print("Fires with relative retention < 0.8:", int((~kept).sum()))
print("Owner share rose more than statewide:", int((D.owner_share_change > s_own).sum()), "of", len(D))
print(D.trajectory.value_counts().to_string())
print(early.trajectory.value_counts().to_string())
