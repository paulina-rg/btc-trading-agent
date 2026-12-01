# Prompt 012.1 — correcciones de autenticación para revisión externa

30 de noviembre de 2026, UTC−6. ADR-013 continúa pendiente de aprobación externa.
No se implementa riesgo, Paper Trading, scheduler, ciclo o Prompt 013.

## Hallazgos y procedencia

La responsable comunicó revisión general satisfactoria del ZIP 012: 283 archivos,
CRC correcto, SHA-256 da47d1dd704ce507c3b53021e2b7e83dd0384833c7e508e91e496d0943bbb7cd,
72 pruebas independientes (1.18 s) y 72 con -O (1.11 s), 129 rutas protegidas y
cinco artefactos originales íntegros. Estos resultados son externos, diferentes de
las verificaciones nuevas siguientes y de las 1005 pruebas Windows de 012.

Se comunicaron tres hallazgos: un logout con CSRF erróneo cerca del límite renovaba
inactividad; OpenAPI omitía requestBody y securitySchemes; React podía conservar
visualmente una sesión revocada en otra pestaña o invalidada por reinicio.
Las correcciones no equivalen a aprobación de ADR-013. El árbol inicial completo
se contrastó por SHA con los 283 archivos del ZIP 012, todos idénticos.

## Sesiones y punto de validación

`Sessions.resolve` solo comprueba existencia/vigencia y limpia entradas expiradas;
no actualiza actividad. `touch` toma un único instante monotónico bajo RLock,
revalida el token y la identidad de la sesión y recién entonces renueva actividad.
GET session válido usa esa operación explícita. Login crea/rota sesión; logout
válido usa `revoke_valid`, con comprobación final bajo lock y sin renovar.

Las validaciones preliminares de sesión/CSRF se comparten dentro del scope de la
solicitud entre middleware y dependencias; ninguna prolonga vida. Rechazos por
CSRF, Origin, JSON, contrato, tamaño/tipo o query mantienen el plazo original.
No se resucitan sesiones retiradas o expiradas. Se conservan 1800/28800 s, 16
sesiones, digest, rotación, relojes inyectables, concurrencia y aislamiento.

Las futuras mutaciones financieras deberán comprobar sus autorizaciones pertinentes
al ejecutar efectos y coordinarlas con riesgo/transacciones. La caché preliminar
por solicitud no concede autoridad financiera ni sustituye esa comprobación.

## OpenAPI sin cambiar la frontera de seguridad

`app/api/security_docs.py` añade metadatos únicamente al modo autenticado. Declara
LoginRequest y EmptyRequest como cuerpos JSON obligatorios; SessionResponse ya
registrado por FastAPI permanece como respuesta. Esquemas apiKey independientes:
AdminSession/cookie btc_agent_session, AdminCSRF/header X-CSRF-Token y
GatewayAPIKey/header X-API-Key. Logout exige cookie **y** CSRF; gateway solo la
clave independiente. Origin y respuestas de error/Retry-After se documentan.

Se indica que el diagnóstico devuelve 503 por defecto tras autenticar. No se
incluyen ejemplos de secretos, cookies o tokens. Generar OpenAPI no autentica,
consume cupos ni lee cuerpos. Se conservan catálogo histórico de salud y política
de Swagger/ReDoc deshabilitados con autenticación. La frontera ASGI sigue
rechazando al gateway antes de invocar receive; no se añaden dependencias Body.

## React: retorno a la aplicación y respuestas tardías

Se consulta sesión al abrir y al recuperar foco/visibilidad. Blur/ocultación marcan
salida y los eventos de regreso se agrupan por transición, sin polling ni ventana
temporal que suprima regresos rápidos. Solo una consulta de vigencia activa; si
se regresa durante una consulta anterior a la salida, se cancela y se inicia una
nueva. AbortController y generaciones invalidan respuestas previas al logout,
login, expiración o desmontaje. Las mutaciones no compiten con la revalidación.

401 elimina sesión/CSRF en memoria y muestra formulario con solicitud de nuevo
login. Indisponibilidad deja estado «Sesión sin verificar» y permite reintento;
no declara revocación ni muestra autenticación verificada. El temporizador del
último estado confirmado sigue activo y no se reinicia ante errores de conexión.
No se usa almacenamiento persistente ni se modifica tema/identidad visual o dashboard.

