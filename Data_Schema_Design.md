# Data Schema Design for Earthquake Analytics API

**Date:** June 16, 2026  
**Purpose:** Define database tables and relationships to support all 12 endpoints

---

## Overview

The schema uses **SQLite** with 3 core tables:
1. **earthquakes** — Main earthquake records (from both CSVs)
2. **regions** — Derived/cached regional summaries for `/api/stats/by-region`
3. **hotspots** — Derived/cached grid-based clusters for `/api/stats/hotspots`

---

## Table 1: earthquakes

**Purpose:** Store all earthquake records from both `all_day.csv` and `query.csv`

**Data Type & Constraints:**

```sql
CREATE TABLE earthquakes (
    id TEXT PRIMARY KEY,
    time TEXT NOT NULL,                      -- ISO 8601 format, indexed
    latitude REAL NOT NULL,                  -- decimal degrees
    longitude REAL NOT NULL,                 -- decimal degrees
    depth REAL,                              -- kilometers
    mag REAL,                                -- magnitude
    magType TEXT,                            -- magnitude type (ml, mb, md, etc.)
    nst INTEGER,                             -- number of stations
    gap REAL,                                -- azimuthal gap
    dmin REAL,                               -- minimum distance
    rms REAL,                                -- RMS of residuals
    net TEXT,                                -- network code (ak, us, hv, tx, etc.)
    updated TEXT,                            -- ISO 8601, last update time
    place TEXT,                              -- location description
    type TEXT,                               -- event type (earthquake, quarry, blast, etc.)
    horizontalError REAL,                    -- horizontal error (km)
    depthError REAL,                         -- depth error (km) - nullable
    magError REAL,                           -- magnitude error - nullable
    magNst INTEGER,                          -- number of stations for magnitude
    status TEXT,                             -- automatic, reviewed, etc.
    locationSource TEXT,                     -- source of location data
    magSource TEXT,                          -- source of magnitude data
    
    -- Tracking fields
    source TEXT NOT NULL,                    -- 'all_day' or 'query'
    data_hash TEXT,                          -- SHA256 hash of all fields (for dedup)
    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
    
    -- Derived fields (for faster queries)
    region TEXT,                             -- extracted from place (e.g., "Alaska", "Japan")
    day_date TEXT                            -- YYYY-MM-DD extracted from time
);
```

**Indexes:**

```sql
CREATE INDEX idx_earthquakes_time ON earthquakes(time);
CREATE INDEX idx_earthquakes_mag ON earthquakes(mag);
CREATE INDEX idx_earthquakes_depth ON earthquakes(depth);
CREATE INDEX idx_earthquakes_location ON earthquakes(latitude, longitude);
CREATE INDEX idx_earthquakes_place ON earthquakes(place);
CREATE INDEX idx_earthquakes_region ON earthquakes(region);
CREATE INDEX idx_earthquakes_day_date ON earthquakes(day_date);
CREATE INDEX idx_earthquakes_source ON earthquakes(source);
CREATE INDEX idx_earthquakes_data_hash ON earthquakes(data_hash);
```

**Row Count Expectations:**
- `all_day.csv`: ~1,250 rows
- `query.csv`: ~980 rows
- **After dedup (Option B):** ~1,560 total rows

---

## Table 2: regions

**Purpose:** Cache regional summaries for faster `/api/stats/by-region` queries

**Data Type & Constraints:**

```sql
CREATE TABLE regions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    region_name TEXT NOT NULL UNIQUE,        -- "Alaska", "Japan", etc.
    earthquake_count INTEGER,                -- total earthquakes in region
    avg_magnitude REAL,                      -- average magnitude
    max_magnitude REAL,
    min_latitude REAL,                       -- bounding box
    max_latitude REAL,
    min_longitude REAL,
    max_longitude REAL,
    
    -- Metadata
    center_latitude REAL,                    -- computed center of region
    center_longitude REAL,
    last_updated TEXT DEFAULT CURRENT_TIMESTAMP,
    source TEXT                              -- 'all_day', 'query', or 'both'
);
```

**Indexes:**

```sql
CREATE INDEX idx_regions_name ON regions(region_name);
CREATE INDEX idx_regions_source ON regions(source);
```

**Population Strategy:**
- Extract region name from `place` field (e.g., "Alaska" from "84 km NNW of Karluk, Alaska")
- Refresh daily or on-demand via endpoint call
- OR pre-compute at bulk load time

**Sample Data:**

