# Revisión 015.B.1 — continuidad de Live Paper

Informe de continuación de los cambios sin commit de 015.B. **ADR-017 pendiente
de revisión externa**, sin aprobación automática. Exclusivamente Paper Trading.
La implementación no acredita rentabilidad, veinte ciclos académicos ni 016.

## Alcance y conservación

Se continúa en main desde `f1e34509529a644d694ef6d359f46fd4168c0a4a`.
La rama `backup/before-author-correction` conserva
`2baf983f32506e73fb568d701d967190dbba9085`. No se ejecuta add, commit, push,
rebase ni modificación de ramas, remotos, autoría o credenciales. El tab de rebase
del IDE no corresponde a un rebase activo en esta comprobación.

La cartera inicial conserva portfolio
`a111f559-46b3-4f8f-9e52-44f30a3a44e4`, sesión
`16f8f862-b41a-4a99-a051-0460641d24f7`, LIVE_PAPER/LLM_AGENT/OFFICIAL,
50000 USDT virtuales y 0 BTC. Antes de esta continuación: 0 predicciones, ciclos,
órdenes y recibos; una referencia, un snapshot, 21 velas y 12 eventos.
[Lectura inicial y recursos](evidence/agent-015b.1-initial.json).

No se sustituyen modelos/escaladores, reajustan parámetros, usan TE ni instalan
dependencias. `risk.json` conserva fingerprint
`e4b2d9c07e301b919560f57fd55491f54722e99d49288c34c1730c50ce2f1c66`;
`agent.json`,
`04c7311d50fbf8361dc23371f3b804f688c36f520893bb1c924887ed52544789`.
Los archivos, evidencias y ZIP anteriores de 015.B se conservan.

## Corrección temporal

Archivos de esta continuación respecto del inicio de la sesión:

- Mercado: `client.py`, `service.py`, `types.py` y nuevo `market/receipt.py`.
- Agente: `broker.py`, `monitor.py`, `orchestrator.py`; adaptadores Live
  `broker.py`, `evidence.py`, `market.py`, `runtime.py`; nuevos `clock.py` y `daily.py`.
- Configuración: nuevo `config/agent-clock-v1.json`.
- Pruebas: se amplían Live API, runtime y signal_position; se añaden clock,
  request_correlation, launcher y process_recovery.
- Operador: nuevos scripts `check-agent-015b1.py`, `real-agent-015b1.py`,
  `recover-agent-015b1.py`, `verify-agent-015b1.py` y `package-review-015b1.py`.
- Documentación: informe, Live Paper, orquestación, arquitectura, decisiones,
  estado, base de datos, riesgo, evaluación, seguridad, trazabilidad y evidencias
  con prefijo `agent-015b.1`; README enlaza el resultado vigente. El inventario
  lateral detalla el árbol entregado.

[Política complementaria](../config/agent-clock-v1.json): identifier agent-clock,
version 1, tolerancia absoluta 1 s, tres muestras iniciales consecutivas, resolución
de servidor 0.001 s, estimador por intervalo y procedencia Prompt 015.B.1.
Fingerprint SHA-256 de JSON canónico ordenado, sin el propio campo fingerprint:
`cfd4f5ae01eb4707702d95f7dbf917e3f09d65ece4abe4e10b68644e49f920f7`.
Se valida contenido exacto, tipos y ausencia de campos duplicados; no es un cambio
de risk-v1 o de estrategia.

Para I inicio UTC, R recepción UTC y S hora original MEXC:
`lower = S-R`, `upper = S+0.001s-I`. Se acepta únicamente
`-1 <= lower <= upper <= 1`. Centro e incertidumbre se registran, sin autorizar
por el centro. El caso histórico de 015.B da [-0.653159, -0.367184] s: compatible
con esta política, pero no autoriza una sesión actual. Su reproducción preserva
I=19:41:12.703184Z, R=19:41:12.988159Z, S=19:41:12.335000Z y duración monotónica
0.2809999999590218 s, sin reemplazarlos por fechas actuales.

Cada recibo conserva UTC, monotónico, duración del intento y solicitud lógica.
Se rechazan duración negativa, salto incoherente, intervalo no acotado o mayor de
diez segundos, datos futuros/vencidos, procedencia incompatible y día UTC ambiguo.
La comparación entre duraciones usa las resoluciones efectivamente reportadas por
la plataforma, sumadas para ambos extremos de ambas lecturas; no es tolerancia
adicional de desfase. En Windows oficial se observaron 0.015625 s para ambas.
No se modifica Windows. El corte efectivo conservador `min(I,R,S)` se separa de S;
no se desactivan verificaciones de velas futuras, frescura ni causalidad del ticker.

Mercado requiere tres muestras nuevas antes de reglas/ticker/ventana. Una muestra
inválida aborta. Modelos por sí solos no autorizan START. Startup invalida ambos
preflights; para pasar desde un estado no RUNNING se exige mercado reciente
(30 s). Durante operación cada ventana y cada quote verifican nuevamente reloj.

## Correlación de solicitudes

`market/receipt.py` y `market/client.py` construyen dentro del GET un UUID lógico,
endpoint, parámetros canónicos, respuesta original/normalizada, SHA e intentos
propios. Los resultados time/ticker/exchangeInfo/klines transportan ese recibo.
El consumidor no recorta `client.metadata`; esa lista permanece diagnóstica.
Se verifica la correspondencia de endpoint, parámetros, intentos, respuesta y
tiempo de recepción. Ticker se vincula además al precio normalizado y su identidad.

Admisión se mide separadamente del intento HTTP exitoso y del tiempo lógico que
incluye espera/backoff. El límite exitoso de 10 s, frescura de 30 s, máximo de
tres intentos, cliente compartido y restricciones persistentes 418/429 se conservan.
Las barreras de prueba fuerzan intercalado ticker-time, ticker-ticker,
ticker-klines y ticker-exchangeInfo, sin depender de sleeps para la carrera.

Una reproducción adicional ejecuta el mismo código de prueba contra el ZIP viejo
y el backend corregido, con HTTP y relojes simulados, sin red. Fuerza un ticker
propio de 11 s y una respuesta time ajena de 0.1 s mediante barreras. 015.B acepta
incorrectamente el ticker usando 0.1 s; 015.B.1 rechaza los 11 s propios con
`TICKER_ACQUISITION_EXCEEDED`. Se conserva el código completo de la reproducción
y ambos resultados en [esta evidencia](evidence/agent-015b.1-correlation-reproduction.json).

## Preparación UTC y reproducción

