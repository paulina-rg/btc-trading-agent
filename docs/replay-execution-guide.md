# Ejecución local de Historical Replay

## Estado vigente 017.C — solo auditoría de lectura

La ejecución 017.B.1.3 aprobada está completa. 017.C autoriza consolidación,
corrección F01 y pruebas offline; **no autoriza Start, Resume, ModelPreflight,
Ollama ni nueva evaluación TE**. Los comandos de ejecución de las secciones
siguientes se conservan como instrucciones históricas de etapas anteriores.
No reutilizar autorizaciones históricas con código nuevo.

`metrics.py` corregido debe ser rechazado por la identidad histórica. Para auditar
con la implementación original usar la copia íntegra en
`D:\GitHub\btc-trading-agent\.cache\replay-017c\historical-source` y la copia de
resultados adyacente `historical-results`; todos los bytes se contrastan con los
inventarios aprobados. El ZIP 017.C incluye el mismo código en
`audit/historical-source/`, sin bases históricas completas. Las bases y originales
se recuperan del paquete externo 017.B.2 validado, nunca de una nueva ejecución.
El script `scripts/audit-replay-017c-history.py` abre exclusivamente la copia SQLite
con `mode=ro` y `query_only=ON`, aplica `source_identity` original y `inspect`,
sin desactivar validaciones. Procedimiento, comandos y hashes en el
[informe](replay-017c-review.md). 017.C pendiente de auditoría; 018 pendiente.


017.B.1.1 añade pausa cooperativa y revalidación de carga a la preparación.
**TE no está autorizado.** No ejecutar Start,
Resume ni ModelPreflight hasta recibir las autorizaciones posteriores descritas
abajo. No se necesita Codex, VS Code, frontend, FastAPI ni una API de pago.

## Preparación sin inferencias

Abrir PowerShell en `D:\GitHub\btc-trading-agent`. El launcher utiliza solamente
`.venv\Scripts\python.exe` (Python 3.12.10), conserva variables globales y dirige
TEMP/TMP de su proceso a `.cache\historical-evaluation` en D:.

Este equipo bloqueó los archivos `.ps1` por su política vigente. La entrada
`.cmd` probada funciona desde PowerShell sin modificar esa política y conserva
el mismo módulo Python. También se entrega el `.ps1` solicitado para entornos
donde la política existente ya lo permita; no usar ExecutionPolicy Bypass.

```powershell
& .\scripts\run-historical-evaluation.cmd Preflight
$prepared = Get-Content -Raw .\data\replay\authentic-017b.1.1\preparation.json | ConvertFrom-Json
$experiment = $prepared.experiment_id
$prepared.review_identity
$prepared.manifest_fingerprint
$experiment
```

Preflight verifica los cuatro originales por SHA-256 y reproduce todas las filas
de particiones y el hash de arrays TR. Reutiliza exactamente los coeficientes
oficiales Windows ya ajustados con los 2265 ejemplos TR mediante
`LinearRegression()`, sin volver a ajustar ni sustituirlos. No calcula
predicciones, rentabilidades o propuestas TE.
Guarda coeficientes, intercepto, versiones, hashes y manifiesto fuera de Git.
Los valores de procedencia y coeficientes no constituyen resultados financieros.
Repetir Preflight con exactamente la misma identidad conserva UUID y manifiesto.
Una identidad diferente dentro de esta versión se bloquea. La preparación
017.B.1 anterior se conserva íntegra en `data/replay/authentic-v1/preparation.json`;
la versión 017.B.1.1 se guarda separada, con UUID e identidad nuevos. No borrar
evidencias ni intentar reanudar con una autorización de la identidad anterior.

Los archivos originales permanecen en:

- `D:\AI-Dev\datasets\btc-trading-agent\Avance_1_Capitulo_7.zip`.
- `D:\AI-Dev\datasets\btc-trading-agent\BTCUSDT_daily_processed_extended.csv`.

Se pueden indicar otras ubicaciones con `--archive` y `--extended`; los hashes
deben seguir coincidiendo. No se extrae ni ejecuta el notebook. No instalar nada
si falta una dependencia: detener y revisar el entorno oficial existente.

