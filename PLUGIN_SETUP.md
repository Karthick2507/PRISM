# PRISM Plugin Setup Guide

This guide explains how to integrate PRISM into your IDE or test framework as a plugin.

---

## 🎯 Quick Overview

PRISM can be integrated as:
1. **CLI Plugin** - Command-line tool for local execution
2. **IDE Extension** - VS Code or JetBrains integration
3. **Test Framework Plugin** - pytest plugin for test generation
4. **Python Package** - Direct Python API for scripting

---

## 1️⃣ CLI Plugin Setup (Local Development)

### For Developers

The simplest way to use PRISM locally:

```bash
# 1. Clone repository
git clone https://github.freewheel.tv/kdhamo798/prism
cd prism

# 2. Create virtual environment
python3.11 -m venv venv
source venv/bin/activate      # Mac/Linux
# or: venv\Scripts\activate    # Windows

# 3. Install dependencies
pip install -r requirements.txt
playwright install chromium

# 4. Test the installation
python main.py preflight

# 5. Use PRISM commands
python main.py workflow run --file examples/workflows/basic_workflow.yaml
```

### As a System Command

To use `prism` from anywhere:

**Option A: Create a shell alias**
```bash
# Add to ~/.bashrc or ~/.zshrc
alias prism='cd /path/to/prism && python main.py'

# Then use it anywhere
prism preflight
prism shadow --url https://yourapp.com
```

**Option B: Create a wrapper script**
```bash
# Create /usr/local/bin/prism
#!/bin/bash
cd /path/to/prism
source venv/bin/activate
python main.py "$@"

# Make it executable
chmod +x /usr/local/bin/prism

# Now use it globally
prism workflow run --file basic_workflow.yaml
```

**Option C: Install as Python package**
```bash
# From PRISM directory
pip install -e .

# Then use as Python module
python -m prism.cli preflight
prism-cli shadow --url https://yourapp.com
```

---

## 2️⃣ VS Code Extension Integration

### Setup Steps

**1. Create VS Code Extension Structure**
```
prism-vscode/
├── src/
│   ├── extension.ts           # Extension entry point
│   ├── commands/
│   │   ├── shadow.ts          # Shadow coding command
│   │   ├── learn.ts           # Learn patterns command
│   │   └── workflow.ts        # Workflow runner
│   └── utils/
│       ├── prismRunner.ts     # Execute PRISM CLI
│       └── config.ts          # VS Code settings
├── package.json
├── tsconfig.json
└── README.md
```

**2. package.json Configuration**
```json
{
  "name": "prism-automation",
  "displayName": "PRISM Test Automation",
  "version": "1.0.0",
  "description": "Intelligent test automation plugin",
  "engines": {
    "vscode": "^1.80.0"
  },
  "activationEvents": [
    "workspaceContains:**/*.py",
    "workspaceContains:**/*.ts",
    "onCommand:prism.preflight"
  ],
  "main": "./dist/extension.js",
  "contributes": {
    "commands": [
      {
        "command": "prism.preflight",
        "title": "PRISM: Check Installation",
        "category": "PRISM"
      },
      {
        "command": "prism.shadow",
        "title": "PRISM: Start Shadow Coding",
        "category": "PRISM"
      },
      {
        "command": "prism.learn",
        "title": "PRISM: Learn Patterns from Code",
        "category": "PRISM"
      },
      {
        "command": "prism.runWorkflow",
        "title": "PRISM: Run Workflow",
        "category": "PRISM"
      }
    ],
    "configuration": {
      "title": "PRISM Configuration",
      "properties": {
        "prism.appUrl": {
          "type": "string",
          "default": "http://localhost:3000",
          "description": "Application URL for shadow coding"
        },
        "prism.environment": {
          "type": "string",
          "default": "stg",
          "enum": ["stg", "prod", "dev"],
          "description": "Target environment"
        },
        "prism.enableHealing": {
          "type": "boolean",
          "default": true,
          "description": "Enable self-healing for locators"
        }
      }
    }
  },
  "scripts": {
    "vscode:prepublish": "npm run compile",
    "compile": "tsc -p ./",
    "watch": "tsc -watch -p ./"
  }
}
```

**3. Extension Entry Point (src/extension.ts)**
```typescript
import * as vscode from 'vscode';
import { PrismRunner } from './utils/prismRunner';

export function activate(context: vscode.ExtensionContext) {
  const prismRunner = new PrismRunner();

  // Register commands
  context.subscriptions.push(
    vscode.commands.registerCommand('prism.preflight', () => {
      prismRunner.runPreflight();
    }),
    vscode.commands.registerCommand('prism.shadow', () => {
      const url = vscode.workspace.getConfiguration('prism').get('appUrl');
      prismRunner.runShadow(url as string);
    }),
    vscode.commands.registerCommand('prism.learn', () => {
      prismRunner.learnPatterns();
    })
  );

  vscode.window.showInformationMessage('PRISM plugin activated!');
}

export function deactivate() {}
```

**4. Build and Publish**
```bash
# Install dependencies
npm install

# Compile TypeScript
npm run compile

# Package extension
npx vsce package

# Publish to VS Code Marketplace
npx vsce publish
```

