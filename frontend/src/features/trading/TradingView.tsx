import { order } from '../../api/contracts';
import type { Dashboard } from '../../api/contracts';
import { useHistory } from '../../hooks/useHistory';
import { DataTable, EmptyState, ErrorNotice, Pagination, Panel } from '../../components/common';
import { fixed, label, utc } from '../../utils/format';
import { RiskPanel } from './RiskPanel';
export function TradingView({ data }: {
    data: Dashboard;
}) {
    const h = useHistory('orders', order, data.counts.executions);
    return <><RiskPanel data={data}/><Panel title="Operaciones ejecutadas · Dinero virtual" aside={<button disabled={h.busy} onClick={h.refresh}>Actualizar historial</button>}>{h.error && <ErrorNotice>{h.error} <button onClick={h.refresh}>Reintentar historial</button></ErrorNotice>}{h.error ? null : h.busy ? <EmptyState>Cargando operaciones…</EmptyState> : h.rows.length ? <><DataTable headers={['Fecha UTC', 'Lado / origen', 'Cantidad BTC', 'Referencia USDT', 'Ejecución USDT', 'Bruto USDT', 'Comisión USDT', 'Slippage USDT', 'Movimiento USDT', 'PnL realizado USDT', 'Costos']}>{h.rows.map(o => <tr key={o.execution_id}><td>{utc(o.executed_at)}</td><td>{label(o.side)}<small>{label(o.origin)}</small></td>{[o.quantity_btc, o.reference_price, o.execution_price, o.gross_amount, o.commission, o.slippage_cost].map((v, i) => <td key={i} title={v}>{fixed(v, i === 0 ? 6 : 2)}</td>)}<td title={o.net_cash_amount}>{o.cash_direction === 'DEBIT' ? 'Débito' : 'Crédito'} {fixed(o.net_cash_amount)}</td><td title={o.realized_pnl ?? ''}>{fixed(o.realized_pnl)}</td><td>{o.cost_scenario}</td></tr>)}</DataTable><Pagination offset={h.offset} size={20} total={data.counts.executions} busy={h.busy} onChange={h.setOffset}/></> : <EmptyState>Todavía no existen órdenes ejecutadas.</EmptyState>}<p className="footnote">Movimientos canónicos de FinancialExecution. El slippage es informativo y ya está incluido en el precio ejecutado. Las ventas protectoras no crean ciclos diarios ficticios.</p></Panel></>;
}
