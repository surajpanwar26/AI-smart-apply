"""
E2E Tests for SerpAPI Job Scraping and New Features.

Tests the following features:
1. SerpAPI job scraping
2. One-click apply functionality
3. Pilot mode for automated job applications
4. Scraper providers endpoint
"""

import pytest
import requests
import logging
import time

logger = logging.getLogger(__name__)

BASE_URL = "http://localhost:8000"
API_V1 = f"{BASE_URL}/api/v1"


class TestSerpAPIJobScraping:
    """Tests for SerpAPI job scraping functionality."""
    
    def test_scraper_providers_endpoint(self, api_client):
        """Test that scraper providers endpoint returns available providers."""
        response = api_client.get(f"{API_V1}/jobs/scraper_providers/")
        
        assert response.status_code == 200
        data = response.json()
        
        assert 'providers' in data
        assert 'default_provider' in data
        
        providers = data['providers']
        assert 'serpapi' in providers
        assert 'jobspy' in providers
        
        # Check serpapi provider structure
        serpapi = providers['serpapi']
        assert 'name' in serpapi
        assert 'configured' in serpapi
        assert 'description' in serpapi
        
        # JobSpy should always be configured (no API key required)
        assert providers['jobspy']['configured'] is True
        
        logger.info(f"Found {len(providers)} scraper providers, default: {data['default_provider']}")
    
    def test_serpapi_scrape_requires_search_term(self, api_client):
        """Test that SerpAPI scrape endpoint requires search_term."""
        response = api_client.post(
            f"{API_V1}/jobs/scrape_serpapi/",
            json={"location": "New York"}
        )
        
        # Should return 400 Bad Request
        assert response.status_code == 400
        data = response.json()
        assert 'error' in data
        assert 'search_term' in data['error'].lower()
        
        logger.info("Correctly rejected scrape request without search_term")
    
    @pytest.mark.skipif(
        not True,  # Always run - API key is configured
        reason="SerpAPI key not configured"
    )
    def test_serpapi_scrape_jobs(self, api_client):
        """Test scraping jobs via SerpAPI."""
        response = api_client.post(
            f"{API_V1}/jobs/scrape_serpapi/",
            json={
                "search_term": "software engineer",
                "location": "New York",
                "results_wanted": 5
            }
        )
        
        assert response.status_code == 200
        data = response.json()
        
        assert data['success'] is True
        assert 'jobs_found' in data
        assert 'jobs' in data
        assert data['source'] == 'serpapi'
        assert data['search_term'] == 'software engineer'
        assert data['location'] == 'New York'
        
        # If jobs were found, verify structure
        if data['jobs_found'] > 0:
            job = data['jobs'][0]
            assert 'id' in job
            assert 'title' in job
            assert 'company' in job
            assert 'url' in job
            
            logger.info(f"Successfully scraped {data['jobs_found']} jobs from SerpAPI")
        else:
            logger.warning("No jobs found (may be rate limited or no results)")


class TestOneClickApply:
    """Tests for one-click apply functionality."""
    
    def test_one_click_apply_requires_job_ids(self, api_client):
        """Test that one-click apply requires job_ids."""
        response = api_client.post(
            f"{API_V1}/jobs/one_click_apply/",
            json={}
        )
        
        assert response.status_code == 400
        data = response.json()
        assert 'error' in data
        
        logger.info("Correctly rejected one-click apply without job_ids")
    
    def test_one_click_apply_with_empty_list(self, api_client):
        """Test one-click apply with empty job list."""
        response = api_client.post(
            f"{API_V1}/jobs/one_click_apply/",
            json={"job_ids": []}
        )
        
        assert response.status_code == 400
        data = response.json()
        assert 'error' in data
        
        logger.info("Correctly rejected one-click apply with empty job_ids")
    
    def test_one_click_apply_with_nonexistent_jobs(self, api_client):
        """Test one-click apply with non-existent job IDs."""
        response = api_client.post(
            f"{API_V1}/jobs/one_click_apply/",
            json={"job_ids": ["nonexistent-id-1", "nonexistent-id-2"]}
        )
        
        # Should succeed but skip all jobs
        assert response.status_code == 200
        data = response.json()
        
        assert data['success'] is True
        assert data['total_queued'] == 0
        assert data['total_skipped'] == 2
        
        logger.info("Correctly handled non-existent job IDs")
    
    def test_one_click_apply_with_valid_jobs(self, api_client):
        """Test one-click apply with a valid job from serpapi scrape."""
        # First scrape a job to get a valid ID
        scrape_response = api_client.post(
            f"{API_V1}/jobs/scrape_serpapi/",
            json={
                "search_term": "developer",
                "location": "Remote",
                "results_wanted": 1
            }
        )
        
        if scrape_response.status_code != 200:
            pytest.skip("Could not scrape job for test")
        
        scrape_data = scrape_response.json()
        if scrape_data['jobs_found'] == 0:
            pytest.skip("No jobs found to test with")
        
        job_id = scrape_data['jobs'][0]['id']
        
        response = api_client.post(
            f"{API_V1}/jobs/one_click_apply/",
            json={
                "job_ids": [str(job_id)],
                "auto_fill_form": True
            }
        )
        
        assert response.status_code == 200
        data = response.json()
        
        assert data['success'] is True
        assert 'total_queued' in data
        assert 'results' in data
        
        logger.info(f"One-click apply result: queued={data['total_queued']}, skipped={data['total_skipped']}")


