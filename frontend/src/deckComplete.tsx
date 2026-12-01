import { useState } from 'preact/hooks'
import { navigate } from './routes'

function doesPreferReducedMotion (): boolean {
  return (
    typeof window !== 'undefined' &&
    globalThis.matchMedia('(prefers-reduced-motion: reduce)').matches
  )
}

function ScoreIncrease ({ points }: { points: number }) {
  const floored = Math.floor(points)
  const [showMeta, setShowMeta] = useState(() => doesPreferReducedMotion())

  return (
    <div
      class='learner-score-increase'
      aria-live='polite'
      aria-label={`Learner score increased by ${floored}`}
    >
      <p
        class={`learner-score-increase-delta${doesPreferReducedMotion() ? ' instant' : ''}`}
        onAnimationEnd={() => setShowMeta(true)}
      >
        +{floored}
      </p>
      <p class={`learner-score-increase-label${showMeta ? ' visible' : ''}`}>
        Learner score increased
      </p>
    </div>
  )
}

export function DeckComplete ({ scoreIncrease }: { scoreIncrease: number | null }) {
  const isShowIncrease = scoreIncrease != null && scoreIncrease > 0

  return (
    <section class='caught-up deck-complete'>
      <h1 class='caught-up-title'>Deck complete</h1>
      {isShowIncrease
        ? <ScoreIncrease key={scoreIncrease} points={scoreIncrease} />
        : null}
      <div class='picker-actions'>
        <button type='button' class='cta' onClick={() => navigate({ name: 'home' })}>
          Back to decks
        </button>
      </div>
    </section>
  )
}
