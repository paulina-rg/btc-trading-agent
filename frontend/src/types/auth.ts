export interface AdminSession {
    authenticated: true;
    role: 'admin';
    csrf_token: string;
    created_at: string;
    last_activity: string;
    absolute_expires_at: string;
    idle_timeout_seconds: number;
    expires_in_seconds: number;
}
export type SessionVerification = 'checking' | 'verified' | 'unavailable' | 'signed-out';
