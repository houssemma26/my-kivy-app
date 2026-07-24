"""
Android Intent handling module.
Provides utilities for launching apps and handling deep links.
"""

import logging
from typing import Optional

logger = logging.getLogger(__name__)


class IntentHandler:
    """
    Handle Android Intents for launching apps and deep links.

    This module provides methods to:
    - Launch apps via package name
    - Open URLs in browsers
    - Handle deep links for specific apps
    - Share content between apps
    """

    # Common Android app packages
    PACKAGES = {
        "google_maps": "com.google.android.apps.maps",
        "facebook": "com.facebook.katana",
        "chrome": "com.android.chrome",
        "browser": "com.android.browser",
        "whatsapp": "com.whatsapp",
        "telegram": "org.telegram.messenger",
    }

    def __init__(self, gui=None):
        self.gui = gui

    def _log(self, message: str, level: str = "INFO"):
        logger.info(message)
        if self.gui:
            self.gui.log(message, level)

    @staticmethod
    def get_intent_action(action: str) -> str:
        """Get Android intent action string."""
        actions = {
            "view": "android.intent.action.VIEW",
            "send": "android.intent.action.SEND",
            "sendto": "android.intent.action.SENDTO",
            "dial": "android.intent.action.DIAL",
            "call": "android.intent.action.CALL",
            "edit": "android.intent.action.EDIT",
            "pick": "android.intent.action.PICK",
            "main": "android.intent.action.MAIN",
        }
        return actions.get(action, action)

    @staticmethod
    def build_deep_link(url: str) -> str:
        """
        Convert a web URL to a deep link for mobile apps.

        Example:
            https://facebook.com/page -> fb://page/page_id
        """
        if "facebook.com" in url:
            # Extract page slug from URL
            parts = url.rstrip("/").split("/")
            if len(parts) >= 4:
                page_slug = parts[-1]
                return f"fb://page/{page_slug}"
        elif "google.com/maps" in url:
            return url  # Google Maps URLs work directly

        return url

    @staticmethod
    def get_market_link(app_package: str) -> str:
        """Get Play Store link for an app."""
        return f"market://details?id={app_package}"

    @staticmethod
    def get_web_market_link(app_package: str) -> str:
        """Get web Play Store link for an app."""
        return f"https://play.google.com/store/apps/details?id={app_package}"


class ChromeAutomation:
    """
    Automate Chrome browser for web-based operations.
    Uses Chrome DevTools Protocol (CDP) for remote debugging.
    """

    def __init__(self, gui=None):
        self.gui = gui
        self.ws_url = None

    def _log(self, message: str, level: str = "INFO"):
        logger.info(message)
        if self.gui:
            self.gui.log(message, level)

    def connect_via_cdp(self, device_ip: str = "localhost", port: int = 9222) -> bool:
        """
        Connect to Chrome via Chrome DevTools Protocol.

        Requirements:
        - Chrome running with --remote-debugging-port=9222
        - Device accessible via network

        Returns:
            True if connected successfully
        """
        try:
            import httpx

            response = httpx.get(f"http://{device_ip}:{port}/json/version")
            data = response.json()
            self.ws_url = data.get("webSocketDebuggerUrl")

            if self.ws_url:
                self._log(f"Connected to Chrome CDP: {self.ws_url}", "SUCCESS")
                return True
            else:
                self._log("Could not get WebSocket URL", "ERROR")
                return False

        except Exception as e:
            self._log(f"CDP connection error: {e}", "ERROR")
            return False

    def navigate(self, url: str):
        """Navigate to a URL in Chrome."""
        if not self.ws_url:
            self._log("Not connected to Chrome", "ERROR")
            return

        try:
            import websocket
            import json

            ws = websocket.create_connection(self.ws_url)
            command = {
                "id": 1,
                "method": "Page.navigate",
                "params": {"url": url}
            }
            ws.send(json.dumps(command))
            result = ws.recv()
            ws.close()
            self._log(f"Navigated to: {url}")
        except Exception as e:
            self._log(f"Navigation error: {e}", "ERROR")

    def execute_script(self, script: str):
        """Execute JavaScript in Chrome."""
        if not self.ws_url:
            self._log("Not connected to Chrome", "ERROR")
            return

        try:
            import websocket
            import json

            ws = websocket.create_connection(self.ws_url)
            command = {
                "id": 1,
                "method": "Runtime.evaluate",
                "params": {"expression": script}
            }
            ws.send(json.dumps(command))
            result = ws.recv()
            ws.close()
            return json.loads(result)
        except Exception as e:
            self._log(f"Script execution error: {e}", "ERROR")
            return None
