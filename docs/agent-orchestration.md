# Orquestación controlada 015.A

## Consolidación 015.B.3 — ADR-017 aprobada externamente

Se consolida integración operativa de scheduler, monitor, gate, modelos, riesgo/broker, controles y recuperación bajo ADR-017 aprobada externamente. El ciclo real completado mantuvo efectivo y produjo NO_ORDER; monitor real NO_POSITION. Protección y recuperación con posiciones abiertas son evidencia controlada. START ordinario y sus correcciones se validaron offline, sin otro ciclo real. ADR-016 conserva su alcance controlado original.

[Informe de consolidación](agent-015b.3-review.md). Las secciones siguientes conservan antecedentes históricos; sus estados pendientes no sustituyen esta aprobación.


## Continuación 015.B.2

Una preparación activa admite un solo START; otra petición recibe PREPARATION_ACTIVE. STOP/PAUSE siguen libres y el CAS de generación dentro de la transacción impide reactivación antigua. La confirmación requiere sesión aún válida. Los controles no fuerzan otro ciclo para una vela ya procesada. Scheduler 00:05 UTC y monitor 60 s intactos.

[Informe y evidencia](agent-015b.2-review.md). Las secciones siguientes conservan los antecedentes.


## Continuación 015.B.1

Monitor y ciclo comparten preparación de referencia UTC. La espera antes de
00:05 es resultado/evento, sin nuevo AgentStatus ni inferencia. Se comprueba
generación al guardar la referencia; STOP invalida autorizaciones anteriores.
Los defaults de la integración controlada conservan su comportamiento.

[Informe y evidencia vigente](agent-015b.1-review.md).


## 015.B — extensión autorizada para Live Paper

El constructor controlado continúa exigiendo PersistentTestSimulation. LiveRuntime compone otra frontera, con procedencia propia, adaptadores medidos y autorización dentro de la transacción. Los hooks de persistencia/dispatch conservan los defaults anteriores. Scheduler 00:05 UTC y monitor 60 s compartidos, sin ampliar frecuencia. [Diseño](agent-live-paper.md) — [Evidencia](agent-015b-review.md).

## Consolidación 015.A.2 — alcance aprobado

ADR-016 aprobada por la responsable tras revisión independiente satisfactoria de
015.A.1, solo para integración autónoma controlada. Se consolidan orquestador,
scheduler, monitor, generaciones/cancelación lógica, fallos compartidos, recuperación
de procesos propios, riesgo/broker, historial unificado, API autenticada y gateway
controlado. Código/pruebas del ZIP aprobado y evidencia sintética conservados.
015.A queda consolidada; 015.B es la siguiente etapa, pendiente de autorización.

No se aprueban precios reales MEXC, inferencia operativa, activación autónoma real,
base operativa o evaluación histórica. La comprobación previa a una adquisición no
garantiza por sí sola exclusión global entre llamadas simultáneas. Cliente real,
restricciones compartidas y concurrencia de adquisiciones de monitor/ciclo son
pendientes expresos de 015.B. [Lista completa y procedencia](agent-015a.2-review.md).
Las secciones siguientes conservan el historial de diseño y revisiones anteriores;
las referencias históricas a ADR-016 pendiente no sustituyen esta aprobación acotada.

## Corrección 015.A.1 — fallos y ejecuciones

La revisión externa reprodujo tres defectos de integración; se conservan sus
resultados como revisión comunicada y se añaden reproducciones locales del ZIP
015.A. `failures.handle_failure` es ahora común al ciclo y monitor: registra
categoría/código original, compone restricciones del proveedor y comprueba la
generación bajo el mismo BEGIN IMMEDIATE que la eventual pausa y finalización
del intento. Un error contextual antiguo no pausa una generación nueva. Un
418/429 aplicable conserva su restricción entre generaciones y reinicios; una
inconsistencia financiera debe verificarse contra el ledger actual para tener
efecto persistente. No se libera el guard mientras continúa la dependencia.

Antes de cada adquisición, incluida la de reglas, `Controls.market_call` exige
generación/estado compatibles y ausencia de restricción del proveedor. Cooldowns
se normalizan a UTC y se combinan por máximo; review_required es persistente y
no se elimina mediante START o errores posteriores. No hay bypass nuevo ni
reintentos adicionales. Un rechazo financiero ordinario no provoca pausa.

