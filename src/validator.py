
from urllib.parse import urlsplit

from .safety import is_safe_public_url


NOT_STATED = "Not stated on source"

REQUIRED_FIELDS = [
    "title",
    "company",
    "source_url"
]


def validate_internship(internship):
    """Validate an internship record without inventing missing details."""

    errors = []

    if not isinstance(internship, dict):
        return False, ["Internship record must be a dictionary."]

    for field in REQUIRED_FIELDS:
        value = internship.get(field)

        if not isinstance(value, str) or not value.strip():
            errors.append(f"Missing or invalid field: {field}")

    title = internship.get("title", "")
    company = internship.get("company", "")

    if isinstance(title, str) and title.strip().lower() in [
        "not specified",
        "unknown",
        "not stated on source"
    ]:
        errors.append("Internship title is unknown.")

    if isinstance(company, str) and company.strip().lower() in [
        "not specified",
        "unknown"
    ]:
        errors.append("Company name is unknown.")

    source_url = internship.get("source_url")

    if isinstance(source_url, str) and source_url.strip():
        if not is_safe_public_url(source_url):
            errors.append("Source URL is not an allowed public URL.")
        else:
            parsed = urlsplit(source_url)

            if not parsed.hostname or "." not in parsed.hostname:
                errors.append(
                    "Source URL must contain a valid public domain."
                )

    fee_status = internship.get("fee_status", NOT_STATED)

    if not isinstance(fee_status, str) or not fee_status.strip():
        errors.append("Invalid fee status.")

    optional_fields = [
        "location",
        "stipend",
        "duration",
        "eligibility",
        "verification_status",
        "deadline"
    ]

    for field in optional_fields:
        value = internship.get(field)

        if value is not None and not isinstance(value, str):
            errors.append(f"Invalid information in field: {field}")

    evidence = internship.get("evidence", {})

    if evidence is not None and not isinstance(evidence, dict):
        errors.append("Evidence must be a dictionary.")

    return (False, errors) if errors else (True, [])


def prepare_internship_record(internship):
    """Prepare a consistent record while preserving source evidence."""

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
        "location": internship.get("location") or NOT_STATED,
        "stipend": internship.get("stipend") or NOT_STATED,
        "duration": internship.get("duration") or NOT_STATED,
        "eligibility": internship.get("eligibility") or NOT_STATED,
        "fee_status": internship.get("fee_status") or NOT_STATED,
        "deadline": internship.get("deadline") or NOT_STATED,
        "source_url": internship["source_url"].strip(),
        "verification_status": internship.get(
            "verification_status"
        ) or "Needs review",
        "evidence": internship.get("evidence") or {}
    }

    return {
        "valid": True,
        "errors": [],
        "record": record
    }
