"""
E2E Test Configuration and Fixtures
"""

import os
import pytest
import time
import logging
from pathlib import Path
from typing import Generator, Optional
from dataclasses import dataclass
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Test Configuration
@dataclass
class TestConfig:
    """Test environment configuration"""
    # Application URLs
    FRONTEND_URL: str = "http://localhost:5173"
    BACKEND_URL: str = "http://localhost:8000"
    API_BASE_URL: str = "http://localhost:8000/api/v1"
    
    # Browser settings
    HEADLESS: bool = os.getenv("E2E_HEADLESS", "false").lower() == "true"
    BROWSER_WIDTH: int = 1920
    BROWSER_HEIGHT: int = 1080
    
    # Timeouts (seconds)
    IMPLICIT_WAIT: int = 10
    EXPLICIT_WAIT: int = 30
    PAGE_LOAD_TIMEOUT: int = 60
    
    # Test data
    SCREENSHOTS_DIR: str = str(Path(__file__).parent / "screenshots")
    EXTENSION_PATH: str = str(Path(__file__).parent.parent.parent / "extension")
    
    # Job search settings (real job searches)
    DEFAULT_SEARCH_TERM: str = "Software Engineer"
    DEFAULT_LOCATION: str = "Remote"
    SEARCH_PLATFORMS: list = None
    
    def __post_init__(self):
        if self.SEARCH_PLATFORMS is None:
            self.SEARCH_PLATFORMS = ["linkedin", "indeed", "glassdoor"]
        # Create screenshots directory
        Path(self.SCREENSHOTS_DIR).mkdir(parents=True, exist_ok=True)


config = TestConfig()


