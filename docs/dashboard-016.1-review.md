# Informe de revisión 016.1 — Consistencia administrativa

## 1. Resumen de correcciones

Corrección acotada sobre la entrega 016, sin reiniciar desde 015 ni rediseñar la UI.
Se distingue observación confirmada de incertidumbre posterior; STOP permanece disponible
con sesión verificada aunque fallen datos financieros. Un coordinador por sesión sirve
al encabezado y las vistas. No se modificó backend, estrategia, contabilidad o dependencias.

## 2. Reproducción original

Se extrajo ControlState original del ZIP 016 preservado y se ejecutó el caso comunicado:
STOPPED/generación 3, START pendiente, STOP posterior fallido, START tardío RUNNING/4.
Antes: unknown=true; después original: unknown=false. La aserción de seguridad fallaba.
Evidencia: [reproducción original](evidence/dashboard-016.1-original-reproduction.json).
No se sustituyó la fuente actual para producir esa evidencia; la copia temporal está en D:.

## 3. Resultado corregido

El mismo caso conserva unknown=true y bloquea START. Una generación mayor puede informar
la última observación pero no acredita el resultado de una intención posterior.
La primera prueba de control-revision.test.mjs reproduce exactamente la secuencia; casos
adicionales verifican generaciones igual y mayor, STOP confirmado y PAUSE tardío.

## 4. Modelo de coordinación

ControlState mantiene: observación status/generation, ámbito de sesión, id de solicitud,
secuencia de intención, solicitudes pendientes, incidentes inciertos y tickets de lectura.
Los ids permanecen monotónicos incluso después de reset. Cada ticket captura ámbito,
intención e incidente al iniciar GET; no se asigna causalidad al recibir una respuesta.
Solo respuestas de solicitudes registradas y pendientes pueden confirmar controles.
Un STOP confirmado cerca incertidumbres de intenciones anteriores. Una respuesta anterior
no puede sobrescribir un control posterior ya confirmado, aun si llega después.
SessionManager posee ControlCoordinator; React solo presenta y se suscribe a su estado.

## 5. Disponibilidad de STOP y otros controles

| Acción | Regla con sesión verificada |
| --- | --- |
| START | STOPPED/PAUSED conocido y fresco, sin preparación, incertidumbre o controles pendientes |
| PAUSE | RUNNING, preparación, START pendiente o incertidumbre; bloqueado por PAUSE/STOP pendiente |
| STOP | Disponible con preparación, unknown y fallo financiero; bloqueado solo por STOP pendiente |

Sin sesión verificada se bloquean los tres. El bloqueo síncrono precede al POST y evita
que los botones equivalentes global/local dupliquen una solicitud. «Nuevo STOP manual»
identifica una nueva intención humana tras perder respuesta; no es reintento automático.
Se intenta leer estado sin retrasar STOP por fallo o demora de lectura. STOP/PAUSE no
liquidan posiciones. Cerrar sesión, UI o navegador no detiene el backend.

## 6. Incertidumbre y reconciliación

Timeout, desconexión o rechazo sin evidencia concluyente conservan resultado desconocido.
La reconciliación revalida auth/session y consulta agent/status con ticket capturado antes
de iniciar. Rechaza otra sesión, intención posterior, incidente posterior o generación
incompatible. Una lectura financiera normal nunca borra unknown. La lectura de reconciliación
requiere preparación explícitamente inactiva, ausencia de controles pendientes sin cercar,
generación avanzada respecto del control incierto y estado compatible para STOP/PAUSE.
No se interpreta un preparing ausente como false.

Una lectura posterior solo observa ese instante: no demuestra que trabajo remoto pendiente
no pueda completar después. START perdido se mantiene conservadoramente incierto hasta
STOP explícito confirmado. STOP usa la garantía existente de invalidación por generación;
no se altera servidor ni se afirma que abortar fetch cancele su ejecución. El aviso y
botón de consulta persisten entre vistas y fallos de lectura. No hay POST automático.

## 7. Pruebas frontend

