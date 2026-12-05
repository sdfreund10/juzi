import { createContext, type ComponentChildren } from 'preact'
import { useCallback, useContext, useEffect, useState } from 'preact/hooks'
import {
  ApiError,
  fetchMe,
  isHealthy,
  setUnauthorizedHandler,
  type AuthUser
} from './api'
import {
  clearOfflineStore,
  readOfflineUser,
  syncOfflineUser,
  type OfflineCachedUser
} from './offlineStore'
import { stopOfflinePrefetch } from './offlinePrefetch'

type AuthContextValue = {
  ready: boolean
  user: AuthUser | null
  bootError: string | null
  offline: boolean
  connectionLost: boolean
  hasOfflineCache: boolean
  setUser: (user: AuthUser) => void
  clearUser: () => void
  enterOffline: () => void
  retryConnection: () => Promise<void>
}

const AuthContext = createContext<AuthContextValue | null>(null)

function userFromCache (cached: OfflineCachedUser): AuthUser {
  return {
    authenticated: true,
    email: cached.email,
    proficiency_level: cached.proficiency_level
  }
}

export function AuthProvider ({ children }: { children: ComponentChildren }) {
  const [ready, setReady] = useState(false)
  const [sessionUser, setSessionUser] = useState<AuthUser | null>(null)
  const [bootError, setBootError] = useState<string | null>(null)
  const [offline, setOffline] = useState(false)
  const [connectionLost, setConnectionLost] = useState(false)
  const [hasOfflineCache, setHasOfflineCache] = useState(
    () => readOfflineUser() !== null
  )

  useEffect(() => {
    let isCancelled = false

    async function loadSession () {
      try {
        const me = await fetchMe()
        if (isCancelled) return
        if (me.authenticated) {
          syncOfflineUser({
            email: me.email,
            proficiency_level: me.proficiency_level
          })
          setHasOfflineCache(true)
          setSessionUser(me)
        } else {
          setSessionUser(null)
        }
        setOffline(false)
        setConnectionLost(false)
      } catch (error) {
        if (isCancelled) return
        if (error instanceof ApiError && error.status === 401) {
          setSessionUser(null)
          return
        }
        const healthy = await isHealthy()
        if (isCancelled) return
        if (!healthy) {
          const cached = readOfflineUser()
          setHasOfflineCache(cached !== null)
          setConnectionLost(true)
          setOffline(false)
          setSessionUser(cached ? userFromCache(cached) : null)
          return
        }
        setBootError(error instanceof Error ? error.message : 'Failed to reach API')
        setSessionUser(null)
      } finally {
        if (!isCancelled) setReady(true)
      }
    }

    loadSession().catch(() => {})
    return () => {
      isCancelled = true
    }
  }, [])

  function setUser (next: AuthUser) {
    setBootError(null)
    setConnectionLost(false)
    setOffline(false)
    syncOfflineUser({
      email: next.email,
      proficiency_level: next.proficiency_level
    })
    setHasOfflineCache(true)
    setSessionUser(next)
  }

  const clearUser = useCallback(() => {
    stopOfflinePrefetch()
    clearOfflineStore()
    setHasOfflineCache(false)
    setOffline(false)
    setConnectionLost(false)
    setSessionUser(null)
  }, [])

  useEffect(() => {
    setUnauthorizedHandler(clearUser)
    return () => setUnauthorizedHandler(null)
  }, [clearUser])

  function enterOffline () {
    const cached = readOfflineUser()
    if (!cached) return
    setSessionUser(userFromCache(cached))
    setOffline(true)
    setConnectionLost(false)
    setBootError(null)
  }

  async function retryConnection (): Promise<void> {
    const healthy = await isHealthy()
    if (!healthy) return
    try {
      const me = await fetchMe()
      if (me.authenticated) {
        syncOfflineUser({
          email: me.email,
          proficiency_level: me.proficiency_level
        })
        setHasOfflineCache(true)
        setSessionUser(me)
      } else {
        setSessionUser(null)
      }
      setOffline(false)
      setConnectionLost(false)
      setBootError(null)
    } catch (error) {
      if (error instanceof ApiError && error.status === 401) {
        setSessionUser(null)
        setOffline(false)
        setConnectionLost(false)
      }
    }
  }

  return (
    <AuthContext.Provider
      value={{
        ready,
        user: sessionUser,
        bootError,
        offline,
        connectionLost,
        hasOfflineCache,
        setUser,
        clearUser,
        enterOffline,
        retryConnection
      }}
    >
      {children}
    </AuthContext.Provider>
  )
}

export function useAuth (): AuthContextValue {
  const value = useContext(AuthContext)
  if (!value) {
    throw new Error('useAuth must be used within AuthProvider')
  }
  return value
}
