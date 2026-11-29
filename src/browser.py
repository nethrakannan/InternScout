
from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeoutError

from .safety import is_safe_public_url, MAX_PAGES_PER_RUN
from .logger import log_page_visit, log_error


def fetch_webpage(url):
    """
    Open a public webpage and return its HTML content.
    """

    if not is_safe_public_url(url):
        log_error("Blocked an unsafe URL.")
        return None

    try:
        with sync_playwright() as playwright:

            browser = playwright.chromium.launch(headless=True)

            page = browser.new_page()

            page.set_default_timeout(15000)

            response = page.goto(
                url,
                wait_until="domcontentloaded",
                timeout=20000
            )

            if response is None:
                browser.close()
                return None

            if response.status >= 400:
                log_error(f"Website returned status {response.status}")
                browser.close()
                return None

            html = page.content()

            log_page_visit(url)

            browser.close()

            return html

    except PlaywrightTimeoutError:
        log_error("The webpage took too long to load.")
        return None

    except Exception as error:
        log_error(str(error))
        return None


def fetch_multiple_pages(urls):
    """
    Visit a limited number of public webpages.
    """

    results = []

    for url in urls[:MAX_PAGES_PER_RUN]:

        html = fetch_webpage(url)

        if html:
            results.append({
                "url": url,
                "html": html
            })

    return results
