"""
Views for Jobs app.
"""

import os
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Dict, List, Optional

from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from django.utils import timezone
from django.db.models import Count, Q

from django.conf import settings

from .models import Company, Job, JobApplicationLog, SavedSearch, RecommendationCache
from .serializers import (
    CompanySerializer, JobListSerializer, JobDetailSerializer,
    JobCreateSerializer, SavedSearchSerializer, JobApplicationLogSerializer
)

# Make intelligence import optional due to potential Python version compatibility issues
try:
    from .intelligence import JobIntelligenceEngine
    INTELLIGENCE_AVAILABLE = True
except (ImportError, Exception) as e:
    JobIntelligenceEngine = None
    INTELLIGENCE_AVAILABLE = False
    import logging
    logging.getLogger(__name__).warning(f"JobIntelligenceEngine not available: {e}")

from apps.config.config_sync import ConfigSyncService, ProfileManager, get_config_sync, get_profile_manager
from apps.resumes.master_resume import MasterResumeManager

import logging

logger = logging.getLogger(__name__)


def _discover_config_dirs(primary_service: ConfigSyncService) -> List[Path]:
    """Gather potential configuration directories."""
    candidates: List[Path] = []
    if primary_service.config_dir:
        candidates.append(Path(primary_service.config_dir))

    base_dir = Path(settings.BASE_DIR)
    base_parent = base_dir.parent

    # Common fallbacks within repo/workspace
    repo_config = base_dir / 'config'
    if repo_config.exists():
        candidates.append(repo_config)

    parent_config = base_parent / 'config'
    if parent_config.exists():
        candidates.append(parent_config)

    # Detect legacy Auto Job Applier config directory if present
    legacy_config = base_parent / 'Desktop' / 'Hunter pro' / 'Auto_job_applier_linkedIn' / 'config'
    if legacy_config.exists():
        candidates.append(legacy_config)

    # Deduplicate while preserving order
    unique: List[Path] = []
    seen: set[Path] = set()
    for path in candidates:
        resolved = path.resolve()
        if resolved not in seen:
            seen.add(resolved)
            unique.append(resolved)
    return unique


def _load_profile_bundle() -> Dict[str, Any]:
    """Load profile, settings, and questions configs with fallbacks."""
    primary_service = get_config_sync()
    profile_manager = get_profile_manager()
    profile = profile_manager.get_profile()
    settings_cfg = primary_service.get_settings() or {}
    questions_cfg = primary_service.get_questions_config() or {}
    personal_raw = primary_service.get_personal_info() or {}

    if profile.get('first_name'):
        return {
            'profile': profile,
            'settings': settings_cfg,
            'questions': questions_cfg,
            'personal_raw': personal_raw,
            'config_dir': primary_service.config_dir,
        }

    # Attempt fallback directories
    for config_dir in _discover_config_dirs(primary_service):
        try:
            service = ConfigSyncService(str(config_dir), auto_watch=False)
            manager = ProfileManager(service)
            candidate_profile = manager.get_profile()
            if candidate_profile.get('first_name'):
                return {
                    'profile': candidate_profile,
                    'settings': service.get_settings() or {},
                    'questions': service.get_questions_config() or {},
                    'personal_raw': service.get_personal_info() or {},
                    'config_dir': str(config_dir),
                }
        except Exception as exc:  # pragma: no cover - fallback best effort
            logger.debug("Failed to load config from %s: %s", config_dir, exc)

    return {
        'profile': profile,
        'settings': settings_cfg,
        'questions': questions_cfg,
        'personal_raw': personal_raw,
        'config_dir': primary_service.config_dir,
    }


def _resolve_resume_candidate(path_candidate: Path) -> Optional[Path]:
    """Resolve a candidate path to a resume file if possible."""
    if path_candidate.is_file():
        return path_candidate
    if path_candidate.is_dir():
        for pattern in ('*.docx', '*.pdf', '*.txt'):
            try:
                files = sorted(
                    path_candidate.glob(pattern),
                    key=lambda p: p.stat().st_mtime,
                    reverse=True
                )
            except OSError:
                continue
            if files:
                return files[0]
    return None


def _find_master_resume_path(bundle: Dict[str, Any]) -> Optional[Path]:
    """Resolve master resume file path from configs and known locations."""
    questions_cfg = bundle.get('questions') or {}
    settings_cfg = bundle.get('settings') or {}
    config_dir = bundle.get('config_dir')

    candidates: List[Path] = []

    explicit_path = questions_cfg.get('master_resume_path')
    if explicit_path:
        candidates.append(Path(explicit_path))

    folder_hint = settings_cfg.get('master_resume_folder')
    if folder_hint:
        folder_path = Path(folder_hint)
        if not folder_path.is_absolute() and config_dir:
            folder_path = Path(config_dir).parent / folder_path
        candidates.append(folder_path)

    env_path = os.environ.get('MASTER_RESUME_PATH')
    if env_path:
        candidates.append(Path(env_path))

    base_parent = Path(settings.BASE_DIR).parent
    legacy_folder = base_parent / 'Desktop' / 'Hunter pro' / 'Auto_job_applier_linkedIn' / 'all resumes' / 'master resume'
    candidates.append(legacy_folder)

    for candidate in candidates:
        try:
            resolved = _resolve_resume_candidate(candidate)
            if resolved and resolved.exists():
                return resolved.resolve()
        except Exception as exc:  # pragma: no cover - best effort search
            logger.debug("Failed to evaluate resume candidate %s: %s", candidate, exc)
    return None


