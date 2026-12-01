# Live Paper 015.B

## Consolidación 015.B.3 — ADR-017 aprobada externamente

Aprobación externa expresa de ADR-017 para MEXC público, LSTM/Qwen3 auténticos e integración con riesgo y Paper Broker. Cinco correcciones aprobadas: intervalo ±1 s, referencia UTC compartida, recibos por solicitud, captura temporal portable y START ordinario con renovación/cancelación por generación. La composición específica y sus verificaciones confieren autoridad Live Paper; los indicadores diagnósticos históricos permanecen intactos. Solo dinero virtual. El único ciclo real fue HOLD_CASH / NO_ORDER; las pruebas controladas no son conexiones reales.

[Informe de consolidación](agent-015b.3-review.md). Las secciones siguientes conservan antecedentes históricos; sus estados pendientes no sustituyen esta aprobación.


## Continuación 015.B.2

POST /agent/start prepara después del lifespan desde STOPPED o PAUSED y renueva evidencia caducada. Requiere tres muestras, reglas/ventana, artefactos y Ollama ya disponible, con recursos suficientes. No ejecuta predicción ni chat al preparar, no inicia Ollama por HTTP y no opera al crear FastAPI. STOP/PAUSE invalidan la generación pendiente; preparar no autoriza una orden. La captura temporal es emparejada/acotada y los fixtures históricos usan su resolución registrada, nunca la del equipo revisor.

[Informe y evidencia](agent-015b.2-review.md). Las secciones siguientes conservan los antecedentes.


## Continuación 015.B.1

La política complementaria agent-clock-v1 exige tres muestras nuevas y el
intervalo completo [S−R, S+1 ms−I] dentro de ±1 segundo. Conserva I/R/S originales;
el corte efectivo min(I,R,S) es distinto de S. Días UTC ambiguos bloquean sin
aceptar una vela anterior. La resolución medida de UTC/monotónico delimita la
incertidumbre entre duraciones, sin ampliar la tolerancia de desfase.
START desde STOPPED requiere preflight de mercado de los últimos 30 segundos y
modelos verificados. Startup invalida ambos. Cada adquisición diaria y quote con
posición verifica nuevamente la hora pública.

Cada GET tiene UUID y recibo de endpoint, parámetros, respuesta, intentos y tiempos.
La espera de admisión queda separada del intento exitoso de máximo diez segundos.
El historial global es diagnóstico. Conserva cliente compartido y restricciones.

DailyPreparation serializa monitor/ciclo. Obtiene el cierre pendiente fuera de la
transacción y guarda referencia/snapshot histórico juntos, usando el ledger antes
de medianoche. No cambia la cartera actual ni usa ticker como cierre. La falta
normal del cierre antes de 00:05 produce WAITING_DAILY_REFERENCE sin nueva reserva,
inferencia, orden o pausa permanente. Datos inválidos/418/429 no son espera normal.
Las descripciones de tolerancia cero que siguen son antecedentes de 015.B.

[Informe y evidencia vigente](agent-015b.1-review.md).


Implementación autorizada exclusivamente con dinero virtual. ADR-017 permanece
pendiente de revisión externa. La implementación y las observaciones reales se
acreditan por separado en [el informe](agent-015b-review.md). No se declara
terminada 015, evaluación TE, rentabilidad ni veinte ciclos académicos.

La aplicación normal conserva su funcionamiento no operativo. Importar módulos,
consultar salud o cambiar un indicador de procedencia no construye la frontera.
`create_live_app` es una composición interna deliberada con autenticación obligatoria;
arranca STOPPED y requiere START autenticado. El comprobador acotado usa un servidor
propio, un proceso, 127.0.0.1:8000, sin reload, proxy headers ni access log.

La configuración independiente `config/agent-live-paper-v1.json` fija LIVE_PAPER,
LLM_AGENT, OFFICIAL, ambos fingerprints aprobados y el tag/digest de Qwen3.
No es una credencial ni modifica los false históricos de agent.json o del perfil
grounded-v1. No se reciben políticas, rutas, prompts, herramientas, cantidades,
SL, TP ni permisos financieros desde HTTP.

