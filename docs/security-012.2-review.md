# Prompt 012.2 — consolidación de autenticación y seguridad local

30 de noviembre de 2026, UTC−6. ADR-013 aprobado por autorización expresa de la
responsable tras revisión externa satisfactoria de 012.1, exclusivamente dentro
del alcance local actual. 012 consolidada; 013 motor de riesgo financiero es la
siguiente etapa pendiente de autorización. No se implementan valores financieros,
riesgo, Paper Trading, scheduler, ciclo, dashboard o evaluación.

## Aprobación y evidencia independiente comunicada

ZIP 012.1: 289 archivos, CRC correcto y SHA-256
`89e54449ab946d2417b585afd642cf25f44f18040189a7af7d8368ca0b08f02e`.
La revisión externa comunicó 272 idénticos, 11 modificados, seis nuevos y ninguna
eliminación respecto de 012; 93 pruebas de seguridad en 1.18 s, 93 con -O en 1.21 s
y 950 de regresión compatible en 26.44 s. Las 76 pruebas forecasting fueron
excluidas de esa regresión independiente por diferencias de dependencias.
Las tres ejecuciones de 1026 de 012.1 pertenecen al entorno Windows oficial.
No se atribuyen estos resultados externos a ejecuciones nuevas de Codex.

El árbol inicial de esta consolidación coincide byte a byte con los 289 archivos
del ZIP 012.1. Se conservan código, pruebas, scripts, dependencias, contratos
financieros, ORM, migraciones, market, forecasting, LSTM, paridad, servicio LLM,
perfiles, prompts, generación grounded y evidencias históricas. No hay cambios
funcionales, instalaciones, inferencias o renormalización global.

## Alcance de ADR-013

Aprobados: credenciales independientes; sesiones opacas en memoria con digest del
token, inactividad 1800 s y duración absoluta 28800 s; rotación/revocación; cookie
HttpOnly/SameSite Strict; CSRF; Origin/Host; rate limiting; sanitización; gateway
X-API-Key independiente de controles administrativos; OpenAPI explícito; proxy
Vite restringido; login/logout React y revalidación al recuperar foco; secretos
fuera del frontend/bundle. Sesiones rechazadas no renuevan actividad.

Límites: un administrador, un proceso, sesiones en memoria; reinicio invalida las
sesiones. HTTP solo desarrollo loopback, no preparado para exposición pública;
sin protección integral contra procesos maliciosos con privilegios locales.
Inferencia HTTP real deshabilitada; supervisión de memoria/procesos pendiente de
015, autorización financiera y operativa del LLM pendientes. No se aprueban valores
financieros propuestos de ADR-004/005 ni se concede una calificación académica.
Esta aceptación no es una auditoría exhaustiva de seguridad.

## Pruebas manuales y procedencia

[Evidencia sanitizada](evidence/security-012.2-manual-acceptance.json): realizadas
por la responsable desde Chrome con FastAPI y Vite en loopback; revisión externa
comunicada de capturas y confirmaciones. **Codex no realizó estas pruebas ni
inspeccionó nuevas capturas en esta consolidación.** No se aportó un mapeo individual
entre cada comprobación y una captura concreta; se preserva ese límite de atribución.

| Comprobación comunicada | Resultado |
| --- | --- |
| Presentación inicial | Satisfactoria |
| Rechazo de credencial incorrecta | Satisfactorio |
| Login correcto | Satisfactorio |
| Sesión conservada al recargar | Satisfactoria |
| Sesión compartida entre pestañas | Satisfactoria |
| Revocación entre pestañas sin recargar | Satisfactoria |
| Backend detenido: sesión sin verificar, sin confundir indisponibilidad y revocación | Satisfactoria |
| Reinicio invalida sesión y solicita nuevo login | Satisfactorio |
| Emulación móvil Chrome sin superposiciones visibles | Satisfactoria |

Total comunicado: 9/9. Consola revisada externamente: 401 de sesión inexistente
esperado; favicon.ico 404 visual sin impacto de autenticación; aviso informativo
React DevTools normal; sin errores inesperados de React observados en esas capturas.
Favicon pendiente de 016. Concurrencia interactiva avanzada, respuestas tardías
con red ralentizada y recuento mediante Network no realizados explícitamente;
pendientes de pruebas integrales en 018. Las pruebas automatizadas de concurrencia
del backend no se presentan como esas pruebas interactivas.

## Configuración manual documentada

La responsable comunicó dificultad al introducir códigos en el lanzador PowerShell,
resuelta generando dos token_urlsafe(32) independientes y asignándolos al entorno
del proceso. Set-Clipboard trasladó temporalmente el administrativo al navegador.
Se documenta una alternativa local en [desarrollo local](local-development.md),
con el comando uvicorn loopback de un worker, sin proxy headers/access log, y
limpieza de variables/portapapeles. No se almacenan valores utilizados, no se
modifica el formato de credenciales ni se ejecuta generación real/Set-Clipboard
durante esta consolidación. El portapapeles y los gestores externos conservan
sus propias limitaciones; no se cambian configuraciones globales.

## Verificación automatizada nueva de 012.2

Python 3.12.10 existente, Node 24.22.1 y npm 11.6.2. Temporales y SQLite desechable
en D:/.cache. No se instalaron ni actualizaron paquetes.

| Verificación nueva | Resultado |
| --- | --- |
| Pytest completo | 1026 passed, 0 failed, 2 warnings; 55.64 s |
| Seguridad Python -O | 93 passed, 0 failed, 2 warnings; 1.51 s |
| Ruff check | Correcto |
| Ruff format --check | 88 archivos conformes |
| pip check | Sin incompatibilidades |
| Alembic sobre SQLite temporal | Upgrade/current/check correctos; e958db89272a (head), sin operaciones nuevas |
| SQLite | integrity_check=ok; foreign_keys=1; foreign_key_check vacío |
| npm.cmd run lint/typecheck/build | Todos exit 0 |

