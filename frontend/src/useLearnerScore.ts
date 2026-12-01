import { useEffect, useRef, useState } from 'preact/hooks'
import {
  ApiError,
  fetchLearnerScore,
  type LearnerScoreSnapshot
} from './api'
import { useAuth } from './auth'

export function useLearnerScore (): {
  snapshot: LearnerScoreSnapshot | null
} {
  type OnlineSnapshot = {
    email: string
    snapshot: LearnerScoreSnapshot | null
  }
  const { user, offline, clearUser } = useAuth()
  const [online, setOnline] = useState<OnlineSnapshot | null>(null)
  const clearUserRef = useRef(clearUser)
  clearUserRef.current = clearUser

  useEffect(() => {
    if (!user || offline) return

    const email = user.email
    let isCancelled = false

    async function load () {
      try {
        const next = await fetchLearnerScore()
        if (!isCancelled) setOnline({ email, snapshot: next })
      } catch (error) {
        if (isCancelled) return
        if (error instanceof ApiError && error.status === 401) {
          clearUserRef.current()
          return
        }
        setOnline({ email, snapshot: null })
      }
    }

    load().catch(() => {})
    return () => {
      isCancelled = true
    }
  }, [user, offline])

  if (!user || offline) {
    return { snapshot: null }
  }

  if (online?.email !== user.email) {
    return { snapshot: null }
  }

  return { snapshot: online.snapshot }
}
