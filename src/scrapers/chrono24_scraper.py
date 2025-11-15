"""
Scraper for Chrono24.com watch listings.
"""
from typing import List, Optional
from urllib.parse import urlencode, quote_plus
from bs4 import BeautifulSoup
from loguru import logger

from src.models.watch import Watch, Chrono24Listing
from src.utils.helpers import (
    fetch_url,
    parse_price,
    parse_year,
    rate_limited
)


class Chrono24Scraper:
    """
    Scraper for Chrono24.com.

    Searches for watches and extracts price information.
    """

    def __init__(self, config: dict):
        """
        Initialize scraper.

        Args:
            config: Configuration dictionary
        """
        self.config = config.get('scraping', {}).get('chrono24', {})
        self.base_url = self.config.get('base_url', 'https://www.chrono24.com')
        self.search_url = self.config.get('search_url', 'https://www.chrono24.com/search/index.htm')
        self.delay = self.config.get('search_delay', 3.0)
        self.max_results = self.config.get('max_results', 50)
        self.use_selenium = self.config.get('use_selenium', False)

    @rate_limited(max_per_second=0.33)  # 1 request per 3 seconds
    def search_watch(self, watch: Watch) -> List[Chrono24Listing]:
        """
        Search for a watch on Chrono24.

        Args:
            watch: Watch to search for

        Returns:
            List of matching Chrono24 listings
        """
        logger.info(f"Searching Chrono24 for: {watch.brand} {watch.model}")

        listings = []

        # Primary search: by reference number if available
        if watch.reference:
            listings = self._search_by_reference(watch.brand, watch.reference)

        # Fallback: search by brand and model
        if not listings:
            logger.info("No results by reference, searching by brand/model")
            listings = self._search_by_brand_model(watch.brand, watch.model)

        # Filter and sort listings
        if listings:
            # Sort by price (ascending) to find cheapest
            listings.sort(key=lambda x: x.price)

            # Limit results
            listings = listings[:self.max_results]

            logger.info(f"Found {len(listings)} listings on Chrono24")
        else:
            logger.warning(f"No listings found for {watch.brand} {watch.model}")

        return listings

    def _search_by_reference(self, brand: str, reference: str) -> List[Chrono24Listing]:
        """
        Search by reference number.

        Args:
            brand: Watch brand
            reference: Reference number

        Returns:
            List of Chrono24 listings
        """
        # Build search query
        query = f"{brand} {reference}"
        search_url = self._build_search_url(query)

        logger.debug(f"Searching by reference: {search_url}")

        try:
            listings = self._scrape_search_results(search_url)
            return listings
        except Exception as e:
            logger.error(f"Error searching by reference: {e}")
            return []

    def _search_by_brand_model(self, brand: str, model: str) -> List[Chrono24Listing]:
        """
        Search by brand and model.

        Args:
            brand: Watch brand
            model: Watch model

        Returns:
            List of Chrono24 listings
        """
        query = f"{brand} {model}"
        search_url = self._build_search_url(query)

        logger.debug(f"Searching by brand/model: {search_url}")

        try:
            listings = self._scrape_search_results(search_url)
            return listings
        except Exception as e:
            logger.error(f"Error searching by brand/model: {e}")
            return []

    def _build_search_url(self, query: str) -> str:
        """
        Build Chrono24 search URL.

        Args:
            query: Search query

        Returns:
            Complete search URL
        """
        params = {
            'query': query,
            'dosearch': 'true',
            'searchexplain': 'false',
            'sortorder': '1',  # Sort by price ascending
        }

        url = f"{self.search_url}?{urlencode(params)}"
        return url

    def _scrape_search_results(self, url: str) -> List[Chrono24Listing]:
        """
        Scrape search results page.

        Args:
            url: Search URL

        Returns:
            List of Chrono24 listings
        """
        if self.use_selenium:
            return self._scrape_with_selenium(url)
        else:
            return self._scrape_with_requests(url)

    def _scrape_with_requests(self, url: str) -> List[Chrono24Listing]:
        """
        Scrape using requests library.

        Args:
            url: URL to scrape

        Returns:
            List of listings
        """
        response = fetch_url(url, timeout=15)
        soup = BeautifulSoup(response.content, 'lxml')

        return self._parse_listings(soup)

    def _scrape_with_selenium(self, url: str) -> List[Chrono24Listing]:
        """
        Scrape using Selenium (for JavaScript-heavy pages).

        Args:
            url: URL to scrape

        Returns:
            List of listings
        """
        from selenium import webdriver
        from selenium.webdriver.chrome.options import Options
        from selenium.webdriver.common.by import By
        from selenium.webdriver.support.ui import WebDriverWait
        from selenium.webdriver.support import expected_conditions as EC
        import time

        # Configure Chrome options
        chrome_options = Options()
        chrome_options.add_argument('--headless')
        chrome_options.add_argument('--no-sandbox')
        chrome_options.add_argument('--disable-dev-shm-usage')
        chrome_options.add_argument('--disable-blink-features=AutomationControlled')
        chrome_options.add_argument(
            'user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) '
            'AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
        )

        driver = None
        try:
            driver = webdriver.Chrome(options=chrome_options)
            driver.get(url)

            # Wait for results to load
            wait = WebDriverWait(driver, 10)
            wait.until(
                EC.presence_of_element_located((By.CSS_SELECTOR, '.article-item, .watch-listing'))
            )

            # Additional wait for dynamic content
            time.sleep(2)

            # Get page source and parse
            soup = BeautifulSoup(driver.page_source, 'lxml')
            return self._parse_listings(soup)

        except Exception as e:
            logger.error(f"Selenium error: {e}")
            return []

        finally:
            if driver:
                driver.quit()

    def _parse_listings(self, soup: BeautifulSoup) -> List[Chrono24Listing]:
        """
        Parse listings from page HTML.

        Args:
            soup: BeautifulSoup object

        Returns:
            List of Chrono24 listings
        """
        listings = []

        # NOTE: These selectors are EXAMPLES - adjust based on actual Chrono24 HTML
        # Chrono24 may have anti-scraping measures, so selectors may need updates

        # Find all watch listings
        items = soup.select('.article-item, .watch-listing, .js-article-item, article')

        logger.debug(f"Found {len(items)} potential listings")

        for item in items:
            try:
                listing_data = self._parse_listing_item(item)

                if listing_data:
                    listing = Chrono24Listing(**listing_data)
                    listings.append(listing)

            except Exception as e:
                logger.debug(f"Error parsing listing: {e}")
                continue

        logger.info(f"Successfully parsed {len(listings)} Chrono24 listings")
        return listings

    def _parse_listing_item(self, item) -> Optional[dict]:
        """
        Parse a single listing item.

        Args:
            item: BeautifulSoup element

        Returns:
            Dictionary of listing data or None
        """
        try:
            # Extract brand (from title or dedicated field)
            brand_elem = item.select_one('.brand, .manufacturer, [data-brand]')
            brand = brand_elem.get_text(strip=True) if brand_elem else None

            if not brand:
                # Try to extract from title
                title_elem = item.select_one('.article-title, h2, h3, .title')
                if title_elem:
                    title = title_elem.get_text(strip=True)
                    brand = self._extract_brand(title)

            # Extract model
            model_elem = item.select_one('.model, .article-title, .watch-name')
            model = model_elem.get_text(strip=True) if model_elem else "Unknown"

            # Extract price
            price_elem = item.select_one('.price, .article-price, [data-price]')
            if not price_elem:
                return None

            price_text = price_elem.get_text(strip=True)
            price_data = parse_price(price_text)

            if not price_data:
                return None

            price, currency = price_data

            # Extract URL
            link_elem = item.select_one('a[href]')
            url = link_elem['href'] if link_elem else ""

            if url and not url.startswith('http'):
                url = f"{self.base_url}{url}"

            # Extract reference
            ref_elem = item.select_one('.reference, .ref-number, [data-reference]')
            reference = ref_elem.get_text(strip=True) if ref_elem else None

            # Extract condition
            condition_elem = item.select_one('.condition, .watch-condition')
            condition = condition_elem.get_text(strip=True) if condition_elem else "Unknown"

            # Map Chrono24 condition values
            condition = self._normalize_condition(condition)

            # Extract year
            year_elem = item.select_one('.year, .production-year, [data-year]')
            year = None
            if year_elem:
                year = parse_year(year_elem.get_text(strip=True))

            # Extract seller info
            seller_elem = item.select_one('.seller, .dealer-name')
            seller_name = seller_elem.get_text(strip=True) if seller_elem else None

            location_elem = item.select_one('.location, .seller-location')
            seller_location = location_elem.get_text(strip=True) if location_elem else None

            return {
                'brand': brand or "Unknown",
                'model': model,
                'price': price,
                'currency': currency,
                'condition': condition,
                'url': url,
                'reference': reference,
                'year': year,
                'seller_name': seller_name,
                'seller_location': seller_location,
            }

        except Exception as e:
            logger.debug(f"Error extracting listing data: {e}")
            return None

    def _extract_brand(self, title: str) -> str:
        """
        Extract brand name from title.

        Args:
            title: Listing title

        Returns:
            Brand name
        """
        brands = [
            'Rolex', 'Omega', 'Patek Philippe', 'Audemars Piguet',
            'Vacheron Constantin', 'A. Lange & Söhne', 'Jaeger-LeCoultre',
            'IWC', 'Cartier', 'Panerai', 'Breitling', 'TAG Heuer',
            'Hublot', 'Zenith', 'Chopard', 'Tudor', 'Longines'
        ]

        for brand in brands:
            if brand.lower() in title.lower():
                return brand

        # Default: use first word
        return title.split()[0] if title else "Unknown"

    def _normalize_condition(self, condition: str) -> str:
        """
        Normalize Chrono24 condition values.

        Args:
            condition: Raw condition string

        Returns:
            Normalized condition
        """
        condition_lower = condition.lower()

        if 'unworn' in condition_lower or 'new' in condition_lower:
            return 'New'
        elif 'like new' in condition_lower:
            return 'Like new'
        elif 'very good' in condition_lower:
            return 'Very good'
        elif 'good' in condition_lower:
            return 'Good'
        elif 'fair' in condition_lower or 'acceptable' in condition_lower:
            return 'Fair'
        else:
            return condition

    def get_cheapest_listing(self, listings: List[Chrono24Listing]) -> Optional[Chrono24Listing]:
        """
        Get the cheapest listing from a list.

        Args:
            listings: List of Chrono24 listings

        Returns:
            Cheapest listing or None if list is empty
        """
        if not listings:
            return None

        return min(listings, key=lambda x: x.price)
