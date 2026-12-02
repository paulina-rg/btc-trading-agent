# BTCUSDT AI Trading Agent

## Consolidación 017.A.2 — ADR-019 aprobada externamente

Infraestructura Historical Replay sintética y correcciones 017.A.1 aprobadas
externamente por la responsable. Incluye protecciones y observaciones financieras,
checkpoints compactos, recuperación, trazabilidad y cobertura parcial. Se conservan
los protocolos v1/v1.1 y las fronteras operativas. 017.B requiere autorización nueva;
TE sigue sin evaluarse y no se certifica rentabilidad.
[Informe de consolidación](docs/replay-017a.2-review.md).
Las secciones de revisión anteriores conservan su estado histórico.

## 017.A - Historical Replay sintetico para revision

Infraestructura experimental autorizada exclusivamente con fixtures: protocolo versionado, diez carteras independientes, fases causales, contabilidad compartida, checkpoints y recuperacion. No se ejecutan TE, MEXC/Ollama, nuevos ciclos Live Paper o evaluacion academica. ADR-019 pendiente de revision externa; 017.B/017.C y 018/019 no autorizadas. [Motor](docs/replay.md) - [Protocolo](docs/experimental-protocol-v1.md) - [Informe](docs/replay-017a-review.md).

## Consolidación 016.2 — ADR-018 aprobada externamente

La responsable aprueba ADR-018 tras revisión independiente satisfactoria de 016.1 para
el dashboard financiero autenticado, exclusivamente Live Paper virtual. Cinco vistas:
Resumen financiero, Mercado y predicción, Inteligencia y decisiones, Operaciones y riesgo,
Sistema y eventos. Incluye lectura persistida, contratos tipados, autenticación compartida,
SVG responsivo y controles administrativos globales con causalidad e incertidumbre explícitas.
016 se completa con el único commit local autorizado de esta consolidación. 017 es la
siguiente etapa pendiente de autorización; 018 y 019 pendientes. El proyecto no está finalizado.
No se repite el ciclo operativo ni se cambia código, pruebas, políticas o cartera.
[Dashboard](docs/dashboard.md) · [Aprobación, verificaciones y límites](docs/dashboard-016.2-review.md).
Las entradas siguientes conservan antecedentes históricos.


## 016 — Dashboard financiero para revisión externa

Implementación autorizada por Prompt 016: cinco vistas React/TypeScript, autenticación compartida, lectura persistida pasiva y controles START/PAUSE/STOP. Exclusivamente dinero virtual; ADR-018 pendiente, sin iniciar 017. No se repite el ciclo real ni se modifica la cartera. [Dashboard](docs/dashboard.md) · [Informe y evidencia](docs/dashboard-016-review.md). Los apartados anteriores de etapas previas conservan su contexto histórico.


## Consolidación 015.B.3 — ADR-017 aprobada externamente

ADR-017 aprobada externamente para integración Live Paper exclusivamente virtual. 015.A consolidada; 015.B aprobada y consolidada; 015 se completa al registrar el commit local de esta consolidación. 016 es siguiente etapa pendiente de autorización. Código/pruebas/configuraciones conservan los bytes del ZIP 015.B.2 aprobado. No se repite el ciclo real ni se inicia servicio. El proyecto y su evaluación académica no se declaran completados.

[Informe de consolidación](docs/agent-015b.3-review.md). Las secciones siguientes conservan antecedentes históricos; sus estados pendientes no sustituyen esta aprobación.


## 015.B.2 — correcciones temporales y preparación ordinaria validadas offline

Captura UTC/monotónico acotada y portable, START con preparación posterior al
lifespan y reanudación desde PAUSED, cancelación por generación y sesión vigente.
1661 pruebas completas en cada una de tres ejecuciones; Live 147 con Python -O.
No se repitió el ciclo real: cartera y evidencias de 015.B.1 conservadas, STOPPED,
50000 USDT virtuales y 0 BTC. ADR-017 pendiente de revisión externa, sin 016 ni TE.
[Informe y límites](docs/agent-015b.2-review.md). Antecedentes conservados abajo.

