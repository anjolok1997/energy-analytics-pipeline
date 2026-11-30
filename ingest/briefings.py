"""
Write a short natural-language narrative per country that reports its result on
the decarbonisation leaderboard (mart_decarbonization_leaderboard) alongside its
latest snapshot, and store it back in the warehouse (country_briefings) so the
dashboard can show a plain-English read next to the numbers.

    marts -> narrative -> country_briefings + briefings_output/sample_briefings.md

The leaderboard (a tested dbt model) does the analysis -- rank each country by how
much its renewables share grew since 2000. This step just phrases that result.

BRIEFING_BACKEND picks the generator. The default is a plain template (no model) --
the LLM backends are optional, opt in with BRIEFING_BACKEND:
    template  no model, formats the facts (default; what CI and the sample use)
    local     flan-t5 via transformers, runs offline on CPU
    hf        Hugging Face inference API (needs HF_TOKEN)
    claude    Anthropic API (needs ANTHROPIC_API_KEY)
"""
from __future__ import annotations

import datetime as dt
import os

import pandas as pd
from sqlalchemy import create_engine

TOP_N = int(os.environ.get("BRIEFING_TOP_N", "20"))
BACKEND = os.environ.get("BRIEFING_BACKEND", "template").lower()
OUTPUT_MD = "briefings_output/sample_briefings.md"


def get_engine():
    url = os.environ.get("WAREHOUSE_URL", "duckdb:///warehouse.duckdb")
    return create_engine(url)


def load_facts(engine):
    schema = "main" if engine.url.get_backend_name() == "duckdb" else "analytics"
    snapshot = pd.read_sql(
        f"""
        select iso_code, country, snapshot_year, electricity_demand_twh,
               renewables_share_pct, fossil_electricity_share_pct
        from {schema}.mart_latest_snapshot
        order by electricity_demand_twh desc
        limit {TOP_N}
        """,
        engine,
    )
    board = pd.read_sql(
        f"""
        select iso_code, rank_fastest, countries_ranked,
               renewables_share_2000, renewables_share_latest, renewables_change_pts
        from {schema}.mart_decarbonization_leaderboard
        """,
        engine,
    )
    return snapshot, board


def build_context(row: pd.Series, board: pd.DataFrame) -> dict:
    match = board[board["iso_code"] == row["iso_code"]]
    ctx = {
        "country": row["country"],
        "year": int(row["snapshot_year"]),
        "demand_twh": float(row["electricity_demand_twh"]),
        # fossil share of *electricity generation*, so it can sit next to TWh of
        # electricity; None when OWID has no electricity mix for that year
        "fossil_elec_pct": (None if pd.isna(row["fossil_electricity_share_pct"])
                            else float(row["fossil_electricity_share_pct"])),
        "renew_now": float(row["renewables_share_pct"]),
        "rank": None,
    }
    if not match.empty:
        b = match.iloc[0]
        ctx.update({
            "rank": int(b["rank_fastest"]),
            "countries": int(b["countries_ranked"]),
            "renew_2000": float(b["renewables_share_2000"]),
            "change_pts": float(b["renewables_change_pts"]),
        })
    return ctx


def make_prompt(ctx: dict) -> str:
    if ctx["rank"] is not None:
        facts = (
            f"It ranks {ctx['rank']} of {ctx['countries']} countries for growth in "
            f"renewables since 2000: renewables' share of total energy supply went from "
            f"{ctx['renew_2000']:.1f}% in 2000 to {ctx['renew_now']:.1f}% in {ctx['year']} "
            f"({ctx['change_pts']:+.1f} points). {_electricity_clause(ctx)}"
        )
    else:
        facts = (
            f"Renewables are {ctx['renew_now']:.1f}% of its total energy supply in "
            f"{ctx['year']}. {_electricity_clause(ctx)}"
        )
    return (
        f"Write a plain-English two-sentence read on how {ctx['country']} is doing in "
        f"the shift to renewable energy, for a general audience. Facts: {facts}"
    )


def summarise(ctx: dict) -> str:
    if BACKEND == "local":
        return _local(make_prompt(ctx))
    if BACKEND == "hf":
        return _hf(make_prompt(ctx))
    if BACKEND == "claude":
        return _claude(make_prompt(ctx))
    return _template(ctx)


_PIPE = None


