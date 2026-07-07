# DeepSeek Usage Tracker

Visualize DeepSeek API token usage per API key from the platform's monthly CSV export.

## Install

```bash
pip install -e .
```

## Usage

```bash
# Auto-detect current month's CSV in ~/Downloads
deepseek-usage

# Specify a file
deepseek-usage /path/to/amount-2026-7.csv

# Custom output path
deepseek-usage amount.csv -o report.png
```

Output: PNG infographic (4-panel chart) + console summary with cost per key, request count, and avg cost/request.
