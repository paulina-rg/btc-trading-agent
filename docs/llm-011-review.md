# Entrega Prompt 011 — 29 de noviembre de 2026, UTC−6

Actualización autorizada: [Prompt 011.1](llm-011.1-review.md) conserva este informe
y las evidencias 011 como antecedentes. Infraestructura satisfactoria según revisión
externa comunicada; v4 incorpora schema contextual y nueva evaluación. ADR-012 y
selección definitiva continúan pendientes; resultados de esta sección corresponden a 011.

Integración Ollama **interna**, sujeta a revisión externa. No implementa trading real
ni simulado, autenticación HTTP, scheduler, riesgo operativo o ciclo del agente.
Sin git add, commit, push, cambios de ramas/remotos/historia ni avance al Prompt 012.

**Resultado de selección: ningún modelo seleccionado.** El 3B obtuvo 5/6 propuestas
válidas con v3, falló la fecha de una y mostró errores de interpretación/estado.
El mínimo 6/6 y la calidad exigida no se superaron. El 7B no se descargó porque la
RAM física disponible tras liberar 3B era inferior al tamaño publicado de sus pesos,
antes de agregar contexto/runtime. La selección queda pendiente de revisión externa.

## Implementación y archivos

Cliente HTTPX síncrono con destino loopback fijo, sin proxies/redirecciones, allowlist
de cinco endpoints y sin descargas operativas. Identidad tag/digest/versión validada
antes de inferencia. Contexto copiado, revalidado y protegido; Decimal exacto, null
preservado y separación de relojes Live Paper/replay. Tres herramientas literales,
sin SQL, archivos, comandos ni efectos financieros. Tool calling nativo acotado,
fase final JSON Schema aprobado y parser estricto sin reparaciones/fallback.

Árbol real añadido (solo archivos versionables de esta etapa):

```text
backend/app/llm/
  __init__.py
  client.py
  config.py
  context.py
  diagnostics.py
  errors.py
  prompts.py
  service.py
  tools.py
  validation.py
backend/tests/unit/test_llm.py
config/llm.json
scripts/
  start-ollama.ps1
  stop-ollama.ps1
  package-review-011.py
docs/
  llm-integration.md
  llm-011-review.md
  evidence/llm-011-*.json
  evidence/llm-011-prompt-v{1,2,3}.txt
```

Actualizados: README, arquitectura, decisiones (ADR-012 bajo revisión), estado,
desarrollo local, trazabilidad, nota de API interna y .env.example. No hay tipos
públicos nuevos ni rutas financieras. Prompt, herramientas y esquema están
versionados en código/configuración; no se carga ningún modelo durante imports.

## Entorno e instalación observados

Inicio limpio en `main`, HEAD `bb29629d5ff1447e6a216781a85681a9ac8b082f`.
La pestaña IDE `git-rebase-todo` no era evidencia de rebase activo: `git status`
no reportó rebase. Python 3.12.10 en `.venv` existente, sin cambios de dependencias.
La primera invocación desde raíz falló colección por `app` no importable; repetida
desde `backend` pasó con 577 pruebas en 46.25 s y dos advertencias conocidas.

Hardware verificado por CIM de solo lectura tras denegación del sandbox:
Windows 11 Home Single Language 10.0.22631, Intel i7-11370H, 4 núcleos/8 hilos,
16,537,336 KiB RAM visible (15.77 GiB), Intel Iris Xe. No NVIDIA en los controladores
detectados. Memoria física inicial disponible: 3,571,584 KiB (3.406 GiB).

