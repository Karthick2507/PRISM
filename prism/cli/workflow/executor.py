"""Execute workflow steps."""
import logging
import time
from typing import Dict, List, Optional, Callable, Any
from dataclasses import dataclass, field
from enum import Enum
import asyncio
from concurrent.futures import ThreadPoolExecutor

logger = logging.getLogger(__name__)


class StepStatus(Enum):
    """Step execution status."""
    PENDING = "pending"
    RUNNING = "running"
    SUCCESS = "success"
    FAILED = "failed"
    SKIPPED = "skipped"
    TIMEOUT = "timeout"


@dataclass
class StepExecution:
    """Result of executing a single step."""
    step_name: str
    step_type: str
    status: StepStatus
    start_time: float = 0.0
    end_time: float = 0.0
    duration_seconds: float = 0.0
    output: Dict[str, Any] = field(default_factory=dict)
    error: str = ""
    retry_count: int = 0

    def get_duration(self) -> float:
        """Get execution duration in seconds."""
        if self.end_time > 0:
            return self.end_time - self.start_time
        return 0.0


@dataclass
class ExecutionResult:
    """Result of complete workflow execution."""
    workflow_name: str
    success: bool
    total_steps: int
    successful_steps: int
    failed_steps: int
    skipped_steps: int
    timeout_steps: int
    total_duration_seconds: float
    step_executions: Dict[str, StepExecution] = field(default_factory=dict)

    def get_success_rate(self) -> float:
        """Get success rate (successful / total)."""
        if self.total_steps == 0:
            return 0.0
        return self.successful_steps / self.total_steps