def _truncate_skills(skills: Any, limit: int = 12) -> Any:
    if isinstance(skills, dict):
        return {
            key: values[:limit]
            for key, values in skills.items()
            if isinstance(values, list)
        }
    if isinstance(skills, list):
        return skills[:limit]
    return skills


def _augment_profile(
    base_profile: Dict[str, Any],
    personal_raw: Dict[str, Any],
    questions_cfg: Dict[str, Any]
) -> Dict[str, Any]:
    profile = base_profile.copy()
    profile.setdefault('phone', personal_raw.get('phone_number', ''))
    profile.setdefault('city', personal_raw.get('current_city', ''))
    profile.setdefault('address', personal_raw.get('street', ''))
    profile.setdefault('state', personal_raw.get('state', ''))
    profile.setdefault('zipcode', personal_raw.get('zipcode', ''))
    profile.setdefault('country', personal_raw.get('country', ''))

    headline = questions_cfg.get('linkedin_headline')
    if headline:
        profile['headline'] = headline
    summary = questions_cfg.get('linkedin_summary')
    if summary:
        profile['summary'] = summary.strip()
    return profile


def _normalize_to_list(value: Any) -> List[str]:
    if isinstance(value, list):
        return [str(item).strip() for item in value if str(item).strip()]
    if isinstance(value, str):
        return [item.strip() for item in value.split(',') if item.strip()]
    return []


def _derive_search_keywords(
    settings_cfg: Dict[str, Any],
    questions_cfg: Dict[str, Any],
    resume_summary: Optional[Dict[str, Any]]
) -> List[str]:
    keywords = _normalize_to_list(settings_cfg.get('search_keywords'))
    if keywords:
        return keywords[:5]

    if resume_summary:
        skills = resume_summary.get('skills')
        extracted: List[str] = []
        if isinstance(skills, dict):
            for values in skills.values():
                extracted.extend([v for v in values if v])
        elif isinstance(skills, list):
            extracted = [v for v in skills if v]
        if extracted:
            return extracted[:5]

    primary_skills = _normalize_to_list(questions_cfg.get('primary_skills'))
    if primary_skills:
        return primary_skills[:5]

    return []


def _derive_search_locations(
    settings_cfg: Dict[str, Any],
    profile: Dict[str, Any]
) -> List[str]:
    locations = _normalize_to_list(settings_cfg.get('search_locations'))
    if locations:
        return locations[:3]

    location_parts = [profile.get('city'), profile.get('state'), profile.get('country')]
    location = ', '.join(part for part in location_parts if part)
    return [location] if location else []


class CompanyViewSet(viewsets.ModelViewSet):
    """CRUD for companies."""
    
    queryset = Company.objects.all()
    serializer_class = CompanySerializer
    filterset_fields = ['industry', 'application_portal_type']
    search_fields = ['name', 'industry']


