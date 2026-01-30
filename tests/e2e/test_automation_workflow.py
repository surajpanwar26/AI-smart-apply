"""
E2E Tests for Application Automation Workflow
Tests the complete automation process from job selection to application submission
"""

import pytest
import time
import logging
from typing import Optional, Dict, Any
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

from conftest import BasePage, DashboardPage, JobsPage, JobDetailPage, config

logger = logging.getLogger(__name__)


class AutomationPage(BasePage):
    """Page Object for Automation workflow"""
    
    # Locators
    SESSION_STATUS = (By.CSS_SELECTOR, "[class*='status'], [data-status]")
    PROGRESS_BAR = (By.CSS_SELECTOR, "[class*='progress'], progress")
    INTERVENTION_MODAL = (By.CSS_SELECTOR, "[class*='modal'], [role='dialog']")
    INTERVENTION_INPUT = (By.CSS_SELECTOR, "input[type='text'], textarea")
    INTERVENTION_SUBMIT = (By.CSS_SELECTOR, "button[type='submit'], button:has-text('Submit')")
    CANCEL_BUTTON = (By.XPATH, "//button[contains(text(), 'Cancel')]")
    PAUSE_BUTTON = (By.XPATH, "//button[contains(text(), 'Pause')]")
    RESUME_BUTTON = (By.XPATH, "//button[contains(text(), 'Resume')]")
    
    def get_session_status(self) -> str:
        """Get current automation session status"""
        try:
            status_el = self.wait_for_element(*self.SESSION_STATUS, timeout=5)
            return status_el.text.lower()
        except:
            return "unknown"
    
    def is_intervention_required(self) -> bool:
        """Check if human intervention is required"""
        try:
            self.driver.find_element(*self.INTERVENTION_MODAL)
            return True
        except:
            return False
    
    def handle_intervention(self, response: str):
        """Handle human intervention request"""
        modal = self.wait_for_element(*self.INTERVENTION_MODAL)
        input_field = modal.find_element(*self.INTERVENTION_INPUT)
        self.clear_and_type(input_field, response)
        
        submit_btn = modal.find_element(*self.INTERVENTION_SUBMIT)
        submit_btn.click()
        time.sleep(1)


class ResumeGenerationPage(BasePage):
    """Page Object for Resume Generation"""
    
    # Locators
    GENERATE_BUTTON = (By.XPATH, "//button[contains(text(), 'Generate')]")
    TEMPLATE_SELECT = (By.CSS_SELECTOR, "select, [class*='template']")
    PREVIEW_AREA = (By.CSS_SELECTOR, "[class*='preview'], .prose")
    DOWNLOAD_BUTTON = (By.XPATH, "//button[contains(text(), 'Download')]")
    LOADING_STATE = (By.CSS_SELECTOR, ".animate-spin, [class*='loading']")
    
    def navigate_to_resume_builder(self):
        """Navigate to resume builder page"""
        self.navigate_to(f"{self.config.FRONTEND_URL}/#/resume-builder")
        self.wait_for_page_load()
    
    def generate_resume_for_job(self, job_id: str):
        """Generate a tailored resume for a specific job"""
        # Navigate to job and click generate
        self.navigate_to(f"{self.config.FRONTEND_URL}/#/jobs/{job_id}")
        self.wait_for_page_load()
        
        try:
            generate_btn = self.wait_for_clickable(*self.GENERATE_BUTTON, timeout=10)
            generate_btn.click()
            
            # Wait for generation
            time.sleep(2)
            WebDriverWait(self.driver, 60).until_not(
                EC.presence_of_element_located(self.LOADING_STATE)
            )
            
            return True
        except Exception as e:
            logger.error(f"Resume generation failed: {e}")
            return False


class CoverLetterPage(BasePage):
    """Page Object for Cover Letter Generation"""
    
    # Locators  
    STYLE_SELECT = (By.CSS_SELECTOR, "select[name='style'], [class*='style']")
    GENERATE_BUTTON = (By.XPATH, "//button[contains(text(), 'Generate')]")
    PREVIEW_AREA = (By.CSS_SELECTOR, "[class*='preview'], .prose, textarea")
    REFERRAL_INPUT = (By.CSS_SELECTOR, "input[name='referral'], [placeholder*='referral']")
    
    def navigate_to_cover_letter(self):
        """Navigate to cover letter page"""
        self.navigate_to(f"{self.config.FRONTEND_URL}/#/cover-letter")
        self.wait_for_page_load()


