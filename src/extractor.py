
import json
import re

from bs4 import BeautifulSoup


def clean_text(value):
    """Convert webpage content into clean readable text."""

    if value is None:
        return ""

    if isinstance(value, (dict, list)):
        return ""

    text = BeautifulSoup(str(value), "html.parser").get_text(
        " ",
        strip=True
    )

    return re.sub(r"\s+", " ", text).strip()


def get_salary(job):
    """Extract salary information when available."""

    salary = job.get("baseSalary")

    if not salary:
        return "Not specified"

    if isinstance(salary, (int, float, str)):
        return clean_text(salary)

    if not isinstance(salary, dict):
        return "Not specified"

    currency = salary.get("currency", "")
    value = salary.get("value", "")

    if isinstance(value, dict):

        minimum = value.get("minValue")
        maximum = value.get("maxValue")
        amount = value.get("value")

        unit = value.get("unitText", "")

        if minimum is not None and maximum is not None:
            amount = f"{minimum} - {maximum}"

        elif amount is not None:
            amount = str(amount)

        else:
            amount = ""

        if amount:
            return clean_text(
                f"{currency} {amount} {unit}"
            )

    elif value:
        return clean_text(
            f"{currency} {value}"
        )

    return "Not specified"


def get_location(job):
    """Extract internship location."""

    if job.get("jobLocationType") == "TELECOMMUTE":
        return "Remote"

    locations = job.get("jobLocation", [])

    if isinstance(locations, dict):
        locations = [locations]

    if not isinstance(locations, list):
        return "Not specified"

    found_locations = []

    for location in locations:

        if not isinstance(location, dict):
            continue

        address = location.get("address", {})

        if isinstance(address, str):
            found_locations.append(clean_text(address))
            continue

        if not isinstance(address, dict):
            continue

        parts = [
            address.get("addressLocality"),
            address.get("addressRegion"),
            address.get("addressCountry")
        ]

        location_text = ", ".join(
            clean_text(part)
            for part in parts
            if part
        )

        if location_text:
            found_locations.append(location_text)

    if found_locations:
        return "; ".join(dict.fromkeys(found_locations))

    return "Not specified"


def get_company(job):
    """Extract company name."""

    organization = job.get("hiringOrganization", {})

    if isinstance(organization, dict):
        return clean_text(organization.get("name"))

    if isinstance(organization, str):
        return clean_text(organization)

    return ""


def find_job_postings(data):
    """Find JobPosting objects inside JSON-LD data."""

    found = []

    if isinstance(data, list):

        for item in data:
            found.extend(find_job_postings(item))

    elif isinstance(data, dict):

        job_type = data.get("@type", [])

        if isinstance(job_type, str):
            job_type = [job_type]

        if "JobPosting" in job_type:
            found.append(data)

        if "@graph" in data:
            found.extend(
                find_job_postings(data["@graph"])
            )

    return found


def extract_internships(html, source_url):
    """
    Extract internship/job information from JSON-LD JobPosting data.

    Missing information is marked as Not specified.
    """

    soup = BeautifulSoup(html, "html.parser")

    extracted_records = []

    scripts = soup.find_all(
        "script",
        type="application/ld+json"
    )

    for script in scripts:

        script_content = script.string or script.get_text()

        if not script_content.strip():
            continue

        try:
            data = json.loads(script_content)

        except (json.JSONDecodeError, TypeError):
            continue

        job_postings = find_job_postings(data)

        for job in job_postings:

            title = clean_text(job.get("title"))
            company = get_company(job)

            if not title or not company:
                continue

            description = clean_text(
                job.get("description")
            )

            qualifications = clean_text(
                job.get("qualifications")
            )

            eligibility = (
                qualifications
                if qualifications
                else "Not specified"
            )

            if eligibility == "Not specified" and description:
                eligibility = description[:500]

            record = {
                "title": title,
                "company": company,
                "location": get_location(job),
                "stipend": get_salary(job),
                "duration": "Not specified",
                "eligibility": eligibility,
                "fee_status": "fee unclear",
                "source_url": source_url,
                "verification_status": "Needs review"
            }

            extracted_records.append(record)

    return extracted_records
