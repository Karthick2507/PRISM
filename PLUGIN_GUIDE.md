# PRISM Plugin Guide

**Carry PRISM Everywhere** 🚀

This guide shows how to install PRISM as a portable plugin that works with Karate and other frameworks.

---

## 📦 Installation

### Option 1: Install from Source (Recommended)

```bash
# Navigate to PRISM directory
cd /path/to/PRISM

# Install as editable package (development mode)
pip install -e .

# Verify installation
prism --version
prism-karate --help
```

### Option 2: Install from PyPI (Future)

```bash
# Install from PyPI when published
pip install prism-automation

# Verify installation
prism --version
```

### Option 3: Use in Virtual Environment

```bash
# Create virtual environment
python -m venv prism_env
source prism_env/bin/activate  # On Windows: prism_env\Scripts\activate

# Install PRISM
pip install -e /path/to/PRISM

# Now PRISM is available in this environment
prism --help
```

---

## 🎯 Quick Start with Karate

### 1. Start a PRISM Session

```bash
# Start capturing API calls
prism-karate start-session --session-name "my_karate_tests"
```

### 2. Run Your Karate Tests

```bash
# In another terminal, run Karate tests
mvn test -Dtest=YourKarateTest
# or with gradle
gradle test
```

### 3. Analyze the Results

```bash
# End session and get captured calls
prism-karate end-session

# Analyze Karate test file
prism-karate analyze --test-path "src/test/java/features/api.feature"
```

### 4. Export Results

```bash
# Export as pytest tests
prism-karate export-pytest --output "generated_tests.py"

# Export as Karate feature file
prism-karate export-karate --output "generated.feature"

# Save session data
prism-karate save-session --output "session.json"
```

---

## 🐍 Python API Usage

### Basic Usage

```python
from prism.plugins.karate_bridge import KarateBridge

# Initialize bridge
bridge = KarateBridge()

# Start session
bridge.start_session("my_session")

# Your API calls happen here...
# PRISM intercepts automatically

# End session and get data
data = bridge.end_session()

# Export as tests
bridge.export_as_pytest("output/test_api.py")
bridge.export_as_karate("output/generated.feature")

# Save for later
bridge.save_session("session.json")
```

### Advanced Usage

```python
from prism.plugins.karate_bridge import KarateBridge

bridge = KarateBridge()

# Analyze existing Karate test
analysis = bridge.analyze_karate_test("src/test/features/api.feature")
print(f"Found {analysis['endpoints']} endpoints")

# Generate test scenario
scenario = bridge.generate_prism_scenario(
    name="Create User",
    description="Test user creation flow",
    api_calls=[
        {
            "method": "POST",
            "url": "/api/users",
            "status_code": 201,
            "duration_ms": 150
        }
    ]
)

# Export scenario
bridge.export_as_pytest("tests/test_users.py")
```

---

## 📂 Project Structure

After installation, PRISM provides these modules:

```
prism/
├── api_scanner/              # API endpoint discovery
├── api_extractor/            # Pattern extraction
├── network_interceptor/       # HTTP call capture
├── correlation_engine/       # UI-API linking
├── api_test_generator/       # Test code generation
├── api_models_generator/     # Data model generation
├── hybrid_test_generator/    # UI+API tests
├── test_execution_engine/    # Test execution
├── session_replay_engine/    # Session recording
├── integration_orchestrator/ # Workflow orchestration
├── anomaly_detector/         # Regression detection
├── config_manager/           # Configuration
├── plugins/
│   └── karate_bridge.py      # Karate integration
└── core/
    ├── errors.py             # Error handling
    └── logging/              # Logging setup
```

---

## 🔧 Configuration

### Environment Variables

```bash
# Set Karate integration
export PRISM_ENV=production
export PRISM_BASE_URL=https://api.example.com
export PRISM_API_TIMEOUT=60
```

### Config File

Create `.prism/config.json`:

```json
{
  "environment": "production",
  "base_url": "https://api.example.com",
  "api_timeout_seconds": 60,
  "feature_flags": {
    "enable_network_interception": true,
    "enable_correlation": true,
    "enable_test_generation": true
  }
}
```

