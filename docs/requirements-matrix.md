# Requirements matrix

| Requirement | Implementation / evidence | Status |
|---|---|---|
| Separate Django backend / core / app suffix / API folders | core/, apps/auth_app/, apps/quiz_app/ | Present |
| Registration and unique email | RegistrationSerializer, User | API verification pending |
| JWT login and refresh | LoginView, TokenRefreshView | API verification pending |
| Logout, cookies, blacklist and access revocation | LogoutView, AuthSession, SimpleJWT | Replay checks passed in reported run; repeat pending |
| Owner quiz CRUD (all 5 operations) | QuizViewSet, IsQuizOwner | CRUD and ownership checks passed in reported run; repeat pending |
| Ten questions, four options, one answer | QuizData, QuestionData | Live generation and response assertions passed in reported run |
| YouTube only, short links | normalize_youtube_url | Postman checks included |
| FFmpeg, yt-dlp, Whisper, Gemini Flash | quiz_app/services/ | Local binaries/imports and live generation verified by developer |
| Admin quiz and individual question editing | quiz_app/admin.py | Manual verification pending |
| No database or credentials committed | .gitignore | Present |
| README in English | README.md | Present |
| Complete dependencies | requirements.txt, README CPU Torch instructions | Local baseline successful, updated requirements pending pull |
| PEP 8, <=14-line methods, docstrings, no print | ruff.toml, scripts/check_source.py | Checks pending |
| Academy PM coverage >=95% | docs/testing.md | Not demonstrated |
| Quiz library, sidebar and editing | Existing frontend plus CRUD | Browser acceptance pending |
| Quiz progress and result review | Existing frontend | In-memory only; frontend unchanged |
| Legal and privacy pages | Existing frontend | Placeholders remain; Academy clarification needed |