`GET /orders` evoluciona a `HistoryResponse[FinancialExecution]`: una consulta
ordenada de BrokerReceipt con status EXECUTED y lado BUY/SELL incluye señales y
protecciones. Se filtra cartera antes de paginar; no se combina PaperOrder como
segunda fuente. La proyección verifica reconciliación y lee importes persistidos,
sin repetir fórmulas. PaperOrder histórico permanece intacto. Las salidas
protectoras tienen order_id nulo y no generan ciclos LLM ficticios.

[Informe, contrato y evidencia de 015.A.1](agent-015a.1-review.md).
Las secciones siguientes conservan el diseño original de 015.A; esta corrección
prevalece para gestión de fallos y el nuevo historial. ADR-016 sigue pendiente.

Estado: implementación y validación controladas; ADR-016 pendiente de revisión externa.
015.B requiere autorización expresa posterior. No se habilita mercado ni inferencia real.

## Políticas y frontera

`config/agent.json` define `agent-operational-v1`: UTC, ciclo diario a las 00:05,
modelo diario, monitor cada 60 s, ticker recibido hace como máximo 30 s, adquisición
como máximo 10 s, reglas de prueba vigentes por 86400 s, incremento Paper
0.000001 BTC, tres intentos totales de mercado y un ciclo simultáneo por cartera.
La configuración rechaza duplicados, extras, tipos ambiguos y cambios de los
valores aprobados. La versión y huella se persisten junto al control. Los tres
indicadores de activación real son false y su modificación es inválida.

La política financiera `risk-v1` conserva bytes y fingerprint
`e4b2d9c07e301b919560f57fd55491f54722e99d49288c34c1730c50ce2f1c66`.
No se cambian matemáticas, capital, costos, exposición, SL/TP o límites diarios.
Planes y evaluaciones diagnósticas conservan sus indicadores originales.

`PersistentTestSimulation.create()` crea exclusivamente directorios nuevos bajo
`.cache/agent-015a/simulation-<UUID>` en D:. `reopen(UUID)` exige directorio propio,
manifest de procedencia y registro coincidentes, revisión Alembic exacta, integridad
SQLite y claves foráneas válidas. No recibe rutas y no migra una base al reabrir.
Un bloqueo de archivo del sistema mantiene un único proceso propietario; el SO
lo libera tras interrupción. Un UUID o hash no es una credencial. Esta es una
frontera de aplicación, no una defensa contra Python/SQL local privilegiado.
`data/runtime/agent.sqlite3` no se abre ni migra en esta etapa.

## Componentes y dependencias

Los módulos de `backend/app/agent/` separan política, frontera, adaptador de broker,
controles, contexto/gateway, ciclo, scheduler, monitor y recuperación. Las
interfaces controladas de mercado, forecast, LLM y relojes se suministran solo por
ensamblaje interno. No existe fábrica de dependencias reales ni selección desde
HTTP o variables de entorno. Los fixtures de pruebas son explícitamente sintéticos;
no ejecutan LSTM ni Qwen3. La suite histórica conserva sus pruebas de inferencia.

Se reutilizan `recent_window`, `build_snapshot`, `Prediction`, `DecisionContext`,
herramientas de lectura, validación grounded, Risk Engine y PaperBroker. El broker
original y su frontera temporal permanecen intactos. `IntegratedTestBroker`
amplía por herencia la comprobación transaccional sin duplicar contabilidad.

## Flujo y propiedad de reservas

1. Comprobar RUNNING, generación, disponibilidad, reconciliación y exposición.
2. Adquirir datos controlados fuera de transacciones; exigir Última ventana de
   21 velas cerradas continuas y snapshot idéntico al calculado por market.
3. Reservar una única `AgentRun` mediante `RunRepository.reserve`, con cartera,
   sesión, fecha y modo. Los índices existentes impiden dos reservas activas y
   dos ciclos completados por vela; el broker consume esa misma reserva.
4. Validar y persistir predicción con contrato/model_version congelados. La
   evidencia indica explícitamente que la predicción suministrada es sintética.
5. Construir `DecisionContext` inmutable, con mercado, cartera y referencia.
6. Preparar contexto opaco con expiración de 180 s, reserva y generación. La
   única puerta LLM comprueba consumo y concurrencia. Validar propuesta contra
   herramientas obtenidas por el ejecutor controlado, sin inventar trazas.
