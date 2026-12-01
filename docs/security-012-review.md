# Prompt 012 — revisión de autenticación y seguridad local

Fecha: 30 de noviembre de 2026, UTC−6. Implementación para revisión externa;
ADR-013 no aprobado automáticamente. Sin autorización financiera o Prompt 013.

## 1. Implementación y arquitectura

Primera autenticación funcional admin: login, sesión revocable, logout y CSRF;
React integrado mediante proxy exacto Vite. Gateway separado con X-API-Key antes
de leer cuerpos. Estado por aplicación, locks y memoria acotada. Configuración
process-only; modo salud original conservado. [Diseño completo](security.md).

## 2. Archivos nuevos y modificados

Nuevos: backend/app/core/{security_config,security,sessions}.py,
backend/app/schemas/auth.py, backend/app/api/routes/{auth,diagnostic}.py,
backend/tests/integration/test_security.py; frontend/src/api/auth.ts,
frontend/src/types/auth.ts, frontend/src/features/auth/AuthPanel.tsx;
scripts/{start-secure-backend.ps1,verify-security-012.py,package-review-012.py};
docs/security.md, este informe y evidencias security-012-*.

Modificados: .env.example, README.md, backend/app/main.py,
backend/tests/conftest.py, frontend/src/{App.tsx,App.css}, frontend/vite.config.ts,
docs/{architecture,decisions,api-contracts,requirements,development-status,
local-development,traceability,academic-rubric}.md.
Conftest aísla también las tres variables de seguridad, sin cambiar pruebas previas.

## 3. Credenciales y configuración

Dos secretos independientes token_urlsafe(32), formato base64url canónico,
sin valores vacíos/control/placeholders conocidos ni claves iguales. SecretStr,
compare_digest y errores genéricos. AUTH_ENABLED explícito; configuración inválida
impide crear aplicación, sin modo degradado público. No carga .env. Rechazo de
modo production autenticado: solo implementación HTTP local.
No se generan ni solicitan secretos reales. El script solicita entrada oculta,
usa entorno de proceso y restaura variables; parser PowerShell: cero errores.
Su interacción de entrada real queda para la responsable. Procedimiento manual
alternativo y comando de generación exclusivamente local en security.md.

## 4. Sesiones

Tokens aleatorios opacos, digest SHA-256 en servidor, UUID interno, rol admin,
UTC diagnóstica y expiración monotónica. Inactividad 30 min, absoluta 8 h,
16 sesiones; historial retirado hasta 64 digests. Cada login rota sesión propia;
capacidad llena rechaza nuevas sin expulsar otras. Concurrencia y aislamiento
entre apps comprobados. Reinicio invalida todo; sin persistencia financiera.
Cookie HttpOnly, SameSite=Strict, Path=/api/v1, sin Domain, Max-Age=28800;
Secure=false exclusivamente por HTTP loopback. TLS externo requiere otra revisión.

## 5. CSRF y controles futuros

Token sincronizado independiente ligado a sesión válida, solo memoria React.
Logout exige sesión, Origin exacto y X-CSRF-Token. Rechaza ausentes, incorrectos,
de otra sesión, expirados y duplicados. Logout por GET no existe. Futuras consultas
privadas usarán require_admin_session; mutaciones require_admin_csrf; ninguna
dependencia sustituye autorización determinista de riesgo.

## 6. Límites y sanitización

Máximo real de 4096 bytes en POST nuevos, incluso fragmentados o con longitud
engañosa; rechazo antes de copiar un chunk que exceda cupo. JSON sin claves
duplicadas/constantes no JSON, campos extra, UTF-8 inválido o tipos incorrectos.
Solo application/json; login acepta secret, logout/diagnóstico `{}`.
Gateway autentica antes de recibir cuerpo; comprobado con receive prohibido.
Secretos sintéticos en campos, headers, extras, JSON malformado, tamaño y
excepciones no aparecen en respuestas, logs capturados, OpenAPI o bundle.
No se presentan patrones de búsqueda como detector infalible de cualquier secreto.

