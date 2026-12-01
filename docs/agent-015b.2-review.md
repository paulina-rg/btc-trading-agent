# Revisión 015.B.2 — portabilidad temporal y preparación administrativa

## Alcance y procedencia

Se continúa sobre 015.B y 015.B.1 sin commit en main, HEAD
`f1e34509529a644d694ef6d359f46fd4168c0a4a`. Backup conservado:
`2baf983f32506e73fb568d701d967190dbba9085`. ADR-017 permanece pendiente de revisión
externa. No se inicia 016, TE, entrenamiento o instalación de dependencias.

La responsable comunicó revisión independiente de 015.B.1: 502 miembros/CRC/hashes
correctos; frente a 015.B, 448 iguales, 24 modificados, 30 nuevos y cero eliminados.
Con Python 3.13.5: 57 aprobadas y una fallida; 12 de transición bloqueadas por tiempo;
57 compatibles con -O. Las 15 aprobadas con un fixture externo de resolución Windows
no constituyen una ejecución íntegra sin adaptación. No se suman estos subconjuntos
como pruebas independientes. Los 1630×3 de 015.B.1 pertenecen al Windows oficial.

El primer ciclo real de 015.B.1 conserva su evidencia íntegra: cierre 59607.11,
SMA20 62981.686, ensemble 0.000647989145363681, LSTM 7 ms, Qwen3 HOLD_CASH,
NO_ORDER, riesgo NOT_APPLICABLE, tres herramientas y unos 45.58 s. Una predicción,
decisión, ciclo COMPLETED y recibo; cero órdenes. Gateway interno ProposalGate /
LLMService, sin solicitud HTTP al gateway durante el ciclo. Recuperación en otro
Python mediante TestClient, sin segundo servidor TCP.

**No se ha ejecutado otro ciclo real, consultado MEXC u Ollama ni abierto la cartera
operativa mediante LiveDatabase en esta continuación.** Las pruebas usan bases y
dependencias controladas. El archivo operativo se inspecciona exclusivamente en
modo SQLite de solo lectura y se compara su SHA-256 inicial/final.

## Causa temporal y captura nueva

El cálculo anterior comparaba UTC de recepción con monotónico registrado después
de parsear la respuesta. Sus extremos no describían el mismo intervalo. Además,
`get_clock_info` del equipo que reproducía una medición histórica sustituía la
resolución de procedencia: 15.625 ms en Windows frente a 1 ns en Linux. Resolución
no equivale a precisión ni simultaneidad; datetime representa microsegundos.

`market/timing.py` captura cada lectura UTC entre dos lecturas monotónicas:
inicio `(M0, I, M1)` y recepción `(N0, R, N1)`. Recepción se captura inmediatamente
al retornar HTTPX, que ya ha recibido el cuerpo completo. Se conservan los campos
originales. `N1-M0` mide la fase hasta recepción, incluyendo toda la red y las
lecturas que la acotan. El límite de 10 s sigue aplicándose al intento completo
hasta terminar el parseo, como antes; esa duración no se usa como si fuese la de
recepción UTC. No se desplaza red a procesamiento ni se excluye parseo del límite.

El final de parseo y el de normalización quedan separados, con orden monotónico
validado. El tiempo lógico sigue incluyendo admisión, reintentos y procesamiento.
No se cambia el máximo de tres intentos ni el tratamiento persistente de 418/429.

La duración UTC observada es D=R−I. El intervalo monotónico compatible usa
`[N0-M1-qm, N1-M0+qm]`, donde qm suma las resoluciones monotónicas registradas en
ambos extremos. Se contrasta su intersección con `[D-qu, D+qu]`; qu suma, por
extremo, el máximo de la resolución UTC reportada y su representación datetime.
Las anchuras reales de las lecturas secuenciales se registran separadamente.
Esto acota incertidumbre de lectura/representación, no promete exactitud física
del reloj ni incorpora una tolerancia arbitraria de jitter o de desfase.

No se consulta resolución anfitriona al validar un recibo ya capturado. Cada
lectura conserva procedencia, plataforma, resolución reportada y representación.
Se rechazan secuencias invertidas, diferencias incompatibles, valores no finitos,
duraciones negativas, procesamiento invertido y falta de vinculación de extremos.

