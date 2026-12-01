# Revisión Prompt 014.1 — integridad, causalidad y NO_ORDER

Implementadas las correcciones autorizadas sobre los cambios no comprometidos de
014. **ADR-015 permanece pendiente de revisión externa.** Sin aprobación automática,
commit, push, nueva etapa, operación autónoma o conexiones financieras externas.

## Procedencia y reproducciones

La responsable comunica revisión independiente del ZIP 014: 349 archivos, CRC
correcto y SHA-256 `7a30c6be18a818ce92caa5276acfbbbd62e4a37b284633b51e01c262ed17bf40`.
Frente a 013.1: 305 iguales, 16 modificados, 28 nuevos y ninguna eliminación.
Resultados externos comunicados: 79 Paper en 8.13 s, 79 con -O en 9.39 s,
175 riesgo en 0.65 s. Su regresión general no se completó. No se atribuyen esas
ejecuciones a Codex ni se confunden con las 1280 completas oficiales de 014.

Antes de modificar código se reprodujeron localmente los cuatro grupos, con
cinco casos concretos guardados en [reproducciones](evidence/paper-014.1-reproductions.json):

| Grupo | Reproducción en código 014 | Causa |
| --- | --- | --- |
| Referencia | BUY ejecutado con retorno=0.0005 y cierre=SMA20=60000 | Solo se comparaban origen y estrategia |
| Causalidad | BUY ejecutado con quote adquirido 30 s antes de decisión | Frescura no comprobaba orden causal |
| HOLD | HOLD_CASH válido rechazado como NO_TRADE_PLAN | Ausencia de plan se trataba siempre como rechazo |
| Protección por modo/tiempo | TP desde OHLC en LIVE_PAPER y desde vela histórica después de valoración una hora posterior | No había restricción de modo ni cursor de intervalos |

El caso de referencia se registró usando realmente REFERENCE_ADAPTER, sin
presentar una propuesta del LLM como señal de referencia. Los archivos de
evidencia 014 anteriores no se regeneraron ni sobrescribieron.

## Correcciones de señales y causalidad

`trading/signals.py` deriva la acción desde predicción, snapshot y cantidad BTC
persistida: ambas condiciones estrictas pronóstico > 0.0005 y cierre > SMA20
implican BUY sin BTC o HOLD_POSITION con BTC; en otro caso HOLD_CASH o SELL.
Contradicción produce REFERENCE_ACTION_MISMATCH y conserva solicitud original,
sin reparación silenciosa. LLM_AGENT puede discrepar bajo los mismos controles
financieros. La adaptación no se persiste como respuesta auténtica de Qwen3.

Se usa un predicado puro en el broker. Reutilizar directamente DecisionContext
añadiría requisitos de versión del modelo y corte de cartera del gateway a
fixtures diagnósticas; no se modifica ese servicio congelado. Cuatro pruebas
contrastan ambos predicados, incluidos límites de igualdad, sin inferencia.

Una orden de señal exige adquisición de precio posterior a decisión y no
posterior a ejecución. Igual timestamp exige dos fases backend persistidas:

1. `stage_decision` recibe la solicitud sin quote y sin execution_phase_id,
   verifica reserva y contexto, guarda los datos de decisión y huella de estado.
2. Después del commit, `bind_execution` incorpora quote controlado y devuelve
   SignalRequest vinculada al registro mediante execution_phase_id.
3. `signal` contrasta registro, solicitud, quote, orden real de las fases y huella
   de cartera/estado/día/revisión, y reevalúa riesgo en la transacción financiera.

Un UUID inventado, booleano o etiqueta causal no basta; un hash identifica
contenido y no autentica. Una valoración o STOP confirmado después de planificar
invalida la fase pendiente. Ningún método consume autorización diagnóstica como
credencial. Permanecen diagnostic_only=true, operational_authorization=false y
authorized=false en detecciones. MEXC_TICKER sigue rechazado, sin frescura real nueva.

En replay se conserva generated_at real posterior al periodo histórico y
ReplayTiming separado. Datos de decisión llegan hasta t; precio puntual de
apertura t+1 se incorpora después, incluso si coincide con cierre exclusivo t.
No se anticipan high/low/close de t+1 ni se usa el reloj real como reloj histórico.
La frontera prueba la secuencia controlada, no certifica el pipeline completo.

