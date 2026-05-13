"""setup.py - 安装入口"""
from setuptools import setup, find_packages

setup(
    name="spc-monitor",
    version="1.0.0",
    description="单病种SPC实时监控仪表盘",
    author="Hospital SPC Team",
    packages=find_packages(),
    install_requires=[
        "rich>=13.0.0",
        "click>=8.1.0",
        "pandas>=2.0.0",
        "scipy>=1.10.0",
        "jinja2>=3.1.0",
    ],
    entry_points={
        "console_scripts": [
            "spc-monitor=src.cli:cli",
        ],
    },
    python_requires=">=3.8",
)
