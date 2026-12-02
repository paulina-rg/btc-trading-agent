# Matriz final única de cumplimiento académico

Consolidación 018.C/D–019 pendiente de auditoría externa. Evidencia **cumplida** significa disponible para el alcance indicado, no una calificación oficial. **Parcial** señala límites; **no implementado** indica ausencia deliberada; **pendiente de demostración** exige actividad posterior. La responsable comunica aceptación de históricos auténticos más demo Live Paper para veinte ciclos; no se reclasifican históricos como prospectivos.

Se conservan dos escalas distintas del profesor: plataforma, pesos **20/25/20/15/20**, niveles **0/5/15/20**, **0/10/20/25**, **0/5/15/20**, **0/5/10/15**, **0/5/15/20**; mínimo 70. PDF detallado fechado 26-11-2026: factores **1.00/0.75/0.50/0.25**, puntaje de criterio = peso × promedio de factores de sus siete indicadores. No convertir una escala en otra, sumar requisitos antiguos a los 100 puntos, ni asignar nota. Operaciones reales o sin riesgo implican nivel mínimo de criterios 2 y 5 según comunicación.

Referencias abreviadas: [A: controlado 018.A](validation-018a-review.md), [B: auténtico 018.B](validation-018b-review.md), [F: estrategia y métricas](final-strategy.md), [M: modelo](final-model-report.md), [S: seguridad](security.md), [D: demo](final-demo.md). Estas claves vinculan evidencia concreta; la matriz comprende los 35 indicadores y los requisitos anteriores.

