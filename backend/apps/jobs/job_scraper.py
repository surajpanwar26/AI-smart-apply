"""
Job Scraper Service using JobSpy
Supports multiple job platforms with optional API key fallback
"""

import logging
from typing import Dict, Any, List, Optional
from dataclasses import dataclass, field
from datetime import datetime
import json

logger = logging.getLogger(__name__)


@dataclass
class JobListing:
    """Standardized job listing data"""
    title: str
    company: str
    location: str
    description: str = ""
    url: str = ""
    salary_min: Optional[float] = None
    salary_max: Optional[float] = None
    job_type: str = "full_time"
    remote_type: str = "unknown"
    source_platform: str = "unknown"
    posted_date: Optional[datetime] = None
    requirements: List[str] = field(default_factory=list)
    benefits: List[str] = field(default_factory=list)
    raw_data: Dict[str, Any] = field(default_factory=dict)


class JobScraperConfig:
    """Configuration for job scraping"""
    
    def __init__(
        self,
        use_jobspy: bool = True,
        api_providers: Optional[Dict[str, str]] = None,
        default_provider: str = "jobspy",
        max_results: int = 50,
        country: str = "USA"
    ):
        self.use_jobspy = use_jobspy
        self.api_providers = api_providers or {}
        self.default_provider = default_provider
        self.max_results = max_results
        self.country = country


class JobSpyScraper:
    """JobSpy-based job scraper"""
    
    SUPPORTED_PLATFORMS = ["linkedin", "indeed", "glassdoor", "zip_recruiter"]
    
    def __init__(self, config: JobScraperConfig):
        self.config = config
        self._jobspy_available = self._check_jobspy()
    
    def _check_jobspy(self) -> bool:
        """Check if JobSpy is available"""
        try:
            from jobspy import scrape_jobs
            return True
        except ImportError:
            logger.warning("JobSpy not installed. Install with: pip install python-jobspy")
            return False
    
    def scrape_jobs(
        self,
        search_term: str,
        location: str,
        platforms: Optional[List[str]] = None,
        results_wanted: int = 25,
        hours_old: int = 72,
        is_remote: bool = False,
        job_type: Optional[str] = None,
        easy_apply: bool = False
    ) -> List[JobListing]:
        """
        Scrape jobs using JobSpy
        
        Args:
            search_term: Job title or keywords
            location: Location to search
            platforms: List of platforms to search (linkedin, indeed, glassdoor, zip_recruiter)
            results_wanted: Number of results per platform
            hours_old: How recent the jobs should be
            is_remote: Filter for remote jobs only
            job_type: Filter by job type (fulltime, parttime, internship, contract)
            easy_apply: Filter for easy apply jobs (LinkedIn)
        
        Returns:
            List of JobListing objects
        """
        if not self._jobspy_available:
            logger.error("JobSpy not available")
            return []
        
        try:
            from jobspy import scrape_jobs
            import pandas as pd
            
            # Use all platforms if not specified
            if platforms is None:
                platforms = self.SUPPORTED_PLATFORMS
            
            # Validate platforms
            valid_platforms = [p for p in platforms if p in self.SUPPORTED_PLATFORMS]
            
            logger.info(f"Scraping jobs for '{search_term}' in '{location}' from {valid_platforms}")
            
            # Build scrape parameters
            scrape_params = {
                "site_name": valid_platforms,
                "search_term": search_term,
                "location": location,
                "results_wanted": min(results_wanted, self.config.max_results),
                "hours_old": hours_old,
                "country_indeed": self.config.country,
            }
            
            if is_remote:
                scrape_params["is_remote"] = True
            
            if job_type:
                scrape_params["job_type"] = job_type
            
            if easy_apply:
                scrape_params["linkedin_fetch_description"] = True
                scrape_params["easy_apply"] = True
            
            # Perform scrape
            jobs_df = scrape_jobs(**scrape_params)
            
            if jobs_df.empty:
                logger.info("No jobs found")
                return []
            
            # Convert to JobListing objects
            return self._convert_dataframe_to_listings(jobs_df)
            
        except Exception as e:
            logger.error(f"Error scraping jobs: {e}")
            return []
    
    def _convert_dataframe_to_listings(self, df) -> List[JobListing]:
        """Convert pandas DataFrame to list of JobListing objects"""
        listings = []
        
        for _, row in df.iterrows():
            try:
                listing = JobListing(
                    title=str(row.get("title", "Unknown")),
                    company=str(row.get("company", "Unknown")),
                    location=str(row.get("location", "Unknown")),
                    description=str(row.get("description", "")),
                    url=str(row.get("job_url", "")),
                    salary_min=self._safe_float(row.get("min_amount")),
                    salary_max=self._safe_float(row.get("max_amount")),
                    job_type=str(row.get("job_type", "full_time")),
                    remote_type=self._determine_remote_type(row),
                    source_platform=str(row.get("site", "unknown")),
                    posted_date=self._parse_date(row.get("date_posted")),
                    raw_data=row.to_dict()
                )
                listings.append(listing)
            except Exception as e:
                logger.warning(f"Error converting job row: {e}")
                continue
        
        return listings
    
    def _safe_float(self, value) -> Optional[float]:
        """Safely convert to float"""
        if value is None:
            return None
        try:
            import pandas as pd
            if pd.isna(value):
                return None
            return float(value)
        except (ValueError, TypeError):
            return None
    
    def _determine_remote_type(self, row) -> str:
        """Determine remote type from job data"""
        is_remote = row.get("is_remote", False)
        if is_remote:
            return "remote"
        
        location = str(row.get("location", "")).lower()
        if "remote" in location:
            return "remote"
        elif "hybrid" in location:
            return "hybrid"
        
        return "onsite"
    
    def _parse_date(self, date_value) -> Optional[datetime]:
        """Parse date from various formats"""
        if date_value is None:
            return None
        
        try:
            import pandas as pd
            if pd.isna(date_value):
                return None
            
            if isinstance(date_value, datetime):
                return date_value
            
            if isinstance(date_value, str):
                # Try common formats
                for fmt in ["%Y-%m-%d", "%m/%d/%Y", "%d-%m-%Y"]:
                    try:
                        return datetime.strptime(date_value, fmt)
                    except ValueError:
                        continue
            
            return None
        except Exception:
            return None


