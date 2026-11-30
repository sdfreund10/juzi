import { useEffect, useRef, useState } from 'preact/hooks'
import { ApiError, login, type AuthUser } from './api'
import { Brand } from './brand'

type LoginProperties = {
  onSuccess: (user: AuthUser) => void
  bootError?: string | null
}

export function Login ({ onSuccess, bootError = null }: LoginProperties) {
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState<string | null>(null)
  const [submitting, setSubmitting] = useState(false)
  const emailRef = useRef<HTMLInputElement>(null)

  useEffect(() => {
    emailRef.current?.focus()
  }, [])

  async function onSubmit (event: Event) {
    event.preventDefault()
    setError(null)
    setSubmitting(true)
    try {
      const user = await login(email.trim(), password)
      onSuccess(user)
    } catch (error_) {
      setError(
        error_ instanceof ApiError && error_.status === 400
          ? error_.message
          : 'Could not sign in. Try again.'
      )
    } finally {
      setSubmitting(false)
    }
  }

  const banner = error ?? bootError

  return (
    <main class='app'>
      <Brand />
      <h1 class='title'>Sign in</h1>
      <p class='lede'>Sign in to continue studying.</p>

      <form class='login-form' onSubmit={onSubmit}>
        <label>
          <span>Email</span>
          <input
            ref={emailRef}
            type='email'
            name='email'
            autocomplete='email'
            required
            value={email}
            onInput={(event) => setEmail((event.target as HTMLInputElement).value)}
          />
        </label>
        <label>
          <span>Password</span>
          <input
            type='password'
            name='password'
            autocomplete='current-password'
            required
            value={password}
            onInput={(event) => setPassword((event.target as HTMLInputElement).value)}
          />
        </label>
        {banner && (
          <p class='error' role='alert' aria-live='polite'>
            {banner}
          </p>
        )}
        <button type='submit' class='cta' disabled={submitting}>
          {submitting ? 'Signing in…' : 'Sign in'}
        </button>
      </form>
    </main>
  )
}
