# Data dictionary: data/derived/fires59_turnover.csv

One row per fire (n = 59). Suffix `_2018` refers to the 2018 SVI release and ACS 2014–2018; suffix `_2022` refers to the 2022 SVI release and ACS 2018–2022.

| Column | Definition |
|---|---|
| fire_id | CAL FIRE incident number, or complex name where records were merged |
| fire | Fire name |
| year | Year the fire started |
| res_structures_damaged_destroyed | Residential structures with Major (25–50%) or Destroyed (>50%) damage in DINS |
| ntracts_2018, ntracts_2022 | Census tracts intersecting the footprint (2010 and 2020 geographies) |
| RPL_THEMES_* | Overall SVI percentile rank (national), averaged within the footprint and weighted by each tract's area inside it |
| RPL_THEME1_* to RPL_THEME4_* | SVI theme ranks, area-weighted as above: 1 Socioeconomic Status, 2 Household Characteristics, 3 Racial & Ethnic Minority Status, 4 Housing Type & Transportation |
| delta_RPL_* | 2018 rank minus 2022 rank; positive values mean measured vulnerability decreased |
| E_TOTPOP_*, E_HU_*, E_HH_* | Area-weighted population, housing units and households inside the footprint (SVI files) |
| E_TOTPOP_pct_change, E_HU_pct_change, E_HH_pct_change | Percent change, 2018 to 2022 |
| tot_*, own_* | Area-weighted occupied units and owner-occupied units (ACS B25038) |
| recent_* | Area-weighted householders who moved in recently (2015 or later in the 2014–2018 data; 2018 or later in the 2018–2022 data) |
| pre2000_* | Area-weighted householders who moved in before 2000 |
| relative_retention_pre2000_hh | (pre2000_2022 / pre2000_2018) divided by the statewide ratio (0.833) |
| recent_arrival_share_2014_18, recent_arrival_share_2018_22 | recent_* divided by tot_* |
| recent_arrival_change_vs_state | Change in recent-arrival share minus the statewide change (+0.070) |
| owner_share_2014_18, owner_share_2018_22, owner_share_change | Owner-occupied share of occupied units and its change |
| trajectory | Recovery trajectory: SVI falls or rises (delta_RPL_THEMES) crossed with relative retention at or above 0.8 (largely retained) or below 0.8 (turnover) |

Footprint notes: the BEU Lightning Complex footprint combines the River and Carmel fire perimeters, and the Cache Fire footprint is approximated from its damaged structures (see README).
