# 017.C — Integración de la evaluación histórica auténtica

Fecha: 2026-12-02. **Implementada; pendiente de auditoría independiente de ChatGPT
y autorización posterior de la responsable.** 018 permanece pendiente, sin nota
académica definitiva. Este informe no declara aprobada 017.C.

## Alcance y fuentes de autorización

Prompt 017.C autoriza exclusivamente F01, sus regresiones, integración de derivados,
conservación histórica, documentación y paquete de revisión. La responsable comunica
que ChatGPT aprobó técnicamente 017.A, 017.B.1, 017.B.2 y 017.B.3. Esas aprobaciones
son antecedentes comunicados, distintos de las verificaciones nuevas de Codex.
Referencias locales: [preparación 017.B.1.3](replay-017b.1.3-review.md),
[guía](replay-execution-guide.md) e
[informe independiente preservado](evidence/replay-017b.3/replay-017b.3-analysis.md).

Se conservan las comprobaciones válidas del turno anterior y se contrastan los
hashes independientes aportados en **017.C-R01**. No se instala ni actualiza nada,
no se inicia Ollama, no se repite evaluación TE y no se modifica el frontend.

## Estado inicial y alcance exacto de cambios

Rama `main`, HEAD `30ca85342797df35cf69ab0e1118de0025f4856b`; índice sin cambios
preparados. Working tree preexistente: 14 archivos modificados y 26 no registrados,
conservados sin revertir. [Estado inicial](evidence/replay-017c/initial-state.json).
El baseline automatizado se tomó después de crear únicamente el helper de
consolidación; `initial-state.json` distingue ese helper del estado observado antes
de las modificaciones. [Baseline](evidence/replay-017c/baseline.json) contiene
espacio medido, estado Git, SHA-256 del índice, todos los originales locales
inventariados y los 280 hashes protegidos.

SHA-256 de `metrics.py` histórico antes y en la copia preservada:
`c4e522f22a19b6b5828524a408e3f0ea698c47593ca136438b31288123721fc3`.
SHA-256 del código corregido:
`562898b292d6da23fe82c801225b8b36544dba94e4c562fc2961a1e22f80ec4a`.
La comparación de bytes confirma exclusivamente la sustitución de una línea.
Los registros antes/después cubren 227 archivos originales locales, incluidos
ambos experimentos, preparaciones, paquetes externos y artefactos LSTM.

Cambio funcional único: `backend/app/replay/metrics.py::paired`, una línea.
Pruebas nuevas: `backend/tests/unit/test_replay_provenance.py` (10 casos).
Formato adicional: una línea preexistente de 92 caracteres en
`backend/tests/unit/test_replay_initial_decimal.py` se repartió sin cambiar su AST,
para satisfacer Ruff; no se cambió el comportamiento de esa prueba.
Scripts nuevos: `consolidate-replay-017c.py`, `audit-replay-017c-history.py`,
`check-replay-017c.py` y `package-replay-017c.py` en `scripts/`.
Documentos actualizados: README, estado, decisiones (ADR-021 pendiente), trazabilidad,
protocolo de evaluación, rúbrica, replay y guía de ejecución. Se agregan este informe,
doce derivados en `docs/evidence/replay-017b.3/` y registros propios en
`docs/evidence/replay-017c/`. Ningún otro archivo protegido cambia.

El informe de diferencias del paquete, `evidence/replay-017c/package-differences.json`,
enumera adiciones, ausencias, archivos iguales y modificados frente a los 742 miembros
de revisión 017.B.2, con hashes antes/después. No confundir esa comparación por bytes
con el diff frente a HEAD, que incluye trabajo previo.

## Identidad preservada y referencias de integridad

| Identidad | Valor |
| --- | --- |
| Experimento | `9cd7309c-74a5-5df5-baf9-ba4cc5e0d307` |
| Preparación | `017.B.1.3` |
| Estado | `COMPLETED_AUTHENTIC` |
| Procedencia | `AUTHENTIC_HISTORICAL_REPLAY` |
| Review identity | `9e03b1c252b74d7dd0bde50db657322e1331aa1646361a9e67d059dfc2bdb74f` |
| Manifest fingerprint | `57971188501602127716436052d0abfb5f56f19f79303233dbbf75c92cf393d0` |

Los originales externos permanecen en `D:\AI-Dev\audits\017b.2-20261202-final`
y `D:\AI-Dev\audits\017b.3-20261202`. Referencias independientes 017.C-R01
contrastadas localmente:

