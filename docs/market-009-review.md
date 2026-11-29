# Informe de revisión — Prompt 009

## Consolidación 009.2

La responsable confirmó revisión externa satisfactoria de 009/009.1 y aprobó la
integración pública MEXC. 87 archivos con CRC correcto; frente al ZIP 009: 77 idénticos,
nueve modificados, uno añadido, ninguno eliminado. Ejecución independiente: **501
passed en 20.88 s**, 32 regresiones nuevas respecto a las 469 de 009. Entorno externo:
Python 3.13.5, Pydantic 2.13.5, SQLAlchemy 2.0.50, Alembic 1.18.4, FastAPI 0.128.2,
HTTPX 0.28.1. Es evidencia comunicada por la responsable, separada de las tres ejecuciones
Windows oficiales de 009.1 conservadas abajo; no se modifican versiones instaladas.

Cliente consolidado: GET /api/v3/time, /api/v3/klines, /api/v3/exchangeInfo y
/api/v3/ticker/price. Normalización OHLCV diaria UTC, exclusión de abiertas, continuidad
y detección de datos obsoletos; 20 rendimientos simples a partir de 21 cierres, SMA20,
distancia relativa y volatilidad muestral. Persistencia atómica/idempotente y comparación
integral del lote original completo. ADR-010 aprobado, 009.1 como actualización del mismo
ADR. Los cuatro HTTP 200 reales son evidencia histórica de 009; no se les atribuye
retroactivamente la comparación integral añadida en 009.1. Sin consultas externas nuevas.

Antes de editar, main y HEAD ee2fcf72fe434c20ba0ee834f92d900d95b4a391 comprobados;
los 87 archivos coincidían byte por byte con ZIP 009.1 aprobado (CRC correcto, SHA-256
e27654307ecf04899ddb5fcefbb1d17963aafffee96738552627af0ce64d94c6). Índice vacío;
los cambios pendientes correspondían a 009/009.1, sin cambios ajenos ni rebase activo.
En esta consolidación solo se actualizan README y los siete documentos autorizados.
Código, pruebas, requirements, evidencias históricas, frontend, contratos, salud, ORM,
migraciones e indicadores permanecen intactos respecto a ZIP 009.1.

### Verificación local 009.2

Entorno Windows oficial conservado: Python 3.12.10, Pydantic 2.14.4, SQLAlchemy 2.0.58,
Alembic 1.20.1, FastAPI 0.165.0 y HTTPX 0.29.0; sin instalar ni actualizar paquetes.

| Comprobación nueva de 009.2 | Resultado observado |
|---|---|
| Pytest completo | 501 passed, 0 failed, 1 warning; 36.88 s |
| pip check | No broken requirements found |
| Ruff check | All checks passed |
| Ruff format --check | 44 files already formatted |
| Alembic en base temporal migrada | No new upgrade operations detected |
| Integridad SQLite temporal | integrity_check=ok; foreign_keys=1; foreign_key_check vacío |
| Comparación con ZIP 009.1 | Solo los ocho documentos autorizados difieren; otros 79 archivos idénticos |
| Código, pruebas, requirements y evidencias | Idénticos byte por byte a ZIP 009.1 |
| Frontend / git diff --check | Sin diferencias / correcto |
| Enlaces locales / patrones de secretos | Sin archivos de destino faltantes ni hallazgos de claves privadas/tokens GitHub |

Advertencia HTTPX/TestClient visible, sin filtros. Esta es una ejecución nueva local;
no se presentan como nuevas las tres ejecuciones de 009.1 ni la ejecución externa.
Todas las bases y temporales de estas verificaciones están en D:, ignorados por Git.
Los 87 archivos de entrega excluyen bases SQLite/WAL/SHM, entornos, cachés y secretos.
No se generan datos financieros ni se consulta MEXC durante las pruebas/consolidación.

Espacio inicial: C: 5026488320 bytes (4.681 GiB), D: 309521182720 bytes (288.264 GiB).
Medición de cierre documental: C: 5030211584 bytes (4.685 GiB), D: 309489672192 bytes
(288.235 GiB). Mínimo 4 GiB en C: conservado; sin limpieza ni descargas.

### Alcance del commit y pendientes