La reproducción nueva usa explícitamente `fixture_days` y `next_fixture_day` en
`test_live_signal_position.py`: abre posición el día previo y llama Monitor antes
del scheduler nuevo, sin adquirir previamente la nueva ventana. La preparación
obtiene el cierre faltante y el monitor permanece RUNNING; no hay otra consulta
a LSTM o Qwen3. La ausencia de condición protectora produce el rechazo financiero
normal `NO_PROTECTIVE_CONDITION`, no `DAILY_REFERENCE_UNVERIFIED` ni pausa automática.

La misma prueba se ejecutó también contra una extracción aislada del ZIP original
015.B (SHA conservado), sin tocar el árbol actual ni la base operativa. Falló
exactamente con `DAILY_REFERENCE_UNVERIFIED` en lugar de
`NO_PROTECTIVE_CONDITION`, confirmando la reproducción previa a la corrección.
[Resultado reproducible](evidence/agent-015b.1-original-reproduction.json).
Un primer intento no llegó al caso por faltar el directorio temporal; se conserva
aparte como error de preparación, sin contarlo como reproducción del defecto.

`DailyPreparation` comparte lock entre monitor y ciclo. Reconciliación previa,
identidad, generación y restricciones se validan antes de guardar. Reutiliza
`LedgerReferenceBroker._daily`, que reconstruye cash/quantity con recibos anteriores
a medianoche, rechaza movimientos exactamente a medianoche y usa el cierre
persistido si había BTC. Los movimientos posteriores no sustituyen esos saldos.
Si estaba flat no necesita ticker ni adquisición de cierre. Una referencia
existente se valida y conserva; la inicialización original permanece intacta.

Para una referencia nueva, LiveBroker añade snapshot histórico reconstruido en la
misma transacción, sin cambiar el portfolio actual ni adelantar el reloj financiero.
Así la referencia tiene observación reconciliable incluso antes de la siguiente
operación. La adquisición de red termina fuera de la transacción. Preparaciones
competidoras reutilizan la referencia ya guardada; STOP invalida generaciones
anteriores aunque una consulta haya empezado. No hay orden sin referencia válida.

Falta normal del último cierre (`STALE`) antes de 00:05 produce evento/resultado
`WAITING_DAILY_REFERENCE`, sin movimiento, inferencia o pausa permanente; reintenta
en el tick nominal. A las 00:05 o ante estructura inválida/418/429 conserva fail-safe.
Las pruebas cubren minutos 1, 4 y 5; tras la espera, evidencia válida permite una
salida protectora. Barreras verifican coalescencia y cancelación por STOP.

## Pruebas y procedencia

Python oficial 3.12.10, entorno existente, transportes simulados en pytest.
Una ejecución intermedia del bloque Live aprobó 111 casos; es distinta de la
verificación final del árbol. Hubo fallos de desarrollo por preparación sin marca
de escritura del broker, vigencia del preflight entre días y pruebas del antiguo
ciclo de vida. Se corrigieron antes de la verificación final. Un ensayo lanzado
desde la raíz no ofrecía el cwd backend que espera la prueba de subprocess; no se
cuenta como una regresión aprobada. La primera batería general se interrumpió para
añadir reconciliación previa a toda preparación y vigencia al reanudar PAUSED.
Una suite completa posterior aprobó 1628 antes del último ajuste instrumental:
el comprobador de recuperación necesitaba Host loopback explícito y fallback al
estado guardado tras cierre del lifespan. Se añadió una prueba aislada que ejecuta
ese comprobador exacto en otro Python, con autenticación y wallet conservada;
aprobó 1 caso. La batería definitiva incluye esa regresión adicional.

Las pruebas Live previas se conservan. Se actualizan dos expectativas por el nuevo
contrato: el primer rechazo de reloj se registra antes de adquirir velas (tres
muestras iniciales); un preflight anterior a startup no sobrevive al lifespan.
No se editan pruebas congeladas de riesgo/modelo/LLM. Los resultados finales,
comprobaciones técnicas y fases reales se incorporan abajo desde evidencias nuevas.

## Comprobación real y recuperación

La primera batería definitiva aprobó 1629×3, Live 115 con -O y los demás bloques.
El primer preflight público posterior pasó reloj/reglas/ticker/velas, pero reveló
una espera instrumental: PowerShell había terminado y su hijo Ollama mantenía
heredada una tubería de Popen.communicate. El servidor propio PID 25424, padre
29672, ruta e inicio verificados, confirmó loopback y cloud deshabilitado. Se
detuvo con el script aprobado, sin ciclos ni movimientos. El error final
OWNERSHIP_UNVERIFIED de ese ensayo resulta de retirar su registro en esa limpieza;
no demuestra que el servidor inicial fuese ajeno. Su evidencia se conserva.

Se sustituye la tubería por un log local en D: y espera del proceso lanzador con
timeout, conservando comprobación de propiedad y cierre de recursos. Una regresión
con padre/hijo/nieto y barrera de archivo prueba que el nieto puede seguir vivo
sin impedir que retorne el lanzador; aprobó normal y -O. No cambia el backend
financiero ni los scripts PowerShell aprobados. Se repite la batería completa
sobre esta versión del comprobador antes de una nueva comprobación real.

`check-agent-015b1.py` exige verificación offline y hashes idénticos. Ejecuta un
worker propio acotado que reabre la misma cartera y solo continúa a Ollama/FastAPI
si pasa mercado. Ollama usa exclusivamente scripts aprobados, instalación existente,
CPU, digest/perfil congelados y guardas de memoria. START es autenticado y permite
como máximo un ciclo diario legítimo; HOLD_CASH/NO_ORDER es un resultado válido.
No crea una posición ficticia para observar al monitor, que conserva intervalo 60 s.

La recreación de aplicación/lifespan del worker se etiqueta explícitamente como
tal. El padre espera su salida completa y después lanza otro Python para recuperar
la misma cartera, validar estado STOPPED, reconciliar, consultar API autenticada y
STOP. No reutiliza contextos de inferencia ni inicia otro ciclo en esa recuperación.
Secretos efímeros permanecen en memoria y servicios propios se cierran al terminar.
El primer backend usa TCP real en 127.0.0.1:8000. El segundo proceso valida la API
ASGI mediante TestClient sobre la factoría real; no se presenta como una segunda
comprobación de socket TCP. Su prueba de persistencia sí cruza procesos Python
completamente distintos y abre de nuevo la misma base y lease.

## Resultados finales

| Comprobación | Resultado |
|---|---|
| pytest-full | 1630 passed, 5 warnings in 334.87s (0:05:34) |
| pytest-invalid-env | 1630 passed, 5 warnings in 331.56s (0:05:31) |
| pytest-invalid-prefix | 1630 passed, 5 warnings in 329.97s (0:05:29) |
| pytest-live-optimized | 116 passed, 2 warnings in 198.39s (0:03:18) |
| pytest-agent-optimized | 165 passed, 4 warnings in 55.22s |
| pytest-api-optimized | 188 passed, 2 warnings in 35.26s |
| pytest-paper-optimized | 148 passed, 2 warnings in 22.85s |
| pytest-risk-optimized | 175 passed, 3 warnings in 0.96s |
| ruff-check | All checks passed! |
| ruff-format | exit 0 |
| pip-check | exit 0 |
| alembic-upgrade | exit 0 |
| alembic-check | exit 0 |
| diff-check | exit 0 |

