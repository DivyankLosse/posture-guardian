from typing import Optional

TRANSITION_MS = 2000
TRANSITION_MS_VIEW_CHANGE = 12000

def transition_ms(from_view: str, to_view: str) -> int:
    if from_view == to_view:
        return TRANSITION_MS
    return TRANSITION_MS_VIEW_CHANGE
class Sequence:
    def __init__(self, day_index: int, pose_ids: list[str]):
        if not pose_ids:
            raise ValueError("Sequence cannot be created with an empty list of pose_ids")
        self.day_index = day_index
        self.pose_ids = pose_ids
        self._current_idx = 0

    @property
    def current_pose_id(self) -> Optional[str]:
        if self.is_finished:
            return None
        return self.pose_ids[self._current_idx]

    @property
    def position(self) -> tuple[int, int]:
        return min(self._current_idx + 1, len(self.pose_ids)), len(self.pose_ids)

    def advance(self) -> Optional[str]:
        if not self.is_finished:
            self._current_idx += 1
        return self.current_pose_id

    @property
    def is_finished(self) -> bool:
        return self._current_idx >= len(self.pose_ids)
