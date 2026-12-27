# Antarctic sea ice in 12 snapshots

How much of the ocean inside the ice edge is actually ice? This project compares two ways to measure sea ice from University of Bremen AMSR2 ASI v5.4 concentration data, sampled on the 15th of each month in 2023.

| Date | Extent at 15% | Concentration-weighted area |
|---|---:|---:|
| 15 February | 1.83 million km² | 1.42 million km² |
| 15 September | 16.48 million km² | 14.68 million km² |

These were the smallest and largest sampled extents. Daily extremes can fall between observations. One year of snapshots cannot establish a climate trend.

On 15 September, raising the concentration cutoff from 15% to 30% removes about **351,000 km²** from the measured extent, but only **77,000 km²** from the weighted area. The difference comes from the cells near the ice edge.

For example, take a 40 km² cell with 25% ice. At a 15% cutoff it adds 40 km² to extent and 10 km² to area. At 30%, it drops out of both totals. The [full table](results/snapshots.csv) includes all three cutoffs for each date.

## Reading the map

Open **SeaIce.qgs** in QGIS. Switch between February and September to see how far the ice edge moved. Light colours indicate higher concentrations.

The frequency layer answers a different question. How often did a cell reach at least 15% ice? A value of 75 could mean nine dates out of twelve or six out of eight. Check the observation count layer to see which denominator was used. Cells without any observations are masked.

## Run offline

With Python 3.12 in a virtual environment, close QGIS and run from the project folder.

```sh
python -m pip install -r requirements.txt
python ice.py
python -m pytest -q
```

After dependencies are installed, all inputs are local. The analysis rewrites the two output rasters and the table.

## Spatial checks

- The first eleven rasters use EPSG:3412. December uses EPSG:3976. Rasterio aligns it to January with nearest-neighbour resampling, keeping zero concentration valid.
- Values from 0 to 100 represent estimated concentration in percent. Code 120 is excluded. Land and gaps are never treated as ice-free ocean. Valid coverage varies, so gaps can bias comparisons.
- The 6.25 km polar stereographic grid distorts area. The script divides projected cell area by the PROJ areal scale at the centre of each cell. This approximates ground area without resampling concentrations onto a second analysis grid.
- Frequency measures how often ice appeared on the sampled dates. It cannot distinguish the same drifting ice from new ice formation.

## Data credit

University of Bremen, Institute of Environmental Physics, Gunnar Spreen and Christian Melsheimer. AMSR2 ASI Antarctic sea ice concentration, version 5.4. [Product and citation instructions](https://seaice.uni-bremen.de/sea-ice-concentration/amsre-amsr2) · [User guide](https://data.seaice.uni-bremen.de/amsr2/ASIuserguide.pdf)

Spreen, Kaleschke and Heygster (2008), [Sea ice remote sensing using AMSR-E 89-GHz channels](https://doi.org/10.1029/2005JC003384).

The original GeoTIFF files were renamed by date. [sources.csv](sources.csv) lists each URL and SHA-256 checksum. Source data remain subject to the provider's terms.
