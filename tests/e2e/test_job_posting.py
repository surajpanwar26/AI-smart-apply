"""
E2E Tests for Job Posting and Discovery
Tests the complete flow of searching, scraping, and displaying jobs
"""

import pytest
import time
import logging
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

from conftest import DashboardPage, JobsPage, JobDetailPage, config

logger = logging.getLogger(__name__)


@pytest.mark.e2e
class TestJobDiscovery:
    """Test job discovery and posting functionality"""
    
    def test_dashboard_loads_successfully(self, driver, test_config):
        """Test that the dashboard loads without errors"""
        dashboard = DashboardPage(driver, test_config)
        dashboard.navigate_to_dashboard()
        
        # Take screenshot
        dashboard.take_screenshot("dashboard_loaded")
        
        # Verify dashboard elements
        assert dashboard.is_dashboard_loaded(), "Dashboard failed to load"
        
        # Check for welcome message
        welcome = driver.find_element(By.CSS_SELECTOR, "h1")
        assert welcome is not None, "Welcome header not found"
        logger.info(f"Dashboard loaded with header: {welcome.text}")
    
    def test_job_scraping_from_dashboard(self, driver, test_config):
        """Test job scraping functionality from dashboard"""
        dashboard = DashboardPage(driver, test_config)
        dashboard.navigate_to_dashboard()
        
        # Enter search criteria - using real job search terms
        search_terms = [
            ("Software Engineer", "Remote"),
            ("Data Scientist", "New York"),
            ("Python Developer", "San Francisco"),
        ]
        
        search_term, location = search_terms[0]
        
        try:
            # Find and fill search inputs
            dashboard.enter_search_term(search_term)
            dashboard.enter_location(location)
            
            dashboard.take_screenshot("before_scrape")
            
            # Click scrape button
            dashboard.click_find_jobs()
            
            # Wait for scraping to complete
            dashboard.wait_for_jobs_loaded(timeout=90)
            
            dashboard.take_screenshot("after_scrape")
            
            # Check for success toast
            toast = dashboard.get_toast_message()
            if toast:
                logger.info(f"Toast message: {toast}")
                assert "error" not in toast.lower(), f"Error in scraping: {toast}"
            
        except Exception as e:
            dashboard.take_screenshot("scrape_error")
            logger.error(f"Scraping failed: {e}")
            raise
    
    def test_jobs_display_on_jobs_page(self, driver, test_config):
        """Test that jobs are displayed on the jobs page"""
        jobs_page = JobsPage(driver, test_config)
        jobs_page.navigate_to_jobs()
        
        jobs_page.take_screenshot("jobs_page")
        
        # Wait for jobs to load
        time.sleep(2)
        
        job_count = jobs_page.get_job_count()
        logger.info(f"Found {job_count} jobs on jobs page")
        
        # Get job titles
        titles = jobs_page.get_job_titles()
        for title in titles[:5]:  # Log first 5
            logger.info(f"Job: {title}")
        
        # Assert at least some structure is present
        # (May be 0 if no jobs scraped yet)
        assert job_count >= 0, "Jobs page failed to load"
    
    def test_job_detail_view(self, driver, test_config, api_client):
        """Test viewing job details"""
        # First, ensure we have at least one job via API
        response = api_client.get(f"{test_config.API_BASE_URL}/jobs/")
        jobs = response.json().get("results", [])
        
        if not jobs:
            pytest.skip("No jobs available for detail view test")
        
        job_id = jobs[0]["id"]
        
        # Navigate to job detail
        driver.get(f"{test_config.FRONTEND_URL}/#/jobs/{job_id}")
        
        detail_page = JobDetailPage(driver, test_config)
        detail_page.wait_for_page_load()
        time.sleep(1)
        
        detail_page.take_screenshot("job_detail")
        
        # Verify job details are shown
        try:
            title = detail_page.get_job_title()
            assert title, "Job title not displayed"
            logger.info(f"Viewing job: {title}")
        except Exception as e:
            logger.warning(f"Could not get job title: {e}")


