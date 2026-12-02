# Índice central de entrega académica

**2 diciembre 2026 (UTC−6). 018.C/D y 019 consolidadas, pendientes de auditoría final externa.** La responsable comunica aprobación independiente de 018.A y 018.B sin bloqueantes. No se otorga aprobación propia ni calificación académica. Los estados pendientes en informes anteriores son antecedentes; este índice registra el estado vigente.

## Cinco entregables del profesor

| Entregable | Acceso directo | Estado final y actividad pendiente |
| --- | --- | --- |
| 1. Repositorio Git, README, .env.example y CI | [README](../README.md), [.env.example](../.env.example), [workflow](../.github/workflows/ci.yml) | Preparados localmente; CI configurado, pendiente ejecución remota y publicación por responsable |
| 2. Arquitectura y flujo de decisión | [Diagrama consolidado](final-architecture.md) | Preparado; controles, autoridad y tres procedencias explícitos |
| 3. Informe de estrategia | [Estrategia y finanzas](final-strategy.md), [PDF original](evidence/replay-017b.3/Informe_017_B_3_Evaluacion_Historica.pdf), [CSV financiero](evidence/replay-017b.3/metricas_financieras.csv) | Preparado, sin +20% ni robustez Qwen demostrada |
| 4. Notebook o reporte del modelo | [Reporte final](final-model-report.md), [contrato](model-contract.md), [CSV predictivo](evidence/replay-017b.3/metricas_predictivas.csv) | Reporte preparado; calibración probabilística no implementada, limitación explícita |
| 5. Demo paper de diez minutos | [Guion, comandos y reconstrucción](final-demo.md), [decisión auténtica](validation-018b-review.md) | Guion/evidencia listos; presentación ante profesor pendiente de la responsable |

[Matriz final única de 35 indicadores y requisitos anteriores](final-compliance.md). Conserva las dos escalas comunicadas del profesor sin asignar puntuación. La resolución comunicada acepta históricos auténticos más demo Live Paper para acreditar veinte ciclos; no exige otros veinte prospectivos. La presentación ante profesor sigue pendiente; no se declara cumplimiento académico total.

## Evidencia reutilizada y límites

- [017.C](replay-017c-review.md): 1889 backend, 191 replay y diez regresiones F01; F01 cerrado y 017.C-R01 resuelto. No sumar estas cifras con etapas posteriores como si fueran casos únicos.
- [018.A](validation-018a-review.md): 1280 existentes satisfactorias finales, seis nuevas integrales, 47 frontend, veinte comprobaciones navegador y tres STOP adicionales; CP-01..09, siete ejecuciones/22 snapshots. Procedencia controlada/sintética, no nuevos ciclos auténticos.
- [017.B.3](evidence/replay-017b.3/replay-017b.3-analysis.md): 486 fechas por combinación, 4860 días-portafolio, 972 inferencias históricas auténticas y resultados originales con costos.
- [018.B](validation-018b-review.md): dos ciclos Live Paper únicos; último `090dcefc-26e1-4697-a448-a7f4d96bba02`, objetivo 2026-12-02, COMPLETED/HOLD_CASH/NO_ORDER, 50000 USDT antes/después, STOPPED, tres herramientas auténticas. No se repitió un ciclo para esta entrega.

Restricciones conservadas: cinco artefactos originales, políticas, estrategia y fuentes funcionales intactos; sin nuevas conexiones MEXC, inferencias, entrenamiento, calibración, TE, instalaciones, servidores o Git de escritura. No órdenes reales. Sesión de entrenamiento T4 solo parcialmente acreditada mediante metadatos; TE consultado previamente, sin purga adicional, sin significancia ni Qwen robusto. [Matriz](final-compliance.md).

## Consolidación de evidencia 018.B

