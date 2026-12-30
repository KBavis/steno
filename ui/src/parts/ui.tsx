import type { LucideIcon } from 'lucide-react'
import type { ReactNode } from 'react'

/** Stacked layers, after Nicolas Steno's law of superposition. */
export function Logo({ size = 28 }: { size?: number }) {
  return (
    <svg width={size} height={size} viewBox="0 0 32 32" aria-hidden="true">
      <rect width="32" height="32" rx="8" fill="var(--accent)" />
      <path d="M7 11.5 16 7l9 4.5-9 4.5z" fill="white" />
      <path d="m7 16 9 4.5 9-4.5" fill="none" stroke="white" strokeOpacity=".75" strokeWidth="2" strokeLinejoin="round" />
      <path d="m7 20.5 9 4.5 9-4.5" fill="none" stroke="white" strokeOpacity=".5" strokeWidth="2" strokeLinejoin="round" />
    </svg>
  )
}

export function PageHeader({ title, children }: { title: string; children?: ReactNode }) {
  return (
    <header className="page-header">
      <h1>{title}</h1>
      {children && <p>{children}</p>}
    </header>
  )
}

export function Empty({ icon: Icon, title, children }: { icon: LucideIcon; title: string; children?: ReactNode }) {
  return (
    <div className="card empty">
      <div className="empty-icon">
        <Icon size={22} />
      </div>
      <h2>{title}</h2>
      {children && <p>{children}</p>}
    </div>
  )
}

export function Badge({ kind = '', children }: { kind?: 'ok' | 'warn' | 'accent' | ''; children: ReactNode }) {
  return <span className={`badge ${kind}`}>{children}</span>
}

export function Table({ heads, rows }: { heads: string[]; rows: ReactNode[][] }) {
  return (
    <div className="card scroll">
      <table>
        <thead>
          <tr>
            {heads.map((h, i) => (
              <th key={i} scope="col">
                {h}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((row, i) => (
            <tr key={i}>
              {row.map((cell, j) => (
                <td key={j}>{cell}</td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}
