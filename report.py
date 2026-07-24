"""
Report generator module.
Creates and appends to daily TXT reports.
"""

import logging
from datetime import datetime
from typing import List, Dict, Any
from pathlib import Path

from core.config import config

logger = logging.getLogger(__name__)


class ReportGenerator:
    """Generates automation reports."""

    def __init__(self):
        self.report_dir = Path(__file__).parent.parent / config.REPORT_DIR
        self.report_dir.mkdir(parents=True, exist_ok=True)
        self.report_path = None

    def _get_report_path(self) -> Path:
        """Get today's report file path."""
        today = datetime.now().strftime("%Y-%m-%d")
        return self.report_dir / f"{today}_Report.txt"

    def initialize(self, niche: str, city: str):
        """Initialize or append to today's report."""
        self.report_path = self._get_report_path()

        if not self.report_path.exists():
            with open(self.report_path, "w", encoding="utf-8") as f:
                f.write("=" * 70 + "\n")
                f.write(f"BUSINESS OUTREACH AUTOMATION REPORT\n")
                f.write(f"Date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
                f.write("=" * 70 + "\n\n")
                f.write(f"Search Query: {niche} in {city}\n")
                f.write("-" * 70 + "\n\n")
            logger.info(f"Created new report: {self.report_path}")
        else:
            with open(self.report_path, "a", encoding="utf-8") as f:
                f.write("\n" + "=" * 70 + "\n")
                f.write(f"NEW RUN: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
                f.write(f"Search Query: {niche} in {city}\n")
                f.write("-" * 70 + "\n\n")
            logger.info(f"Appended to existing report: {self.report_path}")

    def write_scraping_results(
        self, all_businesses: List[Dict[str, Any]], qualified: List[Dict[str, Any]]
    ):
        """Write scraping phase results."""
        if not self.report_path:
            return

        with open(self.report_path, "a", encoding="utf-8") as f:
            f.write("PHASE 1: GOOGLE MAPS SCRAPING RESULTS\n")
            f.write("-" * 70 + "\n")
            f.write(f"Total businesses found: {len(all_businesses)}\n")
            f.write(f"Businesses without website: {len(qualified)}\n\n")

            f.write("ALL BUSINESSES FOUND:\n")
            f.write("-" * 70 + "\n")
            for i, biz in enumerate(all_businesses, 1):
                f.write(f"\n{i}. {biz['name']}\n")
                f.write(f"   City: {biz['city']}\n")
                f.write(f"   Phone: {biz.get('phone', 'N/A')}\n")
                f.write(f"   Rating: {biz.get('rating', 'N/A')}\n")
                f.write(f"   Website: {biz['website_url'] if biz['has_website'] else 'NONE'}\n")
                f.write(f"   Maps URL: {biz.get('maps_url', 'N/A')}\n")

            f.write("\n" + "=" * 70 + "\n\n")

        logger.info("Wrote scraping results to report")

    def write_outreach_results(self, items: List[Dict[str, Any]], messages_sent: int):
        """Write outreach phase results."""
        if not self.report_path:
            return

        with open(self.report_path, "a", encoding="utf-8") as f:
            f.write("PHASE 2: OUTREACH RESULTS\n")
            f.write("-" * 70 + "\n")
            f.write(f"Total messages sent: {messages_sent}\n\n")

            for i, biz in enumerate(items, 1):
                f.write(f"\n{i}. {biz['name']}\n")
                f.write(f"   City: {biz['city']}\n")
                f.write(f"   Phone: {biz.get('phone', 'N/A')}\n")
                f.write(f"   Maps URL: {biz.get('maps_url', 'N/A')}\n")
                f.write(f"   Facebook: {biz.get('facebook_url', 'N/A')}\n")
                f.write(f"   Status: {biz.get('outreach_status', 'unknown')}\n")

            f.write("\n" + "=" * 70 + "\n")

        logger.info("Wrote outreach results to report")

    def finalize(self, messages_sent: int, total_processed: int) -> str:
        """Finalize the report with summary."""
        if not self.report_path:
            return ""

        with open(self.report_path, "a", encoding="utf-8") as f:
            f.write("\n" + "=" * 70 + "\n")
            f.write("SUMMARY\n")
            f.write("-" * 70 + "\n")
            f.write(f"Total messages sent: {messages_sent}\n")
            f.write(f"Total businesses processed: {total_processed}\n")
            f.write(f"Completion time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write("=" * 70 + "\n")

        logger.info(f"Report finalized: {self.report_path}")
        return str(self.report_path)