La base fija `data/runtime/agent.sqlite3` se resuelve desde el repositorio.
Un lease de sistema operativo conserva exclusión entre procesos; no se borran
locks para recuperarla. Un manifiesto propio se contrasta con identidad, sesión,
cartera y evidencia de inicialización almacenadas en SQLite. Se rechazan enlaces,
bases ajenas, inicializaciones incompletas, revisiones incompatibles e integridad
incorrecta. No se adoptan ni sobrescriben archivos existentes. Las cuatro
migraciones anteriores permanecen intactas; no se añade una migración.

La inicialización crea una sola cartera con 50000 USDT y cero BTC, snapshot inicial,
referencia del primer día y estado STOPPED. La observación de esa referencia usa
la hora efectiva de inicialización, también cuando ocurre fuera de medianoche.
Reabrir no restablece capital. La recuperación invalida generaciones anteriores,
cancela reservas interrumpidas, conserva restricciones y reconcilia el ledger.

Cada solicitud lógica del cliente público pasa por una frontera compartida de
admisión. Comprueba otra vez control, generación y cooldown después de obtener
el lock; persiste 418/429 antes de liberarlo. Cada GET de una adquisición diaria
obtiene admisión por separado. Los controles humanos no esperan ese lock ni las
llamadas externas. Una petición ya enviada puede terminar después de STOP; no se
afirma que haya sido cancelada. No se añaden reintentos a los tres del cliente.
418 exige revisión; 429 conserva el plazo más conservador entre generaciones.

Se reutiliza MarketService, exclusivamente con time, klines, exchangeInfo y ticker
públicos BTCUSDT. Se excluye la vela abierta y se conservan 21 cierres consecutivos.
Para coherencia del reloj se exige intersección entre el intervalo local de la
solicitud de hora y el intervalo representado por el timestamp entero en
milisegundos del servidor. Ese milisegundo corresponde a resolución de datos,
no a una tolerancia adicional de deriva. Si no hay intersección, se bloquea;
no se altera el reloj ni se inventa un umbral operativo para continuar.

exchangeInfo debe acreditar símbolo, activos, Spot activo, ambos lados, órdenes
MARKET, precisión, mínimo de cantidad y límites de importe MARKET. Se conserva
la evidencia recibida antes de certificar compatibilidad. El incremento 0.000001
BTC es una convención Paper, nunca un stepSize oficial inferido de un mínimo.
Los filtros explícitos de cantidad deben ser compatibles con esa convención;
filtros desconocidos o de aplicabilidad no verificada bloquean. Un listado vacío
no acredita la existencia de una malla oficial no recibida.

