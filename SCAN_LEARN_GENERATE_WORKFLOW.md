# Scan → Learn → Generate Workflow

## Overview

The **Scan-Learn-Generate** pipeline is the **registry-based test automation workflow** (Phase 1, Flaws #1-5). It differs from Shadow Coding by using static analysis instead of live recording.

---

## Architecture

```
┌────────────────────────────────────────────────────┐
│         APPLICATION (Static Analysis)              │
└────────────────────────────────────────────────────┘
    ↓
┌─── FLAW #1: SCAN ───────────────────────────────┐
│ Parse application code (Python, JS, TS, Java, C#)│
│ • Extract all UI elements                        │
│ • Identify interactive components                │
│ • Generate initial locators                      │
│ • Store in registry (FLAW #4)                    │
└────────────────────────────────────────────────────┘
    ↓
┌─── FLAW #2: LEARN ──────────────────────────────┐
│ Learn patterns from scanned locators             │
│ • Analyze element patterns                       │
│ • Apply naming conventions                       │
│ • Extract selector strategies                    │
│ • Build pattern database                         │
│ • Calculate success rates                        │
└────────────────────────────────────────────────────┘
    ↓
┌─── FLAW #3: ML Ranking ─────────────────────────┐
│ Train ML model on learned patterns               │
│ • Extract 24+ features                           │
│ • Train CatBoost classifier                      │
│ • k-fold cross-validation                        │
│ • Rank locators by success                       │
└────────────────────────────────────────────────────┘
    ↓
┌─── FLAW #5: GENERATE ───────────────────────────┐
│ Generate test code from registry data            │
│ • Select best locators                           │
│ • Generate test code (5 languages)               │
│ • Create POM (Page Object Model)                 │
│ • Output test files                              │
└────────────────────────────────────────────────────┘
    ↓
Test Code Ready for Execution
```

---

## FLAW #1: SCAN - **WHEN & WHY**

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

### **HOW Scan Works**

```python
# FLAW #1: Scanner

from prism.scanner import AppScanner

scanner = AppScanner()

# Input: Application code or running application
results = scanner.scan_application(
    source="app/index.jsx",           # App file path
    or_url="http://localhost:3000",   # Or running app
    languages=["javascript", "jsx"],  # Parse these
    depth=5                           # Crawl depth
)

# Process:
# 1. Parse application code (AST for static, DOM for running)
# 2. Find all interactive elements
#    - <button>
#    - <input>
#    - <select>
#    - [onclick] handlers
#    - Custom components
# 
# 3. Generate locators for each
#    - ID selectors (if exists)
#    - CSS selectors (class, attribute)
#    - XPath (hierarchy, text)
#    - Text-based (button text)
#    - Custom (data-testid, aria-label)
#
# 4. Store in registry with metadata
#    - Element type (button, input, etc)
#    - Parent hierarchy
#    - Initial success_rate (0.5)
#    - Timestamp

# Output: Elements stored in registry
print(results)
# {
#   "total_elements": 247,
#   "new_locators": 189,
#   "updated_locators": 58,
#   "scan_time": 12.5,  # seconds
#   "elements": [
#     {
#       "name": "button_login",
#       "type": "button",
#       "locators": [
#         {"type": "id", "value": "login-btn"},
#         {"type": "css", "value": ".btn-primary"},
#         {"type": "xpath", "value": "//button[@id='login-btn']"}
#       ]
#     },
#     ...
#   ]
# }
```

**Example Elements Found**:
```
Application Code:
  <form id="login-form">
    <input id="username" placeholder="Username" />
    <input id="password" type="password" />
    <button id="login-btn" class="btn-primary">Login</button>
  </form>

SCANNED & STORED:
  ✓ input#username
  ✓ input#password
  ✓ button#login-btn (+ .btn-primary alternative)
  ✓ form#login-form
```

---

## FLAW #2: LEARN - **WHEN & WHY**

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

### **HOW Learn Works**

```python
# FLAW #2: Learner

from prism.learner import LocatorLearner

learner = LocatorLearner()

# Input: Locators from registry
patterns = learner.learn_patterns(
    min_confidence=0.8,    # Only high-confidence patterns
    batch_size=100,        # Analyze 100 at a time
    focus_on=["button", "input"]  # Element types
)

# Process:
# 1. Query registry for all locators
# 2. Analyze element types and patterns
#    - Count by type: 100 ID, 50 CSS, 30 XPath
#    - Success rate by type
#    - Naming conventions
#    - Hierarchy patterns
#
# 3. Extract learnings
#    - Best locator type for each element type
#    - Naming patterns
#    - Selector strategies
#    - Attribute usage patterns
#
# 4. Store patterns in learning database

# Output: Learned patterns
print(patterns)
# {
#   "patterns": [
#     {
#       "pattern": "ID selectors for buttons",
#       "confidence": 0.95,
#       "examples": ["login-btn", "submit-btn"],
#       "success_rate": 0.92,
#       "count": 45
#     },
#     {
#       "pattern": "CSS classes for form groups",
#       "confidence": 0.88,
#       "examples": [".form-group", ".input-wrapper"],
#       "success_rate": 0.85,
#       "count": 30
#     },
#     ...
#   ],
#   "total_patterns": 12,
#   "coverage": 0.85  # 85% of locators match patterns
# }

# Knowledge extracted:
# 1. Element type → Best selector strategy mapping
# 2. Naming convention rules
# 3. Hierarchy patterns
# 4. Attribute usage
# 5. Success rates per pattern
```

**Example Patterns Learned**:
```
Input Elements:
  ✓ ID selectors: input#username, input#password
  ✓ Pattern: input_[name]
  ✓ Success rate: 0.90
  ✓ Reliability: HIGH

Button Elements:
  ✓ ID selectors: button#login-btn, button#submit
  ✓ CSS classes: .btn-primary, .btn-success
  ✓ Pattern: button_[action]
  ✓ Success rate: 0.88

Form Elements:
  ✓ ID selectors: form#login-form
  ✓ ARIA attributes: aria-label
  ✓ Pattern: form_[name]
  ✓ Success rate: 0.92
```

---

## FLAW #3: ML Ranking + FLAW #5: GENERATE

### **WHEN to Generate**

1. **After Learn**
   - Patterns are extracted
   - ML model can be trained

2. **On-Demand**
   - User requests test code
   - New test suite needed
   - CI/CD pipeline

3. **Scheduled**
   - Nightly test generation
   - Weekly updates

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

### **HOW Generate Works**

```python
# FLAW #3: ML Model + FLAW #5: Generator

from prism.ml.training import ModelTrainer
from prism.generator import TestGenerator

# Step 1: Train ML Model (FLAW #3)
trainer = ModelTrainer()
metrics = trainer.train_from_registry(
    registry=registry,
    cv_folds=5,
    min_success_rate=0.3
)
# Output: CatBoost model trained on 24+ features

# Step 2: Generate Test Code (FLAW #5)
generator = TestGenerator()

test_code = generator.generate_tests(
    registry=registry,
    ranker=trainer.ranker,  # Use trained ML model
    languages=["python", "typescript", "javascript"],
    test_framework="pytest",  # or "playwright-test"
    output_dir="tests/generated"
)

# Process:
# 1. Query registry for locators
# 2. For each locator:
#    a. Extract features (24+)
#    b. Use ML model to rank alternatives
#    c. Select best locator (highest confidence)
#    d. Create test action code
#
# 3. For each language:
#    a. Generate imports
#    b. Create test class/suite
#    c. Add test methods
#    d. Use language-specific syntax
#    e. Save test file
#
# 4. Create POM (Page Object Model)
#    - Centralized locator storage
#    - Reusable page objects
#    - Easy maintenance

# Output: Generated Test Files
print(test_code)
# {
#   "python": {
#     "file": "tests/generated/test_login.py",
#     "lines": 145,
#     "tests": ["test_valid_login", "test_invalid_login"]
#   },
#   "typescript": {
#     "file": "tests/generated/test_login.spec.ts",
#     "lines": 128,
#     "tests": ["testValidLogin", "testInvalidLogin"]
#   },
#   ...
# }
```

**Generated Test Example (Python)**:
```python
# test_login.py
import pytest
from playwright.sync_api import sync_playwright
from page_objects import LoginPage

class TestLogin:
    @pytest.fixture(scope="function")
    def setup(self):
        with sync_playwright() as p:
            browser = p.chromium.launch()
            page = browser.new_page()
            page.goto("http://localhost:3000/login")
            yield page
            page.close()
    
    def test_valid_login(self, setup):
        page = setup
        login_page = LoginPage(page)
        
        # Uses ML-ranked best locators
        login_page.username.fill("user@example.com")  # ML ranked: 0.95
        login_page.password.fill("password123")       # ML ranked: 0.92
        login_page.login_button.click()               # ML ranked: 0.98
        
        assert page.url == "http://localhost:3000/dashboard"
```

---

## Complete Pipeline Comparison

### **Scan → Learn → Generate (Registry-Based)**

```
┌─────────────────────────────────────────────────┐
│ Application Code/Running App                    │
└─────────────────────────────────────────────────┘
              ↓
        ┌─────────────┐
        │   SCAN      │  Parse app → Find elements
        │  (FLAW #1)  │  Store in registry
        └─────────────┘
              ↓
        ┌─────────────┐
        │   LEARN     │  Analyze patterns
        │  (FLAW #2)  │  Extract strategies
        └─────────────┘
              ↓
        ┌─────────────┐
        │  ML TRAIN   │  Train CatBoost
        │  (FLAW #3)  │  24+ features, k-fold CV
        └─────────────┘
              ↓
        ┌─────────────┐
        │  GENERATE   │  Create test code
        │  (FLAW #5)  │  Use ML rankings
        └─────────────┘
              ↓
        Test Code (5 languages)
```

### **Shadow Coding (Recording-Based)**

```
┌─────────────────────────────────────────────────┐
│ User Interacts with Application (Live)          │
└─────────────────────────────────────────────────┘
              ↓
        ┌──────────────────┐
        │  PLAYWRIGHT REC  │  Record interactions
        │  (FLAW #8)       │  Capture events
        └──────────────────┘
              ↓
        ┌──────────────────┐
        │  LOCATOR EXTRACT │  Generate alternatives
        │  (FLAW #6)       │  Rank with ML (optional)
        └──────────────────┘
              ↓
        ┌──────────────────┐
        │  CODE GENERATE   │  Create test code
        │  (FLAW #6)       │  From recorded events
        └──────────────────┘
              ↓
        Test Code (5 languages)
```

---

## Decision: When to Use Which?

### **Use Scan→Learn→Generate When:**

✅ Large application (100+ pages)  
✅ Static analysis possible  
✅ Need comprehensive coverage  
✅ Building test suite from scratch  
✅ Want pattern-based approach  
✅ Need ML-optimized locators  

**Time**: 2-3 hours for 50-page app  
**Coverage**: 80-90% of elements  

### **Use Shadow Coding When:**

✅ Small targeted scenarios  
✅ Need real-time interactions  
✅ Testing user workflows  
✅ Quick test generation  
✅ Testing runtime behavior  
✅ Need natural interactions  

**Time**: 10-20 minutes per scenario  
**Coverage**: Specific workflows only  

---

## Real-World Example

### **Scenario: Testing E-Commerce App**

**Using Scan→Learn→Generate:**
```
Day 1 (3 hours):
  08:00 - Scan: Discover 500 elements across 20 pages
  09:30 - Learn: Extract patterns (IDs, CSS, naming conventions)
  11:00 - Train: ML model from 500 elements
  13:00 - Generate: Create 150 test cases (Python + JS)

Result:
  - 150 automated tests ready
  - Using best locators (ML-ranked)
  - Covers entire app
  - Reusable POM
```

**Using Shadow Coding:**
```
Day 1 (1 hour):
  10:00 - Record: User login → Browse products → Add to cart → Checkout
  10:20 - Generate: Test code for recorded workflow
  10:30 - Execute: Tests pass

Result:
  - 1 end-to-end workflow test
  - Real user interactions
  - Quick turnaround
  - Specific scenario only
```

---

## Pipeline Strengths

### **Scan→Learn→Generate**
✅ Comprehensive coverage  
✅ Pattern-based optimization  
✅ ML-powered intelligence  
✅ Scalable to large apps  
✅ Self-maintaining via patterns  
✅ Registry-based reuse  

### **Shadow Coding**
✅ Real-time interactions  
✅ Fast test generation  
✅ Natural user workflows  
✅ No pre-analysis needed  
✅ Testing live behavior  
✅ Flexible locator generation  

---

## Summary

| Aspect | Scan→Learn→Generate | Shadow Coding |
|--------|-------------------|---------------|
| **Input** | Application code/structure | Live user interactions |
| **Analysis** | Static (pre-scan) | Dynamic (recording) |
| **Patterns** | Learned from scan | Generated from events |
| **ML Role** | Train model for ranking | Optional ranking of alternatives |
| **Coverage** | Comprehensive (80-90%) | Targeted (specific workflows) |
| **Time** | Hours (3-5) | Minutes (10-20) |
| **Locators** | Pre-generated + ranked | Real-time from events |
| **Registry** | Yes (stores all elements) | No (uses event data) |
| **Reusability** | High (POM pattern) | Low (specific scenarios) |

**Use Both**: Scan→Learn→Generate for base coverage + Shadow Coding for edge cases/complex workflows.