## 7. Limitación de intentos

Buckets independientes login/gateway, cinco credenciales fallidas por 60 s,
429 y Retry-After; clocks inyectados sin esperas prolongadas. Estructuras acotadas,
locks, sin mapas de IP o confianza en X-Forwarded-For. Clientes locales comparten
cupo. Reinicio lo restablece; no bloqueos permanentes ni garantía antiabuso total.

## 8. Red y proxy

FastAPI 127.0.0.1:8000, Vite 127.0.0.1:5173, preview configurado 127.0.0.1:4173.
Host local exacto; Origin exacto para login/mutaciones; null/ausente/externo y
prefijos engañosos rechazados. Lanzador sin interpretación de proxy headers ni
access log. Sin CORS, LAN, túneles, firewall o proxy MEXC/Ollama. HTTP real confirma
Host externo rechazado, proxy Vite permite solo salud/auth y no altera Origin.
Pruebas HTTP del proxy sobre 5173; preview 4173 solo verificado en configuración.

## 9. Gateway y permisos

API key no autoriza controles administrativos y cookie/admin secret no autorizan
gateway. Rechazos 401 antes de cuerpo/contexto/servicio; duplicados gateway también
401; rate limit 429. Endpoint operativo /llm/propose ausente. Ruta diagnóstica solo
contexto artificial fijo del servidor y validación grounded exacta; sin órdenes,
persistencia operativa, carteras o generación controlada por cliente.

## 10. Inferencia real pendiente

Ejecutor por defecto ausente: 503 seguro tras autenticación. No hay mocks como
fallback ni selección externa de ejecutor. Integración interna comprobada con
LLMService y HTTPX.MockTransport, sin sockets Ollama o MEXC. No ocurrió inferencia
HTTP real ni nueva inferencia CLI. Supervisión real de memoria/procesos permanece
pendiente de Prompt 015 para no modificar fuentes congeladas. La inyección interna
de pruebas no implementa supervisión de un ejecutor arbitrario. Identidad, digest,
perfil grounded-v1, CPU/2048/180 s y guardias históricas intactos; no se activan.

## 11. HTTP real

[Evidencia sanitizada](evidence/security-012-http.json): cliente HTTPX sobre sockets
locales y credenciales sintéticas, no navegador automatizado. Salud 200; login
inválido 401 y válido 200; cookie HttpOnly recibida; sesión 200; logout sin CSRF
403 y correcto 204; cookie retirada reutilizada 401; gateway ausente/incorrecto
401, correcto 503; Origin externo 403 y Host externo 400. Vite HTML, salud,
login/sesión/logout vía proxy comprobados; gateway y rutas con sufijos bloqueados
404. Los procesos propios se detuvieron y puertos quedaron libres.

## 12. Eventos

Bitácora independiente de 256 eventos por aplicación y logger app.security,
solo UTC/componente/categoría/correlación generada/resultado/código. AUTH_REJECTED
para rechazos; AUTH_ACCEPTED para éxitos en esta bitácora independiente.
Login, logout, expiración/revocación al consultar, gateway, CSRF, Origin y cupos
comprobados. Sin AgentRun ficticio ni SQLite durante autenticación. CP-05 queda
cubierto en autenticación; ciclo/persistencia integral se completan posteriormente.

## 13. Frontend

Campo enmascarado y mostrar/ocultar, carga, validación básica, errores genéricos,
429/backend no disponible, consulta inicial de sesión, restauración tras recarga,
logout y expiración. CSRF solo memoria; input limpiado al enviar. Estado admin y
salud real; tema oscuro/dorado, aviso académico y Paper Trading conservados.
Sin secretos en VITE/localStorage/sessionStorage, API key fuera de React.
No se inventan finanzas, predicciones ni controles de trading.