| Archivo | SHA-256 |
| --- | --- |
| results 017.B.2 ZIP | `3e637392e49d025103104e1ed926aa79921d4cbe27dc48cd0ff89ca048255599` |
| results 017.B.2 inventory | `75b7945a69a904a4be157d4f76cf6a8f7c0c10113e92fdcca6567e737fe3ea95` |
| review 017.B.2 ZIP | `91d535a3ab1ebd9a87bb4d2843d2ecbcb14d40e141c3b9bd119d8c0b3d83077b` |
| review 017.B.2 inventory | `9adbcafcaa8f83827776f117bae940fabd4eb24ef713e9ad99795da83c814c7f` |
| analysis 017.B.3 ZIP | `aa0420445d06d3fc172e593371c34e116c8e5f78f3e86262e1ae30af799e21d8` |
| inventory interno 017.B.3 | `e5cee9696b87332c650374fccee027c3c63a46c9357ee9cc3bb55c9286591308` |

Se verificaron 742 miembros de código y 57 de resultados: CRC, tamaños, SHA-256,
ausencia de duplicados (también sin distinguir mayúsculas), enlaces y rutas inseguras.
Los doce miembros del análisis coinciden con el inventario interno y su referencia
independiente. Extracción exclusiva en D:, fuera de los originales, sin ejecutar
notebooks ni scripts contenidos en los ZIP.

### Resolución específica 017.C-R01

PDF canónico: miembro de 453679 bytes del ZIP 017.B.3, hash
`146f0992e483882f4bd5cc7bfa1ae5182fee276210800422463cd264b95ba3f5`.
PDF externo preservado intacto, mismo tamaño, hash
`a2c871f837251ac13e8efa3442835fac84e2c9048c90da5434ad5caef804b7fc`.
Solo se integra el primero, manteniendo todos sus bytes.

El diagnóstico independiente comunicado identifica 2178 bytes diferentes,
confinados al objeto PDF 27, subtipo `application/c2pa`, sin diferencias fuera
del bloque de credenciales Content Credentials C2PA. Codex verificó ambos hashes
y su desigualdad; no repitió el análisis por objetos ni validó criptográficamente
firmas C2PA. La responsable autorizó levantar exclusivamente este bloqueo para
estos dos hashes. No se introduce ninguna excepción general a la integridad.

## F01: reproducción, corrección y regresión

Antes del cambio se ejecutó desde `backend`:

```powershell
..\.venv\Scripts\python.exe -m pytest tests/unit/test_replay_provenance.py -k paired_preserves --tb=short -q
```

Resultado controlado: **1 passed, 1 failed, 8 deselected**, 0.71 s de pytest;
falló exclusivamente la etiqueta auténtica, con cuatro campos idénticos.
[Registro](evidence/replay-017c/f01-reproduction.json).

Corrección aprobada:

```python
"provenance": left["provenance"],
```

Se conserva la igualdad exigida de escenario, fechas y procedencia. No cambian
fórmulas, contextos Decimal, retornos, políticas, contratos o validación de hashes.
Los diez casos prueban las dos procedencias, rechazo de cada una de tres
incompatibilidades bajo ambas procedencias, números exactos, ausencia de mutaciones,
`causal_claim=False`, significancia `None` y exportaciones de ambos tipos.
La exportación auténtica de prueba usa velas sintéticas de 2035,
`ControlledForecast` y `httpx.MockTransport`; no es una nueva inferencia real.

Primer intento posterior: 9 passed, 1 failed, 7.84 s; error de la prueba nueva al
desempaquetar la fixture en orden inverso. Se corrigió únicamente esa prueba y se
conservó [el fallo](evidence/replay-017c/check-f01-fixture-failure.json).
La repetición focalizada está justificada por esa corrección. No se repite una
suite completa de backend por este fallo previo.

## Conservación histórica y vía de auditoría

`config.source_identity` calcula los hashes protegidos por `.gitattributes`,
replay/risk/trading, esquemas, políticas, fixtures y cinco artefactos LSTM, y
registra versiones. `authentic.source_identity` amplía a Python del backend,
JSON de configuración, launchers y evidencia original. El manifiesto auténtico
congela **280 archivos**, versiones y Python. `manual.execute` compara identidad
antes de autorizar; `AuthenticComposition.authorize` exige fuentes/datos/configuración
exactos; `Store.iter_events` vuelve a validar fuentes, dependencias, SQLite,
blobs, cadena de checkpoints y cadenas de registros. No se alteraron esos controles.

