# Consolidación 015.B.3 — ADR-017 aprobada externamente

## Aprobación y alcance

La responsable aprueba expresamente ADR-017 en Prompt 015.B.3 tras revisión
independiente satisfactoria del ZIP 015.B.2, SHA-256
`f6f60e5132a914d91d5b9fde2446f30d2327730bd94bcfc648ceeea2dbe6647c`.
Se consolida la integración operativa Live Paper: MEXC público BTCUSDT Spot,
reglas/ticker, evidencia por solicitud, cliente compartido y 418/429, coherencia
temporal, ensemble LSTM original, Qwen3 congelado, herramientas de solo lectura,
ProposalGate/LLMService, riesgo/Paper Broker, historial unificado, scheduler,
monitor, controles/generaciones, recuperación persistente y API autenticada.
**Solo ejecución virtual. No autoriza dinero real ni completa el proyecto.**

Los indicadores diagnósticos históricos no cambian. La autoridad Live Paper
procede de la composición específica y sus verificaciones, no de alterar esos
indicadores. ADR-014, ADR-015 y ADR-016 conservan sus alcances originales.

Se autoriza en esta consolidación solo documentación, evidencia sanitizada,
verificaciones offline y un único commit local de 015.B/B.1/B.2/B.3. No se modifica
código, pruebas, scripts funcionales, configuraciones, frontend, dependencias,
modelos, prompts, evaluadores o migraciones. No se consulta MEXC/Ollama, ejecutan
inferencias nuevas, inicia servicios, repite el ciclo real o abre LiveDatabase.

## Revisión independiente comunicada

515 miembros, CRC y hashes correctos; respecto a 015.B.1: 477 idénticos, 25
modificados, 13 nuevos y ninguno eliminado. Las 129 rutas protegidas coinciden con
011.7; 12 hashes congelados, cinco originales LSTM y tres políticas correctos.

Linux, Python 3.13.5, scikit-learn 1.8.0:

| Bloque | Resultado independiente |
|---|---|
| Mercado, reloj, adquisición, correlación, launcher, UTC/posiciones y preparación | 101 passed in 68.42s |
| Mismo bloque con -O | 101 passed, 1 warning in 71.50s |
| Paper Broker y riesgo | 323 passed, 1 warning in 17.82s |

424 pruebas distintas, sin sumar la repetición con -O. No se modificó código ni
inyectó resolución histórica Windows con fixture externo. La suite completa de
1661 no fue ejecutada independientemente. Los 1661×3 y bloques completos de -O
de 015.B.2 son oficiales Windows. El revisor no inspeccionó la base privada ni
realizó conexiones nuevas MEXC/Ollama. No se amplían estas afirmaciones.

## Cinco correcciones aprobadas

1. Intervalo completo de desfase dentro de ±1 s, tres muestras iniciales.
2. Preparación de referencia UTC compartida por scheduler y monitor.
3. Recibos individuales que correlacionan solicitud, respuesta y metadatos.
4. UTC acotada por lecturas monotónicas, recepción separada de procesamiento,
   límite exitoso de 10 s conservado y procedencia histórica explícita.
5. START ordinario renueva preparación, permite reanudar PAUSED y controla
   caducidad, concurrencia, sesión y cancelación por generación.

No se aumentó tolerancia, relajó frescura, cambió estrategia o repitió el ciclo.

## Ciclo real conservado y límites

1 diciembre 2026; vela 2026-11-30, objetivo 2026-12-01. Cierre 59607.11 USDT,
SMA20 62981.686, ensemble 0.000647989145363681 (+0.0647989145363681%), LSTM 7 ms.
Referencia y Qwen3 auténtico: HOLD_CASH. Resultado NO_ORDER, riesgo
NOT_APPLICABLE, ciclo COMPLETED en unos 45.58 s. No es rechazo financiero, fallo,
evidencia de superioridad del LLM ni promesa de rentabilidad.

Herramientas observadas: get_market_snapshot, get_portfolio_state y
get_reference_signal. Gateway por invocación interna de ProposalGate/LLMService;
no se afirma solicitud HTTP al gateway. Primer ciclo mediante FastAPI HTTP
loopback; recuperación en otro Python con TestClient, sin segundo servidor TCP.

Cartera sin BTC y monitor real NO_POSITION. No hubo salida protectora con
cotizaciones reales. Ventas protectoras y recuperación con posiciones abiertas
son pruebas controladas. START corregido se comprobó offline, sin un segundo
ciclo real posterior. [Evidencia original intacta](agent-015b.1-review.md).

## Congelados

| Política | Fingerprint |
|---|---|
| risk.json | e4b2d9c07e301b919560f57fd55491f54722e99d49288c34c1730c50ce2f1c66 |
| agent.json | 04c7311d50fbf8361dc23371f3b804f688c36f520893bb1c924887ed52544789 |
| agent-clock-v1.json | cfd4f5ae01eb4707702d95f7dbf917e3f09d65ece4abe4e10b68644e49f920f7 |

agent-live-paper-v1.json permanece intacta. Qwen3:
`qwen3:4b-instruct-2507-q4_K_M`, digest
`0edcdef34593eac1aa2be9c7d06c432dcf81945adca5eca2f27662c18f168ba0`;
perfil llm-qwen3-4b-2048-grounded-v1: CPU, contexto 2048, salida 512,
temperatura 0, presupuesto 180 s, concurrencia 1, entrada RAM 4.75 GiB,
suelo 1.5 GiB y C mínimo 4 GiB. Sin cambios de pesos, parámetros o prompts.

