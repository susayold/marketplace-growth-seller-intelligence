"""Reviewer-only audit of published MarketLens retention inputs. Reads CSVs; never writes."""
import argparse
import csv
from decimal import Decimal, InvalidOperation
from hashlib import sha256
import io
import json
from pathlib import Path
import re
from statistics import median


FILES = {
    "periods": "qa/period_completeness.csv",
    "cohorts": "tables/mart_seller_cohort.csv",
    "display": "tables/powerbi_retention_cohort.csv",
    "obs": "statistics/retention_observability.csv",
    "monthly": "tables/mart_marketplace_monthly.csv",
}
REQUIRED = {
    "periods": "month raw_orders active_days is_edge_month volume_flag coverage_flag is_executive_complete reason volume_threshold",
    "cohorts": "cohort_month age_month eligible_flag cohort_sellers retained_sellers retention_rate",
    "display": "Cohort R0 R1 R2 R3",
    "obs": "cohort_month cohort_sellers eligible_m1 eligible_m3 eligible_m6",
    "monthly": "purchase_month orders",
}
TOL = Decimal("0.000000000001")


def require(value, reason):
    if not value:
        raise ValueError(reason)


def month(raw):
    require(re.fullmatch(r"[0-9]{4}-(?:0[1-9]|1[0-2])", raw), f"Invalid month {raw!r}")
    return int(raw[:4]) * 12 + int(raw[5:]) - 1


def ym(index):
    year, offset = divmod(index, 12)
    return f"{year:04d}-{offset + 1:02d}"


def number(raw, context):
    try:
        n = Decimal(raw)
    except InvalidOperation:
        raise ValueError(f"{context}: expected a decimal")
    require(n.is_finite() and n >= 0, f"{context}: invalid numeric value")
    return n


def count(raw, context):
    n = number(raw, context)
    require(n == n.to_integral_value(), f"{context}: expected an integer")
    return int(n)


def flag(raw, context):
    require(raw in ("True", "False"), f"{context}: expected True or False")
    return raw == "True"


def read_inputs(reports_root):
    tables, checks = {}, {}
    for name, relative in FILES.items():
        raw = (reports_root / relative).read_bytes()
        checks[relative] = sha256(raw).hexdigest()
        reader = csv.DictReader(io.StringIO(raw.decode("utf-8-sig"), newline=""))
        headers = reader.fieldnames or []
        require(len(headers) == len(set(headers)) and set(REQUIRED[name].split()) <= set(headers),
                f"{relative}: missing or duplicate input fields")
        tables[name] = list(reader)
        require(tables[name] and all(None not in row and None not in row.values()
                                    for row in tables[name]),
                f"{relative}: empty or irregular CSV")
    return tables, checks


def unique(rows, key, kind):
    mapping = {}
    for row in rows:
        k = key(row)
        require(k not in mapping, f"{kind}: duplicate {k!r}")
        mapping[k] = row
    return mapping


def verify_calendar(rows):
    periods = unique(rows, lambda r: month(r["month"]), "period calendar")
    first, last = min(periods), max(periods)
    counts = {k: count(r["raw_orders"], f"{ym(k)} raw orders") for k, r in periods.items()}
    interior = [n for k, n in counts.items() if k not in (first, last)]
    expect_cutoff = Decimal(str(median(interior))) * Decimal(".05") if interior else Decimal(0)
    flags = {}
    for k, row in periods.items():
        p = ym(k)
        raw_days = row["active_days"].strip()
        days = count(raw_days, f"{p} active days") if raw_days else None
        expected_edge = k in (first, last)
        expected_volume = counts[k] >= expect_cutoff
        expected_coverage = not expected_edge and days is not None and days >= 1
        actual = [flag(row[field], f"{p} {field}") for field in (
            "is_edge_month", "volume_flag", "coverage_flag", "is_executive_complete"
        )]
        expected_complete = not expected_edge and expected_volume and expected_coverage
        require(actual == [expected_edge, expected_volume, expected_coverage, expected_complete],
                f"{p}: official flags disagree with the committed rule")
        require(number(row["volume_threshold"], f"{p} volume threshold") == expect_cutoff,
                f"{p}: volume threshold disagrees with interior median rule")
        flags[k] = {
            "status": "EXECUTIVE_COMPLETE" if actual[3] else "FLAGGED_INCOMPLETE",
            "reason": row["reason"],
            "raw_orders": counts[k],
            "active_days": days,
        }
    return flags, expect_cutoff


def locate(period, calendar):
    if period in calendar:
        return calendar[period]
    if min(calendar) <= period <= max(calendar):
        status = "NO_CALENDAR_ROW"
    else:
        status = "OUTSIDE_CALENDAR_RANGE"
    return {"status": status, "reason": "No committed completeness decision",
            "raw_orders": None, "active_days": None}


