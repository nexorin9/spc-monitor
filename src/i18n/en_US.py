"""English translations - US English"""

MESSAGES = {
    # CLI Main Framework
    "cli_title": "Single Disease SPC Real-time Monitoring Dashboard - CLI Tool",
    "cli_description": "Monitor hospital single-disease quality metrics (avg length of stay, avg cost, mortality rate, etc.) using Statistical Process Control (SPC) methodology to detect systemic anomalies early.",

    # General
    "loading": "Loading...",
    "processing": "Processing...",
    "success": "Success",
    "error": "Error",
    "warning": "Warning",
    "info": "Info",
    "page_info": "Page {page}/{total_pages}, {total_count} records total (showing {start}-{end})",

    # import-data command
    "import_data_title": "Importing data...",
    "import_data_success": "Success",
    "import_data_error": "Error: Cannot read data file - {error}",
    "import_data_no_data": "Warning: No data parsed",
    "import_data_threshold_using_example": "Threshold config: Using example config {config}",
    "import_data_threshold_loaded": "Threshold config loaded: {config}",
    "import_data_threshold_failed": "Cannot load threshold config, using SPC alert rules only",
    "import_data_processing": "Processing disease metrics...",
    "import_data_result_title": "Import Results Summary",
    "import_data_item": "Item",
    "import_data_value": "Value",
    "import_data_disease_metric": "Disease-Metric Combinations",
    "import_data_spc_alerts": "SPC Alerts",
    "import_data_threshold_alerts": "Threshold Alerts",
    "import_data_total_alerts": "Total Alerts",
    "import_data_baseline_mode": "Baseline Mode",
    "import_data_baseline_auto": "Auto Calculate",
    "import_data_baseline_custom": "Custom Baseline",

    # list-diseases command
    "list_diseases_title": "Disease List",
    "list_diseases_no_data": "No imported data available",
    "list_diseases_code": "Disease Code",
    "list_diseases_name": "Disease Name",
    "list_diseases_metric_count": "Metric Count",
    "list_diseases_latest_date": "Latest Data Date",

    # alerts command
    "alerts_title": "Alert Records",
    "alerts_no_records": "No alert records found",
    "alerts_date": "Date",
    "alerts_disease": "Disease",
    "alerts_metric": "Metric",
    "alerts_type": "Type",
    "alerts_severity": "Severity",
    "alerts_message": "Message",

    # summary command
    "summary_title": "Disease Metric Summary",
    "summary_no_data": "No summary data available, please import data first",
    "summary_disease_code": "Disease Code",
    "summary_metric": "Metric",
    "summary_current_value": "Current",
    "summary_change": "MoM Change",
    "summary_change_up": "↑",
    "summary_change_down": "↓",
    "summary_change_flat": "-",
    "summary_trend": "Trend",
    "summary_critical": "Critical",
    "summary_warning": "Warning",
    "summary_info": "Info",
    "summary_alerts": "Alert Stats",

    # recalculate command
    "recalculate_title": "Recalculating...",
    "recalculate_processing": "Recalculating SPC...",
    "recalculate_complete": "Recalculation complete, {count} alerts total (including {threshold_count} threshold alerts)",

    # export-report command
    "export_no_records": "No alert records to export",
    "export_success": "Exported {count} alerts to {file}",
    "export_json_not_impl": "JSON format not yet implemented",

    # dashboard command
    "dashboard_generating": "Generating dashboard...",
    "dashboard_no_data": "No data available, please import data first",
    "dashboard_generated": "Dashboard generated: {path}",
    "dashboard_pdf_exporting": "Exporting PDF...",
    "dashboard_pdf_success": "PDF exported: {path}",
    "dashboard_pdf_failed": "PDF export failed: {error}",
    "dashboard_pdf_hint": "Hint: Ensure playwright is installed: pip install playwright && playwright install",
    "dashboard_opening": "Opening browser...",
    "dashboard_output_hint": "Dashboard path: {path}",

    # period-compare command
    "period_compare_title": "Period Comparison Analysis...",
    "period_compare_generated": "Comparison dashboard generated: {path}",

    # set-threshold command
    "set_threshold_example": "Custom Threshold Setting Example",
    "set_threshold_disease": "Disease Code:",
    "set_threshold_metric": "Metric Name:",
    "set_threshold_critical": "Critical Threshold:",
    "set_threshold_warning": "Warning Threshold:",
    "set_threshold_hint": "Hint: Current version only supports threshold configuration via config file.",
    "set_threshold_config_hint": "Edit config/alert_thresholds.yaml and add the following configuration:",
    "set_threshold_reference": "Reference config file: {config}",

    # Metric names
    "metric_avg_length_of_stay": "Avg Length of Stay",
    "metric_pre_op_los": "Pre-op LOS",
    "metric_avg_cost": "Avg Cost",
    "metric_mortality_rate": "Mortality Rate",

    # Alert types
    "alert_rule_1": "Rule 1: Out of Control Limits",
    "alert_rule_2": "Rule 2: 9 Consecutive Points Same Side",
    "alert_rule_3": "Rule 3: 6 Consecutive Points Trend",
    "alert_rule_4": "Rule 4: 14 Consecutive Points Alternating",
    "alert_rule_5": "Rule 5: 2 of 3 Points in Zone A",
    "alert_rule_6": "Rule 6: 4 of 5 Points in Zone B",
    "alert_rule_7": "Rule 7: 15 Consecutive Points in Zone C",
    "alert_rule_8": "Rule 8: 8 Consecutive Points Outside Zone C",

    # Severity
    "severity_critical": "Critical",
    "severity_warning": "Warning",
    "severity_info": "Info",

    # HTML Dashboard
    "dashboard_html_title": "Single Disease SPC Monitoring Dashboard",
    "dashboard_html_disease_select": "Select Disease",
    "dashboard_html_metric_select": "Select Metric",
    "dashboard_html_alerts_title": "Alert List",
    "dashboard_html_trend_title": "Trend Analysis",
    "dashboard_html_no_alerts": "No Alerts",
    "dashboard_html_ucl": "UCL (Upper Control Limit)",
    "dashboard_html_cl": "CL (Center Line)",
    "dashboard_html_lcl": "LCL (Lower Control Limit)",
    "dashboard_html_value": "Value",
    "dashboard_html_date": "Date",
    "dashboard_html_language": "Language",
}