## 015.B.1 — comprobación Live Paper acotada completada

Corregidos reloj, transición UTC y correlación de solicitudes. Tres ejecuciones
completas de 1630 pruebas y 116 Live con -O aprobadas. MEXC público, LSTM original
y Qwen3 local realizaron un ciclo legítimo: HOLD_CASH / NO_ORDER. Misma cartera,
50000 USDT virtuales, 0 BTC, reconciliada y STOPPED tras recuperación en otro
proceso. Servicios propios cerrados. ADR-017 continúa pendiente de revisión
externa; 016 y TE no iniciadas. [Informe y evidencia](docs/agent-015b.1-review.md).
Las entradas siguientes conservan los antecedentes de las etapas anteriores.

## 015.B — validación offline; activación pendiente por reloj

Composición Live Paper exclusivamente virtual: tres suites de 1598 pruebas y 84 Live Paper con -O aprobadas. El preflight real obtuvo reglas, ticker y 21 velas cerradas, pero bloqueó por coherencia temporal; no se ejecutaron LSTM/Qwen3 reales ni un ciclo. Cartera STOPPED, 50000 USDT virtuales y 0 BTC. ADR-017 pendiente de revisión externa; la aplicación normal sigue no operativa y no se declara terminada 015. [Diseño](docs/agent-live-paper.md) — [Informe](docs/agent-015b-review.md).

## Consolidación 015.A.2

**015.A consolidada; ADR-016 aprobada exclusivamente para integración autónoma
controlada. 015.B es la siguiente etapa y requiere autorización expresa.** Se
conservan código, pruebas y políticas del ZIP 015.A.1: orquestador, scheduler,
monitor, generaciones, recuperación, fallos compartidos, historial financiero y
API/gateway con fixtures. No se activan MEXC, LSTM/Qwen3 operativos, base operativa
ni dashboard. La aprobación técnica no acredita rentabilidad ni ciclos académicos.
[Alcance aprobado, resultados y pendientes](docs/agent-015a.2-review.md).
Las actualizaciones siguientes se conservan como antecedentes históricos.

## Actualización 015.A — integración controlada

015.A incorpora integración controlada del ciclo, controles persistentes, scheduler UTC, monitor y API autenticada. Sin dependencias reales; 015.B requiere autorización posterior. ADR-016 pendiente de revisión externa.

[Diseño, contratos y límites](docs/agent-orchestration.md) — [Informe y verificaciones](docs/agent-015a-review.md).


## Consolidación 014.2 — Paper Broker aprobado en alcance controlado

La responsable aprueba ADR-015 tras revisión independiente satisfactoria de 014.1,
exclusivamente para simulación financiera en carteras y bases aisladas. Se conservan
código, pruebas, política, seis tablas financieras, tres migraciones y evidencias.
Referencia estricta, causalidad, NO_ORDER, protección, bloqueo diario, idempotencia,
atomicidad y reconciliación quedan consolidados dentro de ese alcance.

**014 — Paper Trading: consolidado. 015 — Ciclo autónomo: siguiente etapa pendiente
de autorización.** Sin mercado/LLM operativo, scheduler, monitor, endpoints
financieros o dashboard. Recuperación tras reinicio de proceso y protección OHLC
el mismo día de apertura siguen pendientes de 015/017; no se implementan aquí.
Las secciones siguientes conservan los estados históricos previos a esta aprobación.
[Informe y verificaciones nuevos](docs/paper-014.2-review.md).

## Actualización Prompt 014 — simulación controlada

Paper Broker v1 autorizado e implementado exclusivamente para simulaciones controladas en SQLite temporal. Contabilidad Decimal, posiciones/protecciones, bloqueo diario, recibos idempotentes y reconciliación. ADR-015 pendiente de revisión externa. Sin operación autónoma ni avance a 015.

