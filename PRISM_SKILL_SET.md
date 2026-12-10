# PRISM Plugin Skill Set
**Comprehensive Guide: Universal Framework Detection & Shadow Coding Architecture**

---

## 🎯 Project Vision

PRISM is a **LOCAL DEVELOPMENT TOOL ONLY** plugin for recording UI/API interactions and generating framework-compliant test code. It uses:
- **Shadow Coding Architecture**: Record interactions → Generate test code
- **Universal Framework Detection**: ML-based detection for ANY framework in ANY language (5 languages, 20+ frameworks)
- **Zero Hardcoding**: DISCOVER patterns dynamically from selected folders, never assume

**Key Principle**: PRISM is used ONLY to develop test code locally by SDET users. It NEVER runs tests—only generates production-ready automation scripts using Playwright codegen as the foundation.

---

## 🏗️ Architecture Overview

### Three-Phase Workflow

```
PHASE 0: Interactive Folder Selection
  ↓
PHASE 1: Pattern Discovery (Learn what YOUR framework looks like)
  ├─ File extensions (.py, .yaml, .feature, .json)
  ├─ Folder structures (actions/, data/, tests/, ui_pages/)
  ├─ Naming conventions (Test.py, action.py, ui_page.py, data.yaml)
  └─ Code patterns (imports, classes, methods)
  ↓
PHASE 2: ML Analysis (Apply learned patterns)
  ├─ CodeBERT/GraphCodeBERT embeddings
  ├─ File classification (TEST, ACTION, DATA, PAGE)
  ├─ Confidence scoring (≥75% threshold)
  └─ Relationship detection (multi-file test cases)
```

### Core Components

1. **InteractiveFolderSelector** (`prism/interactive_folder_selector.py`)
   - User selects which folders to scan via Y/N prompts
   - Displays folder contents and sizes
   - Returns `List[Path]` of selected folders

2. **PatternDiscovery** (`prism/pattern_discovery.py`)
   - PHASE 1: Discovers patterns from selected folders
   - Methods:
     - `discover_all_patterns()` → discovers file extensions, naming patterns, folder structure, code patterns
     - `_build_scan_patterns()` → generates glob patterns from discoveries
     - `print_discovery_report()` → displays human-readable findings
   - **KEY INSIGHT**: Patterns are RELATIVE to selected folders, not repo root
   - Generated patterns like `**/*.py`, `**/*test*.py`, `helpers/**/*` are applied with `.glob()` on each selected folder

3. **MLFrameworkDetector** (`prism/ml_framework_detector.py`)
   - PHASE 2: Analyzes files using ML + discovered patterns
   - Methods:
     - `analyze_repository()` → main entry point
     - `_gather_test_files()` → scans files using discovered patterns
     - `extract_features()` → CodeBERT embeddings + hand-crafted features
     - `classify_files()` → Random Forest classification
     - `detect_relationships()` → groups multi-file test cases
   - **KEY FIX**: Uses `if discovered_patterns:` block to prefer discovered patterns
   - Falls back to default comprehensive patterns only for full-repo auto mode

4. **LearnMLCommand** (`prism/cli/commands/learn_ml.py`)
   - CLI entry point: `prism learn-ml --path <repo> --interactive`
   - Orchestrates PHASE 0 → PHASE 1 → PHASE 2
   - Parameters:
     - `--interactive`: Enable folder selection + pattern discovery
     - `--confidence`: Classification threshold (default 0.75)
     - `--verbose`: Debug output
     - `--output`: Save analysis to JSON

---

## 🔍 Pattern Discovery Deep Dive

### How It Works

**Input**: List of selected folders (e.g., `[/repo/actions, /repo/data, /repo/tests]`)

**Process**:
```python
discoverer = PatternDiscovery(selected_folders)
report = discoverer.discover_all_patterns()
```

1. **_discover_file_extensions()**: Scan all files, collect unique extensions
   - Result: `{'.py': 150, '.yaml': 45, '.json': 12}`

2. **_discover_folder_structure()**: Find subfolders within each selected folder
   - Result: `{'actions': {'subfolders': ['helpers', 'utils'], 'file_count': 116}}`

3. **_discover_naming_patterns()**: Extract file naming conventions
   - For each file: check prefixes/suffixes relative to extension
   - Result: `{'.py': ['test_*', '*_test', 'Test*', '*action*', '*page*']}`

4. **_discover_code_patterns()**: Parse imports and class definitions
   - Find import patterns, class names, method signatures
   - Result: `{'test_methods': ['test_*'], 'page_classes': ['*Page', '*Screen']}`

5. **_build_scan_patterns()**: Generate glob patterns
   - Extension-based: `**/*.py`, `**/*.yaml`
   - Naming-based: `**/test_*.py`, `**/data_*.yaml`
   - Structure-based: `helpers/**/*`, `utils/**/*`
   - **CRITICAL**: Patterns work relative to base_folder in glob()

