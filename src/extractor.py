
import json
import re
from urllib.parse import urlparse, urljoin

from bs4 import BeautifulSoup


NOT_STATED = "Not stated on source"

UNKNOWN_VALUES = {
    "", "unknown", "not specified", "n/a",
    "na", "none", "null", "not available"
}


def clean_text(value):
    if value is None or isinstance(value, (dict, list)):
        return ""

    text = BeautifulSoup(
        str(value), "html.parser"
    ).get_text(" ", strip=True)

    return re.sub(r"\s+", " ", text).strip()


def normalize_value(value):
    cleaned = clean_text(value)

    if cleaned.lower() in UNKNOWN_VALUES:
        return NOT_STATED

    return cleaned


def is_individual_listing_url(source_url):
    """Reject obvious category and directory URLs."""

    try:
        path = urlparse(source_url).path.lower().strip("/")
    except Exception:
        return False

    if not path:
        return False

    last_part = path.split("/")[-1]

    generic_pages = {
        "internships", "jobs", "job", "careers",
        "career", "opportunities",
        "internship-opportunities",
        "latest-internships"
    }

    if last_part in generic_pages:
        return False

    category_patterns = [
        r"^internship-in-[a-z-]+$",
        r"^internships-in-[a-z-]+$",
        r"^jobs-in-[a-z-]+$",
        r"^internships-for-[a-z-]+$"
    ]

    if any(re.match(pattern, last_part) for pattern in category_patterns):
        return False

    return True


def make_evidence(value, source, excerpt=None):
    if value == NOT_STATED or not value:
        return {
            "source": "Not available",
            "excerpt": ""
        }

    return {
        "source": source,
        "excerpt": clean_text(excerpt or value)[:500]
    }


def make_record(
    title,
    company,
    location,
    stipend,
    duration,
    eligibility,
    fee_status,
    source_url,
    evidence,
    deadline=NOT_STATED
):
    values = {
        "title": normalize_value(title),
        "company": normalize_value(company),
        "location": normalize_value(location),
        "stipend": normalize_value(stipend),
        "duration": normalize_value(duration),
        "eligibility": normalize_value(eligibility),
        "deadline": normalize_value(deadline)
    }

    return {
        **values,
        "fee_status": normalize_value(fee_status),
        "source_url": source_url,
        "evidence": evidence,
        "verification_status": "Needs review"
    }


def find_job_postings(data):
    """Find JobPosting objects in nested JSON-LD."""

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


def get_company(job):
    organization = job.get("hiringOrganization", {})

    if isinstance(organization, dict):
        return normalize_value(organization.get("name"))

    if isinstance(organization, str):
        return normalize_value(organization)

    return NOT_STATED


def get_location(job):
    if str(job.get("jobLocationType", "")).upper() == "TELECOMMUTE":
        return "Remote"

    locations = job.get("jobLocation", [])

    if isinstance(locations, dict):
        locations = [locations]

    if not isinstance(locations, list):
        return NOT_STATED

    found = []

    for item in locations:
        if not isinstance(item, dict):
            continue

        address = item.get("address", {})

        if isinstance(address, str):
            if clean_text(address):
                found.append(clean_text(address))
            continue

        if not isinstance(address, dict):
            continue

        parts = [
            address.get("addressLocality"),
            address.get("addressRegion"),
            address.get("addressCountry")
        ]

        value = ", ".join(
            clean_text(part)
            for part in parts
            if clean_text(part)
        )

        if value:
            found.append(value)

    return "; ".join(dict.fromkeys(found)) if found else NOT_STATED


def get_salary(job):
    salary = job.get("baseSalary")

    if not salary:
        return NOT_STATED

    if isinstance(salary, (str, int, float)):
        return clean_text(salary)

    if not isinstance(salary, dict):
        return NOT_STATED

    currency = clean_text(salary.get("currency", ""))
    value = salary.get("value", "")

    if isinstance(value, dict):
        minimum = value.get("minValue")
        maximum = value.get("maxValue")
        amount = value.get("value")
        unit = clean_text(value.get("unitText", ""))

        if minimum is not None and maximum is not None:
            amount = f"{minimum} - {maximum}"

        if amount is not None:
            return clean_text(
                f"{currency} {amount} {unit}"
            )

    elif value:
        return clean_text(f"{currency} {value}")

    return NOT_STATED