[Diseño y límites](docs/paper-broker.md) · [Informe y evidencia](docs/paper-014-review.md).


## Prompt 013.2 — riesgo consolidado

ADR-014 aprobado por la responsable tras revisión independiente de 013.1,
exclusivamente para arquitectura matemática, planificación y diagnóstico.
Política risk-v1, Decimal, dimensionamiento/costos/exposición, protección previa,
estados diarios y correcciones temporales consolidados; código y pruebas intactos.
Los planes siguen `diagnostic_only=true`, `operational_authorization=false`;
detecciones protectoras `authorized=false`. APPROVED no basta para operar.
[Informe y límites](docs/risk-013.2-review.md). 013 consolidado; **014 Paper Trading
es la siguiente etapa pendiente de autorización**. Ciclo, dashboard y evaluación
siguen pendientes. Los apartados siguientes conservan antecedentes históricos.

## Prompt 013 — motor de riesgo para revisión externa

Motor puro en `backend/app/risk/`, política aprobada `config/risk.json`, Decimal,
dimensionamiento con costos, SL/TP previos, exposición y bloqueo diario. Sin ejecución,
endpoints financieros o cambios de cartera. ADR-014 pendiente de revisión externa;
no se inicia 014. Frescura del ticker, incremento real del par y excepciones de
salidas bloqueadas siguen pendientes. [Diseño](docs/risk-engine.md),
[entrega y verificaciones](docs/risk-013-review.md). Los apartados siguientes
conservan antecedentes, incluidos parámetros pendientes en su momento histórico.

## Prompt 012.2 — autenticación y seguridad consolidadas

Login/logout React integrado con sesiones revocables, CSRF y gateway privado con
API key independiente. Activación explícita mediante `AUTH_ENABLED`; modo salud
conservado. Ejecutar `& .\scripts\start-secure-backend.ps1` y Vite en
http://127.0.0.1:5173 con dependencias existentes. Procedimiento y límites en
[seguridad](docs/security.md); [consolidación 012.2](docs/security-012.2-review.md).
ADR-013 aprobado para el alcance local de 012/012.1. La responsable comunicó
9/9 comprobaciones manuales satisfactorias en Chrome; no fueron realizadas por
Codex. Pruebas interactivas avanzadas pendientes de 018 y favicon pendiente de 016.
Inferencia HTTP real desactivada (503); riesgo, Paper Trading, ciclo y autorización
financiera pendientes. 013 es la siguiente etapa, pendiente de autorización. Los apartados
siguientes conservan el contexto histórico de cada etapa.

## Descripción y objetivo

Proyecto académico de Deep Learning para Finanzas: construir un agente que observe MEXC Spot, pronostique con LSTM, consulte un LLM local y simule decisiones bajo riesgo determinista. No será solo un chatbot de precios.

## Estado del proyecto

**Consolidación 011.8:** ADR-012 aprobado externamente para Qwen3 4B Instruct
2048 grounded-v1, exclusivamente como componente arquitectónico y diagnóstico.
El LLM selecciona acción/texto entre dos opciones; el backend redacta las
justificaciones fundamentadas. 15 propuestas y 45 llamadas reales verificadas;
sin reparaciones, fallback o truncamientos. Todas coincidieron con la referencia;
no hay valor financiero incremental demostrado ni autorización operativa.
El [perfil congelado](config/llm-qwen3-4b-2048-grounded-v1.json) no se modifica ni
se activa automáticamente. [Consolidación](docs/llm-011.8-review.md).

La [rúbrica académica nueva](docs/academic-rubric.md) es la referencia principal
de calificación comunicada (100 puntos, mínima 70), sin nota obtenida asignada.
Roadmap autorizado: 012 seguridad, 013 riesgo, 014 Paper, 015 ciclo, 016 dashboard,
017 evaluación, 018 integración/demostración, 019 entrega; no se implementan aquí.
Gateway privado autenticado implementado y consolidado en 012.2; riesgo efectivo,
Paper y ciclo siguen pendientes. No se concede autorización operativa al LLM.

