import type { ApiProviderId, ElectronAPI, StoredApiKey, ApiKeyTestResult } from '../types/electron'

const STORAGE_KEY = 'ai-smart-apply.apiKeys'

const DEFAULT_PROVIDERS: Record<ApiProviderId, StoredApiKey> = {
  openai: { provider: 'openai', value: '', status: 'unknown', metadata: null, message: '', updatedAt: null, lastValidated: null, fingerprint: null },
  anthropic: { provider: 'anthropic', value: '', status: 'unknown', metadata: null, message: '', updatedAt: null, lastValidated: null, fingerprint: null },
  groq: { provider: 'groq', value: '', status: 'unknown', metadata: null, message: '', updatedAt: null, lastValidated: null, fingerprint: null },
  gemini: { provider: 'gemini', value: '', status: 'unknown', metadata: null, message: '', updatedAt: null, lastValidated: null, fingerprint: null },
  ollama: { provider: 'ollama', value: 'http://localhost:11434', status: 'unknown', metadata: { model: '' }, message: '', updatedAt: null, lastValidated: null, fingerprint: null },
  custom: { provider: 'custom', value: '', status: 'unknown', metadata: null, message: '', updatedAt: null, lastValidated: null, fingerprint: null },
}

const isElectronEnvironment = typeof window !== 'undefined' && Boolean((window as Window & { electronAPI?: ElectronAPI }).electronAPI?.isElectron)

function mergeWithDefaults(raw: Partial<Record<string, StoredApiKey>> | null | undefined): Record<ApiProviderId, StoredApiKey> {
  const result = { ...DEFAULT_PROVIDERS }
  if (!raw) {
    return result
  }

  Object.entries(raw).forEach(([provider, entry]) => {
    if (!entry) return
    if (isProvider(provider)) {
      result[provider] = {
        ...DEFAULT_PROVIDERS[provider],
        ...entry,
        provider,
        metadata: entry.metadata ?? DEFAULT_PROVIDERS[provider].metadata ?? null,
      }
    }
  })

  return result
}

function isProvider(value: string): value is ApiProviderId {
  return ['openai', 'anthropic', 'groq', 'gemini', 'ollama', 'custom'].includes(value)
}

function loadFromLocalStorage(): Record<ApiProviderId, StoredApiKey> {
  try {
    const raw = window.localStorage.getItem(STORAGE_KEY)
    if (!raw) return { ...DEFAULT_PROVIDERS }
    const parsed = JSON.parse(raw) as Partial<Record<string, StoredApiKey>>
    return mergeWithDefaults(parsed)
  } catch (error) {
    console.warn('Failed to read API keys from localStorage', error)
    return { ...DEFAULT_PROVIDERS }
  }
}

function persistToLocalStorage(map: Record<ApiProviderId, StoredApiKey>) {
  try {
    window.localStorage.setItem(STORAGE_KEY, JSON.stringify(map))
  } catch (error) {
    console.warn('Failed to persist API keys locally', error)
  }
}

export const nativeBridge = {
  isElectron: isElectronEnvironment,

  async getApiKeys(): Promise<Record<ApiProviderId, StoredApiKey>> {
    if (isElectronEnvironment && window.electronAPI) {
      const map = await window.electronAPI.loadApiKeys()
      return mergeWithDefaults(map)
    }

    return loadFromLocalStorage()
  },

  async saveApiKey(provider: ApiProviderId, value: string, metadata?: Record<string, unknown> | null): Promise<StoredApiKey> {
    if (isElectronEnvironment && window.electronAPI) {
      const entry = await window.electronAPI.saveApiKey({ provider, value, metadata })
      return entry
    }

    const map = loadFromLocalStorage()
    map[provider] = {
      ...map[provider],
      value,
      metadata: metadata ?? null,
      status: 'unknown',
      message: '',
      updatedAt: new Date().toISOString(),
      lastValidated: null,
    }
    persistToLocalStorage(map)
    return map[provider]
  },

  async deleteApiKey(provider: ApiProviderId): Promise<void> {
    if (isElectronEnvironment && window.electronAPI) {
      await window.electronAPI.deleteApiKey(provider)
      return
    }

    const map = loadFromLocalStorage()
    delete map[provider]
    persistToLocalStorage(map)
  },

  async testApiKey(provider: ApiProviderId): Promise<ApiKeyTestResult> {
    if (isElectronEnvironment && window.electronAPI) {
      return window.electronAPI.testApiKey(provider)
    }

    const map = loadFromLocalStorage()
    if (!map[provider] || !map[provider].value) {
      return { status: 'invalid', message: 'Save a value before testing', timestamp: new Date().toISOString() }
    }

    return {
      status: 'valid',
      message: 'Configuration saved locally (validation unavailable outside Electron)',
      timestamp: new Date().toISOString(),
    }
  },

  async openExtensionFolder(): Promise<{ success: boolean; path?: string; error?: string }> {
    if (isElectronEnvironment && window.electronAPI) {
      return window.electronAPI.openExtensionFolder()
    }
    return { success: false, error: 'Extension folder is available only in the desktop app' }
  },

  async installBundledExtension(): Promise<{ success: boolean; error?: string; extension?: { id: string; name: string; path: string } }> {
    if (isElectronEnvironment && window.electronAPI) {
      return window.electronAPI.installBundledExtension()
    }
    return { success: false, error: 'Bundled extension installation is available only in the desktop app' }
  },
}

export type { ApiProviderId, StoredApiKey }