Se incluye únicamente integración MEXC, extensión aprobada del repositorio de mercado,
las tres suites de mercado, requirements reorganizados, .env.example, ocho documentos
y los dos JSON históricos autorizados. Se excluyen bases SQLite/WAL/SHM, .venv, cachés,
temporales, .env reales, secretos y archivos ajenos. Se revisan nombres, contenido,
stat y diff --cached --check antes de un único commit local con mensaje autorizado:
`feat(backend): integrate public MEXC market data`. El hash y estado final se informan
tras crear el commit, sin autorreferencia dentro del mismo. No se ejecuta push.

Pendientes conservados: recuperación y auditoría de artefactos originales del Avance 5;
versiones científicas originales; paridad numérica con notebook e inferencia del ensemble
LSTM congelado; precisión e incrementos MEXC definitivos; selección/pruebas de LLM local;
autenticación; política operativa de reintentos, pausa y stop; scheduler; reconciliación
financiera; parámetros definitivos de riesgo; periodo independiente de evaluación;
advertencia HTTPX; alineación @types/node. No se aprueban parámetros financieros ni
requisitos académicos adicionales, ni escenarios completos del agente por pruebas market.
Siguiente etapa: ensemble LSTM, requiere autorización; no se inicia Prompt 010.

Los estados sujetos a revisión de los informes históricos siguientes se conservan como
antecedentes y quedan sustituidos por la aprobación vigente registrada aquí.

## Fortalecimiento 009.1

La responsable comunicó revisión externa del ZIP 009: 86 archivos íntegros,
469 passed en 12.05 s y arquitectura del cliente aceptada. Se identificó una insuficiencia
diagnóstica: reinsertar los registros recuperados no demuestra su fidelidad respecto al
lote original; el snapshot no detecta cambios en volúmenes ni en todo OHLC. Los resultados
históricos se conservan abajo, con este límite explícito; no reciben garantías retroactivas.
ADR-010 y el fortalecimiento permanecen sujetos a revisión externa.

Cambios: Acquisition.closed_candles conserva el lote original completo cerrado y único;
candles sigue siendo la ventana predictiva de 21. Con 22 cierres se guardan 22 y se usan
21 en indicadores. received_count, closed_count, longitud de ventana e inserted_count
distinguen recepción, deduplicación, selección e inserciones nuevas. El servicio entrega
ambas colecciones de la adquisición original, sin releer SQLite para construirlas.

El diagnóstico reabre conexiones y compara identidades y todos los campos de los contratos
con el original antes y después de reinsertar ese lote, exige cero inserciones, reconstruye
el snapshot desde SQLite y comprueba contadores, PRAGMA y ausencia de registros operativos.
Igualdad numérica Decimal sin float. No se reparan ni sobrescriben discrepancias; el fallo
revierte la comprobación. Validaciones explícitas sin asserts operativos, activas con -O.
Errores conocidos tienen categoría segura, metadatos HTTP y salida 1. verified empieza
en false y se marca true solo después de comprobar y cerrar correctamente la base.
Errores inesperados de programación se propagan sin convertirse en éxito.

Los informes nuevos identifican versión 009.1, las dos colecciones, ventana predictiva,
conteos original/recuperado/final, comparación integral inicial/final y reinserción del
original. No hubo consultas externas nuevas: toda la validación 009.1 usa MockTransport
y SQLite temporal independiente en D:. Los JSON reales históricos y el ZIP 009 permanecen
byte por byte intactos. No se utilizan TE, modelos, escaladores ni datos actuales en pruebas.

Archivos modificados frente al ZIP 009:

- `backend/app/market/{types,service,diagnostics}.py`.
- `backend/tests/integration/test_market_diagnostic_integrity.py` (nuevo).
- `docs/{market-integration,market-009-review,development-status,decisions,traceability}.md`.
- `README.md`: actualizar el conteo de pruebas.

Los 77 archivos originales restantes están intactos, incluidas las 469 pruebas previas,
frontend, contratos públicos, salud, ORM, migraciones, requirements, indicadores,
normalización, cliente y evidencias históricas. No se cambian fórmulas ni selección.

32 regresiones nuevas: 21/22 cierres; lote completo y ventana; comparación integral;
volúmenes base/quote y OHLC alterados (también fuera de la ventana predictiva); faltantes
y adicionales; reinserción de instancias originales; reapertura; Decimal equivalente y
diferencia menor que resolución float; snapshot incompatible; contadores inválidos;
comparación final; rollback; nuevas inserciones indebidas; informe y CLI no exitosos con
metadatos y sin mensajes privados; excepciones inesperadas; python -O; datos persistidos
inválidos; duplicados recibidos; fallo al cerrar la base después de verificarla.

