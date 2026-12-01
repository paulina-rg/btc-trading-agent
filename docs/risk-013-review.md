# Entrega Prompt 013 — motor determinista de riesgo

## Alcance y estado

Implementado `app/risk` como motor puro compartible por Live Paper y Historical
Replay. Configuración tipada e inmutable risk-v1, contratos internos, escenarios
de costos, dimensionamiento, validación de cartera/exposición/tiempo, bloqueo
diario y detección protectora puntual/OHLC. La responsable aprobó expresamente
los valores en Prompt 013; **ADR-014 permanece pendiente de revisión externa**.
Sin autorización operativa, órdenes, cartera modificada, broker, endpoints,
scheduler, inferencias LLM nuevas, consultas nuevas al mercado o avance a 014.

Inicio: `main`, HEAD y origin/main locales coincidentes con
`061933ad865d1113abdc4da47736da77d7bc3c09`, árbol limpio. No había rebase activo;
la pestaña del IDE no se tomó como evidencia de uno. Sin git add/commit/push,
cambio de ramas, historia, remotos, autoría o credenciales. Rama protegida backup
conservada. No se hizo fetch: sincronía verificada respecto a origin/main local.

## Política efectiva y aritmética

BTCUSDT Spot, capital inicial 50000 USDT, presupuesto de pérdida 1%, SL 4%, TP 8%,
exposición 50%, pérdida diaria 2%, máximo 86400 s desde cierre diario y última
vela correcta; slippage 0.05% por lado; comisiones OFFICIAL 0% y SENSITIVITY 0.05%.
Una posición long-only, sin cortos/leverage/recompra; STOPPED inicial, Paper-only.
Diario UTC, supervisión futura 60 s sin implementarla; ambos niveles OHLC sin
orden temporal: SL primero. Escenario fijado por contexto, nunca por LLM.

Identificador verificable de configuración validada (SHA-256):
`e4b2d9c07e301b919560f57fd55491f54722e99d49288c34c1730c50ce2f1c66`.

Las [fórmulas completas y justificación](risk-engine.md) definen entrada adversa,
comisiones USDT, venta al stop adversa y beneficio neto al TP. Contexto Decimal
local nuevo de 100 dígitos, sin alterar contexto global. Cantidad se redondea
hacia abajo al incremento, nunca al alza para mínimos. Precios, comisiones e
importes no se cuantizan a centavos en planificación; la precisión monetaria es
metadato separado. El broker futuro deberá revalidar con sus importes efectivos.
Se comprueban de nuevo mínimos/máximos, débito, saldo, pérdida y exposición final.
Slippage informativo no vuelve a descontarse. No se garantiza pérdida máxima.

## Ejemplos sintéticos reproducibles

Ambos parten de equity/cash=50000, BTC=0 y referencia=60000 USDT. Reglas de prueba:
step=0.000001 BTC, mínimo=0.000001 BTC/1 USDT, máximo=4000000 USDT. La frescura
de 60 s en fixture es sintética, sin aprobar un umbral operativo. No son órdenes
o rendimientos históricos. Oracle independiente con Fraction en las pruebas.

| Resultado | OFFICIAL | SENSITIVITY |
| --- | --- | --- |
| Presupuesto USDT | 500 | 500 |
| Entrada estimada USDT/BTC | 60030 | 60030 |
| Stop / objetivo USDT/BTC | 57628.8 / 64832.4 | 57628.8 / 64832.4 |
| Venta estimada al stop | 57600.9856 | 57600.9856 |
| Cantidad BTC autorizada | 0.205760 | 0.200897 |
| Débito USDT | 12351.7728 | 12065.876833455 |
| Comisión de compra USDT | 0 | 6.029923455 |
| Pérdida estimada al stop USDT | 499.999762944 | 499.9983585253416 |
| Beneficio estimado al TP USDT | 981.471866688 | 945.7364508408657 |
| Efectivo restante USDT | 37648.2272 | 37934.123166545 |
| Exposición posterior, aproximada | 24.69424865% | 24.11345464% |
| Relación neta beneficio/riesgo, aproximada | 1.962944664 | 1.891479111 |

La pérdida queda por debajo de 500 bajo el modelo definido; débito dentro de
cash y capital comprometido <=50%; exposición usa patrimonio reducido por costos.
Números exactos y contexto completo: [dimensionamiento](evidence/risk-013-sizing.json).

## Límites diarios, exposición y protección

