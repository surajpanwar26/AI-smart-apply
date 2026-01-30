/**
 * AI Smart Apply - Popup Script
 * Handles popup UI interactions and communication with background service
 */

document.addEventListener('DOMContentLoaded', initPopup);

// State
let state = {
  isAuthenticated: false,
  currentJob: null,
  formState: null,
  settings: {
    apiUrl: 'http://localhost:8000/api/v1',
    autoDetect: true,
    pauseOnSensitive: true,
    saveAnswers: true,
    confidenceThreshold: 85,
  },
};

// DOM Elements
const elements = {};

async function initPopup() {
  cacheElements();
  attachEventListeners();
  await loadSettings();
  await checkAuthStatus();
}

function cacheElements() {
  // Views
  elements.loginView = document.getElementById('loginView');
  elements.mainView = document.getElementById('mainView');
  elements.settingsView = document.getElementById('settingsView');
  
  // Login
  elements.email = document.getElementById('email');
  elements.password = document.getElementById('password');
  elements.loginBtn = document.getElementById('loginBtn');
  elements.loginError = document.getElementById('loginError');
  
  // Main view
  elements.jobSection = document.getElementById('jobSection');
  elements.jobStatus = document.getElementById('jobStatus');
  elements.jobInfo = document.getElementById('jobInfo');
  elements.jobTitle = document.getElementById('jobTitle');
  elements.jobCompany = document.getElementById('jobCompany');
  elements.jobPlatform = document.getElementById('jobPlatform');
  elements.noJob = document.getElementById('noJob');
  
  elements.formSection = document.getElementById('formSection');
  elements.formStatus = document.getElementById('formStatus');
  elements.fieldCount = document.getElementById('fieldCount');
  elements.filledCount = document.getElementById('filledCount');
  elements.interventionCount = document.getElementById('interventionCount');
  
  elements.confidenceSlider = document.getElementById('confidenceSlider');
  elements.confidenceValue = document.getElementById('confidenceValue');
  
  elements.startBtn = document.getElementById('startBtn');
  elements.pauseBtn = document.getElementById('pauseBtn');
  elements.resumeBtn = document.getElementById('resumeBtn');
  
  elements.interventionsSection = document.getElementById('interventionsSection');
  elements.interventionBadge = document.getElementById('interventionBadge');
  elements.interventionsList = document.getElementById('interventionsList');
  
  elements.userAvatar = document.getElementById('userAvatar');
  elements.userEmail = document.getElementById('userEmail');
  elements.logoutBtn = document.getElementById('logoutBtn');
  
  // Settings
  elements.settingsBtn = document.getElementById('settingsBtn');
  elements.backBtn = document.getElementById('backBtn');
  elements.apiUrl = document.getElementById('apiUrl');
  elements.autoDetect = document.getElementById('autoDetect');
  elements.pauseOnSensitive = document.getElementById('pauseOnSensitive');
  elements.saveAnswers = document.getElementById('saveAnswers');
  elements.saveSettingsBtn = document.getElementById('saveSettingsBtn');
  
  // Quick links
  elements.openDashboardBtn = document.getElementById('openDashboardBtn');
  elements.viewProfileBtn = document.getElementById('viewProfileBtn');
  elements.viewHistoryBtn = document.getElementById('viewHistoryBtn');
}

function attachEventListeners() {
  // Login
  elements.loginBtn.addEventListener('click', handleLogin);
  elements.password.addEventListener('keypress', (e) => {
    if (e.key === 'Enter') handleLogin();
  });
  
  // Logout
  elements.logoutBtn.addEventListener('click', handleLogout);
  
  // Settings navigation
  elements.settingsBtn.addEventListener('click', showSettings);
  elements.backBtn.addEventListener('click', hideSettings);
  elements.saveSettingsBtn.addEventListener('click', saveSettings);
  
  // Confidence slider
  elements.confidenceSlider.addEventListener('input', updateConfidence);
  
  // Automation controls
  elements.startBtn.addEventListener('click', startAutomation);
  elements.pauseBtn.addEventListener('click', pauseAutomation);
  elements.resumeBtn.addEventListener('click', resumeAutomation);
  
  // Quick links
  elements.openDashboardBtn.addEventListener('click', () => openTab('http://localhost:3000'));
  elements.viewProfileBtn.addEventListener('click', () => openTab('http://localhost:3000/profile'));
  elements.viewHistoryBtn.addEventListener('click', () => openTab('http://localhost:3000/history'));
}

