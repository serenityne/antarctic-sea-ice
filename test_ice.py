import csv

import numpy as np
import rasterio

from ice import frequency, run, summarize


def test_partial_ice_counts_less_toward_area():
    row = summarize(np.array([14, 15, 50, 120]), np.full(4, 100), 15)
    assert row['extent_km2'] == 200
    assert row['ice_area_km2'] == 65
    assert row['valid_grid_km2'] == 300


def test_missing_dates_do_not_count_as_open_water():
    hits = np.array([0, 0, 3, 12], dtype='uint8')
    valid = np.array([0, 9, 4, 12], dtype='uint8')
    assert frequency(hits, valid).tolist() == [255, 0, 75, 100]


def test_year(tmp_path):
    run(tmp_path)
    with (tmp_path / 'snapshots.csv').open() as stream:
        rows = list(csv.DictReader(stream))
    assert len(rows) == 36
    for row in rows:
        assert 46_000_000 < int(row['valid_grid_km2']) < 48_000_000
        assert 0 < int(row['ice_area_km2']) <= int(row['extent_km2'])
    with rasterio.open(tmp_path / 'ice_frequency.tif') as src:
        assert src.crs.to_epsg() == 3412
        assert src.read(1, masked=True).max() == 100
