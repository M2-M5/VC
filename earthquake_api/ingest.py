import csv
import sqlite3
from collections import defaultdict
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Tuple

ROOT = Path(__file__).resolve().parent
WORKSPACE_ROOT = ROOT.parent
INPUT_FILES = {
    "all_day": WORKSPACE_ROOT / "all_day.csv",
    "query": WORKSPACE_ROOT / "query.csv",
}
OUTPUT_DIR = ROOT / "data"
DB_PATH = ROOT / "earthquakes.db"
SCHEMA_PATH = ROOT / "sql" / "schema.sql"

EXPECTED_COLUMNS = [
    "time",
    "latitude",
    "longitude",
    "depth",
    "mag",
    "magType",
    "nst",
    "gap",
    "dmin",
    "rms",
    "net",
    "id",
    "updated",
    "place",
    "type",
    "horizontalError",
    "depthError",
    "magError",
    "magNst",
    "status",
    "locationSource",
    "magSource",
]


def parse_timestamp(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def to_float(value: str) -> Optional[float]:
    if value is None or value == "":
        return None
    return float(value)


def to_int(value: str) -> Optional[int]:
    if value is None or value == "":
        return None
    return int(float(value))


def validate_headers(path: Path) -> None:
    with path.open("r", encoding="utf-8", newline="") as f:
        reader = csv.reader(f)
        headers = next(reader)

    if headers != EXPECTED_COLUMNS:
        raise ValueError(
            f"Header mismatch in {path.name}.\nExpected: {EXPECTED_COLUMNS}\nActual: {headers}"
        )


def read_rows() -> Tuple[List[Dict[str, str]], Dict[Tuple[str, str], Dict[str, str]]]:
    all_rows: List[Dict[str, str]] = []
    membership: Dict[Tuple[str, str], Dict[str, str]] = {}

    for dataset_name, path in INPUT_FILES.items():
        validate_headers(path)
        with path.open("r", encoding="utf-8", newline="") as f:
            reader = csv.DictReader(f)
            for row in reader:
                event_id = row["id"]
                row["_dataset"] = dataset_name
                all_rows.append(row)

                key = (event_id, dataset_name)
                event_time = row["time"]
                updated_time = row["updated"]

                if key not in membership:
                    membership[key] = {
                        "event_id": event_id,
                        "dataset_name": dataset_name,
                        "first_seen": event_time,
                        "last_seen": updated_time,
                    }
                else:
                    if parse_timestamp(event_time) < parse_timestamp(membership[key]["first_seen"]):
                        membership[key]["first_seen"] = event_time
                    if parse_timestamp(updated_time) > parse_timestamp(membership[key]["last_seen"]):
                        membership[key]["last_seen"] = updated_time

    return all_rows, membership


def pick_canonical_rows(rows: List[Dict[str, str]]) -> Dict[str, Dict[str, str]]:
    canonical: Dict[str, Dict[str, str]] = {}

    for row in rows:
        event_id = row["id"]
        if event_id not in canonical:
            canonical[event_id] = row
            continue

        current_best = canonical[event_id]
        if parse_timestamp(row["updated"]) > parse_timestamp(current_best["updated"]):
            canonical[event_id] = row

    return canonical


def build_sources(canonical_rows: Dict[str, Dict[str, str]]) -> Tuple[Dict[Tuple[str, str, str], int], List[Dict[str, str]]]:
    tuples = {
        (
            row.get("net", ""),
            row.get("magSource", ""),
            row.get("status", ""),
        )
        for row in canonical_rows.values()
    }

    sorted_tuples = sorted(tuples)
    source_map: Dict[Tuple[str, str, str], int] = {}
    source_rows: List[Dict[str, str]] = []

    for idx, source_tuple in enumerate(sorted_tuples, start=1):
        net, mag_source, status = source_tuple
        source_map[source_tuple] = idx
        source_rows.append(
            {
                "source_id": str(idx),
                "net": net,
                "mag_source": mag_source,
                "status": status,
            }
        )

    return source_map, source_rows


def write_csv(path: Path, headers: List[str], rows: List[Dict[str, Optional[str]]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=headers)
        writer.writeheader()
        writer.writerows(rows)


def split_to_normalized_csvs(
    canonical_rows: Dict[str, Dict[str, str]],
    membership: Dict[Tuple[str, str], Dict[str, str]],
) -> Dict[str, int]:
    source_map, source_rows = build_sources(canonical_rows)

    event_rows: List[Dict[str, str]] = []
    location_rows: List[Dict[str, Optional[str]]] = []
    measurement_rows: List[Dict[str, Optional[str]]] = []

    for event_id in sorted(canonical_rows.keys()):
        row = canonical_rows[event_id]
        source_tuple = (row.get("net", ""), row.get("magSource", ""), row.get("status", ""))

        event_rows.append(
            {
                "event_id": event_id,
                "event_time": row["time"],
                "updated_time": row.get("updated", ""),
                "event_type": row.get("type", ""),
                "source_id": str(source_map[source_tuple]),
            }
        )

        location_rows.append(
            {
                "event_id": event_id,
                "latitude": row.get("latitude", ""),
                "longitude": row.get("longitude", ""),
                "place": row.get("place", ""),
                "location_source": row.get("locationSource", ""),
            }
        )

        measurement_rows.append(
            {
                "event_id": event_id,
                "depth": row.get("depth", ""),
                "mag": row.get("mag", ""),
                "mag_type": row.get("magType", ""),
                "nst": row.get("nst", ""),
                "gap": row.get("gap", ""),
                "dmin": row.get("dmin", ""),
                "rms": row.get("rms", ""),
                "horizontal_error": row.get("horizontalError", ""),
                "depth_error": row.get("depthError", ""),
                "mag_error": row.get("magError", ""),
                "mag_nst": row.get("magNst", ""),
            }
        )

    membership_rows = [membership[key] for key in sorted(membership.keys())]

    write_csv(
        OUTPUT_DIR / "sources.csv",
        ["source_id", "net", "mag_source", "status"],
        source_rows,
    )
    write_csv(
        OUTPUT_DIR / "events.csv",
        ["event_id", "event_time", "updated_time", "event_type", "source_id"],
        event_rows,
    )
    write_csv(
        OUTPUT_DIR / "locations.csv",
        ["event_id", "latitude", "longitude", "place", "location_source"],
        location_rows,
    )
    write_csv(
        OUTPUT_DIR / "measurements.csv",
        [
            "event_id",
            "depth",
            "mag",
            "mag_type",
            "nst",
            "gap",
            "dmin",
            "rms",
            "horizontal_error",
            "depth_error",
            "mag_error",
            "mag_nst",
        ],
        measurement_rows,
    )
    write_csv(
        OUTPUT_DIR / "dataset_membership.csv",
        ["event_id", "dataset_name", "first_seen", "last_seen"],
        membership_rows,
    )

    return {
        "sources": len(source_rows),
        "events": len(event_rows),
        "locations": len(location_rows),
        "measurements": len(measurement_rows),
        "dataset_membership": len(membership_rows),
    }


def create_tables(conn: sqlite3.Connection) -> None:
    schema_sql = SCHEMA_PATH.read_text(encoding="utf-8")
    conn.executescript(schema_sql)


def load_tables(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()

    with (OUTPUT_DIR / "sources.csv").open("r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        cur.executemany(
            """
            INSERT INTO sources (source_id, net, mag_source, status)
            VALUES (?, ?, ?, ?)
            """,
            [
                (
                    int(row["source_id"]),
                    row["net"],
                    row["mag_source"],
                    row["status"],
                )
                for row in reader
            ],
        )

    with (OUTPUT_DIR / "events.csv").open("r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        cur.executemany(
            """
            INSERT INTO events (event_id, event_time, updated_time, event_type, source_id)
            VALUES (?, ?, ?, ?, ?)
            """,
            [
                (
                    row["event_id"],
                    row["event_time"],
                    row["updated_time"],
                    row["event_type"],
                    int(row["source_id"]),
                )
                for row in reader
            ],
        )

    with (OUTPUT_DIR / "locations.csv").open("r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        cur.executemany(
            """
            INSERT INTO locations (event_id, latitude, longitude, place, location_source)
            VALUES (?, ?, ?, ?, ?)
            """,
            [
                (
                    row["event_id"],
                    float(row["latitude"]),
                    float(row["longitude"]),
                    row["place"],
                    row["location_source"],
                )
                for row in reader
            ],
        )

    with (OUTPUT_DIR / "measurements.csv").open("r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        cur.executemany(
            """
            INSERT INTO measurements (
                event_id, depth, mag, mag_type, nst, gap, dmin, rms,
                horizontal_error, depth_error, mag_error, mag_nst
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            [
                (
                    row["event_id"],
                    to_float(row["depth"]),
                    to_float(row["mag"]),
                    row["mag_type"],
                    to_int(row["nst"]),
                    to_float(row["gap"]),
                    to_float(row["dmin"]),
                    to_float(row["rms"]),
                    to_float(row["horizontal_error"]),
                    to_float(row["depth_error"]),
                    to_float(row["mag_error"]),
                    to_int(row["mag_nst"]),
                )
                for row in reader
            ],
        )

    with (OUTPUT_DIR / "dataset_membership.csv").open("r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        cur.executemany(
            """
            INSERT INTO dataset_membership (event_id, dataset_name, first_seen, last_seen)
            VALUES (?, ?, ?, ?)
            """,
            [
                (
                    row["event_id"],
                    row["dataset_name"],
                    row["first_seen"],
                    row["last_seen"],
                )
                for row in reader
            ],
        )

    conn.commit()


def validate(conn: sqlite3.Connection, expected_counts: Dict[str, int]) -> None:
    cur = conn.cursor()

    table_map = {
        "sources": "sources",
        "events": "events",
        "locations": "locations",
        "measurements": "measurements",
        "dataset_membership": "dataset_membership",
    }

    for key, table in table_map.items():
        db_count = cur.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
        expected = expected_counts[key]
        if db_count != expected:
            raise RuntimeError(
                f"Validation failed for {table}: expected {expected}, got {db_count}"
            )

    orphan_count = cur.execute(
        """
        SELECT COUNT(*)
        FROM dataset_membership dm
        LEFT JOIN events e ON e.event_id = dm.event_id
        WHERE e.event_id IS NULL
        """
    ).fetchone()[0]

    if orphan_count != 0:
        raise RuntimeError(f"Validation failed: found {orphan_count} orphan memberships")


def main() -> None:
    rows, membership = read_rows()
    canonical_rows = pick_canonical_rows(rows)
    csv_counts = split_to_normalized_csvs(canonical_rows, membership)

    if DB_PATH.exists():
        DB_PATH.unlink()

    conn = sqlite3.connect(DB_PATH)
    try:
        conn.execute("PRAGMA foreign_keys = ON")
        create_tables(conn)
        load_tables(conn)
        validate(conn, csv_counts)
    finally:
        conn.close()

    all_day_count = sum(1 for m in membership.values() if m["dataset_name"] == "all_day")
    query_count = sum(1 for m in membership.values() if m["dataset_name"] == "query")
    overlap_count = len(set(k[0] for k in membership.keys() if k[1] == "all_day") & set(k[0] for k in membership.keys() if k[1] == "query"))

    print("Split and load completed.")
    print(f"Unique canonical events: {csv_counts['events']}")
    print(f"Dataset membership rows: {csv_counts['dataset_membership']}")
    print(f"Membership all_day rows: {all_day_count}")
    print(f"Membership query rows: {query_count}")
    print(f"Overlap event IDs across datasets: {overlap_count}")
    print(f"SQLite DB: {DB_PATH}")
    print(f"Normalized CSV dir: {OUTPUT_DIR}")


if __name__ == "__main__":
    main()
