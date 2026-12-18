"""Local Whisper speech recognition."""
from functools import lru_cache
from threading import Lock

from django.conf import settings

from ..exceptions import GenerationError, VideoInputError

MODEL_LOCK = Lock()


@lru_cache(maxsize=1)
def load_model(name, device):
    """Load Whisper once per worker and configuration."""
    import whisper

    return whisper.load_model(name, device=device)


def transcribe_audio(path):
    """Transcribe speech locally and reject an empty transcript."""
    try:
        with MODEL_LOCK:
            model = load_model(settings.WHISPER_MODEL, settings.WHISPER_DEVICE)
            fp16 = settings.WHISPER_DEVICE.startswith("cuda")
            result = model.transcribe(str(path), fp16=fp16)
    except Exception as exc:
        raise GenerationError("Local transcription failed.") from exc
    text = result.get("text", "").strip()
    if not text:
        raise VideoInputError({"url": "The video contains no usable speech."})
    return text
