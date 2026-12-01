# Consolidación Prompt 014.2 — Paper Broker v1

**Excepción de formato expresamente autorizada.** El chequeo del índice detectó
40 espacios finales preexistentes en SQL estático de la migración congelada
b01400000001. Se detuvo el commit y se informó. La responsable respondió «sí»
a conservar sus bytes y completar el commit con excepción solo para esos 40
hallazgos. Se conserva el resultado original del chequeo (salida 2); se exige
correspondencia exacta con las líneas aprobadas y cero hallazgos adicionales.
No se modifica código ni se desactiva globalmente el control de whitespace.

La responsable **aprueba ADR-015 exclusivamente para simulación financiera
controlada en carteras y bases aisladas**, tras revisión independiente satisfactoria
de 014.1. Se consolida 014 sin cambios funcionales. No se autoriza mercado o LLM
operativo ni ejecución autónoma. **015 es la siguiente etapa, pendiente de autorización.**

## Procedencia de la aprobación

ZIP aprobado: `D:/GitHub/btc-trading-agent-review-014.1.zip`.
SHA-256 `e3de753eebaf8fc7c3bd7f97bb7edab7fd8230d10df14c1849cdb8c584cca95b`.
La revisión independiente comunicada verificó 365 archivos, CRC y SHA correctos;
frente a 014: 335 iguales, 14 modificados, 16 nuevos, sin eliminaciones.

Sus ejecuciones fueron 323 pruebas combinadas (148 broker + 175 riesgo) en
18.26 s y 323 bajo Python -O en 17.85 s. Cinco artefactos LSTM, doce archivos
011.7, 129 rutas y configuración/código/tests de riesgo intactos. Su regresión
general excedió el tiempo disponible y no se completó. Estos son resultados
externos comunicados por la responsable, no ejecuciones nuevas de Codex.

Las tres suites completas anteriores de 1349 son de Codex Windows en 014.1;
su evidencia se conserva. Las verificaciones locales nuevas de esta consolidación
se distinguen en la tabla posterior. Al iniciar se comprobó que los 365 archivos
locales coincidían byte por byte con el ZIP aprobado, sin cambios staged y con
main/HEAD esperados. La pestaña git-rebase-todo del IDE no correspondía a un
rebase activo y no se usó para autorizar cambios de historia.

## Correcciones y garantías consolidadas

- Referencia: predicted_return > 0.0005 y close > sma20, ambas estrictas. Acción
  derivada de posición persistida; contradicción produce REFERENCE_ACTION_MISMATCH.
  El LLM puede discrepar legítimamente y la referencia no fabrica respuestas LLM.
- Causalidad: quote anterior a decisión no ejecuta; igualdad requiere fases
  backend persistidas y verificables. Estado o valoración posterior invalida
  fases pendientes. Se conservan relojes real/simulado separados y generated_at.
- HOLD: HOLD_CASH/HOLD_POSITION válidos producen NO_ORDER/NOT_APPLICABLE, sin
  authorized_quantity, PaperOrder, movimiento o PnL realizado. Persistencia,
  idempotencia y reconciliación verificadas, sin transformar HOLD en salida protectora.
- Protección: Live Paper controlado usa puntos; OHLC solo replay controlado.
  Cursor persistente evita intervalos reutilizados y fills retrospectivos.
  SL primero y apertura/gaps conservados; no se inventa timestamp intravela ni
  se introducen excepciones de venta durante bloqueos.

Se aprueban contabilidad Decimal, compras/ventas de prueba, autorización interna
restringida, protección/bloqueo diario, causalidad, NO_ORDER, persistencia,
idempotencia, atomicidad y reconciliación exclusivamente dentro de esa frontera.
Se mantienen `diagnostic_only=true`, `operational_authorization=false` y
`authorized=false` en detecciones. Un plan diagnóstico no es credencial operativa.
No se habilita ejecución con datos reales de mercado, aunque sea Paper.

## Persistencia y recuperación

Seis tablas aprobadas: broker_accounts, broker_daily, broker_receipts,
broker_positions, broker_clocks y broker_signal_phases. Cadena de migraciones
**e958db89272a → b01400000001 → b01410000001**, todas byte por byte intactas.

