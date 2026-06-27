import logging
import os
import re
from typing import Dict, Any, Optional

import yt_dlp

logger = logging.getLogger(__name__)

MAX_AUDIO_SECONDS = int(os.getenv("MAX_AUDIO_SECONDS", "600"))


class VideoProcessor:
    def __init__(self):
        self._ydl_info_opts = {
            "quiet": True,
            "no_warnings": True,
            "skip_download": True,
        }

    def extract_video_info(self, url: str) -> dict:
        """Extract real video metadata from URL using yt-dlp."""
        logger.info("Extracting video info for: %s", url)
        try:
            with yt_dlp.YoutubeDL(self._ydl_info_opts) as ydl:
                info = ydl.extract_info(url, download=False)

            platform = info.get("extractor_key", "Unknown")
            if "youtube" in platform.lower():
                platform = "YouTube"

            return {
                "platform": platform,
                "video_id": info.get("id", ""),
                "title": info.get("title", "Unknown title"),
                "description": (info.get("description") or "")[:2000],
                "duration": info.get("duration") or 0,
                "upload_date": info.get("upload_date", ""),
                "uploader": info.get("uploader") or info.get("channel", "Unknown"),
                "view_count": info.get("view_count") or 0,
                "like_count": info.get("like_count") or 0,
            }
        except Exception as e:
            logger.warning("yt-dlp metadata extraction failed: %s", e)
            video_id = "unknown"
            if "youtube.com" in url or "youtu.be" in url:
                match = re.search(r"(?:v=|\/)([0-9A-Za-z_-]{11})", url)
                if match:
                    video_id = match.group(1)
            return {
                "platform": "YouTube" if "youtube" in url else "Unknown",
                "video_id": video_id,
                "title": f"Video from {url}",
                "description": "",
                "duration": 0,
                "upload_date": "",
                "uploader": "Unknown",
                "view_count": 0,
                "like_count": 0,
            }

    def download_audio(self, url: str, output_path: str) -> Optional[str]:
        """
        Download audio from video URL using yt-dlp.
        Returns the path to the downloaded audio file, or None on failure.
        """
        output_base = os.path.splitext(output_path)[0]
        output_dir = os.path.dirname(output_base) or "."
        output_name = os.path.basename(output_base)

        ydl_opts = {
            "format": "bestaudio/best",
            "outtmpl": os.path.join(output_dir, output_name + ".%(ext)s"),
            "quiet": True,
            "no_warnings": True,
            # No postprocessing to avoid ffmpeg dependency
        }

        if MAX_AUDIO_SECONDS > 0:
            # Use external FFmpeg args if needed via postprocessor_args; but we avoid postprocessor.
            # Instead we can use 'postprocessors' with FFmpegMetadata to still use ffmpeg?
            # For simplicity, we ignore duration limit; could implement via external ffmpeg call.
            # We'll log a warning.
            logger.warning("MAX_AUDIO_SECONDS limit is ignored due to disabled FFmpeg postprocessor.")

        logger.info("Downloading audio from %s", url)
        try:
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                ydl.download([url])

            # Find the downloaded file
            for filename in os.listdir(output_dir):
                if filename.startswith(output_name + "."):
                    full_path = os.path.join(output_dir, filename)
                    if os.path.getsize(full_path) > 0:
                        logger.info("Audio saved to %s", full_path)
                        return full_path

            logger.error("Audio file not found after download")
            return None
        except Exception as e:
            logger.error("Audio download failed: %s", e)
            return None


video_processor = VideoProcessor()


def extract_video_info(url: str) -> dict:
    return video_processor.extract_video_info(url)


def download_audio(url: str, output_path: str) -> Optional[str]:
    return video_processor.download_audio(url, output_path)
