import { createContext, useContext } from 'react';
import { SessionManager } from './session';
export const AuthContext = createContext<SessionManager | null>(null);
export function useAuth() { const auth = useContext(AuthContext); if (!auth)
    throw new Error('Falta proveedor de autenticación.'); return auth; }
