"""
Google Maps scraper for Android.
Uses HTTP requests with proper headers to scrape business data.
"""

import re
import json
import logging
import urllib.parse
from typing import List, Dict, Optional
from pathlib import Path

import httpx

from core.config import config

logger = logging.getLogger(__name__)

# Desktop Chrome User-Agent for requests
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.5",
    "Accept-Encoding": "gzip, deflate, br",
    "Connection": "keep-alive",
}


class Scraper:
    """Scrapes Google Maps search results for business data."""

    def __init__(self, gui=None):
        self.gui = gui
        self.client = httpx.Client(
            headers=HEADERS,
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

    def search_businesses(self, niche: str, city: str) -> tuple:
        """
        Search Google Maps for businesses.
        Returns (all_businesses, qualified_leads_without_website).
        """
        all_results = []
        qualified = []

        try:
            query = f"{niche} in {city}"
            self._set_action(f"Searching Google Maps: {query}")
            self._log(f"Starting Google Maps search: {query}")

            # Build Google Maps search URL
            search_url = f"{config.SEARCH_ENGINE}/maps/search/{urllib.parse.quote(query)}"
            self._log(f"URL: {search_url}")

            # Make request
            response = self.client.get(search_url)
            response.raise_for_status()

            # Parse the HTML response for business data
            businesses = self._parse_maps_response(response.text, city)

            all_results = businesses
            qualified = [b for b in businesses if not b.get("has_website")]

            self._log(
                f"Found {len(all_results)} total businesses, "
                f"{len(qualified)} without website"
            )

        except httpx.HTTPStatusError as e:
            self._log(f"HTTP error during scraping: {e.response.status_code}", "ERROR")
        except Exception as e:
            self._log(f"Scraping error: {e}", "ERROR")

        return all_results, qualified

    def _parse_maps_response(self, html: str, city: str) -> List[Dict]:
        """Parse Google Maps HTML response for business data."""
        businesses = []

        # Extract business data from embedded JSON
        # Google Maps embeds data in window.APP_INITIALIZATION_STATE
        try:
            # Look for the data in script tags
            pattern = r'window\.APP_INITIALIZATION_STATE\s*=\s*(\[.*?\]);'
            match = re.search(pattern, html, re.DOTALL)
            if match:
                data = json.loads(match.group(1))
                businesses = self._extract_from_initialization_state(data, city)
        except (json.JSONDecodeError, Exception) as e:
            self._log(f"Could not parse embedded JSON: {e}", "WARNING")

        # Fallback: extract from meta tags and structured data
        if not businesses:
            businesses = self._extract_from_meta(html, city)

        return businesses

    def _extract_from_initialization_state(self, data: list, city: str) -> List[Dict]:
        """Extract business info from APP_INITIALIZATION_STATE."""
        businesses = []

        # The data structure contains business listings
        for item in data:
            if isinstance(item, list):
                for entry in item:
                    if isinstance(entry, str) and "google.com/maps/place" in entry:
                        # Extract business info from the URL pattern
                        business = self._extract_from_url(entry, city)
                        if business:
                            businesses.append(business)

        return businesses

    def _extract_from_url(self, url: str, city: str) -> Optional[Dict]:
        """Extract business name from a Google Maps place URL."""
        try:
            # URL pattern: /maps/place/BUSINESS+NAME/data=...
            match = re.search(r'/maps/place/([^/]+)/data=', url)
            if match:
                name = urllib.parse.unquote_plus(match.group(1))
                return {
                    "name": name,
                    "city": city,
                    "has_website": False,
                    "website_url": "",
                    "phone": "",
                    "rating": "",
                    "facebook_url": "",
                    "maps_url": url,
                    "outreach_status": "pending",
                }
        except Exception:
            pass
        return None

    def _extract_from_meta(self, html: str, city: str) -> List[Dict]:
        """Fallback: extract business data from meta tags and structured data."""
        businesses = []

        # Look for JSON-LD structured data
        jsonld_pattern = r'<script type="application/ld\+json">(.*?)</script>'
        matches = re.findall(jsonld_pattern, html, re.DOTALL)

        for match in matches:
            try:
                data = json.loads(match)
                if isinstance(data, dict) and data.get("@type") == "LocalBusiness":
                    business = {
                        "name": data.get("name", ""),
                        "city": city,
                        "has_website": bool(data.get("url")),
                        "website_url": data.get("url", ""),
                        "phone": data.get("telephone", ""),
                        "rating": str(data.get("aggregateRating", {}).get("ratingValue", "")),
                        "facebook_url": "",
                        "maps_url": "",
                        "outreach_status": "pending",
                    }
                    if business["name"]:
                        businesses.append(business)
            except json.JSONDecodeError:
                continue

        return businesses

    def close(self):
        """Close the HTTP client."""
        self.client.close()
