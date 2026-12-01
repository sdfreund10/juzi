import { useState } from 'preact/hooks'
import { ApiError, logout } from './api'
import { useAuth } from './auth'
import { isIosDevice, isStandaloneDisplay } from './platform'
import { navigate } from './routes'

export function SessionFooter () {
  const { user, offline, clearUser } = useAuth()
  const [error, setError] = useState<string | null>(null)
  const [signingOut, setSigningOut] = useState(false)

  if (!user) return null

  const showInstallLink = isIosDevice() && !isStandaloneDisplay()

  async function onSignOut () {
    if (offline) return
    setError(null)
    setSigningOut(true)
    try {
      await logout()
      clearUser()
      navigate({ name: 'home' }, { replace: true })
    } catch (error_) {
      if (error_ instanceof ApiError && error_.status === 401) {
        clearUser()
        navigate({ name: 'home' }, { replace: true })
        return
      }
      setError('Could not sign out. Try again.')
    } finally {
      setSigningOut(false)
    }
  }

  return (
    <>
      {error && (
        <p class='error' role='alert' aria-live='polite'>
          {error}
        </p>
      )}
      <footer class='session-footer'>
        {showInstallLink && (
          <button
            type='button'
            class='link-btn'
            onClick={() => navigate({ name: 'install' })}
          >
            Add to Home Screen
          </button>
        )}
        <button
          type='button'
          class='link-btn'
          disabled={offline}
          onClick={() => navigate({ name: 'proficiency' })}
        >
          Proficiency level
        </button>
        <button
          type='button'
          class='link-btn'
          onClick={onSignOut}
          disabled={offline || signingOut}
        >
          {signingOut ? 'Signing out…' : 'Sign out'}
        </button>
      </footer>
    </>
  )
}
