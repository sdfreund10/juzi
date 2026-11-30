import { startSessionTiming } from './monitoring'
import { useEffect, useState } from 'preact/hooks'
import type { Difficulty } from './api'
import { useAuth } from './auth'
import { Brand } from './brand'
import { findOfflineDeck } from './offlineStore'
import { navigate } from './routes'
import { useCategory } from './useCategories'

type countKeys = `${Difficulty}_count`
const OPTIONS: { id: Difficulty; label: string; detail: string; countKey: countKeys }[] = [
  { id: 'novice', label: 'Novice', detail: 'HSK 1–2', countKey: 'novice_count' },
  {
    id: 'intermediate',
    label: 'Intermediate',
    detail: 'HSK 3–4',
    countKey: 'intermediate_count'
  },
  { id: 'advanced', label: 'Advanced', detail: 'HSK 5–6', countKey: 'advanced_count' },
  { id: 'expert', label: 'Expert', detail: 'HSK 7', countKey: 'expert_count' }
]

type DifficultyProperties = {
  categoryId: number
}

function sameDifficulties (
  selected: Set<Difficulty>,
  allowed: Set<Difficulty>
): boolean {
  if (selected.size !== allowed.size) return false
  for (const id of selected) {
    if (!allowed.has(id)) return false
  }
  return true
}

export function DifficultyStep ({ categoryId }: DifficultyProperties) {
  const { offline } = useAuth()
  const { category, ready, missing, error } = useCategory(categoryId)
  const cached = offline ? findOfflineDeck(categoryId) : null
  const allowed = cached ? new Set<Difficulty>(cached.difficulties) : null
  const [selected, setSelected] = useState<Set<Difficulty>>(() => new Set())

  useEffect(() => {
    if (missing) {
      navigate({ name: 'home' }, { replace: true })
    }
  }, [missing])

  useEffect(() => {
    if (!offline) return
    const entry = findOfflineDeck(categoryId)
    if (!entry) {
      navigate({ name: 'home' }, { replace: true })
      return
    }
    setSelected(new Set(entry.difficulties))
  }, [offline, categoryId])

  if (error) {
    return (
      <>
        <Brand />
        <div class='title-bar'>
          <h1 class='title'>Difficulty</h1>
          <button
            type='button'
            class='text-btn'
            onClick={() => navigate({ name: 'home' })}
          >
            Back
          </button>
        </div>
        <p class='error' role='alert' aria-live='polite'>
          {error}
        </p>
      </>
    )
  }

  if (!ready || !category) {
    return (
      <>
        <Brand />
        <p class='building-status'>Loading…</p>
      </>
    )
  }

  const selectedCategory = category

  function toggle (id: Difficulty) {
    if (allowed && !allowed.has(id)) return
    setSelected((previous) => {
      const next = new Set(previous)
      if (next.has(id)) {
        next.delete(id)
      } else {
        next.add(id)
      }
      return next
    })
  }

  function submit () {
    if (selected.size === 0) return
    if (allowed) {
      for (const id of allowed) {
        if (!selected.has(id)) return
      }
      for (const id of selected) {
        if (!allowed.has(id)) return
      }
    }
    if (!offline) startSessionTiming()
    navigate({
      name: 'session',
      categoryId: selectedCategory.id,
      difficulties: OPTIONS.map((opt) => opt.id).filter((id) => selected.has(id))
    })
  }

  return (
    <>
      <Brand />
      <div class='title-bar'>
        <h1 class='title'>Select Level(s)</h1>
        <button
          type='button'
          class='text-btn'
          onClick={() => navigate({ name: 'home' })}
        >
          Back
        </button>
      </div>
      <p class='subtitle'>{selectedCategory.name}</p>

      <section class='difficulty-grid' aria-label='Difficulty levels'>
        {OPTIONS.map((opt) => {
          const isSelected = selected.has(opt.id)
          const count = selectedCategory[opt.countKey]
          const enabled = allowed === null || allowed.has(opt.id)
          return (
            <button
              key={opt.id}
              type='button'
              class={`difficulty-option${isSelected ? ' selected' : ''}${enabled ? '' : ' unavailable'}`}
              aria-pressed={isSelected}
              disabled={!enabled}
              onClick={() => toggle(opt.id)}
            >
              <span class='g'>
                <b>{opt.label}</b>
                <span class='s'>
                  {enabled
                    ? (
                        <>
                          {opt.detail}
                          {typeof count === 'number' ? ` · ${count} words` : ''}
                        </>
                      )
                    : 'Not available offline'}
                </span>
              </span>
            </button>
          )
        })}
      </section>

      <div class='picker-actions'>
        <button
          type='button'
          class='cta'
          disabled={
            selected.size === 0 ||
            (allowed !== null && !sameDifficulties(selected, allowed))
          }
          onClick={submit}
        >
          {selected.size > 1
            ? `Start studying · ${selected.size} levels`
            : 'Start studying'}
        </button>
      </div>
    </>
  )
}
