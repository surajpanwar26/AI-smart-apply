/**
 * Electron Detection Helper
 * Helps extension communicate with Electron when running in desktop mode
 */

(function() {
  // Detect if running in Electron
  const isElectron = typeof window !== 'undefined' && 
    (window.electronAPI !== undefined || 
     window.automationAPI !== undefined ||
     navigator.userAgent.includes('Electron'));

  // Export detection result
  window.AI_SMART_APPLY = window.AI_SMART_APPLY || {};
  window.AI_SMART_APPLY.isElectron = isElectron;
  window.AI_SMART_APPLY.isAutomation = typeof window.automationAPI !== 'undefined';

  // If in Electron automation mode, report status
  if (window.automationAPI) {
    console.log('AI Smart Apply: Running in Electron automation mode');
    
    // Override certain behaviors for automation
    window.AI_SMART_APPLY.reportProgress = (progress) => {
      window.automationAPI.reportProgress(progress);
    };
    
    window.AI_SMART_APPLY.reportResult = (result) => {
      window.automationAPI.sendResult(result);
    };
    
    window.AI_SMART_APPLY.reportError = (error) => {
      window.automationAPI.reportError(error);
    };
  } else {
    // Fallback for browser mode
    window.AI_SMART_APPLY.reportProgress = (progress) => {
      console.log('Progress:', progress);
    };
    
    window.AI_SMART_APPLY.reportResult = (result) => {
      console.log('Result:', result);
    };
    
    window.AI_SMART_APPLY.reportError = (error) => {
      console.error('Error:', error);
    };
  }

  // Backend API helper
  window.AI_SMART_APPLY.api = {
    baseUrl: 'http://localhost:8000',
    
    async request(method, endpoint, data = null) {
      // If in Electron main window, use IPC
      if (window.electronAPI) {
        return window.electronAPI.apiRequest(method, endpoint, data);
      }
      
      // Otherwise, direct HTTP request
      const url = this.baseUrl + endpoint;
      const options = {
        method,
        headers: { 'Content-Type': 'application/json' }
      };
      
      if (data) {
        options.body = JSON.stringify(data);
      }
      
      const response = await fetch(url, options);
      return response.json();
    },
    
    get(endpoint) {
      return this.request('GET', endpoint);
    },
    
    post(endpoint, data) {
      return this.request('POST', endpoint, data);
    },
    
    put(endpoint, data) {
      return this.request('PUT', endpoint, data);
    },
    
    delete(endpoint) {
      return this.request('DELETE', endpoint);
    }
  };

  console.log('AI Smart Apply helper loaded. Electron mode:', isElectron);
})();
