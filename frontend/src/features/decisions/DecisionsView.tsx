import { useEffect, useState } from 'react';
import { decision, detail } from '../../api/contracts';
import type { Dashboard, Detail } from '../../api/contracts';
import { useAuth } from '../auth/context';
import { useHistory } from '../../hooks/useHistory';
import { DataTable, EmptyState, ErrorNotice, Pagination, Panel, StatusBadge } from '../../components/common';
import { utc } from '../../utils/format';
import { DecisionDetail } from './DecisionDetail';
export function DecisionsView({ data }: {
    data: Dashboard;
}) {
    const auth = useAuth();
    const history = useHistory('decisions', decision, data.counts.decisions);
    const [selected, setSelected] = useState<string | null>(null);
    const [value, setValue] = useState<Detail | null>(null);
    const [error, setError] = useState('');
    const [busy, setBusy] = useState(false);
    useEffect(() => {
        if (!selected)
            return;
        const controller = new AbortController();
        let alive = true;
        queueMicrotask(() => { if (alive) {
            setBusy(true);
            setError('');
            setValue(null);
        } });
        auth.request('dashboard/decisions/' + encodeURIComponent(selected), detail, { signal: controller.signal }).then(v => { if (alive)
            setValue(v); }).catch(() => { if (alive && !controller.signal.aborted)
            setError('Detalle no disponible.'); }).finally(() => { if (alive)
            setBusy(false); });
        return () => { alive = false; controller.abort(); };
    }, [auth, selected]);
    return <div className="two-column"><Panel title="Historial de decisiones" aside={<button disabled={history.busy} onClick={history.refresh}>Actualizar historial</button>}>{history.error && <ErrorNotice>{history.error} <button onClick={history.refresh}>Reintentar historial</button></ErrorNotice>}{history.error ? null : history.busy ? <EmptyState>Cargando decisiones…</EmptyState> : history.rows.length ? <><DataTable headers={['Fecha UTC', 'Acción', 'Resultado', 'Detalle']}>{history.rows.map(d => <tr key={d.decision_id}><td>{d.candle_date}<small>{utc(d.decided_at)}</small></td><td><StatusBadge value={d.action}/></td><td><StatusBadge value={d.result}/></td><td><button onClick={() => setSelected(d.decision_id)} aria-label={'Ver decisión ' + d.decision_id}>Ver</button></td></tr>)}</DataTable><Pagination offset={history.offset} size={20} total={data.counts.decisions} busy={history.busy} onChange={history.setOffset}/></> : <EmptyState>No existen decisiones persistidas.</EmptyState>}</Panel>
    <Panel title="Inteligencia del agente">{error && <ErrorNotice>{error}</ErrorNotice>}{busy ? <EmptyState>Cargando detalle…</EmptyState> : <DecisionDetail detail={selected ? value : data.latest_decision}/>}</Panel></div>;
}