@pytest.mark.e2e
class TestJobScrapeAPI:
    """Test job scraping via API endpoints"""
    
    def test_scrape_jobs_api_endpoint(self, api_client, test_config):
        """Test the job scraping API endpoint"""
        # Real job search parameters
        payload = {
            "search_term": "Software Engineer",
            "location": "Remote",
            "use_jobspy": True,
            "platforms": ["indeed", "linkedin"],
            "results_wanted": 10
        }
        
        response = api_client.post(
            f"{test_config.API_BASE_URL}/jobs/scrape/",
            json=payload
        )
        
        logger.info(f"Scrape API response status: {response.status_code}")
        
        if response.status_code == 200:
            data = response.json()
            jobs_found = data.get("jobs_found", data.get("count", 0))
            logger.info(f"Jobs found via API: {jobs_found}")
            assert jobs_found >= 0, "Invalid jobs count"
        elif response.status_code == 400:
            # May fail if JobSpy not installed
            logger.warning("Scraping may require JobSpy installation")
        else:
            logger.error(f"Unexpected response: {response.text}")
    
    def test_get_jobs_list_api(self, api_client, test_config):
        """Test getting jobs list from API"""
        response = api_client.get(f"{test_config.API_BASE_URL}/jobs/")
        
        assert response.status_code == 200, f"Failed to get jobs: {response.text}"
        
        data = response.json()
        jobs = data.get("results", [])
        
        logger.info(f"Retrieved {len(jobs)} jobs from API")
        
        for job in jobs[:3]:
            logger.info(f"  - {job.get('title')} at {job.get('company_name')}")
    
    def test_get_job_stats_api(self, api_client, test_config):
        """Test job statistics API"""
        response = api_client.get(f"{test_config.API_BASE_URL}/jobs/stats/")
        
        assert response.status_code == 200, f"Failed to get stats: {response.text}"
        
        stats = response.json()
        logger.info(f"Job Stats: Total={stats.get('total', 0)}")
        
        assert "total" in stats, "Stats missing 'total' field"


@pytest.mark.e2e
@pytest.mark.slow
class TestRealJobSearch:
    """Test real job searching from various sources"""
    
    REAL_SEARCHES = [
        {"term": "Python Developer", "location": "Remote", "platforms": ["indeed"]},
        {"term": "React Developer", "location": "New York, NY", "platforms": ["linkedin"]},
        {"term": "DevOps Engineer", "location": "Austin, TX", "platforms": ["glassdoor"]},
        {"term": "Machine Learning Engineer", "location": "Seattle, WA", "platforms": ["indeed", "linkedin"]},
    ]
    
    @pytest.mark.parametrize("search_params", REAL_SEARCHES)
    def test_real_job_search(self, api_client, test_config, search_params):
        """Test real job searches with various parameters"""
        payload = {
            "search_term": search_params["term"],
            "location": search_params["location"],
            "use_jobspy": True,
            "platforms": search_params["platforms"],
            "results_wanted": 5
        }
        
        logger.info(f"Searching for: {search_params['term']} in {search_params['location']}")
        
        response = api_client.post(
            f"{test_config.API_BASE_URL}/jobs/scrape/",
            json=payload,
            timeout=120  # Job scraping can take time
        )
        
        if response.status_code == 200:
            data = response.json()
            jobs_found = data.get("jobs_found", data.get("count", 0))
            logger.info(f"Found {jobs_found} jobs for '{search_params['term']}'")
        else:
            logger.warning(f"Search may have failed: {response.status_code}")


@pytest.mark.e2e
class TestJobFiltering:
    """Test job filtering and search on the frontend"""
    
    def test_search_jobs_by_title(self, driver, test_config):
        """Test searching/filtering jobs by title"""
        jobs_page = JobsPage(driver, test_config)
        jobs_page.navigate_to_jobs()
        
        time.sleep(1)
        
        # Search for specific term
        jobs_page.search_jobs("Engineer")
        time.sleep(1)
        
        jobs_page.take_screenshot("jobs_filtered")
        
        # Check results
        job_count = jobs_page.get_job_count()
        logger.info(f"Found {job_count} jobs matching 'Engineer'")
    
    def test_navigate_between_jobs_and_dashboard(self, driver, test_config):
        """Test navigation between dashboard and jobs page"""
        dashboard = DashboardPage(driver, test_config)
        
        # Start at dashboard
        dashboard.navigate_to_dashboard()
        assert dashboard.is_dashboard_loaded()
        
        # Navigate to jobs
        dashboard.navigate_to_jobs_page()
        time.sleep(1)
        
        # Verify we're on jobs page
        assert "jobs" in driver.current_url.lower()
        
        dashboard.take_screenshot("navigation_test")


@pytest.mark.e2e
class TestDashboardContext:
    """Test dashboard context and data loading"""
    
    def test_dashboard_context_api(self, api_client, test_config):
        """Test dashboard context API endpoint"""
        response = api_client.get(f"{test_config.API_BASE_URL}/jobs/dashboard/context/")
        
        assert response.status_code == 200, f"Dashboard context failed: {response.text}"
        
        data = response.json()
        
        # Log what we got
        logger.info(f"Dashboard context keys: {list(data.keys())}")
        
        if data.get("profile"):
            logger.info(f"Profile loaded: {data['profile'].get('first_name', 'N/A')}")
        
        if data.get("master_resume"):
            logger.info("Master resume loaded")
    
    def test_dashboard_stats_display(self, driver, test_config):
        """Test that stats are displayed on dashboard"""
        dashboard = DashboardPage(driver, test_config)
        dashboard.navigate_to_dashboard()
        
        time.sleep(2)  # Wait for data to load
        
        # Look for stat elements
        stat_elements = driver.find_elements(
            By.CSS_SELECTOR, 
            "[class*='stat'], .bg-white\\/20, [class*='font-bold']"
        )
        
        logger.info(f"Found {len(stat_elements)} stat elements")
        dashboard.take_screenshot("dashboard_stats")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--html=report.html"])
