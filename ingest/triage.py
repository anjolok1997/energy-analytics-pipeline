"""
Run triage: label each orchestrated step with a cause, using fixed rules (no AI),
so the label is the same every time and can be tested.

Causes, checked in this order:
  ok                    step succeeded
  skipped_unchanged     extract found the file that already passed; nothing to do
  source_changed_format upstream renamed or dropped columns (SchemaDriftError)
  source_unavailable    download failed after retries (timeouts, 429, 5xx, DNS)
  stale_data            dbt source freshness failed
  finding_broken        a claim guard failed: a published finding is no longer true
  data_quality          one or more dbt data tests failed
  our_setup             our own infrastructure: warehouse lock, connection, disk
  unknown               anything else: read the log
"""
from __future__ import annotations

import re

SEVERITY = {
    "ok": "info",
    "skipped_unchanged": "info",
    "source_changed_format": "blocking",
    "source_unavailable": "blocking",
    "stale_data": "blocking",
    "finding_broken": "blocking",
    "data_quality": "blocking",
    "our_setup": "blocking",
    "unknown": "blocking",
}

_SCHEMA_DRIFT = re.compile(r"SchemaDriftError")
_UNAVAILABLE = re.compile(
    r"ConnectionError|ConnectTimeout|ReadTimeout|Max retries exceeded|HTTPError|"
    r"Temporary failure in name resolution|Name or service not known|"
    r"\b(429|5\d\d) (Client|Server) Error"
)
_OUR_SETUP = re.compile(
    r"Could not set lock|Conflicting lock|database is locked|could not connect to server|"
    r"Connection refused|No space left on device|Permission denied"
)
_FAILED = {"fail", "error", "runtime error"}


def classify(step: str, exit_code: int, output: str, dbt_rows: list[dict]) -> tuple[str, str]:
    """Return (cause, severity) for one step."""
    if exit_code == 0:
        cause = "ok"
    elif exit_code == 99 and step == "extract_load":
        cause = "skipped_unchanged"
    elif _SCHEMA_DRIFT.search(output):
        cause = "source_changed_format"
    elif _UNAVAILABLE.search(output):
        cause = "source_unavailable"
    else:
        failed = [r for r in dbt_rows if str(r.get("status", "")).lower() in _FAILED]
        if any(r["resource_type"] == "source_freshness" for r in failed):
            cause = "stale_data"
        elif any(r["resource_type"] == "test" and "assert_finding_" in r["unique_id"] for r in failed):
            cause = "finding_broken"
        elif any(r["resource_type"] == "test" for r in failed):
            cause = "data_quality"
        elif _OUR_SETUP.search(output):
            cause = "our_setup"
        else:
            cause = "unknown"
    return cause, SEVERITY[cause]


def failed_checks(dbt_rows: list[dict]) -> list[str]:
    """Short names of the dbt tests / freshness checks that failed."""
    return [r["unique_id"].split(".")[-2] if r["resource_type"] == "test" else r["unique_id"]
            for r in dbt_rows if str(r.get("status", "")).lower() in _FAILED]