La documentación oficial de
[exchangeInfo](https://www.mexc.com/api-docs/spot-v3/market-data-endpoints/exchange-information)
define PERCENT_PRICE_BY_SIDE usando el último precio negociado. Para la convención
Paper, comparar el slippage congelado con cada ratio recibido demuestra las
bandas para cualquier precio de referencia positivo; se comprueban ambos lados
conservadoramente, aunque MEXC limita su condición de compra a LIMIT/IOC/FOK.
Con ratios observados 0.005, el slippage 0.0005 es compatible. No se elimina el
filtro, no se modifica la política y no se garantiza un fill o una orden real.
Valores inválidos, bandas más estrechas o campos desconocidos siguen bloqueando.
[Análisis y procedencia](evidence/agent-015b-percent-price-analysis.json).

El ticker conserva MEXC_TICKER, precio Decimal, UUID de adquisición, endpoint,
contexto, hora UTC, inicio/fin monotónicos de cada intento, duración exitosa,
duración lógica y reintentos. No se descuentan esperas estimadas. Se exigen edad
entre cero y treinta segundos y duración exitosa hasta diez segundos; reglas
hasta 86400 segundos. La frescura mide adquisición, no último intercambio.
La evidencia exacta se vuelve a comprobar dentro de BEGIN IMMEDIATE y antes
de confirmar; cambiar acquired_at o reetiquetar procedencia no la reconstruye.
La adquisición diaria y el offset observado se persisten antes de comprobar
coherencia temporal, también cuando esa comprobación rechaza la activación.
Los adaptadores inyectados de pruebas se rechazan sobre la ruta operativa:
solo se admiten en archivos aislados bajo .cache. La evidencia de transporte
simulado conserva una etiqueta explícita, independiente del contrato del ticker.

ForecastService conserva los cinco originales, hashes, CPU, 20 rendimientos,
tres semillas y media tras inversión individual. No hay fit, entrenamiento o TE.
LiveLLM envuelve el LLMService congelado y observa sus eventos reales: llamadas,
argumentos, resultados, opciones y selección grounded. No reconstruye llamadas
inexistentes ni conserva thinking. Los textos siguen siendo redactados por el
backend y seleccionados por Qwen3; no se presenta esto como redacción libre.

Se mantienen identidad exacta, num_gpu=0, contexto 2048, 512 tokens, temperatura
cero, keep_alive 5m, presupuesto 180 s y concurrencia uno. Se verifican además
digest, contexto y cero VRAM observados en /api/ps después de cada chat.
Tres muestras de entrada a 4.75 GiB, revalidación antes de carga, suelo de 1.5 GiB
y mínimo C: de 4 GiB se conservan. Un error no libera el guard mientras el servicio
original mantiene trabajo en curso; no se multiplica la inferencia.

ProposalGate sigue compartido por orquestador y gateway autenticado. El flujo
interno invoca ese mismo gate; esta integración equivalente no se presenta como
una solicitud HTTP al gateway. Los tokens son opacos, de un solo consumo, con
vigencia, reserva, firma de posición y generación. La API key del gateway solo
permite proponer, nunca mover fondos. ProposalResult conserva diagnostic_only=true.

LiveBroker vincula evidencia persistida, runtime, cartera, generación y posición
antes de entrar en el cálculo financiero original. El scope interno de riesgo
acepta únicamente las observaciones exactas verificadas para esa transacción;
fuera de él, assess sigue rechazando MEXC_TICKER. OrderPlan y RiskAssessment
siguen siendo diagnósticos; ProtectiveExitAssessment.authorized sigue false.
La autorización interna Live Paper es distinta del recibo de simulación controlada
y se consume dentro del commit financiero, nunca como un hash o body ejecutable.

Se reutilizan sizing, Decimal, costos, contabilidad, savepoints, recibos e historial
canónico. BUY/SELL por señal requieren ticker posterior a la propuesta. Se invalida
un cambio de posición y se recalcula con la valoración vigente. Una protección
permitida prevalece sobre la propuesta; una protección bloqueada queda como
evidencia. PAUSED, STOPPED, pérdida diaria y exposición siguen bloqueando órdenes.
STOP no liquida posiciones virtuales legítimas.

La referencia UTC se reconstruye con ledger anterior a medianoche y cierre previo
persistido si había BTC. No se sustituye por patrimonio o ticker actuales, ni se
modifica una referencia existente. Si falta evidencia se bloquea. El scheduler
mantiene 00:05 UTC, admite inicio tardío de la última vela elegible y no recorre
todas las velas perdidas. La unicidad persistente impide ciclos válidos duplicados.
El monitor nominal de 60 segundos no llama a LSTM/LLM; sin posición registra
NO_POSITION sin solicitar precios. PAUSED solo observa; STOPPED no monitoriza
financieramente. Live Paper no utiliza extremos OHLC retrospectivos para ejecutar.

Los tests se ejecutan offline con transportes simulados y archivos aislados en D:.
Los casos de dos días usan relojes y predicción de fixture, expresamente sintéticos;
no cambian el reloj del sistema ni son ciclos reales. No se reemplaza riesgo o
contabilidad por mocks. Las pruebas de API conservan cookie HttpOnly, SameSite
Strict, CSRF, Origin, Host, límites, paginación y secretos solo en backend.

`scripts/verify-agent-015b.py` genera evidencia nueva de verificación offline.
Solo después de un resultado satisfactorio sobre fuentes idénticas puede usarse
`scripts/check-agent-015b.py`: preflight público, instalación Ollama existente,
un ciclo legítimo como máximo, controles, recuperación y cierre. El comprobador
usa los scripts aprobados de Ollama; no descarga modelos ni instala paquetes.
Los secretos temporales se generan en memoria y no se incluyen en argumentos,
evidencias o ZIP. Los fallos y fases no ejecutadas se consignan sin sustituirlos
por fixtures. Consultar el informe antes de repetir cualquier comprobación.
La propiedad del proceso Ollama exige ejecutable, inicio y PID padre del lanzador
propio; se vuelve a comprobar antes de detenerlo. Un archivo PID por sí solo
no permite adoptar o terminar un proceso ajeno.
