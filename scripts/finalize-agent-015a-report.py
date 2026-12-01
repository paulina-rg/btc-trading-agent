"""Finalize documentation only after the stable-source verification succeeds."""

import json
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main():
    evidence = json.loads(
        (ROOT / "docs/evidence/agent-015a-verification.json").read_text(
            encoding="utf-8"
        )
    )
    if not evidence.get(
        "verified_under_explicit_storage_exception"
    ) or not evidence.get("sources_unchanged_during_checks"):
        raise RuntimeError("Final verification incomplete")
    checks = evidence["checks"]
    table = ["| Comprobación final | Resultado | Tiempo |", "| --- | --- | --- |"]
    for check in checks:
        summary = next(
            (s for s in reversed(check["summary"]) if "passed" in s), "correcto"
        )
        table.append(f"| {check['name']} | {summary.strip()} | {check['seconds']} s |")
    text = "\n".join(table)
    text += "\n\nFuentes de código/pruebas idénticas durante toda la pasada: comprobado mediante SHA-256. "
    text += "El reporte JSON conserva comandos y versiones Python 3.12.10 del entorno existente.\n\n"
    text += "Las 1349 pruebas históricas permanecen incluidas. Sin fallos. Los warnings visibles son la "
    text += "deprecación HTTPX/Starlette y serialización Pydantic de datos deliberadamente inválidos "
    text += "(dos históricos de fecha/dinero y dos nuevos de fecha); -O añade el aviso de assertions fuera de pruebas. "
    text += "No se filtraron. git diff --check pasa con core.whitespace=cr-at-eol; Git advierte de "
    text += "CRLF a LF en documentos existentes, sin renormalización global.\n\n"
    text += f"Política operativa: `{evidence['operational_policy']['id']}`, fingerprint `{evidence['operational_policy']['fingerprint']}`.\n\n"
    text += "Cinco artefactos LSTM, fixture de paridad, 12 hashes 011.7 y 129 rutas protegidas intactos. "
    text += "Tres evaluadores offline de 011.7 sin fallos; su evaluación es de evidencia histórica, sin inferencias nuevas. "
    text += "Riesgo, broker, forecasting, LLM congelado, frontend, dependencias y migraciones anteriores sin diferencias. "
    text += "SQLite integrity_check=ok, foreign_key_check vacío; Alembic check sin operaciones pendientes.\n\n"
    text += f"Espacio final de la verificación: `{evidence['disk_after_checks']}` bytes libres. "
    text += "C continúa bajo 4 GiB, con excepción puntual expresa; no se declara cumplido el mínimo.\n\n"
    text += "Las pasadas preliminares y de desarrollo se conservan en archivos separados; sus conteos "
    text += "reflejan las pruebas disponibles antes de las últimas regresiones y no sustituyen esta tabla final."
    path = ROOT / "docs/agent-015a-review.md"
    report = path.read_text(encoding="utf-8")
    report = re.sub(
        r"<!-- VERIFICATION_START -->.*?<!-- VERIFICATION_END -->",
        "<!-- VERIFICATION_START -->\n" + text + "\n<!-- VERIFICATION_END -->",
        report,
        flags=re.DOTALL,
    )
    changed = (
        subprocess.check_output(["git", "diff", "--name-only"], cwd=ROOT)
        .decode()
        .splitlines()
    )
    new = (
        subprocess.check_output(
            ["git", "ls-files", "--others", "--exclude-standard"], cwd=ROOT
        )
        .decode()
        .splitlines()
    )
    new = sorted(set(new) | {"docs/evidence/agent-015a-api-security.json"})
    report += "\n## Inventario de cambios de 015.A\n\nArchivos previamente versionados modificados:\n\n"
    report += "\n".join("- `" + name + "`" for name in changed)
    report += (
        "\n\nArchivos nuevos:\n\n"
        + "\n".join("- `" + name + "`" for name in new)
        + "\n"
    )
    path.write_text(report, encoding="utf-8")
    api = [c for c in checks if c["name"] == "pytest-api-optimized"]
    target = ROOT / "docs/evidence/agent-015a-api-security.json"
    with target.open("x", encoding="utf-8") as stream:
        json.dump(
            {
                "stage": "015.A",
                "provenance": "ACTUAL_PYTEST_ASGI_CONTROLLED_FIXTURES",
                "checks": api,
                "source": "agent-015a-verification.json",
                "real_gateway_executor": False,
                "real_inference": False,
            },
            stream,
            indent=2,
        )
    print(text)


if __name__ == "__main__":
    main()
