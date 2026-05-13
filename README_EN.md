# Single-Disease SPC Real-Time Monitoring Dashboard

Real-time monitoring of single-disease quality indicators (average length of stay, per-visit cost, mortality rate, etc.) using Statistical Process Control (SPC) charts, with instant alerts when control limits are breached — detecting systemic decline weeks ahead of monthly reports.

## Core Features

- **SPC Control Chart**: X̄-R control chart with automatic calculation of mean, upper control limit (UCL), lower control limit (LCL), and center line (CL)
- **Western Electric Rules Alerts**: Automatic detection of 8 SPC anomaly patterns
- **Multi-Disease Support**: AMI, CHF, Stroke, COPD, Diabetes, Pneumonia, and more
- **Multi-Metric Monitoring**: Average length of stay, pre-op length of stay, per-visit cost, mortality rate
- **CLI Tool**: Full-featured command-line interface for data import, alert queries, and report export
- **HTML Dashboard**: ECharts-based interactive visualization dashboard

## Tech Stack

- Python 3.10+
- Click + Rich (CLI framework)
- Pandas + Scipy (SPC calculations)
- Jinja2 (HTML templating)
- ECharts 5.x (visualization)

## Directory Structure

```
spc-monitor/
├── src/
│   ├── models.py        # Data models
│   ├── data_loader.py   # CSV data importer
│   ├── spc_engine.py    # SPC calculation engine
│   ├── alert_store.py   # Alert history storage
│   ├── dashboard.py     # HTML dashboard generator
│   └── cli.py           # CLI main program
├── templates/
│   └── spc_chart.html   # ECharts control chart template
├── data/
│   └── sample_data.csv  # Sample dataset
├── .gitignore
├── requirements.txt
└── README.md
```

## Quick Start

### Installation

```bash
# Install the project and dependencies
pip install -e .

# Or install only runtime dependencies
pip install rich click pandas scipy jinja2
```

### Data Import

```bash
# Import sample data
spc-monitor import-data data/sample_data.csv

# Import Excel multi-sheet data
spc-monitor import-data data/sample_data.xlsx --sheet "AMI"

# Use custom baseline
spc-monitor import-data data/sample_data.csv --use-custom-baseline
```

**Expected output example:**
```
┌─────────────────────┬────────┐
│ Item                │ Value  │
├─────────────────────┼────────┤
│ Disease-Metric combos imported │ 24     │
│ SPC alerts          │ 5      │
│ Threshold alerts    │ 0      │
│ Total alerts        │ 5      │
│ Baseline mode       │ Auto   │
└─────────────────────┴────────┘
```

### Query Alerts

```bash
# View all alerts
spc-monitor alerts

# Filter by disease
spc-monitor alerts --disease AMI

# Filter by severity
spc-monitor alerts --severity critical

# Filter by date range
spc-monitor alerts --start-date 2026-01 --end-date 2026-03

# Paginated query
spc-monitor alerts --page 2 --limit 10
```

**Expected output example:**
```
Page 1/3, 45 records total (showing 1-20)
┌──────────┬────────┬────────────┬──────────┬────────────┬────────────────────────────────────┐
│ Date     │ Disease│ Metric     │ Type     │ Severity   │ Message                           │
├──────────┼────────┼────────────┼──────────┼────────────┼────────────────────────────────────┤
│ 2026-03  │ AMI    │ avg_cost   │ WE-Rule-1 │ critical   │ Data point exceeds control limit │
│ 2026-04  │ CHF    │ mortality_ │ WE-Rule-2 │ warning    │ 9 consecutive points on same side │
└──────────┴────────┴────────────┴──────────┴────────────┴────────────────────────────────────┘
```

### List Diseases

```bash
# View all diseases
spc-monitor list-diseases

# Filter by metric
spc-monitor list-diseases --metric avg_length_of_stay
```

### Summary Statistics

```bash
spc-monitor summary
```

### Recalculate

```bash
# Re-import and recalculate (clears old alerts)
spc-monitor recalculate data/sample_data.csv
```

### Export Reports

```bash
# Export alerts to CSV
spc-monitor export-report alerts_2026.csv --format csv

# Export to JSON (not yet implemented)
spc-monitor export-report alerts_2026.json --format json
```

### Generate Dashboard

```bash
# Generate HTML dashboard and open in browser
spc-monitor dashboard

# Generate to specified path without opening
spc-monitor dashboard --output my_dashboard.html --no-open

# Generate dashboard and export PDF
spc-monitor dashboard --export-pdf report.pdf
```

## Dashboard Preview

