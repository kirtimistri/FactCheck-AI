import yt_dlp
import os
import subprocess
import re
from typing import Tuple, Optional

class VideoProcessor:
    def __init__(self):
        self.ydl_opts = {
            'format': 'bestaudio/best',
            'postprocessors': [{
                'key': 'FFmpegExtractAudio',
                'preferredcodec': 'mp3',
                'preferredquality': '192',
            }],
            'quiet': True,
            'no_warnings': True,
            'extract_flat': False,
        }
    
    def download_audio(self, url: str) -> Tuple[str, str, Optional[int]]:
        """Download audio and return (audio_path, title, duration)"""
        try:
            with yt_dlp.YoutubeDL(self.ydl_opts) as ydl:
                info = ydl.extract_info(url, download=True)
                title = info.get('title', 'video')
                duration = info.get('duration')
                
                # Get the audio filename
                filename = ydl.prepare_filename(info)
                audio_file = filename.replace('.webm', '.mp3').replace('.m4a', '.mp3')
                
                # If the file doesn't exist with .mp3, find the actual file
                if not os.path.exists(audio_file):
                    for ext in ['.mp3', '.m4a', '.webm']:
                        test_file = filename.replace('.webm', ext).replace('.m4a', ext)
                        if os.path.exists(test_file):
                            audio_file = test_file
                            break
                
                return audio_file, title, duration
                
        except Exception as e:
            raise Exception(f"Failed to download video: {str(e)}")
    
    def extract_text_from_url(self, url: str) -> Tuple[str, str]:
        """Extract text content from URL if it's not a video"""
        # This is a fallback for article URLs
        try:
            import requests
            from bs4 import BeautifulSoup
            
            response = requests.get(url, timeout=30)
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Remove script and style elements
            for script in soup(["script", "style"]):
                script.decompose()
            
            text = soup.get_text(separator=' ', strip=True)
            title = soup.title.string if soup.title else "Article"
            
            # Clean up whitespace
            text = re.sub(r'\s+', ' ', text)
            
            return text, title
            
        except Exception as e:
            raise Exception(f"Failed to extract text from URL: {str(e)}")