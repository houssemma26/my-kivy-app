"""
Business Outreach Automation - Android App
Main entry point using KivyMD framework.
"""

import os
import sys
from pathlib import Path

from kivy.lang import Builder
from kivy.properties import StringProperty, NumericProperty, BooleanProperty
from kivy.clock import Clock
from kivy.core.window import Window

from kivymd.app import MDApp
from kivymd.uix.screen import MDScreen
from kivymd.uix.screenmanager import MDScreenManager
from kivymd.uix.boxlayout import MDBoxLayout
from kivymd.uix.gridlayout import MDGridLayout
from kivymd.uix.card import MDCard
from kivymd.uix.label import MDLabel
from kivymd.uix.button import MDButton, MDButtonText
from kivymd.uix.textfield import MDTextField, MDTextFieldHintText
from kivymd.uix.list import MDListItem, MDListItemHeadlineText, MDListItemSupportingText
from kivymd.uix.toolbar import MDTopAppBar
from kivymd.uix.navigationbar import MDNavigationBar, MDNavigationItem, MDNavigationItemIcon, MDNavigationItemLabel
from kivymd.uix.dialog import MDDialog
from kivymd.uix.button import MDButton, MDButtonText

from core.config import config
from core.pipeline import Pipeline
from core.throttler import Throttler


class HomeScreen(MDScreen):
    """Main dashboard screen with controls and live stats."""

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.app = MDApp.get_running_app()

    def start_pipeline(self):
        niche = self.ids.niche_field.text.strip()
        city = self.ids.city_field.text.strip()
        message = self.ids.message_field.text.strip()

        if not niche or not city:
            self.app.show_dialog("Input Required", "Please enter both niche and city.")
            return

        if not message:
            self.app.show_dialog("Input Required", "Please enter a message template.")
            return

        self.app.start_automation(niche, city, message)

    def stop_pipeline(self):
        self.app.stop_automation()


class SettingsScreen(MDScreen):
    """Settings and configuration screen."""

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def load_settings(self):
        self.ids.hourly_limit.text = str(config.HOURLY_LIMIT)
        self.ids.daily_limit.text = str(config.DAILY_LIMIT)
        self.ids.delay_min.text = str(config.ACTION_DELAY_MIN)
        self.ids.delay_max.text = str(config.ACTION_DELAY_MAX)

    def save_settings(self):
        try:
            config.HOURLY_LIMIT = int(self.ids.hourly_limit.text)
            config.DAILY_LIMIT = int(self.ids.daily_limit.text)
            config.ACTION_DELAY_MIN = float(self.ids.delay_min.text)
            config.ACTION_DELAY_MAX = float(self.ids.delay_max.text)
            config.save()
            self.app.show_dialog("Saved", "Settings saved successfully.")
        except ValueError:
            self.app.show_dialog("Error", "Please enter valid numbers.")


class LogsScreen(MDScreen):
    """Live logs and history screen."""

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def clear_logs(self):
        self.ids.log_text.text = ""

    def append_log(self, message, level="INFO"):
        colors = {
            "INFO": "#c9d1d9",
            "WARNING": "#d29922",
            "ERROR": "#f85149",
            "SUCCESS": "#3fb950",
        }
        color = colors.get(level, "#c9d1d9")
        self.ids.log_text.text += f"[{level}] {message}\n"
        self.ids.log_text.scroll_to(0, self.ids.log_text.height)


class BusinessOutreachApp(MDApp):
    """Main Android application class."""

    title = "Business Outreach"

    # App-wide state
    is_running = BooleanProperty(False)
    leads_count = NumericProperty(0)
    messages_sent = NumericProperty(0)
    daily_count = NumericProperty(0)
    current_action = StringProperty("Idle")
    status_text = StringProperty("Ready")

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.pipeline = None
        self.throttler = Throttler()
        self._stop_event = None
        self.log_handler = None

    def build(self):
        self.theme_cls.primary_palette = "Blue"
        self.theme_cls.theme_style = "Dark"

        # Build the UI
        root = Builder.load_file("ui/main.kv")
        return root

    def on_start(self):
        """Called when the app starts."""
        self.update_stats()

    def start_automation(self, niche, city, message):
        """Start the automation pipeline."""
        if self.is_running:
            self.show_dialog("Already Running", "Pipeline is already running.")
            return

        self.is_running = True
        self.current_action = "Starting pipeline..."
        self.status_text = "Running"

        # Start pipeline in a thread
        import threading
        self._stop_event = threading.Event()
        thread = threading.Thread(
            target=self._run_pipeline,
            args=(niche, city, message),
            daemon=True
        )
        thread.start()

    def _run_pipeline(self, niche, city, message):
        """Run the pipeline in background thread."""
        try:
            self.pipeline = Pipeline(self)
            self.pipeline.run(niche, city, message, self._stop_event)
        except Exception as e:
            self.log(f"Pipeline error: {e}", "ERROR")
        finally:
            Clock.schedule_once(lambda dt: self._on_pipeline_complete(), 0)

    def _on_pipeline_complete(self):
        """Called when pipeline finishes."""
        self.is_running = False
        self.current_action = "Pipeline complete"
        self.status_text = "Ready"
        self.update_stats()

    def stop_automation(self):
        """Stop the running pipeline."""
        if self._stop_event:
            self._stop_event.set()
            self.log("Stopping automation...", "WARNING")
            self.current_action = "Stopping..."

    def log(self, message, level="INFO"):
        """Thread-safe logging to the log screen."""
        Clock.schedule_once(
            lambda dt: self._append_log(message, level), 0
        )

    def _append_log(self, message, level):
        """Append log message to the logs screen."""
        logs_screen = self.root.ids.screen_manager.get_screen("logs")
        logs_screen.append_log(message, level)

    def set_action(self, text):
        """Update the current action display."""
        Clock.schedule_once(lambda dt: self._set_action(text), 0)

    def _set_action(self, text):
        self.current_action = text

    def update_leads(self, count):
        """Update leads count."""
        Clock.schedule_once(lambda dt: self._update_leads(count), 0)

    def _update_leads(self, count):
        self.leads_count = count

    def update_messages(self, sent, limit):
        """Update messages sent count."""
        Clock.schedule_once(lambda dt: self._update_messages(sent, limit), 0)

    def _update_messages(self, sent, limit):
        self.messages_sent = sent

    def update_daily(self, count, limit):
        """Update daily count."""
        Clock.schedule_once(lambda dt: self._update_daily(count, limit), 0)

    def _update_daily(self, count, limit):
        self.daily_count = count

    def update_stats(self):
        """Refresh all stats from throttler."""
        state = self.throttler.get_state_summary()
        self.leads_count = 0
        self.messages_sent = state.get("hourly_count", 0)
        self.daily_count = state.get("daily_count", 0)

    def show_dialog(self, title, text):
        """Show an alert dialog."""
        dialog = MDDialog(
            MDDialogHeadlineText(text=title),
            MDDialogSupportingText(text=text),
            MDDialogButtonContainerWidget(
                MDButton(
                    MDButtonText(text="OK"),
                    style="text",
                    on_release=lambda x: dialog.dismiss(),
                ),
            ),
        )
        dialog.open()


if __name__ == "__main__":
    BusinessOutreachApp().run()
