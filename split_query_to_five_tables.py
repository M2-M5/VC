#!/usr/bin/env python3
"""
Transform query.csv into three normalized CSV files:
1. earthquakes.csv — one row per earthquake
2. regions.csv — regional summaries (grouped by region)
3. hotspots.csv — grid-based hotspot clusters (50km grid)
"""

import csv
import math
from pathlib import Path
from collections import defaultdict

# Files in same directory as script
SCRIPT_DIR = Path(__file__).resolve().parent
INPUT_CSV = SCRIPT_DIR / "query.csv"
OUTPUT_DIR = SCRIPT_DIR / "data"

def extract_region(place):
    """Extract region name from place field (last comma-separated part)."""
    if place and ',' in place:
        return place.split(',')[-1].strip()
    return "Unknown"

def extract_day_date(iso_timestamp):
    """Extract YYYY-MM-DD from ISO timestamp."""
    return iso_timestamp[:10]

def grid_cell(lat, lon, grid_size_km=50):
    """Compute grid cell ID for given lat/lon."""
    degrees_per_km = 1 / 111.32
    cell_degrees = grid_size_km * degrees_per_km
    cell_lat = int(lat / cell_degrees)
    cell_lon = int(lon / cell_degrees)
    return f"G{cell_lat}_{cell_lon}"