### Antecedentes históricos conservados

**Prompt 011, bajo revisión externa:** servicio interno Ollama local implementado con
HTTPX, tres herramientas de lectura, contexto protegido y propuesta JSON estricta.
Sin endpoint LLM hasta implementar autenticación del gateway. Instalación, evaluación
real, pruebas y limitaciones se documentan en [integración LLM](docs/llm-integration.md)
y [entrega 011](docs/llm-011-review.md). No hay ciclo, riesgo operativo ni Paper Trading.
El 3B logró 5/6 propuestas válidas y mostró errores de fecha/interpretación: **no se
selecciona ningún LLM**. El 7B no se descargó por falta de RAM física disponible para
sus pesos y sobrecarga. Se conservan todas las evaluaciones fallidas.
Los apartados siguientes conservan antecedentes de las etapas aprobadas.

**Aprobación Prompt 010.2:** integración 010/010.1 aprobada externamente; ADR-011 aprobado.
Ensemble LSTM congelado integrado en CPU con carga
explícita, cinco originales verificados, paridad histórica y persistencia Prediction.
577 pruebas pasan en tres modos en Windows; revisión independiente: 513 pruebas y
nueve comprobaciones directas, sin ejecutar la suite completa por diferencia de Scikit-learn.
Correspondencia de Prediction certificada/persistida, recuperación íntegra y comparación
integral de 21 velas verificadas. No hay ciclo
operativo, Ollama, riesgo ni Paper Trading. [Integración](docs/forecasting-integration.md)
y [verificación](docs/forecasting-010-review.md). Los resultados anteriores siguientes
se conservan como antecedentes de las etapas aprobadas.

**Estado:** frontend y backend inicial aprobados; contratos Pydantic y enumeraciones
consolidados. La suite completa tiene 501 pruebas verificadas: 469 previas y 32 regresiones de integridad de Prompt 009.1. Prompt 007 y Prompt 007.1 aprobados mediante revisión técnica externa, confirmada por la responsable en Prompt 007.2.
El diseño inicial del catálogo de API está aprobado; solo salud tiene endpoint real.
Persistencia SQLite de Prompts 008/008.1 aprobada externamente y consolidada en Prompt 008.2.
Diez entidades ORM, migración e958db89272a, dinero exacto en TEXT, SQLAlchemy síncrono,
BEGIN IMMEDIATE, índices únicos parciales, atomicidad y recuperación verificadas.
Integración pública MEXC de Prompts 009/009.1 aprobada externamente y consolidada
en Prompt 009.2: cuatro GET, OHLCV diario UTC, exclusión de abiertas y detección de
datos obsoletos, 20 rendimientos simples desde 21 cierres, SMA20, distancia relativa y
volatilidad muestral; persistencia atómica/idempotente y comparación integral del lote
original. 501 pruebas aprobadas y conectividad real comprobada previamente. [Integración](docs/market-integration.md)
y [verificación de entrega](docs/market-009-review.md). Las rutas financieras,
autenticación, agente y Ollama permanecen pendientes; LSTM se integra en Prompt 010.
La aprobación técnica no implica aprobación académica.

## Technology Stack: UI, Backend y Local LLM

| Área | Tecnología seleccionada | Estado |
|---|---|---|
| UI | React + TypeScript + Vite | Base implementada; dashboard e integración pendientes |
| Backend | Python 3.12 + FastAPI, PyTorch, Pandas, NumPy, Scikit-learn, SQLite | Base FastAPI implementada; componentes financieros pendientes |
| Local LLM | Ollama 0.40.19 local; candidato 3B evaluado | Servicio interno implementado; modelo/gateway pendientes |

## Arquitectura objetivo

