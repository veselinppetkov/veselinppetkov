# Quick Start Guide

Get the Watch Price Comparison System running in 5 minutes!

## TL;DR

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Run the scraper
python main.py
```

## Detailed Steps

### 1. Prerequisites

Make sure you have:
- Python 3.9+ installed
- pip package manager

Check your Python version:
```bash
python --version  # Should be 3.9 or higher
```

### 2. Install Dependencies

```bash
# Create virtual environment (recommended)
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install required packages
pip install -r requirements.txt
```

### 3. Configuration (Optional)

The system works out-of-the-box with default settings, but you can customize:

```bash
# Edit configuration file
nano config/config.yaml
```

Key settings:
- `max_pages`: How many pages to scrape (default: 5)
- `min_score`: Match quality threshold (default: 70)
- `min_savings`: Minimum savings to report (default: 0)

### 4. Run the System

**Single execution:**
```bash
python main.py
```

**Scheduled execution (runs daily at 9 AM):**
```bash
python scheduler.py
```

### 5. View Results

Results are automatically generated in:

- **Console**: Real-time output in terminal
- **CSV**: `reports/watch_deals_*.csv`
- **HTML**: `reports/watch_deals_*.html`

Example console output:
```
================================================================================
                     WATCH PRICE COMPARISON REPORT
================================================================================

SUMMARY STATISTICS
--------------------------------------------------------------------------------
Total watches analyzed:    25
Opportunities found:       7
Total potential savings:   €4,250

TOP OPPORTUNITIES
================================================================================

[1] Rolex Submariner Date
Reference:        116610LN
InternationalW:   €8,500
Chrono24:         €9,200
Savings:          €700 (7.6%)
```

## Common Use Cases

### Daily Automated Monitoring

Set up daily checks for new deals:

```bash
# Using built-in scheduler
python scheduler.py

# Or using system cron (Linux/Mac)
crontab -e
# Add: 0 9 * * * cd /path/to/project && python main.py
```

### Email Notifications

Enable email alerts in `config/config.yaml`:

```yaml
notifications:
  email:
    enabled: true
    smtp_server: "smtp.gmail.com"
    smtp_port: 587
    from: "your-email@gmail.com"
    to: ["your-email@gmail.com"]
```

Set credentials in `.env`:
```bash
cp .env.example .env
nano .env
# Add your email and app password
```

### Custom Filtering

Only show deals with significant savings:

```yaml
comparison:
  min_savings: 500  # Only show €500+ savings
  min_savings_percent: 5  # Only show 5%+ savings
```

## Troubleshooting

### "No watches found"

**Solution**: The website HTML selectors may need updating. Check logs:
```bash
cat logs/watch_scraper.log
```

### "Permission denied" when running

**Solution**: Make scripts executable:
```bash
chmod +x main.py scheduler.py
```

### Import errors

**Solution**: Make sure virtual environment is activated and dependencies installed:
```bash
source venv/bin/activate  # Activate venv
pip install -r requirements.txt  # Reinstall dependencies
```

## Next Steps

- Read [DESIGN.md](DESIGN.md) for architecture details
- Read [README.md](README.md) for comprehensive documentation
- Check [example_usage.py](example_usage.py) for code examples
- Customize selectors in `src/scrapers/` for accurate scraping

## Support

- Issues? Check [README.md](README.md) troubleshooting section
- Questions? Review the detailed [DESIGN.md](DESIGN.md)

---

**Happy deal hunting! 💎**
