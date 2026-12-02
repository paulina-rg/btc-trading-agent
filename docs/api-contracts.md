# Diseño de API — Prompt 007

## Consolidación 016.2 — Contratos de dashboard aprobados (ADR-018)

Contratos inspeccionados en api/routes/dashboard.py, dashboard/contracts.py y Page:

| Ruta GET | Parámetros y contrato real |
| --- | --- |
| /api/v1/dashboard | Sin query; Dashboard con identidad, estado/generación, cartera/políticas/riesgo, ciclos separados, decisión/predicción vinculadas, observación, hasta 60 velas y 100 valoraciones |
| /api/v1/dashboard/decisions/{decision_id} | UUID, sin query; DecisionDetail filtrado por cartera; ausente/ajeno 404 |
| /api/v1/dashboard/history/{resource} | decisions/orders/equity/events; limit entero ASCII 1–100, default 50; offset 0–10000, default 0; sin claves extra o repetidas; envolturas históricas tipadas |

Las tres rutas exigen autenticación antes de parámetros y vigencia al finalizar,
conservan las rutas originales, dinero string/UTC y no renuevan inactividad. Events omite
payloads internos. Son proyecciones de solo lectura, sin inferencias o mercado. Polling
pasivo 5 s/2 s observado, suspendido en oculto y sin solapar consultas periódicas.
La ruta concreta usa decision_id aunque el identificador genérico se denote {id}.
ControlResponse y POST administrativos `{}` no cambian. No hay ordenamiento global
certificado de peticiones todavía no admitidas, ni confirmación de POST perdido por GET.

[Informe de consolidación](dashboard-016.2-review.md). Las entradas siguientes conservan antecedentes históricos; sus estados pendientes no sustituyen esta aprobación.


## 016.1 — Correlación cliente sin cambios HTTP

Se conservan rutas, cuerpos `{}`, ControlResponse status/generation y garantías del
servidor de 016. La identidad y secuencia son metadatos locales capturados antes del
fetch; no se agregan parámetros, headers de autoridad o endpoints. Una generación
mayor informa observación, no prueba el resultado de un POST posterior perdido.
La reconciliación revalida auth/session y lee agent/status; requiere correlación vigente,
generación compatible, preparación explícitamente inactiva y ausencia de solicitudes
anteriores aún pendientes. Falta de preparing no equivale a false. START perdido se
mantiene conservadoramente incierto hasta STOP confirmado. STOP manual no espera una
lectura fallida; ningún POST se reintenta automáticamente. Polling /dashboard continúa
pasivo, 5 s/2 s, sin keepalive. [Detalles y límites](dashboard-016.1-review.md).


## 016 — Proyección autenticada de lectura pasiva

GET /api/v1/dashboard y GET /api/v1/dashboard/decisions/{decision_id}, sin query, agregan lectura consistente y detalle por cartera. GET /api/v1/dashboard/history/{resource} conserva paginación acotada y orden cronológico con lecturas pasivas; events excluye payloads internos. Exigen cookie válida antes de parámetros y revalidan al finalizar; no renuevan actividad. Los contratos históricos, body {} de controles y paginación limit 1–100 / offset 0–10000 permanecen intactos. prediction_link identifica FK o CONTEXT_PREPARED del run exacto; nunca la última predicción global. Decimal permanece string. [Contrato y justificación](dashboard.md).


## Consolidación 015.B.3 — ADR-017 aprobada externamente

Línea base aprobada para futura 016: GET /api/v1/agent/status; POST /api/v1/agent/start, /agent/pause, /agent/stop; GET /api/v1/market/snapshot, /portfolio, /decisions, /orders, /equity, /events. Body administrativo {} y ControlResponse status/generation. START prepara cuando corresponde. dependency_status incluye ready, preparing, market_ready_at, models_verified, last_failure. 503 PREPARATION_ACTIVE, CONTROL_INVALIDATED o indisponibilidad/restricciones; 401 ADMIN_SESSION_INVALIDATED. Disponibilidad registrada no garantiza continuidad. Sin nuevos endpoints, proxy Vite ampliado o gateway en React.

[Informe de consolidación](agent-015b.3-review.md). Las secciones siguientes conservan antecedentes históricos; sus estados pendientes no sustituyen esta aprobación.


## Continuación 015.B.2

POST /api/v1/agent/start conserva body {} y ControlResponse, y prepara/renueva Live desde STOPPED o PAUSED. Devuelve 503 sanitizado ante dependencias, preparación ocupada o generación invalidada; 401 ADMIN_SESSION_INVALIDATED si la sesión vence durante la preparación. GET /agent/status añade en Live dependency_status (ready, preparing, market_ready_at, models_verified, last_failure). Los defaults controlados omiten el campo. Ready es evidencia registrada más recursos actuales, no un sondeo remoto continuo ni permiso financiero. No hay endpoint de procesos ni de configuración/riesgo.

