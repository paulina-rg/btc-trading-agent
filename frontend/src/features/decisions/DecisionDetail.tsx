import type { Detail } from '../../api/contracts';
import { EmptyState, Facts, StatusBadge } from '../../components/common';
import { fixed, label, pct, utc } from '../../utils/format';
export function DecisionDetail({ detail }: {
    detail: Detail | null;
}) {
    if (!detail)
        return <EmptyState>No hay una decisión vinculada disponible.</EmptyState>;
    const d = detail.decision;
    return <><div className="button-row"><StatusBadge value={d.action}/><StatusBadge value={d.result}/></div><Facts values={[
            ['Decisión', d.decision_id], ['Ciclo', d.run_id], ['Vela UTC', d.candle_date], ['Decidida', utc(d.decided_at)],
            ['Referencia Python', detail.reference ? `${String(detail.reference.signal ?? 'No disponible')} · umbral ${pct(Number(detail.reference.threshold))}` : 'No disponible'],
            ['Vínculo de predicción', detail.prediction_link ?? 'No disponible'], ['Propuesta', label(d.llm_proposal?.action)], ['Procedencia', detail.proposal_provenance ?? 'No disponible'],
            ['Riesgo', label(d.risk?.result)], ['Restricciones', d.risk?.rejection_codes.join(', ') || d.risk?.detail || 'Sin restricción registrada'],
            ['Cantidad autorizada BTC', d.risk?.authorized_quantity ?? 'No aplicable'], ['Validación', utc(d.risk?.validated_at)],
            ['Latencia Qwen3 registrada', detail.llm_seconds == null ? 'No disponible' : fixed(String(detail.llm_seconds),3)+' s'],
            ['Herramientas observadas', detail.tools_observed.join(', ') || 'Sin evidencia disponible'],
        ]}/><h3>Justificación persistida</h3><blockquote>{d.llm_proposal?.reason ?? 'No disponible'}</blockquote><p className="footnote">Qwen3 selecciona entre opciones fundamentadas redactadas por Python. La propuesta, validación financiera y ejecución son etapas distintas. HOLD conserva efectivo o posición y no es un fallo.</p></>;
}
