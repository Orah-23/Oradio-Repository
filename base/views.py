"""
Author: Francois Oratile Kgatlhanye
Date: 2026-06-04
Description: Views for Oradio website.
"""

from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied, ValidationError
from django.core.paginator import Paginator
from django.db.models import Count, Exists, OuterRef, Prefetch, Q, Subquery, Value, BooleanField
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.template.loader import render_to_string
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from .forms import MyUserCreationForm, PostForm, UserForm
from .models import Comment, Message, Post, User
from .templatetags.oradio_tags import last_seen_text

PAGE_SIZE = 15
THREAD_LIMIT = 200


# ── Helpers ─────────────────────────────────────────────────────

def is_ajax(request):
    return request.headers.get('x-requested-with') == 'XMLHttpRequest'


def redirect_back(request, fallback='home'):
    """Go back to where the user came from (only to our own host)."""
    target = request.POST.get('next') or request.META.get('HTTP_REFERER')
    if target and url_has_allowed_host_and_scheme(target, {request.get_host()}):
        return redirect(target)
    return redirect(fallback)


def fail(request, text, status=400, fallback='home'):
    """Report an error as JSON for fetch() callers, or as a flash message."""
    if is_ajax(request):
        return JsonResponse({'ok': False, 'error': text}, status=status)
    messages.error(request, text)
    return redirect_back(request, fallback)


def done(request, url, **extra):
    if is_ajax(request):
        return JsonResponse({'ok': True, 'redirect': url, **extra})
    return redirect(url)


def error_text(exc):
    return ' '.join(exc.messages) if isinstance(exc, ValidationError) else str(exc)


def feed_queryset(user):
    """Posts with reaction/comment counts and 'reacted by me' pre-computed (no N+1)."""
    qs = Post.objects.select_related('host').annotate(
        reaction_count=Count('users_reacted', distinct=True),
        comment_count=Count('comment', distinct=True),
    ).order_by('-created')
    if user.is_authenticated:
        mine = Post.users_reacted.through.objects.filter(post_id=OuterRef('pk'), user_id=user.pk)
        return qs.annotate(reacted=Exists(mine))
    return qs.annotate(reacted=Value(False, output_field=BooleanField()))


def following_ids(user):
    if user.is_authenticated:
        return set(user.following.values_list('id', flat=True))
    return set()


def conversation_summaries(user):
    """One row per chat partner: last message + unread count, newest first (3 queries)."""
    thread = Message.objects.filter(
        Q(sender=OuterRef('pk'), recipient=user) | Q(sender=user, recipient=OuterRef('pk'))
    ).order_by('-created')
    partners = (
        User.objects.exclude(pk=user.pk)
        .annotate(
            last_msg_id=Subquery(thread.values('pk')[:1]),
            unread=Count(
                'sent_messages',
                filter=Q(sent_messages__recipient=user, sent_messages__is_read=False),
            ),
        )
        .filter(last_msg_id__isnull=False)
    )
    last = Message.objects.in_bulk([p.last_msg_id for p in partners])
    rows = [{'user': p, 'last_msg': last[p.last_msg_id], 'unread': p.unread} for p in partners]
    rows.sort(key=lambda r: r['last_msg'].created, reverse=True)
    return rows


def thread_between(user, other):
    return Message.objects.filter(
        Q(sender=user, recipient=other) | Q(sender=other, recipient=user)
    )


def render_messages(request, msgs, previous=None):
    """Render message bubbles, flagging where a new date separator is needed."""
    msgs = list(msgs)
    last = previous
    for m in msgs:
        m.show_date = last is None or timezone.localdate(m.created) != timezone.localdate(last.created)
        last = m
    return render_to_string(
        'includes/message_list.html', {'chat_messages': msgs}, request=request
    )


# ── Auth ─────────────────────────────────────────────────────────

def loginUser(request):
    if request.user.is_authenticated:
        return redirect('home')

    if request.method == 'POST':
        username = request.POST.get('username', '').strip().lower()
        password = request.POST.get('password', '')
        user = authenticate(request, username=username, password=password)
        if user is not None:
            login(request, user)
            nxt = request.GET.get('next', '')
            if nxt and url_has_allowed_host_and_scheme(nxt, {request.get_host()}):
                return redirect(nxt)
            return redirect('home')
        # One message for both cases so usernames cannot be probed.
        messages.error(request, 'Username or password is incorrect.')

    return render(request, 'pages/login.html')


