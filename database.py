"""Database layer for DAMAC Property Hub using SQLite with relational tables."""

from __future__ import annotations

import json
import os
import shutil
import sqlite3
from contextlib import contextmanager
from datetime import date, datetime
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "damac_database.db"
UPLOADS_DIR = BASE_DIR / "uploads"
PROJECTS_UPLOADS_DIR = UPLOADS_DIR / "projects"
BROCHURES_UPLOADS_DIR = UPLOADS_DIR / "brochures"
FLOORPLANS_UPLOADS_DIR = UPLOADS_DIR / "floorplans"
OTHER_UPLOADS_DIR = UPLOADS_DIR / "other"

SALES_STATUS_OPTIONS = [
    "Currently selling",
    "Limited availability",
    "Sold out",
    "Not launched",
    "Sales status unverified",
]

CONSTRUCTION_STATUS_OPTIONS = [
    "Off-plan",
    "Under construction",
    "Near completion",
    "Ready to move in",
    "Completed",
    "Construction status unverified",
]

BEDROOM_OPTIONS = ["Studio", "1BR", "2BR", "3BR", "4BR", "5BR", "6BR", "7BR"]
PROPERTY_TYPE_OPTIONS = ["Apartment", "Villa", "Townhouse", "Penthouse"]
UNIT_AVAILABILITY_OPTIONS = ["Available", "Reserved", "Sold", "Unavailable", "Unverified"]
CONFIG_AVAILABILITY_OPTIONS = ["Available", "Limited", "Sold out", "Unverified"]

AMENITY_CATEGORIES = [
    "Swimming pools",
    "Gym and fitness",
    "Sports facilities",
    "Children's play areas",
    "Parks and gardens",
    "Restaurants and cafes",
    "Retail",
    "Wellness and spa",
    "Security",
    "Parking",
    "Entertainment",
    "Community facilities",
    "Other",
]

DOCUMENT_CATEGORIES = [
    "Project brochures",
    "Floor plans",
    "Masterplans",
    "Price lists",
    "Payment plans",
    "Unit availability sheets",
    "Construction updates",
    "Other PDFs and images",
]


def ensure_directories() -> None:
    """Create required upload subdirectories if they do not exist."""
    for folder in (
        UPLOADS_DIR,
        PROJECTS_UPLOADS_DIR,
        BROCHURES_UPLOADS_DIR,
        FLOORPLANS_UPLOADS_DIR,
        OTHER_UPLOADS_DIR,
    ):
        folder.mkdir(parents=True, exist_ok=True)


def now_iso() -> str:
    """Return current local timestamp formatted cleanly."""
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def today_iso() -> str:
    """Return current date in YYYY-MM-DD format."""
    return date.today().isoformat()