---

## 3️⃣ JetBrains IDE Plugin (PyCharm/IntelliJ)

### Setup Steps

**1. Project Structure**
```
prism-jetbrains/
├── src/
│   ├── main/
│   │   └── java/com/prism/
│   │       ├── PreflightAction.java
│   │       ├── ShadowCodeAction.java
│   │       ├── LearnPatternsAction.java
│   │       └── PrismRunner.java
│   └── resources/
│       ├── plugin.xml
│       └── icons/
│           └── prism-logo.svg
├── build.gradle.kts
└── README.md
```

**2. plugin.xml Configuration**
```xml
<idea-plugin>
  <id>com.prism.automation</id>
  <name>PRISM Test Automation</name>
  <vendor>PRISM Team</vendor>
  <description>
    Intelligent test automation plugin that learns your code patterns
  </description>
  <version>1.0.0</version>

  <idea-version since-build="231.0"/>

  <actions>
    <action id="Prism.Preflight" 
            class="com.prism.PreflightAction" 
            text="Check PRISM Installation"
            description="Verify PRISM is properly installed">
      <add-to-group group-id="ToolsMenu" anchor="last"/>
    </action>
    
    <action id="Prism.Shadow"
            class="com.prism.ShadowCodeAction"
            text="Start Shadow Coding"
            description="Record interactions and generate tests">
      <add-to-group group-id="ToolsMenu" anchor="last"/>
    </action>
    
    <action id="Prism.Learn"
            class="com.prism.LearnPatternsAction"
            text="Learn Code Patterns"
            description="Analyze codebase conventions">
      <add-to-group group-id="ToolsMenu" anchor="last"/>
    </action>
  </actions>

  <extensions defaultExtensionNs="com.intellij">
    <projectConfigurable 
        parentId="tools" 
        id="com.prism.settings"
        displayName="PRISM Configuration"
        instance="com.prism.PrismConfigurable"/>
  </extensions>
</idea-plugin>
```

**3. Build Configuration (build.gradle.kts)**
```kotlin
plugins {
  id("java")
  id("org.jetbrains.intellij") version "1.16.0"
}

repositories {
  mavenCentral()
}

dependencies {
  testImplementation("junit:junit:4.13.2")
}

intellij {
  version.set("2023.1")
  plugins.set(listOf("python", "java"))
}

tasks {
  buildPlugin {
    dependsOn("prepareSandboxPlugin")
  }
}
```

---

## 4️⃣ Python Package Installation

### Setup as PyPI Package

**1. Create setup.py**
```python
from setuptools import setup, find_packages

setup(
    name="prism-automation",
    version="1.0.0",
    description="Intelligent test automation plugin",
    author="PRISM Team",
    url="https://github.freewheel.tv/kdhamo798/prism",
    packages=find_packages(),
    install_requires=[
        "playwright>=1.44.0",
        "pytest>=8.2.0",
        "numpy>=1.26.0",
        "scikit-learn>=1.4.0",
        "catboost>=1.2.0",
        "pydantic>=2.0.0",
        "python-dotenv>=1.0.0",
        "colorlog>=6.8.2",
    ],
    entry_points={
        "console_scripts": [
            "prism=prism.cli.main:main",
        ],
        "pytest11": [
            "prism=prism.pytest_plugin",
        ],
    },
    python_requires=">=3.11",
    classifiers=[
        "Programming Language :: Python :: 3",
        "License :: OSI Approved :: MIT License",
        "Operating System :: OS Independent",
    ],
)
```

**2. Build and Publish**
```bash
# Install build tools
pip install build twine

# Build package
python -m build

# Upload to PyPI
python -m twine upload dist/*
```

**3. Install from PyPI**
```bash
pip install prism-automation
prism preflight
```

---

## 5️⃣ Pytest Plugin Integration

### Auto-Discovery Setup

Create `prism/pytest_plugin.py`:
```python
"""PRISM pytest plugin for test generation."""
import pytest

def pytest_configure(config):
    """Register PRISM plugin with pytest."""
    config.addinivalue_line(
        "markers", 
        "prism: mark test for PRISM generation"
    )

def pytest_collection_modifyitems(config, items):
    """Modify test collection for PRISM."""
    for item in items:
        if "prism" in item.nodeid:
            item.add_marker(pytest.mark.prism)

@pytest.fixture
def prism_session():
    """PRISM test session fixture."""
    from prism.learner import CodeLearner
    from prism.scanner import AppScanner
    
    scanner = AppScanner(".")
    learner = CodeLearner(scanner.scan_repository())
    return learner.learn_from_codebase()
```

### Usage in Tests
```python
import pytest

@pytest.mark.prism
def test_with_prism_learning(prism_session):
    """Test that uses PRISM learning."""
    knowledge = prism_session
    assert knowledge is not None
    assert "naming_conventions" in knowledge
```

---

## 6️⃣ Docker Container Setup

### Dockerfile for Plugin Container

