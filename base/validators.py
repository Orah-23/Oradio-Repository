"""
Author: Francois Oratile Kgatlhanye
Date: 2026-12-10
Description: Upload validators for Oradio (voice recordings).
"""

import os

from django.conf import settings
from django.core.exceptions import ValidationError

AUDIO_EXTENSIONS = {'.webm', '.wav', '.mp3', '.ogg', '.oga', '.opus', '.m4a', '.mp4', '.aac'}
# Browsers label audio-only webm/mp4 recordings as "video/*", so allow those too.
AUDIO_CONTENT_TYPES = ('audio/', 'video/webm', 'video/mp4', 'application/octet-stream')


def validate_audio_file(upload):
    """Reject anything that is not a reasonably sized audio recording."""
    ext = os.path.splitext(upload.name)[1].lower()
    if ext not in AUDIO_EXTENSIONS:
        raise ValidationError('Unsupported audio format.')

    content_type = getattr(upload, 'content_type', '') or ''
    if content_type and not content_type.startswith(AUDIO_CONTENT_TYPES):
        raise ValidationError('That file is not an audio recording.')

    limit = settings.MAX_AUDIO_UPLOAD_MB * 1024 * 1024
    if upload.size > limit:
        raise ValidationError(f'Recording is too large (max {settings.MAX_AUDIO_UPLOAD_MB} MB).')