Antes de F01 se verificó que el ZIP de revisión contiene exactamente los bytes de
los 280 archivos del manifiesto y que el working tree coincide en todos ellos.
Copia completa de los 742 miembros en:

```text
D:\GitHub\btc-trading-agent\.cache\replay-017c\historical-source\
D:\GitHub\btc-trading-agent\.cache\replay-017c\historical-results\
```

La primera es código histórico original, con `backend/`, `config/`, `artifacts/`,
documentación y scripts; la segunda contiene la extracción completa del ZIP de
resultados, incluido el SQLite de respaldo aprobado y sus entradas originales.
No son contenido versionable. No se escribe en la base histórica original ni en
la copia auditada. Las evidencias del experimento cerrado
`10a01669-c3c8-55af-8f1d-737ec227abf0` se incluyen solo en el registro de hashes de
preservación, sin combinar sus métricas con el aprobado.

El ZIP de revisión 017.C conserva esos mismos 742 miembros bajo
`audit/historical-source/`. Permite reconstruir el árbol original en D: y
contrastar todos los miembros con
[inventario aprobado](evidence/replay-017c/historical-source-inventory.json).
Para la base y datos se necesita el ZIP de resultados 017.B.2 externo, cuyo hash
y [inventario](evidence/replay-017c/historical-results-inventory.json) se conservan;
no se incorpora la base completa a Git ni al nuevo ZIP de revisión.

Dentro de esa copia se preservan cinco documentos administrativos `.local.json`
que ya formaban parte del ZIP aprobado, bajo `audit-017b.2/administrative-evidence/`:
dos autorizaciones de preflight, dos autorizaciones TE y la resolución terminal
anterior. Son evidencia histórica con hashes aprobados, sin tokens o secretos;
no son configuración privada activa ni autorizaciones nuevas. El empaquetador
admite exclusivamente esos cinco nombres de la copia verificada; sigue excluyendo
otros `.local.json`, bases y configuraciones privadas. No se utilizan para ejecutar.

Auditoría ejecutada desde raíz con el Python oficial:

```powershell
.\.venv\Scripts\python.exe scripts/audit-replay-017c-history.py
```

El script carga módulos desde `historical-source/backend`, comprueba identidad
exacta y versiones, construye solo observaciones desde datos verificados y abre
SQLite exclusivamente con `mode=ro`, `query_only=ON`. Llama a `inspect` original,
sin Start/Resume/Export, autorización nueva, entrenamiento o predicción.
Resultado: **COMPLETED_AUTHENTIC, 48600 checkpoints, 4860 días-portafolio,
10 combinaciones × 486 fechas, cero fallos**, en 12.0676 s. Reproduce `paired`
original contra la comparación original. [Auditoría](evidence/replay-017c/historical-audit.json).

Separadamente, `iter_events` del código corregido sobre esa copia rechaza
`Experiment sources or dependency versions changed`, tal como debe hacerlo.
No se recalcula el manifiesto, no se cambian identidades, autorizaciones,
resultados, cadenas o inventarios originales. [Comprobación](evidence/replay-017c/integration.json).

## Derivados independientes integrados

Ubicación: `docs/evidence/replay-017b.3/`, preservando las rutas relativas del ZIP:
comparación auditada, tres CSV de métricas/curvas, CSV de discrepancias, cuatro PNG,
Markdown de análisis, PDF canónico e inventario (12 miembros). Son derivados de
ChatGPT, no exportaciones nuevas del motor. Sus hashes exactos están en el
[inventario original](evidence/replay-017b.3/inventory.json) y en
[integration.json](evidence/replay-017c/integration.json).

La comparación estructural JSON verifica que todos los valores del original se
conservan y solo cambian las dos etiquetas `provenance`, independientemente de
indentación u orden de claves. Además, `paired` corregido coincide con cada campo
que produce en los dos escenarios históricos. Se conservan copias por bytes de
manifiesto, comparación e inventario de exportación originales en evidence/replay-017c;
`historical-manifest.json` es una copia JSON normalizada para controles, distinta
de `historical-manifest-original.json`, que preserva bytes del miembro aprobado.

`.env.example` existe en working tree y HEAD, con bytes idénticos y secretos vacíos:
SHA-256 `ef99e4f9c13f95d8570f408c6fd599b287346789369bb388a5cdc7440a9ff0b5`.
La omisión fue del ZIP 017.B.2, no una eliminación del repositorio. Se conserva y
se incluye en el ZIP 017.C. No se incorpora `.env` personal.

## Resultados y límites de interpretación

