import { useEffect } from 'preact/hooks'
import { navigate } from './routes'

/** Mount-only redirect so screens don't sync navigation from prop/effect handlers. */
export function RedirectHome () {
  useEffect(() => {
    navigate({ name: 'home' }, { replace: true })
  }, [])
  return null
}
