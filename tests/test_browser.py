
from unittest.mock import patch

from src.browser import fetch_webpage, fetch_multiple_pages
from src.safety import MAX_PAGES_PER_RUN


def test_block_unsafe_url():
    with patch("src.browser.is_safe_public_url", return_value=False):
        result = fetch_webpage("http://localhost")

    assert result is None


def test_fetch_multiple_pages_respects_limit():
    urls = [
        f"https://example.com/internship/job-{i}"
        for i in range(MAX_PAGES_PER_RUN + 5)
    ]

    with patch(
        "src.browser.fetch_webpage",
        return_value="<html><body><h1>Python Intern</h1></body></html>"
    ) as mock_fetch, patch(
        "src.browser.is_individual_listing_url",
        return_value=True
    ):
        results = fetch_multiple_pages(urls)

    assert mock_fetch.call_count == MAX_PAGES_PER_RUN
    assert len(results) == MAX_PAGES_PER_RUN


def test_fetch_multiple_pages_handles_failed_page():
    urls = ["https://example.com"]

    with patch(
        "src.browser.fetch_webpage",
        return_value=None
    ):
        results = fetch_multiple_pages(urls)

    assert results == []
