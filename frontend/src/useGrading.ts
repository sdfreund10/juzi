import { useMemo, useRef, useState } from 'preact/hooks'
import {
  ApiError,
  rateCard,
  recordDeckCompletion,
  undoRating,
  type CardProgress,
  type Difficulty,
  type StudyCard
} from './api'
import { gradeEasy, gradeHard } from './studyCard'
import {
  emptyProgress,
  recordEasy,
  recordHard,
  type SessionProgress
} from './studyProgress'
import { showToast } from './toast'

function progressAfterHard (progress: CardProgress, lastPracticedAt: string): CardProgress {
  return {
    ...progress,
    easy_streak: 0,
    due_on: lastPracticedAt.slice(0, 10),
    last_practiced_at: lastPracticedAt
  }
}

export function useGrading (
  cards: StudyCard[],
  {
    shouldPersist = true,
    difficulties
  }: {
    shouldPersist?: boolean
    difficulties: Difficulty[]
  }
) {
  type RatingCheckpoint = {
    queue: StudyCard[]
    progress: SessionProgress
    card: StudyCard
    lastPracticedAt: string
    savedRating: Promise<void>
  }
  const [queue, setQueue] = useState<StudyCard[]>(() => [...cards])
  const [progress, setProgress] = useState(emptyProgress)
  // Right now just store one checkpoint for the latest graded card.
  const [checkpoint, setCheckpoint] = useState<RatingCheckpoint | null>(null)
  const [scoreIncrease, setScoreIncrease] = useState<number | null>(null)
  const [undoing, setUndoing] = useState(false)
  const undoInFlightRef = useRef(false)
  // Pending serves as a request queue. Append new requests by chaining via a then().
  const pendingSaveRef = useRef<Promise<void>>(Promise.resolve())
  const completionClientId = useMemo(() => crypto.randomUUID(), [])

  function grade (card: StudyCard, isHard: boolean) {
    if (undoInFlightRef.current) return

    const lastPracticedAt = new Date().toISOString()

    const savedRating = shouldPersist
      ? pendingSaveRef.current.then(() =>
        rateCard(card.word_id, isHard ? 'hard' : 'easy', lastPracticedAt)
      )
      : Promise.resolve()
    if (shouldPersist) {
      // Keep saves ordered without making the learner wait before the next card.
      pendingSaveRef.current = savedRating.catch(() => {
        setCheckpoint((current) => current?.savedRating === savedRating ? null : current)
      })
    }

    const nextQueue = isHard
      ? gradeHard([
        {
          ...card,
          progress: progressAfterHard(card.progress, lastPracticedAt)
        },
        ...queue.slice(1)
      ])
      : gradeEasy(queue)

    setCheckpoint({ queue, progress, card, lastPracticedAt, savedRating })
    setProgress((current) =>
      isHard ? recordHard(current, card.word_id) : recordEasy(current, card.word_id)
    )
    setQueue(nextQueue)

    if (shouldPersist && nextQueue.length === 0) {
      savedRating
        .then(() =>
          recordDeckCompletion({
            difficulties,
            clientId: completionClientId
          })
        )
        .then((result) => {
          if (result.points > 0) setScoreIncrease(result.points)
        })
        .catch(() => {
          // Rating failures already toast; completion failure stays silent.
        })
    }
  }

  async function undo (): Promise<{ success: boolean }> {
    if (!checkpoint || undoInFlightRef.current) return { success: false }

    undoInFlightRef.current = true
    setUndoing(true)
    try {
      if (shouldPersist) {
        try {
          // Wait for the rating to be saved before attempting to undo.
          await checkpoint.savedRating
        } catch {
          return { success: false }
        }
        await undoRating(
          checkpoint.card.word_id,
          checkpoint.lastPracticedAt,
          checkpoint.card.progress
        )
      }
      setQueue(checkpoint.queue)
      setProgress(checkpoint.progress)
      setCheckpoint(null)
      return { success: true }
    } catch (error) {
      showToast(
        error instanceof ApiError && error.status === 409
          ? 'A newer rating was saved. This rating can’t be undone.'
          : 'Couldn’t undo the rating. Try again.'
      )
      return { success: false }
    } finally {
      undoInFlightRef.current = false
      setUndoing(false)
    }
  }

  return {
    queue,
    progress,
    canUndo: checkpoint !== null,
    undoing,
    scoreIncrease,
    grade,
    undo
  }
}
