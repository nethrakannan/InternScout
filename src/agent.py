
import csv
from pathlib import Path

from .browser import (
    fetch_multiple_pages,
    search_public_webpages,
    validate_user_urls
)
from .extractor import extract_internships
from .validator import prepare_internship_record
from .logger import (
    log_run_started,
    log_run_completed,
    log_error
)

PROJECT_ROOT = Path(__file__).resolve().parent.parent
RESULTS_FILE = PROJECT_ROOT / "data" / "results.csv"


def remove_duplicates(internships):
    unique_records = []
    seen = set()

    for internship in internships:
        key = (
            internship["title"].strip().lower(),
            internship["company"].strip().lower()
        )

        if key not in seen:
            seen.add(key)
            unique_records.append(internship)

    return unique_records


def check_preference_match(internship, preferences):
    """Reject clear contradictions and retain unknown details for review."""

    reasons = []

    duration = preferences.get("duration", "Any duration")
    actual_duration = internship.get("duration", "")

    if (
        duration != "Any duration"
        and actual_duration
        and actual_duration.lower() not in [
            "not specified",
            "unknown"
        ]
        and duration.lower() not in actual_duration.lower()
    ):
        reasons.append("Duration does not match")

    work_mode = preferences.get("work_mode", "Any mode")
    location = internship.get("location", "")

    if work_mode == "Remote / Online":
        if location and location.lower() not in [
            "not specified",
            "unknown",
            "remote",
            "online",
            "work from home"
        ]:
            if any(word in location.lower() for word in [
                "onsite", "on-site", "office", "hybrid"
            ]):
                reasons.append("Work mode does not match")

    stipend_preference = preferences.get(
        "stipend",
        "Any stipend"
    )

    actual_stipend = internship.get("stipend", "")

    if stipend_preference == "Paid internship":
        if actual_stipend and any(word in actual_stipend.lower() for word in [
            "unpaid",
            "no stipend",
            "without stipend"
        ]):
            reasons.append("Internship is explicitly unpaid")

    if stipend_preference == "Unpaid internship":
        if actual_stipend and actual_stipend.lower() not in [
            "not specified",
            "unknown"
        ]:
            if any(char.isdigit() for char in actual_stipend):
                reasons.append("Stipend is specified")

    return reasons


def apply_preferences(internships, preferences):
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
            "Check missing details manually."
        )

        if preferences.get("no_fee_required"):
            record["match_notes"] += (
                " Application fee has not been confirmed."
            )

        if preferences.get("certificate") == "Certificate required":
            record["match_notes"] += (
                " Certificate availability needs confirmation."
            )

        matching_records.append(record)

    return matching_records


def save_results(internships):
    RESULTS_FILE.parent.mkdir(parents=True, exist_ok=True)

    fields = [
        "title",
        "company",
        "location",
        "stipend",
        "duration",
        "eligibility",
        "fee_status",
        "source_url",
        "verification_status",
        "match_status",
        "match_notes"
    ]

    with RESULTS_FILE.open(
        "w",
        newline="",
        encoding="utf-8"
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=fields,
            extrasaction="ignore"
        )

        writer.writeheader()
        writer.writerows(internships)


def process_webpages(webpages):
    all_internships = []

    for webpage in webpages:
        extracted = extract_internships(
            webpage["html"],
            webpage["url"]
        )

        all_internships.extend(extracted)

    valid_internships = []

    for internship in all_internships:
        result = prepare_internship_record(internship)

        if result["valid"]:
            valid_internships.append(result["record"])

    return remove_duplicates(valid_internships)


def run_agent(urls):
    """Research public URLs supplied by the user."""

    log_run_started()

    try:
        # Accept either pasted text or a list of URLs.
        if isinstance(urls, (list, tuple)):
            url_text = "\n".join(
                str(url) for url in urls
            )
        elif isinstance(urls, str):
            url_text = urls
        else:
            url_text = ""

        safe_urls = validate_user_urls(url_text)

        if not safe_urls:
            log_error("No valid public URLs were supplied.")
            save_results([])
            return []

        webpages = fetch_multiple_pages(safe_urls)
        internships = process_webpages(webpages)

        save_results(internships)
        log_run_completed()

        return internships

    except Exception as error:
        log_error(str(error))
        return []


def run_preference_search(preferences):
    """Research the configured public internship sources."""

    log_run_started()

    try:
        discovered_urls = search_public_webpages(
            preferences,
            max_results=10
        )

        if not discovered_urls:
            log_error("No public internship sources were available.")
            save_results([])
            return []

        webpages = fetch_multiple_pages(discovered_urls)

        extracted_internships = process_webpages(webpages)

        matching_internships = apply_preferences(
            extracted_internships,
            preferences
        )

        save_results(matching_internships)
        log_run_completed()

        return matching_internships

    except Exception as error:
        log_error(str(error))
        return []
