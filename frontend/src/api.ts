import { reportApiFailure } from './monitoring'
import { showToast } from './toast'

type UnauthorizedHandler = () => void

let unauthorizedHandler: UnauthorizedHandler | null = null

export function setUnauthorizedHandler (next: UnauthorizedHandler | null): void {
  unauthorizedHandler = next
}

export class ApiError extends Error {
  status: number

  constructor (status: number, message: string) {
    super(message)
    this.name = 'ApiError'
    this.status = status
  }
}

function getCookie (name: string): string | null {
  const match = document.cookie.match(new RegExp(`(?:^|; )${name}=([^;]*)`))
  return match ? decodeURIComponent(match[1]) : null
}

export type ProficiencyLevel = 'novice' | 'intermediate' | 'advanced' | 'expert'

export type AuthUser = {
  authenticated: true
  email: string
  proficiency_level: ProficiencyLevel | null
}

export type AuthState =
  | AuthUser
  | {
    authenticated: false
    email: null
    proficiency_level: null
  }

type RequestOptions = {
  method?: string
  body?: unknown
  /**
  Toast the failure. Off by default so screens with their own error UI stay silent.
  */
  toast?: boolean
}

function messageFromErrorBody (data: unknown): string {
  if (!data || typeof data !== 'object') {
    return 'Request failed'
  }

  const body = data as Record<string, unknown>
  const detail = body.detail

  if (typeof detail === 'string') {
    return detail
  }

  if (Array.isArray(detail)) {
    const parts = detail.filter((item): item is string => typeof item === 'string')
    if (parts.length > 0) {
      return parts.join(' ')
    }
  }

  const fieldMessages: string[] = []
  for (const [key, value] of Object.entries(body)) {
    if (key === 'detail') continue
    if (Array.isArray(value)) {
      const first = value.find((item): item is string => typeof item === 'string')
      if (first) fieldMessages.push(first)
    } else if (typeof value === 'string') {
      fieldMessages.push(value)
    }
  }

  return fieldMessages.length > 0 ? fieldMessages.join(' ') : 'Request failed'
}

async function sendRequest<T> (
  path: string,
  options: RequestOptions = {},
  onUnauthorized?: UnauthorizedHandler | null
): Promise<T> {
  const method = options.method ?? 'GET'
  const headers: Record<string, string> = {
    Accept: 'application/json'
  }

  if (options.body !== undefined) {
    headers['Content-Type'] = 'application/json'
  }

  if (method !== 'GET' && method !== 'HEAD') {
    const csrf = getCookie('csrftoken')
    if (csrf) {
      headers['X-CSRFToken'] = csrf
    }
  }

  let response: Response
  try {
    response = await fetch(path, {
      method,
      headers,
      credentials: 'same-origin',
      body: options.body === undefined ? undefined : JSON.stringify(options.body)
    })
  } catch (error) {
    reportApiFailure(method, path)
    if (options.toast) {
      showToast('Could not reach the server.')
    }
    throw error
  }

  if (!response.ok) {
    if (response.status >= 500) reportApiFailure(method, path, response.status)
    let message = 'Request failed'
    try {
      message = messageFromErrorBody(await response.json())
    } catch {
      // ignore non-JSON error bodies
    }
    if (options.toast) {
      showToast(message)
    }
    if (response.status === 401) {
      onUnauthorized?.()
    }
    throw new ApiError(response.status, message)
  }

  return response.status === 204 ? (undefined as T) : ((await response.json()) as T)
}

function notifyUnauthorized (): void {
  unauthorizedHandler?.()
}

export function apiRequest<T> (path: string, options: RequestOptions = {}): Promise<T> {
  return sendRequest<T>(path, options, notifyUnauthorized)
}

export async function isHealthy (): Promise<boolean> {
  try {
    const response = await fetch('/api/health/', {
      headers: { Accept: 'application/json' }
    })
    return response.ok
  } catch {
    return false
  }
}

export function fetchMe (): Promise<AuthState> {
  return sendRequest<AuthState>('/api/auth/me/')
}

export function login (email: string, password: string): Promise<AuthUser> {
  return apiRequest<AuthUser>('/api/auth/login/', {
    method: 'POST',
    body: { email, password }
  })
}