6. **_create_discovery_report()**: Return structured report
   ```python
   {
       'discovered': True,
       'total_files_analyzed': 2929,
       'file_extensions': ['.py', '.yaml'],
       'file_count_by_type': {'.py': 500, '.yaml': 2200},
       'naming_patterns': {'.py': ['test_*', 'action_*'], '.yaml': ['data_*']},
       'code_patterns': {...},
       'generated_scan_patterns': [list of 15-25 patterns],
       'patterns_count': 20
   }
   ```

### Output Patterns

Generated patterns MUST work when applied like:
```python
for pattern in discovered_patterns:
    for base_folder in selected_folders:  # e.g., /repo/actions
        for file_path in base_folder.glob(pattern):  # Matches files inside
```

**Example**:
- Selected folder: `/repo/data/`
- Discovered pattern: `**/*.yaml`
- Match: `/repo/data/fixtures/users.yaml` ✅
- Match: `/repo/data/helpers/utils.py` ✅

---

## 🤖 ML Framework Detection

### File Classification

Uses CodeBERT embeddings + hand-crafted features:
- **File content analysis**: imports, class names, method signatures
- **File naming**: matches discovered naming patterns
- **File path**: matches folder structure
- **Code structure**: presence of test methods, setup/teardown, assertions

Classification result: `TEST`, `ACTION`, `DATA`, or `PAGE` with confidence score

### Confidence Thresholding

- Only files with confidence ≥75% are classified (default, configurable)
- Lower confidence files may be:
  - Re-analyzed with different features
  - Grouped with related files for context
  - Marked as uncertain

### Multi-File Test Cases (Relationships)

Karate framework example:
- `Test.py` (test file) + `action.py` (actions) + `ui_page.py` (pages) + `data.yaml` (data) = **ONE TEST CASE**

Detection:
1. Find TEST files
2. For each TEST file, find related files (ACTION, PAGE, DATA)
3. Group by common prefix or directory structure
4. Create **test clusters** representing complete test cases

---

## 🐛 Critical Issues & Solutions

### Issue #1: Hardcoded Broad Patterns (WRONG APPROACH)
**Problem**: Using `**/*.py`, `**/*.yaml` for selected folders scanning misses specific patterns
- Result: 2226 data files → only 42 detected (98% missing!)
- Result: 39 action files → only 15 detected (62% missing!)

**Solution**: ALWAYS use discovered patterns from Pattern Discovery
- Commit: `b47bcb0` - Remove hardcoded broad patterns
- Commit: `5f33ca6` - Implement proper pattern discovery

**Lesson**: Never hardcode patterns. Always discover from actual codebase.

---

### Issue #2: PyTorch Version Mismatch
**Problem**: CodeBERT requires PyTorch ≥2.6.0, but 2.4.0 was installed
**Solution**: 
```bash
pip install torch==2.6.0  # Specific version
```

---

### Issue #3: UTF-8 Encoding Failures
**Problem**: Some files have encoding issues, causing file read failures
**Solution** (in `_gather_test_files()`):
```python
content = file_path.read_text(encoding='utf-8', errors='ignore')
```

---

### Issue #4: NaN Values in Feature Extraction
**Problem**: Empty files cause NaN in embeddings
**Solution**:
1. Skip empty files entirely
2. Replace NaN with 0.0 in features
3. Validate all features are numeric

---

### Issue #5: .venv and site-packages Scanning
**Problem**: Over-scanning causing 2259 files to be analyzed
**Solution**: Add exclude_dirs filter:
```python
exclude_dirs = {
    ".venv", "venv", ".env", "__pycache__", ".git",
    ".pytest_cache", "node_modules", "site-packages",
    ".egg-info", "build", "dist", "pipeline"
}
```

---

### Issue #6: Over-Clustering (114 clusters from 2259 files)
**Problem**: Directory-based clustering produced too many single-file clusters
**Solution**: Improved `cluster_related_files()` with better relationship detection
- Group by common prefix
- Use CodeBERT similarity for borderline cases
- Merge related clusters

---

### Issue #7: Pattern Discovery Not Running (CURRENT)
**Problem**: Pattern discovery is defined but not executing or output not appearing
**Symptoms**:
- No "PHASE 1: Pattern Discovery" in output
- Only 190/2929 files found (6.5%)
- Discovery report not printed

**Investigation**: Added debug logging to trace execution
**Next Step**: Run with `--verbose` flag to see DEBUG output

---

## 📋 Multi-File Test Framework Structure

Karate Example (VERY IMPORTANT):
```
tests/
├── MRM_TC_001.py              (TEST file)
├── action_MRM_TC_001.py       (ACTION file)
├── ui_page_MRM_TC_001.py      (PAGE file)
└── data_MRM_TC_001.yaml       (DATA file)
```

