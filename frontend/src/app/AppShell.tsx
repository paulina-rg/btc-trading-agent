import { useState, useSyncExternalStore } from 'react';
import { useAuth } from '../features/auth/context';
import { useDashboard } from '../hooks/useDashboard';
import { ErrorNotice, EmptyState } from '../components/common';
import { Overview } from '../features/dashboard/Overview';
import { MarketView } from '../features/market/MarketView';
import { DecisionsView } from '../features/decisions/DecisionsView';
import { TradingView } from '../features/trading/TradingView';
import { SystemView } from '../features/system/SystemView';
import { AdministrativeObservation, AdministrativeNotice, StopControl } from '../features/system/AgentControls';
import { utc } from '../utils/format';
const views = ['Resumen', 'Mercado y predicción', 'Inteligencia y decisiones', 'Operaciones y riesgo', 'Sistema y eventos'];
const symbols = ['◈', '▥', '◇', '▤', '◎'];
export function AppShell() {
    const auth = useAuth();
    const controls = auth.controls;
    useSyncExternalStore(controls.subscribe, controls.getSnapshot);
    const [view, setView] = useState(0);
    const { data, error, loading, refresh } = useDashboard(controls);
    return <div className="app-shell"><aside className="sidebar"><a className="brand" href="#contenido"><span className="brand-mark">₿</span><span>BTCUSDT<small>AI TRADING AGENT</small></span></a><p className="nav-caption">PLATAFORMA LOCAL</p><nav aria-label="Navegación principal">{views.map((name, i) => <button key={name} aria-label={name} aria-current={view === i ? 'page' : undefined} className={view === i ? 'selected' : ''} onClick={() => setView(i)}><span aria-hidden="true">{symbols[i]}</span>{name}</button>)}</nav><div className="sidebar-bottom"><span className="badge gold">PAPER TRADING</span><p>Solo dinero virtual<br />BTCUSDT · MEXC Spot<br />Long-only · Sin apalancamiento</p></div></aside>
  <div className="workspace"><header className="topbar"><div><span className="muted">Espacio de trabajo</span><strong>Monitor del agente</strong></div><div className="top-actions"><AdministrativeObservation coordinator={controls}/><StopControl coordinator={controls}/><button onClick={() => void auth.logout()}>Cerrar sesión</button></div></header><main id="contenido" tabIndex={-1}><AdministrativeNotice coordinator={controls}/><div className="page-title"><div><p className="eyebrow">BTCUSDT / PAPER TRADING</p><h1>{views[view]}</h1><p className="muted">{data ? 'Última lectura: ' + utc(data.read_at) : 'Consulta autenticada de evidencia persistida'}</p></div><button onClick={refresh} disabled={loading}>Actualizar datos</button></div>
  {error && <ErrorNotice>{error} <button onClick={refresh}>Reintentar consulta</button></ErrorNotice>}{loading && <EmptyState>Cargando datos del backend…</EmptyState>}{data && <>{data.provenance === 'CONTROLLED_015A' && <div className="test-banner">ENTORNO DE PRUEBA CONTROLLED_015A · Datos sintéticos; no son resultados Live Paper reales.</div>}{view === 0 ? <Overview data={data} refresh={refresh} stale={!!error} controls={controls}/> : view === 1 ? <MarketView data={data}/> : view === 2 ? <DecisionsView data={data}/> : view === 3 ? <TradingView data={data}/> : <SystemView data={data}/>}</>}
  <footer>Simulación académica · Registros en UTC · LSTM pronostica, LLM propone, riesgo autoriza, simulador ejecuta.</footer></main></div></div>;
}