```dockerfile
FROM python:3.11-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    chromium-browser \
    libx11-dev \
    && rm -rf /var/lib/apt/lists/*

# Copy PRISM
COPY . /app/

# Install Python dependencies
RUN pip install -r requirements.txt
RUN playwright install chromium

# Expose port for server mode
EXPOSE 8000

# Default command
CMD ["python", "main.py", "preflight"]
```

**Build and Run:**
```bash
# Build image
docker build -t prism-plugin .

# Run container
docker run -it prism-plugin python main.py shadow --url http://host.docker.internal:3000

# Run with volume mount
docker run -it -v $(pwd):/workspace prism-plugin python main.py workflow run --file /workspace/my_workflow.yaml
```

---

## 7️⃣ Configuration Files

### For Plugin Mode

Create `prism_config.json` in your project:
```json
{
  "plugin_mode": true,
  "environment": "stg",
  "environments": {
    "stg": {
      "base_url": "https://app.stg.com"
    },
    "prod": {
      "base_url": "https://app.com"
    }
  },
  "browser": {
    "headless": false,
    "timeout": 30000
  },
  "self_healing": {
    "enabled": true,
    "min_confidence": 0.75,
    "max_attempts": 3
  },
  "output": {
    "session_dir": "data/shadow_sessions",
    "knowledge_base": "data/knowledge_base.json"
  }
}
```

### Environment Variables (.env)

```bash
# Application credentials
APP_USERNAME=your_username
APP_PASSWORD=your_password
BEARER_TOKEN=your_api_token

# PRISM configuration
PRISM_ENV=stg
PRISM_CONFIG=/path/to/prism_config.json
PRISM_HEADLESS=false
PRISM_TIMEOUT=30000

# Notifications
SLACK_WEBHOOK_URL=https://hooks.slack.com/...
```

---

## 🔄 Plugin Workflow

Regardless of setup method, PRISM executes this workflow:

```
1. PREFLIGHT CHECK
   └─ Verify dependencies
   └─ Check configuration
   └─ Validate credentials

2. SCAN PHASE (Phase 1)
   └─ Parse codebase (Scanner - FLAW #1)
   └─ Analyze patterns (Learner - FLAW #2)
   └─ Build knowledge base
   └─ Pre-train ML model

3. SHADOW CODING (Phase 2)
   └─ Record interactions (Shadow Coder - FLAW #6)
   └─ Generate test code
   └─ Rank locators (ML Ranker - FLAW #9)
   └─ Execute tests

4. SELF-HEALING
   └─ Detect failures (FLAW #4)
   └─ Apply strategies (Self-Healer - FLAW #7)
   └─ Update registry

5. TRAIN & IMPROVE
   └─ Collect feedback
   └─ Retrain model (FLAW #9)
   └─ Enhance patterns
```

---

## ✅ Plugin Verification Checklist

- [ ] Python 3.11+ installed
- [ ] All dependencies in requirements.txt
- [ ] config.json or prism_config.json created
- [ ] .env file with credentials (never committed)
- [ ] `prism preflight` passes
- [ ] Can execute basic commands
- [ ] IDE integration working (if applicable)
- [ ] Tests passing (`pytest tests/ -v`)

---

## 📚 Common Use Cases

### Use Case 1: IDE Quick Test Generation
```
1. Open IDE → Tools menu → PRISM → Start Shadow Coding
2. Browser opens → Perform test scenario
3. Close browser → Generated files appear in project
4. Run with existing test framework
```

### Use Case 2: CI/CD Pipeline Integration
```bash
# In GitHub Actions / GitLab CI / Jenkins
- name: Setup PRISM
  run: |
    pip install -r requirements.txt
    playwright install chromium

- name: Learn Patterns
  run: python main.py workflow run --file workflows/scan_learn.yaml

- name: Generate & Run Tests
  run: python main.py workflow run --file workflows/generate_test.yaml
```

### Use Case 3: Local Development
```bash
# Terminal 1: Start your app
npm start

# Terminal 2: Use PRISM
prism shadow --url http://localhost:3000
```

---

## 🆘 Troubleshooting

### "Module not found" Error
```bash
# Ensure PRISM is in PYTHONPATH
export PYTHONPATH="${PYTHONPATH}:/path/to/prism"

# Or install in development mode
pip install -e /path/to/prism
```

### "Browser not found" Error
```bash
# Install Chromium
playwright install chromium
```

### "Config not found" Error
```bash
# Ensure prism_config.json exists
# Or set environment variable
export PRISM_CONFIG=/path/to/prism_config.json
```

### Tests Failing
```bash
# Run preflight check
python main.py preflight

# Check dependencies
pip list | grep -E "playwright|pytest|numpy|catboost"
```

---

## 📖 Next Steps

1. Choose your integration method above
2. Follow the setup steps for your method
3. Run preflight check: `python main.py preflight`
4. Try example workflow: `python main.py workflow run --file examples/workflows/basic_workflow.yaml`
5. Integrate with your IDE or CI/CD pipeline
6. Start using PRISM for test automation!

---

## 📞 Support

- **Issues**: https://github.freewheel.tv/kdhamo798/prism/issues
- **Email**: karthickdaran@gmail.com
- **Documentation**: See README.md

Happy testing! 🚀
