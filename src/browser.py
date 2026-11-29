
from urllib.parse import urljoin, urlsplit

from playwright.sync_api import (
    sync_playwright,
    TimeoutError as PlaywrightTimeoutError
)

from .safety import is_safe_public_url, MAX_PAGES_PER_RUN
from .logger import log_page_visit, log_error


PUBLIC_INTERNSHIP_SOURCES = {
    "AICTE National Internship Portal":
        "https://internship.aicte-india.org/internships",

    "Internshala":
        "https://internshala.com/internships/"
}


def get_selected_source_urls(preferences=None):
    """Return configured public internship sources."""
    return list(PUBLIC_INTERNSHIP_SOURCES.values())


def validate_user_urls(url_text):
    """Validate URLs pasted by the user."""
    if not isinstance(url_text, str):
        return []

    valid_urls = []
    seen = set()

    for line in url_text.splitlines():
        url = line.strip()

        if not url or not is_safe_public_url(url):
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
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(headless=True)

            try:
                page = browser.new_page()
                page.set_default_timeout(15000)

                response = page.goto(
                    url,
                    wait_until="domcontentloaded",
                    timeout=25000
                )

                if response is None or response.status >= 400:
                    log_error("Webpage returned no usable response.")
                    return None

                if not is_safe_public_url(page.url):
                    log_error("Blocked an unsafe redirected webpage.")
                    return None

                page_text = page.locator("body").inner_text().lower()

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
                    log_error("Login or verification page encountered.")
                    return None

                html = page.content()
                log_page_visit(page.url)

                return html

            finally:
                browser.close()

    except PlaywrightTimeoutError:
        log_error("The webpage took too long to load.")
        return None

    except Exception as error:
        log_error(f"Browser error: {error}")
        return None


def discover_internship_links(html, base_url, max_links=10):
    """Discover likely individual internship links."""

    from bs4 import BeautifulSoup

    soup = BeautifulSoup(html, "html.parser")

    discovered = []
    seen = set()

    for anchor in soup.find_all("a", href=True):
        href = anchor.get("href", "").strip()

        if not href or href.startswith(("javascript:", "mailto:", "#")):
            continue

        full_url = urljoin(base_url, href)

        if not is_safe_public_url(full_url):
            continue

        parsed = urlsplit(full_url)

        # Only follow links on the same website.
        if parsed.hostname != urlsplit(base_url).hostname:
            continue

        text = anchor.get_text(" ", strip=True).lower()
        path = parsed.path.lower()

        likely_internship = any(
            word in path or word in text
            for word in [
                "internship",
                "intern",
                "trainee"
            ]
        )

        if not likely_internship:
            continue

        if full_url not in seen:
            seen.add(full_url)
            discovered.append(full_url)

        if len(discovered) >= max_links:
            break

    return discovered


def fetch_multiple_pages(urls):
    """Fetch listing pages and discover individual internship pages."""

    results = []
    visited = set()

    if not isinstance(urls, (list, tuple)):
        return results

    for url in urls:
        if len(visited) >= MAX_PAGES_PER_RUN:
            break

        if url in visited:
            continue

        visited.add(url)

        html = fetch_webpage(url)

        if not html:
            continue

        results.append({
            "url": url,
            "html": html
        })

        remaining = MAX_PAGES_PER_RUN - len(visited)

        if remaining <= 0:
            break

        individual_links = discover_internship_links(
            html,
            url,
            max_links=remaining
        )

        for link in individual_links:
            if len(visited) >= MAX_PAGES_PER_RUN:
                break

            if link in visited:
                continue

            visited.add(link)

            detail_html = fetch_webpage(link)

            if detail_html:
                results.append({
                    "url": link,
                    "html": detail_html
                })

    return results


def search_public_webpages(preferences=None, max_results=10):
    """Return configured public internship sources."""

    urls = get_selected_source_urls(preferences)

    return urls[:min(max_results, MAX_PAGES_PER_RUN)]
