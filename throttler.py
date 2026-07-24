"""
Rate limiting and pacing controller.
Manages action pacing, rolling window counters, and hard stops.
"""

import json
import time
import random
import logging
from pathlib import Path
from datetime import datetime
from typing import List

from core.config import config

logger = logging.getLogger(__name__)


class Throttler:
    """Manages rate limiting with hourly and daily windows."""

    def __init__(self):
        self._ensure_state_dir()
        self.state = self._load_state()

    def _ensure_state_dir(self):
        state_dir = Path(__file__).parent.parent / config.STATE_DIR
        state_dir.mkdir(parents=True, exist_ok=True)

    def _get_state_file(self) -> Path:
        return Path(__file__).parent.parent / config.STATE_DIR / "throttler_state.json"

    def _load_state(self) -> dict:
        state_file = self._get_state_file()
        if state_file.exists():
            try:
                with open(state_file, "r") as f:
                    return json.load(f)
            except (json.JSONDecodeError, IOError):
                logger.warning("Corrupted state file, initializing fresh state")
        return {"timestamps": [], "daily_count": 0, "last_daily_reset": None}

    def _save_state(self):
        state_file = self._get_state_file()
        with open(state_file, "w") as f:
            json.dump(self.state, f, indent=2)

    def _cleanup_old_timestamps(self, window_seconds: int) -> List[float]:
        cutoff = time.time() - window_seconds
        self.state["timestamps"] = [
            ts for ts in self.state["timestamps"] if ts > cutoff
        ]
        return self.state["timestamps"]

    def _reset_daily_if_needed(self):
        today = datetime.now().strftime("%Y-%m-%d")
        if self.state.get("last_daily_reset") != today:
            self.state["daily_count"] = 0
            self.state["last_daily_reset"] = today
            self._save_state()

    def record_action(self):
        """Record an action and update counters."""
        self._reset_daily_if_needed()
        self.state["timestamps"].append(time.time())
        self.state["daily_count"] += 1
        self._save_state()
        logger.info(
            f"Action recorded. Hourly: {self.get_hourly_count()}, "
            f"Daily: {self.state['daily_count']}"
        )

    def get_hourly_count(self) -> int:
        """Get number of actions in the last hour."""
        return len(self._cleanup_old_timestamps(3600))

    def get_daily_count(self) -> int:
        """Get today's action count."""
        self._reset_daily_if_needed()
        return self.state["daily_count"]

    def is_hourly_limit_reached(self) -> bool:
        return self.get_hourly_count() >= config.HOURLY_LIMIT

    def is_daily_limit_reached(self) -> bool:
        return self.get_daily_count() >= config.DAILY_LIMIT

    def get_state_summary(self) -> dict:
        """Return current throttler state for UI display."""
        return {
            "hourly_count": self.get_hourly_count(),
            "daily_count": self.get_daily_count(),
            "hourly_limit": config.HOURLY_LIMIT,
            "daily_limit": config.DAILY_LIMIT,
        }

    def wait_random_delay(self):
        """Wait a random delay between actions."""
        delay = random.uniform(config.ACTION_DELAY_MIN, config.ACTION_DELAY_MAX)
        logger.info(f"Pacing delay: {delay:.1f}s before next action")
        time.sleep(delay)
