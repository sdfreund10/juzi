import { h, render } from 'preact'
import { act } from 'preact/test-utils'
import { afterEach, beforeEach, expect, it, vi } from 'vitest'
import type { StudyCard } from './api'
import { Study } from './study'

vi.mock('./useCategories', () => ({
  useCategory: () => ({ category: { id: 1, name: 'Test deck' }, ready: true, missing: false, error: null })
}))

vi.mock('./auth', () => ({
  useAuth: () => ({
    ready: true,
    user: { authenticated: true, email: 't@example.com', proficiency_level: 'novice' },
    bootError: null,
    offline: false,
    connectionLost: false,
    hasOfflineCache: true,
    setUser: () => {},
    clearUser: () => {},
    enterOffline: () => {},
    retryConnection: async () => {}
  })
}))

const cards: StudyCard[] = [1, 2].map((id) => ({
  word_id: id,
  mode: 'pinyin_to_en',
  answer_chinese: `word-${id}`,
  answer_pinyin: `pinyin-${id}`,
  answer_english: `answer-${id}`,
  example_chinese: '',
  example_pinyin: '',
  example_english: '',
  progress: { easy_streak: 0, easy_count: 0, due_on: null, last_practiced_at: null }
}))

let host: HTMLDivElement

function activeBody () {
  return host.querySelector<HTMLDivElement>('.study-body')!
}

beforeEach(() => {
  host = document.createElement('div')
  document.body.append(host)
  vi.stubGlobal('fetch', vi.fn((path: string) => {
    if (path === '/api/sessions/') {
      return Promise.resolve(Response.json({
        category: { id: 1, name: 'Test deck' },
        difficulties: ['novice'],
        total: cards.length,
        cards
      }))
    }
    return Promise.resolve(Response.json({}))
  }))
})

afterEach(async () => {
  await act(() => render(null, host))
  host.remove()
  vi.unstubAllGlobals()
  vi.restoreAllMocks()
})

it('resets card content scroll to the top on reveal and grade', async () => {
  await act(() => render(h(Study, { categoryId: 1, difficulties: ['novice'] }), host))
  await act(async () => { await new Promise((resolve) => setTimeout(resolve, 0)) })

  activeBody().scrollTop = 120
  await act(async () => {
    host.querySelector<HTMLElement>('.reveal-target')!.click()
    await new Promise((resolve) => setTimeout(resolve, 0))
  })
  expect(activeBody().scrollTop).toBe(0)

  activeBody().scrollTop = 90
  await act(async () => {
    host.querySelector<HTMLElement>('.grade-zone.easy')!.click()
    await new Promise((resolve) => setTimeout(resolve, 0))
  })
  expect(activeBody().scrollTop).toBe(0)

  // Single remaining card: grading hard keeps the same DOM node and must still reset scroll.
  await act(async () => {
    host.querySelector<HTMLElement>('.reveal-target')!.click()
    await new Promise((resolve) => setTimeout(resolve, 0))
  })
  const sameNode = activeBody()
  sameNode.scrollTop = 75
  await act(async () => {
    host.querySelector<HTMLElement>('.grade-zone.hard')!.click()
    await new Promise((resolve) => setTimeout(resolve, 0))
  })
  expect(activeBody()).toBe(sameNode)
  expect(sameNode.scrollTop).toBe(0)
})