def main():
    # Create output directory
    OUTPUT_DIR.mkdir(exist_ok=True)
    
    # Verify input file exists
    if not INPUT_CSV.exists():
        print(f"ERROR: {INPUT_CSV} not found")
        print(f"Expected location: {INPUT_CSV.resolve()}")
        return
    
    # Data structures for aggregation
    earthquakes = []
    region_data = defaultdict(lambda: {
        'earthquakes': [],
        'magnitudes': [],
        'lats': [],
        'lons': []
    })
    hotspot_data = defaultdict(lambda: {
        'earthquakes': [],
        'magnitudes': []
    })
    
    # Read query.csv
    print(f"Reading {INPUT_CSV}...")
    
    try:
        with INPUT_CSV.open('r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            row_count = 0
            
            for row in reader:
                row_count += 1
                
                # Extract key fields
                event_id = row.get('id', '')
                time = row.get('time', '')
                lat_str = row.get('latitude', '0')
                lon_str = row.get('longitude', '0')
                mag_str = row.get('mag', '0')
                place = row.get('place', '')
                
                try:
                    lat = float(lat_str) if lat_str else 0
                    lon = float(lon_str) if lon_str else 0
                    mag = float(mag_str) if mag_str else 0
                except ValueError:
                    lat, lon, mag = 0, 0, 0
                
                # Build earthquakes record
                earthquake_record = {
                    'id': event_id,
                    'time': time,
                    'latitude': lat,
                    'longitude': lon,
                    'depth': row.get('depth', ''),
                    'mag': mag,
                    'magType': row.get('magType', ''),
                    'nst': row.get('nst', ''),
                    'gap': row.get('gap', ''),
                    'dmin': row.get('dmin', ''),
                    'rms': row.get('rms', ''),
                    'net': row.get('net', ''),
                    'updated': row.get('updated', ''),
                    'place': place,
                    'type': row.get('type', ''),
                    'horizontalError': row.get('horizontalError', ''),
                    'depthError': row.get('depthError', ''),
                    'magError': row.get('magError', ''),
                    'magNst': row.get('magNst', ''),
                    'status': row.get('status', ''),
                    'locationSource': row.get('locationSource', ''),
                    'magSource': row.get('magSource', ''),
                    'source': 'query',
                    'region': extract_region(place),
                    'day_date': extract_day_date(time)
                }
                earthquakes.append(earthquake_record)
                
                # Aggregate by region
                region = extract_region(place)
                region_data[region]['earthquakes'].append(event_id)
                region_data[region]['magnitudes'].append(mag)
                region_data[region]['lats'].append(lat)
                region_data[region]['lons'].append(lon)
                
                # Aggregate by hotspot (grid cell)
                cell_id = grid_cell(lat, lon, 50)
                hotspot_data[cell_id]['earthquakes'].append(event_id)
                hotspot_data[cell_id]['magnitudes'].append(mag)
            
            print(f"✓ Read {row_count} rows from query.csv")
    
    except Exception as e:
        print(f"ERROR reading file: {e}")
        return
    
    if not earthquakes:
        print("ERROR: No data read from query.csv")
        return
    
    # Write earthquakes.csv
    earthquakes_file = OUTPUT_DIR / "earthquakes.csv"
    print(f"Writing {earthquakes_file} ({len(earthquakes)} rows)...")
    
    with earthquakes_file.open('w', newline='', encoding='utf-8') as f:
        fieldnames = [
            'id', 'time', 'latitude', 'longitude', 'depth', 'mag', 'magType',
            'nst', 'gap', 'dmin', 'rms', 'net', 'updated', 'place', 'type',
            'horizontalError', 'depthError', 'magError', 'magNst', 'status',
            'locationSource', 'magSource', 'source', 'region', 'day_date'
        ]
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(earthquakes)
    
    # Write regions.csv
    regions_file = OUTPUT_DIR / "regions.csv"
    print(f"Writing {regions_file} ({len(region_data)} regions)...")
    
    regions_rows = []
    for region_name, data in sorted(region_data.items()):
        mags = data['magnitudes']
        lats = data['lats']
        lons = data['lons']
        
        region_row = {
            'region_name': region_name,
            'earthquake_count': len(data['earthquakes']),
            'avg_magnitude': round(sum(mags) / len(mags), 2) if mags else 0,
            'max_magnitude': max(mags) if mags else 0,
            'min_latitude': min(lats) if lats else 0,
            'max_latitude': max(lats) if lats else 0,
            'min_longitude': min(lons) if lons else 0,
            'max_longitude': max(lons) if lons else 0,
            'center_latitude': round(sum(lats) / len(lats), 4) if lats else 0,
            'center_longitude': round(sum(lons) / len(lons), 4) if lons else 0,
            'source': 'query'
        }
        regions_rows.append(region_row)
    
    with regions_file.open('w', newline='', encoding='utf-8') as f:
        fieldnames = [
            'region_name', 'earthquake_count', 'avg_magnitude', 'max_magnitude',
            'min_latitude', 'max_latitude', 'min_longitude', 'max_longitude',
            'center_latitude', 'center_longitude', 'source'
        ]
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(regions_rows)
    
    # Write hotspots.csv
    hotspots_file = OUTPUT_DIR / "hotspots.csv"
    print(f"Writing {hotspots_file} ({len(hotspot_data)} hotspots)...")
    
    hotspots_rows = []
    for grid_id, data in sorted(hotspot_data.items()):
        mags = data['magnitudes']
        count = len(data['earthquakes'])
        
        # Classify density
        if count >= 50:
            density = 'high'
        elif count >= 20:
            density = 'medium'
        else:
            density = 'low'
        
        # Parse grid_id to get approximate center
        parts = grid_id.replace('G', '').split('_')
        cell_lat = int(parts[0]) if len(parts) > 0 else 0
        cell_lon = int(parts[1]) if len(parts) > 1 else 0
        
        degrees_per_km = 1 / 111.32
        cell_degrees = 50 * degrees_per_km
        
        hotspot_row = {
            'grid_id': grid_id,
            'grid_size_km': 50,
            'center_latitude': round(cell_lat * cell_degrees, 4),
            'center_longitude': round(cell_lon * cell_degrees, 4),
            'min_latitude': round((cell_lat - 0.5) * cell_degrees, 4),
            'max_latitude': round((cell_lat + 0.5) * cell_degrees, 4),
            'min_longitude': round((cell_lon - 0.5) * cell_degrees, 4),
            'max_longitude': round((cell_lon + 0.5) * cell_degrees, 4),
            'earthquake_count': count,
            'avg_magnitude': round(sum(mags) / len(mags), 2) if mags else 0,
            'max_magnitude': max(mags) if mags else 0,
            'density': density,
            'source': 'query'
        }
        hotspots_rows.append(hotspot_row)
    
    with hotspots_file.open('w', newline='', encoding='utf-8') as f:
        fieldnames = [
            'grid_id', 'grid_size_km', 'center_latitude', 'center_longitude',
            'min_latitude', 'max_latitude', 'min_longitude', 'max_longitude',
            'earthquake_count', 'avg_magnitude', 'max_magnitude', 'density', 'source'
        ]
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(hotspots_rows)
    
    print(f"\n✓ Created earthquakes.csv with {len(earthquakes)} rows")
    print(f"✓ Created regions.csv with {len(regions_rows)} rows")
    print(f"✓ Created hotspots.csv with {len(hotspots_rows)} rows")
    print(f"✓ All files saved to {OUTPUT_DIR}")

if __name__ == "__main__":
    main()
