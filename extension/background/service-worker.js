/**
 * AI Smart Apply - Background Service Worker
 * Handles communication between content scripts, popup, and backend API
 */

// Configuration
const CONFIG = {
  API_BASE_URL: 'http://localhost:8000/api/v1',
  CONFIDENCE_THRESHOLD: 0.85,
  IS_LOCAL_MODE: true,  // Enable local mode for desktop app integration
};

// State management
let state = {
  isAuthenticated: false,
  authToken: null,
  currentJob: null,
  automationState: 'idle', // idle, detecting, filling, paused, completed
  pendingInterventions: [],
};

// Initialize extension
chrome.runtime.onInstalled.addListener(async () => {
  console.log('AI Smart Apply extension installed');
  
  // In local mode, auto-authenticate
  if (CONFIG.IS_LOCAL_MODE) {
    state.isAuthenticated = true;
    console.log('Local mode enabled - auto-authenticated');
    return;
  }
  
  // Load saved auth token
  const stored = await chrome.storage.local.get(['authToken']);
  if (stored.authToken) {
    state.authToken = stored.authToken;
    state.isAuthenticated = true;
  }
});

// Message handler for communication with content scripts and popup
chrome.runtime.onMessage.addListener((message, sender, sendResponse) => {
  handleMessage(message, sender)
    .then(sendResponse)
    .catch(error => sendResponse({ error: error.message }));
  return true; // Keep channel open for async response
});

async function handleMessage(message, sender) {
  const { type, data } = message;
  
  switch (type) {
    // Authentication
    case 'LOGIN':
      return await handleLogin(data);
    
    case 'LOGOUT':
      return await handleLogout();
    
    case 'CHECK_AUTH':
      // In local mode, always authenticated
      if (CONFIG.IS_LOCAL_MODE) {
        state.isAuthenticated = true;
      }
      return { isAuthenticated: state.isAuthenticated };
    
    // Job detection
    case 'JOB_DETECTED':
      return await handleJobDetected(data, sender.tab);
    
    case 'GET_CURRENT_JOB':
      return { job: state.currentJob };
    
    // Form detection
    case 'FORM_DETECTED':
      return await handleFormDetected(data, sender.tab);
    
    case 'GET_FIELD_VALUE':
      return await getFieldValue(data);
    
    // Automation control
    case 'START_AUTOMATION':
      return await startAutomation(data, sender.tab);
    
    case 'PAUSE_AUTOMATION':
      return pauseAutomation();
    
    case 'RESUME_AUTOMATION':
      return resumeAutomation();
    
    case 'CANCEL_AUTOMATION':
      return cancelAutomation();
    
    // Human intervention
    case 'INTERVENTION_RESPONSE':
      return await handleInterventionResponse(data);
    
    case 'GET_PENDING_INTERVENTIONS':
      return { interventions: state.pendingInterventions };
    
    // API calls
    case 'API_REQUEST':
      return await makeApiRequest(data);
    
    default:
      return { error: `Unknown message type: ${type}` };
  }
}

// Authentication handlers
async function handleLogin(credentials) {
  try {
    const response = await fetch(`${CONFIG.API_BASE_URL}/users/token/`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(credentials),
    });
    
    if (!response.ok) {
      throw new Error('Login failed');
    }
    
    const { access, refresh } = await response.json();
    
    state.authToken = access;
    state.isAuthenticated = true;
    
    await chrome.storage.local.set({ 
      authToken: access,
      refreshToken: refresh 
    });
    
    return { success: true };
  } catch (error) {
    return { success: false, error: error.message };
  }
}

async function handleLogout() {
  state.authToken = null;
  state.isAuthenticated = false;
  state.currentJob = null;
  
  await chrome.storage.local.remove(['authToken', 'refreshToken']);
  
  return { success: true };
}