Se conservan también ticker 30 s, reglas 86400 s, scheduler 00:05 UTC, monitor
60 s, PAUSED/STOPPED sin órdenes y reinicio en STOPPED.

## Línea base administrativa para la futura 016

GET /api/v1/agent/status; POST /api/v1/agent/start, /agent/pause, /agent/stop;
GET /api/v1/market/snapshot, /portfolio, /decisions, /orders, /equity, /events.
Body administrativo `{}`. ControlResponse: status/generation. START prepara cuando
corresponde; dependency_status contiene ready, preparing, market_ready_at,
models_verified y last_failure. Disponibilidad registrada no garantiza continuidad
posterior ni autoriza órdenes. 503 PREPARATION_ACTIVE/CONTROL_INVALIDATED o por
dependencias/recursos/restricciones; 401 ADMIN_SESSION_INVALIDATED. Se conservan
autenticación y perímetro. Sin endpoints nuevos, ampliación Vite o gateway en React.

## Cartera y recursos

Portfolio a111f559-46b3-4f8f-9e52-44f30a3a44e4; sesión
16f8f862-b41a-4a99-a051-0460641d24f7. STOPPED, LIVE_PAPER/LLM_AGENT/OFFICIAL,
capital/cash/equity 50000 USDT virtuales, BTC 0. Una predicción, decisión, ciclo
COMPLETED y recibo NO_ORDER; cero órdenes.

SHA inicial de SQLite:
`f41cbd0c85b44cc01d63455b4decb9f9c08aa2afb7de2b78c06e5b7765777289`.
Solo lectura, integridad OK y FK sin errores. Sin incluir su archivo en Git.
[Medición inicial](evidence/agent-015b.3-initial.json): C 5304147968 bytes libres,
D 292747214848, RAM 5799559168. Mínimo obligatorio C 4294967296.

## Roadmap y pendientes académicos

015.A consolidada; 015.B aprobada externamente y consolidada. 015 se considera
completada al materializar el único commit local autorizado de esta consolidación.
016 es la siguiente etapa, pendiente de autorización; no se inicia aquí.

Siguen pendientes TE, comparación LSTM_REFERENCE/LLM_AGENT/BUY_AND_HOLD,
OFFICIAL/SENSITIVITY, valoración o liquidación final, protección OHLC en día de
apertura, excepciones protectoras durante bloqueos, métricas comparativas,
20 ciclos válidos, nueve escenarios integrales y entrega final. Sin puntos
asignados, backtesting o fixtures contabilizados como ciclos reales.

## Verificación y commit

Verificación oficial offline con Python 3.12.10: full **1661 passed**, Live Paper
-O **147**, agente -O **165**, API/seguridad -O **188**, Paper Broker -O **148**,
riesgo -O **175**. Los bloques se superponen y no se suman. Se conservan los
warnings conocidos de Pydantic y de optimización de pytest.

Ruff check y format --check conformes en backend y diez scripts pertinentes;
pip check conforme. Alembic upgrade head y check en SQLite temporal conformes;
integrity_check OK y foreign_key_check vacío. Cinco hashes LSTM, fixture de
paridad, tres fingerprints, 129 rutas protegidas, 12 hashes congelados y tres
evaluadores offline 011.7 conformes. Fuentes sin modificación durante pruebas.
[Resultados completos](evidence/agent-015b.3-verification-20261201T230417.json).

La reproducción desde el índice pasó usando la utilidad existente 011.8, sin
inferencia nueva: checkout aislado, 129 rutas exactas, modelos, paridad,
referencias históricas, evaluadores e inventario de secretos conformes.
[Certificación del índice candidato](evidence/agent-015b.3-index.json).
La comprobación final del índice se conserva además en .cache/agent-015b3.

El chequeo cached con cr-at-eol señaló exclusivamente una línea vacía final ya
presente en docs/agent-015b.2-review.md:264. Se conserva el informe histórico;
se verifica sin esa excepción el resto del índice y se excluye blank-at-eof
únicamente para esa ruta. No hay renormalización global: Git aplica sus atributos
LF existentes al texto preparado; las 129 rutas protegidas conservan bytes exactos.
El código, pruebas, scripts, configuraciones, frontend y evidencia histórica del
directorio de trabajo siguen idénticos byte a byte al ZIP aprobado.

SHA final de cartera idéntico al inicial:
`f41cbd0c85b44cc01d63455b4decb9f9c08aa2afb7de2b78c06e5b7765777289`.
Identidades, saldo, cantidades, estado STOPPED y conteos intactos; SQLite solo
se abrió en modo lectura. Recursos finales antes del commit: C
**5296566272** bytes, D **292524384256**, RAM disponible
**5979324416**. C supera 4 GiB.

[Evidencia final y lista explícita de los 125 archivos del commit](evidence/agent-015b.3-final.json).
Incluye exclusivamente los cambios aprobados de 015.B/B.1/B.2, la consolidación
documental B.3 y sus evidencias; excluye SQLite privada, secretos, cachés,
dependencias, temporales y archivos de modelos descargados.

Mensaje autorizado: `feat(agent): enable verified live paper trading`. Un solo
commit local, sin push ni cambios de autoría, historia, remotos o ramas. La identidad
final del commit se entrega en la respuesta y puede comprobarse con Git; no se
inserta su propio hash dentro del contenido que ese mismo commit identifica.
No se crea otro ZIP: el código y las pruebas conservan los bytes aprobados.
