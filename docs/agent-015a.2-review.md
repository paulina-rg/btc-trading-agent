# Consolidación 015.A.2 — integración autónoma controlada

La responsable aprueba **ADR-016 exclusivamente para integración autónoma controlada**
tras revisión independiente satisfactoria de 015.A.1. **015.A consolidada; 015.B es
la siguiente etapa, pendiente de autorización expresa.** No se completa toda 015.

## Procedencia de la aprobación

ZIP aprobado: D:\GitHub\btc-trading-agent-review-015a.1.zip; SHA-256
810d864048b04bfc5aeeaa47c18e3cf6f4aad7ccd3bb1deed4bcb2c0eebb2859.
Revisión externa comunicada por la responsable, Python 3.13.5:

| Comprobación independiente | Resultado comunicado |
| --- | --- |
| Archivo | 424 miembros, CRC y 424 hashes de inventario correctos |
| Diferencia frente a ZIP 015.A | 397 idénticos, 13 modificados, 14 nuevos, ninguno eliminado |
| Integración | 165 passed, 2 warnings, 47.55 s |
| Integración con -O | 165 passed, 3 warnings, 49.06 s |
| Paper Broker y riesgo | 323 passed, 1 warning, 19.99 s |
| Pruebas distintas | 488 aprobadas independientemente |
| LSTM / rutas / 011.7 | Cinco artefactos, 129 rutas y 12 hashes correctos |
| Regresión general sin forecasting | Iniciada, no completada; no se contabiliza como aprobada |

Las tres suites completas de 1514 de 015.A.1 pertenecen al entorno oficial Windows
de Codex, no a esta revisión externa. Las comprobaciones de consolidación nuevas
se registran por separado, sin regenerar los ejemplos ni sustituir evidencia anterior.

## Alcance y tres correcciones consolidadas

Se aprueban orquestador controlado, scheduler diario, monitor protector, generaciones
de control, cancelación lógica, handler común de fallos, recuperación persistente
entre procesos propios, integración con riesgo/Paper Broker, historial financiero
unificado, API autenticada, gateway controlado y reconstrucción de evidencia sintética.
Los indicadores diagnósticos de componentes anteriores permanecen intactos.

**Restricciones del proveedor.** La revisión externa reprodujo BUY EXECUTED y 418
simulado desde el monitor: FAILED/MARKET_RATE_LIMITED, PAUSED, review_required=true
y START_BLOCKED. Quedan consolidados handler compartido, persistencia 418/429,
composición de cooldowns sin acortarlos, normalización UTC, conservación tras
reinicio y ausencia de multiplicación de reintentos. START no evade restricciones.

**Errores tardíos.** STOP/START durante LLM controlado seguido de OSError antiguo
produjo CANCELLED/CONTROL_INVALIDATED, estado final RUNNING y generación 4. Se
aprueba comparación atómica de generación y transición dentro de BEGIN IMMEDIATE,
evidencia del intento cancelado y conservación de restricciones aplicables del
proveedor. La tarea antigua no pausa indebidamente la nueva, no libera su guard
antes de terminar ni produce ejecución indebida.

**Historial.** FinancialExecution usa BrokerReceipt como fuente canónica; incluye
BUY/SELL por señal y STOP_LOSS/TAKE_PROFIT, excluye HOLD, rechazos, valoraciones y
recibos sin movimiento. Paginación unificada, Decimal como cadenas, autenticación
y aislamiento conservados. PaperOrder histórico intacto. No hay duplicación ni
ciclos diarios ficticios para protecciones. La revisión reprodujo BUY/TAKE_PROFIT
y confirmó dos movimientos en el historial canónico.

## Políticas y resultado sintético conservados

config/risk.json y config/agent.json permanecen byte por byte idénticos al ZIP.
Fingerprints: risk-v1
e4b2d9c07e301b919560f57fd55491f54722e99d49288c34c1730c50ce2f1c66;
agent-operational-v1
04c7311d50fbf8361dc23371f3b804f688c36f520893bb1c924887ed52544789.
No se cambian capital, porcentajes, costos, incrementos, tiempos, reintentos o reglas.
real_market_execution, real_llm_execution y autonomous_live_activation siguen false.