```
┌─────────────────────────────────────────────────────────────────────────┐
│              Single-Disease SPC Real-Time Monitoring Dashboard           │
├─────────────────────────────────────────────────────────────────────────┤
│  [AMI] [CHF] [Stroke] [COPD] [Diabetes] [Pneumonia]   ▼ Metric Selection│
├─────────────────────────────────────────────────────────────────────────┤
│                                                                         │
│    12.5 ┤                           ─ ─ ─ ─ UCL                        │
│        ┤                      ●                                          │
│    11.0 ┤            ──●───                        ──── CL              │
│        ┤     ────●───                                                 │
│     9.5 ┤                  ────                                         │
│        ┤                         ─ ─ ─ LCL                              │
│     8.0 ┼────────────────────────────────────────────────────────────  │
│        │  06  07  08  09  10  11  12  01  02  03  04  05               │
│                                                                         │
├─────────────────────────────────────────────────────────────────────────┤
│  ⚠️ Alert List                                          🔔 5 Alerts      │
├─────────────────────────────────────────────────────────────────────────┤
│  [CRITICAL] AMI avg_cost  2026-03 Above UCL (12500 > 11800)            │
│  [WARNING]   CHF mortality 2026-04 9 consecutive points above CL      │
│  [INFO]      Stroke pre_op  2026-05 15 consecutive points in C zone   │
└─────────────────────────────────────────────────────────────────────────┘
```

### Custom Threshold Settings

```bash
# View threshold configuration examples
spc-monitor set-threshold --disease AMI --metric avg_cost --critical 15000 --warning 13000
```

## FAQ

**Q: What to do if "No data imported yet" is displayed?**
A: Run `spc-monitor import-data data/sample_data.csv` first.

**Q: How to add new disease data?**
A: Prepare a CSV file in the sample_data.csv format with fields: date, disease_code, disease_name, avg_length_of_stay, pre_op_los, avg_cost, mortality_rate.

**Q: What's the difference between SPC alerts and threshold alerts?**
A: SPC alerts are automatically calculated based on Western Electric Rules; threshold alerts require configuring `config/alert_thresholds.yaml`.

**Q: How does the dashboard look on mobile?**
A: The dashboard uses responsive design and supports viewing on iPad/phone, but desktop is recommended for data analysis.

**Q: How to handle large datasets (>10000 records)?**
A: Use `--limit` for paginated alert queries; the SPC engine is vectorized for good performance.

**Q: What if PDF export fails?**
A: Ensure playwright is installed: `pip install playwright && playwright install`

**Q: How to use custom baseline?**
A: Your CSV must include ucl, lcl, cl columns, and run with `--use-custom-baseline`.

**Q: How to use in CI/CD pipelines?**
A: Use `--no-open` to generate the dashboard, with `--export-pdf` for automated archiving.

## SPC Algorithm Documentation

### X̄-R Control Chart Formulas

**Basic Statistics:**
- **X̄ (Grand Mean)**: Arithmetic mean of all subgroup means
  ```
  X̄ = ΣX̄ᵢ / k  (k = number of subgroups)
  ```
- **R̄ (Average Range)**: Arithmetic mean of all subgroup ranges
  ```
  R̄ = ΣRᵢ / k  (Rᵢ = max(Xᵢ) - min(Xᵢ))
  ```

**Control Limit Calculation:**
- **UCL**: UCL = CL + A2 × R̄
- **LCL**: LCL = CL - A2 × R̄
- **CL**: CL = X̄

**Standard Deviation Estimate:**
```
σ = R̄ / d₂
```

Where d₂ is a coefficient based on subgroup size n (see table below).

### A2 Coefficient Table (subgroup size n → A2)

| n | A2   | d₂   | D3  | D4   |
|---|------|------|-----|------|
| 2 | 0.577| 1.128| 0   | 3.267|
| 3 | 0.404| 1.693| 0   | 2.574|
| 4 | 0.273| 2.059| 0   | 2.282|
| 5 | 0.223| 2.326| 0   | 2.114|
| 6 | 0.177| 2.534| 0   | 2.004|
| 7 | 0.153| 2.704| 0   | 1.924|
| 8 | 0.134| 2.847| 0   | 1.864|
| 9 | 0.119| 2.970| 0   | 1.816|
| 10| 0.106| 3.078| 0   | 1.777|

### Western Electric Rules (8 Alert Rules)

