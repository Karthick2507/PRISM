# Phase 3: Implementation Plan - Code Scanning & Pattern Learning

## Overview

**Objective**: Implement Phase 1 pre-processing intelligence to complete the two-phase architecture.

**Current State**: Phase 2 (runtime) = 100% complete. Phase 1 (intelligence) = 0% (stubs only).

**Goal**: Build complete Scan→Learn pipeline that feeds into Phase 2 shadow coding.

---

## Phase 3 Deliverables

### A) FLAW #1: Scanner Component
**Purpose**: Scan entire repository, parse code, extract framework structure

**Files to Create**:
```
prism/scanner/
├─ __init__.py
├─ app_scanner.py           (Main scanner orchestrator)
├─ code_parser.py            (Multi-language parser)
├─ pattern_extractor.py      (Extract patterns from code)
├─ framework_detector.py     (Detect framework/conventions)
└─ tree_builder.py           (Build AST/syntax tree)
```

**Key Classes**:

1. **AppScanner** (app_scanner.py)
   ```
   class AppScanner:
       def __init__(self, repo_path)
       def scan_repository() -> ScanResult
       def get_file_metrics() -> dict
       def get_patterns_found() -> list
       def get_framework_info() -> dict
   ```

2. **CodeParser** (code_parser.py)
   ```
   class CodeParser:
       SUPPORTED_LANGUAGES = ["python", "javascript", "typescript", "java", "csharp"]
       def parse_file(file_path) -> AST
       def extract_imports(ast) -> list
       def extract_functions(ast) -> list
       def extract_classes(ast) -> list
       def extract_patterns(ast) -> dict
   ```

3. **PatternExtractor** (pattern_extractor.py)
   ```
   class PatternExtractor:
       def extract_naming_conventions() -> dict  # func_naming, var_naming, class_naming
       def extract_code_structure() -> dict     # imports, class hierarchy, function patterns
       def extract_testing_patterns() -> dict   # test naming, assertion patterns, setup/teardown
       def extract_locator_patterns() -> dict   # how elements are selected in codebase
   ```

4. **FrameworkDetector** (framework_detector.py)
   ```
   class FrameworkDetector:
       def detect_framework() -> str            # "pytest", "unittest", "jest", "mocha", etc.
       def detect_ui_framework() -> str         # "react", "vue", "angular", etc.
       def detect_patterns() -> dict            # UI patterns, testing patterns
       def get_conventions() -> dict            # naming, structure, best practices
   ```

---

### B) FLAW #2: Learner Component
**Purpose**: Analyze scanned code, build knowledge base, train ML model

**Files to Create**:
```
prism/learner/
├─ __init__.py
├─ code_learner.py           (Main learner orchestrator)
├─ pattern_analyzer.py       (Analyze patterns)
├─ knowledge_builder.py      (Build knowledge base)
├─ convention_extractor.py   (Extract conventions)
└─ model_prewarmup.py        (Pre-train CatBoost on codebase)
```

**Key Classes**:

1. **CodeLearner** (code_learner.py)
   ```
   class CodeLearner:
       def __init__(self, scanner_result)
       def learn_from_codebase() -> KnowledgeBase
       def extract_best_practices() -> dict
       def build_training_dataset() -> TrainingData
       def train_model() -> CatBoostModel
   ```

2. **PatternAnalyzer** (pattern_analyzer.py)
   ```
   class PatternAnalyzer:
       def analyze_patterns(scanner_result) -> PatternAnalysis
       def find_common_patterns() -> list
       def identify_anomalies() -> list
       def extract_idioms() -> dict             # language-specific idioms
   ```

3. **KnowledgeBuilder** (knowledge_builder.py)
   ```
   class KnowledgeBuilder:
       def build_knowledge_base(patterns) -> KnowledgeBase
       def store_in_registry(kb) -> None       # Store for Phase 2 use
       def export_as_json() -> dict
       def get_summary() -> dict
   ```

4. **ConventionExtractor** (convention_extractor.py)
   ```
   class ConventionExtractor:
       def extract_naming_conventions() -> dict
       def extract_code_organization() -> dict
       def extract_testing_conventions() -> dict
       def extract_ui_conventions() -> dict
   ```

