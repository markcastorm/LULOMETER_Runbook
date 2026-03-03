/**
 * Lulômetro Data Scraper
 * Extracts polling data from oantagonista.com.br canvas chart
 *
 * The chart is rendered using Chart.js, so we need to:
 * 1. Wait for the page to fully load
 * 2. Access the Chart.js instance attached to the canvas
 * 3. Extract the underlying data from the chart configuration
 */

const puppeteer = require('puppeteer');

async function scrapeLulometro() {
    const browser = await puppeteer.launch({
        headless: 'new',
        args: ['--no-sandbox', '--disable-setuid-sandbox']
    });

    try {
        const page = await browser.newPage();

        // Set a realistic user agent to avoid blocking
        await page.setUserAgent('Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36');

        console.log('Navigating to oantagonista.com.br...');
        await page.goto('https://oantagonista.com.br/', {
            waitUntil: 'networkidle2',
            timeout: 60000
        });

        // Wait for the canvas to be present
        await page.waitForSelector('#lulometro', { timeout: 30000 });
        console.log('Found Lulômetro canvas element');

        // Wait a bit for Chart.js to initialize
        await page.waitForTimeout(3000);

        // Extract chart data from the Chart.js instance
        const chartData = await page.evaluate(() => {
            // Chart.js stores instances in Chart.instances or on the canvas element
            const canvas = document.getElementById('lulometro');

            if (!canvas) {
                return { error: 'Canvas element not found' };
            }

            // Try to get the Chart instance - Chart.js 2.x and 3.x store it differently
            let chart = null;

            // Method 1: Chart.js 3.x+ stores chart in Chart.getChart()
            if (typeof Chart !== 'undefined' && Chart.getChart) {
                chart = Chart.getChart(canvas);
            }

            // Method 2: Chart.js stores reference on canvas
            if (!chart && canvas.__chartjs_instance__) {
                chart = canvas.__chartjs_instance__;
            }

            // Method 3: Check Chart.instances (older versions)
            if (!chart && typeof Chart !== 'undefined' && Chart.instances) {
                for (let key in Chart.instances) {
                    if (Chart.instances[key].canvas === canvas) {
                        chart = Chart.instances[key];
                        break;
                    }
                }
            }

            // Method 4: Look for chart in window scope
            if (!chart && window.lulometroChart) {
                chart = window.lulometroChart;
            }

            if (!chart) {
                // Try to find any Chart instance
                if (typeof Chart !== 'undefined') {
                    const instances = Object.values(Chart.instances || {});
                    if (instances.length > 0) {
                        chart = instances[0];
                    }
                }
            }

            if (!chart) {
                return {
                    error: 'Chart instance not found',
                    chartExists: typeof Chart !== 'undefined',
                    canvasFound: !!canvas
                };
            }

            // Extract the data
            const config = chart.config || chart.options;
            const data = chart.data;

            return {
                labels: data.labels,
                datasets: data.datasets.map(ds => ({
                    label: ds.label,
                    data: ds.data,
                    borderColor: ds.borderColor,
                    backgroundColor: ds.backgroundColor
                })),
                extractedAt: new Date().toISOString()
            };
        });

        console.log('\n=== Lulômetro Data ===\n');
        console.log(JSON.stringify(chartData, null, 2));

        return chartData;

    } catch (error) {
        console.error('Error scraping Lulômetro:', error.message);
        throw error;
    } finally {
        await browser.close();
    }
}

// Alternative approach: Intercept network requests
async function scrapeLulometroViaNetwork() {
    const browser = await puppeteer.launch({
        headless: 'new',
        args: ['--no-sandbox', '--disable-setuid-sandbox']
    });

    try {
        const page = await browser.newPage();

        await page.setUserAgent('Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36');

        // Capture all network responses to find the data source
        const capturedData = [];

        page.on('response', async (response) => {
            const url = response.url();
            const contentType = response.headers()['content-type'] || '';

            // Look for JSON responses that might contain chart data
            if (contentType.includes('application/json') || url.includes('lulometro') || url.includes('oraculo')) {
                try {
                    const text = await response.text();
                    if (text.includes('ruim') || text.includes('pessimo') || text.includes('regular') || text.includes('bom')) {
                        capturedData.push({
                            url: url,
                            data: JSON.parse(text)
                        });
                    }
                } catch (e) {
                    // Not JSON or parsing failed
                }
            }
        });

        console.log('Navigating to oantagonista.com.br (network interception mode)...');
        await page.goto('https://oantagonista.com.br/', {
            waitUntil: 'networkidle2',
            timeout: 60000
        });

        // Wait for any async data loading
        await page.waitForTimeout(5000);

        console.log('\n=== Captured Network Data ===\n');
        console.log(JSON.stringify(capturedData, null, 2));

        return capturedData;

    } catch (error) {
        console.error('Error in network interception:', error.message);
        throw error;
    } finally {
        await browser.close();
    }
}

// Run both methods
async function main() {
    console.log('Method 1: Extracting from Chart.js instance...\n');
    try {
        await scrapeLulometro();
    } catch (e) {
        console.log('Method 1 failed, trying Method 2...\n');
    }

    console.log('\n\nMethod 2: Intercepting network requests...\n');
    try {
        await scrapeLulometroViaNetwork();
    } catch (e) {
        console.log('Method 2 also failed:', e.message);
    }
}

main().catch(console.error);