7. Revalidar generación y firma material de cartera/protección. Obtener un ticker
   nuevo después de la propuesta para BUY/SELL y HOLD_POSITION; HOLD_CASH sin BTC
   no necesita cotización. El adaptador exige recepción estrictamente posterior;
   rechaza conservadoramente igualdad de tiempos. El broker antiguo conserva
   su mecanismo aprobado de fases para igualdad causal.
8. Ejecutar riesgo/broker en BEGIN IMMEDIATE con savepoint, sin llamadas externas.
   Comprobar nuevamente generación, RUNNING, identidad, posición, reglas, duración
   y frescura. Repetir frescura antes de devolver al commit; expiración revierte
   los movimientos. El broker comprueba costos, límites e idempotencia existentes.
9. Persistir resultado y evidencia. HOLD produce NO_ORDER sin PaperOrder. Un rechazo
   financiero normal conserva su resultado y no causa pausa de infraestructura.

El vínculo a predicción está en evidencia del run; el contrato original del broker
conserva `prediction_id` nulo en su decisión. La reconstrucción une el mismo run_id,
contexto, predicción, herramientas, propuesta, validación, recibo y orden. No se
reescribe la propuesta para representar una salida protectora.

## Controles y cancelación

El estado de autoridad sigue siendo `agent_state`; la tabla nueva no duplica status.
`agent_controls` añade generación, huella operativa, cooldown y error de recuperación.
Start/Pause/Stop son idempotentes. Start no crea cartera, resetea saldo ni desbloquea
riesgo. Pause/Stop incrementan generación cuando cambian estado. Una recuperación
incrementa generación incluso si ya estaba STOPPED. No se espera a LLM para confirmar
control: no hay un mutex de ciclo retenido por el endpoint administrativo.

El permiso se comprueba dentro de la misma transacción del movimiento. STOP antes
del commit financiero invalida trabajo previo, incluso tras START posterior. Si el
commit financiero ocurrió primero, STOP conserva ese movimiento. La firma material
incluye efectivo, BTC, entrada, posición y protección; una simple valoración no la
invalida. Concurrencia local conserva el guard hasta que el trabajo efectivamente
retorna; no se afirma que cancelar un Future termine una inferencia.

## Scheduler y monitor

Scheduler usa Event/Thread de biblioteca estándar, espera cancelable hasta 00:05 UTC
y comprobación al iniciar/reanudar. Solo toma la Última vela válida; no reproduce
velas perdidas. STOPPED/PAUSED no disparan decisiones. La reserva persistente,
no el indicador local del día, impide duplicados. Tras fallo conservador se pausa;
reanudar requiere control autenticado. No hay polling ocupado ni frecuencia menor
al día para inflar ciclos académicos.

Monitor usa una espera cancelable de 60 s y guard independiente. Nunca llama al
modelo o al LLM. STOPPED no adquiere cotizaciones. PAUSED permite valoración y
registro de detección diagnóstica sin órdenes. RUNNING usa protección persistida,
observación posterior a apertura, nueva valoración y riesgo real. Bloqueo diario o
exposición excesiva impiden incluso una venta protectora; queda registrado el
motivo. Una protección concurrente puede invalidar el contexto de una señal; como
máximo una cierra la posición. No se utilizan extremos OHLC para fills Live Paper.
Estas restricciones pueden mantener posiciones expuestas. 1%/2% no garantizan
pérdidas máximas, liquidez ni fills reales.

## Referencia UTC y recuperación

La referencia diaria existente nunca se reinicializa ni desbloquea. Si falta, el
adaptador reconstruye efectivo y BTC anteriores a medianoche desde recibos
reconciliados; con BTC requiere el cierre anterior persistido. No usa cantidad
actual si hubo movimientos posteriores. Una referencia ausente con movimientos
exactamente en medianoche se bloquea por orden causal no verificado; no se inventa
su secuencia. El cierre es convención de valoración, no precio de ejecución.

