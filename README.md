# PRISM: Intelligent Test Automation Plugin

> **P**attern-driven **R**ecognition for **I**ntelligent **S**hadow code and **M**odel-based Automation

A sophisticated test automation plugin that learns your codebase conventions, records user interactions, and generates tests that match your project's coding standards. Completely offline, no cloud dependencies, works as a plugin or CLI.

---

## 🎯 What is PRISM? (In Plain English)

PRISM is a **two-phase intelligent test automation system**:

### Phase 1: Pre-Processing (Scan → Learn)
Before shadow coding starts, PRISM analyzes your entire repository to understand:
- **Code patterns**: How you name things (snake_case vs camelCase)
- **Testing frameworks**: pytest, Jest, Playwright, etc.
- **UI locator strategies**: CSS selectors, XPath, IDs, etc.
- **Best practices**: Your team's conventions and patterns
- **Framework detection**: Django, Flask, React, Angular, etc.

This knowledge gets stored in a **knowledge base** (JSON) and **ML model** (pre-trained CatBoost).

### **WHEN to Scan**

1. **Initial Setup**
   - First time analyzing application
   - New feature added to app
   - Major UI redesign
   - Quarterly refresh

2. **Scheduled**
   - Daily/weekly automated scan
   - CI/CD pipeline trigger
   - After deployment

3. **On-Demand**
   - User requests new tests
   - New test suite needed
   - Regression test preparation

### **WHY Scan**

```
Problem: Manual locator creation is:
  ✗ Time-consuming (hours per page)
  ✗ Error-prone (typos, wrong selectors)
  ✗ Unmaintainable (breaks with UI changes)
  ✗ Not scalable (1000s of elements)

Solution: Automated scanning discovers:
  ✅ All interactive elements automatically
  ✅ Generates optimized locators
  ✅ Stores in registry for reuse
  ✅ Scales to 1000s of elements
```

### **WHEN to Learn**

1. **After Scan**
   - Analyze newly scanned locators
   - Extract patterns from large apps

2. **Periodic**
   - Analyze test execution history
   - Learn from failure patterns
   - Extract emerging patterns

3. **Before ML Training**
   - Prerequisite for FLAW #3 ML model
   - Pattern analysis needed for features

### **WHY Learn**

```
Scan generates raw locators.
Learn extracts PATTERNS:

Raw: 100 ID selectors, 50 CSS, 30 XPath
Learn: "ID selectors are most reliable"

Raw: button_login, button_register, button_submit
Learn: "Buttons use button_* naming pattern"

Raw: Mixed success rates
Learn: "ID > CSS > XPath success hierarchy"
```

### Phase 2: Runtime Test Generation (Shadow Coding)
When you use the app:
1. PRISM **records** your interactions (clicks, typing, navigation)
2. **Generates** test code that matches your learned style (not generic)
3. **Ranks locators** intelligently using the ML model (best selector for each element)
4. **Self-heals** broken tests automatically (finds alternatives when selectors break)

**Result**: Generated tests that feel like your team wrote them, not by an automated tool.

### **WHY Generate**

```
Learn extracts patterns.
Generate creates TEST CODE using best patterns:

Before (Manual):
  - Write 1000s of test lines
  - 50+ hours per 50-page app
  - Prone to errors
  - Hard to maintain

After (Auto-generate):
  - Generated in minutes
  - Follows best patterns
  - Uses ML rankings
  - Self-maintaining
```
---


## 🚀 Quick Start (5 Minutes)

### 1. Install Dependencies
```bash
cd PRISM
python -m venv venv
source venv/bin/activate      # Mac/Linux
# or: venv\Scripts\activate    # Windows

pip install -r requirements.txt
playwright install chromium
```

### 2. Scan Your Code
```bash
python main.py workflow run --file examples/workflows/basic_workflow.yaml --step scan
```
This analyzes your repository and stores findings in `data/knowledge_base.json`

### 3. Learn Patterns
```bash
python main.py workflow run --file examples/workflows/basic_workflow.yaml --step learn
```
Now PRISM understands your code conventions and style.

### 4. Try Shadow Coding
```bash
python main.py shadow --url https://yourapp.com
```
A browser opens. Do some actions. Close it. PRISM generates test files.

---

## 🏗️ How the Architecture Works