[Verificación final](evidence/agent-015b.1-verification-20261201T211805.json): verified=true, fuentes sin cambios durante las comprobaciones.

Ruff adicional de scripts: check y format --check aprobados, 32 archivos.

Congelados: 129 rutas protegidas iguales, 12 archivos LLM, cinco artefactos originales y políticas conservados; tres evaluadores offline ejecutados. SQLite de verificación íntegra, sin errores FK; Alembic upgrade/check y pip check aprobados.

[Observación real](evidence/agent-015b.1-real-check-20261201T214043.json) · [Fases y estado final](evidence/agent-015b.1-stage-outcomes.json) · [Conservación](evidence/agent-015b.1-preservation.json).

Comprobación real completada sin fallo reportado. El ensemble original produjo
`0.000647989145363681` para 2026-12-01, en 7 ms. Qwen3 auténtico consultó las tres
herramientas y propuso HOLD_CASH. Se observaron dos registros de runtime del digest
congelado, contexto 2048 y size_vram=0. Mínimo observado durante su guarda:
3029131264 bytes, superior al suelo congelado de 1.5 GiB; no se ajustó la guarda.

El broker registró NO_ORDER; riesgo NOT_APPLICABLE, sin cantidad autorizada,
porque la propuesta era permanecer en efectivo. No se presenta como compra
autorizada, rechazo por riesgo o rentabilidad. Cash/equity 50000, BTC 0.
PAUSE/STOP autenticados, monitor nominal y recuperación en otro proceso pasaron.
Se confirmó que servidor propio y sus dos hijos registrados terminaron y que su
registro fue retirado por el script aprobado.
[Cierre y recursos](evidence/agent-015b.1-cleanup.json) ·
[Scripts finales](evidence/agent-015b.1-scripts-final.json).

```json
{
  "D_market": "PASSED",
  "E_models": "PASSED",
  "F_cycle": {
    "run_id": "b3b5b980-7c9c-4500-a472-27d8cf422dc5",
    "session_id": "16f8f862-b41a-4a99-a051-0460641d24f7",
    "portfolio_id": "a111f559-46b3-4f8f-9e52-44f30a3a44e4",
    "symbol": "BTCUSDT",
    "mode": "LIVE_PAPER",
    "candle_date": "2026-11-30",
    "status": "COMPLETED",
    "started_at": "2026-12-01T21:40:58.591041Z",
    "finished_at": "2026-12-01T21:41:44.173248Z",
    "simulated_at": null,
    "total_ms": null,
    "decision_id": "1da81916-e7b9-4064-8b6a-ac7ada69cfe0"
  },
  "G_monitor": {
    "code": "MONITOR_NO_POSITION",
    "at": "2026-12-01T21:41:54.364858+00:00",
    "payload": {
      "status": "NO_POSITION"
    }
  },
  "authenticated_controls": {
    "start": {
      "status": "RUNNING",
      "generation": 11
    },
    "pause": {
      "status": "PAUSED",
      "generation": 12
    },
    "stop": {
      "status": "STOPPED",
      "generation": 13
    }
  },
  "lifespan_recreation": {
    "kind": "APPLICATION_LIFESPAN_RECREATION_SAME_PROCESS",
    "equal": true
  },
  "full_process_recovery": {
    "kind": "FULL_PYTHON_PROCESS_RECOVERY",
    "pid": 16796,
    "prior_evidence": "agent-015b.1-real-check-20261201T214043.json",
    "new_cycle_started": false,
    "status": {
      "state": {
        "status": "STOPPED",
        "mode": "LIVE_PAPER",
        "portfolio_id": "a111f559-46b3-4f8f-9e52-44f30a3a44e4",
        "session_id": "16f8f862-b41a-4a99-a051-0460641d24f7",
        "last_candle_date": null,
        "changed_at": "2026-12-01T21:42:01.904382Z",
        "reason": "PROCESS_RECOVERY"
      },
      "generation": 17,
      "recovery_error": null,
      "cooldown": {},
      "provenance": "LIVE_PAPER_015B",
      "policy_hash": "04c7311d50fbf8361dc23371f3b804f688c36f520893bb1c924887ed52544789"
    },
    "financial": {
      "portfolio": {
        "portfolio_id": "a111f559-46b3-4f8f-9e52-44f30a3a44e4",
        "mode": "LIVE_PAPER",
        "strategy": "LLM_AGENT",
        "base_currency": "BTC",
        "quote_currency": "USDT",
        "initial_capital": "50000",
        "cash": "50000",
        "quantity_btc": "0",
        "average_entry_price": null,
        "valuation_price": null,
        "equity": "50000",
        "updated_at": "2026-12-01T21:41:44.155235Z"
      },
      "position_id": null,
      "protection": null,
      "unrealized_pnl": "0",
      "portfolio_return": "0",
      "reconciliation": {
        "ok": true,
        "errors": [],
        "cash": "50000",
        "quantity_btc": "0",
        "realized_pnl": "0"
      }
    },
    "same_financial_state": true,
    "reconciliation": {
      "ok": true,
      "errors": [],
      "cash": "50000",
      "quantity_btc": "0",
      "realized_pnl": "0"
    },
    "stop": {
      "status": "STOPPED",
      "generation": 17
    },
    "verified": true
  }
}
```

Gateway: Internal invocation of the same ProposalGate and LLMService; no HTTP gateway request claimed

Predicción original persistida, propuesta/herramientas e inferencia local, y resultado virtual de riesgo/broker (vacíos significan NOT_EXECUTED):

