import yaml

def load_config(path: str) -> dict:
    """
    Loads a YAML configuration file and returns it as a plain dictionary.
    """
    with open(path, "r") as f:
        return yaml.safe_load(f)
