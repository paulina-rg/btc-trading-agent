import { useCallback, useEffect, useRef, useState } from 'react'
import type { FormEvent } from 'react'
import { AuthError, getSession, login, logout } from '../../api/auth'
import type { AdminSession, SessionVerification } from '../../types/auth'

export function AuthPanel() {
  const [session, setSession] = useState<AdminSession | null>(null)
  const [verification, setVerification] = useState<SessionVerification>('checking')
  const [busy, setBusy] = useState(false)
  const [secret, setSecret] = useState('')
  const [visible, setVisible] = useState(false)
  const [message, setMessage] = useState('')
  const [health, setHealth] = useState('Consultando salud del backend…')
  const mounted = useRef(false)
  const generation = useRef(0)
  const pending = useRef<AbortController | null>(null)
  const mutation = useRef<AbortController | null>(null)

  const cancelVerification = useCallback(() => {
    generation.current += 1
    pending.current?.abort()
    pending.current = null
  }, [])

  const synchronize = useCallback(async () => {
    if (!mounted.current || pending.current || mutation.current) return
    const controller = new AbortController()
    pending.current = controller
    const revision = generation.current
    const isCurrent = () => mounted.current && generation.current === revision
      && pending.current === controller && !controller.signal.aborted
    setVerification('checking')
    try {
      const value = await getSession(controller.signal)
      if (isCurrent()) {
        setSession(value)
        setVerification('verified')
        setMessage('')
      }
    } catch (error) {
      if (isCurrent()) {
        if (error instanceof AuthError && error.status === 401) {
          setSession(null) // Clears the session-bound CSRF token as well.
          setVerification('signed-out')
          setMessage('No hay una sesión vigente. Inicia sesión de nuevo.')
        } else {
          setVerification('unavailable')
          setMessage('No se pudo verificar la sesión. El servidor no está disponible o rechazó la consulta; esto no confirma una revocación.')
        }
      }
    } finally {
      if (pending.current === controller) pending.current = null
    }
  }, [])

  useEffect(() => {
    mounted.current = true
    queueMicrotask(() => { void synchronize() })
    let inactive = document.visibilityState !== 'visible' || !document.hasFocus()
    const onLeave = () => { inactive = true }
    const onReturn = () => {
      if (document.visibilityState === 'visible' && inactive) {
        inactive = false // Focus and visibility describe one return, even after a fast response.
        // A check started before leaving cannot confirm validity on this return.
        if (pending.current) cancelVerification()
        void synchronize()
      }
    }
    const onVisibility = () => {
      if (document.visibilityState === 'hidden') onLeave()
      else onReturn()
    }
    window.addEventListener('focus', onReturn)
    window.addEventListener('blur', onLeave)
    document.addEventListener('visibilitychange', onVisibility)
    return () => {
      mounted.current = false
      cancelVerification()
      mutation.current?.abort()
      mutation.current = null
      window.removeEventListener('focus', onReturn)
      window.removeEventListener('blur', onLeave)
      document.removeEventListener('visibilitychange', onVisibility)
    }
  }, [cancelVerification, synchronize])

  useEffect(() => {
    if (!session) return
    const timer = window.setTimeout(() => {
      cancelVerification()
      setSession(null)
      setVerification('signed-out')
      setMessage('La sesión expiró. Inicia sesión de nuevo.')
    }, session.expires_in_seconds * 1000)
    return () => window.clearTimeout(timer)
  }, [session, cancelVerification])

  useEffect(() => {
    if (!session || verification !== 'verified') return
    const controller = new AbortController()
    fetch('/api/v1/health', { cache: 'no-store', signal: controller.signal }).then(async response => {
      const value = await response.json()
      if (!response.ok || value.status !== 'ok'
        || value.service !== 'btcusdt-ai-trading-agent') throw new Error()
      if (!controller.signal.aborted) setHealth(`Backend disponible · versión ${value.version}`)
    }).catch(() => {
      if (!controller.signal.aborted) setHealth('Backend no disponible.')
    })
    return () => controller.abort()
  }, [session, verification])

  async function submit(event: FormEvent) {
    event.preventDefault()
    if (!secret || mutation.current || verification === 'checking') return
    cancelVerification()
    const revision = generation.current
    const controller = new AbortController()
    mutation.current = controller
    const credential = secret
    setSecret('')
    setVisible(false)
    setBusy(true)
    setMessage('')
    try {
      const value = await login(credential, controller.signal)
      if (mounted.current && generation.current === revision) {
        setSession(value)
        setVerification('verified')
      }
    } catch (error) {
      if (mounted.current && generation.current === revision) {
        setMessage(error instanceof Error ? error.message : 'Acceso rechazado.')
      }
    } finally {
      if (mutation.current === controller) {
        mutation.current = null
        if (mounted.current) setBusy(false)
      }
    }
  }

  async function signOut() {
    if (!session || mutation.current) return
    cancelVerification() // Late checks cannot restore a logged-out session.
    const revision = generation.current
    const controller = new AbortController()
    mutation.current = controller
    setBusy(true)
    setMessage('')
    try {
      await logout(session.csrf_token, controller.signal)
      if (mounted.current && generation.current === revision) {
        setSession(null)
        setVerification('signed-out')
      }
    } catch (error) {
      if (mounted.current && generation.current === revision) {
        if (error instanceof AuthError && error.status === 401) {
          setSession(null)
          setVerification('signed-out')
          setMessage('La sesión ya no es válida. Inicia sesión de nuevo.')
        } else {
          setVerification('unavailable')
          setMessage('No se pudo confirmar el cierre de sesión. Comprueba la conexión y vuelve a verificar.')
        }
      }
    } finally {
      if (mutation.current === controller) {
        mutation.current = null
        if (mounted.current) setBusy(false)
      }
    }
  }

  return <section className="development-panel auth-panel" aria-labelledby="acceso">
    <div>
      <p className="eyebrow">Acceso administrativo local</p>
      <h2 id="acceso">{session
        ? verification === 'verified' ? 'Administrador autenticado' : 'Sesión sin verificar'
        : 'Iniciar sesión'}</h2>
      {session ? <>
        <p role="status">{verification === 'verified' ? health
          : verification === 'checking' ? 'Comprobando vigencia de la sesión…'
          : 'La sesión no está verificada. No se pudo confirmar su vigencia.'}</p>
        <p>Autenticación integrada. Riesgo, simulador y ciclo autónomo pendientes.
          La autorización financiera sigue pendiente.</p>
        <button disabled={busy} onClick={signOut}>{busy ? 'Procesando…' : 'Cerrar sesión'}</button>
      </> : <form onSubmit={submit}>
        <label htmlFor="admin-secret">Código de acceso administrativo</label>
        <input id="admin-secret" type={visible ? 'text' : 'password'} value={secret}
          onChange={event => setSecret(event.target.value)} required maxLength={128}
          autoComplete="current-password" disabled={busy || verification === 'checking'} />
        <label className="reveal"><input type="checkbox" checked={visible}
          onChange={event => setVisible(event.target.checked)} /> Mostrar código</label>
        <button disabled={busy || verification === 'checking' || !secret}>
          {busy || verification === 'checking' ? 'Consultando…' : 'Entrar'}</button>
      </form>}
      {verification === 'unavailable' && <button disabled={busy}
        onClick={() => void synchronize()}>Comprobar sesión</button>}
      {message && <p role="alert">{message}</p>}
    </div>
    <p className="development-note">Solo dinero virtual. El gateway LLM es privado y
      usa una credencial independiente, exclusivamente en el servidor.
      No hay controles de trading disponibles.</p>
  </section>
}
