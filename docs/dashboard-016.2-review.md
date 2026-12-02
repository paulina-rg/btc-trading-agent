# Consolidación definitiva 016.2 — ADR-018

## 1. Confirmación de aprobación

La responsable aprueba expresamente ADR-018 mediante Prompt 016.2 tras revisión
independiente satisfactoria de 016.1. ZIP aprobado: btc-trading-agent-review-016.1.zip,
SHA-256 `8d191d68139654321cbff455ff3591961449cf596a84d34639f347ed68269085`.
Se verificaron localmente CRC, 606 archivos e igualdad inicial con el directorio de trabajo.
No se crea otro ZIP. Los informes 016/016.1 se conservan como evidencia histórica íntegra;
sus estados pendientes describen aquellas entregas, no el estado vigente.

## 2. Alcance de aprobación

Dashboard financiero autenticado exclusivamente Live Paper virtual. Consolidación
documental y nuevas evidencias, verificaciones offline y un único commit local autorizado
que reúne 016/016.1/016.2. Sin modificar código funcional, pruebas, scripts aprobados,
modelos, políticas, dependencias, migraciones o registros. ADR-017 y anteriores intactos.
016 se considera completada con ese commit. 017 es siguiente etapa pendiente de autorización;
018 y 019 pendientes. No se declara finalizado el proyecto.

## 3. Dashboard aprobado

Cinco vistas React/TypeScript: Resumen financiero; Mercado y predicción; Inteligencia
y decisiones; Operaciones y riesgo; Sistema y eventos. Identidad oscura/dorada,
responsividad y gráficas SVG sin dependencias nuevas. Datos financieros persistidos,
contratos tipados, validación de respuestas, Decimal como cadenas con presentación
exacta/porcentajes, UTC, procedencia, paginación, vacíos y datos desactualizados explícitos.
Historial de operaciones y salidas protectoras, configuración financiera de solo lectura,
riesgo efectivo, sesión compartida y controles globales. No se presentan fixtures como
resultados financieros reales. [Diseño y contratos](dashboard.md).

## 4. Correcciones administrativas consolidadas

Reproducción original: STOPPED/generación 3, START pendiente, STOP posterior sin respuesta,
START tardío RUNNING/generación 4. 016 eliminaba indebidamente unknown; 016.1 lo conserva,
bloquea START y permite STOP manual. ControlState distingue observación, generación,
solicitud, ámbito de sesión, secuencia de intención, incidente incierto, ticket causal
y pendientes. ControlCoordinator posee los efectos HTTP; SessionManager lo conserva
entre vistas/revalidación de la misma sesión y descarta ámbitos anteriores en logout/401.
Los controles global/local comparten bloqueo síncrono contra duplicados.

| Acción con sesión verificada | Disponibilidad consolidada |
| --- | --- |
| START | Solo STOPPED/PAUSED suficientemente conocido, fresco, sin preparación/incertidumbre/pendientes incompatibles |
| PAUSE | RUNNING, preparación o incertidumbre; independiente de frescura financiera; bloqueado por PAUSE/STOP pendiente |
| STOP | Global, disponible con preparación, unknown o stale; bloqueado por STOP pendiente |

No hay POST automático, RUNNING optimista o STOP declarado sin confirmación válida.
Una generación superior no demuestra que se resolvió una intención posterior incierta.

## 5. Resultados independientes comunicados

606 archivos, CRC correcto, hashes/tamaños e inventario coincidentes. Frente a 016:
566 idénticos,15 modificados, 25 nuevos, 0 eliminados; 194 backend y 226 evidencias históricas
intactos;129 protegidos, 12 congelados, 5 artefactos y 3 fingerprints correctos; dependencias
y migraciones intactas. Se atribuyen a la revisión externa comunicada por la responsable.

| Prueba externa 016.1 | Resultado comunicado |
| --- | --- |
| control-revision.test.mjs | 22/22, 1.02 s |
| test_dashboard.py | 38 passed, 11.56 s |
| test_dashboard.py -O | 38 passed, 1 warning, 12.86 s |

60 pruebas distintas; el bloque -O repite las mismas 38. Linux/Python 3.13.5/Node 22.16.0,
TypeScript local, sin instalar paquetes ni modificar fuentes. Cinco capturas inspeccionadas:
START tardío, dashboard desactualizado, STOP confirmado, incertidumbre en otra vista y móvil.
No se ejecutaron íntegros full de 1699, frontend de 47, build/CDP ni se inspeccionó la base privada.
No se atribuyen las verificaciones oficiales Windows a esta revisión independiente.

