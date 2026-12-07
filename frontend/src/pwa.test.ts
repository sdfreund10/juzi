import { afterEach, describe, expect, it, vi } from 'vitest'
import swSource from '../public/sw.js?raw'
import { registerServiceWorker } from './registerServiceWorker'

type FetchEventStub = {
  request: { method: string, url: string, mode?: string }
  respondWith: ReturnType<typeof vi.fn>
}

let swRunId = 0

async function loadServiceWorker (fetchImpl: (request: unknown) => Promise<Response>) {
  const listeners = new Map<string, (event: FetchEventStub) => void>()
  const store = new Map<string, Response>()
  const cache = {
    addAll: vi.fn(async () => {}),
    match: vi.fn(async (key: string | { url: string }) => {
      const k = typeof key === 'string' ? key : key.url
      return store.get(k)
    }),
    put: vi.fn(async (key: string | { url: string }, value: Response) => {
      const k = typeof key === 'string' ? key : key.url
      store.set(k, value)
    })
  }
  const caches = {
    open: vi.fn(async () => cache),
    keys: vi.fn(async () => []),
    delete: vi.fn(async () => true),
    match: vi.fn(async (key: string | { url: string }) => cache.match(key))
  }
  const selfStub = {
    location: { origin: 'https://juzi.example' },
    skipWaiting: vi.fn(),
    clients: { claim: vi.fn() },
    addEventListener: (type: string, handler: (event: FetchEventStub) => void) => {
      listeners.set(type, handler)
    }
  }

  vi.stubGlobal('self', selfStub)
  vi.stubGlobal('caches', caches)
  vi.stubGlobal('fetch', fetchImpl)

  swRunId += 1
  const moduleUrl = `data:text/javascript;charset=utf-8,${encodeURIComponent(`${swSource}\n// run ${swRunId}`)}`
  await import(/* @vite-ignore */ moduleUrl)

  return {
    fetchHandler: listeners.get('fetch')!,
    cache,
    caches,
    store
  }
}

afterEach(() => {
  vi.unstubAllGlobals()
  vi.restoreAllMocks()
})

describe('service worker', () => {
  it.each([
    ['GET', 'https://juzi.example/api/categories/'],
    ['POST', 'https://juzi.example/api/ratings/'],
    ['GET', 'https://juzi.example/admin/api/word/']
  ])('never intercepts or caches %s %s', async (method, url) => {
    const fetchMock = vi.fn()
    const { fetchHandler, caches } = await loadServiceWorker(fetchMock)
    const event: FetchEventStub = {
      request: { method, url },
      respondWith: vi.fn()
    }

    fetchHandler(event)

    expect(event.respondWith).not.toHaveBeenCalled()
    expect(caches.open).not.toHaveBeenCalled()
    expect(fetchMock).not.toHaveBeenCalled()
  })

  it('caches app-shell assets on first fetch and serves them from cache', async () => {
    const fetchMock = vi.fn(async () => new Response('console.log(1)', { status: 200 }))
    const { fetchHandler, cache } = await loadServiceWorker(fetchMock)
    const request = { method: 'GET', url: 'https://juzi.example/assets/app-1.js' }

    const first: FetchEventStub = { request, respondWith: vi.fn() }
    fetchHandler(first)
    expect(first.respondWith).toHaveBeenCalledTimes(1)
    const firstResponse = await first.respondWith.mock.calls[0]![0]
    expect(await firstResponse.text()).toBe('console.log(1)')
    expect(cache.put).toHaveBeenCalledTimes(1)

    const second: FetchEventStub = { request, respondWith: vi.fn() }
    fetchHandler(second)
    const secondResponse = await second.respondWith.mock.calls[0]![0]
    expect(await secondResponse.text()).toBe('console.log(1)')
    expect(fetchMock).toHaveBeenCalledTimes(1)
  })

  it('uses network-first for navigations and falls back to the cached shell offline', async () => {
    const fetchMock = vi.fn()
      .mockResolvedValueOnce(
        new Response('<html>shell</html>', {
          status: 200,
          headers: { 'content-type': 'text/html; charset=utf-8' }
        })
      )
      .mockRejectedValueOnce(new TypeError('Offline'))
    const { fetchHandler } = await loadServiceWorker(fetchMock)
    const request = { method: 'GET', url: 'https://juzi.example/decks/1', mode: 'navigate' }

    const onlineEvent: FetchEventStub = { request, respondWith: vi.fn() }
    fetchHandler(onlineEvent)
    const onlineResponse = await onlineEvent.respondWith.mock.calls[0]![0]
    expect(await onlineResponse.text()).toBe('<html>shell</html>')

    const offlineEvent: FetchEventStub = { request, respondWith: vi.fn() }
    fetchHandler(offlineEvent)
    const offlineResponse = await offlineEvent.respondWith.mock.calls[0]![0]
    expect(await offlineResponse.text()).toBe('<html>shell</html>')
  })
})

describe('registerServiceWorker', () => {
  it('skips registration in development builds', () => {
    const register = vi.fn(() => Promise.resolve())
    Object.defineProperty(navigator, 'serviceWorker', {
      configurable: true,
      value: { register }
    })

    registerServiceWorker()

    expect(import.meta.env.DEV).toBe(true)
    expect(register).not.toHaveBeenCalled()
  })
})
