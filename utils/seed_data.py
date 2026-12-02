"""Seed database with the 4 required DAMAC projects using verified public sources."""

from __future__ import annotations

from pathlib import Path

from database import (
    DB_PATH,
    add_project_note,
    add_research_source,
    add_unit_configuration,
    create_or_get_amenity,
    create_project,
    get_all_projects,
    get_project_by_name,
    link_amenity_to_project,
    save_payment_plan,
)
from utils.styles import generate_project_cover_image

VERIFIED_DATE = "2026-12-02"


def _seed_amenities_catalog(db_path: Path = DB_PATH) -> dict[str, int]:
    """Create standard DAMAC amenities directory and return name->id lookup."""
    catalog = [
        ("Reflection-Edge Swimming Pool & Cabanas", "Swimming pools", "Resort-style pool deck with private cabanas"),
        ("Crystal Lagoons & Private Beaches", "Swimming pools", "Tropical lagoon beachfront and water zones"),
        ("Wave Pool & Aqua Dome", "Swimming pools", "Themed water park and wave pool leisure attraction"),
        ("Lion Beach (Private Sand Pool & Beach Club)", "Swimming pools", "Chelsea-branded waterfront sand pool and beach club"),
        ("Aurora Pool", "Swimming pools", "Signature elevated architectural pool at Safa Gate"),
        ("Malibu Bay Wave Pool (Community)", "Swimming pools", "DAMAC Hills community wave pool"),
        ("Garden Gym", "Gym and fitness", "Wellness-oriented fitness space overlooking greenery"),
        ("Athletic Fitness Pavilion & Gymnasium", "Gym and fitness", "High-performance training gym and athletic facilities"),
        ("Gravity Gym", "Gym and fitness", "Elevated luxury fitness center at Safa Gate"),
        ("Yoga & Meditation Spaces", "Gym and fitness", "Dedicated indoor/outdoor yoga and mindfulness decks"),
        ("Trump International Golf Club Dubai Access", "Sports facilities", "Championship golf course access within DAMAC Hills"),
        ("Community Sports Courts & Skate Park", "Sports facilities", "Multi-sport courts and skate park facilities"),
        ("Chelsea-Themed Simulation Rooms", "Sports facilities", "Interactive football simulation & branded sports rooms"),
        ("Children's Play Areas", "Children's play areas", "Dedicated kids play zones and family spaces"),
        ("Secret Garden & Illuminated Butterfly Trail", "Parks and gardens", "Landscaped scent/reading gardens and fire features"),
        ("Open-Air Sky Gardens & Viewing Decks", "Parks and gardens", "Elevated landscaped terraces and panoramic viewing decks"),
        ("The Captain's Table & Concept Cafes", "Restaurants and cafes", "Waterfront dining and Chelsea-themed cafes"),
        ("Botanical Rooftop & Mixology Lounges", "Restaurants and cafes", "Rooftop social lounges and private cigar lounge"),
        ("BBQ Kitchen Spaces", "Restaurants and cafes", "Outdoor family BBQ and dining pavilions"),
        ("Community Retail (Carrefour / Spinneys)", "Retail", "Convenient supermarkets and retail outlets"),
        ("Waterfront Retail Promenade", "Retail", "Curated F&B and retail outlets along the waterfront"),
        ("Serenity Deck & Hammock Grove", "Wellness and spa", "Relaxation zones nestled in greenery"),
        ("Cryotherapy & Athlete Wellness Spa", "Wellness and spa", "Performance recovery and spa treatments"),
        ("Lumiere Spa", "Wellness and spa", "Luxury wellness and spa sanctuary"),
        ("24/7 Gated Security & Concierge", "Security", "Round-the-clock security and concierge services"),
        ("Covered Resident Parking", "Parking", "Dedicated covered podium/basement parking"),
        ("Indoor Private Cinema", "Entertainment", "Residents private screening room"),
        ("Eclipse Theatre (Starry-Ceiling Cinema)", "Entertainment", "Rooftop/indoor luxury cinema experience"),
        ("The Bloom Club & Fragrance Lab / Flower Room", "Community facilities", "Signature botanical residents lounge and specialty rooms"),
        ("DAMAC Hills Stables & Community Facilities", "Community facilities", "Equestrian stables and master community facilities"),
    ]
    mapping: dict[str, int] = {}
    for name, category, desc in catalog:
        mapping[name] = create_or_get_amenity(name, category, desc, is_custom=False, db_path=db_path)
    return mapping