5. **ModelPrewarmup** (model_prewarmup.py)
   ```
   class ModelPrewarmup:
       def generate_training_data(knowledge_base) -> TrainingData
       def train_model(training_data) -> CatBoostModel
       def validate_model() -> ModelMetrics
       def save_pretrained_model() -> None
   ```

---

## Phase 3 Architecture Flow

```
Phase 1: SCAN → LEARN (Before Shadow Coding Starts)
│
├─ Repository Scanning
│  ├─ AppScanner.scan_repository()
│  │  ├─ Find all code files (5 languages)
│  │  ├─ CodeParser: Parse each file
│  │  ├─ PatternExtractor: Extract patterns
│  │  └─ FrameworkDetector: Detect framework
│  │
│  └─ Output: ScanResult
│     ├─ file_metrics: {total_files, by_language, ...}
│     ├─ patterns_found: [naming, structure, testing, ...]
│     ├─ framework_info: {test_framework, ui_framework, conventions}
│     └─ code_structure: {imports, functions, classes, ...}
│
├─ Pattern Learning
│  ├─ CodeLearner.learn_from_codebase()
│  │  ├─ PatternAnalyzer: Analyze patterns
│  │  ├─ KnowledgeBuilder: Build knowledge base
│  │  ├─ ConventionExtractor: Extract conventions
│  │  └─ ModelPrewarmup: Train model on codebase
│  │
│  └─ Output: KnowledgeBase
│     ├─ naming_conventions: {functions, variables, classes, ...}
│     ├─ code_organization: {structure, hierarchy, ...}
│     ├─ testing_conventions: {test naming, assertions, ...}
│     ├─ ui_conventions: {locator patterns, element selection, ...}
│     ├─ pretrained_model: CatBoost trained on codebase
│     └─ framework_info: {framework_type, best_practices, ...}
│
└─ Knowledge Storage
   ├─ Store in LocatorRegistry
   ├─ Store in Model Cache
   └─ Ready for Phase 2

─────────────────────────────────────────────────────

Phase 2: GENERATE (During Shadow Coding)
│
├─ Shadow Coding Starts
│  └─ RecordingSession.start()
│
├─ During Recording
│  ├─ EventTranspiler uses Phase 1 knowledge
│  │  ├─ Apply naming conventions
│  │  ├─ Use framework best practices
│  │  ├─ Follow code organization patterns
│  │  └─ Match testing conventions
│  │
│  └─ LocatorExtractor uses pretrained model
│     ├─ Load pretrained CatBoost
│     ├─ Rank locators using codebase knowledge
│     └─ Select best matching patterns
│
└─ Output: Generated Code
   └─ Matches codebase conventions ✓
```

---

## Implementation Timeline: Phase 3

### Stage 1: Scanner Implementation (Days 1-3)

**Day 1: Core Infrastructure**
- [ ] Create `prism/scanner/` directory structure
- [ ] Implement `CodeParser` for multi-language parsing
  - [ ] Python AST parser
  - [ ] JavaScript/TypeScript parser
  - [ ] Java parser
  - [ ] C# parser
- [ ] Write tests for parser

**Day 2: Pattern Extraction**
- [ ] Implement `PatternExtractor`
  - [ ] Naming convention extraction
  - [ ] Code structure extraction
  - [ ] Testing pattern extraction
  - [ ] Locator pattern extraction
- [ ] Implement `FrameworkDetector`
  - [ ] Framework detection logic
  - [ ] Convention detection logic

**Day 3: Scanner Orchestration**
- [ ] Implement `AppScanner` (main orchestrator)
- [ ] Directory scanning logic
- [ ] File filtering (ignore common directories)
- [ ] Generate ScanResult object
- [ ] Integration tests

**Output**: Complete scanner that can read entire codebase and extract patterns

---

### Stage 2: Learner Implementation (Days 4-6)

**Day 4: Pattern Analysis**
- [ ] Implement `PatternAnalyzer`
  - [ ] Analyze patterns from ScanResult
  - [ ] Find common patterns
  - [ ] Identify anomalies
  - [ ] Extract idioms
