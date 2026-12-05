"""Workflow command - Define and execute test automation workflows."""
import argparse
import sys
from pathlib import Path

from prism.cli.command import BaseCommand, CommandResult
from prism.cli.workflow import WorkflowParser, WorkflowExecutor, StepType


class WorkflowCommand(BaseCommand):
    """Workflow management and execution."""

    name = "workflow"
    description = "Define and execute test automation workflows"

    def add_arguments(self, parser: argparse.ArgumentParser) -> None:
        """Add workflow command arguments."""
        subparsers = parser.add_subparsers(
            dest="workflow_action",
            required=True,
            help="Workflow actions"
        )

        # Run workflow
        run_parser = subparsers.add_parser(
            "run",
            help="Execute a workflow"
        )
        run_parser.add_argument(
            "workflow_file",
            type=str,
            help="Path to workflow file (YAML or JSON)"
        )
        run_parser.add_argument(
            "--dry-run",
            action="store_true",
            help="Simulate execution without running steps"
        )
        run_parser.add_argument(
            "--max-parallel",
            type=int,
            default=4,
            help="Maximum parallel steps (default: 4)"
        )
        run_parser.add_argument(
            "--verbose",
            action="store_true",
            help="Verbose output"
        )

        # Parse workflow
        parse_parser = subparsers.add_parser(
            "parse",
            help="Parse and validate a workflow"
        )
        parse_parser.add_argument(
            "workflow_file",
            type=str,
            help="Path to workflow file"
        )
        parse_parser.add_argument(
            "--verbose",
            action="store_true",
            help="Verbose output"
        )

        # Validate workflow
        validate_parser = subparsers.add_parser(
            "validate",
            help="Validate workflow syntax"
        )
        validate_parser.add_argument(
            "workflow_file",
            type=str,
            help="Path to workflow file"
        )

        # List workflows
        list_parser = subparsers.add_parser(
            "list",
            help="List available workflow examples"
        )
        list_parser.add_argument(
            "--dir",
            type=str,
            default="examples/workflows",
            help="Workflow directory (default: examples/workflows)"
        )

        # Show workflow
        show_parser = subparsers.add_parser(
            "show",
            help="Show workflow details"
        )
        show_parser.add_argument(
            "workflow_file",
            type=str,
            help="Path to workflow file"
        )

    def execute(self, args: argparse.Namespace) -> CommandResult:
        """Execute workflow command."""
        self.setup_logging(getattr(args, 'verbose', False))

        action = args.workflow_action

        try:
            if action == "run":
                return self._run_workflow(args)
            elif action == "parse":
                return self._parse_workflow(args)
            elif action == "validate":
                return self._validate_workflow(args)
            elif action == "list":
                return self._list_workflows(args)
            elif action == "show":
                return self._show_workflow(args)
            else:
                return CommandResult(
                    success=False,
                    message=f"Unknown workflow action: {action}",
                    exit_code=1
                )

        except Exception as e:
            self.logger.error(f"Workflow command failed: {e}")
            return CommandResult(
                success=False,
                message=f"Error: {e}",
                exit_code=1
            )

    def _run_workflow(self, args) -> CommandResult:
        """Run a workflow."""
        workflow_file = Path(args.workflow_file)

        if not workflow_file.exists():
            return CommandResult(
                success=False,
                message=f"Workflow file not found: {workflow_file}",
                exit_code=1
            )

        self.logger.info(f"Loading workflow from {workflow_file}")

        # Parse workflow
        try:
            workflow = WorkflowParser.parse_file(workflow_file)
        except Exception as e:
            return CommandResult(
                success=False,
                message=f"Failed to parse workflow: {e}",
                exit_code=1
            )

        # Create executor
        executor = WorkflowExecutor(
            max_parallel=args.max_parallel,
            dry_run=args.dry_run
        )

        # Register handlers from PRISM components
        self._register_handlers(executor)

        # Execute workflow
        self.logger.info(f"Executing workflow: {workflow.name}")
        result = executor.execute(workflow)

        # Print result
        executor.print_result(result)

        return CommandResult(
            success=result.success,
            message=f"Workflow {'completed successfully' if result.success else 'failed'}",
            exit_code=0 if result.success else 1,
            data={
                "total_steps": result.total_steps,
                "successful_steps": result.successful_steps,
                "failed_steps": result.failed_steps,
                "duration": result.total_duration_seconds,
            }
        )

    def _parse_workflow(self, args) -> CommandResult:
        """Parse and validate a workflow."""
        workflow_file = Path(args.workflow_file)

        if not workflow_file.exists():
            return CommandResult(
                success=False,
                message=f"Workflow file not found: {workflow_file}",
                exit_code=1
            )

        try:
            workflow = WorkflowParser.parse_file(workflow_file)

            self.logger.info(f"Workflow parsed successfully: {workflow.name}")
            workflow.print_summary()

            return CommandResult(
                success=True,
                message=f"Workflow '{workflow.name}' is valid",
                exit_code=0,
                data={
                    "name": workflow.name,
                    "version": workflow.version,
                    "steps": len(workflow.steps),
                }
            )

        except Exception as e:
            return CommandResult(
                success=False,
                message=f"Failed to parse workflow: {e}",
                exit_code=1
            )

    def _validate_workflow(self, args) -> CommandResult:
        """Validate workflow syntax."""
        return self._parse_workflow(args)

    def _list_workflows(self, args) -> CommandResult:
        """List available workflows."""
        workflow_dir = Path(args.dir)

        if not workflow_dir.exists():
            return CommandResult(
                success=False,
                message=f"Workflow directory not found: {workflow_dir}",
                exit_code=1
            )

        workflow_files = list(workflow_dir.glob("*.yaml")) + list(workflow_dir.glob("*.yml")) + list(workflow_dir.glob("*.json"))

        if not workflow_files:
            return CommandResult(
                success=True,
                message=f"No workflows found in {workflow_dir}",
                exit_code=0
            )

        print(f"\nAvailable workflows in {workflow_dir}:")
        print("=" * 80)

        for i, wf_file in enumerate(sorted(workflow_files), 1):
            try:
                workflow = WorkflowParser.parse_file(wf_file)
                print(f"\n{i}. {workflow.name}")
                print(f"   File: {wf_file.name}")
                print(f"   Version: {workflow.version}")
                print(f"   Steps: {len(workflow.steps)}")
                if workflow.description:
                    print(f"   Description: {workflow.description}")
            except Exception as e:
                print(f"\n{i}. {wf_file.name}")
                print(f"   Error: Failed to parse ({e})")

        print("=" * 80)

        return CommandResult(
            success=True,
            message=f"Found {len(workflow_files)} workflow(s)",
            exit_code=0,
            data={"count": len(workflow_files)}
        )

    def _show_workflow(self, args) -> CommandResult:
        """Show workflow details."""
        workflow_file = Path(args.workflow_file)

        if not workflow_file.exists():
            return CommandResult(
                success=False,
                message=f"Workflow file not found: {workflow_file}",
                exit_code=1
            )

        try:
            workflow = WorkflowParser.parse_file(workflow_file)
            workflow.print_summary()

            return CommandResult(
                success=True,
                message="",
                exit_code=0
            )

        except Exception as e:
            return CommandResult(
                success=False,
                message=f"Failed to show workflow: {e}",
                exit_code=1
            )

    def _register_handlers(self, executor: WorkflowExecutor):
        """Register step handlers from PRISM components."""
        self.logger.info("Registering workflow step handlers")

        # TODO: Register handlers for each step type
        # These will integrate with existing PRISM components:
        # - SCAN: Use scanner from FLAW #1
        # - LEARN: Use learner from FLAW #2
        # - GENERATE: Use generator from FLAW #5
        # - SHADOW_CODE: Use RecordingSession from FLAW #6
        # - TRAIN_MODEL: Use ModelTrainer from FLAW #9
        # - HEAL_FAILURES: Use HealingOrchestrator from FLAW #7
        # - RUN_TESTS: Use test runner
        # - EXPORT: Export results

        # For now, register dummy handlers
        def dummy_handler(step, workflow):
            self.logger.info(f"  Executing step: {step.name}")
            return {}

        for step_type in StepType:
            executor.register_handler(step_type.value, dummy_handler)

        self.logger.info(f"Registered {len(executor.step_handlers)} handlers")