// Authentication
async function checkAuthStatus() {
  const response = await sendMessage({ type: 'CHECK_AUTH' });
  state.isAuthenticated = response.isAuthenticated;
  
  if (state.isAuthenticated) {
    showMainView();
    await loadCurrentPageState();
  } else {
    showLoginView();
  }
}

async function handleLogin() {
  const email = elements.email.value.trim();
  const password = elements.password.value;
  
  if (!email || !password) {
    showError('Please enter email and password');
    return;
  }
  
  elements.loginBtn.disabled = true;
  elements.loginBtn.innerHTML = '<span class="spinner"></span> Signing in...';
  
  const response = await sendMessage({
    type: 'LOGIN',
    data: { email, password },
  });
  
  elements.loginBtn.disabled = false;
  elements.loginBtn.innerHTML = '<span>Sign In</span>';
  
  if (response.success) {
    state.isAuthenticated = true;
    showMainView();
    await loadCurrentPageState();
  } else {
    showError(response.error || 'Login failed');
  }
}

async function handleLogout() {
  await sendMessage({ type: 'LOGOUT' });
  state.isAuthenticated = false;
  showLoginView();
}

// View management
function showLoginView() {
  elements.loginView.classList.remove('hidden');
  elements.mainView.classList.add('hidden');
  elements.settingsView.classList.add('hidden');
}

function showMainView() {
  elements.loginView.classList.add('hidden');
  elements.mainView.classList.remove('hidden');
  elements.settingsView.classList.add('hidden');
  
  // Load user info
  loadUserInfo();
}

function showSettings() {
  elements.mainView.classList.add('hidden');
  elements.settingsView.classList.remove('hidden');
  
  // Populate settings
  elements.apiUrl.value = state.settings.apiUrl;
  elements.autoDetect.checked = state.settings.autoDetect;
  elements.pauseOnSensitive.checked = state.settings.pauseOnSensitive;
  elements.saveAnswers.checked = state.settings.saveAnswers;
}

function hideSettings() {
  elements.settingsView.classList.add('hidden');
  elements.mainView.classList.remove('hidden');
}

function showError(message) {
  elements.loginError.textContent = message;
  elements.loginError.classList.remove('hidden');
  setTimeout(() => {
    elements.loginError.classList.add('hidden');
  }, 5000);
}

// Page state
async function loadCurrentPageState() {
  // Get current job
  const jobResponse = await sendMessage({ type: 'GET_CURRENT_JOB' });
  state.currentJob = jobResponse.job;
  
  if (state.currentJob) {
    updateJobUI(state.currentJob);
  } else {
    elements.jobStatus.textContent = 'No job detected';
    elements.jobStatus.className = 'status-badge';
    elements.noJob.classList.remove('hidden');
    elements.jobInfo.classList.add('hidden');
  }
  
  // Get form state from content script
  const tabs = await chrome.tabs.query({ active: true, currentWindow: true });
  if (tabs[0]) {
    try {
      const formState = await chrome.tabs.sendMessage(tabs[0].id, { type: 'GET_FORM_STATE' });
      updateFormUI(formState);
    } catch (error) {
      // Content script not loaded on this page
      elements.formSection.classList.add('hidden');
    }
  }
  
  // Get pending interventions
  const interventions = await sendMessage({ type: 'GET_PENDING_INTERVENTIONS' });
  updateInterventionsUI(interventions.interventions || []);
}

function updateJobUI(job) {
  elements.jobStatus.textContent = 'Detected';
  elements.jobStatus.className = 'status-badge status-success';
  elements.noJob.classList.add('hidden');
  elements.jobInfo.classList.remove('hidden');
  
  elements.jobTitle.textContent = job.title || 'Unknown Position';
  elements.jobCompany.textContent = job.company || 'Unknown Company';
  elements.jobPlatform.textContent = job.platform || 'Unknown';
}

function updateFormUI(formState) {
  if (!formState || !formState.hasForm) {
    elements.formSection.classList.add('hidden');
    return;
  }
  
  elements.formSection.classList.remove('hidden');
  
  elements.fieldCount.textContent = formState.fieldCount || 0;
  elements.filledCount.textContent = formState.filledCount || 0;
  elements.interventionCount.textContent = formState.pendingInterventions || 0;
  
  // Update button states
  if (formState.isActive) {
    elements.startBtn.classList.add('hidden');
    elements.pauseBtn.classList.remove('hidden');
    elements.resumeBtn.classList.add('hidden');
    elements.formStatus.textContent = 'Filling...';
    elements.formStatus.className = 'status-badge status-active';
  } else {
    elements.startBtn.classList.remove('hidden');
    elements.pauseBtn.classList.add('hidden');
    elements.resumeBtn.classList.add('hidden');
    elements.formStatus.textContent = 'Ready';
    elements.formStatus.className = 'status-badge status-success';
  }
}

