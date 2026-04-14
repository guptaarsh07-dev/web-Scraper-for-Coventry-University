"""
Coventry University Course Scraper
===================================
Scrapes structured course data from official Coventry University webpages.
Source: https://www.coventry.ac.uk/

Usage:
    python scraper.py

Output:
    coventry_courses.json  – 5 course records in the required schema
"""

import json
import time
import re
import sys
from typing import Optional

try:
    import requests
    from bs4 import BeautifulSoup
except ImportError:
    print("Missing dependencies. Run:  pip install requests beautifulsoup4")
    sys.exit(1)

# ─────────────────────────────────────────────
#  Constants
# ─────────────────────────────────────────────
BASE_URL = "https://www.coventry.ac.uk"
UNIVERSITY_NAME = "Coventry University"
COUNTRY = "United Kingdom"
CAMPUS = "Coventry University (Coventry)"
ADDRESS = "Priory Street, Coventry, CV1 5FB, United Kingdom"

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (compatible; CoventryCourseScraper/1.0; "
        "+https://www.coventry.ac.uk/)"
    ),
    "Accept": "text/html,application/xhtml+xml",
    "Accept-Language": "en-GB,en;q=0.9",
}

# Five course URLs to scrape – all on the official coventry.ac.uk domain
COURSE_URLS = [
    "https://www.coventry.ac.uk/course-structure/pg/ees/data-science-msc/?term=2025-26",
    "https://www.coventry.ac.uk/course-structure/pg/ees/cyber-security-msc/?term=2025-26",
    "https://www.coventry.ac.uk/course-structure/pg/ees/computer-science-msc/?term=2025-26",
    "https://www.coventry.ac.uk/course-structure/pg/ees/data-science-and-computational-intelligence-msc/?term=2025-26",
    "https://www.coventry.ac.uk/course-structure/pg/cbl/masters-in-business-administration/?term=2025-26",
]

# ─────────────────────────────────────────────
#  Helpers
# ─────────────────────────────────────────────

def safe_get(url: str, retries: int = 3, delay: float = 2.0) -> Optional[BeautifulSoup]:
    """Fetch a URL and return a BeautifulSoup object, or None on failure."""
    for attempt in range(1, retries + 1):
        try:
            response = requests.get(url, headers=HEADERS, timeout=20)
            response.raise_for_status()
            return BeautifulSoup(response.text, "html.parser")
        except requests.RequestException as exc:
            print(f"  [Attempt {attempt}/{retries}] Error fetching {url}: {exc}")
            if attempt < retries:
                time.sleep(delay)
    return None


def clean(text: Optional[str]) -> str:
    """Strip and normalise whitespace; return 'NA' for empty/None values."""
    if not text:
        return "NA"
    cleaned = re.sub(r"\s+", " ", text.strip())
    return cleaned if cleaned else "NA"


def find_text(soup: BeautifulSoup, *selectors, default: str = "NA") -> str:
    """Try CSS selectors in order and return the first matching text."""
    for selector in selectors:
        el = soup.select_one(selector)
        if el:
            return clean(el.get_text())
    return default


def extract_section_text(soup: BeautifulSoup, section_id: str) -> str:
    """Return all text inside a named section anchor (ct-sectionN)."""
    section = soup.find(id=section_id)
    if not section:
        return "NA"
    # Collect sibling content until the next section
    parts = []
    for sib in section.find_next_siblings():
        if sib.name and sib.get("id", "").startswith("ct-section"):
            break
        parts.append(sib.get_text(" ", strip=True))
    return clean(" ".join(parts)) if parts else "NA"


# ─────────────────────────────────────────────
#  Field extractors
# ─────────────────────────────────────────────

def get_course_name(soup: BeautifulSoup) -> str:
    """Extract the course title from the <h1> tag."""
    return find_text(soup, "h1", "h1.course-title", ".page-title h1")


def get_study_level(soup: BeautifulSoup) -> str:
    """Read study level from the course features block."""
    for el in soup.select(".course-features__item, .course-key-info li, .course-features p"):
        txt = el.get_text(" ", strip=True)
        if "study level" in txt.lower() or "postgraduate" in txt.lower() or "undergraduate" in txt.lower():
            return clean(txt)
    # Fallback: search anywhere on page for the label
    labels = soup.find_all(string=re.compile(r"Study level", re.I))
    for label in labels:
        parent = label.find_parent()
        if parent:
            nxt = parent.find_next_sibling()
            if nxt:
                return clean(nxt.get_text())
    return "NA"


def get_duration(soup: BeautifulSoup) -> str:
    """Extract course duration."""
    labels = soup.find_all(string=re.compile(r"\bDuration\b", re.I))
    for label in labels:
        parent = label.find_parent()
        if parent:
            nxt = parent.find_next_sibling()
            if nxt:
                return clean(nxt.get_text())
    for el in soup.select(".course-features__item, .course-key-info li"):
        if "duration" in el.get_text(strip=True).lower():
            return clean(el.get_text())
    return "NA"