Incidencia de desarrollo: primera ejecución nueva, 25 passed y un fallo en el caso OHLC
de apertura alterada que también violaba el mínimo. Se corrigió el fixture para conservar
coherencia OHLC y comprobar la comparación integral. La ejecución siguiente de las 31
regresiones pasó. Después se añadió el caso de cierre fallido de base. Una ejecución
intermedia completa de 500 pruebas pasó en tres modos; los resultados de la versión
final con 501 pruebas se registran a continuación.

### Verificación final 009.1

| Comprobación de la versión final | Resultado |
|---|---|
| Pytest normal | 501 passed, 0 failed, 1 warning; 218.88 s |
| Pytest APP_ENV=invalid inicialmente | 501 passed, 0 failed, 1 warning; 218.70 s |
| Pytest APP_API_PREFIX=invalid inicialmente | 501 passed, 0 failed, 1 warning; 218.98 s |
| Ruff check | All checks passed |
| Ruff format --check | 44 files already formatted |
| pip check | No broken requirements found |
| Alembic upgrade/check en base temporal independiente | No new upgrade operations detected |
| Integridad referencial temporal | integrity_check=ok; foreign_keys=1; foreign_key_check vacío |
| Archivos protegidos frente a ZIP 009 | 77 archivos originales sin cambios byte por byte |
| Evidencias reales históricas y ZIP 009 | Intactos byte por byte y hash ZIP original conservado |
| diff --check / diff --exit-code -- frontend / índice | Correctos / sin diferencias / sin cambios preparados |
| Enlaces internos y revisión de patrones de secretos | Sin enlaces a archivos faltantes ni hallazgos de claves privadas/tokens GitHub |

Advertencia HTTPX visible en todas las ejecuciones, sin filtros ni paquetes nuevos.
Las duraciones se reportan tal como las emitió Pytest, sin inferir causas de variación.
Sin pruebas ni resultados financieros. No fue necesario repetir conectividad externa.

Entrega: 87 archivos versionables, nueve originales modificados y uno nuevo frente al
ZIP 009; otros 77 idénticos. Archivo `btc-trading-agent-review-009.1.zip`, comprobado
mediante CRC y comparación byte por byte de cada entrada contra su original. Excluye
.git, .venv, node_modules, dist, bases SQLite/WAL/SHM, cachés, secretos y temporales.
El ZIP 009 se conserva; SHA-256 original:
`9b4119737eb2ff4a61cabefd09c60fb0e669b7b0140255023a7c524448ecca05`.

Medición inicial fiable: C: 5038092288 bytes (4.692 GiB), D: 309738360832 bytes
(288.466 GiB). Sin instalaciones, actualizaciones, descargas ni limpieza de cachés.
Medición al cierre documental: C: 5028261888 bytes (4.683 GiB), D: 309521641472 bytes
(288.264 GiB), con el mínimo operativo de 4 GiB en C: conservado.
Temporales de todas las verificaciones en D:. ZIP solicitado:
`D:\GitHub\btc-trading-agent-review-009.1.zip`; se conserva el ZIP 009.

Rama main, HEAD ee2fcf72fe434c20ba0ee834f92d900d95b4a391. El estado inicial era la
entrega 009 sin consolidar en Git, con sus 86 archivos iguales al ZIP 009; no era un
working tree limpio. Se conservan esos cambios y se añaden solo los aquí descritos,
sin preparar índice ni git add, commit o push. Sin cambios a ramas, historial, remotos,
credenciales ni backup/before-author-correction. Sin rebase activo comprobado en 009.

Pendientes conservados: paridad LSTM con notebook, precisión/incrementos definitivos
MEXC, límites y reconciliación financiera, política operativa de reintentos/pausa/stop,
advertencia HTTPX y alineación @types/node. La comparación completa se limita a la base
diagnóstica aislada; registros adicionales legítimos de una base operativa se rechazan.
La prueba -O altera exclusivamente su base sintética. No se instaló nada ni se implementó
trading real/Paper, cartera operativa, Ollama, autenticación, scheduler o ciclo del agente.
No se aprueban parámetros financieros ni se avanza al Prompt 010.

## Informe histórico 009

Los apartados siguientes y el árbol de 86 archivos describen la entrega original 009.
La entrega 009.1 incorpora además el nuevo archivo de regresiones enumerado arriba.

