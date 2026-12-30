import { THEMES, isTheme, type Theme } from '@/features/theme/theme'
import { useTheme } from '@/features/theme/theme-context'

const LABELS: Record<Theme, string> = { light: 'Light', dark: 'Dark', system: 'System' }

export function ThemeToggle() {
  const { theme, setTheme } = useTheme()
  return (
    <select
      aria-label="Theme"
      className="h-8 rounded-lg border border-input bg-transparent px-2 text-sm dark:bg-input/30"
      value={theme}
      onChange={(event) => {
        if (isTheme(event.target.value)) setTheme(event.target.value)
      }}
    >
      {THEMES.map((value) => (
        <option key={value} value={value}>
          {LABELS[value]}
        </option>
      ))}
    </select>
  )
}
