from dataclasses import dataclass, field
from typing import Optional

@dataclass
class ProgrammeDay:
    label: str
    pose_ids: list[str]

    @property
    def is_rest(self) -> bool:
        return len(self.pose_ids) == 0

@dataclass
class Programme:
    programme_id: str
    title: str
    blurb: str
    goal: str
    days: list[ProgrammeDay]

@dataclass
class ProgrammeProgress:
    programme_id: Optional[str] = None
    completed_days: list[int] = field(default_factory=list)
