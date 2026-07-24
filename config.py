"""
Configuration management for Android app.
Uses a JSON config file for persistence.
"""

import json
from pathlib import Path
from dataclasses import dataclass, asdict
from typing import Optional


CONFIG_DIR = Path(__file__).parent.parent / "data"
CONFIG_FILE = CONFIG_DIR / "config.json"


@dataclass
class Config:
    """App configuration with sensible defaults."""

    # Rate limiting
    HOURLY_LIMIT: int = 5
    DAILY_LIMIT: int = 30
    COOLDOWN_SECONDS: int = 3600

    # Delay settings (seconds)
    ACTION_DELAY_MIN: int = 20
    ACTION_DELAY_MAX: int = 90
    KEYSTROKE_DELAY_MIN: float = 0.1
    KEYSTROKE_DELAY_MAX: float = 0.3

    # Search settings
    SEARCH_ENGINE: str = "https://www.google.com"
    SEARCH_DOMAIN_PATTERN: str = "facebook.com"

    # Scraping settings
    MAX_SCROLL_ATTEMPTS: int = 50
    SCROLL_PAUSE_MIN: float = 1.5
    SCROLL_PAUSE_MAX: float = 3.0

    # File paths (Android-friendly)
    LOG_DIR: str = "logs"
    STATE_DIR: str = "data"
    REPORT_DIR: str = "reports"

    def __post_init__(self):
        """Create directories if they don't exist."""
        for dir_name in [self.LOG_DIR, self.STATE_DIR, self.REPORT_DIR]:
            dir_path = Path(__file__).parent.parent / dir_name
            dir_path.mkdir(parents=True, exist_ok=True)

    @classmethod
    def load(cls) -> "Config":
        """Load config from JSON file, or create default."""
        if CONFIG_FILE.exists():
            try:
                with open(CONFIG_FILE, "r") as f:
                    data = json.load(f)
                return cls(**{k: v for k, v in data.items() if k in cls.__dataclass_fields__})
            except (json.JSONDecodeError, KeyError):
                return cls()
        return cls()

    def save(self):
        """Save current config to JSON file."""
        CONFIG_DIR.mkdir(parents=True, exist_ok=True)
        with open(CONFIG_FILE, "w") as f:
            json.dump(asdict(self), f, indent=2)


# Global config instance
config = Config.load()