El criterio MEXC permanece: `[S-R, S+1ms-I]` completo dentro de ±1 s. Se mantienen
futuro, vencimiento, ambigüedad UTC y corte conservador; ticker 30 s y reglas
86400 s. No se modifica la hora de Windows ni las tres políticas congeladas.

## Fixture histórico y portabilidad

El caso original conserva I=19:41:12.703184Z, R=19:41:12.988159Z,
S=19:41:12.335000Z, monotónico 0.2809999999590218 s y extremos
[-0.653159, -0.367184] s. El fixture declara Windows, resolución 0.015625 s y
procedencia `HISTORICAL_WINDOWS_015B`. Su campo duration_ms refleja esa duración.
No se presenta como una captura emparejada actual ni se alteran los JSON originales.

La reproducción evalúa compatibilidad de esa evidencia con sus propios datos de
procedencia. Sigue rechazando su uso tras vencimiento. LiveMarket exige
`PAIRED_V1`; el caso histórico no concede autorización operativa.

Las nuevas pruebas fuerzan explícitamente resolución Windows y nanosegundos,
representación microsegundo, lecturas secuenciales, procesamiento posterior,
salto, retroceso, incertidumbre no finita y correlación incorrecta. Se conservan
las regresiones de desfase, duración, medianoche y frescura. No se instaló Linux;
estas simulaciones no se declaran una suite nativa de Linux.

## Flujo administrativo ordinario

No se añade endpoint de preparación. `POST /api/v1/agent/start` conserva body `{}`
y coordina la preparación de LiveRuntime después del lifespan. Si no hay evidencia
vigente para la generación, comprueba tres muestras nuevas, reglas, ticker y
ventana, inicializa/verifica artefactos originales, consulta identidad del Ollama
ya disponible y verifica recursos. Preparar no ejecuta LSTM.predict ni chats Qwen3.
No crea carteras ni autoriza órdenes. Crear FastAPI mantiene STOPPED sin consultas
a mercado/modelos ni actividad financiera.

START permite STOPPED y PAUSED. La preparación caducada se renueva; el sello
incluye generación. No se exigen llamadas internas de Python desde el cliente.
Ollama ausente devuelve indisponibilidad: ninguna petición HTTP inicia procesos.
La administración de su instalación existente sigue fuera de estos endpoints.

La preparación usa lock no bloqueante, sin transacción financiera durante I/O.
Otro START pendiente recibe 503 PREPARATION_ACTIVE. STOP/PAUSE siguen disponibles;
STOP/PAUSE explícitos incrementan generación incluso si repiten el estado. Esto
cubre también un START que entra entre la invocación de STOP y su commit; observar
el lock antes de entrar en la transacción no bastaba. La confirmación de RUNNING compara generación dentro de la
transacción de control. Una preparación antigua no reactiva después de STOP.

Se vuelve a validar la sesión inmediatamente antes de confirmar, sin renovarla
si venció o se revocó. Los rechazos no alcanzan `accepted` ni renuevan actividad.
Cookie, CSRF, Origin, Host, límites de cuerpo y rol separado del gateway se
conservan. Entradas HTTP no suministran rutas, parámetros financieros o políticas.

## Contrato API y disponibilidad

| Petición | Resultado |
|---|---|
| POST /agent/start, sesión y `{}` válidos | 200 ControlResponse: RUNNING y generation |
| Dependencias, RAM, mercado o bloqueos indisponibles | 503 con código sanitizado |
| Otra preparación pendiente | 503 PREPARATION_ACTIVE |
| Generación invalidada por STOP/PAUSE | 503 CONTROL_INVALIDATED |
| Sesión vencida durante preparación | 401 ADMIN_SESSION_INVALIDATED, sin activar |
| POST /agent/pause y /agent/stop | Contratos y autoridad anteriores conservados |

Prefijo normal `/api/v1`. Se conservan 401/403/422/limitaciones del perímetro
anterior para autenticación, CSRF y cuerpos inválidos.

GET /agent/status añade solo para Live `dependency_status`: ready, preparing,
market_ready_at, models_verified y last_failure (códigos internos, sin texto
externo ni secretos). Los defaults controlados omiten este campo. Ready combina
la preparación registrada, vigencia/generación y recursos actuales; no es un
sondeo remoto continuo ni una autorización financiera. La disponibilidad de
mercado/Ollama puede cambiar después de comprobarla; las operaciones mantienen
sus validaciones y manejo de fallos. No se amplían permisos de PAUSED o STOPPED.

