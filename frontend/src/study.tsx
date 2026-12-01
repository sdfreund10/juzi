import { useEffect, useLayoutEffect, useRef, useState } from 'preact/hooks'
import { finishSessionTiming, startSessionTiming, withSessionTiming } from './monitoring'
import {
  ApiError,
  createSession,
  flagWord,
  type Difficulty,
  type FlagReason,
  type StudySession
} from './api'
import { useAuth } from './auth'
import { brandMarkSource } from './brandMark.ts'
import { CaughtUp } from './caughtUp'
import { DeckComplete } from './deckComplete'
import {
  beginLearnerSessionBuild,
  endLearnerSessionBuild
} from './offlinePrefetch'
import { cacheOfflineDeck, findOfflineDeck } from './offlineStore'
import { RedirectHome } from './redirectHome'
import { DIFFICULTY_ORDER, navigate } from './routes'
import {
  cardPrompt,
  cardReveal,
  highlightHeadword,
  type DisplayBlock,
  type DisplayLine
} from './studyCard'
import { StudyProgress } from './studyProgress'
import { useCategory } from './useCategories'
import { useGrading } from './useGrading'

const FLAG_REASONS: { value: FlagReason, label: string }[] = [
  { value: 'wrong_deck', label: 'Wrong deck' },
  { value: 'bad_translation', label: 'Bad translation' },
  { value: 'bad_example', label: 'Bad example' },
  { value: 'other', label: 'Other' }
]

function focusFlagModal (node: HTMLDivElement | null) {
  node?.focus()
}

type StudyProperties = {
  categoryId: number
  difficulties: Difficulty[]
}

function lineClass (
  line: DisplayLine,
  face: 'prompt' | 'answer',
  blockRole: DisplayBlock['role']
): string {
  const parts = [
    face === 'prompt' ? 'prompt-line' : 'answer-line',
    line.kind
  ]
  if (line.kind === 'chinese') parts.push('zh')
  if (blockRole === 'example') parts.push('example')
  return parts.join(' ')
}

function LineText ({
  line,
  blockRole,
  headword
}: {
  line: DisplayLine
  blockRole: DisplayBlock['role']
  headword: string
}) {
  if (blockRole !== 'example' || line.kind !== 'chinese') {
    return line.text
  }
  let offset = 0
  return highlightHeadword(line.text, headword).map((segment) => {
    const key = `${offset}:${segment.text}`
    offset += segment.text.length
    return segment.focus
      ? (
          <span key={key} class='example-focus'>
            {segment.text}
          </span>
        )
      : (
          <span key={key}>{segment.text}</span>
        )
  })
}

function DisplayBlocks ({
  blocks,
  face,
  headword
}: {
  blocks: DisplayBlock[]
  face: 'prompt' | 'answer'
  headword: string
}) {
  return (
    <div
      class={
        face === 'prompt' ? 'prompt-block' : 'answer study-answer-enter'
      }
    >
      {blocks.map((block) => {
        const isPaired =
          block.role === 'word' &&
          block.lines.length === 2 &&
          block.lines[0]?.kind === 'chinese' &&
          block.lines[1]?.kind === 'pinyin'
        const linesBody = block.lines.map((line) => (
          <p
            key={`${block.role}-${line.kind}-${line.text}`}
            class={lineClass(line, face, block.role)}
          >
            <LineText
              line={line}
              blockRole={block.role}
              headword={headword}
            />
          </p>
        ))
        return (
          <div
            key={`${block.role}-${block.lines.map((l) => l.text).join('|')}`}
            class={`card-block card-block-${block.role}`}
          >
            {isPaired ? <div class='prompt-pair'>{linesBody}</div> : linesBody}
          </div>
        )
      })}
    </div>
  )
}