class WorkflowExecutor:
    """Execute workflow steps in sequence or parallel."""

    def __init__(self, max_parallel: int = 4, dry_run: bool = False):
        """Initialize executor.

        Args:
            max_parallel: Maximum parallel steps
            dry_run: If True, don't actually execute steps
        """
        self.max_parallel = max_parallel
        self.dry_run = dry_run
        self.step_handlers: Dict[str, Callable] = {}
        self.execution_results: Dict[str, StepExecution] = {}

    def register_handler(self, step_type: str, handler: Callable):
        """Register handler for step type.

        Args:
            step_type: Step type name (e.g., 'scan', 'learn')
            handler: Callable that executes the step
        """
        self.step_handlers[step_type.lower()] = handler
        logger.info(f"Registered handler for step type: {step_type}")

    def execute(self, workflow) -> ExecutionResult:
        """Execute workflow.

        Args:
            workflow: WorkflowDefinition

        Returns:
            ExecutionResult with execution metrics
        """
        logger.info(f"Starting workflow execution: {workflow.name}")

        start_time = time.time()
        self.execution_results = {}

        # Execute steps
        if workflow.execution_mode.value == 'sequential':
            self._execute_sequential(workflow)
        else:
            self._execute_parallel(workflow)

        end_time = time.time()

        # Build result
        result = self._build_result(workflow, start_time, end_time)

        logger.info(f"Workflow execution completed: {workflow.name}")
        logger.info(f"  Success rate: {result.get_success_rate():.1%}")
        logger.info(f"  Duration: {result.total_duration_seconds:.1f}s")

        return result

    def _execute_sequential(self, workflow):
        """Execute steps sequentially with dependency resolution.

        Args:
            workflow: WorkflowDefinition
        """
        completed = set()

        while len(completed) < len(workflow.steps):
            # Find step that can run (all deps completed)
            runnable = None
            for step in workflow.steps:
                if step.name in completed:
                    continue

                # Check if all dependencies are met
                if not step.depends_on:
                    runnable = step
                    break

                deps_met = all(dep in completed for dep in step.depends_on)
                if deps_met:
                    runnable = step
                    break

            if runnable is None:
                # No runnable steps - shouldn't happen if validation is correct
                logger.error("No runnable steps found - possible dependency issue")
                break

            # Execute step
            self._execute_step(runnable, workflow)
            completed.add(runnable.name)

    def _execute_parallel(self, workflow):
        """Execute steps in parallel with dependency resolution.

        Args:
            workflow: WorkflowDefinition
        """
        with ThreadPoolExecutor(max_workers=self.max_parallel) as executor:
            completed = set()
            futures = {}

            while len(completed) < len(workflow.steps):
                # Find steps that can run
                runnable_steps = []
                for step in workflow.steps:
                    if step.name in completed or step.name in futures:
                        continue

                    if not step.depends_on:
                        runnable_steps.append(step)
                    else:
                        deps_met = all(dep in completed for dep in step.depends_on)
                        if deps_met:
                            runnable_steps.append(step)

                # Submit runnable steps
                for step in runnable_steps:
                    future = executor.submit(self._execute_step, step, workflow)
                    futures[step.name] = future

                # Wait for at least one to complete
                if futures:
                    done_names = []
                    for step_name, future in futures.items():
                        if future.done():
                            done_names.append(step_name)
                            completed.add(step_name)

                    for name in done_names:
                        del futures[name]
                else:
                    # No more steps to run
                    break

    def _execute_step(self, step, workflow):
        """Execute a single step.

        Args:
            step: WorkflowStep to execute
            workflow: WorkflowDefinition
        """
        logger.info(f"Executing step: {step.name} ({step.step_type.value})")

        execution = StepExecution(
            step_name=step.name,
            step_type=step.step_type.value,
            status=StepStatus.RUNNING,
            start_time=time.time(),
        )

        # Get handler for step type
        handler = self.step_handlers.get(step.step_type.value.lower())

        if not handler:
            # No handler registered
            execution.status = StepStatus.SKIPPED
            execution.error = f"No handler registered for step type: {step.step_type.value}"
            logger.warning(execution.error)
            execution.end_time = time.time()
            self.execution_results[step.name] = execution
            return

        # Execute step with retry logic
        for attempt in range(step.retry_count + 1):
            try:
                if self.dry_run:
                    # Dry run - just log
                    logger.info(f"[DRY RUN] Would execute: {step.name}")
                    execution.output = {"dry_run": True}
                else:
                    # Execute handler
                    result = handler(step, workflow)
                    execution.output = result or {}

                execution.status = StepStatus.SUCCESS
                break

            except TimeoutError:
                execution.status = StepStatus.TIMEOUT
                execution.error = f"Step timed out after {step.timeout_seconds}s"
                logger.error(execution.error)
                break

            except Exception as e:
                execution.error = str(e)

                if attempt < step.retry_count:
                    logger.warning(f"Step failed (attempt {attempt + 1}/{step.retry_count + 1}): {e}")
                    execution.retry_count = attempt + 1
                else:
                    if step.skip_on_error:
                        execution.status = StepStatus.SKIPPED
                        logger.warning(f"Step failed but skipping on error: {step.name}")
                    else:
                        execution.status = StepStatus.FAILED
                        logger.error(f"Step failed: {step.name}: {e}")
                    break

        execution.end_time = time.time()
        self.execution_results[step.name] = execution

    def _build_result(
        self,
        workflow,
        start_time: float,
        end_time: float
    ) -> ExecutionResult:
        """Build execution result from step executions.

        Args:
            workflow: WorkflowDefinition
            start_time: Workflow start time
            end_time: Workflow end time

        Returns:
            ExecutionResult
        """
        successful = sum(
            1 for ex in self.execution_results.values()
            if ex.status == StepStatus.SUCCESS
        )
        failed = sum(
            1 for ex in self.execution_results.values()
            if ex.status == StepStatus.FAILED
        )
        skipped = sum(
            1 for ex in self.execution_results.values()
            if ex.status == StepStatus.SKIPPED
        )
        timeout = sum(
            1 for ex in self.execution_results.values()
            if ex.status == StepStatus.TIMEOUT
        )

        return ExecutionResult(
            workflow_name=workflow.name,
            success=(failed == 0 and timeout == 0),
            total_steps=len(workflow.steps),
            successful_steps=successful,
            failed_steps=failed,
            skipped_steps=skipped,
            timeout_steps=timeout,
            total_duration_seconds=end_time - start_time,
            step_executions=self.execution_results,
        )

    def print_result(self, result: ExecutionResult):
        """Print execution result.

        Args:
            result: ExecutionResult to print
        """
        print("\n" + "=" * 80)
        print(f"WORKFLOW EXECUTION RESULT: {result.workflow_name}")
        print("=" * 80)

        status = "✓ SUCCESS" if result.success else "✗ FAILED"
        print(f"\nStatus: {status}")
        print(f"Success Rate: {result.get_success_rate():.1%}")
        print(f"Duration: {result.total_duration_seconds:.1f}s")

        print(f"\nSteps Summary:")
        print(f"  Total: {result.total_steps}")
        print(f"  Successful: {result.successful_steps}")
        print(f"  Failed: {result.failed_steps}")
        print(f"  Skipped: {result.skipped_steps}")
        print(f"  Timeout: {result.timeout_steps}")

        print(f"\nStep Details:")
        for step_name, execution in result.step_executions.items():
            status_symbol = {
                StepStatus.SUCCESS: "✓",
                StepStatus.FAILED: "✗",
                StepStatus.SKIPPED: "⊘",
                StepStatus.TIMEOUT: "⏱",
            }.get(execution.status, "?")

            print(f"\n  {status_symbol} {step_name}")
            print(f"    Status: {execution.status.value}")
            print(f"    Duration: {execution.get_duration():.2f}s")

            if execution.error:
                print(f"    Error: {execution.error}")

            if execution.retry_count > 0:
                print(f"    Retries: {execution.retry_count}")

        print("=" * 80)
