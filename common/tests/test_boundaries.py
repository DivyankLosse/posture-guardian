import os
from pathlib import Path

def test_no_yoga_in_poise_client_src():
    """Verify that poise/, client/, and src/ do not import from yoga/."""
    project_root = Path(__file__).parent.parent.parent
    
    check_dirs = ["poise", "client", "src"]
    
    for d in check_dirs:
        dir_path = project_root / d
        if not dir_path.exists():
            continue
            
        for root, _, files in os.walk(dir_path):
            for file in files:
                if not file.endswith(".py"):
                    continue
                    
                file_path = Path(root) / file
                with open(file_path, "r", encoding="utf-8") as f:
                    content = f.read()
                    
                    lines = content.splitlines()
                    for idx, line in enumerate(lines):
                        stripped = line.strip()
                        if stripped.startswith("import yoga") or stripped.startswith("from yoga"):
                            assert False, f"Boundary violation in {file_path.relative_to(project_root)} line {idx+1}: {stripped}"
