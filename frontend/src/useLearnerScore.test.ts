import { h, render } from 'preact'
import { act } from 'preact/test-utils'
import { afterEach, beforeEach, expect, it, vi } from 'vitest'
import { setUnauthorizedHandler, type LearnerScoreSnapshot } from './api'
import { useLearnerScore } from './useLearnerScore'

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
    offline: auth.offline
  })
}))

let host: HTMLDivElement
let latest: { snapshot: LearnerScoreSnapshot | null }

function Probe () {
  latest = useLearnerScore()
  return null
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
  setUnauthorizedHandler(auth.clearUser)
  latest = { snapshot: null }
})

afterEach(async () => {
  await act(() => render(null, host))
  host.remove()
  setUnauthorizedHandler(null)
  vi.unstubAllGlobals()
  vi.restoreAllMocks()
})

async function mount () {
  await act(() => render(h(Probe, {}), host))
}

it('returns null while offline even after an online fetch', async () => {
  const snapshot = { score: 12, days: [] }
  vi.stubGlobal('fetch', vi.fn(() => Promise.resolve(json(snapshot))))
  await mount()
  await act(async () => {
    await Promise.resolve()
  })
  expect(latest.snapshot).toEqual(snapshot)

  auth.offline = true
  await act(() => render(h(Probe, {}), host))
  expect(latest.snapshot).toBeNull()
})

it('returns null when signed out', async () => {
  auth.user = null
  await mount()
  expect(latest.snapshot).toBeNull()
})

it('clears the user on a 401', async () => {
  vi.stubGlobal('fetch', vi.fn(() => Promise.resolve(json({ detail: 'nope' }, 401))))
  await mount()
  await act(async () => {
    await Promise.resolve()
  })
  expect(auth.clearUser).toHaveBeenCalledOnce()
  expect(latest.snapshot).toBeNull()
})
