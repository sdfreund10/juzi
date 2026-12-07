import { h, render } from 'preact'
import { act } from 'preact/test-utils'
import { afterEach, beforeEach, expect, it, vi } from 'vitest'
import { App } from './app'

let host: HTMLDivElement

beforeEach(() => {
  host = document.createElement('div')
  document.body.append(host)
  localStorage.clear()
  vi.stubGlobal('fetch', vi.fn((path: string) => {
    if (path === '/api/auth/me/') {
      return Promise.resolve(Response.json({
        authenticated: true,
        email: 'learner@example.com',
        proficiency_level: null
      }))
    }
    if (path === '/api/categories/') {
      return Promise.resolve(Response.json([
        {
          id: 1,
          name: 'Food',
          novice_count: 1,
          intermediate_count: 0,
          advanced_count: 0,
          expert_count: 0,
          last_practiced_at: null,
          public: true
        }
      ]))
    }
    if (path === '/api/sessions/') {
      return Promise.resolve(Response.json({
        category: { id: 1, name: 'Food' },
        difficulties: ['novice'],
        total: 1,
        cards: [{
          word_id: 1,
          mode: 'pinyin_to_en',
          answer_chinese: '字',
          answer_pinyin: 'zì',
          answer_english: 'character',
          example_chinese: '',
          example_pinyin: '',
          example_english: '',
          progress: { easy_streak: 0, easy_count: 0, due_on: null, last_practiced_at: null }
        }]
      }))
    }
    if (path === '/api/learner-score/') {
      return Promise.resolve(Response.json({ score: 0, days: [] }))
    }
    return Promise.resolve(Response.json({}))
  }))
})

afterEach(async () => {
  await act(() => render(null, host))
  host.remove()
  localStorage.clear()
  globalThis.history.replaceState(null, '', '/')
  vi.unstubAllGlobals()
  vi.restoreAllMocks()
})

async function mountAt (url: string) {
  globalThis.history.replaceState(null, '', url)
  await act(() => render(h(App, {}), host))
  await act(async () => {
    await new Promise((resolve) => setTimeout(resolve, 0))
  })
}

it('redirects to proficiency onboarding from home when proficiency_level is missing', async () => {
  await mountAt('/')
  expect(globalThis.location.pathname).toBe('/proficiency')
})

it('does not redirect away from an open difficulty picker when proficiency_level is missing', async () => {
  await mountAt('/category/1/sessions/new')
  expect(globalThis.location.pathname).toBe('/category/1/sessions/new')
})

it('does not redirect away from an open study session when proficiency_level is missing', async () => {
  await mountAt('/category/1/sessions/novice')
  expect(globalThis.location.pathname).toBe('/category/1/sessions/novice')
})