```json
{
  "predictions": [
    {
      "prediction_id": "6be2c91d-2f03-4f4c-a626-5081018859db",
      "symbol": "BTCUSDT",
      "observed_candle_date": "2026-11-30",
      "target_date": "2026-12-01",
      "predicted_return": 0.000647989145363681,
      "model_version": "lstm-v1",
      "generated_at": "2026-12-01T21:40:58.610933+00:00",
      "inference_ms": 7,
      "seed_predictions": "{\"seed_101\": -0.0001494518801337108, \"seed_202\": 0.0010391907999292016, \"seed_303\": 0.0010542285162955523}"
    }
  ],
  "decisions": [
    {
      "context": {
        "snapshot": {
          "symbol": "BTCUSDT",
          "candle_date": "2026-11-30",
          "close": "59607.11",
          "returns20": [
            0.002964694441048848,
            -0.03433357916546971,
            -0.04408502983437907,
            -0.06109203136852158,
            0.01886109711440602,
            -0.007287167146096967,
            0.0010181017096709951,
            -0.028798141840780552,
            -0.017298465598323428,
            -0.04882071685507285,
            0.02133712563515062,
            0.017549695710720244,
            0.0001767610616435841,
            -0.023653238790221538,
            0.010428291518825428,
            0.001727747374717225,
            -0.010506632469650615,
            -0.009119093924798349,
            0.010770480687710122,
            -0.006807886404371923
          ],
          "sma20": "62981.686",
          "sma20_distance": -0.0535802741133351,
          "volatility20": 0.023433937674983935
        },
        "prediction": {
          "prediction_id": "6be2c91d-2f03-4f4c-a626-5081018859db",
          "symbol": "BTCUSDT",
          "observed_candle_date": "2026-11-30",
          "target_date": "2026-12-01",
          "predicted_return": 0.000647989145363681,
          "model_version": "lstm-v1",
          "generated_at": "2026-12-01T21:40:58.610933Z",
          "inference_ms": 7,
          "seed_predictions": {
            "seed_101": -0.0001494518801337108,
            "seed_202": 0.0010391907999292016,
            "seed_303": 0.0010542285162955523
          }
        },
        "portfolio": {
          "portfolio_id": "a111f559-46b3-4f8f-9e52-44f30a3a44e4",
          "mode": "LIVE_PAPER",
          "strategy": "LLM_AGENT",
          "base_currency": "BTC",
          "quote_currency": "USDT",
          "initial_capital": "50000",
          "cash": "50000",
          "quantity_btc": "0",
          "average_entry_price": null,
          "valuation_price": null,
          "equity": "50000",
          "updated_at": "2026-12-01T18:07:26.741312Z"
        }
      },
      "proposal": {
        "action": "HOLD_CASH",
        "symbol": "BTCUSDT",
        "candle_date": "2026-11-30",
        "reason": "En la vela 2026-11-30, el pronóstico es 0.0647989145363681% y el cierre es inferior a la SMA20. Sin BTC, prefiero permanecer sin exposición ante la incertidumbre. La referencia indica HOLD_CASH; mi propuesta coincide con ella."
      },
      "obtained": {
        "get_market_snapshot": {
          "symbol": "BTCUSDT",
          "candle_date": "2026-11-30",
          "close": "59607.11",
          "sma20": "62981.686",
          "sma20_distance": -0.0535802741133351,
          "volatility20": 0.023433937674983935,
          "predicted_return": 0.000647989145363681,
          "target_date": "2026-12-01",
          "model_version": "lstm-v1"
        },
        "get_portfolio_state": {
          "mode": "LIVE_PAPER",
          "strategy": "LLM_AGENT",
          "cash": "50000",
          "quantity_btc": "0",
          "average_entry_price": null,
          "valuation_price": null,
          "equity": "50000",
          "position": "CASH"
        },
        "get_reference_signal": {
          "date": "2026-11-30",
          "threshold": 0.0005,
          "forecast_condition": true,
          "sma_condition": false,
          "signal": "CASH",
          "reason": "Exposición comprada requiere ambas condiciones estrictas."
        }
      },
      "inference": {
        "result": {
          "proposal": {
            "action": "HOLD_CASH",
            "symbol": "BTCUSDT",
            "candle_date": "2026-11-30",
            "reason": "En la vela 2026-11-30, el pronóstico es 0.0647989145363681% y el cierre es inferior a la SMA20. Sin BTC, prefiero permanecer sin exposición ante la incertidumbre. La referencia indica HOLD_CASH; mi propuesta coincide con ella."
          },
          "generated_at": "2026-12-01T21:41:44.140215+00:00",
          "total_seconds": 43.5160000002943,
          "tool_names": [
            "get_market_snapshot",
            "get_portfolio_state",
            "get_reference_signal"
          ],
          "metrics": [
            {
              "wall_seconds": 18.391000000294298,
              "total_duration_seconds": 18.386327,
              "load_duration_seconds": 4.0882024,
              "prompt_eval_duration_seconds": 9.75246,
              "eval_duration_seconds": 4.51048,
              "prompt_eval_count": 597,
              "eval_count": 51
            },
            {
              "wall_seconds": 25.094000000040978,
              "total_duration_seconds": 25.0818706,
              "load_duration_seconds": 0.0036761,
              "prompt_eval_duration_seconds": 13.026506,
              "eval_duration_seconds": 12.021659,
              "prompt_eval_count": 773,
              "eval_count": 124
            }
          ],
          "rounds": 1,
          "tool_events": [
            {
              "name": "get_market_snapshot",
              "status": "success"
            },
            {
              "name": "get_portfolio_state",
              "status": "success"
            },
            {
              "name": "get_reference_signal",
              "status": "success"
            }
          ],
          "prompt_version": "011.7-grounded-prompt-v1",
          "contextual_schema_version": "011.7-grounded-schema-v1",
          "diagnostic_only": true
        },
        "events": [
          {
            "stage": "tools",
            "payload": {
              "tool_calls": [
                {
                  "id": "iWjXSC6zyFHWERTrbufC72hSPkd3itnI",
                  "function": {
                    "index": 0,
                    "name": "get_market_snapshot",
                    "arguments": {}
                  }
                },
                {
                  "id": "eaZ9veuK1rqU1yo8AwAp1FgYzx5SyjRm",
                  "function": {
                    "index": 1,
                    "name": "get_portfolio_state",
                    "arguments": {}
                  }
                },
                {
                  "id": "iPMdSE1x6qBuzYE32ZdYfVJZD1xdJF1F",
                  "function": {
                    "index": 2,
                    "name": "get_reference_signal",
                    "arguments": {}
                  }
                }
              ]
            },
            "timing": {
              "wall_seconds": 18.391000000294298,
              "total_duration_seconds": 18.386327,
              "load_duration_seconds": 4.0882024,
              "prompt_eval_duration_seconds": 9.75246,
              "eval_duration_seconds": 4.51048,
              "prompt_eval_count": 597,
              "eval_count": 51
            }
          },
          {
            "stage": "prepared_final",
            "payload": {
              "facts": {
                "symbol": "BTCUSDT",
                "required_candle_date": "2026-11-30",
                "lstm_target_date": "2026-12-01",
                "forecast_return": "0.000647989145363681",
                "forecast_percent": "0.0647989145363681",
                "forecast_percent_text": "0.0647989145363681%",
                "frozen_threshold_return": "0.0005",
                "forecast_vs_threshold": "ABOVE",
                "forecast_above_threshold": true,
                "close": "59607.11",
                "sma20": "62981.686",
                "close_vs_sma20": "BELOW",
                "close_above_sma20": false,
                "sma20_distance": -0.0535802741133351,
                "volatility20": 0.023433937674983935,
                "cash": "50000",
                "quantity_btc": "0",
                "equity": "50000",
                "compatible_actions": [
                  "BUY",
                  "HOLD_CASH"
                ],
                "current_portfolio_position": "NO_BTC",
                "reference_target_exposure": "ZERO_BTC",
                "reference_action_if_followed": "HOLD_CASH",
                "frozen_threshold_percent": "0.05",
                "frozen_threshold_percent_text": "0.05%"
              },
              "schema": {
                "$defs": {
                  "Action": {
                    "enum": [
                      "BUY",
                      "HOLD_CASH"
                    ],
                    "title": "Action",
                    "type": "string"
                  }
                },
                "additionalProperties": false,
                "properties": {
                  "action": {
                    "$ref": "#/$defs/Action"
                  },
                  "symbol": {
                    "const": "BTCUSDT",
                    "title": "Symbol",
                    "type": "string",
                    "enum": [
                      "BTCUSDT"
                    ]
                  },
                  "candle_date": {
                    "format": "date",
                    "title": "Candle Date",
                    "type": "string",
                    "enum": [
                      "2026-11-30"
                    ]
                  },
                  "reason": {
                    "maxLength": 450,
                    "minLength": 1,
                    "title": "Reason",
                    "type": "string",
                    "enum": [
                      "En la vela 2026-11-30, el pronóstico es 0.0647989145363681% y el cierre es inferior a la SMA20. Sin BTC, prefiero abrir exposición pese a la incertidumbre. La referencia indica HOLD_CASH; mi propuesta discrepa de ella.",
                      "En la vela 2026-11-30, el pronóstico es 0.0647989145363681% y el cierre es inferior a la SMA20. Sin BTC, prefiero permanecer sin exposición ante la incertidumbre. La referencia indica HOLD_CASH; mi propuesta coincide con ella."
                    ]
                  }
                },
                "required": [
                  "action",
                  "symbol",
                  "candle_date",
                  "reason"
                ],
                "title": "LLMProposal",
                "type": "object"
              },
              "original_tool_results": {
                "get_market_snapshot": {
                  "symbol": "BTCUSDT",
                  "candle_date": "2026-11-30",
                  "close": "59607.11",
                  "sma20": "62981.686",
                  "sma20_distance": -0.0535802741133351,
                  "volatility20": 0.023433937674983935,
                  "predicted_return": 0.000647989145363681,
                  "target_date": "2026-12-01",
                  "model_version": "lstm-v1"
                },
                "get_portfolio_state": {
                  "mode": "LIVE_PAPER",
                  "strategy": "LLM_AGENT",
                  "cash": "50000",
                  "quantity_btc": "0",
                  "average_entry_price": null,
                  "valuation_price": null,
                  "equity": "50000",
                  "position": "CASH"
                },
                "get_reference_signal": {
                  "date": "2026-11-30",
                  "threshold": 0.0005,
                  "forecast_condition": true,
                  "sma_condition": false,
                  "signal": "CASH",
                  "reason": "Exposición comprada requiere ambas condiciones estrictas."
                }
              },
              "grounded_reasons_version": "011.7-grounded-reasons-v1",
              "grounded_options": [
                {
                  "id": "011.7-grounded-reasons-v1:31c97823227fd0505da6:BUY",
                  "action": "BUY",
                  "text": "En la vela 2026-11-30, el pronóstico es 0.0647989145363681% y el cierre es inferior a la SMA20. Sin BTC, prefiero abrir exposición pese a la incertidumbre. La referencia indica HOLD_CASH; mi propuesta discrepa de ella.",
                  "provenance": {
                    "cash": "50000",
                    "close": "59607.11",
                    "close_above_sma20": false,
                    "close_vs_sma20": "BELOW",
                    "compatible_actions": [
                      "BUY",
                      "HOLD_CASH"
                    ],
                    "current_portfolio_position": "NO_BTC",
                    "equity": "50000",
                    "forecast_above_threshold": true,
                    "forecast_percent": "0.0647989145363681",
                    "forecast_percent_text": "0.0647989145363681%",
                    "forecast_return": "0.000647989145363681",
                    "forecast_vs_threshold": "ABOVE",
                    "frozen_threshold_percent": "0.05",
                    "frozen_threshold_percent_text": "0.05%",
                    "frozen_threshold_return": "0.0005",
                    "lstm_target_date": "2026-12-01",
                    "quantity_btc": "0",
                    "reference_action_if_followed": "HOLD_CASH",
                    "reference_target_exposure": "ZERO_BTC",
                    "required_candle_date": "2026-11-30",
                    "sma20": "62981.686",
                    "sma20_distance": -0.0535802741133351,
                    "symbol": "BTCUSDT",
                    "volatility20": 0.023433937674983935
                  },
                  "reference_relation": "DISAGREE",
                  "category": "explicit_exposure_preference_buy"
                },
                {
                  "id": "011.7-grounded-reasons-v1:31c97823227fd0505da6:HOLD_CASH",
                  "action": "HOLD_CASH",
                  "text": "En la vela 2026-11-30, el pronóstico es 0.0647989145363681% y el cierre es inferior a la SMA20. Sin BTC, prefiero permanecer sin exposición ante la incertidumbre. La referencia indica HOLD_CASH; mi propuesta coincide con ella.",
                  "provenance": {
                    "cash": "50000",
                    "close": "59607.11",
                    "close_above_sma20": false,
                    "close_vs_sma20": "BELOW",
                    "compatible_actions": [
                      "BUY",
                      "HOLD_CASH"
                    ],
                    "current_portfolio_position": "NO_BTC",
                    "equity": "50000",
                    "forecast_above_threshold": true,
                    "forecast_percent": "0.0647989145363681",
                    "forecast_percent_text": "0.0647989145363681%",
                    "forecast_return": "0.000647989145363681",
                    "forecast_vs_threshold": "ABOVE",
                    "frozen_threshold_percent": "0.05",
                    "frozen_threshold_percent_text": "0.05%",
                    "frozen_threshold_return": "0.0005",
                    "lstm_target_date": "2026-12-01",
                    "quantity_btc": "0",
                    "reference_action_if_followed": "HOLD_CASH",
                    "reference_target_exposure": "ZERO_BTC",
                    "required_candle_date": "2026-11-30",
                    "sma20": "62981.686",
                    "sma20_distance": -0.0535802741133351,
                    "symbol": "BTCUSDT",
                    "volatility20": 0.023433937674983935
                  },
                  "reference_relation": "MATCH",
                  "category": "explicit_exposure_preference_hold_cash"
                }
              ]
            },
            "timing": {}
          },
          {
            "stage": "proposal",
            "payload": {
              "content": "{\"action\": \"HOLD_CASH\", \"candle_date\": \"2026-11-30\", \"reason\": \"En la vela 2026-11-30, el pronóstico es 0.0647989145363681% y el cierre es inferior a la SMA20. Sin BTC, prefiero permanecer sin exposición ante la incertidumbre. La referencia indica HOLD_CASH; mi propuesta coincide con ella.\",\"symbol\": \"BTCUSDT\"}",
              "tool_calls": []
            },
            "timing": {
              "wall_seconds": 25.094000000040978,
              "total_duration_seconds": 25.0818706,
              "load_duration_seconds": 0.0036761,
              "prompt_eval_duration_seconds": 13.026506,
              "eval_duration_seconds": 12.021659,
              "prompt_eval_count": 773,
              "eval_count": 124
            }
          },
          {
            "stage": "grounded_selection",
            "payload": {
              "selected_option": {
                "id": "011.7-grounded-reasons-v1:31c97823227fd0505da6:HOLD_CASH",
                "action": "HOLD_CASH",
                "text": "En la vela 2026-11-30, el pronóstico es 0.0647989145363681% y el cierre es inferior a la SMA20. Sin BTC, prefiero permanecer sin exposición ante la incertidumbre. La referencia indica HOLD_CASH; mi propuesta coincide con ella.",
                "provenance": {
                  "cash": "50000",
                  "close": "59607.11",
                  "close_above_sma20": false,
                  "close_vs_sma20": "BELOW",
                  "compatible_actions": [
                    "BUY",
                    "HOLD_CASH"
                  ],
                  "current_portfolio_position": "NO_BTC",
                  "equity": "50000",
                  "forecast_above_threshold": true,
                  "forecast_percent": "0.0647989145363681",
                  "forecast_percent_text": "0.0647989145363681%",
                  "forecast_return": "0.000647989145363681",
                  "forecast_vs_threshold": "ABOVE",
                  "frozen_threshold_percent": "0.05",
                  "frozen_threshold_percent_text": "0.05%",
                  "frozen_threshold_return": "0.0005",
                  "lstm_target_date": "2026-12-01",
                  "quantity_btc": "0",
                  "reference_action_if_followed": "HOLD_CASH",
                  "reference_target_exposure": "ZERO_BTC",
                  "required_candle_date": "2026-11-30",
                  "sma20": "62981.686",
                  "sma20_distance": -0.0535802741133351,
                  "symbol": "BTCUSDT",
                  "volatility20": 0.023433937674983935
                },
                "reference_relation": "MATCH",
                "category": "explicit_exposure_preference_hold_cash"
              },
              "validation": "passed",
              "selection_by": "LLM",
              "text_authored_by": "backend"
            },
            "timing": {}
          }
        ],
        "model": "qwen3:4b-instruct-2507-q4_K_M",
        "digest": "0edcdef34593eac1aa2be9c7d06c432dcf81945adca5eca2f27662c18f168ba0",
        "resources": [
          {
            "stage": "preflight",
            "monotonic_seconds": 2241756.812,
            "available_physical_bytes": 5814566912
          },
          {
            "stage": "preflight",
            "monotonic_seconds": 2241757.812,
            "available_physical_bytes": 5815402496
          },
          {
            "stage": "preflight",
            "monotonic_seconds": 2241758.812,
            "available_physical_bytes": 5834981376
          },
          {
            "stage": "before_model_load",
            "monotonic_seconds": 2241758.843,
            "available_physical_bytes": 5835251712
          },
          {
            "stage": "before_live_chat",
            "monotonic_seconds": 2241758.843,
            "available_physical_bytes": 5835251712
          },
          {
            "stage": "during_inference",
            "monotonic_seconds": 2241759.812,
            "available_physical_bytes": 5309452288
          },
          {
            "stage": "during_inference",
            "monotonic_seconds": 2241760.828,
            "available_physical_bytes": 4684824576
          },
          {
            "stage": "during_inference",
            "monotonic_seconds": 2241761.828,
            "available_physical_bytes": 3518734336
          },
          {
            "stage": "during_inference",
            "monotonic_seconds": 2241762.843,
            "available_physical_bytes": 3178430464
          },
          {
            "stage": "during_inference",
            "monotonic_seconds": 2241763.843,
            "available_physical_bytes": 3135021056
          },
          {
            "stage": "during_inference",
            "monotonic_seconds": 2241764.859,
            "available_physical_bytes": 3126169600
          },
          {
            "stage": "during_inference",
            "monotonic_seconds": 2241765.859,
            "available_physical_bytes": 3116548096
          },
          {
            "stage": "during_inference",
            "monotonic_seconds": 2241766.859,
            "available_physical_bytes": 3122434048
          },
          {
            "stage": "during_inference",
            "monotonic_seconds": 2241767.875,
            "available_physical_bytes": 3122855936
          },
          {
            "stage": "during_inference",
            "monotonic_seconds": 2241768.875,
            "available_physical_bytes": 3123204096
          },
          {
            "stage": "during_inference",
            "monotonic_seconds": 2241769.89,
            "available_physical_bytes": 3127554048
          },
          {
            "stage": "during_inference",
            "monotonic_seconds": 2241770.906,
            "available_physical_bytes": 3130732544
          },
          {
            "stage": "during_inference",
            "monotonic_seconds": 2241771.921,
            "available_physical_bytes": 3130142720
          },
          {
            "stage": "during_inference",
            "monotonic_seconds": 2241772.937,
            "available_physical_bytes": 3135987712
          },
          {
            "stage": "during_inference",
            "monotonic_seconds": 2241773.937,
            "available_physical_bytes": 3136528384
          },
          {
            "stage": "during_inference",
            "monotonic_seconds": 2241774.953,
            "available_physical_bytes": 3136835584
          },
          {
            "stage": "during_inference",
            "monotonic_seconds": 2241775.953,
            "available_physical_bytes": 3136782336
          },
          {
            "stage": "during_inference",
            "monotonic_seconds": 2241776.953,
            "available_physical_bytes": 3137294336
          },
          {
            "stage": "after_live_chat",
            "monotonic_seconds": 2241777.234,
            "available_physical_bytes": 3137302528
          },
          {
            "stage": "before_live_chat",
            "monotonic_seconds": 2241777.234,
            "available_physical_bytes": 3137302528
          },
          {
            "stage": "during_inference",
            "monotonic_seconds": 2241777.953,
            "available_physical_bytes": 3070005248
          },
          {
            "stage": "during_inference",
            "monotonic_seconds": 2241778.968,
            "available_physical_bytes": 3041996800
          },
          {
            "stage": "during_inference",
            "monotonic_seconds": 2241779.984,
            "available_physical_bytes": 3038990336
          },
          {
            "stage": "during_inference",
            "monotonic_seconds": 2241781.0,
            "available_physical_bytes": 3029131264
          },
          {
            "stage": "during_inference",
            "monotonic_seconds": 2241782.015,
            "available_physical_bytes": 3079602176
          },
          {
            "stage": "during_inference",
            "monotonic_seconds": 2241783.031,
            "available_physical_bytes": 3073085440
          },
          {
            "stage": "during_inference",
            "monotonic_seconds": 2241784.031,
            "available_physical_bytes": 3074494464
          },
          {
            "stage": "during_inference",
            "monotonic_seconds": 2241785.046,
            "available_physical_bytes": 3076362240
          },
          {
            "stage": "during_inference",
            "monotonic_seconds": 2241786.046,
            "available_physical_bytes": 3077804032
          },
          {
            "stage": "during_inference",
            "monotonic_seconds": 2241787.062,
            "available_physical_bytes": 3081629696
          },
          {
            "stage": "during_inference",
            "monotonic_seconds": 2241788.062,
            "available_physical_bytes": 3072270336
          },
          {
            "stage": "during_inference",
            "monotonic_seconds": 2241789.078,
            "available_physical_bytes": 3082293248
          },
          {
            "stage": "during_inference",
            "monotonic_seconds": 2241790.093,
            "available_physical_bytes": 3093311488
          },
          {
            "stage": "during_inference",
            "monotonic_seconds": 2241791.109,
            "available_physical_bytes": 3077312512
          },
          {
            "stage": "during_inference",
            "monotonic_seconds": 2241792.109,
            "available_physical_bytes": 3070386176
          },
          {
            "stage": "during_inference",
            "monotonic_seconds": 2241793.125,
            "available_physical_bytes": 3076882432
          },
          {
            "stage": "during_inference",
            "monotonic_seconds": 2241794.14,
            "available_physical_bytes": 3076825088
          },
          {
            "stage": "during_inference",
            "monotonic_seconds": 2241795.156,
            "available_physical_bytes": 3082248192
          },
          {
            "stage": "during_inference",
            "monotonic_seconds": 2241796.156,
            "available_physical_bytes": 3079602176
          },
          {
            "stage": "during_inference",
            "monotonic_seconds": 2241797.171,
            "available_physical_bytes": 3079585792
          },
          {
            "stage": "during_inference",
            "monotonic_seconds": 2241798.187,
            "available_physical_bytes": 3088343040
          },
          {
            "stage": "during_inference",
            "monotonic_seconds": 2241799.203,
            "available_physical_bytes": 3089080320
          },
          {
            "stage": "during_inference",
            "monotonic_seconds": 2241800.218,
            "available_physical_bytes": 3087679488
          },
          {
            "stage": "during_inference",
            "monotonic_seconds": 2241801.234,
            "available_physical_bytes": 3087581184
          },
          {
            "stage": "during_inference",
            "monotonic_seconds": 2241802.234,
            "available_physical_bytes": 3089530880
          },
          {
            "stage": "after_live_chat",
            "monotonic_seconds": 2241802.328,
            "available_physical_bytes": 3089530880
          },
          {
            "stage": "after_live_proposal",
            "monotonic_seconds": 2241802.328,
            "available_physical_bytes": 3089522688
          }
        ],
        "runtime_models": [
          {
            "name": "qwen3:4b-instruct-2507-q4_K_M",
            "digest": "0edcdef34593eac1aa2be9c7d06c432dcf81945adca5eca2f27662c18f168ba0",
            "context_length": 2048,
            "size_vram": 0
          },
          {
            "name": "qwen3:4b-instruct-2507-q4_K_M",
            "digest": "0edcdef34593eac1aa2be9c7d06c432dcf81945adca5eca2f27662c18f168ba0",
            "context_length": 2048,
            "size_vram": 0
          }
        ],
        "transport": "LOCAL_HTTP"
      },
      "runtime_id": "0a332b8b-541c-438a-9080-9e6bb539f93a"
    }
  ],
  "risk_and_paper_results": [
    {
      "request_id": "91059cd7-53c4-4a52-93d0-e4d8756b3890",
      "side": null,
      "quantity": "0",
      "gross": "0",
      "commission": "0",
      "result": {
        "status": "NO_ORDER",
        "decision_id": "1da81916-e7b9-4064-8b6a-ac7ada69cfe0",
        "action": "HOLD_CASH",
        "signal_origin": "LLM_PROPOSAL",
        "risk": {
          "result": "NOT_APPLICABLE",
          "rejection_codes": [],
          "detail": null,
          "authorized_quantity": null,
          "validated_at": "2026-12-01T21:41:44.155235Z"
        },
        "protective_intent": null,
        "temporal": {
          "revision": 1,
          "effective_at": "2026-12-01T21:41:44.155235+00:00",
          "interval_consumed": false
        }
      }
    }
  ]
}
```

