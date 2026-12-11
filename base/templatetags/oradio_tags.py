"""
Author: Francois Oratile Kgatlhanye
Date: 2026-12-10
Description: Template filters for WhatsApp-style timestamps.
"""

from django import template
from django.utils import timezone
from django.utils.html import format_html

register = template.Library()


@register.filter
def clock(value):
    """14:05 — time of day in the active time zone."""
    if not value:
        return ''
    return timezone.localtime(value).strftime('%H:%M')


@register.filter
def chat_day(value):
    """Today / Yesterday / Monday / 03 March 2026 (date-separator label)."""
    if not value:
        return ''
    day = timezone.localtime(value).date()
    delta = (timezone.localdate() - day).days
    if delta == 0:
        return 'Today'
    if delta == 1:
        return 'Yesterday'
    if 1 < delta < 7:
        return day.strftime('%A')
    return day.strftime('%d %B %Y')


@register.filter
def chat_stamp(value):
    """Chat-list stamp: time if today, 'Yesterday', weekday this week, else dd/mm/yyyy."""
    if not value:
        return ''
    local = timezone.localtime(value)
    delta = (timezone.localdate() - local.date()).days
    if delta == 0:
        return local.strftime('%H:%M')
    if delta == 1:
        return 'Yesterday'
    if 1 < delta < 7:
        return local.strftime('%A')
    return local.strftime('%d/%m/%Y')


@register.filter
def last_seen_text(user):
    if user.is_online:
        return 'online'
    if not user.last_seen:
        return 'offline'
    day = chat_day(user.last_seen)
    if day in ('Today', 'Yesterday'):
        day = day.lower()
    return f'last seen {day} at {clock(user.last_seen)}'


@register.simple_tag
def icon(name, css=''):
    """{% icon 'chat' %} -> inline <svg> using the sprite in includes/icons.html."""
    return format_html(
        '<svg class="i {}" aria-hidden="true"><use href="#i-{}"/></svg>', css, name
    )
