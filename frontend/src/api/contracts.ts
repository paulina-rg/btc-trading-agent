import { array, bool, choice, count, day, decimal, instant, nullable, number, object, scalars, shape, text } from './decode';
export const status = choice('RUNNING', 'PAUSED', 'STOPPED');
const action = choice('BUY', 'SELL', 'HOLD_CASH', 'HOLD_POSITION');
const result = choice('EXECUTED', 'NO_ORDER', 'REJECTED', 'FAILED', 'CANCELLED');
export const state = shape({ status, changed_at: instant, reason: nullable(text) });
export const statusResponse = shape({ state, generation: count });
export const control = shape({ status, generation: count });
export const portfolio = shape({ initial_capital: decimal, equity: nullable(decimal), cash: decimal, quantity_btc: decimal, average_entry_price: nullable(decimal), valuation_price: nullable(decimal), updated_at: instant });
const risk = shape({ result: choice('APPROVED', 'REJECTED', 'NOT_APPLICABLE'), rejection_codes: array(text), detail: nullable(text), authorized_quantity: nullable(decimal), validated_at: instant });
export const decision = shape({ decision_id: text, run_id: text, candle_date: day, prediction_id: nullable(text), action: nullable(action), result, llm_proposal: nullable(shape({ action, reason: text })), risk: nullable(risk), decided_at: instant });
const seeds = shape({ seed_101: nullable(number), seed_202: nullable(number), seed_303: nullable(number) });
export const prediction = shape({ prediction_id: text, predicted_return: number, observed_candle_date: day, target_date: day, generated_at: instant, model_version: text, inference_ms: nullable(count), seed_predictions: nullable(seeds) });
export const detail = shape({ decision, prediction: nullable(prediction), prediction_link: nullable(text), reference: nullable(scalars), tools_observed: array(text, 3), proposal_provenance: nullable(text), context_recorded_at: nullable(instant), llm_seconds: nullable(number) });
const run = shape({ run_id: text, status: choice('IN_PROGRESS', 'COMPLETED', 'FAILED', 'CANCELLED'), started_at: instant, finished_at: nullable(instant), total_ms: nullable(count) });
export const candle = shape({ candle_date: day, open: decimal, high: decimal, low: decimal, close: decimal });
export const equity = shape({ equity_snapshot_id: text, valued_at: instant, recorded_at: instant, equity: nullable(decimal) });
export const order = shape({ execution_id: text, executed_at: instant, side: choice('BUY', 'SELL'), origin: choice('SIGNAL_ENTRY', 'SIGNAL_EXIT', 'STOP_LOSS', 'TAKE_PROFIT'), quantity_btc: decimal, reference_price: decimal, execution_price: decimal, gross_amount: decimal, commission: decimal, slippage_cost: decimal, net_cash_amount: decimal, cash_direction: choice('DEBIT', 'CREDIT'), realized_pnl: nullable(decimal), cost_scenario: choice('OFFICIAL', 'SENSITIVITY') });
export const event = shape({ evidence_id: text, at: instant, code: text, run_id: nullable(text), generation: count });
export const dashboard = shape({
    read_at: instant, provenance: choice('CONTROLLED_015A', 'LIVE_PAPER_015B'), identity: scalars,
    state, generation: count, policy_hash: text, recovery_error: nullable(text), cooldown: scalars,
    dependency_status: nullable(shape({ ready: bool, preparing: bool, models_verified: bool, market_ready_at: nullable(instant), last_failure: nullable(shape({ generation: nullable(count), reason: text, category: nullable(text) })) })), dependency_status_at: instant, portfolio,
    position_id: nullable(text), protection: nullable(scalars), blocked_reason: nullable(text),
    position_value: nullable(decimal), exposure: nullable(decimal), unrealized_pnl: nullable(decimal), realized_pnl: decimal, portfolio_return: nullable(decimal),
    daily: nullable(shape({ utc_day: day, evidence: scalars })), risk_policy: scalars, operational_policy: scalars,
    counts: shape({ executions: count, completed_cycles: count, decisions: count, equity: count, events: count }),
    latest_started_run: nullable(run), latest_completed_run: nullable(run), latest_decision: nullable(detail),
    observation: nullable(shape({ snapshot: shape({ candle_date: day, close: decimal, sma20: decimal, sma20_distance: number, volatility20: number, returns20: array(number, 20) }), observed_at: instant, recorded_at: instant, time_basis: choice("acquired_at", "context_recorded_at"), run_id: nullable(text), evidence_id: text, source: choice('MEXC_PUBLIC', 'SYNTHETIC_FIXTURE') })),
    candles: array(candle, 60), equity: array(equity, 100), equity_method: choice('last_100_chronological'),
});
export type Dashboard = ReturnType<typeof dashboard>;
export type Detail = ReturnType<typeof detail>;
export type Decision = ReturnType<typeof decision>;
export type Candle = ReturnType<typeof candle>;
export type Equity = ReturnType<typeof equity>;
export type Order = ReturnType<typeof order>;
export type Event = ReturnType<typeof event>;
export function page<T>(value: unknown, decode: (v: unknown) => T) {
    const raw = object(value);
    const limit = count(raw.limit);
    const offset = count(raw.offset);
    if (limit < 1 || limit > 100 || offset > 10000)
        throw new Error('Paginación inválida.');
    return { items: array(decode, limit)(raw.items), limit, offset };
}
