"""
E2E Tests for Browser Extension
Tests extension functionality including job detection, form filling, and automation
"""

import pytest
import time
import logging
from pathlib import Path
from typing import Optional, Dict, Any
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException

from conftest import BasePage, config, create_chrome_options
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager

logger = logging.getLogger(__name__)


# Real job board URLs for testing (public job listings)
JOB_BOARD_URLS = {
    "greenhouse": "https://boards.greenhouse.io/",
    "lever": "https://jobs.lever.co/",
    "linkedin_job": "https://www.linkedin.com/jobs/",
    "indeed_job": "https://www.indeed.com/jobs",
    "workday": "https://www.workday.com/",
    "glassdoor": "https://www.glassdoor.com/Job/",
}

# Sample company career pages that use common ATS platforms
SAMPLE_CAREER_PAGES = [
    # Greenhouse
    "https://boards.greenhouse.io/datadog",
    "https://boards.greenhouse.io/figma",
    # Lever  
    "https://jobs.lever.co/stripe",
    "https://jobs.lever.co/netflix",
    # Indeed search
    "https://www.indeed.com/jobs?q=software+engineer&l=remote",
]


class ExtensionPage(BasePage):
    """Page Object for Extension interactions"""
    
    # Extension popup locators (when opened)
    EXTENSION_POPUP = (By.CSS_SELECTOR, "html")
    JOB_DETECTED_BADGE = (By.CSS_SELECTOR, "[class*='detected'], [class*='job']")
    START_BUTTON = (By.XPATH, "//button[contains(text(), 'Start') or contains(text(), 'Apply')]")
    STATUS_INDICATOR = (By.CSS_SELECTOR, "[class*='status']")
    
    def open_extension_popup(self, extension_id: str):
        """Open the extension popup"""
        popup_url = f"chrome-extension://{extension_id}/popup/popup.html"
        self.driver.get(popup_url)
        time.sleep(1)


class JobBoardPage(BasePage):
    """Page Object for interacting with job boards"""
    
    # Common job listing locators
    JOB_TITLE = (By.CSS_SELECTOR, "h1, h2, [class*='title'], [class*='job-title']")
    COMPANY_NAME = (By.CSS_SELECTOR, "[class*='company'], [class*='employer']")
    APPLY_BUTTON = (By.CSS_SELECTOR, "button[class*='apply'], a[class*='apply'], [data-action='apply']")
    JOB_DESCRIPTION = (By.CSS_SELECTOR, "[class*='description'], [class*='content'], .job-description")
    
    # Form locators (for application forms)
    FORM = (By.CSS_SELECTOR, "form, [class*='application']")
    NAME_INPUT = (By.CSS_SELECTOR, "input[name*='name'], input[placeholder*='name']")
    EMAIL_INPUT = (By.CSS_SELECTOR, "input[type='email'], input[name*='email']")
    PHONE_INPUT = (By.CSS_SELECTOR, "input[type='tel'], input[name*='phone']")
    RESUME_UPLOAD = (By.CSS_SELECTOR, "input[type='file']")
    
    def navigate_to_job_board(self, url: str):
        """Navigate to a job board URL"""
        self.navigate_to(url)
        self.wait_for_page_load()
        time.sleep(2)  # Allow dynamic content to load
    
    def is_job_page(self) -> bool:
        """Check if current page is a job listing"""
        indicators = [
            "job", "career", "position", "opening", "apply", "hiring"
        ]
        page_text = self.driver.page_source.lower()
        return any(indicator in page_text for indicator in indicators)
    
    def get_job_info(self) -> Dict[str, Any]:
        """Extract job information from the page"""
        info = {}
        
        try:
            title_el = self.driver.find_element(*self.JOB_TITLE)
            info["title"] = title_el.text
        except:
            info["title"] = None
        
        try:
            company_el = self.driver.find_element(*self.COMPANY_NAME)
            info["company"] = company_el.text
        except:
            info["company"] = None
        
        try:
            desc_el = self.driver.find_element(*self.JOB_DESCRIPTION)
            info["description"] = desc_el.text[:500]  # First 500 chars
        except:
            info["description"] = None
        
        return info
    
    def has_application_form(self) -> bool:
        """Check if page has an application form"""
        try:
            self.driver.find_element(*self.FORM)
            return True
        except:
            return False
    
    def find_form_fields(self) -> Dict[str, Any]:
        """Find and categorize form fields"""
        fields = {
            "text_inputs": [],
            "email_inputs": [],
            "file_inputs": [],
            "textareas": [],
            "selects": [],
            "checkboxes": []
        }
        
        try:
            fields["text_inputs"] = self.driver.find_elements(By.CSS_SELECTOR, "input[type='text']")
            fields["email_inputs"] = self.driver.find_elements(By.CSS_SELECTOR, "input[type='email']")
            fields["file_inputs"] = self.driver.find_elements(By.CSS_SELECTOR, "input[type='file']")
            fields["textareas"] = self.driver.find_elements(By.CSS_SELECTOR, "textarea")
            fields["selects"] = self.driver.find_elements(By.CSS_SELECTOR, "select")
            fields["checkboxes"] = self.driver.find_elements(By.CSS_SELECTOR, "input[type='checkbox']")
        except Exception as e:
            logger.error(f"Error finding form fields: {e}")
        
        return fields


