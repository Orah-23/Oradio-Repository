# 🎙️ Oradio

> **Listen to the world.** A voice-first social platform where every post, comment, and reply is an audio recording.

---

## Overview

Oradio is a Django-based audio social network. Instead of typing posts and comments, users record voice notes directly in the browser.

**Core idea:** microphone → record → post. No text required.

---

## Features

- **Voice posts** — record and upload audio posts from the browser
- **Voice comments** — comment on posts with audio recordings
- **Threaded replies** — reply to comments with nested audio threads
- **Reactions** — like/unlike posts with a heart button
- **Follow system** — follow/unfollow without a page reload, plus a *Following* feed tab
- **WhatsApp-style messenger** — text + voice notes, read receipts (✓✓), unread badges, date separators, live polling
- **Amber/orange theme** — dark by default on dark-mode devices, light otherwise, with a manual toggle
- **Mobile layout** — bottom tab bar and single-column chats on phones
- **Online presence** — orange dot shows who's currently active (5 min window)
- **Search** — search posts by caption or author name
- **User profiles** — avatar (auto-rotated, resized to 800px and saved as JPEG), bio, follower/following counts
- **Auth** — register, login, logout with Django's auth system
- **Ownership guards** — only post/comment owners can delete their content

---

## Tech Stack

| Layer | Technology |
|---|---|
| Backend | Django 6.0.3 |
| API | Django REST Framework 3.17.1 |
| CORS | django-cors-headers 4.9.0 |
| Image handling | Pillow 12.2.0 |
| Database | PostgreSQL |
| Frontend | Vanilla HTML/CSS/JS |
| Fonts | Playfair Display, DM Sans, DM Mono (Google Fonts) |

---

## Project Structure

```
Oradio-Repository/
├── base/                          # Main Django app
│   ├── api/                       # Read-only REST API (DRF)
│   ├── migrations/0001_initial.py # Committed — required for the custom User model
│   ├── templatetags/oradio_tags.py# icon tag + WhatsApp-style time filters
│   ├── admin.py  apps.py  forms.py
│   ├── context_processors.py      # unread badge on every page
│   ├── middleware.py              # LastSeenMiddleware (throttled)
│   ├── models.py  validators.py  views.py  urls.py  tests.py
├── oradio/                        # Django project config (settings read env vars)
├── static/
│   ├── img/                       # logo.svg, avatar.svg (default avatar)
│   ├── js/                        # app.js (player, toggles) · recorder.js · chat.js
│   └── styles/style.css           # Single stylesheet, light + dark tokens
├── templates/
│   ├── base.html  chat_base.html  auth_base.html   # layouts (no copy-pasted <html>)
│   ├── includes/                  # rail, post_card, voice_note, voice_composer, …
│   └── pages/                     # one template per screen
├── media/                         # user uploads (git-ignored, created on demand)
├── requirements.txt
└── manage.py
```

---

## Data Models

### `User` (extends AbstractUser)
| Field | Type | Notes |
|---|---|---|
| first_name | CharField | |
| last_name | CharField | |
| email | EmailField | unique |
| bio | TextField | optional |
| avatar | ImageField | optional; falls back to the bundled `static/img/avatar.svg` |
| last_seen | DateTimeField | updated by middleware |
| followers | ManyToManyField(self) | symmetrical=False |

**Properties:** `is_online` (active within last 5 minutes), `total_followers()`, `total_following()`

### `Post`
| Field | Type | Notes |
|---|---|---|
| host | ForeignKey(User) | |
| caption | TextField | optional |
| body | FileField | audio file, uploads to `posts/` |
| users_reacted | ManyToManyField(User) | |
| created / updated | DateTimeField | |

### `Comment`
| Field | Type | Notes |
|---|---|---|
| user | ForeignKey(User) | |
| post | ForeignKey(Post) | |
| body | FileField | audio file, uploads to `comments/` |
| parent | ForeignKey(self) | null = top-level comment, set = reply |
| created / updated | DateTimeField | |

### `Message`
| Field | Type | Notes |
|---|---|---|
| sender | ForeignKey(User) | related_name: sent_messages |
| recipient | ForeignKey(User) | related_name: received_messages |
| body | TextField | optional if `audio` is set |
| audio | FileField | voice note, uploads to `messages/` |
| is_read | BooleanField | default False |
| created | DateTimeField | |

---

## URL Reference

