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

// Lint policy (see lint CI rollout plan):
// - unicorn/no-null off: AGENTS.md uses null vs [] for unloaded category lists.
// - unicorn/filename-case off: repo stays camelCase; kebab renames are churn.
// - unicorn/name-replacements off: unicorn wants *Reference; AGENTS.md +
//   @eslint-react/naming-convention-ref-name require *Ref for useRef names.
// - effect / @eslint-react stay warn until remaining debt is cleared; do not
//   flip --max-warnings 0 until then.
export default defineConfig([
  ...neostandard({ ts: true }),
  asWarnings(unicorn.configs.recommended),
  asWarnings(effect.configs.recommended),
  asWarnings(eslintReact.configs.recommended),
  {
    rules: {
      'unicorn/no-null': 'off',
      'unicorn/filename-case': 'off',
      'unicorn/name-replacements': 'off'
    }
  }
])
