import { createContext, useCallback, useContext, useEffect, useState, type ReactNode } from 'react'
import { BookMarked, ChartNoAxesColumn, House, LibraryBig, LogOut, Moon, Settings2, Sun, Zap } from 'lucide-react'
import { Link, NavLink, Outlet, useLocation, useNavigate } from 'react-router-dom'
import { api, useResource, type Dashboard, type Preferences, type Session } from './api'
import { Bear } from './mascot'
import { useLogout } from './auth'

type AppData = {
  revision: number; refresh: () => void; dashboard: ReturnType<typeof useResource<Dashboard>>
  preferences: Preferences | null; settingsError: string; reloadSettings: () => void
  savePreferences: (value: Preferences) => Promise<void>
}
const AppContext = createContext<AppData | null>(null)
export function useApp(): AppData {
  const context = useContext(AppContext)
  if (!context) throw new Error('Missing application state')
  return context
}

export function AppProvider({ children }: { children: ReactNode }) {
  const [revision, setRevision] = useState(0)
  const refresh = useCallback(() => setRevision(value => value + 1), [])
  const dashboard = useResource<Dashboard>('/dashboard', revision)
  const [preferences, setPreferences] = useState<Preferences | null>(null)
  const [settingsError, setSettingsError] = useState('')
  const reloadSettings = useCallback(() => {
    setSettingsError('')
    api<Preferences>('/settings').then(setPreferences).catch(error => setSettingsError(error.message))
  }, [])
  useEffect(reloadSettings, [reloadSettings])
  useEffect(() => {
    const theme = preferences?.theme ?? (localStorage.getItem('banhgau-theme') === 'dark' ? 'dark' : 'light')
    document.documentElement.dataset.theme = theme
    localStorage.setItem('banhgau-theme', theme)
  }, [preferences?.theme])
  useEffect(() => {
    const next = dashboard.data?.next_at
    if (!next) return
    const delay = Math.min(86_400_000, Math.max(500, new Date(next.replace(' ', 'T')).getTime() - Date.now() + 500))
    const timer = window.setTimeout(refresh, delay)
    return () => window.clearTimeout(timer)
  }, [dashboard.data, refresh])
  useEffect(() => {
    window.addEventListener('focus', refresh)
    return () => window.removeEventListener('focus', refresh)
  }, [refresh])

  async function savePreferences(value: Preferences) {
    setPreferences(await api<Preferences>('/settings', { method: 'PUT', body: JSON.stringify(value) }))
  }

  return <AppContext.Provider value={{ revision, refresh, dashboard, preferences, settingsError, reloadSettings, savePreferences }}>{children}</AppContext.Provider>
}

export function useStartReview() {
  const navigate = useNavigate()
  const { refresh } = useApp()
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  async function start(stage: number | null = null) {
    if (busy) return
    setBusy(true)
    setError('')
    try {
      const session = await api<Session>('/reviews', { method: 'POST', body: JSON.stringify({ stage }) })
      navigate(`/on-tap/phien/${session.id}`)
    } catch (reason) {
      setError((reason as Error).message)
      refresh()
    } finally { setBusy(false) }
  }
  return { start, busy, error }
}

const navigation = [
  { to: '/', label: 'Trang chủ', Icon: House }, { to: '/tu-dien', label: 'Tra từ', Icon: LibraryBig },
  { to: '/so-tay', label: 'Sổ tay', Icon: BookMarked }, { to: '/on-tap', label: 'Ôn tập', Icon: Zap },
  { to: '/thong-ke', label: 'Thống kê', Icon: ChartNoAxesColumn },
]

export function Shell() {
  const { pathname } = useLocation()
  const { dashboard, preferences, savePreferences } = useApp()
  const logout = useLogout()
  const [changing, setChanging] = useState(false)
  const [error, setError] = useState('')
  const activeStudy = pathname.startsWith('/on-tap/phien/')
  const due = dashboard.data?.stats.words_due_today ?? 0
  async function toggleTheme() {
    if (!preferences || changing) return
    setChanging(true)
    setError('')
    try { await savePreferences({ ...preferences, theme: preferences.theme === 'dark' ? 'light' : 'dark' }) }
    catch (reason) { setError((reason as Error).message) }
    finally { setChanging(false) }
  }
  if (activeStudy) return <Outlet />
  return <>
    <a href="#main" className="skip-link">Đến nội dung</a>
    <header className="app-header"><div className="header-inner">
      <Link to="/" className="brand"><span className="brand-icon"><Bear mood="waiting" /></span><span>Bánh Gấu</span></Link>
      <nav className="navigation" aria-label="Điều hướng chính">
        {navigation.map(({ to, label, Icon }) => <NavLink key={to} to={to} end={to === '/'}>
          <span className="nav-icon"><Icon size={20} />{to === '/on-tap' && due > 0 && <i aria-label={`${due} từ đến hạn`}>{due > 99 ? '99+' : due}</i>}</span>
          <span>{label}</span>
        </NavLink>)}
      </nav>
      <div className="header-actions">
        <button className="icon-button" aria-label={preferences?.theme === 'dark' ? 'Bật giao diện sáng' : 'Bật giao diện tối'}
          onClick={toggleTheme} disabled={!preferences || changing}>{preferences?.theme === 'dark' ? <Sun size={20} /> : <Moon size={20} />}</button>
        <NavLink className="icon-button" to="/cai-dat" aria-label="Cài đặt"><Settings2 size={20} /></NavLink>
        {logout && <button className="icon-button" aria-label="Đăng xuất" onClick={() => {
          logout().catch(() => setError('Chưa đăng xuất được. Hãy thử lại.'))
        }}><LogOut size={20} /></button>}
      </div>
    </div></header>
    <main className="page" id="main" tabIndex={-1}>{error && <p className="notice notice--error" role="alert">{error}</p>}<Outlet /></main>
  </>
}
