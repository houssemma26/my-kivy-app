"""
Appium integration for native Android automation.
Provides wrapper classes for controlling Android apps via Appium.
"""

import logging
import time
from typing import Optional, Dict
from pathlib import Path

logger = logging.getLogger(__name__)


class AppiumDriver:
    """
    Wrapper for Appium WebDriver to automate native Android apps.

    This module provides integration with Appium for controlling:
    - Google Maps app (for scraping)
    - Facebook app (for sending DMs)
    - Chrome browser (for web-based operations)

    Requirements:
    - Appium Server running on localhost:4723
    - Android device connected via USB or emulator running
    - Appium Python client installed: pip install Appium-Python-Client
    """

    def __init__(self, gui=None):
        self.gui = gui
        self.driver = None
        self._connected = False

    def _log(self, message: str, level: str = "INFO"):
        logger.info(message)
        if self.gui:
            self.gui.log(message, level)

    def connect(self, platform_name: str = "Android", **kwargs) -> bool:
        """
        Connect to an Android device via Appium.

        Args:
            platform_name: "Android" or "iOS"
            **kwargs: Additional desired capabilities

        Returns:
            True if connected successfully
        """
        try:
            from appium import webdriver
            from appium.options.android import UiAutomator2Options

            options = UiAutomator2Options()
            options.platform_name = platform_name
            options.device_name = kwargs.get("device_name", "Android Device")
            options.app_package = kwargs.get("app_package", "")
            options.app_activity = kwargs.get("app_activity", "")
            options.automation_name = "UiAutomator2"
            options.no_reset = True  # Keep app state

            # Add common options
            options.set_capability("autoGrantPermissions", True)
            options.set_capability("newCommandTimeout", 300)

            # Override with any custom capabilities
            for key, value in kwargs.items():
                options.set_capability(key, value)

            self.driver = webdriver.Remote(
                command_executor=kwargs.get("server_url", "http://localhost:4723"),
                options=options,
            )
            self._connected = True
            self._log("Connected to Android device via Appium", "SUCCESS")
            return True

        except ImportError:
            self._log(
                "Appium Python client not installed. "
                "Install with: pip install Appium-Python-Client",
                "ERROR"
            )
            return False
        except Exception as e:
            self._log(f"Appium connection error: {e}", "ERROR")
            return False

    def disconnect(self):
        """Disconnect from the device."""
        if self.driver:
            try:
                self.driver.quit()
            except Exception:
                pass
            self.driver = None
            self._connected = False
            self._log("Disconnected from Android device")

    def launch_app(self, app_package: str, app_activity: str = ""):
        """Launch a specific app on the device."""
        if not self._connected:
            self._log("Not connected to device", "ERROR")
            return

        try:
            if app_activity:
                self.driver.start_activity(app_package, app_activity)
            else:
                self.driver.activate_app(app_package)
            self._log(f"Launched app: {app_package}")
        except Exception as e:
            self._log(f"Error launching app: {e}", "ERROR")

    def find_element(self, strategy: str, value: str):
        """Find an element on the screen."""
        from appium.webdriver.common.appiumby import AppiumBy

        strategies = {
            "id": AppiumBy.ID,
            "class": AppiumBy.CLASS_NAME,
            "xpath": AppiumBy.XPATH,
            "accessibility_id": AppiumBy.ACCESSIBILITY_ID,
            "uiautomator": AppiumBy.ANDROID_UIAUTOMATOR,
        }

        by = strategies.get(strategy, AppiumBy.XPATH)
        return self.driver.find_element(by, value)

    def find_elements(self, strategy: str, value: str):
        """Find multiple elements on the screen."""
        from appium.webdriver.common.appiumby import AppiumBy

        strategies = {
            "id": AppiumBy.ID,
            "class": AppiumBy.CLASS_NAME,
            "xpath": AppiumBy.XPATH,
            "accessibility_id": AppiumBy.ACCESSIBILITY_ID,
            "uiautomator": AppiumBy.ANDROID_UIAUTOMATOR,
        }

        by = strategies.get(strategy, AppiumBy.XPATH)
        return self.driver.find_elements(by, value)

    def tap(self, x: int, y: int):
        """Tap at specific coordinates."""
        from appium.webdriver.common.touch_action import TouchAction
        action = TouchAction(self.driver)
        action.tap(x=x, y=y).perform()

    def swipe(self, start_x: int, start_y: int, end_x: int, end_y: int, duration: int = 500):
        """Swipe from one point to another."""
        self.driver.swipe(start_x, start_y, end_x, end_y, duration)

    def press_key(self, key_code: str):
        """Press a device key (e.g., KEYCODE_BACK, KEYCODE_HOME)."""
        self.driver.press_keycode(key_code)

    def wait_for_element(self, strategy: str, value: str, timeout: int = 10):
        """Wait for an element to appear."""
        from selenium.webdriver.support.ui import WebDriverWait
        from selenium.webdriver.support import expected_conditions as EC
        from appium.webdriver.common.appiumby import AppiumBy

        strategies = {
            "id": AppiumBy.ID,
            "class": AppiumBy.CLASS_NAME,
            "xpath": AppiumBy.XPATH,
            "accessibility_id": AppiumBy.ACCESSIBILITY_ID,
        }

        by = strategies.get(strategy, AppiumBy.XPATH)
        return WebDriverWait(self.driver, timeout).until(
            EC.presence_of_element_located((by, value))
        )

    def screenshot(self, filename: str = "screenshot.png") -> str:
        """Take a screenshot and save it."""
        screenshot_dir = Path(__file__).parent.parent / "screenshots"
        screenshot_dir.mkdir(exist_ok=True)
        filepath = screenshot_dir / filename
        self.driver.save_screenshot(str(filepath))
        self._log(f"Screenshot saved: {filepath}")
        return str(filepath)

    @property
    def is_connected(self) -> bool:
        return self._connected and self.driver is not None