[Informe y evidencia](agent-015b.2-review.md). Las secciones siguientes conservan los antecedentes.


## 015.B — procedencia operativa diferenciada

Las envolturas de agente admiten LIVE_PAPER_015B, MEXC_PUBLIC y OLLAMA_LOCAL_GROUNDED, asignados por composición interna. Los defaults controlados se conservan. ProposalResponse sigue diagnostic_only=true; ninguna etiqueta concede autoridad. Se reutilizan las rutas autenticadas y el gate, sin BUY/SELL HTTP ni prompts libres. El flujo interno no se presenta como una solicitud HTTP al gateway. [Detalles](agent-live-paper.md).

## Consolidación 015.A.2 — contratos controlados aprobados

ADR-016 aprobada para la API autenticada y el gateway controlado de 015.A/015.A.1,
incluida FinancialExecution desde BrokerReceipt: señales y protecciones confirmadas,
sin duplicar órdenes, con paginación unificada, aislamiento y Decimal como cadenas.
PaperOrder histórico y código HTTP/OpenAPI conservan bytes. No se añade autoridad
financiera al gateway ni ejecutor real; la aplicación normal sigue informando
indisponibilidad de integración operativa. [Aprobación y límites](agent-015a.2-review.md).
Las referencias a aprobación pendiente en secciones anteriores son históricas.

## Evolución 015.A.1 del historial de agente

`GET /api/v1/orders` devuelve `HistoryResponse[FinancialExecution]` en lugar de la
envoltura de PaperOrder de 015.A. Incluye BUY/SELL por señal y STOP_LOSS/TAKE_PROFIT
confirmados, una vez por execution_id = BrokerReceipt.request_id. No incluye HOLD,
rechazos, valoraciones o protección bloqueada. order_id es nulo para protecciones;
position_id procede de la posición persistida, sin fabricar registros diarios.
net_cash_amount es el flujo neto positivo persistido con cash_direction DEBIT o
CREDIT; realized_pnl es nulo para BUY. Decimales siguen siendo cadenas exactas.

Una sola consulta de ledger filtra cartera y estado ejecutado y ordena por
effective_at, recorded_at y request_id antes de aplicar limit/offset. La API exige
la misma sesión administrativa, límites y validación de filtros; falla cerrada si
la reconciliación no es válida. OpenAPI declara FinancialExecution y esta evolución.
No cambia el contrato histórico PaperOrder ni se habilita ejecución desde HTTP.
[Campos, pruebas y límites](agent-015a.1-review.md). ADR-016 pendiente.

## Actualización 015.A — integración controlada

Se registran rutas administrativas/financieras y llm/propose con autenticación explícita y 503 por defecto sin integración. Cookie/CSRF/Origin para control, API key independiente para gateway, paginación acotada y dinero exacto. No hay BUY/SELL HTTP ni prompts libres.

[Diseño, contratos y límites](agent-orchestration.md) — [Informe y verificaciones](agent-015a-review.md).


## Consolidación 012.2

ADR-013 aprobado para autenticación local de 012/012.1. Se conservan byte a byte
los contratos HTTP y el código OpenAPI aprobado: cookie administrativa/CSRF y
X-API-Key independiente, proxy restringido y modo salud original. Login/logout,
recarga y revocación entre pestañas aceptados por la responsable en pruebas Chrome;
su procedencia y límites figuran en [consolidación](security-012.2-review.md).
503 del diagnóstico real deshabilitado permanece vigente. No se crean rutas
financieras ni se concede autoridad operativa al LLM. 013 requiere autorización.

## Corrección de documentación y actividad — Prompt 012.1

Modo autenticado: OpenAPI representa cuerpos requeridos mediante referencias a
LoginRequest (login) y EmptyRequest (logout/diagnóstico). SessionResponse conserva
su esquema de salida. components.securitySchemes incluye AdminSession como apiKey
en cookie btc_agent_session, AdminCSRF como apiKey en header X-CSRF-Token y
GatewayAPIKey como apiKey en header X-API-Key. Login no requiere sesión previa;
GET session exige AdminSession; logout exige AdminSession **y** AdminCSRF; gateway
exige exclusivamente GatewayAPIKey. Origin exacto documentado para login/logout.
Respuestas 400/401/403/413/415/422/429/503 y 502/504 diagnósticas documentadas según
corresponde. No se aceptan secretos de ejemplo ni credenciales intercambiables.
Diagnóstico desactivado por defecto, 503 después de autenticar.

