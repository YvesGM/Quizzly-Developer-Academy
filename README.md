# Quizzly — Django REST API

Backend for the Developer Academy Quizly project. The separately supplied frontend is unchanged:
https://github.com/YvesGM/project.Quizly

## Quickstart (Linux)

Use Python 3.12; Python 3.14 failed to resolve PyTorch in the developer's environment. With an existing uv installation:

```bash
uv venv --python 3.12 --seed .venv
source .venv/bin/activate
python -m pip install torch --index-url https://download.pytorch.org/whl/cpu
python -m pip install -r requirements.txt
ln -sf "$(python -c 'import imageio_ffmpeg; print(imageio_ffmpeg.get_ffmpeg_exe())')" "$VIRTUAL_ENV/bin/ffmpeg"
ffmpeg -version
deno --version
python -m pip check
cp -n .env.example .env
```

FFmpeg is a required executable (Whisper and audio conversion); the Academy requests a global installation, but the project-local alternative above exposes it through the activated virtual environment's PATH. Deno is needed by current yt-dlp YouTube extraction. No global installation is required for this local workflow. Reuse an existing working virtual environment instead of recreating it.

Set SECRET_KEY using a fresh value from Django's get_random_secret_key, and GEMINI_API_KEY from https://aistudio.google.com/apikey in .env. Set GEMINI_MODEL to an available Gemini Flash model supporting structured JSON output. Free-tier eligibility and quotas depend on the model and project. Never commit .env or a populated Postman environment.

```bash
python manage.py check
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver 127.0.0.1:8000
```

From the separate frontend directory, use Live Server or python -m http.server 5500 --bind 127.0.0.1. Keep the same host for browser cookies. Admin: http://127.0.0.1:8000/admin/.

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

Import the collection and environment in postman/ and follow [the complete testing guide](docs/testing.md). The [requirements matrix](docs/requirements-matrix.md) records implementation and outstanding evidence. Local installation, migrations and server startup were reported successful on 2026-12-17. On 2026-12-18, live Gemini and both standard/short URL quiz generations succeeded. The developer reported 86/89 passing Postman assertions; three anonymous checks failed because of retained cookies. The collection now disables cookies for anonymous checks. The developer then reported all folders 01–04 passing and 516 of 568 application statements covered (90.85%). The automated regression suite in tests/ covers API contracts, admin forms and external service failure paths without network calls. Run python manage.py test and coverage as documented. At commit 150f114299a6db54872d6e7564f3d0ed578a5495, the developer supplied a successful local test log: 55/55 Django tests passed (1.466 seconds), combined Postman and Django statement coverage was 100% (568/568 statements), Ruff and the source checker passed. Official Academy PM coverage and manual browser acceptance remain unverified.

## Scope

The Academy frontend stays unchanged. Browser-side quiz progress is not durable across reloads; no attempt-history endpoints are specified. Legal page placeholders remain in the frontend and need resolution with the Academy. Database files and secrets are excluded from Git.