Un START repetido en RUNNING no repite preparación ni inferencia. Se conserva
la reserva única por vela. Las pruebas de controles no arrancan el scheduler;
la prueba de una vela ya procesada conserva su único ciclo sintético sin forzar
otro para comprobar la reanudación.

## Cambios y límites

Mercado: `timing.py`, client, receipt, service; Live: clock, runtime, adquisición
y serialización del audit de ticker. Administración: comparación opcional de
generación en Controls (default controlado intacto), ruta START, StatusResponse
y protección de cierre del lifespan ante preparación aún activa. Este último
cambio evita liberar lease/clientes mientras una preparación sigue trabajando;
no afirma cancelar una llamada externa ya enviada.

Pruebas nuevas: clock_portability y live_preparation; fixtures de reloj y la
expectativa del antiguo START manual se adaptan al contrato nuevo. No se eliminan
casos congelados. No se modifica motor financiero, matemáticas, contabilidad,
modelos, prompts, perfiles, generador, evaluadores, dependencias, frontend o
migraciones. Los scripts nuevos verifican offline y empaquetan, sin driver real.

Fingerprint risk-v1:
`e4b2d9c07e301b919560f57fd55491f54722e99d49288c34c1730c50ce2f1c66`.
Agent:
`04c7311d50fbf8361dc23371f3b804f688c36f520893bb1c924887ed52544789`.
Clock:
`cfd4f5ae01eb4707702d95f7dbf917e3f09d65ece4abe4e10b68644e49f920f7`.

## Cartera, recursos y evidencia

Portfolio a111f559-46b3-4f8f-9e52-44f30a3a44e4, sesión
16f8f862-b41a-4a99-a051-0460641d24f7. Inicialmente STOPPED, 50000 USDT virtuales,
0 BTC, un ciclo/predicción/decisión/recibo y cero órdenes. SHA inicial de SQLite:
`f41cbd0c85b44cc01d63455b4decb9f9c08aa2afb7de2b78c06e5b7765777289`.

Python oficial 3.12.10. Inicial: C: 5331697664 bytes libres; D: 293576732672;
RAM 6045409280. Mínimo C: 4294967296. Temporales y cachés en D:, sin instalaciones
o cambios globales. [Medición inicial](evidence/agent-015b.2-initial.json).

[Manifiesto inicial sanitizado](evidence/agent-015b.2-baseline.json): hashes del
árbol y de la base, sin incluir su archivo. `verify-agent-015b2.py` es el chequeo
del workspace oficial conservado: necesita ese manifiesto en
`.cache/agent-015b2/baseline.json` y la cartera existente para verificar su hash.
Si se limpia la caché, se puede restaurar solo el manifiesto desde la evidencia.
Un ZIP sin bases permite repetir pytest y comprobaciones de fuentes; no permite
reproducir por sí solo el cotejo del archivo operativo privado. No se debe crear
una cartera sustituta para simular esa comprobación.

Las pruebas focalizadas aprobaron reloj/transición/posiciones (55), luego reloj
portable (25 con la regresión original) y administración/portabilidad (28).
Son subconjuntos superpuestos, no se suman como casos distintos. La primera
batería general se interrumpió antes de terminar para corregir duration_ms del
fixture histórico. Otra se detuvo para cerrar la carrera de STOP al entrar antes
de START; una prueba con barreras confirma la invalidación al commit. Ninguna
ejecución interrumpida se presenta como verificación completa aprobada.

La ejecución completa siguiente registró 1658 aprobadas y un fallo: el antiguo
test de STOP durante inferencia intentaba reactivar directamente con preparación
de la generación anterior. Se conserva el caso y sus afirmaciones de cancelación,
saldo y nueva generación, usando el nuevo flujo. Para aislar la regla de generación
en ese caso, el verificador de modelos se controla independientemente; un cliente
LLM compartido ocupado se prueba por separado en la ruta ordinaria y devuelve 503.
No se puentea el lock real del cliente en producción. Ambos casos de cancelación
y las 19 pruebas administrativas aprobaron después. El fallo previo queda registrado
en su evidencia, sin ocultarlo ni contarlo como una suite aprobada.

