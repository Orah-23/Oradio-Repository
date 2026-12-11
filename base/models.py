"""
Author: Francois Oratile Kgatlhanye
Date: 2026-06-04
Description: Models for Oradio website.
"""

from django.contrib.auth.models import AbstractUser
from django.core.exceptions import ValidationError
from django.db import models
from django.templatetags.static import static
from django.urls import reverse
from django.utils import timezone

from .validators import validate_audio_file

ONLINE_WINDOW_SECONDS = 300  # 5 minutes


class User(AbstractUser):
    email = models.EmailField(unique=True)
    bio = models.TextField(blank=True)
    last_seen = models.DateTimeField(null=True, blank=True)
    avatar = models.ImageField(upload_to='avatars/', blank=True)

    # A.followers contains every user that follows A; B.following is the reverse.
    followers = models.ManyToManyField(
        'self',
        symmetrical=False,
        related_name='following',
        blank=True,
    )

    @property
    def avatar_url(self):
        """Uploaded avatar, or the bundled default (no more broken <img> tags)."""
        if self.avatar:
            return self.avatar.url
        return static('img/avatar.svg')

    @property
    def display_name(self):
        return self.get_full_name().strip() or self.username

    @property
    def is_online(self):
        if not self.last_seen:
            return False
        return (timezone.now() - self.last_seen).total_seconds() < ONLINE_WINDOW_SECONDS

    def total_followers(self):
        return self.followers.count()

    def total_following(self):
        return self.following.count()

    def __str__(self):
        return self.username


class Post(models.Model):
    host = models.ForeignKey(User, on_delete=models.CASCADE)
    caption = models.TextField(blank=True)
    body = models.FileField(upload_to='posts/', validators=[validate_audio_file])
    users_reacted = models.ManyToManyField(User, related_name='reactors', blank=True)
    updated = models.DateTimeField(auto_now=True)
    created = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created']

    def get_absolute_url(self):
        return reverse('post', kwargs={'pk': self.pk})

    def __str__(self):
        return f'{self.host.username}: {self.caption[:40] or "voice post"}'


class Comment(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    post = models.ForeignKey(Post, on_delete=models.CASCADE)
    body = models.FileField(upload_to='comments/', validators=[validate_audio_file])
    parent = models.ForeignKey(
        'self', null=True, blank=True, on_delete=models.CASCADE, related_name='replies'
    )
    updated = models.DateTimeField(auto_now=True)
    created = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['created']

    def __str__(self):
        return f'{self.user.username} - {self.created:%Y-%m-%d %H:%M}'


class Message(models.Model):
    """A chat message: text, a voice note, or both."""

    sender = models.ForeignKey(User, on_delete=models.CASCADE, related_name='sent_messages')
    recipient = models.ForeignKey(User, on_delete=models.CASCADE, related_name='received_messages')
    body = models.TextField(blank=True)
    audio = models.FileField(upload_to='messages/', blank=True, validators=[validate_audio_file])
    created = models.DateTimeField(auto_now_add=True)
    is_read = models.BooleanField(default=False)

    class Meta:
        ordering = ['created']
        indexes = [
            models.Index(fields=['recipient', 'is_read']),
            models.Index(fields=['sender', 'recipient', 'created']),
        ]

    def clean(self):
        if not self.body.strip() and not self.audio:
            raise ValidationError('A message needs text or a voice note.')

    @property
    def preview(self):
        return self.body.strip() or 'Voice message'

    def __str__(self):
        return f'{self.sender} → {self.recipient}: {self.preview[:30]}'