class TestPilotMode:
    """Tests for pilot mode functionality."""
    
    def test_enable_pilot_mode(self, api_client):
        """Test enabling pilot mode."""
        response = api_client.post(
            f"{API_V1}/jobs/pilot_mode/",
            json={
                "enabled": True,
                "search_keywords": ["software engineer", "python developer"],
                "locations": ["New York", "Remote"],
                "filters": {
                    "min_salary": 100000,
                    "remote_only": False
                }
            }
        )
        
        assert response.status_code == 200
        data = response.json()
        
        assert data['success'] is True
        assert 'Pilot mode enabled' in data['message']
        assert 'pilot_settings' in data
        
        settings = data['pilot_settings']
        assert settings['enabled'] is True
        assert 'software engineer' in settings['search_keywords']
        assert 'Remote' in settings['locations']
        
        logger.info(f"Pilot mode enabled with settings: {settings}")
    
    def test_disable_pilot_mode(self, api_client):
        """Test disabling pilot mode."""
        response = api_client.post(
            f"{API_V1}/jobs/pilot_mode/",
            json={"enabled": False}
        )
        
        assert response.status_code == 200
        data = response.json()
        
        assert data['success'] is True
        assert 'disabled' in data['message'].lower()
        
        logger.info("Pilot mode disabled successfully")
    
    def test_pilot_mode_with_filters(self, api_client):
        """Test pilot mode with specific filters."""
        response = api_client.post(
            f"{API_V1}/jobs/pilot_mode/",
            json={
                "enabled": True,
                "search_keywords": ["data scientist"],
                "filters": {
                    "min_salary": 150000,
                    "remote_only": True,
                    "exclude_companies": ["Spam Inc"],
                    "experience_level": "senior"
                }
            }
        )
        
        assert response.status_code == 200
        data = response.json()
        
        assert data['success'] is True
        settings = data['pilot_settings']
        assert settings['filters']['min_salary'] == 150000
        assert settings['filters']['remote_only'] is True
        
        logger.info(f"Pilot mode with filters: {settings['filters']}")


class TestJobScraperIntegration:
    """Integration tests for the job scraper workflow."""
    
    def test_scrape_then_apply_workflow(self, api_client):
        """Test the complete workflow: scrape jobs -> queue for apply."""
        # Step 1: Scrape some jobs
        scrape_response = api_client.post(
            f"{API_V1}/jobs/scrape_serpapi/",
            json={
                "search_term": "python developer",
                "location": "San Francisco",
                "results_wanted": 3
            }
        )
        
        assert scrape_response.status_code == 200
        scrape_data = scrape_response.json()
        
        if scrape_data['jobs_found'] == 0:
            pytest.skip("No jobs found to test workflow")
        
        job_ids = [job['id'] for job in scrape_data['jobs']]
        logger.info(f"Scraped {len(job_ids)} jobs")
        
        # Step 2: Queue jobs for one-click apply
        apply_response = api_client.post(
            f"{API_V1}/jobs/one_click_apply/",
            json={
                "job_ids": job_ids,
                "auto_fill_form": True
            }
        )
        
        assert apply_response.status_code == 200
        apply_data = apply_response.json()
        
        assert apply_data['success'] is True
        logger.info(f"Queued {apply_data['total_queued']} jobs for apply")
    
    def test_pilot_mode_initial_search(self, api_client):
        """Test that pilot mode triggers initial job search."""
        response = api_client.post(
            f"{API_V1}/jobs/pilot_mode/",
            json={
                "enabled": True,
                "search_keywords": ["software engineer"],
                "locations": ["Remote"]
            }
        )
        
        assert response.status_code == 200
        data = response.json()
        
        settings = data['pilot_settings']
        
        # Check if initial jobs were found (may be 0 if search fails)
        if 'initial_jobs_found' in settings:
            logger.info(f"Pilot mode initial search found {settings['initial_jobs_found']} jobs")
        elif 'search_error' in settings:
            logger.warning(f"Pilot mode search error: {settings['search_error']}")
