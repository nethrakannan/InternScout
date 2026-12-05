
import csv
import json
import re
from pathlib import Path

from .browser import (
    fetch_multiple_pages,
    search_public_webpages,
    validate_user_urls
)

from .extractor import extract_internships
from .validator import prepare_internship_record
from .safety import MAX_PAGES_PER_RUN

from .logger import (
    log_run_started,
    log_run_completed,
    log_error
)


PROJECT_ROOT = Path(__file__).resolve().parent.parent
RESULTS_FILE = PROJECT_ROOT / "data" / "results.csv"

NOT_STATED = "Not stated on source"

CSV_FIELDS = [
    "title",
    "company",
    "location",
    "stipend",
    "duration",
    "eligibility",
    "deadline",
    "fee_status",
    "source_url",
    "verification_status",
    "evidence",
    "match_status",
    "match_notes"
]


def remove_duplicates(internships):
    unique_records = []
    seen = set()

    for internship in internships:
        key = (
            internship.get("title", "").strip().lower(),
            internship.get("company", "").strip().lower()
        )

        if key not in seen:
            seen.add(key)
            unique_records.append(internship)

    return unique_records


def save_results(internships):
    RESULTS_FILE.parent.mkdir(parents=True, exist_ok=True)

    with RESULTS_FILE.open(
        "w",
        newline="",
        encoding="utf-8"
    ) as file:
        writer = csv.DictWriter(
            file,
            fieldnames=CSV_FIELDS,
            extrasaction="ignore"
        )

        writer.writeheader()

        for internship in internships:
            row = internship.copy()
            evidence = row.get("evidence", {})

            if isinstance(evidence, dict):
                row["evidence"] = json.dumps(
                    evidence,
                    ensure_ascii=False
                )

            writer.writerow(row)


def process_webpages(webpages):
    all_internships = []

    print("\n========== EXTRACTION DIAGNOSTICS ==========")
    print("Pages received:", len(webpages))

    for webpage in webpages:
        html = webpage.get("html", "")
        url = webpage.get("url", "")

        if not html or not url:
            continue

        print("\nExtracting:", url)

        try:
            extracted = extract_internships(html, url)
            print("Records extracted:", len(extracted))
            all_internships.extend(extracted)

        except Exception as error:
            print("Extraction error:", error)
            log_error(f"Extraction failed for {url}: {error}")

    print("\nTotal extracted:", len(all_internships))

    valid_internships = []

    for internship in all_internships:
        result = prepare_internship_record(internship)

        if result["valid"]:
            valid_internships.append(result["record"])
        else:
            print("Rejected record:", result["errors"])
            log_error(
                "Rejected internship record: "
                + "; ".join(result["errors"])
            )

    valid_internships = remove_duplicates(valid_internships)

    print("Valid unique records:", len(valid_internships))
    print("============================================\n")

    return valid_internships


def domain_matches(internship, domain):
    """
    Match internships using relevant role titles and skills.
    Company names and locations are not used to decide the domain.
    """

    title = internship.get("title", "")
    eligibility = internship.get("eligibility", "")

    searchable_text = f"{title} {eligibility}".lower()
    searchable_text = re.sub(r"[^a-z0-9+#.]+", " ", searchable_text)
    searchable_text = re.sub(r"\s+", " ", searchable_text).strip()

    domain = domain.lower().strip()
    domain = re.sub(r"[^a-z0-9+#.]+", " ", domain)
    domain = re.sub(r"\s+", " ", domain).strip()

    if not domain:
        return False

    # Related terms for common internship domains.
    domain_keywords = {
        "cyber security": [
            "cyber security",
            "cybersecurity",
            "ethical hacking",
            "information security",
            "network security",
            "penetration testing",
            "security analyst",
            "application security",
            "soc analyst"
        ],

        "cybersecurity": [
            "cyber security",
            "cybersecurity",
            "ethical hacking",
            "information security",
            "network security",
            "penetration testing",
            "security analyst",
            "application security",
            "soc analyst"
        ],

        "data science": [
            "data science",
            "data scientist",
            "data analytics",
            "data analyst",
            "machine learning",
            "statistical analysis",
            "predictive modelling",
            "predictive modeling"
        ],

        "web development": [
            "web development",
            "web developer",
            "frontend development",
            "front end development",
            "backend development",
            "back end development",
            "full stack development",
            "fullstack development",
            "html",
            "css",
            "javascript",
            "react",
            "angular",
            "node.js",
            "wordpress"
        ],

        "aiml": [
            "artificial intelligence",
            "machine learning",
            "deep learning",
            "generative ai",
            "natural language processing",
            "computer vision",
            "neural networks"
        ],

        "ai ml": [
            "artificial intelligence",
            "machine learning",
            "deep learning",
            "generative ai",
            "natural language processing",
            "computer vision",
            "neural networks"
        ],

        "artificial intelligence": [
            "artificial intelligence",
            "machine learning",
            "deep learning",
            "generative ai",
            "natural language processing",
            "computer vision"
        ],

        "machine learning": [
            "machine learning",
            "artificial intelligence",
            "deep learning",
            "neural networks",
            "natural language processing"
        ],

        "python": [
            "python",
            "python programming",
            "python developer",
            "django",
            "flask"
        ],

        "java": [
            "java programming",
            "java developer",
            "core java",
            "spring boot"
        ]
    }

    keywords = domain_keywords.get(domain)

    if not keywords:
        keywords = [domain]

    for keyword in keywords:
        keyword = keyword.lower().strip()

        pattern = (
            r"(?<![a-z0-9])"
            + re.escape(keyword).replace(r"\ ", r"\s+")
            + r"(?![a-z0-9])"
        )

        if re.search(pattern, searchable_text):
            return True

    return False

