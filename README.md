# Watch Price Comparison Scraper

**Automated system for comparing watch prices between InternationalWatches.eu and Chrono24.com**

This system automatically scrapes watch listings from InternationalWatches.eu "New Arrivals" section, searches for equivalent watches on Chrono24, and alerts you when InternationalWatches has better deals.

## Features

- **Automated Scraping**: Extracts watch details from InternationalWatches.eu
- **Intelligent Matching**: Uses multi-factor matching algorithm (reference number, brand, model, condition, year)
- **Price Comparison**: Identifies opportunities where InternationalWatches is cheaper than Chrono24
- **Multiple Notifications**: Console reports, CSV exports, HTML reports, and email alerts
- **Configurable**: Extensive configuration options via YAML
- **Scheduled Execution**: Built-in scheduler for automated monitoring
- **Robust**: Rate limiting, retry logic, error handling

## System Architecture

```
┌─────────────┐
│  Scheduler  │
└──────┬──────┘
       │
       ▼
┌──────────────────────────────────────┐
│      Main Orchestrator (main.py)     │
└──────┬───────────────────────────────┘
       │
       ├─► InternationalWatches Scraper
       │   └─► Extract watch listings
       │
       ├─► Chrono24 Scraper
       │   └─► Search for matching watches
       │
       ├─► Matching Engine
       │   └─► Calculate match scores
       │
       ├─► Price Comparator
       │   └─► Identify opportunities
       │
       └─► Notifier
           └─► Console / CSV / HTML / Email
```

## Installation

### Prerequisites

- Python 3.9 or higher
- pip (Python package manager)

### Setup

1. **Clone the repository**:
```bash
git clone https://github.com/yourusername/watch-price-comparison.git
cd watch-price-comparison
```

2. **Create virtual environment**:
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

3. **Install dependencies**:
```bash
pip install -r requirements.txt
```

4. **Configure the system**:
```bash
# Copy example environment file
cp .env.example .env

# Edit configuration
nano config/config.yaml
```

## Configuration

### Basic Configuration (`config/config.yaml`)

The main configuration file controls all aspects of the system:

```yaml
scraping:
  internationalwatches:
    url: "https://www.internationalwatches.eu/new-arrivals"
    max_pages: 5
    delay: 2.0

  chrono24:
    base_url: "https://www.chrono24.com"
    search_delay: 3.0
    use_selenium: false  # Set to true if needed

matching:
  min_score: 70  # Match confidence threshold (0-100)
  max_year_difference: 2  # Allow ±2 years

comparison:
  base_currency: "EUR"
  min_savings: 0  # Minimum savings to report

notifications:
  console:
    enabled: true
    max_results: 50

  csv:
    enabled: true
    output_dir: "./reports"

  html:
    enabled: true
    output_dir: "./reports"

  email:
    enabled: false  # Enable for email alerts
```

### Environment Variables (`.env`)

For sensitive credentials:

```bash
# Email settings
EMAIL_USERNAME=your-email@gmail.com
EMAIL_PASSWORD=your-app-password

# Proxy (optional)
HTTP_PROXY=http://proxy:8080
```

## Usage

### Manual Execution

Run a single comparison:

```bash
python main.py
```

### Scheduled Execution

Run automatically on a schedule:

```bash
python scheduler.py
```

Edit `scheduler.py` to customize the schedule:

```python
# Daily at 9 AM
schedule.every().day.at("09:00").do(run_comparison)

# Every 6 hours
schedule.every(6).hours.do(run_comparison)

# Weekly on Monday
schedule.every().monday.at("09:00").do(run_comparison)
```

### Using Cron (Linux/Mac)

Add to crontab for system-level scheduling:

```bash
# Edit crontab
crontab -e

# Add entry (daily at 9 AM)
0 9 * * * cd /path/to/project && /path/to/venv/bin/python main.py
```

### Using Task Scheduler (Windows)

