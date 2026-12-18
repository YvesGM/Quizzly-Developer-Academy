"""Audio download and conversion tests without network or subprocess I/O."""
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock, patch

from django.test import SimpleTestCase, override_settings
from yt_dlp.utils import DownloadError

from apps.quiz_app.exceptions import GenerationError, VideoInputError
from apps.quiz_app.services import audio

from .fixtures import VIDEO_URL


class AudioTests(SimpleTestCase):
    """Check metadata validation, temporary files and failure handling."""

    def test_ffmpeg_required(self):
        """Report a missing executable before attempting conversion."""
        with patch.object(audio.shutil, "which", return_value=None):
            with self.assertRaises(GenerationError):
                audio.require_ffmpeg()
        with patch.object(audio.shutil, "which", return_value="/test/ffmpeg"):
            audio.require_ffmpeg()

    @override_settings(MAX_VIDEO_DURATION_SECONDS=60)
    def test_invalid_metadata(self):
        """Reject playlists, live streams, missing duration and long videos."""
        cases = [{"_type": "playlist"}, {"is_live": True, "duration": 30},
                 {"duration": 0}, {"duration": 61}]
        for info in cases:
            with self.subTest(info=info), self.assertRaises(VideoInputError):
                audio.validate_metadata(info)
        audio.validate_metadata({"duration": 60})

    def test_find_source(self):
        """Ignore partial downloads and require exactly one completed file."""
        with TemporaryDirectory() as directory:
            path = Path(directory)
            (path / "source.webm.part").touch()
            with self.assertRaises(VideoInputError):
                audio.find_source(directory)
            source = path / "source.webm"
            source.touch()
            self.assertEqual(audio.find_source(directory), source)
            (path / "source.m4a").touch()
            with self.assertRaises(VideoInputError):
                audio.find_source(directory)

    def test_download(self):
        """Request metadata and download only the validated video."""
        with TemporaryDirectory() as directory, \
             patch("yt_dlp.YoutubeDL") as client:
            source = Path(directory) / "source.webm"
            source.touch()
            downloader = client.return_value.__enter__.return_value
            downloader.extract_info.return_value = {"duration": 10}
            self.assertEqual(
                audio.download_source(VIDEO_URL, directory), source,
            )
            downloader.extract_info.assert_called_once_with(
                VIDEO_URL, download=False,
            )
            downloader.download.assert_called_once_with([VIDEO_URL])
            self.assertTrue(client.call_args.args[0]["noplaylist"])

    def test_download_failure(self):
        """Translate downloader errors into a client-facing video error."""
        with TemporaryDirectory() as directory, \
             patch("yt_dlp.YoutubeDL") as client:
            downloader = client.return_value.__enter__.return_value
            downloader.extract_info.side_effect = DownloadError("Unavailable")
            with self.assertRaises(VideoInputError):
                audio.download_source(VIDEO_URL, directory)
            downloader.download.assert_not_called()

    def test_conversion(self):
        """Build a bounded FFmpeg command producing mono 16 kHz audio."""
        with TemporaryDirectory() as directory, \
             patch.object(audio.subprocess, "run") as run:
            source = Path(directory) / "source.webm"
            output = audio.convert_audio(source, directory)
            self.assertEqual(output, Path(directory) / "audio.wav")
            command = run.call_args.args[0]
            self.assertEqual(command[0], "ffmpeg")
            self.assertIn("16000", command)
            self.assertTrue(run.call_args.kwargs["check"])

    def test_conversion_failure(self):
        """Translate subprocess failures into generation errors."""
        errors = (
            OSError("Missing"), subprocess.CalledProcessError(1, "ffmpeg"),
        )
        for error in errors:
            with patch.object(audio.subprocess, "run", side_effect=error):
                with self.assertRaises(GenerationError):
                    audio.convert_audio("source.webm", "/tmp")

    def test_prepare_audio(self):
        """Ensure the pipeline checks FFmpeg, downloads and converts."""
        require = Mock()
        download = Mock(return_value="source.webm")
        convert = Mock(return_value="audio.wav")
        with patch.multiple(
            audio, require_ffmpeg=require, download_source=download,
            convert_audio=convert,
        ):
            result = audio.prepare_audio(VIDEO_URL, "tmp")
        self.assertEqual(result, "audio.wav")
        require.assert_called_once_with()
        download.assert_called_once_with(VIDEO_URL, "tmp")
        convert.assert_called_once_with("source.webm", "tmp")
