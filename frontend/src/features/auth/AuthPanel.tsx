import { useState, useSyncExternalStore } from 'react';
import type { FormEvent } from 'react';
import { useAuth } from './context';
export function AuthPanel() {
    const auth = useAuth();
    const state = useSyncExternalStore(auth.subscribe, auth.getSnapshot);
    const [secret, setSecret] = useState('');
    const [visible, setVisible] = useState(false);
    function submit(event: FormEvent) { event.preventDefault(); const code = secret; setSecret(''); setVisible(false); void auth.login(code); }
    return <main className="login-page"><section className="login-card" aria-labelledby="login-title">
    <div className="brand-mark" aria-hidden="true">₿</div><p className="eyebrow">BTCUSDT · AI Trading Agent</p>
    <h1 id="login-title">Inteligencia local.<br />Control financiero.</h1><span className="badge gold">PAPER TRADING · DINERO VIRTUAL</span>
    <p className="muted">Acceso administrativo a tu agente de simulación.</p>
    <form onSubmit={submit}><label htmlFor="admin-secret">Código administrativo</label><input id="admin-secret" type={visible ? 'text' : 'password'} value={secret} onChange={e => setSecret(e.target.value)} autoComplete="current-password" required maxLength={128} disabled={state.busy || state.verification === 'checking'}/>
    <label className="reveal"><input type="checkbox" checked={visible} onChange={e => setVisible(e.target.checked)}/> Mostrar código</label>
    <button className="primary" disabled={!secret || state.busy || state.verification === 'checking'}>{state.busy ? 'Verificando…' : 'Iniciar sesión'}</button></form>
    {state.verification === 'checking' && <p role="status">Verificando sesión…</p>}
    {state.message && <p role="alert" className="notice">{state.message}</p>}
    {state.verification === 'unavailable' && <button onClick={() => void auth.verify()}>Comprobar sesión</button>}
    <p className="footnote">Ejecución local · BTCUSDT Spot · Sin apalancamiento.<br />Cerrar sesión no detiene el agente en el servidor.</p>
  </section><aside className="login-art" aria-hidden="true"><div className="orbit">₿</div><p>OBSERVAR / COMPRENDER / CONTROLAR</p></aside></main>;
}
