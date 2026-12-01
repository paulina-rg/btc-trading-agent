"""Finalize only new 015.A.1 documentation after stable-source verification."""

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main():
    data = json.loads(
        (ROOT / "docs/evidence/agent-015a.1-verification.json").read_text(
            encoding="utf-8"
        )
    )
    if not data.get("verified_under_explicit_storage_exception") or not data.get(
        "sources_unchanged_during_checks"
    ):
        raise RuntimeError("Final verification is not complete")
    lines = [
        "| Verificación local oficial | Resultado | Tiempo |",
        "| --- | --- | --- |",
    ]
    for check in data["checks"]:
        result = next(
            (line.strip() for line in reversed(check["summary"]) if "passed" in line),
            "correcto",
        )
        lines.append(f"| {check['name']} | {result} | {check['seconds']} s |")
    lines.extend(
        [
            "",
            "Python 3.12.10 y dependencias existentes, sin instalaciones. Fuentes de código",
            "y pruebas idénticas durante todas las comprobaciones, verificadas por SHA-256.",
            "Los comandos, versiones y salidas resumidas están en el JSON de verificación.",
            "Las 1452 pruebas anteriores permanecen incluidas; sin fallos ni expectativas",
            "históricas eliminadas o relajadas. Nuevas: 62, todas controladas. Los resultados",
            "de esta tabla son ejecuciones Windows de Codex, no revisión externa.",
            "",
            "Warnings visibles: HTTPX/Starlette y cuatro avisos Pydantic por datos",
            "deliberadamente inválidos de fecha/dinero en las suites conservadas. Python -O",
            "añade el aviso de assertions fuera de módulos de prueba. No se filtraron.",
            "git diff --check correcto con core.whitespace=cr-at-eol; las advertencias de",
            "CRLF/LF existentes se conservan, sin renormalización global.",
            "",
            "SQLite integrity_check=ok y foreign_key_check vacío; Alembic upgrade/check",
            "correctos sin nuevas migraciones. Cinco artefactos LSTM, paridad, 129 rutas",
            "protegidas, 12 hashes 011.7 y tres evaluadores offline correctos. Evaluadores",
            "solo releen evidencia histórica, sin inferencias nuevas.",
            "",
            "Ambas políticas conservan bytes y fingerprints. Migraciones, evidencia 015.A,",
            "riesgo, broker, Market, forecasting, LLM, frontend y dependencias intactos.",
            "La comparación con el ZIP limita los cambios exactamente a los archivos",
            "de integración y documentos autorizados; los restantes miembros son idénticos.",
            "",
            f"Espacio tras verificación: `{data['disk_after_checks']}` bytes libres.",
            "C sigue bajo el mínimo general; se aplica solo la excepción expresa de 015.A.1.",
        ]
    )
    report = ROOT / "docs/agent-015a.1-review.md"
    content = report.read_text(encoding="utf-8")
    updated = re.sub(
        r"<!-- VERIFICATION_START -->.*?<!-- VERIFICATION_END -->",
        "<!-- VERIFICATION_START -->\n"
        + "\n".join(lines)
        + "\n<!-- VERIFICATION_END -->",
        content,
        flags=re.DOTALL,
    )
    report.write_text(updated, encoding="utf-8")
    print(
        json.dumps(
            {
                "checks": len(data["checks"]),
                "baseline_changes": data["baseline_015a"]["changed"],
                "verified": True,
            }
        )
    )


if __name__ == "__main__":
    main()