Ejemplo SENSITIVITY ya comprobado y conservado, sin volver a generarlo:

| Concepto | BUY | TAKE_PROFIT |
| --- | --- | --- |
| BTC | 0.200897 | 0.200897 |
| Precio ejecutado USDT | 60030 | 64967.5 |
| Comisión USDT | 6.029923455 | 6.52588792375 |
| Flujo neto USDT | 12065.876833455 débito | 13045.24995957625 crédito |
| PnL realizado USDT | No aplicable | 979.37312612125 |

Capital inicial 50000 USDT; precio puntual sintético observado para TP 65000 USDT.
Patrimonio final 50979.37312612125 USDT; posición final 0 BTC; dos ejecuciones sin
duplicación contable. No son ganancias reales ni rentabilidad histórica. Fuentes:
[evidencia original](evidence/agent-015a.1-corrections.json) e
[informe anterior](agent-015a.1-review.md). No se modifican ni se regeneran.

## Verificaciones nuevas de consolidación

<!-- VERIFICATION_START -->
| Verificación local oficial de 015.A.2 | Resultado | Tiempo |
| --- | --- | --- |
| pytest-full | 1514 passed, 5 warnings in 147.23s (0:02:27) | 152.218 s |
| pytest-paper-optimized | 148 passed, 2 warnings in 22.88s | 25.874 s |
| pytest-risk-optimized | 175 passed, 3 warnings in 0.99s | 2.665 s |
| pytest-agent-optimized | 165 passed, 4 warnings in 72.10s (0:01:12) | 75.216 s |
| pytest-api-optimized | 188 passed, 2 warnings in 49.29s | 51.901 s |
| ruff-check | All checks passed! | 0.173 s |
| ruff-format | correcto | 0.124 s |
| ruff-script | All checks passed! | 0.122 s |
| ruff-script-format | correcto | 0.111 s |
| pip-check | correcto | 1.001 s |
| alembic-upgrade | correcto | 1.226 s |
| alembic-check | correcto | 1.18 s |
| diff-check | correcto | 0.054 s |

Python 3.12.10, entorno oficial Windows existente. Sin fallos funcionales;
no se corrige código ni se alteran pruebas en esta consolidación. Warnings
HTTPX/Starlette, serializaciones Pydantic de datos inválidos deliberados y
aviso adicional de assertions con -O conservados, sin filtros nuevos.

Las fuentes y pruebas no cambiaron durante la ejecución. Frente al ZIP
015.A.1 solo difieren los once documentos autorizados; los otros miembros
conservan bytes, incluidas políticas, scripts, migraciones y evidencia previa.
Ambos fingerprints, cinco hashes LSTM, paridad, 129 rutas y 12 hashes 011.7
correctos. Tres evaluadores offline correctos, sin inferencias nuevas.
SQLite integrity_check=ok, foreign_key_check vacío; Alembic upgrade/check
correctos sobre base aislada en D:. No se modifica una base operativa.

git diff --check correcto con core.whitespace=cr-at-eol; Git avisa de CRLF/LF
en documentos existentes. No se hace renormalización global.

Espacio después de verificaciones: `{'C:/': 4107931648, 'D:/': 295534460928}` bytes libres.
Las mediciones iniciales y la excepción expresa de 015.A.2 constan en el JSON.
Antes del commit se vuelve a medir el espacio; no se aplica una excepción anterior.

La inspección del índice se registra en agent-015a.2-index-verification.json;
el inventario exacto del commit en agent-015a.2-commit-inventory.json.
<!-- VERIFICATION_END -->

Comprobación ampliada del índice: 159 de 186 archivos funcionales coinciden con el
ZIP en bytes crudos; otros 27 solo difieren por CRLF/LF. Esos 27 blobs ya estaban
idénticos en HEAD y ninguno se cambia en el índice de este commit. Un primer assert
de igualdad cruda detectó esas diferencias; la revisión posterior confirmó cero
diferencias de contenido y cero normalizaciones nuevas. No es una incompatibilidad
funcional y no se alteran archivos para ocultarla. Las 129 rutas protegidas y los
pines congelados sí se verifican byte por byte desde el índice/checkout. El árbol
de trabajo conserva todos los bytes funcionales del ZIP aprobado.

## Pendientes obligatorios de 015.B

