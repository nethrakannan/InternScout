
from src.extractor import extract_internships


def test_extract_valid_job_posting():
    html = """
    <html>
        <head>
            <script type="application/ld+json">
            {
                "@context": "https://schema.org",
                "@type": "JobPosting",
                "title": "Python Intern",
                "hiringOrganization": {
                    "name": "Example Company"
                },
                "jobLocationType": "TELECOMMUTE"
            }
            </script>
        </head>
        <body>
            <h1>Python Intern</h1>
        </body>
    </html>
    """

    results = extract_internships(
        html,
        "https://example.com/internship"
    )

    assert len(results) == 1
    assert results[0]["title"] == "Python Intern"
    assert results[0]["company"] == "Example Company"
    assert results[0]["location"] == "Remote"


def test_extract_empty_page():
    html = "<html><body>No internships found</body></html>"

    results = extract_internships(
        html,
        "https://example.com"
    )

    assert results == []


def test_ignore_invalid_json():
    html = """
    <html>
        <body>
            <h1>Python Intern</h1>
            <script type="application/ld+json">
            This is not valid JSON
            </script>
        </body>
    </html>
    """

    results = extract_internships(
        html,
        "https://example.com/internship"
    )

    assert results == []


def test_ignore_internship_directory_page():
    html = """
    <html>
        <body>
            <h1>Internships</h1>
            <script type="application/ld+json">
            {
                "@context": "https://schema.org",
                "@type": "JobPosting",
                "title": "Python Intern",
                "hiringOrganization": {
                    "name": "Example Company"
                }
            }
            </script>
        </body>
    </html>
    """

    results = extract_internships(
        html,
        "https://example.com/internships"
    )

    assert results == []
