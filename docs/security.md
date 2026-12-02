# Seguridad local — Prompt 012

## 018.A — controles revalidados en composición aislada

Sesiones/cookie/CSRF/Origin/Host/gateway y contratos negativos se reejecutan con
transportes controlados; navegador real comprueba respuestas tardías, red,
logout pendiente y revocación entre pestañas. STOP durante preparación, mercado,
inferencia y transición financiera se valida sin cartera privada, secretos
frontend ni servicios externos. [Resultados y límites](validation-018a-review.md).
No hay cambios productivos ni ampliación del perímetro. 018.A no aprobada;
demostración/operación auténticas y etapas posteriores requieren autorización.

## Consolidación 016.2 — Seguridad del dashboard aprobada

ADR-018 aprobada externamente solo para Live Paper virtual. Se conservan cookie HttpOnly/
SameSite Strict, CSRF en memoria, autenticación administrativa y revocación, limpieza de
finanzas ante 401, descarte de respuestas de otra sesión y verificación al recuperar foco/
visibilidad. Backend loopback, Host/Origin aprobados y proxy Vite allowlist permanecen.
/api/v1/llm/propose y /api/v1/llm/diagnostic/propose están fuera del proxy frontend.
Sin secretos/tokens en almacenamiento persistente. Una lectura financiera no confirma
un control incierto; generación mayor no resuelve por sí sola un incidente posterior.
STOP permanece con stale/unknown/preparación y sesión verificada, salvo STOP pendiente.
Cancelar fetch, logout o cerrar pestaña no detiene necesariamente trabajo remoto.
Carreras de transporte y recuperación integral permanecen dentro del alcance futuro 018;
no se certifica ordenamiento distribuido global de solicitudes todavía no admitidas.

[Informe de consolidación](dashboard-016.2-review.md). Las entradas siguientes conservan antecedentes históricos; sus estados pendientes no sustituyen esta aprobación.


## 016.1 — Incertidumbre administrativa y límites de sesión

Cada POST y lectura captura identidad, ámbito de sesión y secuencia causal al iniciar.
Una respuesta antigua, incluso con generación superior, no resuelve un control posterior
sin confirmar. Logout/401 limpian el coordinador y abortan solicitudes; sus respuestas no
pueden incorporarse a otra sesión. La revalidación temporal de la misma sesión conserva
la incertidumbre aunque se desmonte AppShell. CSRF permanece exclusivamente en memoria.
La reconciliación explícita revalida auth/session y consulta agent/status; no es polling
ni reintento de POST. Una lectura fallida no impide STOP manual con sesión verificada.
El aviso global distingue observación e incertidumbre. Abortar fetch no cancela trabajo
remoto; solo STOP confirmado utiliza la garantía existente de generaciones. Backend,
Origin/Host/CSRF, cookies, gateway y plazos permanecen intactos. [Informe](dashboard-016.1-review.md).


## 016 — Sesión compartida y polling pasivo

Los nuevos GET /dashboard, /dashboard/decisions/{id} y /dashboard/history/{resource} omiten renew_admin_activity. Mantienen SensitiveBoundary, Host local, autenticación previa, verificación final y headers de seguridad; AUTH_ENABLED=false bloquea con 503. Las rutas anteriores conservan semántica. HTTP 401 elimina sesión/CSRF y desmonta datos financieros, abortando consultas e invalidando respuestas tardías. No hay almacenamiento persistente o secretos VITE. Proxy Vite explícito excluye ambos gateways LLM. [Diseño, amenazas cubiertas y pruebas](dashboard.md).


## Consolidación 015.B.3 — ADR-017 aprobada externamente

ADR-017 aprobada externamente solo para composición local Live Paper y ejecución virtual. Autoridad ligada a procedencia, recursos, generación, sesión y transacción de riesgo; las etiquetas o indicadores diagnósticos no conceden permisos. No se cambia autenticación, secretos, políticas o gateway. La consolidación no inicia servicios o conexiones reales; se mantiene STOPPED. No se autoriza despliegue público ni dinero real.

[Informe de consolidación](agent-015b.3-review.md). Las secciones siguientes conservan antecedentes históricos; sus estados pendientes no sustituyen esta aprobación.


## Continuación 015.B.2

