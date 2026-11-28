"""
Step 2. Aggregate CDC/ATSDR SVI (2018 and 2022) to each fire footprint.

- SVI percentile ranks (national rankings) are averaged within each
  footprint, weighting each census tract by its area inside the footprint.
  This is equivalent to the manuscript's approach of rasterizing SVI and
  taking zonal means within each fire perimeter.
- Population, housing units and households are estimated inside each
  footprint by area weighting: each tract's count is multiplied by the share
  of its area inside the footprint. This allows comparison across the 2010
  and 2020 tract geographies but assumes even distribution within tracts.

Downloads the SVI national CSVs and California tract geodatabases from
svi.cdc.gov on first run (cached in data/raw).

Output: data/derived/svi_by_fire.csv
"""
import pathlib, urllib.request, zipfile
import pandas as pd, geopandas as gpd

ROOT = pathlib.Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"; RAW.mkdir(parents=True, exist_ok=True)
DER = ROOT / "data" / "derived"
SRC = {2018: ("https://svi.cdc.gov/Documents/Data/2018/csv/states/SVI_2018_US.csv",
              "https://svi.cdc.gov/Documents/Data/2018/db/states/California.zip"),
       2022: ("https://svi.cdc.gov/Documents/Data/2022/csv/states/SVI_2022_US.csv",
              "https://svi.cdc.gov/Documents/Data/2022/db/states/California.zip")}
THEMES = ["RPL_THEMES", "RPL_THEME1", "RPL_THEME2", "RPL_THEME3", "RPL_THEME4"]
COUNTS = ["E_TOTPOP", "E_HU", "E_HH"]

def fetch(url, dest):
    if not dest.exists(): urllib.request.urlretrieve(url, dest)
    return dest

F = gpd.read_file(DER / "fire_footprints.geojson").to_crs(3310)
res = F[["fire_id", "fire", "year", "res_structures_damaged_destroyed"]].set_index("fire_id")
for y, (csv_url, gdb_url) in SRC.items():
    us = pd.read_csv(fetch(csv_url, RAW / f"SVI_{y}_US.csv"), dtype={"FIPS": str}, encoding="utf-8-sig")
    us = us[us.ST_ABBR == "CA"].set_index("FIPS")
    z = fetch(gdb_url, RAW / f"SVI_{y}_CA_gdb.zip"); gdbdir = RAW / f"gdb{y}"
    if not gdbdir.exists(): zipfile.ZipFile(z).extractall(gdbdir)
    gdb = next(gdbdir.rglob("*.gdb"))
    T = gpd.read_file(gdb, columns=["FIPS"]).to_crs(3310)
    T["tarea"] = T.area
    T = T.join(us[COUNTS + THEMES], on="FIPS")
    ov = gpd.overlay(F[["fire_id", "geometry"]], T, how="intersection", keep_geom_type=True)
    ov["a"] = ov.area
    ov["w"] = ov.a / ov.tarea
    rec = {}
    for fid, gr in ov.groupby("fire_id"):
        r = {f"ntracts_{y}": len(gr)}
        for c in THEMES:
            v = gr[gr[c] >= 0]
            r[f"{c}_{y}"] = (v[c] * v.a).sum() / v.a.sum()
        for c in COUNTS:
            r[f"{c}_{y}"] = (gr[c].clip(lower=0) * gr.w).sum()
        rec[fid] = r
    res = res.join(pd.DataFrame.from_dict(rec, orient="index"))

for c in COUNTS:
    res[f"{c}_pct_change"] = (res[f"{c}_2022"] / res[f"{c}_2018"] - 1) * 100
for c in THEMES:
    res[f"delta_{c}"] = res[f"{c}_2018"] - res[f"{c}_2022"]   # positive = vulnerability decreased
res.to_csv(DER / "svi_by_fire.csv")
print(f"Wrote {DER/'svi_by_fire.csv'}")
