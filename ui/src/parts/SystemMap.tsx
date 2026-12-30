import { Cloud, FolderGit2, TriangleAlert } from 'lucide-react'
import { useState } from 'react'
import type { Row, State } from '../api'
import { Badge } from './ui'

type Node = { id: string; name: string; system: string; areas: Row[]; column: number; x: number; y: number; height: number }

const WIDTH = 210, GAP = 120, TOP = 62, LINE = 34
const short = (repo: string) => repo.trim().replace(/\/+$/, '').split('/').at(-1)!.replace(/\.git$/, '').toLowerCase()

/** Places each repository to the right of whatever calls it. Small enough to do without a drawing library. */
function layout(state: State) {
  const nodes: Record<string, Node> = {}
  const add = (name: string, system: string) => (nodes[short(name)] ??= { id: short(name), name: name.split('/').at(-1)!, system, areas: [], column: 0, x: 0, y: 0, height: 0 })
  state.systems.forEach((s) => s.repos.forEach((r) => add(r, s.name)))
  const lines = state.systems.flatMap((s) => s.connections).filter((c) => short(c.from) !== short(c.to))
  lines.forEach((c) => add(c.to, ''))

  const elsewhere: Row[] = []
  for (const area of state.lists.area ?? []) {
    const homes = new Set(String(area.files ?? '').split('; ').map((f) => short(f.split(': ')[0])).filter((id) => nodes[id]))
    homes.forEach((id) => nodes[id].areas.push(area))
    if (!homes.size) elsewhere.push(area)
  }

  const all = Object.values(nodes)
  for (let round = 0; round < all.length; round++) // Two that call each other stop moving when the rounds run out.
    for (const c of lines) {
      const [from, to] = [nodes[short(c.from)], nodes[short(c.to)]]
      if (from && to.column <= from.column && from.column < Math.min(all.length - 1, 4)) to.column = from.column + 1
    }
  const used = [...new Set(all.map((n) => n.column))].sort((a, b) => a - b)
  const columns = used.map((c) => all.filter((n) => n.column === c))
  columns.forEach((column, i) => {
    let y = 0
    for (const n of column) {
      n.x = i * (WIDTH + GAP)
      n.y = y
      n.height = TOP + (n.areas.length ? n.areas.length * LINE + 8 : 0)
      y += n.height + 28
    }
  })
  const height = Math.max(...all.map((n) => n.y + n.height))
  columns.forEach((column) => {
    const spare = (height - (column.at(-1)!.y + column.at(-1)!.height)) / 2
    column.forEach((n) => (n.y += spare))
  })
  return { all, nodes, lines, elsewhere, height, width: columns.length * (WIDTH + GAP) - GAP }
}

export function SystemMap({ state }: { state: State }) {
  const [chosen, setChosen] = useState('')
  const { all, nodes, lines, elsewhere, height, width } = layout(state)
  const area = state.lists.area?.find((a) => a.name === chosen)
  const incidents = (a: Row) => (state.lists.incident ?? []).filter((i) => i.area === a.name)

  const chip = (a: Row) => (
    <button key={a.name} type="button" className={`area ${a.confirmed_by ? '' : 'unchecked'}`} aria-pressed={a.name === chosen} onClick={() => setChosen(a.name === chosen ? '' : String(a.name))}>
      <span className="mark" />
      <span>{a.name}</span>
      {incidents(a).length > 0 && <TriangleAlert size={14} aria-label="Had an incident" />}
    </button>
  )

  return (
    <figure className="card map">
      <div className="scroll">
        <div className="canvas" style={{ width, height }}>
          <svg width={width} height={height} aria-hidden="true">
            <defs>
              <marker id="arrow" viewBox="0 0 8 8" refX="7" refY="4" markerWidth="7" markerHeight="7" orient="auto"><path d="M0 0 8 4 0 8z" /></marker>
            </defs>
            {lines.map((c, i) => {
              const [a, b] = [nodes[short(c.from)], nodes[short(c.to)]]
              const back = b.x <= a.x
              const [x1, x2] = back ? [a.x, b.x + (b.x < a.x ? WIDTH : 0)] : [a.x + WIDTH, b.x]
              const [y1, y2] = [a.y + 30 + (back ? 12 : 0), b.y + 30 + (back ? 12 : 0)]
              const bend = back ? -50 : GAP / 2
              return <path key={i} d={`M${x1} ${y1}C${x1 + bend} ${y1} ${x2 - (back && b.x === a.x ? -bend : bend)} ${y2} ${x2} ${y2}`} markerEnd="url(#arrow)" />
            })}
          </svg>
          {lines.map((c, i) => {
            const [a, b] = [nodes[short(c.from)], nodes[short(c.to)]]
            if (b.x - a.x !== WIDTH + GAP) return null // The label only fits between neighbors. The list below has them all.
            return <span key={i} className="line-name" title={c.what} style={{ left: a.x + WIDTH + 12, width: GAP - 24, top: (a.y + b.y) / 2 + 30 }}><span>{c.what}</span></span>
          })}
          {all.map((n) => (
            <div key={n.id} className={`node ${n.system ? '' : 'outside'}`} style={{ left: n.x, top: n.y, width: WIDTH, height: n.height }}>
              <div className="node-top">
                {n.system ? <FolderGit2 size={18} /> : <Cloud size={18} />}
                <div><strong>{n.name}</strong><span>{n.system || 'Outside service'}</span></div>
              </div>
              {n.areas.map(chip)}
            </div>
          ))}
        </div>
      </div>
      {elsewhere.length > 0 && <div className="elsewhere"><span className="small">Areas in other places</span>{elsewhere.map(chip)}</div>}
      {area && (
        <div className="area-details" aria-live="polite">
          <h3>{area.name} {area.confirmed_by ? <Badge kind="ok">Checked by {area.confirmed_by}</Badge> : <Badge kind="warn">Not checked yet</Badge>}</h3>
          <dl>
            <dt>Worst that could happen</dt><dd>{area.worst || 'Not known yet'}</dd>
            {area.relied_on_by && <><dt>Relied on by</dt><dd>{area.relied_on_by}</dd></>}
            <dt>Files</dt><dd><code>{area.files || 'None named'}</code></dd>
            {incidents(area).map((i) => <div key={i.title} className="pair"><dt>Incident</dt><dd>{i.title}{i.happened ? `, ${i.happened}` : ''}</dd></div>)}
          </dl>
        </div>
      )}
      <figcaption>
        {(state.lists.area ?? []).length > 0 && <><span><i className="mark" /> Area you checked</span><span><i className="mark open" /> Not checked yet</span><span><TriangleAlert size={13} /> Had an incident</span></>}
        <details>
          <summary>As a list</summary>
          <ul>{lines.length ? lines.map((c, i) => <li key={i}>{c.from} calls {c.to}: {c.what}</li>) : <li>No connections saved yet.</li>}</ul>
        </details>
      </figcaption>
    </figure>
  )
}