function StudySessionView ({
  session,
  offline
}: {
  session: StudySession
  offline: boolean
}) {
  const [revealed, setRevealed] = useState(false)
  const { queue, progress, canUndo, undoing, scoreIncrease, grade, undo } = useGrading(
    session.cards,
    { shouldPersist: !offline, difficulties: session.difficulties }
  )

  const bodyRef = useRef<HTMLDivElement>(null)

  const card = queue[0]
  const isDone = !card
  const wordId = card?.word_id ?? null
  const [flagWordId, setFlagWordId] = useState(wordId)
  const [flagged, setFlagged] = useState(false)
  const [confirmFlag, setConfirmFlag] = useState(false)

  if (wordId !== flagWordId) {
    setFlagWordId(wordId)
    setFlagged(false)
    setConfirmFlag(false)
  }

  useLayoutEffect(() => {
    if (bodyRef.current) bodyRef.current.scrollTop = 0
  }, [card, revealed])

  function onGrade (isHard: boolean) {
    if (!card || !revealed || undoing) return
    grade(card, isHard)
    setRevealed(false)
    setConfirmFlag(false)
  }

  async function onUndo () {
    setConfirmFlag(false)
    const { success } = await undo()
    if (success) {
      setRevealed(true)
    }
  }

  function onFlag () {
    if (offline || !card || flagged || undoing) return
    setConfirmFlag(true)
  }

  function onConfirmFlag (reason: FlagReason) {
    if (offline || !card || flagged || undoing) return
    const flaggedWordId = card.word_id
    setConfirmFlag(false)
    flagWord(flaggedWordId, reason)
      .then(() => setFlagged(true))
      .catch(() => {
        // flagWord shows the failure toast.
      })
  }

  return (
    <div class={`study-shell${revealed && !isDone ? ' revealed' : ''}`}>
      <div class='study-top'>
        <StudyProgress total={session.total} progress={progress} />
        <div class='study-top-bar'>
          <p class='study-category'>
            <img
              class='brand-mark study-mark'
              src={brandMarkSource}
              alt=''
              width='22'
              height='22'
            />
            <span class='study-category-name'>{session.category.name}</span>
          </p>
          <button
            type='button'
            class='text-btn study-close'
            aria-label='Exit'
            onClick={() => navigate({ name: 'home' })}
          >
            ×
          </button>
        </div>
      </div>

      <div class='study-actions' role='group' aria-label='Card actions'>
        <button
          type='button'
          class='study-action study-undo'
          aria-label='Undo last rating'
          disabled={!canUndo || undoing}
          onClick={onUndo}
        >
          <svg
            width='16'
            height='16'
            viewBox='0 0 24 24'
            fill='none'
            stroke='currentColor'
            stroke-width='1.5'
            stroke-linecap='round'
            stroke-linejoin='round'
            aria-hidden='true'
          >
            <path d='M9 4 4 9l5 5M4 9h10a6 6 0 0 1 0 12h-3' />
          </svg>
          {undoing ? 'Undoing…' : 'Undo'}
        </button>
        {revealed && !isDone && !offline
          ? (
              <button
                type='button'
                class='study-action study-flag'
                aria-label={flagged ? 'Flagged for review' : 'Flag for review'}
                aria-pressed={flagged}
                disabled={flagged || undoing}
                onClick={onFlag}
              >
                <img
                  class='study-flag-icon'
                  src={flagged ? '/icons/flag-filled.png' : '/icons/flag-outline.png'}
                  alt=''
                  width='14'
                  height='14'
                />
              </button>
            )
          : null}
      </div>

      {isDone
        ? (
            <div key='deck-complete' class='study-body study-card-enter'>
              <DeckComplete scoreIncrease={scoreIncrease} />
            </div>
          )
        : (
            <>
              <div
                key={card.word_id}
                class={`study-body study-card-enter${revealed ? '' : ' reveal-target'}`}
                ref={bodyRef}
                role={revealed ? 'region' : 'button'}
                aria-label={revealed ? 'Study card' : undefined}
                tabIndex={0}
                onClick={revealed ? undefined : () => setRevealed(true)}
                onKeyDown={
                  revealed
                    ? undefined
                    : (event) => {
                        if (!(event.key === 'Enter' || event.key === ' ')) {
                          return
                        }

                        event.preventDefault()
                        setRevealed(true)
                      }
                }
              >
                <DisplayBlocks
                  blocks={cardPrompt(card)}
                  face='prompt'
                  headword={card.answer_chinese}
                />
                {revealed
                  ? (
                      <DisplayBlocks
                        blocks={cardReveal(card)}
                        face='answer'
                        headword={card.answer_chinese}
                      />
                    )
                  : (
                      <p class='hint'>Tap anywhere to reveal</p>
                    )}
              </div>
              {revealed
                ? (
                    <>
                      <div class='grade-zones' aria-label='Grade card'>
                        <button
                          type='button'
                          class='grade-zone hard'
                          disabled={undoing}
                          onClick={() => onGrade(true)}
                        >
                          Hard
                          <small>back soon</small>
                        </button>
                        <button
                          type='button'
                          class='grade-zone easy'
                          disabled={undoing}
                          onClick={() => onGrade(false)}
                        >
                          Easy
                          <small>later</small>
                        </button>
                      </div>
                      {confirmFlag
                        ? (
                            <div
                              ref={focusFlagModal}
                              class='study-flag-confirm study-flag-enter'
                              role='dialog'
                              aria-modal='true'
                              aria-labelledby='flag-confirm-copy'
                              tabIndex={-1}
                              onClick={() => setConfirmFlag(false)}
                              onKeyDown={(event) => {
                                if (event.key === 'Escape') {
                                  setConfirmFlag(false)
                                }
                              }}
                            >
                              <div
                                class='study-flag-confirm-panel'
                                onClick={(event) => event.stopPropagation()}
                              >
                                <p id='flag-confirm-copy'>What's wrong with this card?</p>
                                <div class='study-flag-confirm-actions'>
                                  {FLAG_REASONS.map(({ value, label }) => (
                                    <button
                                      key={value}
                                      type='button'
                                      class='btn study-flag-reason'
                                      onClick={() => onConfirmFlag(value)}
                                    >
                                      {label}
                                    </button>
                                  ))}
                                  <button
                                    type='button'
                                    class='btn ghost'
                                    onClick={() => setConfirmFlag(false)}
                                  >
                                    Cancel
                                  </button>
                                </div>
                              </div>
                            </div>
                          )
                        : null}
                    </>
                  )
                : null}
            </>
          )}
    </div>
  )
}

