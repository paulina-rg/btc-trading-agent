"""Independent Decimal conservation checks over exported synthetic evidence."""

import json
import runpy
import xml.etree.ElementTree as ET
from decimal import Decimal, localcontext
from pathlib import Path

V = runpy.run_path(str(Path(__file__).with_name("validation-018a.py")))
OUT, save = (V[k] for k in ("OUT", "save"))


def main():
    reports = []
    for path in sorted(OUT.glob("scenario-*.json")):
        doc = json.loads(path.read_text("utf-8"))
        wallet = doc["portfolio"]["portfolio"]
        cash, btc = Decimal(50000), Decimal(0)
        receipts = doc["tables"].get("broker_receipts", [])
        executions = []
        with localcontext() as context:
            context.prec = 100
            for receipt in receipts:
                if receipt["result"]["status"] != "EXECUTED":
                    continue
                executions.append(receipt)
                gross, fee, qty = (
                    Decimal(receipt[k]) for k in ("gross", "commission", "quantity")
                )
                if receipt["side"] == "BUY":
                    cash -= gross + fee
                    btc += qty
                else:
                    cash += gross - fee
                    btc -= qty
            assert cash == Decimal(wallet["cash"]) >= 0
            assert btc == Decimal(wallet["quantity_btc"]) >= 0
            snapshots = doc["tables"]["equity_snapshots"]
            for snapshot in snapshots:
                quantity = Decimal(snapshot["quantity_btc"])
                value = Decimal(snapshot["cash"])
                if quantity:
                    value += quantity * Decimal(snapshot["valuation_price"])
                assert value == Decimal(snapshot["equity"])
            for position in doc["tables"].get("broker_positions", []):
                protection = position["protection"]
                entry = Decimal(protection["entry_price"])
                assert Decimal(protection["stop_price"]) == entry * Decimal("0.96")
                assert Decimal(protection["target_price"]) == entry * Decimal("1.08")
                assert Decimal(protection["estimated_loss"]) <= Decimal(500)
                opening = next(
                    r for r in receipts if r["request_id"] == position["opening_id"]
                )
                assert (
                    opening["authorization"]["context"]["plan"]["protection"]
                    == protection
                )
        reports.append(
            {
                "scenario": doc["scenario"],
                "cash": str(cash),
                "btc": str(btc),
                "equity": wallet["equity"],
                "executions": len(executions),
                "closed_positions": sum(
                    bool(p["closing_id"])
                    for p in doc["tables"].get("broker_positions", [])
                ),
                "snapshots_checked": len(snapshots),
                "conserved": True,
            }
        )
    cases = {}
    for filename in ("focused.xml", "subprocess-recheck.xml"):
        for item in ET.parse(OUT / filename).iter("testcase"):
            cases[(item.attrib["classname"], item.attrib["name"])] = {
                "passed": item.find("failure") is None and item.find("error") is None,
                "seconds": item.attrib.get("time"),
                "last_evidence": filename,
            }
    assert len(cases) == 1280 and all(c["passed"] for c in cases.values())
    save(
        "summary",
        {
            "provenance": "CONTROLLED/SYNTHETIC_TEST",
            "financial": reports,
            "distinct_existing_cases": len(cases),
            "all_existing_cases_final_pass": True,
            "testcases": [
                {"class": k[0], "name": k[1], **v} for k, v in sorted(cases.items())
            ],
            "note": "Initial failures remain in focused.xml; five subprocess "
            "cases rechecked from required backend cwd, not counted twice.",
        },
    )


if __name__ == "__main__":
    main()
