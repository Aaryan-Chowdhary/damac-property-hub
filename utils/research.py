"""Online research & structured extraction module for DAMAC projects.

Strict verification rules:
- Preserve source URLs for all extracted fields.
- Highlight missing / unverified fields explicitly.
- Never claim unit availability unless the source explicitly confirms it.
- Clearly distinguish published starting prices from live unit prices.
- Never auto-overwrite manually entered fields without user review & approval.
"""

from __future__ import annotations

import re
from datetime import date
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import quote_plus, unquote, urlparse, parse_qs

import pymupdf
import requests
from bs4 import BeautifulSoup

from database import AMENITY_CATEGORIES


HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/126.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "en-US,en;q=0.9",
}

KNOWN_DUBAI_COMMUNITIES = [
    "DAMAC Hills 2",
    "DAMAC Hills",
    "DAMAC Lagoons",
    "DAMAC Islands",
    "Dubai Maritime City",
    "Sheikh Zayed Road",
    "Business Bay",
    "Downtown Dubai",
    "Dubai Marina",
    "Dubai Harbour",
    "Dubailand",
    "Al Wasl",
    "Al Safa",
    "Safa Park",
    "Jumeirah Village Circle",
    "Palm Jumeirah",
    "Dubai Creek Harbour",
]

AMENITY_KEYWORDS: Dict[str, Tuple[str, str]] = {
    "swimming pool": ("Swimming pools", "Swimming Pool"),
    "infinity pool": ("Swimming pools", "Infinity Pool"),
    "wave pool": ("Swimming pools", "Wave Pool"),
    "lagoon": ("Swimming pools", "Crystal Lagoon"),
    "private beach": ("Swimming pools", "Private Beach Access"),
    "gym": ("Gym and fitness", "Gymnasium"),
    "fitness": ("Gym and fitness", "Fitness Center"),
    "yoga": ("Gym and fitness", "Yoga Studio"),
    "golf": ("Sports facilities", "Golf Course Access"),
    "tennis": ("Sports facilities", "Tennis Court"),
    "padel": ("Sports facilities", "Padel Court"),
    "play area": ("Children's play areas", "Kids Play Area"),
    "kids": ("Children's play areas", "Children's Play Zone"),
    "park": ("Parks and gardens", "Landscaped Parks"),
    "garden": ("Parks and gardens", "Landscaped Gardens"),
    "restaurant": ("Restaurants and cafes", "Restaurants & Dining"),
    "cafe": ("Restaurants and cafes", "Cafes & Lounges"),
    "retail": ("Retail", "Retail Outlets"),
    "spa": ("Wellness and spa", "Wellness & Spa"),
    "cryotherapy": ("Wellness and spa", "Cryotherapy & Recovery Spa"),
    "security": ("Security", "24/7 Security"),
    "parking": ("Parking", "Covered Parking"),
    "cinema": ("Entertainment", "Private / Outdoor Cinema"),
    "theatre": ("Entertainment", "Private Theatre"),
    "clubhouse": ("Community facilities", "Residents Clubhouse"),
    "lounge": ("Community facilities", "Residents Lounge"),
}


def fetch_url_content(url: str, timeout: int = 12) -> Dict[str, Any]:
    """Fetch a public URL and extract title + readable text."""
    clean_url = url.strip()
    if not clean_url.startswith(("http://", "https://")):
        clean_url = "https://" + clean_url

    try:
        resp = requests.get(clean_url, headers=HEADERS, timeout=timeout, allow_redirects=True)
        if resp.status_code >= 400:
            return {
                "ok": False,
                "status_code": resp.status_code,
                "url": resp.url,
                "title": "",
                "text": "",
                "error": (
                    f"HTTP {resp.status_code} returned by {urlparse(resp.url).netloc}. "
                    "Some portals (including damacproperties.com) block automated HTTP scraping. "
                    "You can paste the page text or upload an official brochure PDF below to extract fields safely."
                ),
            }
        soup = BeautifulSoup(resp.text, "html.parser")
        for tag in soup(["script", "style", "noscript", "svg"]):
            tag.decompose()
        title = soup.title.get_text(strip=True) if soup.title else clean_url
        text = "\n".join(line.strip() for line in soup.get_text(separator="\n").splitlines() if line.strip())
        return {
            "ok": True,
            "status_code": resp.status_code,
            "url": resp.url,
            "title": title,
            "text": text[:40000],
            "error": "",
        }
    except Exception as exc:
        return {
            "ok": False,
            "status_code": None,
            "url": clean_url,
            "title": "",
            "text": "",
            "error": f"Request failed: {exc}",
        }


