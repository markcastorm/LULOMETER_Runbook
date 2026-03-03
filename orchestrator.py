"""
LULOMETER Pipeline - Orchestrator
Main entry point for the Lulometro data collection pipeline.

Usage:
    python orchestrator.py

This script orchestrates the full pipeline:
    1. Scrape chart data from oantagonista.com.br
    2. Parse the scraped data into structured format
    3. Generate DATA, META, and ZIP output files
"""

import sys
import time
from datetime import datetime

import config
from logger_setup import logger
from scraper import LulometerScraper
from parser import LulometerParser
from file_generator import LulometerFileGenerator


def print_banner():
    """Print the startup banner."""
    banner = """
================================================================================
    __    __  __ _    ____  __  __ ____ ______ ____ ____
   / /   / / / // /   / __ \\/  |/  / __/_  __/ __// __/
  / /__ / /_/ // /__ / /_/ / /|_/ / _/  / / / _/ / _/
 /____/ \\____//____/ \\____/_/  /_/___/ /_/ /___//___/

 LULOMETER DATA PIPELINE - Polling Data Collection
================================================================================
"""
    print(banner)
    print(f"  Run Timestamp: {config.RUN_TIMESTAMP}")
    print(f"  Source: {config.BASE_URL}")
    print(f"  Output Directory: {config.OUTPUT_DIR}")
    print(f"  Headless Mode: {config.HEADLESS_MODE}")
    print("=" * 80)
    print()


def print_summary(scrape_result, parsed_records, file_result, elapsed_time):
    """Print the execution summary."""
    print()
    print("=" * 80)
    print("EXECUTION SUMMARY")
    print("=" * 80)
    print()

    # Scraping summary
    if scrape_result:
        datasets = scrape_result.get('datasets', [])
        labels = scrape_result.get('labels', [])
        print(f"  [SCRAPING]")
        print(f"    - Datasets extracted: {len(datasets)}")
        print(f"    - Data points per dataset: {len(labels)}")
    else:
        print(f"  [SCRAPING] FAILED")

    print()

    # Parsing summary
    if parsed_records:
        first_date = parsed_records[0]['date_str'] if parsed_records else 'N/A'
        last_date = parsed_records[-1]['date_str'] if parsed_records else 'N/A'
        print(f"  [PARSING]")
        print(f"    - Records parsed: {len(parsed_records)}")
        print(f"    - Date range: {first_date} to {last_date}")
    else:
        print(f"  [PARSING] FAILED")

    print()

    # File generation summary
    if file_result:
        print(f"  [FILE GENERATION]")
        print(f"    - DATA file: {file_result.get('data_file', 'N/A')}")
        print(f"    - META file: {file_result.get('meta_file', 'N/A')}")
        print(f"    - ZIP file: {file_result.get('zip_file', 'N/A')}")
        print(f"    - Latest folder: {file_result.get('latest_dir', 'N/A')}")
    else:
        print(f"  [FILE GENERATION] FAILED")

    print()
    print(f"  Total execution time: {elapsed_time:.2f} seconds")
    print()
    print("=" * 80)


def main():
    """
    Main orchestration function.

    Returns:
        int: Exit code (0 for success, 1 for failure)
    """
    start_time = time.time()

    print_banner()

    scrape_result = None
    parsed_records = None
    file_result = None

    try:
        # =====================================================================
        # STEP 1: Scrape chart data
        # =====================================================================
        logger.info("STEP 1: Scraping chart data...")
        print("[STEP 1/3] Scraping chart data from oantagonista.com.br...")

        scraper = LulometerScraper()
        scrape_result = scraper.scrape()

        if not scrape_result:
            logger.error("Scraping failed - no data returned")
            print("[ERROR] Scraping failed!")
            return 1

        datasets = scrape_result.get('datasets', [])
        labels = scrape_result.get('labels', [])
        logger.info(f"Scraped {len(datasets)} datasets with {len(labels)} data points each")
        print(f"[OK] Scraped {len(datasets)} datasets with {len(labels)} data points")

        # =====================================================================
        # STEP 2: Parse scraped data
        # =====================================================================
        logger.info("STEP 2: Parsing scraped data...")
        print("\n[STEP 2/3] Parsing scraped data...")

        parser = LulometerParser()
        parsed_records = parser.parse(scrape_result)

        if not parsed_records:
            logger.error("Parsing failed - no records produced")
            print("[ERROR] Parsing failed!")
            return 1

        logger.info(f"Parsed {len(parsed_records)} records")
        print(f"[OK] Parsed {len(parsed_records)} records")

        # =====================================================================
        # STEP 3: Generate output files
        # =====================================================================
        logger.info("STEP 3: Generating output files...")
        print("\n[STEP 3/3] Generating output files...")

        generator = LulometerFileGenerator()
        file_result = generator.generate(parsed_records)

        if not file_result:
            logger.error("File generation failed")
            print("[ERROR] File generation failed!")
            return 1

        print("[OK] Files generated successfully")

        # =====================================================================
        # SUCCESS
        # =====================================================================
        elapsed_time = time.time() - start_time
        print_summary(scrape_result, parsed_records, file_result, elapsed_time)

        logger.info("Pipeline completed successfully")
        print("\n[SUCCESS] Pipeline completed successfully!")

        return 0

    except KeyboardInterrupt:
        logger.warning("Pipeline interrupted by user")
        print("\n[INTERRUPTED] Pipeline stopped by user")
        return 130

    except Exception as e:
        logger.error(f"Pipeline failed with error: {str(e)}")
        import traceback
        logger.debug(traceback.format_exc())
        print(f"\n[ERROR] Pipeline failed: {str(e)}")

        elapsed_time = time.time() - start_time
        print_summary(scrape_result, parsed_records, file_result, elapsed_time)

        return 1


if __name__ == '__main__':
    exit_code = main()
    sys.exit(exit_code)
