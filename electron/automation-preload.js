/**
 * Preload script for automation window
 * Handles communication between extension and main process
 */

const { contextBridge, ipcRenderer } = require('electron');

contextBridge.exposeInMainWorld('automationAPI', {
  // Send automation results back to main app
  sendResult: (data) => ipcRenderer.send('automation-result', data),
  
  // Report progress
  reportProgress: (progress) => ipcRenderer.send('automation-progress', progress),
  
  // Report error
  reportError: (error) => ipcRenderer.send('automation-error', error),
  
  // Get task info
  getTask: () => ipcRenderer.invoke('get-automation-task'),
  
  // Check if we're in automation mode
  isAutomation: true
});