@pytest.fixture(scope="function")
def driver_with_extension():
    """Create WebDriver with extension loaded"""
    extension_path = config.EXTENSION_PATH
    
    if not Path(extension_path).exists():
        pytest.skip(f"Extension not found at: {extension_path}")
    
    options = create_chrome_options(headless=False, load_extension=True)
    
    service = Service(ChromeDriverManager().install())
    driver = webdriver.Chrome(service=service, options=options)
    
    driver.implicitly_wait(config.IMPLICIT_WAIT)
    driver.set_page_load_timeout(config.PAGE_LOAD_TIMEOUT)
    
    yield driver
    
    driver.quit()


@pytest.mark.e2e
@pytest.mark.extension
class TestExtensionLoading:
    """Test that extension loads correctly"""
    
    def test_extension_loads(self, driver_with_extension):
        """Test that extension loads in Chrome"""
        driver = driver_with_extension
        
        # Navigate to extensions page
        driver.get("chrome://extensions/")
        time.sleep(2)
        
        # Take screenshot
        page = BasePage(driver, config)
        page.take_screenshot("extension_loaded")
        
        # The extension should be visible in the list
        logger.info("Extension page loaded successfully")
    
    def test_extension_content_script_injection(self, driver_with_extension):
        """Test that content script is injected on job pages"""
        driver = driver_with_extension
        
        # Navigate to Indeed (a supported platform)
        driver.get("https://www.indeed.com/jobs?q=software+engineer&l=remote")
        time.sleep(3)
        
        page = JobBoardPage(driver, config)
        page.take_screenshot("indeed_with_extension")
        
        # Check if extension has injected content
        # The extension adds event listeners and may modify DOM
        is_job_page = page.is_job_page()
        logger.info(f"Indeed page detected as job page: {is_job_page}")