Implementación del 28 de noviembre de 2026 (UTC−6); diagnóstico externo del 29 a las
04:13 UTC. Diseño e implementación sujetos a revisión técnica externa; sin aprobación
académica ni de parámetros financieros pendientes. [Diseño completo](market-integration.md).

## Implementación y endpoints

Nuevo módulo `backend/app/market/`: configuración independiente, HTTPX síncrono,
errores tipados, resultados internos, normalización estricta, funciones puras de
indicadores, servicio transaccional y diagnóstico voluntario. Única extensión existente:
`MarketRepository.candles_through(day, limit=22)`, consulta acotada por fecha inclusiva.
No se cambian las interfaces anteriores, contratos, salud, ORM ni migraciones.

GET públicos exclusivos en https://api.mexc.com:

| Método del cliente | Endpoint | Parámetros |
|---|---|---|
| server_time | /api/v3/time | Ninguno |
| daily_klines | /api/v3/klines | BTCUSDT, 1d, limit 1–500 (22 iniciales) |
| symbol_rules | /api/v3/exchangeInfo | symbol=BTCUSDT |
| ticker | /api/v3/ticker/price | symbol=BTCUSDT |

No se añaden endpoints HTTP a FastAPI. TLS activo, sin redirects, proxies del entorno,
autenticación MEXC ni llamadas implícitas. Configuración técnica propuesta: 10 s,
tres intentos totales, esperas 1/2 s; solo timeout/red/5xx se reintentan. Certificados
inválidos, acceso, otros 4xx, redirects y formato inválido no se reintentan. 429 bloquea
el mismo cliente durante Retry-After y sin plazo si inválido/ausente; 418 lo bloquea.
Los detalles y correspondencia futura de eventos están en el documento de integración.

Corte MEXC anterior a adquisición; timestamps ms enteros convertidos sin float;
intervalo interno diario UTC semiabierto. Convención exclusiva observada realmente;
inclusiva de último milisegundo soportada solo mediante pruebas sintéticas. Abiertas
excluidas, futuras/huecos/conflictos rechazados, idénticas deduplicadas. Última vela
esperada exigida sin gracia aprobada. Reloj efectivo y tolerancia histórica explícitos.

21 cierres consecutivos generan 20 rendimientos simples `C[t]/C[t-1]-1`; SMA de los
últimos 20, distancia `close/sma-1`, volatilidad muestral `ddof=1`, sin anualizar.
Decimal con Context nuevo de 50 dígitos; conversión explícita a float de indicadores
relativos. Referencias racionales independientes con tolerancia absoluta 1e-15.
Sin inferencia, ajuste, escaladores, estrategia ni utilización de TE.

## Evidencia sintética y real

| Verificación | Resultado observado |
|---|---|
| Base inicial, Python 3.12.10 | 335 passed, 0 failed, 1 warning; 23.46 s |
| Pytest final normal | 469 passed, 0 failed, 1 warning; 11.17 s |
| Pytest APP_ENV=invalid inicial | 469 passed, 0 failed, 1 warning; 12.72 s |
| Pytest APP_API_PREFIX=invalid inicial | 469 passed, 0 failed, 1 warning; 12.76 s |
| Nuevas pruebas | 121 unitarias y 13 de integración, todas sintéticas sin Internet |
| Ruff check | All checks passed |
| Ruff format --check | 43 files already formatted |
| pip check inicial/final | No broken requirements found |
| Alembic en base diagnóstica temporal | upgrade head y check: No new upgrade operations detected |
| Integridad real SQLite | integrity_check=ok, foreign_keys=1, foreign_key_check vacío |
| Contratos, API/salud, ORM, migraciones, modelo, frontend | Sin diferencias frente a HEAD |

Advertencia conservada: StarletteDeprecationWarning por HTTPX en TestClient; sin filtros,
HTTPX2 ni cambios a dependencias. Las 335 pruebas previas se conservan intactas.

La ejecución sintética usa MockTransport y bases temporales migradas en D:. Cubre
límites/configuración/seguridad, reintentos y agotamiento, bloqueos 429/418, TLS y
redirects, errores JSON/estructura/símbolo, ocho campos, exactitud Decimal, tiempos,
continuidad, obsolescencia, fórmulas, reglas opcionales/no operativas, ticker, flujo
completo, ausencia de fallback, rollback a mitad del lote, conflictos, idempotencia,
reapertura y reconstrucción, HTTP/esperas sin transacciones y diagnóstico simulado.
No hay dependencias LSTM/LLM ni ejecución financiera invocadas por el módulo.

