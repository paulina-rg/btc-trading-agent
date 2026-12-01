# Informe Prompt 014 — Paper Broker v1

Implementado por autorización expresa para simulación controlada. ADR-015 pendiente de revisión externa; no se aprueba automáticamente. No se inicia Prompt 015.

## Alcance y arquitectura

Frontera backend crea bases SQLite temporales nuevas en D, sin aceptar rutas ni adoptar la base operativa. Contratos internos separados de los públicos, contabilidad Decimal pura, coordinación transaccional y reconciliación. Diseño completo en [paper-broker.md](paper-broker.md). Sin nuevas dependencias, servidores, HTTP financiero, inferencias operativas, MEXC, scheduler, órdenes reales, backtest o TE.

Risk conserva diagnostic_only=true, operational_authorization=false y authorized=false en detecciones. SignalRequest y ObservationRequest son las únicas entradas admitidas. Ningún método público consume planes o autorizaciones aportados como credencial. SimulationAuthorization es evidencia interna derivada de reevaluación, vinculada a solicitud y contexto persistido; su hash no autentica.

## Persistencia y compatibilidad

Nueva revisión b01400000001, posterior a e958db89272a intacta. Cuatro tablas aditivas: broker_accounts (identidad/control y marca de bloqueo), broker_daily (referencia y bloqueo), broker_receipts (solicitud, autorización, resultado y movimiento canónico) y broker_positions (posición, protección y cierre). Dinero TEXT exacto, UUID/FK, CHECK e índice UNIQUE parcial de posición abierta.

Señales mantienen paper_orders y finalize_in_session, con reserva diaria existente; cierres protectores usan recibos sin fabricar AgentRun, Decision o LLMProposal. El recibo diario se vincula a su orden y no se cuenta dos veces. Se protegen ContextRepository.save_portfolio, finalización y flush ORM sobre carteras administradas; contratos y pruebas previos se conservan para las no administradas. app/db/models.py registra también el guard para llamantes anteriores. No se impide SQL local privilegiado ni introspección Python.

LIVE_PAPER controlado conserva StateRow singleton como única autoridad; otra cartera live usa otra base. Replay mantiene control aislado por cartera. Estado inicial STOPPED, sin arranque automático. Identidad y escenario quedan fijos, sin reinicialización de saldo.

## Política conservada

Fingerprint risk-v1: `e4b2d9c07e301b919560f57fd55491f54722e99d49288c34c1730c50ce2f1c66`. config/risk.json, código/pruebas risk y contratos públicos intactos. Capital 50000, presupuesto 1%, SL 4%, TP 8%, exposición 50%, pérdida diaria 2%, slippage 0.0005; comisión OFFICIAL 0 y SENSITIVITY 0.0005 por lado. Long-only sin shorts, apalancamiento, recompras o fills parciales.

## Ejemplos contables ejecutados

Datos sintéticos controlados, no rentabilidad histórica. Precio de referencia de compra 60000 USDT y salida protectora TP 64832.4 USDT. Todos los importes siguientes proceden de los recibos efectivamente producidos.

| Escenario | BTC | Precio BUY | Comisión BUY | Efectivo tras BUY | Precio SELL | Comisión SELL | PnL realizado | Patrimonio final |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| OFFICIAL | 0.20576 | 60030 | 0 | 37648.2272 | 64799.9838 | 0 | 981.471866688 | 50981.471866688 |
| SENSITIVITY | 0.200897 | 60030 | 6.029923455 | 37934.123166545 | 64799.9838 | 6.5090611727343 | 945.7364508408657 | 50945.7364508408657 |

BUY descuenta bruto más comisión una sola vez; SELL acredita bruto menos comisión. Slippage informativo no vuelve a descontarse. Entrada media excluye comisión; costo económico la conserva. Retorno de posición=PnL/costo económico; retorno de cartera y PnL no realizado se exponen por separado. Valorar no realiza PnL. Las dos reconciliaciones terminan ok=true con efectivo reconstruido exacto y BTC cero. Cadenas completas, identificadores, saldos, niveles y estado diario en [accounting](evidence/paper-014-accounting.json).

## Protección, gaps y bloqueos

Protección se persiste con apertura/costo/recibo en la misma transacción y se recupera desde otra instancia/conexión. Se comprueban posición, entrada, cantidad y política. Observaciones previas o iguales a la apertura se rechazan antes de valorar, sin activar bloqueo nuevo. Para OHLC se exige intervalo completo posterior y ya disponible; igualdad con apertura se rechaza conservadoramente al no admitir una prueba causal intratimestamp. El recibo conserva intervalo y disponibilidad, sin inventar hora exacta del cruce.

