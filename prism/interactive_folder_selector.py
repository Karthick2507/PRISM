"""Interactive folder selector for ML framework detection."""
import sys
from pathlib import Path
from typing import List, Dict, Set
import logging

logger = logging.getLogger(__name__)


class InteractiveFolderSelector:
    """Allows user to interactively select folders to scan."""

    def __init__(self, repo_path: str):
        """Initialize with repository path."""
        self.repo = Path(repo_path)
        self.exclude_dirs = {".venv", "venv", ".env", "__pycache__", ".git",
                            ".pytest_cache", "node_modules", "site-packages",
                            ".egg-info", "build", "dist", "pipeline"}

    def get_root_folders(self) -> List[tuple]:
        """Get all root-level folders with file counts.

        Returns:
            List of (folder_path, file_count, size_mb) tuples
        """
        folders = []

        try:
            for item in sorted(self.repo.iterdir()):
                # Skip excluded directories
                if item.name in self.exclude_dirs or item.name.startswith('.'):
                    continue

                # Only process directories
                if item.is_dir():
                    file_count = sum(1 for _ in item.rglob('*') if _.is_file())
                    size_bytes = sum(f.stat().st_size for f in item.rglob('*') if f.is_file())
                    size_mb = size_bytes / (1024 * 1024)

                    folders.append((item.name, file_count, size_mb))
        except Exception as e:
            logger.warning(f"Error scanning folders: {e}")

        return folders

    def display_folders(self, folders: List[tuple]) -> None:
        """Display folders for user selection."""
        print("\n" + "=" * 70)
        print("📁 INTERACTIVE FOLDER SELECTION")
        print("=" * 70)
        print(f"\nFound {len(folders)} folders in {self.repo}\n")

        for idx, (name, count, size) in enumerate(folders, 1):
            print(f"{idx}. {name:<30} ({count:,} files, {size:.1f}MB)")

        print("\n" + "-" * 70)

    def prompt_user(self, folders: List[tuple]) -> Set[str]:
        """Interactively ask user which folders to include.

        Returns:
            Set of selected folder names
        """
        self.display_folders(folders)
        selected = set()

        for name, count, size in folders:
            while True:
                try:
                    response = input(f"\nInclude '{name}'? [Y/n] ").strip()

                    if response.lower() in ['y', 'yes', '']:
                        selected.add(name)
                        print(f"  ✅ INCLUDED: {name}")
                        break
                    elif response.lower() in ['n', 'no']:
                        print(f"  ⏭️  SKIPPED: {name}")
                        break
                    else:
                        print("  ❌ Invalid input. Please enter Y or N")
                except KeyboardInterrupt:
                    print("\n\n❌ Cancelled by user")
                    sys.exit(0)

        return selected

    def show_selection_summary(self, folders: List[tuple], selected: Set[str]) -> None:
        """Show summary of selected folders."""
        total_files = 0
        total_size = 0

        print("\n" + "=" * 70)
        print("📊 SELECTION SUMMARY")
        print("=" * 70 + "\n")

        for name, count, size in folders:
            status = "✅" if name in selected else "⏭️"
            print(f"{status} {name:<30} ({count:,} files, {size:.1f}MB)")

            if name in selected:
                total_files += count
                total_size += size

        print("\n" + "-" * 70)
        print(f"Selected: {len(selected)} folders")
        print(f"Total files to scan: {total_files:,}")
        print(f"Total size: {total_size:.1f}MB")
        print("=" * 70 + "\n")

    def get_selected_paths(self, selected: Set[str]) -> List[Path]:
        """Get Path objects for selected folders.

        Args:
            selected: Set of selected folder names

        Returns:
            List of Path objects
        """
        return [self.repo / name for name in selected if (self.repo / name).exists()]

    def run_interactive(self) -> List[Path]:
        """Run the full interactive selection process.

        Returns:
            List of selected folder paths
        """
        folders = self.get_root_folders()

        if not folders:
            print(f"\n❌ No folders found in {self.repo}\n")
            return []

        selected = self.prompt_user(folders)

        if not selected:
            print(f"\n⚠️  No folders selected. Exiting.\n")
            return []

        self.show_selection_summary(folders, selected)

        return self.get_selected_paths(selected)