Una cotización anterior a decisión puede producir valoración independiente
válida, conservando evidencia diaria, pero no ejecutar esa orden. No se confunde
rechazo de ejecución con invalidez de toda observación financiera.

## HOLD y NO_ORDER

Se separan APPROVED con plan, NOT_APPLICABLE con HOLD válido y REJECTED con causa.
HOLD_CASH en efectivo no necesita quote. HOLD_POSITION necesita evidencia de
valoración válida, conserva BTC/entrada/protección y no realiza PnL. Detección
protectora se conserva separadamente y no convierte HOLD en SELL.

La ruta válida finaliza AgentRun y AgentDecision.NO_ORDER, conserva
RiskValidation.NOT_APPLICABLE sin authorized_quantity y registra recibo idempotente
sin PaperOrder, autorización de ejecución o importes monetarios. El origen y
acción originales permanecen en solicitud/resultado; el adaptador no se convierte
en propuesta LLM. La etiqueta histórica SIGNAL_EXIT del recibo sin lado no lo
convierte en venta: el historial reconstruye solo movimientos con side BUY/SELL.

La reconciliación contrasta recibo/decisión/riesgo/reserva, cantidades/costos cero
y ausencia de orden. Repetición exacta desde otra instancia no cambia cartera.
HOLD incompatible, con datos inválidos o bloqueado por STOPPED/PAUSED/pérdida diaria
sigue siendo rechazo. No es operación ni ciclo autónomo académico acreditado.
[Evidencia NO_ORDER](evidence/paper-014.1-no-order.json).

## Protecciones y cursor persistente

LIVE_PAPER admite solo protección puntual al precio observado. Una solicitud
protectora OHLC se rechaza como OHLC_EXECUTION_REQUIRES_REPLAY. Una vela puede
conservarse como dato diagnóstico sin autorizar fill retrospectivo.

HISTORICAL_REPLAY conserva convenciones aprobadas: apertura cruzada precede a
extremos posteriores, gap usa open, intravela modela SL/TP y SL precede si ambos
se alcanzan sin orden conocido. Slippage y comisión se aplican una sola vez.
No se inventa timestamp intravela ni liquidez al nivel modelado.

Para admitir OHLC se exige posición abierta antes del intervalo completo,
disponibilidad del cierre, adquisición y observación exactamente en ese cierre,
quote de valoración igual a candle.close y procedencia diagnóstica compatible.
Se rechazan controles incompatibles dentro del intervalo. El instante efectivo
es el de disponibilidad/evaluación, no una hora inventada del cruce.

`broker_clocks` guarda marca efectiva, revisión, última evidencia e intervalo
consumido. Una valoración al cierre puede preceder a la evaluación de esa vela
solo con quote/procedencia coincidentes en la misma fase. Valoración posterior,
control posterior, fase incompatible o acquired_at refrescado sobre vela antigua
no habilitan un fill. Marca persistida impide retroceder el reloj financiero.

Intervalo válido se consume también cuando no hay cruce o un bloqueo impide la
salida; un evento nuevo no puede reevaluarlo para seleccionar otro resultado.
Repetición idéntica recupera recibo anterior antes de evaluar estado mutable.
Otra instancia recupera el cursor de SQLite. Invalidación causal previa no lo
adelanta; fallo de escritura revierte también el cursor. No se prohíbe todo OHLC:
las pruebas legítimas de gaps/SL/TP y las convenciones anteriores siguen pasando.
[Protección y recuperación temporal](evidence/paper-014.1-protection.json).

## Persistencia, migración, atomicidad y concurrencia

Nueva revisión **b01410000001**, posterior a b01400000001. No se modifican las
migraciones b01400000001 ni e958db89272a. Se añaden dos entidades indispensables:
broker_clocks y broker_signal_phases, con PK/FK/UNIQUE/CHECK y el guard de escritura
administrada existente. NO_ORDER usa el recibo y decisión existentes, sin nueva
tabla monetaria ni duplicación del movimiento canónico.

Para carteras existentes de 014, upgrade siembra cursor LEGACY conservador desde
máximos persistidos de cartera/recibos/controles. No cambia saldo, historial o
protección, no inventa fase de igualdad y no autoriza OHLC en igualdad con esa
marca antigua. Prueba de upgrade conserva filas financieras. Downgrade temporal
elimina pruebas causales nuevas y no es seguro si deben conservarse.

