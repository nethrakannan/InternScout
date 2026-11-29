
import csv
from pathlib import Path

from .browser import fetch_multiple_pages, search_public_webpages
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
        "verification_status"
    ]

    with RESULTS_FILE.open(
        "w",
        newline="",
        encoding="utf-8"
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=fields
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

    unique_internships = remove_duplicates(
        valid_internships
    )

    save_results(unique_internships)

    return unique_internships


def run_agent(urls):
    """
    Research webpages supplied directly by the user.
    """

    log_run_started()

    try:
        webpages = fetch_multiple_pages(urls)

        internships = process_webpages(webpages)

        log_run_completed()

        return internships

    except Exception as error:
        log_error(str(error))
        return []


def run_preference_search(preferences):
    """
    Discover public webpages using user preferences,
    then extract internship information from those webpages.
    """

    log_run_started()

    try:
        discovered_urls = search_public_webpages(
            preferences,
            max_results=10
        )

        if not discovered_urls:
            log_error("No public internship webpages were discovered.")
            save_results([])
            return []

        webpages = fetch_multiple_pages(
            discovered_urls
        )

        internships = process_webpages(webpages)

        log_run_completed()

        return internships

    except Exception as error:
        log_error(str(error))
        return []
