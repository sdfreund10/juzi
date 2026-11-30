import { useEffect, useState } from 'preact/hooks'
import { navigate } from './routes'

function prefersReducedMotion (): boolean {
  return (
    typeof window !== 'undefined' &&
    globalThis.matchMedia('(prefers-reduced-motion: reduce)').matches
  )
}

export function DeckComplete ({ scoreIncrease }: { scoreIncrease: number | null }) {
  const isShowIncrease = scoreIncrease != null && scoreIncrease > 0
  const floored = isShowIncrease ? Math.floor(scoreIncrease) : 0
  const [showMeta, setShowMeta] = useState(() => !isShowIncrease || prefersReducedMotion())

  useEffect(() => {
    if (!isShowIncrease || prefersReducedMotion()) {
      setShowMeta(true)
      return
    }
    setShowMeta(false)
  }, [isShowIncrease])

  return (
    <section class='caught-up deck-complete'>
      <h1 class='caught-up-title'>Deck complete</h1>
      {isShowIncrease
        ? (
            <div
              class='learner-score-increase'
              aria-live='polite'
              aria-label={`Learner score increased by ${floored}`}
            >
              <p
                class={`learner-score-increase-delta${prefersReducedMotion() ? ' instant' : ''}`}
                onAnimationEnd={() => setShowMeta(true)}
              >
                +{floored}
              </p>
              <p class={`learner-score-increase-label${showMeta ? ' visible' : ''}`}>
                Learner score increased
              </p>
            </div>
          )
        : null}
      <div class='picker-actions'>
        <button type='button' class='cta' onClick={() => navigate({ name: 'home' })}>
          Back to decks
        </button>
      </div>
    </section>
  )
}
