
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


CSV_FIELDS = [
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


def check_preference_match(internship, preferences):
    """Identify clear contradictions with user preferences."""

    reasons = []

    duration = preferences.get(
        "duration",
        "Any duration"
    )

    actual_duration = internship.get(
        "duration",
        ""
    )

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

    work_mode = preferences.get(
        "work_mode",
        "Any mode"
    )

    location = internship.get(
        "location",
        ""
    ).lower()

    if work_mode == "Remote / Online":

        if any(
            word in location
            for word in [
                "onsite",
                "on-site",
                "office",
                "hybrid"
            ]
        ):
            reasons.append("Work mode does not match")

    stipend_preference = preferences.get(
        "stipend",
        "Any stipend"
    )

    actual_stipend = internship.get(
        "stipend",
        ""
    ).lower()

    if stipend_preference == "Paid internship":

        if any(
            word in actual_stipend
            for word in [
                "unpaid",
                "no stipend",
                "without stipend"
            ]
        ):
            reasons.append("Internship is explicitly unpaid")

    if stipend_preference == "Unpaid internship":

        if (
            actual_stipend
            and actual_stipend not in [
                "not specified",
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


def save_results(internships):
    """Save internship records to CSV."""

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

        writer.writerows(internships)


def process_webpages(webpages):
    """Extract and validate internship records from webpages."""

    all_internships = []

    for webpage in webpages:

        html = webpage.get("html", "")
        url = webpage.get("url", "")

        if not html or not url:
            continue

        try:

            extracted = extract_internships(
                html,
                url
            )

            all_internships.extend(extracted)

        except Exception as error:

            log_error(
                f"Extraction failed for {url}: {error}"
            )

    valid_internships = []

    for internship in all_internships:

        result = prepare_internship_record(
            internship
        )

        if result["valid"]:

            valid_internships.append(
                result["record"]
            )

        else:

            log_error(
                "Rejected internship record: "
                + "; ".join(result["errors"])
            )

    return remove_duplicates(valid_internships)


def run_agent(urls):
    """Research public internship URLs supplied by the user."""

    log_run_started()

    try:

        if isinstance(urls, (list, tuple)):

            url_text = "\n".join(
                str(url) for url in urls
            )

        elif isinstance(urls, str):

            url_text = urls

        else:

            url_text = ""

        safe_urls = validate_user_urls(
            url_text
        )

        if not safe_urls:

            save_results([])

            log_error(
                "No valid public URLs were supplied."
            )

            log_run_completed()

            return []

        webpages = fetch_multiple_pages(
            safe_urls
        )

        internships = process_webpages(
            webpages
        )

        save_results(internships)

        log_run_completed()

        return internships

    except Exception as error:

        log_error(
            f"User URL research failed: {error}"
        )

        save_results([])

        return []


def run_preference_search(preferences):
    """Research configured public internship sources."""

    log_run_started()

    try:

        discovered_urls = search_public_webpages(
            preferences,
            max_results=10
        )

        if not discovered_urls:

            save_results([])

            log_error(
                "No public internship sources were available."
            )

            log_run_completed()

            return []

        webpages = fetch_multiple_pages(
            discovered_urls
        )

        extracted_internships = process_webpages(
            webpages
        )

        matching_internships = apply_preferences(
            extracted_internships,
            preferences
        )

        save_results(matching_internships)

        log_run_completed()

        return matching_internships

    except Exception as error:

        log_error(
            f"Automatic research failed: {error}"
        )

        save_results([])

        return []