47 pruebas nativas: 25 anteriores y 22 nuevas. Promesas diferidas y tickets explícitos
controlan la concurrencia sin depender de sleeps. Cubren los 20 criterios de Prompt 016.1:
reproducción, generaciones igual/mayor, STOP confirmado, poll anterior, reconciliación
válida/obsoleta/transitoria, STOP con START/stale/unknown, PAUSE preparando, START bloqueado,
duplicados, ausencia de reintentos, navegación, revocación/sesión anterior, fallo de lectura
y STOP manual confirmado. Las pruebas existentes de sesión incluyen 401 con consultas
concurrentes y respuesta tardía, foco, logout y autenticación/CSRF.

Se conservan las 25 pruebas y sus garantías. Dos arreglos previos se adaptan al contrato
corregido: PAUSE se registra antes del STOP pendiente, pues ahora queda bloqueado durante
ese STOP; y la aceptación sin identidad que antes liberaba unknown se reemplaza por ticket
causal y STOP confirmado. No se elimina cobertura ni se conserva la expectativa defectuosa
de que un GET transitorio resuelve un START perdido. Typecheck, lint y build se certifican
con los resultados finales, sin nuevas dependencias.

## 8. Comprobaciones de navegador

Chrome instalado y CDP nativo, fixture autenticada CONTROLLED_015A original intacta y base
aislada. Barreras Fetch interceptan respuestas auténticas: START aceptado queda retenido;
STOP se ejecuta y se pierde su respuesta; después llega START. Se espera que React procese
esa llegada antes de verificar unknown. El fallo financiero afecta solo /dashboard.

15 comprobaciones: sesión/contrato, A STOP durante START, F navegación durante preparación,
F persistencia de aviso, B pérdida STOP, C START tardío, D STOP con stale, E STOP manual,
H deduplicación, cuatro anchos, accesibilidad/almacenamiento y G logout. Dos START y tres
STOP explícitos en total; cero PAUSE en este recorrido. Sin solicitudes externas, errores
JS o servicios propios restantes. Evidencia: [navegador](evidence/dashboard-016.1-browser.json).
No se confunde este recorrido con las 25 comprobaciones históricas de 016.
La primera ejecución detectó que el texto del incidente cambiaba al terminar una lectura;
se agregó un encabezado fijo «Estado administrativo desconocido» mientras unknown siga
activo. La advertencia no depende ya del mensaje variable. Después se corrigió la barrera
del runner para esperar «Preparando», el texto real del botón, antes de inspeccionar START
tardío. El recorrido final volvió a pasar completo; no se omitieron sus aserciones.

## 9. Capturas nuevas e inspección visual

Once PNG con prefijo dashboard-016.1: preparación, preparación en otra vista, STOP incierto,
incertidumbre en otra vista, START tardío, dashboard desactualizado, STOP confirmado y
Resumen en 1440/1280/768/390 px. Lista exacta en el JSON de navegador. Inspección visual
de START tardío y móvil confirma aviso global, observación/generación separadas, STOP
manual visible y conservación de paleta, componentes y tipografía. No hay desbordamiento
horizontal de página en los cuatro anchos; la navegación móvil conserva su scroll interno.
Las 15 capturas originales de 016 permanecen byte por byte.

## 10. Pruebas backend

| Ejecución | Resultado observado |
| --- | --- |
| pytest-full | 1699 passed, 5 warnings in 370.33s (0:06:10) |
| pytest-invalid-env | 1699 passed, 5 warnings in 370.35s (0:06:10) |
| pytest-invalid-prefix | 1699 passed, 5 warnings in 352.59s (0:05:52) |
| pytest-dashboard-optimized | 38 passed, 2 warnings in 9.93s |
| pytest-agent-optimized | 165 passed, 4 warnings in 56.57s |
| pytest-api-optimized | 188 passed, 2 warnings in 36.54s |
| pytest-paper-optimized | 148 passed, 2 warnings in 23.92s |
| pytest-risk-optimized | 175 passed, 3 warnings in 0.97s |
| pytest-live-optimized | 147 passed, 2 warnings in 210.65s (0:03:30) |

