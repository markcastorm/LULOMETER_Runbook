"""
LULOMETER Pipeline - File Generator
Generates DATA, META, and ZIP output files in the required format.
"""

import os
import shutil
import zipfile
from pathlib import Path
from typing import Dict, List

import xlwt

import config
from logger_setup import logger


class LulometerFileGenerator:
    """
    Generator for creating DATA, META, and ZIP output files.
    """

    def __init__(self):
        """Initialize the file generator."""
        self.logger = logger

    def create_data_file(self, parsed_records: List[Dict], output_path: str) -> bool:
        """
        Create the DATA Excel file.

        Args:
            parsed_records: List of parsed data records
            output_path: Full path for output file

        Returns:
            bool: True if successful
        """
        self.logger.info(f"Creating DATA file: {output_path}")

        try:
            workbook = xlwt.Workbook(encoding='utf-8')
            sheet = workbook.add_sheet('DATA')

            # Get column configuration
            columns = config.OUTPUT_COLUMNS

            # Row 0: Column codes (first cell empty for date column)
            sheet.write(0, 0, '')  # Date column header
            for col_idx, column in enumerate(columns, start=1):
                sheet.write(0, col_idx, column['code'])

            # Row 1: Column descriptions
            sheet.write(1, 0, '')  # Date column header
            for col_idx, column in enumerate(columns, start=1):
                sheet.write(1, col_idx, column['description'])

            # Date format style
            date_style = xlwt.XFStyle()
            date_style.num_format_str = 'YYYY-MM-DD'

            # Number format style
            num_style = xlwt.XFStyle()
            num_style.num_format_str = '0'

            # Row 2+: Data rows
            for row_idx, record in enumerate(parsed_records, start=2):
                # Column 0: Date
                sheet.write(row_idx, 0, record['date'], date_style)

                # Columns 1+: Data values
                for col_idx, column in enumerate(columns, start=1):
                    value = record.get(column['code'])
                    if value is not None:
                        sheet.write(row_idx, col_idx, value, num_style)
                    else:
                        sheet.write(row_idx, col_idx, '')

            workbook.save(output_path)
            self.logger.info(f"DATA file created with {len(parsed_records)} data rows")
            return True

        except Exception as e:
            self.logger.error(f"Error creating DATA file: {str(e)}")
            return False

    def create_meta_file(self, output_path: str) -> bool:
        """
        Create the META Excel file.

        Args:
            output_path: Full path for output file

        Returns:
            bool: True if successful
        """
        self.logger.info(f"Creating META file: {output_path}")

        try:
            workbook = xlwt.Workbook(encoding='utf-8')
            sheet = workbook.add_sheet('META')

            # Get metadata columns from config
            meta_columns = config.METADATA_COLUMNS
            columns = config.OUTPUT_COLUMNS
            defaults = config.METADATA_DEFAULTS

            # Row 0: Headers
            for col_idx, header in enumerate(meta_columns):
                sheet.write(0, col_idx, header)

            # Row 1+: One row per output column
            for row_idx, column in enumerate(columns, start=1):
                for col_idx, meta_col in enumerate(meta_columns):
                    if meta_col == 'DESCRIPTION':
                        value = column['description']
                    else:
                        value = defaults.get(meta_col, '')

                    # Convert boolean to string
                    if isinstance(value, bool):
                        value = str(value)

                    sheet.write(row_idx, col_idx, value)

            workbook.save(output_path)
            self.logger.info(f"META file created with {len(columns)} metric definitions")
            return True

        except Exception as e:
            self.logger.error(f"Error creating META file: {str(e)}")
            return False

    def create_zip_file(self, data_path: str, meta_path: str, zip_path: str) -> bool:
        """
        Create ZIP archive containing DATA and META files.

        Args:
            data_path: Path to DATA file
            meta_path: Path to META file
            zip_path: Path for output ZIP file

        Returns:
            bool: True if successful
        """
        self.logger.info(f"Creating ZIP file: {zip_path}")

        try:
            with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as zf:
                # Add files with just their base names (no directory structure)
                zf.write(data_path, os.path.basename(data_path))
                zf.write(meta_path, os.path.basename(meta_path))

            self.logger.info("ZIP file created successfully")
            return True

        except Exception as e:
            self.logger.error(f"Error creating ZIP file: {str(e)}")
            return False

    def copy_to_latest(self, source_path: str, latest_filename: str) -> bool:
        """
        Copy file to the 'latest' folder.

        Args:
            source_path: Path to source file
            latest_filename: Filename for the latest copy

        Returns:
            bool: True if successful
        """
        try:
            latest_dir = Path(config.OUTPUT_DIR) / 'latest'
            latest_dir.mkdir(parents=True, exist_ok=True)

            latest_path = latest_dir / latest_filename
            shutil.copy2(source_path, latest_path)

            self.logger.debug(f"Copied to latest: {latest_path}")
            return True

        except Exception as e:
            self.logger.error(f"Error copying to latest: {str(e)}")
            return False

    def generate(self, parsed_records: List[Dict]) -> Dict[str, str]:
        """
        Generate all output files (DATA, META, ZIP).

        Args:
            parsed_records: List of parsed data records

        Returns:
            Dict with paths to generated files
        """
        self.logger.info("=" * 60)
        self.logger.info("STARTING FILE GENERATION")
        self.logger.info("=" * 60)

        if not parsed_records:
            self.logger.error("No records to generate files from")
            return {}

        # Create timestamped output directory
        output_dir = Path(config.OUTPUT_DIR) / config.RUN_TIMESTAMP
        output_dir.mkdir(parents=True, exist_ok=True)

        self.logger.info(f"Output directory: {output_dir}")

        # Generate file paths
        timestamp = config.RUN_TIMESTAMP
        data_filename = config.DATA_FILE_PATTERN.format(timestamp=timestamp)
        meta_filename = config.META_FILE_PATTERN.format(timestamp=timestamp)
        zip_filename = config.ZIP_FILE_PATTERN.format(timestamp=timestamp)

        data_path = output_dir / data_filename
        meta_path = output_dir / meta_filename
        zip_path = output_dir / zip_filename

        result = {}

        # Create DATA file
        if self.create_data_file(parsed_records, str(data_path)):
            result['data_file'] = str(data_path)
        else:
            self.logger.error("Failed to create DATA file")
            return {}

        # Create META file
        if self.create_meta_file(str(meta_path)):
            result['meta_file'] = str(meta_path)
        else:
            self.logger.error("Failed to create META file")
            return {}

        # Create ZIP file
        if self.create_zip_file(str(data_path), str(meta_path), str(zip_path)):
            result['zip_file'] = str(zip_path)
        else:
            self.logger.error("Failed to create ZIP file")
            return {}

        # Copy to 'latest' folder
        self.logger.info("Copying files to 'latest' folder...")
        self.copy_to_latest(str(data_path), config.LATEST_DATA_FILE)
        self.copy_to_latest(str(meta_path), config.LATEST_META_FILE)
        self.copy_to_latest(str(zip_path), config.LATEST_ZIP_FILE)

        result['latest_dir'] = str(Path(config.OUTPUT_DIR) / 'latest')

        self.logger.info("=" * 60)
        self.logger.info("FILE GENERATION COMPLETED")
        self.logger.info("=" * 60)
        self.logger.info(f"DATA file: {data_path}")
        self.logger.info(f"META file: {meta_path}")
        self.logger.info(f"ZIP file: {zip_path}")
        self.logger.info(f"Latest folder: {result['latest_dir']}")

        return result


# =============================================================================
# MAIN EXECUTION (for standalone testing)
# =============================================================================

if __name__ == '__main__':
    from datetime import datetime

    # Test with sample parsed records
    sample_records = [
        {'date': datetime(2026, 1, 20), 'date_str': '2026-01-20', 'LULOMETER.RUIMPESSIMO.B': 38, 'LULOMETER.REGULAR.B': 27, 'LULOMETER.OTIMOBOM.B': 33},
        {'date': datetime(2026, 1, 21), 'date_str': '2026-01-21', 'LULOMETER.RUIMPESSIMO.B': 38, 'LULOMETER.REGULAR.B': 27, 'LULOMETER.OTIMOBOM.B': 33},
        {'date': datetime(2026, 1, 22), 'date_str': '2026-01-22', 'LULOMETER.RUIMPESSIMO.B': 38, 'LULOMETER.REGULAR.B': 28, 'LULOMETER.OTIMOBOM.B': 32},
    ]

    generator = LulometerFileGenerator()
    result = generator.generate(sample_records)

    if result:
        print("\nGenerated Files:")
        for key, path in result.items():
            print(f"  {key}: {path}")
    else:
        print("\nFile generation failed!")
