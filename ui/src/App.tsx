import { BookOpen, GitPullRequest, Library, ListTodo, Map, Monitor, Moon, Settings2, Sun, WifiOff, type LucideIcon } from 'lucide-react'
import { useCallback, useEffect, useRef, useState } from 'react'
import { api, type State } from './api'
import { Logo } from './parts/ui'
import { Changes } from './pages/Changes'
import { HowItWorks } from './pages/HowItWorks'
import { Knowledge } from './pages/Knowledge'
import { MapPage } from './pages/MapPage'
import { Settings } from './pages/Settings'
import { Setup } from './pages/Setup'
import { useSaved } from './saved'

/** What every page gets. To add a page: write it in pages/, and add one line to PAGES. */
export type PageProps = { state: State; update: (state: State) => void; editing: string; go: (where: string) => void }

const PAGES: Record<string, { label: string; icon: LucideIcon; page: (props: PageProps) => React.ReactNode }> = {
  setup: { label: 'Setup', icon: ListTodo, page: Setup },
  changes: { label: 'Changes', icon: GitPullRequest, page: Changes },
  map: { label: 'Map', icon: Map, page: MapPage },
  knowledge: { label: 'Knowledge', icon: Library, page: Knowledge },
  settings: { label: 'Settings', icon: Settings2, page: Settings },
  'how-it-works': { label: 'How it works', icon: BookOpen, page: HowItWorks },
}
const THEMES: [string, LucideIcon][] = [['light', Sun], ['dark', Moon], ['system', Monitor]]

function useHash() {
  const [hash, setHash] = useState(window.location.hash.slice(1))
  useEffect(() => {
    const read = () => setHash(window.location.hash.slice(1))
    window.addEventListener('hashchange', read)
    return () => window.removeEventListener('hashchange', read)
  }, [])
  return hash
}

export function App() {
  const [state, setState] = useState<State>()
  const [problem, setProblem] = useState('')
  const [theme, setTheme] = useSaved('theme', 'system')
  const newest = useRef(0)
  // '#setup/tickets' is the Setup page, changing the answer called 'tickets'.
  const [name, editing = ''] = useHash().split('/')
  const go = (where: string) => (window.location.hash = where)

  const update = useCallback((next: State) => {
    newest.current++
    setState(next)
    setProblem('')
  }, [])

  useEffect(() => {
    const refresh = async () => {
      const asked = newest.current
      try {
        const next = await api.state()
        if (asked !== newest.current) return // An answer was saved meanwhile, so this is older.
        setState((now) => (JSON.stringify(now) === JSON.stringify(next) ? now : next))
        setProblem('')
      } catch (e) {
        setProblem((e as Error).message)
      }
    }
    refresh()
    const timer = setInterval(refresh, 2000)
    return () => clearInterval(timer)
  }, [])

  useEffect(() => {
    const dark = window.matchMedia('(prefers-color-scheme: dark)')
    const apply = () => (document.documentElement.dataset.theme = theme === 'system' ? (dark.matches ? 'dark' : 'light') : theme)
    apply()
    dark.addEventListener('change', apply)
    return () => dark.removeEventListener('change', apply)
  }, [theme])

  const current = name in PAGES ? name : state?.turn === 'done' ? 'changes' : 'setup'
  const Page = PAGES[current].page
  const waiting = state?.lists.change?.filter((c) => c.needs_you).length ?? 0
  const badge: Record<string, number> = { setup: state?.questions_left ?? 0, changes: waiting }

  return (
    <div className="shell">
      <aside className="sidebar">
        <div className="brand">
          <Logo />
          <span>Steno</span>
        </div>
        <nav>
          {Object.entries(PAGES).map(([id, { label, icon: Icon }]) => (
            <a key={id} href={`#${id}`} aria-current={id === current ? 'page' : undefined}>
              <Icon size={16} />
              {label}
              {badge[id] > 0 && <span className="count">{badge[id]}</span>}
            </a>
          ))}
        </nav>
        <div className="theme" role="group" aria-label="Theme">
          {THEMES.map(([value, Icon]) => (
            <button key={value} aria-pressed={theme === value} aria-label={value} title={value} onClick={() => setTheme(value)}>
              <Icon size={14} />
            </button>
          ))}
        </div>
      </aside>
      <main>
        {problem && (
          <p className="alert" role="alert">
            <WifiOff size={16} /> {problem}
          </p>
        )}
        {state && <Page state={state} update={update} editing={editing} go={go} />}
      </main>
    </div>
  )
}
