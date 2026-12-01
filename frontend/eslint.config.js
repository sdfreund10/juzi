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

// Lint policy (see lint CI rollout plan / Batch 5):
// - unicorn/no-null off: AGENTS.md uses null vs [] for unloaded category lists.
// - unicorn/filename-case off: repo stays camelCase; kebab renames are churn.
// - unicorn/name-replacements off: unicorn wants *Reference; AGENTS.md +
//   @eslint-react/naming-convention-ref-name require *Ref for useRef names.
// - unicorn/prefer-await off: fire-and-forget saves/prefetch/SW/mount loads are
//   product-chosen; awaiting would block UI or change control flow.
// - @eslint-react Context/use: Preact 10 keeps Provider + useContext (no R19 use).
// CI: npm run lint uses --max-warnings 0.
export default defineConfig([
  ...neostandard({ ts: true }),
  asWarnings(unicorn.configs.recommended),
  asWarnings(effect.configs.recommended),
  asWarnings(eslintReact.configs.recommended),
  {
    rules: {
      'unicorn/no-null': 'off',
      'unicorn/filename-case': 'off',
      'unicorn/name-replacements': 'off',
      'unicorn/prefer-await': 'off',
      '@eslint-react/no-context-provider': 'off',
      '@eslint-react/no-use-context': 'off'
    }
  },
  {
    // Test fixtures mutate module-level host/latest; CSRF tests set document.cookie.
    files: ['src/**/*.test.ts', 'src/**/*.test.tsx'],
    rules: {
      'unicorn/no-top-level-assignment-in-function': 'off',
      'unicorn/no-document-cookie': 'off'
    }
  },
  {
    // Intentional module counters / one-shot flags (prefetch, Sentry span, toast, nav).
    files: [
      'src/offlinePrefetch.ts',
      'src/monitoring.ts',
      'src/toast.tsx',
      'src/routes.ts'
    ],
    rules: {
      'unicorn/no-top-level-assignment-in-function': 'off'
    }
  }
])
