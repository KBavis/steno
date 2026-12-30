import { ExternalLink, Library, Search } from 'lucide-react'
import { useState, type ReactNode } from 'react'
import type { PageProps } from '../App'
import type { Row } from '../api'
import { Badge, Empty, PageHeader, Table } from '../parts/ui'

const link = (r: Row) =>
  /^https?:/.test(String(r.link ?? '')) && (
    <a href={String(r.link)} target="_blank" rel="noreferrer" aria-label="Open"><ExternalLink size={15} /></a>
  )
const LISTS: { kind: string; title: string; heads: string[]; row: (r: Row) => ReactNode[] }[] = [
  { kind: 'project', title: 'Projects', heads: ['Project', 'Goal', 'Status', ''], row: (r) => [<strong>{r.name}</strong>, r.goal, r.status, link(r)] },
  { kind: 'area', title: 'Area map', heads: ['Area', 'Worst that could happen', 'Files', 'Checked by'], row: (r) => [<strong>{r.name}</strong>, r.worst, <code>{r.files}</code>, r.confirmed_by ? <Badge kind="ok">{r.confirmed_by}</Badge> : <Badge kind="warn">Not yet</Badge>] },
  { kind: 'incident', title: 'Incidents', heads: ['Incident', 'When', 'Cause', ''], row: (r) => [<strong>{r.title}</strong>, r.happened, r.cause, link(r)] },
  { kind: 'decision', title: 'Decisions', heads: ['Decision', 'Why', 'Project', ''], row: (r) => [<strong>{r.title}</strong>, r.why, r.project, link(r)] },
  { kind: 'ticket', title: 'Tickets', heads: ['', 'Ticket', 'Status', 'Project', ''], row: (r) => [<span className="number">{r.key}</span>, r.title, r.status, r.project, link(r)] },
  { kind: 'pull request', title: 'Pull requests', heads: ['', 'Pull request', 'State', 'Tickets', ''], row: (r) => [<span className="number">{r.number}</span>, r.title, r.state, r.tickets, link(r)] },
]

export function Knowledge({ state }: PageProps) {
  const some = LISTS.filter((l) => state.lists[l.kind]?.length)
  const [kind, setKind] = useState('')
  const [find, setFind] = useState('')
  const list = some.find((l) => l.kind === kind) ?? some[0]
  const all = (list && state.lists[list.kind]) ?? []
  const rows = all.filter((r) => find.toLowerCase().split(/\s+/).every((w) => Object.values(r).join(' ').toLowerCase().includes(w)))
  return (
    <>
      <PageHeader title="Knowledge">What Steno has on record, newest first. To add or correct something, ask Claude.</PageHeader>
      {!list ? (
        <Empty icon={Library} title="Nothing yet">It fills up during setup, and with every change.</Empty>
      ) : (
        <>
          <div className="tools">
            <div className="tabs">
              {some.map((l) => (
                <button key={l.kind} aria-pressed={l === list} onClick={() => setKind(l.kind)}>{l.title} <span>{state.lists[l.kind]!.length}</span></button>
              ))}
            </div>
            <label className="search"><Search size={15} /><input type="search" placeholder="Filter" aria-label="Filter" value={find} onChange={(e) => setFind(e.target.value)} /></label>
          </div>
          {rows.length ? <Table heads={list.heads} rows={rows.map(list.row)} /> : <p>Nothing matches “{find}”.</p>}
          {all.length >= 200 && <p className="small">Only the newest are shown. Ask Claude to search the rest.</p>}
        </>
      )}
    </>
  )
}
