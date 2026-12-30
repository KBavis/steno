import { RotateCcw } from 'lucide-react'
import { useState } from 'react'
import { PageHeader } from '../parts/ui'
import { PHASES } from '../phases'

export function HowItWorks() {
  const [open, setOpen] = useState(0)
  const phase = PHASES[open]
  return (
    <>
      <PageHeader title="How a change goes through Steno">Each phase saves its proof before the next one can start. Pick one to see what it does.</PageHeader>
      <div className="card flow">
        <ol>
          {PHASES.map(({ name, icon: Icon, who }, i) => (
            <li key={name}>
              <button aria-pressed={i === open} className={who === 'You' ? 'you' : who === 'Later' ? 'later' : ''} onClick={() => setOpen(i)}>
                <span className="dot"><Icon size={18} /></span>
                {name}
              </button>
            </li>
          ))}
        </ol>
        <div className="phase">
          <h2>{open + 1}. {phase.name}</h2>
          <p>{phase.what}</p>
          {phase.who !== 'Later' && (
            <dl>
              <dt>Done by</dt><dd>{phase.who}</dd>
              <dt>Saved as proof</dt><dd>{phase.proof}</dd>
            </dl>
          )}
        </div>
      </div>
      <p className="small flow-key"><span className="dot small-dot you" /> Needs you <span className="gap" /> <RotateCcw size={13} /> A failed test or review goes back to Build</p>
    </>
  )
}