def extract_fee_status(text):
    """Only report fee claims explicitly supported by the text."""

    text = clean_text(text).lower()

    free_phrases = [
        "no application fee",
        "no registration fee",
        "application is free",
        "registration is free",
        "no fee required",
        "there is no fee"
    ]

    if any(phrase in text for phrase in free_phrases):
        return "No application fee (explicitly stated)"

    fee_patterns = [
        r"application fee",
        r"registration fee",
        r"processing fee",
        r"application charges"
    ]

    if any(re.search(pattern, text) for pattern in fee_patterns):
        return "Fee mentioned - review required"

    return NOT_STATED


def extract_jsonld_internships(soup, source_url):
    records = []

    for script in soup.find_all(
        "script", type="application/ld+json"
    ):
        content = script.string or script.get_text()

        if not content.strip():
            continue

        try:
            data = json.loads(content)
        except (json.JSONDecodeError, TypeError):
            continue

        for job in find_job_postings(data):
            title = normalize_value(job.get("title"))

            if title == NOT_STATED:
                continue

            company = get_company(job)
            location = get_location(job)
            stipend = get_salary(job)

            qualifications = clean_text(
                job.get("qualifications")
            )
            education = clean_text(
                job.get("educationRequirements")
            )
            experience = clean_text(
                job.get("experienceRequirements")
            )

            eligibility_parts = [
                part for part in [
                    qualifications, education, experience
                ] if part
            ]

            eligibility = " | ".join(eligibility_parts)
            duration = NOT_STATED
            deadline = clean_text(job.get("validThrough"))
            description = clean_text(job.get("description"))
            fee_status = extract_fee_status(description)

            evidence = {
                "title": make_evidence(
                    title, "JSON-LD JobPosting", job.get("title")
                ),
                "company": make_evidence(
                    company, "JSON-LD JobPosting",
                    job.get("hiringOrganization")
                ),
                "location": make_evidence(
                    location, "JSON-LD JobPosting",
                    job.get("jobLocation")
                    or job.get("jobLocationType")
                ),
                "stipend": make_evidence(
                    stipend, "JSON-LD JobPosting",
                    job.get("baseSalary")
                ),
                "duration": make_evidence(
                    duration, "Not available"
                ),
                "eligibility": make_evidence(
                    eligibility, "JSON-LD JobPosting",
                    eligibility_parts
                ),
                "deadline": make_evidence(
                    deadline, "JSON-LD JobPosting",
                    job.get("validThrough")
                ),
                "fee_status": make_evidence(
                    fee_status, "Job description", description
                )
            }

            records.append(
                make_record(
                    title, company, location, stipend,
                    duration, eligibility, fee_status,
                    source_url, evidence, deadline
                )
            )

    return records


def get_labeled_value(text, labels):
    for label in labels:
        pattern = (
            rf"(?:^|\|\s*){re.escape(label)}\s*[:\-]\s*"
            rf"([^|]+)"
        )

        match = re.search(
            pattern, text, flags=re.IGNORECASE
        )

        if match:
            value = match.group(1).strip()

            if value:
                return value

    return ""


def find_text_by_selectors(soup, selectors):
    for selector in selectors:
        element = soup.select_one(selector)

        if element:
            value = clean_text(element.get_text(" ", strip=True))

            if value:
                return value

    return ""


