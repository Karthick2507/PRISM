"""Pattern Discovery Engine - Learn framework patterns from selected folders."""
import logging
from pathlib import Path
from typing import Dict, List, Set, Any, Tuple
from collections import defaultdict
import re

logger = logging.getLogger(__name__)


class PatternDiscovery:
    """Discover patterns from selected folders (no hardcoding)."""

    def __init__(self, folders: List[Path]):
        """Initialize with folders to analyze."""
        self.folders = folders
        self.patterns = {
            'file_extensions': set(),
            'file_naming_patterns': defaultdict(list),  # extension -> naming patterns
            'folder_structure': {},  # folder_name -> file_count
            'code_patterns': defaultdict(set),  # pattern_type -> patterns found
            'file_count_by_type': defaultdict(int),
            'total_files': 0,
        }

    def discover_all_patterns(self) -> Dict[str, Any]:
        """Run complete pattern discovery."""
        logger.info(f"🔍 Discovering patterns from {len(self.folders)} selected folders...")

        # 1. Scan and collect metadata
        self._discover_file_extensions()
        self._discover_folder_structure()
        self._discover_naming_patterns()
        self._discover_code_patterns()

        # 2. Build scan patterns from discoveries
        scan_patterns = self._build_scan_patterns()

        # 3. Create report
        report = self._create_discovery_report(scan_patterns)

        return report

    def _discover_file_extensions(self) -> None:
        """Discover what file types exist in selected folders."""
        logger.info("  ├─ Discovering file extensions...")

        for folder in self.folders:
            for file_path in folder.rglob('*'):
                if file_path.is_file():
                    self.patterns['file_extensions'].add(file_path.suffix.lower())
                    self.patterns['file_count_by_type'][file_path.suffix.lower()] += 1
                    self.patterns['total_files'] += 1

        logger.debug(f"    Found extensions: {sorted(self.patterns['file_extensions'])}")

    def _discover_folder_structure(self) -> None:
        """Discover folder structure and hierarchy."""
        logger.info("  ├─ Discovering folder structure...")

        for folder in self.folders:
            # Count direct subdirectories
            try:
                subdirs = [d for d in folder.iterdir() if d.is_dir()]
                self.patterns['folder_structure'][folder.name] = {
                    'subfolders': [d.name for d in subdirs],
                    'file_count': sum(1 for _ in folder.rglob('*') if _.is_file()),
                }
            except Exception as e:
                logger.debug(f"    Error scanning {folder}: {e}")

        logger.debug(f"    Folder structure: {self.patterns['folder_structure']}")

    def _discover_naming_patterns(self) -> None:
        """Discover naming conventions in files."""
        logger.info("  ├─ Discovering naming patterns...")

        for folder in self.folders:
            for file_path in folder.rglob('*'):
                if file_path.is_file():
                    ext = file_path.suffix.lower()
                    name = file_path.stem.lower()

                    # Discover naming patterns
                    patterns = []

                    # Prefix patterns
                    if name.startswith('test_'):
                        patterns.append('test_*')
                    if name.startswith('spec_'):
                        patterns.append('spec_*')
                    if name.startswith('it_'):
                        patterns.append('it_*')

                    # Suffix patterns
                    if name.endswith('_test'):
                        patterns.append('*_test')
                    if name.endswith('_spec'):
                        patterns.append('*_spec')
                    if name.endswith('_fixture'):
                        patterns.append('*_fixture')

                    # Word-based patterns
                    if 'test' in name:
                        patterns.append('*test*')
                    if 'action' in name:
                        patterns.append('*action*')
                    if 'page' in name or 'screen' in name:
                        patterns.append('*page*')
                    if 'feature' in name:
                        patterns.append('*.feature')
                    if 'data' in name or 'fixture' in name:
                        patterns.append('*data*')

                    # Case patterns (Test, Spec, IT)
                    if file_path.stem[0].isupper():
                        if file_path.stem.startswith('Test'):
                            patterns.append('Test*')
                        if file_path.stem.startswith('Spec'):
                            patterns.append('Spec*')

                    self.patterns['file_naming_patterns'][ext].extend(patterns)

        # Deduplicate and rank patterns
        for ext, pats in self.patterns['file_naming_patterns'].items():
            unique_patterns = list(set(pats))
            self.patterns['file_naming_patterns'][ext] = unique_patterns
            logger.debug(f"    {ext}: {unique_patterns}")

    def _discover_code_patterns(self) -> None:
        """Discover code-level patterns (imports, classes, functions)."""
        logger.info("  ├─ Discovering code patterns...")

        for folder in self.folders:
            for file_path in folder.rglob('*.py'):
                try:
                    content = file_path.read_text(encoding='utf-8', errors='ignore')

                    # Discover imports
                    imports = re.findall(r'from\s+(\w+)', content)
                    for imp in imports:
                        self.patterns['code_patterns']['imports'].add(imp.lower())

                    # Discover class patterns
                    classes = re.findall(r'class\s+(\w+)', content)
                    for cls in classes:
                        if 'Test' in cls or 'test' in cls.lower():
                            self.patterns['code_patterns']['test_class_patterns'].add(cls)
                        if 'Page' in cls or 'page' in cls.lower():
                            self.patterns['code_patterns']['page_class_patterns'].add(cls)
                        if 'Action' in cls or 'action' in cls.lower():
                            self.patterns['code_patterns']['action_class_patterns'].add(cls)

                    # Discover test methods
                    if 'def test_' in content or '@test' in content.lower():
                        self.patterns['code_patterns']['test_methods'].add('test_*')

                except Exception as e:
                    logger.debug(f"    Error reading {file_path}: {e}")

        logger.debug(f"    Code patterns discovered: {dict(self.patterns['code_patterns'])}")

    def _build_scan_patterns(self) -> List[str]:
        """Build scan patterns from discovered patterns (relative to selected folders)."""
        logger.info("  └─ Building dynamic scan patterns...")

        patterns = []

        # 1. All discovered extensions (match ANY file with these extensions)
        for ext in sorted(self.patterns['file_extensions']):
            patterns.append(f"**/*{ext}")

        # 2. Discovered naming patterns (match files with specific names)
        for ext, naming_pats in self.patterns['file_naming_patterns'].items():
            for pat in set(naming_pats):  # Deduplicate
                patterns.append(f"**/{pat}{ext}")

        # 3. Discovered subfolders within selected folders (match contents)
        for folder_name, info in self.patterns['folder_structure'].items():
            for subdir in info.get('subfolders', []):
                # Pattern is relative to the selected folder, not the repo
                # E.g., if selected_folder is 'actions/', pattern should be 'helpers/**/*'
                patterns.append(f"{subdir}/**/*")

        # Deduplicate and sort
        patterns = sorted(list(set(patterns)))
        logger.debug(f"    Generated {len(patterns)} patterns")
        logger.debug(f"    Patterns: {patterns[:10]}...")  # Show first 10

        return patterns

    def _create_discovery_report(self, patterns: List[str]) -> Dict[str, Any]:
        """Create detailed discovery report."""
        return {
            'discovered': True,
            'total_files_analyzed': self.patterns['total_files'],
            'file_extensions': sorted(self.patterns['file_extensions']),
            'file_count_by_type': dict(self.patterns['file_count_by_type']),
            'folder_structure': self.patterns['folder_structure'],
            'naming_patterns': {k: list(v) for k, v in self.patterns['file_naming_patterns'].items()},
            'code_patterns': {k: list(v) for k, v in self.patterns['code_patterns'].items()},
            'generated_scan_patterns': patterns,
            'patterns_count': len(patterns),
        }

    def print_discovery_report(self, report: Dict[str, Any]) -> None:
        """Print human-readable discovery report."""
        print("\n" + "=" * 70)
        print("🔍 PATTERN DISCOVERY REPORT")
        print("=" * 70)

        print(f"\n📊 Statistics:")
        print(f"  ├─ Total files analyzed: {report['total_files_analyzed']}")
        print(f"  ├─ File extensions found: {len(report['file_extensions'])}")
        print(f"  ├─ Naming patterns found: {sum(len(v) for v in report['naming_patterns'].values())}")
        print(f"  └─ Dynamic patterns generated: {report['patterns_count']}")

        print(f"\n📁 File Extensions Discovered:")
        for ext, count in sorted(report['file_count_by_type'].items()):
            print(f"  ├─ {ext:<10} ({count} files)")

        print(f"\n🏗️  Folder Structure:")
        for folder_name, info in report['folder_structure'].items():
            print(f"  ├─ {folder_name}/")
            for subdir in info.get('subfolders', [])[:5]:  # Show first 5
                print(f"  │  ├─ {subdir}/")
            if len(info.get('subfolders', [])) > 5:
                print(f"  │  └─ ... and {len(info['subfolders']) - 5} more")

        print(f"\n🔤 Naming Patterns Discovered:")
        for ext, patterns in sorted(report['naming_patterns'].items()):
            if patterns:
                print(f"  ├─ {ext}: {', '.join(patterns[:3])}")
                if len(patterns) > 3:
                    print(f"  │  └─ ... and {len(patterns) - 3} more")

        print(f"\n💻 Code Patterns Discovered:")
        for pattern_type, patterns in sorted(report['code_patterns'].items()):
            if patterns:
                print(f"  ├─ {pattern_type}: {', '.join(list(patterns)[:2])}")

        print(f"\n📋 Sample Dynamic Patterns (first 10):")
        for i, pattern in enumerate(report['generated_scan_patterns'][:10], 1):
            print(f"  ├─ {pattern}")
        if len(report['generated_scan_patterns']) > 10:
            print(f"  └─ ... and {len(report['generated_scan_patterns']) - 10} more")

        print("\n" + "=" * 70 + "\n")
