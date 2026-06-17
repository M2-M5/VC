# Bootstrap Script Setup

Run the following PowerShell block to create the scaffold script and execute it.

```powershell
@'
#!/usr/bin/env python3
"""Bootstrap earthquake_api project structure and database.

Creates these items under <base_dir>/<project_name>:
- sql/schema.sql
- data/sources.csv
- data/events.csv
- data/locations.csv
- data/measurements.csv
- data/dataset_membership.csv
- earthquakes.db
- ingest.py (placeholder if missing)
- README.md (placeholder if missing)
- .gitignore (if missing)

It intentionally does not create all_day.csv or query.csv.
"""

from __future__ import annotations

import argparse
import sqlite3
from pathlib import Path

SCHEMA_SQL = """PRAGMA foreign_keys = ON;

DROP TABLE IF EXISTS dataset_membership;
DROP TABLE IF EXISTS measurements;
DROP TABLE IF EXISTS locations;
DROP TABLE IF EXISTS events;
DROP TABLE IF EXISTS sources;

CREATE TABLE sources (
    source_id INTEGER PRIMARY KEY,
    net TEXT NOT NULL,
    mag_source TEXT,
    status TEXT,
    UNIQUE(net, mag_source, status)
);

CREATE TABLE events (
    event_id TEXT PRIMARY KEY,
    event_time TEXT NOT NULL,
    updated_time TEXT,
    event_type TEXT,
    source_id INTEGER NOT NULL,
    FOREIGN KEY (source_id) REFERENCES sources(source_id)
);

CREATE TABLE locations (
    event_id TEXT PRIMARY KEY,
    latitude REAL NOT NULL,
    longitude REAL NOT NULL,
    place TEXT,
    location_source TEXT,
    FOREIGN KEY (event_id) REFERENCES events(event_id)
);

CREATE TABLE measurements (
    event_id TEXT PRIMARY KEY,
    depth REAL,
    mag REAL,
    mag_type TEXT,
    nst INTEGER,
    gap REAL,
    dmin REAL,
    rms REAL,
    horizontal_error REAL,
    depth_error REAL,
    mag_error REAL,
    mag_nst INTEGER,
    FOREIGN KEY (event_id) REFERENCES events(event_id)
);

CREATE TABLE dataset_membership (
    event_id TEXT NOT NULL,
    dataset_name TEXT NOT NULL,
    first_seen TEXT,
    last_seen TEXT,
    PRIMARY KEY (event_id, dataset_name),
    FOREIGN KEY (event_id) REFERENCES events(event_id)
);

CREATE INDEX idx_events_time ON events(event_time);
CREATE INDEX idx_locations_geo ON locations(latitude, longitude);
CREATE INDEX idx_measurements_mag ON measurements(mag);
CREATE INDEX idx_dataset_name ON dataset_membership(dataset_name);
"""

CSV_HEADERS = {
    "sources.csv": "source_id,net,mag_source,status",
    "events.csv": "event_id,event_time,updated_time,event_type,source_id",
    "locations.csv": "event_id,latitude,longitude,place,location_source",
    "measurements.csv": "event_id,depth,mag,mag_type,nst,gap,dmin,rms,horizontal_error,depth_error,mag_error,mag_nst",
    "dataset_membership.csv": "event_id,dataset_name,first_seen,last_seen",
}

GITIGNORE = """__pycache__/
*.pyc
*.db
"""

README = """# earthquake_api

Bootstrap-generated project skeleton.

## Run bootstrap
python create_earthquake_scaffold.py --base-dir . --project-name earthquake_api
"""

INGEST_PLACEHOLDER = """# Placeholder ingest script.
# Replace with your full ingestion pipeline when ready.

if __name__ == '__main__':
    print('ingest.py placeholder: implement ingestion logic here')
"""

def write_text_if_missing(path: Path, content: str) -> bool:
    if path.exists():
        return False
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
    return True

def write_csv_headers_if_missing(data_dir: Path) -> tuple[int, int]:
    created = 0
    existing = 0
    for filename, header in CSV_HEADERS.items():
        p = data_dir / filename
        if p.exists():
            existing += 1
            continue
        p.write_text(header + "\n", encoding="utf-8")
        created += 1
    return created, existing

def init_db_if_missing(db_path: Path, schema_path: Path) -> bool:
    if db_path.exists():
        return False
    schema = schema_path.read_text(encoding="utf-8")
    conn = sqlite3.connect(db_path)
    try:
        conn.executescript(schema)
        conn.commit()
    finally:
        conn.close()
    return True

def main() -> None:
    parser = argparse.ArgumentParser(description="Create earthquake_api scaffold")
    parser.add_argument("--base-dir", default=".", help="Parent directory for the project")
    parser.add_argument("--project-name", default="earthquake_api", help="Project folder name")
    args = parser.parse_args()

    project_dir = Path(args.base_dir).resolve() / args.project_name
    sql_dir = project_dir / "sql"
    data_dir = project_dir / "data"

    sql_dir.mkdir(parents=True, exist_ok=True)
    data_dir.mkdir(parents=True, exist_ok=True)

    created_schema = write_text_if_missing(sql_dir / "schema.sql", SCHEMA_SQL)
    created_readme = write_text_if_missing(project_dir / "README.md", README)
    created_gitignore = write_text_if_missing(project_dir / ".gitignore", GITIGNORE)
    created_ingest = write_text_if_missing(project_dir / "ingest.py", INGEST_PLACEHOLDER)

    csv_created, csv_existing = write_csv_headers_if_missing(data_dir)
    db_created = init_db_if_missing(project_dir / "earthquakes.db", sql_dir / "schema.sql")

    print(f"Project directory: {project_dir}")
    print(f"schema.sql created: {created_schema}")
    print(f"README.md created: {created_readme}")
    print(f".gitignore created: {created_gitignore}")
    print(f"ingest.py created: {created_ingest}")
    print(f"CSV files created: {csv_created}, existing: {csv_existing}")
    print(f"earthquakes.db created: {db_created}")
    print("Done. (all_day.csv and query.csv intentionally not created)")

if __name__ == "__main__":
    main()
'@ | Set-Content -Path "C:\Users\Admin\Documents\20260616\create_earthquake_scaffold.py" -Encoding UTF8

python "C:\Users\Admin\Documents\20260616\create_earthquake_scaffold.py" --base-dir "C:\Users\Admin\Documents\20260616" --project-name "earthquake_api"
```

