"""
Author: Francois Oratile Kgatlhanye
Date: 2026-12-10
Description: Smoke + behaviour tests for Oradio. Run with:  python manage.py test
"""

import shutil
import tempfile

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from .models import Comment, Message, Post, User

TMP_MEDIA = tempfile.mkdtemp()
AJAX = {'HTTP_X_REQUESTED_WITH': 'XMLHttpRequest'}


def audio(name='voice.webm'):
    return SimpleUploadedFile(name, b'\x1aE\xdf\xa3fake-audio', content_type='audio/webm')


@override_settings(MEDIA_ROOT=TMP_MEDIA)
class OradioTests(TestCase):
    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(TMP_MEDIA, ignore_errors=True)
        super().tearDownClass()

    def setUp(self):
        self.ann = User.objects.create_user('ann', 'ann@x.io', 'pw-12345-ok', first_name='Ann')
        self.bob = User.objects.create_user('bob', 'bob@x.io', 'pw-12345-ok')
        self.post = Post.objects.create(host=self.ann, caption='hello', body=audio())

    # ── pages render ─────────────────────────────────────────
    def test_public_pages(self):
        for name, args in [('home', []), ('login', []), ('register', []),
                           ('post', [self.post.pk]), ('user-profile', [self.ann.pk])]:
            self.assertEqual(self.client.get(reverse(name, args=args)).status_code, 200, name)

    def test_private_pages(self):
        self.client.force_login(self.ann)
        Message.objects.create(sender=self.bob, recipient=self.ann, body='hi')
        for name, args in [('home', []), ('inbox', []), ('new-chat', []), ('create-post', []),
                           ('update-user', []), ('conversation', [self.bob.pk]),
                           ('update-post', [self.post.pk]), ('delete-post', [self.post.pk]),
                           ('user-profile', [self.bob.pk])]:
            self.assertEqual(self.client.get(reverse(name, args=args)).status_code, 200, name)

    def test_login_required(self):
        r = self.client.get(reverse('inbox'))
        self.assertEqual(r.status_code, 302)
        self.assertIn('/login/', r.url)

    # ── auth ─────────────────────────────────────────────────
    def test_register_and_login(self):
        r = self.client.post(reverse('register'), {
            'first_name': 'cy', 'last_name': 'doe', 'username': 'Cy', 'email': 'CY@x.io',
            'password1': 'Str0ng-pass-99', 'password2': 'Str0ng-pass-99'})
        self.assertRedirects(r, reverse('home'))
        cy = User.objects.get(username='cy')
        self.assertEqual((cy.first_name, cy.email), ('Cy', 'cy@x.io'))

    def test_logout_is_post_only(self):
        self.client.force_login(self.ann)
        self.assertEqual(self.client.get(reverse('logout')).status_code, 405)
        self.client.post(reverse('logout'))
        self.assertEqual(self.client.get(reverse('inbox')).status_code, 302)

    # ── posts / comments ─────────────────────────────────────
    def test_create_post_ajax(self):
        self.client.force_login(self.ann)
        r = self.client.post(reverse('create-post'), {'caption': 'yo', 'media': audio()}, **AJAX)
        self.assertEqual(r.status_code, 200)
        self.assertTrue(r.json()['ok'])
        self.assertTrue(Post.objects.filter(caption='yo').exists())

    def test_rejects_non_audio_upload(self):
        self.client.force_login(self.ann)
        bad = SimpleUploadedFile('x.exe', b'MZ', content_type='application/octet-stream')
        r = self.client.post(reverse('create-post'), {'media': bad}, **AJAX)
        self.assertEqual(r.status_code, 400)
        self.assertFalse(r.json()['ok'])

    def test_comment_and_reply(self):
        self.client.force_login(self.bob)
        self.client.post(reverse('post', args=[self.post.pk]), {'media': audio()}, **AJAX)
        c = Comment.objects.get()
        self.client.post(reverse('reply-comment', args=[c.pk]), {'media': audio()}, **AJAX)
        self.assertEqual(c.replies.count(), 1)
        self.assertEqual(self.client.get(reverse('post', args=[self.post.pk])).status_code, 200)

    def test_only_owner_can_edit_or_delete(self):
        self.client.force_login(self.bob)
        self.assertEqual(self.client.get(reverse('update-post', args=[self.post.pk])).status_code, 403)
        self.assertEqual(self.client.post(reverse('delete-post', args=[self.post.pk])).status_code, 403)
        self.assertTrue(Post.objects.filter(pk=self.post.pk).exists())

    def test_react_and_follow_toggle(self):
        self.client.force_login(self.bob)
        r = self.client.post(reverse('react', args=[self.post.pk]), **AJAX).json()
        self.assertEqual((r['reacted'], r['count']), (True, 1))
        r = self.client.post(reverse('react', args=[self.post.pk]), **AJAX).json()
        self.assertEqual((r['reacted'], r['count']), (False, 0))
        r = self.client.post(reverse('follow-user', args=[self.ann.pk]), **AJAX).json()
        self.assertTrue(r['following'])
        self.assertIn(self.bob, self.ann.followers.all())
        self.assertEqual(self.client.get(reverse('home') + '?tab=following').status_code, 200)
        self.assertEqual(self.client.get(reverse('react', args=[self.post.pk])).status_code, 405)

    # ── presence ─────────────────────────────────────────────
    def test_is_online_window(self):
        self.ann.last_seen = timezone.now() - timezone.timedelta(hours=2)
        self.assertFalse(self.ann.is_online)  # old bug: .seconds ignored whole days/hours
        self.ann.last_seen = timezone.now()
        self.assertTrue(self.ann.is_online)

    # ── chat ─────────────────────────────────────────────────
    def test_chat_send_poll_and_read_receipts(self):
        self.client.force_login(self.ann)
        r = self.client.post(reverse('conversation-send', args=[self.bob.pk]), {'body': ' hey '}, **AJAX).json()
        self.assertTrue(r['ok'])
        self.assertIn('hey', r['html'])
        msg = Message.objects.get()
        self.assertEqual((msg.body, msg.is_read), ('hey', False))

        self.client.force_login(self.bob)   # bob opens the chat -> marks as read
        page = self.client.get(reverse('conversation', args=[self.ann.pk]))
        self.assertContains(page, 'hey')
        self.assertTrue(Message.objects.get().is_read)

        self.client.force_login(self.ann)
        data = self.client.get(reverse('conversation-poll', args=[self.bob.pk]),
                               {'after': msg.pk, 'pending': str(msg.pk)}).json()
        self.assertEqual(data['read_ids'], [msg.pk])

    def test_voice_note_message_and_empty_rejected(self):
        self.client.force_login(self.ann)
        url = reverse('conversation-send', args=[self.bob.pk])
        self.assertEqual(self.client.post(url, {'body': '  '}, **AJAX).status_code, 400)
        r = self.client.post(url, {'audio': audio()}, **AJAX)
        self.assertEqual(r.status_code, 200)
        self.assertTrue(Message.objects.get().audio)

    def test_conversation_summaries_unread(self):
        Message.objects.create(sender=self.bob, recipient=self.ann, body='one')
        Message.objects.create(sender=self.bob, recipient=self.ann, body='two')
        self.client.force_login(self.ann)
        page = self.client.get(reverse('inbox'))
        self.assertContains(page, 'unread-pill')

    # ── API ──────────────────────────────────────────────────
    def test_api(self):
        self.assertEqual(self.client.get('/api/posts/').status_code, 200)
        self.assertEqual(self.client.get(f'/api/posts/{self.post.pk}/').status_code, 200)
        self.assertEqual(self.client.get('/api/posts/9999/').status_code, 404)
