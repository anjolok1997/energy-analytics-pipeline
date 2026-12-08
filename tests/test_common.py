"""Unit tests for the shared download/load helpers. No network: HTTP is faked."""
from __future__ import annotations

import json

import pandas as pd
import pytest
from sqlalchemy import create_engine, text

import common


class FakeResponse:
    def __init__(self, status_code=200, body=b"", headers=None):
        self.status_code = status_code
        self._body = body
        self.headers = headers or {}

    def iter_content(self, size):
        yield self._body

    def raise_for_status(self):
        if self.status_code >= 400:
            raise RuntimeError(f"HTTP {self.status_code}")


class FakeSession:
    def __init__(self, responses):
        self.responses = list(responses)
        self.calls = []

    def get(self, url, headers=None, timeout=None, stream=False):
        self.calls.append({"url": url, "headers": dict(headers or {})})
        return self.responses.pop(0)


URL = "https://example.org/data.csv"


def test_fetch_downloads_and_writes_manifest(tmp_path):
    session = FakeSession([FakeResponse(200, b"a,b\n1,2\n", {"ETag": '"v1"', "Last-Modified": "Wed"})])
    landed = common.fetch("demo", URL, "data.csv", raw_dir=tmp_path, session=session)

    assert (tmp_path / "demo" / "data.csv").read_bytes() == b"a,b\n1,2\n"
    assert landed.etag == '"v1"' and not landed.from_cache
    assert landed.sha256 == common.sha256_of(tmp_path / "demo" / "data.csv")
    manifest = json.loads((tmp_path / "demo" / "manifest.json").read_text())
    assert manifest["sha256"] == landed.sha256
    assert "If-None-Match" not in session.calls[0]["headers"]


def test_fetch_sends_etag_and_reuses_file_on_304(tmp_path):
    first = FakeSession([FakeResponse(200, b"x\n1\n", {"ETag": '"v1"'})])
    original = common.fetch("demo", URL, "data.csv", raw_dir=tmp_path, session=first)

    second = FakeSession([FakeResponse(304)])
    again = common.fetch("demo", URL, "data.csv", raw_dir=tmp_path, session=second)

    assert second.calls[0]["headers"]["If-None-Match"] == '"v1"'
    assert again.from_cache and again.sha256 == original.sha256
    assert (tmp_path / "demo" / "data.csv").read_bytes() == b"x\n1\n"


def test_fetch_failure_keeps_previous_file(tmp_path):
    ok = FakeSession([FakeResponse(200, b"good\n", {"ETag": '"v1"'})])
    common.fetch("demo", URL, "data.csv", raw_dir=tmp_path, session=ok)

    broken = FakeSession([FakeResponse(503)])
    with pytest.raises(RuntimeError):
        common.fetch("demo", URL, "data.csv", raw_dir=tmp_path, session=broken)
    assert (tmp_path / "demo" / "data.csv").read_bytes() == b"good\n"


def test_fetch_failure_uses_last_good_copy_when_stale_allowed(tmp_path):
    ok = FakeSession([FakeResponse(200, b"good\n", {"ETag": '"v1"'})])
    first = common.fetch("demo", URL, "data.csv", raw_dir=tmp_path, session=ok)

    broken = FakeSession([FakeResponse(503)])
    landed = common.fetch("demo", URL, "data.csv", raw_dir=tmp_path, session=broken, allow_stale=True)

    assert landed.stale and landed.from_cache and "503" in landed.stale_reason
    assert landed.sha256 == first.sha256 and landed.fetched_at == first.fetched_at
    manifest = json.loads((tmp_path / "demo" / "manifest.json").read_text())
    assert manifest["stale"] is False  # the manifest still describes the last good download


def test_fetch_failure_without_a_last_good_copy_still_fails(tmp_path):
    broken = FakeSession([FakeResponse(503)])
    with pytest.raises(RuntimeError):
        common.fetch("demo", URL, "data.csv", raw_dir=tmp_path, session=broken, allow_stale=True)


def test_record_freshness_keeps_one_row_per_source(tmp_path):
    engine = create_engine(f"duckdb:///{tmp_path / 'w.duckdb'}")
    landed = common.LandedFile("demo", URL, "p", "sha", None, None, "2026-12-01T00:00:00+00:00", True,
                               stale=True, stale_reason="ConnectionError: down")
    common.record_freshness(engine, landed)
    common.record_freshness(engine, landed)
    with engine.connect() as conn:
        rows = conn.execute(text("select source, stale, data_fetched_at from ops_source_freshness")).fetchall()
    assert rows == [("demo", True, "2026-12-01T00:00:00+00:00")]


