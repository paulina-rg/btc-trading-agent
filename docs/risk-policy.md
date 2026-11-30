# Política de riesgo prevista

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
