"""
Price comparison engine for watch listings.
"""
from typing import List
from loguru import logger

from src.models.watch import Watch, Chrono24Listing, PriceComparison
from src.scrapers.chrono24_scraper import Chrono24Scraper
from src.utils.matcher import WatchMatcher


class PriceComparator:
    """
    Main price comparison engine.

    Coordinates scraping, matching, and price comparison.
    """

    def __init__(self, config: dict):
        """
        Initialize comparator.

        Args:
            config: Configuration dictionary
        """
        self.config = config
        self.chrono24_scraper = Chrono24Scraper(config)
        self.matcher = WatchMatcher(config)

        self.min_savings = config.get('comparison', {}).get('min_savings', 0)
        self.min_savings_percent = config.get('comparison', {}).get('min_savings_percent', 0)

    def compare_watches(self, watches: List[Watch]) -> List[PriceComparison]:
        """
        Compare list of watches against Chrono24 prices.

        Args:
            watches: List of watches from InternationalWatches

        Returns:
            List of price comparisons
        """
        logger.info(f"Starting price comparison for {len(watches)} watches")

        comparisons = []

        for i, watch in enumerate(watches, 1):
            logger.info(f"Processing watch {i}/{len(watches)}: {watch.brand} {watch.model}")

            try:
                comparison = self._compare_single_watch(watch)
                comparisons.append(comparison)

            except Exception as e:
                logger.error(f"Error comparing watch {watch.brand} {watch.model}: {e}")
                # Create comparison with no match
                comparisons.append(PriceComparison(
                    watch=watch,
                    chrono24_match=None
                ))

        logger.info(f"Completed {len(comparisons)} comparisons")

        return comparisons

    def _compare_single_watch(self, watch: Watch) -> PriceComparison:
        """
        Compare a single watch against Chrono24.

        Args:
            watch: Watch to compare

        Returns:
            PriceComparison result
        """
        # Search Chrono24 for matching listings
        chrono24_listings = self.chrono24_scraper.search_watch(watch)

        if not chrono24_listings:
            logger.warning(f"No Chrono24 listings found for {watch.brand} {watch.model}")
            return PriceComparison(watch=watch, chrono24_match=None)

        # Filter listings by condition
        filtered_listings = self.matcher.filter_by_condition(
            watch.condition,
            chrono24_listings
        )

        # Filter by year range
        filtered_listings = self.matcher.filter_by_year_range(
            watch.year,
            filtered_listings
        )

        if not filtered_listings:
            logger.warning(
                f"No compatible Chrono24 listings after filtering for {watch.brand} {watch.model}"
            )
            # Fall back to all listings
            filtered_listings = chrono24_listings

        # Find best match
        best_match = self.matcher.find_best_match(watch, filtered_listings)

        if not best_match:
            # If no good match, use cheapest listing as fallback
            logger.info("No good match found, using cheapest listing")
            best_match = self.chrono24_scraper.get_cheapest_listing(chrono24_listings)

        # Create comparison
        comparison = PriceComparison(
            watch=watch,
            chrono24_match=best_match
        )

        logger.info(
            f"Comparison result: IW €{watch.price:,.0f} vs "
            f"C24 €{best_match.price:,.0f} = "
            f"{'OPPORTUNITY' if comparison.is_opportunity else 'More expensive'} "
            f"(€{comparison.price_difference:,.0f})"
        )

        return comparison

    def filter_opportunities(
        self,
        comparisons: List[PriceComparison]
    ) -> List[PriceComparison]:
        """
        Filter comparisons to show only opportunities.

        Args:
            comparisons: List of all comparisons

        Returns:
            Filtered list of opportunities
        """
        opportunities = [
            comp for comp in comparisons
            if comp.is_opportunity
            and comp.chrono24_match is not None
            and comp.price_difference >= self.min_savings
            and comp.savings_percent >= self.min_savings_percent
        ]

        logger.info(
            f"Found {len(opportunities)} opportunities out of {len(comparisons)} comparisons"
        )

        # Sort by absolute savings (descending)
        opportunities.sort(key=lambda x: x.price_difference, reverse=True)

        return opportunities

    def get_summary_stats(self, comparisons: List[PriceComparison]) -> dict:
        """
        Get summary statistics for comparisons.

        Args:
            comparisons: List of comparisons

        Returns:
            Dictionary of statistics
        """
        total = len(comparisons)
        with_matches = sum(1 for c in comparisons if c.chrono24_match is not None)
        opportunities = sum(1 for c in comparisons if c.is_opportunity)

        total_savings = sum(
            c.price_difference for c in comparisons
            if c.is_opportunity and c.chrono24_match is not None
        )

        avg_savings = total_savings / opportunities if opportunities > 0 else 0

        best_deal = None
        if opportunities > 0:
            best_deal = max(
                (c for c in comparisons if c.is_opportunity),
                key=lambda x: x.price_difference
            )

        return {
            'total_watches': total,
            'matches_found': with_matches,
            'opportunities': opportunities,
            'total_savings': round(total_savings, 2),
            'average_savings': round(avg_savings, 2),
            'best_deal': best_deal
        }
