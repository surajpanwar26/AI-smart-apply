/**
 * Preload script for main window
 * Exposes safe APIs to renderer process
 */

const { contextBridge, ipcRenderer } = require('electron');

// Expose protected methods to renderer
contextBridge.exposeInMainWorld('electronAPI', {
  // App info
  getAppInfo: () => ipcRenderer.invoke('get-app-info'),
  
  // API requests (proxied through main process)
  apiRequest: (method, endpoint, data) => 
    ipcRenderer.invoke('api-request', { method, endpoint, data }),
  
  // Automation
  openAutomation: (url) => ipcRenderer.invoke('open-automation', url),
  
  // API key management
  loadApiKeys: () => ipcRenderer.invoke('api-keys:load'),
  saveApiKey: (payload) => ipcRenderer.invoke('api-keys:save', payload),
  deleteApiKey: (provider) => ipcRenderer.invoke('api-keys:delete', provider),
  testApiKey: (provider) => ipcRenderer.invoke('api-keys:test', provider),
  
  // Extensions
  installExtension: (path) => ipcRenderer.invoke('install-extension', path),
  installBundledExtension: () => ipcRenderer.invoke('extension:install-bundled'),
  openExtensionFolder: () => ipcRenderer.invoke('extension:open-folder'),
  
  // Updates
  checkForUpdates: () => ipcRenderer.invoke('check-updates'),
  onUpdateProgress: (callback) => ipcRenderer.on('update-progress', (_, progress) => callback(progress)),
  
  // App control
  restartApp: () => ipcRenderer.invoke('restart-app'),
  
  // Platform info
  platform: process.platform,
  isElectron: true
});

// Notify renderer that we're in Electron
window.addEventListener('DOMContentLoaded', () => {
  document.body.classList.add('electron-app');
});