Se consolidan BEGIN IMMEDIATE, savepoints, revalidación transaccional, atomicidad,
idempotencia persistente y reconciliación exacta; posiciones abiertas/cerradas,
protección y bloqueo diarios persistidos; separación de órdenes diarias y eventos
protectores, con un solo movimiento canónico sin doble contabilización.
Política y escenario permanecen inmutables por cartera.

La recuperación comprobada utiliza nuevas conexiones e instancias durante la
vida del contexto aislado. **No se declara recuperación operativa integral tras
reinicio de FastAPI o del proceso.** Esa integración persistente sigue pendiente
de 015. No se modifica ni migra la base operativa de la responsable.

## Política y resultados financieros conservados

config/risk.json conserva sus bytes y el fingerprint aprobado:
`e4b2d9c07e301b919560f57fd55491f54722e99d49288c34c1730c50ce2f1c66`.
Sin cambios a capital 50000 USDT, presupuesto 1%, SL 4%, TP 8%, exposición 50%,
pérdida diaria 2%, slippage adverso 0.05%, comisión OFFICIAL 0% y SENSITIVITY 0.05%.
Long-only, sin apalancamiento, recompras o fills parciales; STOPPED inicial.

| Importe sintético | OFFICIAL | SENSITIVITY |
| --- | --- | --- |
| Cantidad BTC | 0.205760 | 0.200897 |
| Débito de compra | 12351.7728 | 12065.876833455 |
| Comisión de entrada | 0 | 6.029923455 |
| Efectivo posterior | 37648.2272 | 37934.123166545 |
| Patrimonio posterior | 49993.8272 | 49987.943166545 |
| PnL al TP | 981.471866688 | 945.7364508408657 |
| Patrimonio final al TP | 50981.471866688 | 50945.7364508408657 |

Se conservan evidencias originales y expectativas de pruebas, sin regenerar los
ejemplos ni presentarlos como rentabilidad histórica. No hay entrenamiento,
reajuste, TE, backtesting o inferencia operativa nueva.

## Verificaciones locales nuevas de 014.2

| Comprobación | Resultado efectivamente obtenido |
| --- | --- |
| Pytest completo, Python 3.12.10 | 1349 aprobadas, 0 fallos; 68.79 s |
| Paper Broker bajo Python -O | 148 aprobadas, 0 fallos; 19.88 s |
| Riesgo bajo Python -O | 175 aprobadas, 0 fallos; 0.90 s |
| Ruff check / format --check, backend y cuatro scripts Paper | Correctos |
| pip check | Sin dependencias rotas |
| Alembic upgrade en SQLite temporal | Head b01410000001, correcto |
| Alembic check | Sin operaciones nuevas |
| SQLite integrity_check / foreign_key_check | ok / sin violaciones |
| Cinco artefactos LSTM y fixture de paridad | Hashes correctos, fixture intacta |
| Fingerprint y archivo de política | Correctos, bytes intactos |
| 129 rutas protegidas / doce hashes 011.7 | Todos intactos |
| Tres evaluadores offline 011.7 | Retorno cero en los tres |
| git diff --check con cr-at-eol | Correcto, avisos de fin de línea conservados |
| git diff --cached --check con cr-at-eol | Salida 2: exactamente 40 espacios finales preexistentes, con excepción expresa; resto del índice sin hallazgos |

Detalle en [evidencia 014.2](evidence/paper-014.2-verification.json). La suite
incluye pruebas congeladas de forecasting; no se ejecuta un diagnóstico adicional
de inferencia ni pronóstico operativo. No hubo instalaciones, MEXC, Ollama,
servicios nuevos o llamadas externas. Se conservan advertencias HTTPX/TestClient,
Pydantic en fixtures alteradas, pytest con -O y CRLF/LF de Git, sin ocultarlas.

Solo once documentos de los 365 miembros cambian en 014.2: README, paper-broker,
architecture, database-design, data-contracts, decisions, development-status,
requirements, traceability, evaluation-protocol y academic-rubric. Los otros
354 archivos originales, incluido todo código/test funcional, ORM/repositorios,
tres migraciones y evidencia histórica, conservan sus bytes. Se crean únicamente
este informe y dos evidencias sanitizadas de verificación/índice.

## Pendientes que esta aprobación no resuelve

Para 015: frescura operativa del ticker, restricciones vigentes MEXC, referencia
diaria verificable, excepciones de salida durante bloqueo, tratamiento definitivo
de PAUSED y prioridad operativa de protección; recuperación de base persistente
después de reiniciar proceso; integración segura LSTM/Qwen3/riesgo/broker,
scheduler, monitor protector cada 60 s y endpoints autenticados.