## Revisión y activación posteriores

Entregar el ZIP de revisión, su inventario y la identidad de preparación a la
revisión externa. Esta entrega **no incluye una autorización**. La configuración
nueva tampoco autoriza ejecutar. Las convenciones de mercado, residencia,
diferencias de volúmenes y política sin reintentos requieren aceptación expresa.

La autorización TE es un JSON local entregado después de esa revisión, fuera de
Git. El validador exige exactamente estos campos, sin extras:

| Campo | Valor exigido |
| --- | --- |
| scope | `TE_486_DATES_TEN_PORTFOLIOS_LOCAL_PAPER_ONLY` |
| review_identity | Identidad exacta de la preparación revisada |
| manifest_fingerprint | Fingerprint exacto del manifiesto revisado |
| experiment_id | UUID exacto preparado |
| market_convention_approved | Booleano de aprobación expresa |
| residence_convention_approved | Booleano de aprobación expresa |
| original_csv_and_extended_volume_differences_approved | Booleano de aprobación expresa |
| no_automatic_retry_policy_approved | Booleano de aprobación expresa |
| review_reference | Referencia no vacía de revisión externa |
| authorized_by | Responsable que autoriza |
| authorized_at | Instante ISO-8601 con zona, no futuro |

Los cuatro booleanos deben ser verdaderos como consecuencia de aprobación
posterior, nunca por defecto. Cambiar código, dependencias, datos, modelos o
configuración invalida la identidad; no editar configuraciones históricas para
sortear el bloqueo. El archivo es una autorización administrativa local, no una
firma criptográfica contra un administrador del equipo.

Antes de TE se requiere un preflight Qwen auténtico **separado de TE**, sobre el
caso 6 previamente aprobado de 011. Su autorización separada contiene `scope`
igual a `KNOWN_CONTEXT_PREFLIGHT_ONLY`, el `review_identity` exacto y una
`review_reference` posterior no vacía. No se ha generado ni ejecutado en 017.B.1.

Iniciar Ollama solo después de autorización, usando el modo manual ya aprobado
cuando PowerShell no permite scripts. En **otra terminal PowerShell**, comprobar
primero que no exista un servidor ajeno en 11434 y copiar estas asignaciones de
proceso del launcher aprobado (no modifican variables globales):

```powershell
$env:OLLAMA_HOST = '127.0.0.1:11434'
$env:OLLAMA_MODELS = 'D:\AI-Dev\ollama\models'
$env:OLLAMA_NO_CLOUD = '1'
$env:OLLAMA_NUM_PARALLEL = '1'
$env:OLLAMA_MAX_LOADED_MODELS = '1'
$env:OLLAMA_VULKAN = '0'
$env:CUDA_VISIBLE_DEVICES = '-1'
$env:TEMP = 'D:\AI-Dev\temp'
$env:TMP = $env:TEMP
& 'D:\AI-Dev\ollama\app\ollama.exe' serve
```

Conservar esa consola, comprobar loopback y el mensaje cloud-disabled conforme
al procedimiento de [llm-integration](llm-integration.md). No continuar si la
identidad o el socket no se verifican. Este modo no crea el registro de parada:
se detiene con Ctrl+C en su propia consola. Si la política ya permite scripts,
se conservan `scripts/start-ollama.ps1` y `scripts/stop-ollama.ps1` con sus
verificaciones de PID, ejecutable y hora de inicio.

En la terminal del repositorio, ejecutar el preflight conocido autorizado:

```powershell
& .\scripts\run-historical-evaluation.cmd ModelPreflight --authorization D:\AI-Dev\datasets\btc-trading-agent\preflight-authorization.local.json
```

El servidor debe conservar CPU, loopback, cloud deshabilitada y concurrencia uno.
No reutilizar un servidor ajeno ni eliminar su registro de proceso. El script
aprobado verifica propiedad del socket y logs; sus errores requieren inspección.
Si PowerShell bloquea scripts, seguir el procedimiento manual ya aprobado en
[llm-integration](llm-integration.md), sin cambiar políticas de ejecución.
No iniciar servicios Live Paper. El modelo instalado debe conservar tag y digest;
no se descarga ni sustituye. Un preflight reservado queda conservado aunque falle;
no repetirlo automáticamente ni borrar su marcador para obtener otra respuesta.

