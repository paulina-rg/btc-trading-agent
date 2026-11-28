# BTCUSDT AI Trading Agent

## Descripción y objetivo

Proyecto académico de Deep Learning para Finanzas: construir un agente que observe MEXC Spot, pronostique con LSTM, consulte un LLM local y simule decisiones bajo riesgo determinista. No será solo un chatbot de precios.

## Estado del proyecto

**Estado:** documentación inicial; implementación no iniciada. No hay frontend, backend, entorno virtual ni artefactos definitivos verificados. Ollama, dependencias, pruebas y evaluación pendientes.

## Technology Stack: UI, Backend y Local LLM

| Área | Tecnología seleccionada | Estado |
|---|---|---|
| UI | React + TypeScript + Vite | Prevista |
| Backend | Python 3.12 + FastAPI, PyTorch, Pandas, NumPy, Scikit-learn, SQLite | Previsto |
| Local LLM | Ollama y modelo local por seleccionar | Pendiente |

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

BTCUSDT Spot diario UTC; últimos 20 rendimientos simples, tensor `(batch, 20, 1)`, ensemble de tres LSTM, semillas 101/202/303, hidden size 32, una capa y salida Linear. Objetivo: rendimiento del día siguiente. Escaladores solo TR, sin reentrenamiento ni ajustes con TE. Referencia congelada en VA: SMA20 y delta 0.0005. [Contrato](docs/model-contract.md) y [artefactos pendientes](artifacts/README.md).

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

Directorios previstos, todavía sin aplicación:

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

Pendientes de implementación; todavía no hay comandos operativos de aplicación. Consultar los requisitos y la preparación del entorno en [desarrollo local](docs/local-development.md).

## Pruebas y evaluación

Las tres estrategias —LSTM sin LLM, agente con LLM y Buy & Hold— serán evaluadas con el mismo periodo, capital inicial y costos, bajo convenciones comparables de ejecución. Se requieren al menos 20 ciclos válidos y nueve escenarios de error. Las seis métricas requeridas son rendimiento neto, drawdown máximo, Win Rate, número de operaciones individuales y cerradas, latencia y acciones rechazadas. No existen resultados todavía.

[Requisitos](docs/requirements.md), [evaluación](docs/evaluation-protocol.md), [trazabilidad](docs/traceability.md), [decisiones](docs/decisions.md) y [estado](docs/development-status.md).

## Roadmap

1. Estructura del repositorio.
2. Consolidación Git y GitHub.
3. Inicialización frontend.
4. Inicialización backend.
5. Contratos de API y modelos de datos.
6. Persistencia SQLite.
7. Integración MEXC.
8. Integración LSTM.
9. Ollama local.
10. Autenticación.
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
