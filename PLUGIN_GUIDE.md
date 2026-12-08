# PRISM Plugin Guide

**Carry PRISM Everywhere** 🚀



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
├── test_execution_engine/    # Test execution
├── session_replay_engine/    # Session recording
├── integration_orchestrator/ # Workflow orchestration
├── anomaly_detector/         # Regression detection
├── config_manager/           # Configuration
├── plugins/
└── core/
    ├── errors.py             # Error handling
    └── logging/              # Logging setup
```

---

## 🔧 Configuration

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

## 📊 CLI Commands

### PRISM Commands

```bash
# General PRISM commands
prism scan --path ./src              # Scan for APIs
prism analyze --file results.json    # Analyze results
prism workflow --config pipeline     # Execute workflow
prism config --show                  # Show configuration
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
