/** What the page gets from page.py, and the two things it can send. */

export type Option = { value: string; label: string; needs_text?: string; each?: string; link?: string; link_help?: string }
export type Saved = { choices: string[]; text: string; by: string; on: string }
export type Question = {
  id: string
  ask: string
  decides: string
  kind: 'one' | 'many' | 'draft' | 'find' | 'step'
  options?: Option[]
  always?: string[]
  current_answer?: Saved
  earlier_answer?: Saved
}
export type Step = { title: string; state: 'done' | 'now' | 'left'; of: number; left: number }
export type Answer = { id: string; ask: string; said: string; by: string; on: string; question: Question }
export type Row = Record<string, string | number | null | undefined>
export type State = {
  steps: Step[]
  questions_left: number
  gaps: number
  turn: 'claude' | 'person' | 'done'
  stopped: boolean
  question: Question | null
  suggestion: { text: string; choices: string[] } | null
  correction: string | null
  answers: Answer[]
  systems: { name: string; repos: string[]; found: Record<string, string>; connections: { from: string; to: string; what: string }[] }[]
  lists: Record<string, Row[] | undefined>
}
export type Reply = { id: string; choices?: string[]; text: string }

// The key comes after the # in the link. It moves into this tab's own storage, so the # is free for the pages.
const given = window.location.hash.slice(1)
if (given.length > 20 && !given.includes('/')) {
  sessionStorage.setItem('steno-key', given)
  history.replaceState(null, '', window.location.pathname)
}

async function call(path: string, body?: Reply): Promise<State> {
  let got: Response
  try {
    got = await fetch(`/api/${path}`, {
      method: body ? 'POST' : 'GET',
      headers: { 'X-Steno-Key': sessionStorage.getItem('steno-key') ?? '' },
      body: body && JSON.stringify(body),
    })
  } catch {
    throw Error("Steno isn't running any more. Type 'steno page' in a terminal, or ask Claude to open the page again.")
  }
  const said = await got.json()
  if (!got.ok) throw Error(said.error)
  return said
}

export const api = {
  state: () => call('state'),
  answer: (reply: Reply) => call('answer', reply),
  correct: (reply: Reply) => call('correct', reply),
}