def _local(prompt: str) -> str:
    # flan-t5-base runs on CPU. Swap LOCAL_MODEL for -small (lighter) or -large.
    # Weights download once and cache.
    global _PIPE
    if _PIPE is None:
        from transformers import pipeline
        _PIPE = pipeline("text2text-generation", model=os.environ.get("LOCAL_MODEL", "google/flan-t5-base"))
    return _PIPE(prompt, max_new_tokens=90, do_sample=False)[0]["generated_text"].strip()


def _hf(prompt: str) -> str:
    import requests
    model = os.environ.get("HF_MODEL", "google/flan-t5-base")
    r = requests.post(
        f"https://api-inference.huggingface.co/models/{model}",
        headers={"Authorization": f"Bearer {os.environ['HF_TOKEN']}"},
        json={"inputs": prompt, "parameters": {"max_new_tokens": 90}},
        timeout=60,
    )
    r.raise_for_status()
    return r.json()[0]["generated_text"].strip()


def _claude(prompt: str) -> str:
    import anthropic
    client = anthropic.Anthropic()
    msg = client.messages.create(
        model="claude-3-5-haiku-latest", max_tokens=140,
        messages=[{"role": "user", "content": prompt}],
    )
    return msg.content[0].text.strip()


def _electricity_clause(ctx: dict) -> str:
    # Electricity facts only: TWh of electricity with the fossil share *of electricity*.
    if ctx["fossil_elec_pct"] is None:
        return f"It used {ctx['demand_twh']:,.0f} TWh of electricity in {ctx['year']}."
    return (
        f"It used {ctx['demand_twh']:,.0f} TWh of electricity in {ctx['year']}, "
        f"{ctx['fossil_elec_pct']:.0f}% of it generated from fossil fuels."
    )


def _template(ctx: dict) -> str:
    # No model: phrase the leaderboard result straight from the numbers.
    # Deterministic, so it's what CI runs and what the committed sample uses.
    # "Renewables share" is of total energy supply (OWID's 2026 method); the
    # fossil figure is of electricity, and the two are never mixed in one clause.
    # No "rapid/slow shift" adjectives: their point thresholds were set for OWID's
    # old method and no longer mean the same thing.
    if ctx["rank"] is None:
        return (
            f"{ctx['country']}: renewables are {ctx['renew_now']:.0f}% of its total energy "
            f"supply in {ctx['year']}. {_electricity_clause(ctx)} "
            f"(No 2000 baseline, so it isn't ranked.)"
        )
    chg = ctx["change_pts"]
    top = ctx["rank"] <= ctx["countries"] * 0.25
    if top:
        standing = "near the top of"
    elif ctx["rank"] <= ctx["countries"] * 0.6:
        standing = "in the middle of"
    else:
        standing = "near the bottom of"
    change_str = "roughly flat" if abs(chg) < 0.5 else f"{chg:+.0f} points"
    return (
        f"{ctx['country']} ranks {ctx['rank']} of {ctx['countries']} for growth in renewables' "
        f"share of total energy supply since 2000, {standing} the pack. Renewables went from "
        f"{ctx['renew_2000']:.0f}% to {ctx['renew_now']:.0f}% of its total energy supply "
        f"({change_str}). {_electricity_clause(ctx)}"
    )


def main() -> int:
    engine = get_engine()
    snapshot, board = load_facts(engine)
    print(f"[brief] backend={BACKEND}  countries={len(snapshot)}")

    rows, md = [], [
        "# Decarbonisation narratives by country",
        f"_Backend: `{BACKEND}` · generated {dt.date.today()}_",
        "",
    ]
    for _, r in snapshot.iterrows():
        ctx = build_context(r, board)
        text = summarise(ctx)
        rows.append({
            "country": ctx["country"], "snapshot_year": ctx["year"],
            "briefing": text, "model_backend": BACKEND,
            "generated_at": dt.datetime.now(dt.UTC),
        })
        md += [f"### {ctx['country']}", text, ""]
        print(f"[brief]   {ctx['country']}")

    # drop-then-append: to_sql("replace") reflects the table, which fails on
    # DuckDB re-runs (Postgres-only catalog). See load_energy_data.load().
    with engine.begin() as conn:
        conn.exec_driver_sql('DROP TABLE IF EXISTS country_briefings')
        pd.DataFrame(rows).to_sql("country_briefings", conn, if_exists="append", index=False)
    print(f"[brief] wrote {len(rows)} rows to 'country_briefings'")

    os.makedirs("briefings_output", exist_ok=True)
    with open(OUTPUT_MD, "w") as f:
        f.write("\n".join(md))
    print(f"[brief] wrote {OUTPUT_MD}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
