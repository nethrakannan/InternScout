
# InternScout 🔎

### Autonomous Internship Research Browser Agent

InternScout is a browser automation project that helps students research beginner-friendly internship opportunities from publicly accessible webpages.

It collects internship information, validates records, removes duplicates, and displays the results through a simple Streamlit dashboard.

## Features

- Research public internship webpages.
- Extract internship details using structured webpage data.
- Collect company, title, stipend, duration, and location.
- Identify whether fee information is mentioned or unclear.
- Validate extracted records.
- Remove duplicate internship records.
- Save results as CSV.
- Maintain activity logs.
- Apply basic browsing safety restrictions.

## Technology Stack

- Python
- Playwright
- BeautifulSoup
- Streamlit
- Pytest

## Project Structure

```text
InternScout/
├── main.py
├── requirements.txt
├── .env.example
├── .gitignore
├── AGENT.md
├── SAFETY.md
├── .agentware.toml
├── src/
│   ├── __init__.py
│   ├── agent.py
│   ├── browser.py
│   ├── extractor.py
│   ├── validator.py
│   ├── safety.py
│   └── logger.py
├── dashboard/
│   └── app.py
├── data/
├── traces/
└── tests/
    ├── test_extractor.py
    ├── test_browser.py
    ├── test_errors.py
    └── test_injection.py
```

## Installation

Clone the repository:

```bash
git clone YOUR_GITHUB_REPOSITORY_URL
cd InternScout
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Install the Playwright browser:

```bash
playwright install chromium
```

## Run the Application

Run the terminal application:

```bash
python main.py
```

Run the Streamlit dashboard:

```bash
streamlit run dashboard/app.py
```

## Run Tests

```bash
pytest -q
```

## Safety

InternScout:

- Visits publicly accessible webpages only.
- Does not automatically submit applications.
- Does not send messages or make payments.
- Does not share personal information.
- Treats webpage content as untrusted data.
- Limits browsing to a maximum of 10 pages per run.

See [SAFETY.md](SAFETY.md) for additional information.

## Important Limitations

- Internship extraction currently relies on structured JSON-LD JobPosting data.
- Some websites may not provide extractable internship information.
- Internship details and fee information require human verification.
- Safety protections require further testing.

## Team

Built as part of Agentware Hackathon 2026.

## License

This project is licensed under the MIT License.