class GoogleMapsAutomation:
    """Automate Google Maps app for business scraping."""

    def __init__(self, driver: AppiumDriver):
        self.driver = driver
        self.app_package = "com.google.android.apps.maps"
        self.app_activity = "com.google.android.maps.MapsActivity"

    def search_businesses(self, query: str) -> list:
        """Search for businesses in Google Maps app."""
        if not self.driver.is_connected:
            return []

        try:
            # Launch Google Maps
            self.driver.launch_app(self.app_package, self.app_activity)
            time.sleep(3)

            # Tap search bar
            search_bar = self.driver.find_element(
                "uiautomator",
                'new UiSelector().resourceId("com.google.android.apps.maps:id/search_bar")'
            )
            search_bar.click()
            time.sleep(1)

            # Type search query
            search_input = self.driver.find_element(
                "uiautomator",
                'new UiSelector().resourceId("com.google.android.apps.maps:id/search_src_text")'
            )
            search_input.send_keys(query)
            time.sleep(1)

            # Press enter/search
            self.driver.press_keycode("KEYCODE_ENTER")
            time.sleep(5)

            # Extract business names from results
            businesses = []
            results = self.driver.find_elements(
                "uiautomator",
                'new UiSelector().resourceId("com.google.android.apps.maps:id/heading")'
            )

            for result in results[:20]:  # Limit to first 20
                try:
                    name = result.text
                    if name:
                        businesses.append({"name": name, "city": query.split(" in ")[-1] if " in " in query else ""})
                except Exception:
                    continue

            return businesses

        except Exception as e:
            logger.error(f"Google Maps automation error: {e}")
            return []


class FacebookAutomation:
    """Automate Facebook app for sending DMs."""

    def __init__(self, driver: AppiumDriver):
        self.driver = driver
        self.app_package = "com.facebook.katana"
        self.app_activity = "com.facebook.katana.LoginActivity"

    def send_dm(self, page_url: str, message: str) -> dict:
        """Send a direct message to a Facebook page."""
        result = {"sent": False, "action": "not_implemented"}

        if not self.driver.is_connected:
            result["action"] = "not_connected"
            return result

        try:
            # Launch Facebook
            self.driver.launch_app(self.app_package)
            time.sleep(3)

            # Navigate to the page (requires page ID extraction)
            # This is a simplified version - production would need
            # proper page ID extraction and navigation

            self._log("Facebook DM automation requires additional setup")
            self._log("Please use the web-based approach for production use")

            result["action"] = "requires_web_approach"

        except Exception as e:
            logger.error(f"Facebook automation error: {e}")
            result["action"] = f"error: {str(e)[:50]}"

        return result

    def _log(self, message: str, level: str = "INFO"):
        logger.info(message)
