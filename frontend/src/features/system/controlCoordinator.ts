import { control, state } from '../../api/contracts';
import { bool, count, nullable, object, shape } from '../../api/decode';
import type { Decoder } from '../../api/decode';
import { ControlState } from './controlState';
import type { AdministrativeAction } from './controlState';

interface AuthPort {
    isVerified: () => boolean;
    validateForControls: () => Promise<boolean>;
    request: <T>(path: string, decode: Decoder<T>, init?: RequestInit) => Promise<T>;
}
const statusRead = (raw: unknown) => {
    const value = object(raw);
    const data = shape({ state, generation:count })(value);
    const dependencies = value.dependency_status === undefined ? null : nullable(shape({ preparing:bool }))(value.dependency_status);
    return { status:data.state.status, generation:data.generation, preparing:dependencies?.preparing };
};

/** Owns requests independently of mounted views; no automatic POST retry. */
export class ControlCoordinator extends ControlState {
    private auth: AuthPort;
    private reconciliation: Promise<void> | null = null;
    constructor(auth: AuthPort) { super(); this.auth = auth; }
    get reconciling() { return this.reconciliation !== null; }
    override reset() { this.reconciliation = null; super.reset(); }
    async send(action: AdministrativeAction) {
        if (!this.can(action, this.auth.isVerified())) return;
        // Best effort only: a failed or slow read must never delay a manual STOP.
        if (action === 'stop' && this.unknown) void this.reconcileStatus();
        const scope = this.sessionScope;
        const id = this.begin(action); if (id === null) return;
        let ambiguous = false;
        try {
            const value = await this.auth.request('agent/'+action,control,{method:'POST',body:'{}'});
            this.accept(value,id);
        } catch { this.fail(id); ambiguous = true; }
        finally { this.finish(id); }
        if (ambiguous && scope === this.sessionScope && this.unknown) await this.reconcileStatus();
    }
    reconcileStatus = (): Promise<void> => {
        if (!this.auth.isVerified()) return Promise.resolve();
        if (this.reconciliation) return this.reconciliation;
        const ticket = this.beginObservation('reconcile');
        const task = (async () => {
            try {
                if (!await this.auth.validateForControls()) { this.readingFailed(ticket); return; }
                if (!this.current(ticket) || !this.auth.isVerified()) { this.discardObservation(ticket); return; }
                const value = await this.auth.request('agent/status',statusRead);
                this.reconcile(value,ticket);
            } catch { this.readingFailed(ticket); }
        })();
        this.reconciliation = task; this.notify();
        void task.finally(() => { if (this.reconciliation === task) { this.reconciliation = null; this.notify(); } });
        return task;
    };
}
