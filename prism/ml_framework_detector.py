"""
ML Framework Detector - CodeBERT + GraphCodeBERT POC

Automatically detects test framework structure using ML:
- File type classification (Test/Action/Page/Data)
- Relationship detection (which files work together)
- Framework pattern recognition
"""

import logging
import numpy as np
from pathlib import Path
from typing import Dict, List, Tuple, Any, Optional
import json
import re

logger = logging.getLogger(__name__)

try:
    from transformers import AutoTokenizer, AutoModel
    import torch
    HAS_TRANSFORMERS = True
    # Check PyTorch version
    torch_version = tuple(map(int, torch.__version__.split('.')[:2]))
    if torch_version < (2, 6):
        logger.warning(f"PyTorch {torch.__version__} < 2.6 required. Upgrade: pip install --upgrade torch")
except ImportError:
    HAS_TRANSFORMERS = False
    logger.warning("Transformers not installed. Install with: pip install transformers torch")

try:
    from sklearn.ensemble import RandomForestClassifier
    from sklearn.preprocessing import StandardScaler
    from sklearn.cluster import DBSCAN
    HAS_SKLEARN = True
except ImportError:
    HAS_SKLEARN = False
    logger.warning("scikit-learn not installed. Install with: pip install scikit-learn")


class CodeBERTFeatureExtractor:
    """Extract code embeddings using CodeBERT."""

    def __init__(self, model_name: str = "microsoft/graphcodebert-base"):
        """Initialize feature extractor."""
        if not HAS_TRANSFORMERS:
            logger.error("Transformers required for CodeBERT")
            self.model = None
            self.tokenizer = None
            return

        logger.info(f"Loading {model_name}...")
        try:
            self.tokenizer = AutoTokenizer.from_pretrained(model_name)
            self.model = AutoModel.from_pretrained(model_name)
            self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
            self.model.to(self.device)
            logger.info(f"✓ Model loaded on {self.device}")
        except Exception as e:
            logger.error(f"Failed to load model: {e}")
            self.model = None
            self.tokenizer = None

    def extract_embedding(self, code: str, max_length: int = 512) -> Optional[np.ndarray]:
        """Extract embedding from code using CodeBERT."""
        if self.model is None or self.tokenizer is None:
            return None

        try:
            # Tokenize
            inputs = self.tokenizer.encode(code, max_length=max_length, truncation=True, return_tensors="pt")
            inputs = inputs.to(self.device)

            # Get embedding
            with torch.no_grad():
                outputs = self.model(inputs)
                embedding = outputs.last_hidden_state[:, 0, :].cpu().numpy()

            return embedding[0]

        except Exception as e:
            logger.warning(f"Embedding extraction failed: {e}")
            return None


