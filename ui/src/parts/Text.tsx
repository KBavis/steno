import type { ReactNode } from 'react'

/** The small part of Markdown that Claude's drafts use. It makes elements, never HTML, so a draft can't add code. */
function words(text: string): ReactNode[] {
  return text.split(/(\*\*[^*]+\*\*|`[^`]+`|\[[^\]]+\]\(https?:\/\/[^\s)]+\)|https?:\/\/[^\s),]+)/).map((part, i) => {
    if (part.startsWith('**') && part.length > 4) return <strong key={i}>{part.slice(2, -2)}</strong>
    if (part.startsWith('`') && part.length > 2) return <code key={i}>{part.slice(1, -1)}</code>
    const link = part.match(/^\[([^\]]+)\]\((.+)\)$/) ?? (/^https?:/.test(part) ? [part, part, part] : null)
    if (link)
      return (
        <a key={i} href={link[2]} target="_blank" rel="noreferrer">
          {link[1]}
        </a>
      )
    return part
  })
}

const cells = (line: string) => line.trim().replace(/^\||\|$/g, '').split('|').map((c) => c.trim())

export function Text({ children }: { children: string }) {
  const lines = children.split('\n')
  const out: ReactNode[] = []
  for (let i = 0; i < lines.length; ) {
    const start = i
    const take = (test: RegExp) => {
      while (i < lines.length && test.test(lines[i])) i++
      return lines.slice(start, i)
    }
    if (!lines[i].trim()) i++
    else if (/^\s*\|/.test(lines[i])) {
      const [head, ...rest] = take(/^\s*\|/).filter((l) => !/^[\s|:-]+$/.test(l)).map(cells)
      out.push(
        <div key={start} className="scroll">
          <table>
            <thead><tr>{(head ?? []).map((c, j) => <th key={j}>{words(c)}</th>)}</tr></thead>
            <tbody>{rest.map((r, k) => <tr key={k}>{r.map((c, j) => <td key={j}>{words(c)}</td>)}</tr>)}</tbody>
          </table>
        </div>,
      )
    } else if (/^\s*[-*] /.test(lines[i])) out.push(<ul key={start}>{take(/^\s*[-*] /).map((l, j) => <li key={j}>{words(l.replace(/^\s*[-*] /, ''))}</li>)}</ul>)
    else if (/^\s*\d+[.)] /.test(lines[i])) out.push(<ol key={start}>{take(/^\s*\d+[.)] /).map((l, j) => <li key={j}>{words(l.replace(/^\s*\d+[.)] /, ''))}</li>)}</ol>)
    else if (/^#+ /.test(lines[i])) out.push(<h3 key={start}>{words(lines[i++].replace(/^#+ /, ''))}</h3>)
    else out.push(<p key={start}>{words(lines[i++])}</p>)
  }
  return <div className="text">{out}</div>
}
