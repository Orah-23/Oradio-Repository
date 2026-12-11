"""
Author: Francois Oratile Kgatlhanye
Date: 2026-12-10
Description: Template context available on every page (navbar unread badge).
"""

from .models import Message


def unread(request):
    user = getattr(request, 'user', None)
    if user is not None and user.is_authenticated:
        return {'unread_count': Message.objects.filter(recipient=user, is_read=False).count()}
    return {'unread_count': 0}
