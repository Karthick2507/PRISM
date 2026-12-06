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

**Result**: Generated tests that feel like your team wrote them, not an automated tool.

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

## 🔍 FLAW #1: Scanner (Code Parser)

**Location**: `prism/scanner/code_parser.py` (1,381 lines)

### What It Does
Parses your repository to extract:
- **Functions**: Name, parameters, decorators, type hints
- **Classes**: Name, base classes, methods, properties
- **Imports**: Which frameworks are used
- **Code structure**: Organization, hierarchy, complexity

### Supported Languages
- Python (AST-based, most accurate)
- JavaScript / TypeScript (regex + heuristics)
- Java (regex + pattern matching)
- C# / .NET (regex + pattern matching)

### Example Usage
```python
from prism.scanner import AppScanner

scanner = AppScanner()
result = scanner.scan_repository("/path/to/repo")

print(f"Files found: {result.total_files_scanned}")
print(f"Functions: {len(result.functions)}")
print(f"Classes: {len(result.classes)}")
print(f"Frameworks: {result.frameworks_found}")
```

### Output
```json
{
  "functions": ["login", "create_user", "fetch_data"],
  "classes": ["UserManager", "Database", "API"],
  "imports": ["pytest", "django", "playwright"],
  "metrics": {
    "total_lines": 15438,
    "avg_function_length": 24,
    "code_complexity": 2.1
  }
}
```

---

## 🧠 FLAW #2: Learner (Pattern Analysis)

**Location**: `prism/learner/code_learner.py` (450 lines total)

### What It Does
Analyzes patterns from Scanner output to understand:
- **Naming conventions**: snake_case, camelCase, PascalCase
- **Testing frameworks**: pytest, Jest, unittest, etc.
- **UI patterns**: CSS selectors, XPath, getByRole, etc.
- **Code quality**: Density, organization, testing level
- **Anomalies**: Inconsistencies in your code

### Example Output (knowledge_base.json)
```json
{
  "naming_conventions": {
    "functions": "snake_case",
    "classes": "PascalCase",
    "constants": "CONSTANT_CASE",
    "confidence": 0.95
  },
  "testing_frameworks": ["pytest", "playwright"],
  "ui_conventions": {
    "preferred_locators": ["data-testid", "getByRole"],
    "selector_strategy": "modern",
    "confidence": 0.88
  },
  "frameworks": {
    "app": ["django", "rest_framework"],
    "ui": ["react", "playwright"],
    "testing": ["pytest"]
  },
  "metrics": {
    "code_density": 100,
    "organization_quality": 85,
    "testing_level": 100
  }
}
```

### How to Use
```python
from prism.learner import CodeLearner
from prism.scanner import AppScanner

# Step 1: Scan
scanner = AppScanner()
scan_result = scanner.scan_repository("/path/to/repo")

# Step 2: Learn
learner = CodeLearner(scan_result)
knowledge_base = learner.learn_from_codebase()

# Step 3: Use knowledge
print(learner.get_summary())
```

---

## 🌙 FLAW #6: Shadow Coder

**Location**: `prism/cli/shadow_coding/` (refactored)

### What It Does
Records your browser interactions and transforms them into test code:

```
Your actions (click, type, navigate)
           ↓
Playwright codegen (raw Python)
           ↓
Parse & classify (identify login, form, submission, etc.)
           ↓
Apply learned conventions (use YOUR style, not generic)
           ↓
Generate 5-6 files ready to run
```

### Usage
```bash
python main.py shadow --url https://yourapp.stg.com
```

**What happens**:
1. Browser opens at your URL
2. Do your test scenario (login, navigate, fill form, submit, etc.)
3. Close the browser
4. PRISM generates files in `data/shadow_sessions/{timestamp}/`

### Generated Files
| File | Purpose | Re-recordable? |
|------|---------|----------------|
| `{entity}_UI.py` | Page object with actions | Yes ✓ |
| `{entity}_Locators.py` | CSS/XPath selectors | Yes ✓ |
| `{entity}_test.py` | Test scaffold | Yes ✓ |
| `Base_page.py` | Shared helpers (login, wait) | No ✗ (preserve your edits) |
| `{entity}_Data.json` | Test data you entered | Yes ✓ |