Mediciones actuales del reloj (tiempos originales y recibos completos en la evidencia real):

| Solicitud | I UTC | R UTC | S UTC | Intervalo s | Veredicto |
|---|---|---|---|---|---|
| 9082eec7-d3c0-4d01-8b79-3d72414d7747 | 2026-12-01T20:44:37.148328+00:00 | 2026-12-01T20:44:37.503097+00:00 | 2026-12-01T20:44:36.863000+00:00 | [-0.640097, -0.284328] | ACCEPTED |
| b9cdcf30-180a-4947-92c1-4836c2de7685 | 2026-12-01T20:44:37.524004+00:00 | 2026-12-01T20:44:37.811250+00:00 | 2026-12-01T20:44:37.119000+00:00 | [-0.69225, -0.404004] | ACCEPTED |
| 6e3acde8-28ac-4fc3-a619-adcec055c702 | 2026-12-01T20:44:37.827240+00:00 | 2026-12-01T20:44:38.114150+00:00 | 2026-12-01T20:44:37.418000+00:00 | [-0.69615, -0.40824] | ACCEPTED |
| 93de302d-03b4-4f52-af36-04b45a75da50 | 2026-12-01T20:44:38.648376+00:00 | 2026-12-01T20:44:38.931231+00:00 | 2026-12-01T20:44:38.242000+00:00 | [-0.689231, -0.405376] | ACCEPTED |
| ac95c029-a92d-4e6f-b63e-68b30984a0e3 | 2026-12-01T20:44:39.260868+00:00 | 2026-12-01T20:44:39.545355+00:00 | 2026-12-01T20:44:38.852000+00:00 | [-0.693355, -0.407868] | ACCEPTED |
| 91097e04-7aa3-409a-af7e-86736977d29a | 2026-12-01T21:40:47.933086+00:00 | 2026-12-01T21:40:48.423521+00:00 | 2026-12-01T21:40:47.720000+00:00 | [-0.703521, -0.212086] | ACCEPTED |
| 523645cc-45c8-4049-9e23-5e9f5349626d | 2026-12-01T21:40:48.444657+00:00 | 2026-12-01T21:40:48.727352+00:00 | 2026-12-01T21:40:47.982000+00:00 | [-0.745352, -0.461657] | ACCEPTED |
| f5d62c62-1820-4bc3-8b7d-1151bcafdbfc | 2026-12-01T21:40:48.747218+00:00 | 2026-12-01T21:40:48.930179+00:00 | 2026-12-01T21:40:48.284000+00:00 | [-0.646179, -0.462218] | ACCEPTED |
| 3078ba97-3376-429a-87ec-6ad18a4e4603 | 2026-12-01T21:40:49.273206+00:00 | 2026-12-01T21:40:49.545462+00:00 | 2026-12-01T21:40:48.833000+00:00 | [-0.712462, -0.439206] | ACCEPTED |
| 0f4bff1e-9e98-433f-9884-616653255224 | 2026-12-01T21:40:49.871674+00:00 | 2026-12-01T21:40:50.160001+00:00 | 2026-12-01T21:40:49.411000+00:00 | [-0.749001, -0.459674] | ACCEPTED |
| fbb62978-b8d3-439c-8b69-7f929bb09bd3 | 2026-12-01T21:40:54.563697+00:00 | 2026-12-01T21:40:54.767655+00:00 | 2026-12-01T21:40:54.103000+00:00 | [-0.664655, -0.459697] | ACCEPTED |
| 12e6d3e1-c837-47ed-9133-0a06af0300ac | 2026-12-01T21:40:54.782974+00:00 | 2026-12-01T21:40:54.972425+00:00 | 2026-12-01T21:40:54.318000+00:00 | [-0.654425, -0.463974] | ACCEPTED |
| 6e834abe-225b-4f8d-bd5e-53ac034c503a | 2026-12-01T21:40:54.991881+00:00 | 2026-12-01T21:40:55.177771+00:00 | 2026-12-01T21:40:54.530000+00:00 | [-0.647771, -0.460881] | ACCEPTED |
| 9fac041b-238a-4d75-926e-1cd866605cdd | 2026-12-01T21:40:55.192125+00:00 | 2026-12-01T21:40:55.382457+00:00 | 2026-12-01T21:40:54.737000+00:00 | [-0.645457, -0.454125] | ACCEPTED |
| b6198b7c-5acc-4858-a34b-737b56312b0f | 2026-12-01T21:40:55.603549+00:00 | 2026-12-01T21:40:55.791970+00:00 | 2026-12-01T21:40:55.140000+00:00 | [-0.65197, -0.462549] | ACCEPTED |
| c29c57be-77e3-4b42-ab12-5e75ed50caf1 | 2026-12-01T21:40:58.100762+00:00 | 2026-12-01T21:40:58.351706+00:00 | 2026-12-01T21:40:57.640000+00:00 | [-0.711706, -0.459762] | ACCEPTED |

