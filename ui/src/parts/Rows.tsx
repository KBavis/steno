import { Plus, X } from 'lucide-react'
import { useRef, useState, type ClipboardEvent, type KeyboardEvent } from 'react'

/** Links split at commas, new lines, and wherever another link starts. Spaces alone don't split, since a folder can have them. */
export const split = (text: string) =>
  text.split(/[\n,;]+|\s+(?=https?:\/\/|git@|ssh:\/\/)/).map((t) => t.trim()).filter(Boolean)

/** One field for each item, saved as one text with commas between them. */
export function Rows({ label, example, text, onChange }: { label: string; example: string; text: string; onChange: (text: string) => void }) {
  const [rows, setRows] = useState(() => [...split(text), ''].slice(0, Math.max(split(text).length, 1)))
  const list = useRef<HTMLDivElement>(null)

  const save = (next: string[], focus?: number) => {
    setRows(next.length ? next : [''])
    onChange([...new Set(next.map((r) => r.trim()).filter(Boolean))].join(', '))
    if (focus !== undefined) requestAnimationFrame(() => list.current?.querySelectorAll('input')[focus]?.focus())
  }
  const paste = (e: ClipboardEvent<HTMLInputElement>, i: number) => {
    const items = split(e.clipboardData.getData('text'))
    if (items.length < 2) return // One item is pasted as usual.
    e.preventDefault()
    const before = rows[i].trim() ? [rows[i]] : []
    save([...rows.slice(0, i), ...before, ...items, ...rows.slice(i + 1)], i + before.length + items.length - 1)
  }
  const key = (e: KeyboardEvent, i: number) => {
    if (e.key === 'Enter' && !e.metaKey && !e.ctrlKey) {
      e.preventDefault() // Goes to the next row, not to the next question.
      if (rows[i].trim()) save([...rows.slice(0, i + 1), '', ...rows.slice(i + 1)], i + 1)
    } else if (e.key === 'Backspace' && !rows[i] && rows.length > 1) {
      e.preventDefault()
      save(rows.filter((_, j) => j !== i), Math.max(i - 1, 0))
    }
  }

  return (
    <div className="field" role="group" aria-label={label} ref={list}>
      <span>{label}</span>
      {rows.map((row, i) => (
        <div key={i} className="row">
          <input type="text" value={row} placeholder={i ? '' : example} aria-label={`${i + 1} of ${rows.length}`} spellCheck={false} autoCapitalize="off"
            onChange={(e) => save(rows.map((r, j) => (j === i ? e.target.value : r)))} onPaste={(e) => paste(e, i)} onKeyDown={(e) => key(e, i)} />
          {(rows.length > 1 || row) && (
            <button type="button" className="remove" aria-label={`Remove ${row || 'empty row'}`} title="Remove" onClick={() => save(rows.filter((_, j) => j !== i))}>
              <X size={16} />
            </button>
          )}
        </div>
      ))}
      <button type="button" className="link add" onClick={() => save([...rows, ''], rows.length)}>
        <Plus size={15} /> Add another
      </button>
    </div>
  )
}