## 6. Resultados oficiales actuales y anteriores

| Ejecución repetida en 016.2 | Resultado observado |
| --- | --- |
| pytest-full | 1699 passed, 5 warnings in 564.85s (0:09:24) |
| pytest-dashboard-optimized | 38 passed, 2 warnings in 9.90s |
| pytest-agent-optimized | 165 passed, 4 warnings in 58.12s |
| pytest-api-optimized | 188 passed, 2 warnings in 35.75s |
| pytest-paper-optimized | 148 passed, 2 warnings in 58.61s |
| pytest-risk-optimized | 175 passed, 3 warnings in 1.01s |
| pytest-live-optimized | 147 passed, 2 warnings in 235.08s (0:03:55) |

[Verificación actual](evidence/dashboard-016.2-verification-20261202T012346.json). Full conserva cinco warnings (cuatro Pydantic ante mutaciones inválidas y uno deprecación Starlette/HTTPX). Bajo -O se agrega PytestConfigWarning; la tabla conserva los conteos de cada bloque. No se ocultaron warnings ni se instalaron dependencias para suprimirlos.

En 016.1 se ejecutaron previamente1699 × 3 (normal, APP_ENV y APP_API_PREFIX inicialmente
inválidos),47 frontend y recorrido Chrome/CDP. En 016.2 se repite una suite completa y
los seis bloques -O solicitados; no se repiten las dos variantes de entorno inválido.
Las pruebas superpuestas no se suman como casos distintos. No hay cambios funcionales.

## 7. Backend y frontend

19 comprobaciones generales finalizaron con exit_code=0: full y seis bloques -O,
Ruff check/format de backend y scripts pertinentes, typecheck/lint/build, 47 pruebas nativas,
pip check, Alembic upgrade/check y diff --check conforme a core.whitespace=cr-at-eol.
La suite nativa incluye 25 pruebas anteriores y 22 de control-revision; verifica allowlist
Vite y errores/sesiones. Sin fuentes modificadas durante las comprobaciones. Se conservan
avisos CRLF→LF históricos de Git. Node 24.22.1 y npm 11.6.2 locales; Python 3.12.10 aprobado.
Los tres evaluadores offline 011.7 retornaron 0 y qualitative_pass=true, sin inferencia nueva.


La verificación reutiliza el verificador aprobado mediante una copia temporal en .cache,
con salida016.2 y sin las dos repeticiones de entorno inválido. El plan de derivación y
hash del harness están en [plan](evidence/dashboard-016.2-verification-plan.json).
No se modifica ningún script o prueba aprobados. TEMP/TMP, SQLite y cachés de tarea en D:.
No se inicia la composición operativa ni se consultan dependencias reales.

## 8. Contratos y verificaciones técnicas

Rutas inspeccionadas directamente en backend/app/api/routes/dashboard.py,
backend/app/dashboard/contracts.py y Page de api/routes/agent.py:

| GET | Parámetros y comportamiento |
| --- | --- |
| /api/v1/dashboard | Sin query; Dashboard agregado pasivo |
| /api/v1/dashboard/decisions/{decision_id} | UUID, sin query; DecisionDetail por cartera;404 si ajeno/ausente |
| /api/v1/dashboard/history/{resource} | decisions/orders/equity/events;limit 1–100 default 50;offset 0–10000 default 0;ASCII enteros, sin duplicados/extras |

Autenticación antes de parámetros y comprobación final de vigencia, sin renovar
inactividad. Contratos/rutas originales y POST `{}` conservados. Lectura persistida,
sin inferencias o adquisición de mercado. Polling pasivo 5 s/2 s durante preparación
observada, suspendido con pestaña oculta, sin solapar consultas periódicas.

La decisión del primer ciclo real tiene prediction_id nulo: se recupera únicamente por
CONTEXT_PREPARED del mismo ciclo/cartera, verificando todos los vínculos y Prediction,
sin elegir arbitrariamente la última predicción ni modificar historia. Se distinguen
último ciclo, decisión, observación, valoración, predicción vinculada y dependencias
registradas. Un dato registrado antiguo no se presenta como cotización actual.

