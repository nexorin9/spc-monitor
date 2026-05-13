"""HTML仪表盘生成器"""
import json
import asyncio
from typing import List, Optional
from pathlib import Path
from jinja2 import Template
from .models import DiseaseMetricSeries, AlertRecord, SPCResult
from .spc_engine import SPCEngine
from .alert_store import AlertStore
from .i18n import get_messages, DEFAULT_LANGUAGE


# 英文HTML模板
HTML_TEMPLATE_EN = '''<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>SPC Control Chart - Single Disease Quality Monitoring</title>
    <script src="https://cdn.jsdelivr.net/npm/echarts@5.4.3/dist/echarts.min.js"></script>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body {
            font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;
            background: #1a1a2e;
            color: #eee;
            min-height: 100vh;
        }
        .header {
            background: #16213e;
            padding: 20px 30px;
            border-bottom: 1px solid #0f3460;
        }
        .header h1 { font-size: 24px; color: #00d9ff; }
        .header .subtitle { color: #888; font-size: 14px; margin-top: 5px; }
        .controls {
            padding: 15px 30px;
            background: #16213e;
            display: flex;
            gap: 15px;
            flex-wrap: wrap;
            align-items: center;
        }
        .control-group { display: flex; align-items: center; gap: 8px; }
        .control-group label { color: #888; font-size: 14px; }
        select {
            background: #0f3460;
            color: #fff;
            border: 1px solid #00d9ff;
            padding: 8px 12px;
            border-radius: 4px;
            min-width: 150px;
        }
        .main-content {
            display: flex;
            padding: 20px 30px;
            gap: 20px;
        }
        .chart-container {
            flex: 1;
            background: #16213e;
            border-radius: 8px;
            padding: 20px;
        }
        .chart-title {
            font-size: 16px;
            color: #00d9ff;
            margin-bottom: 15px;
            padding-bottom: 10px;
            border-bottom: 1px solid #0f3460;
        }
        #chart { width: 100%; height: 400px; }
        .sidebar { width: 350px; display: flex; flex-direction: column; gap: 20px; }
        .alert-panel {
            background: #16213e;
            border-radius: 8px;
            padding: 20px;
            max-height: 500px;
            overflow-y: auto;
        }
        .alert-panel-scroll {
            overflow-x: auto;
            -webkit-overflow-scrolling: touch;
        }
        .alert-title {
            font-size: 16px;
            color: #ff6b6b;
            margin-bottom: 15px;
            padding-bottom: 10px;
            border-bottom: 1px solid #0f3460;
        }
        .alert-item {
            background: #1a1a2e;
            border-radius: 6px;
            padding: 12px;
            margin-bottom: 10px;
            border-left: 3px solid;
            white-space: nowrap;
        }
        .alert-item.critical { border-left-color: #ff4757; }
        .alert-item.warning { border-left-color: #ffa502; }
        .alert-item.info { border-left-color: #2ed573; }
        .alert-date { font-size: 12px; color: #888; }
        .alert-message { font-size: 14px; margin-top: 5px; }
        .alert-type {
            font-size: 11px;
            color: #00d9ff;
            background: #0f3460;
            padding: 2px 6px;
            border-radius: 3px;
            display: inline-block;
            margin-top: 5px;
        }
        .no-data { text-align: center; color: #888; padding: 40px; }
        .stats-panel {
            background: #16213e;
            border-radius: 8px;
            padding: 20px;
        }
        .stats-title {
            font-size: 16px;
            color: #00d9ff;
            margin-bottom: 15px;
        }
        .stat-item {
            display: flex;
            justify-content: space-between;
            padding: 8px 0;
            border-bottom: 1px solid #0f3460;
        }
        .stat-label { color: #888; }
        .stat-value { color: #fff; font-weight: bold; }

        /* Responsive - Tablet (768px - 1024px) */
        @media (max-width: 1024px) {
            .main-content {
                flex-direction: column;
                padding: 15px 20px;
            }
            .sidebar {
                width: 100%;
                flex-direction: row;
                flex-wrap: wrap;
            }
            .sidebar > * {
                flex: 1 1 300px;
            }
            .alert-panel {
                max-height: 300px;
            }
        }

        /* Responsive - Mobile (< 768px) */
        @media (max-width: 768px) {
            .header {
                padding: 15px 20px;
            }
            .header h1 {
                font-size: 18px;
            }
            .header .subtitle {
                font-size: 12px;
            }
            .controls {
                padding: 10px 15px;
                gap: 10px;
            }
            .control-group {
                flex: 1 1 100%;
                justify-content: space-between;
            }
            .control-group label {
                font-size: 13px;
            }
            select {
                min-width: 0;
                flex: 1;
                max-width: 200px;
                padding: 6px 10px;
            }
            .main-content {
                padding: 10px 15px;
                gap: 15px;
            }
            .chart-container {
                padding: 15px;
            }
            #chart {
                height: 300px;
            }
            .sidebar {
                flex-direction: column;
                gap: 15px;
            }
            .stats-panel, .alert-panel {
                padding: 15px;
            }
            .stats-title, .alert-title {
                font-size: 14px;
            }
            .stat-item {
                padding: 6px 0;
            }
            .alert-item {
                padding: 10px;
                white-space: normal;
            }
        }

        /* Responsive - Small Mobile (< 480px) */
        @media (max-width: 480px) {
            .header {
                padding: 12px 15px;
            }
            .header h1 {
                font-size: 16px;
            }
            .controls {
                padding: 8px 12px;
            }
            select {
                font-size: 13px;
                padding: 5px 8px;
            }
            .main-content {
                padding: 8px 12px;
            }
            .chart-container {
                padding: 12px;
                border-radius: 6px;
            }
            #chart {
                height: 250px;
            }
            .chart-title {
                font-size: 14px;
                margin-bottom: 10px;
            }
            .sidebar > * {
                border-radius: 6px;
            }
            .stats-panel, .alert-panel {
                padding: 12px;
            }
            .alert-item {
                font-size: 13px;
            }
            .alert-message {
                font-size: 13px;
            }
        }
    </style>
</head>
<body>
    <div class="header">
        <h1>Single Disease SPC Monitoring Dashboard</h1>
        <div class="subtitle">Statistical Process Control - Real-time Anomaly Alert</div>
    </div>

    <div class="controls">
        <div class="control-group">
            <label>Disease:</label>
            <select id="disease-select" onchange="onDiseaseChange()">
                <option value="">-- Select Disease --</option>
                {{disease_options|safe}}
            </select>
        </div>
        <div class="control-group">
            <label>Metric:</label>
            <select id="metric-select" onchange="onMetricChange()">
                <option value="">-- Select Metric --</option>
            </select>
        </div>
        <div class="control-group">
            <label>Date Format:</label>
            <select id="date-format-select" onchange="onDateFormatChange()">
                <option value="yyyy-mm">YYYY-MM</option>
                <option value="yyyy年mm月">YYYY年MM月</option>
            </select>
        </div>
    </div>

    <div class="main-content">
        <div class="chart-container">
            <div class="chart-title">X̄-R Control Chart</div>
            <div id="chart">Please select disease and metric</div>
        </div>

        <div class="sidebar">
            <div class="stats-panel">
                <div class="stats-title">Control Chart Parameters</div>
                <div class="stat-item">
                    <span class="stat-label">Center Line (CL)</span>
                    <span class="stat-value" id="stat-cl">-</span>
                </div>
                <div class="stat-item">
                    <span class="stat-label">Upper Control Limit (UCL)</span>
                    <span class="stat-value" id="stat-ucl">-</span>
                </div>
                <div class="stat-item">
                    <span class="stat-label">Lower Control Limit (LCL)</span>
                    <span class="stat-value" id="stat-lcl">-</span>
                </div>
                <div class="stat-item">
                    <span class="stat-label">Mean (X̄)</span>
                    <span class="stat-value" id="stat-xbar">-</span>
                </div>
                <div class="stat-item">
                    <span class="stat-label">Avg Range (R̄)</span>
                    <span class="stat-value" id="stat-rbar">-</span>
                </div>
            </div>

            <div class="alert-panel">
                <div class="alert-title">Alert Records (<span id="alert-count">0</span>)</div>
                <div id="alerts-container" class="alert-panel-scroll">
                    <div class="no-data">No Alerts</div>
                </div>
            </div>
        </div>
    </div>

    <script src="https://cdn.jsdelivr.net/npm/echarts@5.4.3/dist/echarts.min.js"></script>
    <script>
        // All data (injected by Python)
        const allData = {{chart_data|safe}};

        const chart = echarts.init(document.getElementById('chart'));
        let currentDisease = '';
        let currentMetric = '';
        window.dateFormatCN = false;

        function onDiseaseChange() {
            currentDisease = document.getElementById('disease-select').value;
            updateMetricOptions();
            updateChart();
        }

        function onMetricChange() {
            currentMetric = document.getElementById('metric-select').value;
            updateChart();
        }

        function onDateFormatChange() {
            window.dateFormatCN = document.getElementById('date-format-select').value === 'yyyy年mm月';
            updateChart();
        }

        function updateMetricOptions() {
            const select = document.getElementById('metric-select');
            select.innerHTML = '<option value="">-- Select Metric --</option>';
            if (!currentDisease || !allData[currentDisease]) return;

            const metrics = Object.keys(allData[currentDisease]);
            metrics.forEach(m => {
                const opt = document.createElement('option');
                opt.value = m;
                opt.text = m;
                select.appendChild(opt);
            });
            if (metrics.length > 0) {
                currentMetric = metrics[0];
                select.value = currentMetric;
            }
        }

        function updateChart() {
            if (!currentDisease || !currentMetric || !allData[currentDisease] || !allData[currentDisease][currentMetric]) {
                return;
            }

            const d = allData[currentDisease][currentMetric];
            document.getElementById('stat-cl').textContent = d.cl.toFixed(2);
            document.getElementById('stat-ucl').textContent = d.ucl.toFixed(2);
            document.getElementById('stat-lcl').textContent = d.lcl.toFixed(2);
            document.getElementById('stat-xbar').textContent = d.xbar.toFixed(2);
            document.getElementById('stat-rbar').textContent = d.rbar.toFixed(2);

            // Render alerts
            const alerts = d.alerts || [];
            document.getElementById('alert-count').textContent = alerts.length;
            const alertsContainer = document.getElementById('alerts-container');
            if (alerts.length === 0) {
                alertsContainer.innerHTML = '<div class="no-data">No Alerts</div>';
            } else {
                let html = '';
                alerts.forEach(a => {
                    html += `<div class="alert-item ${a.severity}">
                        <div class="alert-date">${a.date}</div>
                        <div class="alert-message">${a.message}</div>
                        <span class="alert-type">${a.alert_type}</span>
                    </div>`;
                });
                alertsContainer.innerHTML = html;
            }

            // Render chart
            const option = {
                backgroundColor: 'transparent',
                tooltip: {
                    trigger: 'axis',
                    formatter: function(params) {
                        const idx = params[0].dataIndex;
                        var dateStr = d.dates[idx];
                        if (window.dateFormatCN) {
                            var parts = dateStr.split('-');
                            if (parts.length >= 2) {
                                dateStr = parts[0] + '年' + parts[1] + '月';
                            }
                        }
                        let html = dateStr + '<br/>';
                        params.forEach(p => {
                            html += p.marker + p.seriesName + ': ' + p.value + '<br/>';
                        });
                        const v = d.values[idx];
                        if (v > d.ucl || v < d.lcl) {
                            html += '<span style="color:#ff4757">⚠ Out of Control</span>';
                        }
                        return html;
                    }
                },
                legend: { data: ['Data Points', 'UCL', 'CL', 'LCL'], textStyle: { color: '#888' } },
                grid: { left: '50', right: '30', top: '40', bottom: '50' },
                xAxis: {
                    type: 'category',
                    data: d.dates,
                    axisLine: { lineStyle: { color: '#0f3460' } },
                    axisLabel: {
                        color: '#888',
                        formatter: function(value) {
                            // Support YYYY-MM and YYYY年MM月 formats
                            if (window.dateFormatCN) {
                                // Convert to Chinese format YYYY年MM月
                                var parts = value.split('-');
                                if (parts.length >= 2) {
                                    return parts[0] + '年' + parts[1] + '月';
                                }
                            }
                            return value;
                        }
                    }
                },
                yAxis: {
                    type: 'value',
                    name: d.metric_name,
                    nameTextStyle: { color: '#888' },
                    axisLine: { lineStyle: { color: '#0f3460' } },
                    axisLabel: { color: '#888' },
                    splitLine: { lineStyle: { color: '#1a1a2e' } }
                },
                series: [
                    {
                        name: 'Data Points',
                        type: 'line',
                        data: d.values,
                        lineStyle: { color: '#00d9ff', width: 2 },
                        itemStyle: { color: function(p) {
                            const v = p.value;
                            if (v > d.ucl || v < d.lcl) return '#ff4757';
                            return '#00d9ff';
                        }}
                    },
                    {
                        name: 'UCL', type: 'line',
                        data: Array(d.dates.length).fill(d.ucl),
                        lineStyle: { color: '#ff4757', type: 'dashed', width: 1 },
                        symbol: 'none'
                    },
                    {
                        name: 'CL', type: 'line',
                        data: Array(d.dates.length).fill(d.cl),
                        lineStyle: { color: '#2ed573', type: 'dashed', width: 1 },
                        symbol: 'none'
                    },
                    {
                        name: 'LCL', type: 'line',
                        data: Array(d.dates.length).fill(d.lcl),
                        lineStyle: { color: '#ffa502', type: 'dashed', width: 1 },
                        symbol: 'none'
                    }
                ]
            };
            chart.setOption(option);
        }

        window.addEventListener('resize', () => chart.resize());
    </script>
</body>
</html>
'''