TE: 2025-07-09 a 2026-11-06. Capital inicial: 50000 USDT por cartera.
Valores del [CSV financiero auditado](evidence/replay-017b.3/metricas_financieras.csv),
sin convertir sus strings a float ni reducir la precisión del archivo fuente:

| Estrategia | Retorno observado oficial % | Retorno observado sensibilidad % |
| --- | ---: | ---: |
| LLM Agent | 8.618116194573565 | 4.256640110636512 |
| LSTM Reference | 7.498372404783893 | 6.235866531454451 |
| Linear Reference | 0.055750266774780906 | -1.308125493926446 |
| Cash | 0.0 | 0.0 |
| Buy & Hold | -30.4047160856538 | -30.439515550507306 |

El agente es positivo en ambos escenarios y **no alcanza +20%**. LSTM supera
regresión lineal en MAE/RMSE y rentabilidad en ambos escenarios. No supera el
predictor de rendimiento cero en MAE. Aporte financiero observado Qwen frente a
LSTM: oficial `1.1197437897896711312000` puntos porcentuales; sensibilidad
`-1.979226420817938342240800`. No se demuestra robustez, causalidad o significancia
estadística. Las trayectorias financieras y decisiones difieren entre escenarios.

Se conservan 972 inferencias Qwen válidas, 2916 llamadas a herramientas,
602 ejecuciones financieras y 300 posiciones cerradas del experimento aprobado;
son cifras históricas de la evidencia independiente, no inferencias o ejecuciones
nuevas de esta etapa. Codex volvió a verificar cadenas, cobertura e identidad;
no atribuye como propias las reconstrucciones financieras y predictivas completas
realizadas por ChatGPT en 017.B.3.

Buy & Hold mantiene posición abierta: valor observado oficial
`34797.6419571731` USDT y liquidación teórica `34780.2431662295`; sensibilidad
`34780.24222474635` y `34745.47070598708`, respectivamente. La liquidación es
informativa, no una venta ejecutada. Sin posiciones cerradas, su win rate y el de
Cash son indefinidos. No confundir valor observado con liquidación.

Limitaciones conservadas del informe independiente:

- Qwen puede conocer hechos históricos por preentrenamiento; no es una evaluación
  prospectiva limpia de ese conocimiento.
- TE tuvo consultas académicas previas; no afirmar reserva prospectiva intacta.
- Aplicación efectiva de `LLAMA_ARG_CACHE_RAM=0` no certificada retrospectivamente;
  una variable declarada o una recuperación de RAM no prueban estabilidad prolongada.
- OHLC, apertura, slippage, liquidez y ejecuciones son modelados; no son órdenes
  reales ni reconstrucción intradiaria exacta.
- Se preservan las diferencias con el protocolo académico anterior: capital operativo
  de 50000 USDT, escenario oficial 0% y sensibilidad 0.05% de comisión por lado,
  slippage adverso 0.05%, frontera pasiva Buy & Hold, valoración final sin cierre
  forzoso y liquidación hipotética separada. No atribuir aprobación de estas
  convenciones al profesor ni reemplazar los textos originales de la rúbrica.
- ACAD-02/03 reciben evidencia comparativa; ACAD-01/04/05 y demostración integral
  corresponden a 018. Replay no acredita por sí solo 20 ciclos Live Paper o nueve
  escenarios operativos. No se asignan puntos o nota definitiva.
- No hay ajuste retrospectivo de parámetros, selección de fechas por resultados,
  nuevos entrenamientos o experimentos. El anterior permanece cerrado.

## Verificaciones oficiales Windows/Python 3.12

Entorno existente `.venv`, Python 3.12.10; Torch 2.10.0+cpu, NumPy 2.3.5,
scikit-learn 1.6.1, SQLAlchemy 2.0.58, pytest 9.2.0, Ruff 0.17.6, pip 25.0.1.
[Versiones y controles de integración](evidence/replay-017c/integration.json).
Temporales de las pruebas en D:, sin dependencias nuevas. Cada `check-*.json`
registra comando, cwd, hora UTC, duración de proceso, salida y código de retorno.
La suite completa se ejecuta una vez después de las focalizadas satisfactorias.

| Control | Exit | Segundos de proceso | Resultado |
| --- | ---: | ---: | --- |
| f01 | 0 | 31.7317 | 10 passed, 1 warning in 29.90s |
| replay | 0 | 129.3003 | 191 passed, 957 deselected, 1 warning in 127.44s (0:02:07) |
| backend | 0 | 558.7093 | 1889 passed, 5 warnings in 551.81s (0:09:11) |
| pip | 0 | 3.0654 | No broken requirements found. |
| ruff | 0 | 0.1462 | All checks passed! |
| format | 0 | 0.1403 | 213 files already formatted |