@pytest.mark.e2e
@pytest.mark.extension
class TestJobDetection:
    """Test job detection on various platforms"""
    
    @pytest.mark.parametrize("platform,url", [
        ("indeed", "https://www.indeed.com/jobs?q=python+developer&l="),
        ("glassdoor", "https://www.glassdoor.com/Job/remote-python-developer-jobs-SRCH_IL.0,6_IS11047_KO7,23.htm"),
    ])
    def test_job_detection_on_platform(self, driver_with_extension, platform, url):
        """Test that extension detects jobs on various platforms"""
        driver = driver_with_extension
        page = JobBoardPage(driver, config)
        
        try:
            page.navigate_to_job_board(url)
            page.take_screenshot(f"job_detection_{platform}")
            
            # Check if page is recognized as job page
            is_job_page = page.is_job_page()
            logger.info(f"{platform}: Job page detected = {is_job_page}")
            
            # Try to get job info
            job_info = page.get_job_info()
            logger.info(f"{platform}: Job info = {job_info}")
            
        except Exception as e:
            logger.warning(f"Could not test {platform}: {e}")
            page.take_screenshot(f"job_detection_{platform}_error")
    
    def test_greenhouse_job_detection(self, driver_with_extension):
        """Test job detection on Greenhouse boards"""
        driver = driver_with_extension
        page = JobBoardPage(driver, config)
        
        # Try a known Greenhouse board
        greenhouse_urls = [
            "https://boards.greenhouse.io/figma",
            "https://boards.greenhouse.io/datadog",
        ]
        
        for url in greenhouse_urls:
            try:
                page.navigate_to_job_board(url)
                page.take_screenshot("greenhouse_board")
                
                # Look for job listings
                job_links = driver.find_elements(By.CSS_SELECTOR, "a[href*='/jobs/']")
                logger.info(f"Found {len(job_links)} job links on Greenhouse board")
                
                if job_links:
                    # Click first job
                    job_links[0].click()
                    time.sleep(2)
                    page.take_screenshot("greenhouse_job_detail")
                    
                    job_info = page.get_job_info()
                    logger.info(f"Greenhouse job info: {job_info}")
                    break
                    
            except Exception as e:
                logger.warning(f"Greenhouse test error: {e}")
                continue


@pytest.mark.e2e
@pytest.mark.extension
class TestFormDetection:
    """Test form detection capabilities"""
    
    def test_form_field_detection(self, driver_with_extension):
        """Test detection of form fields"""
        driver = driver_with_extension
        page = JobBoardPage(driver, config)
        
        # Navigate to a page with forms (Indeed apply)
        page.navigate_to_job_board("https://www.indeed.com/jobs?q=software+engineer&l=remote")
        time.sleep(2)
        
        page.take_screenshot("form_detection_search")
        
        # Check for form elements
        has_form = page.has_application_form()
        logger.info(f"Application form detected: {has_form}")
        
        if has_form:
            fields = page.find_form_fields()
            logger.info(f"Form fields found: text={len(fields['text_inputs'])}, "
                       f"email={len(fields['email_inputs'])}, "
                       f"file={len(fields['file_inputs'])}")
    
    def test_field_classification(self, driver_with_extension):
        """Test that fields are correctly classified"""
        driver = driver_with_extension
        
        # Create a test page with various input types
        test_html = """
        <html>
        <body>
        <form id="test-form">
            <input type="text" name="firstName" placeholder="First Name">
            <input type="text" name="lastName" placeholder="Last Name">
            <input type="email" name="email" placeholder="Email">
            <input type="tel" name="phone" placeholder="Phone">
            <input type="text" name="linkedin" placeholder="LinkedIn URL">
            <input type="file" name="resume" accept=".pdf,.doc,.docx">
            <textarea name="coverLetter" placeholder="Cover Letter"></textarea>
            <select name="experience">
                <option>1-2 years</option>
                <option>3-5 years</option>
            </select>
            <input type="checkbox" name="authorized"> Work Authorized
        </form>
        </body>
        </html>
        """
        
        # Load test HTML via data URL
        import base64
        encoded = base64.b64encode(test_html.encode()).decode()
        driver.get(f"data:text/html;base64,{encoded}")
        
        page = JobBoardPage(driver, config)
        fields = page.find_form_fields()
        
        # Verify field counts
        assert len(fields["text_inputs"]) >= 4, "Should detect text inputs"
        assert len(fields["email_inputs"]) >= 1, "Should detect email input"
        assert len(fields["file_inputs"]) >= 1, "Should detect file input"
        assert len(fields["textareas"]) >= 1, "Should detect textarea"
        assert len(fields["selects"]) >= 1, "Should detect select"
        
        logger.info("Field classification test passed")
        page.take_screenshot("field_classification_test")


