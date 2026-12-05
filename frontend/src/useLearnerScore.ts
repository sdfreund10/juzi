import { useEffect, useState } from 'preact/hooks'
import {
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
  const { user, offline } = useAuth()
  const [online, setOnline] = useState<OnlineSnapshot | null>(null)

  useEffect(() => {
    if (!user || offline) return

    const email = user.email
    let isCancelled = false

    async function load () {
      try {
        const next = await fetchLearnerScore()
        if (!isCancelled) setOnline({ email, snapshot: next })
      } catch {
        if (isCancelled) return
        setOnline({ email, snapshot: null })
      }
    }

    load().catch(() => {})
    return () => {
      isCancelled = true
    }
  }, [user, offline])

  return {
    snapshot: !user || offline || online?.email !== user.email
      ? null
      : online.snapshot
  }
}
