# Política de riesgo

## Continuación 015.B.1

La política de ±1 segundo se limita al reloj de adquisición: no cambia riesgo,
slippage, cantidades, SL/TP, bloqueo diario ni permisos de PAUSED/STOPPED.
WAITING_DAILY_REFERENCE no autoriza órdenes. risk-v1 y agent.json permanecen
congelados; la referencia usa saldos anteriores a medianoche y cierre diario.

[Informe y evidencia vigente](agent-015b.1-review.md).


## Actualización 015.A — integración controlada

risk-v1 permanece byte por byte intacta. La nueva política operativa no habilita salidas durante PAUSED, STOPPED, bloqueo diario o exceso de exposición; tampoco promete pérdida máxima garantizada. Pruebas exclusivamente sintéticas.

[Diseño, contratos y límites](agent-orchestration.md) — [Informe y verificaciones](agent-015a-review.md).


## Actualización Prompt 014 — simulación controlada

Política risk-v1 y fingerprint e4b2d9c07e301b919560f57fd55491f54722e99d49288c34c1730c50ce2f1c66 intactos. El broker aplica los mismos parámetros solo en pruebas aisladas. STOPPED/PAUSED, bloqueo diario y exceso de exposición siguen bloqueando también salidas. Prevenir entrada que activaría bloqueo por costos no cambia el umbral 2%.

[Diseño y límites](paper-broker.md) · [Informe y evidencia](paper-014-review.md).


## Consolidación vigente — Prompt 013.2

ADR-014 aprobado expresamente tras revisión externa satisfactoria de 013.1,
solo para planificación matemática y diagnóstico. Configuración risk-v1, fingerprint,
parámetros y fórmulas conservados byte por byte; ejemplos OFFICIAL/SENSITIVITY
recalculados externamente con igualdad exacta de 15 campos por plan.
No se autoriza operar: planes diagnósticos y detecciones no ejecutables.
Persiste la limitación diagnóstica comunicada por revisión externa de una
observación puntual adquirida un segundo antes del instante del plan que puede
conservar eligible=true y authorized=false. La apertura real y temporalidad de
protección deberán verificarse antes de habilitar salidas operativas en 014/015;
no se corrige funcionalmente durante esta consolidación ni se aprueban excepciones.
[Aprobación, evidencia y pendientes](risk-013.2-review.md). Antecedentes conservados.

## Fortalecimiento 013.1 — valores intactos

Sin cambios en política/fingerprint o fórmulas. Observaciones financieras se
validan antes de derivar bloqueo; errores conservan únicamente el estado previo
auténtico, sin actualizarlo. Replay separa corte efectivo y generación real.
Detección protectora distingue cruce/evidencia/eligibilidad/autorización; evidencia
inválida nunca es elegible. MEXC_TICKER permanece bloqueado mientras no exista
política operativa de frescura aprobada; texto o intervalo no la acreditan.
Planes sintéticos/históricos solo diagnósticos. STOPPED, PAUSED, bloqueo diario,
exceso de exposición y excepciones pendientes conservan su comportamiento.
[Detalles](risk-engine.md), [revisión](risk-013.1-review.md). ADR-014 pendiente.

## Actualización vigente — Prompt 013

La responsable aprobó expresamente risk-v1: capital 50000 USDT, riesgo 1%, SL 4%,
TP 8%, exposición 50%, pérdida diaria 2%, cierre máximo 86400 s, deslizamiento
0.05% por lado, comisión OFFICIAL 0% y SENSITIVITY 0.05%. BTCUSDT Spot, long-only,
una posición, sin recompra, shorts o leverage; estado inicial STOPPED y solo Paper.
Modelo diario UTC y supervisión futura prevista cada 60 s, sin scheduler actual.
Si ambos niveles se alcanzan en OHLC sin orden conocido, SL primero.

Implementados configuración inmutable, motor puro, dimensionamiento, protección
previa y transiciones diarias. [Fórmulas, justificación y límites](risk-engine.md).
No autoriza ejecución ni nuevas etapas. ADR-014 pendiente de revisión externa.
Ticker sin frescura aprobada y reglas de mercado sin incremento verificado impiden
autorizaciones. STOPPED, PAUSED y bloqueo diario bloquean todas las órdenes;
excepciones para salidas protectoras/voluntarias siguen pendientes. Bloquearlas
puede mantener exposición. Persistencia operativa de bloqueo/planes pendiente;
no hay garantía de pérdida máxima. Lo que sigue son antecedentes históricos:
solo los parámetros expresamente aprobados aquí sustituyen propuestas anteriores.

## Actualización 011.8 — obligaciones nuevas, sin parámetros aprobados

La [rúbrica principal comunicada](academic-rubric.md), ACAD-02/05, requiere SL,
TP y tamaño **antes de abrir/autorizar cada posición**, límites justificados,
comisiones y deslizamiento, análisis de rentabilidad neta, pérdidas máximas y
consistencia. Requiere entradas, salidas e invalidación explícitas, demostración
en simulación, consistencia backtest/Paper y justificación de long-only BTCUSDT
Spot. Son obligaciones pendientes: RF-RUB-01–14, etapas 013/014/017/018.

Mantienen estado de propuesta pendiente: riesgo máximo por operación, SL, TP,
exposición máxima, pérdida diaria, antigüedad, deslizamiento, comisión no nula de
sensibilidad, ejecución/prioridad de salidas, gaps y resolución de SL/TP tocados
en una misma vela. Tampoco se aprueban los números históricos propuestos abajo.
No se implementa el motor aquí ni se altera la referencia LSTM congelada.

LLM seleccionado arquitectónicamente: Qwen3 2048 grounded-v1. Solo propone; ni
la selección del componente ni las plantillas autorizan riesgo o ejecución. Solo
dinero virtual, sin cortos, apalancamiento u órdenes reales. Autenticación 012,
riesgo 013 y Paper 014 son etapas futuras autorizables, no iniciadas en 011.8.

## Antecedentes y propuestas conservadas

Requisitos obligatorios reportados: capital inicial 50,000 USDT, comisión de compra y venta 0.0%, sin apalancamiento ni cortos, solo Paper. Definir antes de pruebas límites de exposición, pérdida diaria y antigüedad; validar saldo, precisión y tamaño mínimo del par. Verificar reglas vigentes de MEXC al implementar. Documentar deslizamiento y momento de ejecución. Bloquear órdenes ante límites y registrar rechazos y ejecuciones.

Acciones heredadas propuestas: BUY abre cuando no hay BTC; SELL cierra posición existente; HOLD_POSITION conserva posición; HOLD_CASH conserva efectivo. Sin recompras sucesivas sobre posición abierta. El motor determinista decide cantidad, valida transición y autoriza; el LLM solo propone.

Detener bloquea nuevas decisiones y operaciones; no liquida automáticamente. La gestión de ciclos en curso deberá definirse y probarse sin permitir ejecuciones posteriores indebidas.

Pendientes de aprobación: exposición 50%, pérdida diaria 2%, antigüedad 24 horas desde cierre, deslizamiento 0.05% por ejecución, hasta tres reintentos y estado inicial detenido. No son parámetros operativos. Precisar también base de cálculo y cambio de día de la pérdida diaria antes de pruebas.

Se propone permitir discrepancias del LLM con la señal de referencia bajo los mismos controles. Los límites no pueden ser modificados ni evadidos por el LLM.