## 14. Frontend verificado y pendiente visual

Lint, TypeScript, build y npm ls ejecutados con node_modules existentes, sin
instalaciones ni lockfile nuevo. HTML servido realmente: nosniff, no-referrer y
DENY observados. CSP ausente: no se declara una CSP efectiva ni HMR visual validado.
No había herramienta de navegador instalada; prueba visual interactiva, accesibilidad
completa y login en navegador quedan pendientes para la responsable. La integración
se comprobó por HTTP real; no se afirma un login interactivo en navegador.

## 15. Pruebas y comprobaciones

Resultados finales en [evidencia de verificaciones](evidence/security-012-verification.json).
Se conservan 933 pruebas anteriores y se añaden 72 de seguridad. Los modos completos
normal, APP_ENV inicialmente inválido y APP_API_PREFIX inicialmente inválido se
ejecutan con temporales explícitos D:. Comprobación de seguridad adicional bajo
python -O; producción no depende de assert. Sin solicitudes reales MEXC/Ollama.
Advertencias conocidas Starlette/HTTPX y serialización Pydantic se mantienen visibles;
el modo optimizado añade la advertencia de pytest sobre assert fuera de tests.

| Modo final | Aprobadas | Fallidas | Advertencias | Tiempo pytest |
| --- | --- | --- | --- | --- |
| Completo normal | 1005 | 0 | 2 | 82.76 s |
| APP_ENV inicialmente inválido | 1005 | 0 | 2 | 81.12 s |
| APP_API_PREFIX inicialmente inválido | 1005 | 0 | 2 | 81.35 s |
| Seguridad Python -O | 72 | 0 | 2 | 2.55 s |
| Seguridad focalizada final, captura INFO | 72 | 0 | 1 | 1.41 s |

## 16. Ruff, dependencias y base temporal

Ruff check y format --check para backend y scripts nuevos; pip check, Alembic
upgrade/current --check-heads/check sobre SQLite temporal D:; integrity_check,
foreign_keys y foreign_key_check. Sin migraciones ni cambios ORM/contratos
financieros. Resultados exactos en la evidencia, no inferidos de pruebas históricas.
Todos finalizaron con exit 0: Ruff backend (86 archivos formateados), los dos
scripts Python nuevos, pip check sin incompatibilidades, Alembic en
e958db89272a (head) sin operaciones nuevas; integrity_check=ok, foreign_keys=1,
foreign_key_check sin violaciones. Frontend lint/typecheck/build/npm ls: exit 0.
git diff --check y variante con cr-at-eol: exit 0, conservando avisos CRLF/LF.

## 17. Protección de archivos congelados

[Auditoría](evidence/security-012-protection.json): 129 rutas protegidas idénticas,
12/12 hashes 011.7, cinco artefactos LSTM y fixture de paridad verificados.
Market/forecasting/LLM, perfiles, prompts, generadores, rúbricas y evidencias
históricas sin cambios. Certificador existente recuperó índice en copia aislada D:
sin staging; se contrasta además árbol de trabajo contra baseline inicial por SHA.
No se renormalizó globalmente ni modificaron hashes históricos.

## 18. Evaluadores históricos

Compatibilidad, conocidos y E–H: tres evaluadores offline exit 0 en copia del índice,
sin sobrescribir evidencias originales. Se verifican inferencias anteriores 011.7,
no se presentan como inferencias nuevas o resultados financieros del Prompt 012.

## 19. ADR y rúbrica

ADR-013 pendiente de revisión externa; ADR-012 mantiene aprobación arquitectónica
y diagnóstica previa. No se aprueban ADR-004/005 ni asignan puntos académicos.
Protección integral de futuros controles financieros y simulador permanece pendiente.

## 20. Git

