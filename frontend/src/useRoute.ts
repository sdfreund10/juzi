import { useEffect, useState } from 'preact/hooks'
import { parsePath, pathFor, type Route } from './routes'

function readAndCanonicalizeRoute (): Route {
  const route = parsePath(globalThis.location.pathname)
  const canonical = pathFor(route)
  if (canonical !== globalThis.location.pathname) {
    globalThis.history.replaceState(null, '', canonical)
  }
  return route
}

export function useRoute (): Route {
  const [route, setRoute] = useState<Route>(readAndCanonicalizeRoute)

  useEffect(() => {
    function onPopState () {
      setRoute(readAndCanonicalizeRoute())
    }
    globalThis.addEventListener('popstate', onPopState)
    return () => globalThis.removeEventListener('popstate', onPopState)
  }, [])

  return route
}