export function Study ({ categoryId, difficulties }: StudyProperties) {
  type OnlineStudy = {
    requestKey: string
    session: StudySession | null
    error: string | null
    empty: boolean
  }
  const { offline } = useAuth()
  const { category, ready, missing, error: categoryError } = useCategory(categoryId)
  const difficultyKey = difficulties.join(',')
  const requestKey = [
    String(ready),
    String(missing),
    categoryError ?? '',
    String(categoryId),
    difficultyKey,
    String(offline)
  ].join('|')

  const [online, setOnline] = useState<OnlineStudy>({
    requestKey,
    session: null,
    error: null,
    empty: false
  })

  if (online.requestKey !== requestKey) {
    setOnline({
      requestKey,
      session: null,
      error: null,
      empty: false
    })
  }

  const offlineEntry =
    offline && ready && !missing && !categoryError
      ? findOfflineDeck(categoryId, difficulties)
      : null
  const session = offline
    ? (offlineEntry?.session ?? null)
    : (online.requestKey === requestKey ? online.session : null)
  const error = offline || online.requestKey !== requestKey ? null : online.error
  const empty = offline || online.requestKey !== requestKey ? false : online.empty
  const offlineMissing = offline && ready && !missing && !categoryError && offlineEntry === null

  useLayoutEffect(() => {
    if (offline) return
    startSessionTiming()
    return () => finishSessionTiming('cancelled')
  }, [offline, categoryId, difficultyKey])

  useLayoutEffect(() => {
    if (offline) return
    if (session) finishSessionTiming('ready')
    else if (empty) finishSessionTiming('empty')
    else if (error || categoryError || missing) finishSessionTiming('failed')
  }, [offline, session, empty, error, categoryError, missing])

  useEffect(() => {
    if (!ready || missing || categoryError || offline) return

    const selected = new Set(difficultyKey.split(',').filter(Boolean))
    const buildDifficulties = DIFFICULTY_ORDER.filter((id) => selected.has(id))
    let isCancelled = false

    async function build () {
      beginLearnerSessionBuild()
      try {
        const next = await withSessionTiming(() =>
          createSession(categoryId, buildDifficulties)
        )
        if (isCancelled) return
        if (next.cards.length === 0) {
          setOnline({
            requestKey,
            session: null,
            error: null,
            empty: true
          })
          return
        }
        cacheOfflineDeck(next, 'studied')
        setOnline({
          requestKey,
          session: next,
          error: null,
          empty: false
        })
      } catch (error_) {
        if (isCancelled) return
        if (
          error_ instanceof ApiError &&
          error_.status === 400 &&
          /no cards/i.test(error_.message)
        ) {
          setOnline({
            requestKey,
            session: null,
            error: null,
            empty: true
          })
          return
        }
        const message =
          error_ instanceof ApiError && error_.message
            ? error_.message
            : 'Could not build deck. Try again.'
        setOnline({
          requestKey,
          session: null,
          error: message,
          empty: false
        })
      } finally {
        endLearnerSessionBuild()
      }
    }

    build().catch(() => {})
    return () => {
      isCancelled = true
    }
  }, [ready, missing, categoryError, categoryId, difficultyKey, offline, requestKey])

  if (missing || offlineMissing) {
    return <RedirectHome />
  }

  if (categoryError) {
    return (
      <>
        <h1 class='title'>Building deck</h1>
        <p class='error' role='alert' aria-live='polite'>
          {categoryError}
        </p>
        <div class='picker-actions'>
          <button
            type='button'
            class='cta'
            onClick={() => navigate({ name: 'home' }, { replace: true })}
          >
            Back
          </button>
        </div>
      </>
    )
  }

  if (!ready || !category) {
    return <p class='building-status'>Loading…</p>
  }

  if (empty) {
    return <CaughtUp />
  }

  if (error) {
    return (
      <>
        <h1 class='title'>Building deck</h1>
        <p class='subtitle'>{category.name}</p>
        <p class='error' role='alert' aria-live='polite'>
          {error}
        </p>
        <div class='picker-actions'>
          <button
            type='button'
            class='cta'
            onClick={() =>
              navigate(
                { name: 'session-new', categoryId: category.id },
                { replace: true }
              )}
          >
            Back
          </button>
        </div>
      </>
    )
  }

  if (!session) {
    return (
      <>
        <h1 class='title'>Building deck</h1>
        <p class='subtitle'>{category.name}</p>
        <p class='building-status' aria-live='polite'>
          Gathering cards…
        </p>
      </>
    )
  }

  return <StudySessionView session={session} offline={offline} />
}
