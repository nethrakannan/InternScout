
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
    """Remove duplicate internship records."""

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
    """Save internship records to CSV while preserving evidence."""

    RESULTS_FILE.parent.mkdir(
        parents=True,
        exist_ok=True
    )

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
    """Extract and validate internship records from webpages."""

    all_internships = []

    for webpage in webpages:

        html = webpage.get("html", "")
        url = webpage.get("url", "")

        if not html or not url:
            continue

        try:
            extracted = extract_internships(html, url)
            all_internships.extend(extracted)

        except Exception as error:
            log_error(
                f"Extraction failed for {url}: {error}"
            )

    valid_internships = []

    for internship in all_internships:

        result = prepare_internship_record(internship)

        if result["valid"]:
            valid_internships.append(result["record"])

        else:
            log_error(
                "Rejected internship record: "
                + "; ".join(result["errors"])
            )

    return remove_duplicates(valid_internships)


def domain_matches(internship, domain):
    """Match a domain using meaningful keywords, not generic words."""

    searchable_text = " ".join([
        internship.get("title", ""),
        internship.get("company", ""),
        internship.get("eligibility", "")
    ]).lower()

    domain = domain.lower().strip()

    if not domain:
        return False

    if domain in searchable_text:
        return True

    ignored_words = {
        "intern", "internship", "development",
        "developer", "engineering", "engineer",
        "technology", "technologies", "programming",
        "trainee", "training", "job", "jobs",
        "work", "online", "remote"
    }

    keywords = [
        word
        for word in re.findall(r"[a-zA-Z0-9]+", domain)
        if word not in ignored_words
    ]

    if not keywords:
        return False

    return all(
        keyword in searchable_text
        for keyword in keywords
    )


def run_domain_search(domain, max_results=30):
    """Search public internship sources for a user-entered domain."""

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

        preferences = {
            "domain": domain
        }

        discovered_urls = search_public_webpages(
            preferences,
            max_results=MAX_PAGES_PER_RUN
        )

        safe_urls = validate_user_urls(
            "\n".join(discovered_urls)
        )

        if not safe_urls:
            save_results([])
            log_error("No accessible public internship sources were found.")
            log_run_completed()
            return []

        webpages = fetch_multiple_pages(safe_urls)

        extracted_internships = process_webpages(webpages)

        matching_internships = [
            internship
            for internship in extracted_internships
            if domain_matches(internship, domain)
        ]

        matching_internships = matching_internships[:max_results]

        for internship in matching_internships:
            internship["match_status"] = "Needs review"
            internship["match_notes"] = (
                "Domain keyword match found. "
                "Manually verify the internship details."
            )

        save_results(matching_internships)

        log_run_completed()

        return matching_internships

    except Exception as error:

        log_error(
            f"Domain-based research failed: {error}"
        )

        save_results([])

        log_run_completed()

        return []


def check_preference_match(internship, preferences):
    """Identify clear contradictions with user preferences."""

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
    """Keep records without clear preference contradictions."""

    matching_records = []

    for internship in internships:

        reasons = check_preference_match(
            internship,
            preferences
        )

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
    """Research public internship URLs supplied by the user."""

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
    """Research configured public internship sources."""

    log_run_started()

    try:

        discovered_urls = search_public_webpages(
            preferences,
            max_results=MAX_PAGES_PER_RUN
        )

        if not discovered_urls:
            save_results([])
            log_error("No public internship sources were available.")
            log_run_completed()
            return []

        safe_urls = validate_user_urls(
            "\n".join(discovered_urls)
        )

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