Para 017: el broker exige conservadoramente posición anterior al inicio del
intervalo OHLC. Debe definirse una convención causal verificable que permita
protección durante el mismo día de apertura t+1, sin futuro ni extremos previos
a la entrada. Evaluación financiera independiente, Buy & Hold y convención de
valoración/liquidación final siguen pendientes. No se implementan en 014.2.

No se habilitan ciclo autónomo, ejecución operativa, monitor, endpoints o dashboard.
Las pruebas y operaciones sintéticas no acreditan 20 ciclos autónomos, nueve
escenarios integrales, puntos o calificación académica. La frontera tampoco
protege frente a código Python/SQL local privilegiado.

## Almacenamiento y excepción expresa

Medición antes de autorización: C 3975532544 bytes y D 297137602560 libres.
C estaba por debajo del mínimo permanente 4294967296 bytes (4 GiB). Se detuvo
la tarea y se pidió excepción puntual para 014.2, incluidas verificaciones y
commit local; la responsable respondió «sí». La excepción no cambia AGENTS.md
ni ADR-006 ni se generaliza a etapas futuras.

Primera medición tras autorización: C 3973836800 y D 297137602560 bytes libres.
Al finalizar comprobaciones: C 3970793472 y D 297093124096. Se mide otra vez
antes de preparar/confirmar el commit y se registra en la evidencia del índice.
C no se presenta como cumpliendo 4 GiB. Temporales/cachés/SQLite de pruebas en D,
sin instalar dependencias, borrar archivos personales o cambiar ajustes globales.

## Índice y commit local autorizado

Se prepara exclusivamente el trabajo autorizado de 014, 014.1 y 014.2: 60 rutas
explícitas, sin `git add .`. El inventario completo queda en
[evidencia de índice](evidence/paper-014.2-index.json). Incluye código/persistencia
y tests Paper aprobados, documentación y evidencia correspondiente de las tres
etapas, así como los cuatro scripts diagnósticos ya revisados. No incluye cambios
de otras etapas, secretos, bases generadas, cachés, entornos o archivos operativos.

Antes del commit se inspeccionan cached diff --check/stat/name-only, integridad
del código aprobado, 129 rutas, doce hashes 011.7, artefactos/fixture/política,
inventario de secretos y reproducibilidad de los tres evaluadores desde una copia
del índice. Los bytes del working tree se cotejan con ZIP 014.1; Git aplica solo
los atributos de texto existentes al índice. Diferencias CRLF→LF, si las hay,
se identifican explícitamente y se comprueba que no cambian contenido; no se
renormalizan archivos ni se alteran atributos globales o locales.

HEAD inicial esperado: a06e4790376e411c7d146ae3ff4c8dee82de37dc, rama main.
backup/before-author-correction permanece en
2baf983f32506e73fb568d701d967190dbba9085, sin modificar/eliminar/publicar.
No se cambia autoría, credenciales, remotos, ramas o historia previa.

Mensaje autorizado para un único commit local:
`feat(trading): add transactional paper broker and risk persistence`.
El hash real se comunica después de crearlo; no se introduce un hash de commit
dentro de su propio contenido. El informe y evidencia se preparan antes del commit.
Tras confirmar se comprueba main, árbol limpio y rama de respaldo intacta.
**Sin push. No se comienza Prompt 015.** No se genera ZIP nuevo: el código y tests
siguen siendo los del ZIP 014.1 aprobado, cuyo archivo se conserva intacto.

La comprobación desde el índice sí completó la copia aislada y los tres evaluadores
offline (salida cero), 129 rutas, doce hashes 011.7, cinco LSTM/fixture, 180
referencias históricas y 24 vínculos de fuente/rúbrica, sin patrones de secretos.
El bloqueo quedó limitado al whitespace ya existente en el SQL congelado y fue
resuelto mediante autorización expresa de la responsable. La excepción coteja
archivo y las 40 líneas exactas, conservando el diagnóstico completo y los bytes
del ZIP 014.1. El chequeo adicional del resto del índice exige salida cero.
No se aplicó una excepción por cuenta del agente ni se alteró código para ocultar
el fallo. El inventario final de 60 rutas y la evidencia del índice registran
esta excepción junto con la excepción independiente de almacenamiento.