class APIJobScraper:
    """API-based job scraper for external job APIs"""
    
    SUPPORTED_APIS = {
        "serpapi": {
            "name": "SerpAPI (Google Jobs)",
            "base_url": "https://serpapi.com/search",
            "requires_key": True
        },
        "rapidapi_jsearch": {
            "name": "JSearch (RapidAPI)",
            "base_url": "https://jsearch.p.rapidapi.com",
            "requires_key": True
        },
        "adzuna": {
            "name": "Adzuna",
            "base_url": "https://api.adzuna.com/v1/api",
            "requires_key": True
        },
        "themuse": {
            "name": "The Muse",
            "base_url": "https://www.themuse.com/api/public",
            "requires_key": False
        },
        "remotive": {
            "name": "Remotive",
            "base_url": "https://remotive.com/api",
            "requires_key": False
        }
    }
    
    def __init__(self, config: JobScraperConfig):
        self.config = config
    
    def scrape_jobs(
        self,
        search_term: str,
        location: str,
        api_provider: str = "rapidapi_jsearch",
        results_wanted: int = 25
    ) -> List[JobListing]:
        """
        Scrape jobs using external API
        
        Args:
            search_term: Job title or keywords
            location: Location to search
            api_provider: Which API to use
            results_wanted: Number of results
        
        Returns:
            List of JobListing objects
        """
        if api_provider not in self.SUPPORTED_APIS:
            logger.error(f"Unsupported API provider: {api_provider}")
            return []
        
        api_config = self.SUPPORTED_APIS[api_provider]
        
        if api_config["requires_key"] and api_provider not in self.config.api_providers:
            logger.error(f"API key required for {api_provider}")
            return []
        
        api_key = self.config.api_providers.get(api_provider)
        
        # Dispatch to appropriate handler
        if api_provider == "serpapi":
            return self._scrape_serpapi(search_term, location, api_key, results_wanted)
        elif api_provider == "rapidapi_jsearch":
            return self._scrape_jsearch(search_term, location, api_key, results_wanted)
        elif api_provider == "themuse":
            return self._scrape_themuse(search_term, location, results_wanted)
        elif api_provider == "remotive":
            return self._scrape_remotive(search_term, results_wanted)
        elif api_provider == "adzuna":
            return self._scrape_adzuna(search_term, location, api_key, results_wanted)
        
        return []
    
    def _scrape_serpapi(
        self,
        search_term: str,
        location: str,
        api_key: str,
        results_wanted: int
    ) -> List[JobListing]:
        """Scrape jobs from SerpAPI Google Jobs"""
        try:
            import requests
            
            url = "https://serpapi.com/search"
            
            params = {
                "engine": "google_jobs",
                "q": search_term,
                "location": location if location else "United States",
                "api_key": api_key,
                "num": min(results_wanted, 100)
            }
            
            response = requests.get(url, params=params, timeout=30)
            response.raise_for_status()
            
            data = response.json()
            jobs = data.get("jobs_results", [])[:results_wanted]
            
            logger.info(f"SerpAPI returned {len(jobs)} jobs for '{search_term}'")
            
            return [
                JobListing(
                    title=job.get("title", "Unknown"),
                    company=job.get("company_name", "Unknown"),
                    location=job.get("location", ""),
                    description=job.get("description", ""),
                    url=job.get("apply_options", [{}])[0].get("link", "") if job.get("apply_options") else job.get("share_link", ""),
                    job_type=self._parse_serpapi_job_type(job.get("detected_extensions", {})),
                    remote_type="remote" if "remote" in job.get("location", "").lower() else "onsite",
                    source_platform="google_jobs",
                    posted_date=self._parse_serpapi_date(job.get("detected_extensions", {}).get("posted_at")),
                    requirements=job.get("job_highlights", [{}])[0].get("items", []) if job.get("job_highlights") else [],
                    benefits=self._extract_serpapi_benefits(job.get("job_highlights", [])),
                    raw_data=job
                )
                for job in jobs
            ]
            
        except Exception as e:
            logger.error(f"SerpAPI error: {e}")
            return []
    
    def _parse_serpapi_job_type(self, extensions: Dict) -> str:
        """Parse job type from SerpAPI extensions"""
        schedule = extensions.get("schedule_type", "").lower()
        if "full" in schedule:
            return "full_time"
        elif "part" in schedule:
            return "part_time"
        elif "contract" in schedule:
            return "contract"
        elif "intern" in schedule:
            return "internship"
        return "full_time"
    
    def _parse_serpapi_date(self, date_str: Optional[str]) -> Optional[datetime]:
        """Parse SerpAPI date strings like '3 days ago'"""
        if not date_str:
            return None
        try:
            from datetime import timedelta
            date_str = date_str.lower()
            now = datetime.now()
            
            if "hour" in date_str:
                hours = int(''.join(filter(str.isdigit, date_str)) or 1)
                return now - timedelta(hours=hours)
            elif "day" in date_str:
                days = int(''.join(filter(str.isdigit, date_str)) or 1)
                return now - timedelta(days=days)
            elif "week" in date_str:
                weeks = int(''.join(filter(str.isdigit, date_str)) or 1)
                return now - timedelta(weeks=weeks)
            elif "month" in date_str:
                months = int(''.join(filter(str.isdigit, date_str)) or 1)
                return now - timedelta(days=months * 30)
            return None
        except Exception:
            return None
    
    def _extract_serpapi_benefits(self, highlights: List) -> List[str]:
        """Extract benefits from SerpAPI job highlights"""
        benefits = []
        for highlight in highlights:
            if highlight.get("title", "").lower() in ["benefits", "perks"]:
                benefits.extend(highlight.get("items", []))
        return benefits
        
        return []
    
    def _scrape_jsearch(
        self,
        search_term: str,
        location: str,
        api_key: str,
        results_wanted: int
    ) -> List[JobListing]:
        """Scrape jobs from JSearch API (RapidAPI)"""
        try:
            import requests
            
            url = "https://jsearch.p.rapidapi.com/search"
            
            headers = {
                "X-RapidAPI-Key": api_key,
                "X-RapidAPI-Host": "jsearch.p.rapidapi.com"
            }
            
            params = {
                "query": f"{search_term} in {location}",
                "page": "1",
                "num_pages": "1"
            }
            
            response = requests.get(url, headers=headers, params=params, timeout=30)
            response.raise_for_status()
            
            data = response.json()
            jobs = data.get("data", [])[:results_wanted]
            
            return [
                JobListing(
                    title=job.get("job_title", "Unknown"),
                    company=job.get("employer_name", "Unknown"),
                    location=job.get("job_city", ""),
                    description=job.get("job_description", ""),
                    url=job.get("job_apply_link", ""),
                    job_type=job.get("job_employment_type", "full_time"),
                    remote_type="remote" if job.get("job_is_remote") else "onsite",
                    source_platform="jsearch",
                    raw_data=job
                )
                for job in jobs
            ]
            
        except Exception as e:
            logger.error(f"JSearch API error: {e}")
            return []
    
    def _scrape_themuse(
        self,
        search_term: str,
        location: str,
        results_wanted: int
    ) -> List[JobListing]:
        """Scrape jobs from The Muse API (free, no key required)"""
        try:
            import requests
            
            url = "https://www.themuse.com/api/public/jobs"
            
            params = {
                "page": 1,
                "descending": "true"
            }
            
            if search_term:
                params["category"] = search_term
            if location:
                params["location"] = location
            
            response = requests.get(url, params=params, timeout=30)
            response.raise_for_status()
            
            data = response.json()
            jobs = data.get("results", [])[:results_wanted]
            
            return [
                JobListing(
                    title=job.get("name", "Unknown"),
                    company=job.get("company", {}).get("name", "Unknown"),
                    location=", ".join(l.get("name", "") for l in job.get("locations", [])),
                    description=job.get("contents", ""),
                    url=job.get("refs", {}).get("landing_page", ""),
                    source_platform="themuse",
                    raw_data=job
                )
                for job in jobs
            ]
            
        except Exception as e:
            logger.error(f"The Muse API error: {e}")
            return []
    
    def _scrape_remotive(
        self,
        search_term: str,
        results_wanted: int
    ) -> List[JobListing]:
        """Scrape remote jobs from Remotive API (free)"""
        try:
            import requests
            
            url = "https://remotive.com/api/remote-jobs"
            
            params = {}
            if search_term:
                params["search"] = search_term
            
            response = requests.get(url, params=params, timeout=30)
            response.raise_for_status()
            
            data = response.json()
            jobs = data.get("jobs", [])[:results_wanted]
            
            return [
                JobListing(
                    title=job.get("title", "Unknown"),
                    company=job.get("company_name", "Unknown"),
                    location=job.get("candidate_required_location", "Remote"),
                    description=job.get("description", ""),
                    url=job.get("url", ""),
                    job_type=job.get("job_type", "full_time"),
                    remote_type="remote",
                    source_platform="remotive",
                    posted_date=self._parse_remotive_date(job.get("publication_date")),
                    raw_data=job
                )
                for job in jobs
            ]
            
        except Exception as e:
            logger.error(f"Remotive API error: {e}")
            return []
    
    def _parse_remotive_date(self, date_str: Optional[str]) -> Optional[datetime]:
        """Parse Remotive date format"""
        if not date_str:
            return None
        try:
            return datetime.fromisoformat(date_str.replace("Z", "+00:00"))
        except Exception:
            return None
    
    def _scrape_adzuna(
        self,
        search_term: str,
        location: str,
        api_key: str,
        results_wanted: int
    ) -> List[JobListing]:
        """Scrape jobs from Adzuna API"""
        try:
            import requests
            
            # Adzuna requires app_id and app_key
            # api_key format: "app_id:app_key"
            parts = api_key.split(":")
            if len(parts) != 2:
                logger.error("Adzuna API key format should be 'app_id:app_key'")
                return []
            
            app_id, app_key = parts
            
            url = f"https://api.adzuna.com/v1/api/jobs/us/search/1"
            
            params = {
                "app_id": app_id,
                "app_key": app_key,
                "what": search_term,
                "where": location,
                "results_per_page": results_wanted
            }
            
            response = requests.get(url, params=params, timeout=30)
            response.raise_for_status()
            
            data = response.json()
            jobs = data.get("results", [])
            
            return [
                JobListing(
                    title=job.get("title", "Unknown"),
                    company=job.get("company", {}).get("display_name", "Unknown"),
                    location=job.get("location", {}).get("display_name", ""),
                    description=job.get("description", ""),
                    url=job.get("redirect_url", ""),
                    salary_min=job.get("salary_min"),
                    salary_max=job.get("salary_max"),
                    source_platform="adzuna",
                    raw_data=job
                )
                for job in jobs
            ]
            
        except Exception as e:
            logger.error(f"Adzuna API error: {e}")
            return []