@require_POST
def logoutUser(request):
    logout(request)
    return redirect('login')


def registerUser(request):
    if request.user.is_authenticated:
        return redirect('home')
    form = MyUserCreationForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        user = form.save()
        login(request, user)
        return redirect('home')
    return render(request, 'pages/register.html', {'form': form})


@login_required
def updateUser(request):
    form = UserForm(request.POST or None, request.FILES or None, instance=request.user)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Profile updated.')
        return redirect('user-profile', pk=request.user.pk)
    return render(request, 'pages/update-profile.html', {'form': form})


# ── Feed / Posts ─────────────────────────────────────────────────

def home(request):
    q = request.GET.get('q', '').strip()
    tab = request.GET.get('tab', 'all')
    posts = feed_queryset(request.user)
    if q:
        posts = posts.filter(
            Q(host__first_name__icontains=q)
            | Q(host__last_name__icontains=q)
            | Q(host__username__icontains=q)
            | Q(caption__icontains=q)
        )
    if tab == 'following' and request.user.is_authenticated:
        posts = posts.filter(host__in=request.user.following.all())
    else:
        tab = 'all'

    page = Paginator(posts, PAGE_SIZE).get_page(request.GET.get('page'))
    return render(request, 'pages/home.html', {
        'page': page, 'q': q, 'tab': tab, 'following_ids': following_ids(request.user),
    })


def post(request, pk):
    obj = get_object_or_404(feed_queryset(request.user), pk=pk)

    if request.method == 'POST':
        if not request.user.is_authenticated:
            return fail(request, 'Log in to comment.', 401, 'login')
        audio = request.FILES.get('media')
        if not audio:
            return fail(request, 'No recording received.', fallback='home')
        comment = Comment(user=request.user, post=obj, body=audio)
        try:
            comment.full_clean()
        except ValidationError as exc:
            return fail(request, error_text(exc))
        comment.save()
        return done(request, obj.get_absolute_url())

    replies = Prefetch('replies', queryset=Comment.objects.select_related('user'))
    comments = (
        obj.comment_set.filter(parent=None).select_related('user').prefetch_related(replies)
    )
    return render(request, 'pages/post.html', {
        'post': obj, 'comments': comments, 'following_ids': following_ids(request.user),
    })


def userProfile(request, pk):
    profile_user = get_object_or_404(User, pk=pk)
    posts = feed_queryset(request.user).filter(host=profile_user)
    return render(request, 'pages/profile.html', {
        'profile_user': profile_user,
        'posts': posts,
        'following_ids': following_ids(request.user),
        'is_following': request.user.is_authenticated
        and profile_user.followers.filter(pk=request.user.pk).exists(),
    })


@login_required
def createPost(request):
    if request.method == 'POST':
        audio = request.FILES.get('media')
        if not audio:
            return fail(request, 'Record something first.', fallback='create-post')
        new = Post(host=request.user, caption=request.POST.get('caption', '').strip(), body=audio)
        try:
            new.full_clean()
        except ValidationError as exc:
            return fail(request, error_text(exc), fallback='create-post')
        new.save()
        return done(request, '/')
    return render(request, 'pages/create-post.html')


@login_required
def updatePost(request, pk):
    obj = get_object_or_404(Post, pk=pk)
    if obj.host_id != request.user.id:
        raise PermissionDenied
    form = PostForm(request.POST or None, instance=obj)
    if request.method == 'POST' and form.is_valid():
        form.save()
        return redirect(obj.get_absolute_url())
    return render(request, 'pages/post-edit.html', {'form': form, 'post': obj})


@login_required
def deletePost(request, pk):
    obj = get_object_or_404(Post, pk=pk)
    if obj.host_id != request.user.id:
        raise PermissionDenied
    if request.method == 'POST':
        obj.delete()
        return redirect('home')
    return render(request, 'pages/delete.html', {'obj': obj, 'kind': 'post', 'label': obj.caption or 'this voice post'})


@login_required
def deleteComment(request, pk):
    obj = get_object_or_404(Comment, pk=pk)
    if obj.user_id != request.user.id:
        raise PermissionDenied
    if request.method == 'POST':
        post_url = obj.post.get_absolute_url()
        obj.delete()
        return redirect(post_url)
    return render(request, 'pages/delete.html', {'obj': obj, 'kind': 'comment', 'label': 'this voice comment'})


