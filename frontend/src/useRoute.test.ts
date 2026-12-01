import { h, render } from 'preact'
import { act } from 'preact/test-utils'
import { afterEach, beforeEach, expect, it } from 'vitest'
import type { Route } from './routes'
import { useRoute } from './useRoute'

let host: HTMLDivElement
let latest: Route

function Probe () {
  latest = useRoute()
  return null
}

beforeEach(() => {
  host = document.createElement('div')
  document.body.append(host)
  globalThis.history.replaceState(null, '', '/')
})

afterEach(async () => {
  await act(() => render(null, host))
  host.remove()
})

it('canonicalizes difficulty order in the URL on mount', async () => {
  globalThis.history.replaceState(null, '', '/category/3/sessions/expert-novice')
  await act(() => render(h(Probe, {}), host))
  expect(latest).toEqual({
    name: 'session',
    categoryId: 3,
    difficulties: ['novice', 'expert']
  })
  expect(globalThis.location.pathname).toBe('/category/3/sessions/novice-expert')
})

it('updates on popstate', async () => {
  await act(() => render(h(Probe, {}), host))
  expect(latest).toEqual({ name: 'home' })

  await act(() => {
    globalThis.history.pushState(null, '', '/install')
    globalThis.dispatchEvent(new PopStateEvent('popstate'))
  })
  expect(latest).toEqual({ name: 'install' })
})