| Rule | Description | Severity | Condition |
|------|------------|----------|-----------|
| 1 | 1 point outside UCL or LCL | critical | value > UCL or value < LCL |
| 2 | 9 consecutive points on same side of CL | warning | all > CL or all < CL |
| 3 | 6 consecutive points increasing or decreasing | warning | monotonic increase/decrease |
| 4 | 14 consecutive points alternating up/down | warning | alternating around CL |
| 5 | 1 of 2 consecutive points outside A zone | warning | 1 of 2 points beyond 3σ |
| 6 | 3 of 4 consecutive points outside B zone | warning | 3 of 4 points beyond 2σ |
| 7 | 15 consecutive points in C zone | info | all 15 points within 1σ (over-adjustment) |
| 8 | 8 consecutive points outside C zone | info | all 8 points beyond 1σ |

**σ Zone Division:**
- Zone A (3σ): Beyond CL ± 3σ
- Zone B (2σ): Between CL ± 2σ and CL ± 3σ
- Zone C (1σ): Between CL ± 1σ and CL ± 2σ

### Control Chart Type Selection

Choose the appropriate chart based on metric type:

| Chart Type | Use Case | Metric Examples | Data Requirements |
|-----------|---------|-----------------|------------------|
| **X̄-R Chart** | Continuous data | Avg length of stay, per-visit cost | Continuous data, can be grouped |
| **p-chart** | Proportion data (rate/percentage) | Mortality rate, complication rate | Sample size n required per time point |
| **c-chart** | Count data (event counts) | Surgical adverse events, readmission counts | Events follow Poisson distribution |

**Usage Examples:**

```bash
# Use X̄-R chart (default, for continuous metrics)
spc-monitor import-data data/sample_data.csv --chart-type xbar_r

# Use p-chart (for proportion metrics like mortality)
# Requires --sample-size to specify sample size per time point
spc-monitor import-data data/sample_data.csv --chart-type p_chart --sample-size 500

# Use c-chart (for count metrics like complication counts)
spc-monitor import-data data/sample_data.csv --chart-type c_chart
```

**p-chart Formulas:**
- p̄ (Average proportion): Mean of all time-point proportions
- UCL = p̄ + 3 × √(p̄ × (1 - p̄) / n)
- LCL = max(0, p̄ - 3 × √(p̄ × (1 - p̄) / n))
- CL = p̄

**c-chart Formulas:**
- c̄ (Average count): Mean of all time-point counts
- UCL = c̄ + 3 × √c̄
- LCL = max(0, c̄ - 3 × √c̄)
- CL = c̄

---

## Technical Architecture

### System Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                         CLI Interaction Layer                  │
│  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐ │
│  │import-   │ │ list-    │ │ alerts   │ │summary   │ │dashboard │ │
│  │data      │ │diseases  │ │          │ │          │ │          │ │
│  └────┬─────┘ └────┬─────┘ └────┬─────┘ └────┬─────┘ └────┬─────┘ │
└───────┼────────────┼───────────┼───────────┼───────────┼────────┘
        │            │           │           │           │
┌───────┴────────────┴───────────┴───────────┴───────────┴────────┐
│                        Business Logic Layer                    │
│  ┌─────────────────┐  ┌─────────────────┐  ┌─────────────────┐   │
│  │  CSVDataLoader  │  │   SPCEngine     │  │  AlertEngine    │   │
│  │  Data Import    │  │  SPC Calc/Vec  │  │  Alert Detection│   │
│  └────────┬────────┘  └────────┬────────┘  └────────┬────────┘   │
└───────────┼───────────────────┼──────────────────┼────────────┘
            │                   │                  │
┌───────────┴───────────────────┴──────────────────┴────────────┐
│                           Data Layer                           │
│  ┌─────────────────┐  ┌─────────────────┐  ┌─────────────────┐   │
│  │ MetricPoint     │  │  SPCResult      │  │  AlertStore     │   │
│  │ Disease-Metric  │  │  SPC Result     │  │  SQLite Storage │   │
│  └─────────────────┘  └─────────────────┘  └─────────────────┘   │
└─────────────────────────────────────────────────────────────────┘
            │                   │                  │
┌───────────┴───────────────────┴──────────────────┴────────────┐
│                       Visualization Layer                      │
│  ┌─────────────────────────────────────────────────────────┐   │
│  │            DashboardGenerator + ECharts                  │   │
│  │                 HTML Dashboard Generation               │   │
│  └─────────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────────┘
```

### Core Module Reference

| Module | File | Responsibility |
|--------|------|----------------|
| models | `src/models.py` | Data model definitions (MetricPoint, SPCResult, AlertRecord, etc.) |
| data_loader | `src/data_loader.py` | CSV/Excel import, field mapping, data validation |
| spc_engine | `src/spc_engine.py` | X̄-R control chart calculation, Western Electric Rules detection |
| alert_store | `src/alert_store.py` | SQLite alert storage, pagination, CSV export |
| dashboard | `src/dashboard.py` | HTML dashboard generation, ECharts rendering |
| cli | `src/cli.py` | Click CLI framework, subcommand implementations |

### Data Flow

```
CSV/Excel file
    ↓
