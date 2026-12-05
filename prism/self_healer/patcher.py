"""Patch test code with alternative locators."""
import logging
import re
from typing import Optional, Dict, List, Tuple
from dataclasses import dataclass

logger = logging.getLogger(__name__)


@dataclass
class PatchResult:
    """Result of a patch operation."""
    file_path: str
    line_number: int
    original_locator: str
    new_locator: str
    success: bool
    error_message: str = ""


class CodePatcher:
    """Patch test code with alternative locators."""

    def __init__(self):
        """Initialize code patcher."""
        self.patches: List[PatchResult] = []

    def patch_file(
        self,
        file_path: str,
        line_number: int,
        original_locator_type: str,
        original_locator_value: str,
        new_locator_type: str,
        new_locator_value: str
    ) -> PatchResult:
        """Patch a test file with new locator.

        Args:
            file_path: Path to test file
            line_number: Line number to patch
            original_locator_type: Original locator type
            original_locator_value: Original locator value
            new_locator_type: New locator type
            new_locator_value: New locator value

        Returns:
            PatchResult with success status
        """
        try:
            # Read file
            with open(file_path, 'r') as f:
                lines = f.readlines()

            # Validate line number
            if line_number < 1 or line_number > len(lines):
                result = PatchResult(
                    file_path=file_path,
                    line_number=line_number,
                    original_locator=f"{original_locator_type}:{original_locator_value}",
                    new_locator=f"{new_locator_type}:{new_locator_value}",
                    success=False,
                    error_message=f"Line {line_number} out of range (file has {len(lines)} lines)"
                )
                self.patches.append(result)
                return result

            # Get the line to patch (convert to 0-indexed)
            line_idx = line_number - 1
            original_line = lines[line_idx]

            # Detect language and patch accordingly
            language = self._detect_language(file_path)
            new_line = self._patch_line(
                original_line,
                original_locator_type,
                original_locator_value,
                new_locator_type,
                new_locator_value,
                language
            )

            if new_line is None:
                result = PatchResult(
                    file_path=file_path,
                    line_number=line_number,
                    original_locator=f"{original_locator_type}:{original_locator_value}",
                    new_locator=f"{new_locator_type}:{new_locator_value}",
                    success=False,
                    error_message="Could not find locator in line to patch"
                )
                self.patches.append(result)
                return result

            # Apply patch
            lines[line_idx] = new_line

            # Write file
            with open(file_path, 'w') as f:
                f.writelines(lines)

            result = PatchResult(
                file_path=file_path,
                line_number=line_number,
                original_locator=f"{original_locator_type}:{original_locator_value}",
                new_locator=f"{new_locator_type}:{new_locator_value}",
                success=True
            )

            self.patches.append(result)
            logger.info(f"Successfully patched {file_path}:{line_number}")

            return result

        except Exception as e:
            result = PatchResult(
                file_path=file_path,
                line_number=line_number,
                original_locator=f"{original_locator_type}:{original_locator_value}",
                new_locator=f"{new_locator_type}:{new_locator_value}",
                success=False,
                error_message=str(e)
            )

            self.patches.append(result)
            logger.error(f"Failed to patch {file_path}: {e}")

            return result

    def _detect_language(self, file_path: str) -> str:
        """Detect programming language from file extension.

        Args:
            file_path: Path to file

        Returns:
            Language name
        """
        if file_path.endswith('.py'):
            return 'python'
        elif file_path.endswith('.ts'):
            return 'typescript'
        elif file_path.endswith('.js'):
            return 'javascript'
        elif file_path.endswith('.java'):
            return 'java'
        elif file_path.endswith('.cs'):
            return 'csharp'
        else:
            return 'unknown'

    def _patch_line(
        self,
        line: str,
        original_type: str,
        original_value: str,
        new_type: str,
        new_value: str,
        language: str
    ) -> Optional[str]:
        """Patch a single line with new locator.

        Args:
            line: Original line content
            original_type: Original locator type
            original_value: Original locator value
            new_type: New locator type
            new_value: New locator value
            language: Programming language

        Returns:
            Patched line or None if unable to patch
        """
        # Escape special regex characters in locator value
        escaped_original = re.escape(original_value)

        # Replace based on language
        if language == 'python':
            # Python: page.locator('{original_value}') -> page.locator('{new_value}')
            patterns = [
                (rf"page\.locator\(['\"]({escaped_original})['\"]",
                 f"page.locator('{new_value}'"),
                (rf"page\.get_by_role\(['\"]({escaped_original})['\"]",
                 f"page.get_by_role('{new_value}'"),
            ]

        elif language == 'typescript':
            # TypeScript: page.locator('{original_value}') -> page.locator('{new_value}')
            patterns = [
                (rf"page\.locator\(['\"]({escaped_original})['\"]",
                 f"page.locator('{new_value}'"),
                (rf"page\.getByRole\(['\"]({escaped_original})['\"]",
                 f"page.getByRole('{new_value}'"),
            ]

        elif language == 'javascript':
            # JavaScript: page.locator('{original_value}') -> page.locator('{new_value}')
            patterns = [
                (rf"page\.locator\(['\"]({escaped_original})['\"]",
                 f"page.locator('{new_value}'"),
                (rf"page\.getByRole\(['\"]({escaped_original})['\"]",
                 f"page.getByRole('{new_value}'"),
            ]

        elif language == 'java':
            # Java: page.locator("{original_value}") -> page.locator("{new_value}")
            patterns = [
                (rf'page\.locator\("[^"]*' + escaped_original + rf'[^"]*"\)',
                 f'page.locator("{new_value}")'),
            ]

        elif language == 'csharp':
            # C#: page.Locator("{original_value}") -> page.Locator("{new_value}")
            patterns = [
                (rf'page\.Locator\("[^"]*' + escaped_original + rf'[^"]*"\)',
                 f'page.Locator("{new_value}")'),
            ]

        else:
            # Unknown language - try generic patterns
            patterns = [
                (rf"locator\(['\"]({escaped_original})['\"]",
                 f"locator('{new_value}'"),
            ]

        # Try each pattern
        new_line = line
        for pattern, replacement in patterns:
            if re.search(pattern, new_line, re.IGNORECASE):
                new_line = re.sub(pattern, replacement, new_line, flags=re.IGNORECASE)
                return new_line

        # If no pattern matched, return None
        return None

    def get_patch_summary(self) -> Dict:
        """Get summary of patches.

        Returns:
            Summary dictionary
        """
        successful = sum(1 for p in self.patches if p.success)
        failed = sum(1 for p in self.patches if not p.success)

        return {
            "total_patches": len(self.patches),
            "successful": successful,
            "failed": failed,
            "success_rate": successful / len(self.patches) if self.patches else 0,
        }

    def print_patch_summary(self):
        """Print patch summary."""
        summary = self.get_patch_summary()

        print("\n" + "=" * 80)
        print("CODE PATCH SUMMARY")
        print("=" * 80)

        print(f"\nTotal Patches: {summary['total_patches']}")
        print(f"Successful: {summary['successful']}")
        print(f"Failed: {summary['failed']}")
        print(f"Success Rate: {summary['success_rate']:.1%}")

        if summary['failed'] > 0:
            print("\nFailed Patches:")
            for patch in self.patches:
                if not patch.success:
                    print(f"  {patch.file_path}:{patch.line_number}")
                    print(f"    Error: {patch.error_message}")

        print("=" * 80)