def seed_initial_projects(db_path: Path = DB_PATH) -> bool:
    """Seed LILAC, DAMAC ISLANDS, CHELSEA, and SAFA GATE if not already present.

    Returns True if seeding was performed, False if projects already existed.
    """
    existing = get_all_projects(db_path=db_path)
    if existing:
        return False

    amenity_ids = _seed_amenities_catalog(db_path=db_path)

    # ------------------------------------------------------------------
    # 1. LILAC (Lilac at DAMAC Hills)
    # ------------------------------------------------------------------
    if not get_project_by_name("LILAC", db_path=db_path):
        lilac_cover = generate_project_cover_image(
            "LILAC",
            "DAMAC Hills, Dubailand",
            "Apartments & Townhouses",
            filename="seed_lilac.png",
        )
        lilac_id = create_project(
            {
                "name": "LILAC",
                "developer": "DAMAC Properties",
                "description": (
                    "Lilac at DAMAC Hills is a 12-storey mid-rise residential development (~288 units) "
                    "inspired by the lilac flower, offering contemporary studios, 1-bedroom apartments, "
                    "and ground-floor 2- and 3-bedroom duplex townhouses overlooking parklands and the "
                    "Trump International Golf Club Dubai."
                ),
                "community": "DAMAC Hills",
                "exact_location": "DAMAC Hills (DAMAC Hills 1), Dubailand, Dubai",
                "full_address": "DAMAC Hills Master Community, off Umm Suqeim Road / Al Qudra Road, Dubailand, Dubai, UAE",
                "google_maps_url": "https://www.google.com/maps/search/?api=1&query=DAMAC+Hills+Dubai",
                "project_launch_date": "",
                "sales_launch_date": "",
                "property_category": "Residential",
                "project_type": "Apartments & Townhouses",
                "building_cluster_info": "12-storey mid-rise building (~288 units total, DLD Project No. 4468)",
                "sales_status": "Currently selling",
                "construction_status": "Off-plan",
                "expected_handover_date": "June 2030 (Q1/Q2 2030)",
                "actual_handover_date": "",
                "construction_progress": None,
                "status_last_verified": VERIFIED_DATE,
                "starting_price": 724000,
                "starting_price_note": "Published starting price reported around AED 720,000 – 724,000 for Studios (live unit availability unverified).",
                "image_path": lilac_cover,
                "nearby_metro": "",
                "nearby_malls": "Mall of the Emirates (~20–25 min); DAMAC Hills Community Retail (Carrefour, Spinneys)",
                "nearby_schools": "Jebel Ali School (DAMAC Hills community; exact drive time unverified)",
                "nearby_hospitals": "",
                "nearby_airports": "Al Maktoum International Airport DWC (~28 min); Dubai International Airport DXB (~30–35 min)",
                "major_roads": "Umm Suqeim Road, Al Qudra Road, Emirates Road (E611)",
                "travel_times": (
                    "• Global Village: ~20 mins\n"
                    "• Mall of the Emirates: ~20–25 mins\n"
                    "• Palm Jumeirah: ~28 mins\n"
                    "• Burj Khalifa / Downtown Dubai: ~28–30 mins\n"
                    "• Al Maktoum International Airport (DWC): ~28 mins\n"
                    "• Dubai International Airport (DXB): ~30–35 mins"
                ),
                "info_last_verified": VERIFIED_DATE,
                "source_url": "https://www.damacproperties.com/en/communities/damac-hills-community/projects/damac-lilac/",
            },
            db_path=db_path,
        )

        for cfg in [
            {
                "unit_type": "Studio Apartment",
                "bedrooms": "Studio",
                "property_type": "Apartment",
                "min_area_sqft": 356,
                "max_area_sqft": 611,
                "starting_price_aed": 720000,
                "max_price_aed": None,
                "availability": "Unverified",
                "available_units_count": None,
                "source_url": "https://www.damacproperties.com/en/communities/damac-hills-community/projects/damac-lilac/",
                "last_verified": VERIFIED_DATE,
            },
            {
                "unit_type": "1-Bedroom Apartment",
                "bedrooms": "1BR",
                "property_type": "Apartment",
                "min_area_sqft": 710,
                "max_area_sqft": 1061,
                "starting_price_aed": 1280000,
                "max_price_aed": None,
                "availability": "Unverified",
                "available_units_count": None,
                "source_url": "https://www.bayut.com/property/details-17322505.html",
                "last_verified": VERIFIED_DATE,
            },
            {
                "unit_type": "2-Bedroom Duplex Townhouse",
                "bedrooms": "2BR",
                "property_type": "Townhouse",
                "min_area_sqft": 2159,
                "max_area_sqft": 2282,
                "starting_price_aed": 3830000,
                "max_price_aed": None,
                "availability": "Unverified",
                "available_units_count": None,
                "source_url": "https://www.damacproperties.com/en/communities/damac-hills-community/projects/damac-lilac/",
                "last_verified": VERIFIED_DATE,
            },
            {
                "unit_type": "3-Bedroom Duplex Townhouse",
                "bedrooms": "3BR",
                "property_type": "Townhouse",
                "min_area_sqft": 3177,
                "max_area_sqft": 3177,
                "starting_price_aed": 5310000,
                "max_price_aed": None,
                "availability": "Unverified",
                "available_units_count": None,
                "source_url": "https://www.damacproperties.com/en/communities/damac-hills-community/projects/damac-lilac/",
                "last_verified": VERIFIED_DATE,
            },
        ]:
            add_unit_configuration(lilac_id, cfg, db_path=db_path)

        save_payment_plan(
            lilac_id,
            {
                "plan_name": "50/50 Construction-Linked Plan",
                "booking_pct": 15.0,
                "during_construction_pct": 35.0,
                "on_handover_pct": 50.0,
                "post_handover_pct": 0.0,
                "installments": [
                    {"milestone": "Booking / Down Payment (promo may vary from 5%-15%)", "percentage": 15.0, "due_date": "On Booking"},
                    {"milestone": "During Construction Installments", "percentage": 35.0, "due_date": "Construction Milestones"},
                    {"milestone": "Final Handover Balance", "percentage": 50.0, "due_date": "June 2030 (Expected)"},
                ],
                "description": "50/50 phased construction-linked payment plan (verify exact DLD fee & active promotional down payment).",
                "is_verified": True,
                "source_url": "https://www.damacproperties.com/en/communities/damac-hills-community/projects/damac-lilac/",
            },
            db_path=db_path,
        )

        for aname in [
            "Reflection-Edge Swimming Pool & Cabanas",
            "Garden Gym",
            "Serenity Deck & Hammock Grove",
            "The Bloom Club & Fragrance Lab / Flower Room",
            "Indoor Private Cinema",
            "Secret Garden & Illuminated Butterfly Trail",
            "Children's Play Areas",
            "BBQ Kitchen Spaces",
            "Trump International Golf Club Dubai Access",
            "Malibu Bay Wave Pool (Community)",
            "Community Sports Courts & Skate Park",
            "Community Retail (Carrefour / Spinneys)",
            "DAMAC Hills Stables & Community Facilities",
            "24/7 Gated Security & Concierge",
            "Covered Resident Parking",
        ]:
            if aname in amenity_ids:
                link_amenity_to_project(lilac_id, amenity_ids[aname], db_path=db_path)

        add_research_source(
            lilac_id,
            "DAMAC Properties Official Project Page",
            "https://www.damacproperties.com/en/communities/damac-hills-community/projects/damac-lilac/",
            "Overview, property types, starting prices, 50/50 plan, handover",
            VERIFIED_DATE,
            "Official DAMAC listing",
            db_path=db_path,
        )
        add_research_source(
            lilac_id,
            "Bayut Listing & Travel Times",
            "https://www.bayut.com/property/details-17322505.html",
            "Approximate travel times and community perks",
            VERIFIED_DATE,
            "Public portal reference",
            db_path=db_path,
        )
        add_project_note(
            lilac_id,
            "Verification Log",
            "Launch dates, construction progress %, nearby metro/hospital names, and live unit availability are not publicly verified and marked accordingly.",
            db_path=db_path,
        )

    # ------------------------------------------------------------------
    # 2. DAMAC ISLANDS
    # ------------------------------------------------------------------
    if not get_project_by_name("DAMAC ISLANDS", db_path=db_path):
        islands_cover = generate_project_cover_image(
            "DAMAC ISLANDS",
            "Dubailand, Dubai",
            "Townhouses & Waterfront Villas",
            filename="seed_damac_islands.png",
        )
        islands_id = create_project(
            {
                "name": "DAMAC ISLANDS",
                "developer": "DAMAC Properties",
                "description": (
                    "DAMAC Islands is a tropical-inspired master-planned waterfront community in Dubailand "
                    "featuring clusters themed after iconic destinations (Maldives, Bora Bora, Hawaii, Bali, "
                    "Seychelles, Fiji, and Antigua), centered around crystal lagoons, private beaches, wave pools, "
                    "and resort amenities."
                ),
                "community": "DAMAC Islands (Dubailand)",
                "exact_location": "Dubailand, near Emirates Road (E611) & Al Yelayiss Street, Dubai",
                "full_address": "DAMAC Islands Master Community, Dubailand, Dubai, UAE",
                "google_maps_url": "https://www.google.com/maps/search/?api=1&query=DAMAC+Islands+Dubailand+Dubai",
                "project_launch_date": "",
                "sales_launch_date": "",
                "property_category": "Master Community",
                "project_type": "Townhouses & Waterfront Villas",
                "building_cluster_info": "Themed island clusters: Maldives, Bora Bora, Hawaii, Bali, Seychelles, Fiji, Antigua",
                "sales_status": "Currently selling",
                "construction_status": "Off-plan",
                "expected_handover_date": "Q4 2028 (initial clusters; phases range Q4 2027 – Q4 2030)",
                "actual_handover_date": "",
                "construction_progress": None,
                "status_last_verified": VERIFIED_DATE,
                "starting_price": 2100000,
                "starting_price_note": "Published starting prices reported from ~AED 2.1M–2.99M for 4BR townhouses depending on cluster & phase (live unit availability unverified).",
                "image_path": islands_cover,
                "nearby_metro": "",
                "nearby_malls": "",
                "nearby_schools": "",
                "nearby_hospitals": "",
                "nearby_airports": "Al Maktoum International Airport DWC (~15–20 min); Dubai International Airport DXB (~28–35 min)",
                "major_roads": "Emirates Road (E611), Sheikh Mohammed Bin Zayed Road (E311), Al Yelayiss Street",
                "travel_times": (
                    "• DAMAC Hills / Sports City / Motor City: ~15 mins\n"
                    "• Expo City Dubai / Al Maktoum Int'l Airport (DWC): ~15–20 mins\n"
                    "• Global Village / IMG Worlds of Adventure: ~15–20 mins\n"
                    "• Palm Jumeirah / Dubai Marina: ~25 mins\n"
                    "• Downtown Dubai / Burj Khalifa / Business Bay: ~25–30 mins\n"
                    "• Dubai International Airport (DXB): ~28–35 mins\n"
                    "• Burj Al Arab: ~30–35 mins"
                ),
                "info_last_verified": VERIFIED_DATE,
                "source_url": "https://www.damacproperties.com/en/communities/damac-islands/for-sale/properties/villas/",
            },
            db_path=db_path,
        )

        for cfg in [
            {
                "unit_type": "4-Bedroom Townhouse",
                "bedrooms": "4BR",
                "property_type": "Townhouse",
                "min_area_sqft": 2208,
                "max_area_sqft": 2208,
                "starting_price_aed": 2100000,
                "max_price_aed": 2990000,
                "availability": "Unverified",
                "available_units_count": None,
                "source_url": "https://www.damacproperties.com/en/communities/damac-islands/for-sale/properties/villas/",
                "last_verified": VERIFIED_DATE,
            },
            {
                "unit_type": "5-Bedroom Townhouse / Villa",
                "bedrooms": "5BR",
                "property_type": "Townhouse",
                "min_area_sqft": 3178,
                "max_area_sqft": 3178,
                "starting_price_aed": None,
                "max_price_aed": None,
                "availability": "Unverified",
                "available_units_count": None,
                "source_url": "https://www.damacproperties.com/en/communities/damac-islands/for-sale/properties/villas/",
                "last_verified": VERIFIED_DATE,
            },
            {
                "unit_type": "6-Bedroom Waterfront Villa",
                "bedrooms": "6BR",
                "property_type": "Villa",
                "min_area_sqft": 4440,
                "max_area_sqft": 10671,
                "starting_price_aed": None,
                "max_price_aed": None,
                "availability": "Unverified",
                "available_units_count": None,
                "source_url": "https://www.damacproperties.com/en/communities/damac-islands/for-sale/properties/villas/",
                "last_verified": VERIFIED_DATE,
            },
            {
                "unit_type": "7-Bedroom Ultra-Luxury Villa",
                "bedrooms": "7BR",
                "property_type": "Villa",
                "min_area_sqft": 17078,
                "max_area_sqft": 17078,
                "starting_price_aed": None,
                "max_price_aed": None,
                "availability": "Unverified",
                "available_units_count": None,
                "source_url": "https://www.damacproperties.com/en/communities/damac-islands/for-sale/properties/villas/",
                "last_verified": VERIFIED_DATE,
            },
        ]:
            add_unit_configuration(islands_id, cfg, db_path=db_path)

        save_payment_plan(
            islands_id,
            {
                "plan_name": "75/25 Construction-Linked Plan",
                "booking_pct": 20.0,
                "during_construction_pct": 55.0,
                "on_handover_pct": 25.0,
                "post_handover_pct": 0.0,
                "installments": [
                    {"milestone": "Down Payment on Booking (10%–20% depending on cluster)", "percentage": 20.0, "due_date": "On Booking"},
                    {"milestone": "Construction Milestone Installments", "percentage": 55.0, "due_date": "During Construction"},
                    {"milestone": "Handover Payment", "percentage": 25.0, "due_date": "Q4 2028 (Initial Clusters)"},
                ],
                "description": "75/25 construction-linked plan (some phases/clusters may offer 50/50 or 10% booking variants).",
                "is_verified": True,
                "source_url": "https://www.damacproperties.com/en/blog/damac-islands-dubai-uae-complete-guide-0239/",
            },
            db_path=db_path,
        )

        for aname in [
            "Crystal Lagoons & Private Beaches",
            "Wave Pool & Aqua Dome",
            "Garden Gym",
            "Lumiere Spa",
            "Waterfront Retail Promenade",
            "Children's Play Areas",
            "24/7 Gated Security & Concierge",
            "Covered Resident Parking",
        ]:
            if aname in amenity_ids:
                link_amenity_to_project(islands_id, amenity_ids[aname], db_path=db_path)

        add_research_source(
            islands_id,
            "DAMAC Properties — DAMAC Islands Villas",
            "https://www.damacproperties.com/en/communities/damac-islands/for-sale/properties/villas/",
            "Unit types, built-up areas (4BR-7BR), community features",
            VERIFIED_DATE,
            "Official DAMAC website",
            db_path=db_path,
        )
        add_research_source(
            islands_id,
            "DAMAC Properties — DAMAC Islands Complete Guide",
            "https://www.damacproperties.com/en/blog/damac-islands-dubai-uae-complete-guide-0239/",
            "Masterplan, Dubailand location, clusters, connectivity",
            VERIFIED_DATE,
            "Official DAMAC blog",
            db_path=db_path,
        )
        add_project_note(
            islands_id,
            "Verification Log",
            "Exact starting prices for 5BR/6BR/7BR variants vary by cluster release and are left blank (Not verified). Nearby metro/malls/schools/hospitals need verification.",
            db_path=db_path,
        )

    # ------------------------------------------------------------------
    # 3. CHELSEA (Chelsea Residences by DAMAC)
    # ------------------------------------------------------------------
    if not get_project_by_name("CHELSEA", db_path=db_path):
        chelsea_cover = generate_project_cover_image(
            "CHELSEA",
            "Dubai Maritime City",
            "Waterfront Branded Residences",
            filename="seed_chelsea.png",
        )
        chelsea_id = create_project(
            {
                "name": "CHELSEA",
                "developer": "DAMAC Properties",
                "description": (
                    "Chelsea Residences by DAMAC is Dubai's first football-branded residential community "
                    "developed in partnership with Chelsea Football Club. Positioned at the crescent tip of "
                    "Dubai Maritime City, the multi-tower development comprises six towers housing 1,400+ "
                    "sea-facing residences with athletic, wellness, and private beach club amenities."
                ),
                "community": "Dubai Maritime City",
                "exact_location": "Crescent tip of Dubai Maritime City, Dubai",
                "full_address": "Dubai Maritime City Peninsula (between Port Rashid & Drydocks World), Dubai, UAE",
                "google_maps_url": "https://www.google.com/maps/search/?api=1&query=Chelsea+Residences+Dubai+Maritime+City",
                "project_launch_date": "",
                "sales_launch_date": "",
                "property_category": "Branded Residences",
                "project_type": "Waterfront Apartments",
                "building_cluster_info": "6 residential towers (~12 to 33 storeys across phases), 1,400+ total units",
                "sales_status": "Currently selling",
                "construction_status": "Off-plan",
                "expected_handover_date": "December 2029 (Q4 2029)",
                "actual_handover_date": "",
                "construction_progress": None,
                "status_last_verified": VERIFIED_DATE,
                "starting_price": 2170000,
                "starting_price_note": "Published starting price from approx. AED 2.17M for 1BR apartments (varies by tower, floor & sea/skyline view).",
                "image_path": chelsea_cover,
                "nearby_metro": "",
                "nearby_malls": "The Dubai Mall (~10–15 min)",
                "nearby_schools": "",
                "nearby_hospitals": "",
                "nearby_airports": "Dubai International Airport DXB (~15 min)",
                "major_roads": "Shindagha Corridor, Infinity Bridge, Sheikh Rashid Road (D75), Al Mina Road",
                "travel_times": (
                    "• Port Rashid / Queen Elizabeth 2: ~5 mins\n"
                    "• Jumeirah Beach / Pearl Jumeirah: ~8–10 mins\n"
                    "• Downtown Dubai / Burj Khalifa / The Dubai Mall: ~10–15 mins\n"
                    "• Dubai International Airport (DXB): ~15 mins\n"
                    "• DIFC: ~15–20 mins\n"
                    "• Dubai Marina / JBR: ~20–25 mins"
                ),
                "info_last_verified": VERIFIED_DATE,
                "source_url": "https://www.damacproperties.com/en/projects/chelsea-residences/",
            },
            db_path=db_path,
        )

        for cfg in [
            {
                "unit_type": "1-Bedroom Waterfront Apartment",
                "bedrooms": "1BR",
                "property_type": "Apartment",
                "min_area_sqft": 770,
                "max_area_sqft": 812,
                "starting_price_aed": 2170000,
                "max_price_aed": 2550000,
                "availability": "Unverified",
                "available_units_count": None,
                "source_url": "https://www.damacproperties.com/en/projects/damac-chelsea-residences/for-sale/properties/apartments/",
                "last_verified": VERIFIED_DATE,
            },
            {
                "unit_type": "2-Bedroom Waterfront Apartment",
                "bedrooms": "2BR",
                "property_type": "Apartment",
                "min_area_sqft": 1400,
                "max_area_sqft": 1400,
                "starting_price_aed": 3130000,
                "max_price_aed": 3680000,
                "availability": "Unverified",
                "available_units_count": None,
                "source_url": "https://www.damacproperties.com/en/projects/damac-chelsea-residences/for-sale/properties/apartments/",
                "last_verified": VERIFIED_DATE,
            },
            {
                "unit_type": "3-Bedroom Waterfront Apartment",
                "bedrooms": "3BR",
                "property_type": "Apartment",
                "min_area_sqft": 2132,
                "max_area_sqft": 2132,
                "starting_price_aed": 4940000,
                "max_price_aed": None,
                "availability": "Unverified",
                "available_units_count": None,
                "source_url": "https://www.damacproperties.com/en/projects/chelsea-residences/",
                "last_verified": VERIFIED_DATE,
            },
        ]:
            add_unit_configuration(chelsea_id, cfg, db_path=db_path)

        save_payment_plan(
            chelsea_id,
            {
                "plan_name": "60/40 Construction-Linked Plan",
                "booking_pct": 20.0,
                "during_construction_pct": 40.0,
                "on_handover_pct": 40.0,
                "post_handover_pct": 0.0,
                "installments": [
                    {"milestone": "Down Payment / Booking (+4% DLD Fee)", "percentage": 20.0, "due_date": "On Reservation"},
                    {"milestone": "Monthly Installments (1% x 40 months)", "percentage": 40.0, "due_date": "During Construction"},
                    {"milestone": "Final Handover Installment", "percentage": 40.0, "due_date": "December 2029 (Expected)"},
                ],
                "description": "60/40 payment structure (20% booking, 40% during construction at 1%/month, 40% on handover).",
                "is_verified": True,
                "source_url": "https://www.damacproperties.com/en/blog/chelsea-residences-by-damac-prices-and-payment-plans-2378/",
            },
            db_path=db_path,
        )

        for aname in [
            "Lion Beach (Private Sand Pool & Beach Club)",
            "Athletic Fitness Pavilion & Gymnasium",
            "Yoga & Meditation Spaces",
            "Chelsea-Themed Simulation Rooms",
            "Cryotherapy & Athlete Wellness Spa",
            "The Captain's Table & Concept Cafes",
            "24/7 Gated Security & Concierge",
            "Covered Resident Parking",
        ]:
            if aname in amenity_ids:
                link_amenity_to_project(chelsea_id, amenity_ids[aname], db_path=db_path)

        add_research_source(
            chelsea_id,
            "DAMAC Properties — Chelsea Residences Official",
            "https://www.damacproperties.com/en/projects/chelsea-residences/",
            "Overview, branding partnership, towers, amenities",
            VERIFIED_DATE,
            "Official DAMAC website",
            db_path=db_path,
        )
        add_research_source(
            chelsea_id,
            "DAMAC Properties — Chelsea Residences Prices & Payment Plans",
            "https://www.damacproperties.com/en/blog/chelsea-residences-by-damac-prices-and-payment-plans-2378/",
            "1BR-3BR published prices, 60/40 payment plan",
            VERIFIED_DATE,
            "Official DAMAC blog",
            db_path=db_path,
        )
        add_project_note(
            chelsea_id,
            "Verification Log",
            "Nearby metro stations, schools, hospitals, and live unit inventory availability remain unverified.",
            db_path=db_path,
        )

    # ------------------------------------------------------------------
    # 4. SAFA GATE
    # ------------------------------------------------------------------
    if not get_project_by_name("SAFA GATE", db_path=db_path):
        safa_cover = generate_project_cover_image(
            "SAFA GATE",
            "Sheikh Zayed Road / Safa Park",
            "Ultra-Luxury High-Rise",
            filename="seed_safa_gate.png",
        )
        safa_id = create_project(
            {
                "name": "SAFA GATE",
                "developer": "DAMAC Properties",
                "description": (
                    "Safa Gate by DAMAC Properties is an ultra-luxury high-rise residential tower positioned "
                    "directly on Sheikh Zayed Road next to Safa Park and the Dubai Water Canal. Designed as a "
                    "wellness-focused architectural landmark in the Al Wasl / Al Safa corridor, it offers "
                    "panoramic views of Safa Park, the Dubai Canal, Burj Khalifa, and the Arabian Gulf."
                ),
                "community": "Al Wasl / Al Safa (Sheikh Zayed Road)",
                "exact_location": "Directly on Sheikh Zayed Road, adjacent to Safa Park & Dubai Water Canal, Dubai",
                "full_address": "Sheikh Zayed Road, Al Wasl / Al Safa Corridor, next to Safa Park, Dubai, UAE",
                "google_maps_url": "https://www.google.com/maps/search/?api=1&query=Safa+Gate+DAMAC+Sheikh+Zayed+Road+Dubai",
                "project_launch_date": "",
                "sales_launch_date": "",
                "property_category": "Ultra-Luxury High-Rise",
                "project_type": "Apartments & Penthouses",
                "building_cluster_info": "High-rise glass tower with kinetic geometry, sky gardens, and viewing decks",
                "sales_status": "Currently selling",
                "construction_status": "Off-plan",
                "expected_handover_date": "Q4 2029 (October–December 2029)",
                "actual_handover_date": "",
                "construction_progress": None,
                "status_last_verified": VERIFIED_DATE,
                "starting_price": 1990000,
                "starting_price_note": "Published starting price approx. AED 1.99M – 2.1M for 1BR apartments (floor-rise premiums & live availability unverified).",
                "image_path": safa_cover,
                "nearby_metro": "Business Bay Metro Station - Red Line (~5 min)",
                "nearby_malls": "City Walk (~5 min); The Dubai Mall (~10 min)",
                "nearby_schools": "",
                "nearby_hospitals": "",
                "nearby_airports": "Dubai International Airport DXB (~15–20 min); Al Maktoum International Airport DWC (~35–39 min)",
                "major_roads": "Sheikh Zayed Road (E11), Al Wasl Road",
                "travel_times": (
                    "• Business Bay Metro Station (Red Line): ~5 mins\n"
                    "• City Walk: ~5 mins\n"
                    "• Burj Khalifa / Downtown Dubai: ~7–10 mins\n"
                    "• The Dubai Mall: ~10 mins\n"
                    "• Dubai International Airport (DXB): ~15–20 mins\n"
                    "• Al Maktoum International Airport (DWC): ~35–39 mins"
                ),
                "info_last_verified": VERIFIED_DATE,
                "source_url": "https://www.damacproperties.com/en/blog/damac-safa-gate-prices-and-payment-plan-2378/",
            },
            db_path=db_path,
        )

        for cfg in [
            {
                "unit_type": "1-Bedroom Luxury Apartment",
                "bedrooms": "1BR",
                "property_type": "Apartment",
                "min_area_sqft": 807,
                "max_area_sqft": 807,
                "starting_price_aed": 1990000,
                "max_price_aed": 2100000,
                "availability": "Unverified",
                "available_units_count": None,
                "source_url": "https://www.damacproperties.com/en/blog/damac-safa-gate-prices-and-payment-plan-2378/",
                "last_verified": VERIFIED_DATE,
            },
            {
                "unit_type": "2-Bedroom Luxury Apartment",
                "bedrooms": "2BR",
                "property_type": "Apartment",
                "min_area_sqft": 1111,
                "max_area_sqft": 1111,
                "starting_price_aed": None,
                "max_price_aed": None,
                "availability": "Unverified",
                "available_units_count": None,
                "source_url": "https://www.damacproperties.com/en/blog/damac-safa-gate-prices-and-payment-plan-2378/",
                "last_verified": VERIFIED_DATE,
            },
            {
                "unit_type": "3-Bedroom Penthouse / Duplex",
                "bedrooms": "3BR",
                "property_type": "Penthouse",
                "min_area_sqft": 3124,
                "max_area_sqft": 3124,
                "starting_price_aed": None,
                "max_price_aed": None,
                "availability": "Unverified",
                "available_units_count": None,
                "source_url": "https://www.damacproperties.com/en/blog/damac-safa-gate-prices-and-payment-plan-2378/",
                "last_verified": VERIFIED_DATE,
            },
            {
                "unit_type": "5-Bedroom Super-Luxury Penthouse",
                "bedrooms": "5BR",
                "property_type": "Penthouse",
                "min_area_sqft": 5196,
                "max_area_sqft": 5196,
                "starting_price_aed": None,
                "max_price_aed": None,
                "availability": "Unverified",
                "available_units_count": None,
                "source_url": "https://www.damacproperties.com/en/blog/damac-safa-gate-prices-and-payment-plan-2378/",
                "last_verified": VERIFIED_DATE,
            },
        ]:
            add_unit_configuration(safa_id, cfg, db_path=db_path)

        save_payment_plan(
            safa_id,
            {
                "plan_name": "70/30 Payment Plan",
                "booking_pct": 20.0,
                "during_construction_pct": 50.0,
                "on_handover_pct": 30.0,
                "post_handover_pct": 0.0,
                "installments": [
                    {"milestone": "Down Payment on Booking (20%–24% depending on phase + 4% DLD)", "percentage": 20.0, "due_date": "On Booking"},
                    {"milestone": "Construction-Linked Installments", "percentage": 50.0, "due_date": "During Construction"},
                    {"milestone": "Completion Payment on Handover", "percentage": 30.0, "due_date": "Q4 2029 (Expected)"},
                ],
                "description": "70/30 developer payment plan (20%-24% down payment, ~46%-50% during construction, 30% on Q4 2029 handover).",
                "is_verified": True,
                "source_url": "https://www.damacproperties.com/en/blog/damac-safa-gate-prices-and-payment-plan-2378/",
            },
            db_path=db_path,
        )

        for aname in [
            "Aurora Pool",
            "Gravity Gym",
            "Lumiere Spa",
            "Eclipse Theatre (Starry-Ceiling Cinema)",
            "Open-Air Sky Gardens & Viewing Decks",
            "Botanical Rooftop & Mixology Lounges",
            "24/7 Gated Security & Concierge",
            "Covered Resident Parking",
        ]:
            if aname in amenity_ids:
                link_amenity_to_project(safa_id, amenity_ids[aname], db_path=db_path)

        add_research_source(
            safa_id,
            "DAMAC Properties — Safa Gate Prices & Payment Plan",
            "https://www.damacproperties.com/en/blog/damac-safa-gate-prices-and-payment-plan-2378/",
            "1BR-5BR unit types, average sizes, starting price, 70/30 plan",
            VERIFIED_DATE,
            "Official DAMAC blog",
            db_path=db_path,
        )
        add_research_source(
            safa_id,
            "DAMAC Properties — Safa Gate Location Map",
            "https://www.damacproperties.com/en/blog/damac-safa-gate-location-map-sheikh-zayed-road-0239/",
            "Sheikh Zayed Road location, metro, malls, airports, travel times",
            VERIFIED_DATE,
            "Official DAMAC blog",
            db_path=db_path,
        )
        add_research_source(
            safa_id,
            "Bayut — Safa Gate Building Guide",
            "https://www.bayut.com/buildings/safa-gate/",
            "Handover Q4 2029 & payment milestones",
            VERIFIED_DATE,
            "Public portal reference",
            db_path=db_path,
        )
        add_project_note(
            safa_id,
            "Verification Log",
            "2BR, 3BR, and 5BR exact starting prices and nearby schools/hospitals are left blank (Not verified).",
            db_path=db_path,
        )

    return True
