# Política de riesgo prevista

Requisitos obligatorios reportados: capital inicial 50,000 USDT, comisión de compra y venta 0.0%, sin apalancamiento ni cortos, solo Paper. Definir antes de pruebas límites de exposición, pérdida diaria y antigüedad; validar saldo, precisión y tamaño mínimo del par. Verificar reglas vigentes de MEXC al implementar. Documentar deslizamiento y momento de ejecución. Bloquear órdenes ante límites y registrar rechazos y ejecuciones.

Acciones heredadas propuestas: BUY abre cuando no hay BTC; SELL cierra posición existente; HOLD_POSITION conserva posición; HOLD_CASH conserva efectivo. Sin recompras sucesivas sobre posición abierta. El motor determinista decide cantidad, valida transición y autoriza; el LLM solo propone.

Detener bloquea nuevas decisiones y operaciones; no liquida automáticamente. La gestión de ciclos en curso deberá definirse y probarse sin permitir ejecuciones posteriores indebidas.

Pendientes de aprobación: exposición 50%, pérdida diaria 2%, antigüedad 24 horas desde cierre, deslizamiento 0.05% por ejecución, hasta tres reintentos y estado inicial detenido. No son parámetros operativos. Precisar también base de cálculo y cambio de día de la pérdida diaria antes de pruebas.

Se propone permitir discrepancias del LLM con la señal de referencia bajo los mismos controles. Los límites no pueden ser modificados ni evadidos por el LLM.
