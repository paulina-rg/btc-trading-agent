import type { control } from '../../api/contracts';

export type Confirmed = ReturnType<typeof control>;
export type AdministrativeAction = 'start' | 'pause' | 'stop';
export interface Observation extends Confirmed { preparing?: boolean }
export interface ReadTicket {
    readonly id: number;
    readonly scope: number;
    readonly intention: number;
    readonly incident: number;
    readonly kind: 'poll' | 'reconcile';
}
interface Intention {
    id: number;
    scope: number;
    sequence: number;
    action: AdministrativeAction;
    baseline: number;
    pending: boolean;
}

/** Session-scoped causal ledger. A generation is evidence, not a request identity. */
export class ControlState {
    private listeners = new Set<() => void>();
    private version = 0;
    private scope = 1;
    private serial = 0;
    private sequence = 0;
    private incident = 0;
    private acceptedIntention = 0;
    private stopFence = 0;
    private requests = new Map<number, Intention>();
    private reads = new Map<number, ReadTicket>();
    private uncertain = new Map<number, Intention>();
    confirmed: Confirmed | null = null;
    preparing = false;
    stale = true;
    message = '';
    readError = '';
    get unknown() { return this.uncertain.size > 0; }
    get sessionScope() { return this.scope; }
    get uncertaintySequence() { return this.incident; }
    subscribe = (listener: () => void) => { this.listeners.add(listener); return () => { this.listeners.delete(listener); }; };
    getSnapshot = () => this.version;
    protected notify() { this.version++; this.listeners.forEach(fn => fn()); }

    reset() {
        this.scope++;
        this.sequence = this.incident = this.acceptedIntention = this.stopFence = 0;
        this.requests.clear(); this.reads.clear(); this.uncertain.clear();
        this.confirmed = null; this.preparing = false; this.stale = true;
        this.message = this.readError = '';
        this.notify();
    }
    isPending(action: string) { return [...this.requests.values()].some(r => r.pending && r.action === action); }
    hasUncertain(action: AdministrativeAction) { return [...this.uncertain.values()].some(r => r.action === action); }
    can(action: AdministrativeAction, verified: boolean, stale = this.stale) {
        if (!verified || this.isPending(action)) return false;
        if (action === 'stop') return true;
        if (this.isPending('stop')) return false;
        if (action === 'pause') return this.unknown || this.preparing || this.isPending('start') || this.confirmed?.status === 'RUNNING';
        return !this.unknown && !stale && !this.preparing && !this.isPending('start') && !this.isPending('pause')
            && (this.confirmed?.status === 'STOPPED' || this.confirmed?.status === 'PAUSED');
    }
    begin(action: AdministrativeAction) {
        if (this.isPending(action) || action !== 'stop' && this.isPending('stop') || action === 'start' && this.unknown) return null;
        const id = ++this.serial;
        this.requests.set(id, { id, scope: this.scope, sequence: ++this.sequence, action, baseline: this.confirmed?.generation ?? -1, pending: true });
        this.readError = '';
        this.message = action === 'stop' && this.unknown ? 'Nuevo STOP manual enviado; la detención todavía no está confirmada.' : 'Solicitud administrativa pendiente de confirmación.';
        this.notify(); return id;
    }
    finish(request: number | string) {
        const record = typeof request === 'number' ? this.requests.get(request) : [...this.requests.values()].find(r => r.action === request && r.pending);
        if (record?.scope === this.scope) { record.pending = false; this.notify(); }
    }
    fail(id: number) {
        const record = this.requests.get(id);
        if (!record || record.scope !== this.scope || record.sequence <= this.stopFence) return;
        this.uncertain.set(record.sequence, record); this.incident++;
        this.message = 'Estado administrativo desconocido: una solicitud no tiene resultado confirmado. Cancelar fetch no cancela trabajo del servidor.';
        this.notify();
    }
    accept(value: Confirmed, request?: number) {
        // Compatibility for initial bootstrap only. Never infer a receipt's causal sequence.
        if (request === undefined) {
            if (this.sequence !== 0 || this.unknown) return false;
            this.confirmed = value; this.notify(); return true;
        }
        const record = this.requests.get(request);
        if (!record || record.scope !== this.scope || !record.pending) return false;
        if (record.sequence < this.acceptedIntention) return false;
        if (this.confirmed && value.generation < this.confirmed.generation) {
            if (record.sequence === this.sequence) this.fail(request);
            return false;
        }
        this.confirmed = value; this.acceptedIntention = record.sequence;
        if (record.action === 'stop' && value.status === 'STOPPED') {
            this.stopFence = record.sequence;
            for (const seq of this.uncertain.keys()) if (seq <= record.sequence) this.uncertain.delete(seq);
        }
        if (!this.unknown && record.sequence === this.sequence) this.message = `${record.action.toUpperCase()} confirmado por el servidor.`;
        this.notify(); return true;
    }
    beginObservation(kind: ReadTicket['kind'] = 'poll'): ReadTicket {
        const ticket = Object.freeze({ id: ++this.serial, scope: this.scope, intention: this.sequence, incident: this.incident, kind });
        this.reads.set(ticket.id, ticket); return ticket;
    }
    protected current(ticket: ReadTicket) {
        return this.reads.get(ticket.id) === ticket && ticket.scope === this.scope
            && ticket.intention === this.sequence && ticket.incident === this.incident;
    }
    discardObservation(ticket: ReadTicket) { this.reads.delete(ticket.id); }
    observe(value: Observation, ticket: ReadTicket) {
        const valid = this.current(ticket); this.reads.delete(ticket.id);
        if (!valid || this.confirmed && value.generation < this.confirmed.generation) return false;
        if (!this.confirmed || value.generation >= this.confirmed.generation) this.confirmed = { status:value.status, generation:value.generation };
        if (value.preparing !== undefined) this.preparing = value.preparing;
        this.stale = false;
        this.notify(); return true;
    }
    reconcile(value: Observation, ticket: ReadTicket) {
        if (ticket.kind !== 'reconcile' || !this.current(ticket)) { this.reads.delete(ticket.id); return false; }
        const pending = [...this.requests.values()].some(r => r.pending && r.sequence > this.stopFence);
        const safe = (!this.confirmed || value.generation >= this.confirmed.generation) && value.preparing === false && !pending && [...this.uncertain.values()].every(r =>
            r.action !== 'start' && value.generation > r.baseline
            && (r.action === 'stop' ? value.status === 'STOPPED' : value.status === 'PAUSED' || value.status === 'STOPPED'));
        this.observe(value, ticket);
        if (this.unknown && safe) {
            this.uncertain.clear(); this.readError = '';
            this.message = 'Estado observado en lectura posterior reconciliado. La lectura no confirma la respuesta perdida de un control ni cancela trabajo remoto.';
            this.notify(); return true;
        }
        if (this.unknown) {
            this.message = 'La lectura no resuelve la incertidumbre: puede continuar una preparación o solicitud anterior. STOP manual sigue disponible.';
            this.notify();
        }
        return !this.unknown;
    }
    readingFailed(ticket: ReadTicket) {
        const valid = this.current(ticket); this.reads.delete(ticket.id);
        if (!valid) return;
        this.stale = true;
        if (ticket.kind === 'reconcile') this.readError = 'No se pudo consultar el estado. La advertencia se conserva y STOP manual sigue disponible.';
        this.notify();
    }
}
