# PRISM Development Guide
**Working on the Universal Framework Detection & Pattern Discovery System**

---

## 📋 Active Issues & Branch Status

### Current Branch: `claude/access-prism-refactor-TTFwG`

**Status**: Pattern discovery implementation complete, debugging file detection issue

**Commits**:
- `5667148` - Clarify pattern generation comments
- `5f33ca6` - Implement proper pattern discovery (Phase 1)
- `b47bcb0` - Remove hardcoded broad patterns from selected folders
- `c77e5b2` - Add debug logging to track pattern discovery
- `35f8772` - Interactive folder selection for ML framework detection
- `948d310` - Add directory-based patterns for comprehensive file detection

---

## 🔴 Active Issue: File Detection Count Mismatch

### Symptoms
```
Expected Files:  2,929 (6 selected folders)
Detected Files:  190 (6.5% of expected)

Breakdown:
DATA:      42 detected / 2,226 expected (1.9%)
ACTION:    15 detected / 39 expected (38%)
TEST:      123 detected / 134 expected (91%)
PAGE:      10 detected / 221 expected (4.5%)
```

### Root Cause Analysis

**Hypothesis 1: Pattern Discovery Not Running**
- Symptom: No "PHASE 1: Pattern Discovery" in output
- Check: Run with `--verbose` and look for DEBUG output
- Fix: Trace execution with added logging

**Hypothesis 2: Patterns Not Matching**
- Symptom: Patterns generated but glob() not finding files
- Check: Print generated patterns and test manually
- Example test:
  ```python
  from pathlib import Path
  folder = Path("/repo/data")
  pattern = "**/*.yaml"
  files = list(folder.glob(pattern))
  print(f"Pattern '{pattern}' matched {len(files)} files")
  ```

**Hypothesis 3: Directory Exclusions Too Aggressive**
- Symptom: Files excluded by directory filtering
- Check: Look at `exclude_dirs` set in `_gather_test_files()`
- Review: Might be excluding valid directories

**Hypothesis 4: Confidence Threshold Too High**
- Symptom: Files classified but filtered out due to <75% confidence
- Check: Lower threshold temporarily to test
- Example: `--confidence 0.5`

### Debug Steps

1. **Enable Debug Logging**:
   ```bash
   prism learn-ml --path /repo --interactive --verbose 2>&1 | tee debug.log
   ```

2. **Search Log for Key Points**:
   ```bash
   grep "DEBUG:" debug.log
   grep "PHASE 1" debug.log
   grep "Generated.*patterns" debug.log
   grep "File Filtering Summary" debug.log
   grep -E "DATA|ACTION|TEST|PAGE" debug.log
   ```

3. **Manual Pattern Test**:
   ```python
   from pathlib import Path
   
   # Test each selected folder
   folders = [
       Path("/repo/actions"),
       Path("/repo/data"),
       Path("/repo/tests"),
       Path("/repo/ui_pages")
   ]
   
   patterns = ["**/*.py", "**/*.yaml"]
   
   for folder in folders:
       print(f"\n{folder.name}:")
       for pattern in patterns:
           files = list(folder.glob(pattern))
           print(f"  {pattern}: {len(files)} files")
   ```

4. **Check Specific Files**:
   ```bash
   # Count actual files in repo
   find /repo/data -type f | wc -l      # Should be ~2226
   find /repo/actions -type f | wc -l   # Should be ~116
   find /repo/tests -type f | wc -l     # Should be ~248
   find /repo/ui_pages -type f | wc -l  # Should be ~221
   ```

---

## 🛠️ Code Structure & Key Methods

### PatternDiscovery Flow

```
discover_all_patterns()
├─ _discover_file_extensions()     → Scan files, collect {'.py', '.yaml', ...}
├─ _discover_folder_structure()    → Find subfolders in selected folders
├─ _discover_naming_patterns()     → Extract naming conventions per extension
├─ _discover_code_patterns()       → Parse imports, classes, methods
├─ _build_scan_patterns()          → Generate glob patterns
├─ _create_discovery_report()      → Package results
└─ print_discovery_report()        → Display to user (using print(), not logger!)
```

### MLFrameworkDetector Flow

```
analyze_repository()
├─ _gather_test_files()            → Scan files using patterns
│  └─ if discovered_patterns:      → USE DISCOVERED PATTERNS
│     else:                         → USE DEFAULT PATTERNS
├─ extract_features()              → CodeBERT embeddings
├─ classify_files()                → Random Forest
├─ detect_relationships()          → Group multi-file test cases
└─ Return classification results
```

---

## 🧪 Testing Pattern Discovery

### Unit Test Example

```python
import tempfile
from pathlib import Path
from prism.pattern_discovery import PatternDiscovery

def test_pattern_discovery():
    with tempfile.TemporaryDirectory() as tmpdir:
        tmpdir_path = Path(tmpdir)
        
        # Create test files
        (tmpdir_path / 'test_sample.py').write_text('def test_foo(): pass')
        (tmpdir_path / 'action_helper.py').write_text('def action(): pass')
        (tmpdir_path / 'data.yaml').write_text('key: value')
        
        # Discover patterns
        discovery = PatternDiscovery([tmpdir_path])
        report = discovery.discover_all_patterns()
        
        # Assertions
        assert report['discovered'] == True
        assert '.py' in report['file_extensions']
        assert '.yaml' in report['file_extensions']
        assert len(report['generated_scan_patterns']) > 0
        
        print("✅ Pattern discovery test passed!")
```

