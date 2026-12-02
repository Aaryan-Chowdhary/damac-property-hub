"""End-to-end verification tests for DAMAC Property Hub."""

from __future__ import annotations

import io
import os
import sys
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import database as db
from pages.dashboard import filter_projects
from utils.helpers import (
    dataframe_to_excel_bytes,
    parse_inventory_upload,
    validate_payment_plan,
)
from utils.research import extract_project_fields_from_text
from utils.seed_data import seed_initial_projects


@pytest.fixture()
def temp_db(tmp_path: Path) -> Path:
    db_file = tmp_path / "test_damac.db"
    db.init_db(db_path=db_file)
    return db_file


def test_seed_four_initial_projects(temp_db: Path):
    seeded = seed_initial_projects(db_path=temp_db)
    assert seeded is True
    # Running again must be idempotent
    assert seed_initial_projects(db_path=temp_db) is False

    projects = db.get_all_projects(db_path=temp_db)
    names = {p["name"] for p in projects}
    assert names == {"LILAC", "DAMAC ISLANDS", "CHELSEA", "SAFA GATE"}

    # Ensure no unit availability was fabricated during seeding
    for p in projects:
        configs = db.get_unit_configurations(p["id"], db_path=temp_db)
        assert len(configs) >= 3
        for cfg in configs:
            assert cfg["availability"] == "Unverified"
            assert cfg["available_units_count"] is None
        sources = db.get_research_sources(p["id"], db_path=temp_db)
        assert len(sources) >= 2
        plans = db.get_payment_plans(p["id"], db_path=temp_db)
        assert len(plans) >= 1
        total, is_valid, _ = validate_payment_plan(
            plans[0]["booking_pct"],
            plans[0]["during_construction_pct"],
            plans[0]["on_handover_pct"],
            plans[0]["post_handover_pct"],
        )
        assert is_valid and abs(total - 100.0) < 0.01


def test_project_crud_and_persistence(temp_db: Path):
    pid = db.create_project(
        {
            "name": "DAMAC BAY TEST",
            "community": "Dubai Harbour",
            "project_type": "Waterfront Apartments",
            "sales_status": "Currently selling",
            "construction_status": "Off-plan",
            "starting_price": 2900000,
            "source_url": "https://www.damacproperties.com/",
        },
        db_path=temp_db,
    )
    loaded = db.get_project_by_id(pid, db_path=temp_db)
    assert loaded is not None
    assert loaded["name"] == "DAMAC BAY TEST"
    assert loaded["starting_price"] == 2900000

    # Update price and confirm price history records previous and new price
    db.update_project(
        pid,
        {"starting_price": 3100000, "expected_handover_date": "Q4 2028"},
        price_change_note="Phase 2 increase",
        db_path=temp_db,
    )
    updated = db.get_project_by_id(pid, db_path=temp_db)
    assert updated["starting_price"] == 3100000
    assert updated["expected_handover_date"] == "Q4 2028"

    history = db.get_price_history(pid, db_path=temp_db)
    assert len(history) == 2
    latest = history[0]
    assert latest["previous_price_aed"] == 2900000
    assert latest["new_price_aed"] == 3100000

    # Delete project and verify cascade
    db.delete_project(pid, remove_files=False, db_path=temp_db)
    assert db.get_project_by_id(pid, db_path=temp_db) is None
    assert db.get_price_history(pid, db_path=temp_db) == []


def test_unit_configuration_price_history(temp_db: Path):
    pid = db.create_project({"name": "TEST TOWER"}, db_path=temp_db)
    cid = db.add_unit_configuration(
        pid,
        {
            "unit_type": "1BR Sea View",
            "bedrooms": "1BR",
            "property_type": "Apartment",
            "min_area_sqft": 800,
            "starting_price_aed": 2000000,
            "availability": "Unverified",
        },
        db_path=temp_db,
    )
    db.update_unit_configuration(
        cid,
        {"starting_price_aed": 2250000, "min_area_sqft": 800},
        price_note="Q3 price update",
        db_path=temp_db,
    )
    hist = db.get_price_history(pid, db_path=temp_db)
    assert len(hist) == 2
    assert hist[0]["previous_price_aed"] == 2000000
    assert hist[0]["new_price_aed"] == 2250000

    cfgs = db.get_unit_configurations(pid, db_path=temp_db)
    assert cfgs[0]["price_per_sqft"] == round(2250000 / 800, 2)


