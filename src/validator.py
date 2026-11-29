
from urllib.parse import urlsplit

from .safety import is_safe_public_url


REQUIRED_FIELDS = [
    "title",
    "company",
    "source_url"
]

ALLOWED_FEE_STATUSES = [
    "fee mentioned",
    "no fee mentioned",
    "fee unclear"
]


def validate_internship(internship):
    """Validate an internship record."""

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
        "unknown"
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

    fee_status = internship.get(
        "fee_status",
        "fee unclear"
    )

    if fee_status not in ALLOWED_FEE_STATUSES:
        errors.append("Invalid fee status.")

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

    if errors:
        return False, errors

    return True, []


def prepare_internship_record(internship):
    """Prepare a consistent internship record."""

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
        "location": internship.get("location") or "Not specified",
        "stipend": internship.get("stipend") or "Not specified",
        "duration": internship.get("duration") or "Not specified",
        "eligibility": internship.get("eligibility") or "Not specified",
        "fee_status": internship.get("fee_status") or "fee unclear",
        "source_url": internship["source_url"].strip(),
        "verification_status": internship.get(
            "verification_status"
        ) or "Needs review"
    }

    return {
        "valid": True,
        "errors": [],
        "record": record
    }
