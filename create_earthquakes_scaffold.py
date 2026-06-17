#!/usr/bin/env python3
"""Create the earthquake_api project scaffold in the current workspace.

Usage:
  python create_earthquake_scaffold.py
"""

from pathlib import Path

ROOT = Path(__file__).resolve().parent
PROJECT = ROOT / "earthquake_api"
DATA = PROJECT / "data"
SQL = PROJECT / "sql"

README_CONTENT = """# Earthquake API

Generated scaffold for earthquake analytics backend.

## Structure
- `earthquake_api/ingest.py` - CSV ingest pipeline
- `earthquake_api/sql/schema.sql` - SQLite schema
- `earthquake_api/data/` - generated CSV outputs
- `earthquake_api/earthquakes.db` - SQLite database
"""

SCHEMA_CONTENT = """PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS sources (
    source_id INTEGER PRIMARY KEY,
    net TEXT NOT NULL,
    mag_source TEXT,
    status TEXT,
    UNIQUE(net, mag_source, status)
);

CREATE TABLE IF NOT EXISTS events (
    event_id TEXT PRIMARY KEY,
    event_time TEXT NOT NULL,
    updated_time TEXT,
    event_type TEXT,
    source_id INTEGER,
    FOREIGN KEY(source_id) REFERENCES sources(source_id)
);

CREATE TABLE IF NOT EXISTS locations (
    event_id TEXT PRIMARY KEY,
    latitude REAL NOT NULL,
    longitude REAL NOT NULL,
    place TEXT,
    location_source TEXT,
    FOREIGN KEY(event_id) REFERENCES events(event_id)
);

CREATE TABLE IF NOT EXISTS measurements (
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
    FOREIGN KEY(event_id) REFERENCES events(event_id)
);

CREATE TABLE IF NOT EXISTS dataset_membership (
    event_id TEXT NOT NULL,
    dataset_name TEXT NOT NULL,
    first_seen TEXT,
    last_seen TEXT,
    PRIMARY KEY(event_id, dataset_name),
    FOREIGN KEY(event_id) REFERENCES events(event_id)
);

CREATE INDEX IF NOT EXISTS idx_events_time ON events(event_time);
CREATE INDEX IF NOT EXISTS idx_measurements_mag ON measurements(mag);
CREATE INDEX IF NOT EXISTS idx_locations_lat_lon ON locations(latitude, longitude);
CREATE INDEX IF NOT EXISTS idx_dataset_name ON dataset_membership(dataset_name);
"""

GITIGNORE_CONTENT = """__pycache__/
*.pyc
.venv/
venv/
.env
*.db
.DS_Store
"""


def write_if_missing(path: Path, content: str) -> None:
    if path.exists():
        print(f"skip   {path}")
        return
    path.write_text(content, encoding="utf-8")
    print(f"create {path}")


def main() -> None:
    PROJECT.mkdir(exist_ok=True)
    DATA.mkdir(parents=True, exist_ok=True)
    SQL.mkdir(parents=True, exist_ok=True)

    write_if_missing(ROOT / "README.md", README_CONTENT)
    write_if_missing(PROJECT / "sql" / "schema.sql", SCHEMA_CONTENT)
    write_if_missing(PROJECT / ".gitignore", GITIGNORE_CONTENT)

    ingest_path = PROJECT / "ingest.py"
    if not ingest_path.exists():
        ingest_path.write_text(
            "#!/usr/bin/env python3\n\"\"\"Placeholder ingest script.\"\"\"\n\nprint('Use your existing ingest.py implementation.')\n",
            encoding="utf-8",
        )
        print(f"create {ingest_path}")
    else:
        print(f"skip   {ingest_path}")

    print("\nScaffold ready.")


if __name__ == "__main__":
    main()

