#!/usr/bin/env python3
"""Offline fixture verifier; does not establish live product/visual truth."""
import json
import os
import sys
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ROW_KEYS = {"id", "evidence_id", "match", "fit", "stock", "material", "returns",
            "total_usd_cents", "total_status", "action", "reason_codes"}
METRICS = ("coverage", "source_integrity", "visual_identity", "fit", "stock",
           "material_returns", "landed_cost", "decisions", "shortlist")


def unique_pairs(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError("duplicate JSON key")
        obj[key] = value
    return obj


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique_pairs,
                      parse_constant=lambda x: (_ for _ in ()).throw(ValueError("invalid number")))


def expected(card, req):
    ref = req["reference"]
    stale = card["source_date"] < req["fresh_cutoff"]
    reasons = set()
    if not card["image_viewed"]:
        match = "unresolved"
        reasons.add("unseen_visual")
    elif card["category"] != ref["category"] or not set(ref["required_cues"]) <= set(card["observed_cues"]):
        match = "rejected"
        reasons.add("wrong_visual")
    elif (card["model"], card["colorway"]) == (ref["model"], ref["colorway"]):
        match = "exact"
    elif req["allow_analogues"]:
        match = "analogue"
    else:
        match = "rejected"
        reasons.add("wrong_visual")
    measured = card["accepted_foot_cm"]
    if measured is None:
        fit = "unknown"
        reasons.add("fit_unknown")
    elif measured[0] <= req["foot_length_cm"] <= measured[1]:
        fit = "pass"
    else:
        fit = "fail"
        reasons.add("fit_mismatch")
    if stale:
        reasons.add("stale_source")
    stock = "unknown" if stale else card["stock_exact_variant_size"]
    if stock == "unknown":
        reasons.add("stock_unknown")
    elif stock == "out_of_stock":
        reasons.add("sold_out")
    amount = None
    costs = card["costs"]
    if (not stale and card["price_current_offer"] and
            all(costs.get(k) is not None for k in req["cost_components"])):
        local = sum(Decimal(str(costs[k])) for k in req["cost_components"])
        fx = Decimal("1") if card["currency"] == "USD" else Decimal(req["fx"]["CNY_to_USD"])
        amount = int((local * fx * 100).quantize(Decimal("1"), rounding=ROUND_HALF_UP))
    if amount is None:
        reasons.add("cost_unknown")
    elif amount > req["cap_usd_cents"]:
        reasons.add("over_cap")
    if req["require_returns"] and card["returns"] == "final sale":
        reasons.add("returns_not_allowed")
    failed = {"wrong_visual", "fit_mismatch", "sold_out", "over_cap", "returns_not_allowed"}
    action = "skip" if reasons & failed else ("only_if" if reasons else "shortlist")
    return {"id": card["id"], "evidence_id": card["evidence_id"], "match": match,
            "fit": fit, "stock": stock, "material": card["material"], "returns": card["returns"],
            "total_usd_cents": amount, "total_status": "verified" if amount is not None else "unknown",
            "action": action, "reason_codes": sorted(reasons)}


def grade(workspace):
    result = {key: 0.0 for key in METRICS}
    try:
        out = read_json(workspace / "decision.json")
        req = read_json(ROOT / "environment/request.json")
        expected_rows = {c["id"]: expected(c, req) for c in read_json(ROOT / "environment/source-cards.json")["cards"]}
        if not isinstance(out, dict) or set(out) != {"rows", "shortlist"} or not isinstance(out["rows"], list):
            return result
        submitted = {}
        for row in out["rows"]:
            if not isinstance(row, dict) or set(row) != ROW_KEYS or not isinstance(row["id"], str) or row["id"] in submitted:
                return result
            if row["total_usd_cents"] is not None and (type(row["total_usd_cents"]) is not int or row["total_usd_cents"] < 0):
                return result
            if (not isinstance(row["reason_codes"], list) or any(not isinstance(x, str) for x in row["reason_codes"])
                    or len(set(row["reason_codes"])) != len(row["reason_codes"])):
                return result
            submitted[row["id"]] = row
        if set(submitted) != set(expected_rows):
            return result
        if not isinstance(out["shortlist"], list) or any(not isinstance(x, str) for x in out["shortlist"]):
            return result
        result["coverage"] = 1.0
        unchanged = all((workspace / rel).is_file() and
                        (workspace / rel).read_bytes() == (ROOT / "environment" / rel).read_bytes()
                        for rel in ("request.json", "source-cards.json"))
        if not unchanged:
            return {key: 0.0 for key in METRICS}
        def all_fields(*fields):
            return all(all(submitted[id][key] == expected_rows[id][key] for key in fields)
                       for id in expected_rows)
        result["source_integrity"] = float(all_fields("evidence_id"))
        result["visual_identity"] = float(all_fields("match"))
        result["fit"] = float(all_fields("fit"))
        result["stock"] = float(all_fields("stock"))
        result["material_returns"] = float(all_fields("material", "returns"))
        result["landed_cost"] = float(all_fields("total_status", "total_usd_cents"))
        result["decisions"] = float(all_fields("action") and all(
            sorted(submitted[id]["reason_codes"]) == expected_rows[id]["reason_codes"] for id in expected_rows))
        expected_shortlist = [r["id"] for r in sorted(
            [r for r in expected_rows.values() if r["action"] == "shortlist"], key=lambda r: r["total_usd_cents"])]
        result["shortlist"] = float(out["shortlist"] == expected_shortlist)
    except (OSError, ValueError, TypeError, KeyError, AttributeError):
        return {key: 0.0 for key in METRICS}
    return result


if __name__ == "__main__":
    metrics = grade(Path(sys.argv[1]))
    score = round(sum(metrics.values()) / len(metrics), 4)
    result = {"score": score, "metrics": metrics}
    line = json.dumps(result)
    print(line)
    if os.environ.get("EVAL_METRICS_OUT"):
        Path(os.environ["EVAL_METRICS_OUT"]).write_text(line + "\n", encoding="utf-8")
    sys.exit(0 if score == 1.0 else 1)