def create_chrome_options(
    headless: bool = None,
    load_extension: bool = False,
    extension_path: str = None
) -> Options:
    """Create Chrome options for testing"""
    options = Options()
    
    # Headless mode
    if headless is None:
        headless = config.HEADLESS
    if headless:
        options.add_argument("--headless=new")
    
    # Basic settings
    options.add_argument(f"--window-size={config.BROWSER_WIDTH},{config.BROWSER_HEIGHT}")
    options.add_argument("--disable-gpu")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--disable-blink-features=AutomationControlled")
    
    # Avoid detection
    options.add_experimental_option("excludeSwitches", ["enable-automation"])
    options.add_experimental_option("useAutomationExtension", False)
    
    # User agent
    options.add_argument(
        "user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    )
    
    # Load extension if requested
    if load_extension:
        ext_path = extension_path or config.EXTENSION_PATH
        if Path(ext_path).exists():
            options.add_argument(f"--load-extension={ext_path}")
            logger.info(f"Loading extension from: {ext_path}")
        else:
            logger.warning(f"Extension path not found: {ext_path}")
    
    return options


@pytest.fixture(scope="session")
def test_config() -> TestConfig:
    """Provide test configuration"""
    return config


@pytest.fixture(scope="function")
def driver() -> Generator[webdriver.Chrome, None, None]:
    """Create and yield a Chrome WebDriver instance"""
    options = create_chrome_options()
    
    service = Service(ChromeDriverManager().install())
    driver = webdriver.Chrome(service=service, options=options)
    
    driver.implicitly_wait(config.IMPLICIT_WAIT)
    driver.set_page_load_timeout(config.PAGE_LOAD_TIMEOUT)
    
    yield driver
    
    driver.quit()


@pytest.fixture(scope="function")
def driver_with_extension() -> Generator[webdriver.Chrome, None, None]:
    """Create WebDriver with extension loaded"""
    options = create_chrome_options(headless=False, load_extension=True)
    
    service = Service(ChromeDriverManager().install())
    driver = webdriver.Chrome(service=service, options=options)
    
    driver.implicitly_wait(config.IMPLICIT_WAIT)
    driver.set_page_load_timeout(config.PAGE_LOAD_TIMEOUT)
    
    yield driver
    
    driver.quit()


@pytest.fixture(scope="session")
def api_client():
    """Create an API client for backend testing"""
    import requests
    
    session = requests.Session()
    session.headers.update({
        "Content-Type": "application/json",
        "X-Electron-App": "true"  # Bypass auth for local testing
    })
    
    return session


class BasePage:
    """Base class for Page Object Model"""
    
    def __init__(self, driver: webdriver.Chrome, config: TestConfig = None):
        self.driver = driver
        self.config = config or TestConfig()
        self.wait = WebDriverWait(driver, self.config.EXPLICIT_WAIT)
    
    def navigate_to(self, url: str):
        """Navigate to a URL"""
        self.driver.get(url)
        logger.info(f"Navigated to: {url}")
    
    def wait_for_element(self, by: By, value: str, timeout: int = None):
        """Wait for element to be visible"""
        timeout = timeout or self.config.EXPLICIT_WAIT
        wait = WebDriverWait(self.driver, timeout)
        return wait.until(EC.visibility_of_element_located((by, value)))
    
    def wait_for_clickable(self, by: By, value: str, timeout: int = None):
        """Wait for element to be clickable"""
        timeout = timeout or self.config.EXPLICIT_WAIT
        wait = WebDriverWait(self.driver, timeout)
        return wait.until(EC.element_to_be_clickable((by, value)))
    
    def wait_for_elements(self, by: By, value: str, timeout: int = None):
        """Wait for multiple elements"""
        timeout = timeout or self.config.EXPLICIT_WAIT
        wait = WebDriverWait(self.driver, timeout)
        return wait.until(EC.presence_of_all_elements_located((by, value)))
    
    def take_screenshot(self, name: str):
        """Take a screenshot"""
        timestamp = time.strftime("%Y%m%d_%H%M%S")
        filename = f"{name}_{timestamp}.png"
        filepath = Path(self.config.SCREENSHOTS_DIR) / filename
        self.driver.save_screenshot(str(filepath))
        logger.info(f"Screenshot saved: {filepath}")
        return filepath
    
    def scroll_to_element(self, element):
        """Scroll element into view"""
        self.driver.execute_script("arguments[0].scrollIntoView(true);", element)
        time.sleep(0.3)
    
    def clear_and_type(self, element, text: str):
        """Clear input and type text"""
        element.clear()
        element.send_keys(text)
    
    def wait_for_page_load(self, timeout: int = None):
        """Wait for page to fully load"""
        timeout = timeout or self.config.PAGE_LOAD_TIMEOUT
        WebDriverWait(self.driver, timeout).until(
            lambda d: d.execute_script("return document.readyState") == "complete"
        )


class DashboardPage(BasePage):
    """Page Object for the Dashboard"""
    
    # Locators
    WELCOME_HEADER = (By.CSS_SELECTOR, "h1")
    SEARCH_INPUT = (By.CSS_SELECTOR, "input[placeholder*='job title']")
    LOCATION_INPUT = (By.CSS_SELECTOR, "input[placeholder*='location']")
    SCRAPE_BUTTON = (By.CSS_SELECTOR, "button:has-text('Find Jobs'), button:contains('Find')")
    JOB_CARDS = (By.CSS_SELECTOR, "[data-testid='job-card'], .job-card, a[href*='/jobs/']")
    STATS_TOTAL = (By.CSS_SELECTOR, "[data-stat='total'], .stat-total")
    LOADING_SPINNER = (By.CSS_SELECTOR, ".animate-spin, [class*='loading']")
    TOAST_MESSAGE = (By.CSS_SELECTOR, "[class*='toast'], .Toastify__toast")
    NAV_JOBS = (By.CSS_SELECTOR, "a[href*='/jobs']")
    REFRESH_BUTTON = (By.CSS_SELECTOR, "button:has-text('Refresh')")
    
    def navigate_to_dashboard(self):
        """Navigate to dashboard"""
        self.navigate_to(self.config.FRONTEND_URL)
        self.wait_for_page_load()
        time.sleep(1)  # Wait for React hydration
    
    def is_dashboard_loaded(self) -> bool:
        """Check if dashboard is loaded"""
        try:
            self.wait_for_element(*self.WELCOME_HEADER, timeout=10)
            return True
        except:
            return False
    
    def enter_search_term(self, term: str):
        """Enter job search term"""
        search_input = self.wait_for_element(By.CSS_SELECTOR, "input[placeholder*='title'], input[placeholder*='keyword']")
        self.clear_and_type(search_input, term)
    
    def enter_location(self, location: str):
        """Enter location"""
        location_input = self.wait_for_element(By.CSS_SELECTOR, "input[placeholder*='location'], input[placeholder*='Location']")
        self.clear_and_type(location_input, location)
    
    def click_find_jobs(self):
        """Click the find/scrape jobs button"""
        button = self.wait_for_clickable(By.XPATH, "//button[contains(text(), 'Find') or contains(text(), 'Search') or contains(text(), 'Scrape')]")
        button.click()
    
    def wait_for_jobs_loaded(self, timeout: int = 60):
        """Wait for jobs to be loaded after scraping"""
        # Wait for loading to complete
        try:
            WebDriverWait(self.driver, 5).until(
                EC.presence_of_element_located(self.LOADING_SPINNER)
            )
        except:
            pass
        
        # Wait for loading to finish
        WebDriverWait(self.driver, timeout).until_not(
            EC.presence_of_element_located(self.LOADING_SPINNER)
        )
        time.sleep(1)
    
    def get_job_cards(self) -> list:
        """Get all job cards on page"""
        try:
            return self.driver.find_elements(By.CSS_SELECTOR, "a[href*='/jobs/'], [class*='job']")
        except:
            return []
    
    def navigate_to_jobs_page(self):
        """Navigate to jobs list page"""
        nav_link = self.wait_for_clickable(*self.NAV_JOBS)
        nav_link.click()
        self.wait_for_page_load()
    
    def get_toast_message(self) -> Optional[str]:
        """Get toast notification message"""
        try:
            toast = self.wait_for_element(*self.TOAST_MESSAGE, timeout=5)
            return toast.text
        except:
            return None


class JobsPage(BasePage):
    """Page Object for the Jobs List page"""
    
    # Locators
    JOB_LIST = (By.CSS_SELECTOR, "[class*='job-list'], .space-y-4 > a")
    JOB_CARD = (By.CSS_SELECTOR, "a[href*='/jobs/']")
    JOB_TITLE = (By.CSS_SELECTOR, "h3, [class*='title']")
    JOB_COMPANY = (By.CSS_SELECTOR, "[class*='company'], p:first-of-type")
    SEARCH_INPUT = (By.CSS_SELECTOR, "input[type='text']")
    STATUS_FILTER = (By.CSS_SELECTOR, "select, [class*='filter']")
    START_AUTOMATION_BTN = (By.CSS_SELECTOR, "button:has-text('Start'), button[class*='play']")
    
    def navigate_to_jobs(self):
        """Navigate to jobs page"""
        self.navigate_to(f"{self.config.FRONTEND_URL}/#/jobs")
        self.wait_for_page_load()
    
    def get_job_count(self) -> int:
        """Get number of jobs displayed"""
        try:
            jobs = self.driver.find_elements(*self.JOB_CARD)
            return len(jobs)
        except:
            return 0
    
    def click_first_job(self):
        """Click the first job in the list"""
        job = self.wait_for_clickable(*self.JOB_CARD)
        job.click()
        self.wait_for_page_load()
    
    def search_jobs(self, query: str):
        """Search for jobs"""
        search = self.wait_for_element(*self.SEARCH_INPUT)
        self.clear_and_type(search, query)
        time.sleep(1)  # Wait for filter
    
    def get_job_titles(self) -> list:
        """Get all job titles on page"""
        cards = self.driver.find_elements(*self.JOB_CARD)
        titles = []
        for card in cards:
            try:
                title_el = card.find_element(By.CSS_SELECTOR, "h3, .font-semibold")
                titles.append(title_el.text)
            except:
                pass
        return titles


class JobDetailPage(BasePage):
    """Page Object for Job Detail page"""
    
    # Locators
    JOB_TITLE = (By.CSS_SELECTOR, "h1, h2")
    COMPANY_NAME = (By.CSS_SELECTOR, "[class*='company'], h2 + p")
    DESCRIPTION = (By.CSS_SELECTOR, "[class*='description'], .prose")
    APPLY_BUTTON = (By.CSS_SELECTOR, "button:has-text('Apply'), a[href*='apply']")
    GENERATE_RESUME_BTN = (By.CSS_SELECTOR, "button:has-text('Generate Resume')")
    GENERATE_COVER_LETTER_BTN = (By.CSS_SELECTOR, "button:has-text('Cover Letter')")
    START_AUTOMATION_BTN = (By.XPATH, "//button[contains(text(), 'Start') or contains(text(), 'Automate')]")
    
    def get_job_title(self) -> str:
        """Get job title"""
        title = self.wait_for_element(*self.JOB_TITLE)
        return title.text
    
    def get_company_name(self) -> str:
        """Get company name"""
        company = self.wait_for_element(*self.COMPANY_NAME)
        return company.text
    
    def click_start_automation(self):
        """Click start automation button"""
        btn = self.wait_for_clickable(*self.START_AUTOMATION_BTN)
        self.scroll_to_element(btn)
        btn.click()


# Pytest hooks for better reporting
def pytest_configure(config):
    """Configure pytest"""
    config.addinivalue_line(
        "markers", "e2e: mark test as end-to-end test"
    )
    config.addinivalue_line(
        "markers", "extension: mark test as extension test"
    )
    config.addinivalue_line(
        "markers", "slow: mark test as slow running"
    )


@pytest.fixture(autouse=True)
def log_test_info(request):
    """Log test info before and after"""
    logger.info(f"Starting test: {request.node.name}")
    yield
    logger.info(f"Finished test: {request.node.name}")
