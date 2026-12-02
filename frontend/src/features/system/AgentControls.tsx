import { useSyncExternalStore } from 'react';
import type { Dashboard } from '../../api/contracts';
import { useAuth } from '../auth/context';
import type { ControlCoordinator } from './controlCoordinator';
import type { AdministrativeAction } from './controlState';
import { ErrorNotice, StatusBadge } from '../../components/common';

export function AdministrativeObservation({ coordinator }: { coordinator: ControlCoordinator }) {
    useSyncExternalStore(coordinator.subscribe, coordinator.getSnapshot);
    return <div className="control-state-line">
        <span className="footnote">Última observación</span><StatusBadge value={coordinator.confirmed?.status ?? null}/>
        {coordinator.confirmed && <span className="footnote">Generación {coordinator.confirmed.generation}</span>}
        {coordinator.unknown && <span className="badge gold">Estado desconocido</span>}
        {(coordinator.preparing || coordinator.isPending('start')) && <span className="badge gold">Preparación / START pendiente</span>}
        {coordinator.stale && <span className="badge">Datos anteriores</span>}
        {coordinator.isPending('stop') && <span className="badge gold">STOP pendiente</span>}
    </div>;
}
export function StopControl({ coordinator }: { coordinator: ControlCoordinator }) {
    const auth = useAuth(); useSyncExternalStore(coordinator.subscribe, coordinator.getSnapshot);
    return <button disabled={!coordinator.can('stop', auth.isVerified())} onClick={() => void coordinator.send('stop')}
        aria-label="Detener agente">{coordinator.isPending('stop') ? 'Deteniendo…' : coordinator.hasUncertain('stop') ? 'Nuevo STOP manual' : 'Detener'}</button>;
}
export function AdministrativeNotice({ coordinator }: { coordinator: ControlCoordinator }) {
    useSyncExternalStore(coordinator.subscribe, coordinator.getSnapshot);
    if (!coordinator.unknown && !coordinator.message && !coordinator.readError) return null;
    const content = <>{coordinator.unknown && <strong>Estado administrativo desconocido. </strong>}{coordinator.message && <span>{coordinator.message} </span>}{coordinator.readError && <span>{coordinator.readError} </span>}
        {coordinator.unknown && <button disabled={coordinator.reconciling} onClick={() => void coordinator.reconcileStatus()}>{coordinator.reconciling ? 'Consultando estado…' : 'Consultar estado'}</button>}</>;
    return coordinator.unknown || coordinator.readError ? <ErrorNotice>{content}</ErrorNotice> : <p role="status" className="footnote">{content}</p>;
}
export function AgentControls({ stale, coordinator }: {
    data: Dashboard; refresh: () => void; stale: boolean; coordinator: ControlCoordinator;
}) {
    const auth = useAuth(); useSyncExternalStore(coordinator.subscribe, coordinator.getSnapshot);
    const labels = { start:'Iniciar', pause:'Pausar' };
    return <div className="agent-controls"><AdministrativeObservation coordinator={coordinator}/>
        <p>START habilita exclusivamente dinero virtual. STOP bloquea órdenes nuevas, conserva la cartera y no liquida posiciones.</p>
        <div className="button-row">{(['start','pause'] as AdministrativeAction[]).map(action => action !== 'stop' && <button key={action}
            className={action === 'start' ? 'primary' : ''} disabled={!coordinator.can(action,auth.isVerified(),stale || coordinator.stale)}
            onClick={() => void coordinator.send(action)}>{coordinator.isPending(action) ? action === 'start' ? 'Preparando…' : 'Pausando…' : labels[action]}</button>)}
            <StopControl coordinator={coordinator}/></div>
        <p className="footnote">Cerrar sesión, cerrar la pestaña o perder conexión no detiene el backend. Cancelar fetch no cancela una operación del servidor.</p>
    </div>;
}