## Ejecutar, observar y detener, solo después de autorización

Los siguientes comandos son instrucciones para la responsable en una etapa
posterior. El archivo de autorización mencionado todavía no existe.

```powershell
$authorization = 'D:\AI-Dev\datasets\btc-trading-agent\te-authorization.local.json'
& .\scripts\run-historical-evaluation.cmd Start --experiment-id $experiment --authorization $authorization
# Desde otra terminal, con el mismo UUID:
& .\scripts\run-historical-evaluation.cmd Status --experiment-id $experiment
```

Start crea una sola base experimental para la identidad revisada. Si ya existe,
exige Resume. Dos escritores se excluyen mediante lease del sistema operativo.
Las diez carteras de 50000 USDT son independientes. Las 972 propuestas Qwen
previstas son secuenciales y no se reutilizan entre escenarios.

La salida normal muestra combinación, fecha, fase, checkpoint, días terminados,
inferencias válidas, fallos, tiempo y recursos; omite rentabilidades parciales.
La estimación restante usa latencias Qwen observadas y cubre solo inferencias;
antes de disponer de muestras es null. El tiempo de pared incluye pausas; el
tiempo de sesión excluye ejecuciones anteriores. Status hace consultas acotadas,
sin lease de escritor ni carga de toda la base. Si coincide con un commit SQLite
y recibe BUSY, volver a consultar; no iniciar otro escritor.

Para una parada normal utilizar **Pause desde otra terminal**, sin iniciar otro
escritor ni enviar una autorización TE a la orden de pausa:

```powershell
& .\scripts\run-historical-evaluation.cmd Pause --experiment-id $experiment
& .\scripts\run-historical-evaluation.cmd Status --experiment-id $experiment
```

`operator_state=PAUSE_REQUESTED` indica que la solicitud está pendiente.
`PAUSED_BY_OPERATOR` confirma que el escritor alcanzó un checkpoint seguro.
Si un pronóstico o propuesta ya está en curso, termina normalmente, se valida y
su recibo se persiste antes de confirmar la pausa. Para Qwen se termina la
propuesta completa, incluidas sus llamadas de herramientas; no se interrumpe a
mitad para fabricar una respuesta. Tras reconocer la solicitud en una frontera,
no comienza la siguiente inferencia ni una operación financiera posterior.
La pausa se registra fuera del ledger con UUID, fingerprint del manifiesto,
hash de solicitud y checkpoint confirmado. No cuenta como fallo. Solicitar una
pausa no significa que ya se haya confirmado; consultar Status hasta confirmarla.

Después de la confirmación, continuar **con el mismo UUID**:

```powershell
& .\scripts\run-historical-evaluation.cmd Resume --experiment-id $experiment --authorization $authorization
```

Resume conserva solicitud y confirmación, añade un registro de reanudación y
continúa desde el checkpoint. No repite una propuesta válida. Una solicitud
pendiente tras un cierre abrupto se confirma primero al volver a abrir; consultar
Status y emitir Resume nuevamente si sigue pausado. No se descartan solicitudes
que el escritor todavía no había confirmado. Un envío incierto bloquea la
recuperación y no se convierte en una pausa exitosa.

**Ctrl+C queda reservado para emergencias.** Conserva transacciones confirmadas,
pero puede dejar una reserva sin recibo. Una petición enviada puede terminar en
Ollama; no se promete cancelación inmediata del trabajo remoto. Los guards y el
bloqueo se conservan hasta que el servicio libere su trabajo. Una propuesta
incierta no se vuelve a enviar. No finalizar procesos ajenos. El servidor propio
se detiene por el procedimiento aprobado correspondiente a su modo de arranque.

## Reanudar después de una pausa o reiniciar Windows