@contextmanager
def get_connection(db_path: Path = DB_PATH):
    """Context manager yielding a SQLite connection with foreign keys enabled."""
    ensure_directories()
    conn = sqlite3.connect(str(db_path), timeout=30.0, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db(db_path: Path = DB_PATH) -> None:
    """Initialize all relational SQLite tables and indexes."""
    ensure_directories()
    with get_connection(db_path) as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS projects (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL UNIQUE,
                slug TEXT,
                developer TEXT DEFAULT 'DAMAC Properties',
                description TEXT,
                community TEXT,
                exact_location TEXT,
                full_address TEXT,
                google_maps_url TEXT,
                project_launch_date TEXT,
                sales_launch_date TEXT,
                property_category TEXT,
                project_type TEXT,
                building_cluster_info TEXT,
                sales_status TEXT DEFAULT 'Sales status unverified',
                construction_status TEXT DEFAULT 'Construction status unverified',
                expected_handover_date TEXT,
                actual_handover_date TEXT,
                construction_progress REAL,
                status_last_verified TEXT,
                starting_price REAL,
                starting_price_note TEXT,
                image_path TEXT,
                nearby_metro TEXT,
                nearby_malls TEXT,
                nearby_schools TEXT,
                nearby_hospitals TEXT,
                nearby_airports TEXT,
                major_roads TEXT,
                travel_times TEXT,
                info_last_verified TEXT,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS unit_configurations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                project_id INTEGER NOT NULL,
                unit_type TEXT NOT NULL,
                bedrooms TEXT NOT NULL,
                property_type TEXT NOT NULL,
                min_area_sqft REAL,
                max_area_sqft REAL,
                starting_price_aed REAL,
                max_price_aed REAL,
                price_per_sqft REAL,
                availability TEXT DEFAULT 'Unverified',
                available_units_count INTEGER,
                source_url TEXT,
                last_verified TEXT,
                updated_at TEXT NOT NULL,
                FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS individual_units (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                project_id INTEGER NOT NULL,
                unit_number TEXT NOT NULL,
                bedrooms TEXT NOT NULL,
                floor TEXT,
                property_type TEXT NOT NULL,
                area_sqft REAL,
                selling_price_aed REAL,
                price_per_sqft REAL,
                view_type TEXT,
                availability TEXT DEFAULT 'Unverified',
                payment_plan TEXT,
                handover_date TEXT,
                source_note TEXT,
                last_updated TEXT NOT NULL,
                FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE CASCADE,
                UNIQUE (project_id, unit_number)
            );

            CREATE TABLE IF NOT EXISTS payment_plans (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                project_id INTEGER NOT NULL,
                plan_name TEXT NOT NULL DEFAULT 'Standard Payment Plan',
                booking_pct REAL DEFAULT 0.0,
                during_construction_pct REAL DEFAULT 0.0,
                on_handover_pct REAL DEFAULT 0.0,
                post_handover_pct REAL DEFAULT 0.0,
                installments_json TEXT DEFAULT '[]',
                description TEXT,
                is_verified INTEGER DEFAULT 0,
                source_url TEXT,
                updated_at TEXT NOT NULL,
                FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS amenities (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL UNIQUE,
                category TEXT NOT NULL,
                description TEXT,
                is_custom INTEGER DEFAULT 0,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS project_amenities (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                project_id INTEGER NOT NULL,
                amenity_id INTEGER NOT NULL,
                notes TEXT,
                FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE CASCADE,
                FOREIGN KEY (amenity_id) REFERENCES amenities(id) ON DELETE CASCADE,
                UNIQUE (project_id, amenity_id)
            );

            CREATE TABLE IF NOT EXISTS documents (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                project_id INTEGER NOT NULL,
                title TEXT NOT NULL,
                category TEXT NOT NULL,
                file_name TEXT NOT NULL,
                file_path TEXT NOT NULL,
                file_type TEXT,
                file_size_bytes INTEGER,
                notes TEXT,
                uploaded_at TEXT NOT NULL,
                FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS price_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                project_id INTEGER NOT NULL,
                unit_config_id INTEGER,
                unit_configuration_label TEXT NOT NULL,
                previous_price_aed REAL,
                new_price_aed REAL NOT NULL,
                change_date TEXT NOT NULL,
                notes TEXT,
                source_url TEXT,
                FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE CASCADE,
                FOREIGN KEY (unit_config_id) REFERENCES unit_configurations(id) ON DELETE SET NULL
            );

            CREATE TABLE IF NOT EXISTS research_sources (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                project_id INTEGER NOT NULL,
                source_name TEXT NOT NULL,
                source_url TEXT NOT NULL,
                covered_fields TEXT,
                verified_date TEXT,
                notes TEXT,
                created_at TEXT NOT NULL,
                FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS project_notes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                project_id INTEGER NOT NULL,
                note_type TEXT NOT NULL DEFAULT 'Internal Note',
                content TEXT NOT NULL,
                author TEXT DEFAULT 'DAMAC Advisor',
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS app_settings (
                key TEXT PRIMARY KEY,
                value TEXT,
                updated_at TEXT NOT NULL
            );

            CREATE INDEX IF NOT EXISTS idx_unit_configs_project ON unit_configurations(project_id);
            CREATE INDEX IF NOT EXISTS idx_units_project ON individual_units(project_id);
            CREATE INDEX IF NOT EXISTS idx_payment_plans_project ON payment_plans(project_id);
            CREATE INDEX IF NOT EXISTS idx_documents_project ON documents(project_id);
            CREATE INDEX IF NOT EXISTS idx_price_history_project ON price_history(project_id);
            CREATE INDEX IF NOT EXISTS idx_sources_project ON research_sources(project_id);
            CREATE INDEX IF NOT EXISTS idx_notes_project ON project_notes(project_id);
            """
        )

        # Default settings if missing
        defaults = {
            "advisor_name": "DAMAC Private Advisor",
            "default_currency": "AED",
            "stale_verification_days": "60",
            "show_unverified_badges": "true",
            "company_label": "DAMAC Properties | Dubai",
        }
        ts = now_iso()
        for key, value in defaults.items():
            conn.execute(
                "INSERT OR IGNORE INTO app_settings (key, value, updated_at) VALUES (?, ?, ?)",
                (key, value, ts),
            )


def _rows_to_dicts(rows: Iterable[sqlite3.Row]) -> List[Dict[str, Any]]:
    return [dict(row) for row in rows]


# ---------------------------------------------------------------------------
# Settings CRUD
# ---------------------------------------------------------------------------

def get_all_settings(db_path: Path = DB_PATH) -> Dict[str, str]:
    with get_connection(db_path) as conn:
        rows = conn.execute("SELECT key, value FROM app_settings").fetchall()
    return {row["key"]: row["value"] for row in rows}


def update_setting(key: str, value: str, db_path: Path = DB_PATH) -> None:
    with get_connection(db_path) as conn:
        conn.execute(
            """
            INSERT INTO app_settings (key, value, updated_at)
            VALUES (?, ?, ?)
            ON CONFLICT(key) DO UPDATE SET value = excluded.value, updated_at = excluded.updated_at
            """,
            (key, str(value), now_iso()),
        )


# ---------------------------------------------------------------------------
# Projects CRUD & Queries
# ---------------------------------------------------------------------------

def get_all_projects(db_path: Path = DB_PATH) -> List[Dict[str, Any]]:
    with get_connection(db_path) as conn:
        rows = conn.execute(
            """
            SELECT p.*,
                   (SELECT MIN(uc.starting_price_aed)
                    FROM unit_configurations uc
                    WHERE uc.project_id = p.id AND uc.starting_price_aed IS NOT NULL AND uc.starting_price_aed > 0
                   ) AS min_config_price,
                   (SELECT COUNT(*) FROM unit_configurations uc WHERE uc.project_id = p.id) AS config_count,
                   (SELECT COALESCE(SUM(uc.available_units_count), 0)
                    FROM unit_configurations uc
                    WHERE uc.project_id = p.id AND uc.available_units_count IS NOT NULL
                   ) AS config_available_units,
                   (SELECT COUNT(*) FROM individual_units iu WHERE iu.project_id = p.id) AS total_inventory_units,
                   (SELECT COUNT(*) FROM individual_units iu WHERE iu.project_id = p.id AND iu.availability = 'Available') AS inventory_available_units,
                   (SELECT GROUP_CONCAT(DISTINCT uc.bedrooms) FROM unit_configurations uc WHERE uc.project_id = p.id) AS bedroom_list,
                   (SELECT GROUP_CONCAT(DISTINCT uc.property_type) FROM unit_configurations uc WHERE uc.project_id = p.id) AS config_property_types,
                   (SELECT pp.plan_name FROM payment_plans pp WHERE pp.project_id = p.id ORDER BY pp.id ASC LIMIT 1) AS primary_payment_plan,
                   (SELECT COUNT(*) FROM project_amenities pa WHERE pa.project_id = p.id) AS amenity_count
            FROM projects p
            ORDER BY p.updated_at DESC, p.name ASC
            """
        ).fetchall()
    return _rows_to_dicts(rows)


def get_project_by_id(project_id: int, db_path: Path = DB_PATH) -> Optional[Dict[str, Any]]:
    with get_connection(db_path) as conn:
        row = conn.execute("SELECT * FROM projects WHERE id = ?", (project_id,)).fetchone()
    return dict(row) if row else None


def get_project_by_name(name: str, db_path: Path = DB_PATH) -> Optional[Dict[str, Any]]:
    with get_connection(db_path) as conn:
        row = conn.execute("SELECT * FROM projects WHERE LOWER(name) = LOWER(?)", (name.strip(),)).fetchone()
    return dict(row) if row else None


def create_project(data: Dict[str, Any], db_path: Path = DB_PATH) -> int:
    """Create a new project and optionally record initial starting price in price_history."""
    ts = now_iso()
    name = (data.get("name") or "").strip()
    if not name:
        raise ValueError("Project name is required.")

    slug = name.lower().replace(" ", "-")
    fields = {
        "name": name,
        "slug": data.get("slug") or slug,
        "developer": data.get("developer") or "DAMAC Properties",
        "description": data.get("description") or "",
        "community": data.get("community") or "",
        "exact_location": data.get("exact_location") or "",
        "full_address": data.get("full_address") or "",
        "google_maps_url": data.get("google_maps_url") or "",
        "project_launch_date": data.get("project_launch_date") or "",
        "sales_launch_date": data.get("sales_launch_date") or "",
        "property_category": data.get("property_category") or "",
        "project_type": data.get("project_type") or "",
        "building_cluster_info": data.get("building_cluster_info") or "",
        "sales_status": data.get("sales_status") or "Sales status unverified",
        "construction_status": data.get("construction_status") or "Construction status unverified",
        "expected_handover_date": data.get("expected_handover_date") or "",
        "actual_handover_date": data.get("actual_handover_date") or "",
        "construction_progress": data.get("construction_progress"),
        "status_last_verified": data.get("status_last_verified") or "",
        "starting_price": data.get("starting_price"),
        "starting_price_note": data.get("starting_price_note") or "",
        "image_path": data.get("image_path") or "",
        "nearby_metro": data.get("nearby_metro") or "",
        "nearby_malls": data.get("nearby_malls") or "",
        "nearby_schools": data.get("nearby_schools") or "",
        "nearby_hospitals": data.get("nearby_hospitals") or "",
        "nearby_airports": data.get("nearby_airports") or "",
        "major_roads": data.get("major_roads") or "",
        "travel_times": data.get("travel_times") or "",
        "info_last_verified": data.get("info_last_verified") or "",
        "created_at": ts,
        "updated_at": ts,
    }
    cols = ", ".join(fields.keys())
    placeholders = ", ".join("?" for _ in fields)
    with get_connection(db_path) as conn:
        cur = conn.execute(
            f"INSERT INTO projects ({cols}) VALUES ({placeholders})",
            list(fields.values()),
        )
        project_id = int(cur.lastrowid)

        if fields["starting_price"] is not None and float(fields["starting_price"]) > 0:
            conn.execute(
                """
                INSERT INTO price_history (
                    project_id, unit_config_id, unit_configuration_label,
                    previous_price_aed, new_price_aed, change_date, notes, source_url
                ) VALUES (?, NULL, ?, NULL, ?, ?, ?, ?)
                """,
                (
                    project_id,
                    "Project Starting Price",
                    float(fields["starting_price"]),
                    today_iso(),
                    "Initial published starting price recorded",
                    data.get("source_url") or "",
                ),
            )
    return project_id


def update_project(
    project_id: int,
    updates: Dict[str, Any],
    price_change_note: str = "Updated project starting price",
    price_source_url: str = "",
    db_path: Path = DB_PATH,
) -> None:
    """Update project fields and log price_history if starting_price changes."""
    existing = get_project_by_id(project_id, db_path=db_path)
    if not existing:
        raise ValueError(f"Project id {project_id} does not exist.")

    allowed_cols = {
        "name",
        "slug",
        "developer",
        "description",
        "community",
        "exact_location",
        "full_address",
        "google_maps_url",
        "project_launch_date",
        "sales_launch_date",
        "property_category",
        "project_type",
        "building_cluster_info",
        "sales_status",
        "construction_status",
        "expected_handover_date",
        "actual_handover_date",
        "construction_progress",
        "status_last_verified",
        "starting_price",
        "starting_price_note",
        "image_path",
        "nearby_metro",
        "nearby_malls",
        "nearby_schools",
        "nearby_hospitals",
        "nearby_airports",
        "major_roads",
        "travel_times",
        "info_last_verified",
    }
    clean_updates = {k: v for k, v in updates.items() if k in allowed_cols}
    if not clean_updates:
        return

    clean_updates["updated_at"] = now_iso()

    old_price = existing.get("starting_price")
    new_price = clean_updates.get("starting_price", old_price)

    set_clause = ", ".join(f"{k} = ?" for k in clean_updates.keys())
    values = list(clean_updates.values()) + [project_id]

    with get_connection(db_path) as conn:
        conn.execute(f"UPDATE projects SET {set_clause} WHERE id = ?", values)

        if (
            "starting_price" in clean_updates
            and new_price is not None
            and float(new_price) > 0
            and (old_price is None or abs(float(new_price) - float(old_price)) > 1e-2)
        ):
            conn.execute(
                """
                INSERT INTO price_history (
                    project_id, unit_config_id, unit_configuration_label,
                    previous_price_aed, new_price_aed, change_date, notes, source_url
                ) VALUES (?, NULL, ?, ?, ?, ?, ?, ?)
                """,
                (
                    project_id,
                    "Project Starting Price",
                    float(old_price) if old_price is not None else None,
                    float(new_price),
                    today_iso(),
                    price_change_note,
                    price_source_url,
                ),
            )


def delete_project(project_id: int, remove_files: bool = True, db_path: Path = DB_PATH) -> None:
    """Delete a project and cascade delete related rows; optionally clean up uploaded files."""
    docs = get_project_documents(project_id, db_path=db_path)
    project = get_project_by_id(project_id, db_path=db_path)

    with get_connection(db_path) as conn:
        conn.execute("DELETE FROM projects WHERE id = ?", (project_id,))

    if remove_files:
        for doc in docs:
            fp = doc.get("file_path")
            if fp:
                target = Path(fp) if Path(fp).is_absolute() else (BASE_DIR / fp)
                if target.exists():
                    try:
                        target.unlink()
                    except OSError:
                        pass
        if project and project.get("image_path"):
            img = project["image_path"]
            target_img = Path(img) if Path(img).is_absolute() else (BASE_DIR / img)
            if target_img.exists() and "uploads" in str(img):
                try:
                    target_img.unlink()
                except OSError:
                    pass


def get_dashboard_metrics(db_path: Path = DB_PATH) -> Dict[str, int]:
    """Compute top-level KPI statistics for the main dashboard."""
    with get_connection(db_path) as conn:
        total = conn.execute("SELECT COUNT(*) FROM projects").fetchone()[0]
        off_plan = conn.execute(
            "SELECT COUNT(*) FROM projects WHERE construction_status = 'Off-plan'"
        ).fetchone()[0]
        ready = conn.execute(
            "SELECT COUNT(*) FROM projects WHERE construction_status IN ('Ready to move in', 'Completed')"
        ).fetchone()[0]
        under_construction = conn.execute(
            "SELECT COUNT(*) FROM projects WHERE construction_status IN ('Under construction', 'Near completion')"
        ).fetchone()[0]
        inv_available = conn.execute(
            "SELECT COUNT(*) FROM individual_units WHERE availability = 'Available'"
        ).fetchone()[0]
        cfg_available = conn.execute(
            "SELECT COALESCE(SUM(available_units_count), 0) FROM unit_configurations WHERE available_units_count IS NOT NULL"
        ).fetchone()[0]
        total_docs = conn.execute("SELECT COUNT(*) FROM documents").fetchone()[0]
    return {
        "total_projects": int(total),
        "off_plan_projects": int(off_plan),
        "ready_projects": int(ready),
        "under_construction_projects": int(under_construction),
        "available_inventory_units": int(inv_available),
        "available_config_units": int(cfg_available),
        "total_available_units": int(inv_available + cfg_available),
        "total_documents": int(total_docs),
    }


# ---------------------------------------------------------------------------
# Unit Configurations CRUD
# ---------------------------------------------------------------------------

def get_unit_configurations(project_id: int, db_path: Path = DB_PATH) -> List[Dict[str, Any]]:
    with get_connection(db_path) as conn:
        rows = conn.execute(
            """
            SELECT * FROM unit_configurations
            WHERE project_id = ?
            ORDER BY
                CASE bedrooms
                    WHEN 'Studio' THEN 0
                    WHEN '1BR' THEN 1
                    WHEN '2BR' THEN 2
                    WHEN '3BR' THEN 3
                    WHEN '4BR' THEN 4
                    WHEN '5BR' THEN 5
                    WHEN '6BR' THEN 6
                    WHEN '7BR' THEN 7
                    ELSE 99
                END,
                starting_price_aed ASC
            """,
            (project_id,),
        ).fetchall()
    return _rows_to_dicts(rows)


def add_unit_configuration(
    project_id: int,
    data: Dict[str, Any],
    record_price_history: bool = True,
    db_path: Path = DB_PATH,
) -> int:
    start_price = data.get("starting_price_aed")
    min_area = data.get("min_area_sqft")
    ppsf = data.get("price_per_sqft")
    if (ppsf is None or ppsf == 0) and start_price and min_area and float(min_area) > 0:
        ppsf = round(float(start_price) / float(min_area), 2)

    ts = now_iso()
    with get_connection(db_path) as conn:
        cur = conn.execute(
            """
            INSERT INTO unit_configurations (
                project_id, unit_type, bedrooms, property_type,
                min_area_sqft, max_area_sqft, starting_price_aed, max_price_aed,
                price_per_sqft, availability, available_units_count,
                source_url, last_verified, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                project_id,
                data.get("unit_type") or f"{data.get('bedrooms', '')} {data.get('property_type', '')}".strip(),
                data.get("bedrooms") or "1BR",
                data.get("property_type") or "Apartment",
                min_area,
                data.get("max_area_sqft"),
                start_price,
                data.get("max_price_aed"),
                ppsf,
                data.get("availability") or "Unverified",
                data.get("available_units_count"),
                data.get("source_url") or "",
                data.get("last_verified") or "",
                ts,
            ),
        )
        config_id = int(cur.lastrowid)

        if record_price_history and start_price is not None and float(start_price) > 0:
            label = f"{data.get('unit_type') or data.get('bedrooms')} ({data.get('property_type')})"
            conn.execute(
                """
                INSERT INTO price_history (
                    project_id, unit_config_id, unit_configuration_label,
                    previous_price_aed, new_price_aed, change_date, notes, source_url
                ) VALUES (?, ?, ?, NULL, ?, ?, ?, ?)
                """,
                (
                    project_id,
                    config_id,
                    label,
                    float(start_price),
                    data.get("last_verified") or today_iso(),
                    "Initial configuration price recorded",
                    data.get("source_url") or "",
                ),
            )
        conn.execute("UPDATE projects SET updated_at = ? WHERE id = ?", (ts, project_id))
    return config_id


def update_unit_configuration(
    config_id: int,
    updates: Dict[str, Any],
    price_note: str = "Updated unit configuration price",
    db_path: Path = DB_PATH,
) -> None:
    with get_connection(db_path) as conn:
        row = conn.execute("SELECT * FROM unit_configurations WHERE id = ?", (config_id,)).fetchone()
        if not row:
            raise ValueError(f"Unit configuration {config_id} not found.")
        existing = dict(row)

        old_price = existing.get("starting_price_aed")
        new_price = updates.get("starting_price_aed", old_price)
        min_area = updates.get("min_area_sqft", existing.get("min_area_sqft"))
        ppsf = updates.get("price_per_sqft")
        if ppsf is None and new_price and min_area and float(min_area) > 0:
            ppsf = round(float(new_price) / float(min_area), 2)
            updates["price_per_sqft"] = ppsf

        allowed = {
            "unit_type",
            "bedrooms",
            "property_type",
            "min_area_sqft",
            "max_area_sqft",
            "starting_price_aed",
            "max_price_aed",
            "price_per_sqft",
            "availability",
            "available_units_count",
            "source_url",
            "last_verified",
        }
        clean = {k: v for k, v in updates.items() if k in allowed}
        clean["updated_at"] = now_iso()

        set_clause = ", ".join(f"{k} = ?" for k in clean.keys())
        conn.execute(f"UPDATE unit_configurations SET {set_clause} WHERE id = ?", list(clean.values()) + [config_id])

        if (
            "starting_price_aed" in clean
            and new_price is not None
            and float(new_price) > 0
            and (old_price is None or abs(float(new_price) - float(old_price)) > 1e-2)
        ):
            label = f"{clean.get('unit_type', existing['unit_type'])} ({clean.get('property_type', existing['property_type'])})"
            conn.execute(
                """
                INSERT INTO price_history (
                    project_id, unit_config_id, unit_configuration_label,
                    previous_price_aed, new_price_aed, change_date, notes, source_url
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    existing["project_id"],
                    config_id,
                    label,
                    float(old_price) if old_price is not None else None,
                    float(new_price),
                    today_iso(),
                    price_note,
                    clean.get("source_url", existing.get("source_url") or ""),
                ),
            )
        conn.execute("UPDATE projects SET updated_at = ? WHERE id = ?", (now_iso(), existing["project_id"]))


def delete_unit_configuration(config_id: int, db_path: Path = DB_PATH) -> None:
    with get_connection(db_path) as conn:
        row = conn.execute("SELECT project_id FROM unit_configurations WHERE id = ?", (config_id,)).fetchone()
        conn.execute("DELETE FROM unit_configurations WHERE id = ?", (config_id,))
        if row:
            conn.execute("UPDATE projects SET updated_at = ? WHERE id = ?", (now_iso(), row["project_id"]))


# ---------------------------------------------------------------------------
# Individual Units (Inventory) CRUD
# ---------------------------------------------------------------------------

def get_individual_units(project_id: Optional[int] = None, db_path: Path = DB_PATH) -> List[Dict[str, Any]]:
    with get_connection(db_path) as conn:
        if project_id is not None:
            rows = conn.execute(
                """
                SELECT iu.*, p.name AS project_name
                FROM individual_units iu
                JOIN projects p ON p.id = iu.project_id
                WHERE iu.project_id = ?
                ORDER BY iu.last_updated DESC, iu.unit_number ASC
                """,
                (project_id,),
            ).fetchall()
        else:
            rows = conn.execute(
                """
                SELECT iu.*, p.name AS project_name
                FROM individual_units iu
                JOIN projects p ON p.id = iu.project_id
                ORDER BY iu.last_updated DESC, p.name ASC, iu.unit_number ASC
                """
            ).fetchall()
    return _rows_to_dicts(rows)


def upsert_individual_unit(data: Dict[str, Any], db_path: Path = DB_PATH) -> int:
    area = data.get("area_sqft")
    price = data.get("selling_price_aed")
    ppsf = data.get("price_per_sqft")
    if (ppsf is None or ppsf == 0) and price and area and float(area) > 0:
        ppsf = round(float(price) / float(area), 2)

    ts = now_iso()
    with get_connection(db_path) as conn:
        cur = conn.execute(
            """
            INSERT INTO individual_units (
                project_id, unit_number, bedrooms, floor, property_type,
                area_sqft, selling_price_aed, price_per_sqft, view_type,
                availability, payment_plan, handover_date, source_note, last_updated
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(project_id, unit_number) DO UPDATE SET
                bedrooms = excluded.bedrooms,
                floor = excluded.floor,
                property_type = excluded.property_type,
                area_sqft = excluded.area_sqft,
                selling_price_aed = excluded.selling_price_aed,
                price_per_sqft = excluded.price_per_sqft,
                view_type = excluded.view_type,
                availability = excluded.availability,
                payment_plan = excluded.payment_plan,
                handover_date = excluded.handover_date,
                source_note = excluded.source_note,
                last_updated = excluded.last_updated
            """,
            (
                int(data["project_id"]),
                str(data["unit_number"]).strip(),
                data.get("bedrooms") or "1BR",
                str(data.get("floor") or ""),
                data.get("property_type") or "Apartment",
                area,
                price,
                ppsf,
                data.get("view_type") or "",
                data.get("availability") or "Unverified",
                data.get("payment_plan") or "",
                data.get("handover_date") or "",
                data.get("source_note") or "",
                ts,
            ),
        )
        conn.execute("UPDATE projects SET updated_at = ? WHERE id = ?", (ts, int(data["project_id"])))
        return int(cur.lastrowid)


def update_individual_unit(unit_id: int, updates: Dict[str, Any], db_path: Path = DB_PATH) -> None:
    area = updates.get("area_sqft")
    price = updates.get("selling_price_aed")
    if updates.get("price_per_sqft") is None and price and area and float(area) > 0:
        updates["price_per_sqft"] = round(float(price) / float(area), 2)
    allowed = {
        "project_id",
        "unit_number",
        "bedrooms",
        "floor",
        "property_type",
        "area_sqft",
        "selling_price_aed",
        "price_per_sqft",
        "view_type",
        "availability",
        "payment_plan",
        "handover_date",
        "source_note",
    }
    clean = {k: v for k, v in updates.items() if k in allowed}
    clean["last_updated"] = now_iso()
    set_clause = ", ".join(f"{k} = ?" for k in clean.keys())
    with get_connection(db_path) as conn:
        conn.execute(f"UPDATE individual_units SET {set_clause} WHERE id = ?", list(clean.values()) + [unit_id])


def delete_individual_unit(unit_id: int, db_path: Path = DB_PATH) -> None:
    with get_connection(db_path) as conn:
        conn.execute("DELETE FROM individual_units WHERE id = ?", (unit_id,))


# ---------------------------------------------------------------------------
# Payment Plans CRUD
# ---------------------------------------------------------------------------

def get_payment_plans(project_id: int, db_path: Path = DB_PATH) -> List[Dict[str, Any]]:
    with get_connection(db_path) as conn:
        rows = conn.execute(
            "SELECT * FROM payment_plans WHERE project_id = ? ORDER BY id ASC",
            (project_id,),
        ).fetchall()
    result = []
    for row in rows:
        item = dict(row)
        try:
            item["installments"] = json.loads(item.get("installments_json") or "[]")
        except json.JSONDecodeError:
            item["installments"] = []
        result.append(item)
    return result


def save_payment_plan(project_id: int, data: Dict[str, Any], plan_id: Optional[int] = None, db_path: Path = DB_PATH) -> int:
    installments_json = json.dumps(data.get("installments", []))
    ts = now_iso()
    with get_connection(db_path) as conn:
        if plan_id:
            conn.execute(
                """
                UPDATE payment_plans SET
                    plan_name = ?, booking_pct = ?, during_construction_pct = ?,
                    on_handover_pct = ?, post_handover_pct = ?, installments_json = ?,
                    description = ?, is_verified = ?, source_url = ?, updated_at = ?
                WHERE id = ? AND project_id = ?
                """,
                (
                    data.get("plan_name") or "Standard Payment Plan",
                    float(data.get("booking_pct") or 0),
                    float(data.get("during_construction_pct") or 0),
                    float(data.get("on_handover_pct") or 0),
                    float(data.get("post_handover_pct") or 0),
                    installments_json,
                    data.get("description") or "",
                    1 if data.get("is_verified") else 0,
                    data.get("source_url") or "",
                    ts,
                    plan_id,
                    project_id,
                ),
            )
            pid = plan_id
        else:
            cur = conn.execute(
                """
                INSERT INTO payment_plans (
                    project_id, plan_name, booking_pct, during_construction_pct,
                    on_handover_pct, post_handover_pct, installments_json,
                    description, is_verified, source_url, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    project_id,
                    data.get("plan_name") or "Standard Payment Plan",
                    float(data.get("booking_pct") or 0),
                    float(data.get("during_construction_pct") or 0),
                    float(data.get("on_handover_pct") or 0),
                    float(data.get("post_handover_pct") or 0),
                    installments_json,
                    data.get("description") or "",
                    1 if data.get("is_verified") else 0,
                    data.get("source_url") or "",
                    ts,
                ),
            )
            pid = int(cur.lastrowid)
        conn.execute("UPDATE projects SET updated_at = ? WHERE id = ?", (ts, project_id))
    return pid


def delete_payment_plan(plan_id: int, db_path: Path = DB_PATH) -> None:
    with get_connection(db_path) as conn:
        conn.execute("DELETE FROM payment_plans WHERE id = ?", (plan_id,))


# ---------------------------------------------------------------------------
# Amenities Directory & Project Mapping CRUD
# ---------------------------------------------------------------------------

def get_all_amenities(db_path: Path = DB_PATH) -> List[Dict[str, Any]]:
    with get_connection(db_path) as conn:
        rows = conn.execute(
            """
            SELECT a.*,
                   COUNT(DISTINCT p.id) AS project_count,
                   GROUP_CONCAT(p.id || '::' || p.name, '||') AS linked_projects_raw
            FROM amenities a
            LEFT JOIN project_amenities pa ON pa.amenity_id = a.id
            LEFT JOIN projects p ON p.id = pa.project_id
            GROUP BY a.id
            ORDER BY a.category ASC, a.name ASC
            """
        ).fetchall()
    results: List[Dict[str, Any]] = []
    for row in rows:
        item = dict(row)
        raw = item.pop("linked_projects_raw", None) or ""
        linked: List[Dict[str, Any]] = []
        seen_ids = set()
        for entry in raw.split("||"):
            if "::" in entry:
                pid_str, pname = entry.split("::", 1)
                try:
                    pid = int(pid_str)
                except ValueError:
                    continue
                if pid not in seen_ids:
                    seen_ids.add(pid)
                    linked.append({"id": pid, "name": pname})
        linked.sort(key=lambda x: x["name"])
        item["linked_projects"] = linked
        item["linked_project_names"] = ", ".join(x["name"] for x in linked)
        results.append(item)
    return results


def create_or_get_amenity(
    name: str,
    category: str = "Other",
    description: str = "",
    is_custom: bool = True,
    db_path: Path = DB_PATH,
) -> int:
    clean_name = name.strip()
    if not clean_name:
        raise ValueError("Amenity name cannot be empty.")
    if category not in AMENITY_CATEGORIES:
        category = "Other"
    with get_connection(db_path) as conn:
        row = conn.execute("SELECT id FROM amenities WHERE LOWER(name) = LOWER(?)", (clean_name,)).fetchone()
        if row:
            return int(row["id"])
        cur = conn.execute(
            "INSERT INTO amenities (name, category, description, is_custom, created_at) VALUES (?, ?, ?, ?, ?)",
            (clean_name, category, description.strip(), 1 if is_custom else 0, now_iso()),
        )
        return int(cur.lastrowid)


def delete_amenity(amenity_id: int, db_path: Path = DB_PATH) -> None:
    with get_connection(db_path) as conn:
        conn.execute("DELETE FROM amenities WHERE id = ?", (amenity_id,))


def get_project_amenities(project_id: int, db_path: Path = DB_PATH) -> List[Dict[str, Any]]:
    with get_connection(db_path) as conn:
        rows = conn.execute(
            """
            SELECT a.*, pa.notes AS project_notes
            FROM amenities a
            JOIN project_amenities pa ON pa.amenity_id = a.id
            WHERE pa.project_id = ?
            ORDER BY a.category ASC, a.name ASC
            """,
            (project_id,),
        ).fetchall()
    return _rows_to_dicts(rows)


def set_project_amenities(project_id: int, amenity_ids: List[int], db_path: Path = DB_PATH) -> None:
    with get_connection(db_path) as conn:
        conn.execute("DELETE FROM project_amenities WHERE project_id = ?", (project_id,))
        for aid in set(amenity_ids):
            conn.execute(
                "INSERT OR IGNORE INTO project_amenities (project_id, amenity_id) VALUES (?, ?)",
                (project_id, int(aid)),
            )
        conn.execute("UPDATE projects SET updated_at = ? WHERE id = ?", (now_iso(), project_id))


def link_amenity_to_project(project_id: int, amenity_id: int, notes: str = "", db_path: Path = DB_PATH) -> None:
    with get_connection(db_path) as conn:
        conn.execute(
            """
            INSERT INTO project_amenities (project_id, amenity_id, notes)
            VALUES (?, ?, ?)
            ON CONFLICT(project_id, amenity_id) DO UPDATE SET notes = excluded.notes
            """,
            (project_id, amenity_id, notes),
        )
        conn.execute("UPDATE projects SET updated_at = ? WHERE id = ?", (now_iso(), project_id))


def unlink_amenity_from_project(project_id: int, amenity_id: int, db_path: Path = DB_PATH) -> None:
    with get_connection(db_path) as conn:
        conn.execute(
            "DELETE FROM project_amenities WHERE project_id = ? AND amenity_id = ?",
            (project_id, amenity_id),
        )


# ---------------------------------------------------------------------------
# Documents CRUD
# ---------------------------------------------------------------------------

def get_target_upload_dir(category: str) -> Path:
    ensure_directories()
    if category == "Project brochures":
        return BROCHURES_UPLOADS_DIR
    if category in ("Floor plans", "Masterplans"):
        return FLOORPLANS_UPLOADS_DIR
    if category in ("Other PDFs and images",):
        return PROJECTS_UPLOADS_DIR
    return OTHER_UPLOADS_DIR


def save_uploaded_document(
    project_id: int,
    title: str,
    category: str,
    file_name: str,
    file_bytes: bytes,
    file_type: str = "",
    notes: str = "",
    db_path: Path = DB_PATH,
) -> int:
    target_dir = get_target_upload_dir(category)
    safe_name = "".join(c if c.isalnum() or c in "._-" else "_" for c in file_name)
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    stored_name = f"proj{project_id}_{stamp}_{safe_name}"
    dest = target_dir / stored_name
    dest.write_bytes(file_bytes)
    stored_rel = dest.relative_to(BASE_DIR).as_posix()

    with get_connection(db_path) as conn:
        cur = conn.execute(
            """
            INSERT INTO documents (
                project_id, title, category, file_name, file_path,
                file_type, file_size_bytes, notes, uploaded_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                project_id,
                title.strip() or file_name,
                category,
                file_name,
                stored_rel,
                file_type,
                len(file_bytes),
                notes.strip(),
                now_iso(),
            ),
        )
        conn.execute("UPDATE projects SET updated_at = ? WHERE id = ?", (now_iso(), project_id))
        return int(cur.lastrowid)


def get_project_documents(project_id: Optional[int] = None, db_path: Path = DB_PATH) -> List[Dict[str, Any]]:
    with get_connection(db_path) as conn:
        if project_id is not None:
            rows = conn.execute(
                """
                SELECT d.*, p.name AS project_name
                FROM documents d
                JOIN projects p ON p.id = d.project_id
                WHERE d.project_id = ?
                ORDER BY d.uploaded_at DESC
                """,
                (project_id,),
            ).fetchall()
        else:
            rows = conn.execute(
                """
                SELECT d.*, p.name AS project_name
                FROM documents d
                JOIN projects p ON p.id = d.project_id
                ORDER BY d.uploaded_at DESC
                """
            ).fetchall()
    return _rows_to_dicts(rows)


def delete_document(doc_id: int, db_path: Path = DB_PATH) -> None:
    with get_connection(db_path) as conn:
        row = conn.execute("SELECT file_path FROM documents WHERE id = ?", (doc_id,)).fetchone()
        conn.execute("DELETE FROM documents WHERE id = ?", (doc_id,))
    if row and row["file_path"]:
        fp = row["file_path"]
        target = Path(fp) if Path(fp).is_absolute() else (BASE_DIR / fp)
        if target.exists():
            try:
                target.unlink()
            except OSError:
                pass


# ---------------------------------------------------------------------------
# Price History CRUD
# ---------------------------------------------------------------------------

def get_price_history(project_id: Optional[int] = None, db_path: Path = DB_PATH) -> List[Dict[str, Any]]:
    with get_connection(db_path) as conn:
        if project_id is not None:
            rows = conn.execute(
                """
                SELECT ph.*, p.name AS project_name
                FROM price_history ph
                JOIN projects p ON p.id = ph.project_id
                WHERE ph.project_id = ?
                ORDER BY ph.change_date DESC, ph.id DESC
                """,
                (project_id,),
            ).fetchall()
        else:
            rows = conn.execute(
                """
                SELECT ph.*, p.name AS project_name
                FROM price_history ph
                JOIN projects p ON p.id = ph.project_id
                ORDER BY ph.change_date DESC, ph.id DESC
                """
            ).fetchall()
    return _rows_to_dicts(rows)


def add_price_history_entry(
    project_id: int,
    unit_configuration_label: str,
    previous_price_aed: Optional[float],
    new_price_aed: float,
    change_date: str = "",
    notes: str = "",
    source_url: str = "",
    unit_config_id: Optional[int] = None,
    db_path: Path = DB_PATH,
) -> int:
    with get_connection(db_path) as conn:
        cur = conn.execute(
            """
            INSERT INTO price_history (
                project_id, unit_config_id, unit_configuration_label,
                previous_price_aed, new_price_aed, change_date, notes, source_url
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                project_id,
                unit_config_id,
                unit_configuration_label,
                previous_price_aed,
                new_price_aed,
                change_date or today_iso(),
                notes,
                source_url,
            ),
        )
        return int(cur.lastrowid)


# ---------------------------------------------------------------------------
# Research Sources & Notes CRUD
# ---------------------------------------------------------------------------

def get_research_sources(project_id: int, db_path: Path = DB_PATH) -> List[Dict[str, Any]]:
    with get_connection(db_path) as conn:
        rows = conn.execute(
            "SELECT * FROM research_sources WHERE project_id = ? ORDER BY verified_date DESC, id DESC",
            (project_id,),
        ).fetchall()
    return _rows_to_dicts(rows)


def add_research_source(
    project_id: int,
    source_name: str,
    source_url: str,
    covered_fields: str = "",
    verified_date: str = "",
    notes: str = "",
    db_path: Path = DB_PATH,
) -> int:
    with get_connection(db_path) as conn:
        cur = conn.execute(
            """
            INSERT INTO research_sources (
                project_id, source_name, source_url, covered_fields,
                verified_date, notes, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                project_id,
                source_name.strip(),
                source_url.strip(),
                covered_fields.strip(),
                verified_date or today_iso(),
                notes.strip(),
                now_iso(),
            ),
        )
        conn.execute("UPDATE projects SET updated_at = ? WHERE id = ?", (now_iso(), project_id))
        return int(cur.lastrowid)


def delete_research_source(source_id: int, db_path: Path = DB_PATH) -> None:
    with get_connection(db_path) as conn:
        conn.execute("DELETE FROM research_sources WHERE id = ?", (source_id,))


def get_project_notes(project_id: int, db_path: Path = DB_PATH) -> List[Dict[str, Any]]:
    with get_connection(db_path) as conn:
        rows = conn.execute(
            "SELECT * FROM project_notes WHERE project_id = ? ORDER BY updated_at DESC, id DESC",
            (project_id,),
        ).fetchall()
    return _rows_to_dicts(rows)


def add_project_note(
    project_id: int,
    note_type: str,
    content: str,
    author: str = "DAMAC Advisor",
    db_path: Path = DB_PATH,
) -> int:
    ts = now_iso()
    with get_connection(db_path) as conn:
        cur = conn.execute(
            """
            INSERT INTO project_notes (project_id, note_type, content, author, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (project_id, note_type, content.strip(), author.strip() or "DAMAC Advisor", ts, ts),
        )
        conn.execute("UPDATE projects SET updated_at = ? WHERE id = ?", (ts, project_id))
        return int(cur.lastrowid)


def delete_project_note(note_id: int, db_path: Path = DB_PATH) -> None:
    with get_connection(db_path) as conn:
        conn.execute("DELETE FROM project_notes WHERE id = ?", (note_id,))


# ---------------------------------------------------------------------------
# Backup & Image helpers
# ---------------------------------------------------------------------------

def save_project_image(project_id: int, file_name: str, file_bytes: bytes, db_path: Path = DB_PATH) -> str:
    ensure_directories()
    safe_name = "".join(c if c.isalnum() or c in "._-" else "_" for c in file_name)
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    dest = PROJECTS_UPLOADS_DIR / f"cover_proj{project_id}_{stamp}_{safe_name}"
    dest.write_bytes(file_bytes)
    stored_rel = dest.relative_to(BASE_DIR).as_posix()
    update_project(project_id, {"image_path": stored_rel}, db_path=db_path)
    return stored_rel


def create_database_backup(backup_dir: Optional[Path] = None, db_path: Path = DB_PATH) -> Path:
    dest_dir = backup_dir or (BASE_DIR / "backups")
    dest_dir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_file = dest_dir / f"damac_database_backup_{stamp}.db"
    shutil.copy2(db_path, backup_file)
    return backup_file
