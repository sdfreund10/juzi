import { ESLint } from 'eslint'
import { describe, expect, it } from 'vitest'

const sourcePath = decodeURIComponent(new URL(import.meta.url).pathname)
const frontendRoot = sourcePath.slice(0, sourcePath.lastIndexOf('/src/'))
const eslint = new ESLint({
  cwd: frontendRoot,
  overrideConfigFile: `${frontendRoot}/eslint.config.js`
})

async function restrictedImports (code: string) {
  const [result] = await eslint.lintText(code, {
    filePath: `${frontendRoot}/src/snippet.ts`
  })
  return (result?.messages ?? []).filter((message) => message.ruleId === 'no-restricted-imports')
}

describe('vite-plugin-pwa import ban', () => {
  it('warns on an import of vite-plugin-pwa', async () => {
    const messages = await restrictedImports("import { VitePWA } from 'vite-plugin-pwa'\n")

    expect(messages).toHaveLength(1)
    expect(messages[0]?.severity).toBe(1)
    expect(messages[0]?.message).toContain('vite-plugin-pwa')
  })

  it('stays quiet on another vite import', async () => {
    const messages = await restrictedImports("import { defineConfig } from 'vite'\n")

    expect(messages).toEqual([])
  })
})
