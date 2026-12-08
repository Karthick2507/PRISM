#!/usr/bin/env python
"""
PRISM Plugin Setup - Installable Package

Installs PRISM as a portable Python package that can be used anywhere.
"""

from setuptools import setup, find_packages

with open("README.md", "r", encoding="utf-8") as f:
    long_description = f.read()

setup(
    name="prism-fw",
    version="1.0.0",
    description="PRISM - Pattern-driven Recognition for Intelligent Shadow code and Model-based Automation, A sophisticated test automation plugin that learns your codebase conventions, records user interactions, and generates tests that match your project's coding standards. Completely offline, no cloud dependencies, works as a plugin or CLI.",
    long_description=long_description,
    long_description_content_type="text/markdown",
    author="Karthick Dhamotharan",
    author_email="kdhamo798@freewheel.com",
    url="https://github.freewheel.tv/kdhamo798/prism",
    license="MIT",

    packages=find_packages(exclude=["tests", "examples", "docs"]),

    include_package_data=True,

    entry_points={
        "console_scripts": [
            "prism=prism.cli.main:main",
        ],
    },

    install_requires=["prism-fw @ git+ssh://git@github.freewheel.tv/kdhamo798/prism.git@main"],
    extras_require={
        "dev": [
            "pytest-cov>=4.0.0",
            "black>=22.0.0",
            "flake8>=4.0.0",
            "mypy>=0.990",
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