```
┌─────────────────────────────────────────────────────────────┐
│ INPUT: Your Repository                                      │
│ (Python/TypeScript/Java/C# code with ~15,000 lines)         │
└──────────────────────────┬──────────────────────────────────┘
                           │
       ┌───────────────────▼────────────────────┐
       │  PHASE 1: PRE-PROCESSING               │
       │  Scan → Learn → Build Knowledge Base   │
       ├────────────────────────────────────────┤
       │ #1: Scanner                            │
       │  └─ Parses all code (Python AST,       │
       │     JS/TS/Java/C# regex)               │
       │  └─ Extracts: functions, classes,      │
       │     imports, testing patterns          │
       │                                        │
       │ #2: Learner                            │
       │  └─ Analyzes patterns from scanning    │
       │  └─ Builds knowledge base JSON         │
       │  └─ Pre-trains ML model                │
       │                                        │
       │ OUTPUT: knowledge_base.json + ML model │
       └────────────────┬───────────────────────┘
                        │
       ┌────────────────▼─────────────────────┐
       │  PHASE 2: RUNTIME TEST GENERATION    │
       │  Shadow Coding + Self-Healing        │
       ├──────────────────────────────────────┤
       │ #3: Shadow Coder                     │
       │  └─ Records your browser actions     │
       │  └─ Transforms raw recording         │
       │  └─ Applies learned conventions      │
       │                                      │
       │ #4: ML Ranker                        │
       │  └─ 24-feature ML model              │
       │  └─ Ranks locators by confidence     │
       │  └─ Chooses best selector per elem   │
       │                                      │
       │ #5: Self-Healer                      │
       │  └─ Locator broke? Finds alternatives│
       │  └─ 6-strategy pipeline              │
       │  └─ Updates registry for next time   │
       │                                      │
       │                                      │
       └────────────────┬─────────────────────┘
                        │
       ┌────────────────▼─────────────────────┐
       │ OUTPUT: Generated Test Files         │
       │ • {entity}_UI.py (page object)       │
       │ • {entity}_Locators.py (selectors)   │
       │ • {entity}_test.py (test scaffold)   │
       │ • Base_page.py (shared helpers)      │
       │ • {entity}_Data.json (test data)     │
       └──────────────────────────────────────┘
```

### **Shadow Coding (Recording-Based)**

```
┌─────────────────────────────────────────────────┐
│ User Interacts with Application (Live)          │
└─────────────────────────────────────────────────┘
              ↓
        ┌──────────────────┐
        │  PLAYWRIGHT REC  │  Record interactions
        │                  │  Capture events
        └──────────────────┘
              ↓
        ┌──────────────────┐
        │  LOCATOR EXTRACT │  Generate alternatives
        │                  │  Rank with ML (optional)
        └──────────────────┘
              ↓
        ┌──────────────────┐
        │  CODE GENERATE   │  Create test code
        │                  │  From recorded events
        └──────────────────┘
              ↓
        Test Code (5 languages)
```
---

## 📂 Repository Structure (What Goes Where)

```
PRISM/
├── main.py                     ← Entry point for all commands
├── config.json                 ← Settings (URLs, timeouts, browser)
├── requirements.txt
├── pytest.ini
│
├── prism/                      ← Main source code
│   ├── scanner/               ← 1: Code Scanner
│   │   ├── code_parser.py     (1,381 lines - multi-language parser)
│   │   ├── pattern_extractor.py (extract naming/testing/UI patterns)
│   │   ├── framework_detector.py (detect frameworks)
│   │   ├── app_scanner.py     (orchestrator)
│   │   └── __init__.py
│   │
│   ├── learner/               ← #2: Pattern Learner
│   │   ├── pattern_analyzer.py (analyze patterns from scan)
│   │   ├── knowledge_builder.py (build knowledge base)
│   │   ├── model_prewarmup.py (train ML model)
│   │   ├── code_learner.py    (orchestrator)
│   │   └── __init__.py
│   │
│   ├── cli/
│   │   └── workflow/
│   │       ├── handlers.py    ← All workflow step handlers
│   │       ├── engine.py      ← Workflow orchestration
│   │       └── parser.py      ← YAML workflow parsing
│   │
│   ├── core/
│   │   ├── ml/                ← ML feature extraction & training
│   │   ├── logging/           ← Custom logging
│   │   └── config/            ← Config loading
│   │
│   └── __init__.py
│
├── data/                       ← Generated outputs
│   ├── knowledge_base.json     (learned patterns from Phase 1)
│   ├── scanned_files.json      (file scan results)
│   └── locators/               (ML model training data)
│
├── examples/
│   └── workflows/
│       └── basic_workflow.yaml ← Example workflow showing all steps
│
├── tests/
│   ├── test_scanner.py         ← Scanner tests (8 test groups)
│   └── conftest.py
│
└── README.md                   ← You are here
```

---

## 🔧 Installation & Setup (Detailed)

### Requirements
- **Python 3.11+** (3.12 recommended)
- **pip** (comes with Python)
- **Git** (optional, only needed if cloning)

### Step-by-Step Setup

**1. Clone the repo**
```bash
git clone https://github.com/Karthick2507/prism.git
cd prism
```