def run_domain_search(domain, max_results=30):
    log_run_started()

    try:
        if not isinstance(domain, str) or not domain.strip():
            save_results([])
            log_error("A valid internship domain was not provided.")
            log_run_completed()
            return []

        domain = domain.strip()

        try:
            max_results = int(max_results)
        except (TypeError, ValueError):
            max_results = 30

        max_results = max(1, min(max_results, 100))

        preferences = {"domain": domain}

        discovered_urls = search_public_webpages(
            preferences,
            max_results=MAX_PAGES_PER_RUN
        )

        print("\n========== SEARCH DIAGNOSTICS ==========")
        print("Search domain:", domain)
        print("Discovered URLs:", len(discovered_urls))

        for url in discovered_urls:
            print(url)

        safe_urls = validate_user_urls(
            "\n".join(discovered_urls)
        )

        print("\nSafe URLs:", len(safe_urls))

        if not safe_urls:
            save_results([])
            log_error("No accessible public internship sources were found.")
            log_run_completed()
            return []

        webpages = fetch_multiple_pages(
            safe_urls,
            domain=domain
        )

        print("\nFetched pages:", len(webpages))

        for page in webpages:
            print(page.get("url", ""))

        extracted_internships = process_webpages(webpages)

        matching_internships = [
            internship
            for internship in extracted_internships
            if domain_matches(internship, domain)
        ]

        matching_internships = matching_internships[:max_results]

        print("\nDomain-matching records:", len(matching_internships))
        print("========================================\n")

        for internship in matching_internships:
            internship["match_status"] = "Needs review"
            internship["match_notes"] = (
                "At least one domain keyword matched. "
                "Manually verify the internship details."
            )

        save_results(matching_internships)
        log_run_completed()

        return matching_internships

    except Exception as error:
        log_error(f"Domain-based research failed: {error}")
        save_results([])
        log_run_completed()
        return []


def check_preference_match(internship, preferences):
    reasons = []

    duration = preferences.get("duration", "Any duration")
    actual_duration = internship.get("duration", "")

    if (
        duration != "Any duration"
        and actual_duration
        and actual_duration.lower() not in [
            "not specified",
            "not stated on source",
            "unknown"
        ]
        and duration.lower() not in actual_duration.lower()
    ):
        reasons.append("Duration does not match")

    work_mode = preferences.get("work_mode", "Any mode")
    location = internship.get("location", "").lower()

    if work_mode == "Remote / Online":
        if any(word in location for word in [
            "onsite", "on-site", "office", "hybrid"
        ]):
            reasons.append("Work mode does not match")

    stipend_preference = preferences.get("stipend", "Any stipend")
    actual_stipend = internship.get("stipend", "").lower()

    if stipend_preference == "Paid internship":
        if any(word in actual_stipend for word in [
            "unpaid", "no stipend", "without stipend"
        ]):
            reasons.append("Internship is explicitly unpaid")

    if stipend_preference == "Unpaid internship":
        if (
            actual_stipend
            and actual_stipend not in [
                "not specified",
                "not stated on source",
                "unknown"
            ]
            and any(char.isdigit() for char in actual_stipend)
        ):
            reasons.append("Stipend is specified")

    return reasons


def apply_preferences(internships, preferences):
    matching_records = []

    for internship in internships:
        reasons = check_preference_match(internship, preferences)

        if reasons:
            continue

        record = internship.copy()
        record["match_status"] = "Needs review"
        record["match_notes"] = (
            "No clear mismatch found. "
            "Manually verify the internship details."
        )

        if preferences.get("no_fee_required"):
            if record.get("fee_status") != "no fee mentioned":
                record["match_notes"] += (
                    " No-fee status has not been confirmed."
                )

        if preferences.get("certificate") == "Certificate required":
            record["match_notes"] += (
                " Certificate availability needs confirmation."
            )

        matching_records.append(record)

    return matching_records


def run_agent(urls):
    log_run_started()

    try:
        if isinstance(urls, (list, tuple)):
            url_text = "\n".join(str(url) for url in urls)
        elif isinstance(urls, str):
            url_text = urls
        else:
            url_text = ""

        safe_urls = validate_user_urls(url_text)

        if not safe_urls:
            save_results([])
            log_error("No valid public URLs were supplied.")
            log_run_completed()
            return []

        webpages = fetch_multiple_pages(safe_urls)
        internships = process_webpages(webpages)

        save_results(internships)
        log_run_completed()

        return internships

    except Exception as error:
        log_error(f"User URL research failed: {error}")
        save_results([])
        log_run_completed()
        return []


def run_preference_search(preferences):
    log_run_started()

    try:
        discovered_urls = search_public_webpages(
            preferences,
            max_results=MAX_PAGES_PER_RUN
        )

        print("\nPreference search discovered:", len(discovered_urls))

        safe_urls = validate_user_urls("\n".join(discovered_urls))

        webpages = fetch_multiple_pages(safe_urls)
        extracted_internships = process_webpages(webpages)

        matching_internships = apply_preferences(
            extracted_internships,
            preferences
        )

        save_results(matching_internships)
        log_run_completed()

        return matching_internships

    except Exception as error:
        log_error(f"Automatic research failed: {error}")
        save_results([])
        log_run_completed()
        return []