def extract_internshala_cards(soup, source_url):
    """Extract multiple internship cards from an Internshala search page."""

    records = []
    seen = set()

    cards = soup.select(".individual_internship")

    for card in cards:
        title_element = card.select_one(".job-title-href")

        if not title_element:
            continue

        title = clean_text(title_element.get_text(" ", strip=True))

        relative_url = title_element.get("href", "").strip()

        if not title or not relative_url:
            continue

        detail_url = urljoin(source_url, relative_url)

        if urlparse(detail_url).scheme not in ("http", "https"):
            continue

        if detail_url in seen:
            continue

        seen.add(detail_url)

        company = find_text_by_selectors(
            card,
            [".company-name"]
        )

        location = find_text_by_selectors(
            card,
            [".locations"]
        )

        stipend = find_text_by_selectors(
            card,
            [".stipend"]
        )

        detail_row = card.select_one(".detail-row-1")

        duration = NOT_STATED

        if detail_row:
            duration_items = detail_row.select(".row-1-item")

            for item in duration_items:
                if item.select_one(".ic-16-calendar"):
                    duration = clean_text(
                        item.get_text(" ", strip=True)
                    )
                    break

        skills = [
            clean_text(item.get_text(" ", strip=True))
            for item in card.select(".job_skill")
        ]

        categories = [
            clean_text(item.get_text(" ", strip=True))
            for item in card.select(".category_name")
        ]

        eligibility_parts = list(dict.fromkeys(
            value for value in skills + categories if value
        ))

        eligibility = " | ".join(eligibility_parts)

        description = find_text_by_selectors(
            card,
            [".about_job .text"]
        )

        # The category page does not establish the application fee
        # for each individual internship.
        fee_status = NOT_STATED

        evidence = {
            "title": make_evidence(
                title, "Internshala internship card", title
            ),
            "company": make_evidence(
                company, "Internshala internship card", company
            ),
            "location": make_evidence(
                location, "Internshala internship card", location
            ),
            "stipend": make_evidence(
                stipend, "Internshala internship card", stipend
            ),
            "duration": make_evidence(
                duration, "Internshala internship card", duration
            ),
            "eligibility": make_evidence(
                eligibility, "Internshala skills and categories",
                eligibility
            ),
            "deadline": make_evidence(
                NOT_STATED, "Not available"
            ),
            "fee_status": make_evidence(
                fee_status, "Not available"
            ),
            "description": make_evidence(
                description, "Internshala internship card",
                description
            )
        }

        records.append(
            make_record(
                title=title,
                company=company,
                location=location,
                stipend=stipend,
                duration=duration,
                eligibility=eligibility,
                fee_status=fee_status,
                source_url=detail_url,
                evidence=evidence
            )
        )

    return records


def extract_detail_page(soup, source_url):
    """Extract from an individual internship detail page."""

    if not is_individual_listing_url(source_url):
        return []

    heading = soup.find("h1")

    if not heading:
        return []

    title = clean_text(heading.get_text(" ", strip=True))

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

    deadline = get_labeled_value(
        page_text,
        ["application deadline", "last date", "deadline"]
    )

    additional_details = [
        company, location, stipend,
        duration, eligibility, deadline
    ]

    if not any(
        value.strip()
        for value in additional_details
        if isinstance(value, str)
    ):
        return []

    fee_status = extract_fee_status(page_text)

    evidence = {
        "title": make_evidence(
            title, "Individual listing page heading", title
        ),
        "company": make_evidence(
            company, "Individual listing page", company
        ),
        "location": make_evidence(
            location, "Explicit field label on listing", location
        ),
        "stipend": make_evidence(
            stipend, "Explicit field label on listing", stipend
        ),
        "duration": make_evidence(
            duration, "Explicit field label on listing", duration
        ),
        "eligibility": make_evidence(
            eligibility, "Explicit field label on listing", eligibility
        ),
        "deadline": make_evidence(
            deadline, "Explicit field label on listing", deadline
        ),
        "fee_status": make_evidence(
            fee_status, "Individual listing page", page_text
        )
    }

    return [
        make_record(
            title, company, location, stipend,
            duration, eligibility, fee_status,
            source_url, evidence, deadline
        )
    ]


def extract_internships(html, source_url):
    """Main extraction function."""

    if not isinstance(html, str) or not html.strip():
        return []

    soup = BeautifulSoup(html, "html.parser")
    page_path = urlparse(source_url).path.rstrip("/").lower()
    if page_path == "/internships":
        return []
    # First: extract multiple cards from category/search pages.
    card_records = extract_internshala_cards(
        soup, source_url
    )

    if card_records:
        return card_records

    # Second: extract structured JobPosting data.
    jsonld_records = extract_jsonld_internships(
        soup, source_url
    )

    if jsonld_records:
        return jsonld_records

    # Third: extract an individual detail page.
    return extract_detail_page(soup, source_url)
