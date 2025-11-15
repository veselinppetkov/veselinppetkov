# Watch Price Comparison System - Design Document

## 1. System Overview

An automated price comparison system that monitors "New Arrivals" on internationalwatches.eu and compares them against the cheapest equivalent listings on Chrono24, alerting when better deals are found.

## 2. System Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                         SCHEDULER                                │
│                    (Cron / Task Scheduler)                       │
└──────────────────────────┬──────────────────────────────────────┘
                           │
                           ▼
┌─────────────────────────────────────────────────────────────────┐
│                    ORCHESTRATOR (main.py)                        │
│  - Coordinates all components                                    │
│  - Manages workflow execution                                    │
│  - Handles error recovery                                        │
└───┬──────────────────────────────────────────────────────────┬──┘
    │                                                           │
    ▼                                                           ▼
┌──────────────────────┐                          ┌──────────────────────┐
│  DATA COLLECTION     │                          │  MATCHING ENGINE      │
├──────────────────────┤                          ├──────────────────────┤
│ IW Scraper           │──────────────────────────▶│ Reference Matcher    │
│ - Extract listings   │                          │ - Fuzzy matching     │
│ - Parse attributes   │                          │ - Condition scoring  │
│ - Handle pagination  │                          │ - Year matching      │
└──────────────────────┘                          └──────────┬───────────┘
                                                             │
    ┌────────────────────────────────────────────────────────┘
    │
    ▼
┌──────────────────────┐
│  CHRONO24 SCRAPER    │
│ - Search by ref#     │
│ - Filter results     │
│ - Extract prices     │
│ - Find cheapest      │
└──────────┬───────────┘
           │
           ▼
┌──────────────────────────────────────────────────────────────────┐
│                    PRICE COMPARATOR                              │
│  - Compare prices                                                │
│  - Calculate differences (absolute & percentage)                 │
│  - Filter opportunities (IW price ≤ C24 price)                   │
└───────────────────────────┬──────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────────┐
│                    DATA STORAGE                                  │
│  - JSON files (lightweight)                                      │
│  - CSV exports (analysis)                                        │
│  - SQLite (optional, for history tracking)                       │
└───────────────────────────┬─────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────────┐
│                 NOTIFICATION LAYER                               │
│  - Console reports                                               │
│  - Email alerts                                                  │
│  - HTML reports                                                  │
│  - Slack/Telegram (optional)                                     │
└─────────────────────────────────────────────────────────────────┘
```

## 3. Core Components

### 3.1 InternationalWatches Scraper
**Purpose**: Extract watch listings from "New Arrivals"

**Data Extracted**:
- Brand and model
- Reference number
- Year of production
- Condition
- Price (with currency)
- Additional attributes (material, size, box/papers, etc.)
- Product URL
- Image URLs

**Implementation Considerations**:
- Handle pagination
- Respect rate limits (1-2 requests/second)
- Use rotating user agents
- Implement retry logic with exponential backoff
- Cache results to avoid redundant requests

### 3.2 Chrono24 Scraper
**Purpose**: Find cheapest comparable watch for each IW listing

**Search Strategy**:
1. Primary: Reference number + Brand
2. Secondary: Model name + Brand + Year
3. Fallback: Fuzzy search on model

**Filtering Logic**:
- Match reference number (exact or normalized)
- Filter by condition (map IW → C24 conditions)
- Consider year proximity (±2 years acceptable)
- Sort by price (ascending)
- Return cheapest match

**Challenges**:
- Chrono24 may have anti-bot measures (Cloudflare, etc.)
- Consider using Selenium/Playwright for JS-heavy pages
- Implement CAPTCHA handling strategy
- Use proxies if needed

### 3.3 Matching Engine
**Purpose**: Determine if two watches are equivalent

**Matching Algorithm**:
```python
def calculate_match_score(watch_iw, watch_c24):
    score = 0

    # Reference number (highest weight)
    if normalize_ref(watch_iw.ref) == normalize_ref(watch_c24.ref):
        score += 50

    # Brand (must match)
    if watch_iw.brand.lower() == watch_c24.brand.lower():
        score += 20
    else:
        return 0  # No match if brand differs

    # Model (fuzzy match)
    model_similarity = fuzz.ratio(watch_iw.model, watch_c24.model)
    score += (model_similarity / 100) * 15

    # Condition
    if map_condition(watch_iw.condition) == watch_c24.condition:
        score += 10

    # Year (±2 years)
    if watch_iw.year and watch_c24.year:
        year_diff = abs(watch_iw.year - watch_c24.year)
        if year_diff == 0:
            score += 5
        elif year_diff <= 2:
            score += 2

    return score

