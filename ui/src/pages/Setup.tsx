import { ArrowLeft, ArrowRight, Check, CircleCheck, CirclePause, LoaderCircle, Lock, Sparkles } from 'lucide-react'
import { useState, type FormEvent } from 'react'
import { api, type Question, type State } from '../api'
import type { PageProps } from '../App'
import { SystemMap } from '../parts/SystemMap'
import { Text } from '../parts/Text'
import { ICONS } from '../icons'
import { useSaved } from '../saved'

export function Setup({ state, update, editing, go }: PageProps) {
  const changing = state.answers.find((a) => a.id === editing)?.question
  const question = changing ?? state.question
  return (
    <div className="setup">
      {!changing && <Progress state={state} />}
      {question && (changing || state.turn === 'person') ? (
        // A new question or a new draft starts with an empty form.
        <Ask key={`${question.id} ${changing ? 'change' : state.suggestion?.text}`} {...{ question, state, update, go }} changing={!!changing} />
      ) : (
        <Waiting state={state} go={go} />
      )}
    </div>
  )
}

function Progress({ state }: { state: State }) {
  return (
    <ol className="progress" aria-label="Setup steps">
      {state.steps.map((s) => (
        <li key={s.title} className={s.state} aria-current={s.state === 'now' ? 'step' : undefined}>
          <span className="bar">
            <span style={{ width: `${(100 * (s.of - s.left)) / s.of}%` }} />
          </span>
          <span className="step-name">
            {s.state === 'done' && <Check size={13} strokeWidth={3} />}
            {s.title}
          </span>
        </li>
      ))}
    </ol>
  )
}

function Waiting({ state, go }: { state: State; go: (where: string) => void }) {
  if (state.stopped)
    return (
      <section className="card notice">
        <CirclePause size={28} />
        <h1>Setup is paused</h1>
        <p>Claude may not read this organization’s information yet, so nothing gets connected. Change that answer when it’s settled.</p>
        <button className="btn" onClick={() => go('setup/may-read')}>Change the answer</button>
      </section>
    )
  if (state.turn === 'done')
    return (
      <section className="card notice">
        <CircleCheck size={28} className="good" />
        <h1>Setup is done</h1>
        <p>Ask Claude for a change in plain words to get started. You can change any answer later.</p>
        <button className="btn" onClick={() => go('settings')}>See your answers</button>
      </section>
    )
  return (
    <section className="card notice">
      <LoaderCircle size={28} className="spin" />
      <h1>{state.correction ? 'Claude is correcting this' : state.question?.kind === 'find' ? 'Claude is reading everything' : 'Claude is preparing the next step'}</h1>
      {state.correction && <blockquote>{state.correction}</blockquote>}
      <p>This page updates by itself. If nothing happens for a while, check that Claude is still working in your terminal.</p>
    </section>
  )
}

const lower = (s: string) => s.charAt(0).toLowerCase() + s.slice(1)

type AskProps = Pick<PageProps, 'state' | 'update' | 'go'> & { question: Question; changing: boolean }