# 中文HTML模板
HTML_TEMPLATE_ZH = '''<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>SPC控制图 - 单病种质量监控</title>
    <script src="https://cdn.jsdelivr.net/npm/echarts@5.4.3/dist/echarts.min.js"></script>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body {
            font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;
            background: #1a1a2e;
            color: #eee;
            min-height: 100vh;
        }
        .header {
            background: #16213e;
            padding: 20px 30px;
            border-bottom: 1px solid #0f3460;
        }
        .header h1 { font-size: 24px; color: #00d9ff; }
        .header .subtitle { color: #888; font-size: 14px; margin-top: 5px; }
        .controls {
            padding: 15px 30px;
            background: #16213e;
            display: flex;
            gap: 15px;
            flex-wrap: wrap;
            align-items: center;
        }
        .control-group { display: flex; align-items: center; gap: 8px; }
        .control-group label { color: #888; font-size: 14px; }
        select {
            background: #0f3460;
            color: #fff;
            border: 1px solid #00d9ff;
            padding: 8px 12px;
            border-radius: 4px;
            min-width: 150px;
        }
        .main-content {
            display: flex;
            padding: 20px 30px;
            gap: 20px;
        }
        .chart-container {
            flex: 1;
            background: #16213e;
            border-radius: 8px;
            padding: 20px;
        }
        .chart-title {
            font-size: 16px;
            color: #00d9ff;
            margin-bottom: 15px;
            padding-bottom: 10px;
            border-bottom: 1px solid #0f3460;
        }
        #chart { width: 100%; height: 400px; }
        .sidebar { width: 350px; display: flex; flex-direction: column; gap: 20px; }
        .alert-panel {
            background: #16213e;
            border-radius: 8px;
            padding: 20px;
            max-height: 500px;
            overflow-y: auto;
        }
        .alert-panel-scroll {
            overflow-x: auto;
            -webkit-overflow-scrolling: touch;
        }
        .alert-title {
            font-size: 16px;
            color: #ff6b6b;
            margin-bottom: 15px;
            padding-bottom: 10px;
            border-bottom: 1px solid #0f3460;
        }
        .alert-item {
            background: #1a1a2e;
            border-radius: 6px;
            padding: 12px;
            margin-bottom: 10px;
            border-left: 3px solid;
            white-space: nowrap;
        }
        .alert-item.critical { border-left-color: #ff4757; }
        .alert-item.warning { border-left-color: #ffa502; }
        .alert-item.info { border-left-color: #2ed573; }
        .alert-date { font-size: 12px; color: #888; }
        .alert-message { font-size: 14px; margin-top: 5px; }
        .alert-type {
            font-size: 11px;
            color: #00d9ff;
            background: #0f3460;
            padding: 2px 6px;
            border-radius: 3px;
            display: inline-block;
            margin-top: 5px;
        }
        .no-data { text-align: center; color: #888; padding: 40px; }
        .stats-panel {
            background: #16213e;
            border-radius: 8px;
            padding: 20px;
        }
        .stats-title {
            font-size: 16px;
            color: #00d9ff;
            margin-bottom: 15px;
        }
        .stat-item {
            display: flex;
            justify-content: space-between;
            padding: 8px 0;
            border-bottom: 1px solid #0f3460;
        }
        .stat-label { color: #888; }
        .stat-value { color: #fff; font-weight: bold; }

        /* 响应式布局 - 平板 (768px - 1024px) */
        @media (max-width: 1024px) {
            .main-content {
                flex-direction: column;
                padding: 15px 20px;
            }
            .sidebar {
                width: 100%;
                flex-direction: row;
                flex-wrap: wrap;
            }
            .sidebar > * {
                flex: 1 1 300px;
            }
            .alert-panel {
                max-height: 300px;
            }
        }

        /* 响应式布局 - 手机 (< 768px) */
        @media (max-width: 768px) {
            .header {
                padding: 15px 20px;
            }
            .header h1 {
                font-size: 18px;
            }
            .header .subtitle {
                font-size: 12px;
            }
            .controls {
                padding: 10px 15px;
                gap: 10px;
            }
            .control-group {
                flex: 1 1 100%;
                justify-content: space-between;
            }
            .control-group label {
                font-size: 13px;
            }
            select {
                min-width: 0;
                flex: 1;
                max-width: 200px;
                padding: 6px 10px;
            }
            .main-content {
                padding: 10px 15px;
                gap: 15px;
            }
            .chart-container {
                padding: 15px;
            }
            #chart {
                height: 300px;
            }
            .sidebar {
                flex-direction: column;
                gap: 15px;
            }
            .stats-panel, .alert-panel {
                padding: 15px;
            }
            .stats-title, .alert-title {
                font-size: 14px;
            }
            .stat-item {
                padding: 6px 0;
            }
            .alert-item {
                padding: 10px;
                white-space: normal;
            }
        }

        /* 响应式布局 - 小手机 (< 480px) */
        @media (max-width: 480px) {
            .header {
                padding: 12px 15px;
            }
            .header h1 {
                font-size: 16px;
            }
            .controls {
                padding: 8px 12px;
            }
            select {
                font-size: 13px;
                padding: 5px 8px;
            }
            .main-content {
                padding: 8px 12px;
            }
            .chart-container {
                padding: 12px;
                border-radius: 6px;
            }
            #chart {
                height: 250px;
            }
            .chart-title {
                font-size: 14px;
                margin-bottom: 10px;
            }
            .sidebar > * {
                border-radius: 6px;
            }
            .stats-panel, .alert-panel {
                padding: 12px;
            }
            .alert-item {
                font-size: 13px;
            }
            .alert-message {
                font-size: 13px;
            }
        }
    </style>
</head>
<body>
    <div class="header">
        <h1>单病种SPC实时监控仪表盘</h1>
        <div class="subtitle">统计过程控制 - 异常实时预警</div>
    </div>

    <div class="controls">
        <div class="control-group">
            <label>病种：</label>
            <select id="disease-select" onchange="onDiseaseChange()">
                <option value="">-- 选择病种 --</option>
                {{disease_options|safe}}
            </select>
        </div>
        <div class="control-group">
            <label>指标：</label>
            <select id="metric-select" onchange="onMetricChange()">
                <option value="">-- 选择指标 --</option>
            </select>
        </div>
        <div class="control-group">
            <label>日期格式：</label>
            <select id="date-format-select" onchange="onDateFormatChange()">
                <option value="yyyy-mm">YYYY-MM</option>
                <option value="yyyy年mm月">YYYY年MM月</option>
            </select>
        </div>
    </div>

    <div class="main-content">
        <div class="chart-container">
            <div class="chart-title">X̄-R 控制图</div>
            <div id="chart">请选择病种和指标</div>
        </div>

        <div class="sidebar">
            <div class="stats-panel">
                <div class="stats-title">控制图参数</div>
                <div class="stat-item">
                    <span class="stat-label">中心线 (CL)</span>
                    <span class="stat-value" id="stat-cl">-</span>
                </div>
                <div class="stat-item">
                    <span class="stat-label">上控制限 (UCL)</span>
                    <span class="stat-value" id="stat-ucl">-</span>
                </div>
                <div class="stat-item">
                    <span class="stat-label">下控制限 (LCL)</span>
                    <span class="stat-value" id="stat-lcl">-</span>
                </div>
                <div class="stat-item">
                    <span class="stat-label">均值 (X̄)</span>
                    <span class="stat-value" id="stat-xbar">-</span>
                </div>
                <div class="stat-item">
                    <span class="stat-label">平均极差 (R̄)</span>
                    <span class="stat-value" id="stat-rbar">-</span>
                </div>
            </div>

            <div class="alert-panel">
                <div class="alert-title">告警记录 (<span id="alert-count">0</span>)</div>
                <div id="alerts-container" class="alert-panel-scroll">
                    <div class="no-data">暂无告警</div>
                </div>
            </div>
        </div>
    </div>

    <script src="https://cdn.jsdelivr.net/npm/echarts@5.4.3/dist/echarts.min.js"></script>
    <script>
        // 全部数据（由Python注入）
        const allData = {{chart_data|safe}};

        const chart = echarts.init(document.getElementById('chart'));
        let currentDisease = '';
        let currentMetric = '';
        window.dateFormatCN = false;

        function onDiseaseChange() {
            currentDisease = document.getElementById('disease-select').value;
            updateMetricOptions();
            updateChart();
        }

        function onMetricChange() {
            currentMetric = document.getElementById('metric-select').value;
            updateChart();
        }

        function onDateFormatChange() {
            window.dateFormatCN = document.getElementById('date-format-select').value === 'yyyy年mm月';
            updateChart();
        }

        function updateMetricOptions() {
            const select = document.getElementById('metric-select');
            select.innerHTML = '<option value="">-- 选择指标 --</option>';
            if (!currentDisease || !allData[currentDisease]) return;

            const metrics = Object.keys(allData[currentDisease]);
            metrics.forEach(m => {
                const opt = document.createElement('option');
                opt.value = m;
                opt.text = m;
                select.appendChild(opt);
            });
            if (metrics.length > 0) {
                currentMetric = metrics[0];
                select.value = currentMetric;
            }
        }

        function updateChart() {
            if (!currentDisease || !currentMetric || !allData[currentDisease] || !allData[currentDisease][currentMetric]) {
                return;
            }

            const d = allData[currentDisease][currentMetric];
            document.getElementById('stat-cl').textContent = d.cl.toFixed(2);
            document.getElementById('stat-ucl').textContent = d.ucl.toFixed(2);
            document.getElementById('stat-lcl').textContent = d.lcl.toFixed(2);
            document.getElementById('stat-xbar').textContent = d.xbar.toFixed(2);
            document.getElementById('stat-rbar').textContent = d.rbar.toFixed(2);

            // 渲染告警
            const alerts = d.alerts || [];
            document.getElementById('alert-count').textContent = alerts.length;
            const alertsContainer = document.getElementById('alerts-container');
            if (alerts.length === 0) {
                alertsContainer.innerHTML = '<div class="no-data">暂无告警</div>';
            } else {
                let html = '';
                alerts.forEach(a => {
                    html += `<div class="alert-item ${a.severity}">
                        <div class="alert-date">${a.date}</div>
                        <div class="alert-message">${a.message}</div>
                        <span class="alert-type">${a.alert_type}</span>
                    </div>`;
                });
                alertsContainer.innerHTML = html;
            }

            // 渲染图表
            const option = {
                backgroundColor: 'transparent',
                tooltip: {
                    trigger: 'axis',
                    formatter: function(params) {
                        const idx = params[0].dataIndex;
                        var dateStr = d.dates[idx];
                        if (window.dateFormatCN) {
                            var parts = dateStr.split('-');
                            if (parts.length >= 2) {
                                dateStr = parts[0] + '年' + parts[1] + '月';
                            }
                        }
                        let html = dateStr + '<br/>';
                        params.forEach(p => {
                            html += p.marker + p.seriesName + ': ' + p.value + '<br/>';
                        });
                        const v = d.values[idx];
                        if (v > d.ucl || v < d.lcl) {
                            html += '<span style="color:#ff4757">⚠ 超控制限</span>';
                        }
                        return html;
                    }
                },
                legend: { data: ['数据点', 'UCL', 'CL', 'LCL'], textStyle: { color: '#888' } },
                grid: { left: '50', right: '30', top: '40', bottom: '50' },
                xAxis: {
                    type: 'category',
                    data: d.dates,
                    axisLine: { lineStyle: { color: '#0f3460' } },
                    axisLabel: {
                        color: '#888',
                        formatter: function(value) {
                            // 支持 YYYY-MM 和 YYYY年MM月 两种格式
                            if (window.dateFormatCN) {
                                // 转换为中文格式 YYYY年MM月
                                var parts = value.split('-');
                                if (parts.length >= 2) {
                                    return parts[0] + '年' + parts[1] + '月';
                                }
                            }
                            return value;
                        }
                    }
                },
                yAxis: {
                    type: 'value',
                    name: d.metric_name,
                    nameTextStyle: { color: '#888' },
                    axisLine: { lineStyle: { color: '#0f3460' } },
                    axisLabel: { color: '#888' },
                    splitLine: { lineStyle: { color: '#1a1a2e' } }
                },
                series: [
                    {
                        name: '数据点',
                        type: 'line',
                        data: d.values,
                        lineStyle: { color: '#00d9ff', width: 2 },
                        itemStyle: { color: function(p) {
                            const v = p.value;
                            if (v > d.ucl || v < d.lcl) return '#ff4757';
                            return '#00d9ff';
                        }}
                    },
                    {
                        name: 'UCL', type: 'line',
                        data: Array(d.dates.length).fill(d.ucl),
                        lineStyle: { color: '#ff4757', type: 'dashed', width: 1 },
                        symbol: 'none'
                    },
                    {
                        name: 'CL', type: 'line',
                        data: Array(d.dates.length).fill(d.cl),
                        lineStyle: { color: '#2ed573', type: 'dashed', width: 1 },
                        symbol: 'none'
                    },
                    {
                        name: 'LCL', type: 'line',
                        data: Array(d.dates.length).fill(d.lcl),
                        lineStyle: { color: '#ffa502', type: 'dashed', width: 1 },
                        symbol: 'none'
                    }
                ]
            };
            chart.setOption(option);
        }

        window.addEventListener('resize', () => chart.resize());
    </script>
</body>
</html>
'''

