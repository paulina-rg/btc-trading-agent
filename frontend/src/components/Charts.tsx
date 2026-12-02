import type { Candle, Equity } from '../api/contracts';
import { fixed, utc } from '../utils/format';
import { DataTable, EmptyState } from './common';
export function EquityChart({ points, total }: {
    points: Equity[];
    total: number;
}) {
    const usable = points.filter((p): p is Equity & {
        equity: string;
    } => p.equity !== null && Number.isFinite(Number(p.equity)));
    if (!usable.length)
        return <EmptyState>No hay valoraciones disponibles.</EmptyState>;
    const values = usable.map(p => Number(p.equity));
    const low = Math.min(...values);
    const high = Math.max(...values);
    const span = high - low || Math.max(Math.abs(high) * 0.001, 1);
    const x = (i: number) => 130 + i * 720 / Math.max(1, usable.length - 1);
    const y = (v: number) => 235 - (v - low) * 180 / span;
    // Gaps containing unavailable equity break the polyline.
    const segments: string[] = [];
    let line = '';
    points.forEach(p => { const i = usable.indexOf(p as Equity & {
        equity: string;
    }); if (i < 0) {
        if (line)
            segments.push(line);
        line = '';
    }
    else
        line += `${x(i)},${y(Number(p.equity))} `; });
    if (line)
        segments.push(line);
    return <><svg className="chart" viewBox="0 0 900 290" role="img" aria-label="Patrimonio registrado en USDT, orden cronológico; detalle exacto en tabla">
    {[0, 1, 2].map(i => <g key={i}><line x1="130" x2="850" y1={55 + i * 90} y2={55 + i * 90} className="grid-line"/><text x="4" y={60 + i * 90}>{fixed(String(low + (2 - i) * span / 2), 0)}</text></g>)}
    {segments.map((segment, i) => <polyline key={i} points={segment} fill="none" stroke="#D4AF37" strokeWidth="2"/>)}
    {usable.map((p, i) => <circle key={p.equity_snapshot_id} cx={x(i)} cy={y(Number(p.equity))} r="4" fill="#D4AF37"><title>{utc(p.valued_at)} · {p.equity} USDT</title></circle>)}
    <text x="130" y="275">{usable[0].valued_at.slice(0, 10)} UTC</text><text x="650" y="275">{usable.at(-1)?.valued_at.slice(0, 10)} UTC</text><text x="130" y="25">USDT</text>
  </svg><p className="footnote">{usable.length === 1 ? 'Una única valoración: todavía no existe una curva de evolución. ' : ''}Últimos {points.length} de {total} registros, ordenados por valoración, registro e identificador. Espaciado por orden registrado; sin muestras intermedias ni suavizado.</p>
  <details><summary>Datos exactos y timestamps</summary><DataTable headers={['Valoración UTC', 'Registro UTC', 'Patrimonio USDT', 'ID']}>{points.map(p => <tr key={p.equity_snapshot_id}><td>{utc(p.valued_at)}</td><td>{utc(p.recorded_at)}</td><td>{p.equity ?? 'No disponible'}</td><td>{p.equity_snapshot_id}</td></tr>)}</DataTable></details></>;
}
export function CandleChart({ candles }: {
    candles: Candle[];
}) {
    if (!candles.length)
        return <EmptyState>No hay OHLC persistidos verificables.</EmptyState>;
    const prices = candles.flatMap(c => [Number(c.low), Number(c.high)]);
    const min = Math.min(...prices);
    const max = Math.max(...prices);
    const span = max - min || 1;
    const y = (n: string) => 230 - (Number(n) - min) * 180 / span;
    const step = 720 / candles.length;
    return <><svg className="chart" viewBox="0 0 900 280" role="img" aria-label="Velas diarias BTCUSDT persistidas, detalle OHLC en tabla">
    {[min, (min + max) / 2, max].map((n, i) => <g key={i}><text x="2" y={y(String(n)) + 5}>{fixed(String(n), 0)}</text><line className="grid-line" x1="130" x2="860" y1={y(String(n))} y2={y(String(n))}/></g>)}
    {candles.map((c, i) => <g key={c.candle_date} stroke={Number(c.close) >= Number(c.open) ? '#4ADE80' : '#F87171'} fill={Number(c.close) >= Number(c.open) ? '#4ADE80' : '#F87171'}><title>{c.candle_date} UTC · O {c.open} H {c.high} L {c.low} C {c.close}</title><line x1={140 + i * step} x2={140 + i * step} y1={y(c.high)} y2={y(c.low)}/><rect x={140 + i * step - Math.min(8, step / 3)} width={Math.min(16, step * 2 / 3)} y={Math.min(y(c.open), y(c.close))} height={Math.max(1, Math.abs(y(c.open) - y(c.close)))}/></g>)}
    <text x="130" y="265">{candles[0].candle_date} UTC</text><text x="660" y="265">{candles.at(-1)?.candle_date} UTC</text><text x="130" y="25">USDT · 1d</text>
  </svg><p className="footnote">Hasta 60 velas persistidas hasta la observación mostrada. No es un ticker en tiempo real.</p><details><summary>Consultar OHLC exactos</summary><DataTable headers={['Vela UTC', 'Apertura', 'Máximo', 'Mínimo', 'Cierre']}>{candles.map(c => <tr key={c.candle_date}><td>{c.candle_date}</td><td>{c.open}</td><td>{c.high}</td><td>{c.low}</td><td>{c.close}</td></tr>)}</DataTable></details></>;
}
