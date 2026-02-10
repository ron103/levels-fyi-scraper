#!/usr/bin/env python3
"""
Scrapes levels.fyi salary data for entry-level software engineers.
Requires manual login, then extracts non-duplicate companies with 0-1 years experience.
"""

import csv
import time
from playwright.sync_api import sync_playwright


def scrape_levels_fyi():
    url = "https://www.levels.fyi/en-gb/t/software-engineer/levels/entry-level/locations/san-francisco-bay-area?limit=50"

    with sync_playwright() as p:
        # Launch browser in non-headless mode so user can log in
        browser = p.chromium.launch(headless=False)
        context = browser.new_context()
        page = context.new_page()

        print("Opening levels.fyi...")
        page.goto(url)

        print("\n" + "="*60)
        print("Please log in to levels.fyi in the browser window.")
        print("After logging in and the salary table is visible,")
        print("press ENTER here to continue scraping...")
        print("="*60 + "\n")

        input()

        print("Scraping data...")

        # Wait for table to be loaded
        page.wait_for_selector('table', timeout=30000)
        time.sleep(2)  # Extra time for dynamic content

        # Scroll to load all data
        for _ in range(5):
            page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
            time.sleep(1)

        # Extract table rows
        rows = page.query_selector_all('table tbody tr')

        all_entries = []

        for row in rows:
            try:
                cells = row.query_selector_all('td')
                if len(cells) < 5:
                    continue

                # Extract company name
                company_el = cells[0].query_selector('a, span, div')
                company = company_el.inner_text().strip() if company_el else cells[0].inner_text().strip()

                # Extract level/title
                level = cells[1].inner_text().strip() if len(cells) > 1 else ""

                # Extract years of experience
                yoe_text = cells[2].inner_text().strip() if len(cells) > 2 else ""
                try:
                    yoe = int(''.join(filter(str.isdigit, yoe_text.split()[0]))) if yoe_text else -1
                except (ValueError, IndexError):
                    yoe = -1

                # Extract total compensation
                tc_text = cells[3].inner_text().strip() if len(cells) > 3 else ""
                try:
                    # Remove currency symbols and parse
                    tc_clean = tc_text.replace('£', '').replace('$', '').replace(',', '').replace('K', '000')
                    tc = int(float(tc_clean)) if tc_clean else 0
                except ValueError:
                    tc = 0

                # Extract location if available
                location = cells[4].inner_text().strip() if len(cells) > 4 else ""

                # Filter for 0 or 1 years of experience
                if yoe in [0, 1]:
                    all_entries.append({
                        'company': company,
                        'level': level,
                        'years_of_experience': yoe,
                        'total_compensation': tc,
                        'tc_display': tc_text,
                        'location': location
                    })

            except Exception as e:
                print(f"Error parsing row: {e}")
                continue

        browser.close()

        # Remove duplicates - keep highest salary per company
        company_best = {}
        for entry in all_entries:
            company = entry['company']
            if company not in company_best or entry['total_compensation'] > company_best[company]['total_compensation']:
                company_best[company] = entry

        unique_entries = sorted(company_best.values(), key=lambda x: x['total_compensation'], reverse=True)

        return unique_entries


def save_to_csv(data, filename='levels_data.csv'):
    if not data:
        print("No data to save.")
        return

    fieldnames = ['company', 'level', 'years_of_experience', 'total_compensation', 'tc_display', 'location']

    with open(filename, 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(data)

    print(f"Data saved to {filename}")


def main():
    print("Levels.fyi Salary Scraper")
    print("-" * 40)

    results = scrape_levels_fyi()

    print(f"\nFound {len(results)} unique companies with 0-1 YoE:\n")
    print(f"{'Company':<30} {'Level':<20} {'YoE':<5} {'Total Comp':<15}")
    print("=" * 70)

    for entry in results:
        print(f"{entry['company'][:29]:<30} {entry['level'][:19]:<20} {entry['years_of_experience']:<5} {entry['tc_display']:<15}")

    # Save to CSV
    save_to_csv(results)


if __name__ == "__main__":
    main()