### prompt ###
Create a file named bootstrap.md in the workspace root.

The file should be clean Markdown and contain:

1) A title:
# Bootstrap Script Setup

2) A short sentence:
Run the following PowerShell block to create the scaffold script and execute it.

3) One fenced PowerShell code block that includes:
- A PowerShell here-string starting with @' and ending with '@
- Inside that here-string, full Python script content for create_earthquake_scaffold.py
- The Python script must:
  - create earthquake_api/sql/schema.sql
  - create earthquake_api/data/sources.csv
  - create earthquake_api/data/events.csv
  - create earthquake_api/data/locations.csv
  - create earthquake_api/data/measurements.csv
  - create earthquake_api/data/dataset_membership.csv
  - create earthquake_api/earthquakes.db from schema.sql
  - create placeholder ingest.py, README.md, and .gitignore if missing
  - be idempotent (safe to run multiple times)
  - not create all_day.csv or query.csv
- After the here-string, include:
  Set-Content -Path "C:\Users\Admin\Documents\20260616\create_earthquake_scaffold.py" -Encoding UTF8
- Then run:
  python "C:\Users\Admin\Documents\20260616\create_earthquake_scaffold.py" --base-dir "C:\Users\Admin\Documents\20260616" --project-name "earthquake_api"

Formatting requirements:
- Use a single fenced code block with language tag powershell
- Keep content ASCII
- Do not add extra sections or commentary
- Save directly to bootstrap.md