def test_fetch_local_file(tmp_path):
    src = tmp_path / "sample.csv"
    src.write_text("a\n1\n")
    landed = common.fetch("demo", str(src), "data.csv", raw_dir=tmp_path / "raw")
    assert landed.url.startswith("file://")
    assert (tmp_path / "raw" / "demo" / "data.csv").read_text() == "a\n1\n"


def test_fetch_missing_local_file(tmp_path):
    with pytest.raises(FileNotFoundError):
        common.fetch("demo", str(tmp_path / "nope.csv"), "data.csv", raw_dir=tmp_path)


def test_session_retries_rate_limits_and_server_errors():
    retry = common.make_session().get_adapter("https://x").max_retries
    assert retry.total == 4
    assert {429, 500, 502, 503, 504} <= set(retry.status_forcelist)


def test_require_columns_reports_missing_names():
    with pytest.raises(common.SchemaDriftError, match="b, c"):
        common.require_columns(["a"], ["a", "b", "c"], "demo")


def test_load_table_replaces_and_adds_metadata(tmp_path):
    engine = create_engine(f"duckdb:///{tmp_path / 'w.duckdb'}")
    landed = common.LandedFile("demo", URL, "p", "abc123", None, None, "now", False)
    common.load_table(pd.DataFrame({"x": [1, 2, 3]}), "raw_demo", engine, landed)
    n = common.load_table(pd.DataFrame({"x": [9]}), "raw_demo", engine, landed)

    assert n == 1  # replaced, not appended
    with engine.connect() as conn:
        row = conn.execute(text("select x, _source_sha256, _source_url from raw_demo")).one()
    assert tuple(row) == (9, "abc123", URL)



def _landed(sha):
    return common.LandedFile("demo", URL, "p", sha, None, None, "now", False)


def test_promote_candidate_records_pass(tmp_path):
    engine = create_engine(f"duckdb:///{tmp_path / 'w.duckdb'}")
    assert common.last_passed_sha256(engine, "demo") is None
    common.load_table(pd.DataFrame({"x": [1, 2]}), "raw_demo__candidate", engine, _landed("good1"))
    assert common.promote_candidate(engine, "raw_demo", "demo") == "good1"
    assert common.last_passed_sha256(engine, "demo") == "good1"

    # a later candidate replaces the promoted rows (same shape: DELETE + INSERT)
    common.load_table(pd.DataFrame({"x": [7, 8, 9]}), "raw_demo__candidate", engine, _landed("good2"))
    common.promote_candidate(engine, "raw_demo", "demo")
    with engine.connect() as conn:
        assert conn.execute(text("select count(*) from raw_demo")).scalar() == 3
    assert common.last_passed_sha256(engine, "demo") == "good2"


def test_loading_a_candidate_never_touches_the_promoted_table(tmp_path):
    engine = create_engine(f"duckdb:///{tmp_path / 'w.duckdb'}")
    common.load_table(pd.DataFrame({"x": [1]}), "raw_demo__candidate", engine, _landed("good"))
    common.promote_candidate(engine, "raw_demo", "demo")
    common.load_table(pd.DataFrame({"x": [140]}), "raw_demo__candidate", engine, _landed("bad"))
    with engine.connect() as conn:
        assert conn.execute(text("select x from raw_demo")).scalar() == 1
    assert common.last_passed_sha256(engine, "demo") == "good"


def test_load_table_keeps_dependent_views(tmp_path):
    # Postgres refuses to DROP a table a view depends on; reloading must keep it.
    engine = create_engine(f"duckdb:///{tmp_path / 'w.duckdb'}")
    common.load_table(pd.DataFrame({"x": [1, 2]}), "raw_demo", engine, _landed("a"))
    with engine.begin() as conn:
        conn.exec_driver_sql("CREATE VIEW v_demo AS SELECT * FROM raw_demo")
    common.load_table(pd.DataFrame({"x": [5]}), "raw_demo", engine, _landed("b"))
    with engine.connect() as conn:
        assert conn.execute(text("select x, _source_sha256 from v_demo")).one() == (5, "b")