class CodeFeatureAnalyzer:
    """Extract hand-crafted features from code for classification."""

    @staticmethod
    def extract_features(code: str, filename: str) -> Dict[str, float]:
        """Extract features that indicate file type."""
        features = {
            # Naming patterns
            "has_test_prefix": 1.0 if filename.lower().startswith("test") else 0.0,
            "has_action_in_name": 1.0 if "action" in filename.lower() else 0.0,
            "has_page_in_name": 1.0 if ("page" in filename.lower() or "screen" in filename.lower()) else 0.0,
            "has_data_extension": 1.0 if filename.endswith(".yaml") or filename.endswith(".json") else 0.0,

            # Code structure
            "has_unittest_import": 1.0 if "unittest" in code or "pytest" in code else 0.0,
            "has_pageobject_pattern": 1.0 if "BasePage" in code or "Page" in code and "class" in code else 0.0,
            "has_action_pattern": 1.0 if "def action_" in code or "def " in code and len(re.findall(r"def \w+", code)) > 5 else 0.0,

            # Import patterns
            "imports_page": 1.0 if "from" in code and "page" in code.lower() else 0.0,
            "imports_action": 1.0 if "from" in code and "action" in code.lower() else 0.0,
            "imports_data": 1.0 if "from" in code and "data" in code.lower() else 0.0,

            # Class/Function density
            "class_count": float(len(re.findall(r"class \w+", code))),
            "function_count": float(len(re.findall(r"def \w+", code))),
            "test_method_count": float(len(re.findall(r"def test_\w+", code))),

            # Assertion patterns
            "has_assertions": 1.0 if "assert" in code else 0.0,
            "assertion_count": float(len(re.findall(r"assert ", code))),

            # Locator patterns
            "has_locators": 1.0 if "#" in code or "[data-" in code or "xpath" in code.lower() else 0.0,
            "locator_count": float(len(re.findall(r"['\"]([#\[].*?)['\"]", code))),

            # Data patterns
            "is_yaml": 1.0 if filename.endswith(".yaml") or filename.endswith(".yml") else 0.0,
            "is_json": 1.0 if filename.endswith(".json") else 0.0,
            "data_structure_markers": float(len(re.findall(r":\s*\[|\{\s*|^-\s", code, re.MULTILINE))),

            # Setup/teardown
            "has_setup": 1.0 if "setup" in code.lower() or "@before" in code.lower() else 0.0,
            "has_teardown": 1.0 if "teardown" in code.lower() or "@after" in code.lower() else 0.0,

            # Code length indicators
            "line_count": float(len(code.split("\n"))),
            "avg_line_length": float(np.mean([len(line) for line in code.split("\n") if line.strip()]) if code.strip() else 0.0),
        }

        # FIX #4: Replace NaN values with 0.0 to prevent classifier corruption
        for key in features:
            if isinstance(features[key], float) and np.isnan(features[key]):
                features[key] = 0.0

        return features


class FileTypeClassifier:
    """Classify file types using ML."""

    # File type labels
    FILE_TYPES = {
        "test": 0,
        "action": 1,
        "page": 2,
        "data": 3,
    }

    REVERSE_TYPES = {v: k for k, v in FILE_TYPES.items()}

    def __init__(self):
        """Initialize classifier."""
        if not HAS_SKLEARN:
            logger.error("scikit-learn required for classification")
            self.classifier = None
            return

        self.classifier = RandomForestClassifier(n_estimators=100, random_state=42)
        self.scaler = StandardScaler()
        self.is_trained = False
        logger.info("FileTypeClassifier initialized")

    def train(self, X: np.ndarray, y: np.ndarray):
        """Train classifier on features."""
        if self.classifier is None:
            return False

        try:
            X_scaled = self.scaler.fit_transform(X)
            self.classifier.fit(X_scaled, y)
            self.is_trained = True
            logger.info("✓ Classifier trained")
            return True
        except Exception as e:
            logger.error(f"Training failed: {e}")
            return False

    def predict(self, features: np.ndarray) -> Tuple[str, float]:
        """Predict file type and confidence."""
        if self.classifier is None or not self.is_trained:
            return "unknown", 0.0

        try:
            features_scaled = self.scaler.transform(features.reshape(1, -1))
            probabilities = self.classifier.predict_proba(features_scaled)[0]
            max_prob_idx = np.argmax(probabilities)
            max_prob = probabilities[max_prob_idx]

            file_type = self.REVERSE_TYPES.get(max_prob_idx, "unknown")
            return file_type, float(max_prob)

        except Exception as e:
            logger.warning(f"Prediction failed: {e}")
            return "unknown", 0.0