- [ ] Write tests

**Day 5: Knowledge Building**
- [ ] Implement `KnowledgeBuilder`
  - [ ] Build knowledge base structure
  - [ ] Store in LocatorRegistry
  - [ ] Export to JSON
- [ ] Implement `ConventionExtractor`
  - [ ] Extract all convention types
  - [ ] Store in knowledge base

**Day 6: Model Pre-warming**
- [ ] Implement `ModelPrewarmup`
  - [ ] Generate training data from knowledge base
  - [ ] Train CatBoost on codebase patterns
  - [ ] Validate model
  - [ ] Save pretrained model
- [ ] Implement `CodeLearner` orchestrator
- [ ] Integration tests

**Output**: Complete learner that builds knowledge base and pre-trains ML model

---

### Stage 3: Phase 1→2 Integration (Days 7-8)

**Day 7: Handler Updates**
- [ ] Update `handle_scan()` - Use real AppScanner
- [ ] Update `handle_learn()` - Use real CodeLearner
- [ ] Update `handle_generate()` - Use knowledge base
- [ ] Store knowledge in Phase 2 accessible location

**Day 8: Testing & Validation**
- [ ] E2E test: Scan → Learn → Generate
- [ ] Verify generated code matches conventions
- [ ] Performance testing
- [ ] Documentation

**Output**: Complete Phase 1 integration with Phase 2

---

## Phase 3 Detailed Tasks

### Task Group 1: Parser Infrastructure

#### Task 1.1: Python Parser
```python
# Extract: imports, functions, classes, naming patterns
ast.walk() → function defs → extract naming
```

#### Task 1.2: JavaScript/TypeScript Parser
```python
# Use: @babel/parser (via subprocess) or js2py
# Extract: same as Python + async patterns, arrow functions
```

#### Task 1.3: Java Parser
```python
# Use: regex-based parsing (simple) or javalang library
# Extract: package structure, class hierarchy, naming
```

#### Task 1.4: C# Parser
```python
# Use: regex-based parsing or Roslyn via subprocess
# Extract: namespaces, classes, methods, properties
```

---

### Task Group 2: Pattern Extraction

#### Task 2.1: Naming Convention Detection
```python
# Analyze function/variable/class names
# Detect: snake_case, camelCase, PascalCase, kebab-case
# Store: Most common per category
# Result: {"function_naming": "snake_case", "class_naming": "PascalCase", ...}
```

#### Task 2.2: Code Organization Analysis
```python
# Analyze directory structure
# Detect: MVC, component-based, by-feature, by-type
# Store: Folder structure patterns
# Result: {"structure_type": "by-feature", "patterns": [...]}
```

#### Task 2.3: Testing Pattern Extraction
```python
# Analyze existing tests
# Detect: test naming patterns (test_xxx, xxxTest)
# Detect: setup/teardown patterns
# Detect: assertion patterns used
# Result: {"test_naming": "test_xxx", "assertions": [...]}
```

#### Task 2.4: Locator Pattern Analysis
```python
# Analyze existing tests for element selection
# Detect: Preferred locator types (id, css, xpath)
# Detect: Naming patterns in selectors
# Detect: Common XPath patterns
# Result: {"preferred_locators": ["id", "css"], "patterns": [...]}
```

---

### Task Group 3: Framework Detection

#### Task 3.1: Test Framework Detection
```python
# Check imports: pytest, unittest, jest, mocha, NUnit
# Detect: Which framework is used
# Store: Framework type + version
```

#### Task 3.2: UI Framework Detection
```python
# Check imports: React, Vue, Angular, etc.
# Detect: Which framework
# Store: Framework type + version
```

#### Task 3.3: Convention Detection
```python
# Based on framework + codebase analysis
# Detect: Best practices for this framework
# Store: Conventions to follow
```

---

### Task Group 4: Knowledge Base Building