| Criterio / indicador o requisito | Estado | Evidencia concreta | Limitación |
| --- | --- | --- | --- |
| 1.1 Arquitectura | Cumplido | [Diagrama](final-architecture.md), backend/app modular | Monorepositorio local |
| 1.2 Frontend | Cumplido | A: 47 pruebas, capturas 016/018.A/B | Login sin captura existente |
| 1.3 Backend/API | Cumplido | A: integración API/SQLite; B: ciclo real | No certificación de despliegue público |
| 1.4 Tiempo real | Parcial | frontend/src/hooks, dashboard.md: polling REST | Sin WebSocket; registros persistidos fechados |
| 1.5 Seguridad | Cumplido | S, A CP-05 y contratos negativos | Alcance local, no auditoría universal |
| 1.6 Persistencia/trazabilidad | Cumplido | B final-readonly.json; A summary.json | SQLite privado excluido, exportaciones incluidas |
| 1.7 Calidad/entrega | Parcial | README, CI, índice final, pruebas aprobadas | CI remoto y auditoría final pendientes |
| 2.1 Velas/datos | Cumplido | B: MEXC cuatro GET; protocolo TR/VA/TE | No fuente intradía completa |
| 2.2 Análisis técnico | Parcial | backend/app/market: SMA20/distancia/volatilidad20 | Sin RSI/MACD/Bollinger/VWAP |
| 2.3 Métricas desempeño | Cumplido | F, CSV financiero, PDF y curvas 017.B.3 | Complementos auditor descriptivos; sin significancia |
| 2.4 Costos | Parcial | F: slippage y comisiones dos escenarios | Sin spread independiente ni maker/taker |
| 2.5 SL/TP | Cumplido | risk.json, A scenario-sl.json/scenario-tp.json | Sin bracket/OCO; bloqueos/gaps pueden superar riesgo |
| 2.6 Tamaño/Kelly | Parcial | backend/app/risk/engine.py; riesgo 1% con costos | Sin Kelly fraccional |
| 2.7 Gestión riesgo | Cumplido | risk.json; A rechazo, exposición, pérdida diaria | No garantiza pérdida máxima |
| 3.1 Problema/objetivo | Cumplido | M: regresión retorno t+1 | No clasificación probabilística |
| 3.2 Datos/features | Cumplido | M y model-contract.md: 20 rendimientos/21 cierres | Indicadores no agregados al LSTM |
| 3.3 Validación | Parcial | M, protocolo: TR/VA/TE cronológicos | Sin purga/embargo adicional; consulta previa TE |
| 3.4 Línea base | Parcial | CSV predictivo: Zero Return, lineal; F Cash/B&H | Sin estrategia aleatoria ni significancia |
| 3.5 ML y DL | Cumplido | Lineal TR y tres LSTM originales | No reentrenamiento; versiones originales incompletas |
| 3.6 Calibración/probabilidad | No implementado | M: salida continua | Sin probabilidades calibradas, Brier ni curva de fiabilidad |
| 3.7 Modelo a PnL | Cumplido | F: cinco estrategias, costos y drawdown | Sin +20%; error menor no garantiza beneficio |
| 4.1 Arquitectura agentes | Parcial | Diagrama: un proponente y riesgo separado | Sin multiagentes ponderados |
| 4.2 Salida estructurada | Cumplido | B: propuesta, A CP-04; contratos Pydantic | Razones grounded seleccionadas, no redacción libre |
| 4.3 Jerarquía/vetos | Cumplido | Riesgo/commit, herramientas solo lectura | Propuesta no autoriza una operación |
| 4.4 Robustez | Parcial | A CP-01..09 y STOP; B auténtico | Aporte financiero Qwen no robusto |
| 4.5 Trazabilidad | Cumplido | B: contexto/herramientas/decisión/NO_ORDER | No se publica thinking privado |
| 4.6 Aprendizaje de pesos | No implementado | Perfiles y estrategia congelados | Sin aprendizaje dinámico de pesos |
| 4.7 Seguridad prompt | Cumplido | S; herramientas allowlist, A validaciones | Sin inmunidad universal frente a entradas adversas |
| 5.1 Tesis estrategia | Cumplido | F: tendencia y condiciones desfavorables | Régimen único, sin robustez garantizada |
| 5.2 Entry | Cumplido | F: delta 0.0005 + SMA20, propuesta/veto | Live ticker y replay apertura distintos |
| 5.3 Long | Cumplido | A BUY/SELL; F históricos | Solo Spot virtual |
| 5.4 Short | No implementado | risk.json, contrato long-only | Excluido por alcance, sin apalancamiento |
| 5.5 Salidas | Parcial | Señal, SL/TP, A escenarios | Sin tiempo máximo de posición; bloqueos afectan salidas |
| 5.6 Ejecución | Parcial | A broker Decimal y B NO_ORDER | Sin fills parciales, libro real ni bracket/OCO |
| 5.7 Consistencia backtest/paper | Parcial | A comparación Paper/Replay; funciones compartidas | OHLC causal vs ticker; solo dos ciclos auténticos HOLD |
| RF-01/02/03 datos públicos/cerrados/válidos | Cumplido | B registro auténtico, backend/app/market | Evidencia operativa acotada a dos fechas |
| RF-04/05 features/modelo originales | Cumplido | M, manifiesto y forecasting-010-review.md | No ajuste con TE |
| RF-06/07/08/09 Ollama/herramientas/JSON/validación | Cumplido | B tres herramientas; A CP-03/04 | CPU local grounded-v1 |
| RF-10/11/12 riesgo/Paper/cartera | Cumplido | A seis escenarios reconstruibles y summary.json | Pruebas sintéticas separadas de auténticas |
| RF-13/14 registros/idempotencia | Cumplido | A CP-07, B final-readonly.json | No duplicar misma vela |
| RF-15/16 programación/recuperación | Cumplido | A CP-08, agent-live-paper.md scheduler 00:05 | Sin campaña prospectiva de veinte fechas |
| RF-17/18 fallos/control humano | Cumplido | A CP-01..09 y tres fases STOP | STOP no liquida; PAUSE observa |
| RF-19/20 UI/API documentada | Cumplido | README, dashboard.md, API/OpenAPI | UI consulta evidencia persistida |
| RS-01/02 gateway/claves inválidas | Cumplido | A CP-05, S | Gateway privado, propuesta solamente |
| RS-03/04/05 secretos servidor/Git/logs/VITE | Cumplido | .env.example, .gitignore, S y controles finales | Escaneo acotado; sin publicar SQLite/logs privados |
| RS-06/07 control autenticado/LLM sin riesgo | Cumplido | A contratos negativos, S | LLM no configura ni ejecuta |
| RS-08/09/10 sin real/entradas datos/local | Cumplido | S, config local; B CPU sin nube | Solo cuatro GET públicos MEXC |
| CP-01 API/rate limit | Cumplido | A coverage-plan.md y check-focused.json | Controlado, no provocar fallos públicos |
| CP-02 datos atrasados | Cumplido | A frescura/reloj y tests Live | Controlado |
| CP-03 Ollama detenido | Cumplido | A test_live_preparation/test_agent_validation | Controlado |
| CP-04 JSON inválido | Cumplido | A test_llm_grounded/test_agent_validation | Controlado |
| CP-05 API key incorrecta | Cumplido | A API/security tests | Controlado |
| CP-06 saldo insuficiente | Cumplido | A riesgo/broker/scenario-rejection.json | Controlado |
| CP-07 duplicado | Cumplido | A idempotencia/concurrencia | Controlado |
| CP-08 reinicio | Cumplido | A subprocesos y recuperación SQLite temporal | Controlado; cartera no reinicializada |
| CP-09 detener | Cumplido | A stop-market/inference/finance-chain.json | No equivale a matar proceso ni cerrar pestaña |
| Veinte ciclos válidos | Parcial | 486 fechas históricas/combinación y B dos Live únicos | Resolución comunicada acepta históricos + demo; demo ante profesor pendiente |
| Entrenamiento NVIDIA T4 y avances | Parcial | Checkpoints: Tesla T4, epochs 21/8/4; M | Metadatos no acreditan sesión completa ni aprobación de avances |
| Comparación tres estrategias y +20% | Parcial | F cinco estrategias y ambos costos | Comparación disponible; +20% no alcanzado |
| Ollama modelo/versión/hardware/latencia/local | Cumplido | Perfil CPU 0.40.19; B registro; F media 32.92 s histórica | Sin atribuir latencia histórica a toda operación futura |
| RUB-01.1–01.3 integración/modelo/UI | Cumplido | M, B y A frontend | Sin nota de la rúbrica anterior |
| RUB-02.1–02.2 seguridad | Cumplido | S, A CP-05 | Alcance local |
| RUB-03.1–03.3 MEXC/Paper/no real | Cumplido | B y A broker | Procedencias diferenciadas |
| RUB-04.1–04.3 herramientas/validación/ciclo | Cumplido | B y scheduler persistido | Dos ciclos Live únicos |
| RUB-05.1–05.2 riesgo/controles | Cumplido | A, risk.json | No garantía de pérdida nominal |
| RUB-06.1–06.3 escenarios/recuperación/bitácora | Cumplido | A coverage-plan y exportaciones | Evidencia controlada |
| RUB-07.1–07.2 comparación/métricas | Cumplido | F/M, PDF/CSV originales | Límites publicados, sin significancia |
| RUB-08.1 README/configuración | Cumplido | README y .env.example | CI pendiente remoto |
| RUB-08.2 demo completa/candidatura académica | Pendiente de demostración | D y evidencia B | Profesor evalúa avances y demo; sin candidatura aprobada automáticamente |
| Entregable 1 repositorio/README/env/CI | Parcial | README, .env.example, .github/workflows/ci.yml | Publicación Git y ejecución remota pendientes |
| Entregable 2 arquitectura/decisión | Cumplido | final-architecture.md | Mermaid reproducible |
| Entregable 3 estrategia | Cumplido | F, PDF y CSV originales | Resultados insuficientes para +20% |
| Entregable 4 reporte modelo | Cumplido | M y contrato original | Calibración no implementada, límite explicitado |
| Entregable 5 demo diez minutos | Pendiente de demostración | D, capturas y decisión B | Guion preparado; no se declara realizada |

Fuentes normativas históricas y sus escalas se preservan en [rúbrica](academic-rubric.md), [requisitos](requirements.md) y [trazabilidad](traceability.md). Las entradas antiguas conservan su contexto; esta matriz consolida el estado vigente sin inventar cumplimiento total.