Los metadatos no añaden dependencias que lean body o consuman limitadores. La
frontera ASGI sigue autenticando antes del cuerpo. Catálogo histórico de salud
intacto; Swagger/ReDoc siguen deshabilitados con auth. GET session válido renueva
inactividad; logout rechazado no renueva y logout válido revalida y revoca.
Contratos financieros sin cambios. [Informe](security-012.1-review.md).

## Contratos implementados en Prompt 012

Salud conserva su JSON y acceso público. Sin `AUTH_ENABLED`, catálogo original
de salud y documentación; fronteras auth/llm cerradas con 503. Con autenticación:

| Método/ruta /api/v1 | Solicitud | Autorización | Respuesta |
| --- | --- | --- | --- |
| POST auth/login | JSON `{ "secret": "código local" }` | Origin exacto + credencial admin | 200, cookie HttpOnly, SessionResponse |
| GET auth/session | Sin query | Cookie válida | 200, SessionResponse |
| POST auth/logout | JSON `{}` | Cookie + Origin + X-CSRF-Token | 204, revoca y borra cookie |
| POST llm/diagnostic/propose | JSON `{}` | X-API-Key privada independiente | 503 por defecto; 200 diagnóstico solo con ejecutor interno controlado |

SessionResponse: authenticated=true, role=admin, csrf_token, created_at,
last_activity, absolute_expires_at (UTC), idle_timeout_seconds=1800 y
expires_in_seconds (restante monotónico). Nunca token de sesión/admin/API key.
Diagnóstico controlado: diagnostic_only=true, profile y proposal validada grounded.
Solo contexto sintético fijo; no es orden. `/llm/propose` operativo no se registra.
Máximo 4096 bytes reales, JSON sin duplicados/campos adicionales; sin query.
401 autenticación, 403 Origin/CSRF, 400 ambigüedad/JSON, 413 tamaño, 415 contenido,
422 contrato, 429 con Retry-After, 502 inválido, 503 desactivado/ocupado, 504 tiempo.
Errores genéricos sin inputs. GET logout no admitido. Swagger/ReDoc solo modo salud;
OpenAPI local sin secretos. Contratos financieros existentes intactos.
[Modelo de seguridad](security.md), [pruebas](security-012-review.md).

Actualización Prompt 011: existe servicio LLM **interno** con contexto preparado y
validación estricta. `POST /api/v1/llm/propose` continúa pendiente hasta implementar
autenticación del gateway. No se registran endpoints nuevos; salud conserva su contrato.
[Integración interna](llm-integration.md).

Diseño inicial del catálogo aprobado mediante revisión técnica externa en Prompt 007.2. Solo salud está implementada; no se registran
rutas vacías ni respuestas financieras ficticias. Contratos en [datos](data-contracts.md).
La base FastAPI mantiene respuestas y validación existentes sin handlers globales nuevos.

## Rutas

Todas las rutas propuestas tienen prefijo `/api/v1`; el contrato de salud actual se conserva.
“Privada” propone administrador autenticado para consultas; “Admin” exige administrador
para controles. Cookie HttpOnly/CSRF y mecanismo definitivo pendientes de aprobación.
“Gateway” exige API key privada independiente en servidor. No se comparte con el navegador.

