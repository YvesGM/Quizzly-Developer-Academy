"""Download and convert authorized YouTube audio in a temporary directory."""
import logging
import shutil
import subprocess
from pathlib import Path

from django.conf import settings

from ..exceptions import GenerationError, VideoInputError

logger = logging.getLogger(__name__)


def require_ffmpeg():
    """Check that the required system executable exists."""
    if not shutil.which("ffmpeg"):
        raise GenerationError("FFmpeg is not installed.")


def validate_metadata(info):
    """Reject playlists, streams and excessively long or empty videos."""
    duration = info.get("duration")
    if info.get("_type") == "playlist" or info.get("is_live") or not duration:
        raise VideoInputError({
            "url": "A playable non-live video is required.",
        })
    if duration > settings.MAX_VIDEO_DURATION_SECONDS:
        raise VideoInputError({
            "url": "Video exceeds the configured duration limit.",
        })


def download_options(directory):
    """Build bounded single-video audio download options."""
    return {
        "format": "bestaudio/best[height<=144]",
        "noplaylist": True,
        "outtmpl": str(Path(directory) / "source.%(ext)s"),
        "quiet": True,
        "no_warnings": True,
        "socket_timeout": 20,
        "retries": 1,
        "fragment_retries": 1,
        "max_filesize": 100 * 1024 * 1024,
        "js_runtimes": {"deno": {}},
    }


def download_source(url, directory):
    """Fetch metadata before downloading the audio stream."""
    from yt_dlp import YoutubeDL
    from yt_dlp.utils import DownloadError
    try:
        with YoutubeDL(download_options(directory)) as downloader:
            info = downloader.extract_info(url, download=False)
            validate_metadata(info)
            downloader.download([url])
    except DownloadError as exc:
        logger.warning("YouTube download failed: %s", type(exc).__name__)
        message = "YouTube audio could not be downloaded."
        raise VideoInputError({"url": message}) from exc
    return find_source(directory)


def find_source(directory):
    """Identify a completed source file."""
    files = [p for p in Path(directory).glob("source.*") if p.is_file()]
    files = [p for p in files if p.suffix not in {".part", ".ytdl", ".temp"}]
    if len(files) != 1:
        raise VideoInputError({"url": "No usable audio was downloaded."})
    return files[0]


def convert_audio(source, directory):
    """Convert the downloaded stream to mono 16 kHz PCM WAV."""
    output = Path(directory) / "audio.wav"
    command = [
        "ffmpeg", "-nostdin", "-v", "error", "-y", "-i", str(source),
        "-vn", "-ac", "1", "-ar", "16000", "-t",
        str(settings.MAX_VIDEO_DURATION_SECONDS), str(output),
    ]
    try:
        subprocess.run(command, check=True, capture_output=True, timeout=180)
    except (OSError, subprocess.SubprocessError) as exc:
        raise GenerationError("Audio conversion failed.") from exc
    return output


def prepare_audio(url, directory):
    """Validate the environment and prepare the audio for Whisper."""
    require_ffmpeg()
    return convert_audio(download_source(url, directory), directory)
