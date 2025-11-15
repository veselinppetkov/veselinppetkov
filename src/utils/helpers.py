"""
Utility functions for the watch price comparison system.
"""
import re
import time
from typing import Optional
from functools import wraps
from loguru import logger
import requests
from tenacity import retry, stop_after_attempt, wait_exponential


def normalize_reference(ref: str) -> str:
    """
    Normalize watch reference number.
    Removes spaces, dashes, dots, and converts to uppercase.

    Examples:
        "116610 LN" -> "116610LN"
        "1.16610-LN" -> "116610LN"
    """
    if not ref:
        return ""
    return re.sub(r'[\s\-\.]', '', ref).upper()


def normalize_brand(brand: str) -> str:
    """
    Normalize brand name for better matching.

    Examples:
        "rolex" -> "Rolex"
        "OMEGA " -> "Omega"
    """
    if not brand:
        return ""

    brand = brand.strip()

    # Common brand name mappings
    brand_map = {
        "AP": "Audemars Piguet",
        "PP": "Patek Philippe",
        "VC": "Vacheron Constantin",
        "A. LANGE & SÖHNE": "A. Lange & Sohne",
    }

    brand_upper = brand.upper()
    for key, value in brand_map.items():
        if brand_upper == key.upper():
            return value

    # Title case
    return brand.title()


def parse_price(price_str: str) -> Optional[tuple[float, str]]:
    """
    Parse price string and extract amount and currency.

    Examples:
        "€8,500" -> (8500.0, "EUR")
        "$12,345.99" -> (12345.99, "USD")
        "8.500 EUR" -> (8500.0, "EUR")

    Returns:
        Tuple of (amount, currency) or None if parsing fails
    """
    if not price_str:
        return None

    # Remove whitespace
    price_str = price_str.strip()

    # Currency symbols
    currency_map = {
        '€': 'EUR',
        '$': 'USD',
        '£': 'GBP',
        'CHF': 'CHF',
        'EUR': 'EUR',
        'USD': 'USD',
        'GBP': 'GBP',
    }

    # Extract currency
    currency = None
    for symbol, code in currency_map.items():
        if symbol in price_str:
            currency = code
            price_str = price_str.replace(symbol, '')
            break

    # Extract numeric value
    # Remove common thousands separators
    price_str = price_str.replace(',', '').replace(' ', '').replace("'", '')

    # Handle European decimal separator (8.500,99 -> 8500.99)
    if '.' in price_str and ',' in price_str:
        # Determine which is decimal separator
        dot_pos = price_str.rfind('.')
        comma_pos = price_str.rfind(',')

        if comma_pos > dot_pos:
            # Comma is decimal separator
            price_str = price_str.replace('.', '').replace(',', '.')
        else:
            # Dot is decimal separator
            price_str = price_str.replace(',', '')

    # Extract number
    match = re.search(r'[\d.]+', price_str)
    if not match:
        return None

    try:
        amount = float(match.group())
        return (amount, currency or 'EUR')  # Default to EUR
    except ValueError:
        return None


def parse_year(year_str: str) -> Optional[int]:
    """
    Extract year from string.

    Examples:
        "2020" -> 2020
        "Year: 2019" -> 2019
        "2018-2019" -> 2019 (latest year)
    """
    if not year_str:
        return None

    # Extract all 4-digit years
    years = re.findall(r'\b(19|20)\d{2}\b', str(year_str))

    if not years:
        return None

    # Return the latest year if multiple found
    return max(int(y) for y in years)


def extract_diameter(text: str) -> Optional[str]:
    """
    Extract watch diameter from text.

    Examples:
        "40mm" -> "40mm"
        "Case: 42 mm" -> "42mm"
    """
    if not text:
        return None

    match = re.search(r'(\d+\.?\d*)\s*mm', text, re.IGNORECASE)
    if match:
        return f"{match.group(1)}mm"

    return None


def rate_limited(max_per_second: float = 1.0):
    """
    Decorator to rate limit function calls.

    Args:
        max_per_second: Maximum calls per second
    """
    min_interval = 1.0 / max_per_second
    last_called = [0.0]

    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            elapsed = time.time() - last_called[0]
            left_to_wait = min_interval - elapsed

            if left_to_wait > 0:
                time.sleep(left_to_wait)

            ret = func(*args, **kwargs)
            last_called[0] = time.time()
            return ret

        return wrapper
    return decorator


@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=2, max=10),
    reraise=True
)
def fetch_url(url: str, **kwargs) -> requests.Response:
    """
    Fetch URL with retry logic and error handling.

    Args:
        url: URL to fetch
        **kwargs: Additional arguments for requests.get()

    Returns:
        Response object

    Raises:
        requests.RequestException: If request fails after retries
    """
    default_headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
    }

    headers = kwargs.pop('headers', {})
    headers = {**default_headers, **headers}

    timeout = kwargs.pop('timeout', 10)

    logger.debug(f"Fetching URL: {url}")

    response = requests.get(
        url,
        headers=headers,
        timeout=timeout,
        **kwargs
    )

    response.raise_for_status()
    return response


def fuzzy_match_score(str1: str, str2: str) -> float:
    """
    Calculate fuzzy match score between two strings.

    Args:
        str1: First string
        str2: Second string

    Returns:
        Score from 0-100, where 100 is exact match
    """
    from fuzzywuzzy import fuzz

    if not str1 or not str2:
        return 0.0

    # Normalize
    str1 = str1.lower().strip()
    str2 = str2.lower().strip()

    # Use token sort ratio for better matching
    return fuzz.token_sort_ratio(str1, str2)


def validate_watch_data(watch_dict: dict) -> bool:
    """
    Validate that watch data contains required fields.

    Args:
        watch_dict: Dictionary containing watch data

    Returns:
        True if valid, False otherwise
    """
    required_fields = ['brand', 'model', 'price', 'currency', 'url']

    for field in required_fields:
        if field not in watch_dict or not watch_dict[field]:
            logger.warning(f"Missing required field: {field}")
            return False

    # Validate price is positive
    try:
        price = float(watch_dict['price'])
        if price <= 0:
            logger.warning(f"Invalid price: {price}")
            return False
    except (ValueError, TypeError):
        logger.warning(f"Invalid price format: {watch_dict.get('price')}")
        return False

    return True


def sanitize_filename(filename: str) -> str:
    """
    Remove invalid characters from filename.

    Args:
        filename: Original filename

    Returns:
        Sanitized filename
    """
    # Remove invalid characters
    sanitized = re.sub(r'[<>:"/\\|?*]', '', filename)

    # Replace spaces with underscores
    sanitized = sanitized.replace(' ', '_')

    return sanitized


def format_currency(amount: float, currency: str) -> str:
    """
    Format currency amount.

    Args:
        amount: Numeric amount
        currency: Currency code (EUR, USD, etc.)

    Returns:
        Formatted string
    """
    symbols = {
        'EUR': '€',
        'USD': '$',
        'GBP': '£',
        'CHF': 'CHF',
    }

    symbol = symbols.get(currency, currency)

    if currency == 'CHF':
        return f"{symbol} {amount:,.0f}"
    else:
        return f"{symbol}{amount:,.0f}"