1699 pruebas distintas de la suite completa, repetidas tres veces; los bloques -O
repiten subconjuntos. No se suman como pruebas distintas. Cinco warnings por suite completa:
cuatro de serialización Pydantic ante mutaciones inválidas y uno Starlette/HTTPX.
Los bloques -O agregan PytestConfigWarning por ejecución con assertions deshabilitadas;
los conteos de la tabla conservan todos los warnings. No se ocultaron ni se instalaron
paquetes para suprimirlos. [Verificación](evidence/dashboard-016.1-verification-20261202T005826.json).


## 11. Verificaciones técnicas

21 comprobaciones generales con exit_code=0: nueve ejecuciones pytest, Ruff check y
format de backend/herramientas, typecheck/lint/build/tests frontend, pip check, Alembic
upgrade/check y git diff --check. Alembic y PRAGMA operaron sobre SQLite de prueba en D:;
integrity_check=ok y foreign_key_check vacío. Pip: sin dependencias rotas. Fuente de
backend, frontend, configuraciones y verificador sin cambios durante esas comprobaciones.
Ruff también comprobó las herramientas nuevas de certificación/empaquetado.

La allowlist Vite continúa acotada y excluye ambos gateways, probada por la suite nativa.
Cookie HttpOnly/SameSite Strict, almacenamiento local/session vacío, controles con nombres
accesibles, aviso role=alert y cuatro anchos se verificaron en Chrome. Las credenciales
controladas se generaron en memoria; no aparecen formularios de acceso en capturas.
El empaquetador excluye secretos/bases/cachés y busca secretos conocidos del entorno;
ese alcance no se presenta como un detector universal de secretos. Los avisos históricos
CRLF→LF de Git permanecen visibles; diff --check pasó con core.whitespace=cr-at-eol,
sin normalización global. Resumen nativo preservado en
[evidencia frontend](evidence/dashboard-016.1-frontend.json).


## 12. Conservación del backend y alcance

Los 194 archivos backend presentes en el snapshot inicial permanecen idénticos, incluyendo
la implementación no comprometida de 016. No se modifican semántica START/PAUSE/STOP,
generaciones, broker, riesgo, migraciones, API, modelos o políticas. Los ocho archivos
anteriores modificados en 016.1 son AppShell, SessionManager, Overview, AgentControls,
ControlState, useDashboard, App.css y dashboard.test.mjs; se agregan coordinador, pruebas
y herramientas/evidencias específicas. El certificador compara todos los archivos iniciales
fuera de esa allowlist y de los siete documentos autorizados. No se instala nada.

## 13. Archivos congelados e historia

129 rutas protegidas iguales a HEAD/011.7, 12 hashes congelados y cinco artefactos
LSTM/escaladores verificados contra manifiesto. Fixture de paridad preservada y pruebas
forecasting incluidas en full. Modelos/prompts/perfiles/evaluadores/generador grounded,
políticas, migraciones y lockfiles coinciden con snapshot inicial. Tres evaluadores offline
011.7 (compatibility, known, new) retornaron 0 y comunicaron qualitative_pass=true;
no constituyen aprobación externa ni nueva autorización operativa.

| Política | Fingerprint verificado |
| --- | --- |
| risk | `e4b2d9c07e301b919560f57fd55491f54722e99d49288c34c1730c50ce2f1c66` |
| agent | `04c7311d50fbf8361dc23371f3b804f688c36f520893bb1c924887ed52544789` |
| clock | `cfd4f5ae01eb4707702d95f7dbf917e3f09d65ece4abe4e10b68644e49f920f7` |

config/agent-live-paper-v1.json también permanece idéntico. Las 226 evidencias históricas
iniciales, incluidas las 15 capturas 016, y el ZIP 016 conservan todos sus bytes.
[Certificación final](evidence/dashboard-016.1-final.json).


## 14. Cartera inicial y final