def search_public_web(query: str, max_results: int = 6) -> Dict[str, Any]:
    """Search public web results via DuckDuckGo HTML endpoint (no API key required)."""
    search_url = f"https://html.duckduckgo.com/html/?q={quote_plus(query)}"
    try:
        resp = requests.get(search_url, headers=HEADERS, timeout=12)
        if resp.status_code >= 400:
            return {"ok": False, "results": [], "error": f"Search endpoint returned HTTP {resp.status_code}"}
        soup = BeautifulSoup(resp.text, "html.parser")
        results = []
        for item in soup.select(".result"):
            link_tag = item.select_one(".result__a")
            snippet_tag = item.select_one(".result__snippet")
            if not link_tag:
                continue
            raw_href = link_tag.get("href", "")
            resolved_url = raw_href
            if "uddg=" in raw_href:
                qs = parse_qs(urlparse(raw_href).query)
                if "uddg" in qs:
                    resolved_url = unquote(qs["uddg"][0])
            results.append(
                {
                    "title": link_tag.get_text(" ", strip=True),
                    "url": resolved_url,
                    "snippet": snippet_tag.get_text(" ", strip=True) if snippet_tag else "",
                }
            )
            if len(results) >= max_results:
                break
        return {"ok": True, "results": results, "error": ""}
    except Exception as exc:
        return {"ok": False, "results": [], "error": f"Search request failed: {exc}"}


def extract_text_from_pdf_bytes(pdf_bytes: bytes, max_pages: int = 20) -> str:
    """Extract readable text from an uploaded DAMAC brochure PDF."""
    doc = pymupdf.open(stream=pdf_bytes, filetype="pdf")
    chunks: List[str] = []
    for idx in range(min(len(doc), max_pages)):
        chunks.append(doc[idx].get_text("text"))
    doc.close()
    return "\n".join(chunks)


def _parse_aed_price(text: str) -> Optional[float]:
    """Extract lowest plausible starting price in AED from text (e.g. AED 1.99M or AED 724,000)."""
    candidates: List[float] = []

    # Pattern 1: AED 1.99M / AED 2.17 Million
    for m in re.finditer(r"(?:AED|aed)\s*([\d,]+(?:\.\d+)?)\s*(M|Million|million|mn)\b", text):
        try:
            num = float(m.group(1).replace(",", "")) * 1_000_000
            if 100_000 <= num <= 500_000_000:
                candidates.append(num)
        except ValueError:
            pass

    # Pattern 2: AED 724,000 or AED 1,990,000
    for m in re.finditer(r"(?:AED|aed)\s*([\d]{3}(?:,\d{3})+|\d{6,9})\b", text):
        try:
            num = float(m.group(1).replace(",", ""))
            if 150_000 <= num <= 500_000_000:
                candidates.append(num)
        except ValueError:
            pass

    return min(candidates) if candidates else None


def _parse_handover(text: str) -> str:
    """Extract handover / completion quarter or month+year if mentioned."""
    patterns = [
        r"(?:handover|completion|expected\s+completion|delivery)[^\n.]{0,40}?\b(Q[1-4]\s*20\d{2})\b",
        r"(?:handover|completion|expected\s+completion|delivery)[^\n.]{0,40}?\b((?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\s*20\d{2})\b",
        r"\b(Q[1-4]\s*20\d{2})\b",
    ]
    for pat in patterns:
        m = re.search(pat, text, flags=re.IGNORECASE)
        if m:
            return m.group(1).strip()
    return ""


def _parse_payment_plan(text: str) -> Dict[str, Any]:
    """Extract payment plan ratio such as 60/40, 75/25, 70/30, 50/50 if present."""
    plan = {
        "plan_name": "",
        "booking_pct": 0.0,
        "during_construction_pct": 0.0,
        "on_handover_pct": 0.0,
        "post_handover_pct": 0.0,
        "description": "",
    }
    ratio_match = re.search(r"\b(50/50|60/40|70/30|75/25|80/20|65/35)\b", text)
    if ratio_match:
        ratio = ratio_match.group(1)
        left, right = [float(x) for x in ratio.split("/")]
        plan["plan_name"] = f"{ratio} Payment Plan (Extracted)"
        plan["on_handover_pct"] = right
        # Check if booking / down payment percentage is explicitly mentioned (either before or after label)
        dp_match = re.search(
            r"(?:down\s*payment|booking)[^\d%]{0,20}(\d{1,2})\s*%|\b(\d{1,2})\s*%\s*(?:down\s*payment|booking)\b",
            text,
            flags=re.IGNORECASE,
        )
        if dp_match:
            dp = float(dp_match.group(1) or dp_match.group(2))
            if dp <= left:
                plan["booking_pct"] = dp
                plan["during_construction_pct"] = round(left - dp, 2)
            else:
                plan["during_construction_pct"] = left
        else:
            plan["during_construction_pct"] = left
        plan["description"] = f"Extracted {ratio} structure from source text; verify exact milestone schedule."
    return plan


