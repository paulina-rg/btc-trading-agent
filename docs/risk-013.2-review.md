# Consolidación Prompt 013.2 — motor de riesgo financiero

## Aprobación y alcance

La responsable aprueba ADR-014 tras revisión independiente satisfactoria de 013.1,
exclusivamente para arquitectura matemática, planificación y diagnóstico. Se
consolidan política versionada, Decimal, dimensionamiento, costos, exposición,
planes previos de protección, transiciones diarias, separación de relojes,
validación de valoración, detección SL/TP y rechazo de procedencia/frescura no
aprobadas. Se preserva la separación detección/evidencia/elegibilidad/autorización.

Los planes conservan diagnostic_only=true, operational_authorization=false;
las detecciones protectoras authorized=false. RiskValidation.APPROVED diagnóstico
no es autorización suficiente para modificar cartera. No se habilita Paper,
broker, ciclo, scheduler, endpoints, dashboard o evaluación. 013 consolidado;
014 Paper Trading siguiente etapa pendiente de autorización. No se aprueban
excepciones financieras, puntos académicos o resultados de rentabilidad.

## Procedencia de resultados

La revisión independiente comunicada por la responsable verificó el ZIP 013.1,
SHA-256 `e1cf16b175988854fab4c03d386a7b88396b4c516754787152a5bfa037d51d64`:
321 archivos, CRC correcto, frente a 013 300 idénticos, nueve modificados,
12 nuevos y ninguno eliminado. Suite de riesgo externa: 175 en 0.88 s; con -O:
175 en 0.80 s; regresión compatible: 1125 en 18.10 s. Excluyó 76 forecasting
por dependencias. Cinco artefactos, 129 rutas y 12 hashes 011.7 correctos.
Estas ejecuciones corresponden a revisión independiente, no a Codex.

Las tres ejecuciones completas anteriores de 1201 pertenecen al entorno oficial
Windows de 013.1, registradas en su evidencia intacta. Codex verificó al comenzar
013.2 que los 321 archivos actuales coincidían byte por byte con ese ZIP aprobado
y que main/HEAD seguían en `061933ad865d1113abdc4da47736da77d7bc3c09`.
Los resultados locales nuevos de esta consolidación se distinguen más abajo.

## Cuatro correcciones aprobadas

La revisión externa comunicada reprodujo satisfactoriamente:

| Caso | Resultado aprobado dentro del diagnóstico |
| --- | --- |
| Replay con generated_at real posterior a decisión simulada | APPROVED diagnóstico, sin mezclar relojes |
| Valoración antigua 54000 y ticker 60000 | VALUATION_CONTEXT_MISMATCH, sin nuevo bloqueo incorrecto |
| Precio obsoleto que cruza SL | STALE_EXECUTION_QUOTE; condition_detected=true, evidence_valid=false, eligible=false, authorized=false |
| MEXC_TICKER con criterio de frescura no aprobado | OPERATIONAL_FRESHNESS_UNAPPROVED |

Se conservan regresiones y evidencias de 013/013.1. No se regeneran ejemplos
originales ni se modifica funcionalidad durante esta consolidación.

## Política e igualdad financiera

`config/risk.json` conservado byte por byte y fingerprint validado intacto:
`e4b2d9c07e301b919560f57fd55491f54722e99d49288c34c1730c50ce2f1c66`.

Capital 50000 USDT; presupuesto 1%; SL 4%, TP 8%; exposición 50%; pérdida diaria
2%; slippage adverso 0.05% por lado; comisión OFFICIAL 0% y SENSITIVITY 0.05%;
vela diaria máxima 86400 s y supervisión futura 60 s. BTCUSDT Spot long-only,
sin leverage/recompra, STOPPED inicial, SL primero ante ambigüedad OHLC y solo
Paper. No se modifican fórmulas o parámetros ni se instala dependencia alguna.

