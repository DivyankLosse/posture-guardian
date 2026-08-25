import os
import json
from pathlib import Path
from typing import Optional
from common.paths import align_data_path
from yoga.programmes.models import ProgrammeProgress, Programme

def progress_path() -> Path:
    return align_data_path("programme_progress.json")

def load_progress(path: Optional[Path] = None) -> ProgrammeProgress:
    if path is None:
        path = progress_path()
        
    try:
        if not os.path.exists(path):
            return ProgrammeProgress()
            
        with open(path, 'r', encoding='utf-8') as f:
            data = json.load(f)
            
        if not isinstance(data, dict):
            return ProgrammeProgress()
            
        raw = data.get("completed_days", []) if isinstance(data.get("completed_days"), list) else []
        return ProgrammeProgress(
            programme_id=data.get("programme_id") if isinstance(data.get("programme_id"), str) else None,
            completed_days=[i for i in raw if type(i) is int and i >= 0]
        )
    except Exception:
        return ProgrammeProgress()

def save_progress(progress: ProgrammeProgress, path: Optional[Path] = None) -> bool:
    """Callers MUST check the return value before telling the user a day was recorded."""
    if path is None:
        path = progress_path()
        
    try:
        temp_path = path.with_suffix(".json.tmp")
        temp_path.parent.mkdir(parents=True, exist_ok=True)
        
        with open(temp_path, 'w', encoding='utf-8') as f:
            json.dump({
                "programme_id": progress.programme_id,
                "completed_days": progress.completed_days
            }, f, indent=4)
            f.flush()
            os.fsync(f.fileno())
            
        os.replace(temp_path, path)
        return True
    except Exception:
        try:
            if 'temp_path' in locals() and os.path.exists(temp_path):
                os.remove(temp_path)
        except Exception:
            pass
        return False

def next_day_index(programme: Programme, progress: ProgrammeProgress) -> Optional[int]:
    """Lowest day index not in completed_days. None when all are done.
    Ignores completed indices that are out of range for this programme --
    a shortened programme must not strand the user."""
    completed = set(progress.completed_days)
    for i in range(len(programme.days)):
        if i not in completed:
            return i
    return None

def is_finished(programme: Programme, progress: ProgrammeProgress) -> bool:
    return next_day_index(programme, progress) is None

def mark_day_complete(progress: ProgrammeProgress, index: int) -> ProgrammeProgress:
    """Returns a NEW progress object; does not mutate the input.
    Recording the same day twice is a no-op, not a duplicate."""
    if index < 0:
        return progress
    new_completed = list(progress.completed_days)
    if index not in new_completed:
        new_completed.append(index)
    return ProgrammeProgress(
        programme_id=progress.programme_id,
        completed_days=new_completed
    )

def resolve_programme(programmes: dict[str, Programme], progress: ProgrammeProgress) -> Optional[Programme]:
    if not progress.programme_id:
        return None
    return programmes.get(progress.programme_id)

def days_completed(programme: Programme, progress: ProgrammeProgress) -> int:
    return sum(1 for idx in progress.completed_days if idx < len(programme.days))

def programmes_for_goal(programmes: dict[str, Programme], goal: Optional[str]) -> list[Programme]:
    """Goal-matching programmes first, in library order, then the rest in library order."""
    all_progs = list(programmes.values())
    if not goal:
        return all_progs
        
    matches = [p for p in all_progs if p.goal == goal]
    others = [p for p in all_progs if p.goal != goal]
    return matches + others

def select_programme(progress: ProgrammeProgress, pid: str) -> ProgrammeProgress:
    if progress.programme_id == pid:
        return progress
    return ProgrammeProgress(pid, [])