# Threshold: score >= 70 for a valid match
```

### 3.4 Price Comparator
**Purpose**: Identify opportunities where IW ≤ C24

**Logic**:
1. Normalize currencies to common base (EUR or USD)
2. Calculate: `savings = chrono24_price - iw_price`
3. Calculate: `savings_percent = (savings / chrono24_price) * 100`
4. Filter: Keep only where `savings >= 0`
5. Rank by absolute savings (descending)

### 3.5 Notification System
**Output Formats**:

1. **Console Report**:
```
=== WATCH PRICE OPPORTUNITIES ===
Found: 5 watches below Chrono24 prices

[1] Rolex Submariner 116610LN
    IW Price:      €8,500
    C24 Price:     €9,200
    Savings:       €700 (7.6%)
    Condition:     Very Good
    Year:          2019
    Link:          https://...

[2] ...
```

2. **HTML Email**:
- Rich formatting with images
- Sortable table
- Direct links to listings
- Price trend charts (if historical data available)

3. **CSV Export**:
- For further analysis in Excel/Google Sheets

## 4. Technology Stack

### Recommended: Python 3.9+

**Web Scraping**:
- `requests` - HTTP requests
- `beautifulsoup4` - HTML parsing
- `selenium` or `playwright` - For JavaScript-heavy pages
- `lxml` - Fast XML/HTML processing

**Data Processing**:
- `pandas` - Data manipulation and CSV export
- `fuzzywuzzy` - Fuzzy string matching
- `python-Levenshtein` - Fast string comparison

**Storage**:
- `json` - Built-in, for structured data
- `sqlite3` - Built-in, for historical tracking
- `sqlalchemy` - ORM (optional)

**Scheduling**:
- `schedule` - Simple Python job scheduler
- `APScheduler` - Advanced scheduling
- OR system cron (Linux/Mac) / Task Scheduler (Windows)

**Notifications**:
- `smtplib` - Built-in email
- `jinja2` - HTML template rendering
- `python-telegram-bot` - Telegram alerts (optional)
- `slack-sdk` - Slack alerts (optional)

**Utilities**:
- `requests-cache` - HTTP caching
- `ratelimit` - Rate limiting
- `python-dotenv` - Environment variables
- `loguru` - Better logging

**Why Python?**
1. Best-in-class scraping libraries (BeautifulSoup, Scrapy)
2. Excellent data processing with pandas
3. Simple deployment and scheduling
4. Strong community support for web scraping
5. Easy to extend and maintain

## 5. Data Models

### Watch (from InternationalWatches)
```python
@dataclass
class Watch:
    id: str                    # Generated unique ID
    source: str                # "internationalwatches"
    brand: str
    model: str
    reference: Optional[str]
    year: Optional[int]
    condition: str
    price: float
    currency: str
    material: Optional[str]
    diameter: Optional[str]
    box_papers: Optional[str]
    url: str
    image_url: Optional[str]
    scraped_at: datetime
```

### Chrono24Listing
```python
@dataclass
class Chrono24Listing:
    brand: str
    model: str
    reference: Optional[str]
    year: Optional[int]
    condition: str
    price: float
    currency: str
    seller_location: str
    url: str
    match_score: float         # Confidence in match
```

### PriceComparison
```python
@dataclass
class PriceComparison:
    watch: Watch
    chrono24_match: Optional[Chrono24Listing]
    price_difference: float
    savings_percent: float
    is_opportunity: bool       # IW price <= C24 price
    compared_at: datetime
```

## 6. Robustness & Best Practices

### 6.1 Rate Limiting
- Implement delays between requests (1-3 seconds)
- Use exponential backoff on errors
- Respect `robots.txt`
- Monitor for 429 (Too Many Requests) responses

### 6.2 Error Handling
```python
# Retry decorator
@retry(max_attempts=3, backoff=2.0)
def scrape_page(url):
    try:
        response = requests.get(url, timeout=10)
        response.raise_for_status()
        return response
    except requests.RequestException as e:
        logger.error(f"Failed to fetch {url}: {e}")
        raise
```

### 6.3 Data Validation
- Validate prices are reasonable (e.g., €100 - €500,000)
- Check for missing critical fields (brand, price)
- Normalize reference numbers (remove spaces, dashes)
- Validate date formats

### 6.4 Anti-Bot Measures
- Rotate User-Agent headers
- Use session cookies
- Add random delays
- Consider residential proxies for Chrono24
- Implement CAPTCHA solving (2captcha, Anti-Captcha)

### 6.5 Monitoring
- Log all scraping activities
- Track success/failure rates
- Alert on consecutive failures
- Monitor price anomalies

### 6.6 Legal & Ethical
- Review terms of service for both sites
- Respect `robots.txt` (both sites allow scraping with limits)
- Don't overload servers
- Consider using official APIs if available
- Add proper User-Agent identification

## 7. Workflow

```
1. INIT
   ├─ Load configuration
   ├─ Initialize database/storage
   └─ Set up logging

