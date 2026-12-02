import { ControlCoordinator } from '../system/controlCoordinator';
import { bool, choice, count, number, instant, shape, text } from '../../api/decode';
import type { Decoder } from '../../api/decode';
import type { AdminSession, SessionVerification } from '../../types/auth';
const sessionDecoder = shape({ authenticated: bool, role: choice('admin'), csrf_token: text, created_at: instant, last_activity: instant, absolute_expires_at: instant, idle_timeout_seconds: count, expires_in_seconds: number });
export class ApiError extends Error {
    status: number;
    constructor(status: number) { super(status === 401 ? 'Sesión vencida o credencial inválida.' : status === 403 ? 'Solicitud rechazada: origen o CSRF inválido.' : status === 429 ? 'Demasiadas solicitudes. Espera antes de reintentar.' : status === 503 ? 'Servicio no disponible.' : 'No se pudo completar la consulta.'); this.status = status; }
}
interface AuthState {
    session: AdminSession | null;
    verification: SessionVerification;
    busy: boolean;
    message: string;
}
export class SessionManager {
    private value: AuthState = { session: null, verification: 'checking', busy: false, message: '' };
    private listeners = new Set<() => void>();
    private requests = new Set<AbortController>();
    private epoch = 0;
    private timer: ReturnType<typeof setTimeout> | undefined;
    private mutation = false;
    private checking = false;
    private sessionIdentity: string | null = null;
    readonly controls = new ControlCoordinator(this);
    isVerified = () => this.value.verification === 'verified' && this.value.session !== null;
    validateForControls = async () => {
        const before = this.value.session;
        if (!before || !this.isVerified()) return false;
        const data = await this.request('auth/session', sessionDecoder);
        if (!data.authenticated || data.csrf_token !== before.csrf_token || data.created_at !== before.created_at) {
            this.invalidate('La sesión cambió. Verifica de nuevo el acceso.'); return false;
        }
        this.accept(data); return this.isVerified();
    };
    getSnapshot = () => this.value;
    subscribe = (listener: () => void) => { this.listeners.add(listener); return () => { this.listeners.delete(listener); }; };
    private update(patch: Partial<AuthState>) { this.value = { ...this.value, ...patch }; this.listeners.forEach(fn => fn()); }
    private cancel() { this.epoch++; this.requests.forEach(c => c.abort()); this.requests.clear(); clearTimeout(this.timer); }
    invalidate = (message = 'La sesión expiró. Inicia sesión de nuevo.') => { this.cancel(); this.controls.reset(); this.sessionIdentity = null; this.checking = false; this.update({ session: null, verification: 'signed-out', busy: false, message }); };
    dispose = () => { this.cancel(); this.controls.reset(); this.sessionIdentity = null; this.checking = false; this.mutation = false; };
    private accept(raw: unknown) {
        const data = sessionDecoder(raw);
        if (!data.authenticated || !/^[A-Za-z0-9_-]{43}$/.test(data.csrf_token) || data.expires_in_seconds <= 0)
            throw new Error('Sesión inválida.');
        const identity = data.created_at + ':' + data.csrf_token;
        if (this.sessionIdentity !== null && this.sessionIdentity !== identity) this.controls.reset();
        this.sessionIdentity = identity;
        const value: AdminSession = { ...data, authenticated: true };
        this.update({ session: value, verification: 'verified', message: '' });
        clearTimeout(this.timer);
        this.timer = setTimeout(() => this.invalidate(), value.expires_in_seconds * 1000);
    }
    private async raw(path: string, init: RequestInit = {}) {
        const response = await fetch('/api/v1/' + path, { ...init, credentials: 'same-origin', cache: 'no-store' });
        if (!response.ok)
            throw new ApiError(response.status);
        return response.status === 204 ? null : response.json() as Promise<unknown>;
    }
    verify = async (force = false) => {
        if (this.mutation || this.checking && !force)
            return;
        this.checking = true;
        this.cancel();
        const revision = this.epoch;
        const controller = new AbortController();
        this.requests.add(controller);
        this.update({ verification: 'checking' });
        try {
            const raw = await this.raw('auth/session', { signal: controller.signal });
            if (revision === this.epoch)
                this.accept(raw);
        }
        catch (error) {
            if (revision === this.epoch) {
                if (error instanceof ApiError && error.status === 401)
                    this.invalidate();
                else
                    this.update({ session: null, verification: 'unavailable', message: 'Backend no disponible o sesión sin verificar.' });
            }
        }
        finally {
            this.requests.delete(controller);
            if (revision === this.epoch)
                this.checking = false;
        }
    };
    login = async (secret: string) => {
        if (this.mutation || this.checking)
            return;
        this.cancel();
        this.controls.reset(); this.sessionIdentity = null;
        this.mutation = true;
        const revision = this.epoch;
        const controller = new AbortController();
        this.requests.add(controller);
        this.update({ busy: true, message: '' });
        try {
            const raw = await this.raw('auth/login', { method: 'POST', signal: controller.signal, headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ secret }) });
            if (revision === this.epoch)
                this.accept(raw);
        }
        catch (error) {
            if (revision === this.epoch)
                this.update({ verification: 'signed-out', message: error instanceof ApiError ? error.message : 'Backend no disponible.' });
        }
        finally {
            this.mutation = false;
            this.requests.delete(controller);
            if (revision === this.epoch)
                this.update({ busy: false });
        }
    };
    logout = async () => {
        const csrf = this.value.session?.csrf_token;
        if (!csrf || this.mutation)
            return;
        this.cancel();
        this.controls.reset(); this.sessionIdentity = null;
        this.mutation = true;
        const revision = this.epoch;
        const controller = new AbortController();
        this.requests.add(controller);
        // Unmount financial data immediately, including when logout cannot be confirmed.
        this.update({ session: null, verification: 'checking', busy: true });
        try {
            await this.raw('auth/logout', { method: 'POST', signal: controller.signal, headers: { 'Content-Type': 'application/json', 'X-CSRF-Token': csrf }, body: '{}' });
            if (revision === this.epoch)
                this.invalidate('Sesión cerrada.');
        }
        catch (error) {
            if (revision === this.epoch) {
                if (error instanceof ApiError && error.status === 401)
                    this.invalidate();
                else
                    this.update({ verification: 'unavailable', message: 'Cierre sin confirmar. Comprueba la sesión para reintentar.' });
            }
        }
        finally {
            this.mutation = false;
            this.requests.delete(controller);
            this.update({ busy: false });
        }
    };
    request = async <T>(path: string, decode: Decoder<T>, init: RequestInit = {}): Promise<T> => {
        if (this.value.verification !== 'verified' || !this.value.session)
            throw new ApiError(401);
        const revision = this.epoch;
        const controller = new AbortController();
        this.requests.add(controller);
        const cancel = () => controller.abort();
        init.signal?.addEventListener('abort', cancel, { once: true });
        if (init.signal?.aborted)
            controller.abort();
        const timeout = setTimeout(cancel, init.method === 'POST' ? 195000 : 15000);
        try {
            const raw = await this.raw(path, { ...init, signal: controller.signal, headers: { ...init.headers, ...(init.method === 'POST' ? { 'Content-Type': 'application/json', 'X-CSRF-Token': this.value.session.csrf_token } : {}) } });
            if (revision !== this.epoch || controller.signal.aborted)
                throw new DOMException('Respuesta anterior cancelada.', 'AbortError');
            return decode(raw);
        }
        catch (error) {
            if (revision === this.epoch && error instanceof ApiError && error.status === 401)
                this.invalidate();
            throw error;
        }
        finally {
            clearTimeout(timeout);
            this.requests.delete(controller);
            init.signal?.removeEventListener('abort', cancel);
        }
    };
}
