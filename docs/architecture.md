# Arquitectura objetivo

## Inferencia aprobada — Prompts 010/010.1, consolidación 010.2

ADR-011 aprobado tras revisión externa satisfactoria comunicada por la responsable.
577 pruebas oficiales Windows, paridad histórica y tensor idéntico entre rutas;
Prediction persistida corresponde con la certificada y las 21 velas recuperadas
coinciden integralmente. Las garantías de 010.1 no se atribuyen a evidencia 010 previa.
La siguiente etapa es Ollama local, aún sin iniciar; no hay agente operativo completo.

`app/forecasting/{config,model,artifacts,inference,service,errors,diagnostics}.py`
separa arquitectura, integridad, carga explícita, transformaciones, ensemble,
persistencia y diagnóstico offline. `ForecastService.initialize()` carga los cinco
originales una vez por instancia; `predict(MarketSnapshot)` utiliza solo returns20.
`predict_and_save` termina inferencia antes de la transacción breve del repositorio.
Sin carga por imports/arranque FastAPI ni endpoint nuevo. Paridad histórica CPU y
reapertura SQLite verificadas; sin ciclo del agente, LLM, riesgo, scheduler o simulador.
[Detalles](forecasting-integration.md). Los apartados siguientes conservan antecedentes
y arquitectura objetivo.

## Mercado implementado — Prompt 009

`app/market/{config,client,errors,types,normalization,indicators,service,diagnostics}.py`
separa configuración, GET públicos, resultados internos, validación temporal, indicadores
y persistencia. No está conectado al arranque de FastAPI ni al frontend. MarketService
obtiene el corte del servidor antes de adquirir velas, valida toda la ventana y calcula
MarketSnapshot antes de abrir una transacción corta SQLite del lote. Regla/ticker son
consultas separadas. Recuperación histórica explícita sin fallback operativo automático.
No hay llamadas al modelo, LLM, riesgo ni simulador. Cuatro endpoints MEXC públicos
verificados realmente, con una base temporal migrada; pruebas sintéticas separadas.
[Diseño y evidencia](market-integration.md), ADR-010 aprobado en Prompt 009.2 tras
revisión externa de 009/009.1. Cliente público consolidado: GET /api/v3/time,
/api/v3/klines, /api/v3/exchangeInfo y /api/v3/ticker/price. Normalización OHLCV,
exclusión de abiertas, continuidad/antigüedad, 20 rendimientos desde 21 cierres, SMA20,
distancia y volatilidad muestral. Persistencia atómica/idempotente y diagnóstico de
comparación integral del lote original completo, separado de la ventana predictiva.
501 pruebas aprobadas. La evidencia real de 009 no demuestra retroactivamente la
comparación integral añadida en 009.1; no se repiten consultas en 009.2.
Siguiente etapa: ensemble LSTM congelado, pendiente de autorización y auditoría de artefactos.
Los apartados siguientes conservan antecedentes de las etapas aprobadas anteriores.

## Persistencia implementada — Prompt 008

`app/db/{base,models,types,session,repositories,finalization}.py` separa ORM,
conversiones exactas, conexiones, cuatro repositorios y finalización transaccional.
Diez tablas, incluyendo sessions; migración Alembic explícita en backend/migrations.
El estado live es un singleton opcional; sesiones replay mantienen carteras independientes.
No hay inicialización de cartera/estado, endpoints nuevos ni migración automática.
SQLite garantiza claves y exclusión de ciclos; repositorios validan coherencia cruzada.
La finalización persiste contratos ya construidos sin calcular cantidades ni patrimonio.
[Diseño completo](database-design.md), aprobado para la infraestructura de persistencia
en Prompt 008.2 tras revisión externa de 008/008.1. Diez entidades ORM y migración inicial
e958db89272a consolidadas, con 335 pruebas verificadas. SQLAlchemy síncrono, dinero exacto
en TEXT y transacciones explícitas BEGIN IMMEDIATE; índices únicos parciales aseguran
idempotencia. Decisiones, órdenes, cartera y ciclos se confirman atómicamente; decisiones
fallidas, correlación de eventos y recuperación de evidencia también están verificadas.
Las invariantes cruzadas de repositorios pueden eludirse mediante SQL directo.
Integración MEXC es la siguiente etapa, pendiente de autorización; no se inicia aquí.
Los apartados objetivo y antecedentes siguientes conservan el contexto de etapas previas.

