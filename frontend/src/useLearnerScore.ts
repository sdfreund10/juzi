import { useEffect, useState } from 'preact/hooks'
import {
  ApiError,
  fetchLearnerScore,
  type LearnerScoreSnapshot
} from './api'
import { useAuth } from './auth'

export function useLearnerScore (): {
  snapshot: LearnerScoreSnapshot | null
} {
  const { user, offline, clearUser } = useAuth()
  const [snapshot, setSnapshot] = useState<LearnerScoreSnapshot | null>(null)

  useEffect(() => {
    if (!user || offline) {
      setSnapshot(null)
      return
    }

    let isCancelled = false

    async function load () {
      try {
        const next = await fetchLearnerScore()
        if (!isCancelled) setSnapshot(next)
      } catch (error) {
        if (isCancelled) return
        if (error instanceof ApiError && error.status === 401) {
          clearUser()
          return
        }
        setSnapshot(null)
      }
    }

    load().catch(() => {})
    return () => {
      isCancelled = true
    }
  }, [user, offline])

  return { snapshot }
}
