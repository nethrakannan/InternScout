
from urllib.parse import urlsplit

from .safety import is_safe_public_url


# Information that every internship record must contain
REQUIRED_FIELDS = [
    "title",
    "company",
    "source_url"
]


# Allowed fee-status values
ALLOWED_FEE_STATUSES = [
    "fee mentioned",
    "no fee mentioned",
    "fee unclear"
]


def validate_internship(internship):
    """
    Check whether an internship record contains valid information.

    Returns:
        (True, []) if the record is valid.
        (False, errors) if something needs correction.
    """

    errors = []

    # Check whether the input is a dictionary
    if not isinstance(internship, dict):
        return False, ["Internship record must be a dictionary."]

    # Check required fields
    for field in REQUIRED_FIELDS:
        value = internship.get(field)

        if not isinstance(value, str) or not value.strip():
            errors.append(f"Missing or invalid field: {field}")

    # Check the source webpage
    source_url = internship.get("source_url")

    if isinstance(source_url, str) and source_url.strip():
        if not is_safe_public_url(source_url):
            errors.append("Source URL is not an allowed public URL.")

        else:
            parsed = urlsplit(source_url)

            if not parsed.hostname or "." not in parsed.hostname:
                errors.append("Source URL must contain a valid public domain.")

    # Check the fee status
    fee_status = internship.get("fee_status", "fee unclear")

    if fee_status not in ALLOWED_FEE_STATUSES:
        errors.append("Invalid fee status.")

    # Check other information fields
    optional_fields = [
        "location",
        "stipend",
        "duration",
        "eligibility",
        "verification_status"
    ]

    for field in optional_fields:
        value = internship.get(field)

        if value is not None and not isinstance(value, str):
            errors.append(f"Invalid information in field: {field}")

    # Return validation result
    if errors:
        return False, errors

    return True, []


def prepare_internship_record(internship):
    """
    Prepare a consistent internship record for displaying or saving.
    """

    valid, errors = validate_internship(internship)

    if not valid:
        return {
            "valid": False,
            "errors": errors,
            "record": None
        }

    record = {
        "title": internship["title"].strip(),
        "company": internship["company"].strip(),
        "location": internship.get("location", "Not specified"),
        "stipend": internship.get("stipend", "Not specified"),
        "duration": internship.get("duration", "Not specified"),
        "eligibility": internship.get("eligibility", "Not specified"),
        "fee_status": internship.get("fee_status", "fee unclear"),
        "source_url": internship["source_url"].strip(),
        "verification_status": internship.get(
            "verification_status",
            "Needs review"
        )
    }

    return {
        "valid": True,
        "errors": [],
        "record": record
    }
