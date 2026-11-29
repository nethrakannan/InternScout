
import json
from datetime import datetime, timezone
from pathlib import Path


# Find the main InternScout project folder
PROJECT_ROOT = Path(__file__).resolve().parent.parent

# Create the location where activity logs will be stored
LOG_FOLDER = PROJECT_ROOT / "traces"

# Log file
LOG_FILE = LOG_FOLDER / "run_logs.jsonl"


def log_event(action, status, details=""):
    """
    Record an agent activity with its time, action and status.
    """

    LOG_FOLDER.mkdir(parents=True, exist_ok=True)

    event = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "action": str(action)[:100],
        "status": str(status)[:50],
        "details": str(details)[:500]
    }

    with LOG_FILE.open("a", encoding="utf-8") as file:
        file.write(json.dumps(event) + "\n")


def log_run_started():
    """Record when an agent run starts."""
    log_event("agent_run", "started", "InternScout started browsing.")


def log_run_completed():
    """Record when an agent run finishes."""
    log_event("agent_run", "completed", "InternScout finished browsing.")


def log_error(error_message):
    """Record an error that occurred during browsing."""
    log_event("agent_error", "failed", error_message)


def log_page_visit(url):
    """Record a webpage visit."""
    log_event("page_visit", "visited", url)
