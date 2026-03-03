"""
Lulometro Data Scraper (Selenium + undetected-chromedriver)
Uses your existing Chrome browser installation

Requirements:
    pip install selenium undetected-chromedriver
"""

import json
import time
import winreg
from datetime import datetime
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
import undetected_chromedriver as uc


# =============================================================================
# UTILITY FUNCTIONS
# =============================================================================

def log_debug(message: str, prefix: str = "INFO"):
    """Log debug messages with timestamp"""
    timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
    print(f"[{timestamp}] [{prefix}] {message}")


def get_chrome_version_from_registry():
    """
    Get the installed Chrome version from Windows Registry

    Returns:
        int: Major version number of Chrome, or None if not found
    """
    log_debug("Checking Windows Registry for Chrome version...")

    try:
        # Try multiple registry paths
        registry_paths = [
            (winreg.HKEY_CURRENT_USER, r"Software\Google\Chrome\BLBeacon"),
            (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\WOW6432Node\Google\Update\Clients\{8A69D345-D564-463c-AFF1-A69D9E530F96}"),
            (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Google\Chrome\BLBeacon"),
        ]

        for hkey, path in registry_paths:
            try:
                key = winreg.OpenKey(hkey, path)
                version, _ = winreg.QueryValueEx(key, "version")
                winreg.CloseKey(key)

                # Extract major version number (e.g., "144.0.7559.110" -> 144)
                major_version = int(version.split('.')[0])
                log_debug(f"Found Chrome version: {version} (major: {major_version})", "SUCCESS")
                return major_version
            except (FileNotFoundError, WindowsError, OSError):
                continue

        log_debug("Chrome version not found in registry", "WARNING")
        return None

    except Exception as e:
        log_debug(f"Error reading Chrome version from registry: {str(e)}", "WARNING")
        return None


def setup_driver(headless: bool = False):
    """Set up Chrome WebDriver using undetected-chromedriver"""
    log_debug("Setting up Chrome WebDriver...")

    # Get Chrome version from registry
    chrome_version = get_chrome_version_from_registry()

    options = uc.ChromeOptions()

    if headless:
        options.add_argument("--headless=new")

    options.add_argument("--window-size=1920,1080")
    options.add_argument("--disable-gpu")
    options.add_argument("--no-sandbox")
    options.add_argument("--lang=en-US")

    try:
        # Use the detected Chrome version to ensure matching ChromeDriver
        if chrome_version:
            log_debug(f"Using Chrome version {chrome_version} for driver initialization")
            driver = uc.Chrome(options=options, version_main=chrome_version)
        else:
            log_debug("Chrome version not detected, using automatic version detection")
            driver = uc.Chrome(options=options)

        log_debug("WebDriver initialized successfully", "SUCCESS")
        return driver
    except Exception as e:
        log_debug(f"Error creating driver: {str(e)}", "ERROR")
        raise


def wait_for_element(driver, by: By, selector: str, timeout: int = 30):
    """Wait for element to be present with dynamic wait"""
    try:
        element = WebDriverWait(driver, timeout).until(
            EC.presence_of_element_located((by, selector))
        )
        return element
    except Exception:
        log_debug(f"Timeout waiting for element: {selector}", "WARNING")
        return None


# =============================================================================
# LULOMETRO SCRAPER
# =============================================================================

def scrape_lulometro(headless: bool = False):
    """Extract Lulometro chart data from oantagonista.com.br"""

    print("=" * 60)
    print("LULOMETRO DATA SCRAPER")
    print("=" * 60)
    print(f"Started at: {datetime.now().isoformat()}")
    print()

    driver = setup_driver(headless=headless)

    try:
        log_debug("Navigating to oantagonista.com.br...")
        driver.get('https://oantagonista.com.br/')

        # Wait for page to fully load
        log_debug("Waiting for page to load...")
        time.sleep(5)

        # Wait for the canvas element with dynamic wait
        log_debug("Waiting for Lulometro canvas...")
        canvas = wait_for_element(driver, By.ID, 'lulometro', timeout=60)

        if not canvas:
            # Try alternative selectors
            log_debug("Trying alternative selectors...", "WARNING")
            canvas = wait_for_element(driver, By.CSS_SELECTOR, '.lulometro__canvas canvas', timeout=30)

        if not canvas:
            log_debug("Canvas element not found!", "ERROR")
            # Save page source for debugging
            with open('d:/Projects/SIMBA-RUNBOOKS/LULOMETER_Runbook/scraper/debug_page.html', 'w', encoding='utf-8') as f:
                f.write(driver.page_source)
            log_debug("Page source saved to debug_page.html", "INFO")
            return None

        log_debug("Found Lulometro canvas element", "SUCCESS")

        # Give Chart.js time to render
        time.sleep(3)

        # Extract chart data using JavaScript
        log_debug("Extracting chart data...")

        chart_data = driver.execute_script('''
            const canvas = document.getElementById('lulometro');
            if (!canvas) return { error: 'Canvas not found' };

            let chart = null;

            // Method 1: Chart.js 3.x+
            if (typeof Chart !== 'undefined' && Chart.getChart) {
                chart = Chart.getChart(canvas);
            }

            // Method 2: Check Chart.instances
            if (!chart && typeof Chart !== 'undefined' && Chart.instances) {
                for (let key in Chart.instances) {
                    if (Chart.instances[key].canvas === canvas) {
                        chart = Chart.instances[key];
                        break;
                    }
                }
            }

            // Method 3: Canvas properties
            if (!chart && canvas._chart) chart = canvas._chart;
            if (!chart && canvas.__chartjs_instance__) chart = canvas.__chartjs_instance__;

            // Method 4: Try all Chart instances
            if (!chart && typeof Chart !== 'undefined') {
                const instances = Object.values(Chart.instances || {});
                if (instances.length > 0) {
                    chart = instances[0];
                }
            }

            if (!chart) {
                return {
                    error: 'Chart instance not found',
                    chartLibraryExists: typeof Chart !== 'undefined',
                    chartInstancesCount: typeof Chart !== 'undefined' ? Object.keys(Chart.instances || {}).length : 0
                };
            }

            // Extract the data
            const data = chart.data;
            return {
                labels: data.labels,
                datasets: data.datasets.map(ds => ({
                    label: ds.label,
                    data: Array.from(ds.data),
                    borderColor: ds.borderColor,
                    backgroundColor: ds.backgroundColor
                }))
            };
        ''')

        if 'error' in chart_data:
            log_debug(f"Warning: {chart_data}", "WARNING")
            log_debug("Trying alternative extraction method...")

            # Alternative: Look for data in page scripts or window scope
            chart_data = driver.execute_script('''
                const result = { windowVars: {}, foundData: null };

                // Check common variable names in window scope
                const varNames = ['lulometroData', 'chartData', 'pollData', 'lulometro'];
                for (const name of varNames) {
                    if (window[name]) result.windowVars[name] = window[name];
                }

                // Search for any Chart instances
                if (typeof Chart !== 'undefined') {
                    const allCharts = [];
                    for (let key in Chart.instances) {
                        const c = Chart.instances[key];
                        allCharts.push({
                            id: key,
                            type: c.config?.type,
                            labels: c.data?.labels,
                            datasets: c.data?.datasets?.map(ds => ({
                                label: ds.label,
                                data: Array.from(ds.data || [])
                            }))
                        });
                    }
                    result.allCharts = allCharts;
                }

                return result;
            ''')

        print()
        print("=" * 60)
        print("EXTRACTED DATA:")
        print("=" * 60)
        print(json.dumps(chart_data, indent=2, ensure_ascii=False))

        # Save to file
        filename = f'lulometro_data_{datetime.now().strftime("%Y%m%d_%H%M%S")}.json'
        filepath = f'd:/Projects/SIMBA-RUNBOOKS/LULOMETER_Runbook/scraper/{filename}'
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump({
                'extracted_at': datetime.now().isoformat(),
                'source': 'oantagonista.com.br',
                'data': chart_data
            }, f, indent=2, ensure_ascii=False)
        log_debug(f"Data saved to: {filename}", "SUCCESS")

        return chart_data

    except Exception as e:
        log_debug(f"Error: {e}", "ERROR")
        raise
    finally:
        driver.quit()
        log_debug("Browser closed.")


if __name__ == '__main__':
    scrape_lulometro()