## Archivos respecto de 012

Modificados: backend/app/core/{sessions,security}.py,
backend/app/api/routes/auth.py, backend/app/main.py;
frontend/src/{api/auth.ts,types/auth.ts,features/auth/AuthPanel.tsx};
docs/{security,api-contracts,development-status,traceability}.md.

Nuevos: backend/app/api/security_docs.py,
backend/tests/integration/test_security_revision.py, este informe y
docs/evidence/security-012.1-{http,verification,protection}.json.
No se modificaron pruebas anteriores, scripts de 012, su informe ni sus evidencias.
El empaquetado y los auxiliares temporales de esta corrección permanecen en .cache.

## Resultados nuevos

Se conservan las 1005 pruebas existentes y se añaden 21 regresiones: diez tipos
de solicitud rechazada cerca de inactividad, resolve sin actividad/GET aceptado,
commit sobre sesión revocada/expirada/ajena, logout vencido durante validación,
validación preliminar compartida, OpenAPI, independencia/cupo único del gateway y
catálogo de salud. También se ejecutan las 72 pruebas originales de seguridad,
incluido rechazo ASGI antes de leer cuerpo, rotación y logout.

| Ejecución | Aprobadas | Fallidas | Advertencias | Tiempo pytest |
| --- | --- | --- | --- | --- |
| Completa normal | 1026 | 0 | 2 | 54.85 s |
| APP_ENV inicialmente inválido | 1026 | 0 | 2 | 51.07 s |
| APP_API_PREFIX inicialmente inválido | 1026 | 0 | 2 | 51.96 s |
| Seguridad completa bajo Python -O | 93 | 0 | 2 | 1.58 s |

Ruff check correcto, format --check: 88 archivos; pip check sin incompatibilidades.
Alembic upgrade/current/check sobre base temporal en D:, head e958db89272a, sin
operaciones nuevas. SQLite integrity_check=ok, foreign_keys=1 y foreign_key_check
vacío. Sin ORM, contratos financieros o migraciones nuevos. Las dos advertencias
conocidas del completo (HTTPX/Starlette y serialización Pydantic) permanecen visibles.
La suite optimizada muestra HTTPX/Starlette y advertencia de pytest sobre assert
fuera de módulos reescritos; las guardias de producción no dependen de assert.

Frontend lint/typecheck/build/npm ls: exit 0 con dependencias existentes. Se
comprobaron nuevamente tras el ajuste final de deduplicación por retorno. Un lint
inicial detectó actualización síncrona desde effect y causa de error omitida; se
resolvieron con microtarea inicial cancelable por ciclo de vida y error genérico
con causa interna, sin registrar ni mostrar detalles internos. Ruff inicial pidió
ajustes locales de formato/longitud, corregidos sin formatear fuentes congeladas.

[Verificaciones sanitizadas](evidence/security-012.1-verification.json) separan
pruebas controladas y HTTP real. Python 3.12.10, Node 24.22.1 y npm 11.6.2,
sin instalaciones ni actualizaciones.

## HTTP real y límites de lo observado

[HTTP local nuevo](evidence/security-012.1-http.json): FastAPI y Vite sobre sockets
loopback con fixtures públicos sintéticos. Salud 200, login incorrecto 401/correcto
200, cookie HttpOnly, sesión 200, logout sin CSRF 403/válido 204, cookie retirada
401, gateway sin clave/incorrecta 401 y correcta 503. Origin externo 403 y Host
externo 400. Proxy salud/login/sesión/logout válido, Origin externo conservado y
gateway/rutas con sufijos bloqueados 404. Bundle y logs propios sin credenciales
sintéticas completas. No se incluyen cookies ni tokens reutilizables en evidencias.

La expiración cercana al límite se verifica con reloj inyectado, sin esperas de
30 minutos. El contrato OpenAPI se inspecciona automáticamente sobre app.openapi().
No se realizó una prueba visual de React ni de sus eventos en navegador: no hay
Playwright/Puppeteer local ni se instala infraestructura nueva. Lint/build/HTTP y
revisión del código no sustituyen esa comprobación visual.

## Procedimiento visual manual pendiente