// Job detection handler
async function handleJobDetected(jobData, tab) {
  // In local mode, always authenticated
  if (!CONFIG.IS_LOCAL_MODE && !state.isAuthenticated) {
    return { error: 'Not authenticated' };
  }
  
  state.currentJob = {
    ...jobData,
    tabId: tab.id,
    detectedAt: new Date().toISOString(),
  };
  
  // Send job to backend for analysis
  try {
    const response = await makeApiRequest({
      endpoint: '/jobs/',
      method: 'POST',
      body: {
        title: jobData.title,
        company_name: jobData.company,
        description: jobData.description,
        source_url: jobData.url,
        source_platform: jobData.platform,
        external_id: jobData.jobId,
      },
    });
    
    if (response.id) {
      state.currentJob.backendId = response.id;
      
      // Trigger analysis
      await makeApiRequest({
        endpoint: `/jobs/${response.id}/analyze/`,
        method: 'POST',
      });
    }
    
    return { success: true, job: state.currentJob };
  } catch (error) {
    console.error('Failed to save job:', error);
    return { success: false, error: error.message };
  }
}

// Form detection handler
async function handleFormDetected(formData, tab) {
  console.log('Form detected:', formData);
  
  // Analyze each field
  const analyzedFields = formData.fields.map(field => ({
    ...field,
    analysis: analyzeField(field),
  }));
  
  return { fields: analyzedFields };
}

// Field analysis (client-side pre-processing)
function analyzeField(field) {
  const searchText = [
    field.label,
    field.placeholder,
    field.name,
    field.ariaLabel,
  ].filter(Boolean).join(' ').toLowerCase();
  
  // Quick pattern matching for common fields
  const patterns = {
    email: /e?-?mail/i,
    phone: /phone|tel|mobile|cell/i,
    firstName: /first\s*name|given\s*name|fname/i,
    lastName: /last\s*name|family\s*name|surname|lname/i,
    fullName: /^name$|full\s*name|your\s*name/i,
    linkedin: /linkedin/i,
    github: /github/i,
    resume: /resume|cv/i,
    coverLetter: /cover\s*letter/i,
    salary: /salary|compensation/i,
    startDate: /start\s*date|available/i,
    workAuth: /authorized|eligib|right\s*to\s*work/i,
    sponsorship: /visa|sponsor/i,
  };
  
  let matchedField = null;
  let confidence = 0;
  
  for (const [fieldType, pattern] of Object.entries(patterns)) {
    if (pattern.test(searchText)) {
      matchedField = fieldType;
      confidence = 0.8;
      break;
    }
  }
  
  // Check input type for additional confidence
  if (field.type === 'email' && matchedField === 'email') {
    confidence = 0.95;
  } else if (field.type === 'tel' && matchedField === 'phone') {
    confidence = 0.95;
  } else if (field.type === 'file' && (matchedField === 'resume' || matchedField === 'coverLetter')) {
    confidence = 0.9;
  }
  
  return {
    fieldType: matchedField,
    confidence,
    isSensitive: ['salary', 'workAuth', 'sponsorship'].includes(matchedField),
  };
}

// Get value for a field from user profile
async function getFieldValue(fieldData) {
  // In local mode, always authenticated
  if (!CONFIG.IS_LOCAL_MODE && !state.isAuthenticated) {
    return { error: 'Not authenticated' };
  }
  
  try {
    // Fetch user profile
    const profile = await makeApiRequest({
      endpoint: '/users/profile/',
      method: 'GET',
    });
    
    const fieldType = fieldData.analysis?.fieldType;
    let value = null;
    let confidence = fieldData.analysis?.confidence || 0;
    
    // Map field types to profile data
    const mapping = {
      email: profile.email,
      phone: profile.phone,
      firstName: profile.first_name,
      lastName: profile.last_name,
      fullName: `${profile.first_name || ''} ${profile.last_name || ''}`.trim(),
      linkedin: profile.linkedin_url,
      github: profile.github_url,
      location: profile.location,
    };
    
    if (fieldType && mapping[fieldType]) {
      value = mapping[fieldType];
    }
    
    return {
      value,
      confidence,
      source: value ? 'profile' : 'unknown',
      requiresIntervention: fieldData.analysis?.isSensitive || confidence < CONFIG.CONFIDENCE_THRESHOLD,
    };
  } catch (error) {
    return { error: error.message };
  }
}