CSVDataLoader.load_from_csv() / load_from_excel()
    ↓
List[DiseaseMetricSeries]
    ↓
SPCEngine.calculate_xbar_r_chart_vectorized()
    ↓
SPCResult (xbar, rbar, ucl, lcl, cl)
    ↓
SPCEngine.check_western_electric_rules_vectorized()
    ↓
List[AlertRecord]
    ↓
AlertStore.save_alert()
    ↓
SQLite database / HTML dashboard / Rich CLI output
```

---

## Extension Guide

### Adding New Metric Types

1. **Modify data model** (`src/models.py`):
```python
class MetricPoint(BaseModel):
    date: str
    value: float
    # Optional: add custom fields
    custom_field: Optional[str] = None
```

2. **Update data loader** (`src/data_loader.py`):
```python
# Add new field support in load_from_csv()
ALLOWED_METRICS = [
    'avg_length_of_stay',
    'pre_op_los',
    'avg_cost',
    'mortality_rate',
    'your_new_metric'  # Add new metric here
]
```

3. **Update CLI commands** (`src/cli.py`):
```python
@click.option('--metric', help='Metric name', type=click.Choice(ALLOWED_METRICS))
```

### Supporting Other Control Chart Types

To support p-chart (proportion metrics) or c-chart (count metrics), add to `spc_engine.py`:

```python
def calculate_p_chart(self, data_points: List[MetricPoint], n: int) -> SPCResult:
    """p-chart for proportion metrics (e.g., mortality rate)"""
    # Implement p-chart calculation logic
    pass

def calculate_c_chart(self, data_points: List[MetricPoint]) -> SPCResult:
    """c-chart for count metrics (e.g., complication counts)"""
    # Implement c-chart calculation logic
    pass
```

### Adding New Data Sources

Implement a new data loader class:

```python
class JSONDataLoader:
    """JSON format data importer"""
    def load_from_json(self, filepath: str) -> List[DiseaseMetricSeries]:
        # Implement JSON parsing logic
        pass
```

---

## Configuration File Formats

### alert_thresholds.yaml (Custom Alert Thresholds)

```yaml
# Disease-level threshold configuration
disease_thresholds:
  AMI:
    avg_cost:
      critical: 15000
      warning: 13000
    mortality_rate:
      critical: 0.08
      warning: 0.05
  CHF:
    avg_cost:
      critical: 12000
      warning: 10000

# Global thresholds (used when disease is not configured)
global_thresholds:
  avg_length_of_stay:
    critical: 15
    warning: 12
  pre_op_los:
    critical: 5
    warning: 3
```

### webhook.yaml (Alert Notification Configuration)

```yaml
webhook:
  enabled: true
  url: "https://oapi.dingtalk.com/robot/send?access_token=xxx"
  type: "dingtalk"  # Supported: dingtalk, wecom, feishu

  # Message template
  template: |
    【SPC Alert】{disease_code} - {metric_name}
    Alert Type: {alert_type}
    Severity: {severity}
    Message: {message}
    Time: {date}
```

### Data File Format

**CSV Format Requirements:**

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| date | string | Yes | Date in YYYY-MM or YYYY-MM-DD format |
| disease_code | string | Yes | Disease code (e.g., AMI, CHF) |
| disease_name | string | Yes | Disease name (e.g., Acute Myocardial Infarction) |
| avg_length_of_stay | float | No | Average length of stay |
| pre_op_los | float | No | Pre-op length of stay |
| avg_cost | float | No | Per-visit cost |
| mortality_rate | float | No | Mortality rate |
| ucl | float | No | Custom upper limit (use with --use-custom-baseline) |
| lcl | float | No | Custom lower limit (use with --use-custom-baseline) |
| cl | float | No | Custom center line (use with --use-custom-baseline) |

**Excel Multi-Sheet Format:**

- Each sheet corresponds to one disease
- Sheet names should use disease codes (e.g., "AMI", "CHF")
- Column headers are the same as CSV format

---

## Use Cases

- **Quality Control Office**: Real-time monitoring of single-disease quality indicators, early detection of systemic decline
- **Medical Affairs Department**: Tracking key disease treatment outcomes, supporting clinical pathway optimization
- **Medical Insurance Office**: Monitoring per-visit cost anomalies, supporting DRG/DIP payment reform
- **Hospital Leadership**: Grasping hospital-wide disease quality trends, supporting management decisions

## License

MIT License
