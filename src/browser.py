
from urllib.parse import (
    quote_plus,
    urlsplit,
    parse_qs,
    unquote
)

from playwright.sync_api import (
    sync_playwright,
    TimeoutError as PlaywrightTimeoutError
)

from .safety import is_safe_public_url, MAX_PAGES_PER_RUN
from .logger import log_page_visit, log_error


SEARCH_ENGINES = [
    {
        "name": "Bing",
        "url": "https://www.bing.com/search?q=",
        "selector": "li.b_algo h2 a"
    },
    {
        "name": "DuckDuckGo",
        "url": "https://html.duckduckgo.com/html/?q=",
        "selector": "a.result__a"
    }
]


def clean_result_url(link):
    """Remove search-engine redirects and reject unsafe links."""

    if not link:
        return None

    try:
        parsed = urlsplit(link)

        hostname = (parsed.hostname or "").lower()

        # Decode DuckDuckGo redirect URLs.
        if hostname.endswith("duckduckgo.com"):
            redirected = parse_qs(
                parsed.query
            ).get("uddg", [])

            if redirected:
                link = unquote(redirected[0])

        parsed = urlsplit(link)
        hostname = (parsed.hostname or "").lower()

        # Ignore search engine links.
        blocked_domains = [
            "bing.com",
            "duckduckgo.com",
            "google.com"
        ]

        if any(
            hostname == domain or hostname.endswith("." + domain)
            for domain in blocked_domains
        ):
            return None

        if not is_safe_public_url(link):
            return None

        return link

    except (ValueError, AttributeError):
        return None


def search_with_engine(playwright, engine, search_query, max_results):
    """Try one public search engine."""

    search_url = engine["url"] + quote_plus(search_query)

    browser = playwright.chromium.launch(headless=True)

    try:
        page = browser.new_page()
        page.set_default_timeout(15000)

        response = page.goto(
            search_url,
            wait_until="domcontentloaded",
            timeout=20000
        )

        if response is None:
            log_error(
                f"{engine['name']} returned no response."
            )
            return []

        if response.status >= 400:
            log_error(
                f"{engine['name']} returned HTTP "
                f"{response.status}."
            )
            return []

        page.wait_for_timeout(1500)

        links = page.locator(
            engine["selector"]
        ).evaluate_all(
            "(elements) => elements.map(element => element.href)"
        )

        discovered_urls = []

        for link in links:

            clean_url = clean_result_url(link)

            if not clean_url:
                continue

            if clean_url not in discovered_urls:
                discovered_urls.append(clean_url)

            if len(discovered_urls) >= max_results:
                break

        log_error(
            f"{engine['name']} search returned "
            f"{len(discovered_urls)} usable links."
        )

        return discovered_urls

    except PlaywrightTimeoutError:
        log_error(
            f"{engine['name']} search timed out."
        )
        return []

    except Exception as error:
        log_error(
            f"{engine['name']} search error: {error}"
        )
        return []

    finally:
        browser.close()


def search_public_webpages(preferences, max_results=10):
    """Search public webpages using the selected preferences."""

    domain = preferences.get("domain", "internship")
    skills = preferences.get("skills", "")
    duration = preferences.get("duration", "Any duration")
    work_mode = preferences.get("work_mode", "Any mode")
    stipend = preferences.get("stipend", "Any stipend")

    search_query = (
        f"{domain} internship {skills} "
        f"{duration} {work_mode} {stipend} "
        "internship vacancy"
    )

    discovered_urls = []

    try:
        with sync_playwright() as playwright:

            for engine in SEARCH_ENGINES:

                log_error(
                    f"Trying {engine['name']} search."
                )

                discovered_urls = search_with_engine(
                    playwright,
                    engine,
                    search_query,
                    max_results
                )

                if discovered_urls:
                    break

    except Exception as error:
        log_error(
            f"Browser search initialization failed: {error}"
        )

    return discovered_urls[:max_results]


def fetch_webpage(url):
    """Open one public webpage and retrieve its HTML."""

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
                    log_error(
                        "Webpage returned no response."
                    )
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

                html = page.content()

                log_page_visit(page.url)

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
    """Fetch a limited number of public webpages."""

    results = []

    for url in urls[:MAX_PAGES_PER_RUN]:

        html = fetch_webpage(url)

        if html:
            results.append({
                "url": url,
                "html": html
            })

    return results