| region_name | earthquake_count | avg_magnitude | min_latitude | max_latitude | min_longitude | max_longitude |
|-------------|-----------------|---------------|----|--------|--------|--------|
| Alaska      | 480             | 1.2           | 50.2 | 71.3 | -175.5 | -130.0 |
| Japan       | 150             | 2.8           | 30.0 | 45.5 | 130.0  | 145.0  |
| Texas       | 95              | 1.5           | 26.0 | 36.5 | -106.0 | -93.5  |

---

## Table 3: hotspots

**Purpose:** Cache grid-based hotspot clusters for faster `/api/stats/hotspots` queries

**Data Type & Constraints:**

```sql
CREATE TABLE hotspots (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    grid_id TEXT NOT NULL UNIQUE,            -- e.g., "G001", "G002"
    grid_size_km INTEGER NOT NULL,           -- 25, 50, 100, or 200 km
    
    -- Grid center
    center_latitude REAL NOT NULL,
    center_longitude REAL NOT NULL,
    
    -- Grid bounds
    min_latitude REAL,
    max_latitude REAL,
    min_longitude REAL,
    max_longitude REAL,
    
    -- Statistics
    earthquake_count INTEGER,
    avg_magnitude REAL,
    max_magnitude REAL,
    density TEXT,                            -- 'low', 'medium', 'high'
    
    -- Metadata
    last_updated TEXT DEFAULT CURRENT_TIMESTAMP,
    source TEXT                              -- 'all_day', 'query', or 'both'
);
```

**Indexes:**

```sql
CREATE INDEX idx_hotspots_grid_id ON hotspots(grid_id);
CREATE INDEX idx_hotspots_grid_size ON hotspots(grid_size_km);
CREATE INDEX idx_hotspots_location ON hotspots(center_latitude, center_longitude);
CREATE INDEX idx_hotspots_density ON hotspots(density);
```

**Population Strategy:**
- Divide world into grid cells (25km, 50km, 100km, 200km options)
- Count earthquakes per cell
- Calculate center, bounds, and statistics
- Classify as 'low', 'medium', 'high' based on count thresholds
- Pre-compute at load time for each grid size

**Sample Data:**

| grid_id | grid_size_km | center_latitude | center_longitude | earthquake_count | avg_magnitude | density |
|---------|----------|-------|----|--------|-----|--------|
| G001    | 50       | 58.3  | -154.8 | 45 | 1.1 | high   |
| G002    | 50       | 37.9  | 95.3   | 28 | 4.8 | medium |
| G003    | 50       | 28.9  | -99.1  | 5  | 2.0 | low    |

---

## Derived Fields & Computation

### Region Extraction
**Input:** `place` field (e.g., "84 km NNW of Karluk, Alaska")  
**Logic:** Extract last comma-separated component  
**Output:** `region` = "Alaska"

```python
def extract_region(place):
    if place and ',' in place:
        return place.split(',')[-1].strip()
    return "Unknown"
```

### Day Date Extraction
**Input:** `time` field (e.g., "2026-06-16T14:34:48.989Z")  
**Logic:** Extract YYYY-MM-DD part  
**Output:** `day_date` = "2026-06-16"

```python
def extract_day_date(iso_timestamp):
    return iso_timestamp[:10]  # YYYY-MM-DD
```

### Data Hash (Deduplication)
**Input:** All earthquake fields except `id`  
**Logic:** SHA256 hash of concatenated field values  
**Purpose:** Identify duplicates between `all_day.csv` and `query.csv`

```python
import hashlib
def compute_data_hash(row):
    key = f"{row['time']}|{row['latitude']}|{row['longitude']}|{row['mag']}"
    return hashlib.sha256(key.encode()).hexdigest()
```

---

## Endpoint-to-Table Mapping

| Endpoint | Table(s) | Query Type |
|----------|----------|-----------|
| `GET /api/earthquakes` | earthquakes | SELECT with LIMIT OFFSET |
| `GET /api/earthquakes/{id}` | earthquakes | SELECT WHERE id = ? |
| `GET /api/earthquakes/search` | earthquakes | SELECT WHERE magnitude BETWEEN ... AND time BETWEEN ... AND location WITHIN ... |
| `GET /api/stats/summary` | earthquakes | COUNT, MIN, MAX, AVG aggregate |
| `GET /api/stats/magnitude-distribution` | earthquakes | COUNT GROUP BY magnitude bins |
| `GET /api/stats/daily-trends` | earthquakes | COUNT, AVG GROUP BY day_date |
| `GET /api/stats/top-events` | earthquakes | SELECT ORDER BY mag DESC LIMIT 20 |
| `GET /api/stats/by-region` | regions | SELECT * (pre-computed) |
| `GET /api/stats/hotspots` | hotspots | SELECT * WHERE grid_size_km = ? (pre-computed) |
| `GET /api/compare/datasets` | earthquakes | SELECT WHERE source = 'all_day' UNION SELECT WHERE source = 'query' |
| `GET /api/compare/magnitude-changes` | earthquakes | Compare by data_hash, aggregate magnitude differences |
| `GET /api/earthquakes/both` | earthquakes | SELECT with source tracking |

