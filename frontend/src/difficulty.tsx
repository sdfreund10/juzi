import { startSessionTiming } from './monitoring'
import { useState } from 'preact/hooks'
import type { Category, Difficulty } from './api'
import { useAuth } from './auth'
import { Brand } from './brand'
import { findOfflineDeck } from './offlineStore'
import { RedirectHome } from './redirectHome'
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

function areSameDifficulties (
  selected: Set<Difficulty>,
  allowed: Set<Difficulty>
): boolean {
  if (selected.size !== allowed.size) return false
  for (const id of selected) {
    if (!allowed.has(id)) return false
  }
  return true
}

function DifficultyChooser ({
  category,
  offline,
  allowed,
  initialSelected
}: {
  category: Category
  offline: boolean
  allowed: Set<Difficulty> | null
  initialSelected: Difficulty[]
}) {
  const [selected, setSelected] = useState<Set<Difficulty>>(
    () => new Set(initialSelected)
  )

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
      categoryId: category.id,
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
      <p class='subtitle'>{category.name}</p>

      <section class='difficulty-grid' aria-label='Difficulty levels'>
        {OPTIONS.map((opt) => {
          const isSelected = selected.has(opt.id)
          const count = category[opt.countKey]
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
            (allowed !== null && !areSameDifficulties(selected, allowed))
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

export function DifficultyStep ({ categoryId }: DifficultyProperties) {
  const { offline } = useAuth()
  const { category, ready, missing, error } = useCategory(categoryId)
  const cached = offline ? findOfflineDeck(categoryId) : null
  const offlineMissing = offline && cached === null

  if (missing || offlineMissing) {
    return <RedirectHome />
  }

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

  const seedKey = cached
    ? `offline:${categoryId}:${cached.difficulties.join(',')}`
    : `online:${categoryId}`

  return (
    <DifficultyChooser
      key={seedKey}
      category={category}
      offline={offline}
      allowed={cached ? new Set(cached.difficulties) : null}
      initialSelected={cached ? cached.difficulties : []}
    />
  )
}
