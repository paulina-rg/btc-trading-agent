# Informe de revisión — Prompt 016

Entrega para revisión externa. ADR-018 pendiente; no se declara terminado el
proyecto ni se inicia 017. Solo dinero virtual.

## 1. Resumen

Cinco vistas React/TypeScript conectadas mediante autenticación real y contratos
backend. Datos persistidos, navegación responsiva, SVG nativo y controles
administrativos. Sin instalaciones, nuevas consultas MEXC/Ollama o ciclo real.

## 2. Arquitectura

Proveedor único de sesión; AppShell; clientes/decodificadores API; componentes y
features por dominio. Backend modular `app/dashboard`; ninguna modificación a
riesgo, contabilidad, modelos, prompts, estrategia o migraciones. [Diseño](dashboard.md).

## 3. Diseño y secciones

Identidad oscura/dorada, recursos locales y unidades USDT. Resumen; Mercado y
predicción; Inteligencia y decisiones; Operaciones y riesgo; Sistema y eventos.
Paper Trading visible y banner adicional de procedencia en entorno controlado.

## 4. Archivos nuevos y modificados

Nuevos: módulo dashboard, router, pruebas backend, módulos frontend, favicon,
loader/tests nativos, launcher operativo deliberado, runners de verificación,
documentación, capturas y evidencia. Cambios backend existentes limitados a
registro de rutas, SensitiveBoundary y OpenAPI. Frontend funcional reorganizado.
Documentos vigentes actualizados conservando antecedentes históricos.
Inventario exacto en `dashboard-016-git-inventory.json` y en el inventario lateral ZIP.

## 5. Contratos backend nuevos

