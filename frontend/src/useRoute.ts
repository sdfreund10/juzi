import { useEffect, useState } from 'preact/hooks'
import { parsePath, pathFor, type Route } from './routes'

function readRoute (): Route {
  return parsePath(globalThis.location.pathname)
}

export function useRoute (): Route {
  const [route, setRoute] = useState<Route>(readRoute)

  useEffect(() => {
    function onPopState () {
      setRoute(readRoute())
    }
    globalThis.addEventListener('popstate', onPopState)
    return () => globalThis.removeEventListener('popstate', onPopState)
  }, [])

  useEffect(() => {
    const canonical = pathFor(route)
    if (canonical !== globalThis.location.pathname) {
      globalThis.history.replaceState(null, '', canonical)
    }
  }, [route])

  return route
}