Cookie HttpOnly/SameSite Strict, CSRF en memoria, revocación/401, limpieza financiera,
descarte de sesiones anteriores, foco/visibilidad, Host/Origin, loopback y allowlist Vite
intactos. Ambos gateways LLM excluidos del proxy. Sin tokens en almacenamiento persistente.
Alembic upgrade head/check operó sobre SQLite aislado en D:, sin operaciones pendientes; integrity_check=ok y foreign_key_check vacío. La cartera privada también pasó ambos PRAGMA en conexión mode=ro. [Certificación final previa al commit](evidence/dashboard-016.2-final.json).

## 9. Capturas y evidencias conservadas

016: 25 comprobaciones controladas y 15 capturas.016.1: 15 comprobaciones y 11 capturas,
2 START explícitos,3 STOP explícitos,0 PAUSE, sin reintentos POST o solicitudes externas.
PAUSE se acredita mediante pruebas unitarias; no se atribuye al recorrido 016.1.
CONTROLLED_015A no equivale a composición Live Paper real. Se conservan las 26 capturas
y todas las evidencias anteriores byte por byte; no se repite CDP en 016.2 porque
fuentes/pruebas/capturas coinciden con el ZIP aprobado. No acredita rentabilidad o ciclos.

## 10. Archivos congelados

594 archivos del ZIP aprobado, todos salvo los 12 documentos autorizados para actualizar, permanecen idénticos en el directorio de trabajo. Incluye 194 backend, frontend, pruebas/scripts/configuraciones/modelos y todas las evidencias anteriores. 129 rutas protegidas, 12 hashes congelados, 5 artefactos LSTM/escaladores, manifiesto y fixture de paridad verificados; los tres fingerprints coinciden. Se conservan las 26 capturas históricas y no se renormaliza globalmente.

La cartera SQLite, .env reales, secretos, cachés, .venv, node_modules, dist, temporales,
logs y respaldos se excluyen del índice. No se modifican evaluadores o matemática financiera.

## 11. Políticas y fingerprints

| Política | Fingerprint conservado |
| --- | --- |
| risk | e4b2d9c07e301b919560f57fd55491f54722e99d49288c34c1730c50ce2f1c66 |
| agent | 04c7311d50fbf8361dc23371f3b804f688c36f520893bb1c924887ed52544789 |
| clock | cfd4f5ae01eb4707702d95f7dbf917e3f09d65ece4abe4e10b68644e49f920f7 |

config/agent-live-paper-v1.json y todos los perfiles permanecen idénticos. Capital50000,
riesgo 1%, SL 4%, TP 8%, exposición 50%, pérdida diaria 2%, slippage adverso 0.05%,comisiones OFFICIAL 0%/
SENSITIVITY 0.05%. BTCUSDT Spot,long-only,sin apalancamiento. Scheduler 00:05 UTC, monitor 60 s,
frescura ticker 30 s. STOPPED/PAUSED sin órdenes; bloqueos sin excepciones protectoras.
No se cambian indicadores históricos de perfiles diagnósticos.

## 12. Hash inicial y final de cartera

Base data/runtime/agent.sqlite3, exclusivamente SQLite URI mode=ro; nunca LiveDatabase.
SHA inicial verificado:
`f41cbd0c85b44cc01d63455b4decb9f9c08aa2afb7de2b78c06e5b7765777289`.
Final: mismo SHA exacto `f41cbd0c85b44cc01d63455b4decb9f9c08aa2afb7de2b78c06e5b7765777289`, resumen financiero idéntico al inicial, integrity_check=ok y foreign_key_check vacío. Las verificaciones posteriores al índice y commit repetirán el hash sin iniciar servicios.

## 13. Estado financiero conservado

Portfolio a111f559-46b3-4f8f-9e52-44f30a3a44e4;sesión16f8f862-b41a-4a99-a051-0460641d24f7.
STOPPED, LIVE_PAPER, LLM_AGENT, OFFICIAL; capital/efectivo/patrimonio 50000 USDT, BTC 0.
Una predicción, una decisión, un ciclo COMPLETED, un recibo NO_ORDER y cero órdenes.
No se repite el primer ciclo, se inicializa/migra/limpia la base ni se conecta mercado/LLM.
La primera consulta de inspección usó por error trading_sessions; sqlite_master confirmó
el nombre sessions y se corrigió la consulta de solo lectura. No hubo escritura o diferencia.
La evidencia nueva conserva un resumen financiero sanitizado, no requests internos completos.

## 14. Limitaciones y pendientes

