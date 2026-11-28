# Masking Community Change: SVI and population turnover after California wildfires

Replication materials for the turnover analysis in "Masking Community Change: Measuring Long-Term Social Vulnerability Following California Wildfires."

The code rebuilds the study sample of 59 California wildfires (2018–2022), aggregates the CDC/ATSDR Social Vulnerability Index (SVI) to each fire footprint, and estimates population turnover inside each footprint from American Community Survey (ACS) data. It then places each fire in one of four recovery trajectories.

## Contents

| Path | Description |
|---|---|
| `code/01_build_fire_sample.py` | Selects fires from CAL FIRE DINS records and builds their footprints from CAL FIRE FRAP perimeters |
| `code/02_svi_by_fire.py` | Aggregates SVI 2018 and 2022 to each footprint |
| `code/03_turnover.py` | Computes turnover measures and trajectories from ACS Table B25038, and prints the statistics reported in the paper |
| `data/derived/fires59_turnover.csv` | Per-fire results (the paper's supplementary table) |
| `data/derived/svi_by_fire.csv` | Per-fire SVI scores and area-weighted population, housing units and households |
| `data/derived/fire_footprints_simplified.geojson` | Fire footprints, simplified to 30 m for mapping (the scripts regenerate full-resolution footprints) |
| `docs/DATA_DICTIONARY.md` | Column definitions |
| `docs/DATA_AVAILABILITY.md` | Data availability statement |

## Inclusion rule

Residential structures (single residence, multiple residence, mixed commercial/residential) recorded as Major (25–50%) or Destroyed (>50%) in DINS, for incidents starting between 2018 and 2022, summed by incident number and fire name. Fires with 10 or more such structures are kept. Counting by name as well as number keeps apart eight records of the 2020 Willow Fire that DINS lists under the 2021 River Fire's incident number. The Ranch and River fires are treated as the Mendocino Complex, and the August Complex records, which DINS files under four incident numbers from three units, are merged, which gives 59 fires.

Footprints come from the FRAP perimeters, matched by incident number and year, with complexes assembled from their component fires. The BEU Lightning Complex footprint combines the River and Carmel fire perimeters, because its DINS records include homes burned in both. The 2021 Cache Fire has no FRAP perimeter; its footprint is a 200 m buffer around the convex hull of its damaged structures. In every other fire, at least 88% of the damaged homes fall within 100 m of the footprint (the median is 100%).

## Methods notes

- SVI percentile ranks use the national rankings and are averaged within each footprint, weighting each tract by its area inside the footprint. This matches the paper's approach of rasterizing SVI and taking zonal means within each fire perimeter.
- Counts (population, housing units, households and ACS B25038 categories) are area-weighted to each footprint, which allows comparison across the 2010 and 2020 tract geographies. This assumes households are evenly distributed within each tract.
- Relative retention of long-standing households is the ratio of householders who moved in before 2000 (2018–2022 ACS over 2014–2018 ACS) in each footprint, divided by the same ratio statewide (0.833).
- A fire "largely retained" its pre-fire households if relative retention is 0.8 or higher. This threshold is a heuristic.
- The rebuilt sample reproduces the direction and approximate size of the associations in Tables 1 and 2 of the paper (for example, ρ = 0.39 for structure loss and change in the Socioeconomic Status theme, compared with ρ = 0.40 in Table 1).

## How to run

Requires Python 3.10+ and a free Census API key (https://api.census.gov/data/key_signup.html).

```
pip install -r requirements.txt
export CENSUS_API_KEY=your_key_here
python code/01_build_fire_sample.py
python code/02_svi_by_fire.py
python code/03_turnover.py
```

Raw inputs are downloaded on first run and cached in `data/raw/` (not included in this repository). Results may shift slightly if CAL FIRE updates its DINS or perimeter services.

## Data sources

- CAL FIRE Damage Inspection (DINS) data, statewide service: https://services1.arcgis.com/jUJYIo9tSA7EHvfZ/arcgis/rest/services/POSTFIRE_MASTER_DATA_SHARE/FeatureServer/0
- CAL FIRE FRAP historic fire perimeters: https://services1.arcgis.com/jUJYIo9tSA7EHvfZ/arcgis/rest/services/California_Historic_Fire_Perimeters/FeatureServer/0
- CDC/ATSDR Social Vulnerability Index 2018 and 2022: https://www.atsdr.cdc.gov/place-health/php/svi/svi-data-documentation-download.html
- U.S. Census Bureau, ACS 5-year estimates 2014–2018 and 2018–2022, Table B25038: https://data.census.gov

## Funding

Research reported here was supported by HUD Wildfire Recovery and Resilience Grant H-21738CA.

## License

Code: MIT License (see `LICENSE`). Derived data in `data/derived/`: CC BY 4.0.

## Citation

Lambrou, N., Zhang, C., Kolden, C., Loukaitou-Sideris, A. (2026). Replication materials for "Masking Community Change: Measuring Long-Term Social Vulnerability Following California Wildfires" (Version 1.0.0) [Data set and code]. Zenodo. https://doi.org/[DOI]
