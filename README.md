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

### Phase 2: Runtime Test Generation (Shadow Coding)
When you use the app:
1. PRISM **records** your interactions (clicks, typing, navigation)
2. **Generates** test code that matches your learned style (not generic)
3. **Ranks locators** intelligently using the ML model (best selector for each element)
4. **Self-heals** broken tests automatically (finds alternatives when selectors break)

**Result**: Generated tests that feel like your team wrote them, not by an automated tool.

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
python main.py workflow run --file examples/workflows/basic_workflow.yaml --step scan_app
```
This analyzes your repository and stores findings in `data/knowledge_base.json`

### 3. Learn Patterns
```bash
python main.py workflow run --file examples/workflows/basic_workflow.yaml --step learn_patterns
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
       │ FLAW #1: Scanner                       │
       │  └─ Parses all code (Python AST,      │
       │     JS/TS/Java/C# regex)              │
       │  └─ Extracts: functions, classes,     │
       │     imports, testing patterns         │
       │                                        │
       │ FLAW #2: Learner                       │
       │  └─ Analyzes patterns from scanning   │
       │  └─ Builds knowledge base JSON        │
       │  └─ Pre-trains ML model               │
       │                                        │
       │ OUTPUT: knowledge_base.json + ML model│
       └────────────────┬─────────────────────┘
                        │
       ┌────────────────▼─────────────────────┐
       │  PHASE 2: RUNTIME TEST GENERATION    │
       │  Shadow Coding + Self-Healing        │
       ├─────────────────────────────────────┤
       │ FLAW #6: Shadow Coder                │
       │  └─ Records your browser actions    │
       │  └─ Transforms raw recording        │
       │  └─ Applies learned conventions     │
       │                                       │
       │ FLAW #9: ML Ranker                   │
       │  └─ 24-feature ML model              │
       │  └─ Ranks locators by confidence    │
       │  └─ Chooses best selector per elem  │
       │                                       │
       │ FLAW #7: Self-Healer                 │
       │  └─ Locator broke? Finds alternatives│
       │  └─ 6-strategy pipeline             │
       │  └─ Updates registry for next time  │
       │                                       │
       │ OTHER: Workflow Engine (10 FLAWs)   │
       └────────────────┬─────────────────────┘
                        │
       ┌────────────────▼─────────────────────┐
       │ OUTPUT: Generated Test Files         │
       │ • {entity}_UI.py (page object)       │
       │ • {entity}_Locators.py (selectors)   │
       │ • {entity}_test.py (test scaffold)   │
       │ • Base_page.py (shared helpers)      │
       │ • {entity}_Data.json (test data)     │
       └─────────────────────────────────────┘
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
│   ├── scanner/               ← FLAW #1: Code Scanner
│   │   ├── code_parser.py     (1,381 lines - multi-language parser)
│   │   ├── pattern_extractor.py (extract naming/testing/UI patterns)
│   │   ├── framework_detector.py (detect frameworks)
│   │   ├── app_scanner.py     (orchestrator)
│   │   └── __init__.py
│   │
│   ├── learner/               ← FLAW #2: Pattern Learner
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
1. `scan_app` - Scan repository for code patterns
2. `learn_patterns` - Analyze patterns and build knowledge base
3. `generate_tests` - Generate test code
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
python main.py workflow run --file examples/workflows/basic_workflow.yaml --step scan_app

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

### Step Types

| Type | Purpose | Phase |
|------|---------|-------|
| `scan` | Scan repository code | 1 |
| `learn` | Build knowledge base | 1 |
| `generate` | Generate test code | 1 |
| `shadow_code` | Record browser interactions | 2 |
| `train_model` | Train ML model | 2 |
| `run_tests` | Execute tests | 2 |
| `heal_failures` | Auto-fix failed tests | 2 |
| `export` | Export results | 2 |

---

## 📚 The 10 Core Components (FLAWs)

| # | Name | Phase | What it Does |
|---|------|-------|-------------|
| **1** | **Scanner** | Phase 1 | Scans repository code, extracts functions/classes/patterns |
| **2** | **Learner** | Phase 1 | Analyzes patterns, builds knowledge base, trains ML model |
| **3** | *Code Generator* | Phase 2 | (Future: enhanced code generation) |
| **4** | *Failure Detector* | Phase 2 | (Future: failure detection) |
| **5** | *Registry Manager* | Phase 2 | (Future: registry management) |
| **6** | **Shadow Coder** | Phase 2 | Records browser interactions, generates test code |
| **7** | **Self-Healer** | Phase 2 | Auto-fixes broken locators using 6-strategy pipeline |
| **8** | *Assertion Generator* | Phase 2 | (Future: test assertions) |
| **9** | **ML Ranker** | Phase 2 | Ranks locators using 24-feature ML model |
| **10** | **Workflow Engine** | Both | Orchestrates all steps, runs workflows from YAML |

### Implementation Status
✅ FLAW #1: Scanner (1,381 lines - full multi-language support)  
✅ FLAW #2: Learner (1,255 lines - complete pattern analysis)  
✅ FLAW #6: Shadow Coder (refactored from legacy code)  
✅ FLAW #7: Self-Healer (6-strategy healing pipeline)  
✅ FLAW #9: ML Ranker (CatBoost with 24 features)  
✅ FLAW #10: Workflow Engine (orchestrates all steps)  
⏳ FLAW #3-5, #8: (Future implementation)

---

## ❓ Common Questions

**Q: Do I need to scan my code to use PRISM?**  
A: No, PRISM works without scanning. Scanning just enables style matching.

**Q: Can I mix languages?**  
A: Yes! Python + Java + TypeScript all work together.

**Q: Where are passwords stored?**  
A: In `.env` file (in `.gitignore`). Never commit it.

**Q: Does the ML model need GPU or internet?**  
A: No. CatBoost runs on CPU only, 100% offline, no cloud.

---

## 📞 Support & Community

- **Issues**: Report bugs at https://github.com/Karthick2507/prism/issues
- **Email**: karthickdaran@gmail.com

---

## 🎉 Get Started!

You're all set! Follow the Quick Start above to begin using PRISM. 🚀
