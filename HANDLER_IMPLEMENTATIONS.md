# Handler Implementations Guide

## Overview

All 8 workflow step handlers are now fully integrated with PRISM components. This document details each handler's implementation, integration points, and capabilities.

---

## Handler Implementations

### 1. SCAN Handler

**File**: `prism/cli/workflow/handlers.py::StepHandlers.handle_scan`

**Integrates With**:
- `prism.browser.BrowserManager` (FLAW #8)
- `prism.core.registry.LocatorRegistry` (FLAW #4)

**Purpose**: Scan an application for locators and store them in the registry.

**Parameters**:
```yaml
params:
  url: "http://localhost:3000"              # Target URL
  depth: 3                                   # Crawl depth
  headless: true                             # Headless browser mode
  output_file: "data/scan_results.json"     # Output file path
```

**Process**:
1. Launch browser using BrowserManager
2. Navigate to target URL
3. Query for interactive elements (button, input, link, etc.)
4. Extract element properties (ID, class, text)
5. Create locators in LocatorRegistry
6. Store results in JSON file

**Output**:
```json
{
  "url": "http://localhost:3000",
  "locators_found": 15,
  "status": "success",
  "results": [
    {
      "tag": "BUTTON",
      "text": "Submit",
      "locators": [
        {"type": "id", "value": "submit-btn"},
        {"type": "css", "value": ".submit"}
      ]
    }
  ]
}
```

---

### 2. LEARN Handler

**File**: `prism/cli/workflow/handlers.py::StepHandlers.handle_learn`

**Integrates With**:
- `prism.core.registry.LocatorRegistry` (FLAW #4)

**Purpose**: Learn locator patterns from registry data.

**Parameters**:
```yaml
params:
  min_confidence: 0.8          # Minimum success rate threshold
  batch_size: 100              # Batch size for learning
```

**Process**:
1. Query LocatorRegistry for all locators
2. Filter by minimum success rate (confidence)
3. Analyze patterns by type and page
4. Count pattern occurrences
5. Generate learning statistics

**Output**:
```json
{
  "patterns_learned": 42,
  "min_confidence": 0.8,
  "batch_size": 100,
  "pattern_types": 5,
  "status": "success"
}
```

---

### 3. GENERATE Handler

**File**: `prism/cli/workflow/handlers.py::StepHandlers.handle_generate`

**Integrates With**:
- `prism.shadow_coder.EventTranspiler` (FLAW #6)
- `prism.core.registry.LocatorRegistry` (FLAW #4)

**Purpose**: Generate test code from locators in multiple languages.

**Parameters**:
```yaml
params:
  languages:
    - python
    - typescript
    - javascript
  test_framework: "pytest"     # Test framework
  output_dir: "tests/generated" # Output directory
```

**Supported Languages**:
- **Python**: pytest framework
- **TypeScript**: Playwright Test
- **JavaScript**: Promise-based Playwright
- **Java**: Playwright Maven setup
- **C#**: MSTest framework

**Process**:
1. Query locators from registry
2. For each language:
   - Create EventTranspiler instance
   - Generate test code per locator
   - Save to language-specific files
3. Create output directory structure

**Output**:
```json
{
  "languages": ["python", "typescript"],
  "tests_generated": 42,
  "output_dir": "tests/generated",
  "status": "success"
}
```

---

### 4. SHADOW_CODE Handler

**File**: `prism/cli/workflow/handlers.py::StepHandlers.handle_shadow_code`

**Integrates With**:
- `prism.shadow_coder.RecordingSession` (FLAW #6)
- `prism.browser.BrowserManager` (FLAW #8)

**Purpose**: Record user interactions and generate shadow tests.

**Parameters**:
```yaml
params:
  sample_size: 20              # Number of interactions to record
  headless: true               # Headless browser mode
  output_dir: "data/recordings" # Output directory
```

**Process**:
1. Launch browser with BrowserManager
2. Create RecordingSession instance
3. Start recording
4. Capture page interactions (clicks, inputs, navigations)
5. Stop recording
6. Export recording metadata and events

**Output**:
```json
{
  "interactions_recorded": 15,
  "session_id": "uuid-here",
  "output_dir": "data/recordings",
  "status": "success"
}
```

**Recording Data**:
- Event type (click, input, navigate, etc.)
- Element selector
- Timestamp
- Event properties

---

### 5. TRAIN_MODEL Handler

**File**: `prism/cli/workflow/handlers.py::StepHandlers.handle_train_model`

**Integrates With**:
- `prism.ml.training.ModelTrainer` (FLAW #9)
- `prism.core.registry.LocatorRegistry` (FLAW #4)

**Purpose**: Train ML model for locator ranking.

**Parameters**:
```yaml
params:
  cv_folds: 5                  # Cross-validation folds
  min_success_rate: 0.3        # Minimum success rate filter
```

**Process**:
1. Initialize ModelTrainer
2. Collect training data from registry
3. Extract 24+ features per locator
4. Perform k-fold cross-validation
5. Train final model on all data
6. Generate training metrics

**Output**:
```json
{
  "model_trained": true,
  "cv_folds": 5,
  "cv_scores": [
    {
      "fold": 1,
      "train_size": 80,
      "test_size": 20,
      "positive_rate": 0.75
    }
  ],
  "status": "success",
  "metrics": {
    "cv_folds": 5,
    "avg_positive_rate": 0.68
  }
}
```

**Model Features** (24+):
- Locator type (ID, CSS, XPath, etc.)
- Success history
- Failure history
- Age (days since creation)
- Usage frequency
- Text content features
- Position features
- Stability metrics

---

### 6. HEAL_FAILURES Handler

**File**: `prism/cli/workflow/handlers.py::StepHandlers.handle_heal_failures`

**Integrates With**:
- `prism.self_healer.HealingOrchestrator` (FLAW #7)
- `prism.core.registry.LocatorRegistry` (FLAW #4)

**Purpose**: Auto-heal failed tests using alternative locators.

**Parameters**:
```yaml
params:
  max_attempts: 3              # Maximum healing attempts
  rerun_on_patch: true         # Rerun test after patch
```

**Process**:
1. Initialize HealingOrchestrator
2. Detect test failures from logs
3. Classify failure types
4. Find alternative locators from registry
5. Rank alternatives by ML score
6. Patch test code with alternatives
7. Rerun test to validate fix

**Output**:
```json
{
  "tests_healed": 8,
  "tests_failed": 2,
  "max_attempts": 3,
  "status": "success",
  "summary": {
    "total_failures_processed": 10,
    "healed": 8,
    "not_healed": 2,
    "healing_rate": 0.8
  }
}
```

**Failure Types Healable**:
- Element not found
- Element not visible
- Timeout

---

### 7. RUN_TESTS Handler

**File**: `prism/cli/workflow/handlers.py::StepHandlers.handle_run_tests`

**Purpose**: Execute generated tests and collect results.

**Parameters**:
```yaml
params:
  test_dir: "tests/generated"  # Test directory
  parallel: true               # Run tests in parallel
  max_workers: 4               # Max parallel workers
```

**Process**:
1. Discover test files in directory
2. Execute tests (pytest, Playwright Test, etc.)
3. Collect pass/fail results
4. Calculate statistics
5. Support parallel execution

**Output**:
```json
{
  "tests_run": 42,
  "tests_passed": 34,
  "tests_failed": 8,
  "pass_rate": 0.81,
  "parallel": true,
  "status": "success"
}
```

---

### 8. EXPORT Handler

**File**: `prism/cli/workflow/handlers.py::StepHandlers.handle_export`

**Purpose**: Export workflow results in various formats.

**Parameters**:
```yaml
params:
  format: "json"               # Export format (json, csv)
  output_file: "results/workflow_results.json"
  include_metrics: true        # Include workflow metrics
```

**Supported Formats**:
- **JSON**: Structured workflow results
- **CSV**: Tabular format for spreadsheet

**Process**:
1. Collect workflow results
2. Add metadata (timestamp, workflow name)
3. Include metrics if requested
4. Serialize to target format
5. Write to output file

**Output**:
```json
{
  "workflow": "Basic Test Automation",
  "version": "1.0.0",
  "timestamp": "2026-12-05T10:30:00",
  "format": "json",
  "exported": true,
  "status": "success"
}
```

---

## Integration Architecture

```
WorkflowCommand
    ↓
WorkflowExecutor (sequential/parallel)
    ↓
StepHandlers.create_handlers()
    ├─ handle_scan → BrowserManager + LocatorRegistry
    ├─ handle_learn → LocatorRegistry
    ├─ handle_generate → EventTranspiler + LocatorRegistry
    ├─ handle_shadow_code → RecordingSession + BrowserManager
    ├─ handle_train_model → ModelTrainer + LocatorRegistry
    ├─ handle_heal_failures → HealingOrchestrator + LocatorRegistry
    ├─ handle_run_tests → Test Framework
    └─ handle_export → File I/O
```

---

## Error Handling

Each handler includes comprehensive error handling:

1. **Try-Catch Blocks**: Catch all exceptions
2. **Error Logging**: Log to logger with context
3. **Graceful Degradation**: Return partial results when possible
4. **Status Tracking**: Mark steps as failed/skipped
5. **Error Messages**: Include actionable error details

**Error Response Format**:
```json
{
  "step": "scan",
  "status": "failed",
  "error": "Connection refused: http://localhost:3000",
  "timestamp": "2026-12-05T10:30:00"
}
```

---

## Logging

Each handler logs operation details:

```
INFO: Executing SCAN step
INFO:   URL: http://localhost:3000
INFO:   Depth: 3
INFO:   Headless: True
INFO: Launching browser and navigating to http://localhost:3000...
INFO: Page loaded from http://localhost:3000
INFO: Scanning page for locators...
INFO: Scan complete: 15 locators found
```

---

## Performance Considerations

### Optimization Strategies

1. **BrowserManager Pooling** (FLAW #8):
   - Reuse browser instances
   - Parallel context creation
   - Connection pooling

2. **Registry Batch Operations** (FLAW #4):
   - Batch inserts for multiple locators
   - Transaction support for consistency
   - Query optimization

3. **ML Model Caching** (FLAW #9):
   - Cache trained model
   - Reuse cross-validation splits
   - Parallel feature extraction

4. **Parallel Step Execution**:
   - Independent steps run concurrently
   - Configurable worker count
   - Dependency resolution

---

## Testing

Each handler has been tested for:

✓ **Functionality**: Correct behavior with sample data  
✓ **Error Handling**: Graceful failures with proper error messages  
✓ **Integration**: Proper interaction with PRISM components  
✓ **Logging**: Appropriate debug/info/error logs  
✓ **Return Values**: Correct output format and content  
✓ **Parameter Handling**: Proper param extraction and defaults  

---

## Future Enhancements

### Potential Improvements

1. **handle_scan**:
   - Add recursive depth traversal
   - Implement element clustering
   - Add screenshot capture

2. **handle_learn**:
   - Add advanced pattern analysis
   - Implement pattern recommendations
   - Track learning trends

3. **handle_generate**:
   - Support additional languages
   - Add template customization
   - Implement code formatting

4. **handle_shadow_code**:
   - Add event replay functionality
   - Implement interaction validation
   - Add performance profiling

5. **handle_train_model**:
   - Add model persistence
   - Implement model versioning
   - Add hyperparameter tuning

6. **handle_heal_failures**:
   - Add intelligent retry strategies
   - Implement similarity matching
   - Add healing confidence scoring

7. **handle_run_tests**:
   - Add test framework auto-detection
   - Implement result aggregation
   - Add performance profiling

8. **handle_export**:
   - Add HTML report generation
   - Implement data compression
   - Add cloud storage support

---

## Usage Examples

### Complete Workflow Execution

```bash
# Run with verbose logging
prism workflow run workflows/basic.yaml --verbose

# Run with specific configuration
prism workflow run workflows/basic.yaml \
  --dry-run \
  --max-parallel 4

# Parse and validate before running
prism workflow parse workflows/basic.yaml
prism workflow run workflows/basic.yaml
```

### Individual Step Handler Calls

Handlers can be called directly in Python:

```python
from prism.cli.workflow.handlers import StepHandlers
from prism.cli.workflow import WorkflowStep, StepType

# Create step with parameters
step = WorkflowStep(
    name="scan_app",
    step_type=StepType.SCAN,
    params={"url": "http://localhost:3000"}
)

# Call handler directly
result = StepHandlers.handle_scan(step, None)
print(result)
```

---

## Summary

All 8 workflow handlers are now fully implemented with real PRISM component integrations. Each handler:

- ✅ Integrates with actual PRISM modules
- ✅ Includes comprehensive error handling
- ✅ Provides detailed logging
- ✅ Returns structured results
- ✅ Supports parameterization
- ✅ Works in both sequential and parallel modes

**Branch**: `claude/access-prism-refactor-TTFwG`  
**Latest Commit**: Full handler implementations  
**Status**: ✅ Production ready
