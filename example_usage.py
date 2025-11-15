#!/usr/bin/env python3
"""
Example usage of the Watch Price Comparison System.

This demonstrates how to use the system programmatically.
"""
import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent))

from src.models.watch import Watch, Chrono24Listing, PriceComparison
from src.scrapers.internationalwatches_scraper import InternationalWatchesScraper
from src.scrapers.chrono24_scraper import Chrono24Scraper
from src.utils.matcher import WatchMatcher
from src.comparator import PriceComparator
from src.notifications.notifier import Notifier
import yaml


def example_1_basic_scraping():
    """Example 1: Basic scraping of InternationalWatches."""
    print("\n=== Example 1: Basic Scraping ===\n")

    # Load config
    with open('config/config.yaml', 'r') as f:
        config = yaml.safe_load(f)

    # Initialize scraper
    scraper = InternationalWatchesScraper(config)

    # Scrape watches
    result = scraper.scrape()

    print(f"Success: {result.success}")
    print(f"Watches found: {len(result.watches)}")

    if result.watches:
        print("\nFirst watch:")
        watch = result.watches[0]
        print(f"  Brand: {watch.brand}")
        print(f"  Model: {watch.model}")
        print(f"  Price: {watch.currency}{watch.price:,.0f}")


def example_2_manual_watch_comparison():
    """Example 2: Manually compare a specific watch."""
    print("\n=== Example 2: Manual Watch Comparison ===\n")

    # Load config
    with open('config/config.yaml', 'r') as f:
        config = yaml.safe_load(f)

    # Create a watch manually
    watch = Watch(
        brand="Rolex",
        model="Submariner Date",
        reference="116610LN",
        year=2019,
        condition="Very Good",
        price=8500.0,
        currency="EUR",
        url="https://example.com/watch"
    )

    print(f"Searching Chrono24 for: {watch.brand} {watch.model}")

    # Search Chrono24
    c24_scraper = Chrono24Scraper(config)
    listings = c24_scraper.search_watch(watch)

    print(f"Found {len(listings)} listings on Chrono24")

    if listings:
        # Get cheapest
        cheapest = c24_scraper.get_cheapest_listing(listings)
        print(f"\nCheapest listing:")
        print(f"  Price: {cheapest.currency}{cheapest.price:,.0f}")
        print(f"  Condition: {cheapest.condition}")

        # Compare
        comparison = PriceComparison(watch=watch, chrono24_match=cheapest)
        print(f"\n{comparison.get_summary()}")


def example_3_matching_engine():
    """Example 3: Using the matching engine."""
    print("\n=== Example 3: Matching Engine ===\n")

    # Load config
    with open('config/config.yaml', 'r') as f:
        config = yaml.safe_load(f)

    # Create test data
    watch = Watch(
        brand="Omega",
        model="Speedmaster Professional",
        reference="31130423001005",
        year=2020,
        condition="Like New",
        price=5000.0,
        currency="EUR",
        url="https://example.com/omega"
    )

    # Potential matches with varying quality
    listings = [
        Chrono24Listing(
            brand="Omega",
            model="Speedmaster Professional Moonwatch",
            reference="31130423001005",
            year=2020,
            condition="Like new",
            price=5500.0,
            currency="EUR",
            url="https://chrono24.com/exact-match"
        ),
        Chrono24Listing(
            brand="Omega",
            model="Speedmaster",
            reference="31130423001005",
            year=2019,
            condition="Very good",
            price=4800.0,
            currency="EUR",
            url="https://chrono24.com/close-match"
        ),
        Chrono24Listing(
            brand="Omega",
            model="Different Model",
            reference="12345",
            year=2020,
            condition="New",
            price=6000.0,
            currency="EUR",
            url="https://chrono24.com/poor-match"
        ),
    ]

    # Find best match
    matcher = WatchMatcher(config)

    print("Calculating match scores:\n")
    for listing in listings:
        score = matcher.calculate_match_score(watch, listing)
        print(f"  {listing.model[:40]:40} Score: {score:.1f}")

    best_match = matcher.find_best_match(watch, listings)

    if best_match:
        print(f"\nBest match: {best_match.model}")
        print(f"Match score: {best_match.match_score:.1f}")


def example_4_full_pipeline():
    """Example 4: Complete pipeline."""
    print("\n=== Example 4: Full Pipeline ===\n")

    # Load config
    with open('config/config.yaml', 'r') as f:
        config = yaml.safe_load(f)

    # Create sample watches
    watches = [
        Watch(
            brand="Rolex",
            model="Submariner",
            reference="116610LN",
            year=2019,
            condition="Very Good",
            price=8500.0,
            currency="EUR",
            url="https://example.com/rolex-sub"
        ),
        Watch(
            brand="Omega",
            model="Seamaster",
            reference="21030422003001",
            year=2021,
            condition="New",
            price=4200.0,
            currency="EUR",
            url="https://example.com/omega-sea"
        ),
    ]

    print(f"Processing {len(watches)} watches...\n")

    # Run comparison
    comparator = PriceComparator(config)
    comparisons = comparator.compare_watches(watches)

    # Filter opportunities
    opportunities = comparator.filter_opportunities(comparisons)

    # Get stats
    stats = comparator.get_summary_stats(comparisons)

    print(f"Results:")
    print(f"  Total watches: {stats['total_watches']}")
    print(f"  Opportunities: {stats['opportunities']}")
    print(f"  Total savings: €{stats['total_savings']:,.0f}")

    # Generate report
    if opportunities:
        notifier = Notifier(config)
        notifier._console_report(opportunities, stats)


def example_5_custom_notification():
    """Example 5: Custom notification."""
    print("\n=== Example 5: Custom Notification ===\n")

    # Create sample data
    watch = Watch(
        brand="Patek Philippe",
        model="Nautilus",
        reference="5711/1A",
        year=2020,
        condition="New",
        price=85000.0,
        currency="EUR",
        url="https://example.com/patek"
    )

    c24_listing = Chrono24Listing(
        brand="Patek Philippe",
        model="Nautilus 5711/1A",
        reference="5711/1A",
        year=2020,
        condition="Unworn",
        price=95000.0,
        currency="EUR",
        url="https://chrono24.com/patek",
        match_score=95.0
    )

    comparison = PriceComparison(watch=watch, chrono24_match=c24_listing)

    print(comparison.get_summary())
    print(f"\nThis is a great deal!")
    print(f"You could save €{comparison.price_difference:,.0f}")


if __name__ == '__main__':
    print("\n" + "=" * 80)
    print("WATCH PRICE COMPARISON - EXAMPLE USAGE".center(80))
    print("=" * 80)

    # Run examples
    try:
        example_1_basic_scraping()
    except Exception as e:
        print(f"Example 1 failed: {e}")

    try:
        example_3_matching_engine()
    except Exception as e:
        print(f"Example 3 failed: {e}")

    try:
        example_5_custom_notification()
    except Exception as e:
        print(f"Example 5 failed: {e}")

    print("\n" + "=" * 80)
    print("For full system execution, run: python main.py")
    print("=" * 80 + "\n")