Advertencias visibles: Starlette/HTTPX y la serialización Pydantic del caso negativo
conocido en la suite completa; en -O, Starlette/HTTPX y advertencia pytest sobre
assert fuera de módulos reescritos. No se ocultaron. No se repitieron los modos
con variables APP inicialmente inválidas en 012.2: sus 1026 aprobadas por modo
pertenecen a 012.1 y se conservan como evidencia histórica.

No se iniciaron servidores ni se realizaron solicitudes HTTP reales nuevas en
esta consolidación; las pruebas Pytest de transporte son controladas y la evidencia
HTTP original permanece intacta. No se inició Ollama ni se repitió inferencia.

## Archivos de consolidación y alcance del commit

Solo documentación modificada respecto al ZIP 012.1: README.md y
docs/{security,architecture,decisions,development-status,api-contracts,requirements,
traceability,local-development,academic-rubric}.md. Nuevos: este informe y
docs/evidence/security-012.2-manual-acceptance.json. Los otros 279 archivos
aprobados de 012.1 permanecen idénticos, incluidos código, pruebas y evidencias.

El único commit autorizado incorpora además los cambios aprobados todavía sin
comprometer de 012/012.1: .env.example; backend/app/main.py, core/{security_config,
sessions,security}.py, schemas/auth.py, api/routes/{auth,diagnostic}.py,
api/security_docs.py; backend/tests/conftest.py e integration/{test_security,
test_security_revision}.py; frontend/src/{App.tsx,App.css,api/auth.ts,types/auth.ts,
features/auth/AuthPanel.tsx}, frontend/vite.config.ts; scripts/{start-secure-backend.ps1,
verify-security-012.py,package-review-012.py}; informes/evidencias de 012/012.1 y
documentación enumerada. No se usa git add .; inventario explícito revisado antes
del commit, sin entornos, node_modules, dist, SQLite/WAL/SHM, cachés, logs, .env
personales, credenciales, cookies reutilizables, pesos Ollama o archivos personales.
Los valores sintéticos públicos de fixtures permanecen identificados como pruebas.

## Archivos protegidos y Git

Certificador offline existente: cinco artefactos LSTM y paridad, 12/12 hashes
congelados, 129 rutas protegidas, tres evaluadores 011.7 (compatibilidad, conocidos
y E–H) con exit 0. Sin modificar evidencias históricas; ninguna inferencia nueva.
La copia recuperada desde índice usa core.autocrlf=true solo para ese proceso,
sin configuración global. Se revisan también inventario excluido y patrones de
secretos conocidos, junto con diff manual del alcance. No es detector universal.

Se inspeccionan git diff --cached --check/stat/name-only y el inventario final;
se certifica nuevamente la recuperación desde el índice preparado antes del commit.
La política cr-at-eol permite los CRLF deliberadamente preservados por .gitattributes;
la comprobación predeterminada también se conserva para informar sus avisos sin
normalizar archivos congelados. Resultado sobre índice preparado: 291 archivos,
41 del alcance autorizado frente a HEAD, 129 protegidos idénticos al recuperar,
12/12 hashes, cinco artefactos y paridad correctos; tres evaluadores exit 0.
git diff --cached --check predeterminado y con cr-at-eol: exit 0. Inventario sin
archivos excluidos y cero patrones conocidos de secretos; revisión del diff sin
credenciales reales. Ninguna diferencia de trabajo sin preparar. Se repite la
certificación después de incorporar este resultado documental al índice.
No se modifican credenciales/autoría/remotos/ramas ni el backup.

## Procesos y almacenamiento

Vite preexistente en 127.0.0.1:5173, PID 19204, ajeno a esta ejecución: no se detuvo.
Otro node preexistente, PID 32696, tampoco se modificó. Puertos 8000, 4173 y 11434
libres en las comprobaciones iniciales; sin proceso Ollama observado. No se lanzaron
servidores propios ni se cerró la sesión de trabajo de la responsable.

Espacio inicial: C: 5,236,375,552 bytes; D: 298,205,978,624 bytes. Medición posterior
a pruebas: C: 5,231,497,216 bytes; D: 298,162,458,624 bytes. C: permanece por encima
del mínimo autorizado de 4 GiB. Cachés, bases y temporales nuevos en D:; sin limpieza
de archivos personales. Los valores pueden variar por procesos del sistema.

## Commit y siguientes pasos

Mensaje autorizado: `feat(security): add admin sessions and authenticated LLM gateway`.
HEAD inicial: `943a5f25c12be83c2c78684036cde48d0dc3110d`, rama main, árbol inicial
con todos los cambios aprobados 012/012.1, índice sin preparar y ZIP 012.1 idéntico.
La revisión automática de aprobación rechazó la ejecución de git commit: consideró
que no había autorización fiable en la transcripción para ese efecto preciso de
creación de historial sobre main, aunque el Prompt 012.2 adjunto lo solicita.
Ese primer comando no se ejecutó ni creó un commit. La responsable confirmó
posteriormente de forma explícita en el chat la creación del único commit local
en main con el mensaje indicado, sin push. Se revalida el índice preparado y se
reintenta por la vía normal autorizada, sin eludir la revisión automática.
El hash y estado final se comunican después de crear efectivamente el commit;
no se añade un hash autorreferencial a este informe.
No se ejecuta push ni se inicia Prompt 013.