### Manual Testing

```bash
# 1. Create test repo structure
mkdir -p test_repo/{actions,data,tests,ui_pages}
echo "def test(): pass" > test_repo/tests/test_sample.py
echo "key: val" > test_repo/data/data_sample.yaml
echo "def action(): pass" > test_repo/actions/action_helper.py

# 2. Run learn-ml
prism learn-ml --path test_repo --interactive --verbose

# 3. Expected: All 3 files should be found
# Actual output should show:
#   - 3 total files analyzed
#   - File extensions: .py, .yaml
#   - Patterns generated: 5-10
#   - Classifications: TEST, DATA, ACTION
```

---

## 🔍 Debugging Techniques

### Add Logging

```python
# In _gather_test_files()
logger.debug(f"Scanning {len(scan_base)} base folders")
logger.debug(f"Using {len(patterns)} patterns: {patterns}")

for pattern in patterns:
    matched_count = 0
    for base_folder in scan_base:
        for file_path in base_folder.glob(pattern):
            matched_count += 1
    logger.debug(f"Pattern '{pattern}' matched {matched_count} files")
```

### Add Print Statements

```python
# In discover_all_patterns()
print(f"\n✅ Discovered file extensions: {self.patterns['file_extensions']}")
print(f"✅ Discovered naming patterns: {self.patterns['file_naming_patterns']}")
print(f"✅ Generated {len(patterns)} scan patterns")
for p in patterns[:5]:
    print(f"   - {p}")
```

### Interactive Python Shell

```bash
python3
>>> from pathlib import Path
>>> from prism.pattern_discovery import PatternDiscovery
>>> 
>>> folders = [Path('/repo/actions'), Path('/repo/data')]
>>> discovery = PatternDiscovery(folders)
>>> report = discovery.discover_all_patterns()
>>> 
>>> print("Extensions:", report['file_extensions'])
>>> print("Patterns:", report['generated_scan_patterns'][:5])
>>> 
>>> # Test patterns manually
>>> for pattern in report['generated_scan_patterns']:
...     for folder in folders:
...         matches = list(folder.glob(pattern))
...         if matches:
...             print(f"{folder.name}/{pattern}: {len(matches)} files")
```

---

## ✅ Code Review Checklist

When making changes to pattern discovery or ML detection:

- [ ] Pattern discovery runs without errors
- [ ] Patterns are generated (should be 10-25 patterns)
- [ ] All selected folders are scanned
- [ ] File counts match expected values
- [ ] No hardcoded patterns for selected folders
- [ ] Patterns work correctly with `.glob()` on base folders
- [ ] Confidence threshold is applied correctly
- [ ] Multi-file test cases are grouped
- [ ] Debug output shows what's happening
- [ ] No regression in existing functionality

---

## 📝 Common Pitfalls

1. **Hardcoding Patterns**
   - ❌ WRONG: `patterns = ["**/*.py", "**/*.yaml"]` for selected folders
   - ✅ RIGHT: Discover patterns dynamically from selected folders

2. **Pattern Relativity**
   - ❌ WRONG: Generate pattern `actions/**/*` then apply to `/repo/actions/` folder
   - ✅ RIGHT: Generate pattern `**/*` or `**/*.py` to apply to any base folder

3. **Skipping Discovery**
   - ❌ WRONG: Skip pattern discovery to "save time"
   - ✅ RIGHT: Always run discovery first, then apply learned patterns

4. **Over-Excluding**
   - ❌ WRONG: `exclude_dirs` includes valid test directories
   - ✅ RIGHT: Only exclude system/cache directories (.venv, __pycache__, etc.)

5. **Ignoring Confidence Scores**
   - ❌ WRONG: Classify all files regardless of confidence
   - ✅ RIGHT: Filter by confidence threshold (75% default)

---

## 🚀 Performance Optimization

### For Large Repositories

1. **Limit File Scanning**:
   ```python
   # Only scan selected folders, not entire repo
   if discovered_patterns:
       scan_base = selected_folders  # 2,929 files
   else:
       scan_base = [repo]             # Could be millions
   ```

2. **Batch Processing**:
   ```python
   # Process files in chunks
   for chunk in chunks(files, size=100):
       features = extract_features_batch(chunk)
   ```

3. **Caching**:
   ```python
   # Cache CodeBERT embeddings
   if file not in embedding_cache:
       embedding = model.encode(content)
       embedding_cache[file] = embedding
   ```

---

## 📚 Reference Materials

- **CodeBERT**: microsoft/graphcodebert-base
- **Features Used**: File extensions, naming patterns, code structure
- **ML Model**: Random Forest classifier
- **Clustering**: Directory-based + prefix matching

---

## 🎓 Learning Resources

- Pattern Discovery: See `prism/pattern_discovery.py` - `discover_all_patterns()`
- ML Detection: See `prism/ml_framework_detector.py` - `analyze_repository()`
- CLI Integration: See `prism/cli/commands/learn_ml.py` - `execute()`

---

## 📞 Contact & Escalation

If stuck on debugging:
1. Check `PRISM_SKILL_SET.md` for similar issues
2. Review debug checklist above
3. Add logging and trace execution
4. Check git history for related commits
5. Test with minimal example (small folder)