BEGIN IMMEDIATE, savepoints y commit antes de devolver éxito se mantienen.
NO_ORDER, estado diario, valoración, decisión, recibo y cursor comparten rollback.
Se inyectan fallos en decisiones, recibos, cursor y snapshots; el reintento funciona.
Las pruebas anteriores de apertura/cierre y excepción capturada en transacción
exterior permanecen, sin HTTP u Ollama dentro de transacciones.

Conexiones independientes y Barrier/Event demuestran repetición concurrente
NO_ORDER, consumo único de intervalo con eventos distintos y rechazo de ejecución
pendiente tras STOP o valoración confirmados en otra conexión. No se atribuye a
un STOP posterior capacidad de deshacer un movimiento confirmado.
Reconciliación también detecta recibo NO_ORDER o cursor corruptos, sin reparar.
[Evidencia de atomicidad y carreras](evidence/paper-014.1-atomicity.json).

## Conservación financiera exacta

Política risk-v1, config/risk.json y fingerprint conservados byte por byte:
`e4b2d9c07e301b919560f57fd55491f54722e99d49288c34c1730c50ce2f1c66`.
Sin cambio de capital, presupuesto 1%, SL 4%, TP 8%, exposición 50%, pérdida diaria
2%, slippage 0.0005 o comisiones 0/0.0005. Sin excepción de salida bloqueada.
Decimal mantiene contexto local de riesgo, sin floats financieros o redondeos nuevos.

| Importe | OFFICIAL | SENSITIVITY |
| --- | --- | --- |
| BTC | 0.205760 | 0.200897 |
| Débito de compra | 12351.7728 | 12065.876833455 |
| Comisión de entrada | 0 | 6.029923455 |
| Efectivo posterior | 37648.2272 | 37934.123166545 |
| Patrimonio posterior | 49993.8272 | 49987.943166545 |
| PnL al TP | 981.471866688 | 945.7364508408657 |
| Patrimonio final al TP | 50981.471866688 | 50945.7364508408657 |

Los dos ejemplos fueron ejecutados de nuevo en bases temporales, contrastados
con constantes independientes y reconciliados exactamente. El slippage sigue
informativo sin doble descuento. [Evidencia nueva](evidence/paper-014.1-accounting.json)
no sustituye la de 014 ni demuestra rentabilidad histórica.

## Pruebas y verificaciones locales

| Ejecución | Resultado |
| --- | --- |
| Suite completa normal | 1349 aprobadas, 0 fallos; 77.86 s |
| Suite con APP_ENV inicialmente inválido | 1349 aprobadas, 0 fallos; 89.63 s |
| Suite con APP_API_PREFIX inicialmente inválido | 1349 aprobadas, 0 fallos; 70.89 s |
| Todo Paper Broker con Python -O | 148 aprobadas, 0 fallos; 20.16 s |
| Riesgo con Python -O | 175 aprobadas, 0 fallos; 0.90 s |
| Ruff check / format, backend y scripts nuevos | Correctos; 117 archivos formateados |
| pip check | Sin dependencias rotas |
| Alembic upgrade / check en base temporal | Correctos; sin operaciones pendientes |
| Migraciones, integridad y recuperación | Cubiertas en suites; integrity_check=ok, foreign_key_check vacío |
| Cinco hashes LSTM y fixture de paridad | Correctos |
| 129 rutas protegidas / doce hashes congelados 011.7 | Correctos |
| Tres evaluadores offline 011.7 | Salida cero en los tres |
| git diff --check con cr-at-eol | Correcto; avisos CRLF/LF conservados |

Se conservan las 1280 pruebas anteriores y se añaden 69 regresiones. Solo se
ajustan fixtures internas de 014 para causalidad estricta, referencia BUY válida
y comparación del nuevo metadato temporal en rechazos. No se elimina cobertura.
Las funciones de riesgo y sus tests aprobados permanecen idénticos.
En desarrollo hubo fallos corregidos de expectativas de metadatos y fixtures
inválidas de contratos/corte del gateway; no se ocultaron mediante eliminación
de pruebas. Las ejecuciones finales de la tabla tienen cero fallos.