class FrameworkRelationshipDetector:
    """Detect relationships between files."""

    @staticmethod
    def detect_imports(code: str) -> List[str]:
        """Extract imported modules."""
        imports = re.findall(r"(?:from|import)\s+(\w+)", code)
        return imports

    @staticmethod
    def detect_dependencies(files_data: Dict[str, str]) -> Dict[str, List[str]]:
        """Detect which files depend on which."""
        dependencies = {}

        for filename, code in files_data.items():
            imports = FrameworkRelationshipDetector.detect_imports(code)
            dependencies[filename] = imports

        return dependencies

    @staticmethod
    def cluster_related_files(files_data: Dict[str, str], file_types: Dict[str, str]) -> List[List[str]]:
        """Cluster files that belong together (improved grouping)."""
        # FIX #5: Group by directory first, then by relationships
        clusters = []
        processed = set()

        # Group files by test suite/module
        test_groups = {}
        for filename in files_data:
            # Extract directory path as group key
            parts = filename.split('/')
            # Use first 1-2 directory levels as group
            if len(parts) > 1:
                group_key = '/'.join(parts[:-1])
            else:
                group_key = "root"

            if group_key not in test_groups:
                test_groups[group_key] = []
            test_groups[group_key].append(filename)

        # Create clusters from groups, merging small ones
        for group_key, group_files in test_groups.items():
            if any(f in processed for f in group_files):
                continue

            cluster = set(group_files)

            # For each test file, add its related action/page/data files
            for filename in group_files:
                if file_types.get(filename) == "test":
                    # Find action/page/data for this test
                    base_name = filename.split('/')[-1].replace("test_", "").replace(".py", "")
                    for other_file in files_data:
                        if other_file not in cluster and other_file not in processed:
                            other_name = other_file.split('/')[-1].lower()
                            if base_name in other_name or other_name.startswith("action") or other_name.startswith("page"):
                                cluster.add(other_file)

            if cluster and all(f not in processed for f in cluster):
                clusters.append(list(cluster))
                processed.update(cluster)

        # Add remaining unprocessed files as single-file clusters
        for filename in files_data:
            if filename not in processed:
                clusters.append([filename])
                processed.add(filename)

        return clusters


