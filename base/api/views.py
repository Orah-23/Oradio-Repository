"""
Author: Francois Oratile Kgatlhanye
Date: 2026-06-04
Description: API for Oradio website.
"""

from django.shortcuts import get_object_or_404
from rest_framework.decorators import api_view
from rest_framework.response import Response

from base.models import Post

from .serializers import PostSerializer


@api_view(['GET'])
def getRoutes(request):
    return Response(['GET /api/', 'GET /api/posts/', 'GET /api/posts/:id/'])


@api_view(['GET'])
def getPosts(request):
    posts = Post.objects.select_related('host').prefetch_related('users_reacted')[:100]
    return Response(PostSerializer(posts, many=True, context={'request': request}).data)


@api_view(['GET'])
def getPost(request, pk):
    post = get_object_or_404(Post.objects.select_related('host'), pk=pk)
    return Response(PostSerializer(post, context={'request': request}).data)