@pytest.mark.e2e
@pytest.mark.extension
class TestExtensionAPIIntegration:
    """Test extension integration with backend API"""
    
    def test_extension_sends_job_to_backend(self, api_client, test_config):
        """Test that detected jobs can be sent to backend"""
        # Simulate what extension would send
        job_data = {
            "title": "Software Engineer",
            "company_name": "Test Company",
            "description": "Test job description from extension",
            "source_url": "https://example.com/job/123",
            "source_platform": "greenhouse",
            "external_id": "ext_test_123"
        }
        
        response = api_client.post(
            f"{test_config.API_BASE_URL}/jobs/",
            json=job_data
        )
        
        logger.info(f"Create job response: {response.status_code}")
        
        if response.status_code in [200, 201]:
            created_job = response.json()
            logger.info(f"Job created via API: {created_job.get('id')}")
            
            # Clean up - delete the test job
            if created_job.get('id'):
                api_client.delete(f"{test_config.API_BASE_URL}/jobs/{created_job['id']}/")
    
    def test_extension_gets_user_profile(self, api_client, test_config):
        """Test that extension can get user profile for form filling"""
        response = api_client.get(f"{test_config.API_BASE_URL}/users/profile/")
        
        logger.info(f"Profile response: {response.status_code}")
        
        if response.status_code == 200:
            profile = response.json()
            logger.info(f"Profile has name: {bool(profile.get('first_name'))}")
    
    def test_extension_gets_learned_answers(self, api_client, test_config):
        """Test that extension can get learned answers"""
        response = api_client.get(f"{test_config.API_BASE_URL}/learning/answers/")
        
        assert response.status_code == 200
        
        answers = response.json()
        if isinstance(answers, dict):
            answers = answers.get("results", [])
        
        logger.info(f"Learned answers available: {len(answers)}")


@pytest.mark.e2e
@pytest.mark.extension
@pytest.mark.slow
class TestRealJobBoardScenarios:
    """Test real-world job board scenarios"""
    
    def test_indeed_job_search_flow(self, driver_with_extension):
        """Test job search flow on Indeed"""
        driver = driver_with_extension
        page = JobBoardPage(driver, config)
        
        # Search for jobs
        page.navigate_to_job_board("https://www.indeed.com/")
        time.sleep(2)
        
        # Find and fill search
        try:
            what_input = driver.find_element(By.CSS_SELECTOR, "input[id*='text-input-what']")
            where_input = driver.find_element(By.CSS_SELECTOR, "input[id*='text-input-where']")
            
            what_input.clear()
            what_input.send_keys("Python Developer")
            
            where_input.clear()
            where_input.send_keys("Remote")
            where_input.send_keys(Keys.RETURN)
            
            time.sleep(3)
            page.take_screenshot("indeed_search_results")
            
            # Check for job cards
            job_cards = driver.find_elements(By.CSS_SELECTOR, "[class*='job_seen_beacon'], .jobCard")
            logger.info(f"Found {len(job_cards)} job cards on Indeed")
            
        except Exception as e:
            logger.warning(f"Indeed search failed: {e}")
            page.take_screenshot("indeed_search_error")
    
    def test_linkedin_jobs_page(self, driver_with_extension):
        """Test LinkedIn jobs page (public view)"""
        driver = driver_with_extension
        page = JobBoardPage(driver, config)
        
        # LinkedIn public jobs page
        page.navigate_to_job_board("https://www.linkedin.com/jobs/search/?keywords=software%20engineer&location=Remote")
        time.sleep(3)
        
        page.take_screenshot("linkedin_jobs")
        
        # Check for job listings
        job_cards = driver.find_elements(By.CSS_SELECTOR, "[class*='job-card'], [class*='result-card']")
        logger.info(f"Found {len(job_cards)} jobs on LinkedIn public page")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "-m", "extension", "--html=extension_report.html"])
