# Testing

## Verified local baseline (2026-12-17)

Developer terminal output confirms Python 3.12.16, CPU PyTorch, successful dependency imports and pip check, local FFmpeg and Deno paths, Django check, no pending model changes, successful migrations, superuser creation and development server startup. On 2026-12-18, the developer reported a successful Gemini text request using gemini-3.5-flash-lite and a completed Postman run with 86/89 assertions passing, zero runner errors. All three failures were anonymous requests affected by a previously authenticated cookie jar. Standard and short URL generation returned HTTP 201; CRUD, ownership and replay checks returned their expected statuses. The updated collection isolates anonymous requests and stops on a status mismatch. The developer subsequently reported all tests in folders 01–04 passing and a local coverage result of 516/568 statements (90.85%, displayed as 91%). The official Academy PM coverage remains unverified.

## Verified final local backend results (2026-12-18)

The developer supplied the terminal output for commit 150f114299a6db54872d6e7564f3d0ed578a5495 and reported a successful corrected Postman run of folders 01–04. Folder 05 had passed in the preceding run. The Django test run appended coverage to the successful Postman measurement.

| Check | Result |
|---|---|
| Django regression tests | 55/55 passed in 1.466 seconds |
| Combined application statement coverage | 100% (568/568, 0 missed) |
| Ruff | Passed |
| Source checker | Passed |
| Django system check | No issues |
| Test database migrations | Passed |

No application or coverage configuration changes were made to record these results. Statement coverage is not branch coverage, proof of absence of defects, or the Academy's independent official PM coverage. Manual browser and admin acceptance remain pending unless separately confirmed.

## Pre-submission review

The follow-up review applies the Coderr source conventions to Quizzly:
79-character lines, complete function definitions of at most 14 lines,
400-line file limits, module/class/function docstrings, and no debug prints.
The checker covers apps, core, tests, scripts and manage.py. The two
historical initial migration files are unchanged: only their physical line
lengths are exempt from the source checker; Ruff excludes those original
files. New migrations are checked normally.

The metadata-only 0002 migrations add explicit model labels and ordering.
The original 55 regression tests are retained, and one metadata test is
added. The application behavior and API contracts are otherwise preserved.
The earlier 100% report applies to the earlier revision; the new revision
requires a fresh test and coverage run rather than appending old measurements.

```bash
python manage.py migrate
python manage.py makemigrations --check --dry-run
ruff check .
python scripts/check_source.py
coverage erase
coverage run manage.py test --verbosity 2
coverage report -m
```

If independent Django coverage misses the target, run the real Postman
collection with coverage as described below, then append the Django suite.
The latest revision has not been runtime-tested in the assistant environment.

## Postman setup

1. Activate the existing virtual environment and start Django at http://127.0.0.1:8000.
2. Configure GEMINI_API_KEY and an available Gemini Flash model in the backend .env. Do not copy secrets into Postman.
3. Import both JSON files from postman/ and select the Quizzly Local environment.
4. Set youtube_url to a short authorized YouTube watch URL containing enough intelligible speech for ten distinct questions. Set youtube_short_url to an authorized youtu.be URL if running folder 05.
5. Keep base_url as http://127.0.0.1:8000/api (no trailing slash). No Authorization header is required.
6. In Postman Cookies, remove existing cookies for 127.0.0.1 before the run. Enable the cookie jar. Use the Desktop Agent if using Postman Web.
7. Increase the request timeout to 600000 ms for CPU transcription. Select one iteration, with folders 01–04 selected, in their original order. This run makes only one real quiz-generation request if all anonymous checks pass. Folder 05 is optional and makes a separate real generation request. A 400/401/403/404/405 response is expected where indicated in the matrix; do not retry these responses.
8. Inspect the Runner results. Negative cases are intentional; a 400, 401, 403, 404 or 405 is a success if expected by its assertion. If a positive request fails, stop and inspect the response and Django console before proceeding. Re-running from folder 01 creates fresh test users.
9. Optionally run folder 05 separately using the same environment after the main run. It makes a second real Gemini call.
10. Clear local captured JWT variables and cookies afterwards. Never export populated secret variables. Test accounts remain; quizzes created by successful runs are deleted.

### Environment variables

| Variable | Purpose |
|---|---|
| base_url | API root without trailing slash |
| password | Disposable test password |
| youtube_url | Required authorized standard video URL |
| youtube_short_url | Optional authorized short share URL |
| owner_username, owner_email | Generated for each main run |
| other_username, other_email | Generated second user |
| quiz_id, short_quiz_id | Captured from successful quiz creation |
| old_access, old_refresh, refreshed_access | Captured for local token replay tests; clear after use |