// Automation control
async function startAutomation(data, tab) {
  // In local mode, always authenticated
  if (!CONFIG.IS_LOCAL_MODE && !state.isAuthenticated) {
    return { error: 'Not authenticated' };
  }
  
  state.automationState = 'detecting';
  
  // Send message to content script to start
  await chrome.tabs.sendMessage(tab.id, {
    type: 'START_FORM_FILLING',
    data: {
      confidenceThreshold: CONFIG.CONFIDENCE_THRESHOLD,
      jobId: state.currentJob?.backendId,
    },
  });
  
  return { success: true, state: state.automationState };
}

function pauseAutomation() {
  state.automationState = 'paused';
  return { success: true, state: state.automationState };
}

function resumeAutomation() {
  state.automationState = 'filling';
  return { success: true, state: state.automationState };
}

function cancelAutomation() {
  state.automationState = 'idle';
  state.pendingInterventions = [];
  return { success: true, state: state.automationState };
}

// Intervention handling
async function handleInterventionResponse(data) {
  const { interventionId, response, saveForFuture } = data;
  
  // Remove from pending
  state.pendingInterventions = state.pendingInterventions.filter(
    i => i.id !== interventionId
  );
  
  // Save to backend if requested
  if (saveForFuture) {
    await makeApiRequest({
      endpoint: '/learning/answers/',
      method: 'POST',
      body: {
        question_text: data.questionText,
        answer_value: response,
        source: 'human_input',
      },
    });
  }
  
  return { success: true };
}

// Generic API request helper
async function makeApiRequest({ endpoint, method = 'GET', body = null }) {
  const headers = {
    'Content-Type': 'application/json',
  };
  
  // In local mode, add the electron app header for auth bypass
  if (CONFIG.IS_LOCAL_MODE) {
    headers['X-Electron-App'] = 'true';
  } else if (state.authToken) {
    headers['Authorization'] = `Bearer ${state.authToken}`;
  }
  
  const options = {
    method,
    headers,
  };
  
  if (body && method !== 'GET') {
    options.body = JSON.stringify(body);
  }
  
  const response = await fetch(`${CONFIG.API_BASE_URL}${endpoint}`, options);
  
  if (!response.ok) {
    if (response.status === 401 && !CONFIG.IS_LOCAL_MODE) {
      // Token expired, try refresh
      await refreshToken();
      // Retry request
      headers['Authorization'] = `Bearer ${state.authToken}`;
      const retryResponse = await fetch(`${CONFIG.API_BASE_URL}${endpoint}`, {
        ...options,
        headers,
      });
      if (!retryResponse.ok) {
        throw new Error(`API request failed: ${retryResponse.status}`);
      }
      return await retryResponse.json();
    }
    throw new Error(`API request failed: ${response.status}`);
  }
  
  return await response.json();
}

// Token refresh
async function refreshToken() {
  const stored = await chrome.storage.local.get(['refreshToken']);
  
  if (!stored.refreshToken) {
    state.isAuthenticated = false;
    state.authToken = null;
    throw new Error('No refresh token available');
  }
  
  const response = await fetch(`${CONFIG.API_BASE_URL}/users/token/refresh/`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ refresh: stored.refreshToken }),
  });
  
  if (!response.ok) {
    state.isAuthenticated = false;
    state.authToken = null;
    await chrome.storage.local.remove(['authToken', 'refreshToken']);
    throw new Error('Token refresh failed');
  }
  
  const { access } = await response.json();
  state.authToken = access;
  await chrome.storage.local.set({ authToken: access });
}

// Badge update for automation state
function updateBadge(state) {
  const badges = {
    idle: { text: '', color: '#666' },
    detecting: { text: '...', color: '#2196F3' },
    filling: { text: '⚡', color: '#4CAF50' },
    paused: { text: '⏸', color: '#FF9800' },
    completed: { text: '✓', color: '#4CAF50' },
  };
  
  const badge = badges[state] || badges.idle;
  chrome.action.setBadgeText({ text: badge.text });
  chrome.action.setBadgeBackgroundColor({ color: badge.color });
}

// Export for testing
if (typeof module !== 'undefined') {
  module.exports = { handleMessage, analyzeField, CONFIG };
}
