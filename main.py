from playwright.sync_api import sync_playwright
from playwright_stealth import Stealth
import anthropic
import os
import random
import time
import pycountry

client = anthropic.Anthropic(api_key=os.environ.get("ANTHROPIC_API_KEY"))

INDEED_DOMAINS = {
    "US": "www.indeed.com",
    "GB": "uk.indeed.com",
    "MY": "malaysia.indeed.com",
}

COUNTRY_ALIASES = {
    "uk": "GB",
    "england": "GB",
    "great britain": "GB",
    "uae": "AE",
    "korea": "KR",
}


def get_domain(user_input):
    raw = user_input.strip()
    lower = raw.lower()
    if lower in COUNTRY_ALIASES:
        code = COUNTRY_ALIASES[lower]
    else:
        try:
            country = pycountry.countries.lookup(raw)
        except LookupError:
            raise ValueError(f"Could not find country: {raw}")
        code = country.alpha_2.upper()
    return INDEED_DOMAINS.get(code, f"{code.lower()}.indeed.com"), code


def is_usa(user_input):
    raw = user_input.strip().lower()
    if raw in ("us", "usa", "united states", "united states of america", "america"):
        return True
    try:
        country = pycountry.countries.lookup(user_input)
        return country.alpha_2.upper() == "US"
    except LookupError:
        return False


country_input = input("Enter country (e.g. USA, Belgium, UK, Germany): ").strip()
domain, country_code = get_domain(country_input)

if is_usa(country_input):
    location = input("Enter city or state (e.g. California, New York, Austin TX): ").strip()
else:
    location = input("Enter city or region (or leave blank): ").strip()

job_title = input("Enter job title to search: ").strip()

if location:
    url = f"https://{domain}/jobs?q={job_title}&l={location}"
else:
    url = f"https://{domain}/jobs?q={job_title}"

with sync_playwright() as p:
    browser = p.chromium.launch(headless=False)
    page = browser.new_page()
    Stealth().apply_stealth_sync(page)
    page.goto(url)
    try:
        page.locator("#onetrust-accept-btn-handler").click()
        page.locator("#onetrust-banner-sdk").wait_for(state="hidden")
    except:
        print("No cookie")
    page.locator(".cardOutline").first.wait_for(state="visible")
    total_cards = page.locator(".cardOutline").count()
    hrefs = []
    for i in range(total_cards):
        try:
            href = page.locator(".cardOutline").nth(i).locator(".jcs-JobTitle").get_attribute("href")
            if "pagead" not in href:
                hrefs.append(href)
        except:
            print(f"Could not get href for card {i}")
    print(f"Found {len(hrefs)} valid job links")
    descriptions = []
    actual_urls = []
    for i, href in enumerate(hrefs):
        if i > 0:
            time.sleep(random.uniform(1.5, 3.5))
        page.goto(f"https://{domain}" + href)
        page.wait_for_load_state('domcontentloaded')
        actual_url = page.url
        actual_urls.append(actual_url)
        description = None
        try:
            iframe_el = page.query_selector("iframe[src*='clk'], iframe[src*='vjs']")
            if iframe_el:
                frame = iframe_el.content_frame()
                if frame:
                    frame.wait_for_selector("#jobDescriptionText", timeout=10000)
                    description = frame.locator("#jobDescriptionText").inner_text()
            if not description:
                page.wait_for_selector("#jobDescriptionText", timeout=10000)
                description = page.locator("#jobDescriptionText").inner_text()
            descriptions.append(description)
        except Exception as e:
            print(f"  Could not extract description for job {i+1}: {e}")
    batch_size = 5
    batches = [descriptions[i:i + batch_size] for i in range(0, len(descriptions), batch_size)]
    batch_summaries = []
    for i, batch in enumerate(batches):
        print(f"Summarizing batch {i+1}/{len(batches)}...")
        batch_text = "\n\n---JOB---\n\n".join(batch)
        msg = client.messages.create(
            model="claude-haiku-4-5-20251001",
            max_tokens=2048,
            messages=[
                {"role": "user", "content": f"Here are {len(batch)} {job_title} job descriptions. List all the requirements, skills, and qualifications mentioned:\n\n{batch_text}"}
            ]
        )
        batch_summaries.append(msg.content[0].text)

    print("Generating final consolidated summary...")
    all_summaries = "\n\n---SUMMARY---\n\n".join(batch_summaries)
    final = client.messages.create(
        model="claude-haiku-4-5-20251001",
        max_tokens=4096,
        messages=[
            {"role": "user", "content": f"Based on these individual summaries of {job_title} job postings, provide a consolidated overview of the most common requirements and qualifications. Rank them by frequency:\n\n{all_summaries}"}
        ]
    )
    requirements = final.content[0].text
    with open(f"requirements_{job_title}.txt", "w", encoding="utf-8") as f:
        f.write(requirements)
        f.write("\n\n---JOB LINKS---\n\n")
        for i, href in enumerate(hrefs):
            f.write(f"Job {i+1}: {actual_urls[i]}\n")
    print(f"Saved requirements summary to requirements_{job_title}.txt!")
    browser.close()