Advertencia heredada: Starlette indica deprecación de `httpx` en TestClient;
no se instala `httpx2` ni se cambia el entorno para silenciarla. Los controles
preliminares de Ruff detectaron formato/imports y líneas largas en los scripts
nuevos; se corrigieron dentro del alcance antes del control final. Se corrigió
también la codificación de párrafos nuevos enviados inicialmente por PowerShell;
los derivados independientes se preservaron siempre por bytes.
`git diff --check` emitió avisos de futura conversión CRLF/LF para broker.py,
checkpoints.py y export.py, ya modificados antes de esta etapa; no se normalizaron
esos archivos ni se ejecutaron operaciones Git de escritura.

La suite completa pasó una vez: 1889 pruebas y cinco advertencias, 551.81 s de
pytest. Las cuatro advertencias adicionales de Pydantic proceden de pruebas que
mutan deliberadamente fechas o efectivo para verificar rechazo; sus salidas se
conservan en `check-backend.json`. Ruff completo detectó después un E501 previo
en `test_replay_initial_decimal.py`; se preservó `check-ruff-preexisting-line.json`,
se aplicó exclusivamente formato (AST idéntico al ZIP aprobado) y se repitieron
solo Ruff y formato mediante `check-replay-017c.py --static-only`. Ambos pasaron;
213 archivos ya formateados. No se repitió la suite completa por ese cambio.

Controles finales reproducibles desde raíz:

```powershell
.\.venv\Scripts\python.exe scripts/consolidate-replay-017c.py controls
.\.venv\Scripts\python.exe scripts/consolidate-replay-017c.py finish
.\.venv\Scripts\python.exe scripts/package-replay-017c.py
```

Los dos primeros conservan evidencia nueva sin sobrescribir registros existentes;
el último rechaza entregables ya existentes. Verifican enlaces de archivos locales
(no contenidos de URLs o anchors), diff, sustitución exacta por bytes y originales.

## Entrega y criterios de aceptación

Destino externo autorizado:

```text
D:\AI-Dev\audits\017c-20261202\btc-trading-agent-review-017c.zip
D:\AI-Dev\audits\017c-20261202\btc-trading-agent-review-017c.inventory.json
```

El inventario externo registra tamaños y SHA-256 de todos los miembros y el hash
del ZIP. El hash del inventario se comunica fuera del paquete para evitar una
autorreferencia. Código actual en raíz; código histórico bajo `audit/historical-source/`.
El paquete conserva `.env.example`, artefactos LSTM, pruebas, configuración,
documentación, derivados y registros de preservación/diferencias. Excluye bases,
WAL/SHM, Git, entornos, cachés, datasets originales, logs completos, modelos Ollama
y secretos. El escaneo comprueba secretos locales conocidos, marcadores comunes
de credenciales, claves privadas y rutas/tipos prohibidos; no constituye prueba de ausencia de
cualquier secreto posible.

| Criterio | Evidencia verificable |
| --- | --- |
| Referencias independientes y R01 | baseline.json; PDF canónico; original externo intacto |
| F01 reproducido antes del cambio | f01-reproduction.json; fallo esperado auténtico |
| Corrección mínima y 10 regresiones | metrics.py; test_replay_provenance; check-f01.json |
| Auditoría histórica estricta viable | 742 fuentes originales, 280 hashes; historical-audit.json |
| Código corregido rechazado como antiguo | integration.json, sin excepciones a hashes |
| Dos etiquetas y ningún otro valor cambiado | baseline e integration; comparación JSON estructural |
| Derivados y PDF originales preservados | inventory.json independiente; hashes por miembro |
| Evidencias, modelos y experimentos intactos | baseline.json y preservation-after.json |
| Plantilla de entorno conservada e incluida | integration.json; inventario del nuevo ZIP |
| Pruebas, pip, Ruff, enlaces, diff | check-*.json; final-controls.json |
| Diferencias frente a 017.B.2 | package-differences.json con hashes antes/después |
| Sin TE/inferencias/entrenamiento/Git de escritura | comandos y scripts de esta etapa; HEAD/índice iguales |
| Etapa y límites académicos correctos | documentación vigente; 017.C pendiente de auditoría; 018 pendiente |

La aprobación definitiva corresponde a ChatGPT como auditor independiente y después
a la autorización de la responsable. No hay nuevas autorizaciones de ejecución.
