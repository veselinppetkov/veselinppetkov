#!/usr/bin/env python3
"""
Automated scheduler for watch price comparison.

Runs the comparison on a regular schedule.
"""
import schedule
import time
from datetime import datetime
from loguru import logger
import subprocess
import sys


def run_comparison():
    """Execute the main comparison script."""
    logger.info(f"Starting scheduled comparison at {datetime.now()}")

    try:
        result = subprocess.run(
            [sys.executable, 'main.py'],
            capture_output=True,
            text=True
        )

        if result.returncode == 0:
            logger.success("Comparison completed successfully")
        else:
            logger.error(f"Comparison failed with code {result.returncode}")
            logger.error(result.stderr)

    except Exception as e:
        logger.error(f"Error running comparison: {e}")


def main():
    """Main scheduler loop."""
    logger.info("Watch Price Comparison Scheduler starting...")

    # Schedule options (uncomment the one you want):

    # Run daily at 9:00 AM
    schedule.every().day.at("09:00").do(run_comparison)

    # Run every 6 hours
    # schedule.every(6).hours.do(run_comparison)

    # Run every day at specific times
    # schedule.every().day.at("09:00").do(run_comparison)
    # schedule.every().day.at("18:00").do(run_comparison)

    # Run once per week (Monday at 9 AM)
    # schedule.every().monday.at("09:00").do(run_comparison)

    logger.info("Scheduler configured. Waiting for scheduled times...")
    logger.info("Press Ctrl+C to stop")

    # Run once immediately (optional)
    # run_comparison()

    # Keep running
    try:
        while True:
            schedule.run_pending()
            time.sleep(60)  # Check every minute

    except KeyboardInterrupt:
        logger.info("Scheduler stopped by user")


if __name__ == '__main__':
    main()
