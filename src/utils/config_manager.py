import yaml
import os
from pathlib import Path

class ConfigManager:
    def __init__(self, config_dir: str = "config"):
        self.config_dir = Path(config_dir)
        self.config_dir.mkdir(exist_ok=True)
        
        self.main_config_file = self.config_dir / "settings.yaml"
        self.config = self._load_or_create_config()
    
    def _load_or_create_config(self):
        default_config = {
            "voice": {
                "engine": "pyttsx3",
                "rate": 150,
                "volume": 0.9,
                "language": "en-US",
                "wake_word": "clamor"
            },
            "user": {
                "name": "User",
                "disabilities": ["limited_mobility", "no_hand_use"]
            }
        }
        
        if self.main_config_file.exists():
            with open(self.main_config_file, 'r') as f:
                return yaml.safe_load(f)
        else:
            with open(self.main_config_file, 'w') as f:
                yaml.dump(default_config, f, default_flow_style=False)
            return default_config
    
    def get(self, key: str, default=None):
        keys = key.split(".")
        value = self.config
        for k in keys:
            if isinstance(value, dict) and k in value:
                value = value[k]
            else:
                return default
        return value