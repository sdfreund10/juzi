import { afterEach, describe, expect, it, vi } from 'vitest'
import {
  ApiError,
  apiRequest,
  fetchLearnerScore,
  fetchMe,
  flagWord,
  isHealthy,
  login,
  prefetchSession,
  rateCard,
  recordDeckCompletion,
  setUnauthorizedHandler
} from './api'
import { setToastHandler } from './toast'

afterEach(() => {
  vi.unstubAllGlobals()
  document.cookie = 'csrftoken=; Max-Age=0; path=/'
  setToastHandler(null)
  setUnauthorizedHandler(null)
})

function jsonResponse (status: number, body: unknown): Response {
  return Response.json(body, {
    status,
    headers: { 'Content-Type': 'application/json' }
  })
}

describe('apiRequest', () => {
  it('returns JSON on success', async () => {
    const fetchMock = vi.fn().mockResolvedValue(
      jsonResponse(200, { authenticated: false, email: null, proficiency_level: null })
    )
    vi.stubGlobal('fetch', fetchMock)

    await expect(apiRequest('/api/auth/me/')).resolves.toEqual({
      authenticated: false,
      email: null,
      proficiency_level: null
    })
    expect(fetchMock).toHaveBeenCalledWith(
      '/api/auth/me/',
      expect.objectContaining({
        method: 'GET',
        credentials: 'same-origin'
      })
    )
  })

  it('surfaces string detail from error bodies', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn().mockResolvedValue(
        jsonResponse(400, { detail: 'Invalid email or password.' })
      )
    )

    const error = await apiRequest('/api/auth/login/', {
      method: 'POST',
      body: { email: 'a@b.com', password: 'x' }
    }).catch((error_: unknown) => error_)

    expect(error).toBeInstanceOf(ApiError)
    expect(error).toMatchObject({
      status: 400,
      message: 'Invalid email or password.'
    })
  })

  it('surfaces the first DRF field error message', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn().mockResolvedValue(
        jsonResponse(400, { email: ['Enter a valid email address.'] })
      )
    )

    await expect(
      apiRequest('/api/auth/login/', {
        method: 'POST',
        body: { email: 'nope', password: 'x' }
      })
    ).rejects.toMatchObject({
      status: 400,
      message: 'Enter a valid email address.'
    })
  })

  it('falls back when the error body is not JSON', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn().mockResolvedValue(new Response('plain fail', { status: 500 }))
    )

    await expect(apiRequest('/api/auth/me/')).rejects.toMatchObject({
      status: 500,
      message: 'Request failed'
    })
  })

  it('sends the CSRF token on unsafe methods', async () => {
    document.cookie = 'csrftoken=test-csrf; path=/'
    const fetchMock = vi.fn().mockResolvedValue(
      jsonResponse(200, {
        authenticated: true,
        email: 'a@b.com',
        proficiency_level: null
      })
    )
    vi.stubGlobal('fetch', fetchMock)

    await login('a@b.com', 'secret')

    expect(fetchMock).toHaveBeenCalledWith(
      '/api/auth/login/',
      expect.objectContaining({
        method: 'POST',
        headers: expect.objectContaining({
          'X-CSRFToken': 'test-csrf',
          'Content-Type': 'application/json'
        }),
        body: JSON.stringify({ email: 'a@b.com', password: 'secret' })
      })
    )
  })

  it('toasts when a request fails', async () => {
    const toasts: string[] = []
    setToastHandler((message) => {
      toasts.push(message)
    })
    vi.stubGlobal(
      'fetch',
      vi.fn().mockResolvedValue(jsonResponse(500, { detail: 'Server error' }))
    )

    await expect(
      apiRequest('/api/ratings/', { method: 'POST', body: {}, toast: true })
    ).rejects.toBeInstanceOf(ApiError)
    expect(toasts).toEqual(['Server error'])
  })

  it('toasts when the network is unreachable', async () => {
    const toasts: string[] = []
    setToastHandler((message) => {
      toasts.push(message)
    })
    vi.stubGlobal('fetch', vi.fn().mockRejectedValue(new TypeError('Failed to fetch')))

    await expect(
      apiRequest('/api/ratings/', { method: 'POST', body: {}, toast: true })
    ).rejects.toThrow('Failed to fetch')
    expect(toasts).toEqual(['Could not reach the server.'])
  })

  it('does not toast by default', async () => {
    const toasts: string[] = []
    setToastHandler((message) => {
      toasts.push(message)
    })
    vi.stubGlobal(
      'fetch',
      vi.fn().mockResolvedValue(jsonResponse(500, { detail: 'Server error' }))
    )

    await expect(apiRequest('/api/auth/me/')).rejects.toBeInstanceOf(ApiError)
    expect(toasts).toEqual([])
  })

  it('invokes the unauthorized handler on 401 and ignores other statuses', async () => {
    const onUnauthorized = vi.fn()
    setUnauthorizedHandler(onUnauthorized)
    vi.stubGlobal(
      'fetch',
      vi.fn()
        .mockResolvedValueOnce(jsonResponse(500, { detail: 'Server error' }))
        .mockResolvedValueOnce(jsonResponse(401, { detail: 'Authentication credentials were not provided.' }))
    )

    await expect(apiRequest('/api/sessions/')).rejects.toMatchObject({ status: 500 })
    expect(onUnauthorized).not.toHaveBeenCalled()

    await expect(apiRequest('/api/sessions/')).rejects.toMatchObject({ status: 401 })
    expect(onUnauthorized).toHaveBeenCalledOnce()
  })

  it('keeps in-study and passive calls from triggering sign-out on 401', async () => {
    const onUnauthorized = vi.fn()
    setUnauthorizedHandler(onUnauthorized)
    vi.stubGlobal(
      'fetch',
      vi.fn().mockImplementation(() => Promise.resolve(jsonResponse(401, { detail: 'Unauthorized' })))
    )

    await expect(fetchMe()).rejects.toMatchObject({ status: 401 })
    await expect(prefetchSession(1, ['novice'])).rejects.toMatchObject({ status: 401 })
    await expect(rateCard(1, 'easy', '2026-10-15T12:00:00.000Z')).rejects.toMatchObject({ status: 401 })
    await expect(flagWord(1, 'other')).rejects.toMatchObject({ status: 401 })
    await expect(
      recordDeckCompletion({ difficulties: ['novice'], clientId: 'abc' })
    ).rejects.toMatchObject({ status: 401 })
    expect(onUnauthorized).not.toHaveBeenCalled()
  })
})