Base privada data/runtime/agent.sqlite3, abierta únicamente con mode=ro al certificar.
SHA inicial esperado y medido:
`f41cbd0c85b44cc01d63455b4decb9f9c08aa2afb7de2b78c06e5b7765777289`.
Portfolio a111f559-46b3-4f8f-9e52-44f30a3a44e4; sesión financiera
16f8f862-b41a-4a99-a051-0460641d24f7. Inicial: STOPPED, capital/efectivo/patrimonio
50000 USDT, BTC 0, una predicción/decisión/ciclo COMPLETED/recibo NO_ORDER, cero órdenes.
Final: mismo SHA exacto, STOPPED, efectivo 50000 USDT, BTC 0; registros conservados
(una predicción, decisión, ciclo y recibo; cero órdenes). Capital/patrimonio y las identidades
financieras se conservan por igualdad byte por byte. integrity_check=ok y foreign_key_check
vacío en conexión mode=ro. No se inicializó, migró, limpió o abrió la composición operativa.


## 15. Recursos

Medición inicial: C: 5270360064 bytes libres; D: 290595811328; RAM total 16934232064,
disponible 5849427968. Mínimo permanente C: 4294967296 bytes. Temporales, perfiles de Chrome,
SQLite de pruebas y cachés de la tarea en D:. Sin instalaciones ni cambios globales.
Final al certificar: C: 5249916928 bytes; D: 290015494144; RAM disponible 6205587456 de 16934232064. C: permanece sobre 4 GiB. Los puertos 8000/5173/9224 quedaron libres.

## 16. Limitaciones y procedencia

Pruebas controladas no son operación Live Paper, rentabilidad, backtest, TE o evidencia
académica final. No se conectó MEXC/Ollama ni se repitió el ciclo real. El fixture original
simula preparación; sus GET agent/status no acreditan preparing=false, por lo que las
lecturas permanecen conservadoras y la demostración resuelve mediante STOP confirmado.
Las regresiones nativas cubren reconciliación válida con bandera explícita, como el contrato
Live Paper existente. No se garantiza cancelar trabajo del servidor al abortar el cliente.

La revisión independiente de 016 comunicada por la responsable verificó 581 entradas/CRC/
hashes del ZIP, 129 rutas/12 hashes/cinco artefactos y 164 pruebas distintas (38 dashboard,
126 seguridad seleccionadas; dashboard también 38 bajo -O). Entorno Linux, Python 3.13.5,
Node 22.16.0; build/navegador no reproducidos íntegramente allí. El diseño visual fue
considerado satisfactorio. Es evidencia externa comunicada sobre 016; los nuevos resultados
Windows pertenecen a esta ejecución y no sustituyen una revisión externa de 016.1.

## 17. ADR-018

Permanece pendiente de revisión externa. No se aprueba automáticamente tras estas pruebas.
No se inicia 017 ni se alteran decisiones o parámetros financieros anteriores.

## 18. Estado Git

main, HEAD esperado `bfca5ab95eb5e014dbb1acba4b7a47cc0357db80`.
Se conservan los cambios autorizados no comprometidos de 016; la comparación de 016.1
usa el snapshot inicial completo, no solo git diff HEAD. Sin add, commit, push, cambio
de rama/historia/remotos/credenciales ni modificación de backup/before-author-correction.
La pestaña IDE git-rebase-todo no autoriza manipular Git. La certificación confirma main/HEAD esperado, staging vacío y sin rebase activo; los avisos CRLF históricos no se corrigen normalizando el repositorio.

## 19. ZIP, inventario y checksum

Destino nuevo: `D:\GitHub\btc-trading-agent-review-016.1.zip`.
Inventario separado: `D:\GitHub\btc-trading-agent-review-016.1.inventory.json`.
Checksum separado: `D:\GitHub\btc-trading-agent-review-016.1.sha256`.
Este informe se crea antes de empaquetar. El empaquetador exige certificación final válida,
CRC, inventario e igualdad de cada byte con fuentes locales. Excluye bases privadas y de
prueba, .env reales, secretos conocidos de entorno, cachés, entornos, node_modules, dist,
respaldos, logs y pesos Ollama; conserva artefactos LSTM congelados autorizados.
El SHA del ZIP se entrega fuera del propio ZIP para evitar una referencia circular.
El ZIP 016 anterior conserva SHA
`69c738782eb6ed1cc0c2c26195a0a798672bf7c73ff1bf7a514bd98ccc4f74cb`.