class MLFrameworkDetector:
    """Main framework detector using ML."""

    def __init__(self):
        """Initialize detector."""
        self.codebert_extractor = CodeBERTFeatureExtractor()
        self.feature_analyzer = CodeFeatureAnalyzer()
        self.classifier = FileTypeClassifier()
        self.relationship_detector = FrameworkRelationshipDetector()
        logger.info("MLFrameworkDetector initialized")

    def analyze_repository(self, repo_path: str, selected_folders: Optional[List[Path]] = None,
                          discovered_patterns: Optional[List[str]] = None,
                          confidence_threshold: float = 0.75) -> Dict[str, Any]:
        """Analyze repository and detect framework structure.

        Args:
            repo_path: Path to repository
            selected_folders: If provided, only scan these folders
            discovered_patterns: If provided, use these patterns instead of hardcoded
            confidence_threshold: Minimum confidence for classification (0.0-1.0)
        """
        repo = Path(repo_path)

        logger.info(f"Analyzing repository: {repo}")
        if selected_folders:
            logger.info(f"Scanning {len(selected_folders)} selected folders")
        if discovered_patterns:
            logger.info(f"Using {len(discovered_patterns)} discovered patterns")

        # Gather all test-related files
        files_data = self._gather_test_files(repo, selected_folders=selected_folders,
                                            discovered_patterns=discovered_patterns)
        if not files_data:
            logger.warning("No test files found")
            return {}

        logger.info(f"Found {len(files_data)} test files")

        # Extract features for each file
        file_features = {}
        for filename, code in files_data.items():
            features = self.feature_analyzer.extract_features(code, filename)
            file_features[filename] = features

        # Try to get CodeBERT embeddings
        embeddings = {}
        if self.codebert_extractor.model is not None:
            logger.info("Extracting CodeBERT embeddings...")
            for filename, code in files_data.items():
                embedding = self.codebert_extractor.extract_embedding(code)
                if embedding is not None:
                    embeddings[filename] = embedding

        # Classify file types
        logger.info("Classifying file types...")
        file_types = {}
        for filename, features in file_features.items():
            features_array = np.array(list(features.values())).reshape(1, -1)
            # For now, use rule-based classification as ML baseline
            file_type = self._classify_by_rules(features, filename)
            file_types[filename] = file_type

        # Detect relationships
        logger.info("Detecting file relationships...")
        dependencies = self.relationship_detector.detect_dependencies(files_data)
        clusters = self.relationship_detector.cluster_related_files(files_data, file_types)

        # Build result
        result = {
            "repository": str(repo),
            "files_analyzed": len(files_data),
            "file_classifications": file_types,
            "dependencies": dependencies,
            "file_clusters": clusters,
            "has_embeddings": len(embeddings) > 0,
            "recommendations": self._generate_recommendations(file_types, clusters),
        }

        return result

    def _gather_test_files(self, repo: Path, selected_folders: Optional[List[Path]] = None,
                          discovered_patterns: Optional[List[str]] = None) -> Dict[str, str]:
        """Gather test files, respecting .gitignore and excluding noise directories.

        Args:
            repo: Repository root path
            selected_folders: If provided, only scan these folders
            discovered_patterns: If provided, use these discovered patterns
        """
        files = {}

        # Determine which folders to scan
        scan_base = selected_folders if selected_folders else [repo]

        # Different patterns based on whether we're scanning selected folders or full repo
        if discovered_patterns:
            # Use discovered patterns from pattern discovery
            patterns = discovered_patterns
            logger.info(f"🎯 Using {len(patterns)} discovered patterns")
        elif selected_folders:
            # When scanning selected folders without discovery, use broad patterns
            patterns = [
                "**/*.py",           # All Python files
                "**/*.yaml",         # All YAML files
                "**/*.yml",          # Alternative YAML
                "**/*.feature",      # BDD feature files
                "**/*.json",         # JSON data files
                "**/*.properties",   # Property files
            ]
            logger.info(f"Using broad patterns for {len(selected_folders)} selected folders")
        else:
            # Full repo scan: use specific patterns
            patterns = [
                # Filename-based patterns
                "**/*test*.py", "**/*action*.py", "**/*page*.py",
                "**/*data*.yaml", "**/*data*.yml",

                # Directory-based patterns
                "actions/**/*.py",           # All .py files under actions/
                "action/**/*.py",            # Alternative: action/ folder
                "page_objects/**/*.py",      # Page objects folder
                "pages/**/*.py",             # Pages folder
                "ui/**/*.py",                # UI folder
                "pageobjects/**/*.py",       # pageobjects/ (alternate spelling)
                "keywords/**/*.py",          # Keyword-based actions
                "fixtures/**/*.yaml",        # Test fixtures
                "data/**/*.yaml",            # Data folder with YAML
            ]

        # Always exclude these directories (system/cache)
        exclude_dirs = {".venv", "venv", ".env", "__pycache__", ".git", ".pytest_cache",
                       "node_modules", "site-packages", ".egg-info", "build", "dist", "pipeline"}

        # Read .gitignore patterns if available
        gitignore_patterns = self._read_gitignore(repo)

        # Counters for verbose logging
        excluded_by_dir = 0
        excluded_by_gitignore = 0
        excluded_by_empty = 0

        for pattern in patterns:
            for base_folder in scan_base:
                for file_path in base_folder.glob(pattern):
                    relative_path = file_path.relative_to(repo)

                    # Skip if in excluded directory
                    if any(excluded in file_path.parts for excluded in exclude_dirs):
                        excluded_by_dir += 1
                        logger.debug(f"🚫 Dir excluded: {relative_path}")
                        continue

                    # Skip if matches .gitignore
                    if self._matches_gitignore(str(relative_path), gitignore_patterns):
                        excluded_by_gitignore += 1
                        logger.debug(f"🚫 Gitignore excluded: {relative_path}")
                        continue

                    if file_path.is_file():
                        try:
                            # FIX #2: Handle encoding errors gracefully
                            content = file_path.read_text(encoding='utf-8', errors='ignore')
                            # FIX #4: Skip empty files to avoid NaN in feature extraction
                            if not content.strip():
                                excluded_by_empty += 1
                                logger.debug(f"🚫 Empty file excluded: {relative_path}")
                                continue
                            files[str(relative_path)] = content
                            logger.debug(f"✅ Included: {relative_path}")
                        except Exception as e:
                            logger.debug(f"Failed to read {file_path}: {e}")

        # Summary logging
        total_excluded = excluded_by_dir + excluded_by_gitignore + excluded_by_empty
        logger.info(f"📊 File Filtering Summary:")
        logger.info(f"   ├─ Included: {len(files)} files ✅")
        logger.info(f"   ├─ Excluded by directory: {excluded_by_dir} files")
        logger.info(f"   ├─ Excluded by .gitignore: {excluded_by_gitignore} files")
        logger.info(f"   └─ Excluded by empty content: {excluded_by_empty} files")
        logger.info(f"   └─ Total excluded: {total_excluded} files")

        return files

    @staticmethod
    def _read_gitignore(repo: Path) -> List[str]:
        """Read .gitignore patterns."""
        gitignore_path = repo / ".gitignore"
        patterns = []

        if gitignore_path.exists():
            try:
                content = gitignore_path.read_text(encoding='utf-8', errors='ignore')
                for line in content.split('\n'):
                    line = line.strip()
                    # Skip comments and empty lines
                    if line and not line.startswith('#'):
                        patterns.append(line)
                logger.info(f"📄 .gitignore loaded: {len(patterns)} patterns")
                logger.debug(f"   Patterns: {patterns[:10]}...")  # Show first 10
            except Exception as e:
                logger.warning(f"Failed to read .gitignore: {e}")
        else:
            logger.info(f"⚠️  No .gitignore found in {repo}")

        return patterns

    @staticmethod
    def _matches_gitignore(file_path: str, patterns: List[str]) -> bool:
        """Check if file matches any gitignore pattern."""
        import fnmatch

        for pattern in patterns:
            # Handle directory patterns
            if pattern.endswith('/'):
                dir_pattern = pattern.rstrip('/')
                if file_path.startswith(dir_pattern + '/') or file_path == dir_pattern:
                    return True
            # Handle file patterns
            elif fnmatch.fnmatch(file_path, pattern):
                return True
            # Handle nested patterns like node_modules/**
            elif '**' in pattern:
                pattern_simple = pattern.replace('**/', '').replace('/**', '')
                if pattern_simple in file_path:
                    return True

        return False

    @staticmethod
    def _classify_by_rules(features: Dict[str, float], filename: str) -> str:
        """Rule-based file classification (baseline)."""
        # Data files
        if features["is_yaml"] or features["is_json"]:
            return "data"

        # Page/UI files
        if features["has_page_in_name"] or (features["has_pageobject_pattern"] and not features["test_method_count"]):
            return "page"

        # Action files
        if features["has_action_in_name"] or (features["function_count"] > 5 and features["has_setup"]):
            return "action"

        # Test files
        if features["has_test_prefix"] or features["test_method_count"] > 0:
            return "test"

        # Default based on strongest signal
        if features["class_count"] > 0 and features["test_method_count"] == 0:
            return "page"
        elif features["function_count"] > 5:
            return "action"
        elif features["has_assertions"]:
            return "test"

        return "unknown"

    @staticmethod
    def _generate_recommendations(file_types: Dict[str, str], clusters: List[List[str]]) -> List[str]:
        """Generate configuration recommendations."""
        recommendations = []

        # Count file types
        type_counts = {}
        for ftype in file_types.values():
            type_counts[ftype] = type_counts.get(ftype, 0) + 1

        # Build recommendations
        if "test" in type_counts:
            recommendations.append(f"✓ Found {type_counts['test']} test files")
        if "action" in type_counts:
            recommendations.append(f"✓ Found {type_counts['action']} action files")
        if "page" in type_counts:
            recommendations.append(f"✓ Found {type_counts['page']} page object files")
        if "data" in type_counts:
            recommendations.append(f"✓ Found {type_counts['data']} data files")

        if len(clusters) > 0:
            recommendations.append(f"✓ Identified {len(clusters)} test case clusters")

        return recommendations


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)

    # Example usage
    detector = MLFrameworkDetector()
    result = detector.analyze_repository("/path/to/karate/tests")
    print(json.dumps(result, indent=2))
