class SpeechThrottle:
    """Decides whether a line should be spoken right now.

    Two rules:
      - nothing is spoken within min_gap_seconds of the previous
        utterance, so corrections never pile up;
      - the same line is not repeated within repeat_after_seconds, so a
        sustained mistake is mentioned again only occasionally rather
        than on a loop.
    """
    def __init__(self, min_gap_seconds: float = 4.0,
                 repeat_after_seconds: float = 12.0):
        self.min_gap_seconds = min_gap_seconds
        self.repeat_after_seconds = repeat_after_seconds
        
        self.last_text = None
        self.last_text_at = -1000.0
        self.last_spoken_at = -1000.0
        
    def should_speak(self, text: str, now: float) -> bool:
        if not text or not text.strip():
            return False
            
        if now - self.last_spoken_at < self.min_gap_seconds:
            return False
            
        if text == self.last_text and now - self.last_text_at < self.repeat_after_seconds:
            return False
            
        return True
        
    def mark_spoken(self, text: str, now: float) -> None:
        self.last_text = text
        self.last_text_at = now
        self.last_spoken_at = now
        
    def reset(self) -> None:
        self.last_text = None
        self.last_text_at = -1000.0
        self.last_spoken_at = -1000.0
