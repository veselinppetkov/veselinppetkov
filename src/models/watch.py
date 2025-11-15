"""
Data models for watch price comparison system.
"""
from dataclasses import dataclass, field, asdict
from datetime import datetime
from typing import Optional
from enum import Enum


class WatchCondition(Enum):
    """Standard watch conditions."""
    NEW = "New"
    LIKE_NEW = "Like New"
    VERY_GOOD = "Very Good"
    GOOD = "Good"
    FAIR = "Fair"
    UNWORN = "Unworn"


@dataclass
class Watch:
    """Represents a watch listing from InternationalWatches."""

    # Required fields
    brand: str
    model: str
    price: float
    currency: str
    condition: str
    url: str

    # Optional fields
    reference: Optional[str] = None
    year: Optional[int] = None
    material: Optional[str] = None
    diameter: Optional[str] = None
    box_papers: Optional[str] = None
    image_url: Optional[str] = None
    description: Optional[str] = None

    # Metadata
    id: str = field(default_factory=lambda: f"iw_{datetime.now().timestamp()}")
    source: str = "internationalwatches"
    scraped_at: datetime = field(default_factory=datetime.now)

    def __post_init__(self):
        """Validate and normalize data."""
        # Normalize brand and model
        self.brand = self.brand.strip()
        self.model = self.model.strip()

        # Normalize reference number
        if self.reference:
            self.reference = self.normalize_reference(self.reference)

        # Validate price
        if self.price <= 0:
            raise ValueError(f"Invalid price: {self.price}")

    @staticmethod
    def normalize_reference(ref: str) -> str:
        """
        Normalize reference number for better matching.
        Removes spaces, dashes, and converts to uppercase.
        """
        if not ref:
            return ""
        return ref.replace(" ", "").replace("-", "").replace(".", "").upper()

    def to_dict(self) -> dict:
        """Convert to dictionary."""
        data = asdict(self)
        data['scraped_at'] = self.scraped_at.isoformat()
        return data


@dataclass
class Chrono24Listing:
    """Represents a watch listing from Chrono24."""

    brand: str
    model: str
    price: float
    currency: str
    condition: str
    url: str

    reference: Optional[str] = None
    year: Optional[int] = None
    seller_location: Optional[str] = None
    seller_name: Optional[str] = None

    # Matching metadata
    match_score: float = 0.0
    matched_at: datetime = field(default_factory=datetime.now)

    def __post_init__(self):
        """Normalize data."""
        if self.reference:
            self.reference = Watch.normalize_reference(self.reference)

    def to_dict(self) -> dict:
        """Convert to dictionary."""
        data = asdict(self)
        data['matched_at'] = self.matched_at.isoformat()
        return data


@dataclass
class PriceComparison:
    """Represents a price comparison between IW and Chrono24."""

    watch: Watch
    chrono24_match: Optional[Chrono24Listing]

    # Comparison results
    price_difference: float = 0.0  # C24 price - IW price (positive = savings)
    savings_percent: float = 0.0
    is_opportunity: bool = False  # True if IW price <= C24 price

    compared_at: datetime = field(default_factory=datetime.now)

    def __post_init__(self):
        """Calculate comparison metrics."""
        if self.chrono24_match:
            # Both prices should be in same currency (normalized upstream)
            iw_price = self.watch.price
            c24_price = self.chrono24_match.price

            self.price_difference = c24_price - iw_price

            if c24_price > 0:
                self.savings_percent = (self.price_difference / c24_price) * 100

            self.is_opportunity = self.price_difference >= 0

    def to_dict(self) -> dict:
        """Convert to dictionary for reporting."""
        return {
            'watch': self.watch.to_dict(),
            'chrono24_match': self.chrono24_match.to_dict() if self.chrono24_match else None,
            'price_difference': round(self.price_difference, 2),
            'savings_percent': round(self.savings_percent, 2),
            'is_opportunity': self.is_opportunity,
            'compared_at': self.compared_at.isoformat()
        }

    def get_summary(self) -> str:
        """Get a human-readable summary."""
        if not self.chrono24_match:
            return f"{self.watch.brand} {self.watch.model} - No match found on Chrono24"

        currency = self.watch.currency
        iw_price = self.watch.price
        c24_price = self.chrono24_match.price

        if self.is_opportunity:
            return (
                f"{self.watch.brand} {self.watch.model} - "
                f"OPPORTUNITY! IW: {currency}{iw_price:,.0f} vs C24: {currency}{c24_price:,.0f} "
                f"(Save {currency}{self.price_difference:,.0f} / {self.savings_percent:.1f}%)"
            )
        else:
            loss = abs(self.price_difference)
            return (
                f"{self.watch.brand} {self.watch.model} - "
                f"More expensive. IW: {currency}{iw_price:,.0f} vs C24: {currency}{c24_price:,.0f} "
                f"(+{currency}{loss:,.0f})"
            )


@dataclass
class ScrapingResult:
    """Result of a scraping operation."""

    success: bool
    watches: list[Watch] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)
    scraped_at: datetime = field(default_factory=datetime.now)

    def __len__(self):
        return len(self.watches)

    def add_watch(self, watch: Watch):
        """Add a watch to results."""
        self.watches.append(watch)

    def add_error(self, error: str):
        """Add an error message."""
        self.errors.append(error)
        self.success = False