The normal requests depend on the cookie jar. Anonymous quiz list, anonymous quiz creation, missing refresh cookie and anonymous logout explicitly disable the cookie jar and send no Cookie header. Invalid-token and token replay requests disable the jar and send only their explicit Cookie header. The ordinary access-after-logout check retains the jar to verify cookie removal. Every request stops the Collection Runner on an unexpected HTTP status, preventing further state-dependent requests or unnecessary Gemini calls. If your Postman version sends the current cookie jar anyway, inspect the request in Postman Console and run the replay manually with only the captured Cookie header and cookie jar disabled. The backend never returns a JWT in the JSON body.

## Request matrix (57 requests)

### 01 - Registration and authentication

Run first. Clear existing cookies for 127.0.0.1 before running. Fresh test identities are generated.

| Request | Method | Path | Expected status |
|---|---|---|---:|
| Register owner | POST | `/api/register/` | 201 |
| Reject duplicate username | POST | `/api/register/` | 400 |
| Reject duplicate email | POST | `/api/register/` | 400 |
| Reject mismatched passwords | POST | `/api/register/` | 400 |
| Reject malformed email | POST | `/api/register/` | 400 |
| Reject weak password | POST | `/api/register/` | 400 |
| Reject missing registration fields | POST | `/api/register/` | 400 |
| Register second account | POST | `/api/register/` | 201 |
| Reject wrong password | POST | `/api/login/` | 401 |
| Reject unknown user | POST | `/api/login/` | 401 |
| Reject anonymous quiz list | GET | `/api/quizzes/` | 401 |
| Reject anonymous quiz creation | POST | `/api/quizzes/` | 401 |
| Reject missing refresh cookie | POST | `/api/token/refresh/` | 401 |
| Login owner | POST | `/api/login/` | 200 |
| List empty owner quizzes | GET | `/api/quizzes/` | 200 |
| Refresh access cookie | POST | `/api/token/refresh/` | 200 |
| Reject invalid refresh cookie | POST | `/api/token/refresh/` | 401 |
| Reject invalid access cookie | GET | `/api/quizzes/` | 401 |

### 02 - Quiz generation and management

Requires a valid Gemini API key and a short authorized YouTube video. One real generation.

| Request | Method | Path | Expected status |
|---|---|---|---:|
| Reject foreign video host | POST | `/api/quizzes/` | 400 |
| Reject deceptive YouTube hostname | POST | `/api/quizzes/` | 400 |
| Reject playlist | POST | `/api/quizzes/` | 400 |
| Reject invalid video ID | POST | `/api/quizzes/` | 400 |
| Reject missing URL | POST | `/api/quizzes/` | 400 |
| Reject untrusted origin | POST | `/api/quizzes/` | 403 |
| Generate quiz from standard URL | POST | `/api/quizzes/` | 201 |
| List own quizzes | GET | `/api/quizzes/` | 200 |
| Retrieve own quiz | GET | `/api/quizzes/{{quiz_id}}/` | 200 |
| Update title only | PATCH | `/api/quizzes/{{quiz_id}}/` | 200 |
| Update description only | PATCH | `/api/quizzes/{{quiz_id}}/` | 200 |
| Retrieve persisted metadata | GET | `/api/quizzes/{{quiz_id}}/` | 200 |
| Reject blank title | PATCH | `/api/quizzes/{{quiz_id}}/` | 400 |
| Reject immutable field | PATCH | `/api/quizzes/{{quiz_id}}/` | 400 |
| Reject empty patch | PATCH | `/api/quizzes/{{quiz_id}}/` | 400 |
| Reject PUT | PUT | `/api/quizzes/{{quiz_id}}/` | 405 |

### 03 - Logout, token revocation and ownership

Revocation tests explicitly replay captured tokens without using the cookie jar. Then log in as the other user.

| Request | Method | Path | Expected status |
|---|---|---|---:|
| Logout owner | POST | `/api/logout/` | 200 |
| Reject access after logout | GET | `/api/quizzes/` | 401 |
| Reject initial access token replay | GET | `/api/quizzes/` | 401 |
| Reject refreshed access token replay | GET | `/api/quizzes/` | 401 |
| Reject refresh token replay | POST | `/api/token/refresh/` | 401 |
| Login second user | POST | `/api/login/` | 200 |
| Second user sees no owner quizzes | GET | `/api/quizzes/` | 200 |
| Reject foreign quiz read | GET | `/api/quizzes/{{quiz_id}}/` | 403 |
| Reject foreign quiz patch | PATCH | `/api/quizzes/{{quiz_id}}/` | 403 |
| Reject foreign quiz deletion | DELETE | `/api/quizzes/{{quiz_id}}/` | 403 |
| Logout second user | POST | `/api/logout/` | 200 |

