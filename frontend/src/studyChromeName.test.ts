import { ESLint } from 'eslint'
import { describe, expect, it } from 'vitest'

function frontendRoot (): string {
  // happy-dom's URL resolves ".." on a file URL to "/".
  const path = decodeURIComponent(import.meta.url.replace(/^file:\/\//, ''))
  return path.replace(/\/src\/[^/]+$/, '')
}

const eslint = new ESLint({ cwd: frontendRoot() })

const lines = (...rows: string[]) => rows.join('\n')

async function studyChromeWarnings (source: string) {
  const [result] = await eslint.lintText(source, {
    filePath: 'src/StudyChromeFixture.tsx'
  })
  return result.messages.filter((message) => message.ruleId === 'no-restricted-syntax')
}

describe('study chrome names', () => {
  it('warns when a component name uses the banned word', async () => {
    const source = lines(
      'export function SittingHeader () {',
      '  return <section aria-label="Study session">Cards</section>',
      '}'
    )
    await expect(studyChromeWarnings(source)).resolves.toEqual([
      expect.objectContaining({
        ruleId: 'no-restricted-syntax',
        message: 'Name study chrome "session", not "sitting".'
      })
    ])
  })

  it('warns when JSX uses a component with the banned word', async () => {
    const source = lines(
      'export function SessionHeader () {',
      '  return <SittingPanel />',
      '}'
    )
    await expect(studyChromeWarnings(source)).resolves.toEqual([
      expect.objectContaining({
        ruleId: 'no-restricted-syntax',
        message: 'Name study chrome "session", not "sitting".'
      })
    ])
  })

  it('warns when an aria-label uses the banned word', async () => {
    const source = lines(
      'export function SessionHeader () {',
      '  return <section aria-label="End sitting">Cards</section>',
      '}'
    )
    await expect(studyChromeWarnings(source)).resolves.toEqual([
      expect.objectContaining({
        ruleId: 'no-restricted-syntax',
        message: 'Name study chrome "session", not "sitting".'
      })
    ])
  })

  it('warns when an aria-label template uses the banned word', async () => {
    const source = lines(
      'export function SessionHeader () {',
      '  return <section aria-label={`End sitting`}>Cards</section>',
      '}'
    )
    await expect(studyChromeWarnings(source)).resolves.toEqual([
      expect.objectContaining({
        ruleId: 'no-restricted-syntax',
        message: 'Name study chrome "session", not "sitting".'
      })
    ])
  })

  it('stays quiet for session chrome, including an ordinary string', async () => {
    const source = lines(
      'export function SessionHeader () {',
      '  const note = "sitting is not a component name"',
      '  return <section aria-label="Study session">{note}</section>',
      '}'
    )
    await expect(studyChromeWarnings(source)).resolves.toEqual([])
  })
})
