"""Whisper, Gemini and pipeline regression tests with mocked external I/O."""
import json
from pathlib import Path
from unittest.mock import Mock, patch

from django.test import SimpleTestCase, override_settings

from apps.quiz_app.exceptions import GenerationError, VideoInputError
from apps.quiz_app.services import gemini, generation, transcription
from apps.quiz_app.validators import QuizData

from .fixtures import VIDEO_URL, quiz_data, quiz_payload


@override_settings(WHISPER_MODEL="base", WHISPER_DEVICE="cpu")
class TranscriptionTests(SimpleTestCase):
    """Exercise local transcription and model cache behavior."""

    def test_model_cache(self):
        """Load a model once per configuration without real weights."""
        transcription.load_model.cache_clear()
        self.addCleanup(transcription.load_model.cache_clear)
        whisper = Mock()
        with patch.dict("sys.modules", {"whisper": whisper}):
            first = transcription.load_model("base", "cpu")
            second = transcription.load_model("base", "cpu")
        self.assertIs(first, second)
        whisper.load_model.assert_called_once_with("base", device="cpu")

    def test_transcribe(self):
        """Return cleaned speech text using CPU-compatible inference."""
        model = Mock()
        model.transcribe.return_value = {"text": " Speech. "}
        with patch.object(transcription, "load_model", return_value=model):
            result = transcription.transcribe_audio("audio.wav")
            self.assertEqual(result, "Speech.")
        model.transcribe.assert_called_once_with("audio.wav", fp16=False)

    def test_transcription_failure(self):
        """Translate model errors into a generation failure."""
        with patch.object(
            transcription, "load_model", side_effect=RuntimeError,
        ):
            with self.assertRaises(GenerationError):
                transcription.transcribe_audio("audio.wav")

    def test_empty_transcript(self):
        """Reject videos without usable speech."""
        model = Mock()
        model.transcribe.return_value = {"text": "   "}
        with patch.object(transcription, "load_model", return_value=model):
            with self.assertRaises(VideoInputError):
                transcription.transcribe_audio("audio.wav")


@override_settings(GEMINI_API_KEY="test-key", GEMINI_MODEL="gemini-test")
class GeminiTests(SimpleTestCase):
    """Validate structured requests and provider failure translation."""

    def test_request_schema(self):
        """Send the transcript as source data with structured JSON output."""
        with patch("google.genai.Client") as constructor:
            client = constructor.return_value
            generated = client.models.generate_content.return_value
            generated.text = '{"title":"sample"}'
            self.assertEqual(gemini.request_quiz("Text"), '{"title":"sample"}')
        call = client.models.generate_content.call_args.kwargs
        self.assertEqual(call["model"], "gemini-test")
        self.assertEqual(json.loads(call["contents"]), {"transcript": "Text"})
        self.assertEqual(call["config"].response_mime_type, "application/json")
        self.assertEqual(call["config"].response_schema, QuizData)

    def test_valid_response(self):
        """Parse and validate a full structured quiz."""
        payload = json.dumps(quiz_payload())
        with patch.object(gemini, "request_quiz", return_value=payload):
            data = gemini.generate_content("Text")
        self.assertEqual(len(data.questions), 10)

    @override_settings(GEMINI_API_KEY="")
    def test_missing_key(self):
        """Fail before contacting Gemini when credentials are missing."""
        with patch.object(gemini, "request_quiz") as request:
            with self.assertRaises(GenerationError):
                gemini.generate_content("Text")
            request.assert_not_called()

    def test_invalid_response(self):
        """Reject malformed or incomplete provider content."""
        for payload in ("not JSON", "{}", None):
            with patch.object(gemini, "request_quiz", return_value=payload):
                with self.assertRaises(GenerationError):
                    gemini.generate_content("Text")

    def test_provider_failure(self):
        """Translate provider exceptions without leaking internal details."""
        with patch.object(
            gemini, "request_quiz", side_effect=RuntimeError("provider"),
        ):
            with self.assertRaises(GenerationError):
                gemini.generate_content("Text")


class GenerationTests(SimpleTestCase):
    """Check pipeline cleanup and capacity guard without external work."""

    def test_busy_slot(self):
        """Reject concurrent generation before starting any I/O."""
        with patch.object(generation, "GENERATION_SLOT") as slot:
            slot.acquire.return_value = False
            with patch.object(generation, "prepare_audio") as prepare:
                with self.assertRaises(GenerationError):
                    generation.generate_quiz(Mock(), VIDEO_URL)
                prepare.assert_not_called()
            slot.release.assert_not_called()

    def test_success_and_cleanup(self):
        """Remove temporary audio and save only validated output."""
        owner = Mock()
        data = quiz_data()
        prepare = Mock(return_value="audio.wav")
        save = Mock(return_value="quiz")
        with patch.multiple(
            generation, prepare_audio=prepare,
            transcribe_audio=Mock(return_value="Text"),
            generate_content=Mock(return_value=data), save_quiz=save,
        ):
            self.assertEqual(
                generation.generate_quiz(owner, VIDEO_URL), "quiz",
            )
        self.assertFalse(Path(prepare.call_args.args[1]).exists())
        save.assert_called_once_with(owner, VIDEO_URL, data)

    def test_failure_cleanup(self):
        """Release capacity and delete temporary files on failure."""
        with patch.object(
            generation, "prepare_audio", side_effect=VideoInputError("bad"),
        ) as prepare:
            with self.assertRaises(VideoInputError):
                generation.generate_quiz(Mock(), VIDEO_URL)
        self.assertFalse(Path(prepare.call_args.args[1]).exists())
        self.assertTrue(generation.GENERATION_SLOT.acquire(blocking=False))
        generation.GENERATION_SLOT.release()
