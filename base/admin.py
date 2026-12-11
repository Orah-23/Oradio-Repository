"""
Author: Francois Oratile Kgatlhanye
Date: 2026-06-04
Description: Admin register for Oradio website.
"""

from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import Comment, Message, Post, User


@admin.register(User)
class OradioUserAdmin(UserAdmin):
    fieldsets = UserAdmin.fieldsets + (('Profile', {'fields': ('avatar', 'bio', 'last_seen')}),)
    list_display = ('username', 'email', 'first_name', 'last_name', 'last_seen', 'is_staff')


@admin.register(Post)
class PostAdmin(admin.ModelAdmin):
    list_display = ('id', 'host', 'caption', 'created')
    search_fields = ('caption', 'host__username')


@admin.register(Comment)
class CommentAdmin(admin.ModelAdmin):
    list_display = ('id', 'user', 'post', 'parent', 'created')


@admin.register(Message)
class MessageAdmin(admin.ModelAdmin):
    list_display = ('id', 'sender', 'recipient', 'is_read', 'created')
    list_filter = ('is_read',)
