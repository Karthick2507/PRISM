#!/usr/bin/env python
"""
PRISM Plugin Setup - Installable Package

Installs PRISM as a portable Python package that can be used anywhere.
"""

from setuptools import setup, find_packages

with open("README.md", "r", encoding="utf-8") as f:
    long_description = f.read()

setup(
    name="prism-karate",
    version="1.0.0",
    description="PRISM - Full-Stack Shadow Coding Test Automation Platform",
    long_description=long_description,
    long_description_content_type="text/markdown",
    author="Karthick Daran",
    author_email="karthickdaran@gmail.com",
    url="https://github.com/Karthick2507/PRISM",
    license="MIT",

    packages=find_packages(exclude=["tests", "examples", "docs"]),

    include_package_data=True,

    entry_points={
        "console_scripts": [
            "prism=prism.cli.main:main",
            "prism-karate=prism.plugins.karate_bridge:main",
        ],
    },

    install_requires=[
        "pydantic>=1.10.0",
        "pyyaml>=6.0",
        "requests>=2.28.0",
        "httpx>=0.23.0",
        "pytest>=7.0",
        "pytest-playwright>=0.3.0",
        "playwright>=1.30.0",
        "numpy>=1.23.0",
        "scikit-learn>=1.1.0",
        "catboost>=1.1.0",
        "joblib>=1.2.0",
        "python-dotenv>=0.21.0",
        "colorlog>=6.7.0",
        # ML Framework Detection (CodeBERT + GraphCodeBERT)
        "torch>=2.6.0",
        "transformers>=4.30.0",
    ],

    extras_require={
        "dev": [
            "pytest-cov>=4.0.0",
            "black>=22.0.0",
            "flake8>=4.0.0",
            "mypy>=0.990",
        ],
        "karate": [
            "requests>=2.28.0",
        ],
    },

    classifiers=[
        "Development Status :: 5 - Production/Stable",
        "Environment :: Console",
        "Intended Audience :: Developers",
        "License :: OSI Approved :: MIT License",
        "Operating System :: OS Independent",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
        "Topic :: Software Development :: Testing",
        "Topic :: Software Development :: Testing :: BDD",
    ],

    python_requires=">=3.9",

    keywords=[
        "testing",
        "automation",
        "api-testing",
        "ui-testing",
        "shadow-coding",
        "karate",
        "bdd",
    ],
)