HTML_TEMPLATE = HTML_TEMPLATE_ZH  # 默认中文

# 双X轴周期对比HTML模板
HTML_TEMPLATE_COMPARISON_ZH = '''<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>SPC周期对比分析 - {{disease_name}} {{metric_name}}</title>
    <script src="https://cdn.jsdelivr.net/npm/echarts@5.4.3/dist/echarts.min.js"></script>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body {
            font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;
            background: #1a1a2e;
            color: #eee;
            min-height: 100vh;
        }
        .header {
            background: #16213e;
            padding: 20px 30px;
            border-bottom: 1px solid #0f3460;
        }
        .header h1 { font-size: 24px; color: #00d9ff; }
        .header .subtitle { color: #888; font-size: 14px; margin-top: 5px; }
        .period-info {
            display: flex;
            gap: 40px;
            padding: 15px 30px;
            background: #16213e;
            border-bottom: 1px solid #0f3460;
        }
        .period-badge {
            padding: 8px 16px;
            border-radius: 6px;
            font-weight: bold;
        }
        .period-badge.period1 { background: #0f3460; border: 2px solid #00d9ff; color: #00d9ff; }
        .period-badge.period2 { background: #0f3460; border: 2px solid #ffa502; color: #ffa502; }
        .period-stats {
            display: flex;
            gap: 30px;
            padding: 15px 30px;
            background: #1a1a2e;
        }
        .stat-box {
            background: #16213e;
            border-radius: 8px;
            padding: 15px 20px;
            min-width: 150px;
        }
        .stat-box.period1 { border-left: 3px solid #00d9ff; }
        .stat-box.period2 { border-left: 3px solid #ffa502; }
        .stat-label { color: #888; font-size: 12px; margin-bottom: 5px; }
        .stat-value { font-size: 20px; font-weight: bold; }
        .stat-value.period1 { color: #00d9ff; }
        .stat-value.period2 { color: #ffa502; }
        .chart-section {
            padding: 20px 30px;
        }
        .chart-container {
            background: #16213e;
            border-radius: 8px;
            padding: 20px;
        }
        .chart-title {
            font-size: 16px;
            color: #00d9ff;
            margin-bottom: 15px;
            padding-bottom: 10px;
            border-bottom: 1px solid #0f3460;
        }
        #chart { width: 100%; height: 450px; }
        .alert-section {
            padding: 0 30px 20px;
        }
        .alert-panel {
            background: #16213e;
            border-radius: 8px;
            padding: 20px;
            max-height: 300px;
            overflow-y: auto;
        }
        .alert-title { font-size: 16px; color: #ff6b6b; margin-bottom: 15px; }
        .alert-item {
            background: #1a1a2e;
            border-radius: 6px;
            padding: 12px;
            margin-bottom: 10px;
            border-left: 3px solid;
        }
        .alert-item.critical { border-left-color: #ff4757; }
        .alert-item.warning { border-left-color: #ffa502; }
        .alert-item.info { border-left-color: #2ed573; }
        .no-data { text-align: center; color: #888; padding: 40px; }
        @media (max-width: 768px) {
            .header h1 { font-size: 18px; }
            .period-info { flex-direction: column; gap: 10px; }
            .period-stats { flex-wrap: wrap; gap: 10px; }
            .stat-box { min-width: 120px; }
            .chart-section, .alert-section { padding: 10px 15px; }
            #chart { height: 300px; }
        }
    </style>
</head>
<body>
    <div class="header">
        <h1>SPC周期对比分析</h1>
        <div class="subtitle">{{disease_name}} - {{metric_name}}</div>
    </div>

    <div class="period-info">
        <div class="period-badge period1">周期1: {{period1_label}}</div>
        <div class="period-badge period2">周期2: {{period2_label}}</div>
    </div>

    <div class="period-stats">
        <div class="stat-box period1">
            <div class="stat-label">周期1 均值 (X̄)</div>
            <div class="stat-value period1" id="stat-xbar1">-</div>
        </div>
        <div class="stat-box period1">
            <div class="stat-label">周期1 UCL</div>
            <div class="stat-value period1" id="stat-ucl1">-</div>
        </div>
        <div class="stat-box period1">
            <div class="stat-label">周期1 LCL</div>
            <div class="stat-value period1" id="stat-lcl1">-</div>
        </div>
        <div class="stat-box period2">
            <div class="stat-label">周期2 均值 (X̄)</div>
            <div class="stat-value period2" id="stat-xbar2">-</div>
        </div>
        <div class="stat-box period2">
            <div class="stat-label">周期2 UCL</div>
            <div class="stat-value period2" id="stat-ucl2">-</div>
        </div>
        <div class="stat-box period2">
            <div class="stat-label">周期2 LCL</div>
            <div class="stat-value period2" id="stat-lcl2">-</div>
        </div>
    </div>

    <div class="chart-section">
        <div class="chart-container">
            <div class="chart-title">双X轴SPC控制图对比</div>
            <div id="chart"></div>
        </div>
    </div>

    <div class="alert-section">
        <div class="alert-panel">
            <div class="alert-title">告警记录</div>
            <div id="alerts-container">
                <div class="no-data">暂无告警</div>
            </div>
        </div>
    </div>

    <script src="https://cdn.jsdelivr.net/npm/echarts@5.4.3/dist/echarts.min.js"></script>
    <script>
        const chartData = {{chart_data|safe}};

        const chart = echarts.init(document.getElementById('chart'));

        // 提取两个周期的数据
        const period1 = chartData.period1;
        const period2 = chartData.period2;

        // 更新统计信息
        document.getElementById('stat-xbar1').textContent = period1.xbar.toFixed(2);
        document.getElementById('stat-ucl1').textContent = period1.ucl.toFixed(2);
        document.getElementById('stat-lcl1').textContent = period1.lcl.toFixed(2);
        document.getElementById('stat-xbar2').textContent = period2.xbar.toFixed(2);
        document.getElementById('stat-ucl2').textContent = period2.ucl.toFixed(2);
        document.getElementById('stat-lcl2').textContent = period2.lcl.toFixed(2);

        // 渲染告警
        const allAlerts = (period1.alerts || []).concat(period2.alerts || []);
        const alertsContainer = document.getElementById('alerts-container');
        if (allAlerts.length === 0) {
            alertsContainer.innerHTML = '<div class="no-data">暂无告警</div>';
        } else {
            let html = '';
            allAlerts.forEach(a => {
                html += `<div class="alert-item ${a.severity}">
                    <div class="alert-date">${a.date} [${a.period}]</div>
                    <div class="alert-message">${a.message}</div>
                    <span class="alert-type">${a.alert_type}</span>
                </div>`;
            });
            alertsContainer.innerHTML = html;
        }

        // 双X轴图表配置
        const option = {
            backgroundColor: 'transparent',
            tooltip: {
                trigger: 'axis',
                axisPointer: { type: 'cross' }
            },
            legend: {
                data: ['周期1数据', 'UCL', 'CL', 'LCL', '周期2数据'],
                textStyle: { color: '#888' }
            },
            grid: {
                left: '50',
                right: '50',
                top: '60',
                bottom: '60'
            },
            xAxis: [
                {
                    type: 'category',
                    data: period1.dates,
                    position: 'bottom',
                    offset: 0,
                    axisLine: { lineStyle: { color: '#00d9ff' } },
                    axisLabel: { color: '#00d9ff' },
                    name: '周期1',
                    nameTextStyle: { color: '#00d9ff' }
                },
                {
                    type: 'category',
                    data: period2.dates,
                    position: 'bottom',
                    offset: 30,
                    axisLine: { lineStyle: { color: '#ffa502' } },
                    axisLabel: { color: '#ffa502' },
                    name: '周期2',
                    nameTextStyle: { color: '#ffa502' }
                }
            ],
            yAxis: {
                type: 'value',
                name: period1.metric_name,
                nameTextStyle: { color: '#888' },
                axisLine: { lineStyle: { color: '#0f3460' } },
                axisLabel: { color: '#888' },
                splitLine: { lineStyle: { color: '#1a1a2e' } }
            },
            series: [
                {
                    name: '周期1数据',
                    type: 'line',
                    xAxisIndex: 0,
                    data: period1.values,
                    lineStyle: { color: '#00d9ff', width: 2 },
                    itemStyle: { color: function(p) {
                        const v = p.value;
                        if (v > period1.ucl || v < period1.lcl) return '#ff4757';
                        return '#00d9ff';
                    }},
                    markLine: {
                        silent: true,
                        symbol: 'none',
                        lineStyle: { color: '#00d9ff', type: 'dashed', width: 1 },
                        data: [
                            { yAxis: period1.ucl, name: 'UCL1' },
                            { yAxis: period1.cl, name: 'CL1' },
                            { yAxis: period1.lcl, name: 'LCL1' }
                        ],
                        label: { color: '#888', fontSize: 10 }
                    }
                },
                {
                    name: '周期2数据',
                    type: 'line',
                    xAxisIndex: 1,
                    data: period2.values,
                    lineStyle: { color: '#ffa502', width: 2 },
                    itemStyle: { color: function(p) {
                        const v = p.value;
                        if (v > period2.ucl || v < period2.lcl) return '#ff4757';
                        return '#ffa502';
                    }},
                    markLine: {
                        silent: true,
                        symbol: 'none',
                        lineStyle: { color: '#ffa502', type: 'dashed', width: 1 },
                        data: [
                            { yAxis: period2.ucl, name: 'UCL2' },
                            { yAxis: period2.cl, name: 'CL2' },
                            { yAxis: period2.lcl, name: 'LCL2' }
                        ],
                        label: { color: '#888', fontSize: 10 }
                    }
                },
                {
                    name: 'UCL',
                    type: 'line',
                    data: Array(Math.max(period1.dates.length, period2.dates.length)).fill(period1.ucl),
                    lineStyle: { color: '#ff4757', type: 'dashed', width: 1, opacity: 0.5 },
                    symbol: 'none'
                },
                {
                    name: 'CL',
                    type: 'line',
                    data: Array(Math.max(period1.dates.length, period2.dates.length)).fill(period1.cl),
                    lineStyle: { color: '#2ed573', type: 'dashed', width: 1, opacity: 0.5 },
                    symbol: 'none'
                },
                {
                    name: 'LCL',
                    type: 'line',
                    data: Array(Math.max(period1.dates.length, period2.dates.length)).fill(period1.lcl),
                    lineStyle: { color: '#ffa502', type: 'dashed', width: 1, opacity: 0.5 },
                    symbol: 'none'
                }
            ]
        };

        chart.setOption(option);
        window.addEventListener('resize', () => chart.resize());
    </script>
</body>
</html>
'''

