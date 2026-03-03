"""
LULOMETER Pipeline - Data Parser
Parses scraped chart data into structured format for file generation.
"""

import re
from datetime import datetime
from typing import Dict, List, Optional, Any

import config
from logger_setup import logger


class LulometerParser:
    """
    Parser for transforming scraped Lulometro chart data into structured format.
    """

    def __init__(self):
        """Initialize the parser."""
        self.logger = logger

    def parse_date_label(self, label: str, year: int = None) -> Optional[datetime]:
        """
        Parse a chart date label into a datetime object.

        Args:
            label: Date label from chart (e.g., "20•Jan", "02•Fev")
            year: Year to use (defaults to current year)

        Returns:
            datetime object or None if parsing failed
        """
        if year is None:
            year = config.CURRENT_YEAR

        try:
            # Clean the label - replace bullet/dot with space
            clean_label = label.replace('•', ' ').replace('.', ' ').strip()

            # Try to extract day and month
            parts = clean_label.split()
            if len(parts) != 2:
                self.logger.warning(f"Unexpected label format: {label}")
                return None

            day_str, month_str = parts

            # Parse day
            day = int(day_str)

            # Parse month using mappings
            month = None
            for month_name, month_num in config.MONTH_MAPPINGS.items():
                if month_str.lower().startswith(month_name.lower()[:3]):
                    month = month_num
                    break

            if month is None:
                self.logger.warning(f"Could not parse month from: {month_str}")
                return None

            # Handle year rollover (e.g., data from December when current month is January)
            current_month = datetime.now().month
            if month > current_month and month >= 11 and current_month <= 2:
                year = year - 1

            return datetime(year, month, day)

        except Exception as e:
            self.logger.warning(f"Error parsing date label '{label}': {str(e)}")
            return None

    def match_dataset_to_column(self, dataset: Dict) -> Optional[Dict]:
        """
        Match a scraped dataset to a configured output column.

        Args:
            dataset: Dataset dict with 'label', 'data', 'borderColor' keys

        Returns:
            Matching column config or None if no match
        """
        label = dataset.get('label', '')
        border_color = dataset.get('borderColor', '')

        self.logger.debug(f"Matching dataset: label='{label}', borderColor='{border_color}'")

        for column in config.OUTPUT_COLUMNS:
            # Try matching by label keywords
            for keyword in column.get('chart_label_match', []):
                if keyword.lower() in label.lower():
                    self.logger.debug(f"Matched by keyword '{keyword}' to {column['code']}")
                    return column

            # Try matching by border color as fallback
            if border_color and column.get('border_color', '').lower() == border_color.lower():
                self.logger.debug(f"Matched by color '{border_color}' to {column['code']}")
                return column

        self.logger.warning(f"No match found for dataset: {label}")
        return None

    def validate_percentages(self, row_data: Dict[str, float]) -> bool:
        """
        Validate that percentages approximately sum to 100%.

        Args:
            row_data: Dict mapping column codes to percentage values

        Returns:
            bool: True if valid
        """
        total = sum(row_data.values())
        expected = 100.0

        if abs(total - expected) > config.PERCENTAGE_TOLERANCE:
            self.logger.warning(f"Percentage total {total}% differs from expected {expected}% by more than {config.PERCENTAGE_TOLERANCE}%")
            return False

        return True

    def parse(self, chart_data: Dict[str, Any]) -> List[Dict]:
        """
        Parse scraped chart data into structured records.

        Args:
            chart_data: Raw chart data with 'labels' and 'datasets' keys

        Returns:
            List of parsed records, each with 'date' and column values
        """
        self.logger.info("=" * 60)
        self.logger.info("STARTING DATA PARSING")
        self.logger.info("=" * 60)

        if not chart_data:
            self.logger.error("No chart data to parse")
            return []

        labels = chart_data.get('labels', [])
        datasets = chart_data.get('datasets', [])

        if not labels or not datasets:
            self.logger.error("Chart data missing labels or datasets")
            return []

        self.logger.info(f"Parsing {len(labels)} date labels and {len(datasets)} datasets")

        # Parse date labels
        dates = []
        for label in labels:
            date = self.parse_date_label(label)
            if date:
                dates.append(date)
            else:
                self.logger.warning(f"Failed to parse date: {label}")
                dates.append(None)

        self.logger.info(f"Successfully parsed {sum(1 for d in dates if d)} dates")

        # Match datasets to columns
        column_data = {}
        for dataset in datasets:
            column = self.match_dataset_to_column(dataset)
            if column:
                column_data[column['code']] = {
                    'column': column,
                    'data': dataset.get('data', [])
                }
            else:
                self.logger.warning(f"Skipping unmatched dataset: {dataset.get('label', 'Unknown')}")

        self.logger.info(f"Matched {len(column_data)} datasets to columns")

        # Check we have all expected columns
        expected_codes = [col['code'] for col in config.OUTPUT_COLUMNS]
        matched_codes = list(column_data.keys())

        missing = set(expected_codes) - set(matched_codes)
        if missing:
            self.logger.warning(f"Missing columns: {missing}")

        # Build parsed records
        parsed_records = []
        for i, date in enumerate(dates):
            if date is None:
                self.logger.warning(f"Skipping row {i} due to invalid date")
                continue

            record = {
                'date': date,
                'date_str': date.strftime('%Y-%m-%d')
            }

            row_values = {}
            for code in expected_codes:
                if code in column_data:
                    data_list = column_data[code]['data']
                    if i < len(data_list):
                        value = data_list[i]
                        record[code] = value
                        row_values[code] = value
                    else:
                        self.logger.warning(f"Missing data for {code} at index {i}")
                        record[code] = None
                else:
                    record[code] = None

            # Validate percentages for this row
            valid_values = {k: v for k, v in row_values.items() if v is not None}
            if valid_values:
                self.validate_percentages(valid_values)

            parsed_records.append(record)

        # Sort by date
        parsed_records.sort(key=lambda x: x['date'])

        self.logger.info(f"Parsed {len(parsed_records)} records")

        # Validate minimum data points
        if len(parsed_records) < config.MIN_DATA_POINTS:
            self.logger.warning(f"Only {len(parsed_records)} records parsed, expected at least {config.MIN_DATA_POINTS}")

        # Log summary
        if parsed_records:
            first_date = parsed_records[0]['date_str']
            last_date = parsed_records[-1]['date_str']
            self.logger.info(f"Date range: {first_date} to {last_date}")

        self.logger.info("=" * 60)
        self.logger.info("PARSING COMPLETED")
        self.logger.info("=" * 60)

        return parsed_records


