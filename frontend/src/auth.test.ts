import { h, render } from 'preact'
import { act } from 'preact/test-utils'
import { afterEach, beforeEach, expect, it, vi } from 'vitest'
import { App } from './app'
import { clearOfflineStore } from './offlineStore'
import { stopOfflinePrefetch } from './offlinePrefetch'

let host: HTMLDivElement

function json (body: unknown, status = 200) {
  return Response.json(body, {
    status,
    headers: { 'Content-Type': 'application/json' }
  })
}

async function flush () {
  await act(async () => {
    await new Promise((resolve) => setTimeout(resolve, 0))
  })
}

beforeEach(() => {
  host = document.createElement('div')
  document.body.append(host)
  clearOfflineStore()
  stopOfflinePrefetch()
})

afterEach(async () => {
  await act(() => render(null, host))
  host.remove()
  stopOfflinePrefetch()
  clearOfflineStore()
  vi.unstubAllGlobals()
  vi.restoreAllMocks()
})

it('returns to sign-in when Study session creation gets a 401', async () => {
  globalThis.history.replaceState(null, '', '/category/1/sessions/novice')
  const fetchMock = vi.fn((path: string) => {
    if (path === '/api/auth/me/') {
      return Promise.resolve(json({
        authenticated: true,
        email: 'learner@example.com',
        proficiency_level: 'novice'
      }))
    }
    if (path === '/api/categories/') {
      return Promise.resolve(json([{
        id: 1,
        name: 'Food',
        novice_count: 1,
        intermediate_count: 0,
        advanced_count: 0,
        expert_count: 0,
        last_practiced_at: null,
        public: true
      }]))
    }
    if (path === '/api/sessions/') {
      return Promise.resolve(
        json({ detail: 'Authentication credentials were not provided.' }, 401)
      )
    }
    return Promise.resolve(json({}))
  })
  vi.stubGlobal('fetch', fetchMock)

  await act(() => render(h(App, {}), host))
  await vi.waitFor(() => {
    expect(fetchMock).toHaveBeenCalledWith('/api/sessions/', expect.anything())
  })
  await flush()

  expect(host.querySelector('input[type="password"]')).not.toBeNull()
  expect(host.textContent).toContain('Sign in')
  expect(host.textContent).not.toContain('Authentication credentials were not provided.')
})

it('keeps the learner on the study card when rating save gets a 401', async () => {
  globalThis.history.replaceState(null, '', '/category/1/sessions/novice')
  const fetchMock = vi.fn((path: string) => {
    if (path === '/api/auth/me/') {
      return Promise.resolve(json({
        authenticated: true,
        email: 'learner@example.com',
        proficiency_level: 'novice'
      }))
    }
    if (path === '/api/categories/') {
      return Promise.resolve(json([{
        id: 1,
        name: 'Food',
        novice_count: 1,
        intermediate_count: 0,
        advanced_count: 0,
        expert_count: 0,
        last_practiced_at: null,
        public: true
      }]))
    }
    if (path === '/api/sessions/') {
      return Promise.resolve(json({
        category: { id: 1, name: 'Food' },
        difficulties: ['novice'],
        total: 1,
        cards: [{
          word_id: 1,
          mode: 'pinyin_to_en',
          answer_chinese: '茶',
          answer_pinyin: 'chá',
          answer_english: 'tea',
          example_chinese: '',
          example_pinyin: '',
          example_english: '',
          progress: {
            easy_streak: 0,
            easy_count: 0,
            due_on: null,
            last_practiced_at: null
          }
        }]
      }))
    }
    if (path === '/api/ratings/') {
      return Promise.resolve(json({ detail: 'Authentication credentials were not provided.' }, 401))
    }
    return Promise.resolve(json({}))
  })
  vi.stubGlobal('fetch', fetchMock)

  await act(() => render(h(App, {}), host))
  await vi.waitFor(() => {
    expect(host.querySelector('.reveal-target')).not.toBeNull()
  })

  const reveal = host.querySelector<HTMLElement>('.reveal-target')
  expect(reveal).not.toBeNull()
  await act(() => {
    reveal!.click()
  })
  const easy = host.querySelector<HTMLElement>('.grade-zone.easy')
  expect(easy).not.toBeNull()
  await act(() => {
    easy!.click()
  })
  await flush()

  expect(host.textContent).toContain('Deck complete')
  expect(host.textContent).toContain('Your session expired. Sign in again to save progress.')
  expect(host.querySelector('input[type="password"]')).toBeNull()
})
