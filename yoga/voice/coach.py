import logging

from PySide6.QtTextToSpeech import QTextToSpeech, QVoice

logger = logging.getLogger(__name__)


class VoiceCoach:
    """Thin wrapper over QTextToSpeech. Never raises: if speech is
    unavailable the app must carry on silently."""

    def __init__(self):
        self._tts = None
        self._available = False

        # Creating the engine is the only step that decides availability.
        try:
            self._tts = QTextToSpeech()
            if self._tts.state() == QTextToSpeech.State.Error:
                logger.warning("Text-to-speech engine reported an error state.")
                self._tts = None
                return
            self._available = True
        except Exception as exc:
            logger.warning("Text-to-speech unavailable: %s", exc)
            self._tts = None
            self._available = False
            return

        # Voice and rate are cosmetic. They are deliberately in their own
        # try/except: a failure choosing a nicer voice must never disable
        # speech altogether, which is what a single combined block did.
        try:
            voices = self._tts.availableVoices()
            preferred = None
            for v in voices:
                if v.gender() == QVoice.Gender.Female or "Zira" in v.name():
                    preferred = v
                    break
            if preferred is not None:
                self._tts.setVoice(preferred)
            elif voices:
                self._tts.setVoice(voices[0])
            # Default TTS pace is too brisk for instructions you are meant to
            # act on while holding a pose.
            self._tts.setRate(-0.2)
        except Exception as exc:
            logger.warning("Falling back to the default voice: %s", exc)

    @property
    def available(self) -> bool:
        return self._available

    def say(self, text: str) -> None:
        if not self._available or not text or not text.strip():
            return
            
        try:
            if self._tts.state() == QTextToSpeech.State.Speaking:
                self._tts.stop()
            self._tts.say(text)
        except Exception:
            pass

    def stop(self) -> None:
        if self._available and self._tts:
            try:
                self._tts.stop()
            except Exception:
                pass
                
    def shutdown(self) -> None:
        if self._available and self._tts:
            try:
                self._tts.stop()
            except Exception:
                pass
            self._tts = None
            self._available = False
