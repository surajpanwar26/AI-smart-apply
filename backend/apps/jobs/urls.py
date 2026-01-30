"""
URL patterns for Jobs app.
"""

from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import CompanyViewSet, JobViewSet, SavedSearchViewSet

router = DefaultRouter()
router.register(r'companies', CompanyViewSet, basename='company')
router.register(r'', JobViewSet, basename='job')  # Register at root level since we're already at /api/v1/jobs/
router.register(r'searches', SavedSearchViewSet, basename='saved-search')

urlpatterns = [
    # Explicit paths for custom actions (these take priority)
    path('scrape/', JobViewSet.as_view({'post': 'scrape'}), name='job-scrape'),
    path('scrape_serpapi/', JobViewSet.as_view({'post': 'scrape_serpapi'}), name='job-scrape-serpapi'),
    path('scrape_adzuna/', JobViewSet.as_view({'post': 'scrape_adzuna'}), name='job-scrape-adzuna'),
    path('one_click_apply/', JobViewSet.as_view({'post': 'one_click_apply'}), name='job-one-click-apply'),
    path('pilot_mode/', JobViewSet.as_view({'post': 'pilot_mode'}), name='job-pilot-mode'),
    path('stats/', JobViewSet.as_view({'get': 'stats'}), name='job-stats'),
    path('scraper_providers/', JobViewSet.as_view({'get': 'scraper_providers'}), name='job-scraper-providers'),
    path('dashboard/context/', JobViewSet.as_view({'get': 'dashboard_context'}), name='job-dashboard-context'),
    path('refresh_recommendations/', JobViewSet.as_view({'post': 'refresh_recommendations'}), name='job-refresh-recommendations'),
    
    # Router URLs
    path('', include(router.urls)),
]
