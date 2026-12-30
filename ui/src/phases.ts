import { Compass, Eye, FlaskConical, Gauge, Hammer, Hand, ListChecks, MessageSquare, Radio, Rocket, type LucideIcon } from 'lucide-react'

export type Phase = { name: string; icon: LucideIcon; what: string; proof: string; who: 'You' | 'Claude' | 'Script' | 'Second agent' | 'Later' }

export const PHASES: Phase[] = [
  { name: 'Request', icon: MessageSquare, who: 'You', what: 'You say what you want, in your own words.', proof: 'Your words, unedited' },
  { name: 'Understand', icon: Compass, who: 'Claude', what: 'Claude looks into it, finds earlier and open work like it, and asks what it can’t settle.', proof: 'What it found, where, and what it couldn’t see' },
  { name: 'Plan', icon: ListChecks, who: 'You', what: 'You press Yes before anything is built.', proof: 'The plan you agreed to' },
  { name: 'Build', icon: Hammer, who: 'Claude', what: 'Claude writes the change on its own branch.', proof: 'The commit, and why it touched each extra file' },
  { name: 'Test', icon: FlaskConical, who: 'Script', what: 'Every check runs, and a script looks for keys and personal data.', proof: 'The saved result of each check, on this exact commit' },
  { name: 'Review', icon: Eye, who: 'Second agent', what: 'A second agent looks for what’s wrong with it.', proof: 'What it tried and what it couldn’t test' },
  { name: 'Classify', icon: Gauge, who: 'Script', what: 'Written rules rate it low, medium or high.', proof: 'The rating, and every rule behind it' },
  { name: 'Hand over', icon: Hand, who: 'You', what: 'You merge it or send it back.', proof: 'Your decision and your reason' },
  { name: 'Release', icon: Rocket, who: 'Later', what: 'Not built yet.', proof: '' },
  { name: 'Monitor', icon: Radio, who: 'Later', what: 'Not built yet.', proof: '' },
]