La primera prueba real dentro del sandbox falló por conectividad sin respuesta HTTP;
se conservan tres intentos a time en
[evidencia del sandbox](evidence/market-009-connectivity.json).
El diagnóstico autorizado fuera del sandbox obtuvo cuatro HTTP 200 al primer intento:
[evidencia externa](evidence/market-009-connectivity-external.json), aproximadamente 14 KB.
No se usaron VPN, proxies alternativos ni fuentes sustitutas.

22 velas recibidas, 21 cerradas; ventana 2026-11-08–2026-11-28. Cierre 59376.18 USDT,
SMA20 64457.283, distancia -0.07882899749280466 y volatilidad20 0.02334816787181154.
Ticker separado 59307.3 USDT observado a 2026-11-29 04:13:50.018219 UTC, sin timestamp
de último intercambio ni garantía de ejecución. Esta adquisición no es backtesting.

Reglas observadas: estado `"1"`, BTC/USDT, precisiones 8/2/2; baseSizePrecision
0.000001, mínimos de importe 1/1, máximos 4000000/4000000, tradeSideType=1,
spot permitido, tipos LIMIT/MARKET/LIMIT_MAKER. Único filtro PERCENT_PRICE_BY_SIDE,
bid/ask 0.005. Maker 0, taker 0.0005; comisión académica 0% intacta. No se inventaron
LOT_SIZE/PRICE_FILTER/MIN_NOTIONAL ni incrementos de cantidad/precio.

Persistencia real en `.cache/market-diagnostic-074b51b413904eb997c29acce7059f9f/market.sqlite3`,
independiente de la base habitual, migrada e958db89272a. 21 insertadas y recuperadas,
cero reinserciones, snapshot idéntico tras reabrir conexiones; todas las otras nueve
tablas sin filas. Base ignorada y excluida del ZIP. No se han borrado archivos/cachés.

## Dependencias, almacenamiento y Git

HTTPX==0.29.0, httpcore==1.0.9 y certifi==2026.11.20 se movieron de requirements-dev.txt
a requirements.txt sin cambiar versiones. anyio, idna y h11 ya estaban en ejecución.
Desarrollo conserva `-r requirements.txt`; no hay duplicados ni dependencias transitivas
de ejecución faltantes según metadatos instalados y pip check. No se instaló ni actualizó
ningún paquete. No se añadieron Pandas, NumPy, PyTorch, Joblib, CCXT ni SDK adicionales.

| Unidad | Inicial, bytes (GiB) | Medición de cierre, bytes (GiB) |
|---|---|---|
| C: | 4177776640 (3.891) | 5033107456 (4.687) |
| D: | 309811744768 (288.535) | 309738680320 (288.467) |

Medición fiable mediante `shutil.disk_usage`; Get-PSDrive no mostró cantidades y CIM
fue denegado en sandbox. Inicial por debajo de los 4 GiB: sin instalaciones ni descargas
importantes. La variación de C: es externa al trabajo, sin limpieza atribuida. La suite
base inicial utilizó temporal predeterminado; las comprobaciones nuevas usan D:.

Ruta D:\GitHub\btc-trading-agent; rama main; HEAD
`ee2fcf72fe434c20ba0ee834f92d900d95b4a391`, limpio al iniciar. No había rebase activo,
aunque la pestaña del IDE mencionaba git-rebase-todo. Al entregar hay cambios de mercado,
pruebas, requirements, .env.example y documentación, sin preparar en el índice.
Sin git add, commit, push, modificación de historia, ramas, remotos, credenciales ni
backup/before-author-correction. Frontend aprobado conservado.

## Límites y entrega

ADR-010 sujeto a revisión externa. Sin tolerancia operativa definitiva de reloj,
gracia de medianoche, antigüedad financiera de 24 h aprobada, política persistente de
bloqueos entre clientes, rangos históricos ni incrementos definitivos para simulación.
Los metadatos por cliente permanecen en memoria; la futura orquestación deberá acotar
su retención. Paridad con notebooks/artefactos pendiente de LSTM. Evidencia CP-01/02
parcial: no hay nueve escenarios completos ni pausa/eventos operativos del agente.

