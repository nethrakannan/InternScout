
import csv
from pathlib import Path

from .browser import fetch_multiple_pages
from .extractor import extract_internships
from .validator import prepare_internship_record
from .logger import log_run_started, log_run_completed, log_error


PROJECT_ROOT = Path(__file__).resolve().parent.parent

RESULTS_FILE = PROJECT_ROOT / "data" / "results.csv"


def remove_duplicates(internships):
    """
    Remove duplicate internship records.
    """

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
    """
    Save internship information into a CSV file.
    """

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

        writer = csv.DictWriter(file, fieldnames=fields)

        writer.writeheader()
        writer.writerows(internships)


def run_agent(urls):
    """
    Run the InternScout internship research process.
    """

    log_run_started()

    all_internships = []

    try:
        # Step 1: Visit public webpages
        webpages = fetch_multiple_pages(urls)

        # Step 2: Extract internship information
        for webpage in webpages:

            extracted = extract_internships(
                webpage["html"],
                webpage["url"]
            )

            all_internships.extend(extracted)

        # Step 3: Validate internship information
        valid_internships = []

        for internship in all_internships:

            result = prepare_internship_record(internship)

            if result["valid"]:
                valid_internships.append(result["record"])

        # Step 4: Remove duplicate records
        unique_internships = remove_duplicates(valid_internships)

        # Step 5: Save results
        save_results(unique_internships)

        log_run_completed()

        return unique_internships

    except Exception as error:
        log_error(str(error))
        return []
