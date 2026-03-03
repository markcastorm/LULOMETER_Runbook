"""
LULOMETER Pipeline - Web Scraper
Extracts Lulometro chart data from oantagonista.com.br using Selenium.
Uses undetected-chromedriver to avoid bot detection.
"""

import json
import time
import winreg
from datetime import datetime
from pathlib import Path

from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
import undetected_chromedriver as uc

import config
from logger_setup import logger


class LulometerScraper:
    """
    Scraper for extracting Lulometro polling data from Chart.js canvas.
    """

    def __init__(self):
        """Initialize the scraper."""
        self.driver = None
        self.logger = logger

    def get_chrome_version_from_registry(self):
        """
        Get the installed Chrome version from Windows Registry.

        Returns:
            int: Major version number of Chrome, or None if not found
        """
        self.logger.debug("Checking Windows Registry for Chrome version...")

        try:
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

                    major_version = int(version.split('.')[0])
                    self.logger.info(f"Found Chrome version: {version} (major: {major_version})")
                    return major_version
                except (FileNotFoundError, WindowsError, OSError):
                    continue

            self.logger.warning("Chrome version not found in registry")
            return None

        except Exception as e:
            self.logger.warning(f"Error reading Chrome version from registry: {str(e)}")
            return None

    def setup_driver(self):
        """
        Set up Chrome WebDriver using undetected-chromedriver.

        Returns:
            webdriver.Chrome: Configured Chrome driver instance
        """
        self.logger.info("Setting up Chrome WebDriver...")

        chrome_version = self.get_chrome_version_from_registry()

        options = uc.ChromeOptions()

        if config.HEADLESS_MODE:
            options.add_argument("--headless=new")

        options.add_argument("--window-size=1920,1080")
        options.add_argument("--disable-gpu")
        options.add_argument("--no-sandbox")
        options.add_argument("--lang=en-US")

        try:
            if chrome_version:
                self.logger.debug(f"Using Chrome version {chrome_version} for driver initialization")
                self.driver = uc.Chrome(options=options, version_main=chrome_version)
            else:
                self.logger.debug("Chrome version not detected, using automatic version detection")
                self.driver = uc.Chrome(options=options)

            self.logger.info("WebDriver initialized successfully")
            return self.driver

        except Exception as e:
            self.logger.error(f"Error creating driver: {str(e)}")
            raise

    def wait_for_element(self, by, selector, timeout=None):
        """
        Wait for element to be present with dynamic wait.

        Args:
            by: Selenium By locator type
            selector: Element selector string
            timeout: Wait timeout in seconds (default from config)

        Returns:
            WebElement or None if not found
        """
        if timeout is None:
            timeout = config.ELEMENT_WAIT_TIMEOUT

        try:
            element = WebDriverWait(self.driver, timeout).until(
                EC.presence_of_element_located((by, selector))
            )
            return element
        except Exception:
            self.logger.warning(f"Timeout waiting for element: {selector}")
            return None

    def navigate_to_page(self):
        """
        Navigate to the target page.

        Returns:
            bool: True if navigation successful
        """
        self.logger.info(f"Navigating to {config.BASE_URL}...")

        try:
            self.driver.get(config.BASE_URL)
            time.sleep(5)  # Wait for page to load
            self.logger.info("Page loaded successfully")
            return True
        except Exception as e:
            self.logger.error(f"Error navigating to page: {str(e)}")
            return False

    def find_chart_canvas(self):
        """
        Find the Lulometro chart canvas element.

        Returns:
            WebElement or None if not found
        """
        self.logger.info("Looking for Lulometro canvas...")

        # Try primary selector (by ID)
        canvas = self.wait_for_element(By.ID, config.CHART_ELEMENT_ID)

        if not canvas:
            # Try alternative selector
            self.logger.warning("Primary selector failed, trying alternative...")
            canvas = self.wait_for_element(By.CSS_SELECTOR, config.CHART_ELEMENT_SELECTOR, timeout=30)

        if canvas:
            self.logger.info("Found Lulometro canvas element")
        else:
            self.logger.error("Canvas element not found!")
            # Save page source for debugging
            debug_file = Path(config.SCRAPER_DIR) / "debug_page.html"
            with open(debug_file, 'w', encoding='utf-8') as f:
                f.write(self.driver.page_source)
            self.logger.info(f"Page source saved to: {debug_file}")

        return canvas

    def extract_chart_data(self):
        """
        Extract data from the Chart.js instance.

        Returns:
            dict: Chart data with labels and datasets, or None if extraction failed
        """
        self.logger.info("Extracting chart data...")

        # Wait for Chart.js to render
        time.sleep(config.CHART_RENDER_DELAY)

        # JavaScript to extract Chart.js data
        chart_data = self.driver.execute_script('''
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
            self.logger.warning(f"Primary extraction failed: {chart_data}")
            self.logger.info("Trying alternative extraction method...")

            # Alternative: Look for data in page scripts or window scope
            chart_data = self.driver.execute_script('''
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
                                data: Array.from(ds.data || []),
                                borderColor: ds.borderColor
                            }))
                        });
                    }
                    result.allCharts = allCharts;

                    // If we found charts, use the first one's data
                    if (allCharts.length > 0 && allCharts[0].datasets) {
                        return {
                            labels: allCharts[0].labels,
                            datasets: allCharts[0].datasets
                        };
                    }
                }

                return result;
            ''')

        return chart_data

    def save_raw_data(self, chart_data):
        """
        Save raw scraped data to JSON file.

        Args:
            chart_data: The extracted chart data

        Returns:
            str: Path to saved file
        """
        filename = f"lulometro_raw_{config.RUN_TIMESTAMP}.json"
        filepath = Path(config.SCRAPER_DIR) / filename

        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump({
                'extracted_at': datetime.now().isoformat(),
                'source': config.BASE_URL,
                'data': chart_data
            }, f, indent=2, ensure_ascii=False)

        self.logger.info(f"Raw data saved to: {filepath}")
        return str(filepath)

    def scrape(self):
        """
        Main scraping orchestration method.

        Returns:
            dict: Scraped chart data or None if failed
        """
        self.logger.info("=" * 60)
        self.logger.info("STARTING LULOMETER SCRAPER")
        self.logger.info("=" * 60)

        try:
            # Setup driver
            self.setup_driver()

            # Navigate to page
            if not self.navigate_to_page():
                self.logger.error("Failed to navigate to page")
                return None

            # Find canvas element
            canvas = self.find_chart_canvas()
            if not canvas:
                self.logger.error("Failed to find chart canvas")
                return None

            # Extract chart data
            chart_data = self.extract_chart_data()

            if not chart_data or 'error' in chart_data:
                self.logger.error(f"Failed to extract chart data: {chart_data}")
                return None

            # Validate we got expected data
            if 'datasets' not in chart_data or 'labels' not in chart_data:
                self.logger.error(f"Invalid chart data structure: {chart_data}")
                return None

            self.logger.info(f"Successfully extracted {len(chart_data['datasets'])} datasets")
            self.logger.info(f"Data points: {len(chart_data['labels'])} dates")

            # Save raw data
            self.save_raw_data(chart_data)

            self.logger.info("=" * 60)
            self.logger.info("SCRAPING COMPLETED SUCCESSFULLY")
            self.logger.info("=" * 60)

            return chart_data

        except Exception as e:
            self.logger.error(f"Scraping error: {str(e)}")
            import traceback
            self.logger.debug(traceback.format_exc())
            return None

        finally:
            if self.driver:
                self.driver.quit()
                self.logger.info("Browser closed")


# =============================================================================
# MAIN EXECUTION (for standalone testing)
# =============================================================================

if __name__ == '__main__':
    scraper = LulometerScraper()
    result = scraper.scrape()

    if result:
        print("\nExtracted Data:")
        print(json.dumps(result, indent=2, ensure_ascii=False))
    else:
        print("\nScraping failed!")
