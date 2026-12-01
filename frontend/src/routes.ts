import type { Difficulty } from './api'

export const DIFFICULTY_ORDER: Difficulty[] = [
  'novice',
  'intermediate',
  'advanced',
  'expert'
]

const DIFFICULTY_SET = new Set<string>(DIFFICULTY_ORDER)

export type Route =
  | { name: 'home' }
  | { name: 'install' }
  | { name: 'proficiency' }
  | { name: 'deck-new' }
  | { name: 'session-new'; categoryId: number }
  | { name: 'session'; categoryId: number; difficulties: Difficulty[] }

export function serializeDifficulties (difficulties: Difficulty[]): string {
  return DIFFICULTY_ORDER.filter((id) => difficulties.includes(id)).join('-')
}

export function parseDifficulties (slug: string): Difficulty[] | null {
  if (!slug) return null
  const parts = slug.split('-')
  if (parts.length === 0) return null
  const seen = new Set<string>()
  for (const part of parts) {
    if (!DIFFICULTY_SET.has(part) || seen.has(part)) return null
    seen.add(part)
  }
  return DIFFICULTY_ORDER.filter((id) => seen.has(id))
}

export function parsePath (pathname: string): Route {
  const path = pathname.replace(/\/+$/, '') || '/'
  if (path === '/') return { name: 'home' }
  if (path === '/install') return { name: 'install' }
  if (path === '/proficiency') return { name: 'proficiency' }
  if (path === '/decks/new') return { name: 'deck-new' }

  const match = path.match(/^\/category\/(\d+)\/sessions\/([^/]+)$/)
  if (!match) return { name: 'home' }

  const categoryId = Number(match[1])
  if (!Number.isSafeInteger(categoryId) || categoryId < 1) return { name: 'home' }

  const segment = match[2]
  if (segment === 'new') {
    return { name: 'session-new', categoryId }
  }

  const difficulties = parseDifficulties(segment)
  return !difficulties || difficulties.length === 0 ? { name: 'home' } : { name: 'session', categoryId, difficulties }
}

export function pathFor (route: Route): string {
  switch (route.name) {
    case 'home': {
      return '/'
    }
    case 'install': {
      return '/install'
    }
    case 'proficiency': {
      return '/proficiency'
    }
    case 'deck-new': {
      return '/decks/new'
    }
    case 'session-new': {
      return `/category/${route.categoryId}/sessions/new`
    }
    case 'session': {
      return `/category/${route.categoryId}/sessions/${serializeDifficulties(route.difficulties)}`
    }
  }
}

let isPendingReplaceNavigation = false

export function didConsumePendingReplaceNavigation (): boolean {
  const value = isPendingReplaceNavigation
  isPendingReplaceNavigation = false
  return value
}

export function navigate (route: Route, options: { replace?: boolean } = {}): void {
  const next = pathFor(route)
  if (next === globalThis.location.pathname) return
  if (options.replace) {
    isPendingReplaceNavigation = true
    globalThis.history.replaceState(null, '', next)
  } else {
    globalThis.history.pushState(null, '', next)
  }
  globalThis.dispatchEvent(new PopStateEvent('popstate'))
}
