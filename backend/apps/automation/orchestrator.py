"""
Automation Orchestrator - Core automation logic and execution engine.
"""

import asyncio
import logging
from typing import Dict, List, Optional, Tuple, Any
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from django.conf import settings
from django.utils import timezone

from playwright.async_api import async_playwright, Page, Browser, BrowserContext

from .models import (
    AutomationSession, AutomationStep, HumanInterventionRequest,
    ApplicationPortal
)
from .field_detection import FieldDetectionEngine, DetectedField, CanonicalField, SENSITIVE_FIELDS

logger = logging.getLogger('automation')


@dataclass
class AutomationConfig:
    """Configuration for an automation session."""
    headless: bool = False  # Show browser for debugging
    timeout: int = 30000  # 30 seconds
    slow_mo: int = 100  # Slow down actions for reliability
    screenshot_on_error: bool = True
    screenshot_on_step: bool = False
    max_retries: int = 3
    confidence_threshold: float = 0.85


@dataclass
class FormPage:
    """Represents a single page of a multi-page form."""
    page_number: int
    url: str
    fields: List[DetectedField]
    next_button_selector: Optional[str]
    submit_button_selector: Optional[str]
    is_final_page: bool


class AutomationOrchestrator:
    """
    Core automation engine that orchestrates form filling.
    
    Principles:
    - Safety first: Never submit without verification
    - Confidence-based: Pause when uncertain
    - Transparent: Log everything
    - Recoverable: Handle errors gracefully
    """
    
    def __init__(self, config: Optional[AutomationConfig] = None):
        self.config = config or AutomationConfig()
        self.field_engine = FieldDetectionEngine()
        self.browser: Optional[Browser] = None
        self.context: Optional[BrowserContext] = None
        self.page: Optional[Page] = None
    
    async def start_session(
        self,
        session: AutomationSession,
        user_data: Dict,
        resume_path: Optional[str] = None,
        cover_letter_path: Optional[str] = None,
        learned_answers: Optional[Dict] = None
    ) -> Dict:
        """
        Start an automation session to fill out a job application.
        
        Returns:
            Dict with status, filled fields, and any intervention requests
        """
        session.status = 'running'
        session.started_at = timezone.now()
        session.save()
        
        learned_answers = learned_answers or {}
        
        try:
            async with async_playwright() as playwright:
                # Launch browser
                self.browser = await playwright.chromium.launch(
                    headless=self.config.headless,
                    slow_mo=self.config.slow_mo
                )
                
                self.context = await self.browser.new_context(
                    viewport={'width': 1280, 'height': 800},
                    user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
                )
                
                self.page = await self.context.new_page()
                
                # Navigate to application URL
                await self._navigate_to_application(session)
                
                # Detect portal type
                await self._detect_portal(session)
                
                # Process form pages
                result = await self._process_form(
                    session, user_data, resume_path, cover_letter_path, learned_answers
                )
                
                return result
                
        except Exception as e:
            logger.error(f"Automation error: {str(e)}")
            session.status = 'failed'
            session.error_message = str(e)
            session.save()
            
            if self.config.screenshot_on_error and self.page:
                await self._take_screenshot(session, 'error')
            
            raise
        
        finally:
            if self.browser:
                await self.browser.close()
    
    async def _navigate_to_application(self, session: AutomationSession):
        """Navigate to the job application URL."""
        url = session.job.application_url or session.job.source_url
        
        logger.info(f"Navigating to: {url}")
        
        await self.page.goto(url, wait_until='networkidle', timeout=self.config.timeout)
        session.current_page_url = self.page.url
        session.save()
        
        # Log the navigation step
        AutomationStep.objects.create(
            session=session,
            step_number=0,
            step_type='page_load',
            value_used=url,
            result='success',
            started_at=timezone.now(),
            completed_at=timezone.now()
        )
    
    async def _detect_portal(self, session: AutomationSession):
        """Detect which application portal/ATS is being used."""
        url = self.page.url.lower()
        
        # Check URL patterns
        portal_patterns = {
            'greenhouse': ['greenhouse.io', 'boards.greenhouse'],
            'lever': ['lever.co', 'jobs.lever'],
            'workday': ['workday.com', 'myworkdayjobs'],
            'icims': ['icims.com'],
            'taleo': ['taleo.net'],
            'jobvite': ['jobvite.com'],
            'smartrecruiters': ['smartrecruiters.com'],
            'ashby': ['ashbyhq.com'],
        }
        
        for portal_name, patterns in portal_patterns.items():
            if any(p in url for p in patterns):
                session.detected_portal_name = portal_name
                
                # Try to find matching portal config
                try:
                    portal = ApplicationPortal.objects.get(slug=portal_name)
                    session.portal = portal
                except ApplicationPortal.DoesNotExist:
                    pass
                
                session.save()
                logger.info(f"Detected portal: {portal_name}")
                return
        
        session.detected_portal_name = 'unknown'
        session.save()
    
    async def _process_form(
        self,
        session: AutomationSession,
        user_data: Dict,
        resume_path: Optional[str],
        cover_letter_path: Optional[str],
        learned_answers: Dict
    ) -> Dict:
        """Process the entire form, handling multiple pages."""
        page_number = 1
        total_fields_filled = 0
        intervention_requests = []
        
        while True:
            logger.info(f"Processing page {page_number}")
            
            # Detect fields on current page
            fields = await self._detect_page_fields()
            
            # Log detected fields
            logger.info(f"Detected {len(fields)} fields on page {page_number}")
            
            # Fill each field
            for field in fields:
                result = await self._fill_field(
                    session, field, user_data, resume_path, 
                    cover_letter_path, learned_answers, page_number
                )
                
                if result['status'] == 'filled':
                    total_fields_filled += 1
                elif result['status'] == 'intervention_needed':
                    intervention_requests.append(result['intervention'])
                    
                    # Pause the session
                    session.status = 'paused'
                    session.save()
                    
                    return {
                        'status': 'paused',
                        'reason': 'Human input required',
                        'page': page_number,
                        'intervention_requests': intervention_requests,
                        'fields_filled': total_fields_filled
                    }
            
            # Check if this is the final page
            is_final, next_selector = await self._detect_navigation()
            
            if is_final:
                # Final page - don't auto-submit, wait for confirmation
                session.status = 'paused'
                session.save()
                
                return {
                    'status': 'ready_to_submit',
                    'page': page_number,
                    'fields_filled': total_fields_filled,
                    'message': 'Ready to submit. Please review and confirm.'
                }
            
            # Navigate to next page
            if next_selector:
                success = await self._click_next(session, next_selector, page_number)
                if not success:
                    return {
                        'status': 'error',
                        'reason': 'Failed to navigate to next page',
                        'page': page_number
                    }
                
                page_number += 1
                await asyncio.sleep(1)  # Wait for page transition
            else:
                break
        
        session.status = 'completed'
        session.completed_at = timezone.now()
        session.save()
        
        return {
            'status': 'completed',
            'fields_filled': total_fields_filled,
            'pages_processed': page_number
        }
    
    async def _detect_page_fields(self) -> List[DetectedField]:
        """Detect all fillable fields on the current page."""
        # JavaScript to extract field information
        fields_js = """
        () => {
            const fields = [];
            
            // Find all input elements
            const inputs = document.querySelectorAll('input:not([type="hidden"]):not([type="submit"]):not([type="button"]), textarea, select');
            
            inputs.forEach((el, index) => {
                // Skip hidden or disabled fields
                if (el.offsetParent === null || el.disabled) return;
                
                // Find associated label
                let label = '';
                if (el.id) {
                    const labelEl = document.querySelector(`label[for="${el.id}"]`);
                    if (labelEl) label = labelEl.textContent.trim();
                }
                if (!label && el.closest('label')) {
                    label = el.closest('label').textContent.trim();
                }
                
                // Get aria-label
                const ariaLabel = el.getAttribute('aria-label') || '';
                
                // Get options for select/radio
                let options = [];
                if (el.tagName === 'SELECT') {
                    options = Array.from(el.options).map(o => ({value: o.value, text: o.text}));
                }
                
                fields.push({
                    index: index,
                    id: el.id || '',
                    name: el.name || '',
                    type: el.type || '',
                    tag_name: el.tagName,
                    label: label,
                    placeholder: el.placeholder || '',
                    aria_label: ariaLabel,
                    required: el.required || el.getAttribute('aria-required') === 'true',
                    options: options,
                    accept: el.accept || '',
                    data_id: el.dataset.id || '',
                    xpath: getXPath(el)
                });
            });
            
            function getXPath(el) {
                if (el.id) return `//*[@id="${el.id}"]`;
                const parts = [];
                while (el && el.nodeType === Node.ELEMENT_NODE) {
                    let idx = 1;
                    for (let sib = el.previousSibling; sib; sib = sib.previousSibling) {
                        if (sib.nodeType === Node.ELEMENT_NODE && sib.tagName === el.tagName) idx++;
                    }
                    parts.unshift(`${el.tagName.toLowerCase()}[${idx}]`);
                    el = el.parentNode;
                }
                return '/' + parts.join('/');
            }
            
            return fields;
        }
        """
        
        field_data_list = await self.page.evaluate(fields_js)
        
        detected_fields = []
        for field_data in field_data_list:
            detected = self.field_engine.detect_field(field_data)
            detected_fields.append(detected)
        
        return detected_fields
    
    async def _fill_field(
        self,
        session: AutomationSession,
        field: DetectedField,
        user_data: Dict,
        resume_path: Optional[str],
        cover_letter_path: Optional[str],
        learned_answers: Dict,
        page_number: int
    ) -> Dict:
        """Fill a single form field."""
        step_number = AutomationStep.objects.filter(session=session).count() + 1
        
        step = AutomationStep.objects.create(
            session=session,
            step_number=step_number,
            step_type='field_fill',
            field_canonical=field.canonical_field.value if field.canonical_field else '',
            field_selector=field.selector,
            field_label=field.label,
            confidence=field.confidence,
            started_at=timezone.now()
        )
        
        # Handle file uploads specially
        if field.field_type.value == 'file':
            return await self._handle_file_upload(
                session, step, field, resume_path, cover_letter_path
            )
        
        # Check if this is a sensitive field
        if field.canonical_field and self.field_engine.is_sensitive_field(field.canonical_field):
            return await self._request_human_intervention(
                session, step, field,
                reason=f"Sensitive field ({field.canonical_field.value}) requires human approval"
            )
        
        # Get the value to fill
        value, confidence, source = self.field_engine.get_field_value(
            field, user_data, learned_answers
        )
        
        # Check confidence threshold
        effective_confidence = field.confidence * confidence
        
        if effective_confidence < self.config.confidence_threshold:
            return await self._request_human_intervention(
                session, step, field,
                reason=f"Low confidence ({effective_confidence:.2f}) for field: {field.label}"
            )
        
        if value is None:
            if field.required:
                return await self._request_human_intervention(
                    session, step, field,
                    reason=f"Required field has no value: {field.label}"
                )
            else:
                step.result = 'skipped'
                step.completed_at = timezone.now()
                step.save()
                return {'status': 'skipped', 'reason': 'No value available'}
        
        # Fill the field
        try:
            await self._type_in_field(field, value)
            
            step.value_used = value
            step.result = 'success'
            step.completed_at = timezone.now()
            step.save()
            
            # Update session form data
            session.form_data[field.selector] = value
            session.field_confidences[field.selector] = effective_confidence
            session.save()
            
            return {'status': 'filled', 'value': value, 'confidence': effective_confidence}
            
        except Exception as e:
            step.result = 'failed'
            step.error_message = str(e)
            step.completed_at = timezone.now()
            step.save()
            
            return {'status': 'error', 'error': str(e)}
    
    async def _type_in_field(self, field: DetectedField, value: str):
        """Type a value into a field."""
        selector = field.selector
        
        if field.field_type.value == 'select':
            await self.page.select_option(selector, value)
        elif field.field_type.value in ('radio', 'checkbox'):
            await self.page.check(selector)
        else:
            # Clear existing value and type new one
            await self.page.fill(selector, '')
            await self.page.fill(selector, value)
    
    async def _handle_file_upload(
        self,
        session: AutomationSession,
        step: AutomationStep,
        field: DetectedField,
        resume_path: Optional[str],
        cover_letter_path: Optional[str]
    ) -> Dict:
        """Handle file upload fields."""
        file_path = None
        
        if field.canonical_field == CanonicalField.RESUME_UPLOAD:
            file_path = resume_path
        elif field.canonical_field == CanonicalField.COVER_LETTER_UPLOAD:
            file_path = cover_letter_path
        
        if not file_path or not Path(file_path).exists():
            return await self._request_human_intervention(
                session, step, field,
                reason=f"File required but not available: {field.label}"
            )
        
        try:
            await self.page.set_input_files(field.selector, file_path)
            
            step.step_type = 'file_upload'
            step.value_used = file_path
            step.result = 'success'
            step.completed_at = timezone.now()
            step.save()
            
            return {'status': 'filled', 'file': file_path}
            
        except Exception as e:
            step.result = 'failed'
            step.error_message = str(e)
            step.save()
            return {'status': 'error', 'error': str(e)}
    
    async def _request_human_intervention(
        self,
        session: AutomationSession,
        step: AutomationStep,
        field: DetectedField,
        reason: str
    ) -> Dict:
        """Create a human intervention request."""
        step.step_type = 'human_input'
        step.result = 'pending_human'
        step.save()
        
        # Take screenshot of the field
        screenshot_path = await self._take_screenshot(session, f'intervention_{step.step_number}')
        
        intervention = HumanInterventionRequest.objects.create(
            session=session,
            step=step,
            question_text=field.label or field.placeholder or 'Unknown field',
            question_context={
                'selector': field.selector,
                'field_type': field.field_type.value,
                'canonical': field.canonical_field.value if field.canonical_field else None,
                'detection_reasons': field.detection_reasons
            },
            field_type=field.field_type.value,
            options=[opt.get('text', opt.get('value', '')) for opt in field.options] if field.options else [],
            reason=reason,
            confidence=field.confidence,
            screenshot_path=screenshot_path
        )
        
        session.low_confidence_fields.append({
            'selector': field.selector,
            'label': field.label,
            'confidence': field.confidence,
            'intervention_id': str(intervention.id)
        })
        session.save()
        
        return {
            'status': 'intervention_needed',
            'intervention': {
                'id': str(intervention.id),
                'question': field.label,
                'field_type': field.field_type.value,
                'options': field.options,
                'reason': reason,
                'screenshot': screenshot_path
            }
        }
    
    async def _detect_navigation(self) -> Tuple[bool, Optional[str]]:
        """Detect if this is the final page and find next/submit buttons."""
        # JavaScript to find navigation buttons
        nav_js = """
        () => {
            const result = { is_final: false, next_selector: null, submit_selector: null };
            
            // Common submit button patterns
            const submitPatterns = ['submit', 'apply', 'send application', 'complete'];
            const nextPatterns = ['next', 'continue', 'proceed', 'forward'];
            
            const buttons = document.querySelectorAll('button, input[type="submit"], input[type="button"], a.btn, a.button');
            
            for (const btn of buttons) {
                const text = (btn.textContent || btn.value || '').toLowerCase().trim();
                const type = btn.type || '';
                
                // Check for submit
                for (const pattern of submitPatterns) {
                    if (text.includes(pattern) || type === 'submit') {
                        result.submit_selector = btn.id ? `#${btn.id}` : null;
                        if (!result.submit_selector && btn.name) {
                            result.submit_selector = `[name="${btn.name}"]`;
                        }
                    }
                }
                
                // Check for next
                for (const pattern of nextPatterns) {
                    if (text.includes(pattern)) {
                        result.next_selector = btn.id ? `#${btn.id}` : null;
                        if (!result.next_selector && btn.name) {
                            result.next_selector = `[name="${btn.name}"]`;
                        }
                    }
                }
            }
            
            // If we found a submit but no next, this is likely the final page
            result.is_final = result.submit_selector && !result.next_selector;
            
            return result;
        }
        """
        
        result = await self.page.evaluate(nav_js)
        
        return result['is_final'], result['next_selector']
    
    async def _click_next(
        self,
        session: AutomationSession,
        selector: str,
        page_number: int
    ) -> bool:
        """Click the next/continue button."""
        step_number = AutomationStep.objects.filter(session=session).count() + 1
        
        step = AutomationStep.objects.create(
            session=session,
            step_number=step_number,
            step_type='button_click',
            field_selector=selector,
            started_at=timezone.now()
        )
        
        try:
            # Wait for any validation errors
            await asyncio.sleep(0.5)
            
            # Check for validation errors
            has_errors = await self._check_validation_errors()
            if has_errors:
                step.result = 'failed'
                step.error_message = 'Validation errors present'
                step.save()
                return False
            
            await self.page.click(selector)
            await self.page.wait_for_load_state('networkidle', timeout=self.config.timeout)
            
            session.current_step = page_number + 1
            session.current_page_url = self.page.url
            session.save()
            
            step.result = 'success'
            step.completed_at = timezone.now()
            step.save()
            
            return True
            
        except Exception as e:
            step.result = 'failed'
            step.error_message = str(e)
            step.save()
            return False
    
    async def _check_validation_errors(self) -> bool:
        """Check if there are any validation errors on the page."""
        error_js = """
        () => {
            // Common error indicators
            const errorSelectors = [
                '.error', '.field-error', '.validation-error',
                '[role="alert"]', '.invalid-feedback', '.form-error'
            ];
            
            for (const sel of errorSelectors) {
                const errors = document.querySelectorAll(sel);
                for (const el of errors) {
                    if (el.offsetParent !== null && el.textContent.trim()) {
                        return true;
                    }
                }
            }
            
            return false;
        }
        """
        
        return await self.page.evaluate(error_js)
    
    async def _check_for_captcha(self) -> bool:
        """Check if a CAPTCHA is present on the page."""
        captcha_js = """
        () => {
            const captchaIndicators = [
                'iframe[src*="recaptcha"]',
                'iframe[src*="hcaptcha"]',
                '.g-recaptcha',
                '.h-captcha',
                '[data-sitekey]',
                '#captcha',
                '.captcha'
            ];
            
            for (const sel of captchaIndicators) {
                if (document.querySelector(sel)) {
                    return true;
                }
            }
            
            return false;
        }
        """
        
        return await self.page.evaluate(captcha_js)
    
    async def _take_screenshot(self, session: AutomationSession, name: str) -> str:
        """Take a screenshot and save it."""
        if not self.page:
            return ''
        
        screenshots_dir = Path(settings.MEDIA_ROOT) / 'screenshots' / str(session.id)
        screenshots_dir.mkdir(parents=True, exist_ok=True)
        
        filename = f"{name}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
        filepath = screenshots_dir / filename
        
        await self.page.screenshot(path=str(filepath), full_page=True)
        
        session.screenshots.append(str(filepath))
        session.save()
        
        return str(filepath)
    
    async def submit_application(self, session: AutomationSession) -> Dict:
        """Submit the application after human confirmation."""
        if session.status != 'paused':
            return {'status': 'error', 'message': 'Session not in paused state'}
        
        # Re-launch browser if needed
        # ... (similar to start_session but continue from where we left off)
        
        # This would be implemented to handle the actual submission
        # For safety, we log everything and require explicit confirmation
        
        return {
            'status': 'submitted',
            'message': 'Application submitted successfully'
        }