```mermaid
flowchart LR
  M[MEXC] --> V[Validación]
  V --> F[Variables]
  F --> L[LSTM]
  L --> C[Contexto estructurado]
  C --> O[Gateway privado y Ollama]
  O --> J[Validación JSON]
  J --> R[Riesgo]
  R --> P[Paper Trading]
  P --> D[Persistencia]
  UI[React] --> API[Backend]
  D --> API
  API --> V
```

React solo se comunica con el backend. LSTM pronostica, LLM propone, riesgo autoriza y simulador ejecuta. Véase [arquitectura](docs/architecture.md).

## Modelo predictivo

BTCUSDT Spot diario UTC; últimos 20 rendimientos simples, tensor `(batch, 20, 1)`, ensemble de tres LSTM, semillas 101/202/303, hidden size 32, una capa y salida Linear. Objetivo: rendimiento del día siguiente. Escaladores solo TR, sin reentrenamiento ni ajustes con TE. Referencia congelada en VA: SMA20 y delta 0.0005. [Contrato](docs/model-contract.md) y [artefactos verificados](artifacts/README.md).

## Ciclo del agente

1. Obtener velas cerradas de BTCUSDT desde MEXC.
2. Validar activo, frecuencia, fechas, continuidad y antigüedad.
3. Calcular variables y obtener el pronóstico LSTM.
4. Entregar contexto estructurado al LLM mediante el gateway autenticado.
5. Recibir y validar la propuesta JSON, sus tipos, símbolo, fecha y acción.
6. Aplicar controles deterministas de riesgo y determinar cantidad.
7. Ejecutar exclusivamente en el simulador Paper.
8. Persistir decisión, orden, cartera y errores para consulta en UI.

Los controles previstos permitirán iniciar, pausar nuevas decisiones y detener. Detener impedirá nuevas operaciones sin liquidar automáticamente. Se evitarán duplicados incluso tras reiniciar; estos comportamientos están pendientes de implementación y prueba.

## Paper Trading y gestión de riesgo

Capital virtual 50,000 USDT, comisión compra/venta 0.0%, sin cortos ni apalancamiento. Límites, deslizamiento y convención Live Paper pendientes de aprobación. Detener no liquida automáticamente. El LLM no decide cantidad ni evade controles. [Política](docs/risk-policy.md).

## LLM local y seguridad

El acceso al LLM estará protegido mediante un **gateway autenticado**. Inferencia LLM exclusivamente local; API key privada del gateway y controles autenticados. Secretos solo en servidor, fuera de Git, logs y React/VITE. Ollama local sin exposición a Internet. Herramientas LLM de solo lectura. Datos externos son datos; no se requieren claves de trading para MEXC público ni se habilitarán órdenes reales.

## Modos de ejecución

Live Paper: datos actuales, una decisión por vela diaria cerrada, sin precios retrospectivos. Replay: reloj simulado y carteras separadas, sin datos futuros; propuesta de decisión al cierre t, ejecución apertura t+1 y valoración cierre t+1.

## Estructura del repositorio

`frontend/` y la base de `backend/` están implementados. El árbol objetivo siguiente incluye componentes pendientes; el árbol real del backend está en [el informe de Prompt 006](docs/backend-006-review.md).

```text
frontend/
backend/app/{api,core,schemas,db,market,forecasting,llm,agent,trading,evaluation}/
backend/tests/
backend/migrations/
artifacts/lstm-v1/
config/
data/replay/
data/runtime/
docs/
reports/
.github/workflows/
```

## Instalación y ejecución

Frontend probado con Node.js 24.22.1 y npm 11.6.2. Desde la raíz del repositorio, en PowerShell:

```powershell
cd frontend
npm.cmd ci
npm.cmd run dev
```

Abrir http://localhost:5173. El servidor está limitado a `localhost` y falla si el puerto está ocupado. Detener con Ctrl+C.

```powershell
npm.cmd run lint
npm.cmd run typecheck
npm.cmd run build
```