| URL | Name | Auth | Notes |
|---|---|---|---|
| `/` | `home` | – | Feed (`?tab=following`, `?q=`, `?page=`) |
| `/login/` `/register/` | `login` `register` | – | |
| `/logout/` | `logout` | ✅ | **POST only** |
| `/post/<id>/` | `post` | – | Detail + comments (POST = voice comment) |
| `/profile/<id>/` | `user-profile` | – | |
| `/create-post/` | `create-post` | ✅ | |
| `/update-post/<id>/` `/delete-post/<id>/` | | ✅ | owner only |
| `/reply-comment/<id>/` `/delete-comment/<id>/` | | ✅ | |
| `/update-user/` | `update-user` | ✅ | |
| `/follow-user/<user_id>/` | `follow-user` | ✅ | POST toggle |
| `/react/<post_id>/` | `react` | ✅ | POST toggle |
| `/chats/` | `inbox` | ✅ | Chat list |
| `/chats/new/` | `new-chat` | ✅ | Pick someone to message |
| `/chats/<user_id>/` | `conversation` | ✅ | Thread |
| `/chats/<user_id>/send/` `/poll/` | | ✅ | JSON endpoints used by chat.js |
| `/api/`, `/api/posts/`, `/api/posts/<id>/` | | – | read-only |

---

## Installation & Setup

### Prerequisites
- Python 3.10+
- pip

### Steps

```bash
# 1. Clone the repository
git clone https://github.com/Orah-23/Oradio-Repository.git
cd Oradio-Repository

# 2. Create and activate a virtual environment
python -m venv venv
venv\Scripts\activate        # Windows
# source venv/bin/activate   # macOS/Linux

# 3. Install dependencies
pip install -r requirements.txt
# Termux (Android): run `pkg install python-pillow` first and create the venv with
# `python -m venv --system-site-packages venv`, then install the rest of the requirements

# 3b. Set up PostgreSQL
#     The psycopg driver is already in requirements.txt; it needs the libpq client library:
#     Termux `pkg install libpq`, Debian/Ubuntu `sudo apt install libpq5`, macOS `brew install libpq`
#     Create the database first, e.g.  createdb oradio
#     Termux server: pkg install postgresql && initdb $PREFIX/var/lib/postgresql
#                    pg_ctl -D $PREFIX/var/lib/postgresql -l ~/pg.log start
export DB_NAME=oradio DB_USER=postgres     # add DB_PASSWORD / DB_HOST / DB_PORT if needed

# 4. Apply migrations
python manage.py migrate

# 5. Create a superuser (optional)
python manage.py createsuperuser

# 6. (optional) run the tests
python manage.py test

# 7. Run the development server
python manage.py runserver
```

Then open [http://127.0.0.1:8000](http://127.0.0.1:8000) in your browser.

---

## Configuration Notes

**Environment variables** (all optional for local development):

| Variable | Purpose |
|---|---|
| `DJANGO_SECRET_KEY` | **Set this in production** |
| `DJANGO_DEBUG` | `False` in production |
| `DJANGO_ALLOWED_HOSTS` | comma-separated hosts |
| `DJANGO_TIME_ZONE` | e.g. `Africa/Johannesburg` — chat times are shown in this zone |
| `DB_NAME` | **PostgreSQL database name — set this to run the app.** Also `DB_USER`, `DB_PASSWORD`, `DB_HOST`, `DB_PORT` |
| `DJANGO_CORS_ORIGINS` | comma-separated origins allowed to call `/api/` |

Uploads go to `media/` (outside `static/`, so they never collide with project assets).

**Middleware order matters** — `LastSeenMiddleware` must come after `AuthenticationMiddleware`:

```python
MIDDLEWARE = [
    ...
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    ...
    'base.middleware.LastSeenMiddleware',  # ← last
]
```

---

## Key Frontend Behaviours

**Voice-note player** — WhatsApp-style bubble with waveform, click-to-seek, 1×/1.5×/2× speed. Only one plays at a time.

**One recorder, everywhere** — `recorder.js` powers posts, comments, replies and chat. It picks a format the browser supports (WebM/Opus, or MP4 on Safari), shows a live timer, lets you review before posting, and releases the microphone when done.

**Chat** — text box swaps to a mic button when empty; recordings send instantly. New messages and read receipts arrive via a 3-second poll (paused while the tab is hidden).

**Instant likes & follows** — handled with `fetch()`; falls back to normal form posts without JavaScript.

---

## Admin

Register at `/admin/` using your superuser credentials. The following models are registered:

- `User` (with full UserAdmin interface)
- `Post`
- `Comment`
- `Message`

---

## Known Limitations

- Audio is stored as raw files (WebM/WAV) — no transcoding or compression
- Messages refresh via polling (every 3s), not WebSockets (Django Channels would be the next step) — not suitable for high-traffic production use
- If `DB_NAME` is not set, Django quietly falls back to a local `db.sqlite3` file, so always set it before running the app
- The old development `SECRET_KEY` was committed to git history — set a new `DJANGO_SECRET_KEY` for any real deployment

---

## License

All rights reserved. This project and its source code are the intellectual property of the author. No part of this codebase may be copied, reproduced, distributed, or used in any form without explicit written permission from the author. This project may be commercialised and made into an official product in the future.

---

*Built with Django by F.O. Kgatlhanye*