GET `/api/v1/dashboard` y `/api/v1/dashboard/decisions/{decision_id}`, sin query; GET `/api/v1/dashboard/history/{resource}` con paginación acotada.
Lectura consistente, filtrada por cartera, sin mutación o dependencias externas.
No cambia rutas previas, paginación o body `{}` de controles. Detalle por ID evita
romper el contrato histórico. [Justificación y campos](dashboard.md#contratos-nuevos-de-lectura).

## 6. Autenticación

Cookie HttpOnly/SameSite Strict y CSRF en memoria; sesión verificada antes de
mostrar finanzas. Revalidación al volver; 401 elimina sesión y datos, aborta
consultas y descarta respuestas tardías. Sin almacenamiento persistente de credenciales.

## 7. Polling

Timeout recursivo de 5 s y 2 s durante preparación; sin solapamiento del recurso
periódico, con refresco manual agrupado, cancelación y suspensión al ocultarse.
Los historiales se consultan al abrir/paginar/cambiar conteos, sin polling propio.

## 8. Expiración de sesiones

Los nuevos GET, incluidos todos los historiales automáticos, no renuevan inactividad. Conservan expiración absoluta, revocación,
rechazo con AUTH_ENABLED=false y comprobación de sesión al finalizar la proyección.
Consultas administrativas explícitas mantienen la semántica aprobada. El temporizador
cliente es conservador; una renovación del servidor puede requerir nueva verificación UI.

## 9. Controles administrativos

START/PAUSE/STOP envían cookie, CSRF, JSON y `{}`. No hay BUY/SELL, edición de
políticas, cambio de frecuencia o autoridad financiera del navegador. START informa
dinero virtual; STOP conserva cartera y no liquida. Logout no detiene el backend.

## 10. Concurrencia

Pendientes por acción y coordinador compartido entre vistas. STOP/PAUSE siguen
habilitados durante START. Comparación de generaciones impide sobrescritura antigua.
Error/timeout exige lectura administrativa autoritativa antes de reintentar; no hay
reintentos POST automáticos ni cancelación supuesta de trabajo backend.

## 11. Recuperación persistida

La cartera operativa conserva decisión con prediction_id nulo. Se recupera el UUID
exacto desde CONTEXT_PREPARED del mismo run, se compara toda Prediction y se muestra
prediction_link. No se altera el registro ni se elige por recencia global.
Se diferencian último ciclo iniciado/completado, decisión, observación y valoración.
LIVE_DAILY_ACQUIRED permite una observación posterior sin fabricar otra decisión. La latencia LLM se selecciona de LIVE_DECISION_READY con propuesta/predicción exactas, sin enviar respuestas internas al cliente.

## 12. Gráficas

Equity: últimos 100 registros reales del contexto, orden determinista, SVG sin
suavizado ni muestras intermedias; una muestra es un punto. Espaciado por orden
registrado declarado, con tabla exacta y timestamps. Velas: hasta 60 OHLC persistidos.
SMA20/volatilidad/rendimientos conservan la función backend original.

## 13. Historial financiero

FinancialExecution de `/orders`: señales y protecciones sin duplicación. Precio,
cantidades, bruto, comisión, slippage informativo, débito/crédito, PnL y escenario.
NO_ORDER no cuenta como ejecución; ventas protectoras no inventan ciclos diarios.
El estado vacío correcto indica que todavía no existen órdenes ejecutadas.

## 14. Riesgo

Configuración de backend, solo lectura. Estado diario fechado, exposición,
bloqueo/restricción y protección persistida. SL/TP efectivos no aplican sin posición.
Un límite visual no autoriza operación; el backend sigue siendo la autoridad.

## 15. Precisión

Decimal financiero como string; redondeo visual mediante strings/BigInt. Number se
limita a coordenadas y magnitudes de presentación/modelo. Detalle conserva valores
exactos. 0.000647989145363681 se presenta como 0.0648%, no 0.000647989%.

## 16. Estado del sistema

Flags de preparación muestreados y fechados: preparing, ready registrado,
models_verified, market_ready_at y last_failure. No garantizan salud actual de
Ollama/carga del modelo. Recuperación, cooldown, revisión y política operativa visibles.

## 17. Casos de error

Pruebas de 401/403/429/503, backend no disponible, dato inválido, respuesta tardía,
sesión revocada/expirada, control sin confirmar y polling oculto. La caída de conexión
se simula en el navegador controlado, se muestran datos anteriores y se recupera.
La bitácora no renderiza payloads arbitrarios, thinking, secretos o tracebacks.

## 18. Capturas

15 PNG `dashboard-016-*`: resumen escritorio/portátil/tablet/móvil, mercado,
decisiones, operaciones y sistema en escritorio/móvil, preparación y desconexión.
Son CONTROLLED_015A con servicios sintéticos y riesgo/broker reales; no rentabilidad
Live Paper. Ninguna captura contiene el formulario con credenciales introducidas.

- [Resumen escritorio](evidence/dashboard-016-resumen-desktop.png).
- [Resumen móvil](evidence/dashboard-016-resumen-mobile.png).
- [Mercado](evidence/dashboard-016-mercado.png).
- [Decisiones](evidence/dashboard-016-decisiones.png).
- [Operaciones y riesgo](evidence/dashboard-016-operaciones.png).
- [Sistema](evidence/dashboard-016-sistema.png).
- [Preparación](evidence/dashboard-016-preparacion.png).
- [Backend no disponible](evidence/dashboard-016-backend-no-disponible.png).
- [Error y reintento de historial](evidence/dashboard-016-error-historial.png).

## 19. Responsividad

Comprobación automática Chrome a 1440, 1280, 768 y 390 px; sin desbordamiento
horizontal de página. Navegación/tablas desplazan localmente. No se confunde
esta evidencia con una aceptación manual por la responsable.

## 20. Accesibilidad

Etiquetas de acceso, foco visible, teclado mediante controles nativos, estados
textuales/alert/status, tablas y detalle alternativo a SVG, lang=es, UTC explícito,
reduced-motion. Inspección visual de escritorio y móvil; no auditoría WCAG exhaustiva
ni prueba integral con lector de pantalla.

## 21. Pruebas backend

38 pruebas nuevas de dashboard pasan con bases aisladas. Incluyen seguridad pasiva,
expiración/revocación, vigencia al terminar, no-red/no-mutación, posición/protección,
NO_ORDER, PnL protector exacto, referencias ausentes/ajenas, adquisición sin decisión,
reinicio de estado y rechazo de snapshot volátil incompatible.
Verificación oficial Python 3.12.10: **1699 passed** en cada una de tres suites
completas: normal, APP_ENV inicialmente inválido y APP_API_PREFIX inicialmente inválido.
Con -O: dashboard **38**, Live Paper **147**, agente **165**, API/seguridad **188**,
Paper Broker **148**, riesgo **175**. Los bloques se solapan y no se suman.
[Registro completo sanitizado](evidence/dashboard-016-verification-20261202T000915.json).

## 22. Pruebas frontend

25 pruebas Node nativo, sin instalar herramientas: sesiones, errores, respuestas
tardías, cancelación, controles/generaciones, polling, Decimal/porcentajes/UTC,
paginación, roles accesibles y decodificación de la respuesta controlada real.
Chrome/CDP usa HTTP loopback y backend autenticado CONTROLLED_015A: 25 comprobaciones
y 15 capturas. No es una prueba manual. [Evidencia](evidence/dashboard-016-browser.json).

## 23. Verificaciones técnicas

Ruff check/format, pip check, Alembic upgrade/check en base temporal, SQLite
integrity_check/FK y git diff --check con cr-at-eol conformes. Frontend final:
typecheck, lint, build y 25 pruebas nativas conformes después de los últimos
ajustes. [Certificación final](evidence/dashboard-016-final.json).
Se conservan warnings de dependencias y de pytest -O en los resúmenes sanitizados.
Git puede advertir conversión CRLF/LF según atributos existentes; no hay
renormalización global o modificación de rutas protegidas por ello.

## 24. Archivos congelados

129 rutas protegidas exactas, 12 hashes congelados de 011.7 y 5 originales LSTM/escaladores verificados. Fixture de paridad y tres evaluadores offline 011.7 conformes. Los evaluadores conservan su alcance diagnóstico, sin evaluación financiera nueva.
Políticas, modelos/escaladores/manifiesto, paridad, prompts/generador, evaluadores,
migraciones, riesgo/broker, dependencias backend y package.json/lockfile se conservan.

## 25. Cartera inicial y final

Inicial verificada con SQLite mode=ro: STOPPED, cash 50000 USDT, 0 BTC; una
predicción, una decisión, un ciclo, un recibo y cero órdenes. Integridad OK; FK sin errores.
SHA esperado `f41cbd0c85b44cc01d63455b4decb9f9c08aa2afb7de2b78c06e5b7765777289`.
Final: misma SHA-256, STOPPED, 50000 USDT virtuales, 0 BTC, una predicción,
una decisión, un ciclo, un recibo y cero órdenes. Lectura mode=ro e integridad/FK
conformes. No hubo otra operación real. [Estado final](evidence/dashboard-016-final.json).
No se inicia LiveDatabase, launcher operativo o migración contra esta base.

## 26. Recursos

Inicial: C 5292494848 bytes; D 292514152448 bytes; RAM total 16934232064 y
disponible 5876600832 bytes. Get-PSDrive no resultó fiable y WMI denegó acceso;
se usaron disk_usage y GlobalMemoryStatusEx. Mínimo C: 4294967296 bytes.
Final de la certificación: C 5272252416 bytes; D 290664812544 bytes; RAM disponible 6191071232 de 16934232064 bytes. C supera 4 GiB. El inventario lateral conserva además la medición posterior al empaquetado.
Sin instalaciones/descargas; temporales, entornos, modelos y cachés existentes en D:.

## 27. Limitaciones e incidencias

Sin prueba operativa real del launcher, modelos, MEXC/Ollama o nuevo ciclo; se
conserva el único ciclo aprobado de 015. Sin rentabilidad o métrica académica nueva.
La preparación del navegador es un adaptador sintético identificado, con demora
para comprobar concurrencia, no una carga real del modelo.

Chrome requirió ejecución fuera del sandbox para su protocolo y cierre de procesos
propios; la primera ejecución restringida quedó bloqueada y se cerró por PID/hora
verificados. Se corrigieron problemas hallados de login inicial, selección accesible
y fixture de cancelación, conservando la distinción de entorno. No se dejaron servicios.
Una ejecución preliminar detectó error de colección con APP_ENV inválido por
una importación prematura en el archivo de pruebas nuevo; se movió al fixture.
La evidencia fallida se conserva en dashboard-016-verification-20261201T234802.json.
Las tres suites definitivas corrieron sobre fuentes backend idénticas. Después
se mejoraron márgenes/tipografía SVG y refresco/reintento de historiales en seis
archivos frontend; se repitieron sus cuatro comprobaciones y el navegador.
La certificación identifica esos archivos, sin dispensar pruebas fallidas ni repetir
innecesariamente el backend congelado. Tab se comprobó con foco emulado de Chrome
headless y desplazamiento efectivo al siguiente control. Los puertos propios
8000, 5173 y 9224 quedaron libres.

## 28. ADR-018

Implementada y pendiente de revisión externa. No se aprueba automáticamente;
no se atribuye aprobación académica ni se inicia 017.

## 29. Estado Git

Línea base main `bfca5ab95eb5e014dbb1acba4b7a47cc0357db80`, igual a la referencia
local origin/main al inicio. Árbol inicialmente limpio; no rebase activo aunque
la pestaña IDE apuntaba a un antiguo todo. Sin fetch o acreditación remota nueva.
No git add, commit, push, cambio de ramas/remotos/autoría o modificación de backup.
El árbol queda con la entrega 016 para revisión; inventario adjunto.

## 30. ZIP de revisión

Destino autorizado: `D:\GitHub\btc-trading-agent-review-016.zip`.
Inventario lateral: `btc-trading-agent-review-016.inventory.json`.
SHA-256 separado: `btc-trading-agent-review-016.sha256` y respuesta final.
El informe se crea antes del ZIP; su checksum se mantiene fuera del propio archivo
para evitar una referencia circular. El empaquetador verifica CRC, inventario y
igualdad byte por byte, excluyendo Git, entornos, dependencias instaladas, dist,
cachés, bases privadas, secretos, logs, respaldos, pesos Ollama y TE.
Este es el informe previo al empaquetado. El resultado efectivo posterior de CRC,
igualdad byte por byte y SHA-256 se registra en los archivos laterales indicados;
ningún checksum del propio ZIP se introduce circularmente dentro del ZIP.