### Example Generated Code
```python
# videos_UI.py
from Base_page import BasePage

class Videos(BasePage):
    def create_videos(self, od_name, headers, videos_list):
        """Create videos with given data."""
        self.mrm_login(od_name)
        self.page.locator("[data-testid='create-btn']").click()
        
        for video in videos_list:
            self.page.fill("[data-testid='title']", video['title'])
            self.page.fill("[data-testid='description']", video['desc'])
        
        self.page.click("[data-testid='submit']")
```

---

## 🔧 FLAW #7: Self-Healer (Locator Healing)

**Location**: `prism/core/self_healing/`

### The Problem
Web apps change. Selectors break.
- CSS class renamed → XPath fails
- ID changed → locator broken
- DOM restructured → old selector useless

### The Solution: 6-Strategy Healing Pipeline
When a locator fails:

```
1. Exact ID match       → confidence 0.99
2. Exact name match     → confidence 0.95
3. Aria-label semantic  → confidence up to 0.95
4. CSS class overlap    → confidence up to 0.85
5. DOM position/nth     → confidence 0.65–0.70
6. Historical variants  → confidence 0.55–0.75
           ↓
    ML Re-ranker (blend heuristic + ML scores)
           ↓
    Best candidate > 0.75 threshold?
    YES → update registry, test continues
    NO  → test fails with clear error
```

### Usage
```bash
python main.py heal --test-file tests/test_videos.py
```

Healer automatically runs during test execution.

---

## 🤖 FLAW #9: ML Ranker (Locator Ranking)

**Location**: `prism/learner/model_prewarmup.py`

### The Model
- **Algorithm**: CatBoost (Gradient Boosting)
- **Features**: 24 engineered features
- **Deployment**: Local CPU-only (no cloud needed)
- **Training data**: Auto-collected from healing events

### 24 Features
```
Locator type (1-4):        locator_type_id, is_id, is_css, is_xpath
Locator properties (5):    locator_length, normalized_length, specificity_score, 
                           specificity_level, attribute_count
Selector complexity (3):   unique_selectors, hierarchy_depth, hierarchy_complexity
Text-based (3):           contains_text, text_specificity, contains_position
Position-based (2):       position_reliance, has_data_attributes
Attributes (1):           has_aria_attributes
History (5):              success_history, failure_rate, locator_age_days, 
                          age_normalized, page_stability, element_visible
```

### Training Pipeline
```bash
# 1. Run tests (healing events create training data)
pytest tests/ -n auto

# 2. Train model on collected data
python main.py train --min-samples 50

# 3. Model improves over time
```

### Pre-Training from Knowledge Base
When you run `learn_patterns`, the learner automatically:
1. Extracts your preferred locators from code
2. Creates synthetic training data
3. Pre-trains the model
4. Saves to `data/models/prism_ml_model.pkl`

---

## 📋 Workflow System (FLAW #10)

**Location**: `prism/cli/workflow/`

### How Workflows Work
Workflows are **YAML files** that define a sequence of steps:

```yaml
name: "Complete Test Automation"
version: 1.0.0
execution_mode: sequential  # or parallel

steps:
  - name: scan_app
    type: scan
    params:
      url: "http://localhost:3000"
  
  - name: learn_patterns
    type: learn
    depends_on: [scan_app]
  
  - name: generate_tests
    type: generate
    depends_on: [learn_patterns]
  
  - name: run_tests
    type: run_tests
    depends_on: [generate_tests]
```

### Available Step Types
| Type | FLAW | What it does |
|------|------|-------------|
| `scan` | #1 | Scan repository code |
| `learn` | #2 | Build knowledge base |
| `generate` | #3 | Generate test code |
| `shadow_code` | #6 | Record & generate via browser |
| `train_model` | #9 | Train ML ranking model |
| `run_tests` | - | Execute generated tests |
| `heal_failures` | #7 | Auto-fix broken tests |
| `export` | - | Export results (JSON/HTML) |

