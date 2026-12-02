"""Static trust-boundary and existing authentic-cycle evidence inspection only."""

import ast
import importlib.metadata
import json
import runpy
from pathlib import Path

V = runpy.run_path(str(Path(__file__).with_name("validation-018a.py")))
ROOT, OUT, save, sha = (V[k] for k in ("ROOT", "OUT", "save", "sha"))


def main():
    versions = {}
    for name in (
        "torch",
        "numpy",
        "scikit-learn",
        "sqlalchemy",
        "pytest",
        "ruff",
        "pip",
        "httpx",
        "fastapi",
        "pydantic",
        "joblib",
    ):
        versions[name] = importlib.metadata.version(name)
    sources = {}
    for directory in (
        "backend/app/api/routes",
        "backend/app/market",
        "backend/app/llm",
    ):
        for path in sorted((ROOT / directory).glob("*.py")):
            tree = ast.parse(path.read_text("utf-8"))
            routes = []
            for node in ast.walk(tree):
                if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    for decorator in node.decorator_list:
                        if (
                            isinstance(decorator, ast.Call)
                            and isinstance(decorator.func, ast.Attribute)
                            and decorator.func.attr in ("get", "post", "put", "delete")
                        ):
                            routes.append(
                                {
                                    "method": decorator.func.attr,
                                    "path": ast.literal_eval(decorator.args[0]),
                                }
                            )
            sources[path.relative_to(ROOT).as_posix()] = {
                "sha256": sha(path.read_bytes()),
                "routes": routes,
            }
    client = (ROOT / "backend/app/market/client.py").read_text("utf-8")
    tree = ast.parse(client)
    allowlist = next(
        ast.literal_eval(n.value.args[0])
        for n in tree.body
        if isinstance(n, ast.Assign)
        and any(isinstance(t, ast.Name) and t.id == "_PATHS" for t in n.targets)
    )
    assert set(allowlist) == {
        "/api/v3/time",
        "/api/v3/klines",
        "/api/v3/exchangeInfo",
        "/api/v3/ticker/price",
    }
    calls = [
        n.func.attr
        for n in ast.walk(tree)
        if isinstance(n, ast.Call)
        and isinstance(n.func, ast.Attribute)
        and isinstance(n.func.value, ast.Attribute)
        and n.func.value.attr == "_http"
    ]
    assert set(calls) <= {"get", "close"}
    frontend = list((ROOT / "frontend/src").rglob("*"))
    frontend_text = "\n".join(p.read_text("utf-8") for p in frontend if p.is_file())
    assert "VITE_ADMIN_AUTH_SECRET" not in frontend_text
    assert "VITE_LLM_GATEWAY_API_KEY" not in frontend_text
    save(
        "static-inspection",
        {
            "versions": versions,
            "sources": sources,
            "exchange_allowlist": list(allowlist),
            "exchange_http_methods": calls,
            "review": "MexcClient allows four public GETs only, rejects other paths; "
            "no signed order client or real-order route observed. "
            "Tools NAMES/execute expose market, portfolio and reference read-only context. "
            "Negative authorization/schema/tool contracts are tested separately; "
            "static inspection is not a universal security proof.",
            "browser_fixture": "scripts/dashboard-016-controlled.py, real React/API, "
            "existing controlled forecast/LLM, actual risk/broker; not authentic Live Paper",
            "live_fixture_label_limit": "Raw LiveRuntime contracts retain LIVE_PAPER_015B; "
            "scenario envelopes are CONTROLLED/SYNTHETIC_TEST and retain SIMULATED_HTTP. "
            "Do not count raw internal labels as authentic execution evidence.",
        },
    )

    source = ROOT / "docs/evidence/agent-015b.1-real-check-20261201T214043.json"
    recovery = ROOT / "docs/evidence/agent-015b.1-process-recovery-20261201T214202.json"
    doc, recovered = (json.loads(p.read_text("utf-8")) for p in (source, recovery))
    assert doc["cycle"]["status"] == "COMPLETED"
    assert doc["cycle"]["candle_date"] == "2026-11-30"
    assert doc["cycle"]["decision_id"]
    assert doc["reconciled"]["ok"] and recovered["verified"]
    assert recovered["same_financial_state"] and not recovered["new_cycle_started"]
    # Inspect links and original event payloads; never query operational SQLite.
    events = doc.get("events", [])
    if not events:
        events = next(
            value
            for value in doc.values()
            if isinstance(value, list)
            and value
            and isinstance(value[0], dict)
            and "code" in value[0]
        )
    codes = [e["code"] for e in events]
    save(
        "academic-cycle-inspection",
        {
            "source": source.relative_to(ROOT).as_posix(),
            "source_sha256": sha(source.read_bytes()),
            "recovery": recovery.relative_to(ROOT).as_posix(),
            "recovery_sha256": sha(recovery.read_bytes()),
            "run": doc["cycle"],
            "event_codes": codes,
            "technical_candidate_count": 1,
            "additional_cycles_018a": 0,
            "required": 20,
            "remaining_if_candidate_accepted": 19,
            "finding": "One authentic historical Live Paper HOLD_CASH/NO_ORDER is a "
            "technical candidate under proposed criteria; professor approval not inferred. "
            "Prior failed attempts and repeated same-date reads are not additional cycles.",
            "inspection_scope": "Packaged JSON and recovery evidence, byte reads only; "
            "no live database opened and no new operational validation.",
        },
    )


if __name__ == "__main__":
    main()