Un pase normal posterior aprobó 1661, pero la variante APP_ENV inválido se detuvo
en recogida: el módulo de pruebas nuevo importaba la factoría antes del fixture
autouse que aísla variables. El import se movió al fixture; Settings conserva su
validación estricta. Ese intento se registra como incompleto, no como tres suites
aprobadas. La batería definitiva se ejecuta de nuevo con fuentes estables.

## Verificación final y entrega

Los 34 scripts Python compilan sin ejecución y pasan Ruff check/formato.
[Comprobación de scripts](evidence/agent-015b.2-scripts.json).

| Comprobación | Resultado |
|---|---|
| pytest-full | 1661 passed, 5 warnings in 349.70s (0:05:49) |
| pytest-invalid-env | 1661 passed, 5 warnings in 360.69s (0:06:00) |
| pytest-invalid-prefix | 1661 passed, 5 warnings in 403.04s (0:06:43) |
| pytest-live-optimized | 147 passed, 2 warnings in 206.59s (0:03:26) |
| pytest-agent-optimized | 165 passed, 4 warnings in 49.61s |
| pytest-api-optimized | 188 passed, 2 warnings in 32.10s |
| pytest-paper-optimized | 148 passed, 2 warnings in 20.53s |
| pytest-risk-optimized | 175 passed, 3 warnings in 0.90s |
| ruff-check | All checks passed! |
| ruff-format | exit 0 |
| pip-check | exit 0 |
| alembic-upgrade | exit 0 |
| alembic-check | exit 0 |
| diff-check | exit 0 |

[Verificación oficial](evidence/agent-015b.2-verification-20261201T223232.json), verified=true, fuentes sin cambios durante las comprobaciones. Los bloques se superponen y no se suman como pruebas distintas.

Warnings conservados: deprecación de TestClient/httpx, avisos de pytest con -O y serialización de tipos incorrectos introducidos intencionalmente por tests de rechazo. No se ocultan ni se declaran fallos.

Conservados: 129 rutas protegidas, 12 hashes de 011.7, cinco originales LSTM, escaladores, manifiesto, fixture de paridad, tres políticas, motor financiero y dependencias. Alembic upgrade/check aislados, pip check, SQLite integrity/FK y tres evaluadores offline ejecutados con éxito. ADR-017 pendiente, sin aprobación automática.

[Estado final y recursos](evidence/agent-015b.2-final.json): base idéntica byte por byte al inicio, SHA `f41cbd0c85b44cc01d63455b4decb9f9c08aa2afb7de2b78c06e5b7765777289`; cartera/sesión, saldo, recibos y ciclo real aceptado conservados. No se hicieron consultas reales MEXC/Ollama, otro ciclo operativo, recuperación operativa adicional o arranque de servicios.

```json
{
  "counts": {
    "agent_runs": 1,
    "predictions": 1,
    "decisions": 1,
    "broker_receipts": 1,
    "paper_orders": 0
  },
  "state": [
    {
      "context_id": "live",
      "status": "STOPPED",
      "mode": "LIVE_PAPER",
      "session_id": "16f8f862-b41a-4a99-a051-0460641d24f7",
      "portfolio_id": "a111f559-46b3-4f8f-9e52-44f30a3a44e4",
      "last_candle_date": null,
      "changed_at": "2026-12-01T21:42:02.059542+00:00",
      "reason": "APPLICATION_SHUTDOWN"
    }
  ],
  "resources_final": {
    "C:/": 5305651200,
    "D:/": 292751069184,
    "ram_available_bytes": 6046048256
  }
}
```

Entrega: `D:\GitHub\btc-trading-agent-review-015b.2.zip`, con inventario, SHA-256 y verificación laterales. Informe creado antes del ZIP; SHA del propio archivo fuera para evitar autorreferencia. CRC/inventario/bytes se verifican después de empaquetar. Bases, WAL/SHM, secretos, .env reales, entornos, cachés, respaldos, pesos Ollama y logs completos excluidos. ZIP anteriores conservados. Sin add, commit, push, cambios de ramas/autoría/remotos o inicio de 016.

