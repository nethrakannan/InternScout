
from urllib.parse import urlsplit

from playwright.sync_api import (
    sync_playwright,
    TimeoutError as PlaywrightTimeoutError
)

from .safety import is_safe_public_url, MAX_PAGES_PER_RUN
from .logger import log_page_visit, log_error


# Selected public internship listing sources

PUBLIC_INTERNSHIP_SOURCES = {
    "AICTE National Internship Portal":
        "https://internship.aicte-india.org/internships",

    "Internshala":
        "https://internshala.com/internships/"
}


def get_selected_source_urls(preferences=None):
    """Return the configured public internship sources."""
    return list(PUBLIC_INTERNSHIP_SOURCES.values())


def validate_user_urls(url_text):
    """Validate URLs pasted by the user."""
    if not isinstance(url_text, str):
        return []

    valid_urls = []
    seen = set()

    for line in url_text.splitlines():
        url = line.strip()

        if not url:
            continue

        if not is_safe_public_url(url):
            log_error("Rejected an invalid or unsafe URL.")
            continue

        parsed = urlsplit(url)

        if not parsed.hostname or "." not in parsed.hostname:
            log_error("Rejected a URL without a valid public domain.")
            continue

        if url not in seen:
            seen.add(url)
            valid_urls.append(url)

    return valid_urls


def fetch_webpage(url):
    """Open a public webpage and retrieve its HTML."""

    if not is_safe_public_url(url):
        log_error("Blocked an unsafe URL.")
        return None

    try:
        # Keep browser operations inside the Playwright context.
        with sync_playwright() as playwright:

            browser = playwright.chromium.launch(
                headless=True
            )

            try:
                page = browser.new_page()

                page.set_default_timeout(15000)

                response = page.goto(
                    url,
                    wait_until="domcontentloaded",
                    timeout=25000
                )

                if response is None:
                    log_error("Webpage returned no response.")
                    return None

                if response.status >= 400:
                    log_error(
                        f"Website returned HTTP {response.status}."
                    )
                    return None

                # Check the final URL after redirects.
                if not is_safe_public_url(page.url):
                    log_error(
                        "Blocked an unsafe redirected webpage."
                    )
                    return None

                page_text = page.locator("body").inner_text(
                    timeout=10000
                ).lower()

                blocked_phrases = [
                    "verify you are human",
                    "complete the captcha",
                    "sign in to continue",
                    "log in to continue"
                ]

                if any(
                    phrase in page_text
                    for phrase in blocked_phrases
                ):
                    log_error(
                        "Login or verification page encountered."
                    )
                    return None

                html = page.content()

                log_page_visit(page.url)

                return html

            finally:
                # Close the browser BEFORE Playwright stops.
                browser.close()

    except PlaywrightTimeoutError:
        log_error("The webpage took too long to load.")
        return None

    except Exception as error:
        log_error(f"Browser error: {error}")
        return None


def fetch_multiple_pages(urls):
    """Fetch a limited number of public webpages."""

    results = []

    if not isinstance(urls, (list, tuple)):
        return results

    for url in urls[:MAX_PAGES_PER_RUN]:

        html = fetch_webpage(url)

        if html:
            results.append({
                "url": url,
                "html": html
            })

    log_error(
        f"Browser fetched {len(results)} webpage(s)."
    )

    return results


def search_public_webpages(preferences=None, max_results=10):
    """
    Return selected public internship sources.
    This version does not depend on search engines.
    """

    urls = get_selected_source_urls(preferences)

    return urls[:max_results]
