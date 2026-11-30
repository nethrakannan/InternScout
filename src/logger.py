
import json
from datetime import datetime, timezone
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
LOG_FOLDER = PROJECT_ROOT / "traces"
LOG_FILE = LOG_FOLDER / "run_logs.jsonl"


def log_event(action, status, details=""):
    """Save activity to a file and print it in Render logs."""

    event = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "action": str(action)[:100],
        "status": str(status)[:50],
        "details": str(details)[:500]
    }

    # Print to Render logs
    print("[InternScout]", json.dumps(event), flush=True)

    # Also save to the local log file
    try:
        LOG_FOLDER.mkdir(parents=True, exist_ok=True)

        with LOG_FILE.open("a", encoding="utf-8") as file:
            file.write(json.dumps(event) + "\n")

    except Exception as error:
        print("[InternScout] Log file error:", error, flush=True)


def log_run_started():
    log_event("agent_run", "started", "InternScout started browsing.")


def log_run_completed():
    log_event("agent_run", "completed", "InternScout finished browsing.")


def log_error(error_message):
    log_event("agent_error", "failed", error_message)


def log_page_visit(url):
    log_event("page_visit", "visited", url)