2. SCRAPE InternationalWatches
   ├─ Fetch "New Arrivals" page(s)
   ├─ Parse watch listings
   ├─ Extract all attributes
   ├─ Validate data
   └─ Store in memory/cache

3. FOR EACH Watch
   ├─ Search Chrono24 by reference + brand
   ├─ Parse search results
   ├─ Filter by condition/year
   ├─ Find cheapest match
   ├─ Calculate match score
   └─ Store comparison result

4. ANALYZE
   ├─ Filter opportunities (IW ≤ C24)
   ├─ Rank by savings
   └─ Generate report data

5. NOTIFY
   ├─ Generate console output
   ├─ Send email if opportunities found
   ├─ Export CSV
   └─ Update dashboard (optional)

6. CLEANUP
   ├─ Save historical data
   ├─ Archive old results
   └─ Log summary statistics
```

## 8. Configuration

### config.yaml
```yaml
scraping:
  internationalwatches:
    url: "https://www.internationalwatches.eu/new-arrivals"
    max_pages: 5
    delay: 2.0  # seconds between requests

  chrono24:
    base_url: "https://www.chrono24.com"
    search_delay: 3.0
    max_results: 50
    use_selenium: true  # For JS rendering

matching:
  min_score: 70  # 0-100
  condition_mapping:
    "New": ["Unworn", "New"]
    "Like New": ["Like new", "Very good"]
    "Very Good": ["Very good", "Good"]

  max_year_difference: 2

comparison:
  currency: "EUR"
  min_savings: 0  # Show all opportunities
  min_savings_percent: 0

notifications:
  email:
    enabled: true
    smtp_server: "smtp.gmail.com"
    smtp_port: 587
    from: "your-email@gmail.com"
    to: ["your-email@gmail.com"]
    subject_prefix: "[Watch Deals]"

  console:
    enabled: true
    max_results: 20

  csv:
    enabled: true
    output_dir: "./reports"

storage:
  use_database: false
  db_path: "./data/watches.db"
  json_output: "./data/comparisons.json"
  keep_history_days: 30

scheduling:
  mode: "manual"  # manual, cron, scheduler
  schedule: "0 9 * * *"  # Daily at 9 AM
```

## 9. Future Enhancements

1. **Historical Price Tracking**
   - Track price changes over time
   - Alert on price drops
   - Generate trend charts

2. **Machine Learning**
   - Improve matching accuracy
   - Predict price trends
   - Detect anomalies

3. **Multi-Source Support**
   - Add more watch dealers
   - Support eBay, WatchBox, etc.
   - Aggregate best prices across all sources

4. **Web Dashboard**
   - Real-time monitoring
   - Interactive filtering
   - Price alerts configuration
   - Visual analytics

5. **Mobile App**
   - Push notifications
   - Quick deal browsing
   - Saved searches

6. **Advanced Filters**
   - Preferred brands/models
   - Price ranges
   - Specific attributes (e.g., "only with box and papers")

7. **Automated Purchasing**
   - API integration (if available)
   - Cart automation
   - Price threshold auto-buy

8. **Community Features**
   - Share deals
   - User reviews
   - Deal voting

## 10. Deployment Options

### Local Execution
```bash
# Run once
python main.py

# Schedule with cron (Linux/Mac)
0 9 * * * cd /path/to/project && python main.py
```

### Docker
```dockerfile
FROM python:3.9-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt
COPY . .
CMD ["python", "main.py"]
```

### Cloud Deployment
- **AWS Lambda** + EventBridge (serverless)
- **Google Cloud Functions** + Cloud Scheduler
- **Heroku** + Heroku Scheduler
- **DigitalOcean** Droplet + cron

## 11. Testing Strategy

1. **Unit Tests**
   - Parser functions
   - Matching algorithm
   - Price calculations

2. **Integration Tests**
   - End-to-end scraping
   - Data storage
   - Notification delivery

3. **Mock Data**
   - Sample HTML fixtures
   - Test with known watch data
   - Validate edge cases

## 12. Maintenance Checklist

- [ ] Monitor for website structure changes
- [ ] Update selectors when sites redesign
- [ ] Review and update condition mappings
- [ ] Check for new anti-bot measures
- [ ] Validate price accuracy weekly
- [ ] Archive old data quarterly
- [ ] Update dependencies monthly
- [ ] Review logs for errors
- [ ] Test notification delivery
- [ ] Backup database/data files
