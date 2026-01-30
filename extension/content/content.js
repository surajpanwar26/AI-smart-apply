/**
 * AI Smart Apply - Content Script
 * Handles form detection, field analysis, and auto-fill on job application pages
 */

(function() {
  'use strict';
  
  // Configuration
  const CONFIG = {
    DETECTION_DELAY: 500,
    CONFIDENCE_THRESHOLD: 0.85,
    HIGHLIGHT_CLASS: 'ai-smart-apply-highlight',
    INTERVENTION_CLASS: 'ai-smart-apply-intervention',
  };
  
  // State
  let state = {
    isActive: false,
    currentForm: null,
    detectedFields: [],
    filledFields: [],
    pendingInterventions: [],
  };
  
  // Initialize on page load
  initializeContentScript();
  
  function initializeContentScript() {
    // Detect job details on page
    detectJobDetails();
    
    // Set up form detection observer
    setupMutationObserver();
    
    // Listen for messages from background script
    chrome.runtime.onMessage.addListener(handleMessage);
    
    // Initial form scan
    setTimeout(scanForForms, CONFIG.DETECTION_DELAY);
  }
  
  // Message handler
  function handleMessage(message, sender, sendResponse) {
    const { type, data } = message;
    
    switch (type) {
      case 'START_FORM_FILLING':
        startFormFilling(data).then(sendResponse);
        break;
      
      case 'FILL_FIELD':
        fillField(data).then(sendResponse);
        break;
      
      case 'HIGHLIGHT_FIELD':
        highlightField(data);
        sendResponse({ success: true });
        break;
      
      case 'CLEAR_HIGHLIGHTS':
        clearHighlights();
        sendResponse({ success: true });
        break;
      
      case 'GET_FORM_STATE':
        sendResponse(getFormState());
        break;
      
      default:
        sendResponse({ error: `Unknown message type: ${type}` });
    }
    
    return true; // Keep channel open for async response
  }
  
  // Job detection
  function detectJobDetails() {
    const platform = detectPlatform();
    if (!platform) return;
    
    const jobData = extractJobData(platform);
    if (jobData) {
      chrome.runtime.sendMessage({
        type: 'JOB_DETECTED',
        data: {
          ...jobData,
          platform,
          url: window.location.href,
        },
      });
    }
  }
  
  function detectPlatform() {
    const hostname = window.location.hostname.toLowerCase();
    
    if (hostname.includes('greenhouse.io') || hostname.includes('boards.greenhouse')) {
      return 'greenhouse';
    } else if (hostname.includes('lever.co') || hostname.includes('jobs.lever')) {
      return 'lever';
    } else if (hostname.includes('workday.com') || hostname.includes('myworkday')) {
      return 'workday';
    } else if (hostname.includes('linkedin.com')) {
      return 'linkedin';
    } else if (hostname.includes('indeed.com')) {
      return 'indeed';
    } else if (hostname.includes('glassdoor.com')) {
      return 'glassdoor';
    } else if (hostname.includes('ashby') || hostname.includes('ashbyhq.com')) {
      return 'ashby';
    } else if (hostname.includes('taleo')) {
      return 'taleo';
    } else if (hostname.includes('icims')) {
      return 'icims';
    } else if (hostname.includes('breezy') || hostname.includes('breezy.hr')) {
      return 'breezy';
    } else if (hostname.includes('smartrecruiters')) {
      return 'smartrecruiters';
    }
    
    return 'unknown';
  }
  
  function extractJobData(platform) {
    const extractors = {
      greenhouse: extractGreenhouseJob,
      lever: extractLeverJob,
      workday: extractWorkdayJob,
      linkedin: extractLinkedInJob,
      indeed: extractIndeedJob,
      ashby: extractAshbyJob,
      unknown: extractGenericJob,
    };
    
    const extractor = extractors[platform] || extractors.unknown;
    return extractor();
  }
  
  function extractGreenhouseJob() {
    const title = document.querySelector('[class*="app-title"], h1.app-title, .job-title')?.textContent?.trim();
    const company = document.querySelector('[class*="company-name"], .company-name')?.textContent?.trim();
    const description = document.querySelector('[class*="job-description"], #content, .content')?.textContent?.trim();
    const location = document.querySelector('[class*="location"], .location')?.textContent?.trim();
    
    return title ? { title, company, description, location, jobId: extractJobId() } : null;
  }
  
  function extractLeverJob() {
    const title = document.querySelector('.posting-headline h2, [data-qa="posting-name"]')?.textContent?.trim();
    const company = document.querySelector('.posting-headline h1, .company-name')?.textContent?.trim();
    const description = document.querySelector('.content, [data-qa="job-description"]')?.textContent?.trim();
    const location = document.querySelector('.location, [data-qa="posting-categories"] .sort-by-time')?.textContent?.trim();
    
    return title ? { title, company, description, location, jobId: extractJobId() } : null;
  }
  
  function extractWorkdayJob() {
    const title = document.querySelector('[data-automation-id="jobPostingHeader"], h2.css-1wnu1r6')?.textContent?.trim();
    const company = document.querySelector('[data-automation-id="companyName"]')?.textContent?.trim();
    const description = document.querySelector('[data-automation-id="jobPostingDescription"]')?.textContent?.trim();
    
    return title ? { title, company, description, jobId: extractJobId() } : null;
  }
  
  function extractLinkedInJob() {
    const title = document.querySelector('.jobs-unified-top-card__job-title, .t-24.t-bold')?.textContent?.trim();
    const company = document.querySelector('.jobs-unified-top-card__company-name, .t-14.t-black')?.textContent?.trim();
    const description = document.querySelector('.jobs-description, #job-details')?.textContent?.trim();
    
    return title ? { title, company, description, jobId: extractJobId() } : null;
  }
  
  function extractIndeedJob() {
    const title = document.querySelector('[data-testid="jobsearch-JobInfoHeader-title"], .jobsearch-JobInfoHeader-title')?.textContent?.trim();
    const company = document.querySelector('[data-testid="inlineHeader-companyName"], .jobsearch-InlineCompanyRating-companyHeader')?.textContent?.trim();
    const description = document.querySelector('#jobDescriptionText, .jobsearch-jobDescriptionText')?.textContent?.trim();
    
    return title ? { title, company, description, jobId: extractJobId() } : null;
  }
  
  function extractAshbyJob() {
    const title = document.querySelector('h1')?.textContent?.trim();
    const company = document.querySelector('.ashby-company-name, [class*="company"]')?.textContent?.trim();
    const description = document.querySelector('[class*="description"]')?.textContent?.trim();
    
    return title ? { title, company, description, jobId: extractJobId() } : null;
  }
  
  function extractGenericJob() {
    const title = document.querySelector('h1, [class*="job-title"], [class*="jobTitle"]')?.textContent?.trim();
    const company = document.querySelector('[class*="company"], [class*="employer"]')?.textContent?.trim();
    const description = document.querySelector('[class*="description"], [class*="job-desc"]')?.textContent?.trim();
    
    return title ? { title, company, description, jobId: extractJobId() } : null;
  }
  
  function extractJobId() {
    // Try URL patterns
    const urlPatterns = [
      /\/jobs?\/(\d+)/i,
      /\/positions?\/(\d+)/i,
      /job_id=(\w+)/i,
      /jobId=(\w+)/i,
      /[\/-](\w{8}-\w{4}-\w{4}-\w{4}-\w{12})/, // UUID pattern
    ];
    
    const url = window.location.href;
    for (const pattern of urlPatterns) {
      const match = url.match(pattern);
      if (match) return match[1];
    }
    
    return null;
  }
  
  // Form detection
  function scanForForms() {
    const forms = document.querySelectorAll('form');
    
    forms.forEach(form => {
      if (isApplicationForm(form)) {
        analyzeForm(form);
      }
    });
  }
  
  function isApplicationForm(form) {
    const formHTML = form.outerHTML.toLowerCase();
    const formText = form.textContent.toLowerCase();
    
    const applicationKeywords = [
      'apply', 'application', 'resume', 'cv', 'cover letter',
      'work experience', 'education', 'candidate', 'submit'
    ];
    
    return applicationKeywords.some(keyword => 
      formHTML.includes(keyword) || formText.includes(keyword)
    );
  }
  
  function analyzeForm(form) {
    const fields = [];
    
    // Get all input elements
    const inputs = form.querySelectorAll('input, textarea, select');
    
    inputs.forEach((input, index) => {
      if (isHiddenField(input)) return;
      
      const fieldData = extractFieldData(input);
      fieldData.index = index;
      fieldData.formId = form.id || `form-${Math.random().toString(36).substr(2, 9)}`;
      
      fields.push(fieldData);
    });
    
    state.currentForm = form;
    state.detectedFields = fields;
    
    // Notify background script
    chrome.runtime.sendMessage({
      type: 'FORM_DETECTED',
      data: {
        formId: state.currentForm.id,
        fields,
        url: window.location.href,
      },
    });
    
    return fields;
  }
  
  function isHiddenField(input) {
    if (input.type === 'hidden') return true;
    
    const style = window.getComputedStyle(input);
    if (style.display === 'none' || style.visibility === 'hidden') return true;
    
    const rect = input.getBoundingClientRect();
    if (rect.width === 0 && rect.height === 0) return true;
    
    return false;
  }
  
  function extractFieldData(input) {
    // Get associated label
    let label = '';
    if (input.id) {
      const labelElement = document.querySelector(`label[for="${input.id}"]`);
      label = labelElement?.textContent?.trim() || '';
    }
    
    if (!label) {
      const parent = input.closest('label, .field, .form-group, .form-field, [class*="field"]');
      if (parent) {
        const labelElement = parent.querySelector('label, .label, [class*="label"]');
        label = labelElement?.textContent?.trim() || '';
      }
    }
    
    return {
      element: input,
      type: input.type || input.tagName.toLowerCase(),
      name: input.name,
      id: input.id,
      label,
      placeholder: input.placeholder,
      ariaLabel: input.getAttribute('aria-label'),
      ariaDescribedBy: input.getAttribute('aria-describedby'),
      required: input.required || input.getAttribute('aria-required') === 'true',
      value: input.value,
      options: input.tagName === 'SELECT' ? Array.from(input.options).map(o => ({ value: o.value, text: o.text })) : null,
    };
  }
  
  // Form filling
  async function startFormFilling(options) {
    state.isActive = true;
    state.filledFields = [];
    state.pendingInterventions = [];
    
    // Analyze form if not already done
    if (!state.currentForm) {
      scanForForms();
    }
    
    if (!state.detectedFields.length) {
      return { success: false, error: 'No form fields detected' };
    }
    
    // Process each field
    for (const field of state.detectedFields) {
      if (!state.isActive) break;
      
      await processField(field, options);
    }
    
    return {
      success: true,
      filledCount: state.filledFields.length,
      interventionCount: state.pendingInterventions.length,
    };
  }
  
  async function processField(field, options) {
    // Get field analysis and value from background
    const analysis = await chrome.runtime.sendMessage({
      type: 'GET_FIELD_VALUE',
      data: field,
    });
    
    if (analysis.error) {
      console.error('Error getting field value:', analysis.error);
      return;
    }
    
    // Check if intervention is required
    if (analysis.requiresIntervention || analysis.confidence < CONFIG.CONFIDENCE_THRESHOLD) {
      await requestIntervention(field, analysis);
      return;
    }
    
    // Fill the field
    if (analysis.value) {
      await fillFieldElement(field.element, analysis.value, field.type);
      state.filledFields.push({
        ...field,
        filledValue: analysis.value,
        confidence: analysis.confidence,
      });
      
      // Brief highlight to show action
      highlightField({ element: field.element, type: 'success' });
      await sleep(200);
      removeHighlight(field.element);
    }
  }
  
  async function fillFieldElement(element, value, type) {
    // Focus the element
    element.focus();
    
    // Clear existing value
    if (element.value) {
      element.select();
    }
    
    // Set value based on type
    switch (type) {
      case 'checkbox':
        element.checked = value === true || value === 'true' || value === 'yes';
        break;
      
      case 'radio':
        element.checked = element.value === value;
        break;
      
      case 'select':
      case 'select-one':
        selectOption(element, value);
        break;
      
      case 'file':
        // Can't programmatically set file inputs for security
        // Need to request intervention
        break;
      
      default:
        // Text-like inputs
        element.value = value;
        break;
    }
    
    // Trigger change events
    triggerInputEvents(element);
  }
  
  function selectOption(selectElement, value) {
    const options = Array.from(selectElement.options);
    
    // Try exact value match
    let option = options.find(o => o.value === value);
    
    // Try text match
    if (!option) {
      const valueLower = value.toLowerCase();
      option = options.find(o => o.text.toLowerCase() === valueLower);
    }
    
    // Try partial match
    if (!option) {
      const valueLower = value.toLowerCase();
      option = options.find(o => 
        o.text.toLowerCase().includes(valueLower) ||
        valueLower.includes(o.text.toLowerCase())
      );
    }
    
    if (option) {
      selectElement.value = option.value;
    }
  }
  
  function triggerInputEvents(element) {
    // Dispatch events to notify frameworks
    const events = ['input', 'change', 'blur'];
    events.forEach(eventType => {
      const event = new Event(eventType, { bubbles: true, cancelable: true });
      element.dispatchEvent(event);
    });
  }
  
  // Human intervention
  async function requestIntervention(field, analysis) {
    const intervention = {
      id: `int-${Date.now()}-${Math.random().toString(36).substr(2, 9)}`,
      field,
      analysis,
      requestedAt: new Date().toISOString(),
    };
    
    state.pendingInterventions.push(intervention);
    
    // Highlight field for attention
    highlightField({ element: field.element, type: 'intervention' });
    
    // Show intervention UI
    showInterventionUI(intervention);
    
    // Notify background
    chrome.runtime.sendMessage({
      type: 'INTERVENTION_REQUIRED',
      data: intervention,
    });
  }
  
  function showInterventionUI(intervention) {
    const { field, analysis } = intervention;
    
    // Create tooltip/overlay near the field
    const tooltip = document.createElement('div');
    tooltip.className = CONFIG.INTERVENTION_CLASS;
    tooltip.id = `tooltip-${intervention.id}`;
    tooltip.innerHTML = `
      <div class="ai-smart-apply-tooltip">
        <div class="tooltip-header">
          <span class="tooltip-icon">⚠️</span>
          <span class="tooltip-title">Review Required</span>
        </div>
        <div class="tooltip-body">
          <p class="tooltip-label">${escapeHtml(field.label || field.placeholder || 'Unknown field')}</p>
          ${analysis.value ? `
            <p class="tooltip-suggestion">Suggested: <strong>${escapeHtml(analysis.value)}</strong></p>
          ` : ''}
          <p class="tooltip-confidence">Confidence: ${Math.round((analysis.confidence || 0) * 100)}%</p>
          ${analysis.isSensitive ? '<p class="tooltip-warning">⚠️ Sensitive field - manual review required</p>' : ''}
        </div>
        <div class="tooltip-actions">
          <input type="text" class="tooltip-input" placeholder="Enter value..." value="${escapeHtml(analysis.value || '')}">
          <div class="tooltip-buttons">
            <button class="tooltip-btn tooltip-btn-accept">Accept</button>
            <button class="tooltip-btn tooltip-btn-skip">Skip</button>
          </div>
          <label class="tooltip-save">
            <input type="checkbox" checked> Save for future
          </label>
        </div>
      </div>
    `;
    
    // Position tooltip
    positionTooltip(tooltip, field.element);
    
    // Add event listeners
    tooltip.querySelector('.tooltip-btn-accept').addEventListener('click', () => {
      handleInterventionAccept(intervention, tooltip);
    });
    
    tooltip.querySelector('.tooltip-btn-skip').addEventListener('click', () => {
      handleInterventionSkip(intervention, tooltip);
    });
    
    tooltip.querySelector('.tooltip-input').addEventListener('keypress', (e) => {
      if (e.key === 'Enter') {
        handleInterventionAccept(intervention, tooltip);
      }
    });
    
    document.body.appendChild(tooltip);
  }
  
  function positionTooltip(tooltip, element) {
    const rect = element.getBoundingClientRect();
    
    tooltip.style.position = 'fixed';
    tooltip.style.top = `${rect.bottom + 5}px`;
    tooltip.style.left = `${rect.left}px`;
    tooltip.style.zIndex = '2147483647';
  }
  
  async function handleInterventionAccept(intervention, tooltip) {
    const input = tooltip.querySelector('.tooltip-input');
    const saveCheckbox = tooltip.querySelector('.tooltip-save input');
    const value = input.value;
    
    // Fill the field
    await fillFieldElement(intervention.field.element, value, intervention.field.type);
    
    // Remove from pending
    state.pendingInterventions = state.pendingInterventions.filter(i => i.id !== intervention.id);
    
    // Update highlights
    removeHighlight(intervention.field.element);
    highlightField({ element: intervention.field.element, type: 'success' });
    
    // Remove tooltip
    tooltip.remove();
    
    // Notify background
    chrome.runtime.sendMessage({
      type: 'INTERVENTION_RESPONSE',
      data: {
        interventionId: intervention.id,
        response: value,
        saveForFuture: saveCheckbox.checked,
        questionText: intervention.field.label || intervention.field.placeholder,
      },
    });
    
    setTimeout(() => removeHighlight(intervention.field.element), 1000);
  }
  
  function handleInterventionSkip(intervention, tooltip) {
    // Remove from pending
    state.pendingInterventions = state.pendingInterventions.filter(i => i.id !== intervention.id);
    
    // Update highlights
    removeHighlight(intervention.field.element);
    
    // Remove tooltip
    tooltip.remove();
  }
  
  // Highlighting
  function highlightField(data) {
    const element = data.element;
    const type = data.type || 'default';
    
    const colors = {
      default: '#2196F3',
      success: '#4CAF50',
      intervention: '#FF9800',
      error: '#f44336',
    };
    
    element.style.outline = `3px solid ${colors[type]}`;
    element.style.outlineOffset = '2px';
    element.classList.add(CONFIG.HIGHLIGHT_CLASS);
    element.dataset.highlightType = type;
  }
  
  function removeHighlight(element) {
    element.style.outline = '';
    element.style.outlineOffset = '';
    element.classList.remove(CONFIG.HIGHLIGHT_CLASS);
    delete element.dataset.highlightType;
  }
  
  function clearHighlights() {
    document.querySelectorAll(`.${CONFIG.HIGHLIGHT_CLASS}`).forEach(removeHighlight);
  }
  
  // Mutation observer for dynamic forms
  function setupMutationObserver() {
    const observer = new MutationObserver((mutations) => {
      let shouldRescan = false;
      
      for (const mutation of mutations) {
        if (mutation.type === 'childList') {
          for (const node of mutation.addedNodes) {
            if (node.nodeType === Node.ELEMENT_NODE) {
              if (node.tagName === 'FORM' || node.querySelector('form')) {
                shouldRescan = true;
                break;
              }
            }
          }
        }
      }
      
      if (shouldRescan) {
        setTimeout(scanForForms, CONFIG.DETECTION_DELAY);
      }
    });
    
    observer.observe(document.body, {
      childList: true,
      subtree: true,
    });
  }
  
  // Utilities
  function getFormState() {
    return {
      isActive: state.isActive,
      hasForm: !!state.currentForm,
      fieldCount: state.detectedFields.length,
      filledCount: state.filledFields.length,
      pendingInterventions: state.pendingInterventions.length,
    };
  }
  
  function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
  }
  
  function sleep(ms) {
    return new Promise(resolve => setTimeout(resolve, ms));
  }
  
  // Expose for debugging
  window.__aiSmartApply = {
    state,
    scanForForms,
    getFormState,
  };
  
})();
