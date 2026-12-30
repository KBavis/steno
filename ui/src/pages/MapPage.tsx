import { Map } from 'lucide-react'
import type { PageProps } from '../App'
import { SystemMap } from '../parts/SystemMap'
import { Empty, PageHeader } from '../parts/ui'

export function MapPage({ state }: PageProps) {
  return (
    <>
      <PageHeader title="Map">Your repositories, what they call, and the areas that need care. Pick an area to see what could go wrong there.</PageHeader>
      {state.systems.length ? <SystemMap state={state} /> : <Empty icon={Map} title="Nothing to draw yet">Claude fills this in when it reads your repositories during setup.</Empty>}
    </>
  )
}