def test_unit_inventory_and_csv_excel_roundtrip(temp_db: Path):
    pid = db.create_project({"name": "LILAC"}, db_path=temp_db)
    db.upsert_individual_unit(
        {
            "project_id": pid,
            "unit_number": "LILAC-502",
            "bedrooms": "1BR",
            "floor": "5",
            "property_type": "Apartment",
            "area_sqft": 750,
            "selling_price_aed": 1350000,
            "view_type": "Golf Course",
            "availability": "Available",
            "payment_plan": "50/50",
            "handover_date": "June 2030",
        },
        db_path=temp_db,
    )
    units = db.get_individual_units(pid, db_path=temp_db)
    assert len(units) == 1
    assert units[0]["price_per_sqft"] == 1800.0

    # Excel export & import parsing
    df = pd.DataFrame(units)
    xlsx_bytes = dataframe_to_excel_bytes(df)
    assert len(xlsx_bytes) > 0

    bio = io.BytesIO(xlsx_bytes)
    bio.name = "units.xlsx"
    parsed_df, errs = parse_inventory_upload(bio)
    assert errs == []
    assert parsed_df is not None
    assert len(parsed_df) == 1
    assert parsed_df.iloc[0]["unit_number"] == "LILAC-502"


def test_document_upload_view_delete(temp_db: Path, tmp_path: Path):
    pid = db.create_project({"name": "CHELSEA"}, db_path=temp_db)
    sample_bytes = b"%PDF-1.4\n%Mock brochure content"
    doc_id = db.save_uploaded_document(
        pid,
        "Chelsea Brochure",
        "Project brochures",
        "chelsea_test.pdf",
        sample_bytes,
        file_type="application/pdf",
        db_path=temp_db,
    )
    docs = db.get_project_documents(pid, db_path=temp_db)
    assert len(docs) == 1
    stored_path = db.BASE_DIR / docs[0]["file_path"]
    assert stored_path.exists()
    assert stored_path.read_bytes() == sample_bytes

    db.delete_document(doc_id, db_path=temp_db)
    assert not stored_path.exists()
    assert db.get_project_documents(pid, db_path=temp_db) == []


def test_search_and_filters(temp_db: Path):
    seed_initial_projects(db_path=temp_db)
    all_projs = db.get_all_projects(db_path=temp_db)

    res_name = filter_projects(all_projs, "safa", [], [], [], [], [], (0, 10_000_000), True)
    assert [p["name"] for p in res_name] == ["SAFA GATE"]

    res_bed = filter_projects(all_projs, "", [], [], [], [], ["7BR"], (0, 10_000_000), True)
    assert [p["name"] for p in res_bed] == ["DAMAC ISLANDS"]

    res_price = filter_projects(all_projs, "", [], [], [], [], [], (0, 1_000_000), False)
    assert [p["name"] for p in res_price] == ["LILAC"]


def test_online_research_extraction_and_missing_fields():
    sample_text = (
        "DAMAC Bay by Cavalli in Dubai Harbour offers luxury 1-bedroom and 2-bedroom "
        "waterfront apartments. Starting price AED 2.9 Million with a 70/30 payment plan "
        "(20% booking). Expected handover Q4 2027. Includes infinity pool and gym."
    )
    ext = extract_project_fields_from_text(
        sample_text,
        source_url="https://www.damacproperties.com/en/projects/damac-bay/",
        project_name_hint="DAMAC BAY",
    )
    assert ext["community"] == "Dubai Harbour"
    assert ext["starting_price"] == 2_900_000.0
    assert ext["expected_handover_date"] == "Q4 2027"
    assert ext["payment_plan"]["booking_pct"] == 20.0
    assert ext["payment_plan"]["on_handover_pct"] == 30.0
    assert any("Live Individual Unit Availability" in m for m in ext["missing_fields"])


def test_amenities_linked_project_names(temp_db: Path):
    seed_initial_projects(db_path=temp_db)
    amenities = db.get_all_amenities(db_path=temp_db)
    pools = [a for a in amenities if a["category"] == "Swimming pools"]
    assert len(pools) >= 5
    aurora = next(a for a in pools if a["name"] == "Aurora Pool")
    assert aurora["project_count"] == 1
    assert "SAFA GATE" in aurora["linked_project_names"]
    assert aurora["linked_projects"][0]["name"] == "SAFA GATE"


def test_streamlit_all_pages_render():
    from streamlit.testing.v1 import AppTest

    pages = [
        "Dashboard",
        "All Projects",
        "Project Profile",
        "Add New Project",
        "Unit Inventory",
        "Compare Projects",
        "Amenities Directory",
        "Documents & Brochures",
        "Price History",
        "Settings",
    ]
    for page in pages:
        at = AppTest.from_file(str(ROOT / "app.py"), default_timeout=15)
        at.session_state["current_page"] = page
        if page == "Project Profile":
            at.session_state["selected_project_id"] = 1
        at.run()
        assert not at.exception, f"Streamlit exception on {page}: {at.exception}"
