"""
Scraper for InternationalWatches.eu "New Arrivals" section.
"""
from typing import Optional
from bs4 import BeautifulSoup
from loguru import logger

from src.models.watch import Watch, ScrapingResult
from src.utils.helpers import (
    fetch_url,
    parse_price,
    parse_year,
    extract_diameter,
    rate_limited,
    validate_watch_data
)


class InternationalWatchesScraper:
    """
    Scraper for internationalwatches.eu.

    Extracts watch listings from the "New Arrivals" section.
    """

    def __init__(self, config: dict):
        """
        Initialize scraper.

        Args:
            config: Configuration dictionary
        """
        self.config = config.get('scraping', {}).get('internationalwatches', {})
        self.base_url = self.config.get('url', 'https://www.internationalwatches.eu/new-arrivals')
        self.max_pages = self.config.get('max_pages', 5)
        self.delay = self.config.get('delay', 2.0)
        self.timeout = self.config.get('timeout', 10)

    @rate_limited(max_per_second=0.5)  # 1 request per 2 seconds
    def scrape(self) -> ScrapingResult:
        """
        Scrape new arrivals from InternationalWatches.

        Returns:
            ScrapingResult containing watches and any errors
        """
        result = ScrapingResult(success=True)

        logger.info(f"Starting scrape of InternationalWatches: {self.base_url}")

        try:
            # Scrape first page
            watches = self._scrape_page(self.base_url)
            result.watches.extend(watches)

            # Scrape additional pages if configured
            for page_num in range(2, self.max_pages + 1):
                try:
                    page_url = self._get_page_url(page_num)
                    watches = self._scrape_page(page_url)

                    if not watches:
                        logger.info(f"No watches found on page {page_num}, stopping")
                        break

                    result.watches.extend(watches)

                except Exception as e:
                    logger.error(f"Error scraping page {page_num}: {e}")
                    result.add_error(f"Page {page_num}: {str(e)}")

            logger.info(f"Scraped {len(result)} watches from InternationalWatches")

        except Exception as e:
            logger.error(f"Fatal error during scraping: {e}")
            result.add_error(f"Fatal error: {str(e)}")
            result.success = False

        return result

    def _get_page_url(self, page_num: int) -> str:
        """
        Generate URL for pagination.

        Args:
            page_num: Page number

        Returns:
            URL for the page
        """
        # NOTE: Adjust this based on actual site pagination
        # Common patterns:
        # - ?page=2
        # - /page/2
        # - ?p=2

        if '?' in self.base_url:
            return f"{self.base_url}&page={page_num}"
        else:
            return f"{self.base_url}?page={page_num}"

    def _scrape_page(self, url: str) -> list[Watch]:
        """
        Scrape a single page.

        Args:
            url: Page URL

        Returns:
            List of watches found on the page
        """
        logger.info(f"Scraping page: {url}")

        response = fetch_url(url, timeout=self.timeout)
        soup = BeautifulSoup(response.content, 'lxml')

        watches = []

        # NOTE: The following selectors are EXAMPLES and need to be adjusted
        # based on the actual HTML structure of internationalwatches.eu
        # You'll need to inspect the site to get the correct selectors

        # Example: Find all product listings
        listings = soup.select('.product-item, .watch-listing, .product-card')

        if not listings:
            logger.warning("No listings found with default selectors, trying alternative selectors")
            # Try alternative selectors
            listings = soup.select('article, .item, .product')

        logger.debug(f"Found {len(listings)} potential listings")

        for listing in listings:
            try:
                watch_data = self._parse_listing(listing)

                if watch_data and validate_watch_data(watch_data):
                    watch = Watch(**watch_data)
                    watches.append(watch)
                else:
                    logger.debug("Skipping invalid listing")

            except Exception as e:
                logger.warning(f"Error parsing listing: {e}")
                continue

        logger.info(f"Extracted {len(watches)} valid watches from page")
        return watches

    def _parse_listing(self, listing_element) -> Optional[dict]:
        """
        Parse a single watch listing.

        Args:
            listing_element: BeautifulSoup element

        Returns:
            Dictionary of watch data or None if parsing fails
        """
        # NOTE: These selectors are EXAMPLES - adjust based on actual HTML structure

        try:
            # Extract title (usually contains brand and model)
            title_elem = listing_element.select_one('.product-title, h2, h3, .title, a[title]')
            if not title_elem:
                return None

            title = title_elem.get_text(strip=True)
            title_parts = self._parse_title(title)

            # Extract price
            price_elem = listing_element.select_one('.price, .product-price, .amount')
            if not price_elem:
                return None

            price_text = price_elem.get_text(strip=True)
            price_data = parse_price(price_text)

            if not price_data:
                return None

            price, currency = price_data

            # Extract URL
            link_elem = listing_element.select_one('a[href]')
            url = link_elem['href'] if link_elem else ""

            if url and not url.startswith('http'):
                url = f"https://www.internationalwatches.eu{url}"

            # Extract image
            img_elem = listing_element.select_one('img')
            image_url = img_elem.get('src', '') if img_elem else None

            # Extract reference number (common patterns)
            ref_elem = listing_element.select_one('.reference, .ref, .product-ref')
            reference = ref_elem.get_text(strip=True) if ref_elem else None

            # If reference not in dedicated field, try to extract from description
            if not reference:
                desc_elem = listing_element.select_one('.description, .details')
                if desc_elem:
                    desc_text = desc_elem.get_text()
                    reference = self._extract_reference(desc_text)

            # Extract condition
            condition_elem = listing_element.select_one('.condition, .product-condition')
            condition = condition_elem.get_text(strip=True) if condition_elem else "Unknown"

            # Extract year
            year_elem = listing_element.select_one('.year, .production-year')
            year = None
            if year_elem:
                year = parse_year(year_elem.get_text(strip=True))

            # Extract other details
            details_elem = listing_element.select_one('.details, .specifications')
            details = details_elem.get_text() if details_elem else ""

            diameter = extract_diameter(details)

            # Check for box/papers mentions
            box_papers = None
            if 'box' in details.lower() and 'papers' in details.lower():
                box_papers = "Box and Papers"
            elif 'box' in details.lower():
                box_papers = "Box only"
            elif 'papers' in details.lower():
                box_papers = "Papers only"

            return {
                'brand': title_parts.get('brand', 'Unknown'),
                'model': title_parts.get('model', title),
                'reference': reference,
                'year': year,
                'condition': condition,
                'price': price,
                'currency': currency,
                'material': None,  # Extract if available
                'diameter': diameter,
                'box_papers': box_papers,
                'url': url,
                'image_url': image_url,
                'description': details[:500] if details else None
            }

        except Exception as e:
            logger.error(f"Error parsing listing element: {e}")
            return None

    def _parse_title(self, title: str) -> dict:
        """
        Parse watch title to extract brand and model.

        Args:
            title: Product title

        Returns:
            Dictionary with 'brand' and 'model'
        """
        # Common brand names (add more as needed)
        brands = [
            'Rolex', 'Omega', 'Patek Philippe', 'Audemars Piguet',
            'Vacheron Constantin', 'A. Lange & Söhne', 'Jaeger-LeCoultre',
            'IWC', 'Cartier', 'Panerai', 'Breitling', 'TAG Heuer',
            'Hublot', 'Zenith', 'Chopard', 'Tudor', 'Longines',
            'Grand Seiko', 'Seiko', 'Glashütte Original'
        ]

        brand = 'Unknown'
        model = title

        for b in brands:
            if b.lower() in title.lower():
                brand = b
                # Remove brand from title to get model
                model = title.replace(brand, '').strip()
                break

        return {
            'brand': brand,
            'model': model if model else title
        }

    def _extract_reference(self, text: str) -> Optional[str]:
        """
        Extract reference number from text.

        Common patterns:
        - Ref: 116610LN
        - Reference: 116610LN
        - Model: 116610LN
        - 116610LN

        Args:
            text: Text to search

        Returns:
            Reference number or None
        """
        import re

        # Pattern for reference number (alphanumeric, 4-10 characters)
        patterns = [
            r'ref(?:erence)?[:\s]+([A-Z0-9\-\.]+)',
            r'model[:\s]+([A-Z0-9\-\.]+)',
            r'\b([A-Z0-9]{4,10})\b'
        ]

        for pattern in patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                return match.group(1).strip()

        return None