### 04 - Deletion and cleanup

Deletes only the quiz created in this run. Test accounts remain.

| Request | Method | Path | Expected status |
|---|---|---|---:|
| Login owner again | POST | `/api/login/` | 200 |
| Delete own quiz | DELETE | `/api/quizzes/{{quiz_id}}/` | 204 |
| Deleted quiz returns 404 | GET | `/api/quizzes/{{quiz_id}}/` | 404 |
| Deleted quiz cannot be patched | PATCH | `/api/quizzes/{{quiz_id}}/` | 404 |
| Deleted quiz cannot be deleted again | DELETE | `/api/quizzes/{{quiz_id}}/` | 404 |
| Owner quiz list empty again | GET | `/api/quizzes/` | 200 |
| Logout owner | POST | `/api/logout/` | 200 |
| Reject anonymous logout | POST | `/api/logout/` | 401 |

### 05 - Optional short URL integration

Run only after folders 01–04. Requires a valid youtu.be URL and makes another real Gemini request.

| Request | Method | Path | Expected status |
|---|---|---|---:|
| Login existing test owner | POST | `/api/login/` | 200 |
| Generate quiz from short URL | POST | `/api/quizzes/` | 201 |
| Delete short URL test quiz | DELETE | `/api/quizzes/{{short_quiz_id}}/` | 204 |
| Logout after short URL test | POST | `/api/logout/` | 200 |

## Manual browser acceptance

Start the unchanged frontend separately on http://127.0.0.1:5500. Register and log in; generate a quiz from a short video; verify the embedded video, title and description editing, recent quizzes, all quizzes and deletion. Play all ten questions, go back and change an answer, compare results with the displayed solutions, repeat the quiz, log out, and verify that protected requests are rejected. Inspect Network requests and cookies in browser developer tools. Check the Django admin at /admin/ for editing quizzes and individual questions.

## Source and coverage checks

```bash
python -m pip check
python manage.py check
python manage.py makemigrations --check --dry-run
ruff check .
python scripts/check_source.py
```

The automated regression suite in tests/ exercises the actual Django API and test database, admin forms, validation and service failure paths. External boundaries are mocked so it requires no live Gemini key, network requests or Whisper model download. Test discovery and combined coverage have been verified at the commit documented above. Run the standalone suite with:

```bash
python manage.py test --verbosity 2
```

If the existing .coverage file is from the successful Postman run at the current unchanged application code, append the regression suite without discarding that evidence:

```bash
coverage run --append manage.py test --verbosity 2
coverage report -m
coverage html
```

To measure both test layers from a clean baseline, stop the normal development server and use:

```bash
coverage erase
coverage run manage.py runserver 127.0.0.1:8000 --noreload
# Execute the collection in Postman, then stop Django with Ctrl+C.
coverage run --append manage.py test --verbosity 2
coverage report -m
coverage html
```

The combined report measures local application statements exercised by Postman and the regression suite, not the Academy's independent official PM coverage. The local target of 95% was exceeded by the documented 100% combined statement coverage. Repeat measurements when application code changes.

## Troubleshooting

| Symptom | Check |
|---|---|
| 401 on protected endpoints | Same host, cookies present, correct login, refresh cookie valid |
| 403 on foreign quiz | Expected; do not treat as failure |
| 403 for browser requests | Exact frontend origin in FRONTEND_ORIGINS |
| 400 on valid-looking video | Availability, duration, audio/speech, yt-dlp diagnostics |
| 500 on generation | Django error detail, Gemini model/key/quota, Whisper, FFmpeg |
| First generation slow | Whisper download and CPU inference; avoid simultaneous generation |
| Cookie replay unexpectedly succeeds | Inspect outgoing Cookie header and cookie-jar setting |

## Known limitations

No persistent attempt history or reload recovery; the supplied frontend holds selected answers in memory. Legal pages still contain placeholders in the separate unchanged frontend. The Academy explicitly asks for globally installed FFmpeg; the developer intentionally uses a project-local binary. The developer reported successful live Gemini and quiz-generation requests. Official Academy test results and coverage remain unverified.