class JobViewSet(viewsets.ModelViewSet):
    """CRUD for jobs with filtering and analysis."""
    
    filterset_fields = ['status', 'company_name', 'source_platform', 'remote_type']
    search_fields = ['title', 'company_name', 'description']
    ordering_fields = ['relevance_score', 'discovered_at', 'applied_at']
    ordering = ['-discovered_at']
    
    def get_queryset(self):
        return Job.objects.filter(user=self.request.user)
    
    def get_serializer_class(self):
        if self.action == 'list':
            return JobListSerializer
        if self.action == 'create':
            return JobCreateSerializer
        return JobDetailSerializer
    
    @action(detail=True, methods=['post'])
    def analyze(self, request, pk=None):
        """Analyze a job and calculate match score."""
        if not INTELLIGENCE_AVAILABLE:
            return Response(
                {'error': 'Job intelligence analysis is not available'},
                status=status.HTTP_503_SERVICE_UNAVAILABLE
            )
        
        job = self.get_object()
        user = request.user
        
        engine = JobIntelligenceEngine()
        
        # Analyze job description
        analysis = engine.analyze_job_description(job.description, job.title)
        
        # Get user's skills and experience
        user_skills = list(user.skills.values_list('name', flat=True))
        
        # Calculate total experience
        from apps.users.models import WorkExperience
        experiences = WorkExperience.objects.filter(user=user)
        total_years = 0
        for exp in experiences:
            if exp.end_date:
                years = (exp.end_date - exp.start_date).days / 365
            else:
                years = (timezone.now().date() - exp.start_date).days / 365
            total_years += years
        
        user_titles = list(user.work_experiences.values_list('title', flat=True))
        
        # Calculate match
        match_result = engine.calculate_match_score(
            analysis,
            user_skills,
            int(total_years),
            user_titles
        )
        
        # Determine if auto-apply
        should_apply, apply_reason = engine.should_auto_apply(match_result)
        
        # Update job with analysis
        job.relevance_score = match_result.overall_score
        job.extracted_skills = analysis.required_skills + analysis.preferred_skills
        job.required_skills = analysis.required_skills
        job.preferred_skills = analysis.preferred_skills
        job.required_experience_years = analysis.experience_years
        job.seniority_level = analysis.seniority_level
        job.keywords = analysis.keywords
        job.match_analysis = {
            'skill_match_score': match_result.skill_match_score,
            'experience_match_score': match_result.experience_match_score,
            'matched_skills': match_result.matched_skills,
            'missing_skills': match_result.missing_skills,
            'confidence': match_result.confidence,
        }
        job.status = 'ready' if job.status == 'discovered' else job.status
        job.save()
        
        return Response({
            'job_id': str(job.id),
            'relevance_score': match_result.overall_score,
            'match_analysis': job.match_analysis,
            'extracted_skills': job.extracted_skills,
            'required_skills': job.required_skills,
            'preferred_skills': job.preferred_skills,
            'recommendation': match_result.recommendation,
            'should_auto_apply': should_apply,
            'auto_apply_reason': apply_reason,
        })
    
    @action(detail=True, methods=['post'])
    def update_status(self, request, pk=None):
        """Update job application status."""
        job = self.get_object()
        new_status = request.data.get('status')
        notes = request.data.get('notes', '')
        
        if new_status not in dict(Job.STATUS_CHOICES):
            return Response(
                {'error': f'Invalid status: {new_status}'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        old_status = job.status
        job.status = new_status
        job.status_notes = notes
        
        if new_status == 'applied':
            job.applied_at = timezone.now()
        
        job.save()
        
        # Log the status change
        JobApplicationLog.objects.create(
            job=job,
            level='info',
            step='status_change',
            message=f'Status changed from {old_status} to {new_status}',
            details={'old_status': old_status, 'new_status': new_status, 'notes': notes}
        )
        
        return Response(JobDetailSerializer(job).data)
    
    @action(detail=True, methods=['get'])
    def logs(self, request, pk=None):
        """Get application logs for a job."""
        job = self.get_object()
        logs = job.logs.all()
        return Response(JobApplicationLogSerializer(logs, many=True).data)
    
    @action(detail=False, methods=['get'])
    def stats(self, request):
        """Get job application statistics."""
        jobs = self.get_queryset()
        
        stats = {
            'total': jobs.count(),
            'by_status': {},
            'avg_relevance_score': None,
            'applied_this_week': 0,
            'applied_this_month': 0,
            'success_rate': 0.0,
            'weekly_applications': [],
            'weekly_labels': [],
            'last_updated': timezone.now().isoformat(),
        }
        
        for status_code, status_name in Job.STATUS_CHOICES:
            stats['by_status'][status_code] = jobs.filter(status=status_code).count()
        
        # Calculate average relevance score
        jobs_with_score = jobs.exclude(relevance_score__isnull=True)
        if jobs_with_score.exists():
            from django.db.models import Avg
            stats['avg_relevance_score'] = round(
                jobs_with_score.aggregate(Avg('relevance_score'))['relevance_score__avg'],
                3
            )
        
        # Time-based stats
        now = timezone.now()
        week_ago = now - timedelta(days=7)
        month_ago = now - timedelta(days=30)
        
        stats['applied_this_week'] = jobs.filter(
            status='applied', applied_at__gte=week_ago
        ).count()
        stats['applied_this_month'] = jobs.filter(
            status='applied', applied_at__gte=month_ago
        ).count()

        # Success rate: jobs that progressed to interview or offer out of total applied
        applied_count = jobs.filter(status='applied').count()
        progressed_count = jobs.filter(status__in=['interview', 'offer']).count()
        if applied_count:
            stats['success_rate'] = round(progressed_count / applied_count, 3)

        # Build trailing 7-day application histogram
        daily_counts = []
        daily_labels = []
        for day_offset in range(6, -1, -1):
            day = now.date() - timedelta(days=day_offset)
            start = timezone.make_aware(datetime.combine(day, datetime.min.time()))
            end = timezone.make_aware(datetime.combine(day, datetime.max.time()))
            count = jobs.filter(applied_at__range=(start, end)).count()
            daily_counts.append(count)
            daily_labels.append(day.strftime('%a'))

        stats['weekly_applications'] = daily_counts
        stats['weekly_labels'] = daily_labels
        
        return Response(stats)

    def _scrape_for_recommendations(
        self,
        user,
        keyword: str,
        location: str,
        max_results: int = 15
    ) -> List[str]:
        """Scrape jobs for recommendation purposes using Adzuna API."""
        created_ids: List[str] = []
        
        # Try Adzuna first (most reliable)
        try:
            from .job_scraper import APIJobScraper, JobScraperConfig
            
            adzuna_key = getattr(settings, 'ADZUNA_API_KEY', '')
            if adzuna_key:
                config = JobScraperConfig(
                    use_jobspy=False,
                    api_providers={'adzuna': adzuna_key},
                    default_provider='adzuna',
                    max_results=max_results
                )
                scraper = APIJobScraper(config)
                listings = scraper.scrape_jobs(
                    search_term=keyword,
                    location=location or 'United States',
                    api_provider='adzuna',
                    results_wanted=max_results
                )
                
                for listing in listings:
                    try:
                        source_url = listing.url or f"adzuna://{listing.source_platform}/{keyword}/{listing.company}"
                        job, _ = Job.objects.update_or_create(
                            user=user,
                            source_url=source_url,
                            defaults={
                                'title': listing.title or keyword,
                                'company_name': listing.company or '',
                                'location': listing.location or location,
                                'description': listing.description or '',
                                'salary_min': listing.salary_min,
                                'salary_max': listing.salary_max,
                                'remote_type': listing.remote_type,
                                'source_platform': 'adzuna',
                                'status': 'discovered',
                            }
                        )
                        created_ids.append(str(job.id))
                    except Exception as exc:
                        logger.debug("Failed to store Adzuna job listing: %s", exc)
                
                if created_ids:
                    logger.info(f"Scraped {len(created_ids)} jobs from Adzuna for '{keyword}'")
                    return created_ids
        except Exception as e:
            logger.warning(f"Adzuna scraping failed: {e}")
        
        # Fallback to JobSpy
        try:
            from .job_scraper import JobSpyScraper, JobScraperConfig
        except ImportError:
            logger.info("JobSpy library not available; skipping recommendation scrape")
            return created_ids

        config = JobScraperConfig(use_jobspy=True, max_results=max_results)
        scraper = JobSpyScraper(config)
        listings = scraper.scrape_jobs(
            search_term=keyword,
            location=location or 'Remote',
            platforms=None,
            results_wanted=max_results
        )

        for listing in listings:
            try:
                source_url = listing.url or f"jobspy://{listing.source_platform}/{keyword}/{listing.company}"
                job, _ = Job.objects.update_or_create(
                    user=user,
                    source_url=source_url,
                    defaults={
                        'title': listing.title or keyword,
                        'company_name': listing.company or '',
                        'location': listing.location or location,
                        'description': listing.description or '',
                        'salary_min': listing.salary_min,
                        'salary_max': listing.salary_max,
                        'remote_type': listing.remote_type,
                        'source_platform': listing.source_platform,
                        'status': 'discovered',
                    }
                )
                created_ids.append(str(job.id))
            except Exception as exc:
                logger.debug("Failed to store scraped job listing: %s", exc)
        return created_ids

    def _should_refresh_recommendations(self, user, cache_key: str) -> bool:
        """Check if recommendations cache should be refreshed (24-hour policy)."""
        try:
            cache = RecommendationCache.objects.get(user=user, cache_key=cache_key)
            refresh_hours = getattr(settings, 'DASHBOARD_RECOMMENDATIONS', {}).get('refresh_interval_hours', 24)
            cutoff = timezone.now() - timedelta(hours=refresh_hours)
            return cache.last_refreshed < cutoff
        except RecommendationCache.DoesNotExist:
            return True

    def _update_recommendation_cache(self, user, cache_key: str, keywords: List[str], location: str):
        """Update the recommendation cache timestamp."""
        cache, created = RecommendationCache.objects.update_or_create(
            user=user,
            cache_key=cache_key,
            defaults={
                'keywords': keywords,
                'location': location,
                'last_refreshed': timezone.now(),
            }
        )
        if not created:
            cache.refresh_count += 1
            cache.last_refreshed = timezone.now()
            cache.save()

    def _get_job_recommendations(
        self,
        user,
        keywords: List[str],
        locations: List[str],
        limit: int = 20
    ) -> List[Dict[str, Any]]:
        # Use default keywords for software/AI engineers if none provided
        default_config = getattr(settings, 'DASHBOARD_RECOMMENDATIONS', {})
        if not keywords:
            keywords = default_config.get('default_keywords', ['software engineer', 'AI engineer'])
        if not locations:
            locations = [default_config.get('default_location', 'United States')]
        
        # Create cache key
        cache_key = f"{'-'.join(sorted(keywords[:3]))}_{locations[0] if locations else 'us'}".lower().replace(' ', '_')
        
        # Check if we need to refresh (24-hour policy)
        should_refresh = self._should_refresh_recommendations(user, cache_key)
        
        queryset = Job.objects.filter(user=user)

        if keywords:
            keyword_filter = Q()
            for keyword in keywords:
                keyword_filter |= Q(title__icontains=keyword) | Q(description__icontains=keyword)
            queryset = queryset.filter(keyword_filter)

        if locations:
            location_filter = Q()
            for loc in locations:
                location_filter |= Q(location__icontains=loc)
            queryset = queryset.filter(location_filter)

        queryset = queryset.order_by('-discovered_at', '-updated_at')
        jobs = list(queryset[:limit])

        # Refresh if no jobs or cache expired (24-hour refresh)
        if (not jobs or should_refresh) and keywords:
            logger.info(f"Refreshing job recommendations for user {user} (cache_key={cache_key}, should_refresh={should_refresh})")
            
            # Scrape for multiple keywords to get diverse results
            all_new_ids = []
            for keyword in keywords[:3]:  # Limit to first 3 keywords
                primary_location = locations[0] if locations else 'United States'
                new_ids = self._scrape_for_recommendations(user, keyword, primary_location, max_results=10)
                all_new_ids.extend(new_ids)
            
            if all_new_ids:
                # Update cache
                self._update_recommendation_cache(user, cache_key, keywords, locations[0] if locations else '')
                
                # Get the newly scraped jobs
                jobs = list(
                    Job.objects.filter(user=user, id__in=all_new_ids)
                    .order_by('-discovered_at', '-updated_at')[:limit]
                )
        
        if not jobs:
            return []

        serializer = JobListSerializer(jobs[:limit], many=True)
        return list(serializer.data)

    @action(detail=False, methods=['get'], url_path='dashboard/context')
    def dashboard_context(self, request):
        """Aggregate config, resume, and recommendation data for dashboard."""
        bundle = _load_profile_bundle()
        settings_cfg = bundle.get('settings') or {}
        questions_cfg = bundle.get('questions') or {}
        personal_raw = bundle.get('personal_raw') or {}
        profile = _augment_profile(bundle['profile'], personal_raw, questions_cfg)

        resume_manager = MasterResumeManager()
        resume_summary: Optional[Dict[str, Any]] = None
        resume_path = _find_master_resume_path(bundle)
        if resume_path:
            try:
                parsed = resume_manager.parse_master_resume(str(resume_path))
                serialized = resume_manager.serialize_master_resume(parsed)
                serialized['skills'] = _truncate_skills(serialized.get('skills'))
                serialized['experience'] = (serialized.get('experience') or [])[:3]
                serialized['education'] = (serialized.get('education') or [])[:2]
                serialized['certifications'] = (serialized.get('certifications') or [])[:4]
                serialized['projects'] = (serialized.get('projects') or [])[:3]
                serialized.pop('raw_text', None)
                resume_summary = serialized
            except Exception as exc:  # pragma: no cover - parsing best effort
                logger.warning("Failed to parse master resume %s: %s", resume_path, exc)

        search_keywords = _derive_search_keywords(settings_cfg, questions_cfg, resume_summary)
        search_locations = _derive_search_locations(settings_cfg, profile)
        job_recommendations = self._get_job_recommendations(request.user, search_keywords, search_locations)

        preferences = {
            'search_keywords': search_keywords,
            'search_locations': search_locations,
            'max_daily_applications': settings_cfg.get('max_daily_applications'),
            'auto_apply_threshold': settings_cfg.get('auto_apply_threshold'),
            'desired_salary': questions_cfg.get('desired_salary') or settings_cfg.get('desired_salary'),
            'notice_period': questions_cfg.get('notice_period'),
        }

        return Response({
            'profile': profile,
            'preferences': preferences,
            'master_resume': resume_summary,
            'jobs': job_recommendations,
        })

    @action(detail=False, methods=['get'], url_path='logs')
    def all_logs(self, request):
        """Aggregated application logs across all jobs for history view."""
        logs = JobApplicationLog.objects.filter(job__user=request.user).select_related('job').order_by('-timestamp')

        status_filter = request.query_params.get('status')
        if status_filter:
            status_filter = status_filter.lower()
            if status_filter == 'completed':
                logs = logs.filter(level__in=['success'])
            elif status_filter == 'failed':
                logs = logs.filter(level__in=['error'])
            elif status_filter == 'pending':
                logs = logs.filter(level__in=['info', 'warning'])

        def derive_status(level):
            mapping = {'success': 'completed', 'error': 'failed', 'warning': 'pending'}
            return mapping.get(level, 'pending')

        results = []
        for entry in logs:
            details = entry.details or {}
            job_obj = entry.job
            results.append({
                'id': str(entry.id),
                'step_name': entry.step,
                'message': entry.message,
                'status': derive_status(entry.level),
                'confidence_score': details.get('confidence_score'),
                'error_message': details.get('error_message'),
                'human_intervention_required': details.get('human_intervention_required', False),
                'timestamp': entry.timestamp.isoformat(),
                'job': {
                    'id': str(job_obj.id),
                    'title': job_obj.title,
                    'company': {
                        'name': job_obj.company_name,
                    },
                },
            })

        return Response({'count': len(results), 'results': results})

    @action(detail=False, methods=['get'], url_path='logs/stats')
    def log_stats(self, request):
        """Summary counts for application activity logs."""
        logs = JobApplicationLog.objects.filter(job__user=request.user)
        counts = logs.aggregate(
            completed=Count('id', filter=Q(level='success')),
            failed=Count('id', filter=Q(level='error')),
            pending=Count('id', filter=Q(level__in=['info', 'warning'])),
        )
        counts['needs_review'] = logs.filter(details__human_intervention_required=True).count()
        return Response(counts)
    
    @action(detail=False, methods=['post'])
    def scrape(self, request):
        """Scrape jobs from various sources based on search criteria."""
        search_term = request.data.get('search_term', '')
        location = request.data.get('location', '')
        use_jobspy = request.data.get('use_jobspy', True)
        platforms = request.data.get('platforms', ['linkedin', 'indeed'])
        results_wanted = request.data.get('results_wanted', 25)
        hours_old = request.data.get('hours_old', 72)
        is_remote = request.data.get('is_remote', False)
        
        if not search_term or not location:
            return Response(
                {'error': 'search_term and location are required'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        jobs_found = 0
        errors = []
        
        try:
            from .job_scraper import JobSpyScraper, JobScraperConfig
            
            # Create config with basic settings
            config = JobScraperConfig(
                use_jobspy=use_jobspy,
                max_results=results_wanted,
                country="USA"
            )
            
            # Create scraper instance
            scraper = JobSpyScraper(config)
            
            # Scrape jobs using the correct method signature
            job_listings = scraper.scrape_jobs(
                search_term=search_term,
                location=location,
                platforms=platforms,
                results_wanted=results_wanted,
                hours_old=hours_old,
                is_remote=is_remote
            )
            
            # Save jobs to database
            for listing in job_listings:
                try:
                    _, created = Job.objects.update_or_create(
                        user=request.user,
                        source_url=listing.url,
                        defaults={
                            'title': listing.title,
                            'company_name': listing.company,
                            'location': listing.location,
                            'description': listing.description or '',
                            'salary_min': listing.salary_min,
                            'salary_max': listing.salary_max,
                            'remote_type': listing.remote_type,
                            'source_platform': listing.source_platform,
                            'status': 'discovered',
                        }
                    )
                    if created:
                        jobs_found += 1
                except Exception as e:
                    errors.append(f"Failed to save job {listing.title}: {str(e)}")
        except ImportError as e:
            errors.append(f"Scraper module not available: {str(e)}")
        except Exception as e:
            errors.append(f"Scraping failed: {str(e)}")
        
        return Response({
            'success': True,
            'jobs_found': jobs_found,
            'search_term': search_term,
            'location': location,
            'errors': errors if errors else None,
        })
    
    @action(detail=False, methods=['post'])
    def scrape_serpapi(self, request):
        """Scrape jobs using SerpAPI (Google Jobs)."""
        search_term = request.data.get('search_term', '')
        location = request.data.get('location', 'United States')
        results_wanted = request.data.get('results_wanted', 25)
        
        if not search_term:
            return Response(
                {'error': 'search_term is required'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        jobs_found = 0
        jobs_data = []
        errors = []
        
        try:
            from .job_scraper import APIJobScraper, JobScraperConfig
            
            # Get API key from settings
            serp_api_key = getattr(settings, 'SERP_API_KEY', '')
            
            if not serp_api_key:
                return Response(
                    {'error': 'SERP API key not configured'},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            config = JobScraperConfig(
                use_jobspy=False,
                api_providers={'serpapi': serp_api_key},
                default_provider='serpapi',
                max_results=results_wanted,
            )
            
            scraper = APIJobScraper(config)
            job_listings = scraper.scrape_jobs(
                search_term=search_term,
                location=location,
                api_provider='serpapi',
                results_wanted=results_wanted
            )
            
            # Save jobs to database and collect data
            for listing in job_listings:
                try:
                    job, created = Job.objects.update_or_create(
                        user=request.user,
                        source_url=listing.url,
                        defaults={
                            'title': listing.title,
                            'company_name': listing.company,
                            'location': listing.location,
                            'description': listing.description or '',
                            'salary_min': listing.salary_min,
                            'salary_max': listing.salary_max,
                            'remote_type': listing.remote_type,
                            'source_platform': 'google_jobs',
                            'status': 'discovered',
                        }
                    )
                    if created:
                        jobs_found += 1
                    
                    jobs_data.append({
                        'id': str(job.id),
                        'title': listing.title,
                        'company': listing.company,
                        'location': listing.location,
                        'url': listing.url,
                        'remote_type': listing.remote_type,
                        'requirements': listing.requirements[:5] if listing.requirements else [],
                        'benefits': listing.benefits[:5] if listing.benefits else [],
                    })
                except Exception as e:
                    errors.append(f"Failed to save job {listing.title}: {str(e)}")
                    
        except ImportError as e:
            errors.append(f"Scraper module not available: {str(e)}")
        except Exception as e:
            errors.append(f"SerpAPI scraping failed: {str(e)}")
        
        return Response({
            'success': True,
            'jobs_found': jobs_found,
            'jobs': jobs_data,
            'search_term': search_term,
            'location': location,
            'source': 'serpapi',
            'errors': errors if errors else None,
        })
    
    @action(detail=False, methods=['post'])
    def scrape_adzuna(self, request):
        """Scrape jobs using Adzuna API."""
        search_term = request.data.get('search_term', '')
        location = request.data.get('location', 'United States')
        results_wanted = request.data.get('results_wanted', 25)
        
        if not search_term:
            return Response(
                {'error': 'search_term is required'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        jobs_found = 0
        jobs_data = []
        errors = []
        
        try:
            from .job_scraper import APIJobScraper, JobScraperConfig
            
            # Get Adzuna API key from settings
            adzuna_api_key = getattr(settings, 'ADZUNA_API_KEY', '')
            
            if not adzuna_api_key:
                return Response(
                    {'error': 'Adzuna API key not configured'},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            config = JobScraperConfig(
                use_jobspy=False,
                api_providers={'adzuna': adzuna_api_key},
                default_provider='adzuna',
                max_results=results_wanted,
            )
            
            scraper = APIJobScraper(config)
            job_listings = scraper.scrape_jobs(
                search_term=search_term,
                location=location,
                api_provider='adzuna',
                results_wanted=results_wanted
            )
            
            # Save jobs to database and collect data
            for listing in job_listings:
                try:
                    job, created = Job.objects.update_or_create(
                        user=request.user,
                        source_url=listing.url or f"adzuna://{search_term}/{listing.company}",
                        defaults={
                            'title': listing.title,
                            'company_name': listing.company,
                            'location': listing.location,
                            'description': listing.description or '',
                            'salary_min': listing.salary_min,
                            'salary_max': listing.salary_max,
                            'remote_type': listing.remote_type or 'unknown',
                            'source_platform': 'adzuna',
                            'status': 'discovered',
                        }
                    )
                    if created:
                        jobs_found += 1
                    
                    jobs_data.append({
                        'id': str(job.id),
                        'title': listing.title,
                        'company': listing.company,
                        'location': listing.location,
                        'url': listing.url,
                        'salary_min': listing.salary_min,
                        'salary_max': listing.salary_max,
                    })
                except Exception as e:
                    errors.append(f"Failed to save job {listing.title}: {str(e)}")
                    
        except ImportError as e:
            errors.append(f"Scraper module not available: {str(e)}")
        except Exception as e:
            errors.append(f"Adzuna scraping failed: {str(e)}")
        
        return Response({
            'success': True,
            'jobs_found': jobs_found,
            'jobs': jobs_data,
            'search_term': search_term,
            'location': location,
            'source': 'adzuna',
            'errors': errors if errors else None,
        })
    
    @action(detail=False, methods=['post'])
    def refresh_recommendations(self, request):
        """Force refresh job recommendations from Adzuna."""
        keywords = request.data.get('keywords', ['software engineer', 'AI engineer'])
        location = request.data.get('location', 'United States')
        
        if isinstance(keywords, str):
            keywords = [keywords]
        
        all_new_ids = []
        errors = []
        
        for keyword in keywords[:5]:  # Limit to 5 keywords
            try:
                new_ids = self._scrape_for_recommendations(
                    request.user, 
                    keyword, 
                    location, 
                    max_results=10
                )
                all_new_ids.extend(new_ids)
            except Exception as e:
                errors.append(f"Failed to scrape '{keyword}': {str(e)}")
        
        # Get the jobs
        jobs = []
        if all_new_ids:
            jobs_qs = Job.objects.filter(user=request.user, id__in=all_new_ids).order_by('-discovered_at')[:20]
            serializer = JobListSerializer(jobs_qs, many=True)
            jobs = list(serializer.data)
        
        return Response({
            'success': True,
            'jobs_found': len(all_new_ids),
            'jobs': jobs,
            'keywords': keywords,
            'location': location,
            'errors': errors if errors else None,
        })

    @action(detail=False, methods=['post'])
    def one_click_apply(self, request):
        """Apply to multiple jobs with one click."""
        import uuid as uuid_module
        
        job_ids = request.data.get('job_ids', [])
        apply_all_discovered = request.data.get('apply_all_discovered', False)
        
        if not job_ids and not apply_all_discovered:
            return Response(
                {'error': 'Provide job_ids or set apply_all_discovered=true'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        results = {
            'queued': [],
            'skipped': [],
            'errors': []
        }
        
        # Get jobs to apply to
        if apply_all_discovered:
            jobs = Job.objects.filter(
                user=request.user,
                status='discovered'
            ).order_by('-ats_score')[:50]  # Max 50 at a time
            found_job_ids = set(str(j.id) for j in jobs)
            missing_ids = set()
        else:
            # Validate UUIDs and filter invalid ones
            valid_job_ids = []
            for job_id in job_ids:
                try:
                    uuid_module.UUID(str(job_id))
                    valid_job_ids.append(job_id)
                except (ValueError, AttributeError):
                    results['skipped'].append({
                        'id': str(job_id),
                        'title': 'Unknown',
                        'reason': 'Invalid job ID format'
                    })
            
            if valid_job_ids:
                jobs = Job.objects.filter(
                    user=request.user,
                    id__in=valid_job_ids
                )
                found_job_ids = set(str(j.id) for j in jobs)
                missing_ids = set(valid_job_ids) - found_job_ids
            else:
                jobs = []
                found_job_ids = set()
                missing_ids = set()
        
        # Add missing job IDs as skipped
        for missing_id in missing_ids:
            results['skipped'].append({
                'id': str(missing_id),
                'title': 'Unknown',
                'reason': 'Job not found'
            })
        
        for job in jobs:
            try:
                if job.status in ['applied', 'interviewing', 'offer', 'rejected']:
                    results['skipped'].append({
                        'id': str(job.id),
                        'title': job.title,
                        'reason': f'Already {job.status}'
                    })
                    continue
                
                # Queue for automation
                job.status = 'applying'
                job.save()
                
                results['queued'].append({
                    'id': str(job.id),
                    'title': job.title,
                    'company': job.company_name,
                    'url': job.source_url
                })
            except Exception as e:
                results['errors'].append({
                    'id': str(job.id) if job else None,
                    'error': str(e)
                })
        
        return Response({
            'success': True,
            'total_queued': len(results['queued']),
            'total_skipped': len(results['skipped']),
            'results': results
        })
    
    @action(detail=False, methods=['post'])
    def pilot_mode(self, request):
        """Enable/disable pilot mode for automated job applications."""
        enabled = request.data.get('enabled', True)
        search_keywords = request.data.get('search_keywords', [])
        locations = request.data.get('locations', [])
        max_daily_applications = request.data.get('max_daily_applications', 50)
        auto_apply_threshold = request.data.get('auto_apply_threshold', 85)
        filters = request.data.get('filters', {})
        
        # Store pilot mode settings (could be in user preferences or session)
        pilot_settings = {
            'enabled': enabled,
            'search_keywords': search_keywords,
            'locations': locations,
            'max_daily_applications': max_daily_applications,
            'auto_apply_threshold': auto_apply_threshold,
            'filters': filters,
            'started_at': timezone.now().isoformat() if enabled else None
        }
        
        # In production, this would trigger background tasks
        message = 'Pilot mode enabled' if enabled else 'Pilot mode disabled'
        
        if enabled and search_keywords:
            # Trigger initial job search
            try:
                from .job_scraper import UnifiedJobScraper, JobScraperConfig
                
                serp_api_key = getattr(settings, 'SERP_API_KEY', '')
                config = JobScraperConfig(
                    use_jobspy=True,
                    api_providers={'serpapi': serp_api_key} if serp_api_key else {},
                    max_results=100
                )
                
                scraper = UnifiedJobScraper(config)
                total_jobs = 0
                
                for keyword in search_keywords[:3]:  # Limit to 3 keywords initially
                    for location in (locations or ['Remote'])[:2]:  # Limit locations
                        result = scraper.search_jobs(
                            search_term=keyword,
                            location=location,
                            results_wanted=25
                        )
                        total_jobs += len(result.get('jobs', []))
                
                pilot_settings['initial_jobs_found'] = total_jobs
            except Exception as e:
                pilot_settings['search_error'] = str(e)
        
        return Response({
            'success': True,
            'message': message,
            'pilot_settings': pilot_settings
        })
    
    @action(detail=False, methods=['get'])
    def scraper_providers(self, request):
        """Get available job scraper providers and their status."""
        from .job_scraper import APIJobScraper
        
        providers = {
            'serpapi': {
                'name': 'SerpAPI (Google Jobs)',
                'configured': bool(getattr(settings, 'SERP_API_KEY', '')),
                'description': 'Search Google Jobs listings via SerpAPI',
            },
            'rapidapi': {
                'name': 'RapidAPI',
                'configured': bool(getattr(settings, 'RAPIDAPI_KEY', '')),
                'description': 'Access multiple job boards via RapidAPI',
            },
            'adzuna': {
                'name': 'Adzuna',
                'configured': bool(getattr(settings, 'ADZUNA_API_KEY', '')),
                'description': 'Search jobs on Adzuna job board',
            },
            'jobspy': {
                'name': 'JobSpy (Multi-platform)',
                'configured': True,  # No API key required
                'description': 'Scrape LinkedIn, Indeed, Glassdoor, ZipRecruiter',
                'platforms': ['linkedin', 'indeed', 'glassdoor', 'zip_recruiter']
            }
        }
        
        return Response({
            'providers': providers,
            'default_provider': getattr(settings, 'JOB_SCRAPER_CONFIG', {}).get('default_provider', 'serpapi'),
        })


class SavedSearchViewSet(viewsets.ModelViewSet):
    """CRUD for saved searches."""
    
    serializer_class = SavedSearchSerializer
    
    def get_queryset(self):
        return SavedSearch.objects.filter(user=self.request.user)
    
    @action(detail=True, methods=['post'])
    def run(self, request, pk=None):
        """Execute a saved search."""
        search = self.get_object()
        # This would trigger the job discovery task
        # For now, return a placeholder
        search.last_run = timezone.now()
        search.save()
        
        return Response({
            'message': 'Search executed',
            'search_id': str(search.id),
            'last_run': search.last_run
        })
