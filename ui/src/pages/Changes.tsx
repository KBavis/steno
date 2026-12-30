import { GitPullRequest } from 'lucide-react'
import type { MouseEvent } from 'react'
import type { PageProps } from '../App'
import type { Row } from '../api'
import { Badge, Empty, PageHeader } from '../parts/ui'
import { PHASES } from '../phases'

const jump = (e: MouseEvent, c: Row) => {
  e.preventDefault() // The # belongs to the pages.
  document.getElementById(`change-${c.id}`)?.scrollIntoView({ behavior: 'smooth', block: 'center' })
}

/** Every change, and how far it is. */
export function Changes({ state }: PageProps) {
  const all = state.lists.change ?? []
  const closed = (c: Row) => !PHASES.some((p) => p.name === c.phase)
  const groups: [string, Row[]][] = [
    ['Needs you', all.filter((c) => !closed(c) && c.needs_you)],
    ['In progress', all.filter((c) => !closed(c) && !c.needs_you)],
    ['Finished', all.filter(closed)],
  ]
  return (
    <>
      <PageHeader title="Changes">Where each change stands. To start one, ask Claude in plain words.</PageHeader>
      {!all.length && <Empty icon={GitPullRequest} title="No changes yet">Your first request shows up here, with each phase it has passed.</Empty>}
      {all.length > 0 && (
        <div className="card board" role="img" aria-label="Open changes by phase">
          {PHASES.map(({ name, icon: Icon, who }) => {
            const here = all.filter((c) => c.phase === name)
            return (
              <div key={name} className={here.length ? 'busy' : who === 'Later' ? 'later' : ''}>
                <span className="dot"><Icon size={18} /></span>
                <span>{name}</span>
                {here.slice(0, 4).map((c) => <a key={c.id} href={`#change-${c.id}`} onClick={(e) => jump(e, c)} title={String(c.title)} className={`badge ${c.needs_you ? 'warn' : 'accent'}`}>{c.id}</a>)}
                {here.length > 4 && <span className="small">+{here.length - 4}</span>}
              </div>
            )
          })}
        </div>
      )}
      {groups.map(([title, rows]) => rows.length > 0 && (
        <section key={title}>
          <h2 className="section">{title} <span className="count">{rows.length}</span></h2>
          <ul className="card rows">
            {rows.map((c) => <Change key={c.id} change={c} closed={closed(c)} />)}
          </ul>
        </section>
      ))}
    </>
  )
}

function Change({ change: c, closed }: { change: Row; closed: boolean }) {
  const at = PHASES.findIndex((p) => p.name === c.phase)
  return (
    <li className="change" id={`change-${c.id}`}>
      <div className="change-top">
        <span className="number">{c.id}</span>
        <strong>{c.title}</strong>
        {closed ? <Badge kind={c.phase === 'merged' ? 'ok' : ''}>{c.phase}</Badge> : <Badge kind={c.needs_you ? 'warn' : 'accent'}>{c.phase}</Badge>}
      </div>
      {c.needs_you && <p>{c.needs_you}</p>}
      {!closed && (
        <div className="track" role="img" aria-label={`Phase ${at + 1} of ${PHASES.length}`}>
          {PHASES.map((p, i) => <span key={p.name} title={p.name} className={i < at ? 'done' : i === at ? 'now' : ''} />)}
        </div>
      )}
    </li>
  )
}
