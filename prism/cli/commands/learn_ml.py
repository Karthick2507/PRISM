"""Learn command with ML-based framework detection."""
import argparse
import json
from pathlib import Path
from prism.cli.command import BaseCommand, CommandResult
from prism.ml_framework_detector import MLFrameworkDetector


class LearnMLCommand(BaseCommand):
    """Learn framework using ML (CodeBERT + hand-crafted features)."""

    name = "learn-ml"
    description = "AI-powered framework detection using CodeBERT (POC)"

    def add_arguments(self, parser: argparse.ArgumentParser) -> None:
        parser.add_argument(
            "--path",
            type=str,
            required=True,
            help="Root path to scan"
        )
        parser.add_argument(
            "--output",
            type=str,
            default=None,
            help="Save analysis to JSON file"
        )
        parser.add_argument(
            "--verbose",
            action="store_true",
            help="Verbose output"
        )

    def execute(self, args: argparse.Namespace) -> CommandResult:
        """Run ML-based learning."""
        self.setup_logging(args.verbose)

        scan_path = Path(args.path)
        if not scan_path.exists():
            return CommandResult(
                success=False,
                message=f"✗ Path not found: {scan_path}",
                exit_code=1
            )

        self.logger.info("=" * 60)
        self.logger.info("🤖 ML FRAMEWORK DETECTOR (CodeBERT POC)")
        self.logger.info("=" * 60)
        self.logger.info(f"Path: {scan_path}")
        self.logger.info("")

        try:
            detector = MLFrameworkDetector()
            result = detector.analyze_repository(str(scan_path))

            if not result:
                return CommandResult(
                    success=False,
                    message="✗ No test files found in repository",
                    exit_code=1
                )

            # Save if requested
            if args.output:
                output_file = Path(args.output)
                output_file.write_text(json.dumps(result, indent=2))
                self.logger.info(f"✓ Analysis saved to: {output_file}")

            message = self._format_result(result)

            return CommandResult(
                success=True,
                message=message,
                exit_code=0,
                data=result
            )

        except Exception as e:
            self.logger.error(f"Analysis failed: {e}")
            return CommandResult(
                success=False,
                message=f"✗ Analysis failed: {str(e)}",
                exit_code=1
            )

    def _format_result(self, result: dict) -> str:
        """Format result for display."""
        lines = [
            "=" * 60,
            "✓ ML ANALYSIS COMPLETE!",
            "=" * 60,
            "",
            f"📊 Files Analyzed: {result['files_analyzed']}",
        ]

        if "file_classifications" in result:
            lines.append("")
            lines.append("📂 File Classifications:")
            type_counts = {}
            for filename, ftype in result["file_classifications"].items():
                type_counts[ftype] = type_counts.get(ftype, 0) + 1

            for ftype, count in sorted(type_counts.items()):
                lines.append(f"  ├─ {ftype.upper()}: {count} files")

        if "file_clusters" in result:
            lines.append("")
            lines.append(f"🔗 Test Case Clusters: {len(result['file_clusters'])}")
            for i, cluster in enumerate(result["file_clusters"], 1):
                lines.append(f"  ├─ Cluster {i}: {len(cluster)} files")

        if "recommendations" in result:
            lines.append("")
            lines.append("💡 Recommendations:")
            for rec in result["recommendations"]:
                lines.append(f"  ├─ {rec}")

        lines.extend([
            "",
            "✅ ML Model Features Used:",
            "  ├─ CodeBERT embeddings (if available)",
            "  ├─ Hand-crafted feature extraction",
            "  ├─ Random Forest classification",
            "  └─ Relationship detection",
            "",
            "=" * 60,
        ])

        return "\n".join(lines)
