"""
Author: Francois Oratile Kgatlhanye
Date: 2026-06-04
Description: Forms for Oradio website.
"""

import uuid
from io import BytesIO

from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.core.files.base import ContentFile
from PIL import Image, ImageOps

from .models import Post, User


class MyUserCreationForm(UserCreationForm):
    class Meta:
        model = User
        fields = ['first_name', 'last_name', 'username', 'email', 'password1', 'password2']

    def clean_username(self):
        return self.cleaned_data['username'].strip().lower()

    def clean_email(self):
        email = self.cleaned_data['email'].strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError('An account with this email already exists.')
        return email

    def clean_first_name(self):
        return self.cleaned_data['first_name'].strip().capitalize()

    def clean_last_name(self):
        return self.cleaned_data['last_name'].strip().capitalize()


class PostForm(forms.ModelForm):
    """Editing a post only changes its caption; the recording stays as posted."""

    class Meta:
        model = Post
        fields = ['caption']
        widgets = {'caption': forms.Textarea(attrs={'rows': 3, 'placeholder': "What's this about?"})}


class UserForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ['avatar', 'first_name', 'last_name', 'username', 'email', 'bio']
        widgets = {
            'bio': forms.Textarea(attrs={'rows': 3}),
            'avatar': forms.FileInput(attrs={'accept': 'image/*'}),
        }

    def clean_avatar(self):
        """Phone photos are huge and often rotated via EXIF: fix, shrink, re-encode as JPEG."""
        avatar = self.cleaned_data.get('avatar')
        if not avatar or not hasattr(avatar, 'seek'):
            return avatar                       # nothing uploaded / unchanged
        try:
            avatar.seek(0)
            img = Image.open(avatar)
            img = ImageOps.exif_transpose(img)
            img.thumbnail((800, 800))
            if img.mode != 'RGB':
                img = img.convert('RGB')
            buf = BytesIO()
            img.save(buf, 'JPEG', quality=88, optimize=True)
        except Exception:
            raise forms.ValidationError('We could not read that picture. Please choose a JPG or PNG image.')
        return ContentFile(buf.getvalue(), name=f'{uuid.uuid4().hex}.jpg')

    def clean_username(self):
        username = self.cleaned_data['username'].strip().lower()
        if User.objects.filter(username__iexact=username).exclude(pk=self.instance.pk).exists():
            raise forms.ValidationError('That username is taken.')
        return username

    def clean_email(self):
        email = self.cleaned_data['email'].strip().lower()
        if User.objects.filter(email__iexact=email).exclude(pk=self.instance.pk).exists():
            raise forms.ValidationError('That email is already in use.')
        return email