def get_start_dates(soup: BeautifulSoup) -> str:
    """Extract all available start / intake dates."""
    labels = soup.find_all(string=re.compile(r"Start date", re.I))
    for label in labels:
        parent = label.find_parent()
        if parent:
            nxt = parent.find_next_sibling()
            if nxt:
                return clean(nxt.get_text())
    return "NA"


def get_entry_requirements(soup: BeautifulSoup) -> str:
    """Return the raw text of the entry requirements section."""
    section = soup.find(id="ct-section4")
    if not section:
        # Try heading search
        heading = soup.find(lambda t: t.name in ["h2", "h3"] and
                            "entry" in t.get_text(strip=True).lower())
        if heading:
            section = heading
    if not section:
        return "NA"
    texts = []
    for sib in section.find_next_siblings():
        if sib.name in ["h2", "h3"] and sib.get("id", "").startswith("ct-section"):
            break
        if sib.name in ["h2", "h3"] and "fees" in sib.get_text(strip=True).lower():
            break
        texts.append(sib.get_text(" ", strip=True))
    return clean(" ".join(texts)) if texts else "NA"


def get_fees(soup: BeautifulSoup) -> str:
    """Return the raw fees/funding section text."""
    section = soup.find(id="ct-section5")
    if not section:
        heading = soup.find(lambda t: t.name in ["h2", "h3"] and
                            "fees" in t.get_text(strip=True).lower())
        if heading:
            section = heading
    if not section:
        return "NA"
    texts = []
    for sib in section.find_next_siblings():
        if sib.name in ["h2", "h3"] and sib.get("id", "").startswith("ct-section"):
            break
        texts.append(sib.get_text(" ", strip=True))
        if len(texts) > 20:  # cap to avoid pulling in the whole page
            break
    return clean(" ".join(texts)) if texts else "NA"


def get_ielts(soup: BeautifulSoup) -> str:
    """Extract IELTS requirement from entry requirements text."""
    text = soup.get_text(" ")
    match = re.search(
        r"IELTS[:\s]+([0-9.]+\s+overall[^.;]*(?:component|band|part)[^.;]*[0-9.]+[^.;]*)",
        text, re.I
    )
    if match:
        return clean(match.group(0))
    match = re.search(r"IELTS[:\s]+([0-9.]+\s+overall[^.;]{0,80})", text, re.I)
    if match:
        return clean(match.group(0))
    return "NA"


def get_pte(soup: BeautifulSoup) -> str:
    """Extract PTE minimum score if mentioned."""
    text = soup.get_text(" ")
    match = re.search(r"PTE[:\s]*([0-9]+[^.;]{0,60})", text, re.I)
    if match:
        return clean(match.group(0))
    return "NA"


def get_toefl(soup: BeautifulSoup) -> str:
    """Extract TOEFL minimum score if mentioned."""
    text = soup.get_text(" ")
    match = re.search(r"TOEFL\s+(?:iBT)?[:\s]*([0-9]+[^.;]{0,80})", text, re.I)
    if match:
        return clean(match.group(0))
    return "NA"


def get_tuition_fee(soup: BeautifulSoup) -> str:
    """Extract tuition fee from the fees section."""
    text = soup.get_text(" ")
    # Look for table-like fee mentions
    match = re.search(
        r"(?:International|Overseas)[^\n£]*£\s?([0-9,]+)", text, re.I
    )
    if match:
        return f"£{match.group(1)} per year (International)"
    match = re.search(r"£\s?([0-9,]{4,6})\s*(?:per year)?", text)
    if match:
        return f"£{match.group(1)} per year"
    return "NA"


def get_scholarships(soup: BeautifulSoup) -> str:
    """Return scholarship info from the page."""
    text = soup.get_text(" ")
    match = re.search(
        r"(scholarship[s]?[^.]{0,300})",
        text, re.I
    )
    if match:
        return clean(match.group(1))
    return "NA"


def get_mandatory_docs(soup: BeautifulSoup) -> str:
    """Extract mandatory documents from the entry requirements section."""
    text = soup.get_text(" ")
    docs_match = re.search(
        r"(documents?[^.]{0,400})",
        text, re.I
    )
    if docs_match:
        snippet = clean(docs_match.group(1))
        if len(snippet) < 30:
            return "NA"
        return snippet
    return "NA"


def get_work_exp(soup: BeautifulSoup) -> str:
    """Check if work experience is mandatory."""
    text = soup.get_text(" ")
    match = re.search(
        r"((?:minimum|at least|two|2|three|3)\s+years?\s+(?:of\s+)?(?:post[- ]degree\s+)?(?:full[- ]time\s+)?work\s+experience[^.]{0,100})",
        text, re.I
    )
    if match:
        return clean(match.group(1))
    return "NA"