Preparación con sesión/CSRF/Origin/Host y body anterior; la sesión se revalida antes de confirmar. Rechazos no renuevan actividad. STOP/PAUSE incrementan generación cuando invalidan trabajo pendiente incluso si ya tenían ese estado. Ninguna petición inicia Ollama o administra procesos. Gateway LLM no recibe autoridad administrativa. Código de riesgo, perfiles y secretos se conservan.

[Informe y evidencia](agent-015b.2-review.md). Las secciones siguientes conservan los antecedentes.


## Continuación 015.B.1

START exige ambos preflights y startup invalida autorización previa. STOP no
espera el lock de red y se comprueba otra vez al preparar la referencia. UUID
correlaciona evidencia; no confiere por sí solo autoridad financiera. Se mantienen
autenticación, secretos en servidor/memoria, inferencia local y control de riesgo.

[Informe y evidencia vigente](agent-015b.1-review.md).


## 015.B — frontera Live Paper

La composición exige autenticación, controles previos a inferencia, lease exclusivo y arranque STOPPED. Conserva cookie/CSRF/Origin/Host y API key independiente. Los permisos de evidencia no se construyen por HTTP ni con hashes; el gateway solo propone. El comprobador genera secretos en memoria y usa loopback sin proxy headers. [Diseño y límites](agent-live-paper.md).

## Consolidación 015.A.2 — aprobación limitada

Se aprueban autenticación y control de la integración sintética de ADR-016 sin
modificar secretos, código de seguridad, políticas, gateway o API. Quedan aprobadas
la comparación transaccional de generación y las restricciones persistentes 418/429
en el contexto controlado; START no las evade. No se certifica exclusión global de
adquisiciones reales concurrentes: 015.B debe compartir cliente, restricciones y
frontera de concurrencia apropiada. No se activa MEXC/Ollama ni base operativa.
[Alcance, evidencia e inspección del índice](agent-015a.2-review.md).

## Corrección 015.A.1 — restricciones y control por generación

La gestión común conserva 418/review_required y 429/Retry-After aplicable incluso
si llega desde una generación antigua. Composición por máximo de instantes UTC,
sin comparación lexicográfica ni bypass por START/reinicio. Una pausa automática
ordinaria compara generación y cambia estado dentro de una sola transacción;
el error antiguo conserva evidencia y termina cancelado. Solo restricciones de
proveedor aplicables o integridad financiera actual pueden tener efecto entre
generaciones. Cada llamada a mercado pasa la comprobación persistente.

El historial unificado mantiene sesión administrativa, filtro de cartera y
paginación acotada. No se cambian CSRF, Origin, Host, límites, credenciales,
renovación de sesión ni autoridad del gateway. Sin dependencias reales ni base
operativa. [Reproducciones y verificación](agent-015a.1-review.md).

## Actualización 015.A — integración controlada

SensitiveBoundary se extiende explícitamente a rutas de agente y datos financieros: autentica antes del body y exige CSRF/Origin en POST. Gateway opaco comparte guard, no ejecuta órdenes; auth deshabilitada o integración ausente no permiten operar.

[Diseño, contratos y límites](agent-orchestration.md) — [Informe y verificaciones](agent-015a-review.md).


Implementación aprobada dentro del alcance local actual (ADR-013, Prompt 012.2).
Un administrador, un proceso
FastAPI y simulación exclusivamente. La autenticación administrativa y la API key
del gateway son permisos separados; ninguno autoriza operaciones financieras.
Riesgo, Paper Trading, scheduler y ciclo permanecen pendientes.

## Consolidación 012.2 — aprobación y procedencia de las pruebas

La responsable comunica aprobación externa de 012/012.1 y 9/9 pruebas manuales
satisfactorias desde Chrome con FastAPI/Vite en loopback: vista inicial, credencial
incorrecta, login, recarga, sesión compartida, revocación entre pestañas, backend
detenido con sesión sin verificar, reinicio con invalidación y emulación móvil sin
superposiciones visibles. Son pruebas de la responsable y revisión externa de
capturas/confirmaciones, no pruebas visuales realizadas por Codex. No se recibió
una correspondencia individual prueba/captura; no se inventa esa atribución.
[Aceptación sanitizada](evidence/security-012.2-manual-acceptance.json).

