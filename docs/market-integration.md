# Integración pública MEXC Spot — Prompt 009

Implementación de Prompts 009/009.1 **aprobada externamente y consolidada en 009.2**. Datos BTCUSDT
diarios UTC de solo lectura; sin inferencia, decisiones, operaciones ni evaluación
financiera. Los contratos, ORM, migración inicial y endpoint de salud permanecen intactos.
La única extensión de persistencia es `MarketRepository.candles_through(day, limit=22)`:
fecha inclusiva, BTCUSDT/1d, máximo 500, resultado ascendente.

## Fortalecimiento de integridad — Prompt 009.1

La responsable comunicó revisión externa del ZIP 009: 86 archivos íntegros y 469
pruebas aprobadas (12.05 s en el entorno independiente); arquitectura del cliente,
indicadores, normalización, seguridad y reintentos satisfactorios. Se detectó una
insuficiencia diagnóstica: reinsertar lo recuperado y reconstruir indicadores no
demuestra fidelidad de OHLC/volúmenes respecto al lote adquirido. Un volumen alterado
podía pasar. La revisión externa posterior de 009.1 confirmó la corrección: 501
pruebas independientes (20.88 s), 87 archivos íntegros y evidencias intactas. La
responsable aprueba 009/009.1 en Prompt 009.2; ADR-010 queda aprobado, manteniendo
009.1 como actualización del mismo ADR. [Consolidación](market-009-review.md#consolidación-0092).

`Acquisition.candles` conserva exactamente las últimas 21 velas usadas por MarketSnapshot.
`Acquisition.closed_candles` conserva el lote original completo, cerrado, normalizado,
ordenado y único entregado a persistencia; no procede de SQLite. Con 22 velas cerradas
se conservan/persisten 22 y los indicadores usan las últimas 21. `received_count` cuenta
filas recibidas, `closed_count` identidades cerradas únicas, `len(candles)` la ventana
e `inserted_count` inserciones nuevas. Duplicados idénticos no inflan el lote cerrado.
No cambian las reglas de selección ni las fórmulas.

El diagnóstico cierra conexiones previas mediante dispose y abre una transacción en la
base diagnóstica aislada. Recupera contratos y compara todo el lote original mediante
un mapa de identidades (símbolo, intervalo, fecha) e igualdad completa de MarketCandle:
fechas, timestamps, OHLC y ambos volúmenes. Detecta faltantes, adicionales, duplicados y
contenido contradictorio. Decimal se compara numéricamente, sin float; representaciones
equivalentes son iguales. La primera lectura debe coincidir antes de reinsertar.

Se reinserta el lote original exigiendo cero inserciones; se recupera y compara otra vez
el lote completo y sus contadores. Cualquier fallo revierte la comprobación, sin reparar
faltantes ni contradicciones. Se reconstruye el snapshot desde la ventana de filas
recuperadas y se compara con el original. Se mantienen integrity_check, foreign_keys,
foreign_key_check y cero registros fuera de mercado. Esta comparación está destinada a
la base diagnóstica aislada: filas históricas legítimas adicionales de una base operativa
también se rechazarían.

Validaciones explícitas sin asserts operativos, verificadas también con Python `-O`.
DiagnosticError distingue acquisition_mismatch, candle_mismatch, candle_conflict,
reinsertion, snapshot_mismatch, integrity, financial_data y persistence. SQLAlchemy,
conversiones inválidas de datos persistidos, errores conocidos de migración/archivos y
conflictos se reportan mediante categorías seguras, sin SQL, payloads ni trazas en el
informe. Excepciones inesperadas de programación se propagan sin ocultarse ni producir
éxito. No cambia EventCode. verified empieza en false y solo cambia al completar todo.
La utilidad devuelve 1 ante fallos conocidos y conserva los metadatos HTTP disponibles.

Informes nuevos: diagnostic_version=009.1, las dos colecciones de velas,
predictive_window_count, contadores original/recovered/final_recovered, comparación
integral inicial/final y reinsertion_source=original_closed_batch. Los JSON históricos
`market-009-connectivity*.json` y el ZIP 009 siguen byte por byte intactos: acreditan
conectividad y resultados observados entonces, **no la comparación integral añadida
ahora**. No se realizó otra consulta externa en 009.1. Las nuevas pruebas usan solo
datos sintéticos, MockTransport y SQLite temporal en D:.
[Resultados y archivos de 009.1](market-009-review.md#fortalecimiento-0091).

## Fuentes oficiales consultadas

Consultadas durante esta implementación el 28 de noviembre de 2026, hora local UTC−6:

- [Introducción](https://www.mexc.com/api-docs/spot-v3/introduction): base HTTPS y
  tratamiento de errores HTTP, incluidos 429/418.
- [Klines](https://www.mexc.com/api-docs/spot-v3/market-data-endpoints/klinecandlestick-data):
  ocho campos, máximo 500, parámetros históricos en milisegundos.
- [Información del exchange](https://www.mexc.com/api-docs/spot-v3/market-data-endpoints/exchange-information):
  campos del símbolo; `quoteAmountPrecision` es importe mínimo y `baseSizePrecision`
  cantidad mínima documentada, sin demostrar incrementos de cantidad o precio.
- [Hora](https://www.mexc.com/api-docs/spot-v3/market-data-endpoints/check-server-time):
  respuesta con `serverTime`.
- [Ticker](https://www.mexc.com/api-docs/spot-v3/market-data-endpoints/symbol-price-ticker):
  símbolo y último precio, sin timestamp de intercambio.
- [Enumeraciones](https://www.mexc.com/api-docs/spot-v3/public-api-definitions): intervalo `1d`.

Estos documentos describen especificaciones. Las observaciones reales de esta entrega
se identifican por separado abajo; no se extrapolan reglas de otros exchanges.

## Frontera y configuración

`MexcClient` ofrece `server_time()`, `daily_klines(limit=22)`, `symbol_rules()` y `ticker()`.
Solo permite GET a `/api/v3/time`, `/api/v3/klines`, `/api/v3/exchangeInfo` y
`/api/v3/ticker/price`, en `https://api.mexc.com`. Símbolo e intervalo fijos. No se ofrece
una interfaz pública de método/host/ruta arbitrarios. No se soportan rangos históricos;
la semántica inclusiva/exclusiva de sus extremos queda sin verificar. No hay descarga
masiva, endpoints privados, claves MEXC, órdenes, firmas, WebSockets ni proxies alternativos.

HTTPX síncrono, TLS activo, redirecciones desactivadas y `trust_env=False` para evitar
proxies/configuración implícita del entorno. Se descartan cookies entre solicitudes.
El transporte se inyecta para pruebas MockTransport; no se desactiva TLS. Usar contexto
`with MexcClient() as client` o llamar `close()` explícitamente. Importar módulos, crear
Settings o arrancar FastAPI no consulta MEXC ni abre SQLite.

`MarketSettings` lee solamente variables de proceso `MEXC_*`; no carga `.env` personales.
URL exacta obligatoria, configuración congelada y revalidada por el cliente. Defaults
técnicos propuestos: timeout 10 s (0 < valor ≤ 60), tres intentos **totales** (1–3),
backoff inicial 1 s (0 < valor ≤ 10). Con defaults las esperas son 1 y 2 s. Se rechazan
booleanos y valores no finitos. Estos valores técnicos del cliente están consolidados
en 009.2; no aprueban la política operativa de reintentos del agente ni ADR-004/005.

## Transporte, errores y observabilidad

Se reintentan timeout, errores de red/protocolo remoto y HTTP 5xx dentro del límite.
Un fallo verificable de certificado TLS no se reintenta. 401/403, otros 4xx,
redirecciones, JSON inválido y datos incompatibles fallan sin reintento automático.
JSON se decodifica con Decimal para números fraccionarios, rechazando constantes no
finitas y claves duplicadas. Los mensajes de error son categorías técnicas seguras.

429 termina el flujo actual. `Retry-After` admite segundos enteros no negativos o fecha
HTTP con zona; se convierte a plazo monotónico sin limitar silenciosamente una espera
larga. Antes de ese plazo el mismo cliente rechaza toda nueva solicitud, sin enviarla.
Si falta/es inválido, ese cliente queda bloqueado sin plazo conocido. 418 bloquea el
cliente permanentemente. Ninguno se reintenta automáticamente. Recrear un cliente no
es una política de recuperación autorizada; el futuro orquestador deberá conservar
restricciones/pausas entre clientes y reinicios. No hay scheduler ni pausa operativa.

`MarketError.category` distingue timeout, conectividad, TLS, servidor, rate limit,
bloqueo, acceso, otros errores HTTP, redirecciones, JSON, estructura, símbolo, insuficiencia,
antigüedad y discontinuidad. `CandleConflict` conserva el error aprobado del repositorio.
Correspondencia futura sugerida: rate limit/bloqueo → MARKET_RATE_LIMITED;
antigüedad → MARKET_STALE; otros errores de mercado → MARKET_UNAVAILABLE.
Estructura, símbolo, insuficiencia y temporalidad no tienen códigos específicos propios;
el orquestador deberá decidir el evento para conflictos internos. No cambia EventCode
ni se crean eventos operativos en esta etapa.

Cada intento conserva endpoint, parámetros públicos, HTTP, latencia monotónica,
número de intento, instante UTC de observación y categoría. No registra cuerpos de
error, excepciones remotas completas, headers sensibles ni secretos. El reloj UTC,
monotónico, transporte y espera son inyectables. `metadata` pertenece al cliente;
su retención operativa deberá acotarse en la futura orquestación.

## Normalización y tiempo

Kline: `[open_time, open, high, low, close, volume_base, close_time, volume_quote]`.
Se exige lista de ocho campos, máximo 500 filas, timestamps enteros estrictos no
negativos y representables (bool/cadenas/float rechazados). Conversión desde epoch
mediante timedelta entero, sin paso por timestamp float. Dinero desde cadena, entero
o Decimal finito; sin paso por float, precios positivos y volúmenes no negativos.
Se construye y valida MarketCandle, incluidas las relaciones OHLC.

Apertura exactamente a medianoche UTC. Se acepta cierre exclusivo en la medianoche
siguiente, **observado realmente**, o cierre inclusivo un milisegundo antes,
**compatibilidad cubierta solo sintéticamente**. Este último se normaliza explícitamente
al exclusivo. Cualquier otro cierre/duración/desalineación se rechaza.

El servicio consulta primero la hora MEXC y fija un corte inmutable antes de klines.
Excluye cierres posteriores al corte, aunque el procesamiento atraviese medianoche.
Rechaza aperturas futuras, duplicados contradictorios y huecos; ordena y deduplica
duplicados idénticos. No imputa ni rellena precios. Exige los últimos 21 cierres diarios
consecutivos y el cierre de la última medianoche UTC esperada según el corte.
Una respuesta antigua produce MARKET_STALE, sin elegir silenciosamente otra ventana.
Inmediatamente después de medianoche puede faltar la nueva vela: se informa error;
no se ha aprobado una gracia de disponibilidad ni una tolerancia de reloj definitiva.

Se distinguen candle_date, cierre, corte del servidor, adquisición local de respuesta
y registro real después del commit. `server_offset_seconds` es diferencia observada
servidor menos recepción local, influida por latencia; no mide offset exacto ni modifica
el reloj del sistema. `historical_snapshot(cutoff=...)` usa un reloj efectivo explícito,
consulta SQLite y excluye el futuro; no contacta MEXC ni funciona como fallback live.
`check_age(candle, reference=..., tolerance=...)` es pura, exige tolerancia del llamante
y rechaza referencias anteriores al cierre. No usa `now()` ni fija 24 h como política.

## Indicadores

Funciones puras con exactamente 21 cierres validados y consecutivos:

- 20 rendimientos cronológicos: `C[t] / C[t-1] - 1`.
- SMA20: suma de los últimos 20 cierres dividida entre 20, excluyendo el primero.
- Distancia: `close / sma20 - 1`, sin multiplicar por 100.
- Volatilidad: desviación estándar muestral de los 20 rendimientos, `ddof=1`, sin anualizar.

Divisiones y SMA en un Context Decimal nuevo de 50 dígitos, independiente de precisión,
redondeo, exponentes y traps externos. Rendimientos y distancia se convierten a float
explícitamente después del cálculo Decimal; `statistics.stdev` recibe los 20 float.
Se rechazan salidas no finitas o incompatibles con MarketSnapshot. Las pruebas usan
referencias racionales independientes y tolerancia absoluta 1e-15 para float; SMA de
los casos comprobados es exacta. No se garantiza exactitud arbitraria para números de
más de 50 cifras. Paridad exacta con notebooks/escaladores pendiente de integración LSTM.
No se aplica estrategia, escalado, fit ni inferencia; no cambian las fórmulas congeladas.

## Persistencia y servicio

Secuencia: hora → klines → normalización → exclusión de abiertas → continuidad y
actualidad → snapshot → transacción corta del lote → resultado Acquisition.
Reglas y ticker se consultan por separado; construir un snapshot no requiere exchangeInfo.
HTTP, reintentos y esperas terminan antes de abrir `transaction(engine)`/BEGIN IMMEDIATE.
Todas las velas cerradas válidas recibidas se guardan en un solo lote atómico;
el resultado separa las 21 predictivas del lote cerrado completo. Reinserción idéntica
es idempotente, conflicto no sobrescribe evidencia y revierte el lote entero.
No hay nuevas tablas, migraciones, carteras, sesiones financieras ni predicciones.

## Reglas BTCUSDT observadas realmente

Observación: **2026-11-29 04:13:49.775540 UTC** (28 de noviembre local UTC−6).
[Evidencia real](evidence/market-009-connectivity-external.json).

| Campo | Valor observado |
|---|---|
| symbol / baseAsset / quoteAsset | BTCUSDT / BTC / USDT |
| status / isSpotTradingAllowed / tradeSideType | `"1"` / true / 1 |
| baseAssetPrecision / quotePrecision / quoteAssetPrecision | 8 / 2 / 2 |
| baseSizePrecision | 0.000001 BTC, mínimo documentado; incremento sin confirmar |
| quoteAmountPrecision / quoteAmountPrecisionMarket | 1 / 1 USDT, importes mínimos documentados |
| maxQuoteAmount / maxQuoteAmountMarket | 4000000 / 4000000 USDT |
| orderTypes | LIMIT, MARKET, LIMIT_MAKER |
| filters | PERCENT_PRICE_BY_SIDE: bidMultiplierUp=0.005, askMultiplierDown=0.005 |
| makerCommission / takerCommission | 0 / 0.0005 |

Campos opcionales ausentes permanecen ausentes; cero no equivale a ausencia. Montos y
comisiones conocidos se convierten a Decimal; precisiones son enteros de 0–30 como
límite técnico de validación. Estados 2/3 y spot deshabilitado se conservan como datos,
sin autorización financiera. Los filtros se preservan sin derivar reglas inventadas.
No se observaron LOT_SIZE, PRICE_FILTER ni MIN_NOTIONAL. Se deberán verificar incrementos,
redondeo y aplicabilidad de reglas antes del simulador. Las comisiones publicadas no
sustituyen la comisión académica congelada del 0%.

## Diagnóstico y resultados reales

Desde `backend/`, invocación voluntaria, sin cargar archivos .env:

```powershell
..\.venv\Scripts\python.exe -m app.market.diagnostics --output ../docs/evidence/market-diagnostic.json
```

Crea una ubicación única `.cache/market-diagnostic-<uuid>/market.sqlite3` en D: en este
equipo; migra con Alembic, comprueba ausencia de nuevas operaciones, adquiere la ventana,
consulta reglas/ticker y comprueba persistencia tras reabrir conexiones. Restaura SQLITE_PATH
del proceso, no abre la base habitual. La base desechable permanece ignorada; no se borra
ninguna caché. Código de salida 0 si verificado, 1 ante MarketError o fallo diagnóstico
conocido de persistencia/comparación. Un fallo interrumpe
el flujo y conserva metadatos, sin enviar las demás solicitudes. No se invoca en imports,
FastAPI ni Pytest; las pruebas del diagnóstico inyectan únicamente MockTransport.

- Sandbox: tres intentos a `/time`, fallo de conectividad sin respuesta HTTP.
  [Informe conservado](evidence/market-009-connectivity.json).
- Fuera del sandbox, autorización restringida a este diagnóstico: cuatro GET reales,
  todos HTTP 200 al primer intento, sin proxy ni evasión. UTC 04:13:41–04:13:50 del
  29 de noviembre de 2026. Latencias aproximadas: time 1125 ms, klines 203 ms,
  exchangeInfo 7813 ms, ticker 234 ms.
- 22 velas recibidas, 21 cerradas, ventana 2026-11-08 a 2026-11-28.
  Corte servidor 2026-11-29 04:13:41.396000 UTC. Convención observada: cierre exclusivo.
- Último precio público: 59307.3 USDT observado a las 04:13:50.018219 UTC;
  cierre diario 59376.18 USDT. Son observaciones distintas, ninguna garantiza ejecución.
- Snapshot: SMA20 64457.283; distancia -0.07882899749280466;
  volatilidad20 0.02334816787181154. Los 20 rendimientos están en el JSON de evidencia.
- Base temporal migrada e958db89272a: 21 inserciones, 21 recuperadas, cero reinserciones,
  snapshot reconstruido idéntico, integrity_check=ok, foreign_keys=1, sin violaciones;
  las nueve tablas ajenas a mercado tienen cero filas. No es backtesting ni rentabilidad.

Estos resultados corresponden al diagnóstico 009 original. La reinserción se comprobó
contra lo recuperado entonces; no acredita igualdad integral con el lote HTTP original.
Esa limitación motivó la corrección 009.1 descrita arriba.

## Pruebas y límites

134 pruebas nuevas sintéticas en `test_market.py` y `test_market_service.py`, sin Internet:
transporte seguro, categorías/reintentos/bloqueos, tiempos, Decimal, indicadores con
referencia independiente, reglas/ticker, servicio, idempotencia, rollback, reapertura,
reconstrucción y ausencia de transacciones durante HTTP/esperas. Se conservan las 335
anteriores. Resultados finales y árbol en [informe de revisión](market-009-review.md).

Implementación 009/009.1 y ADR-010 aprobados en 009.2. No se completan los nueve escenarios
del agente: faltan orquestación, eventos operativos, pausa/stop, autenticación, LSTM,
Ollama, riesgo, Paper Trading, UI integrada y evaluación. No se aprueba ningún parámetro
financiero pendiente, ni se avanza al Prompt 010. C: estaba por debajo de 4 GiB;
no se instalaron paquetes ni se realizaron descargas importantes. HTTPX/httpcore/certifi
se movieron a requirements de ejecución conservando sus versiones; anyio/idna/h11 ya
estaban allí. La advertencia HTTPX/TestClient permanece visible.