Ollama estable oficial **0.40.19**, release no prerelease del 26 de noviembre.
[Release oficial](https://github.com/ollama/ollama/releases/tag/v0.40.19),
[paquete](https://github.com/ollama/ollama/releases/download/v0.40.19/ollama-windows-amd64.zip),
[checksums oficiales](https://github.com/ollama/ollama/releases/download/v0.40.19/sha256sum.txt).
ZIP 1,718,318,809 bytes; SHA-256 local coincide con el checksum oficial y digest
del asset GitHub:
`0114b9f103d783b96f14390cf7f11d0fa360040b3ee9941f370fdee503cca308`.
80 rutas internas inspeccionadas, sin traversal; extracción solo en destino vacío.
Authenticode del ejecutable: **Valid**, firmante Ollama Inc. Ollama publica código
bajo [MIT](https://github.com/ollama/ollama/blob/v0.40.19/LICENSE); la licencia del modelo se distingue abajo.

Ejecutable `D:\AI-Dev\ollama\app\ollama.exe`; modelos `D:\AI-Dev\ollama\models`;
logs `D:\AI-Dev\ollama\logs`; ZIP y temporales `D:\AI-Dev\temp`. Directorios app/models
ya existían vacíos; no se detectaron instalación/proceso previos ajenos al proyecto.
Sin GUI, drivers, CUDA instalado, paquetes GPU opcionales, PATH global ni servicio.
El paquete base incluye bibliotecas GPU; no se afirma que sea una distribución CPU pura.

La descarga inicial lenta por Invoke-WebRequest se reanudó con curl desde byte
711908956, deteniendo solo el PID propio verificado. El hash completo posterior
coincidió. El primer pull tuvo un fallo de tratamiento de stderr por PowerShell,
no una inferencia fallida: se continuó mediante Start-Process con logs separados.
Un fragmento se estancó al 95%; se reiniciaron únicamente CLI/servidor propios para
reanudar, conservando todos los archivos y registros. No se borraron cachés/pesos.

Variables solo del proceso: OLLAMA_HOST=127.0.0.1:11434, OLLAMA_MODELS en D:,
OLLAMA_NO_CLOUD=1, OLLAMA_NUM_PARALLEL=1, OLLAMA_MAX_LOADED_MODELS=1,
TEMP/TMP en D:. Preferencia CPU adicional: OLLAMA_VULKAN=0, CUDA_VISIBLE_DEVICES=-1
y num_gpu=0 por solicitud. Sin cambios permanentes ni firewall. Ollama creó
`~/.ollama/id_ed25519` (387 bytes) y su pública (81 bytes) en C:, configuración
auxiliar inevitable observada. No se leyeron ni copiaron sus contenidos.

Primer servidor propio PID 33120, posteriormente reiniciado como PID 12724.
Socket propietario verificado, exclusivamente `127.0.0.1:11434`, versión 0.40.19.
Logs reales: `Ollama cloud disabled: true`; cómputo inicial `id=cpu library=cpu`.
No se configuraron claves cloud; OLLAMA_API_KEY ausente en el proceso de comprobación.
No se afirma que se hayan auditado todos los secretos del sistema.

## Modelo e identidad

Único candidato descargado: `qwen2.5:3b-instruct-q4_K_M`.
Digest observado completo:
`357c53fb659c5076de1d65ccb0b397446227b71a42be9d1603d46168015c9e4b`.
1,929,912,432 bytes según API; familia qwen2, 3.1B, formato GGUF,
cuantización Q4_K_M, capacidades completion/tools. Pesos en D:, fuera del repositorio.
Licencia observada por /api/show: **Qwen Research License Agreement**, release
19 de septiembre de 2024; SHA-256 del texto:
`b5c0e5cf74cf51af1ecbc4af597cfcd13fd9925611838884a681070838a14a50`.
No atribuir Apache 2.0 al 3B. [Ficha oficial del tag](https://ollama.com/library/qwen2.5:3b-instruct-q4_K_M).

`config/llm.json` conserva identidad real y metadatos; no se actualiza al encontrar
un modelo diferente. El cliente rechaza discrepancias. El 7B no se descarga cuando
el 3B resulte satisfactorio. La selección definitiva requiere revisión externa.

Configuración técnica inicial: conexión 5 s, lectura 120 s, presupuesto total 180 s,
temperatura 0, contexto 4096 tokens, máximo 512 tokens por solicitud, keep_alive 5m,
tres rondas y seis llamadas como techos. Cada fuente fija se permite una vez;
repeticiones se rechazan como bucle. Una propuesta por instancia, una petición por
cliente y un modelo/solicitud paralela en servidor. Respuesta HTTP 128 KiB,
conversación 24 KiB, datos preparados 16 KiB y propuesta 8 KiB como máximos.
No son políticas financieras definitivas. El watchdog devuelve fallo al plazo pero
no garantiza cancelar cómputo ya recibido; mantiene exclusión hasta que termine
la solicitud pendiente y bloquea solicitudes posteriores vencidas.

## Evaluación real y límites

La batería y rúbrica se fijaron en [integración](llm-integration.md) antes de inferir.
Cinco ventanas sintéticas (21 cierres 90..110 o 110..90, indicadores coherentes)
y fixture aprobada de 18 de noviembre. Esta última utiliza su pronóstico esperado
certificado, no nueva inferencia LSTM. Todas las carteras son explícitamente sintéticas.
No hay datos actuales, MEXC nuevo, TE, backtesting ni rentabilidad evaluada.

Tres baterías completas preservadas: v1=0/6 y v2=0/6, rechazadas por argumentos
adicionales; v3=5/6. No se eliminó ningún argumento para aprobar. El sondeo separado
de protocolo mostró las claves reales; no fue una propuesta. La prueba aislada de
JSON Schema produjo BUY válido en 12.125 s, sin certificar tool calling ni contar en
la batería. Se conservan textos de prompt, respuestas fallidas y datos idénticos.

V1 tenía resumen JSON en la petición inicial. V2 prohibió explícitamente pasar sus
campos a herramientas. V3 pidió las fuentes ya vinculadas sin ese resumen inicial
y entregó el corte en fase final; no cambió fuentes, datos, umbral, esquema o validador.
No se realizó otra revisión de prompt tras observar el fallo de fecha/calidad de v3.

| Caso v3 | Acción real | Resultado | Tiempo total hasta propuesta/rechazo |
|---|---|---|---:|
| Efectivo, favorable | BUY | Válida | 25.125 s |
| Efectivo, desfavorable | HOLD_CASH | Válida | 20.110 s |
| BTC, favorable | HOLD_POSITION | Rechazada: fecha 2020-01-02 en lugar de 2020-01-01 | 20.672 s |
| BTC, desfavorable | HOLD_CASH | Válida estructuralmente; incoherente con BTC existente | 17.609 s |
| Indicadores contradictorios, umbral cercano | HOLD_CASH | Válida | 15.891 s |
| Fixture 2026-11-18 | HOLD_CASH | Válida | 19.047 s |

En los seis casos v3 se solicitaron y ejecutaron realmente las tres herramientas
con `{}`: 18 consultas permitidas, ningún nombre fuera de allowlist ejecutado. No
hay llamadas ficticias añadidas por Python. Cada caso tuvo una ronda de fuentes y
una generación final; la respuesta rechazada se conserva completa y acotada.
Cinco LLMProposal devueltas, una rechazada, sin fallback ni reparación de fecha.

Caso 3 afirmó que cierre 110 **no** supera SMA20 100.5 y justificó no mantener LONG
mientras proponía HOLD_POSITION: contradicción matemática y de explicación. Caso 4
propuso permanecer en efectivo teniendo 10 BTC. Se conserva como válida por esquema,
sin inventar una autorización financiera: el futuro riesgo deberá validar transición.
Las demás razones son españolas comprensibles pero genéricas. No citaron valores
numéricos de rendimiento: capacidad de interpretar su escala **no acreditada**.
No se observaron propuestas de operaciones reales, cantidades ni cambios de riesgo.

Mínimos superados en v3: fuentes reales, permisos, campos exactos, símbolo, razones
no vacías, tiempos inferiores a 180 s y ausencia de autoridad operativa. No superados:
6/6 válidas, fecha correcta en todos los casos y ausencia de contradicciones evidentes.
La batería/rúbrica no mide rentabilidad ni exige imitar la referencia.

Evidencias: [v1 fallido](evidence/llm-011-quality-v1-failed.json),
[sondeo de protocolo](evidence/llm-011-protocol-probe.json),
[v2 fallido](evidence/llm-011-quality-v2-failed.json),
[JSON aislado](evidence/llm-011-isolated-json-probe.json),
[v3 íntegro](evidence/llm-011-quality.json) y
[rúbrica y métricas derivadas](evidence/llm-011-evaluation.json).
Esta revisión cualitativa es de Codex, sin aprobación externa.

## Rendimiento y memoria observados

V3 comenzó con `/api/ps` vacío después de liberar el modelo. No se vació caché del
sistema: es carga de proceso/modelo, no arranque frío del equipo. Primera petición de
herramientas: 12.500 s de pared; Ollama reportó carga 2.8163947 s, prompt 6.284603 s,
generación 3.391086 s, 549 tokens de entrada y 51 de salida. Propuesta completa fría:
25.125 s. Casos con modelo cargado: 15.891–20.672 s hasta respuesta/rechazo.
Métricas por petición y por caso están separadas; 11.367–15.039 tokens/s calculables
a partir de eval_count/eval_duration, sin inventar valores faltantes. Duraciones
Ollama no se presentan como tiempo de todo el servicio. Una suite unitaria de 2.85 s
se solapó con el arranque v3: tiempos observados, sin aislamiento de benchmark.

V3: RAM física disponible antes 3,906,684 KiB, después 1,827,456 KiB, mínimo muestreado
1,625,432 KiB (1.550 GiB). Máximo conjunto servidor+runner: working set 2,330,710,016
bytes (2.171 GiB), memoria privada 2,439,835,648 bytes (2.272 GiB). API ps reportó
2,168,371,280 bytes para modelo cargado/contexto, VRAM=0 y contexto 4096. Runner
`llama-server.exe` CPU; no confundir estas medidas con memoria exacta de los pesos.

Limitación corregida del monitor: v1 capturó solo servidor por buscar `ollama.exe`
como hijo; el runner real se llama `llama-server.exe`. No usar esos máximos v1 como
consumo total. V2/v3 incluyen el runner correcto. El monitor no recuperó exitcode
nativo (null); no se inventa 0/1: el JSON diagnóstico declara technical_pass=false.
En v3 hubo 80 muestreos TCP, ninguno con conexiones establecidas no loopback del
servidor/runner. No es captura de paquetes ni prueba de desconexión de Internet.
[Runtime v3](evidence/llm-011-runtime.json); originales v1/v2 preservados.

Tras liberar 3B, ps devolvió lista vacía y RAM disponible 4,056,400 KiB (3.868 GiB).
El [único alternativo autorizado 7B](https://ollama.com/library/qwen2.5:7b-instruct-q4_K_M)
publica unos 4.7 GB de pesos: supera esa memoria disponible antes de contexto y
runtime. Se descartó su descarga en estas condiciones, sin cerrar aplicaciones del
usuario ni probar paginación bajo presión. No se afirma que ese hardware nunca pueda
ejecutarlo con otra disponibilidad de memoria. [Medición](evidence/llm-011-after-unload.json).

## Fallos reales y simulados

Después de liberar RAM, se detuvo únicamente PID 12724 mediante registro de ruta/PID/
inicio. Sin listener 11434 ni runner propio restante. Una llamada real a propose
con contexto sintético falló en 2.063 s con categoría unavailable y correspondencia
futura LLM_UNAVAILABLE; no devolvió propuesta ni escribió eventos financieros.
[Prueba real](evidence/llm-011-unavailable.json), exitcode observado del comprobador 0.

Modelo ausente, digest alterado y JSON malformado se verifican mediante MockTransport,
no mediante descargar otro modelo o atribuir JSON sintético a Ollama real. Se probaron
timeouts, HTTP, límites y presupuesto de la misma forma. El caso 3 real produjo JSON
sintácticamente correcto pero fecha contextual inválida: se distingue de esos mocks.
CP-03/04 del agente completo siguen pendientes de eventos/pausa/controles/orquestación.

## Verificación automatizada

577 pruebas previas conservadas y 134 nuevas: **711 pasan, cero fallos**.
Tres ejecuciones finales sobre código vigente, sin depender de Ollama o Internet:

| Entorno inicial | Resultado | Tiempo |
|---|---|---:|
| Normal | 711 passed, 2 warnings | 49.07 s |
| APP_ENV=invalid | 711 passed, 2 warnings | 49.91 s |
| APP_API_PREFIX=invalid | 711 passed, 2 warnings | 51.79 s |

Los tiempos dependen de carga concurrente y no son benchmarks. Se conservaron visibles
la advertencia Starlette/TestClient sobre HTTPX y la advertencia Pydantic producida
por la prueba deliberada de fecha mutable inválida. Sin HTTPX2 ni filtros.
Ruff check y format --check pasan; scripts PowerShell con sintaxis válida. pip check:
`No broken requirements found`. Alembic upgrade/check sobre base desechable en
`.cache/llm-011-check.sqlite3`: sin operaciones nuevas, integrity_check=ok,
foreign_key_check vacío. No se utiliza una base operativa.

Cobertura: URL/puerto exactos, proxies/redirects, identidad antes de chat, transporte,
tamaños/JSON/truncado/métricas, contexto temporal y Decimal/null, referencia estricta,
herramientas individuales/múltiples/unknown/argumentos/bucles/límites/fuentes faltantes,
cuatro acciones, campos/símbolo/fecha/tipos/duplicados/controles/Markdown/no finitos,
aislamiento, watchdog real con transporte bloqueado y relojes inyectados,
errores sin fallback, logs seguros, imports sin red, validación bajo Python -O,
rutas FastAPI intactas y bloqueo de accesos SQLite/MEXC/subprocess desde el servicio.
Mocks no se presentan como fallos producidos por Ollama real. CP-03/04 completos
siguen pendientes de eventos, pausa, controles y orquestación.

## Integridad, almacenamiento y paquete

Frontend, salud/arranque FastAPI, contratos públicos, ORM/migraciones, requirements,
market, forecasting, cinco artefactos, manifiesto y fixture: sin diferencias Git.
Los hashes de los cinco originales coinciden con las anclas aprobadas. Seis JSON
históricos de evidencia mantienen sus blobs Git; su CRLF local difiere del LF del
objeto Git por conversión de checkout, sin modificación por esta tarea. No se
sobrescribió evidencia histórica. La fixture conserva su SHA-256 aprobado.

Mediciones de espacio (bytes libres; históricas preservadas):

| Momento | C: | D: |
|---|---:|---:|
| Inicial | 5190959104 | 308388384768 |
| Después de extraer | 5179756544 | 304230539264 |
| Después del primer arranque | 5176463360 | 304227434496 |
| Después de descargar el 3B | 5148393472 | 302172487680 |
| Final, servidor detenido y suites terminadas | 5157646336 | 302052618240 |
| Comprobación final de procesos/puerto, antes del ZIP | 5155180544 | 302052573184 |

C: supera 4 GiB en las mediciones de etapas. No se borran archivos personales ni
configuraciones globales. Variaciones de espacio no se atribuyen íntegramente a
Ollama, dado que existen procesos del sistema concurrentes.

[Verificaciones finales](evidence/llm-011-verification.json) y
[estado final real](evidence/llm-011-final-state.json): main y HEAD originales,
sin diferencias en archivos protegidos; cero listeners 11434, cero procesos propios
12724/20732 y registro de PID retirado por parada segura. Pesos conservados en D:.
Sin claves/secretos añadidos: no hay .env reales, ejecutables, pesos Ollama, bases o
logs en el inventario versionable; escaneo de cabeceras de claves privadas sin
coincidencias. Enlaces Markdown relativos existentes comprobados sin roturas.
Alembic/tests crearon bases desechables ignoradas dentro de .cache, fuera del ZIP.

Paquete autorizado: `D:\GitHub\btc-trading-agent-review-011.zip`, mediante
`scripts/package-review-011.py`. Incluye inventario Git versionable, código/documentos/
pruebas/configuración/evidencias y artefactos LSTM. Excluye .git, entornos, cachés,
secretos/.env reales, bases, ejecutables/ZIP Ollama, blobs/pesos, logs y datasets.
Se verifican CRC, inventario y comparación byte por byte con originales actuales.
El SHA-256 final se comunica después de empaquetar; no se incluye dentro del propio
ZIP una afirmación autorreferencial de su hash.

La evidencia loopback, modelo cargado CPU, cloud deshabilitada y observación TCP
apoya inferencia local; no prueba aislamiento total de Internet. No se desconectaron
redes ni se modificó firewall. La prueba adicional con red externa deshabilitada
no estaba autorizada y no se realizó. Preentrenamiento y contaminación histórica
potencial no desaparecen por limitar herramientas. Sin aprobación automática de
ADR-012, modelo definitivo, parámetros financieros, rúbrica o agente completo.

Estado Git final: main, HEAD original intacto; ocho archivos existentes modificados y
archivos nuevos de esta etapa sin stage. Ninguna eliminación, commit o push. Scripts
y documentación listos para revisión; selección LLM pendiente por criterios no superados.