Mercado admitido:

```json
{
  "rules": {
    "symbol": "BTCUSDT",
    "verified": true,
    "spot_allowed": true,
    "acquired_at": "2026-12-01T21:40:49.248957Z",
    "source": "https://api.mexc.com/api/v3/exchangeInfo?symbol=BTCUSDT",
    "synthetic": false,
    "quantity_precision": 8,
    "money_precision": 2,
    "quantity_step": "0.000001",
    "min_quantity": "0.000001",
    "max_quantity": null,
    "min_notional": "1",
    "max_notional": "4000000",
    "unverified_reason": null
  },
  "quote": {
    "symbol": "BTCUSDT",
    "reference_price": "60290.04",
    "acquired_at": "2026-12-01T21:40:49.852738Z",
    "source": "MEXC_TICKER",
    "max_age_seconds": 30,
    "freshness_evidence": "Measured acquisition ab43bd64-59bf-413c-8027-d37e0a2034f1; Paper use only",
    "freshness_scope": "REAL_MARKET"
  },
  "market_cutoff": "2026-12-01T21:40:49.411000+00:00",
  "server_offset_seconds": -0.749001,
  "snapshot": {
    "symbol": "BTCUSDT",
    "candle_date": "2026-11-30",
    "close": "59607.11",
    "returns20": [
      0.002964694441048848,
      -0.03433357916546971,
      -0.04408502983437907,
      -0.06109203136852158,
      0.01886109711440602,
      -0.007287167146096967,
      0.0010181017096709951,
      -0.028798141840780552,
      -0.017298465598323428,
      -0.04882071685507285,
      0.02133712563515062,
      0.017549695710720244,
      0.0001767610616435841,
      -0.023653238790221538,
      0.010428291518825428,
      0.001727747374717225,
      -0.010506632469650615,
      -0.009119093924798349,
      0.010770480687710122,
      -0.006807886404371923
    ],
    "sma20": "62981.686",
    "sma20_distance": -0.0535802741133351,
    "volatility20": 0.023433937674983935
  }
}
```