La revisión externa recalculó ambos ejemplos, con igualdad exacta de los 15
campos financieros de cada plan:

| Campo | OFFICIAL | SENSITIVITY |
| --- | --- | --- |
| Cantidad BTC | 0.205760 | 0.200897 |
| Débito USDT | 12351.77280000000000 | 12065.87683345500000 |
| Comisión de compra USDT | 0 | 6.02992345500000 |
| Pérdida estimada USDT | 499.99976294400000000000 | 499.99835852534160000000 |
| Beneficio estimado USDT | 981.47186668800000000000 | 945.73645084086570000000 |

Son ejemplos sintéticos diagnósticos, no operaciones ejecutadas ni rentabilidad.
Las comprobaciones locales de riesgo conservadas también contrastan las cadenas
originales; no se atribuye a Codex el recálculo externo comunicado.

## Límite adicional e integración pendiente

Hallazgo comunicado por revisión independiente: una observación puntual adquirida
un segundo antes del instante efectivo del plan puede conservar eligible=true
en diagnóstico, con authorized=false. No existe posición operativa persistida
ni se ejecuta orden. Se registra la limitación conocida sin corrección funcional
en 013.2. Antes de habilitar salidas operativas deberán verificarse apertura
efectiva y que ninguna observación anterior a la apertura active SL/TP.

014/015 requieren resolver expresamente:

- Persistencia/recuperación de planes, bloqueo diario y referencias diarias verificables.
- Revalidación transaccional y reconciliación exacta de efectivo, cantidad, costos y patrimonio.
- Ausencia de duplicados, reglas vigentes de cantidad/incremento/precisión y política operativa de frescura del ticker.
- Momento efectivo de apertura y rechazo de observaciones anteriores a la posición.
- Separación de salidas intradiarias y ciclos diarios, monitor y autorización operativa del ciclo.
- Prioridad de controles humanos y protección, gaps, excepciones durante bloqueo y PAUSED.

Evaluación financiera fuera de muestra permanece pendiente de 017; no se usa TE,
backtest o rentabilidad para seleccionar reglas. Persisten Paper, ciclo, dashboard
y evaluación pendientes, sin habilitar herramientas financieras del LLM.

## Almacenamiento y autorización vigente

Se conserva el antecedente de 013.1: C cumplía el mínimo durante sus pruebas,
pero terminó la entrega aproximadamente en 3.61 GiB, inferior a 4 GiB, según
su informe/evidencia históricos intactos. Al comprobar 013.2 se midieron C
3956326400 bytes; captura inicial verificable posterior: C 3954401280 bytes y
D 297510633472 bytes (C aproximadamente 3.68 GiB). No se atribuye una causa.

Tras informar del incumplimiento y preguntar por liberación de espacio, la
responsable instruyó expresamente: «ignora el minimo de espacio que estaba como
condicion, ejecuta todas las intrucciones del prompt de todas maneras».
Se aplica esa instrucción vigente como excepción para las verificaciones y commit
de esta consolidación. No se presenta el mínimo como satisfecho ni se modifica
permanentemente AGENTS.md/ADR-006 o la autorización general de 4 GiB.
Se miden espacio al final y antes del commit, se mantienen temporales/cachés
en D y no se borran archivos personales, cambian ajustes globales o instalan paquetes.

## Verificaciones locales de 013.2

Resultados nuevos, versiones, mediciones y hashes en
[evidencia 013.2](evidence/risk-013.2-verification.json). Se ejecutan suite completa,
riesgo con -O, Ruff check/format --check, pip check, migración/check Alembic en
base temporal, SQLite integrity_check/foreign_key_check, cinco hashes LSTM,
fixture de paridad, 12 hashes 011.7, 129 rutas y tres evaluadores offline.
No se modifican fuentes para hacer pasar verificaciones.

