
from urllib.parse import quote_plus, urlsplit, parse_qs, unquote
from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeoutError

from .safety import is_safe_public_url, MAX_PAGES_PER_RUN
from .logger import log_page_visit, log_error


SEARCH_URL = "https://html.duckduckgo.com/html/"


def search_public_webpages(preferences, max_results=10):
    """
    Search public web results using the user's internship preferences.
    Returns discovered webpage URLs for further research.
    """

    domain = preferences.get("domain", "internship")
    skills = preferences.get("skills", "")
    duration = preferences.get("duration", "Any duration")
    work_mode = preferences.get("work_mode", "Any mode")
    stipend = preferences.get("stipend", "Any stipend")
    certificate = preferences.get("certificate", "Any")

    search_query = (
        f"{domain} internship {skills} "
        f"{duration} {work_mode} {stipend} {certificate} "
        "internship vacancy"
    )

    search_url = SEARCH_URL + "?q=" + quote_plus(search_query)

    discovered_urls = []

    try:
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(headless=True)

            try:
                page = browser.new_page()
                page.set_default_timeout(15000)

                response = page.goto(
                    search_url,
                    wait_until="domcontentloaded",
                    timeout=20000
                )

                if response is None or response.status >= 400:
                    log_error("Search engine did not return usable results.")
                    return []

                page.wait_for_timeout(2000)

                result_links = page.locator(
                    "a.result__a"
                ).evaluate_all(
                    "(elements) => elements.map(element => element.href)"
                )

                for link in result_links:

                    if not link:
                        continue

                    parsed_link = urlsplit(link)

                    # Decode DuckDuckGo redirect links.
                    if "duckduckgo.com" in parsed_link.hostname:
                        redirected = parse_qs(
                            parsed_link.query
                        ).get("uddg", [])

                        if redirected:
                            link = unquote(redirected[0])

                    if not is_safe_public_url(link):
                        continue

                    hostname = urlsplit(link).hostname or ""

                    if (
                        hostname.endswith("duckduckgo.com")
                        or hostname.endswith("google.com")
                    ):
                        continue

                    if link not in discovered_urls:
                        discovered_urls.append(link)

                    if len(discovered_urls) >= max_results:
                        break

            finally:
                browser.close()

    except PlaywrightTimeoutError:
        log_error("Search engine took too long to respond.")

    except Exception as error:
        log_error(str(error))

    return discovered_urls[:max_results]


def fetch_webpage(url):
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
                    timeout=20000
                )

                if response is None:
                    return None

                if response.status >= 400:
                    log_error(
                        f"Website returned status {response.status}"
                    )
                    return None

                html = page.content()

                log_page_visit(url)

                return html

            finally:
                browser.close()

    except PlaywrightTimeoutError:
        log_error("The webpage took too long to load.")
        return None

    except Exception as error:
        log_error(str(error))
        return None


def fetch_multiple_pages(urls):
    results = []

    for url in urls[:MAX_PAGES_PER_RUN]:
        html = fetch_webpage(url)

        if html:
            results.append({
                "url": url,
                "html": html
            })

    return results