function updateInterventionsUI(interventions) {
  if (!interventions || interventions.length === 0) {
    elements.interventionsSection.classList.add('hidden');
    return;
  }
  
  elements.interventionsSection.classList.remove('hidden');
  elements.interventionBadge.textContent = interventions.length;
  
  elements.interventionsList.innerHTML = interventions.map(int => `
    <div class="intervention-item">
      <div class="intervention-label">${escapeHtml(int.field?.label || 'Unknown field')}</div>
      <div class="intervention-meta">
        <span class="confidence">Confidence: ${Math.round((int.analysis?.confidence || 0) * 100)}%</span>
        ${int.analysis?.isSensitive ? '<span class="sensitive-badge">Sensitive</span>' : ''}
      </div>
    </div>
  `).join('');
}

// User info
async function loadUserInfo() {
  const response = await sendMessage({
    type: 'API_REQUEST',
    data: { endpoint: '/users/profile/', method: 'GET' },
  });
  
  if (response && !response.error) {
    const initial = (response.first_name || response.email || 'U')[0].toUpperCase();
    elements.userAvatar.textContent = initial;
    elements.userEmail.textContent = response.email || 'Unknown';
  }
}

// Automation controls
async function startAutomation() {
  elements.startBtn.disabled = true;
  elements.startBtn.innerHTML = '<span class="spinner"></span> Starting...';
  
  const response = await sendMessage({
    type: 'START_AUTOMATION',
    data: { confidenceThreshold: state.settings.confidenceThreshold / 100 },
  });
  
  elements.startBtn.disabled = false;
  elements.startBtn.innerHTML = '<span class="btn-icon">⚡</span> Start Auto-Fill';
  
  if (response.success) {
    elements.startBtn.classList.add('hidden');
    elements.pauseBtn.classList.remove('hidden');
    elements.formStatus.textContent = 'Filling...';
    elements.formStatus.className = 'status-badge status-active';
  }
}

async function pauseAutomation() {
  await sendMessage({ type: 'PAUSE_AUTOMATION' });
  
  elements.pauseBtn.classList.add('hidden');
  elements.resumeBtn.classList.remove('hidden');
  elements.formStatus.textContent = 'Paused';
  elements.formStatus.className = 'status-badge status-warning';
}

async function resumeAutomation() {
  await sendMessage({ type: 'RESUME_AUTOMATION' });
  
  elements.resumeBtn.classList.add('hidden');
  elements.pauseBtn.classList.remove('hidden');
  elements.formStatus.textContent = 'Filling...';
  elements.formStatus.className = 'status-badge status-active';
}

// Settings
async function loadSettings() {
  const stored = await chrome.storage.local.get(['settings']);
  if (stored.settings) {
    state.settings = { ...state.settings, ...stored.settings };
  }
  
  elements.confidenceSlider.value = state.settings.confidenceThreshold;
  elements.confidenceValue.textContent = `${state.settings.confidenceThreshold}%`;
}

async function saveSettings() {
  state.settings.apiUrl = elements.apiUrl.value.trim();
  state.settings.autoDetect = elements.autoDetect.checked;
  state.settings.pauseOnSensitive = elements.pauseOnSensitive.checked;
  state.settings.saveAnswers = elements.saveAnswers.checked;
  
  await chrome.storage.local.set({ settings: state.settings });
  
  elements.saveSettingsBtn.textContent = 'Saved!';
  setTimeout(() => {
    elements.saveSettingsBtn.textContent = 'Save Settings';
    hideSettings();
  }, 1000);
}

function updateConfidence() {
  const value = elements.confidenceSlider.value;
  state.settings.confidenceThreshold = parseInt(value);
  elements.confidenceValue.textContent = `${value}%`;
}

// Utilities
async function sendMessage(message) {
  return new Promise((resolve) => {
    chrome.runtime.sendMessage(message, (response) => {
      resolve(response || {});
    });
  });
}

function openTab(url) {
  chrome.tabs.create({ url });
}

function escapeHtml(text) {
  const div = document.createElement('div');
  div.textContent = text || '';
  return div.innerHTML;
}