describe('rateCard', () => {
  it.each([
    [401, 'Your session expired. Sign in again to save progress.'],
    [500, 'Couldn’t save your progress. You can keep studying.']
  ])('shows learner-facing copy for HTTP %i without a duplicate toast', async (status, message) => {
    const toasts: string[] = []
    setToastHandler((toast) => {
      toasts.push(toast)
    })
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue(
      jsonResponse(status, { detail: 'Internal API wording' })
    ))

    await expect(rateCard(1, 'easy', '2026-10-15T12:00:00.000Z')).rejects.toMatchObject({ status })
    expect(toasts).toEqual([message])
  })

  it('explains a network failure without promising a later sync', async () => {
    const toasts: string[] = []
    setToastHandler((message) => {
      toasts.push(message)
    })
    vi.stubGlobal('fetch', vi.fn().mockRejectedValue(new TypeError('Failed to fetch')))

    await expect(rateCard(1, 'hard', '2026-10-15T12:00:00.000Z')).rejects.toThrow('Failed to fetch')
    expect(toasts).toEqual(['Couldn’t save your progress. You can keep studying.'])
  })
})

describe('flagWord', () => {
  it('posts word_id and reason and toasts on success', async () => {
    const toasts: string[] = []
    setToastHandler((toast) => {
      toasts.push(toast)
    })
    const fetchMock = vi.fn().mockResolvedValue(jsonResponse(200, {}))
    vi.stubGlobal('fetch', fetchMock)
    document.cookie = 'csrftoken=test-token; path=/'

    await flagWord(42, 'bad_example')

    expect(fetchMock).toHaveBeenCalledWith(
      '/api/word-flags/',
      expect.objectContaining({
        method: 'POST',
        credentials: 'same-origin',
        body: JSON.stringify({ word_id: 42, reason: 'bad_example' })
      })
    )
    expect(toasts).toEqual(['Marked for review'])
  })

  it.each([
    [401, 'Your session expired. Sign in again.'],
    [500, 'Couldn’t flag this card. Try again.']
  ])('shows learner-facing copy for HTTP %i', async (status, message) => {
    const toasts: string[] = []
    setToastHandler((toast) => {
      toasts.push(toast)
    })
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue(
      jsonResponse(status, { detail: 'Internal API wording' })
    ))

    await expect(flagWord(1, 'other')).rejects.toMatchObject({ status })
    expect(toasts).toEqual([message])
  })
})

describe('recordDeckCompletion', () => {
  it('posts difficulties and client_id', async () => {
    const fetchMock = vi.fn().mockResolvedValue(
      jsonResponse(200, {
        date: '2026-10-15',
        starting_score: 0,
        score: 10,
        points: 10,
        client_id: 'abc'
      })
    )
    vi.stubGlobal('fetch', fetchMock)
    document.cookie = 'csrftoken=test-token; path=/'

    await expect(
      recordDeckCompletion({ difficulties: ['novice'], clientId: 'abc' })
    ).resolves.toMatchObject({ points: 10, client_id: 'abc' })

    expect(fetchMock).toHaveBeenCalledWith(
      '/api/learner-score/completions/',
      expect.objectContaining({
        method: 'POST',
        body: JSON.stringify({
          difficulties: ['novice'],
          client_id: 'abc'
        })
      })
    )
  })
})

describe('fetchLearnerScore', () => {
  it('gets the learner score snapshot', async () => {
    const body = {
      score: 12.5,
      days: [{ date: '2026-10-15', score: 12.5 }]
    }
    const fetchMock = vi.fn().mockResolvedValue(jsonResponse(200, body))
    vi.stubGlobal('fetch', fetchMock)

    await expect(fetchLearnerScore()).resolves.toEqual(body)
    expect(fetchMock).toHaveBeenCalledWith(
      '/api/learner-score/',
      expect.objectContaining({ method: 'GET', credentials: 'same-origin' })
    )
  })
})

describe('isHealthy', () => {
  it('returns true when /api/health/ is ok', async () => {
    const fetchMock = vi.fn().mockResolvedValue(
      jsonResponse(200, { status: 'ok', service: 'juzi', database: 'connected' })
    )
    vi.stubGlobal('fetch', fetchMock)

    await expect(isHealthy()).resolves.toBe(true)
    expect(fetchMock).toHaveBeenCalledWith(
      '/api/health/',
      expect.objectContaining({ headers: { Accept: 'application/json' } })
    )
  })

  it('returns false when /api/health/ fails or is unreachable', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn().mockResolvedValue(
        jsonResponse(500, { status: 'error', service: 'juzi', database: 'disconnected' })
      )
    )
    await expect(isHealthy()).resolves.toBe(false)

    vi.stubGlobal('fetch', vi.fn().mockRejectedValue(new TypeError('Failed to fetch')))
    await expect(isHealthy()).resolves.toBe(false)
  })
})
