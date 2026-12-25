from abc import ABC, abstractmethod
from typing import Tuple, Dict, Any, Optional

class VoiceProvider(ABC):
    @abstractmethod
    def generate_voice(self, text: str, language_code: str, voice_id: Optional[str] = None) -> Tuple[bool, bytes, str, Dict[str, Any]]:
        """
        Generate voice audio from text.
        
        Args:
            text: The text to synthesize.
            language_code: BCP-47 style language code (e.g. 'hi-IN', 'en-IN')
            voice_id: Provider-specific voice identifier.
            
        Returns:
            Tuple containing:
            - success (bool)
            - audio_bytes (bytes)
            - content_type (str, e.g., 'audio/mpeg')
            - metadata (Dict with keys: provider, language, voice_id, audio_format, error_message)
        """
        pass