# =============================================================================
# MAIN EXECUTION (for standalone testing)
# =============================================================================

if __name__ == '__main__':
    import json

    # Test with sample data from previous scrape
    sample_data = {
        "labels": ["20•Jan", "21•Jan", "22•Jan", "23•Jan", "26•Jan", "27•Jan", "28•Jan", "29•Jan", "30•Jan", "02•Fev"],
        "datasets": [
            {"label": "Ruim / Pessimo (40%)", "data": [38, 38, 38, 39, 39, 39, 40, 40, 41, 40], "borderColor": "#e33e3e"},
            {"label": "Regular (26%)", "data": [27, 27, 28, 27, 28, 28, 27, 28, 27, 26], "borderColor": "#c0c0c0"},
            {"label": "Otimo / Bom (32%)", "data": [33, 33, 32, 31, 30, 30, 31, 31, 31, 32], "borderColor": "#00a862"}
        ]
    }

    parser = LulometerParser()
    records = parser.parse(sample_data)

    print("\nParsed Records:")
    for record in records:
        print(f"  {record['date_str']}: Ruim={record.get('LULOMETER.RUIMPESSIMO.B')}, Regular={record.get('LULOMETER.REGULAR.B')}, Bom={record.get('LULOMETER.OTIMOBOM.B')}")
