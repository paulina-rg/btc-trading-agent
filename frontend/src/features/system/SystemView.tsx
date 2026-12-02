import { event } from '../../api/contracts';
import type { Dashboard } from '../../api/contracts';
import { useHistory } from '../../hooks/useHistory';
import { DataTable, EmptyState, ErrorNotice, Facts, Pagination, Panel } from '../../components/common';
import { utc } from '../../utils/format';
function eventCategory(code: string) { return /FAILED|ERROR|REJECT|INVALID|UNAVAILABLE/.test(code) ? 'Error o rechazo' : /BLOCK|COOLDOWN|WAIT|STALE|RECOVER/.test(code) ? 'Advertencia / revisión' : 'Información'; }
function eventDescription(code: string) {
  if (code === 'CYCLE_FINISHED') return 'Ciclo finalizado; consultar su decisión para conocer el resultado.'
  if (code === 'CONTEXT_PREPARED') return 'Contexto de mercado, predicción y referencia registrado.'
  if (code === 'PROPOSAL_VALIDATED') return 'Propuesta validada; todavía requiere autorización financiera.'
  if (code === 'ADMIN_CONTROL') return 'Cambio de estado administrativo registrado.'
  if (code.includes('PREPARATION')) return 'Registro de preparación de dependencias.'
  if (code.includes('CLOCK')) return 'Registro de comprobación temporal.'
  if (code.includes('RECOVER')) return 'Registro de recuperación y revisión del estado persistido.'
  if (code.includes('MARKET') || code.includes('TICKER')) return 'Registro de observación o restricción de mercado.'
  return 'Evento del backend; código original conservado para diagnóstico.'
}
export function PreparationStatus({ data }: {
    data: Dashboard;
}) {
    const d = data.dependency_status;
    return <Facts values={[
            ['Preparación', d ? d.preparing ? 'Preparando dependencias…' : 'Sin preparación activa' : 'Sin registro (entorno controlado)'], ['Ready registrado', d?.ready == null ? 'No disponible' : d.ready ? 'Sí' : 'No'], ['Identidad de modelos verificada', d?.models_verified == null ? 'No disponible' : d.models_verified ? 'Sí' : 'No'], ['Preparación de mercado', typeof d?.market_ready_at === 'string' ? utc(d.market_ready_at) : 'No disponible'], ['Último fallo', d?.last_failure ? `${d.last_failure.reason} · generación ${d.last_failure.generation ?? 'no disponible'} · ${d.last_failure.category ?? 'sin categoría'}` : 'Sin fallo registrado'], ['Registro de flags', utc(data.dependency_status_at)],
        ]}/>;
}
export function SystemView({ data }: {
    data: Dashboard;
}) {
    const h = useHistory('events', event, data.counts.events);
    return <><div className="two-column"><Panel title="Preparación y dependencias"><PreparationStatus data={data}/><p className="footnote">La identidad verificada no garantiza que Ollama siga disponible ni que el modelo está cargado. React no consulta MEXC u Ollama.</p></Panel><Panel title="Estado operativo"><Facts values={[
            ['Backend', 'Disponible en la Última consulta confirmada'], ['Recuperación', data.recovery_error ?? 'Sin error registrado'], ['Revisión del proveedor', data.cooldown.review_required ? 'Requerida' : 'Sin revisión registrada'], ['Cooldown', typeof data.cooldown.until === 'string' ? utc(data.cooldown.until) : 'Sin plazo registrado'], ['Ciclo diario', String(data.operational_policy.daily_time) + ' UTC'], ['Monitor protector', String(data.operational_policy.monitor_seconds) + ' segundos'], ['Ticker máximo', String(data.operational_policy.ticker_max_age_seconds) + ' segundos'], ['Política operativa', String(data.operational_policy.policy_id)], ['Fingerprint', data.policy_hash], ['Procedencia', data.provenance],
        ]}/></Panel></div><Panel title="Bitácora de eventos" aside={<button disabled={h.busy} onClick={h.refresh}>Actualizar historial</button>}>{h.error && <ErrorNotice>{h.error} <button onClick={h.refresh}>Reintentar historial</button></ErrorNotice>}{h.error ? null : h.busy ? <EmptyState>Cargando eventos…</EmptyState> : h.rows.length ? <><DataTable headers={['Fecha UTC', 'Categoría', 'Código original', 'Descripción', 'Ciclo', 'Generación']}>{h.rows.map(e => <tr key={e.evidence_id}><td>{utc(e.at)}</td><td>{eventCategory(e.code)}</td><td>{e.code}</td><td>{eventDescription(e.code)}</td><td>{e.run_id ?? 'No asociado'}</td><td>{e.generation}</td></tr>)}</DataTable><Pagination offset={h.offset} size={20} total={data.counts.events} busy={h.busy} onChange={h.setOffset}/></> : <EmptyState>No hay eventos registrados.</EmptyState>}<p className="footnote">Clasificación informativa por código, sin payloads internos. Los nueve escenarios académicos se demostrarán en 018.</p></Panel></>;
}