OHLC: open cruzado tiene prioridad, gaps usan open; intravela usa nivel protector modelado y SL precede ante ambos extremos. Los tests verifican open 57000, open 66000, ambos niveles y cruce simple. Este fill modelado no garantiza ejecución histórica real. Un gap puede superar presupuesto 1%.

| Observación puntual | Resultado | Motivo/origen | PnL realizado de salida |
| --- | --- | --- | --- |
| 57628.8 | EXECUTED | STOP_LOSS | -499.999762944 |
| 57000 | EXECUTED | STOP_LOSS | -629.31696 |
| 55000 | REJECTED | DAILY_LOSS_LIMIT | 0 |

STOPPED/PAUSED y bloqueo diario impiden también ventas protectoras, sin liquidación automática: puede mantenerse exposición abierta. Exceso de exposición conserva la regla restrictiva aprobada. Evidencia válida bloqueada se conserva como diagnóstico; no se crea otra propuesta ni orden sustitutiva.

Estado diario persistido por identidad/día, referencia inmutable y bloqueo monótono >=2%; recuperarse de precio o reiniciar no lo elimina. Inicialización identifica capital inicial; días posteriores requieren efectivo constante demostrable al cambio de día o precio fresco exactamente a medianoche para posición abierta. Precio posterior no reemplaza referencia ausente. Entrada que activaría bloqueo por sus costos se previene; salida legítima que lo activa por costos se confirma y bloquea después (regresión a precio 55180). No hay excepción de salida durante bloqueo.

## Idempotencia, concurrencia y atomicidad

UUID y huella persistida vinculan tipo SIGNAL/PROTECT/VALUE e input original. Repetición exacta confirmada recupera recibo antes de consultar estado mutable; otro contenido o tipo produce conflicto. Rechazos quedan registrados y no se convierten en ejecución; fallo transaccional no deja recibo y permite reintento. Otra instancia recupera los mismos resultados.

BEGIN IMMEDIATE serializa conexiones independientes. Barreras deterministas prueban BUY idénticos y distintos, dos cierres protectores y venta por señal contra SL/TP: exactamente un movimiento compatible, según orden de confirmación. STOPPED persistido invalida contexto anterior RUNNING. No se atribuye a un STOP posterior reversión del pasado.

Savepoint incluye observación, autorización/recibo, orden/decisión, cartera, posición/protección, día y snapshots. Fallos inyectados en escrituras de ocho tablas de apertura y cuatro de cierre revierten los efectos; también al capturarse dentro de transacción exterior. No se devuelve éxito antes de commit ni se hacen llamadas externas bajo bloqueo. Evidencia [atomicity](evidence/paper-014-atomicity.json), [idempotency](evidence/paper-014-idempotency.json) y [recovery](evidence/paper-014-recovery.json).

Reconciliación reconstruye capital, débitos/créditos, cantidades, costos y PnL con Decimal, verifica autorización, vínculos diarios y posiciones/protecciones, snapshots contra historial disponible y estados diarios. Inconsistencias bloquean sin reparar ni fabricar registros. No se suman recibos y paper_orders dos veces.

## Verificaciones efectivamente ejecutadas

| Comprobación | Resultado |
| --- | --- |
| pytest-full | 1280 passed, 3 warnings in 65.74s (0:01:05) |
| pytest-invalid-env | 1280 passed, 3 warnings in 72.57s (0:01:12) |
| pytest-invalid-prefix | 1280 passed, 3 warnings in 91.83s (0:01:31) |
| pytest-paper-optimized | 79 passed, 2 warnings in 16.12s |
| pytest-risk-optimized | 175 passed, 3 warnings in 1.42s |
| ruff-check | All checks passed! |
| ruff-format | Correcto |
| ruff-script | All checks passed! |
| ruff-script-format | Correcto |
| pip-check | Correcto |
| alembic-upgrade | Correcto |
| alembic-check | Correcto |
| diff-check | Correcto |
| pytest-full-final-after-reconciliation | 1280 passed, 3 warnings in 102.89s (0:01:42) |
| ruff-final-including-example-script | All checks passed; 113 files already formatted |

SQLite integrity_check=ok y foreign_key_check sin violaciones; Alembic check sin operaciones nuevas. Las pruebas cubren vacío a head, upgrade con registro anterior preservado, downgrade temporal y nuevo upgrade. Downgrade elimina evidencia de las tablas nuevas y no es seguro para datos financieros que deban conservarse.

