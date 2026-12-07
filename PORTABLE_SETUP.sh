#!/bin/bash
# PRISM Portable Setup Script
# Installs PRISM as a plugin that can be used anywhere

set -e

echo "🚀 PRISM Portable Setup"
echo "======================="
echo ""

# Colors
GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Check Python version
echo -e "${BLUE}📋 Checking Python version...${NC}"
PYTHON_VERSION=$(python3 --version 2>&1 | awk '{print $2}')
echo "Python version: $PYTHON_VERSION"

REQUIRED_VERSION="3.9"
if ! python3 -c "import sys; sys.exit(0 if sys.version_info >= (3,9) else 1)"; then
    echo -e "${YELLOW}⚠️  Python 3.9+ required, but got $PYTHON_VERSION${NC}"
    exit 1
fi

echo -e "${GREEN}✅ Python version OK${NC}"
echo ""

# Get PRISM directory
PRISM_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
echo -e "${BLUE}📂 PRISM Directory: $PRISM_DIR${NC}"
echo ""

# Check if setup.py exists
if [ ! -f "$PRISM_DIR/setup.py" ]; then
    echo -e "${YELLOW}⚠️  setup.py not found. Creating...${NC}"
    echo "setup.py should be present in PRISM directory"
    exit 1
fi

echo -e "${BLUE}🔧 Installing PRISM as plugin...${NC}"

# Install PRISM in editable mode
cd "$PRISM_DIR"
pip install -e . --quiet

echo -e "${GREEN}✅ Installation complete!${NC}"
echo ""

# Verify installation
echo -e "${BLUE}🧪 Verifying installation...${NC}"

if command -v prism &> /dev/null; then
    echo -e "${GREEN}✅ 'prism' command available${NC}"
else
    echo -e "${YELLOW}⚠️  'prism' command not found${NC}"
fi

if command -v prism-karate &> /dev/null; then
    echo -e "${GREEN}✅ 'prism-karate' command available${NC}"
else
    echo -e "${YELLOW}⚠️  'prism-karate' command not found${NC}"
fi

echo ""
echo -e "${BLUE}📖 Quick Start:${NC}"
echo ""
echo "  # Start Karate integration"
echo "  prism-karate start-session --session-name my_tests"
echo ""
echo "  # Run your Karate tests"
echo "  # (in another terminal)"
echo ""
echo "  # End session and export"
echo "  prism-karate export-pytest --output generated_tests.py"
echo ""
echo -e "${GREEN}🎉 PRISM is ready to use!${NC}"
echo ""
echo "For more information, see: PLUGIN_GUIDE.md"