1. Integración del cliente público real MEXC.
2. Verificación actual de exchangeInfo.
3. Compatibilidad del incremento convencional Paper.
4. Medición real de adquisición y frescura.
5. Restricciones compartidas del proveedor.
6. Concurrencia entre adquisiciones reales del monitor y ciclo diario.
7. Carga e inferencia con LSTM original.
8. Inferencia con Qwen3 congelado.
9. Guardia de RAM, almacenamiento y concurrencia real.
10. Evidencia auténtica de herramientas del LLM.
11. Gateway privado con ejecutor real autorizado.
12. Frontera explícita de autorización Paper operativa.
13. Base operativa persistente.
14. Referencia verificable de patrimonio a medianoche.
15. Recuperación después de reiniciar FastAPI.
16. Ciclo integral con dependencias reales.
17. Comprobación efectiva de controles humanos.
18. Comprobación del monitor real.

La comprobación anterior a una adquisición no garantiza por sí sola exclusión
global frente a llamadas simultáneas. En 015.B las adquisiciones propias deberán
compartir cliente, restricciones y frontera de concurrencia apropiada. Ninguno de
estos pendientes se implementa en 015.A.2. La aprobación no comprende precios reales
MEXC, inferencia operativa Qwen3, activación autónoma real, base operativa, evaluación
histórica ni operaciones reales.

## Pendientes académicos y limitaciones

Excepción de salidas protectoras durante bloqueos; dashboard 016; Historical Replay
017; protección OHLC en el día de apertura; evaluación fuera de muestra; comparación
LSTM/agente/Buy & Hold; convención final de liquidación/valoración; métricas financieras;
20 ciclos válidos; demostración integral de nueve casos y entrega final. No se
cuentan fixtures como ciclos ni se acreditan puntos académicos. La frontera sigue
siendo de aplicación y no protege contra código local privilegiado. Una cancelación
lógica no prueba la terminación efectiva de una inferencia o solicitud en curso.

## Almacenamiento, conservación y commit

Inicial: C 4135301120 bytes, D 295695908864 bytes. Mínimo general en C: 4294967296
bytes. La responsable autorizó expresamente una excepción puntual para 015.A.2,
incluidas verificaciones y el único commit local, después de recibir esa medición.
No se infiere de excepciones anteriores ni se cambia el umbral general. Temporales,
cachés, checkout del índice y bases de prueba permanecen en D:. No se instalan
dependencias, eliminan archivos o modifican configuraciones globales.

Medición inmediatamente anterior a la preparación final del commit: C 4307173376
bytes y D 295525076992 bytes. En ese instante C supera el mínimo de 4294967296;
se conserva la excepción expresa que fue necesaria al iniciar las verificaciones.
La variación observada no se atribuye a una limpieza realizada por Codex.

Se verificaron inicialmente los 424 miembros contra el ZIP aprobado, todos idénticos.
Solo se modifican los once documentos autorizados y se crean este informe y nueva
evidencia sanitizada. Fuentes funcionales, pruebas, políticas, ORM, migraciones,
artefactos, prompts/perfiles, rúbricas/evaluadores, frontend, dependencias y evidencia
histórica se conservan byte por byte. Los informes antiguos mantienen sus estados
históricos de revisión; esta aprobación vigente prevalece en su alcance acotado.

Commit autorizado único en main:
`feat(agent): add controlled orchestration and persistent recovery`.
Incluye exclusivamente los cambios autorizados de 015.A, 015.A.1 y 015.A.2. Se
inspeccionan check/stat/name-only del índice, ausencia de secretos y reproducibilidad
congelada desde el índice antes del commit. El inventario exacto queda en evidencia
de consolidación y el hash se informa después de crearlo, sin autorreferencia.
[Inventario del commit](evidence/agent-015a.2-commit-inventory.json) y
[certificación del índice](evidence/agent-015a.2-index-verification.json).
HEAD inicial 2594e50ad552f2c14363a4cba99b78d786b242c9; sin rebase activo.
No se modifica backup/before-author-correction, credenciales, autoría, remotos o
historia anterior. No se realiza push. No se genera ZIP nuevo porque código y
pruebas permanecen intactos; se conserva el ZIP 015.A.1 aprobado y sus hashes.