Referencia 50000: equity 49001 no bloquea; 49000 y 48000 bloquean; 51000 no
bloquea desde estado inicial. Recuperarse de 49000 a 50000 conserva bloqueo.
Pérdida no realizada incluida mediante patrimonio total. Referencia ausente,
incoherente, de otra identidad/modo/política o día incompatible impide autorización.
Cambio UTC exige nueva referencia; serialización conserva estado, sin implementar
persistencia/recuperación SQLite tras reinicio. [Ejemplos](evidence/risk-013-limits.json).

Se diferencian capital comprometido, valor de mercado, patrimonio tras costos y
fracción de exposición. Exceso posterior bloquea sin liquidación automática.
No se reduce silenciosamente SELL: cierre completo o rechazo por step/máximos.

SL y TP se definen antes de autorizar entrada; planes incompatibles o ausentes
rechazan. Detección independiente conserva causa, nivel/precio/instantes/estado.
OHLC exige vela terminada y posición/protección durante todo el intervalo;
SL primero si ambos extremos alcanzados sin cruce previo de apertura. Apertura
cruzada se distingue; bajo SL marca posible gap, sin precio ejecutable inventado.
[Protecciones](evidence/risk-013-protections.json).

STOPPED, PAUSED y límite diario bloquean todas las autorizaciones, incluidas
salidas voluntarias/protectoras. La detección conserva intención separada de la
propuesta original; un HOLD no se convierte en SELL. Las excepciones y prioridad
definitiva siguen pendientes. Bloquear salidas puede dejar exposición abierta:
no se afirma garantía de protección. Elegible en detección no autoriza ejecución
ni certifica frescura/reglas; todas las detecciones llevan authorized=false.

## Mercado y limitaciones operativas