**All 4 files = 1 test case** (must be classified together)

This is NOT:
- 1 test file + 3 supporting files
- Multiple independent files
- Separate concerns to analyze separately

This IS:
- One complete test case
- Multi-file framework structure
- Files must be grouped as a unit

---

## 🔧 Configuration & Usage

### Installation
```bash
# As a plugin
pip install -e /path/to/PRISM

# Or use PORTABLE_SETUP.sh in Karate repo
source PORTABLE_SETUP.sh
```

### Commands

**Learn Framework**:
```bash
prism learn-ml --path /repo --interactive --verbose
```

**Interactive Mode Flow**:
1. Shows all folders with file counts
2. Prompts Y/N for each folder
3. Runs pattern discovery on selected folders
4. Displays discovered patterns and statistics
5. Runs ML analysis
6. Reports classifications and clusters

**Output Options**:
```bash
prism learn-ml --path /repo --interactive --output analysis.json
```

**Confidence Threshold**:
```bash
prism learn-ml --path /repo --interactive --confidence 0.80  # Stricter (80%)
```

---

## 📊 Expected Behavior (Working State)

**Input**:
- Karate repo with 2,929 files across 6 folders
- 2,226 data files (YAML)
- 39 action files (Python)
- 134 test files (Python)
- 221 UI page files (Python)

**Output** (should match):
- DATA: ~2,200+ files detected
- ACTION: ~39 files detected
- TEST: ~134 files detected
- PAGE: ~200+ files detected
- Confidence: ≥75% on most files
- Clusters: ~80-100 test cases

**Current Bug**:
- Only 190 total files found (should be ~2600+)
- DATA: 42 (should be 2200+)
- ACTION: 15 (should be 39)
- TEST: 123 (should be 134)
- PAGE: 10 (should be 200+)

---

## 🛠️ Debugging Checklist

When things don't work:

1. **Check if pattern discovery runs**:
   ```bash
   prism learn-ml --path /repo --interactive --verbose 2>&1 | grep -i "phase 1"
   ```

2. **Check generated patterns**:
   ```bash
   prism learn-ml --path /repo --interactive --verbose 2>&1 | grep -i "pattern"
   ```

3. **Check file matching**:
   ```bash
   prism learn-ml --path /repo --interactive --verbose 2>&1 | grep -i "included\|excluded"
   ```

4. **Check ML classification**:
   ```bash
   prism learn-ml --path /repo --interactive --verbose 2>&1 | grep -i "TEST\|ACTION\|DATA\|PAGE"
   ```

5. **Save full output**:
   ```bash
   prism learn-ml --path /repo --interactive --verbose --output debug.json > debug.log 2>&1
   ```

---

## 📚 Key Files Reference

| File | Purpose |
|------|---------|
| `prism/cli/commands/learn_ml.py` | CLI orchestration, Phase 0→1→2 |
| `prism/interactive_folder_selector.py` | User interaction, folder selection |
| `prism/pattern_discovery.py` | Pattern learning engine (Phase 1) |
| `prism/ml_framework_detector.py` | ML classification (Phase 2) |
| `prism/cli/main.py` | CLI entry point and command registration |

---

## 🎓 Lessons Learned

1. **Universal Design is Hard**: Never assume patterns. Always discover from actual code.

2. **Pattern Relativity Matters**: Patterns must be relative to the base folder they'll be applied to.

3. **Multi-File Test Cases are Essential**: Karate and similar frameworks require grouping related files as single test cases.

4. **ML + Hand-Crafted Features Works**: CodeBERT embeddings + file naming/structure gives good classification.

5. **Confidence Thresholding is Critical**: 75% threshold prevents false classifications.

6. **Debugging > Assumptions**: When in doubt, add logging and trace execution flow.

7. **Phase Separation Works**: PHASE 1 (discover) then PHASE 2 (apply) is cleaner than monolithic detection.

---

## 🚀 Next Steps

1. **Debug Current Issue**: Determine why pattern discovery output isn't appearing
2. **Verify Pattern Generation**: Check what patterns are discovered vs. what's needed
3. **Test File Matching**: Ensure glob patterns match all expected files
4. **Validate Confidence Scores**: Check if files are being filtered out due to low confidence
5. **Optimize Clustering**: Improve multi-file test case detection

---

## 📞 Quick Reference

- **Project**: PRISM (Playwright Record Intelligent Self-healing & Multi-language ML)
- **Purpose**: Local dev tool for generating test code
- **Framework**: Karate (primary), supports 20+ frameworks
- **Status**: Pattern discovery working, ML classification working, file detection issue needs debugging
- **Main Command**: `prism learn-ml --path <repo> --interactive --verbose`
