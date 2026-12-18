export type ThemeName = 'violet' | 'blue' | 'green' | 'amber' | 'rose' | 'cyan'
export type Mode = 'dark' | 'light'

export interface ThemeOption {
  id: ThemeName
  label: string
  brand: string
  brandDeep: string
  onAccent: string
}

export interface StoredTheme {
  name: ThemeName
  mode: Mode
}

export const THEME_STORAGE_KEY = 'focus-theme'

export const THEMES: ThemeOption[] = [
  { id: 'violet', label: 'Violeta', brand: '#5500b2', brandDeep: '#3d0080', onAccent: '#ffffff' },
  { id: 'blue', label: 'Azul', brand: '#1d4ed8', brandDeep: '#1e3a8a', onAccent: '#ffffff' },
  { id: 'green', label: 'Verde', brand: '#18b274', brandDeep: '#139a63', onAccent: '#111111' },
  { id: 'amber', label: 'Âmbar', brand: '#f2a900', brandDeep: '#c78800', onAccent: '#111111' },
  { id: 'rose', label: 'Rosa', brand: '#c2185b', brandDeep: '#981146', onAccent: '#ffffff' },
  { id: 'cyan', label: 'Ciano', brand: '#12b8d4', brandDeep: '#0b8ea6', onAccent: '#111111' },
]

const DEFAULT_THEME: StoredTheme = { name: 'violet', mode: 'light' }

function isThemeName(value: unknown): value is ThemeName {
  return typeof value === 'string' && THEMES.some((t) => t.id === value)
}

export function readStoredTheme(): StoredTheme {
  try {
    const raw = localStorage.getItem(THEME_STORAGE_KEY)
    if (!raw) return DEFAULT_THEME
    const parsed: unknown = JSON.parse(raw)
    if (typeof parsed !== 'object' || parsed === null) return DEFAULT_THEME
    const name = isThemeName((parsed as { name?: unknown }).name)
      ? (parsed as { name: ThemeName }).name
      : DEFAULT_THEME.name
    const mode: Mode = (parsed as { mode?: unknown }).mode === 'dark' ? 'dark' : 'light'
    return { name, mode }
  } catch {
    return DEFAULT_THEME
  }
}

export function applyTheme(theme: StoredTheme): void {
  document.documentElement.dataset.theme = theme.name
  document.documentElement.dataset.mode = theme.mode
  try {
    localStorage.setItem(THEME_STORAGE_KEY, JSON.stringify(theme))
  } catch {
    // ignore storage failures
  }
}

/**
 * Store externo do tema (mesmo padrão de cursor.ts).
 * O ThemePicker aparece no Login e no Shell; estado compartilhado evita
 * que uma instância fique com valor antigo do outro lado da árvore.
 */
let atual: StoredTheme = readStoredTheme()
const ouvintes = new Set<() => void>()

export function getTheme(): StoredTheme {
  return atual
}

export function setTheme(next: StoredTheme): void {
  atual = next
  applyTheme(next)
  ouvintes.forEach((ouvinte) => ouvinte())
}

export function subscribeTheme(ouvinte: () => void): () => void {
  ouvintes.add(ouvinte)
  return () => {
    ouvintes.delete(ouvinte)
  }
}