1. Open Task Scheduler
2. Create Basic Task
3. Set trigger (e.g., Daily at 9:00 AM)
4. Action: Start a program
   - Program: `C:\path\to\venv\Scripts\python.exe`
   - Arguments: `C:\path\to\project\main.py`
   - Start in: `C:\path\to\project`

## Output Examples

### Console Report

```
================================================================================
                     WATCH PRICE COMPARISON REPORT
================================================================================

SUMMARY STATISTICS
--------------------------------------------------------------------------------
Total watches analyzed:    25
Matches found on Chrono24: 22
Opportunities found:       7
Total potential savings:   €4,250
Average savings per deal:  €607

TOP OPPORTUNITIES
================================================================================

[1] Rolex Submariner Date
--------------------------------------------------------------------------------
Reference:        116610LN
Year:             2019
Condition:        Very Good

InternationalW:   €8,500
Chrono24:         €9,200
Savings:          €700 (7.6%)

IW Link:          https://www.internationalwatches.eu/...
C24 Link:         https://www.chrono24.com/...
```

### CSV Export

Generated in `reports/watch_deals_YYYYMMDD_HHMMSS.csv`:

| Brand | Model | Reference | IW_Price | C24_Price | Savings_Amount | Savings_Percent |
|-------|-------|-----------|----------|-----------|----------------|-----------------|
| Rolex | Submariner | 116610LN | 8500 | 9200 | 700 | 7.6 |

### HTML Report

Beautiful HTML report with sortable table, generated in `reports/`:

![HTML Report Example](docs/html_report_example.png)

## How It Works

### 1. Data Extraction

**InternationalWatches.eu**:
- Scrapes "New Arrivals" section
- Extracts: brand, model, reference, year, condition, price, attributes
- Handles pagination
- Validates data

### 2. Intelligent Matching

The matching engine scores potential matches using weighted criteria:

```python
Score Breakdown:
- Reference number match: 50 points (exact match required)
- Brand match: 20 points (must match)
- Model similarity: 15 points (fuzzy matching)
- Condition match: 10 points (configurable mapping)
- Year proximity: 5 points (±2 years)

Threshold: 70+ points = valid match
```

**Condition Mapping**:
```yaml
"New" → ["Unworn", "New", "New (Old stock)"]
"Like New" → ["Like new", "Very good"]
"Very Good" → ["Very good", "Good"]
```

### 3. Price Comparison

- Normalizes currencies to EUR
- Calculates: `savings = chrono24_price - iw_price`
- Filters opportunities where `savings >= 0`
- Ranks by absolute savings

### 4. Notifications

Multiple output channels:
- **Console**: Real-time terminal output
- **CSV**: Structured data for analysis
- **HTML**: Rich visual reports
- **Email**: Automated alerts (optional)

## Advanced Features

### Using Selenium for JavaScript-Heavy Pages

If Chrono24 requires JavaScript rendering:

1. Install Chrome/Chromium
2. Install ChromeDriver
3. Enable in config:
```yaml
chrono24:
  use_selenium: true
```

### Proxy Support

For IP rotation or corporate proxies:

```yaml
proxy:
  enabled: true
  http: "http://proxy.example.com:8080"
  https: "https://proxy.example.com:8080"
```

### Custom Condition Mapping

Adjust condition equivalence:

```yaml
matching:
  condition_mapping:
    "Excellent": ["Unworn", "Like new"]
    "Good": ["Very good", "Good"]
```

### Rate Limiting

Respect website limits:

```yaml
rate_limit:
  max_requests_per_minute: 20
  retry_max_attempts: 3
  retry_backoff_factor: 2.0
```

## Troubleshooting

### No results found

**Problem**: Scraper finds no watches

**Solutions**:
1. Check if website structure changed
2. Inspect HTML selectors in `internationalwatches_scraper.py`
3. Enable debug logging: `LOG_LEVEL=DEBUG`
4. Verify URL in config

### Chrono24 blocking requests

**Problem**: 403 Forbidden or CAPTCHA

**Solutions**:
1. Enable Selenium: `use_selenium: true`
2. Use proxies
3. Increase delays: `search_delay: 5.0`
4. Rotate user agents

