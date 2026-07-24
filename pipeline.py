"""
Pipeline module.
Orchestrates the full automation workflow: scrape -> verify -> outreach.
"""

import time
import random
import logging
import threading
from typing import Optional

from core.config import config
from core.throttler import Throttler
from core.scraper import Scraper
from core.outreach import Outreach
from core.report import ReportGenerator

logger = logging.getLogger(__name__)


class Pipeline:
    """Main automation pipeline orchestrator."""

    def __init__(self, gui=None):
        self.gui = gui
        self.throttler = Throttler()
        self.scraper = Scraper(gui)
        self.outreach = Outreach(gui)
        self.report = ReportGenerator()
        self.messages_sent = 0

    def _log(self, message: str, level: str = "INFO"):
        logger.info(message)
        if self.gui:
            self.gui.log(message, level)

    def _set_action(self, text: str):
        if self.gui:
            self.gui.set_action(text)

    def run(self, niche: str, city: str, message: str, stop_event: threading.Event):
        """
        Run the full automation pipeline.

        Args:
            niche: Business category to search for
            city: Target city
            message: Outreach message template
            stop_event: Threading event to signal stop
        """
        try:
            self._log("=" * 50)
            self._log(f"Pipeline started: {niche} in {city}")
            self._log(f"Hourly limit: {config.HOURLY_LIMIT}, Daily limit: {config.DAILY_LIMIT}")
            self._log("=" * 50)

            # Check daily limit
            if self.throttler.is_daily_limit_reached():
                self._log("Daily limit already reached. Aborting.", "ERROR")
                return

            # Initialize report
            self.report.initialize(niche, city)

            # Startup delay
            if config.ACTION_DELAY_MIN > 0:
                delay = random.uniform(config.ACTION_DELAY_MIN, config.ACTION_DELAY_MAX)
                self._log(f"Startup delay: {delay:.0f}s")
                time.sleep(delay)

            # PHASE 1: Scrape Google Maps
            self._set_action("Phase 1: Scraping Google Maps...")
            self._log("Phase 1: Scraping Google Maps...")
            self._log(f"Query: {niche} in {city}")

            all_businesses, qualified = self.scraper.search_businesses(niche, city)

            if self.gui:
                self.gui.update_leads(len(qualified))

            self._log(
                f"Found {len(all_businesses)} total, {len(qualified)} without website",
                "SUCCESS"
            )

            # Write scraping results
            self.report.write_scraping_results(all_businesses, qualified)

            if not qualified:
                self._log("No leads without websites found.", "WARNING")
                self._set_action("Idle - No leads")
                return

            if stop_event.is_set():
                return

            # PHASE 2: Facebook DM Outreach
            self._set_action("Phase 2: Facebook DM Outreach...")
            self._log("=" * 50)
            self._log("PHASE 2: FACEBOOK DM OUTREACH")
            self._log("=" * 50)
            self._log(f"Processing {len(qualified)} leads...")

            for idx, lead in enumerate(qualified):
                if stop_event.is_set():
                    self._log("Stopped by user.", "WARNING")
                    break

                # Check rate limits
                if self.throttler.is_hourly_limit_reached():
                    self._log(
                        f"Hourly limit reached. Cooling down {config.COOLDOWN_SECONDS}s...",
                        "WARNING"
                    )
                    time.sleep(config.COOLDOWN_SECONDS)

                if self.throttler.is_daily_limit_reached():
                    self._log("Daily limit reached. Stopping.", "ERROR")
                    break

                business_name = lead["name"]

                self._set_action(f"({idx+1}/{len(qualified)}) {business_name}")
                self._log("-" * 40)
                self._log(f"[{idx+1}] Processing: {business_name}")

                # Step 1: Find Facebook URL
                self._log("  [1] Searching for Facebook page...")
                facebook_url = self.outreach.find_facebook_page(business_name, city)

                if not facebook_url:
                    self._log(f"  [SKIP] No Facebook found for {business_name}", "WARNING")
                    lead["outreach_status"] = "no_facebook"
                    continue

                lead["facebook_url"] = facebook_url
                self._log(f"  [1] Found Facebook: {facebook_url}", "SUCCESS")

                # Step 2: Send DM
                self._log("  [2] Sending DM message...")
                msg_result = self.outreach.send_dm(facebook_url, message)

                if msg_result["sent"]:
                    self.throttler.record_action()
                    self.messages_sent += 1
                    lead["outreach_status"] = "message_sent"

                    if self.gui:
                        self.gui.update_messages(self.messages_sent, config.HOURLY_LIMIT)
                        self.gui.update_daily(
                            self.throttler.get_daily_count(),
                            config.DAILY_LIMIT
                        )
                    self._log(f"  [SUCCESS] DM sent to {business_name}!", "SUCCESS")
                else:
                    lead["outreach_status"] = msg_result.get("action", "failed")
                    self._log(
                        f"  [INFO] {msg_result.get('action', 'failed')} for {business_name}",
                        "WARNING"
                    )

                # Step 3: Human delay before next lead
                if not stop_event.is_set():
                    delay = random.uniform(10, 20)
                    self._set_action(f"Waiting {delay:.0f}s before next lead...")
                    self._log(f"  [3] Waiting {delay:.0f}s before next lead...")
                    time.sleep(delay)

            # Write outreach results
            self.report.write_outreach_results(qualified, self.messages_sent)

        except Exception as e:
            self._log(f"Pipeline error: {e}", "ERROR")
            logger.exception("Pipeline error")
        finally:
            # Clean up
            self.scraper.close()
            self.outreach.close()

        # Finalize report
        report_path = self.report.finalize(self.messages_sent, len(all_businesses) if 'all_businesses' in dir() else 0)

        self._set_action("Pipeline complete")
        self._log("=" * 50)
        self._log(f"DONE! {self.messages_sent} messages sent.", "SUCCESS")
        self._log(f"Report: {report_path}", "SUCCESS")
        self._log("=" * 50)
