import type { Dashboard } from '../../api/contracts';
import { EquityChart } from '../../components/Charts';
import { Facts, MetricCard, Panel } from '../../components/common';
import { fixed, label, pct, utc } from '../../utils/format';
import { DecisionDetail } from '../decisions/DecisionDetail';
import type { ControlCoordinator } from '../system/controlCoordinator';
import { AgentControls } from '../system/AgentControls';
import { PreparationStatus } from '../system/SystemView';
export function Overview({ data, refresh, stale, controls }: {
    data: Dashboard;
    refresh: () => void;
    stale: boolean;
    controls: ControlCoordinator;
}) {
    const p = data.portfolio;
    return <><div className="metric-grid"><MetricCard title="Patrimonio virtual" value={fixed(p.equity) + ' USDT'} note={'Capital inicial: ' + fixed(p.initial_capital) + ' USDT'}/><MetricCard title="Rentabilidad acumulada" value={pct(data.portfolio_return)} note="Desde el capital inicial"/><MetricCard title="Efectivo disponible" value={fixed(p.cash) + ' USDT'}/><MetricCard title="Posición BTC" value={fixed(p.quantity_btc, 6)} note={'Valor: ' + fixed(data.position_value) + ' USDT'}/></div>
  <div className="two-column wide-left"><Panel title="Evolución del patrimonio" aside={<span className="badge">USDT · Paper</span>}><EquityChart points={data.equity} total={data.counts.equity}/></Panel><Panel title="Control del agente"><AgentControls data={data} refresh={refresh} stale={stale} coordinator={controls}/><PreparationStatus data={data}/></Panel></div>
  <details className="panel"><summary>Valores financieros exactos del backend</summary><Facts values={[["Capital inicial USDT", p.initial_capital], ["Patrimonio USDT", p.equity ?? "No disponible"], ["Efectivo USDT", p.cash], ["Cantidad BTC", p.quantity_btc], ["Valor de posición USDT", data.position_value ?? "No disponible"], ["PnL no realizado USDT", data.unrealized_pnl ?? "No disponible"], ["PnL realizado USDT", data.realized_pnl], ["Retorno decimal", data.portfolio_return ?? "No disponible"]]}/></details><div className="metric-grid"><MetricCard title="PnL no realizado · USDT" value={fixed(data.unrealized_pnl)}/><MetricCard title="PnL realizado · USDT" value={fixed(data.realized_pnl)}/><MetricCard title="Ejecuciones confirmadas" value={String(data.counts.executions)} note="NO_ORDER no cuenta como operación"/><MetricCard title="Ciclos completados" value={String(data.counts.completed_cycles)}/></div>
  <div className="two-column"><Panel title="Última decisión"><DecisionDetail detail={data.latest_decision}/></Panel><Panel title="Procedencia y tiempos independientes"><Facts values={[
            ['Contexto', data.provenance], ['Ciclo más reciente iniciado', data.latest_started_run ? `${utc(data.latest_started_run.started_at)} · ${data.latest_started_run.status}` : 'No disponible'], ['Último ciclo completado', utc(data.latest_completed_run?.finished_at)], ['Última decisión', data.latest_decision ? label(data.latest_decision.decision.result) + ' · ' + utc(data.latest_decision.decision.decided_at) : 'No disponible'], ['Observación de mercado', utc(data.observation?.observed_at)], ['Valoración de cartera', utc(p.updated_at)], ['Consulta de lectura', utc(data.read_at)],
        ]}/><p className="footnote">Datos registrados: no representan precios en tiempo real ni resultados de una evaluación histórica.</p></Panel></div></>;
}
