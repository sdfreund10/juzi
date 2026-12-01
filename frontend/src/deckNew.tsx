import { useEffect, useLayoutEffect, useRef, useState } from 'preact/hooks'
import { ApiError, buildDeck, type DeckSize } from './api'
import { useAuth } from './auth'
import { Brand } from './brand'
import { navigate } from './routes'

const SIZES: DeckSize[] = [20, 40, 60]
const NO_MATCH = 'No matching words.'
const UNAVAILABLE = 'Could not build a deck. Try again.'

function fitPrompt (element: HTMLTextAreaElement) {
  element.style.height = 'auto'
  const next = element.scrollHeight
  if (next > 0) element.style.height = `${next}px`
}

export function DeckNew () {
  const { clearUser } = useAuth()
  const [prompt, setPrompt] = useState('')
  const [size, setSize] = useState<DeckSize>(40)
  const [error, setError] = useState<string | null>(null)
  const [submitting, setSubmitting] = useState(false)
  const aliveRef = useRef(true)
  const promptRef = useRef<HTMLTextAreaElement>(null)

  useLayoutEffect(() => {
    const element = promptRef.current
    if (element) fitPrompt(element)
  }, [prompt])

  useEffect(() => {
    return () => {
      aliveRef.current = false
    }
  }, [])

  async function onSubmit (event: Event) {
    event.preventDefault()
    const trimmed = prompt.trim()
    if (!trimmed || submitting) return
    setError(null)
    setSubmitting(true)
    try {
      const deck = await buildDeck(trimmed, size)
      if (!aliveRef.current) return
      if (!Number.isSafeInteger(deck.id) || deck.id < 1) {
        setError(UNAVAILABLE)
        return
      }
      navigate({ name: 'session-new', categoryId: deck.id }, { replace: true })
    } catch (error_) {
      if (!aliveRef.current) return
      if (error_ instanceof ApiError && error_.status === 401) {
        clearUser()
        return
      }
      setError(
        error_ instanceof ApiError && error_.message === NO_MATCH ? NO_MATCH : UNAVAILABLE
      )
    } finally {
      if (aliveRef.current) setSubmitting(false)
    }
  }

  return (
    <>
      <Brand />
      <div class='title-bar'>
        <h1 class='title'>New deck</h1>
        <button
          type='button'
          class='text-btn'
          onClick={() => navigate({ name: 'home' })}
        >
          Back
        </button>
      </div>

      <form class='deck-form' onSubmit={(event) => { onSubmit(event).catch(() => {}) }}>
        <label class='deck-prompt'>
          <span>What do you want to prepare for?</span>
          <textarea
            ref={promptRef}
            name='prompt'
            rows={1}
            required
            value={prompt}
            disabled={submitting}
            onInput={(event) => setPrompt((event.target as HTMLTextAreaElement).value)}
          />
        </label>

        <fieldset class='deck-size' disabled={submitting}>
          <legend>Size</legend>
          <div class='deck-size-options'>
            {SIZES.map((option) => (
              <label key={option} class={option === size ? 'selected' : ''}>
                <input
                  type='radio'
                  name='size'
                  value={String(option)}
                  checked={option === size}
                  onChange={() => setSize(option)}
                />
                {option}
              </label>
            ))}
          </div>
        </fieldset>

        {submitting && (
          <p class='deck-status' role='status'>
            Choosing words…
          </p>
        )}
        {error && (
          <p class='error' role='alert' aria-live='polite'>
            {error}
          </p>
        )}

        <div class='picker-actions deck-actions'>
          <button type='submit' class='cta' disabled={submitting}>
            Build
          </button>
          <button
            type='button'
            class='text-btn'
            onClick={() => navigate({ name: 'home' })}
          >
            Cancel
          </button>
        </div>
      </form>
    </>
  )
}
