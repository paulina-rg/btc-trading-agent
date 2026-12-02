import type { Dashboard } from '../../api/contracts';
import type { Scalar } from '../../api/decode';
import { Facts, Panel } from '../../components/common';
import { fixed, pct, utc } from '../../utils/format';
const percentage = (v: Scalar | undefined) => typeof v === 'string' || typeof v === 'number' ? pct(v) : 'No disponible';
const money = (v: Scalar | undefined) => typeof v === 'string' ? fixed(v) + ' USDT' : 'No disponible';
export function RiskPanel({ data }: {
    data: Dashboard;
}) {
    const p = data.risk_policy;
    const daily = data.daily;
    const e = daily?.evidence;
    const protection = data.protection;
    return <div className="two-column"><Panel title="Política aprobada · Solo lectura"><Facts values={[
            ['Riesgo por operación', percentage(p.risk_fraction)], ['Stop loss configurado', percentage(p.stop_fraction)], ['Take profit configurado', percentage(p.target_fraction)], ['Exposición máxima', percentage(p.exposure_limit)], ['Pérdida diaria máxima', percentage(p.daily_loss_limit)], ['Comisión OFFICIAL', percentage(p.official_fee)], ['Comisión SENSITIVITY', percentage(p.sensitivity_fee)], ['Slippage adverso', percentage(p.slippage)], ['Dirección', 'BTCUSDT Spot · Long-only · Sin apalancamiento'], ['Fingerprint', String(data.identity.policy_hash ?? 'No disponible')],
        ]}/></Panel><Panel title="Estado efectivo de riesgo"><Facts values={[
            ['Posición', data.position_id ? 'Abierta · ' + data.position_id : 'Sin posición'], ['Entrada media', fixed(data.portfolio.average_entry_price)], ['SL efectivo', data.position_id ? money(protection?.stop_price) : 'No aplicable'], ['TP efectivo', data.position_id ? money(protection?.target_price) : 'No aplicable'], ['Exposición observada', pct(data.exposure)], ['Día de referencia UTC', daily?.utc_day ?? 'No disponible'], ['Patrimonio diario de referencia', money(e?.reference_equity)], ['Referencia registrada', typeof e?.reference_at === 'string' ? utc(e.reference_at) : 'No disponible'], ['Pérdida observada', percentage(e?.loss_fraction)], ['Observación diaria', typeof e?.observed_at === 'string' ? utc(e.observed_at) : 'No disponible'], ['Bloqueo diario', e?.locked == null ? 'No disponible' : e.locked ? 'Bloqueado' : 'Sin bloqueo registrado'], ['Restricción', data.blocked_reason ?? 'Sin restricción registrada'],
        ]}/><p className="footnote">El estado diario conserva su propia fecha; puede ser anterior a hoy. La autorización financiera corresponde exclusivamente al backend.</p></Panel></div>;
}
