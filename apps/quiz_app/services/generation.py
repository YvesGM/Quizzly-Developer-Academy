"""Orchestrate the complete synchronous quiz generation pipeline."""
from tempfile import TemporaryDirectory
from threading import BoundedSemaphore

from ..exceptions import GenerationError
from .audio import prepare_audio
from .gemini import generate_content
from .persistence import save_quiz
from .transcription import transcribe_audio

GENERATION_SLOT = BoundedSemaphore(1)


def generate_quiz(owner, url):
    """Process one video, release resources and persist the validated quiz."""
    if not GENERATION_SLOT.acquire(blocking=False):
        raise GenerationError(
            "Another quiz is being generated. Please try again.",
        )
    try:
        with TemporaryDirectory(prefix="quizzly-") as directory:
            audio = prepare_audio(url, directory)
            transcript = transcribe_audio(audio)
        data = generate_content(transcript)
        return save_quiz(owner, url, data)
    finally:
        GENERATION_SLOT.release()