[Nota nueva](final-consolidation-note.md) aclara el alcance documental de preservation.json sin modificarlo ni reescribir la evidencia aprobada. [Verificación final mínima](evidence/final-019/verification.json), [baseline](evidence/final-019/baseline.json) y [versiones](evidence/final-019/versions.json) registran preservación, enlaces, Git y recursos. La verificación no sustituye suites funcionales: se reutilizan las aprobadas.

CI Windows verifica sintaxis/compilación Python sin dependencias backend y usa `npm ci`, typecheck, lint y build frontend, sin Ollama/MEXC/secretos. **Pendiente de ejecución remota**; el build local aprobado está en [018.A](evidence/validation-018a/check-frontend-build.json). No se ejecutó nuevamente. La sintaxis de workflow se revisa con herramientas disponibles, sin instalar validadores ni afirmar éxito del runner.

## Paquete autocontenido y referencias históricas

Destino externo autorizado: `D:\AI-Dev\audits\019-final-20261202`:

- `btc-trading-agent-final.zip`: código frontend/backend, configuraciones, cinco artefactos LSTM, escaladores, lockfiles, scripts, .env.example, workflow, documentos y evidencias esenciales, incluidas todas las capturas del README.
- `btc-trading-agent-final.inventory.json`: tamaño y SHA-256 por miembro y del ZIP, CRC, unicidad y rutas verificadas. El hash del propio inventario se comunica fuera del paquete para evitar autorreferencia.

Excluye .git, secretos/.env real, bases privadas, backups, logs privados, cachés, .venv, node_modules y modelo completo Ollama. La cartera operativa no se copia ni reinicializa; una copia nueva crea su propia cartera mediante la factory aprobada. Preparación Qwen separada según [integración local](llm-integration.md).

No se duplican datos crudos históricos completos ni la copia histórica de fuentes. Para auditoría histórica original se requieren los paquetes externos referidos por [017.C](replay-017c-review.md). No son necesarios para ejecutar una cartera nueva.

| Referencia externa preservada | SHA-256 |
| --- | --- |
| ZIP aprobado 018.A | `3d55c72e1dc3a58c7de682ee60eb965f5b4f8022b4010d4e6bc53de96779bef7` |
| ZIP incremental aprobado 018.B | `636bd373a8d68adc4c37fe8919d66a75d7fa292b3e7a14e72ba95082c31e48f7` |
| Inventario 018.B | `c9020e4fd27bd7951e7f6dcd5c88304951adcf79f080cf58c93c2fba173bc825` |
| ZIP resultados original 017.B.2, hash comunicado por auditor | `3e637392e49d025103104e1ed926aa79921d4cbe27dc48cd0ff89ca048255599` |

## Inicio y publicación posterior

Comandos exactos de arranque/apagado y demo: [README](../README.md#arranque) y [guion](final-demo.md). Durante esta consolidación no se ejecutaron.

La responsable revisará la entrega y la auditoría final antes de publicar. Desde PowerShell, en raíz, puede revisar `git status --short` y `git diff --check`. Los cambios funcionales preexistentes de 017/018 se conservan; no atribuirlos a esta entrega documental. Para publicar **solo después de aprobar todo el árbol pendiente**, usar los comandos siguientes, que Codex no ejecutó:

```powershell
Set-Location D:\GitHub\btc-trading-agent
git status --short
git diff --check
git add -- .gitignore README.md .env.example .github backend frontend config artifacts docs scripts AGENTS.md
git diff --cached --stat
git diff --cached --check
git commit -m "Consolidate approved evaluation and final academic delivery"
git push origin main
```

La rama actual/HEAD se registra en baseline; no cambiar ramas, remotos, autoría o credenciales. No tocar ni publicar `backup/before-author-correction`. Alternativa: GitHub Desktop con revisión de archivos y la misma prohibición sobre la rama backup. Tras publicar, comprobar el resultado real del workflow; corregir únicamente problemas constatados bajo autorización. Entregar ZIP e inventario a Moodle y presentar demo de diez minutos personalmente. Codex no hizo add/commit/push ni subió archivos.
