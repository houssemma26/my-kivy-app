"""
Facebook outreach module for Android.
Uses HTTP requests with proper session management for sending DMs.
"""

import re
import json
import logging
import time
import random
from typing import Optional, Dict

import httpx

from core.config import config

logger = logging.getLogger(__name__)


class Outreach:
    """Handles Facebook outreach via HTTP requests."""

    def __init__(self, gui=None):
        self.gui = gui
        self.session = None
        self._setup_session()

    def _setup_session(self):
        """Initialize HTTP session with Facebook-compatible headers."""
        self.session = httpx.Client(
            headers={
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
                "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
                "Accept-Language": "en-US,en;q=0.5",
                "Accept-Encoding": "gzip, deflate, br",
                "Connection": "keep-alive",
                "Upgrade-Insecure-Requests": "1",
            },
            follow_redirects=True,
            timeout=30.0,
        )

    def _log(self, message: str, level: str = "INFO"):
        logger.info(message)
        if self.gui:
            self.gui.log(message, level)

    def _set_action(self, text: str):
        if self.gui:
            self.gui.set_action(text)

    def find_facebook_page(self, business_name: str, city: str) -> Optional[str]:
        """
        Search Google for a business's Facebook page URL.
        Returns the Facebook URL if found, None otherwise.
        """
        try:
            search_query = f'"{business_name}" "{city}" facebook'
            search_url = f"{config.SEARCH_ENGINE}/search?q={search_query}"

            self._log(f"Searching Facebook for: {business_name}")
            self._set_action(f"Finding Facebook: {business_name}")

            # Add random delay to appear human
            delay = random.uniform(8, 15)
            time.sleep(delay)

            response = self.session.get(search_url)
            response.raise_for_status()

            # Extract Facebook link from search results
            facebook_url = self._extract_facebook_link(response.text)

            if facebook_url:
                self._log(f"Found Facebook: {facebook_url}", "SUCCESS")
                return facebook_url
            else:
                self._log(f"No Facebook found for: {business_name}", "WARNING")
                return None

        except Exception as e:
            self._log(f"Facebook search error for {business_name}: {e}", "ERROR")
            return None

    def _extract_facebook_link(self, html: str) -> Optional[str]:
        """Extract valid Facebook page URL from HTML."""
        # Patterns to find Facebook links
        patterns = [
            r'href="(https?://(?:www\.)?facebook\.com/[^"]+)"',
            r'href="(https?://fb\.com/[^"]+)"',
        ]

        skip_patterns = [
            "facebook.com/login",
            "facebook.com/sharer",
            "facebook.com/dialog",
            "facebook.com/plugins",
            "facebook.com/widgets",
            "facebook.com/videos/",
            "facebook.com/groups/",
            "facebook.com/posts/",
            "facebook.com/watch/",
            "facebook.com/events/",
            "facebook.com/marketplace/",
            "facebook.com/stories/",
            "webcache",
            "translate.google",
            "google.com/search",
            "google.com/url",
        ]

        valid_patterns = [
            "facebook.com/",
            "fb.com/",
        ]

        for pattern in patterns:
            matches = re.findall(pattern, html, re.IGNORECASE)
            for url in matches:
                # Skip invalid patterns
                if any(skip in url for skip in skip_patterns):
                    continue

                # Must be a valid page URL
                if any(valid in url for valid in valid_patterns):
                    # Clean up the URL
                    url = url.split("?")[0].split("#")[0]
                    return url

        return None

    def send_dm(self, facebook_url: str, message: str) -> Dict:
        """
        Send a direct message to a Facebook page.

        NOTE: This is a simplified version. In production, you would need:
        1. Facebook session cookies (from manual login)
        2. CSRF token extraction
        3. Proper API endpoints

        Returns: {"sent": bool, "action": str}
        """
        result = {"sent": False, "action": "not_implemented"}

        try:
            self._log(f"Attempting DM to: {facebook_url}")
            self._set_action(f"Sending DM to: {facebook_url}")

            # For production use, implement the full DM flow:
            # 1. Load the Facebook page
            # 2. Extract the page ID
            # 3. Get CSRF token
            # 4. Send message via Facebook's internal API

            # For now, log that manual intervention is needed
            self._log(
                "DM sending requires Facebook session authentication. "
                "Please use the Login mode to authenticate first.",
                "WARNING"
            )
            result["action"] = "requires_login"

        except Exception as e:
            self._log(f"DM error: {e}", "ERROR")
            result["action"] = f"error: {str(e)[:50]}"

        return result

    def close(self):
        """Close the HTTP session."""
        if self.session:
            self.session.close()
