import os
import json
from dataclasses import dataclass, field
from typing import Optional
from pathlib import Path

from common.paths import align_data_path

@dataclass
class Preferences:
    goal: Optional[str] = None
    onboarded: bool = False
    voice_enabled: bool = True
    show_measurements: bool = False
    schema_version: int = 1

def preferences_path() -> Path:
    return align_data_path("preferences.json")

def load_preferences(path: Optional[Path] = None) -> Preferences:
    if path is None:
        path = preferences_path()
        
    try:
        if not os.path.exists(path):
            return Preferences()
            
        with open(path, 'r', encoding='utf-8') as f:
            data = json.load(f)
            
        if not isinstance(data, dict):
            return Preferences()
            
        defaults = Preferences()
        return Preferences(
            goal=data.get("goal") if isinstance(data.get("goal"), str) or data.get("goal") is None else defaults.goal,
            onboarded=data.get("onboarded", defaults.onboarded) if isinstance(data.get("onboarded"), bool) else defaults.onboarded,
            voice_enabled=data.get("voice_enabled", defaults.voice_enabled) if isinstance(data.get("voice_enabled"), bool) else defaults.voice_enabled,
            show_measurements=data.get("show_measurements", defaults.show_measurements) if isinstance(data.get("show_measurements"), bool) else defaults.show_measurements,
            schema_version=data.get("schema_version", defaults.schema_version) if isinstance(data.get("schema_version"), int) else defaults.schema_version,
        )
    except Exception:
        return Preferences()

def save_preferences(prefs: Preferences, path: Optional[Path] = None) -> bool:
    if path is None:
        path = preferences_path()
        
    try:
        temp_path = path.with_suffix(".json.tmp")
        # Ensure parent dir exists (user_data_path handles this normally, but just in case)
        temp_path.parent.mkdir(parents=True, exist_ok=True)
        
        with open(temp_path, 'w', encoding='utf-8') as f:
            json.dump({
                "goal": prefs.goal,
                "onboarded": prefs.onboarded,
                "voice_enabled": prefs.voice_enabled,
                "show_measurements": prefs.show_measurements,
                "schema_version": prefs.schema_version
            }, f, indent=4)
            f.flush()
            os.fsync(f.fileno())
            
        os.replace(temp_path, path)
        return True
    except Exception:
        # If temp file remains and replace failed, clean it up
        try:
            if 'temp_path' in locals() and os.path.exists(temp_path):
                os.remove(temp_path)
        except Exception:
            pass
        return False


@dataclass(frozen=True)
class Goal:
    key: str
    title: str
    blurb: str
    categories: tuple

GOALS = (
    Goal("strength", "Build strength",
         "Holds that ask something of you. Plank, Boat, Warrior.",
         ("strength", "standing", "balance")),
    Goal("flexibility", "Get flexible",
         "Folds and openers, held long enough to matter.",
         ("seated", "backbend", "floor")),
    Goal("daily", "Move every day",
         "A short, mixed practice you can do without planning it.",
         ("standing", "balance", "seated", "strength")),
    Goal("calm", "Wind down",
         "Slower, grounded shapes for the end of the day.",
         ("floor", "seated", "backbend")),
)

def get_goal(key: Optional[str]) -> Optional[Goal]:
    if key is None:
        return None
    for g in GOALS:
        if g.key == key:
            return g
    return None

def goal_categories(key: Optional[str]) -> tuple:
    g = get_goal(key)
    if g:
        return g.categories
    return ()