Una lectura posterior informa estado observado, no confirma necesariamente una solicitud
perdida. Cancelar fetch no cancela necesariamente trabajo remoto. La invalidación por
generación protege trabajo admitido bajo una generación anterior; no se certificó un
protocolo distribuido de ordenamiento global de solicitudes aún no admitidas. START perdido
conserva incertidumbre hasta la resolución conservadora implementada. STOP/PAUSE no
liquidan posiciones; logout/cerrar pestaña/perder red no detiene automáticamente backend.
Carreras, transporte y recuperación integral permanecen en alcance futuro 018.

Pendientes académicos: protocolo definitivo Historical Replay; TE fuera de muestra;
comparación LSTM_REFERENCE/LLM_AGENT/BUY_AND_HOLD;OFFICIAL/SENSITIVITY;valoración o liquidación
final;OHLC durante apertura;rentabilidad/drawdown;valor añadido LLM;20 ciclos válidos conforme
al protocolo;demostración de nueve escenarios;entrega final. No se ejecutan ahora ni se
asigna una calificación. Fixtures no cuentan como ciclos operativos reales.

## 15. Recursos iniciales y finales

Inicial:C: 5248819200 bytes,D: 290018070528;RAM total 16934232064,disponible 5546082304.
Python 3.12.10 .venv, Node/npm existentes;sin instalaciones o cambios globales.
Mínimo C: 4294967296 bytes, comprobado antes de cada bloque de verificaciones.
Final previo a preparar el commit: C: 5245775872 bytes; D: 289769046016; RAM disponible 5765017600 de 16934232064. C: permanece sobre 4 GiB. La respuesta final comunica la comprobación posterior al commit.

## 16. Archivos incluidos en commit

[Manifiesto explícito y conservación](evidence/dashboard-016.2-final.json),
[comparación del índice con el ZIP](evidence/dashboard-016.2-index-comparison.json) y
[reproducibilidad desde índice](evidence/dashboard-016.2-index.json). Incluye únicamente
los cambios aprobados de 016/016.1, los doce documentos vigentes actualizados, este informe
y las nuevas evidencias 016.2. El manifiesto registra la lista exacta preparada: 116 archivos. La comparación del índice verifica 305 archivos funcionales; de los 594 archivos aprobados no documentales actualizados, 382 coinciden como blobs crudos y 212 difieren solo en EOL. Las 129 rutas protegidas son exactas. La reproducción aislada desde índice pasó.


Se prepara una lista explícita de cambios pertinentes, nunca git add . indiscriminado.
Se inspeccionan cached check/stat/name-only y se verifica el índice contra el ZIP.
Los textos ordinarios siguen los atributos Git LF/CRLF existentes; se distingue igualdad
funcional tras esa conversión de EOL de igualdad cruda de blobs. Las 129 rutas protegidas
requieren bytes exactos en índice, checkout aislado y directorio de trabajo. No se cambia
.gitattributes ni se renormaliza globalmente para forzar CRLF en objetos históricos.
La utilidad 011.8 certifica congelados y evaluadores desde un checkout aislado del índice.

## 17. Commit autorizado

Un único commit local: `feat(dashboard): add authenticated financial dashboard`.
Padre esperado:bfca5ab95eb5e014dbb1acba4b7a47cc0357db80. El hash del commit se comunica
tras crearlo en la respuesta final; no se inserta dentro de su propio contenido para
no crear una autorreferencia imposible. No se modifica autoría, credenciales o remotos.

## 18. Estado final Git

Rama main. backup/before-author-correction debe conservar
`2baf983f32506e73fb568d701d967190dbba9085`. La pestaña IDE no autoriza rebase.
La revisión automática inicialmente rechazó el staging por no reconocer la autorización
del adjunto; se releyó la sección 19 literalmente y se aprobó la misma preparación
explícita. No hubo bypass ni cambios globales.
Se comprobarán árbol/índice limpios, padre y mensaje exactos después del único commit.
No se altera historia anterior ni ramas. La evidencia de índice y el manifiesto explícito
permiten revisar el contenido del commit sin incluir bases privadas o secretos.

## 19. Ausencia de push

Esta consolidación solo autoriza un commit local. No se ejecuta push, fetch o publicación,
ni se cambia remoto. El estado ahead respecto a origin/main será solo contra la referencia
local existente; no se afirma una consulta nueva del servidor remoto.

## 20. Ausencia de inicio de 017

017 sigue pendiente de autorización. Sin Historical Replay,TE,entrenamiento,comparación
financiera,nuevas inferencias operativas,MEXC/Ollama o segundo ciclo real.016 completada
con su commit de consolidación;018/019 pendientes;proyecto y entrega final no completados.
