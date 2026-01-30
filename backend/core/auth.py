"""
Custom authentication for Electron desktop app.
Allows local requests from the desktop app to bypass authentication.
"""

from django.contrib.auth import get_user_model
from rest_framework.authentication import BaseAuthentication
from rest_framework.permissions import BasePermission


User = get_user_model()


class ElectronAppAuthentication(BaseAuthentication):
    """
    Authenticate requests from Electron desktop app.
    Creates or retrieves a local desktop user for the machine.
    """

    def authenticate(self, request):
        # Check for Electron app header or local request
        is_electron = request.META.get('HTTP_X_ELECTRON_APP') == 'true'
        is_local = request.META.get('REMOTE_ADDR') in ('127.0.0.1', 'localhost', '::1')
        
        # Also check for the ELECTRON_APP environment variable set by the backend
        import os
        electron_env = os.environ.get('ELECTRON_APP') == 'true'
        
        if is_electron or (is_local and electron_env):
            # Get or create the desktop user
            user, _ = User.objects.get_or_create(
                username='desktop_user',
                defaults={
                    'email': 'desktop@local.app',
                    'first_name': 'Desktop',
                    'last_name': 'User',
                    'is_active': True,
                }
            )
            return (user, None)
        
        # For local development, also allow unauthenticated local requests
        if is_local:
            user, _ = User.objects.get_or_create(
                username='local_user',
                defaults={
                    'email': 'local@localhost',
                    'first_name': 'Local',
                    'last_name': 'User',
                    'is_active': True,
                }
            )
            return (user, None)
        
        return None


class AllowLocalAccess(BasePermission):
    """
    Allow access from local requests (desktop app or development).
    """
    
    def has_permission(self, request, view):
        is_local = request.META.get('REMOTE_ADDR') in ('127.0.0.1', 'localhost', '::1')
        return is_local or request.user.is_authenticated