---

## Data Loading Strategy

### Step 1: Load `all_day.csv`
```
1. Create table earthquakes
2. Read all_day.csv
3. For each row:
   - Compute region, day_date, data_hash
   - Set source = 'all_day'
   - INSERT into earthquakes
4. Log: rows loaded = X
```

### Step 2: Load `query.csv` (Deduplication - Option B)
```
1. Read query.csv
2. For each row:
   - Compute data_hash
   - Check if data_hash exists in earthquakes table
   - If NOT exists:
     - Set source = 'query'
     - INSERT into earthquakes
   - Else: skip (duplicate)
3. Log: rows loaded = Y, skipped = Z
```

### Step 3: Pre-compute Regional Summaries
```
1. GROUP earthquakes BY region
2. Calculate COUNT, AVG(mag), MIN(lat), MAX(lat), MIN(lon), MAX(lon)
3. INSERT into regions table
4. Log: regions created = N
```

### Step 4: Pre-compute Hotspots (for each grid size)
```
For each grid_size_km in [25, 50, 100, 200]:
  1. Define grid cells globally (lat -90 to 90, lon -180 to 180)
  2. For each cell:
     - Count earthquakes within bounds
     - Calculate center latitude, longitude
     - Calculate AVG(mag), MAX(mag)
     - Classify density
  3. Insert into hotspots WHERE grid_size_km = value
4. Log: hotspots created for each grid size
```

---

## Storage & Performance Estimates

| Table | Rows | Index Size | Data Size | Total |
|-------|------|-----------|-----------|-------|
| earthquakes | ~1,560 | ~200 KB | ~2 MB | ~2.2 MB |
| regions | ~45 | ~10 KB | ~50 KB | ~60 KB |
| hotspots | ~2,000 (all grid sizes) | ~150 KB | ~500 KB | ~650 KB |
| **Total** | | | | **~2.9 MB** |

**Query Performance:**
- Single row lookup (`/earthquakes/{id}`): **<1ms** (primary key index)
- Range query (`/earthquakes/search`): **<50ms** (multi-index)
- Aggregation (`/stats/summary`): **<100ms** (full table scan)
- Pre-computed (`/stats/by-region`): **<5ms** (direct lookup)

---

## NULL Handling Policy

| Field | Treatment | API Response |
|-------|-----------|--------------|
| `depthError` | Allow NULL | Return `null` if NULL |
| `magError` | Allow NULL | Return `null` if NULL |
| `magNst` | Default to 0 | Return 0 if NULL |
| `region` | Default to "Unknown" | Return "Unknown" if unparseable |
| All others | NOT NULL | Validation at insert time |

---

## Migration Path (if needed)

If requirements change:
1. Use SQLAlchemy Alembic for schema migrations
2. Create migrations for:
   - Adding new columns (e.g., computed scores)
   - Renaming fields
   - Adding new derived tables
3. Never delete columns (mark as deprecated instead)

---

## Appendix: Sample SQL Queries

### Summary Stats
```sql
SELECT COUNT(*) as total,
       MIN(mag) as min_mag,
       MAX(mag) as max_mag,
       AVG(mag) as avg_mag,
       MIN(time) as earliest,
       MAX(time) as latest
FROM earthquakes
WHERE source = 'all_day';
```

### Magnitude Distribution (Bins)
```sql
SELECT 
  CASE 
    WHEN mag < 0.5 THEN '0.0-0.5'
    WHEN mag < 1.0 THEN '0.5-1.0'
    WHEN mag < 1.5 THEN '1.0-1.5'
    ELSE '5.0-5.5'
  END as range,
  COUNT(*) as count
FROM earthquakes
WHERE source = 'all_day'
GROUP BY range
ORDER BY mag;
```

### Daily Trends
```sql
SELECT day_date,
       COUNT(*) as count,
       AVG(mag) as avg_magnitude,
       MAX(mag) as max_magnitude
FROM earthquakes
WHERE source = 'all_day'
GROUP BY day_date
ORDER BY day_date;
```

### Comparison (Duplicates)
```sql
SELECT data_hash,
       COUNT(*) as occurrence,
       GROUP_CONCAT(source) as sources
FROM earthquakes
GROUP BY data_hash
HAVING COUNT(*) > 1;
```

---

**End of Schema Document**