# 双X轴周期对比英文模板
HTML_TEMPLATE_COMPARISON_EN = '''<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>SPC Period Comparison - {{disease_name}} {{metric_name}}</title>
    <script src="https://cdn.jsdelivr.net/npm/echarts@5.4.3/dist/echarts.min.js"></script>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body {
            font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;
            background: #1a1a2e;
            color: #eee;
            min-height: 100vh;
        }
        .header {
            background: #16213e;
            padding: 20px 30px;
            border-bottom: 1px solid #0f3460;
        }
        .header h1 { font-size: 24px; color: #00d9ff; }
        .header .subtitle { color: #888; font-size: 14px; margin-top: 5px; }
        .period-info {
            display: flex;
            gap: 40px;
            padding: 15px 30px;
            background: #16213e;
            border-bottom: 1px solid #0f3460;
        }
        .period-badge {
            padding: 8px 16px;
            border-radius: 6px;
            font-weight: bold;
        }
        .period-badge.period1 { background: #0f3460; border: 2px solid #00d9ff; color: #00d9ff; }
        .period-badge.period2 { background: #0f3460; border: 2px solid #ffa502; color: #ffa502; }
        .period-stats {
            display: flex;
            gap: 30px;
            padding: 15px 30px;
            background: #1a1a2e;
        }
        .stat-box {
            background: #16213e;
            border-radius: 8px;
            padding: 15px 20px;
            min-width: 150px;
        }
        .stat-box.period1 { border-left: 3px solid #00d9ff; }
        .stat-box.period2 { border-left: 3px solid #ffa502; }
        .stat-label { color: #888; font-size: 12px; margin-bottom: 5px; }
        .stat-value { font-size: 20px; font-weight: bold; }
        .stat-value.period1 { color: #00d9ff; }
        .stat-value.period2 { color: #ffa502; }
        .chart-section { padding: 20px 30px; }
        .chart-container {
            background: #16213e;
            border-radius: 8px;
            padding: 20px;
        }
        .chart-title {
            font-size: 16px;
            color: #00d9ff;
            margin-bottom: 15px;
            padding-bottom: 10px;
            border-bottom: 1px solid #0f3460;
        }
        #chart { width: 100%; height: 450px; }
        .alert-section { padding: 0 30px 20px; }
        .alert-panel {
            background: #16213e;
            border-radius: 8px;
            padding: 20px;
            max-height: 300px;
            overflow-y: auto;
        }
        .alert-title { font-size: 16px; color: #ff6b6b; margin-bottom: 15px; }
        .alert-item {
            background: #1a1a2e;
            border-radius: 6px;
            padding: 12px;
            margin-bottom: 10px;
            border-left: 3px solid;
        }
        .alert-item.critical { border-left-color: #ff4757; }
        .alert-item.warning { border-left-color: #ffa502; }
        .alert-item.info { border-left-color: #2ed573; }
        .no-data { text-align: center; color: #888; padding: 40px; }
        @media (max-width: 768px) {
            .header h1 { font-size: 18px; }
            .period-info { flex-direction: column; gap: 10px; }
            .period-stats { flex-wrap: wrap; gap: 10px; }
            .stat-box { min-width: 120px; }
            .chart-section, .alert-section { padding: 10px 15px; }
            #chart { height: 300px; }
        }
    </style>
</head>
<body>
    <div class="header">
        <h1>SPC Period Comparison</h1>
        <div class="subtitle">{{disease_name}} - {{metric_name}}</div>
    </div>

    <div class="period-info">
        <div class="period-badge period1">Period 1: {{period1_label}}</div>
        <div class="period-badge period2">Period 2: {{period2_label}}</div>
    </div>

    <div class="period-stats">
        <div class="stat-box period1">
            <div class="stat-label">Period 1 Mean (X̄)</div>
            <div class="stat-value period1" id="stat-xbar1">-</div>
        </div>
        <div class="stat-box period1">
            <div class="stat-label">Period 1 UCL</div>
            <div class="stat-value period1" id="stat-ucl1">-</div>
        </div>
        <div class="stat-box period1">
            <div class="stat-label">Period 1 LCL</div>
            <div class="stat-value period1" id="stat-lcl1">-</div>
        </div>
        <div class="stat-box period2">
            <div class="stat-label">Period 2 Mean (X̄)</div>
            <div class="stat-value period2" id="stat-xbar2">-</div>
        </div>
        <div class="stat-box period2">
            <div class="stat-label">Period 2 UCL</div>
            <div class="stat-value period2" id="stat-ucl2">-</div>
        </div>
        <div class="stat-box period2">
            <div class="stat-label">Period 2 LCL</div>
            <div class="stat-value period2" id="stat-lcl2">-</div>
        </div>
    </div>

    <div class="chart-section">
        <div class="chart-container">
            <div class="chart-title">Dual X-Axis SPC Control Chart Comparison</div>
            <div id="chart"></div>
        </div>
    </div>

    <div class="alert-section">
        <div class="alert-panel">
            <div class="alert-title">Alert Records</div>
            <div id="alerts-container">
                <div class="no-data">No Alerts</div>
            </div>
        </div>
    </div>

    <script src="https://cdn.jsdelivr.net/npm/echarts@5.4.3/dist/echarts.min.js"></script>
    <script>
        const chartData = {{chart_data|safe}};

        const chart = echarts.init(document.getElementById('chart'));

        const period1 = chartData.period1;
        const period2 = chartData.period2;

        document.getElementById('stat-xbar1').textContent = period1.xbar.toFixed(2);
        document.getElementById('stat-ucl1').textContent = period1.ucl.toFixed(2);
        document.getElementById('stat-lcl1').textContent = period1.lcl.toFixed(2);
        document.getElementById('stat-xbar2').textContent = period2.xbar.toFixed(2);
        document.getElementById('stat-ucl2').textContent = period2.ucl.toFixed(2);
        document.getElementById('stat-lcl2').textContent = period2.lcl.toFixed(2);

        const allAlerts = (period1.alerts || []).concat(period2.alerts || []);
        const alertsContainer = document.getElementById('alerts-container');
        if (allAlerts.length === 0) {
            alertsContainer.innerHTML = '<div class="no-data">No Alerts</div>';
        } else {
            let html = '';
            allAlerts.forEach(a => {
                html += `<div class="alert-item ${a.severity}">
                    <div class="alert-date">${a.date} [${a.period}]</div>
                    <div class="alert-message">${a.message}</div>
                    <span class="alert-type">${a.alert_type}</span>
                </div>`;
            });
            alertsContainer.innerHTML = html;
        }

        const option = {
            backgroundColor: 'transparent',
            tooltip: { trigger: 'axis', axisPointer: { type: 'cross' } },
            legend: {
                data: ['Period 1', 'UCL', 'CL', 'LCL', 'Period 2'],
                textStyle: { color: '#888' }
            },
            grid: { left: '50', right: '50', top: '60', bottom: '60' },
            xAxis: [
                {
                    type: 'category',
                    data: period1.dates,
                    position: 'bottom',
                    offset: 0,
                    axisLine: { lineStyle: { color: '#00d9ff' } },
                    axisLabel: { color: '#00d9ff' },
                    name: 'Period 1',
                    nameTextStyle: { color: '#00d9ff' }
                },
                {
                    type: 'category',
                    data: period2.dates,
                    position: 'bottom',
                    offset: 30,
                    axisLine: { lineStyle: { color: '#ffa502' } },
                    axisLabel: { color: '#ffa502' },
                    name: 'Period 2',
                    nameTextStyle: { color: '#ffa502' }
                }
            ],
            yAxis: {
                type: 'value',
                name: period1.metric_name,
                nameTextStyle: { color: '#888' },
                axisLine: { lineStyle: { color: '#0f3460' } },
                axisLabel: { color: '#888' },
                splitLine: { lineStyle: { color: '#1a1a2e' } }
            },
            series: [
                {
                    name: 'Period 1',
                    type: 'line',
                    xAxisIndex: 0,
                    data: period1.values,
                    lineStyle: { color: '#00d9ff', width: 2 },
                    itemStyle: { color: function(p) {
                        const v = p.value;
                        if (v > period1.ucl || v < period1.lcl) return '#ff4757';
                        return '#00d9ff';
                    }}
                },
                {
                    name: 'Period 2',
                    type: 'line',
                    xAxisIndex: 1,
                    data: period2.values,
                    lineStyle: { color: '#ffa502', width: 2 },
                    itemStyle: { color: function(p) {
                        const v = p.value;
                        if (v > period2.ucl || v < period2.lcl) return '#ff4757';
                        return '#ffa502';
                    }}
                },
                {
                    name: 'UCL', type: 'line',
                    data: Array(Math.max(period1.dates.length, period2.dates.length)).fill(period1.ucl),
                    lineStyle: { color: '#ff4757', type: 'dashed', width: 1, opacity: 0.5 },
                    symbol: 'none'
                },
                {
                    name: 'CL', type: 'line',
                    data: Array(Math.max(period1.dates.length, period2.dates.length)).fill(period1.cl),
                    lineStyle: { color: '#2ed573', type: 'dashed', width: 1, opacity: 0.5 },
                    symbol: 'none'
                },
                {
                    name: 'LCL', type: 'line',
                    data: Array(Math.max(period1.dates.length, period2.dates.length)).fill(period1.lcl),
                    lineStyle: { color: '#ffa502', type: 'dashed', width: 1, opacity: 0.5 },
                    symbol: 'none'
                }
            ]
        };

        chart.setOption(option);
        window.addEventListener('resize', () => chart.resize());
    </script>
</body>
</html>
'''