Se conservan avisos HTTPX/TestClient, serialización Pydantic de fixtures mutadas,
pytest con -O y Git CRLF/LF. No se instalaron paquetes para ocultarlos. La suite
forecasting original ejecuta sus pruebas congeladas, sin inferencias operativas
o diagnósticos adicionales, entrenamiento, reajuste, TE o backtest.
[Verificación completa](evidence/paper-014.1-verification.json).

## Archivos y conservación del trabajo previo

Sobre los 349 miembros del ZIP 014: catorce archivos modificados y los otros
335 idénticos byte por byte; sin eliminación. Cambios existentes de 014 se
conservan sin staging, commit o restauración destructiva.

- Broker: contracts.py, service.py y reconciliation.py; nuevos signals.py y temporal.py.
- Persistencia: financial.py y nueva migración b01410000001_causal_paper_clock.py.
- Tests: nueva test_paper_revision.py; ajustes explícitos en paper_fixtures.py,
  test_paper_broker.py, test_paper_boundaries.py y test_paper_extended.py.
- Documentación: paper-broker, development-status, data-contracts, database-design,
  evaluation-protocol y traceability. Sus cuerpos históricos conservan sus bytes
  después de las nuevas secciones. Este informe y evidencia paper-014.1 son nuevos.
- Scripts nuevos: verify-paper-0141.py y paper-0141-examples.py.

Sin cambios a política/riesgo/tests riesgo, contratos públicos, LSTM/escaladores/
manifiesto/fixture, forecasting/market, LLM/prompts/generadores/perfiles, autenticación,
frontend, dependencias, 129 rutas, doce archivos 011.7 o evidencia histórica.
El inventario del ZIP 014 se conserva como evidencia de aquel paquete; el nuevo
paquete tiene su inventario propio. No se realiza renormalización global.

## Espacio, Git y limitaciones

Antes de autorización se midieron C 3982258176 bytes libres y D 297289441280;
C no cumplía 4294967296 bytes. Se detuvo implementación y la responsable respondió
«sí» a extender explícitamente la excepción a 014.1. Primera medición de ejecución
tras autorización: C 3980247040 y D 297288916992 bytes. Mediciones de comprobación
y entrega quedan en el JSON de verificación, sin afirmar cumplidos 4 GiB.
No cambia permanentemente el umbral de AGENTS.md/ADR-006; temporales y SQLite
controlados siguen en D, sin instalar dependencias, borrar archivos personales
o modificar configuraciones globales.

HEAD/main permanece a06e4790376e411c7d146ae3ff4c8dee82de37dc. La rama protegida
backup/before-author-correction sigue en 2baf983f32506e73fb568d701d967190dbba9085.
Sin git add, commit, push, rebase, cambios de autoría, ramas, remotos o credenciales.
El tab del IDE no se interpreta como autorización para modificar un rebase.

La frontera sigue siendo de simulación controlada sobre SQLite temporal; no
protege frente a Python/SQL local privilegiado ni adopta bases operativas.
Recuperación comprobada desde otra conexión/instancia durante la vida del contexto,
sin prometer reabrir una sesión temporal destruida. Fases de igualdad son prueba
de secuencia backend controlada, no autenticación del origen real del mercado.
Procedencia integral de ventanas y reloj completo de replay siguen pendientes.

Frescura/restricciones reales MEXC, excepciones de salidas bajo bloqueo/PAUSED,
prioridad operativa definitiva, referencia diaria real, ciclo/LLM operativo,
monitor/scheduler, endpoints/dashboard, evaluación fuera de muestra, fin de replay,
Buy & Hold, 20 ciclos y nueve escenarios integrales permanecen pendientes.
No se habilita operación ni se inicia Prompt 015. ADR-015 no se aprueba.

## Entrega

Paquete: `D:/GitHub/btc-trading-agent-review-014.1.zip`, conservando los anteriores.
Se verifica CRC, inventario e igualdad por bytes después de preparar este informe.
Se excluyen secretos, bases generadas, entornos, cachés, temporales, logs completos
y pesos Ollama. Escaneo de patrones de secretos no equivale a auditoría exhaustiva.
Inventario nuevo: `docs/evidence/paper-014.1-package-inventory.json`, sin su propia
huella circular. SHA-256 se entrega externamente en el archivo hermano
`btc-trading-agent-review-014.1.zip.sha256` y en la respuesta final.