export function logout (): Promise<AuthState> {
  return apiRequest<AuthState>('/api/auth/logout/', { method: 'POST' })
}

export function setProficiencyLevel (
  proficiencyLevel: ProficiencyLevel
): Promise<AuthUser> {
  return apiRequest<AuthUser>('/api/auth/proficiency-level/', {
    method: 'POST',
    body: { proficiency_level: proficiencyLevel }
  })
}

export type Category = {
  id: number
  name: string
  novice_count: number
  intermediate_count: number
  advanced_count: number
  expert_count: number
  last_practiced_at: string | null
  public: boolean
}

export type Difficulty = ProficiencyLevel

export type CardProgress = {
  easy_streak: number
  easy_count: number
  due_on: string | null
  last_practiced_at: string | null
}

export type StudyCard = {
  word_id: number
  mode: string
  answer_chinese: string
  answer_pinyin: string
  answer_english: string
  example_chinese: string
  example_pinyin: string
  example_english: string
  progress: CardProgress
}

export type StudySession = {
  category: { id: number; name: string }
  difficulties: Difficulty[]
  total: number
  cards: StudyCard[]
}

export function fetchCategories (): Promise<Category[]> {
  return apiRequest<Category[]>('/api/categories/')
}

export type DeckSize = 20 | 40 | 60

export type BuiltDeck = {
  id: number
  name: string
}

export function buildDeck (prompt: string, size: DeckSize): Promise<BuiltDeck> {
  return apiRequest<BuiltDeck>('/api/decks/', {
    method: 'POST',
    body: { prompt, size }
  })
}

export function createSession (
  categoryId: number,
  difficulties: Difficulty[]
): Promise<StudySession> {
  return apiRequest<StudySession>('/api/sessions/', {
    method: 'POST',
    body: { category_id: categoryId, difficulties }
  })
}

export function prefetchSession (
  categoryId: number,
  difficulties: Difficulty[]
): Promise<StudySession> {
  return sendRequest<StudySession>('/api/sessions/', {
    method: 'POST',
    body: { category_id: categoryId, difficulties }
  })
}

export type CardGrade = 'hard' | 'easy'

export async function rateCard (
  wordId: number,
  grade: CardGrade,
  lastPracticedAt: string
): Promise<void> {
  try {
    await sendRequest('/api/ratings/', {
      method: 'POST',
      body: { word_id: wordId, grade, last_practiced_at: lastPracticedAt }
    })
  } catch (error) {
    showToast(
      error instanceof ApiError && error.status === 401
        ? 'Your session expired. Sign in again to save progress.'
        : 'Couldn’t save your progress. You can keep studying.'
    )
    throw error
  }
}

export function undoRating (
  wordId: number,
  lastPracticedAt: string,
  previous: CardProgress
): Promise<void> {
  return sendRequest('/api/ratings/undo/', {
    method: 'POST',
    body: { word_id: wordId, last_practiced_at: lastPracticedAt, previous }
  })
}

export type FlagReason =
  | 'wrong_deck'
  | 'bad_translation'
  | 'bad_example'
  | 'other'

export async function flagWord (wordId: number, reason: FlagReason): Promise<void> {
  try {
    await sendRequest('/api/word-flags/', {
      method: 'POST',
      body: { word_id: wordId, reason }
    })
    showToast('Marked for review')
  } catch (error) {
    showToast(
      error instanceof ApiError && error.status === 401
        ? 'Your session expired. Sign in again.'
        : 'Couldn’t flag this card. Try again.'
    )
    throw error
  }
}

export type DeckCompletionResult = {
  date: string
  starting_score: number
  score: number
  points: number
  client_id: string
}

export function recordDeckCompletion (options: {
  difficulties: Difficulty[]
  clientId: string
}): Promise<DeckCompletionResult> {
  return sendRequest<DeckCompletionResult>('/api/learner-score/completions/', {
    method: 'POST',
    body: {
      difficulties: options.difficulties,
      client_id: options.clientId
    }
  })
}

export type LearnerScorePoint = {
  date: string
  score: number
}

export type LearnerScoreSnapshot = {
  score: number
  days: LearnerScorePoint[]
}

export function fetchLearnerScore (): Promise<LearnerScoreSnapshot> {
  return apiRequest<LearnerScoreSnapshot>('/api/learner-score/')
}
