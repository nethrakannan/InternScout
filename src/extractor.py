
import json
import re

from bs4 import BeautifulSoup


def clean_text(value):
    """Convert webpage content into clean readable text."""

    if value is None or isinstance(value, (dict, list)):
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
            return clean_text(f"{currency} {amount} {unit}")

    elif value:
        return clean_text(f"{currency} {value}")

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
    """Extract company name from structured data."""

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

        normalized_types = [
            str(item).split("/")[-1].split("#")[-1]
            for item in job_type
        ]

        if "JobPosting" in normalized_types:
            found.append(data)

        for key, value in data.items():
            if key != "@type":
                found.extend(find_job_postings(value))

    return found


def extract_fee_status(text):
    """Identify explicit fee information without assuming."""

    text = text.lower()

    no_fee_phrases = [
        "no application fee",
        "no registration fee",
        "application is free",
        "registration is free"
    ]

    if any(phrase in text for phrase in no_fee_phrases):
        return "no fee mentioned"

    fee_patterns = [
        r"application fee",
        r"registration fee",
        r"processing fee"
    ]

    if any(re.search(pattern, text) for pattern in fee_patterns):
        return "fee mentioned"

    return "fee unclear"


def make_record(
    title,
    company,
    location,
    stipend,
    duration,
    eligibility,
    fee_status,
    source_url
):
    """Create a consistent internship record."""

    return {
        "title": title or "Not specified",
        "company": company or "Not specified",
        "location": location or "Not specified",
        "stipend": stipend or "Not specified",
        "duration": duration or "Not specified",
        "eligibility": eligibility or "Not specified",
        "fee_status": fee_status or "fee unclear",
        "source_url": source_url,
        "verification_status": "Needs review"
    }


def extract_jsonld_internships(soup, source_url):
    """Extract internship records from structured JSON-LD data."""

    records = []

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

        for job in find_job_postings(data):
            title = clean_text(job.get("title"))
            company = get_company(job)

            if not title:
                continue

            description = clean_text(job.get("description"))
            qualifications = clean_text(
                job.get("qualifications")
            )

            eligibility = qualifications or (
                description[:500] if description
                else "Not specified"
            )

            record = make_record(
                title=title,
                company=company,
                location=get_location(job),
                stipend=get_salary(job),
                duration="Not specified",
                eligibility=eligibility,
                fee_status=extract_fee_status(
                    description
                ),
                source_url=source_url
            )

            records.append(record)

    return records


def get_labeled_value(text, labels):
    """Extract a value following an explicit field label."""

    for label in labels:
        pattern = (
            rf"(?:^|\|\s*){re.escape(label)}\s*[:\-]\s*"
            rf"([^|]+)"
        )

        match = re.search(
            pattern,
            text,
            flags=re.IGNORECASE
        )

        if match:
            return match.group(1).strip()

    return ""


def extract_visible_record(card, source_url):
    """Extract cautiously from an identifiable internship listing card."""

    title_element = card.find(
        ["h2", "h3", "h4"]
    )

    if not title_element:
        return None

    title = clean_text(title_element.get_text(" ", strip=True))

    if not title or not re.search(
        r"\b(intern|internship|trainee)\b",
        title,
        flags=re.IGNORECASE
    ):
        return None

    generic_titles = {
        "internships",
        "internship",
        "latest internships",
        "internship opportunities",
        "available internships"
    }

    if title.lower() in generic_titles:
        return None

    card_text = card.get_text(" | ", strip=True)

    if len(card_text) > 1800:
        return None

    company = get_labeled_value(
        card_text,
        ["company", "organization", "employer"]
    )

    location = get_labeled_value(
        card_text,
        ["location", "work location", "work mode"]
    )

    stipend = get_labeled_value(
        card_text,
        ["stipend", "salary", "pay"]
    )

    duration = get_labeled_value(
        card_text,
        ["duration", "period"]
    )

    eligibility = get_labeled_value(
        card_text,
        ["eligibility", "qualification", "requirements"]
    )

    if not stipend:
        if re.search(r"\bunpaid\b|\bno stipend\b", card_text, re.I):
            stipend = "Unpaid"
        else:
            amount = re.search(
                r"(?:₹|INR\s*)\s?[\d,]+"
                r"(?:\s*[-–to]+\s*₹?\s?[\d,]+)?",
                card_text,
                flags=re.IGNORECASE
            )

            if amount:
                stipend = amount.group(0).strip()

    if not duration:
        duration_match = re.search(
            r"\b\d+\s*(?:weeks?|months?|years?)\b",
            card_text,
            flags=re.IGNORECASE
        )

        if duration_match:
            duration = duration_match.group(0)

    if not location and re.search(
        r"\b(remote|online|work from home)\b",
        card_text,
        flags=re.IGNORECASE
    ):
        location = "Remote / Online"

    return make_record(
        title=title,
        company=company,
        location=location,
        stipend=stipend,
        duration=duration,
        eligibility=eligibility,
        fee_status=extract_fee_status(card_text),
        source_url=source_url
    )


def extract_visible_internships(soup, source_url):
    """Find internship cards with identifiable headings."""

    records = []
    seen_titles = set()

    for heading in soup.find_all(["h2", "h3", "h4"]):
        candidate = None

        # Start with the smallest surrounding container.
        for parent in heading.parents:
            if parent.name in ["body", "html"]:
                break

            text = parent.get_text(" ", strip=True)

            if (
                50 <= len(text) <= 1800
                and re.search(
                    r"\b(intern|internship|trainee)\b",
                    text,
                    flags=re.IGNORECASE
                )
            ):
                candidate = parent
                break

        if candidate is None:
            continue

        record = extract_visible_record(
            candidate,
            source_url
        )

        if not record:
            continue

        key = record["title"].lower()

        if key not in seen_titles:
            seen_titles.add(key)
            records.append(record)

    return records


def extract_internships(html, source_url):
    """
    Extract internship information from structured data first,
    then try identifiable visible listing cards.

    Unknown details are never guessed.
    """

    soup = BeautifulSoup(html, "html.parser")

    structured_records = extract_jsonld_internships(
        soup,
        source_url
    )

    if structured_records:
        return structured_records

    return extract_visible_internships(
        soup,
        source_url
    )
