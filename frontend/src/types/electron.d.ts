export type ApiProviderId = 'openai' | 'anthropic' | 'groq' | 'gemini' | 'ollama' | 'custom';

export interface StoredApiKey {
  provider: ApiProviderId;
  value: string;
  metadata?: Record<string, unknown> | null;
  status: 'valid' | 'invalid' | 'unknown';
  message?: string;
  updatedAt?: string | null;
  lastValidated?: string | null;
  fingerprint?: string | null;
}

export interface ApiKeyTestResult {
  status: 'valid' | 'invalid';
  message: string;
  fingerprint?: string | null;
  timestamp?: string;
}

export interface ElectronAPI {
  getAppInfo(): Promise<{ version: string; name: string; isDev: boolean; paths: Record<string, string> }>;
  apiRequest<T = unknown>(method: string, endpoint: string, data?: unknown): Promise<T>;
  openAutomation(url: string): Promise<void>;
  loadApiKeys(): Promise<Partial<Record<string, StoredApiKey>>>;
  saveApiKey(payload: { provider: ApiProviderId; value: string; metadata?: Record<string, unknown> | null }): Promise<StoredApiKey>;
  deleteApiKey(provider: ApiProviderId): Promise<{ success: boolean }>;
  testApiKey(provider: ApiProviderId): Promise<ApiKeyTestResult>;
  installExtension(path: string): Promise<{ success: boolean; error?: string }>;
  installBundledExtension(): Promise<{ success: boolean; error?: string; extension?: { id: string; name: string; path: string } }>;
  openExtensionFolder(): Promise<{ success: boolean; path?: string; error?: string }>;
  checkForUpdates(): Promise<void>;
  onUpdateProgress(callback: (percent: number) => void): void;
  restartApp(): Promise<void>;
  platform: NodeJS.Platform;
  isElectron: boolean;
}

declare global {
  interface Window {
    electronAPI?: ElectronAPI;
  }
}

export {};
