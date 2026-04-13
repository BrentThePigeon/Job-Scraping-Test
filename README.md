# Indeed Job Scraper

A personal learning project to explore web scraping with Playwright and AI-powered summarization with the Anthropic Claude API.

## ⚠️ Disclaimer

This project was built **strictly for educational purposes** as a way to learn about browser automation, web scraping techniques, and LLM integration. It is **not intended for production use**.

- This tool accesses publicly available web pages as a normal browser would.
- No data is republished, sold, or redistributed.
- Scraping may violate Indeed's Terms of Service. Use at your own risk.
- If you represent Indeed and have concerns, please reach out and I will take the repository down.

## What It Does

1. Prompts for a job title, country, and location
2. Scrapes job listings from Indeed using Playwright (with stealth plugin)
3. Extracts job descriptions from each listing
4. Sends descriptions to Claude (Haiku) in batches to summarize requirements and qualifications
5. Saves a consolidated summary to `requirements_<job_title>.txt`

## Setup

```bash
python -m venv .venv
.venv\Scripts\activate       # Windows
# source .venv/bin/activate  # Linux/macOS

pip install -r requirements.txt
playwright install chromium
```

## Usage

Set your Anthropic API key as an environment variable:

```bash
# Windows PowerShell
$env:ANTHROPIC_API_KEY = "your-key-here"

# Linux/macOS
export ANTHROPIC_API_KEY="your-key-here"
```

Then run:

```bash
python main.py
```

The script will prompt for country, location, and job title interactively.

## Supported Countries

Belgium, UK, Netherlands, USA, France, Germany, Australia, Canada, and any country recognized by the `pycountry` library.

## Requirements

- Python 3.8+
- Chromium (installed via Playwright)
- Anthropic API key
