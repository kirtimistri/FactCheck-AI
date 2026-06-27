import logging
import os
from typing import Dict, Any, Optional

logger = logging.getLogger(__name__)

WHISPER_MODEL = os.getenv("WHISPER_MODEL", "base")
WHISPER_DEVICE = os.getenv("WHISPER_DEVICE", "cpu")
WHISPER_COMPUTE_TYPE = os.getenv("WHISPER_COMPUTE_TYPE", "int8")


class Transcriber:
    def __init__(self):
        self._model = None

    def _get_model(self):
        if self._model is None:
            from faster_whisper import WhisperModel

            logger.info(
                "Loading Whisper model '%s' on %s", WHISPER_MODEL, WHISPER_DEVICE
            )
            self._model = WhisperModel(
                WHISPER_MODEL,
                device=WHISPER_DEVICE,
                compute_type=WHISPER_COMPUTE_TYPE,
            )
        return self._model

    def transcribe_audio(self, audio_file_path: str, language: str = "en") -> dict:
        """Transcribe audio file to text using faster-whisper."""
        if not os.path.exists(audio_file_path):
            raise FileNotFoundError(f"Audio file not found: {audio_file_path}")

        if os.path.getsize(audio_file_path) == 0:
            raise ValueError(f"Audio file is empty: {audio_file_path}")

        logger.info("Transcribing %s (language hint: %s)", audio_file_path, language)

        model = self._get_model()
        lang_hint = None if language in ("auto", "both") else language

        segments_iter, info = model.transcribe(
            audio_file_path,
            language=lang_hint,
            beam_size=5,
            vad_filter=True,
        )

        segments = []
        text_parts = []
        total_logprob = 0.0
        segment_count = 0

        for segment in segments_iter:
            segments.append(
                {
                    "text": segment.text.strip(),
                    "start": round(segment.start, 2),
                    "end": round(segment.end, 2),
                    "confidence": round(max(0.0, 1.0 + segment.avg_logprob), 2),
                }
            )
            text_parts.append(segment.text.strip())
            total_logprob += segment.avg_logprob
            segment_count += 1

        transcript_text = " ".join(text_parts).strip()
        detected_language = info.language or language
        avg_confidence = (
            round(max(0.3, min(0.99, 1.0 + total_logprob / segment_count)), 2)
            if segment_count > 0
            else 0.5
        )

        logger.info(
            "Transcription complete: %d words, language=%s",
            len(transcript_text.split()),
            detected_language,
        )

        return {
            "text": transcript_text,
            "language": detected_language,
            "confidence": avg_confidence,
            "word_count": len(transcript_text.split()),
            "duration": round(info.duration, 2) if info.duration else 0.0,
            "segments": segments,
        }


transcriber = Transcriber()