Cinco artefactos LSTM, fixture de paridad, 129 rutas protegidas y doce hashes congelados 011.7 correctos. Tres evaluadores offline 011.7 retornan cero; no se genera inferencia nueva. Suite forecasting histórica incluida en Pytest, sin diagnóstico adicional ni uso de TE. Las advertencias HTTPX/TestClient, serialización de fixtures alteradas Pydantic, pytest bajo -O y CRLF/LF permanecen visibles. Sin renormalización global o cambios de dependencias.

Primera pasada de desarrollo: 1263 pruebas aprobadas; ampliación posterior a 79 pruebas nuevas lleva el total a 1280. Se detectaron y corrigieron durante desarrollo diferencias de representación Decimal con ceros finales y precisión al atravesar risk; los importes no se redondean. La última ampliación de reconciliación se verifica también con las 79 nuevas antes de la entrega. Detalle reproducible en [verification](evidence/paper-014-verification.json).

## Almacenamiento, límites y pendientes

La instrucción vigente de la responsable permite omitir el límite de espacio en esta tarea, sin declarar cumplidos 4 GiB ni cambiar permanentemente ADR-006/AGENTS.md. No se instalaron paquetes, borraron archivos personales o cambiaron ajustes globales. Dependencias, temporales y bases de prueba permanecen en D. La lectura inicial Get-PSDrive no devolvió un valor numérico utilizable: desviación declarada, sin inventar medición inicial. Primera medición fiable antes de verificaciones: {"C:/": 3956436992, "D:/": 297425829888} bytes libres. Después de verificaciones: {"C:/": 3981062144, "D:/": 297291849728}. C sigue por debajo de 4 GiB bajo excepción expresa.

Recuperación soportada mediante nueva conexión/instancia sobre la base temporal aún viva; no se adopta una ruta arbitraria ni una base de una sesión controlada ya destruida. Aislamiento no resiste código Python/SQLite local privilegiado. Frescura operativa ticker, restricciones vigentes MEXC, excepciones de salida bloqueada/PAUSED y prioridad definitiva, referencia real diaria, ciclo, LLM operativo, monitor/scheduler, endpoints, dashboard, evaluación fuera de muestra, fin de replay y Buy & Hold siguen pendientes. Tampoco se acreditan 20 ciclos, nueve escenarios integrales o calificación académica.

## Archivos y Git

HEAD permanece `a06e4790376e411c7d146ae3ff4c8dee82de37dc`, main sin cambios de rama/remotos/credenciales/autoría. backup/before-author-correction intacta en `2baf983f32506e73fb568d701d967190dbba9085`. Sin git add, commit ni push. Inventario de cambios:

- `README.md`
- `backend/app/db/finalization.py`
- `backend/app/db/models.py`
- `backend/app/db/repositories.py`
- `backend/migrations/env.py`
- `docs/academic-rubric.md`
- `docs/architecture.md`
- `docs/data-contracts.md`
- `docs/database-design.md`
- `docs/decisions.md`
- `docs/development-status.md`
- `docs/evaluation-protocol.md`
- `docs/requirements.md`
- `docs/risk-engine.md`
- `docs/risk-policy.md`
- `docs/traceability.md`
- `backend/app/db/financial.py`
- `backend/app/trading/`
- `backend/migrations/versions/b01400000001_controlled_paper_ledger.py`
- `backend/tests/integration/test_paper_boundaries.py`
- `backend/tests/integration/test_paper_broker.py`
- `backend/tests/integration/test_paper_extended.py`
- `backend/tests/paper_fixtures.py`
- `docs/evidence/paper-014-accounting.json`
- `docs/evidence/paper-014-atomicity.json`
- `docs/evidence/paper-014-idempotency.json`
- `docs/evidence/paper-014-protection.json`
- `docs/evidence/paper-014-reconciliation.json`
- `docs/evidence/paper-014-recovery.json`
- `docs/evidence/paper-014-verification.json`
- `docs/paper-014-review.md`
- `docs/paper-broker.md`
- `scripts/paper-014-examples.py`
- `scripts/verify-paper-014.py`

## Entrega de revisión

ZIP solicitado: `D:/GitHub/btc-trading-agent-review-014.zip`. SHA-256 se entrega en `D:/GitHub/btc-trading-agent-review-014.zip.sha256` y en la respuesta final; no se introduce dentro de sí mismo. Inventario con hashes por miembro en docs/evidence/paper-014-package-inventory.json, con exclusión explícita de su propia huella circular. El paquete se coteja por bytes y CRC tras crear este informe, con escaneo de patrones de secretos (no auditoría exhaustiva). Sin .git, .venv, node_modules, cachés, bases generadas, datos operativos, logs completos, .env reales, pesos Ollama, instaladores, ejecutables o temporales. Los ZIP previos se conservan.