class UnifiedJobScraper:
    """
    Unified job scraper that combines JobSpy and API-based scraping
    """
    
    def __init__(self, config: Optional[JobScraperConfig] = None):
        self.config = config or JobScraperConfig()
        self.jobspy_scraper = JobSpyScraper(self.config)
        self.api_scraper = APIJobScraper(self.config)
    
    def search_jobs(
        self,
        search_term: str,
        location: str,
        use_jobspy: Optional[bool] = None,
        platforms: Optional[List[str]] = None,
        api_provider: Optional[str] = None,
        results_wanted: int = 25,
        **kwargs
    ) -> Dict[str, Any]:
        """
        Search for jobs using configured scraping method
        
        Args:
            search_term: Job title or keywords
            location: Location to search
            use_jobspy: Override config to use JobSpy (True) or API (False)
            platforms: Platforms to search (for JobSpy)
            api_provider: API provider to use (for API scraping)
            results_wanted: Number of results
            **kwargs: Additional arguments for scraping
        
        Returns:
            Dict with 'jobs' list and 'metadata'
        """
        scraper_type = use_jobspy if use_jobspy is not None else self.config.use_jobspy
        
        start_time = datetime.now()
        jobs = []
        errors = []
        
        if scraper_type:
            # Use JobSpy
            try:
                jobs = self.jobspy_scraper.scrape_jobs(
                    search_term=search_term,
                    location=location,
                    platforms=platforms,
                    results_wanted=results_wanted,
                    **kwargs
                )
            except Exception as e:
                errors.append(f"JobSpy error: {str(e)}")
                logger.error(f"JobSpy scraping failed: {e}")
        else:
            # Use API
            provider = api_provider or self.config.default_provider
            if provider == "jobspy":
                provider = "themuse"  # Fallback to free API
            
            try:
                jobs = self.api_scraper.scrape_jobs(
                    search_term=search_term,
                    location=location,
                    api_provider=provider,
                    results_wanted=results_wanted
                )
            except Exception as e:
                errors.append(f"API error: {str(e)}")
                logger.error(f"API scraping failed: {e}")
        
        duration = (datetime.now() - start_time).total_seconds()
        
        return {
            "jobs": jobs,
            "metadata": {
                "total_found": len(jobs),
                "search_term": search_term,
                "location": location,
                "scraper_type": "jobspy" if scraper_type else "api",
                "duration_seconds": duration,
                "errors": errors,
                "timestamp": datetime.now().isoformat()
            }
        }
    
    def get_available_platforms(self) -> Dict[str, Any]:
        """Get list of available scraping platforms"""
        return {
            "jobspy": {
                "available": self.jobspy_scraper._jobspy_available,
                "platforms": JobSpyScraper.SUPPORTED_PLATFORMS
            },
            "api": {
                "available": True,
                "providers": {
                    key: {
                        "name": val["name"],
                        "requires_key": val["requires_key"],
                        "has_key": key in self.config.api_providers
                    }
                    for key, val in APIJobScraper.SUPPORTED_APIS.items()
                }
            }
        }


# Singleton instance
_scraper_instance: Optional[UnifiedJobScraper] = None


def get_job_scraper(config: Optional[JobScraperConfig] = None) -> UnifiedJobScraper:
    """Get or create job scraper singleton"""
    global _scraper_instance
    if _scraper_instance is None or config is not None:
        _scraper_instance = UnifiedJobScraper(config)
    return _scraper_instance
