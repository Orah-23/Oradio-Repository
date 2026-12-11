"""
Author: Francois Oratile Kgatlhanye
Date: 2026-06-04
Description: Serializer for Oradio website.
"""

from rest_framework.serializers import ModelSerializer, ReadOnlyField

from base.models import Post


class PostSerializer(ModelSerializer):
    host_username = ReadOnlyField(source='host.username')

    class Meta:
        model = Post
        fields = ['id', 'host', 'host_username', 'caption', 'body', 'users_reacted', 'created', 'updated']
