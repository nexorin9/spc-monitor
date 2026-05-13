"""中文翻译 - 简体中文"""

MESSAGES = {
    # CLI 主框架
    "cli_title": "单病种SPC实时监控仪表盘 - CLI工具",
    "cli_description": "用于监控医院单病种质量指标（平均住院日、均次费用、死亡率等），基于统计过程控制(SPC)方法论，及时发现系统性异常。",

    # 通用
    "loading": "加载中...",
    "processing": "处理中...",
    "success": "成功",
    "error": "错误",
    "warning": "警告",
    "info": "提示",
    "page_info": "第 {page}/{total_pages} 页，共 {total_count} 条记录（显示 {start}-{end} 条）",

    # import-data 命令
    "import_data_title": "数据导入中...",
    "import_data_success": "成功",
    "import_data_error": "错误：无法读取数据文件 - {error}",
    "import_data_no_data": "警告：未解析到任何数据",
    "import_data_threshold_using_example": "阈值配置：使用示例配置 {config}",
    "import_data_threshold_loaded": "已加载阈值配置：{config}",
    "import_data_threshold_failed": "无法加载阈值配置，将仅使用SPC告警规则",
    "import_data_processing": "处理病种指标...",
    "import_data_result_title": "导入结果汇总",
    "import_data_item": "项目",
    "import_data_value": "数值",
    "import_data_disease_metric": "成功导入病种-指标组合",
    "import_data_spc_alerts": "SPC告警数",
    "import_data_threshold_alerts": "阈值告警数",
    "import_data_total_alerts": "告警总数",
    "import_data_baseline_mode": "基线模式",
    "import_data_baseline_auto": "自动计算",
    "import_data_baseline_custom": "自定义基线",

    # list-diseases 命令
    "list_diseases_title": "病种列表",
    "list_diseases_no_data": "暂无已导入的数据",
    "list_diseases_code": "病种代码",
    "list_diseases_name": "病种名称",
    "list_diseases_metric_count": "指标数量",
    "list_diseases_latest_date": "最新数据日期",

    # alerts 命令
    "alerts_title": "告警记录",
    "alerts_no_records": "未找到告警记录",
    "alerts_date": "日期",
    "alerts_disease": "病种",
    "alerts_metric": "指标",
    "alerts_type": "类型",
    "alerts_severity": "严重程度",
    "alerts_message": "消息",

    # summary 命令
    "summary_title": "病种指标汇总",
    "summary_no_data": "暂无汇总数据，请先导入数据",
    "summary_disease_code": "病种代码",
    "summary_metric": "指标",
    "summary_current_value": "当前值",
    "summary_change": "环比变化",
    "summary_change_up": "↑",
    "summary_change_down": "↓",
    "summary_change_flat": "-",
    "summary_trend": "趋势",
    "summary_critical": "严重",
    "summary_warning": "警告",
    "summary_info": "提示",
    "summary_alerts": "告警统计",

    # recalculate 命令
    "recalculate_title": "重新计算中...",
    "recalculate_processing": "重新计算SPC...",
    "recalculate_complete": "重新计算完成，共 {count} 条告警（含阈值告警 {threshold_count} 条）",

    # export-report 命令
    "export_no_records": "没有告警记录可导出",
    "export_success": "已导出 {count} 条告警到 {file}",
    "export_json_not_impl": "JSON格式暂未实现",

    # dashboard 命令
    "dashboard_generating": "正在生成仪表盘...",
    "dashboard_no_data": "暂无数据，请先导入数据",
    "dashboard_generated": "仪表盘已生成：{path}",
    "dashboard_pdf_exporting": "正在导出PDF...",
    "dashboard_pdf_success": "PDF已导出：{path}",
    "dashboard_pdf_failed": "PDF导出失败：{error}",
    "dashboard_pdf_hint": "提示：请确保已安装playwright：pip install playwright && playwright install",
    "dashboard_opening": "正在打开浏览器...",
    "dashboard_output_hint": "仪表盘路径：{path}",

    # period-compare 命令
    "period_compare_title": "多周期对比分析...",
    "period_compare_generated": "对比仪表盘已生成：{path}",

    # set-threshold 命令
    "set_threshold_example": "自定义阈值设置示例",
    "set_threshold_disease": "病种代码：",
    "set_threshold_metric": "指标名称：",
    "set_threshold_critical": "关键阈值：",
    "set_threshold_warning": "警告阈值：",
    "set_threshold_hint": "提示：当前版本仅支持通过配置文件设置阈值。",
    "set_threshold_config_hint": "请编辑 config/alert_thresholds.yaml 添加以下配置：",
    "set_threshold_reference": "参考配置文件：{config}",

    # 指标名称
    "metric_avg_length_of_stay": "平均住院日",
    "metric_pre_op_los": "术前平均住院日",
    "metric_avg_cost": "均次费用",
    "metric_mortality_rate": "死亡率",

    # 告警类型
    "alert_rule_1": "规则1：超出控制限",
    "alert_rule_2": "规则2：连续9点同侧",
    "alert_rule_3": "规则3：连续6点趋势",
    "alert_rule_4": "规则4：连续14点交替",
    "alert_rule_5": "规则5：A区外2点",
    "alert_rule_6": "规则6：B区外3点",
    "alert_rule_7": "规则7：连续15点C区内",
    "alert_rule_8": "规则8：连续8点C区外",

    # 严重程度
    "severity_critical": "严重",
    "severity_warning": "警告",
    "severity_info": "提示",

    # HTML 仪表盘
    "dashboard_html_title": "单病种SPC监控仪表盘",
    "dashboard_html_disease_select": "选择病种",
    "dashboard_html_metric_select": "选择指标",
    "dashboard_html_alerts_title": "告警列表",
    "dashboard_html_trend_title": "趋势分析",
    "dashboard_html_no_alerts": "暂无告警",
    "dashboard_html_ucl": "UCL（上限）",
    "dashboard_html_cl": "CL（中心线）",
    "dashboard_html_lcl": "LCL（下限）",
    "dashboard_html_value": "数值",
    "dashboard_html_date": "日期",
    "dashboard_html_language": "语言",
}