| Método y ruta | Responsabilidad | Entrada prevista | Salida prevista | Autenticación | HTTP relevantes / sin datos | Implementación |
|---|---|---|---|---|---|---|
| GET /api/v1/health | Disponibilidad del backend | Sin cuerpo | HealthResponse existente | Pública local | 200; no consulta mercado/cartera | Implementada, sin cambios |
| GET /api/v1/agent/status | Consultar estado | Sin cuerpo | AgentState | Privada | 200; 404 si aún no existe estado | Propuesta |
| POST /api/v1/agent/start | Solicitar inicio | Referencias UUID de sesión/cartera y modo; modelo de solicitud pendiente | AgentState | Admin | 200; 404 sin sesión/cartera; 409 conflicto | Propuesta |
| POST /api/v1/agent/pause | Pausar nuevas decisiones | Sin cuerpo; sesión activa contextual | AgentState | Admin | 200; 404 sin estado; 409 conflicto | Propuesta |
| POST /api/v1/agent/stop | Detener sin liquidación automática | Sin cuerpo; sesión activa contextual | AgentState | Admin | 200; 404 sin estado; 409 conflicto | Propuesta |
| GET /api/v1/market/latest | Última vela y contexto disponible | Sin cuerpo | MarketCandle y MarketSnapshot opcional en envoltorio por definir | Privada | 200; 404 sin vela | Propuesta |
| GET /api/v1/predictions/latest | Última predicción registrada | cartera/sesión UUID como query, alcance por definir | Prediction | Privada | 200; 404 sin predicción | Propuesta |
| GET /api/v1/portfolio | Estado de cartera virtual | portfolio_id UUID | Portfolio | Privada | 200; 404 sin cartera | Propuesta |
| GET /api/v1/portfolio/equity | Serie de patrimonio | portfolio_id UUID y paginación | Página de EquitySnapshot | Privada | 200 lista vacía; 404 cartera inexistente | Propuesta |
| GET /api/v1/history/decisions | Decisiones registradas | portfolio_id/session_id y paginación | Página de AgentDecision | Privada | 200 lista vacía | Propuesta |
| GET /api/v1/history/orders | Ejecuciones simuladas | portfolio_id/session_id y paginación | Página de PaperOrder | Privada | 200 lista vacía | Propuesta |
| GET /api/v1/history/events | Eventos sanitizados | portfolio_id/session_id y paginación | Página de ErrorEvent | Privada | 200 lista vacía | Propuesta |
| POST /api/v1/llm/propose | Solicitar propuesta a gateway local | Contexto estructurado de snapshot/predicción/cartera, envoltorio por definir | LLMProposal validada | Gateway | 200; 422 contexto inválido; 502 respuesta LLM inválida; 503 dependencia ausente; 504 timeout | Propuesta |

Los modelos de solicitud/envoltorios y semántica de selección de sesión no se implementan
hasta contar con servicios reales. Un registro válido no acredita ejecución. Ninguna ruta
propuesta devuelve ceros o valores inventados para representar ausencia de datos.
React accederá exclusivamente a API pública del backend, nunca al gateway privado,
Ollama ni MEXC directamente. El endpoint privado no concede autoridad de riesgo al LLM.

## Errores y paginación propuestos

Mantener la forma FastAPI: errores HTTP con `detail` seguro y errores de validación con
`detail` como lista. Añadir códigos estables y correlación a errores de dominio mediante
un objeto `detail` propuesto `{code, message, event_id}` en la etapa correspondiente.
No reemplazar ahora los handlers ni el comportamiento de salud/422 existente.
No reflejar automáticamente entradas, credenciales o excepciones internas en respuestas.
La sanitización futura también debe atender `input` de errores de validación Pydantic.

En recursos privados: 401 credencial ausente/inválida, 403 permiso insuficiente, 422
solicitud inválida y 500 fallo interno seguro; 409 conflicto y 503 dependencia no disponible
cuando corresponda. No son mecanismos implementados. No confundir ErrorEvent persistido
con respuesta pública: esta última solo expone la información segura necesaria.

Historiales: propuesta de cursor opaco, límite por defecto 50 y máximo 200 (parámetros
técnicos del diseño inicial aprobado), filtros tipados por sesión/cartera y rango UTC. Orden
ascendente estable por timestamp y UUID de desempate; equity por valued_at/equity_snapshot_id,
decisiones por decided_at/decision_id, órdenes por executed_at/order_id y eventos por
timestamp/event_id. EquitySnapshot exige equity_snapshot_id UUID suministrado
por backend; se propone como desempate estable sin implementar tablas ni índices. Respuesta futura `{items, next_cursor}`, sin total fabricado.
La consistencia entre páginas se definirá con persistencia; el orden forma parte del diseño inicial aprobado, pendiente de implementación.

## Validación y límites

Esquemas tipados no equivalen a endpoints publicados. OpenAPI actual solo documenta salud.
Los contratos nuevos generan JSON Schema de validación y serialización en pruebas;
Decimal de salida se documentará como cadena al incorporar endpoints reales.
No hay autenticación, consultas a MEXC/Ollama, riesgo operativo, ORM ni ejecución.

El futuro gateway deberá rechazar claves JSON duplicadas antes de validar LLMProposal;
la validación convencional puede ver solo el último valor. JSON Schema no refleja
por sí solo todas las validaciones personalizadas, especialmente Decimal e invariantes.


Prompts 007/007.1 y sus contratos Pydantic quedan consolidados en Prompt 007.2, con
188 pruebas verificadas. La aprobación del diseño no implementa rutas financieras ni
aprueba límites financieros o mecanismos de autenticación pendientes. SQLite es la
siguiente etapa, sin iniciar Prompt 008. Detección de claves duplicadas, sanitización,
integridad referencial e idempotencia persistente siguen pendientes.
