import { h, render } from 'preact'
import { act } from 'preact/test-utils'
import { afterEach, beforeEach, expect, it, vi } from 'vitest'
import type { Category } from './api'
import {
  cacheOfflineDeck,
  clearOfflineStore,
  writeOfflineCategories
} from './offlineStore'
import { useCategories, useCategory } from './useCategories'

const auth = vi.hoisted(() => ({
  user: null as null | {
    authenticated: true
    email: string
    proficiency_level: 'novice'
  },
  offline: false,
  clearUser: vi.fn()
}))

vi.mock('./auth', () => ({
  useAuth: () => ({
    user: auth.user,
    offline: auth.offline,
    clearUser: auth.clearUser
  })
}))

vi.mock('./offlinePrefetch', () => ({
  startOfflinePrefetch: vi.fn(),
  stopOfflinePrefetch: vi.fn()
}))

let host: HTMLDivElement
let latest: { categories: Category[] | null, error: string | null }

function Probe () {
  latest = useCategories()
  return null
}

function category (id: number, name: string): Category {
  return {
    id,
    name,
    novice_count: 1,
    intermediate_count: 0,
    advanced_count: 0,
    expert_count: 0,
    last_practiced_at: null,
    public: true
  }
}

function json (body: unknown, status = 200) {
  return Response.json(body, { status })
}

beforeEach(() => {
  host = document.createElement('div')
  document.body.append(host)
  auth.user = {
    authenticated: true,
    email: 'learner@example.com',
    proficiency_level: 'novice'
  }
  auth.offline = false
  auth.clearUser.mockReset()
  clearOfflineStore()
  latest = { categories: null, error: null }
})

afterEach(async () => {
  await act(() => render(null, host))
  host.remove()
  clearOfflineStore()
  vi.unstubAllGlobals()
  vi.restoreAllMocks()
})

async function mount () {
  await act(() => render(h(Probe, {}), host))
}

it('keeps categories null when signed out', async () => {
  auth.user = null
  await mount()
  expect(latest).toEqual({ categories: null, error: null })
})

it('derives offline categories from the cache and leaves null when empty', async () => {
  auth.offline = true
  await mount()
  expect(latest).toEqual({
    categories: null,
    error: 'No decks saved for offline study.'
  })

  writeOfflineCategories([category(1, 'Food')])
  await act(() => render(h(Probe, {}), host))
  expect(latest.categories).toEqual([category(1, 'Food')])
  expect(latest.error).toBeNull()
})

it('loads online categories from the API', async () => {
  const rows = [category(2, 'Travel')]
  vi.stubGlobal('fetch', vi.fn(() => Promise.resolve(json(rows))))
  await mount()
  await act(async () => {
    await Promise.resolve()
  })
  expect(latest.categories).toEqual(rows)
  expect(latest.error).toBeNull()
})

it('falls back to cached categories when the online fetch fails', async () => {
  writeOfflineCategories([category(3, 'Cached')])
  vi.stubGlobal('fetch', vi.fn(() => Promise.resolve(json({ detail: 'nope' }, 500))))
  await mount()
  await act(async () => {
    await Promise.resolve()
  })
  expect(latest.categories).toEqual([category(3, 'Cached')])
  expect(latest.error).toBeNull()
})

it('leaves categories null with an error when online fetch fails without cache', async () => {
  vi.stubGlobal('fetch', vi.fn(() => Promise.resolve(json({ detail: 'nope' }, 500))))
  await mount()
  await act(async () => {
    await Promise.resolve()
  })
  expect(latest.categories).toBeNull()
  expect(latest.error).toBe('Could not load decks. Try again.')
})

it('derives offline category rows from cached decks when the list was never loaded', async () => {
  auth.offline = true
  cacheOfflineDeck(
    {
      category: { id: 9, name: 'Only deck' },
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
        progress: {
          easy_streak: 0,
          easy_count: 0,
          due_on: null,
          last_practiced_at: null
        }
      }]
    },
    'studied'
  )
  await mount()
  expect(latest.categories).not.toBeNull()
  expect(latest.categories).not.toEqual([])
  expect(latest.categories?.[0]?.name).toBe('Only deck')
  expect(latest.error).toBeNull()
})

it('marks useCategory missing only when a loaded list has no matching id', async () => {
  let categoryState: ReturnType<typeof useCategory> | null = null
  function CategoryProbe ({ id }: { id: number }) {
    categoryState = useCategory(id)
    return null
  }

  vi.stubGlobal('fetch', vi.fn(() => Promise.resolve(json({ detail: 'nope' }, 500))))
  await act(() => render(h(CategoryProbe, { id: 99 }), host))
  await act(async () => {
    await new Promise((resolve) => setTimeout(resolve, 0))
  })
  expect(categoryState).toEqual({
    category: null,
    ready: false,
    missing: false,
    error: 'Could not load decks. Try again.'
  })

  vi.stubGlobal('fetch', vi.fn(() => Promise.resolve(json([category(1, 'Food')]))))
  await act(() => render(null, host))
  await act(() => render(h(CategoryProbe, { id: 99 }), host))
  await act(async () => {
    await new Promise((resolve) => setTimeout(resolve, 0))
  })
  expect(categoryState).toEqual({
    category: null,
    ready: true,
    missing: true,
    error: null
  })
})
