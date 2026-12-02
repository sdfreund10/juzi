import eslintReact from '@eslint-react/eslint-plugin'
import effect from 'eslint-plugin-react-you-might-not-need-an-effect'
import unicorn from 'eslint-plugin-unicorn'
import { defineConfig } from 'eslint/config'
import { neostandard } from 'neostandard'

function asWarnings (config) {
  if (!config?.rules) return config
  const rules = Object.fromEntries(
    Object.entries(config.rules).map(([name, value]) => {
      if (value === 'off' || value === 0) return [name, value]
      if (Array.isArray(value)) {
        const [, ...options] = value
        return [name, ['warn', ...options]]
      }
      return [name, 'warn']
    })
  )
  return { ...config, rules }
}

// AGENTS.md: name study chrome "session", not "sitting", in component names
// and aria-labels. Warn only; this does not change other rules' severity.
const studyChromeNameMessage = 'Name study chrome "session", not "sitting".'
const studyChromeNameBans = [
  'Identifier[name=/sitting/i]',
  'JSXIdentifier[name=/sitting/i]',
  'JSXAttribute[name.name="aria-label"] Literal[value=/sitting/i]',
  'JSXAttribute[name.name="aria-label"] TemplateElement[value.cooked=/sitting/i]'
].map((selector) => ({ selector, message: studyChromeNameMessage }))

// CI: npm run lint uses --max-warnings 0. Each `off` below names the rule in
// plain language and why we leave it disabled.
export default defineConfig([
  ...neostandard({ ts: true }),
  asWarnings(unicorn.configs.recommended),
  asWarnings(effect.configs.recommended),
  asWarnings(eslintReact.configs.recommended),
  {
    rules: {
      // no-null: ban `null` — AGENTS.md uses null vs [] for unloaded categories.
      'unicorn/no-null': 'off',
      // filename-case: force kebab-case files — repo stays camelCase on purpose.
      'unicorn/filename-case': 'off',
      // name-replacements: rename Ref→Reference — AGENTS.md + @eslint-react
      // require useRef names to end in Ref.
      'unicorn/name-replacements': 'off',
      // prefer-await: ban .then/.catch — fire-and-forget saves, prefetch, SW
      // register, and mount loads are intentional; awaiting would block UI.
      'unicorn/prefer-await': 'off',
      // no-context-provider: prefer <Context> over <Context.Provider> — Preact
      // 10 still uses Provider (no React 19 Context-as-provider).
      '@eslint-react/no-context-provider': 'off',
      // no-use-context: prefer `use()` over useContext — Preact 10 has no `use`.
      '@eslint-react/no-use-context': 'off'
    }
  },
  {
    files: ['src/**/*.test.ts', 'src/**/*.test.tsx'],
    rules: {
      // no-top-level-assignment-in-function: assigning module `host`/`latest`
      // from beforeEach is normal vitest fixture setup.
      'unicorn/no-top-level-assignment-in-function': 'off',
      // no-document-cookie: ban document.cookie — CSRF tests must set csrftoken.
      'unicorn/no-document-cookie': 'off'
    }
  },
  {
    files: [
      'src/offlinePrefetch.ts',
      'src/monitoring.ts',
      'src/toast.tsx',
      'src/routes.ts'
    ],
    rules: {
      // no-top-level-assignment-in-function: module counters/flags (prefetch
      // generation, Sentry span, toast handler, replace-nav bit) are intentional.
      'unicorn/no-top-level-assignment-in-function': 'off'
    }
  },
  {
    rules: {
      'no-restricted-syntax': ['warn', ...studyChromeNameBans]
    }
  }
])