[Recuperación en otro proceso](evidence/agent-015b.1-process-recovery-20261201T214202.json); distinta de recrear el lifespan.

Estado final leído de SQLite: STOPPED.

```json
{
  "portfolio": {
    "portfolio_id": "a111f559-46b3-4f8f-9e52-44f30a3a44e4",
    "session_id": "16f8f862-b41a-4a99-a051-0460641d24f7",
    "mode": "LIVE_PAPER",
    "strategy": "LLM_AGENT",
    "base_currency": "BTC",
    "quote_currency": "USDT",
    "initial_capital": "50000",
    "cash": "50000",
    "quantity_btc": "0",
    "average_entry_price": null,
    "valuation_price": null,
    "equity": "50000",
    "updated_at": "2026-12-01T21:41:44.155235+00:00"
  },
  "counts": {
    "agent_runs": 1,
    "predictions": 1,
    "decisions": 1,
    "paper_orders": 0,
    "broker_receipts": 1,
    "broker_positions": 0,
    "equity_snapshots": 2,
    "agent_evidence": 65
  },
  "integrity": [
    [
      "ok"
    ]
  ],
  "foreign_keys": [],
  "resources": {
    "C:/": 5332160512,
    "D:/": 293580791808
  }
}
```

La comprobación acotada no constituye aprobación externa de ADR-017 ni validación académica integral. No se afirma rentabilidad, TE o veinte ciclos.

Entrega: `D:\GitHub\btc-trading-agent-review-015b.1.zip`, con SHA-256 e inventario laterales separados y verificación de CRC/bytes. El SHA del propio ZIP se entrega lateralmente para evitar autorreferencia. Se excluyen bases, WAL/SHM, entornos, cachés, pesos Ollama, temporales, logs completos y .env reales. Sin add/commit/push; main y backup conservan sus hashes.