def get_ug_gpa(soup: BeautifulSoup) -> str:
    """Extract minimum UG degree requirement."""
    text = soup.get_text(" ")
    match = re.search(
        r"((?:second|2nd|2:1|2:2|honours|bachelor)[^.;]{0,120}degree[^.;]{0,80})",
        text, re.I
    )
    if match:
        return clean(match.group(1))
    return "NA"


def get_backlogs(soup: BeautifulSoup) -> str:
    """Check for backlog policy mentions."""
    text = soup.get_text(" ")
    match = re.search(r"(backlog[s]?[^.]{0,150})", text, re.I)
    if match:
        return clean(match.group(1))
    return "NA"


# ─────────────────────────────────────────────
#  Main course scraper
# ─────────────────────────────────────────────

def scrape_course(url: str) -> dict:
    """Fetch a single course page and return a populated schema dict."""
    print(f"  Scraping: {url}")
    soup = safe_get(url)

    if soup is None:
        print(f"  ⚠ Failed to fetch: {url}")
        return build_empty_record(url)

    record = {
        "program_course_name":              get_course_name(soup),
        "university_name":                  UNIVERSITY_NAME,
        "course_website_url":               url,
        "campus":                           CAMPUS,
        "country":                          COUNTRY,
        "address":                          ADDRESS,
        "study_level":                      get_study_level(soup),
        "course_duration":                  get_duration(soup),
        "all_intakes_available":            get_start_dates(soup),
        "mandatory_documents_required":     get_mandatory_docs(soup),
        "yearly_tuition_fee":               get_tuition_fee(soup),
        "scholarship_availability":         get_scholarships(soup),
        "gre_gmat_mandatory_min_score":     "NA",   # Coventry does not require GRE/GMAT
        "indian_regional_institution_restrictions": "NA",
        "class_12_boards_accepted":         "NA",   # PG courses; no class 12 requirement stated
        "gap_year_max_accepted":            "NA",
        "min_duolingo":                     "NA",
        "english_waiver_class12":           "NA",
        "english_waiver_moi":               "NA",
        "min_ielts":                        get_ielts(soup),
        "kaplan_test_of_english":           "NA",
        "min_pte":                          get_pte(soup),
        "min_toefl":                        get_toefl(soup),
        "ug_academic_min_gpa":              get_ug_gpa(soup),
        "twelfth_pass_min_cgpa":            "NA",   # PG courses; not applicable
        "mandatory_work_exp":               get_work_exp(soup),
        "max_backlogs":                     get_backlogs(soup),
    }
    return record


def build_empty_record(url: str) -> dict:
    """Return a schema-compliant record with NA values for failed fetches."""
    return {
        "program_course_name":              "NA",
        "university_name":                  UNIVERSITY_NAME,
        "course_website_url":               url,
        "campus":                           CAMPUS,
        "country":                          COUNTRY,
        "address":                          ADDRESS,
        "study_level":                      "NA",
        "course_duration":                  "NA",
        "all_intakes_available":            "NA",
        "mandatory_documents_required":     "NA",
        "yearly_tuition_fee":              "NA",
        "scholarship_availability":         "NA",
        "gre_gmat_mandatory_min_score":     "NA",
        "indian_regional_institution_restrictions": "NA",
        "class_12_boards_accepted":         "NA",
        "gap_year_max_accepted":            "NA",
        "min_duolingo":                     "NA",
        "english_waiver_class12":           "NA",
        "english_waiver_moi":               "NA",
        "min_ielts":                        "NA",
        "kaplan_test_of_english":           "NA",
        "min_pte":                          "NA",
        "min_toefl":                        "NA",
        "ug_academic_min_gpa":              "NA",
        "twelfth_pass_min_cgpa":            "NA",
        "mandatory_work_exp":               "NA",
        "max_backlogs":                     "NA",
    }


# ─────────────────────────────────────────────
#  Entry point
# ─────────────────────────────────────────────

def main():
    print("=" * 60)
    print("Coventry University Course Scraper")
    print("Source: https://www.coventry.ac.uk/")
    print("=" * 60)

    courses = []
    seen_urls = set()

    for url in COURSE_URLS:
        if url in seen_urls:
            print(f"  Skipping duplicate URL: {url}")
            continue
        seen_urls.add(url)

        record = scrape_course(url)
        courses.append(record)

        if len(courses) >= 5:
            break

        time.sleep(1.5)  # polite crawl delay

    output_file = "coventry_courses.json"
    with open(output_file, "w", encoding="utf-8") as f:
        json.dump(courses, f, indent=2, ensure_ascii=False)

    print(f"\n✅ Done – {len(courses)} course(s) saved to '{output_file}'")
    return courses


if __name__ == "__main__":
    main()
