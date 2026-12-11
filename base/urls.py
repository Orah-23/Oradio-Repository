"""
Author: Francois Oratile Kgatlhanye
Date: 2026-06-04
Description: URLs for Oradio website.
"""

from django.urls import path

from . import views

urlpatterns = [
    # Auth
    path('login/', views.loginUser, name='login'),
    path('logout/', views.logoutUser, name='logout'),
    path('register/', views.registerUser, name='register'),
    path('update-user/', views.updateUser, name='update-user'),

    # Feed
    path('', views.home, name='home'),
    path('post/<int:pk>/', views.post, name='post'),
    path('profile/<int:pk>/', views.userProfile, name='user-profile'),
    path('create-post/', views.createPost, name='create-post'),
    path('update-post/<int:pk>/', views.updatePost, name='update-post'),
    path('delete-post/<int:pk>/', views.deletePost, name='delete-post'),
    path('reply-comment/<int:pk>/', views.replyComment, name='reply-comment'),
    path('delete-comment/<int:pk>/', views.deleteComment, name='delete-comment'),

    # Social (POST-only toggles)
    path('follow-user/<int:pk>/', views.followUser, name='follow-user'),
    path('react/<int:pk>/', views.react, name='react'),

    # Messenger
    path('chats/', views.inbox, name='inbox'),
    path('chats/new/', views.newChat, name='new-chat'),
    path('chats/<int:pk>/', views.conversation, name='conversation'),
    path('chats/<int:pk>/send/', views.conversationSend, name='conversation-send'),
    path('chats/<int:pk>/poll/', views.conversationPoll, name='conversation-poll'),
]