def extract_project_fields_from_text(
    text: str,
    source_url: str = "",
    project_name_hint: str = "",
) -> Dict[str, Any]:
    """Parse real estate project attributes from text without fabricating unverified claims."""
    today_str = date.today().isoformat()
    clean_text = text or ""

    # Community detection
    community = ""
    for comm in KNOWN_DUBAI_COMMUNITIES:
        if re.search(rf"\b{re.escape(comm)}\b", clean_text, flags=re.IGNORECASE):
            community = comm
            break

    # Developer detection
    developer = "DAMAC Properties" if re.search(r"\bDAMAC\b", clean_text, flags=re.IGNORECASE) else ""

    # Starting price (explicitly labeled as published starting price)
    starting_price = _parse_aed_price(clean_text)

    # Handover date
    handover = _parse_handover(clean_text)

    # Construction status
    construction_status = "Construction status unverified"
    if re.search(r"\boff[\s-]?plan\b", clean_text, flags=re.IGNORECASE):
        construction_status = "Off-plan"
    elif re.search(r"\bready\s+to\s+move\b", clean_text, flags=re.IGNORECASE):
        construction_status = "Ready to move in"
    elif re.search(r"\bunder\s+construction\b", clean_text, flags=re.IGNORECASE):
        construction_status = "Under construction"
    elif re.search(r"\bcompleted\b", clean_text, flags=re.IGNORECASE):
        construction_status = "Completed"

    # Sales status — conservative unless explicitly confirmed
    sales_status = "Sales status unverified"
    if re.search(r"\bsold\s*out\b", clean_text, flags=re.IGNORECASE):
        sales_status = "Sold out"
    elif re.search(r"\b(?:currently\s+selling|now\s+selling|book\s+now|register\s+interest|for\s+sale)\b", clean_text, flags=re.IGNORECASE):
        sales_status = "Currently selling"

    # Property types detected
    prop_types = []
    for ptype in ("Apartment", "Villa", "Townhouse", "Penthouse"):
        if re.search(rf"\b{ptype}s?\b", clean_text, flags=re.IGNORECASE):
            prop_types.append(ptype + "s" if ptype != "Townhouse" else "Townhouses")

    # Bedrooms detected
    bedrooms_found: List[str] = []
    if re.search(r"\bstudio\b", clean_text, flags=re.IGNORECASE):
        bedrooms_found.append("Studio")
    for n in range(1, 8):
        if re.search(rf"\b{n}\s*(?:-|\s)?(?:bed(?:room)?s?|BR)\b", clean_text, flags=re.IGNORECASE):
            bedrooms_found.append(f"{n}BR")

    # Area sq ft mentions
    areas = []
    for m in re.finditer(r"([\d,]{3,6})\s*(?:sq\.?\s*ft\.?|sqft)\b", clean_text, flags=re.IGNORECASE):
        try:
            val = float(m.group(1).replace(",", ""))
            if 200 <= val <= 50000:
                areas.append(val)
        except ValueError:
            pass

    # Amenities matched
    matched_amenities: List[Tuple[str, str]] = []
    seen_names = set()
    lower_text = clean_text.lower()
    for kw, (cat, label) in AMENITY_KEYWORDS.items():
        if kw in lower_text and label not in seen_names:
            seen_names.add(label)
            matched_amenities.append((cat, label))

    payment_plan = _parse_payment_plan(clean_text)

    # Description snippet (first clean informative sentences)
    sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+", clean_text) if len(s.strip()) > 35]
    description = " ".join(sentences[:3])[:650] if sentences else ""

    extracted = {
        "name": project_name_hint.strip(),
        "developer": developer or "DAMAC Properties",
        "description": description,
        "community": community,
        "exact_location": f"{community}, Dubai" if community else "",
        "project_type": " & ".join(prop_types) if prop_types else "",
        "sales_status": sales_status,
        "construction_status": construction_status,
        "expected_handover_date": handover,
        "starting_price": starting_price,
        "starting_price_note": (
            f"Published starting price extracted from source ({source_url}); live unit availability unverified."
            if starting_price
            else ""
        ),
        "bedrooms_detected": bedrooms_found,
        "area_range_sqft": (min(areas), max(areas)) if areas else None,
        "payment_plan": payment_plan,
        "amenities": matched_amenities,
        "source_url": source_url.strip(),
        "verified_date": today_str,
    }
    extracted["missing_fields"] = identify_missing_fields(extracted)
    return extracted


def identify_missing_fields(extracted: Dict[str, Any]) -> List[str]:
    """Return a clear list of fields that remain unverified or missing."""
    checks = [
        ("name", "Project Name"),
        ("community", "Community / District"),
        ("exact_location", "Exact Location"),
        ("project_type", "Property Type"),
        ("starting_price", "Published Starting Price (AED)"),
        ("expected_handover_date", "Expected Handover Date"),
    ]
    missing = [label for key, label in checks if not extracted.get(key)]
    if extracted.get("sales_status") == "Sales status unverified":
        missing.append("Sales Status")
    if extracted.get("construction_status") == "Construction status unverified":
        missing.append("Construction Status")
    pp = extracted.get("payment_plan") or {}
    if not pp.get("plan_name"):
        missing.append("Payment Plan Breakdown")
    missing.append("Live Individual Unit Availability (requires official availability sheet)")
    missing.append("Exact Travel Times & Nearby Schools/Hospitals (verify separately)")
    return missing
