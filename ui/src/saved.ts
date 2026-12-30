import { useState } from 'react'

/** Something remembered in this browser, such as the person's name or the theme. */
export function useSaved(key: string, first: string): [string, (value: string) => void] {
  const [value, setValue] = useState(() => {
    try {
      return localStorage.getItem(`steno-${key}`) ?? first
    } catch {
      return first
    }
  })
  return [
    value,
    (next) => {
      setValue(next)
      try {
        localStorage.setItem(`steno-${key}`, next)
      } catch {
        // Private windows may refuse. It then lasts as long as the page.
      }
    },
  ]
}