### Email not sending

**Problem**: Email notifications fail

**Solutions**:
1. Check SMTP credentials in `.env`
2. Enable "App Passwords" for Gmail
3. Verify firewall allows SMTP port
4. Check logs: `tail -f logs/watch_scraper.log`

### Matching accuracy issues

**Problem**: Poor match quality

**Solutions**:
1. Lower `min_score` threshold (e.g., 60)
2. Adjust `condition_mapping`
3. Increase `max_year_difference`
4. Check reference number normalization

## Development

### Project Structure

```
watch-price-comparison/
├── main.py                 # Main entry point
├── scheduler.py            # Automated scheduler
├── requirements.txt        # Python dependencies
├── config/
│   └── config.yaml        # Configuration
├── src/
│   ├── models/
│   │   └── watch.py       # Data models
│   ├── scrapers/
│   │   ├── internationalwatches_scraper.py
│   │   └── chrono24_scraper.py
│   ├── utils/
│   │   ├── helpers.py     # Utility functions
│   │   └── matcher.py     # Matching engine
│   ├── comparator.py      # Price comparison
│   └── notifications/
│       └── notifier.py    # Notification system
├── data/                  # Data storage (gitignored)
├── reports/               # Generated reports (gitignored)
├── logs/                  # Log files (gitignored)
└── DESIGN.md             # Architecture document
```

### Running Tests

```bash
# Install dev dependencies
pip install pytest pytest-cov

# Run tests
pytest

# With coverage
pytest --cov=src
```

### Code Style

```bash
# Format code
black .

# Lint
flake8 src/
```

## Extending the System

### Adding New Data Sources

1. Create scraper in `src/scrapers/new_source_scraper.py`
2. Implement `scrape()` method returning `ScrapingResult`
3. Add configuration in `config.yaml`
4. Integrate in `main.py`

### Adding Notification Channels

Example: Slack notifications

```python
# In src/notifications/notifier.py

def _send_slack(self, opportunities, stats):
    from slack_sdk import WebClient

    client = WebClient(token=os.environ['SLACK_TOKEN'])

    message = f"Found {len(opportunities)} watch deals!"

    client.chat_postMessage(
        channel='#watch-deals',
        text=message
    )
```

## Best Practices

### Legal & Ethical

- ✅ Respect `robots.txt`
- ✅ Implement rate limiting
- ✅ Use appropriate User-Agent
- ✅ Review terms of service
- ❌ Don't overload servers
- ❌ Don't use for commercial resale without permission

### Performance

- Run during off-peak hours
- Use caching for repeated queries
- Limit pagination depth
- Monitor execution time

### Maintenance

- Update selectors when sites change
- Monitor error logs regularly
- Validate price accuracy
- Archive old data

## Roadmap

- [ ] Historical price tracking
- [ ] Price trend analysis
- [ ] Machine learning for better matching
- [ ] Multi-source support (eBay, WatchBox, etc.)
- [ ] Web dashboard
- [ ] Mobile app
- [ ] API endpoints
- [ ] Database storage (PostgreSQL)

## Contributing

Contributions welcome! Please:

1. Fork the repository
2. Create feature branch (`git checkout -b feature/amazing-feature`)
3. Commit changes (`git commit -m 'Add amazing feature'`)
4. Push to branch (`git push origin feature/amazing-feature`)
5. Open Pull Request

## License

MIT License - see LICENSE file for details

## Disclaimer

This tool is for personal use and educational purposes. Always respect the terms of service of the websites you scrape. The authors are not responsible for any misuse of this tool.

## Support

- **Issues**: [GitHub Issues](https://github.com/yourusername/watch-price-comparison/issues)
- **Documentation**: See `DESIGN.md` for architecture details
- **Email**: your-email@example.com

## Acknowledgments

- InternationalWatches.eu for quality watch offerings
- Chrono24.com for comprehensive marketplace
- Python community for excellent libraries

---

**Happy watch hunting! 🕐💎**