**2. Create virtual environment** (keeps your system clean)
```bash
python3.11 -m venv venv
```

**3. Activate it**
```bash
# Mac / Linux
source venv/bin/activate

# Windows
venv\Scripts\activate
```

After activation, you should see `(venv)` in your terminal.

**4. Install dependencies**
```bash
pip install --upgrade pip
pip install -r requirements.txt
```

**5. Install browser** (one-time)
```bash
playwright install chromium
```

**6. Verify installation**
```bash
python main.py preflight
```

If you see `Preflight OK.` you're ready.

---

## 📦 Dependencies Overview

PRISM has the following key dependencies:

**Browser Automation:**
- `playwright` - Browser automation for recording
- `pytest-playwright` - Playwright integration with pytest

**Testing:**
- `pytest` - Test framework

**Machine Learning:**
- `numpy` - Numerical operations
- `scikit-learn` - ML algorithms (self-healing baseline)
- `catboost` - Gradient Boosting model for locator ranking (Phase 2)
- `joblib` - Model serialization
- `skl2onnx` - Export sklearn models to ONNX
- `onnxruntime` - Run ONNX models locally (CPU-only, no cloud)

**Data Processing:**
- `pyyaml` - YAML file parsing (workflows, data)
- `openpyxl` - Excel file reading
- `python-docx` - Word document parsing
- `python-pptx` - PowerPoint parsing
- `pydantic` - Configuration validation

**Configuration:**
- `python-dotenv` - Load secrets from `.env`

**Logging:**
- `colorlog` - Colored console output

All dependencies are in `requirements.txt` and installed with:
```bash
pip install -r requirements.txt
```

---

## ⚙️ Configuration

### config.json — Non-Secret Settings
Located at `config.json` in project root:

```json
{
  "default_env": "stg",
  "environments": {
    "stg":  { "base_url": "https://yourapp.stg.com" },
    "prod": { "base_url": "https://yourapp.com" }
  },
  "browser": {
    "default": "chromium",
    "headless": false
  },
  "self_healing": {
    "enabled": true,
    "min_confidence": 0.75,
    "max_attempts": 3
  },
  "shadow_coding": {
    "session_dir": "data/shadow_sessions",
    "auto_assertions": true
  }
}
```

### .env — Secrets (Never Commit!)
Create `.env` file in project root:

```ini
APP_USERNAME=your_username
APP_PASSWORD=your_password
BEARER_TOKEN=your_api_token
SLACK_WEBHOOK_URL=https://hooks.slack.com/services/YOUR/WEBHOOK
```

**This file is in `.gitignore` — never commit it.**

### Environment Selection
Priority order (highest wins):
```bash
python main.py ui --env=prod          # 1. CLI flag
# or set environment variable
export ASTRA_ENV=prod
# or uses default from config.json    # 2. Config file
```

---

## 🔄 Workflow System

PRISM uses YAML-based workflows to orchestrate test automation steps. Workflows define a sequence of operations that execute in order or in parallel.

### Available Workflows

**Basic Workflow** (`examples/workflows/basic_workflow.yaml`)
Complete end-to-end workflow:
1. `scan` - Scan repository for code patterns
2. `learn` - Analyze patterns and build knowledge base
3. `generate` - Generate test code
4. `shadow_code` - Record browser interactions
5. `train_model` - Train ML model for locator ranking
6. `run_tests` - Execute generated tests
7. `heal_failures` - Auto-fix broken tests
8. `export_results` - Export results as JSON

### Running Workflows

```bash
# Run entire workflow
python main.py workflow run --file examples/workflows/basic_workflow.yaml

# Run specific step
python main.py workflow run --file examples/workflows/basic_workflow.yaml --step scan

# Run with environment
python main.py workflow run --file examples/workflows/basic_workflow.yaml --env prod
```

### Workflow Structure

```yaml
name: Workflow Name
version: 1.0.0
description: What this workflow does
execution_mode: sequential  # or parallel

steps:
  - name: step_name
    type: scan|learn|generate|shadow_code|train_model|run_tests|heal_failures|export
    description: Step description
    params:
      key: value
    timeout: 3600
    depends_on:
      - other_step
```


## 🔌 Plugin Setup

PRISM can be integrated as:
- **CLI Tool** - Local command-line usage
- **VS Code Extension** - IDE integration
- **JetBrains Plugin** - PyCharm/IntelliJ integration
- **Python Package** - Direct Python API
- **pytest Plugin** - Test framework integration
- **Docker Container** - Containerized deployment

See **[PLUGIN_SETUP.md](PLUGIN_SETUP.md)** for detailed instructions on setting up PRISM as a plugin for your IDE or workflow.

---

## 🎉 Get Started!

You're all set! Follow the Quick Start above to begin using PRISM. 🚀