### Running Workflows
```bash
# Run specific step
python main.py workflow run --file examples/workflows/basic_workflow.yaml --step scan_app

# Run entire workflow
python main.py workflow run --file examples/workflows/basic_workflow.yaml

# Run with specific environment
python main.py workflow run --file basic.yaml --env prod
```

### Example Workflow Output
```
✓ Step 'scan_app' completed (45s)
  - 108 files scanned
  - 553 functions found
  - 137 classes found

✓ Step 'learn_patterns' completed (12s)
  - Knowledge base built
  - Naming conventions: snake_case
  - Frameworks: django, pytest, playwright

✓ Step 'generate_tests' completed (8s)
  - Generated 23 test files
✓ Step 'run_tests' completed (67s)
  - 23 tests passed
```

---

## 📊 Testing

### Run All Tests
```bash
pytest tests/ -v
```

### Run Specific Test Group
```bash
# Scanner tests
pytest tests/test_scanner.py::TestCodeParser -v

# Learner tests  
pytest tests/test_learner.py -v

# Specific test
pytest tests/test_scanner.py::TestCodeParser::test_parse_python -v
```

### Test Coverage
```bash
pytest --cov=prism tests/
```

### Available Test Groups
- `TestCodeParser`: Multi-language parsing (Python AST, JS/TS/Java/C# regex)
- `TestPatternExtractor`: Naming convention, testing pattern detection
- `TestFrameworkDetector`: Framework detection (pytest, Jest, Django, etc.)
- `TestAppScanner`: Repository scanning, file metrics

---

## 🚀 Usage Workflows (Step-by-Step)

### Workflow A: Learn from Existing Code
```bash
# 1. Scan your repository
python main.py workflow run \
  --file examples/workflows/basic_workflow.yaml \
  --step scan_app

# Output: data/knowledge_base.json with learned patterns

# 2. View what was learned
python main.py info --knowledge-base data/knowledge_base.json
```

### Workflow B: Generate Tests via Shadow Coding
```bash
# 1. Make sure knowledge base exists (from Workflow A)

# 2. Record a session
python main.py shadow --url https://yourapp.stg.com

# 3. Generated files appear in:
#    data/shadow_sessions/{timestamp}/

# 4. Copy generated files to your test folder
cp data/shadow_sessions/20250206-143210/*.py tests/

# 5. Run the tests
pytest tests/test_videos.py -v
```

### Workflow C: Continuous Improvement (Test → Heal → Train)
```bash
# 1. Run your tests (healing events get recorded)
pytest tests/ -n auto

# 2. Train the ML model on new healing data
python main.py train --min-samples 50

# 3. Next test runs use improved model
#    (better locator ranking, fewer false failures)
```

---

## 📁 Working with Generated Code

### Understanding Page Objects
```python
# videos_UI.py generated by shadow coder
from Base_page import BasePage

class Videos(BasePage):
    """Page object for Videos management."""
    
    def create_videos(self, od_name, headers, videos_list):
        """Create videos - called from test."""
        self.mrm_login(od_name)                    # From Base_page
        self.click_create_button()                 # Custom helper
        
        for video in videos_list:
            self.fill_video_form(video)
        
        self.submit_form()
```

### Understanding Locators
```python
# videos_Locators.py - all selectors in one place
from playwright.sync_api import Page

class VideoLocators:
    CREATE_BUTTON = "[data-testid='create-btn']"
    TITLE_INPUT = "[data-testid='title']"
    SUBMIT_BUTTON = "[data-testid='submit']"
```

### Understanding Test Data
```json
{
  "MRM": [
    {
      "Videos": [
        {
          "title": "Introduction to Python",
          "description": "Learn the basics...",
          "duration": "45 mins"
        }
      ]
    }
  ]
}
```

### Writing a Test
```python
# test_videos.py
import json
from pathlib import Path
from Videos_UI import Videos

def test_create_video(page):
    """Test creating a new video."""
    # Load test data
    data = json.loads(Path("videos_Data.json").read_text())
    videos = data["MRM"][0]["Videos"]
    
    # Initialize page object
    vids = Videos(page)
    
    # Run actions
    vids.create_videos(
        od_name="MyNetwork",
        headers={},
        videos_list=videos
    )
    
    # Assert (page object usually has these built-in)
    assert vids.is_success_message_shown()
```

---

## 🔧 Development Guide

### Project Layout for Developers
```
prism/
├── scanner/          ← Add new language parsers here
├── learner/          ← Add pattern analysis logic here
├── core/             ← Add ML features, config, logging
├── cli/              ← Add new CLI commands/handlers
└── __init__.py       ← Exports public API
```

### Adding a New Language Parser
1. **Create parser** in `prism/scanner/code_parser.py`
   - Implement `_parse_ruby()`, `_parse_golang()`, etc.
   - Return `ParsedFile` with functions, classes, imports

2. **Add to language registry** in `AppScanner.scan_repository()`

3. **Add tests** in `tests/test_scanner.py`

4. **Update README** to list new language

### Adding a New Workflow Step Type
1. **Create handler** in `prism/cli/workflow/handlers.py`
   ```python
   def handle_new_step(step_config, ctx):
       """Handler for 'new_step' type."""
       params = step_config.get('params', {})
       # do work
       return {'status': 'success', 'output': {...}}
   ```

2. **Register handler** in `workflow/engine.py`
   ```python
   HANDLERS = {
       'new_step': handle_new_step,
       ...
   }
   ```

3. **Add tests** in `tests/test_workflow.py`

### Adding a New CLI Command
1. **Create command class** in `prism/cli/commands/`
2. **Register in** `main.py` command dispatcher
3. **Add help text** and options
4. **Add tests**

---

## 📊 Performance & Metrics

### Typical Performance on PRISM Repo
- **Scan time**: 2-3 seconds (108 files)
- **Learn time**: 1-2 seconds (pattern analysis)
- **Generate time**: 1-2 seconds (per shadow session)
- **ML model training**: 10-30 seconds (50+ training samples)
- **Test execution**: 5-10 seconds (23 tests parallel)

### Scaling (Expected)
| Metric | <1K files | <10K files | <100K files |
|--------|-----------|-----------|------------|
| Scan time | <1s | 5-10s | 30-60s |
| Learn time | <1s | 2-3s | 5-10s |
| Generate time | 1-2s | 1-2s | 1-2s |

### Memory Usage
- **Scanner**: ~100MB (lexing/parsing)
- **Learner**: ~50MB (pattern analysis)
- **ML model**: ~20MB (trained CatBoost)
- **Knowledge base**: ~5MB (JSON)

---

## ⚠️ Troubleshooting

### "Module not found" error
```bash
# Ensure venv is activated
source venv/bin/activate

# Reinstall dependencies
pip install -r requirements.txt
```

### Playwright browser not found
```bash
playwright install chromium
```

### "No knowledge base found"
```bash
# Run learning first
python main.py workflow run \
  --file examples/workflows/basic_workflow.yaml \
  --step scan_app && learn_patterns
```

### Generated code has wrong style
```bash
# Update knowledge base by scanning your actual test framework
python main.py learn --scan path/to/your/tests
```

### Locators keep breaking in tests
```bash
# Train the ML model with more data
python main.py train --min-samples 100
```

### "Permission denied" errors
```bash
# Check file permissions
chmod +x main.py
# Or run with python explicitly
python main.py workflow run ...
```

---

## 🎓 Key Concepts

### Two-Phase Architecture
- **Phase 1 (Offline)**: Scan code once, learn patterns, pre-train ML model
- **Phase 2 (Runtime)**: Use learned knowledge to generate & heal tests during execution

### Knowledge Base
- **What**: JSON file with learned conventions, patterns, metrics
- **Where**: `data/knowledge_base.json`
- **Why**: Enables consistent code generation matching your team's style
- **How**: Built by Learner from Scanner output

### ML Model (CatBoost)
- **What**: Gradient Boosting classifier with 24 features
- **Why**: Ranks locators intelligently (choose best selector for each element)
- **Training**: Auto-updated with healing event data
- **Deployment**: 100% local, CPU-only, no cloud

### Self-Healing Pipeline
- **What**: 6-strategy approach to fix broken locators
- **When**: Triggered when a test selector fails
- **How**: Tries alternatives (ID, name, aria, class, DOM position, history)
- **Outcome**: Test continues without code changes

---

## 🛣️ Future Roadmap

### Phase 3+ Enhancements
- ✅ FLAW #1-2, #6-7, #9-10 (Phase 3 complete)
- ⏳ FLAW #3: Advanced code generation
- ⏳ FLAW #4: Failure detection patterns
- ⏳ FLAW #5: Registry management UI
- ⏳ FLAW #8: Smart assertion generation
- ⏳ Support for more languages (Ruby, Go, Kotlin)
- ⏳ Cloud-optional deployment (AWS Lambda, GCP Functions)
- ⏳ IDE plugins (VS Code, JetBrains)
- ⏳ Dashboard UI for metrics & ML model performance

---

## ❓ Common Questions

**Q: Do I need to scan my code to use PRISM?**  
A: No, PRISM works without scanning. Scanning just enables style matching.

**Q: Can I mix languages in one test?**  
A: Yes! Python UI test + Java API test + TypeScript assertions all work together.

**Q: What if I re-record the same entity?**  
A: `{entity}_UI.py` gets overwritten. `Base_page.py` is **never** overwritten (your edits are safe).

**Q: Does the ML model need GPU or internet?**  
A: No. CatBoost runs on CPU only, 100% offline, no cloud.

**Q: Where are passwords stored?**  
A: In `.env` file (in `.gitignore`). Never commit it.

**Q: Can I use PRISM with existing tests?**  
A: Yes! PRISM generates new tests that work alongside existing ones.

**Q: How do I add a new test role?**  
A: Edit `prism/scanner/file_classifier.py` to add classification patterns, then add a generator in `code_enhancer.py`.

---

## 📝 Contributing

### Setting Up Development Environment
```bash
# Fork & clone repo
git clone https://github.com/YOUR_USERNAME/prism.git
cd prism

# Create feature branch
git checkout -b feature/your-feature-name

# Install dev dependencies
pip install -r requirements-dev.txt

# Run tests before making changes
pytest tests/ -v
```

### Submitting Changes
1. **Write tests** for your changes
2. **Run the full test suite**: `pytest tests/ -v`
3. **Commit with clear message**: `git commit -m "Add feature: ..."`
4. **Push to your fork**: `git push origin feature/your-feature-name`
5. **Create pull request** to main repo

### Code Style
- **Format**: Black (`black prism/`)
- **Lint**: Pylint (`pylint prism/`)
- **Type hints**: MyPy (`mypy prism/`)

---

## 📞 Support & Community

- **Issues**: Report bugs at https://github.com/Karthick2507/prism/issues
- **Discussions**: Ask questions at https://github.com/Karthick2507/prism/discussions
- **Email**: karthickdaran@gmail.com

---

## 📄 License

PRISM is open source (license info in LICENSE file).

---

## 🎉 You're Ready!

You now understand PRISM from top to bottom. Next steps:
1. **Follow Quick Start** (top of this README) to get running
2. **Explore examples** in `examples/workflows/`
3. **Read code comments** in `prism/scanner/` and `prism/learner/`
4. **Run tests** to see it working
5. **Try shadow coding** on your app
6. **Contribute improvements** to help the project!

Good luck! 🚀

---

**Last Updated**: 2025-12-06  
**Phase**: 3 (Scanner, Learner, Shadow Coder, Self-Healer, ML Ranker, Workflow Engine - Complete)