Arquitectura objetivo con base React/TypeScript y FastAPI implementadas. Salud y configuración están disponibles; los contratos Pydantic y enumeraciones de Prompts 007/007.1 están aprobados y consolidados en Prompt 007.2, con 188 pruebas verificadas, sin servicios financieros. Ollama será un servicio local separado. El diagrama representa componentes objetivo, no integración existente.

```mermaid
flowchart TD
  UI[React] --> API[FastAPI autenticado]
  M[MEXC público] --> V[Validación de velas cerradas]
  V --> F[Cálculo de variables]
  F --> L[LSTM]
  L --> C[Contexto estructurado]
  C --> G[Gateway autenticado]
  G --> O[Ollama local]
  O --> J[Validación de propuesta JSON]
  J --> R[Riesgo determinista]
  R --> P[Simulador Paper]
  P --> DB[SQLite]
  API --> A[Orquestador y programador]
  A --> V
  DB --> API
```

React se comunica exclusivamente con backend. `api` expone controles y consultas; `core` configuración y seguridad; `schemas` contratos; `db` persistencia; `market` datos y variables; `forecasting` modelo; `llm` gateway y validación; `agent` orquestación/programación; `trading` riesgo y simulación; `evaluation` replay y métricas. LSTM pronostica, LLM propone, riesgo autoriza y simulador ejecuta.

Fronteras: mercado y respuesta LLM son datos no confiables. Validar formato, tipos, símbolo, fecha de vela y acciones. Gateway requiere API key privada independiente; administrador autenticado para control/configuración. Cookie HttpOnly y CSRF son propuestas. Ollama en loopback, sin exposición a Internet; secretos solo en servidor, nunca React/VITE ni logs. Herramientas propuestas de solo lectura: get_market_snapshot, get_portfolio_state, get_reference_signal; limitadas al instante de decisión, sin secretos, comandos ni capacidad de ordenar.

Persistencia propuesta: market_candles, agent_runs, agent_state, predictions, decisions, paper_orders, portfolios, equity_snapshots, error_events. Transacciones atómicas para orden y cartera; restricción persistente de idempotencia por vela y sesión/cartera. Esquema definitivo pendiente. Recuperación conserva cartera y evita duplicados después de reiniciar.

Concurrencia prevista: serializar ciclos de una cartera, coordinar programador y controles, impedir solapamientos y respaldar exclusión con restricciones en SQLite. Registrar estado, errores y reintentos limitados con espera creciente; pausar nuevas decisiones ante fallos persistentes.

Live Paper: datos actuales, una decisión por vela diaria cerrada y precios disponibles en el instante; convención exacta de ejecución pendiente. Replay: reloj simulado, decisión al cierre t, ejecución propuesta en apertura t+1, valoración al cierre t+1, sin datos futuros y con carteras separadas. No acelerar la frecuencia diaria para aparentar nuevas observaciones.

## Contratos implementados — Prompt 007

`schemas/{common,market,prediction,decision,trading,portfolio,agent,events}.py`
separa entrada LLM, datos normalizados, autorizaciones y registros backend. No hay ORM
ni rutas financieras. [Relaciones y límites](data-contracts.md), [catálogo API](api-contracts.md).


El diseño inicial del catálogo API fue aprobado mediante revisión técnica externa.
La siguiente etapa es persistencia SQLite, pendiente de autorización; no se inicia
Prompt 008 ni se implementan rutas financieras durante esta consolidación.