@login_required
@require_POST
def replyComment(request, pk):
    parent = get_object_or_404(Comment, pk=pk)
    audio = request.FILES.get('media')
    if not audio:
        return fail(request, 'No recording received.', fallback='home')
    # Replies are one level deep: replying to a reply attaches to its top-level comment.
    reply = Comment(user=request.user, post=parent.post, body=audio, parent=parent.parent or parent)
    try:
        reply.full_clean()
    except ValidationError as exc:
        return fail(request, error_text(exc))
    reply.save()
    return done(request, parent.post.get_absolute_url())


# ── Follow / React (POST-only toggles) ───────────────────────────

@login_required
@require_POST
def followUser(request, pk):
    target = get_object_or_404(User, pk=pk)
    following = target.followers.filter(pk=request.user.pk).exists()
    if target != request.user:
        if following:
            target.followers.remove(request.user)
        else:
            target.followers.add(request.user)
        following = not following
    if is_ajax(request):
        return JsonResponse({'ok': True, 'following': following, 'followers': target.followers.count()})
    return redirect_back(request)


@login_required
@require_POST
def react(request, pk):
    obj = get_object_or_404(Post, pk=pk)
    if obj.users_reacted.filter(pk=request.user.pk).exists():
        obj.users_reacted.remove(request.user)
        reacted = False
    else:
        obj.users_reacted.add(request.user)
        reacted = True
    if is_ajax(request):
        return JsonResponse({'ok': True, 'reacted': reacted, 'count': obj.users_reacted.count()})
    return redirect_back(request)


# ── Messenger ────────────────────────────────────────────────────

@login_required
def inbox(request):
    return render(request, 'pages/inbox.html', {'conversations': conversation_summaries(request.user)})


@login_required
def newChat(request):
    people = User.objects.exclude(pk=request.user.pk).order_by('first_name', 'username')
    return render(request, 'pages/new-chat.html', {'people': people})


@login_required
def conversation(request, pk):
    other = get_object_or_404(User, pk=pk)
    if other == request.user:
        return redirect('inbox')
    user = request.user

    Message.objects.filter(sender=other, recipient=user, is_read=False).update(is_read=True)

    latest = list(thread_between(user, other).order_by('-created')[:THREAD_LIMIT])
    latest.reverse()
    return render(request, 'pages/conversation.html', {
        'other': other,
        'conversations': conversation_summaries(user),
        'thread_html': render_messages(request, latest),
        'last_id': latest[-1].id if latest else 0,
        'has_messages': bool(latest),
    })


@login_required
@require_POST
def conversationSend(request, pk):
    other = get_object_or_404(User, pk=pk)
    if other == request.user:
        return fail(request, 'You cannot message yourself.')
    msg = Message(
        sender=request.user,
        recipient=other,
        body=request.POST.get('body', '').strip(),
        audio=request.FILES.get('audio') or '',
    )
    try:
        msg.full_clean()
    except ValidationError as exc:
        return fail(request, error_text(exc), fallback='inbox')
    msg.save()

    if not is_ajax(request):
        return redirect('conversation', pk=pk)
    previous = thread_between(request.user, other).filter(pk__lt=msg.pk).order_by('-created').first()
    return JsonResponse({
        'ok': True, 'id': msg.id, 'html': render_messages(request, [msg], previous),
    })


@login_required
def conversationPoll(request, pk):
    """Lightweight polling endpoint: new messages, read receipts, presence."""
    other = get_object_or_404(User, pk=pk)
    try:
        after = int(request.GET.get('after', 0))
    except ValueError:
        after = 0
    pending = [int(x) for x in request.GET.get('pending', '').split(',') if x.isdigit()]

    Message.objects.filter(sender=other, recipient=request.user, is_read=False).update(is_read=True)

    fresh = list(thread_between(request.user, other).filter(pk__gt=after).order_by('created'))
    previous = (
        thread_between(request.user, other).filter(pk__lte=after).order_by('-created').first()
        if fresh else None
    )
    read_ids = list(
        Message.objects.filter(pk__in=pending, sender=request.user, is_read=True).values_list('pk', flat=True)
    )
    return JsonResponse({
        'html': render_messages(request, fresh, previous) if fresh else '',
        'last_id': fresh[-1].id if fresh else after,
        'read_ids': read_ids,
        'online': other.is_online,
        'status': last_seen_text(other),
    })
