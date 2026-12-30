import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, beforeEach, expect, test, vi } from 'vitest'

import { ThemeProvider } from '@/features/theme/ThemeProvider'
import { ThemeToggle } from '@/features/theme/ThemeToggle'

function mockSystemDark(matches: boolean) {
  vi.stubGlobal('matchMedia', (query: string) => ({
    matches,
    media: query,
    addEventListener: () => undefined,
    removeEventListener: () => undefined,
  }))
}

beforeEach(() => {
  window.localStorage.clear()
  document.documentElement.classList.remove('dark')
  mockSystemDark(false)
})
afterEach(() => vi.unstubAllGlobals())

function renderToggle() {
  return render(
    <ThemeProvider>
      <ThemeToggle />
    </ThemeProvider>,
  )
}

test('defaults to system and follows the OS preference', () => {
  mockSystemDark(true)
  renderToggle()
  expect(screen.getByLabelText('Theme')).toHaveValue('system')
  expect(document.documentElement).toHaveClass('dark')
})

test('choosing dark applies the class and persists the choice', async () => {
  renderToggle()
  await userEvent.setup().selectOptions(screen.getByLabelText('Theme'), 'dark')
  expect(document.documentElement).toHaveClass('dark')
  expect(window.localStorage.getItem('theme')).toBe('dark')
})

test('choosing light removes the dark class even when the OS prefers dark', async () => {
  mockSystemDark(true)
  renderToggle()
  await userEvent.setup().selectOptions(screen.getByLabelText('Theme'), 'light')
  expect(document.documentElement).not.toHaveClass('dark')
  expect(window.localStorage.getItem('theme')).toBe('light')
})

test('a stored preference is restored on the next load', () => {
  window.localStorage.setItem('theme', 'dark')
  renderToggle()
  expect(screen.getByLabelText('Theme')).toHaveValue('dark')
  expect(document.documentElement).toHaveClass('dark')
})

test('an invalid stored value falls back to system', () => {
  window.localStorage.setItem('theme', 'neon')
  renderToggle()
  expect(screen.getByLabelText('Theme')).toHaveValue('system')
})
