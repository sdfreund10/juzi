import { h, render } from 'preact'
import { act } from 'preact/test-utils'
import { afterEach, beforeEach, expect, it, vi } from 'vitest'
import { DeckComplete } from './deckComplete'

let host: HTMLDivElement

beforeEach(() => {
  host = document.createElement('div')
  document.body.append(host)
  vi.spyOn(globalThis, 'matchMedia').mockReturnValue({
    matches: false,
    media: '(prefers-reduced-motion: reduce)',
    onchange: null,
    addListener: () => {},
    removeListener: () => {},
    addEventListener: () => {},
    removeEventListener: () => {},
    dispatchEvent: () => false
  } as MediaQueryList)
})

afterEach(async () => {
  await act(() => render(null, host))
  host.remove()
  vi.restoreAllMocks()
})

it('hides the score label until the increase animation ends', async () => {
  await act(() => render(h(DeckComplete, { scoreIncrease: 4 }), host))
  const label = host.querySelector('.learner-score-increase-label')
  expect(label?.classList.contains('visible')).toBe(false)

  await act(() => {
    host.querySelector('.learner-score-increase-delta')
      ?.dispatchEvent(new Event('animationend'))
  })
  expect(label?.classList.contains('visible')).toBe(true)
})

it('shows no increase UI when scoreIncrease is null', async () => {
  await act(() => render(h(DeckComplete, { scoreIncrease: null }), host))
  expect(host.querySelector('.learner-score-increase')).toBeNull()
  expect(host.textContent).toContain('Deck complete')
})

it('keeps the back button mounted when the score arrives later', async () => {
  await act(() => render(h(DeckComplete, { scoreIncrease: null }), host))
  const back = host.querySelector('.cta')
  expect(back?.textContent).toBe('Back to decks')

  await act(() => render(h(DeckComplete, { scoreIncrease: 4 }), host))
  expect(host.querySelector('.cta')).toBe(back)
  expect(host.querySelector('.learner-score-increase-delta')?.textContent).toBe('+4')
})
