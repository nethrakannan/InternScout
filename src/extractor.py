
import json
from bs4 import BeautifulSoup


def extract_internships(html, source_url):
    """
    Extract internship details from webpage JSON-LD data.

    Returns a list of structured internship records.
    """

    soup = BeautifulSoup(html, "html.parser")
    internships = []

    # Find structured data scripts on the webpage
    scripts = soup.find_all(
        "script",
        type="application/ld+json"
    )

    for script in scripts:
        try:
            data = json.loads(script.string or script.get_text())

        except (json.JSONDecodeError, TypeError):
            continue

        # A webpage may contain one job or several jobs
        if isinstance(data, list):
            items = data

        elif isinstance(data, dict) and "@graph" in data:
            items = data["@graph"]

        else:
            items = [data]

        for item in items:
            if not isinstance(item, dict):
                continue

            # Identify job posting information
            item_type = item.get("@type", [])

            if isinstance(item_type, str):
                item_type = [item_type]

            if "JobPosting" not in item_type:
                continue

            # Extract company name
            company_data = item.get("hiringOrganization", {})
            company = (
                company_data.get("name", "Not specified")
                if isinstance(company_data, dict)
                else "Not specified"
            )

            # Extract location
            location = "Not specified"
            job_location = item.get("jobLocation", {})

            if isinstance(job_location, dict):
                address = job_location.get("address", {})

                if isinstance(address, dict):
                    location = address.get(
                        "addressLocality",
                        "Not specified"
                    )

            # Identify remote work
            if item.get("jobLocationType") == "TELECOMMUTE":
                location = "Remote"

            # Extract stipend or salary information
            salary = item.get("baseSalary", {})
            stipend = "Not specified"

            if isinstance(salary, dict):
                salary_value = salary.get("value", {})

                if isinstance(salary_value, dict):
                    amount = salary_value.get("value")
                    currency = salary_value.get("currency", "")

                    if amount is not None:
                        stipend = f"{currency} {amount}".strip()

            # Create a structured internship record
            record = {
                "title": item.get("title", "Not specified"),
                "company": company,
                "location": location,
                "stipend": stipend,
                "duration": "Not specified",
                "eligibility": "Not specified",
                "fee_status": "fee unclear",
                "source_url": source_url,
                "verification_status": "Needs review"
            }

            internships.append(record)

    return internships