Inicial: main, HEAD 943a5f25c12be83c2c78684036cde48d0dc3110d, árbol limpio,
sincronizada con referencia local origin/main; no se realizó fetch ni se afirma
comprobación remota nueva. Final: cambios de Prompt 012 sin staging, HEAD/ramas/
remotos intactos. Backup/before-author-correction sin cambios. Sin git add, commit,
push, cambios de credenciales o historia. La pestaña IDE de rebase no fue modificada.

## 21. Espacio y entorno

Python 3.12.10 en .venv existente; Node 24.22.1 y npm 11.6.2. Espacio inicial:
C: 5,098,659,840 bytes (4.748 GiB); D: 298,468,966,400 bytes (277.971 GiB).
Mediciones finales exactas en evidencia. Mínimo autorizado C: 4 GiB conservado.
Medición de cierre anterior al empaquetado: C: 5,078,429,696 bytes (4.730 GiB),
D: 298,325,291,008 bytes (277.837 GiB).
Sin instalaciones/descargas. Cachés, bases de prueba y temporales nuevos en D:.
Consulta CIM de disco denegada por el entorno; medición realizada con
shutil.disk_usage (GetDiskFreeSpaceEx), sin cambiar permisos del sistema.

## 22. Procesos y puertos

Verificador real inició exclusivamente sus propios procesos FastAPI y Vite, bind
127.0.0.1. Los detuvo al terminar. Ollama no iniciado; consulta de procesos sin
Ollama y bind de prueba confirma 11434 libre. 8000/5173 libres tras comprobaciones.
No se detuvieron procesos ajenos ni se modificaron configuraciones globales.

## 23. Fallos de desarrollo corregidos

Primera ejecución de pruebas nuevas: fixtures sintéticos tenían longitud incorrecta;
corregidos sin cambiar validación. Segunda: el cliente LLM existente no implementa
context manager; se corrigió adaptador de pruebas para cerrar explícitamente.
Primer Pytest completo: 991 pasadas/1 fallida al ampliar catálogo de modo salud;
se corrigió registro condicional de rutas, conservando prueba LLM original.
Primer uso del certificador rechazó una ruta de snapshot fuera de .cache del
proyecto; repetido en ruta correcta, sin escribir fuera del workspace.
Ruff inicial señaló formato pendiente y se aplicó solo a archivos nuevos/autorizados.
Ninguno de estos resultados iniciales se presenta como verificación final aprobada.

## 24. Limitaciones

HTTP loopback no equivale a HTTPS; sin defensa contra procesos locales con mismos
privilegios. Sesiones/límites/eventos en memoria, un worker, sin recuperación de
contraseña ni usuarios múltiples. CSP/preview visual y entrada interactiva del
lanzador pendientes. Diagnóstico HTTP real y supervisor pendiente de Prompt 015.
Riesgo, simulador, scheduler, ciclo, persistencia operativa y trading pendientes.
No se inició Prompt 013. Alcance deliberado, no funcionalidades declaradas completas.

## 25. Evidencias y exclusiones

JSON pequeños sanitizados separan HTTP real, pruebas controladas MockTransport,
pruebas unitarias y certificación offline de 011.7. Sin cookies, tokens CSRF,
credenciales sintéticas completas, logs crudos o archivos .env reales. ZIP excluye
.git, .venv, node_modules, dist, SQLite/WAL/SHM, cachés, datasets completos,
ejecutables/instaladores, pesos Ollama y temporales; incluye artefactos LSTM aprobados.

## 26. ZIP y SHA-256

Entrega: `D:\GitHub\btc-trading-agent-review-012.zip`. CRC, inventario y comparación
byte por byte se verifican al empaquetar y tras copiar al destino solicitado.
El SHA-256 exacto se entrega por separado junto al ZIP y en el mensaje final:
`D:\GitHub\btc-trading-agent-review-012.zip.sha256`.
Se mantiene fuera del ZIP porque incluir su propio hash dentro del informe
archivado produciría una referencia circular. No se modifica el árbol después
de empaquetar sin regenerar y volver a verificar el archivo.
