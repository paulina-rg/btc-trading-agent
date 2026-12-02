import { useSyncExternalStore } from 'react';
import { AppShell } from './app/AppShell';
import { AuthPanel } from './features/auth/AuthPanel';
import { AuthProvider } from './features/auth/AuthProvider';
import { useAuth } from './features/auth/context';
import './App.css';
function VerifiedApp() { const auth = useAuth(); const state = useSyncExternalStore(auth.subscribe, auth.getSnapshot); return state.verification === 'verified' && state.session ? <AppShell /> : <AuthPanel />; }
export default function App() { return <AuthProvider><VerifiedApp /></AuthProvider>; }