#### Task 4.1: Knowledge Base Structure
```python
class KnowledgeBase:
    naming_conventions: dict     # How to name things
    code_organization: dict      # How code is organized
    testing_conventions: dict    # How tests are written
    ui_conventions: dict         # How UI elements are selected
    framework_info: dict         # Framework type + best practices
    patterns_found: list         # All patterns discovered
    code_metrics: dict           # Statistics
```

#### Task 4.2: Registry Storage
```python
# Store in LocatorRegistry (existing component)
# Key: "code_convention:{key}"
# Value: pattern/convention data
# TTL: Long-lived (phase 1 is one-time)
```

---

### Task Group 5: ML Pre-training

#### Task 5.1: Training Data Generation
```python
# From knowledge base, generate training data
# Features: Same 24+ features used in Phase 2
# Labels: Based on codebase patterns (inferred success)
```

#### Task 5.2: Model Training
```python
# Train CatBoost on generated training data
# Use: 5-fold cross-validation
# Output: Pretrained model
```

#### Task 5.3: Model Storage
```python
# Save model to: prism/core/ml/models/pretrained_model.pkl
# Load in Phase 2: LocatorRanker uses pretrained weights
```

---

## Phase 3 Implementation Requirements

### Dependencies to Add
```
prism/requirements.txt additions:
├─ ast-related: (built-in for Python)
├─ esprima or acorn (JavaScript parsing via subprocess)
├─ javalang (Java parsing)
├─ Roslyn (C# parsing via subprocess)
└─ tree-sitter (Optional: more robust parsing)
```

### Storage Changes
```
New directories:
├─ prism/scanner/              (Scanner component)
├─ prism/learner/              (Learner component)
└─ Data/                       (Knowledge base storage)
   └─ knowledge_base.json      (Learned patterns)
   └─ codebase_metrics.json    (Statistics)
```

### CLI Changes
```
Updated workflow steps:
├─ scan: Now calls real AppScanner
├─ learn: Now calls real CodeLearner
├─ generate: Uses learned knowledge
└─ Automatic: scan+learn before first shadow_code
```

---

## Phase 3 Success Criteria

### Scanner Component ✓
- [ ] Scans entire repository in < 10 seconds
- [ ] Correctly identifies all 5 languages
- [ ] Extracts naming conventions with 80%+ accuracy
- [ ] Detects framework type correctly
- [ ] Generates comprehensive ScanResult

### Learner Component ✓
- [ ] Builds knowledge base from ScanResult
- [ ] Extracts 10+ different conventions
- [ ] Pre-trains CatBoost model on codebase
- [ ] Stores knowledge in registry
- [ ] Model improves locator ranking accuracy

### Integration ✓
- [ ] Phase 1 handlers use real components
- [ ] Generated code matches codebase conventions
- [ ] Generated tests follow naming patterns
- [ ] Locators use preferred types
- [ ] E2E workflow: scan → learn → shadow_code → generate

### Performance ✓
- [ ] Scanner + Learner complete in < 30 seconds
- [ ] Model training on 100+ patterns in < 5 seconds
- [ ] No memory leaks or bloat
- [ ] Handles large codebases (10k+ files)

---

## Phase 3 Output

After Phase 3 completion:

```
Complete Two-Phase System:

PHASE 1 (Pre-processing):
✓ Scanner: Reads entire codebase
✓ Learner: Extracts conventions & patterns
✓ ML Model: Pre-trained on codebase
✓ Knowledge Base: Stored & accessible

PHASE 2 (Runtime):
✓ Shadow Coding: Records user interactions
✓ Code Generation: Creates tests matching conventions
✓ ML Ranking: Uses pre-trained model
✓ Self-Healing: Finds alternatives matching patterns

INTEGRATION:
✓ Phase 1 knowledge fed to Phase 2
✓ Generated code matches framework conventions
✓ ML model improves with codebase knowledge
✓ Full workflow: Scan → Learn → Generate → Test
```

---

## Next Steps

1. **Review this plan** - Confirm Phase 3 scope
2. **Begin Scanner implementation** - Start with parser
3. **Build Learner** - Follow with knowledge extraction
4. **Integrate** - Connect Phase 1 and Phase 2
5. **Validate** - Test complete two-phase system

Ready to start Phase 3 implementation?
