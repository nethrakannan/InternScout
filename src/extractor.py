
import json
import re

from bs4 import BeautifulSoup


UNKNOWN_VALUES = {
    "",
    "unknown",
    "not specified",
    "n/a",
    "na",
    "none",
    "null"
}


def clean_text(value):
    """Convert HTML or other values into clean text."""

    if value is None or isinstance(value, (dict, list)):
        return ""

    text = BeautifulSoup(
        str(value),
        "html.parser"
    ).get_text(" ", strip=True)

    return re.sub(r"\s+", " ", text).strip()


def normalize_value(value, default="Not specified"):
    """Return a clean value or a default."""

    cleaned = clean_text(value)

    if cleaned.lower() in UNKNOWN_VALUES:
        return default

    return cleaned


def get_salary(job):
    """Extract salary information from JobPosting data."""

    salary = job.get("baseSalary")

    if not salary:
        return "Not specified"

    if isinstance(salary, (int, float, str)):
        return normalize_value(salary)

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
            return normalize_value(
                f"{currency} {amount} {unit}"
            )

    elif value:
        return normalize_value(
            f"{currency} {value}"
        )

    return "Not specified"


def get_location(job):
    """Extract job location from structured data."""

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
        return "; ".join(
            dict.fromkeys(found_locations)
        )

    return "Not specified"


def get_company(job):
    """Extract the hiring organization."""

    organization = job.get("hiringOrganization", {})

    if isinstance(organization, dict):
        return normalize_value(
            organization.get("name"),
            default=""
        )

    if isinstance(organization, str):
        return normalize_value(
            organization,
            default=""
        )

    return ""


def find_job_postings(data):
    """Find JobPosting objects inside nested JSON-LD."""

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

            if key not in ["@type"]:
                found.extend(
                    find_job_postings(value)
                )

    return found


def extract_fee_status(text):
    """Identify explicit application-fee information."""

    text = clean_text(text).lower()

    no_fee_phrases = [
        "no application fee",
        "no registration fee",
        "application is free",
        "registration is free",
        "no fee required",
        "there is no fee"
    ]

    if any(
        phrase in text
        for phrase in no_fee_phrases
    ):
        return "no fee mentioned"

    fee_patterns = [
        r"application fee",
        r"registration fee",
        r"processing fee",
        r"application charges"
    ]

    if any(
        re.search(pattern, text)
        for pattern in fee_patterns
    ):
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
        "title": normalize_value(title),
        "company": normalize_value(company),
        "location": normalize_value(location),
        "stipend": normalize_value(stipend),
        "duration": normalize_value(duration),
        "eligibility": normalize_value(eligibility),
        "fee_status": fee_status or "fee unclear",
        "source_url": source_url,
        "verification_status": "Needs review"
    }


def extract_jsonld_internships(soup, source_url):
    """Extract internship records from JSON-LD."""

    records = []

    scripts = soup.find_all(
        "script",
        type="application/ld+json"
    )

    for script in scripts:

        script_content = (
            script.string or script.get_text()
        )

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

            description = clean_text(
                job.get("description")
            )

            qualifications = clean_text(
                job.get("qualifications")
            )

            eligibility = qualifications or (
                description[:500]
                if description
                else "Not specified"
            )

            record = make_record(
                title=title,
                company=company,
                location=get_location(job),
                stipend=get_salary(job),
                duration="Not specified",
                eligibility=eligibility,
                fee_status=extract_fee_status(description),
                source_url=source_url
            )

            records.append(record)

    return records


def get_labeled_value(text, labels):
    """Find values following labels such as Company: ABC."""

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


def find_text_by_selectors(soup, selectors):
    """Find text using common webpage selectors."""

    for selector in selectors:

        element = soup.select_one(selector)

        if element:
            value = clean_text(
                element.get_text(" ", strip=True)
            )

            if value:
                return value

    return ""


