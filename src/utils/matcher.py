"""
Matching engine for comparing watches across different sources.
"""
from typing import Optional
from loguru import logger
from fuzzywuzzy import fuzz

from src.models.watch import Watch, Chrono24Listing


class WatchMatcher:
    """
    Intelligent watch matching engine.

    Matches watches from InternationalWatches to Chrono24 listings
    using multiple criteria with weighted scoring.
    """

    def __init__(self, config: dict):
        """
        Initialize matcher with configuration.

        Args:
            config: Configuration dictionary
        """
        self.min_score = config.get('matching', {}).get('min_score', 70)
        self.max_year_diff = config.get('matching', {}).get('max_year_difference', 2)
        self.condition_mapping = config.get('matching', {}).get('condition_mapping', {})

    def calculate_match_score(
        self,
        watch: Watch,
        listing: Chrono24Listing
    ) -> float:
        """
        Calculate match score between a watch and Chrono24 listing.

        Scoring breakdown:
        - Reference number match: 50 points (highest priority)
        - Brand match: 20 points (must match)
        - Model similarity: 15 points (fuzzy)
        - Condition match: 10 points
        - Year proximity: 5 points

        Args:
            watch: Watch from InternationalWatches
            listing: Listing from Chrono24

        Returns:
            Score from 0-100, where higher is better match
        """
        score = 0.0

        # Brand must match (case-insensitive)
        if watch.brand.lower() != listing.brand.lower():
            logger.debug(f"Brand mismatch: {watch.brand} != {listing.brand}")
            return 0.0

        score += 20

        # Reference number (highest weight)
        if watch.reference and listing.reference:
            if watch.reference == listing.reference:
                logger.debug(f"Reference exact match: {watch.reference}")
                score += 50
            else:
                # Partial reference match
                ref_similarity = fuzz.ratio(watch.reference, listing.reference)
                if ref_similarity > 80:
                    score += (ref_similarity / 100) * 50
                    logger.debug(
                        f"Reference partial match: {watch.reference} ~ {listing.reference} "
                        f"({ref_similarity}%)"
                    )

        # Model name similarity (fuzzy matching)
        model_similarity = fuzz.token_sort_ratio(watch.model, listing.model)
        score += (model_similarity / 100) * 15
        logger.debug(f"Model similarity: {watch.model} ~ {listing.model} ({model_similarity}%)")

        # Condition matching
        if self._conditions_match(watch.condition, listing.condition):
            score += 10
            logger.debug(f"Condition match: {watch.condition} ~ {listing.condition}")

        # Year proximity
        if watch.year and listing.year:
            year_diff = abs(watch.year - listing.year)
            if year_diff == 0:
                score += 5
            elif year_diff <= self.max_year_diff:
                # Partial points for close years
                score += 5 * (1 - year_diff / (self.max_year_diff + 1))

            logger.debug(f"Year comparison: {watch.year} vs {listing.year} (diff: {year_diff})")

        logger.info(
            f"Match score for {watch.brand} {watch.model} vs "
            f"{listing.brand} {listing.model}: {score:.1f}"
        )

        return score

    def _conditions_match(self, condition1: str, condition2: str) -> bool:
        """
        Check if two conditions are compatible.

        Uses condition mapping from config to determine if conditions
        from different sources are equivalent.

        Args:
            condition1: Condition from first source
            condition2: Condition from second source

        Returns:
            True if conditions match
        """
        # Exact match
        if condition1.lower() == condition2.lower():
            return True

        # Check mapping
        for key, values in self.condition_mapping.items():
            if condition1 in values or condition1 == key:
                if condition2 in values or condition2 == key:
                    return True

        return False

    def find_best_match(
        self,
        watch: Watch,
        listings: list[Chrono24Listing]
    ) -> Optional[Chrono24Listing]:
        """
        Find the best matching listing for a watch.

        Calculates match scores for all listings and returns the best match
        if it meets the minimum score threshold.

        Args:
            watch: Watch to match
            listings: List of potential Chrono24 listings

        Returns:
            Best matching listing or None if no good match found
        """
        if not listings:
            logger.debug(f"No listings to match for {watch.brand} {watch.model}")
            return None

        best_match = None
        best_score = 0.0

        for listing in listings:
            score = self.calculate_match_score(watch, listing)

            if score > best_score:
                best_score = score
                best_match = listing

        if best_match and best_score >= self.min_score:
            best_match.match_score = best_score
            logger.info(
                f"Best match for {watch.brand} {watch.model}: "
                f"{best_match.brand} {best_match.model} (score: {best_score:.1f})"
            )
            return best_match
        else:
            logger.warning(
                f"No good match found for {watch.brand} {watch.model} "
                f"(best score: {best_score:.1f}, threshold: {self.min_score})"
            )
            return None

    def filter_by_condition(
        self,
        target_condition: str,
        listings: list[Chrono24Listing]
    ) -> list[Chrono24Listing]:
        """
        Filter listings by compatible condition.

        Args:
            target_condition: Condition to match
            listings: List of listings to filter

        Returns:
            Filtered list of listings
        """
        filtered = [
            listing for listing in listings
            if self._conditions_match(target_condition, listing.condition)
        ]

        logger.debug(
            f"Filtered {len(listings)} listings to {len(filtered)} "
            f"matching condition: {target_condition}"
        )

        return filtered

    def filter_by_year_range(
        self,
        target_year: Optional[int],
        listings: list[Chrono24Listing]
    ) -> list[Chrono24Listing]:
        """
        Filter listings by year proximity.

        Args:
            target_year: Target year (or None)
            listings: List of listings to filter

        Returns:
            Filtered list of listings
        """
        if target_year is None:
            return listings

        filtered = []
        for listing in listings:
            if listing.year is None:
                # Include listings without year info
                filtered.append(listing)
            elif abs(listing.year - target_year) <= self.max_year_diff:
                filtered.append(listing)

        logger.debug(
            f"Filtered {len(listings)} listings to {len(filtered)} "
            f"within ±{self.max_year_diff} years of {target_year}"
        )

        return filtered
