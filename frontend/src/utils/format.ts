// Exact decimal presentation with string arithmetic; never reconstruct accounting.
export function fixed(value: string | null | undefined, places = 2, percent = false): string {
    if (value == null)
        return 'No disponible';
    const match = /^(-?)(\d+)(?:\.(\d+))?(?:[eE]([+-]?\d+))?$/.exec(value);
    if (!match || value.length > 160)
        return 'No disponible';
    const digits = match[2] + (match[3] ?? '');
    const point = match[2].length + Number(match[4] ?? 0) + (percent ? 2 : 0);
    if (Math.abs(point) > 300 || !Number.isInteger(places) || places < 0 || places > 20)
        return 'No disponible';
    const expanded = point <= 0 ? '0.' + '0'.repeat(-point) + digits : point >= digits.length ? digits + '0'.repeat(point - digits.length) : digits.slice(0, point) + '.' + digits.slice(point);
    const [whole, fraction = ''] = expanded.split('.');
    let scaled = BigInt((whole + fraction.padEnd(places + 1, '0').slice(0, places)).replace(/^0+(?=\d)/, ''));
    if (Number(fraction[places] ?? '0') >= 5)
        scaled++;
    const formatted = scaled.toString().padStart(places + 1, '0');
    const integer = (places ? formatted.slice(0, -places) : formatted).replace(/\B(?=(\d{3})+(?!\d))/g, ',');
    return (scaled && match[1] ? '-' : '') + integer + (places ? '.' + formatted.slice(-places) : '') + (percent ? '%' : '');
}
export const pct = (value: string | number | null | undefined) => value == null ? 'No disponible' : fixed(String(value), 4, true);
export function utc(value: string | null | undefined) { if (!value || !Number.isFinite(Date.parse(value)))
    return 'No disponible'; return new Intl.DateTimeFormat('es-MX', { dateStyle: 'medium', timeStyle: 'medium', timeZone: 'UTC', hourCycle: 'h23' }).format(new Date(value)) + ' UTC'; }
const labels: Record<string, string> = { RUNNING: 'En ejecución', PAUSED: 'Pausado', STOPPED: 'Detenido', BUY: 'Comprar', SELL: 'Vender', HOLD_CASH: 'Conservar efectivo', HOLD_POSITION: 'Mantener posición', EXECUTED: 'Ejecutada', NO_ORDER: 'Sin orden', REJECTED: 'Rechazada', FAILED: 'Fallida', CANCELLED: 'Cancelada', APPROVED: 'Aprobado', NOT_APPLICABLE: 'No aplicable', SIGNAL_ENTRY: 'Entrada por señal', SIGNAL_EXIT: 'Salida por señal', STOP_LOSS: 'Stop loss', TAKE_PROFIT: 'Take profit', LONG: 'Posición comprada', CASH: 'Efectivo' };
export function label(value: string | null | undefined) { return value ? `${labels[value] ?? value} · ${value}` : 'No disponible'; }