Consola comunicada: 401 de sesión inexistente esperado, favicon.ico 404 sin impacto
de autenticación, aviso informativo React DevTools normal, sin errores inesperados
de React observados en las capturas revisadas externamente. Favicon pendiente de
016. Concurrencia interactiva avanzada, respuestas tardías con red ralentizada y
recuento Network no realizados explícitamente: pendientes de 018. La aprobación
no constituye auditoría exhaustiva ni autorización financiera o de operación LLM.
Límites conservados: un administrador/proceso, sesiones en memoria, reinicio invalida,
HTTP solo desarrollo loopback; no exposición pública ni aislamiento de todos los
procesos maliciosos con privilegios locales. Diagnóstico HTTP real deshabilitado;
su supervisión continúa pendiente de 015. [Informe 012.2](security-012.2-review.md).

## Corrección 012.1 — actividad, OpenAPI y sincronización

La revisión externa de 012 comunicó que un logout rechazado por CSRF podía
renovar inactividad. Se separan `Sessions.resolve` (solo vigencia) y `touch`
(actividad aceptada). El GET de sesión válido renueva actividad una sola vez;
login crea otra sesión; logout válido revoca sin renovar. Rechazos de CSRF,
Origin, JSON, tipo/tamaño, query o contrato no prolongan vida. `touch` y
`revoke_valid` contrastan identidad, vigencia y revocación bajo el mismo lock;
el reloj se toma dentro de esa sección. No resucitan sesiones ni amplían 8 h.
La validación preliminar se reutiliza solo en el scope de esa solicitud para
evitar repetir trabajo entre middleware y dependencia. No sustituye la comprobación
final al producir efectos. **Futuras mutaciones financieras deberán volver a
comprobar las autorizaciones administrativas y financieras pertinentes al ejecutar
sus efectos**, coordinadas con sus propias transacciones y reglas de riesgo.

OpenAPI autenticado declara LoginRequest, EmptyRequest y SessionResponse; esquemas
AdminSession (cookie btc_agent_session), AdminCSRF (X-CSRF-Token) y GatewayAPIKey
(X-API-Key). Logout requiere cookie **y** CSRF en el mismo objeto security; gateway
solo su clave independiente. Incluye Origin, respuestas pertinentes y 503 por
defecto del diagnóstico. Son metadatos explícitos, sin segunda comprobación de
credenciales, consumo de cupo o lectura de cuerpo. El modo salud y Swagger/ReDoc
conservan su política anterior. No se añaden ejemplos con secretos/tokens.

React consulta vigencia al abrir y al recuperar foco/visibilidad, sin polling.
Solo una consulta en curso; foco y visibilidad de un mismo regreso se agrupan
mediante el estado de salida/retorno, sin ignorar retornos legítimos rápidos. AbortController
y una generación local descartan respuestas obsoletas al desmontar, expirar,
iniciar login o cerrar sesión. Un 401 elimina sesión y CSRF y solicita nuevo login.
Un fallo de verificación conserva la distinción de indisponibilidad: no declara
revocación ni muestra la sesión como verificada; permite reintentar. Mientras
comprueba tampoco muestra estado autenticado verificado. Se conserva el plazo
de expiración del último estado confirmado sin renovarlo ante fallos de red.
CSRF permanece exclusivamente en memoria. [Informe 012.1](security-012.1-review.md).

## Amenazas y límites

Se rechazan solicitudes sin credencial, sesiones inventadas/revocadas/expiradas,
CSRF, orígenes externos, Host manipulado, JSON ambiguo y cuerpos excesivos. Las
entradas externas se tratan como datos. No hay registro público, recuperación de
contraseña, múltiples usuarios, OAuth, JWT, roles complejos ni servicios nuevos.
La aplicación no aísla procesos maliciosos que ya actúan con los privilegios del
usuario. Un proceso local también puede falsificar Origin: no es autenticación.

Solo loopback HTTP: FastAPI `127.0.0.1:8000`, Vite `127.0.0.1:5173`, preview
`127.0.0.1:4173`. Ollama continúa detenido, sin modificar su configuración
`127.0.0.1:11434`. No hay túneles, LAN, firewall ni proxy a MEXC/Ollama.
El lanzador desactiva interpretación de proxy headers; el código no confía en
Forwarded/X-Forwarded-For/Host para autenticar ni limitar intentos.

## Configuración y credenciales

`SecuritySettings` lee exclusivamente el entorno del proceso, sin cargar `.env`.
`AUTH_ENABLED=false` conserva catálogo, salud y documentación originales; las
fronteras privadas responden 503 sin bypass. Con `true` se exigen ambos secretos;
un error impide crear la aplicación. `APP_ENV=production` con autenticación se
rechaza: esta etapa solo implementa desarrollo HTTP local. No existe bandera que
convierta HTTP público en un despliegue admitido.