No se implementaron trading real, Paper Trading, carteras/sesiones operativas, inferencia,
Ollama, autenticación, scheduler, riesgo, ciclo del agente ni evaluación. No se avanzó
al Prompt 010. No se aprobaron pendientes financieros ni se alteró el modelo congelado.

ZIP solicitado: `D:\GitHub\btc-trading-agent-review-009.zip`, con código versionable,
frontend aprobado, módulo market, pruebas, configuraciones, documentación y dos informes
pequeños: 86 archivos. Excluye .git, .venv, node_modules, dist, bases/WAL/SHM, cachés, temporales,
.env reales, secretos e históricos grandes. Se comprueban CRC e igualdad byte por byte
contra cada original. El árbol siguiente enumera los archivos reales de entrega.

Auditoría documental: enlaces locales existentes, sin espacios al final de línea ni
hallazgos en patrones de claves privadas/tokens GitHub. Cierre transitivo de requirements
completo según metadatos instalados para Python 3.12/Windows. `git diff --check` correcto,
índice sin cambios preparados y comprobación `git diff --exit-code -- frontend` correcta.
Los avisos Git sobre CRLF/LF en documentos son visibles; no se cambia configuración Git.

<!-- TREE_009 -->

```text
├── .env.example
├── .gitattributes
├── .gitignore
├── AGENTS.md
├── README.md
├── artifacts/
│   └── README.md
├── backend/
│   ├── alembic.ini
│   ├── app/
│   │   ├── __init__.py
│   │   ├── api/
│   │   │   ├── __init__.py
│   │   │   ├── router.py
│   │   │   └── routes/
│   │   │       ├── __init__.py
│   │   │       └── health.py
│   │   ├── core/
│   │   │   ├── __init__.py
│   │   │   └── config.py
│   │   ├── db/
│   │   │   ├── __init__.py
│   │   │   ├── base.py
│   │   │   ├── finalization.py
│   │   │   ├── models.py
│   │   │   ├── repositories.py
│   │   │   ├── session.py
│   │   │   └── types.py
│   │   ├── main.py
│   │   ├── market/
│   │   │   ├── __init__.py
│   │   │   ├── client.py
│   │   │   ├── config.py
│   │   │   ├── diagnostics.py
│   │   │   ├── errors.py
│   │   │   ├── indicators.py
│   │   │   ├── normalization.py
│   │   │   ├── service.py
│   │   │   └── types.py
│   │   └── schemas/
│   │       ├── __init__.py
│   │       ├── agent.py
│   │       ├── common.py
│   │       ├── decision.py
│   │       ├── events.py
│   │       ├── health.py
│   │       ├── market.py
│   │       ├── portfolio.py
│   │       ├── prediction.py
│   │       └── trading.py
│   ├── migrations/
│   │   ├── README
│   │   ├── env.py
│   │   ├── script.py.mako
│   │   └── versions/
│   │       └── e958db89272a_initial_persistence_schema.py
│   ├── pyproject.toml
│   ├── requirements-dev.txt
│   ├── requirements.txt
│   └── tests/
│       ├── conftest.py
│       ├── integration/
│       │   ├── test_health.py
│       │   ├── test_market_service.py
│       │   └── test_persistence.py
│       └── unit/
│           ├── test_config.py
│           ├── test_contracts.py
│           └── test_market.py
├── docs/
│   ├── api-contracts.md
│   ├── architecture.md
│   ├── backend-006-review.md
│   ├── data-contracts.md
│   ├── database-design.md
│   ├── decisions.md
│   ├── development-status.md
│   ├── evaluation-protocol.md
│   ├── evidence/
│   │   ├── market-009-connectivity-external.json
│   │   └── market-009-connectivity.json
│   ├── local-development.md
│   ├── market-009-review.md
│   ├── market-integration.md
│   ├── model-contract.md
│   ├── requirements.md
│   ├── risk-policy.md
│   └── traceability.md
└── frontend/
    ├── .gitignore
    ├── eslint.config.js
    ├── index.html
    ├── package-lock.json
    ├── package.json
    ├── src/
    │   ├── App.css
    │   ├── App.tsx
    │   ├── components/
    │   │   └── PlannedComponents.tsx
    │   ├── index.css
    │   └── main.tsx
    ├── tsconfig.app.json
    ├── tsconfig.json
    ├── tsconfig.node.json
    └── vite.config.ts
```