`npm ci` reproduce las versiones de `package-lock.json`; `npm install` se utilizó únicamente para la instalación inicial. `dist/` contiene el build y no se versiona, al igual que `node_modules/`. El backend se ejecuta por separado; frontend sin integrar. MEXC se consulta únicamente mediante invocación explícita del módulo market; Ollama dispone de servicio interno bajo revisión, sin modelo seleccionado. Antes de instalar, consultar [desarrollo local](docs/local-development.md) para medir espacio y configurar cachés y temporales en D: en este equipo.

## Backend inicial

Python 3.12.10 con FastAPI. Tras preparar `.venv` e instalar `backend/requirements-dev.txt` según [desarrollo local](docs/local-development.md#backend-inicial--prompt-006), desde la raíz:

```powershell
cd backend
..\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Salud: http://127.0.0.1:8000/api/v1/health. Documentación: `/docs`, `/redoc`, `/openapi.json`. Salud solo acredita disponibilidad del backend. Swagger y ReDoc usan recursos CDN por defecto; su visualización completa requiere red. [Versiones y resultados](docs/backend-006-review.md).

## Pruebas y evaluación

Las tres estrategias —LSTM sin LLM, agente con LLM y Buy & Hold— serán evaluadas con el mismo periodo, capital inicial y costos, bajo convenciones comparables de ejecución. Se requieren al menos 20 ciclos válidos y nueve escenarios de error. Las seis métricas requeridas son rendimiento neto, drawdown máximo, Win Rate, número de operaciones individuales y cerradas, latencia y acciones rechazadas. No existen resultados todavía.

[Requisitos](docs/requirements.md), [evaluación](docs/evaluation-protocol.md), [trazabilidad](docs/traceability.md), [decisiones](docs/decisions.md) y [estado](docs/development-status.md).

## Roadmap

1. Estructura del repositorio.
2. Consolidación Git y GitHub.
3. Inicialización frontend.
4. Inicialización backend.
5. Contratos de API y modelos de datos — aprobados en Prompt 007.2.
6. Persistencia SQLite — aprobada y consolidada en Prompt 008.2.
7. Integración MEXC — aprobada y consolidada en Prompt 009.2.
8. Integración del ensemble LSTM congelado — aprobada y consolidada en Prompt 010.2.
9. Ollama local — servicio interno implementado bajo revisión; modelo sin seleccionar.
10. Autenticación y seguridad — consolidadas en 012.2; 013 riesgo pendiente de autorización.
11. Ciclo del agente.
12. Riesgo y Paper Trading.
13. Dashboard.
14. Pruebas de errores y persistencia.
15. Evaluación y documentación final.

Cada etapa requiere la autorización correspondiente.

## Contexto académico y autoría

Proyecto desarrollado como parte de la práctica de Deep Learning para Finanzas; avances de capítulos 7–11 como base académica y predictiva. No se exige DQN/DDQN. La aprobación académica corresponde al profesor.

**Activo:** BTCUSDT. **Exchange:** MEXC Spot. **Enfoque:** Deep Learning, LLM local, gestión de riesgo y Paper Trading.

Uso académico y experimental, exclusivamente simulación; no administra fondos reales. Predicciones y resultados históricos no garantizan rendimiento futuro.

## Contratos consolidados — Prompts 007 y 007.1

Prompt 007 y Prompt 007.1 aprobados mediante revisión técnica externa, confirmada por la responsable en Prompt 007.2.
13 modelos Pydantic y enumeraciones aprobados; 188 pruebas verificadas.
[Datos](docs/data-contracts.md) y [diseño inicial de API](docs/api-contracts.md).
Contratos TypeScript, rutas financieras e integraciones pendientes.
Persistencia SQLite: [diseño y límites](docs/database-design.md).
Comandos Alembic: [desarrollo local](docs/local-development.md#persistencia--prompt-008).
No se avanza a la siguiente etapa.