Conservar `.venv`, código revisado, configuración, originales,
`data/replay/authentic-017b.1.1` y `data/experiments/<UUID>` íntegros. Abrir PowerShell,
releer `$prepared`, `$experiment` y `$authorization` como arriba. Iniciar Ollama
por el procedimiento aprobado si está detenido. No ejecutar Start otra vez.
Si después de reiniciar Windows queda un registro de Ollama obsoleto, utilizar
primero `scripts/stop-ollama.ps1`: elimina exclusivamente el registro propio si
el PID ya no existe, o verifica ejecutable y hora de inicio antes de detenerlo.
Si informa identidad incompatible, conservarlo e inspeccionar; no matar ese PID
ni borrar registros ajenos. Después iniciar con `scripts/start-ollama.ps1`.

```powershell
& .\scripts\run-historical-evaluation.cmd Status --experiment-id $experiment
& .\scripts\run-historical-evaluation.cmd Resume --experiment-id $experiment --authorization $authorization
& .\scripts\run-historical-evaluation.cmd Verify --experiment-id $experiment --authorization $authorization
& .\scripts\run-historical-evaluation.cmd Export --experiment-id $experiment --authorization $authorization
```

Resume audita identidades, hashes, cadenas e integridad SQLite y continúa desde
la fase comprometida. Un recibo válido previo se reutiliza con identidad exacta;
no vuelve a consultar Qwen. Trabajo detenido antes de reservar inferencia puede
continuar mediante Resume explícito. La recuperación manual de una reserva sin
recibo solo se admite si existe un
error persistido con instrumentación completa del transporte que demuestra que
**ningún chat de esa propuesta se delegó a HTTP**, y no hay marcador durable de
envío ni resolución terminal. El marcador se confirma antes de delegar cada chat;
si falla esa confirmación, no se envía la petición. Cada recuperación requiere
Resume explícito y añade un registro, conservando todos los errores anteriores.
No hay reintentos automáticos. Después de un envío, timeout, JSON inválido o
crash sin prueba completa de no envío, la recuperación sigue bloqueada; ni HOLD
ni fallback LSTM sustituyen una respuesta. Esta política no permite elegir otra
respuesta porque la anterior fuese desfavorable.
No hay retroceso de días ni selección financiera de respuestas.

Resolver incertidumbre exige un documento local con `experiment_id`,
`attempt_identity`, `disposition`, `review_reference` y `reviewer`. La única
disposición implementada es `STOP_EXPERIMENT_RETAIN_EVIDENCE`; registra la
resolución terminal sin borrar el intento ni habilitar otro envío:

```powershell
& .\scripts\run-historical-evaluation.cmd ResolveUncertain --experiment-id $experiment --authorization $authorization --resolution D:\AI-Dev\datasets\btc-trading-agent\uncertainty-resolution.local.json
```

No existe reintento automático, importación de respuestas elegidas ni autorización
para repetir un intento incierto. Cualquier política distinta necesita revisión
nueva. Verify no genera propuestas; Export solo acepta un experimento completo y
conciliado, escribe por streaming en `data/experiments/<UUID>/export` y rechaza
sobrescribir contenido distinto. Las bases parciales y sus errores permanecen
íntegros para diagnóstico; no se exportan como evaluación completa.

## Recursos y límites

C requiere 4294967296 bytes libres; el runner conserva un margen D de 1 GiB.
Nueva carga Qwen exige tres muestras de RAM de 4.75 GiB y revalidación inmediata;
el suelo permanente es 1.5 GiB. La convención propuesta admite un residente solo
con tag, digest, CPU, contexto 2048 y expiración verificables durante todo el
presupuesto más margen; se verifica antes de cada chat. Si desaparece, descarta
las muestras de admisión del residente y exige **tres
muestras nuevas >=4.75 GiB**, más revalidación inmediata antes de enviar la carga.
No basta una subida transitoria de RAM. Las esperas y consultas adicionales
respetan el deadline restante; si no alcanza, se bloquea sin enviar el chat.
Fallos de medición bloquean. No bajar los umbrales.

Los registros de recursos son acotados por propuesta y se persisten con su
recibo; no se acumulan todas las inferencias en memoria. El ledger conserva
Decimal y sus precisiones contables originales. Las convenciones Paper no
certifican exchangeInfo histórico, trayectoria intradía, liquidez o rentabilidad.