Startup explícito verifica procedencia/revisión al reabrir y fuerza STOPPED con
generación nueva antes de reconciliar. Conserva recibos, posición, protección,
referencias, escenarios de costos y bloqueos; cancela reservas IN_PROGRESS sin
movimiento confirmado. Los recibos confirmados mandan sobre intentos interrumpidos.
Una inconsistencia persiste error e impide Start; no se corrige saldo ni historial.
Las fases antiguas carecen de permiso vigente y las reservas canceladas no pueden
reutilizarse. Las pruebas usan procesos Python A/B diferentes, incluyendo salida
abrupta con transacción no confirmada.

## Errores y evidencia

MarketError/LLMError se clasifican con sus EventCode existentes; el resto emplea
códigos internos sanitizados. No se guardan mensajes externos ni inputs de errores
Pydantic. Un fallo de disponibilidad/contrato pausa; no hay fallback LSTM ni reparación
inventada del JSON. No se agregan reintentos al cliente MEXC: su máximo sigue siendo
tres por solicitud lógica. 429 conserva cooldown recibido y 418 exige revisión
persistente; no se recrea el cliente para saltar límites. Falta de duración o
procedencia verificable bloquea, sin certificar frescura operativa.

`agent_evidence` registra etapa, generación, tiempo UTC, run_id y payload sanitizado.
No incluye thinking, credenciales, cookies ni headers. Herramientas observadas del
ejecutor fixture no son inferencia de Qwen3. Las latencias son del reloj controlado,
no mediciones de modelos reales. Las pruebas y ejemplos se documentan en
[el informe](agent-015a-review.md) y `docs/evidence/agent-015a-*.json`.

## API y seguridad

Con AUTH_ENABLED=false la nueva frontera responde 503 y no inicia agente. Con auth
y sin instancia interna autorizada, las rutas responden indisponibilidad después
de autenticar; no fabrican saldos o propuestas. Health conserva su contrato.

| Ruta /api/v1 | Método | Credencial y alcance |
| --- | --- | --- |
| agent/status | GET | Sesión administrativa, control de contexto vinculado |
| agent/start, agent/pause, agent/stop | POST | Sesión + CSRF + Origin, JSON vacío estricto |
| market/snapshot, portfolio | GET | Sesión, contexto backend; 404 snapshot ausente |
| decisions, orders, equity, events | GET | Sesión, limit 1..100, offset 0..10000 |
| llm/propose | POST | X-API-Key independiente, context_id backend pendiente |

Los históricos usan filtro de cartera obligatorio y orden determinista con UUID.
No se aceptan filtros ajenos; query repetida o extra se rechaza. Dinero se devuelve
como cadenas exactas. No hay endpoints BUY/SELL ni riesgo/rutas/prompts libres.
SensitiveBoundary autentica antes de recibir cuerpos; mantiene Host, Origin, CSRF,
4096 bytes reales, duplicados JSON, rate limit del gateway y no renovación tras
rechazo. OpenAPI declara credenciales y cuerpos de las rutas nuevas; Swagger/ReDoc
siguen cerrados con auth. El gateway solo propone: verifica reserva, sesión/cartera,
generación, caducidad y consumo; no llama al broker. Comparte la puerta de concurrencia
del ciclo. El diagnóstico aprobado sigue independiente y sin cambios a sus fuentes.

## Lifespan y cierre

Importar la app no crea tareas ni conexiones financieras. La inyección interna
controlada permite startup/recovery y, opcionalmente, hilos de prueba propios.
Shutdown confirma STOPPED e invalida generación, solicita parada y espera acotadamente.
Si queda trabajo vivo se informa error explícito; no se afirma haber terminado una
inferencia ni se libera ficticiamente su guard. No se matan procesos ajenos. Un nuevo
lifespan recupera STOPPED; no reactiva RUNNING automáticamente.

## Límites y siguientes etapas

015.B sigue pendiente: reglas actuales MEXC/incremento, tiempos y frescura reales,
carga LSTM, inferencia Qwen3/digest/perfil CPU, guardias RAM, validación integral real
del gateway, referencia diaria real, autorización Paper con datos públicos, base
operativa, ciclo/reinicio/monitor/controles reales. No basta cambiar una etiqueta o
flag: se requiere implementar, verificar y aprobar otra frontera.

No se inicia dashboard, evaluación TE, backtesting, Buy & Hold, liquidación final,
protección OHLC del día de apertura, excepciones de salidas durante bloqueos,
20 ciclos académicos válidos ni demostración 018. Las pruebas sintéticas no acreditan
rentabilidad, puntos académicos o integración con dependencias reales.
