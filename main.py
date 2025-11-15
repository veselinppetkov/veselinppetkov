#!/usr/bin/env python3
"""
Watch Price Comparison System - Main Entry Point

Compares watch prices between InternationalWatches.eu and Chrono24.com,
alerting when better deals are found.
"""
import sys
from pathlib import Path
from datetime import datetime
import yaml
from loguru import logger

# Add src to path
sys.path.insert(0, str(Path(__file__).parent))

from src.models.watch import Watch
from src.scrapers.internationalwatches_scraper import InternationalWatchesScraper
from src.comparator import PriceComparator
from src.notifications.notifier import Notifier


def load_config(config_path: str = 'config/config.yaml') -> dict:
    """
    Load configuration from YAML file.

    Args:
        config_path: Path to config file

    Returns:
        Configuration dictionary
    """
    config_file = Path(config_path)

    if not config_file.exists():
        logger.warning(f"Config file not found: {config_path}, using defaults")
        return {}

    with open(config_file, 'r') as f:
        config = yaml.safe_load(f)

    return config


def setup_logging(config: dict):
    """
    Configure logging.

    Args:
        config: Configuration dictionary
    """
    log_config = config.get('logging', {})

    # Remove default handler
    logger.remove()

    # Console handler
    logger.add(
        sys.stderr,
        level=log_config.get('level', 'INFO'),
        format=log_config.get('format', '{time:YYYY-MM-DD HH:mm:ss} | {level} | {message}')
    )

    # File handler
    log_file = log_config.get('file', './logs/watch_scraper.log')
    log_path = Path(log_file)
    log_path.parent.mkdir(parents=True, exist_ok=True)

    logger.add(
        log_file,
        rotation=log_config.get('rotation', '1 day'),
        retention=log_config.get('retention', '30 days'),
        level=log_config.get('level', 'INFO'),
        format=log_config.get('format', '{time:YYYY-MM-DD HH:mm:ss} | {level} | {message}')
    )


def main():
    """Main execution function."""
    start_time = datetime.now()

    print("\n" + "=" * 80)
    print("WATCH PRICE COMPARISON SYSTEM".center(80))
    print("=" * 80 + "\n")

    # Load configuration
    logger.info("Loading configuration")
    config = load_config()

    # Setup logging
    setup_logging(config)

    logger.info("Starting watch price comparison system")
    logger.info(f"Start time: {start_time}")

    try:
        # Step 1: Scrape InternationalWatches
        logger.info("=" * 80)
        logger.info("STEP 1: Scraping InternationalWatches.eu")
        logger.info("=" * 80)

        iw_scraper = InternationalWatchesScraper(config)
        scraping_result = iw_scraper.scrape()

        if not scraping_result.success:
            logger.error("Scraping failed, aborting")
            logger.error(f"Errors: {scraping_result.errors}")
            return 1

        watches = scraping_result.watches

        logger.info(f"Successfully scraped {len(watches)} watches")

        if not watches:
            logger.warning("No watches found, nothing to compare")
            return 0

        # Step 2: Compare prices
        logger.info("=" * 80)
        logger.info("STEP 2: Comparing prices with Chrono24")
        logger.info("=" * 80)

        comparator = PriceComparator(config)
        comparisons = comparator.compare_watches(watches)

        # Step 3: Filter opportunities
        logger.info("=" * 80)
        logger.info("STEP 3: Filtering opportunities")
        logger.info("=" * 80)

        opportunities = comparator.filter_opportunities(comparisons)

        logger.info(f"Found {len(opportunities)} opportunities")

        # Step 4: Generate statistics
        stats = comparator.get_summary_stats(comparisons)

        # Step 5: Send notifications
        logger.info("=" * 80)
        logger.info("STEP 4: Sending notifications")
        logger.info("=" * 80)

        notifier = Notifier(config)
        notifier.notify(opportunities, stats)

        # Summary
        end_time = datetime.now()
        duration = (end_time - start_time).total_seconds()

        logger.info("=" * 80)
        logger.info("EXECUTION SUMMARY")
        logger.info("=" * 80)
        logger.info(f"Total watches analyzed:     {len(watches)}")
        logger.info(f"Comparisons completed:      {len(comparisons)}")
        logger.info(f"Opportunities found:        {len(opportunities)}")
        logger.info(f"Total potential savings:    €{stats['total_savings']:,.0f}")
        logger.info(f"Execution time:             {duration:.1f} seconds")
        logger.info(f"End time:                   {end_time}")
        logger.info("=" * 80)

        logger.success("Watch price comparison completed successfully!")

        return 0

    except KeyboardInterrupt:
        logger.warning("\nExecution interrupted by user")
        return 130

    except Exception as e:
        logger.exception(f"Fatal error: {e}")
        return 1


if __name__ == '__main__':
    sys.exit(main())
