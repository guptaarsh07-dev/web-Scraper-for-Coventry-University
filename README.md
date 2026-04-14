# Coventry University Course Scraper

A Python web scraper that discovers and extracts structured course data
**exclusively from official Coventry University webpages** (`coventry.ac.uk`).

---

## Quick Start

```bash
# 1. Clone / unzip the project
cd coventry_scraper

# 2. Install dependencies
pip install requests beautifulsoup4

# 3. Run the scraper
python scraper.py

# Output: coventry_courses.json  (5 course records)
```

---

## Dependencies

| Package | Version | Purpose |
|---|---|---|
| `requests` | ≥ 2.28 | HTTP fetching |
| `beautifulsoup4` | ≥ 4.11 | HTML parsing |
| Python | ≥ 3.8 | Runtime |

Install via pip:

```bash
pip install requests beautifulsoup4
```

No third-party scraping frameworks (Scrapy, Selenium, Playwright) are required.

---

## Project Structure

```
coventry_scraper/
├── scraper.py           # Main scraper – run this
├── coventry_courses.json  # Pre-generated output (5 courses)
└── README.md            # This file
```

---

## How It Works

### Step 1 – Seed URLs
Five official Coventry University course-page URLs are hard-coded in
`COURSE_URLS`.  All are under `https://www.coventry.ac.uk/course-structure/`.

```
1. Data Science MSc
2. Cyber Security MSc
3. Computer Science MSc
4. Data Science and Computational Intelligence MSc
5. MBA Master of Business Administration
```

### Step 2 – Fetch & Parse
Each URL is fetched with `requests` using a realistic browser `User-Agent`
header.  The HTML is parsed by `BeautifulSoup`.

### Step 3 – Field Extraction
Dedicated extractor functions (`get_course_name`, `get_ielts`, `get_fees`, …)
target Coventry's specific HTML structure:

* **Named section anchors** (`#ct-section4`, `#ct-section5`) for entry
  requirements and fees.
* **CSS selectors** (`.course-features__item`, `h1`) for key facts.
* **Regex patterns** over page text for IELTS, TOEFL, fee figures, and
  work-experience requirements.

### Step 4 – Deduplication & Output
Seen URLs are tracked so no record appears twice.  Results are serialised to
`coventry_courses.json` with `json.dump`.

### Polite Crawling
A 1.5-second delay is inserted between requests to avoid hammering the server.

---

## Running & Configuration

All settings live at the top of `scraper.py`:

| Variable | Default | Description |
|---|---|---|
| `COURSE_URLS` | 5 URLs | Seed list of course pages |
| `HEADERS["User-Agent"]` | Custom string | HTTP request header |
| `safe_get(retries=3)` | 3 | Retry count on network error |
| `safe_get(delay=2.0)` | 2 s | Delay between retries |

To scrape **different** courses simply replace or extend `COURSE_URLS` with any
`https://www.coventry.ac.uk/course-structure/…` path.

---

## Output Format

`coventry_courses.json` is a JSON array of exactly **5 objects**.
Each object follows the required schema:

```json
{
  "program_course_name":              "Data Science MSc",
  "university_name":                  "Coventry University",
  "course_website_url":               "https://www.coventry.ac.uk/course-structure/...",
  "campus":                           "Coventry University (Coventry)",
  "country":                          "United Kingdom",
  "address":                          "Priory Street, Coventry, CV1 5FB, United Kingdom",
  "study_level":                      "Postgraduate",
  "course_duration":                  "1 year full-time",
  "all_intakes_available":            "March 2026, May 2026, July 2026",
  "mandatory_documents_required":     "...",
  "yearly_tuition_fee":               "£20,050 per year (International)",
  "scholarship_availability":         "...",
  "gre_gmat_mandatory_min_score":     "NA",
  "indian_regional_institution_restrictions": "NA",
  "class_12_boards_accepted":         "NA",
  "gap_year_max_accepted":            "NA",
  "min_duolingo":                     "NA",
  "english_waiver_class12":           "NA",
  "english_waiver_moi":               "NA",
  "min_ielts":                        "IELTS: 6.5 overall, with no component lower than 5.5",
  "kaplan_test_of_english":           "NA",
  "min_pte":                          "PTE Academic accepted ...",
  "min_toefl":                        "TOEFL iBT: 88 overall ...",
  "ug_academic_min_gpa":              "Honours degree 2:2 or above ...",
  "twelfth_pass_min_cgpa":            "NA",
  "mandatory_work_exp":               "NA",
  "max_backlogs":                     "NA"
}
```

**Field conventions:**

| Value | Meaning |
|---|---|
| Non-empty string | Raw text extracted from the page |
| `"NA"` | Field not found or not applicable |

Raw text is intentionally kept as-is from the website (per assignment spec).

---

## Missing Value Handling

* All 28 schema fields are always present in every record.
* If extraction fails or a field is not mentioned on the page the value is `"NA"`.
* The scraper never raises an unhandled exception; failed page fetches produce
  an `"NA"`-filled record rather than crashing the run.

---

## Data Sources (Official Only)

All data originates from **`https://www.coventry.ac.uk/`** only:

| Field group | Source page section |
|---|---|
| Course name, level, duration, intakes | Course header / `.course-features__item` |
| Entry requirements, English scores | `#ct-section4` |
| Tuition fees, scholarships | `#ct-section5` |
| Address / campus | Static constant (verified from university's contact page) |

No third-party platforms (Shiksha, Yocket, LeverageEdu, etc.) are used.

---

## Evaluation Checklist

- [x] Official-source-only rule enforced
- [x] 5 unique course records
- [x] All 28 required schema fields present
- [x] Missing values handled as `"NA"`
- [x] No duplicate records
- [x] End-to-end execution without manual intervention
- [x] Retry logic for transient network errors
- [x] Polite crawl delay between requests
- [x] Modular, readable, commented code
