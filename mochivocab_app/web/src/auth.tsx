import type { Session, SupabaseClient } from '@supabase/supabase-js'
import { createContext, useContext, useEffect, useState, type ReactNode } from 'react'
import { Navigate, useLocation } from 'react-router-dom'
import { api, setApiToken } from './api'
import { Bear } from './mascot'
import { PolicyLinks } from './policies'
import { Button, Notice, ResourceState } from './ui'

type Config = { cloud: false } | { cloud: true; supabase_url: string; publishable_key: string }
const AuthContext = createContext<(() => Promise<void>) | null>(null)
export const useLogout = () => useContext(AuthContext)
export const useHostedAccount = () => useContext(AuthContext) !== null

export function AuthGate({ children }: { children: ReactNode }) {
  const [config, setConfig] = useState<Config>()
  const [client, setClient] = useState<SupabaseClient>()
  const [session, setSession] = useState<Session | null>()
  const [error, setError] = useState('')
  const [retry, setRetry] = useState(0)
  const location = useLocation()

  useEffect(() => {
    const request = new AbortController()
    let unsubscribe: (() => void) | undefined
    api<Config>('/config', { signal: request.signal }).then(async value => {
      if (request.signal.aborted) return
      setConfig(value)
      if (!value.cloud) { setApiToken(null); return }
      const { createClient } = await import('@supabase/supabase-js')
      if (request.signal.aborted) return
      const auth = createClient(value.supabase_url, value.publishable_key, { auth: { flowType: 'pkce' } })
      setClient(auth)
      const listener = auth.auth.onAuthStateChange((_event, current) => {
        setApiToken(current?.access_token ?? null)
        setSession(current)
      })
      unsubscribe = () => listener.data.subscription.unsubscribe()
    }).catch(reason => {
      if (!request.signal.aborted) setError(reason.message)
    })
    return () => { request.abort(); unsubscribe?.(); setApiToken(null) }
  }, [retry])

  if (!config || (config.cloud && session === undefined)) return <main className="page">
    <ResourceState error={error} retry={() => { setError(''); setRetry(value => value + 1) }} />
  </main>
  if (!config.cloud) return <>{children}</>

  if (!session) return <main className="login-page">
    <section className="login-card card">
      <Bear />
      <h1>Bánh Gấu</h1>
      <p>Tra từ Anh–Việt, lưu từ vào sổ tay và ôn qua năm mốc. Tài khoản Google giúp bạn đăng nhập để tiếp tục học trên các thiết bị.</p>
      <Button onClick={async () => {
        setError('')
        const result = await client?.auth.signInWithOAuth({
          provider: 'google', options: { redirectTo: `${window.location.origin}/auth/callback` },
        })
        if (result?.error) setError('Chưa mở được đăng nhập Google. Hãy thử lại.')
      }}>Đăng nhập bằng Google</Button>
      <Notice>{error}</Notice>
      <PolicyLinks />
    </section>
  </main>

  if (location.pathname === '/auth/callback') return <Navigate to="/" replace />
  async function logout() {
    const result = await client?.auth.signOut({ scope: 'local' })
    if (result?.error) throw result.error
  }
  return <AuthContext.Provider key={session.user.id} value={logout}>{children}</AuthContext.Provider>
}
