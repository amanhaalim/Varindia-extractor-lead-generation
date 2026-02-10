# 🎯 Lead Enrichment System

**Production-Grade Selenium Web Scraping for Contact Discovery**

A robust, modular Python system for enriching lead data by automatically discovering:
- ✉️ Email addresses
- 📞 Phone numbers  
- 🔗 LinkedIn profile URLs

Built with anti-detection features, human-like behavior simulation, and professional-grade architecture.

---

## 📋 Table of Contents

- [Features](#features)
- [System Requirements](#system-requirements)
- [Installation](#installation)
- [Configuration](#configuration)
- [Usage](#usage)
- [Input Format](#input-format)
- [Output Format](#output-format)
- [Architecture](#architecture)
- [Advanced Configuration](#advanced-configuration)
- [Limitations](#limitations)
- [Troubleshooting](#troubleshooting)
- [Ethical Guidelines](#ethical-guidelines)

---

## ✨ Features

### Core Capabilities
- **Adaptive Query Building**: Constructs optimized search queries from any combination of name/company/position
- **Multi-Engine Support**: DuckDuckGo and Bing search integration
- **LinkedIn Discovery**: Intelligent profile detection and validation
- **Contact Extraction**: Regex-based email and phone number extraction
- **Confidence Scoring**: Quality metrics for each enriched record
- **Batch Processing**: Handle hundreds of leads with progress tracking

### Stealth & Reliability
- ✅ Random user-agent rotation
- ✅ Human-like delays and scrolling
- ✅ Anti-bot detection measures
- ✅ Domain-level rate limiting
- ✅ Graceful error handling
- ✅ Session management

### Professional Features
- 📊 CSV and XLSX input/output support
- 📈 Detailed processing statistics
- 🔍 Source URL tracking
- ⚡ Configurable performance tuning
- 📝 Comprehensive logging

---

## 🖥️ System Requirements

### Software
- **Python**: 3.8 or higher
- **Chrome/Chromium**: Latest stable version
- **Operating System**: Windows, macOS, or Linux

### Hardware (Recommended)
- **RAM**: 4GB minimum, 8GB recommended
- **Storage**: 500MB free space
- **Network**: Stable internet connection

---

## 🚀 Installation

### Step 1: Clone/Download the Project

```bash
cd lead_enrichment_system
```

### Step 2: Create Virtual Environment (Recommended)

```bash
# Windows
python -m venv venv
venv\Scripts\activate

# macOS/Linux
python3 -m venv venv
source venv/bin/activate
```

### Step 3: Install Dependencies

```bash
pip install -r requirements.txt
```

### Step 4: Verify Chrome/Chromium Installation

The system uses **webdriver-manager** which automatically downloads ChromeDriver.

**Chrome Installation:**
- **Windows/Mac**: Download from [google.com/chrome](https://www.google.com/chrome/)
- **Linux (Ubuntu/Debian)**:
  ```bash
  wget -q -O - https://dl-ssl.google.com/linux/linux_signing_key.pub | sudo apt-key add -
  sudo sh -c 'echo "deb [arch=amd64] http://dl.google.com/linux/chrome/deb/ stable main" >> /etc/apt/sources.list.d/google.list'
  sudo apt-get update
  sudo apt-get install google-chrome-stable
  ```

---

## ⚙️ Configuration

Edit `config/settings.py` to customize behavior:

### Key Settings

```python
# Browser Mode
HEADLESS_MODE = False  # Set True for background execution

# Search Engine
SEARCH_ENGINE = "duckduckgo"  # Options: "duckduckgo", "bing"

# Performance
MAX_RESULTS_PER_QUERY = 10
MAX_PAGES_TO_VISIT = 5

# Rate Limiting
REQUESTS_PER_DOMAIN = 3
DOMAIN_COOLDOWN = 10  # seconds

# Output
OUTPUT_FORMAT = "csv"  # Options: "csv", "xlsx"
```

See [Advanced Configuration](#advanced-configuration) for all options.

---

## 📖 Usage

### Basic Usage

```bash
python src/main.py path/to/input.csv
```

### With Virtual Environment

```bash
# Activate environment first
source venv/bin/activate  # macOS/Linux
venv\Scripts\activate     # Windows

# Run enrichment
python src/main.py data/input/leads.csv
```

### Example

```bash
python src/main.py data/input/sales_leads.xlsx
```

**Output:**
```
Loading input file: data/input/sales_leads.xlsx
Successfully loaded 50 records
Initializing browser automation...
Processing records...
Enriching leads: 100%|██████████| 50/50 [05:23<00:00,  6.47s/lead]

ENRICHMENT SUMMARY
================================================================
Total Records: 50
Successful: 42 (84.0%)
Failed: 8

Data Found:
  - Emails: 38
  - Phones: 29
  - LinkedIn: 41

Average Confidence: 67.3
================================================================

✓ Results saved to: data/output/sales_leads_enriched_20240209_143022.csv
```

---

## 📥 Input Format

### Supported File Types
- `.csv` (UTF-8 encoded)
- `.xlsx` / `.xls`

### Required Columns (at least ONE)
- `name` - Person's full name
- `company` - Company name
- `position` / `role` - Job title

### Example Input

**leads.csv:**
```csv
name,company,position
John Doe,Acme Corp,CEO
,TechStart Inc,Founder
Jane Smith,,Software Engineer
,InnovateLabs,CTO
```

**Notes:**
- Columns are case-insensitive
- Missing data is handled gracefully
- System adapts queries based on available fields

---

## 📤 Output Format

### CSV/XLSX Columns

| Column | Description | Example |
|--------|-------------|---------|
| `row_id` | Original row number | 1 |
| `name` | Input name | John Doe |
| `company` | Input company | Acme Corp |
| `position` | Input position | CEO |
| `email` | Discovered email | john.doe@acme.com |
| `phone` | Discovered phone | +1-555-123-4567 |
| `linkedin_url` | LinkedIn profile | linkedin.com/in/johndoe |
| `confidence_score` | Quality score (0-100) | 85 |
| `source_urls` | Discovery sources | url1, url2, url3 |

### Additional Outputs

1. **Enriched Data File**: `data/output/[filename]_enriched_[timestamp].[csv/xlsx]`
2. **Summary Report**: `data/output/enrichment_report_[timestamp].txt`
3. **Log File**: `logs/enrichment.log`

---

## 🏗️ Architecture

### Project Structure

```
lead_enrichment_system/
├── config/
│   ├── __init__.py
│   └── settings.py           # Configuration parameters
├── data/
│   ├── input/                # Place input files here
│   └── output/               # Enriched results
├── logs/
│   └── enrichment.log        # Processing logs
├── src/
│   ├── __init__.py
│   ├── input_loader.py       # CSV/XLSX parsing
│   ├── query_builder.py      # Adaptive query generation
│   ├── selenium_driver.py    # Browser automation
│   ├── search_engine.py      # Search execution
│   ├── linkedin_finder.py    # LinkedIn discovery
│   ├── contact_extractor.py  # Email/phone extraction
│   ├── validator.py          # Confidence scoring
│   ├── exporter.py           # Output generation
│   └── main.py               # Pipeline orchestration
└── requirements.txt
```

### Data Flow

```
Input File → Query Building → Search Execution → Page Visiting
    ↓              ↓                ↓                 ↓
  Load         Optimize        DuckDuckGo/      Extract Contacts
  Parse        Queries         Bing Results      & LinkedIn
    ↓              ↓                ↓                 ↓
Validation ← Confidence ← Data Collection ← Deduplication
    ↓          Scoring
  Export
```

---

## 🔧 Advanced Configuration

### Delay Tuning (config/settings.py)

```python
# Faster (riskier)
MIN_DELAY_BETWEEN_SEARCHES = 1.0
MAX_DELAY_BETWEEN_SEARCHES = 2.0

# Safer (slower)
MIN_DELAY_BETWEEN_SEARCHES = 4.0
MAX_DELAY_BETWEEN_SEARCHES = 8.0
```

### Confidence Score Weights

```python
NAME_MATCH_WEIGHT = 30      # LinkedIn profile name match
COMPANY_MATCH_WEIGHT = 35   # Email domain ↔ company
ROLE_MATCH_WEIGHT = 20      # Position keyword match
EMAIL_DOMAIN_MATCH_WEIGHT = 15  # Domain quality
```

### User Agent Rotation

Add more user agents in `settings.py`:

```python
USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) ...",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) ...",
    # Add more...
]
```

### Logging Level

```python
LOG_LEVEL = "DEBUG"  # Options: DEBUG, INFO, WARNING, ERROR
```

---

## ⚠️ Limitations

### Technical Limitations
1. **No Authentication**: Cannot scrape login-protected content
2. **Dynamic Content**: May miss JavaScript-loaded data
3. **CAPTCHA**: Will fail if triggered (use conservative delays)
4. **Search Engine Changes**: Selectors may need updates over time

### Data Quality
1. **Public Data Only**: Cannot access private/member-only info
2. **Generic Emails**: May find support@/info@ instead of personal emails
3. **Name Variations**: May struggle with nicknames or alternate spellings
4. **False Positives**: Confidence scoring helps but isn't perfect

### Performance
- **Speed**: ~5-10 seconds per lead (configurable)
- **Scalability**: Best for <1000 leads per run
- **Network**: Requires stable internet

---

## 🐛 Troubleshooting

### ChromeDriver Issues

**Error: "chromedriver not found"**

**Solution:**
```bash
pip install --upgrade webdriver-manager
```

**Error: "Chrome version mismatch"**

**Solution:** Update Chrome to latest version, or:
```bash
pip install --upgrade selenium webdriver-manager
```

### Module Import Errors

**Error: "No module named 'selenium'"**

**Solution:**
```bash
pip install -r requirements.txt
```

### CAPTCHA / Access Denied

**Symptoms:** All searches fail, "Access Denied" messages

**Solutions:**
1. Increase delays in `config/settings.py`
2. Enable headless mode: `HEADLESS_MODE = True`
3. Reduce `MAX_PAGES_TO_VISIT`
4. Try different search engine

### Low Success Rate

**Causes:**
- Insufficient input data (name/company/position missing)
- Rate limiting triggered
- Search engine blocking

**Solutions:**
1. Ensure input has at least name OR company
2. Increase cooldown periods
3. Run smaller batches
4. Check logs for specific errors

### Out of Memory

**Solution:**
- Process in smaller batches
- Close other applications
- Increase system RAM allocation

---

## 🛡️ Ethical Guidelines

### Do's ✅
- Use for legitimate business purposes (B2B sales, recruiting)
- Respect robots.txt where applicable
- Comply with GDPR/privacy laws
- Verify consent for outreach
- Honor rate limits
- Only scrape publicly available data

### Don'ts ❌
- Do not scrape personal/private data
- Do not bypass login walls
- Do not ignore CAPTCHA/access controls
- Do not use for spam or harassment
- Do not resell scraped data without rights
- Do not overwhelm servers

### Legal Compliance
This tool is for educational and legitimate business use only. Users are responsible for:
- Compliance with applicable laws (GDPR, CCPA, CAN-SPAM, etc.)
- Terms of Service of accessed websites
- Data protection regulations
- Obtaining proper consent for outreach

---

## 📊 Performance Tips

### Speed Optimization
```python
# config/settings.py
HEADLESS_MODE = True              # Faster
MAX_PAGES_TO_VISIT = 3            # Reduce for speed
MAX_RESULTS_PER_QUERY = 5         # Fewer results
```

### Quality Optimization
```python
MAX_PAGES_TO_VISIT = 8            # More thorough
MAX_RESULTS_PER_QUERY = 15        # More options
MIN_DELAY_BETWEEN_SEARCHES = 3.0  # Safer
```

### Batch Processing
For large datasets, process in chunks:

```bash
# Split input file into batches of 100
python src/main.py data/input/leads_batch1.csv
python src/main.py data/input/leads_batch2.csv
```

---

## 📞 Support & Contribution

### Getting Help
1. Check logs in `logs/enrichment.log`
2. Review error messages carefully
3. Consult Troubleshooting section
4. Check configuration settings

### Reporting Issues
When reporting issues, include:
- Python version (`python --version`)
- Operating system
- Error messages from logs
- Configuration settings used
- Sample input (anonymized)

---

## 📜 License

This project is provided as-is for educational and legitimate business purposes. Users assume all responsibility for compliance with applicable laws and ethical guidelines.

---

## 🙏 Acknowledgments

Built with:
- [Selenium](https://www.selenium.dev/) - Browser automation
- [Pandas](https://pandas.pydata.org/) - Data manipulation
- [webdriver-manager](https://github.com/SergeyPirogov/webdriver_manager) - Driver management

---

**Version:** 1.0.0  
**Last Updated:** February 2024

---

## Quick Start Checklist

- [ ] Python 3.8+ installed
- [ ] Chrome/Chromium installed
- [ ] Virtual environment created
- [ ] Dependencies installed (`pip install -r requirements.txt`)
- [ ] Input file prepared in `data/input/`
- [ ] Configuration reviewed in `config/settings.py`
- [ ] Test run executed
- [ ] Output verified in `data/output/`

**Ready to enrich leads? Run:**
```bash
python src/main.py data/input/your_leads.csv
```
