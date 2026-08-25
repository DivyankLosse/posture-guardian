import yaml
from common.preferences import GOALS
from yoga.programmes.models import Programme, ProgrammeDay

def load_programmes(yaml_path, pose_library) -> dict[str, Programme]:
    with open(yaml_path, 'r', encoding='utf-8') as f:
        data = yaml.safe_load(f) or {}

    valid_goal_keys = {g.key for g in GOALS}
    
    programmes = {}
    for prog_id, prog_data in data.items():
        title = prog_data.get("title", "")
        blurb = prog_data.get("blurb", "")
        goal = prog_data.get("goal")
        
        if goal not in valid_goal_keys:
            raise ValueError(f"Programme '{prog_id}' has unknown goal '{goal}'")
            
        days_data = prog_data.get("days", [])
        if not days_data:
            raise ValueError(f"Programme '{prog_id}' has no days")
            
        days = []
        for i, day_data in enumerate(days_data):
            label = day_data.get("label")
            if not label:
                raise ValueError(f"Programme '{prog_id}', day {i} missing label")
                
            pose_ids = day_data.get("poses", [])
            
            saw_side = False
            for pid in pose_ids:
                if pid not in pose_library:
                    raise ValueError(f"Programme '{prog_id}' references unknown pose '{pid}'")
                
                pose_meta = pose_library[pid]
                is_front = pose_meta.camera_view != "side"
                
                if not is_front:
                    saw_side = True
                elif saw_side:
                    raise ValueError(f"Programme '{prog_id}', day '{label}' has side-view pose before front-view pose '{pid}'")
            
            days.append(ProgrammeDay(label=label, pose_ids=pose_ids))
            
        programmes[prog_id] = Programme(
            programme_id=prog_id,
            title=title,
            blurb=blurb,
            goal=goal,
            days=days
        )
        
    return programmes
