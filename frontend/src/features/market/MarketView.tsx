import type { Dashboard } from '../../api/contracts';
import { CandleChart } from '../../components/Charts';
import { EmptyState, Facts, MetricCard, Panel } from '../../components/common';
import { fixed, pct, utc } from '../../utils/format';
export function MarketView({ data }: {
    data: Dashboard;
}) {
    const observation = data.observation;
    const m = observation?.snapshot;
    const p = data.latest_decision?.prediction;
    return <><div className="metric-grid"><MetricCard title="Último cierre diario · USDT" value={fixed(m?.close)} note={m ? m.candle_date + ' UTC' : 'Sin observación verificada'}/><MetricCard title="SMA20 · USDT" value={fixed(m?.sma20)}/><MetricCard title="Distancia a SMA20" value={pct(m?.sma20_distance)}/><MetricCard title="Volatilidad muestral 20" value={pct(m?.volatility20)} note="Sin anualizar"/></div>
  <div className="two-column"><Panel title="BTCUSDT · MEXC Spot · Diario UTC" aside={<span className="badge">OHLC persistidos</span>}><CandleChart candles={data.candles}/><p className="footnote">Observación: {utc(observation?.observed_at)} · {observation?.source ?? 'No disponible'} · Base temporal: {observation?.time_basis === 'acquired_at' ? 'adquisición registrada' : 'contexto registrado'}. Registro: {utc(observation?.recorded_at)}. El cierre diario y la valoración de cartera tienen timestamps independientes.</p></Panel>
  <Panel title="Pronóstico LSTM · Ensemble">{p ? <><div className="forecast-value">{pct(p.predicted_return)}</div><p className="muted">Retorno previsto para {p.target_date} UTC</p><Facts values={[
                ['Semilla 101', pct(p.seed_predictions?.seed_101)], ['Semilla 202', pct(p.seed_predictions?.seed_202)], ['Semilla 303', pct(p.seed_predictions?.seed_303)], ['Ensemble exacto (decimal)', String(p.predicted_return)], ['Fecha observada UTC', p.observed_candle_date], ['Inferencia registrada', utc(p.generated_at)], ['Latencia', p.inference_ms == null ? 'No disponible' : p.inference_ms + ' ms'], ['Versión', p.model_version], ['Predicción vinculada', p.prediction_id],
            ]}/><p className="footnote">Pronóstico persistido vinculado a la última decisión; no garantiza rentabilidad. No se ejecuta inferencia al abrir esta vista.</p></> : <EmptyState>No existe predicción vinculada a la decisión.</EmptyState>}</Panel></div>
  <Panel title="Últimos 20 rendimientos simples">{m ? <div className="returns">{m.returns20.map((r, i) => <div key={i}><small>t − {19 - i}</small><strong>{pct(r)}</strong><span>{String(r)}</span></div>)}</div> : <EmptyState>No disponibles.</EmptyState>}</Panel></>;
}