1. Iniciar el backend con el lanzador seguro y Vite según [seguridad](security.md).
   Usar credenciales generadas localmente, nunca enviarlas al chat ni copiarlas
   a capturas. Entrar por http://127.0.0.1:5173 y abrir dos pestañas del mismo origen.
2. Iniciar sesión en A, comprobar restauración en B y cerrar sesión en B. Volver
   a A: debe aparecer formulario y mensaje de nuevo login, sin estado autenticado.
3. Entrar otra vez en A; detener únicamente el backend propio con Ctrl+C. Salir y
   regresar a A: debe indicar que no se pudo verificar, sin afirmar revocación ni
   autenticación verificada. Reiniciar backend y volver a A: al responder 401 debe
   borrar sesión/CSRF y mostrar formulario. Con servidor activo, el botón de
   comprobación debe permitir recuperarse de una indisponibilidad transitoria.
4. En Network de herramientas del navegador, comprobar que foco y visibilidad de
   un mismo regreso no duplican GET session y que no hay consultas periódicas.
   Cada regreso legítimo nuevo sí debe comprobar. No copiar headers o cookies.
5. Con lentitud de red del navegador, volver a A y pulsar logout durante una
   comprobación. Después de logout satisfactorio, esperar respuestas anteriores:
   ninguna debe restaurar la sesión. Navegar/cerrar el componente no debe producir
   actualizaciones tardías. Restaurar la velocidad de red al terminar.
6. Verificar que la renovación válida conserva el temporizador, y que indisponibilidad
   no lo reinicia; el vencimiento largo ya está cubierto por relojes de pruebas.
   Detener solo procesos propios y registrar resultado visual sin secretos.

Estos pasos son pendientes para la responsable, no resultados declarados.

## Integridad, Git, procesos y espacio

[Auditoría](evidence/security-012.1-protection.json): once archivos de 012 modificados
dentro del alcance; los otros 272 idénticos. Las 129 rutas protegidas, 12 hashes,
cinco artefactos y paridad permanecen intactos. Tres evaluadores offline 011.7 exit
0; no se sobrescriben evidencias antiguas, renormaliza globalmente o repite inferencia.
Market, forecasting, LLM congelado, perfiles y generación grounded sin cambios.

HEAD 943a5f25c12be83c2c78684036cde48d0dc3110d y main conservados; cambios 012/012.1
sin staging, sin git add/commit/push o cambios de ramas/remotos/historia.
Backup/before-author-correction intacto. Git diff --check con la política CRLF
establecida pasa; avisos de conversión LF/CRLF no se ocultan.

Espacio inicial: C: 5,073,784,832 bytes (4.725 GiB), D: 298,323,361,792 bytes
(277.835 GiB). Medición de cierre previa al empaquetado en auditoría: C:
5,218,443,264 bytes (4.860 GiB), D: 298,207,924,224 bytes (277.728 GiB).
C: permanece sobre 4 GiB; cachés, bases y temporales en D:. Variaciones de C:
son del sistema; no se limpiaron archivos personales ni instalaron dependencias.

Verificador detuvo sus propios FastAPI/Vite; puertos 8000/5173/11434 libres al
terminar, consulta de procesos sin Ollama. No se inicia ni modifica Ollama. El
ejecutor diagnóstico real sigue ausente y devuelve 503 tras autenticar; supervisión
de memoria/procesos HTTP pendiente de Prompt 015. Sin inferencia HTTP real.

## Entrega y límites conservados

ZIP solicitado: `D:\GitHub\btc-trading-agent-review-012.1.zip`, excluyendo .git,
.venv, node_modules, dist, bases/WAL/SHM, cachés, logs, secretos, datasets completos
y pesos Ollama. Se comprueban CRC, inventario y bytes contra originales, también
después de copiar al destino. SHA-256 exacto entregado en mensaje final y archivo
adyacente `btc-trading-agent-review-012.1.zip.sha256`; no se inserta su propio hash
dentro del ZIP para evitar circularidad. El ZIP 012 original se conserva.

ADR-013 y prueba visual siguen pendientes. HTTP loopback y sesiones en memoria
mantienen sus limitaciones documentadas; no se autoriza exposición pública,
operación financiera, nueva etapa ni inferencia real supervisada.
