import type { AdminSession } from '../types/auth'

export class AuthError extends Error {
  status: number
  constructor(status: number) {
    super(status === 429 ? 'Demasiados intentos. Espera un minuto antes de reintentar.'
      : status === 401 ? 'Credencial inválida o sesión expirada.'
      : status === 503 ? 'Autenticación no disponible. Revisa la configuración del servidor.'
      : 'No se pudo completar la solicitud de autenticación.')
    this.status = status
  }
}

async function request(path: string, init?: RequestInit) {
  let response: Response
  try {
    response = await fetch(`/api/v1/auth/${path}`, {
      ...init, credentials: 'same-origin', cache: 'no-store',
    })
  } catch (error) {
    if (init?.signal?.aborted) throw error
    throw new Error('Backend no disponible. Intenta de nuevo cuando esté conectado.', { cause: error })
  }
  if (!response.ok) throw new AuthError(response.status)
  return response
}

export async function getSession(signal?: AbortSignal): Promise<AdminSession> {
  return (await request('session', { signal })).json()
}

export async function login(secret: string, signal?: AbortSignal): Promise<AdminSession> {
  return (await request('login', {
    method: 'POST', signal, headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ secret }),
  })).json()
}

export async function logout(csrf: string, signal?: AbortSignal): Promise<void> {
  await request('logout', {
    method: 'POST', signal, headers: { 'Content-Type': 'application/json', 'X-CSRF-Token': csrf },
    body: '{}',
  })
}