---

## 🚀 Karate + PRISM Workflow

### Complete Integration Example

```python
# test_integration.py

import pytest
from prism.plugins.karate_bridge import KarateBridge
from prism.integration_orchestrator import IntegrationOrchestrator


class TestKarateIntegration:
    
    @pytest.fixture(autouse=True)
    def setup(self):
        """Setup PRISM for Karate tests."""
        self.bridge = KarateBridge()
        self.bridge.start_session("karate_integration")
        yield
        self.data = self.bridge.end_session()
    
    def test_karate_api_analysis(self):
        """Analyze Karate test with PRISM."""
        analysis = self.bridge.analyze_karate_test(
            "src/test/features/users.feature"
        )
        
        assert analysis["endpoints"] > 0
        print(f"Found {analysis['endpoints']} endpoints")
    
    def test_generate_from_session(self):
        """Generate tests from captured session."""
        self.bridge.export_as_pytest("output/pytest_tests.py")
        self.bridge.export_as_karate("output/generated.feature")
        
        assert True


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
```

---

## 📊 CLI Commands

### PRISM Commands

```bash
# General PRISM commands
prism scan --path ./src              # Scan for APIs
prism analyze --file results.json    # Analyze results
prism workflow --config pipeline     # Execute workflow
prism config --show                  # Show configuration
```

### Karate Bridge Commands

```bash
# Karate integration
prism-karate start-session --session-name "test_run"
prism-karate end-session
prism-karate analyze --test-path features/api.feature
prism-karate export-pytest --output generated_tests.py
prism-karate export-karate --output generated.feature
prism-karate save-session --output session.json
prism-karate load-session --input session.json
```

---

## 🔐 Security

### Sensitive Data Masking

PRISM automatically masks:
- Authorization headers and tokens
- Passwords and credentials
- API keys and secrets
- Credit card numbers
- SSN and personal data

No manual configuration needed - it's automatic!

---

## 📈 Monitoring

### View Captured Calls

```python
from prism.plugins.karate_bridge import KarateBridge

bridge = KarateBridge()
bridge.start_session("monitor")

# ... run tests ...

data = bridge.end_session()

for call in data["api_calls"]:
    print(f"{call['method']} {call['url']} -> {call['status_code']}")
```

### Export Metrics

```bash
# Save metrics for analysis
prism-karate save-session --output metrics.json

# Load and analyze
python -c "
import json
with open('metrics.json') as f:
    data = json.load(f)
    total_calls = len(data['api_calls'])
    print(f'Total API calls: {total_calls}')
"
```

---

## 🐛 Troubleshooting

### Installation Issues

```bash
# Verify installation
pip list | grep prism

# Reinstall in editable mode
pip install --force-reinstall -e /path/to/PRISM

# Check Python version
python --version  # Must be 3.9+
```

### Command Not Found

```bash
# Make sure virtual environment is activated
source prism_env/bin/activate

# Try absolute path
python -m prism.plugins.karate_bridge start-session --session-name test

# Or use full import
python -c "from prism.plugins.karate_bridge import KarateBridge; print('OK')"
```

### Network Interception Not Working

```bash
# Check configuration
python -c "
from prism.config_manager import ConfigManager
manager = ConfigManager()
config = manager.get_config()
print(f'Network interception: {config.feature_flags.is_enabled(\"enable_network_interception\")}')
"

# Enable if needed
export PRISM_FLAG_ENABLE_NETWORK_INTERCEPTION=true
```

---

## 📚 Documentation

- Full README: See `README.md`
- API Docs: See `README.md` → Comprehensive API Documentation section
- Karate Docs: https://karatelabs.github.io/karate/
- PRISM Repo: https://github.com/Karthick2507/PRISM

---

## ✨ Next Steps

1. ✅ Install PRISM as a plugin
2. ✅ Integrate with Karate
3. ✅ Run your first capture session
4. ✅ Export and analyze results
5. ✅ Generate test code
6. ✅ Monitor for regressions

---

**Version**: 1.0.0  
**Status**: Production Ready  
**Last Updated**: December 2024

For support, visit the GitHub repository or check the main README.