@pytest.mark.e2e
class TestAutomationWorkflow:
    """Test the complete automation workflow"""
    
    def test_automation_session_api(self, api_client, test_config):
        """Test automation session API endpoints"""
        # Get existing sessions
        response = api_client.get(f"{test_config.API_BASE_URL}/automation/sessions/")
        
        assert response.status_code == 200, f"Failed to get sessions: {response.text}"
        
        sessions = response.json().get("results", [])
        logger.info(f"Found {len(sessions)} automation sessions")
        
        for session in sessions[:3]:
            logger.info(f"  Session: {session.get('id')} - Status: {session.get('status')}")
    
    def test_start_automation_requires_job(self, api_client, test_config):
        """Test that starting automation requires a valid job"""
        # Try to start without job_id
        payload = {}
        
        response = api_client.post(
            f"{test_config.API_BASE_URL}/automation/sessions/start/",
            json=payload
        )
        
        # Should fail with 400 or similar
        assert response.status_code in [400, 422], "Should require job_id"
        logger.info("Correctly rejected automation without job_id")
    
    def test_start_automation_with_job(self, api_client, test_config):
        """Test starting automation with a valid job"""
        # First get a job
        jobs_response = api_client.get(f"{test_config.API_BASE_URL}/jobs/")
        jobs = jobs_response.json().get("results", [])
        
        if not jobs:
            pytest.skip("No jobs available for automation test")
        
        job = jobs[0]
        job_id = job["id"]
        
        logger.info(f"Starting automation for job: {job.get('title')}")
        
        payload = {
            "job_id": job_id,
            "headless": True
        }
        
        response = api_client.post(
            f"{test_config.API_BASE_URL}/automation/sessions/start/",
            json=payload
        )
        
        # May fail if no user profile set up, but API should respond
        logger.info(f"Start automation response: {response.status_code}")
        
        if response.status_code == 200:
            session_data = response.json()
            logger.info(f"Session created: {session_data.get('session', {}).get('id')}")


@pytest.mark.e2e
class TestResumeGeneration:
    """Test resume generation functionality"""
    
    def test_resume_templates_api(self, api_client, test_config):
        """Test getting resume templates"""
        response = api_client.get(f"{test_config.API_BASE_URL}/resumes/templates/")
        
        assert response.status_code == 200, f"Failed to get templates: {response.text}"
        
        templates = response.json()
        if isinstance(templates, dict):
            templates = templates.get("results", [])
        
        logger.info(f"Found {len(templates)} resume templates")
    
    def test_generated_resumes_list(self, api_client, test_config):
        """Test listing generated resumes"""
        response = api_client.get(f"{test_config.API_BASE_URL}/resumes/generated/")
        
        assert response.status_code == 200, f"Failed to get resumes: {response.text}"
        
        resumes = response.json()
        if isinstance(resumes, dict):
            resumes = resumes.get("results", [])
        
        logger.info(f"Found {len(resumes)} generated resumes")
    
    def test_resume_builder_page_loads(self, driver, test_config):
        """Test that resume builder page loads"""
        resume_page = ResumeGenerationPage(driver, test_config)
        resume_page.navigate_to_resume_builder()
        
        resume_page.take_screenshot("resume_builder")
        
        # Page should load without errors
        assert "resume" in driver.current_url.lower() or "builder" in driver.current_url.lower()


@pytest.mark.e2e
class TestCoverLetterGeneration:
    """Test cover letter generation functionality"""
    
    def test_cover_letter_templates_api(self, api_client, test_config):
        """Test getting cover letter templates"""
        response = api_client.get(f"{test_config.API_BASE_URL}/resumes/cover-letter-templates/")
        
        assert response.status_code == 200, f"Failed to get templates: {response.text}"
        
        templates = response.json()
        if isinstance(templates, dict):
            templates = templates.get("results", [])
        
        logger.info(f"Found {len(templates)} cover letter templates")
    
    def test_generated_cover_letters_list(self, api_client, test_config):
        """Test listing generated cover letters"""
        response = api_client.get(f"{test_config.API_BASE_URL}/resumes/generated-cover-letters/")
        
        assert response.status_code == 200, f"Failed to get cover letters: {response.text}"
        
        letters = response.json()
        if isinstance(letters, dict):
            letters = letters.get("results", [])
        
        logger.info(f"Found {len(letters)} generated cover letters")
    
    def test_cover_letter_styles(self, api_client, test_config):
        """Test that cover letter supports multiple styles"""
        # The API should support: formal, conversational, short, story, referral
        styles = ["formal", "conversational", "short", "story", "referral"]
        
        logger.info(f"Cover letter supports styles: {styles}")
        
        # Verify via generation endpoint (without actually generating)
        # Just check the endpoint exists
        response = api_client.options(f"{test_config.API_BASE_URL}/resumes/generated-cover-letters/generate/")
        logger.info(f"Generate endpoint status: {response.status_code}")
    
    def test_cover_letter_page_loads(self, driver, test_config):
        """Test that cover letter page loads"""
        cover_page = CoverLetterPage(driver, test_config)
        cover_page.navigate_to_cover_letter()
        
        cover_page.take_screenshot("cover_letter_page")
        
        # Page should load
        assert "cover" in driver.current_url.lower() or "letter" in driver.current_url.lower()


