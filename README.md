# DAMAC PROPERTY HUB

Private Dubai real estate project management dashboard built with **Python**, **Streamlit**, **SQLite**, **Pandas**, **Plotly**, and **Pillow**.

## Features

- **Main Dashboard**: Portfolio KPIs (Total, Off-Plan, Ready-to-Move-In, Under Construction, Available Units, Recently Updated), multi-dimensional search & filters, and clickable project cards.
- **Complete Project Profile (Sections A–H)**:
  - **A. General Overview**: Developer, description, community, exact location, Google Maps link, launch dates, category, project type, cluster details, cover photo upload.
  - **B. Project Status**: Separate **Sales Status** and **Construction Status** dropdowns, handover dates, progress %, and verification date.
  - **C. Pricing & Unit Configurations**: Unlimited unit configurations with areas, prices, price/sq.ft., availability, and automatic price history logging.
  - **D. Payment Plan**: Booking, construction, handover, post-handover percentages with automatic **100% validation** and editable milestone schedule.
  - **E. Amenities**: 13 standardized categories, custom amenity creation, and project linking.
  - **F. Location & Connectivity**: Verified addresses, metro, malls, schools, hospitals, airports, major roads, and travel times (`Not verified` when unconfirmed).
  - **G. Documents**: Upload, preview (images & PDF pages), and download brochures, floor plans, masterplans, price lists, and availability sheets.
  - **H. Notes & Sources**: Internal notes, sales remarks, clickable research source URLs with verification dates, and an interactive Online Research & Verification workflow.
- **Unit Inventory**: Unit-level tracking with multi-filter search, CRUD forms, and CSV/Excel import & export.
- **Compare Projects**: Side-by-side comparison table & chart for 2–4 projects.
- **Price History**: Automatic audit trail and Plotly trend charts whenever project or unit configuration prices change.
- **Online Research Assistant**: Fetches public pages/search results/PDF brochures, displays extracted fields alongside source links, highlights missing/unverified fields, never overwrites manual data automatically, and saves only after approval.

## Folder Structure

```text
damac_property_hub/
├── .streamlit/
│   └── config.toml
├── app.py
├── database.py
├── requirements.txt
├── README.md
├── damac_database.db          # Auto-created & persisted SQLite database
├── pages/
│   ├── dashboard.py
│   ├── projects.py
│   ├── add_project.py
│   ├── inventory.py
│   ├── comparison.py
│   ├── amenities.py
│   ├── documents.py
│   ├── price_history.py
│   └── settings.py
├── utils/
│   ├── styles.py
│   ├── helpers.py
│   ├── research.py
│   └── seed_data.py
└── uploads/
    ├── projects/
    ├── brochures/
    ├── floorplans/
    └── other/
```

## Setup & Running Locally

1. Open a terminal in `damac_property_hub`:
   ```powershell
   cd d:\Property\damac_property_hub
   ```
2. (Optional) Create and activate a virtual environment, then install dependencies:
   ```powershell
   pip install -r requirements.txt
   ```
3. Launch the Streamlit application:
   ```powershell
   streamlit run app.py
   ```
4. The SQLite database (`damac_database.db`) initializes automatically on first launch and seeds the 4 initial projects (**LILAC**, **DAMAC ISLANDS**, **CHELSEA**, **SAFA GATE**) with verified public sources and unverified fields marked transparently.

## Maintenance Tips

- **Backups**: Visit **Settings** inside the app to create timestamped SQLite backups or download `damac_database.db`.
- **Adding Projects**: Use **Add New Project** (either Manual Entry or Online Research Assistant) — no Python edits needed.
- **Verification Discipline**: Live unit availability is never assumed; import official availability sheets via **Unit Inventory** or update configurations after confirming with DAMAC inventory releases.
