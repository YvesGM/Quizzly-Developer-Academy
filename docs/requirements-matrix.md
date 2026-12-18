# Requirements matrix

| Requirement | Implementation / evidence | Status |
|---|---|---|
| Separate Django backend / core / app suffix / API folders | core/, apps/auth_app/, apps/quiz_app/ | Present |
| Registration and unique email | RegistrationSerializer, User | Postman checks passed in reported repeat run |
| JWT login and refresh | LoginView, TokenRefreshView | Postman checks passed in reported repeat run |
| Logout, cookies, blacklist and access revocation | LogoutView, AuthSession, SimpleJWT | Postman replay checks passed |
| Owner quiz CRUD (all 5 operations) | QuizViewSet, IsQuizOwner | Postman CRUD and ownership checks passed |
| Ten questions, four options, one answer | QuizData, QuestionData | Live generation and response assertions passed in reported run |
| YouTube only, short links | normalize_youtube_url | Postman standard and short URL checks passed |
| FFmpeg, yt-dlp, Whisper, Gemini Flash | quiz_app/services/ | Local binaries/imports and live generation verified by developer |
| Admin quiz and individual question editing | quiz_app/admin.py | Admin form tests passed; manual browser verification pending |
| No database or credentials committed | .gitignore | Present |
| README in English | README.md | Present |
| Complete dependencies | requirements.txt, README CPU Torch instructions | Local dependency setup successful |
| PEP 8, <=14-line methods, docstrings, no print | ruff.toml, scripts/check_source.py | Strict rules aligned with Coderr; rerun pending |
| Explicit model metadata and readable names | All four models; 0002 metadata migrations; metadata regression test | Implemented; rerun pending |
| Local statement coverage >=95% | tests/, .coveragerc, docs/testing.md | 100% at 150f114; fresh measurement pending after review |
| Academy PM coverage >=95% | docs/testing.md | Official result not demonstrated |
| Quiz library, sidebar and editing | Existing frontend plus CRUD | Browser acceptance pending |
| Quiz progress and result review | Existing frontend | In-memory only; frontend unchanged |
| Legal and privacy pages | Existing frontend | Placeholders remain; Academy clarification needed |
