# Arquitectura y flujo de decisión

Entrega 018.C/D–019. Monorepositorio modular, autenticación local y autoridad financiera separada.

```mermaid
flowchart TD
  H[Persona: login, START, PAUSE, STOP] --> UI[React: cinco vistas y polling pasivo]
  UI --> AUTH[FastAPI REST: sesión, CSRF, Host y Origin]
  AUTH --> O[Orquestador: generación, scheduler e idempotencia]
  M[MEXC: cuatro GET públicos] --> V[Validar reloj, continuidad y velas cerradas UTC]
  V --> L[LSTM: tres semillas CPU y escaladores congelados]
  V --> I[SMA20, distancia y volatilidad20]
  L --> C[Contexto persistido y referencia determinista]
  I --> C
  O --> C
  C --> T[get_market_snapshot / get_portfolio_state / get_reference_signal]
  T <--> Q[Ollama Qwen3 local: herramientas solo lectura]
  Q --> P[Propuesta JSON validada y selección grounded]
  P --> R[Motor determinista: veto, tamaño y límites]
  R -->|autorización interna virtual| B[Paper Broker: commit atómico, recibo o NO_ORDER]
  R -->|rechazo| E[Evento sin ejecución]
  B --> DB[(SQLite: decisiones, riesgo, ledger, snapshots y eventos)]
  E --> DB
  DB --> AUTH
  O --> R
```

El LLM no ejecuta, ajusta riesgo, lee secretos ni lanza comandos. El gateway permite proponer; la autorización interna se consume en el commit financiero. Los controles invalidan generaciones; una llamada externa ya enviada puede terminar tras STOP sin autorizar su ejecución. STOP no liquida; cerrar sesión no detiene el proceso.

MEXC solo usa `/api/v3/time`, `/api/v3/klines`, `/api/v3/exchangeInfo` y `/api/v3/ticker/price`. No hay WebSocket ni broker real. Monitor nominal 60 s sin LSTM/Qwen; scheduler diario 00:05 UTC. La lectura UI no inicia inferencias.

## Procedencias

- **Live Paper auténtico:** MEXC público, LSTM original y Qwen local. Dos ciclos únicos; último objetivo 2026-12-02, HOLD_CASH/NO_ORDER, cero órdenes.
- **Controlado 016/018.A:** transportes y LLM de prueba, bases aisladas, riesgo y contabilidad del simulador. Demuestra contratos y presentación, no rentabilidad auténtica.
- **Replay histórico auténtico 017:** históricos y Qwen auténtico con fases apertura/OHLC/cierre. Comparte política y funciones financieras con Live, no todo el broker ni temporalidad. SL primero ante ambigüedad intravela; gaps según apertura. Live observa ticker y no reconstruye fills retrospectivos desde OHLC.

Originales: [orquestación](agent-orchestration.md), [Live Paper](agent-live-paper.md), [dashboard](dashboard.md), [replay](replay.md) y [seguridad](security.md).