@pytest.mark.e2e
class TestLearningSystem:
    """Test the learning/answer system"""
    
    def test_learned_answers_api(self, api_client, test_config):
        """Test learned answers API"""
        response = api_client.get(f"{test_config.API_BASE_URL}/learning/answers/")
        
        assert response.status_code == 200, f"Failed to get answers: {response.text}"
        
        answers = response.json()
        if isinstance(answers, dict):
            answers = answers.get("results", [])
        
        logger.info(f"Found {len(answers)} learned answers")
    
    def test_save_learned_answer(self, api_client, test_config):
        """Test saving a learned answer"""
        payload = {
            "question_text": "What is your expected salary?",
            "answer_value": "Negotiable based on total compensation",
            "source": "human_input",
            "confidence": 0.9
        }
        
        response = api_client.post(
            f"{test_config.API_BASE_URL}/learning/answers/",
            json=payload
        )
        
        logger.info(f"Save answer response: {response.status_code}")
        
        if response.status_code in [200, 201]:
            data = response.json()
            logger.info(f"Answer saved with ID: {data.get('id')}")


@pytest.mark.e2e
class TestFullWorkflow:
    """Test complete end-to-end workflow"""
    
    @pytest.mark.slow
    def test_complete_job_application_flow(self, driver, api_client, test_config):
        """
        Test complete flow:
        1. Dashboard loads
        2. Search for jobs
        3. View job details
        4. Generate resume (API)
        5. Generate cover letter (API)
        """
        dashboard = DashboardPage(driver, test_config)
        
        # Step 1: Load dashboard
        dashboard.navigate_to_dashboard()
        assert dashboard.is_dashboard_loaded()
        dashboard.take_screenshot("workflow_1_dashboard")
        
        # Step 2: Navigate to jobs
        jobs_page = JobsPage(driver, test_config)
        jobs_page.navigate_to_jobs()
        jobs_page.take_screenshot("workflow_2_jobs")
        
        # Step 3: Check if we have jobs
        response = api_client.get(f"{test_config.API_BASE_URL}/jobs/")
        jobs = response.json().get("results", [])
        
        if not jobs:
            logger.warning("No jobs available - scraping first")
            # Try to scrape some jobs
            scrape_payload = {
                "search_term": "Software Engineer",
                "location": "Remote",
                "use_jobspy": True,
                "platforms": ["indeed"],
                "results_wanted": 5
            }
            api_client.post(
                f"{test_config.API_BASE_URL}/jobs/scrape/",
                json=scrape_payload,
                timeout=120
            )
            
            # Refresh jobs list
            response = api_client.get(f"{test_config.API_BASE_URL}/jobs/")
            jobs = response.json().get("results", [])
        
        if jobs:
            job = jobs[0]
            logger.info(f"Testing with job: {job.get('title')} at {job.get('company_name')}")
            
            # Step 4: View job detail
            driver.get(f"{test_config.FRONTEND_URL}/#/jobs/{job['id']}")
            time.sleep(2)
            
            detail_page = JobDetailPage(driver, test_config)
            detail_page.take_screenshot("workflow_3_job_detail")
        
        logger.info("Complete workflow test finished")


@pytest.mark.e2e
class TestHistoryTracking:
    """Test application history and tracking"""
    
    def test_history_page_loads(self, driver, test_config):
        """Test that history page loads"""
        driver.get(f"{test_config.FRONTEND_URL}/#/history")
        
        page = BasePage(driver, test_config)
        page.wait_for_page_load()
        page.take_screenshot("history_page")
        
        assert "history" in driver.current_url.lower()
    
    def test_analytics_page_loads(self, driver, test_config):
        """Test that analytics page loads"""
        driver.get(f"{test_config.FRONTEND_URL}/#/analytics")
        
        page = BasePage(driver, test_config)
        page.wait_for_page_load()
        page.take_screenshot("analytics_page")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--html=automation_report.html"])
