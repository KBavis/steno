import { Boxes, FolderGit2, Settings2 } from 'lucide-react'
import type { PageProps } from '../App'
import { Empty, PageHeader } from '../parts/ui'

export function Settings({ state, go }: PageProps) {
  return (
    <>
      <PageHeader title="Settings">Your answers, and what Claude found. A changed answer keeps the old one with its dates.</PageHeader>
      {!state.answers.length && <Empty icon={Settings2} title="No answers yet">They show up here as you go through the setup.</Empty>}
      {state.answers.length > 0 && (
        <ul className="card rows">
          {state.answers.map((a) => (
            <li key={a.id} className="answer">
              <div>
                <h2>{a.ask}</h2>
                <p>{a.said}</p>
                <p className="small">Answered {a.on}</p>
              </div>
              <button className="btn" aria-label={`Change: ${a.ask}`} onClick={() => go(`setup/${a.id}`)}>Change</button>
            </li>
          ))}
        </ul>
      )}
      {state.systems.length > 0 && <h2 className="section"><Boxes size={16} /> Systems</h2>}
      <div className="systems">
        {state.systems.map((s) => (
          <section key={s.name} className="card system">
            <h3>{s.name}</h3>
            <p className="repos">{s.repos.map((r) => <span key={r} className="badge"><FolderGit2 size={13} /> {r}</span>)}</p>
            <dl>
              {Object.entries(s.found).map(([k, v]) => <div key={k}><dt>{k.replaceAll('-', ' ')}</dt><dd>{v}</dd></div>)}
            </dl>
          </section>
        ))}
      </div>
    </>
  )
}