| Comprobación local nueva | Resultado |
| --- | --- |
| Pytest completo | 1201 aprobadas, 0 fallos, 54.21 s |
| Riesgo bajo Python -O | 175 aprobadas, 0 fallos, 0.94 s |
| Ruff check / format --check, backend y scripts de riesgo | Correctos |
| pip check | Sin dependencias rotas |
| Alembic en base temporal | Upgrade y check correctos; sin operaciones nuevas |
| SQLite integrity_check / foreign_key_check | ok / sin violaciones; tablas de dominio vacías |
| Cinco hashes LSTM y fixture de paridad | Correctos, fixture intacta |
| 129 rutas protegidas / 12 hashes 011.7 | Todos correctos |
| Tres evaluadores offline 011.7 | Correctos |
| git diff --check con cr-at-eol | Correcto; avisos CRLF/LF conservados |

Estos resultados se obtuvieron bajo la excepción de almacenamiento expresamente
autorizada. La medición al finalizar las verificaciones está en el JSON citado;
la lectura inmediatamente anterior al commit se registra con la comprobación
del índice. Las diez modificaciones respecto a 013.1 son documentales; los otros
311 archivos originales conservan sus bytes, incluidos código, pruebas, política,
scripts y evidencia histórica. No se regeneraron evidencias financieras.

Al finalizar estas verificaciones: C 3952701440 bytes y D 297474510848 bytes;
C continúa por debajo de 4 GiB, con excepción expresa aplicada, sin ocultarlo.

La suite completa incluye las pruebas congeladas de forecasting exigidas por
el prompt; no se invoca adicionalmente el diagnóstico de inferencia, un pronóstico
operativo o Ollama. Hashes y fixture se comprueban por bytes. No hay consultas
MEXC, nuevas respuestas LLM, TE, ejecución Paper o backtest. Se conservan avisos
HTTPX/TestClient, Pydantic por mutación deliberada de fixtures y advertencia de
pytest bajo -O, además de avisos Git CRLF/LF existentes. No se renormaliza globalmente.

## Archivos, índice y commit autorizado

En 013.2 únicamente se modifican README y docs/{risk-policy,risk-engine,architecture,
decisions,development-status,requirements,traceability,evaluation-protocol,
academic-rubric}.md. Se crea este informe y evidencia sanitizada 013.2; herramientas
temporales de verificación quedan ignoradas en D, sin cambiar scripts aprobados.

El commit incluye exclusivamente archivos autorizados de 013, 013.1 y 013.2:
motor risk, dos suites de riesgo, config/risk.json, scripts diagnósticos de esas
etapas, documentación y evidencias pertinentes. No se usa git add indiscriminado.
Inventario explícito y comprobación desde los blobs del índice en
[evidencia de índice](evidence/risk-013.2-index.json), antes del commit. Las rutas
funcionales/protegidas se contrastan byte por byte con ZIP 013.1/HEAD y hashes
congelados; escaneo de inventario y patrones no equivale a auditoría exhaustiva.

Se comprobaron 45 diferencias preexistentes entre CRLF del archivo de trabajo
y LF del índice/HEAD, incluso en archivos no modificados de etapas anteriores.
Todas corresponden exclusivamente a fin de línea y el índice coincide con HEAD;
no son incompatibilidades nuevas ni se modifican para renormalizar. El cotejo
ZIP/working tree es de bytes exactos, las 129 rutas -text y hashes congelados
son exactos también en el índice, y los demás archivos ya versionados conservan
sus blobs HEAD. Los archivos funcionales nuevos de riesgo se verifican además
byte por byte desde el índice frente al ZIP aprobado. No se afirma que una
normalización de texto de Git sea igualdad bruta de bytes del archivo CRLF.

Mensaje autorizado para el único commit local en main:
`feat(risk): add deterministic financial risk engine`.
El hash real se comunica después de crearlo; no se inserta el hash de un commit
dentro de su propio contenido. Sin push, reescritura de historia, cambios de
credenciales/remotos/ramas o modificación de backup/before-author-correction.
