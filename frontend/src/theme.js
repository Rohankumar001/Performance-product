import { reactive } from 'vue'

export const themeState = reactive({
  mode: 'light',
  accent: 'indigo',
})

export const ACCENTS = [
  { id: 'indigo', name: 'Royal Indigo', hex: '#2563EB' },
  { id: 'emerald', name: 'Emerald', hex: '#059669' },
  { id: 'violet', name: 'Violet', hex: '#7C3AED' },
  { id: 'amber', name: 'Amber', hex: '#D97706' },
]

export function initTheme() {
  const mode = localStorage.getItem('pp_theme_mode') || 'light'
  const accent = localStorage.getItem('pp_theme_accent') || 'indigo'
  themeState.mode = mode
  themeState.accent = accent
  applyTheme(mode, accent)
}

export function toggleThemeMode() {
  const next = themeState.mode === 'dark' ? 'light' : 'dark'
  setThemeMode(next)
}

export function setThemeMode(mode) {
  themeState.mode = mode
  localStorage.setItem('pp_theme_mode', mode)
  applyTheme(mode, themeState.accent)
}

export function setThemeAccent(accent) {
  themeState.accent = accent
  localStorage.setItem('pp_theme_accent', accent)
  applyTheme(themeState.mode, accent)
}

function applyTheme(mode, accent) {
  if (typeof document !== 'undefined') {
    document.documentElement.setAttribute('data-theme', mode)
    document.documentElement.setAttribute('data-accent', accent)
  }
}