def extract_visible_record(card, source_url):
    """Extract information from a visible internship card."""

    title_element = card.find(
        ["h1", "h2", "h3", "h4"]
    )

    if not title_element:
        return None

    title = clean_text(
        title_element.get_text(" ", strip=True)
    )

    if not title:
        return None

    if not re.search(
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

    if len(card_text) > 2500:
        return None

    company = get_labeled_value(
        card_text,
        ["company", "organization", "employer"]
    )

    if not company:
        company = find_text_by_selectors(
            card,
            [
                "[itemprop='hiringOrganization']",
                "[itemprop='name']",
                ".company-name",
                ".company_name",
                ".company"
            ]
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
        [
            "eligibility",
            "qualification",
            "requirements"
        ]
    )

    if not stipend:

        amount = re.search(
            r"(?:₹|INR\s*)\s?[\d,]+"
            r"(?:\s*[-–to]+\s*₹?\s?[\d,]+)?",
            card_text,
            flags=re.IGNORECASE
        )

        if amount:
            stipend = amount.group(0).strip()

        elif re.search(
            r"\bunpaid\b|\bno stipend\b",
            card_text,
            flags=re.IGNORECASE
        ):
            stipend = "Unpaid"

    if not duration:

        duration_match = re.search(
            r"\b\d+\s*(?:weeks?|months?|years?)\b",
            card_text,
            flags=re.IGNORECASE
        )

        if duration_match:
            duration = duration_match.group(0)

    if not location:

        if re.search(
            r"\b(remote|online|work from home)\b",
            card_text,
            flags=re.IGNORECASE
        ):
            location = "Remote / Online"

        elif re.search(
            r"\b(on.?site|office)\b",
            card_text,
            flags=re.IGNORECASE
        ):
            location = "Onsite"

        elif re.search(
            r"\bhybrid\b",
            card_text,
            flags=re.IGNORECASE
        ):
            location = "Hybrid"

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
    """Extract internship cards using visible webpage content."""

    records = []
    seen_titles = set()

    for heading in soup.find_all(
        ["h1", "h2", "h3", "h4"]
    ):

        candidate = None

        for parent in heading.parents:

            if parent.name in ["body", "html"]:
                break

            text = parent.get_text(
                " ",
                strip=True
            )

            if (
                50 <= len(text) <= 2500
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

        key = (
            record["title"].lower(),
            record["company"].lower()
        )

        if key not in seen_titles:
            seen_titles.add(key)
            records.append(record)

    return records


def extract_detail_page(soup, source_url):
    """Extract a possible internship from an individual detail page."""

    heading = soup.find("h1")

    if not heading:
        return []

    title = clean_text(
        heading.get_text(" ", strip=True)
    )

    if not re.search(
        r"\b(intern|internship|trainee)\b",
        title,
        flags=re.IGNORECASE
    ):
        return []

    page_text = soup.get_text(" | ", strip=True)

    company = find_text_by_selectors(
        soup,
        [
            "[itemprop='hiringOrganization']",
            ".company-name",
            ".company_name",
            ".company"
        ]
    )

    if not company:
        company = get_labeled_value(
            page_text,
            ["company", "organization", "employer"]
        )

    location = get_labeled_value(
        page_text,
        ["location", "work location", "work mode"]
    )

    stipend = get_labeled_value(
        page_text,
        ["stipend", "salary", "pay"]
    )

    duration = get_labeled_value(
        page_text,
        ["duration", "period"]
    )

    eligibility = get_labeled_value(
        page_text,
        ["eligibility", "qualification", "requirements"]
    )

    if not location and re.search(
        r"\b(remote|online|work from home)\b",
        page_text,
        flags=re.IGNORECASE
    ):
        location = "Remote / Online"

    if not stipend:

        amount = re.search(
            r"(?:₹|INR\s*)\s?[\d,]+"
            r"(?:\s*[-–to]+\s*₹?\s?[\d,]+)?",
            page_text,
            flags=re.IGNORECASE
        )

        if amount:
            stipend = amount.group(0).strip()

    if not duration:

        duration_match = re.search(
            r"\b\d+\s*(?:weeks?|months?|years?)\b",
            page_text,
            flags=re.IGNORECASE
        )

        if duration_match:
            duration = duration_match.group(0)

    if not eligibility:

        description = soup.find(
            ["main", "article"]
        )

        if description:
            eligibility = clean_text(
                description.get_text(" ", strip=True)
            )[:500]

    return [
        make_record(
            title=title,
            company=company,
            location=location,
            stipend=stipend,
            duration=duration,
            eligibility=eligibility,
            fee_status=extract_fee_status(page_text),
            source_url=source_url
        )
    ]


def extract_internships(html, source_url):
    """Main extraction function."""

    if not isinstance(html, str) or not html.strip():
        return []

    soup = BeautifulSoup(
        html,
        "html.parser"
    )

    # First preference: structured JobPosting data.
    structured_records = extract_jsonld_internships(
        soup,
        source_url
    )

    if structured_records:
        return structured_records

    # Second preference: individual internship detail page.
    detail_records = extract_detail_page(
        soup,
        source_url
    )

    if detail_records:
        return detail_records

    # Third preference: visible internship cards.
    return extract_visible_internships(
        soup,
        source_url
    )