Generar **localmente dos veces**:

```powershell
.\.venv\Scripts\python.exe -c "import secrets; print(secrets.token_urlsafe(32))"
```

No enviar los resultados al chat, Git, informes o frontend. Son dos códigos
aleatorios independientes de 32 bytes, no contraseñas humanas. El formato validado
es base64url sin padding de 43 caracteres, último carácter canónico, al menos 12
caracteres distintos, sin controles ni placeholders conocidos, y valores diferentes.
La validación no demuestra entropía: la generación segura sigue siendo obligatoria.
Si se admiten contraseñas humanas será necesaria una KDF adecuada.

En las pruebas manuales la responsable resolvió la entrada generando ambos códigos
y asignándolos directamente al entorno del proceso, con traslado temporal del
administrativo mediante Set-Clipboard. [Alternativa y limpieza](local-development.md#consolidación-0122--alternativa-local-comprobada-por-la-responsable):
sin valores literales o persistencia, variables solo del proceso y retirada de
variables/portapapeles al terminar. No se ejecuta ni altera ese procedimiento
personal durante la consolidación; el formato fuerte permanece intacto.

`ADMIN_AUTH_SECRET` autentica login; `LLM_GATEWAY_API_KEY` solo el gateway.
Se comparan mediante `hmac.compare_digest`; configuración y login usan SecretStr.
Errores de configuración y validación no incluyen inputs. No se crean credenciales
reales en esta entrega. Los fixtures de pruebas son públicos y sintéticos.

Desde PowerShell, ejecutar `& .\scripts\start-secure-backend.ps1`. Solicita ambos
códigos ocultos, activa autenticación en el entorno del proceso, inicia un único
worker sin access log y restaura las variables anteriores al terminar. No persiste
secretos ni cambia política de ejecución. Si la política impide ejecutarlo, no
cambiarla: usar el procedimiento manual siguiente en una terminal dedicada.

```powershell
$secure012 = Read-Host 'Código administrativo' -AsSecureString
$env:ADMIN_AUTH_SECRET = [System.Net.NetworkCredential]::new('', $secure012).Password
$secure012.Dispose()
$secure012 = Read-Host 'API key privada del gateway' -AsSecureString
$env:LLM_GATEWAY_API_KEY = [System.Net.NetworkCredential]::new('', $secure012).Password
$secure012.Dispose()
$env:AUTH_ENABLED = 'true'
.\.venv\Scripts\python.exe -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000 --workers 1 --no-proxy-headers --no-access-log
# Después de Ctrl+C, retirar variables de esta terminal o cerrarla.
Remove-Item Env:ADMIN_AUTH_SECRET,Env:LLM_GATEWAY_API_KEY,Env:AUTH_ENABLED
```

Los secretos necesariamente existen en memoria del proceso; SecretStr y entrada
enmascarada reducen exposición accidental, no garantizan borrado criptográfico de
memoria administrada. No establecer variables globales ni usar comandos con claves
literales. `.env.example` solo documenta nombres y valores vacíos seguros.

## Sesiones y cookies

Por instancia de aplicación: tokens opacos `token_urlsafe(32)`, únicamente digest
SHA-256 como índice; UUID interno no secreto, rol admin, creación/actividad UTC y
tiempos monotónicos. CSRF independiente por sesión. Bloqueo reentrante protege
accesos concurrentes. Máximo 16 sesiones, 30 minutos de inactividad y 8 horas
absolutas. Limpieza examina como máximo 16 entradas; historial de digests retirados
acotado a 64, después se informa sesión inválida genérica. Estado válido/revocado
se representa por pertenencia al registro activo o al historial retirado.

Cada login genera token nuevo y revoca la sesión anterior presentada por ese
cliente. Al llenarse el almacén se rechaza el login (429), sin expulsar sesiones
ajenas; sí se permite reemplazar la propia. Logout revoca servidor y borra cookie.
Reinicio invalida todas las sesiones y restablece límites y bitácora; no hay
persistencia ni recuperación de carteras asociada a este mecanismo.

Cookie `btc_agent_session`: HttpOnly, SameSite=Strict, Path=`APP_API_PREFIX`
(`/api/v1` por defecto), sin Domain, Max-Age=28800. Secure=false es una excepción
técnica **solo para HTTP loopback**, no equivale a HTTPS. Publicación externa
requiere TLS, Secure y otra revisión de seguridad. La eliminación conserva nombre,
path y atributos relevantes. JSON nunca entrega el token de sesión reutilizable;
no se admite por URL. Cookies duplicadas con ese nombre se rechazan (400).

## CSRF, Origin, Host y frontend

Patrón sincronizado por sesión: login y consulta autenticada entregan CSRF; React
lo mantiene en memoria, nunca localStorage/sessionStorage. Toda futura mutación
administrativa deberá aplicar `require_admin_csrf`; GET privado aplica
`require_admin_session`. Logout es POST y requiere `X-CSRF-Token` de la sesión
vigente, con comparación segura. Duplicados ambiguos responden 400; token ausente
o incorrecto 403; sesión inválida 401. Las futuras autorizaciones financieras
deberán añadirse por separado a estas dependencias.

Login y mutaciones exigen Origin exacto en `http://127.0.0.1` o `http://localhost`,
con puertos 8000, 5173 o 4173. Se rechazan ausencia, null, otros puertos, prefijos
engañosos y orígenes externos; Referer no sustituye Origin. Host en modo autenticado
y fronteras privadas exige esas dos formas locales y opcionalmente esos puertos
o 80, sin duplicados. Modo salud histórico conserva compatibilidad previa.

Vite usa fetch relativo y proxy con expresión anclada exclusivamente para health y
auth/login/session/logout, sin reescribir Origin ni aceptar destinos del cliente.
El gateway no se publica mediante ese proxy. Preview hereda el proxy local de Vite;
no es servidor de producción. No se habilita CORS: el navegador usa same-origin.
Las peticiones con query se rechazan en rutas sensibles; la API key válida no
autoriza rutas alternativas. Cookie y API key no se intercambian.

La UI consulta sesión al abrir, conserva CSRF en memoria, vacía la credencial al
enviarla, restaura una sesión válida y muestra su expiración. Muestra errores
genéricos/429/backend no disponible y salud real tras login. Sin saldos, órdenes,
predicciones, resultados financieros o controles inventados. La sesión es validada
por el servidor; ningún booleano del frontend concede acceso.

## Límites, errores y eventos

En POST sensible: JSON exacto `application/json`, máximo real 4096 bytes incluso
sin Content-Length o con tamaño engañoso. Se rechaza framing ambiguo, Content-Length
duplicado/inválido, JSON duplicado, constantes no JSON, UTF-8 inválido, campos extra
y tipos inválidos. Login recibe únicamente `secret`; logout y diagnóstico reciben
`{}`. No se aceptan formularios ni credenciales por query. Se evita validación
Pydantic cruda en las rutas nuevas sin alterar handlers globales previos.

400 ambiguo/malformado; 401 credencial/sesión; 403 Origin/CSRF; 413 tamaño;
415 contenido; 422 contrato; 429 intentos/capacidad; 502 propuesta/fallo inválido;
503 desactivado/no disponible/ocupado; 504 timeout/presupuesto. Respuestas genéricas,
sin cuerpo de entrada, errores internos, rutas personales o payloads de Ollama.
Las comprobaciones de seguridad no usan assert y se prueban con Python -O.

Dos buckets globales e independientes por instancia (login y rechazos gateway),
con lock y reloj inyectable: cinco credenciales fallidas por 60 segundos; la sexta
se rechaza 429 con Retry-After. Memoria de cinco timestamps por bucket, sin mapa de
IPs ni confianza en proxies. Login malformado se rechaza con su código contractual;
no consume el bucket de credenciales incorrectas. No hay bloqueos permanentes ni
protección integral contra abuso; clientes locales comparten cupo y reiniciar lo borra.

Se revisó ErrorEvent/repositorios: admiten eventos sin referencias financieras,
pero su persistencia exigiría abrir SQLite durante autenticación. Se elige bitácora
independiente: ring buffer de 256 eventos por instancia, expulsión del más antiguo,
y logger `app.security`. Sin AgentRun ficticio, ORM o migración nueva. Solo fecha
UTC, componente, categoría interna, correlación UUID generada por servidor y
resultado; rechazos usan AUTH_REJECTED, éxitos AUTH_ACCEPTED en esta bitácora
independiente del enum financiero. No guardar requests, cookies, CSRF ni claves.
Retención: buffer hasta reinicio o reemplazo; no se instala FileHandler. La terminal
puede recibir metadatos sanitizados si configura logging. El lanzador no usa access
log para evitar registrar URLs arbitrarias con datos sensibles.

## Gateway privado diagnóstico

`require_gateway_api_key` exige una única `X-API-Key` correcta antes de **recibir
el cuerpo**, construir contexto, cliente o ejecutar servicio. Ausente/incorrecta/
duplicada responde 401 (429 si se agotó cupo). No se acepta cookie, código admin,
query o cuerpo como sustituto. Clave nunca se pasa al ejecutor, Ollama o prompts.

`POST /api/v1/llm/diagnostic/propose` solo `{}`; contexto fijo artificial
`synthetic-cash-favorable` preparado por servidor, sin precios/modelos/herramientas/
URLs elegidos por cliente. Se valida el contrato y pertenencia exacta de acción y
texto al esquema grounded. No guarda propuestas ni escribe carteras u órdenes.
Una ejecución concurrente por aplicación; no hay fallback.

Por defecto `diagnostic_executor=None`: tras autenticar devuelve 503. No hay
variable de entorno ni request que active un mock o inferencia real. La inyección
interna por factory es una frontera confiable para pruebas y futura supervisión;
no constituye por sí misma un supervisor seguro para un ejecutor arbitrario.
Las pruebas usan `LLMService` existente con `HTTPX.MockTransport`, sin red real.

La supervisión existente está ligada al diagnóstico CLI y a archivos congelados.
No se adapta ni se llama `LLMService.propose` directamente desde el handler.
**Activación real pendiente del Prompt 015**: antes deberá reutilizar tres muestras,
entrada >=4.75 GiB, revalidación antes de carga, suelo 1.5 GiB, un modelo/propuesta,
180 s, identidad/digest, contexto 2048, CPU, loopback/sin nube, interrupción y procesos
propios. No se afirma que esos límites se implementen para un ejecutor arbitrario
inyectado ahora. Perfil único aprobado `qwen3-4b-2048-grounded-v1`, identidad
`qwen3:4b-instruct-2507-q4_K_M`, digest
`0edcdef34593eac1aa2be9c7d06c432dcf81945adca5eca2f27662c18f168ba0`.
Endpoint operativo `/api/v1/llm/propose` ausente; autorización financiera pendiente.

## Encabezados y documentación

Todas las respuestas sensibles, incluidos rechazos, añaden Cache-Control:no-store,
X-Content-Type-Options:nosniff, Referrer-Policy:no-referrer y X-Frame-Options:DENY.
Vite aplica los tres últimos a HTML real, comprobados por HTTP. No se declara CSP
efectiva: no se impuso una política sin validación interactiva de HMR y scripts.
TLS/CSP de distribución quedan para una revisión futura. Swagger/ReDoc continúan
en modo salud; se deshabilitan en modo autenticado para evitar captura de secretos
en interfaces con scripts CDN. OpenAPI local sigue disponible sin credenciales.

## Fuentes y atribución

Requisitos académicos: rúbrica comunicada en [academic-rubric.md](academic-rubric.md),
sin puntos obtenidos; protección integral del simulador pendiente. Los valores
16/30 min/8 h/4096/5 por minuto son decisiones locales autorizadas en Prompt 012,
no valores obligatorios de OWASP.

Recomendaciones consultadas: [OWASP sesiones](https://cheatsheetseries.owasp.org/cheatsheets/Session_Management_Cheat_Sheet.html)
para tokens opacos, revocación y atributos de cookie;
[OWASP CSRF](https://cheatsheetseries.owasp.org/cheatsheets/Cross-Site_Request_Forgery_Prevention_Cheat_Sheet.html)
para token sincronizado y validación de origen;
[OWASP autenticación](https://cheatsheetseries.owasp.org/cheatsheets/Authentication_Cheat_Sheet.html)
para respuestas genéricas y limitación de intentos.
[FastAPI seguridad](https://fastapi.tiangolo.com/reference/security/),
[FastAPI CORS](https://fastapi.tiangolo.com/tutorial/cors/) y
[Vite server options](https://vite.dev/config/server-options.html) orientan las
dependencias y configuración local. La frontera ASGI propia responde a la necesidad
del proyecto de autenticar antes de leer cuerpos; no es una exigencia académica.
