import { useEffect, useRef, useState } from 'preact/hooks'
import { ApiError, fetchCategories, type Category } from './api'
import { useAuth } from './auth'
import { startOfflinePrefetch, stopOfflinePrefetch } from './offlinePrefetch'
import {
  categoriesAvailableOffline,
  readOfflineCategories,
  writeOfflineCategories
} from './offlineStore'

export function useCategories (): {
  categories: Category[] | null
  error: string | null
} {
  type OnlineCategories = {
    email: string
    categories: Category[] | null
    error: string | null
  }
  const { user, offline, clearUser } = useAuth()
  const [online, setOnline] = useState<OnlineCategories | null>(null)
  const clearUserRef = useRef(clearUser)
  clearUserRef.current = clearUser

  useEffect(() => {
    if (!user) {
      stopOfflinePrefetch()
      return
    }

    if (offline) return

    const email = user.email
    const proficiencyLevel = user.proficiency_level
    let isCancelled = false

    async function load () {
      try {
        const rows = await fetchCategories()
        if (isCancelled) return
        writeOfflineCategories(rows)
        setOnline({ email, categories: rows, error: null })
        startOfflinePrefetch(rows, proficiencyLevel)
      } catch (error_) {
        if (isCancelled) return
        if (error_ instanceof ApiError && error_.status === 401) {
          clearUserRef.current()
          return
        }
        const cached = readOfflineCategories()
        if (cached) {
          setOnline({ email, categories: cached, error: null })
          return
        }
        setOnline({
          email,
          categories: null,
          error: 'Could not load decks. Try again.'
        })
      }
    }

    load().catch(() => {})
    return () => {
      isCancelled = true
    }
  }, [user, offline])

  if (!user) {
    return { categories: null, error: null }
  }

  if (offline) {
    const rows = categoriesAvailableOffline()
    return {
      categories: rows,
      error: rows ? null : 'No decks saved for offline study.'
    }
  }

  if (online?.email !== user.email) {
    return { categories: null, error: null }
  }

  return { categories: online.categories, error: online.error }
}

export function useCategory (categoryId: number): {
  category: Category | null
  ready: boolean
  missing: boolean
  error: string | null
} {
  const { categories, error } = useCategories()
  const isReady = categories !== null
  const category = categories?.find((row) => row.id === categoryId) ?? null
  return {
    category,
    ready: isReady,
    missing: isReady && error === null && category === null,
    error
  }
}
