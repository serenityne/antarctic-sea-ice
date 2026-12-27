import csv
from datetime import datetime
from pathlib import Path

import numpy as np
import rasterio
from rasterio.warp import reproject, Resampling
from pyproj import Proj

ROOT = Path(__file__).resolve().parent
CUTOFF = 15
NODATA = 255


def cell_areas(grid):
    projection = Proj(grid.crs)
    rows, cols = np.indices(grid.shape)
    x = grid.transform.c + (cols + 0.5) * grid.transform.a
    y = grid.transform.f + (rows + 0.5) * grid.transform.e
    lon, lat = projection(x, y, inverse=True)
    scale = projection.get_factors(lon, lat).areal_scale
    # Polar stereographic pixels cover less ground further from the pole.
    return abs(grid.transform.determinant) / 1_000_000 / scale


def summarize(concentration, areas, cutoff):
    valid = concentration <= 100
    ice = valid & (concentration >= cutoff)
    extent = areas[ice].sum()
    area = (areas[ice] * concentration[ice] / 100).sum()
    return {
        'cutoff_pct': cutoff,
        'valid_grid_km2': round(areas[valid].sum()),
        'extent_km2': round(extent),
        'ice_area_km2': round(area),
    }


def frequency(hits, observations):
    percent = np.full(hits.shape, NODATA, dtype='uint8')
    seen = observations > 0
    percent[seen] = np.rint(100.0 * hits[seen] / observations[seen])
    return percent


def read_concentration(path, grid):
    with rasterio.open(path) as src:
        if src.crs.to_epsg() not in (3412, 3976):
            raise ValueError(f'Unexpected projection in {path.name}')

        shape = grid['height'], grid['width']
        if src.crs == grid['crs'] and src.transform == grid['transform'] and src.shape == shape:
            return src.read(1)

        # December uses a different datum. Zero is open water, so keep it valid.
        aligned, _ = reproject(
            rasterio.band(src, 1),
            np.empty(shape, dtype='uint8'),
            dst_transform=grid['transform'],
            dst_crs=grid['crs'],
            src_nodata=120,
            dst_nodata=NODATA,
            resampling=Resampling.nearest,
        )
        return aligned


def run(out=ROOT / 'results'):
    out.mkdir(exist_ok=True, parents=True)
    files = [ROOT / 'data' / f'2023{month:02}15.tif' for month in range(1, 13)]
    with rasterio.open(files[0]) as grid:
        if grid.crs.to_epsg() != 3412 or grid.res != (6250, 6250):
            raise ValueError('Expected the 6.25 km south polar grid')
        profile = grid.profile.copy()
        shape = grid.shape
        areas = cell_areas(grid)

    observations = np.zeros(shape, dtype='uint8')
    hits = np.zeros_like(observations)
    records = []
    for path in files:
        date = datetime.strptime(path.stem, '%Y%m%d').date()
        concentration = read_concentration(path, profile)
        valid = concentration <= 100
        observations += valid
        hits += valid & (concentration >= CUTOFF)
        for cutoff in (10, CUTOFF, 30):
            stats = summarize(concentration, areas, cutoff)
            records.append({'date': date, **stats})

    with (out / 'snapshots.csv').open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=records[0].keys(), lineterminator='\n')
        writer.writeheader()
        writer.writerows(records)

    profile.update(nodata=NODATA, compress='deflate')
    layers = {
        'observations': observations,
        'ice_frequency': frequency(hits, observations),
    }
    for name, pixels in layers.items():
        with rasterio.open(out / f'{name}.tif', 'w', **profile) as dst:
            dst.write(pixels, 1)
            dst.update_tags(source='University of Bremen ASI AMSR2 v5.4', cutoff_pct=CUTOFF)


if __name__ == '__main__':
    run()
