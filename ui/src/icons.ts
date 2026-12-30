import { Ban, Boxes, Brain, Building2, Cloud, Database, FileText, FolderGit2, GitBranch, Globe, Hash, Laptop, Layers, ListFilter, MessagesSquare, Pencil, Scale, ShieldCheck, SquareKanban, Tag, type LucideIcon } from 'lucide-react'

/** A picture for each answer in questions.json, by its value. One without a picture shows only its words. */
export const ICONS: Record<string, LucideIcon> = {
  anywhere: Globe, 'own-computer': Laptop, some: ListFilter, no: Ban, 'nothing-else': ShieldCheck, 'check-first': Building2,
  github: FolderGit2, bitbucket: FolderGit2, folder: Laptop, aws: Cloud, fizzy: SquareKanban, files: FileText, 'development-database': Database,
  steno: Layers, hash: Hash, letters: Tag, 'branch-number': GitBranch, group: Boxes, channels: MessagesSquare, regulator: Scale, contracts: FileText,
  soc2: ShieldCheck, privacy: ShieldCheck, written: FileText, memory: Brain, nothing: Ban, none: Ban, off: Ban, nowhere: Ban, other: Pencil,
}
