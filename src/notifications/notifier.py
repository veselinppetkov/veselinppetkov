"""
Notification system for price comparison alerts.
"""
import csv
import json
from datetime import datetime
from pathlib import Path
from typing import List
from loguru import logger

from src.models.watch import PriceComparison
from src.utils.helpers import format_currency, sanitize_filename


class Notifier:
    """
    Multi-channel notification system.

    Supports console output, CSV export, HTML reports, and email.
    """

    def __init__(self, config: dict):
        """
        Initialize notifier.

        Args:
            config: Configuration dictionary
        """
        self.config = config.get('notifications', {})
        self.console_config = self.config.get('console', {})
        self.csv_config = self.config.get('csv', {})
        self.html_config = self.config.get('html', {})
        self.email_config = self.config.get('email', {})

    def notify(
        self,
        opportunities: List[PriceComparison],
        stats: dict
    ):
        """
        Send notifications through all enabled channels.

        Args:
            opportunities: List of price opportunities
            stats: Summary statistics
        """
        if not opportunities:
            logger.info("No opportunities to report")

            # Don't send notifications if no opportunities and send_empty is False
            if not self.email_config.get('send_empty', False):
                return

        # Console output
        if self.console_config.get('enabled', True):
            self._console_report(opportunities, stats)

        # CSV export
        if self.csv_config.get('enabled', True):
            self._export_csv(opportunities)

        # HTML report
        if self.html_config.get('enabled', True):
            self._export_html(opportunities, stats)

        # Email notification
        if self.email_config.get('enabled', False):
            self._send_email(opportunities, stats)

    def _console_report(
        self,
        opportunities: List[PriceComparison],
        stats: dict
    ):
        """
        Print report to console.

        Args:
            opportunities: List of opportunities
            stats: Summary statistics
        """
        print("\n" + "=" * 80)
        print("WATCH PRICE COMPARISON REPORT".center(80))
        print("=" * 80 + "\n")

        # Summary statistics
        print("SUMMARY STATISTICS")
        print("-" * 80)
        print(f"Total watches analyzed:    {stats['total_watches']}")
        print(f"Matches found on Chrono24: {stats['matches_found']}")
        print(f"Opportunities found:       {stats['opportunities']}")
        print(f"Total potential savings:   €{stats['total_savings']:,.0f}")
        print(f"Average savings per deal:  €{stats['average_savings']:,.0f}")
        print()

        if not opportunities:
            print("No opportunities found where InternationalWatches is cheaper.\n")
            return

        # Opportunities
        print(f"TOP OPPORTUNITIES (showing up to {self.console_config.get('max_results', 50)})")
        print("=" * 80)

        max_results = self.console_config.get('max_results', 50)
        show_details = self.console_config.get('show_details', True)

        for i, comp in enumerate(opportunities[:max_results], 1):
            watch = comp.watch
            c24 = comp.chrono24_match

            print(f"\n[{i}] {watch.brand} {watch.model}")
            print("-" * 80)

            if watch.reference:
                print(f"Reference:        {watch.reference}")

            if watch.year:
                print(f"Year:             {watch.year}")

            print(f"Condition:        {watch.condition}")

            # Prices
            iw_price = format_currency(watch.price, watch.currency)
            c24_price = format_currency(c24.price, c24.currency)

            print(f"\nInternationalW:   {iw_price}")
            print(f"Chrono24:         {c24_price}")
            print(f"Savings:          €{comp.price_difference:,.0f} ({comp.savings_percent:.1f}%)")

            if show_details:
                if watch.diameter:
                    print(f"Diameter:         {watch.diameter}")

                if watch.box_papers:
                    print(f"Box/Papers:       {watch.box_papers}")

                print(f"\nIW Link:          {watch.url}")
                print(f"C24 Link:         {c24.url}")

        print("\n" + "=" * 80 + "\n")

    def _export_csv(self, opportunities: List[PriceComparison]):
        """
        Export opportunities to CSV file.

        Args:
            opportunities: List of opportunities
        """
        output_dir = Path(self.csv_config.get('output_dir', './reports'))
        output_dir.mkdir(parents=True, exist_ok=True)

        # Generate filename
        filename_pattern = self.csv_config.get('filename_pattern', 'watch_deals_{date}.csv')
        filename = filename_pattern.format(date=datetime.now().strftime('%Y%m%d_%H%M%S'))
        filepath = output_dir / filename

        logger.info(f"Exporting CSV to: {filepath}")

        try:
            with open(filepath, 'w', newline='', encoding='utf-8') as csvfile:
                fieldnames = [
                    'Brand', 'Model', 'Reference', 'Year', 'Condition',
                    'IW_Price', 'C24_Price', 'Currency',
                    'Savings_Amount', 'Savings_Percent',
                    'Diameter', 'Box_Papers',
                    'IW_URL', 'C24_URL',
                    'Match_Score'
                ]

                writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
                writer.writeheader()

                for comp in opportunities:
                    watch = comp.watch
                    c24 = comp.chrono24_match

                    writer.writerow({
                        'Brand': watch.brand,
                        'Model': watch.model,
                        'Reference': watch.reference or '',
                        'Year': watch.year or '',
                        'Condition': watch.condition,
                        'IW_Price': watch.price,
                        'C24_Price': c24.price,
                        'Currency': watch.currency,
                        'Savings_Amount': round(comp.price_difference, 2),
                        'Savings_Percent': round(comp.savings_percent, 2),
                        'Diameter': watch.diameter or '',
                        'Box_Papers': watch.box_papers or '',
                        'IW_URL': watch.url,
                        'C24_URL': c24.url,
                        'Match_Score': round(c24.match_score, 1)
                    })

            logger.info(f"CSV exported successfully: {filepath}")

        except Exception as e:
            logger.error(f"Error exporting CSV: {e}")

    def _export_html(
        self,
        opportunities: List[PriceComparison],
        stats: dict
    ):
        """
        Export opportunities to HTML report.

        Args:
            opportunities: List of opportunities
            stats: Summary statistics
        """
        output_dir = Path(self.html_config.get('output_dir', './reports'))
        output_dir.mkdir(parents=True, exist_ok=True)

        filename_pattern = self.html_config.get('filename_pattern', 'watch_deals_{date}.html')
        filename = filename_pattern.format(date=datetime.now().strftime('%Y%m%d_%H%M%S'))
        filepath = output_dir / filename

        logger.info(f"Generating HTML report: {filepath}")

        try:
            html = self._generate_html(opportunities, stats)

            with open(filepath, 'w', encoding='utf-8') as f:
                f.write(html)

            logger.info(f"HTML report generated: {filepath}")

        except Exception as e:
            logger.error(f"Error generating HTML report: {e}")

    def _generate_html(
        self,
        opportunities: List[PriceComparison],
        stats: dict
    ) -> str:
        """
        Generate HTML report content.

        Args:
            opportunities: List of opportunities
            stats: Summary statistics

        Returns:
            HTML string
        """
        now = datetime.now().strftime('%Y-%m-%d %H:%M:%S')

        html = f"""
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Watch Price Comparison Report - {now}</title>
    <style>
        body {{
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
            margin: 0;
            padding: 20px;
            background: #f5f5f5;
        }}
        .container {{
            max-width: 1200px;
            margin: 0 auto;
            background: white;
            padding: 30px;
            border-radius: 8px;
            box-shadow: 0 2px 8px rgba(0,0,0,0.1);
        }}
        h1 {{
            color: #333;
            border-bottom: 3px solid #007bff;
            padding-bottom: 10px;
        }}
        .stats {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 20px;
            margin: 30px 0;
        }}
        .stat-card {{
            background: #f8f9fa;
            padding: 20px;
            border-radius: 6px;
            border-left: 4px solid #007bff;
        }}
        .stat-label {{
            font-size: 14px;
            color: #666;
            margin-bottom: 5px;
        }}
        .stat-value {{
            font-size: 24px;
            font-weight: bold;
            color: #333;
        }}
        table {{
            width: 100%;
            border-collapse: collapse;
            margin-top: 30px;
        }}
        th {{
            background: #007bff;
            color: white;
            padding: 12px;
            text-align: left;
            font-weight: 600;
        }}
        td {{
            padding: 12px;
            border-bottom: 1px solid #ddd;
        }}
        tr:hover {{
            background: #f8f9fa;
        }}
        .savings {{
            color: #28a745;
            font-weight: bold;
        }}
        .watch-image {{
            max-width: 80px;
            height: auto;
            border-radius: 4px;
        }}
        a {{
            color: #007bff;
            text-decoration: none;
        }}
        a:hover {{
            text-decoration: underline;
        }}
        .footer {{
            margin-top: 40px;
            padding-top: 20px;
            border-top: 1px solid #ddd;
            color: #666;
            font-size: 14px;
            text-align: center;
        }}
    </style>
</head>
<body>
    <div class="container">
        <h1>Watch Price Comparison Report</h1>
        <p>Generated: {now}</p>

        <div class="stats">
            <div class="stat-card">
                <div class="stat-label">Total Watches</div>
                <div class="stat-value">{stats['total_watches']}</div>
            </div>
            <div class="stat-card">
                <div class="stat-label">Opportunities</div>
                <div class="stat-value">{stats['opportunities']}</div>
            </div>
            <div class="stat-card">
                <div class="stat-label">Total Savings</div>
                <div class="stat-value">€{stats['total_savings']:,.0f}</div>
            </div>
            <div class="stat-card">
                <div class="stat-label">Avg Savings</div>
                <div class="stat-value">€{stats['average_savings']:,.0f}</div>
            </div>
        </div>

        <h2>Opportunities</h2>
        <table>
            <thead>
                <tr>
                    <th>Watch</th>
                    <th>Reference</th>
                    <th>Condition</th>
                    <th>IW Price</th>
                    <th>C24 Price</th>
                    <th>Savings</th>
                    <th>Links</th>
                </tr>
            </thead>
            <tbody>
"""

        for comp in opportunities:
            watch = comp.watch
            c24 = comp.chrono24_match

            html += f"""
                <tr>
                    <td><strong>{watch.brand}</strong><br>{watch.model}</td>
                    <td>{watch.reference or 'N/A'}</td>
                    <td>{watch.condition}</td>
                    <td>€{watch.price:,.0f}</td>
                    <td>€{c24.price:,.0f}</td>
                    <td class="savings">€{comp.price_difference:,.0f}<br>({comp.savings_percent:.1f}%)</td>
                    <td>
                        <a href="{watch.url}" target="_blank">IW</a> |
                        <a href="{c24.url}" target="_blank">C24</a>
                    </td>
                </tr>
"""

        html += """
            </tbody>
        </table>

        <div class="footer">
            <p>Watch Price Comparison System | Data sources: InternationalWatches.eu & Chrono24.com</p>
        </div>
    </div>
</body>
</html>
"""

        return html

    def _send_email(
        self,
        opportunities: List[PriceComparison],
        stats: dict
    ):
        """
        Send email notification.

        Args:
            opportunities: List of opportunities
            stats: Summary statistics
        """
        if not opportunities and not self.email_config.get('send_empty', False):
            logger.info("Skipping email - no opportunities and send_empty=False")
            return

        logger.info("Sending email notification")

        try:
            import smtplib
            from email.mime.text import MIMEText
            from email.mime.multipart import MIMEMultipart

            # Email configuration
            smtp_server = self.email_config.get('smtp_server')
            smtp_port = self.email_config.get('smtp_port', 587)
            username = self.email_config.get('username')
            password = self.email_config.get('password')
            from_addr = self.email_config.get('from')
            to_addrs = self.email_config.get('to', [])
            subject_prefix = self.email_config.get('subject_prefix', '[Watch Deals]')

            if not all([smtp_server, username, password, from_addr, to_addrs]):
                logger.warning("Email not configured properly, skipping")
                return

            # Create message
            msg = MIMEMultipart('alternative')
            msg['Subject'] = f"{subject_prefix} {len(opportunities)} opportunities found"
            msg['From'] = from_addr
            msg['To'] = ', '.join(to_addrs)

            # Generate HTML body
            html_body = self._generate_html(opportunities, stats)

            # Attach HTML
            msg.attach(MIMEText(html_body, 'html'))

            # Send email
            with smtplib.SMTP(smtp_server, smtp_port) as server:
                if self.email_config.get('use_tls', True):
                    server.starttls()

                server.login(username, password)
                server.send_message(msg)

            logger.info(f"Email sent successfully to {', '.join(to_addrs)}")

        except Exception as e:
            logger.error(f"Error sending email: {e}")
