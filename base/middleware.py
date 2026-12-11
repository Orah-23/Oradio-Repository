"""
Author: Francois Oratile Kgatlhanye
Date: 2026-06-04
Description: Middleware for Oradio website.
"""

from datetime import timedelta

from django.contrib.auth import get_user_model
from django.utils import timezone

# Only touch the database when the stored value is at least this old.
UPDATE_INTERVAL = timedelta(seconds=60)


class LastSeenMiddleware:
    """Keeps User.last_seen fresh for the online-presence dot.

    Must be placed AFTER AuthenticationMiddleware (see settings.MIDDLEWARE).
    Writes are throttled so a page full of requests is not a page full of UPDATEs.
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        user = getattr(request, 'user', None)
        if user is not None and user.is_authenticated:
            now = timezone.now()
            if user.last_seen is None or now - user.last_seen >= UPDATE_INTERVAL:
                get_user_model().objects.filter(pk=user.pk).update(last_seen=now)
                user.last_seen = now
        return self.get_response(request)
