"""
Lulômetro Data Scraper (Python/Playwright version)
Extracts polling data from oantagonista.com.br canvas chart

Requirements:
    pip install playwright
    playwright install chromium
"""

import asyncio
import json
from datetime import datetime
from playwright.async_api import async_playwright


async def scrape_lulometro_chart_data():
    """
    Extract data directly from the Chart.js instance on the page.
    """
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        context = await browser.new_context(
            user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
        )
        page = await context.new_page()

        print('Navigating to oantagonista.com.br...')
        await page.goto('https://oantagonista.com.br/', wait_until='networkidle', timeout=60000)

        # Wait for canvas to appear
        await page.wait_for_selector('#lulometro', timeout=30000)
        print('Found Lulômetro canvas element')

        # Give Chart.js time to initialize
        await page.wait_for_timeout(3000)

        # Extract chart data
        chart_data = await page.evaluate('''() => {
            const canvas = document.getElementById('lulometro');
            if (!canvas) return { error: 'Canvas not found' };

            let chart = null;

            // Try multiple methods to get Chart instance
            if (typeof Chart !== 'undefined') {
                // Chart.js 3.x+
                if (Chart.getChart) {
                    chart = Chart.getChart(canvas);
                }
                // Chart.js instances registry
                if (!chart && Chart.instances) {
                    for (let key in Chart.instances) {
                        if (Chart.instances[key].canvas === canvas) {
                            chart = Chart.instances[key];
                            break;
                        }
                    }
                }
            }

            // Check canvas properties
            if (!chart && canvas._chart) chart = canvas._chart;
            if (!chart && canvas.__chartjs_instance__) chart = canvas.__chartjs_instance__;

            if (!chart) {
                return {
                    error: 'Chart instance not found',
                    chartLibraryExists: typeof Chart !== 'undefined'
                };
            }

            const data = chart.data;
            return {
                labels: data.labels,
                datasets: data.datasets.map(ds => ({
                    label: ds.label,
                    data: [...ds.data],
                    borderColor: ds.borderColor,
                    backgroundColor: ds.backgroundColor
                }))
            };
        }''')

        await browser.close()
        return chart_data


async def scrape_lulometro_via_network():
    """
    Intercept network requests to find the data source API.
    """
    captured_data = []

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        context = await browser.new_context(
            user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
        )
        page = await context.new_page()

        # Intercept responses
        async def handle_response(response):
            url = response.url
            content_type = response.headers.get('content-type', '')

            if 'application/json' in content_type or 'lulometro' in url.lower() or 'oraculo' in url.lower():
                try:
                    text = await response.text()
                    keywords = ['ruim', 'pessimo', 'regular', 'bom', 'otimo']
                    if any(kw in text.lower() for kw in keywords):
                        captured_data.append({
                            'url': url,
                            'data': json.loads(text)
                        })
                except:
                    pass

        page.on('response', handle_response)

        print('Navigating with network interception...')
        await page.goto('https://oantagonista.com.br/', wait_until='networkidle', timeout=60000)
        await page.wait_for_timeout(5000)

        await browser.close()
        return captured_data


async def scrape_lulometro_from_page_scripts():
    """
    Look for inline data in page scripts or global variables.
    """
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        context = await browser.new_context(
            user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
        )
        page = await context.new_page()

        print('Searching for inline data...')
        await page.goto('https://oantagonista.com.br/', wait_until='networkidle', timeout=60000)
        await page.wait_for_selector('#lulometro', timeout=30000)
        await page.wait_for_timeout(3000)

        # Search for data in window scope and scripts
        data = await page.evaluate('''() => {
            const result = {
                windowVars: {},
                inlineData: null
            };

            // Check common variable names
            const varNames = [
                'lulometroData', 'chartData', 'pollData', 'trackingData',
                'lulometro', 'polling', 'oraculo', 'surveyData'
            ];

            for (const name of varNames) {
                if (window[name]) {
                    result.windowVars[name] = window[name];
                }
            }

            // Look for data in script tags
            const scripts = document.querySelectorAll('script:not([src])');
            for (const script of scripts) {
                const content = script.textContent;
                if (content.includes('Ruim') || content.includes('Regular') || content.includes('Bom')) {
                    // Try to extract JSON-like structures
                    const matches = content.match(/\{[\s\S]*?"labels"[\s\S]*?\}/g);
                    if (matches) {
                        result.inlineData = matches;
                    }
                }
            }

            return result;
        }''')

        await browser.close()
        return data


async def main():
    print('=' * 50)
    print('LULÔMETRO DATA SCRAPER')
    print('=' * 50)
    print(f'Extraction time: {datetime.now().isoformat()}')
    print()

    # Method 1: Direct Chart.js extraction
    print('\n[Method 1] Extracting from Chart.js instance...')
    try:
        data = await scrape_lulometro_chart_data()
        if 'error' not in data:
            print('\n✓ SUCCESS - Chart data extracted:')
            print(json.dumps(data, indent=2, ensure_ascii=False))
            save_data(data, 'chart_extraction')
            return data
        else:
            print(f'  Warning: {data}')
    except Exception as e:
        print(f'  Error: {e}')

    # Method 2: Network interception
    print('\n[Method 2] Intercepting network requests...')
    try:
        data = await scrape_lulometro_via_network()
        if data:
            print('\n✓ SUCCESS - Network data captured:')
            print(json.dumps(data, indent=2, ensure_ascii=False))
            save_data(data, 'network_capture')
            return data
        else:
            print('  No relevant data captured')
    except Exception as e:
        print(f'  Error: {e}')

    # Method 3: Inline script search
    print('\n[Method 3] Searching inline scripts...')
    try:
        data = await scrape_lulometro_from_page_scripts()
        if data.get('windowVars') or data.get('inlineData'):
            print('\n✓ SUCCESS - Inline data found:')
            print(json.dumps(data, indent=2, ensure_ascii=False))
            save_data(data, 'inline_scripts')
            return data
    except Exception as e:
        print(f'  Error: {e}')

    print('\n✗ All methods failed to extract data')
    return None


def save_data(data, source):
    """Save extracted data to JSON file."""
    filename = f'lulometro_data_{datetime.now().strftime("%Y%m%d_%H%M%S")}_{source}.json'
    with open(filename, 'w', encoding='utf-8') as f:
        json.dump({
            'extracted_at': datetime.now().isoformat(),
            'source': source,
            'data': data
        }, f, indent=2, ensure_ascii=False)
    print(f'\n  Data saved to: {filename}')


if __name__ == '__main__':
    asyncio.run(main())
