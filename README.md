# Quizzly — Django REST API

Backend for the Developer Academy Quizly project. The separately supplied frontend is unchanged:
https://github.com/YvesGM/project.Quizly

## Quickstart (Linux)

Prerequisites: Python 3.12 (e.g. managed by uv), a Gemini API key and a
compatible CPU PyTorch wheel. With an existing uv installation:

```bash
git clone https://github.com/YvesGM/Quizzly-Developer-Academy.git
cd Quizzly-Developer-Academy
uv venv --python 3.12 --seed .venv
source .venv/bin/activate
python -m pip install torch --index-url https://download.pytorch.org/whl/cpu
python -m pip install -r requirements.txt
ln -sf "$(python -c 'import imageio_ffmpeg; print(imageio_ffmpeg.get_ffmpeg_exe())')" "$VIRTUAL_ENV/bin/ffmpeg"
cp -n .env.example .env
```

Generate a Django secret, then edit the existing .env file:

```bash
python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
```

Set SECRET_KEY to the generated value and GEMINI_API_KEY to a key from
https://aistudio.google.com/apikey. GEMINI_MODEL defaults to
gemini-3.5-flash-lite, which was verified locally on 2026-12-18.

```bash
python manage.py migrate
python manage.py runserver
```

For admin access, run python manage.py createsuperuser once and open
http://127.0.0.1:8000/admin/. Start the separate frontend on port 5500 or
5501 using Live Server or python -m http.server 5500 --bind 127.0.0.1.
Use 127.0.0.1 for both services so cookies work.

### Installation notes

Reuse an existing Python 3.12 virtual environment when updating. Python 3.14
failed to resolve PyTorch in the original developer environment. FFmpeg and
Deno are project-local here: the Academy requests global FFmpeg, but the
symlink exposes the bundled binary through the activated .venv's PATH.
Verify with ffmpeg -version, deno --version and python -m pip check.
Never commit .env or a populated Postman environment. Gemini quotas and free
tier eligibility depend on your Google project.

## Configuration

See .env.example for the complete template. FRONTEND_ORIGINS controls trusted browser origins, COOKIE_SECURE must be true with HTTPS outside local development, WHISPER_MODEL defaults to base and WHISPER_DEVICE to cpu, MAX_VIDEO_DURATION_SECONDS defaults to 1800, JWT_ACCESS_MINUTES to 15 and JWT_REFRESH_DAYS to 7. These are implementation defaults, not Academy requirements.

## Architecture and API

core/ contains configuration and routing. apps/auth_app/ manages accounts, cookie authentication, session revocation and SimpleJWT refresh blacklisting. apps/quiz_app/ contains models, API serializers/views/permissions, validation and services. The synchronous pipeline normalizes a YouTube URL, downloads audio via yt-dlp, converts with FFmpeg, transcribes locally via Whisper, requests structured Gemini output, validates ten questions with four distinct answers and one matching solution per question, then saves atomically. Temporary audio is removed and transcripts are not stored. Only use videos you have permission to process; transcripts are sent to Gemini.

| Method | Path | Success |
|---|---|---:|
| POST | /api/register/ | 201 |
| POST | /api/login/ | 200 |
| POST | /api/logout/ | 200 |
| POST | /api/token/refresh/ | 200 |
| POST | /api/quizzes/ | 201 |
| GET | /api/quizzes/ | 200 |
| GET | /api/quizzes/{id}/ | 200 |
| PATCH | /api/quizzes/{id}/ | 200 |
| DELETE | /api/quizzes/{id}/ | 204 |

Registration accepts username, email, password and confirmed_password. Login accepts username and password and sets access_token and refresh_token HttpOnly cookies. Refresh and logout accept an empty body. Quiz creation accepts url; PATCH accepts title and/or description. Lists contain only the current user's quizzes; foreign detail operations return 403, missing IDs return 404. Unsafe browser API requests are checked against configured origins. No bearer token or frontend JWT storage is required.

## Tests

Import the collection and environment in postman/ and follow
[the testing guide](docs/testing.md). The [requirements matrix](docs/requirements-matrix.md)
tracks the Academy requirements. The previous application revision 150f114
had 55/55 Django tests passing, successful Postman tests and 100% combined
statement coverage. The metadata and stricter source-convention review adds
one regression test; its runtime results are pending.

```bash
ruff check .
python scripts/check_source.py
python manage.py check
python manage.py makemigrations --check --dry-run
coverage run manage.py test --verbosity 2
coverage report -m
```

See the testing guide for real video generation and combined Postman
coverage. The official Academy PM results are not available locally.

## Scope

The Academy frontend stays unchanged. Browser-side quiz progress is not durable across reloads; no attempt-history endpoints are specified. Legal page placeholders remain in the frontend and need resolution with the Academy. Database files and secrets are excluded from Git.