def audit(reports_root):
    tables, checks = read_inputs(reports_root)
    calendar, threshold = verify_calendar(tables["periods"])
    item_orders = unique(tables["monthly"], lambda r: month(r["purchase_month"]), "item monthly")
    item_orders = {k: count(r["orders"], f"{ym(k)} item-linked orders") for k, r in item_orders.items()}
    cells = unique(tables["cohorts"], lambda r: (
        month(r["cohort_month"]), count(r["age_month"], "cohort age")), "seller cohort")
    display = unique(tables["display"], lambda r: month(r["Cohort"]), "Power BI display")
    obs = unique(tables["obs"], lambda r: month(r["cohort_month"]), "observability")
    cohort_months = {cohort for cohort, _ in cells}
    require(cohort_months == set(display) == set(obs), "Cohort sets disagree between source tables")
    require(set(cells) == {(c, a) for c in cohort_months for a in range(7)},
            "Cohort mart is not the expected dense R0–R6 grid")

    candidates, zeros = [], []
    for c in sorted(cohort_months):
        origin = locate(c, calendar)
        n = count(obs[c]["cohort_sellers"], f"{ym(c)} observability cohort size")
        require(n > 0, f"{ym(c)}: no cohort denominator")
        for age in range(7):
            key = f"{ym(c)} R{age}"
            row = cells[c, age]
            require(count(row["cohort_sellers"], key) == n, f"{key}: changed cohort denominator")
            eligible = row["eligible_flag"]
            require(eligible in ("0", "1"), f"{key}: invalid mart eligibility")
            old_eligible = eligible == "1"
            raw_numerator, raw_rate = row["retained_sellers"].strip(), row["retention_rate"].strip()
            if old_eligible:
                retained = count(raw_numerator, key)
                rate = number(raw_rate, key)
                require(retained <= n and abs(rate - Decimal(retained) / n) <= TOL,
                        f"{key}: reported rate does not use the same numerator and denominator")
            else:
                require(not raw_numerator and not raw_rate, f"{key}: unobservable mart cell is numeric")
                retained, rate = None, None
            if age == 0:
                require(old_eligible and retained == n and rate == 1, f"{key}: invalid cohort origin")
            if age in (1, 3, 6):
                require(count(obs[c][f"eligible_m{age}"], key) == (n if old_eligible else 0),
                        f"{key}: old observability denominator disagrees with mart")
            if age > 3:
                continue
            raw_display = display[c][f"R{age}"].strip()
            actual = number(raw_display, key) if raw_display else None
            require((actual is None and rate is None) or
                    (actual is not None and rate is not None and abs(actual - rate) <= TOL),
                    f"{key}: pivot disagrees with the published cohort mart")
            if age == 0 or actual is None:
                continue
            target = c + age
            coverage = locate(target, calendar)
            entry = {
                "cohort": ym(c), "age_months": age, "target_month": ym(target),
                "cohort_origin_status": origin["status"],
                "target_status": coverage["status"], "target_reason": coverage["reason"],
                "raw_target_orders": coverage["raw_orders"], "active_target_days": coverage["active_days"],
                "target_item_linked_orders": item_orders.get(target),
                "legacy_mart_eligible": old_eligible, "cohort_sellers": n, "retained_sellers": retained,
                "published_rate": raw_display,
                "legacy_observability_sellers": n if age in (1, 3) and old_eligible else None,
            }
            if coverage["status"] != "EXECUTIVE_COMPLETE":
                candidates.append({**entry, "reviewer_candidate": "BLANK"})
            elif retained == 0:
                zeros.append({**entry, "reviewer_candidate": "KEEP_OBSERVED_ZERO",
                              "interpretation": "Zero among the observed cohort, not proof about unobserved sellers"})
    complete = [k for k, r in calendar.items() if r["status"] == "EXECUTIVE_COMPLETE"]
    return {
        "scope": "Reviewer only; proposed display policy for R1–R3, not an approved retention or statistical rebuild",
        "calendar_basis": "Published executive flag: interior, >=5% of median interior raw-order volume, and >=1 recorded active day",
        "caveat": "This flag is a release proxy, not proof of full source capture. Missing month rows are unknown, not zero activity.",
        "latest_complete_month": ym(max(complete)) if complete else None,
        "missing_calendar_months": [ym(k) for k in range(min(calendar), max(calendar) + 1) if k not in calendar],
        "volume_threshold": str(threshold),
        "blank_candidates": candidates,
        "complete_target_zeros": zeros,
        "input_sha256": checks,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reports-root", type=Path, required=True,
                        help="Existing release reports directory; all output goes to stdout")
    args = parser.parse_args()
    try:
        result = audit(args.reports_root)
    except (OSError, UnicodeError, ValueError) as exc:
        parser.exit(2, f"Audit input error: {exc}\n")
    print(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()