Se consultó documentación oficial MEXC, sin nuevas solicitudes de mercado:
[exchangeInfo](https://mexcdevelop.github.io/apidocs/spot_v3_en/#exchange-information).
`baseSizePrecision` es mínimo documentado, sin equivalencia demostrada a stepSize.
Precisión de cantidad, incremento, mínimo, importe mínimo/máximo y precisión
monetaria son conceptos separados. El adaptador conserva mínimos/metadatos,
devuelve restricciones no verificadas y no autoriza con evidencia histórica 009.
No se certifican reglas operativas actuales. Ticker aporta adquisición local,
sin garantía de último intercambio; adaptador deja frescura sin política aprobada.

Pendientes: excepciones protectoras durante bloqueo/PAUSED, frescura máxima del
ticker, precio ejecutable de gaps, persistencia de planes/bloqueos, monitor,
revalidación transaccional, reconciliación financiera, PaperBroker, valoración o
liquidación final del replay y evaluación de rentabilidad. El esquema diario por
vela podría requerir extensión explícita para salidas intradiarias: no se duplican
ciclos diarios ni se alteran índices. No se cambió modelo, estrategia o resultados
académicos. No se declaran puntos de rúbrica obtenidos.

## Archivos y reproducción

Nuevos: `backend/app/risk/{__init__,config,types,market,daily,protection,engine}.py`,
`backend/tests/unit/test_risk.py`, `config/risk.json`, `scripts/verify-risk-013.py`,
`scripts/risk-013-evidence.py`, `scripts/package-review-013.py`, este informe,
`docs/risk-engine.md` y cuatro archivos `docs/evidence/risk-013-*.json`.
Modificados: README, risk-policy, architecture, decisions, development-status,
requirements, traceability, evaluation-protocol y academic-rubric. Actualizaciones
separadas y vigentes, sin reescribir evidencia ni aprobar pendientes históricos.

Desde raíz, PowerShell, entorno existente Python 3.12.10:

```powershell
.\.venv\Scripts\python.exe scripts/risk-013-evidence.py
.\.venv\Scripts\python.exe scripts/verify-risk-013.py
.\.venv\Scripts\python.exe scripts/package-review-013.py
```

Registros completos de comprobación en `.cache/risk-013/`, fuera del ZIP/Git.
Resultados finales exactos y versiones en
[verificación](evidence/risk-013-verification.json). La suite conserva las 1026
pruebas anteriores y añade 136 de riesgo, incluidas fórmulas racionales,
fronteras/variaciones sistemáticas, transiciones completas y protección. El primer
pase tuvo 1146 totales/120 de riesgo; se añadieron 16 fronteras y revalidación
independiente de política antes de repetir los modos finales.

Se conservan las advertencias HTTPX/TestClient y Pydantic por mutaciones
deliberadas de fixtures de forecasting/riesgo. Bajo -O se conserva el aviso de
pytest sobre asserts ajenos a módulos de prueba; el motor no usa asserts de
validación. No se instalaron paquetes para eliminarlas.

Espacio al comenzar trabajo: C 5222195200 bytes, D 298133340160 bytes. Mediciones
inicial/final del pase final en verificación JSON; mínimo permanente 4 GiB en C,
temporales/cachés en D. No se descargaron dependencias o modelos ni se detuvieron
procesos ajenos.

Pase final: C inicial 5231411200, final 5226496000 bytes; D inicial 298024681472,
final 298026303488 bytes. C final del pase equivale aproximadamente a 4.87 GiB,
por encima del mínimo de 4 GiB. Medición adicional al cerrar documentación en el
campo workspace_final_disk del JSON de verificación.

## ZIP y estado Git final

Destino solicitado: `D:\GitHub\btc-trading-agent-review-013.zip`. Se prepara primero
en `.cache/` sin sobrescribir ZIP anteriores, con inventario versionable, CRC,
comparación byte por byte y escaneo de patrones de secretos. Se excluyen .git,
entornos, node_modules, builds, cachés, bases/WAL/SHM, .env reales, logs, temporales,
ejecutables, instaladores, datos completos y pesos Ollama. Los cinco artefactos
LSTM aprobados sí forman parte de la entrega versionable.

SHA-256 exacto en el archivo externo adyacente
`D:\GitHub\btc-trading-agent-review-013.zip.sha256` y en
`.cache/013-package-result.json`, entregado también en la respuesta final. El hash
del ZIP se mantiene fuera de su propio contenido para evitar autorreferencia;
el informe incluido permanece idéntico al archivo fuente tras empaquetar.

Git queda con cambios de trabajo de esta etapa para revisión, sin stage/commit/push.
El ZIP se genera después de las siguientes comprobaciones finales.

## Resultados finales verificados

| Modo / comprobación | Resultado |
| --- | --- |
| Pytest normal | 1162 aprobadas, 0 fallos, 53.37 s |
| APP_ENV inicialmente inválido | 1162 aprobadas, 0 fallos, 54.11 s |
| APP_API_PREFIX inicialmente inválido | 1162 aprobadas, 0 fallos, 54.01 s |
| Riesgo con Python -O | 136 aprobadas, 0 fallos, 0.60 s |
| Ruff check / format --check backend | Correctos |
| Ruff check / format --check tres scripts nuevos | Correctos |
| pip check | Correcto, sin dependencias rotas |
| Cinco artefactos LSTM / paridad congelada | Hashes y paridad correctos |
| Alembic check en base temporal | Sin nuevas operaciones de migración |
| SQLite integrity_check / foreign_key_check | ok / sin violaciones |
| Registros operativos en base diagnóstica temporal | 0 |
| 129 rutas protegidas contra bytes HEAD | Todas idénticas |
| 12 hashes congelados 011.7 | Todos correctos |
| Evaluadores offline compatibility / known / new | Los tres correctos |
| git diff --check con cr-at-eol | Correcto |

Los tiempos de tabla son los de pytest, distintos del tiempo de proceso registrado
en JSON. Todas las suites completas conservaron las 1026 pruebas anteriores.
Normal presenta tres advertencias descritas arriba; -O añade la advertencia propia
de pytest y no ejecuta la prueba de forecasting que genera su advertencia de
serialización, por lo que también registra tres. Git conserva sus avisos CRLF/LF
en cinco documentos: se reportan y no se realizó renormalización global.

La comprobación de paridad es offline sobre la fixture congelada e incluye
inferencia LSTM local de verificación exigida por el prompt; no se hicieron
pronósticos operativos nuevos ni inferencias LLM. Metadatos/correspondencia de la
predicción persistida, roundtrip y 21 velas completos correctos. Código forecasting,
market, LLM, prompts/perfiles/rúbricas, evidencias históricas, autenticación,
contratos públicos, frontend, dependencias, ORM y migraciones conservados.

La revisión de secretos se limita al inventario permitido, patrones conocidos de
tokens/claves privadas y revisión del diff; no se presenta como detector universal
ni auditoría exhaustiva. El empaquetador verifica contenido fuente, CRC e igualdad
de cada archivo. Hash de ZIP se entrega externamente por la autorreferencia
explicada arriba. No hubo fallos en las verificaciones finales; el primer comando
de pytest desde raíz falló al resolver `app`, y se corrigió usando cwd `backend`
sin cambiar configuración. Se corrigieron avisos Ruff de archivos nuevos antes
del pase final; no se formatearon indiscriminadamente archivos aprobados.
