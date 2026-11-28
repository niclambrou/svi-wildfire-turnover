"""
Step 1. Rebuild the study sample of California wildfires (2018-2022).

Inclusion rule: residential structures (Single Residence, Multiple Residence,
Mixed Commercial/Residential) with damage of 25% or more (Major or Destroyed)
in the CAL FIRE Damage Inspection (DINS) database, summed by incident;
fires with 10 or more such structures are kept.

The Ranch and River fires (shared incident number) are treated as the
Mendocino Complex, and the two August Complex records are merged, which
yields 59 fires. Perimeters come from the CAL FIRE FRAP historic perimeter
layer. The 2021 Cache Fire has no FRAP perimeter, so its footprint is a
200 m buffer around the convex hull of its damaged structures.

Output: data/derived/fire_footprints.geojson (EPSG:4326)
"""
import json, urllib.request, urllib.parse, datetime, pathlib
import pandas as pd, geopandas as gpd
from shapely.ops import unary_union

ROOT = pathlib.Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "derived"; OUT.mkdir(parents=True, exist_ok=True)
DINS = "https://services1.arcgis.com/jUJYIo9tSA7EHvfZ/arcgis/rest/services/POSTFIRE_MASTER_DATA_SHARE/FeatureServer/0/query"
FRAP = "https://services1.arcgis.com/jUJYIo9tSA7EHvfZ/arcgis/rest/services/California_Historic_Fire_Perimeters/FeatureServer/0/query"

def get(url, params):
    return json.load(urllib.request.urlopen(url + "?" + urllib.parse.urlencode(params)))

# 1. Damaged residential structures by incident
where = ("DAMAGE IN ('Destroyed (>50%)','Major (25-50%)') AND "
         "STRUCTURECATEGORY IN ('Single Residence','Multiple Residence','Mixed Commercial/Residential') AND "
         "INCIDENTSTARTDATE >= DATE '2018-01-01' AND INCIDENTSTARTDATE < DATE '2023-01-01'")
stats = [{"statisticType": "count", "onStatisticField": "OBJECTID", "outStatisticFieldName": "n"},
         {"statisticType": "min", "onStatisticField": "INCIDENTSTARTDATE", "outStatisticFieldName": "d"}]
d = get(DINS, dict(where=where, groupByFieldsForStatistics="INCIDENTNUM,INCIDENTNAME",
                   outStatistics=json.dumps(stats), f="json"))
rows = []
for f in d["features"]:
    a = f["attributes"]
    if a["n"] < 10: continue
    unit, num = a["INCIDENTNUM"].split()[0][2:], a["INCIDENTNUM"].split()[1].lstrip("0")
    year = datetime.datetime.fromtimestamp(a["d"] / 1000, datetime.timezone.utc).year
    rows.append(dict(incnum=a["INCIDENTNUM"], name=a["INCIDENTNAME"].strip(), n=a["n"], unit=unit, num=num, year=year))
df = pd.DataFrame(rows)
df["fire_id"] = df["incnum"]
df.loc[df.incnum == "CAMEU 008674", "fire_id"] = "Mendocino Complex"
df.loc[df.name == "August Complex", "fire_id"] = "August Complex"

# 2. Perimeters, 2018-2022
feats, off = [], 0
while True:
    page = get(FRAP, dict(where="YEAR_>=2018 AND YEAR_<=2022 AND GIS_ACRES>=50", outFields="*",
                          outSR="4326", f="geojson", resultOffset=off, resultRecordCount=500))
    feats += page["features"]
    if len(page["features"]) < 500: break
    off += 500
g = gpd.GeoDataFrame.from_features(feats, crs=4326)
g["inc"] = g["INC_NUM"].fillna("").str.replace(r"\D", "", regex=True).str.lstrip("0")

def pick(name, unit, yr):
    return list(g.index[(g.YEAR_ == yr) & (g.UNIT_ID == unit) & (g.FIRE_NAME.str.upper() == name)])

# Fires whose perimeters do not match on incident number
manual = {"North Complex": pick("NORTH COMPLEX", "PNF", 2020),
          "LNU Lightning Cmplx": pick("HENNESSEY", "LNU", 2020) + pick("WALBRIDGE", "LNU", 2020) + pick("MEYERS", "LNU", 2020),
          "Creek": pick("CREEK", "SNF", 2020),
          "Ranch/River": pick("RANCH", "LNU", 2018) + pick("RIVER", "LNU", 2018),
          "Beckwourth": pick("SUGAR", "PNF", 2021) + pick("DOTTA", "PNF", 2021),
          "Stagecoach": pick("STAGECOACH", "KRN", 2020),
          "Windy": pick("WINDY", "TIA", 2021)}

out = []
for fid, grp in df.groupby("fire_id"):
    name = "/".join(grp.name.unique())
    idx = []
    for _, r in grp.iterrows():
        m = g.index[(g.inc == r.num) & (g.YEAR_ == r.year)].tolist()
        if not m:
            m = g.index[(g.FIRE_NAME.str.upper().str.contains(r["name"].upper().split()[0], regex=False)) &
                        (g.YEAR_ == r.year) & (g.UNIT_ID == r.unit)].tolist()
        idx += m
    idx = manual.get(name, sorted(set(idx)))
    if name == "Cache":
        pts = gpd.read_file(DINS + "?" + urllib.parse.urlencode(
            dict(where="INCIDENTNUM='CALNU 014555'", outFields="OBJECTID", outSR="4326", f="geojson"))).to_crs(3310)
        geom = gpd.GeoSeries([pts.union_all().convex_hull.buffer(200)], crs=3310).to_crs(4326).iloc[0]
        src = "DINS convex hull + 200 m"
    else:
        if not idx: raise SystemExit(f"No perimeter matched for {name}")
        geom = unary_union(g.loc[idx].geometry); src = "FRAP"
    out.append(dict(fire_id=fid, fire=name, year=int(grp.year.min()),
                    res_structures_damaged_destroyed=int(grp.n.sum()), footprint_source=src, geometry=geom))

F = gpd.GeoDataFrame(out, crs=4326).sort_values("res_structures_damaged_destroyed", ascending=False)
F.to_file(OUT / "fire_footprints.geojson", driver="GeoJSON")
print(f"{len(F)} fires written to {OUT/'fire_footprints.geojson'}")
