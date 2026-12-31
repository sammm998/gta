"""Hämtar OpenStreetMap-data (ODbL) för staden i STAD (se config.py).

Källor (publika, läses anonymt):
 * Daylight-distributionen av OSM på AWS Open Data - alla taggar (lanes, signals ...)
 * Overture Maps på AWS Open Data - byggnadsytor + höjder (OSM m.fl., ODbL)
Körs:  python tools/map/fetch_osm.py [way|node|relation|building|part|segment|infra]
"""
import os, sys, time
for k in ('AWS_ACCESS_KEY_ID', 'AWS_SECRET_ACCESS_KEY', 'AWS_SESSION_TOKEN'):
    os.environ.pop(k, None)
import duckdb
from config import RAW, W, S, E, N

DL = "s3://daylight-openstreetmap/parquet/osm_features/release=v1.58/type=%s/*"
OV = "s3://overturemaps-us-west-2/release/2026-12-16.0/theme=%s/type=%s/*"


def con():
    c = duckdb.connect()
    c.execute(f"LOAD httpfs; LOAD spatial; SET s3_region='us-west-2'; SET threads=3; SET memory_limit='{os.environ.get('MEM', '4GB')}'; SET preserve_insertion_order=false")
    return c


def daylight(kind):
    # Byggnader kommer från Overture (har höjder); här behövs bara vägar, räls m.m.
    out = f'{RAW}/osm_{kind}.parquet'
    con().execute(f"""COPY (SELECT id, tags, wkt, min_lon, max_lon, min_lat, max_lat
      FROM read_parquet('{DL % kind}')
      WHERE max_lon > {W} AND min_lon < {E} AND max_lat > {S} AND min_lat < {N} AND tags['building'] IS NULL)
      TO '{out}' (FORMAT parquet, COMPRESSION zstd)""")


def overture(theme, typ, cols):
    out = f'{RAW}/ov_{typ}.parquet'
    con().execute(f"""COPY (SELECT id, {cols}, ST_AsWKB(geometry) AS wkb
      FROM read_parquet('{OV % (theme, typ)}')
      WHERE bbox.xmax > {W} AND bbox.xmin < {E} AND bbox.ymax > {S} AND bbox.ymin < {N})
      TO '{out}' (FORMAT parquet, COMPRESSION zstd)""")


UTS = ', facade_color, facade_material, roof_color, roof_material, roof_height, roof_direction, roof_orientation'   # hur huset ser ut, där någon ritat in det
JOBS = {
    'way': lambda: daylight('way'), 'node': lambda: daylight('node'), 'relation': lambda: daylight('relation'),
    'building': lambda: overture('buildings', 'building', 'names.primary AS name, subtype, class, height, num_floors, min_height, roof_shape, has_parts, sources[1].dataset AS src' + UTS),
    'part': lambda: overture('buildings', 'building_part', 'building_id, height, num_floors, min_height, roof_shape' + UTS),
    'infra': lambda: overture('base', 'infrastructure', 'subtype, class, height, source_tags'),
    'land': lambda: overture('base', 'land', 'subtype, class, source_tags'),
    'land_use': lambda: overture('base', 'land_use', 'subtype, class, names.primary AS name'),
    'water': lambda: overture('base', 'water', 'subtype, class, names.primary AS name'),
}
if __name__ == '__main__':
    os.makedirs(RAW, exist_ok=True)
    for j in sys.argv[1:] or JOBS:
        t = time.time(); JOBS[j](); print(j, 'klar', round(time.time() - t), 's', flush=True)
