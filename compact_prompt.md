# FASTAPI EARTHQUAKE PROJECT PROMPT (COMPACT EXECUTION VERSION)

Act as a senior backend engineer. Build a complete FastAPI project in the current workspace using:
- [all_day.csv](all_day.csv)
- [query.csv](query.csv)

## Goal
Implement an end-to-end earthquake analytics backend with:
1. CSV normalization
2. SQL schema creation
3. Data ingestion + validation
4. 12 API endpoints
5. Basic tests and docs

## Tech Stack
- Python 3.11+
- FastAPI
- SQLite
- SQLAlchemy
- Pydantic

## Requirements

### A) Validate Input Files
- Confirm both CSV files exist.
- Confirm exact 22-column header order:
  time, latitude, longitude, depth, mag, magType, nst, gap, dmin, rms, net, id, updated, place, type, horizontalError, depthError, magError, magNst, status, locationSource, magSource
- Fail fast with clear error if mismatch.

### B) Normalize into 5 CSV Outputs
Create these files:
1. events.csv
2. locations.csv
3. measurements.csv
4. sources.csv
5. dataset_membership.csv

Rules:
- event_id from id
- canonical event per event_id uses latest updated
- sources unique by (net, magSource, status) with deterministic source_id assignment
- dataset_membership keeps provenance for all_day/query
- preserve empty values as null/empty

### C) Create SQL Schema
Create 5 tables:
- sources
- events
- locations
- measurements
- dataset_membership

Constraints:
- PK/FK enforced
- indexes for event_time, mag, latitude/longitude, dataset_name
- schema is rerunnable (drop/recreate)
- SQLite foreign keys enabled

### D) Build Ingestion Pipeline
Implement command to:
1. validate headers
2. split/normalize CSVs
3. create DB schema
4. bulk load in dependency order
5. validate counts + FK integrity
6. print summary:
- canonical unique events
- all_day membership count
- query membership count
- overlap count

### E) Build 12 FastAPI Endpoints
Implement:
1. GET /api/earthquakes
2. GET /api/earthquakes/{id}
3. GET /api/earthquakes/search
4. GET /api/stats/summary
5. GET /api/stats/magnitude-distribution
6. GET /api/stats/daily-trends
7. GET /api/stats/top-events
8. GET /api/stats/by-region
9. GET /api/stats/hotspots
10. GET /api/compare/datasets
11. GET /api/compare/magnitude-changes
12. GET /api/earthquakes/both

Behavior:
- pagination + sorting
- filters for magnitude/depth/date and optional geo radius
- consistent response schema
- proper HTTP errors for bad params/not found
- empty result handling

### F) Tests and Docs
Add:
- basic unit tests for header validation and dedup logic
- one API smoke test
- README with exact run steps:
  - ingestion command
  - API start command
  - test command
- sample curl calls for at least 4 endpoints

## Output Format Expected
1. Project tree
2. Created/updated files
3. Key assumptions
4. How to run
5. Validation results

Execute all steps now in the workspace and do not stop at planning. If any dependency is missing, install it and continue.