class DashboardGenerator:
    """HTML仪表盘生成器

    用于生成包含SPC控制图和告警列表的交互式HTML仪表盘。
    使用ECharts进行数据可视化，支持响应式布局和多语言日期格式。
    """

    def __init__(self) -> None:
        """初始化仪表盘生成器"""
        self.spc_engine = SPCEngine(n=5)

    def generate_html(
        self,
        disease_series_list: List[DiseaseMetricSeries],
        alerts: List[AlertRecord],
        output_path: str = "spc_dashboard.html",
        lang: str = DEFAULT_LANGUAGE
    ) -> str:
        """生成完整HTML仪表盘

        Args:
            disease_series_list: 病种指标数据列表，每个元素包含特定病种和指标的时间序列
            alerts: 告警记录列表，用于在仪表盘中显示
            output_path: 输出HTML文件的路径，默认为 spc_dashboard.html
            lang: 语言代码，默认为 zh_CN，可选 en_US

        Returns:
            生成的HTML文件路径
        """
        # 选择模板
        if lang.startswith("en"):
            template = Template(HTML_TEMPLATE_EN)
        else:
            template = Template(HTML_TEMPLATE_ZH)

        # 构建图表数据
        chart_data = {}
        disease_options = []

        for series in disease_series_list:
            disease_code = series.disease_code
            disease_name = series.disease_name

            if disease_code not in chart_data:
                chart_data[disease_code] = {}
                disease_options.append(f'<option value="{disease_code}">{disease_name}</option>')

            # 计算SPC
            spc_result = self.spc_engine.calculate_xbar_r_chart(series.data_points)
            spc_result.metric_name = series.metric_name

            # 获取该病种指标的告警
            series_alerts = [
                a for a in alerts
                if a.disease_code == disease_code and a.metric_name == series.metric_name
            ]

            chart_data[disease_code][series.metric_name] = {
                "dates": series.get_dates(),
                "values": series.get_values(),
                "ucl": spc_result.ucl,
                "lcl": spc_result.lcl,
                "cl": spc_result.cl,
                "xbar": spc_result.xbar,
                "rbar": spc_result.rbar,
                "metric_name": series.metric_name,
                "alerts": [
                    {
                        "date": a.date,
                        "alert_type": a.alert_type,
                        "message": a.message,
                        "severity": a.severity
                    }
                    for a in series_alerts
                ]
            }

        # 生成HTML
        html = template.render(
            chart_data=json.dumps(chart_data),
            disease_options="\n".join(disease_options)
        )

        # 写入文件
        with open(output_path, "w", encoding="utf-8") as f:
            f.write(html)

        return output_path

    def export_pdf(
        self,
        disease_series_list: List[DiseaseMetricSeries],
        alerts: List[AlertRecord],
        output_path: str = "spc_dashboard.pdf",
        html_path: str = "spc_dashboard_temp.html",
        lang: str = DEFAULT_LANGUAGE
    ) -> str:
        """将仪表盘导出为PDF文件

        Args:
            disease_series_list: 病种指标数据列表
            alerts: 告警记录列表
            output_path: 输出PDF文件路径，默认为 spc_dashboard.pdf
            html_path: 临时HTML文件路径，用于渲染后转换为PDF
            lang: 语言代码，默认为 zh_CN，可选 en_US

        Returns:
            生成的PDF文件路径

        Raises:
            ImportError: 如果未安装playwright
        """
        # 先生成HTML
        self.generate_html(disease_series_list, alerts, html_path, lang=lang)

        # 使用Playwright将HTML转换为PDF
        try:
            from playwright.async_api import async_playwright
        except ImportError:
            raise ImportError("需要安装playwright: pip install playwright && playwright install")

        async def _export():
            async with async_playwright() as p:
                browser = await p.chromium.launch()
                page = await browser.new_page()
                await page.goto(f"file://{Path(html_path).resolve()}")
                # 等待图表渲染
                await page.wait_for_timeout(2000)
                await page.pdf(
                    path=output_path,
                    format="A4",
                    landscape=True,
                    print_background=True,
                    margin={"top": "20px", "right": "20px", "bottom": "20px", "left": "20px"}
                )
                await browser.close()

        asyncio.run(_export())

        # 删除临时HTML文件
        Path(html_path).unlink(missing_ok=True)

        return output_path

    def period_comparison(
        self,
        disease_series_list: List[DiseaseMetricSeries],
        alerts: List[AlertRecord],
        output_path: str = "spc_comparison.html",
        lang: str = DEFAULT_LANGUAGE
    ) -> str:
        """生成同病种多周期对比分析仪表盘（双X轴）

        Args:
            disease_series_list: 病种指标数据列表，包含两个周期的时间序列
            alerts: 告警记录列表
            output_path: 输出HTML文件路径
            lang: 语言代码

        Returns:
            生成的HTML文件路径
        """
        if len(disease_series_list) < 2:
            raise ValueError("周期对比需要至少两个时间序列数据")

        # 选择双X轴对比模板
        if lang.startswith("en"):
            template = Template(HTML_TEMPLATE_COMPARISON_EN)
        else:
            template = Template(HTML_TEMPLATE_COMPARISON_ZH)

        # 提取两个周期
        series1 = disease_series_list[0]
        series2 = disease_series_list[1]

        # 计算SPC
        spc_result1 = self.spc_engine.calculate_xbar_r_chart(series1.data_points)
        spc_result1.metric_name = series1.metric_name
        spc_result2 = self.spc_engine.calculate_xbar_r_chart(series2.data_points)
        spc_result2.metric_name = series2.metric_name

        # 获取告警
        alerts1 = [
            {**{"date": a.date, "alert_type": a.alert_type, "message": a.message, "severity": a.severity, "period": "P1"}, "period": "P1"}
            for a in alerts
            if a.disease_code == series1.disease_code and a.metric_name == series1.metric_name
        ]
        alerts2 = [
            {**{"date": a.date, "alert_type": a.alert_type, "message": a.message, "severity": a.severity, "period": "P2"}, "period": "P2"}
            for a in alerts
            if a.disease_code == series2.disease_code and a.metric_name == series2.metric_name
        ]

        # 构建双X轴数据结构
        chart_data = {
            "period1": {
                "dates": series1.get_dates(),
                "values": series1.get_values(),
                "ucl": spc_result1.ucl,
                "lcl": spc_result1.lcl,
                "cl": spc_result1.cl,
                "xbar": spc_result1.xbar,
                "rbar": spc_result1.rbar,
                "metric_name": series1.metric_name,
                "alerts": alerts1
            },
            "period2": {
                "dates": series2.get_dates(),
                "values": series2.get_values(),
                "ucl": spc_result2.ucl,
                "lcl": spc_result2.lcl,
                "cl": spc_result2.cl,
                "xbar": spc_result2.xbar,
                "rbar": spc_result2.rbar,
                "metric_name": series2.metric_name,
                "alerts": alerts2
            }
        }

        # 周期标签
        period1_label = f"{series1.get_dates()[0]} ~ {series1.get_dates()[-1]}" if series1.get_dates() else "N/A"
        period2_label = f"{series2.get_dates()[0]} ~ {series2.get_dates()[-1]}" if series2.get_dates() else "N/A"

        html = template.render(
            chart_data=json.dumps(chart_data),
            disease_name=series1.disease_name,
            disease_code=series1.disease_code,
            metric_name=series1.metric_name,
            period1_label=period1_label,
            period2_label=period2_label
        )

        with open(output_path, "w", encoding="utf-8") as f:
            f.write(html)

        return output_path