function Ask({ question: q, state, update, go, changing }: AskProps) {
  const suggestion = changing ? null : state.suggestion
  const before = changing ? q.current_answer : q.earlier_answer
  const options = q.options?.length ? [...q.options, { value: 'other', label: 'Something else', needs_text: 'What it is' }] : []
  const draft = !options.length && suggestion // Claude wrote something, and the person checks it.
  const [name, setName] = useSaved('name', '')
  const [askName, setAskName] = useState(!name)
  const [picked, setPicked] = useState<string[]>((before?.choices ?? suggestion?.choices ?? []).filter((c) => c !== 'unknown'))
  const [text, setText] = useState(before?.text ?? '')
  const [open, setOpen] = useState(!options.length && !draft)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  const needs = options.filter((o) => picked.includes(o.value) && o.needs_text).map((o) => o.needs_text)
  const label = needs.join('. ') || (options.length ? 'Note' : draft ? 'What’s wrong or missing?' : 'Your answer')
  const last = state.answers.filter((a) => state.steps.length && a.id !== q.id).at(-1)

  const pick = (value: string) => {
    setError('')
    setPicked(q.kind !== 'many' ? [value] : picked.includes(value) ? picked.filter((p) => p !== value) : [...picked, value])
  }

  async function send(how: 'answer' | 'correct', choices: string[], words: string) {
    if (!name.trim()) {
      setAskName(true)
      setError('Add your name first, so it’s clear who decided.')
      return
    }
    setBusy(true)
    try {
      update(await api[how]({ id: q.id, choices, text: words, by: name.trim() }))
      setAskName(false)
      if (changing) go('settings')
    } catch (e) {
      setError((e as Error).message)
    }
    setBusy(false)
  }
  const next = () => {
    if (options.length && !picked.length) return setError(q.kind === 'many' ? 'Pick at least one first.' : 'Pick an answer first.')
    if ((needs.length || !options.length) && !text.trim()) return setError(needs.length ? `Add this first: ${lower(needs.join('. '))}.` : 'Write your answer first, or say you don’t know.')
    return send('answer', picked, text)
  }
  const submit = (e?: FormEvent) => {
    e?.preventDefault()
    if (draft) return open && !text.trim() ? setError('Say what’s wrong or missing first.') : send(open ? 'correct' : 'answer', [], open ? text : 'Confirmed')
    return next()
  }

  return (
    <form className="ask" onSubmit={submit} onKeyDown={(e) => e.key === 'Enter' && (e.metaKey || e.ctrlKey) && submit(e)}>
      <h1 id="ask">{q.ask}</h1>
      <p className="why">This decides {lower(q.decides)}.</p>

      {q.always && (
        <p className="always">
          <Lock size={14} /> Always off limits: {q.always.join(', ')}
        </p>
      )}
      {(q.id === 'picture' || q.id === 'business') && state.systems.length > 0 && <SystemMap state={state} />}
      {suggestion && (
        <section className={draft ? 'card draft' : 'hint'}>
          <h2>
            <Sparkles size={15} /> {draft ? 'Claude’s draft' : 'Claude suggests'}
          </h2>
          <Text>{suggestion.text}</Text>
        </section>
      )}

      {options.length > 0 && (
        <div className="options" role={q.kind === 'many' ? 'group' : 'radiogroup'} aria-labelledby="ask">
          {q.kind === 'many' && <p className="small">Pick all that fit.</p>}
          {options.map((o) => (
            <label key={o.value} className="option">
              <input type={q.kind === 'many' ? 'checkbox' : 'radio'} name="choice" value={o.value} checked={picked.includes(o.value)} onChange={() => pick(o.value)} />
              <Icon of={o.value} />
              <span>{o.label}</span>
              {suggestion?.choices.includes(o.value) && <span className="badge accent">Suggested</span>}
            </label>
          ))}
        </div>
      )}

      {open || needs.length > 0 || (text && !draft) ? (
        <label className="field">
          <span>{label}</span>
          <textarea value={text} rows={options.length ? 2 : 4} autoFocus={open} onChange={(e) => { setText(e.target.value); setError('') }} />
        </label>
      ) : (
        !draft && (
          <button type="button" className="link" onClick={() => setOpen(true)}>
            Add a note
          </button>
        )
      )}

      {askName && (
        <label className="field name">
          <span>Your name, saved with each answer</span>
          <input type="text" id="who" value={name} autoComplete="name" onChange={(e) => { setName(e.target.value); setError('') }} />
        </label>
      )}
      {error && <p className="error" role="alert">{error}</p>}

      <footer>
        {changing ? (
          <button type="button" className="btn ghost" onClick={() => go('settings')}>Cancel</button>
        ) : (
          last && (
            <button type="button" className="btn ghost" onClick={() => go(`setup/${last.id}`)}>
              <ArrowLeft size={16} /> Last answer
            </button>
          )
        )}
        <span className="space" />
        {draft ? (
          <button type="button" className="btn" onClick={() => setOpen(!open)}>{open ? 'Never mind' : 'Something’s wrong'}</button>
        ) : (
          <button type="button" className="btn ghost" disabled={busy} onClick={() => send('answer', ['unknown'], '')}>I don’t know</button>
        )}
        <button className="btn primary" disabled={busy}>
          {changing ? 'Save' : !draft ? 'Next' : open ? 'Send to Claude' : 'Looks right'}
          {!changing && (draft && !open ? <Check size={16} /> : <ArrowRight size={16} />)}
        </button>
      </footer>
      {!askName && (
        <p className="small who">
          Answering as {name}. <button type="button" className="link" onClick={() => setAskName(true)}>Change</button>
        </p>
      )}
    </form>
  )
}

function Icon({ of }: { of: string }) {
  const Shape = ICONS[of]
  return Shape ? <Shape size={18} className="option-icon" /> : null
}
