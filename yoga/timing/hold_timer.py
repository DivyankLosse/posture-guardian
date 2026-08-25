class HoldTimer:
    def __init__(self, hold_seconds: float):
        self.hold_seconds = hold_seconds
        self.banked = 0.0
        self.segment_start = None

    def update(self, is_holding: bool, now: float) -> None:
        if is_holding and self.segment_start is None:
            self.segment_start = now
        elif not is_holding and self.segment_start is not None:
            self.banked += (now - self.segment_start)
            self.segment_start = None

    @property
    def elapsed_seconds(self) -> float:
        return self.banked

    def elapsed_at(self, now: float) -> float:
        if self.segment_start is not None:
            return self.banked + (now - self.segment_start)
        return self.banked

    @property
    def is_paused(self) -> bool:
        return self.segment_start is None

    def is_complete(self, now: float) -> bool:
        return self.elapsed_at(now) >= self.hold_seconds

    def reset(self) -> None:
        self.banked = 0.0
        self.segment_start = None
