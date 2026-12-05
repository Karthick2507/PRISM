"""Workflow definition and step types."""
import logging
from enum import Enum
from typing import List, Dict, Optional, Any
from dataclasses import dataclass, field

logger = logging.getLogger(__name__)


class StepType(Enum):
    """Types of workflow steps."""
    SCAN = "scan"
    LEARN = "learn"
    GENERATE = "generate"
    SHADOW_CODE = "shadow_code"
    TRAIN_MODEL = "train_model"
    HEAL_FAILURES = "heal_failures"
    RUN_TESTS = "run_tests"
    EXPORT = "export"


class ExecutionMode(Enum):
    """Step execution mode."""
    SEQUENTIAL = "sequential"
    PARALLEL = "parallel"


@dataclass
class WorkflowStep:
    """Definition of a workflow step."""
    name: str
    step_type: StepType
    params: Dict[str, Any] = field(default_factory=dict)
    depends_on: Optional[List[str]] = None
    timeout_seconds: int = 3600
    retry_count: int = 0
    skip_on_error: bool = False

    def __post_init__(self):
        """Validate step."""
        if not self.name:
            raise ValueError("Step name cannot be empty")

        if self.depends_on is None:
            self.depends_on = []

        if self.timeout_seconds < 0:
            raise ValueError("timeout_seconds must be positive")

        if self.retry_count < 0:
            raise ValueError("retry_count must be non-negative")

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "name": self.name,
            "type": self.step_type.value,
            "params": self.params,
            "depends_on": self.depends_on,
            "timeout": self.timeout_seconds,
            "retry": self.retry_count,
            "skip_on_error": self.skip_on_error,
        }


@dataclass
class WorkflowDefinition:
    """Complete workflow definition."""
    name: str
    version: str
    description: str
    steps: List[WorkflowStep]
    execution_mode: ExecutionMode = ExecutionMode.SEQUENTIAL
    global_timeout_seconds: int = 86400  # 24 hours

    def __post_init__(self):
        """Validate workflow."""
        if not self.name:
            raise ValueError("Workflow name cannot be empty")

        if not self.steps:
            raise ValueError("Workflow must have at least one step")

        # Check for circular dependencies
        self._validate_no_cycles()

        # Check for undefined dependencies
        step_names = {step.name for step in self.steps}
        for step in self.steps:
            for dep in step.depends_on or []:
                if dep not in step_names:
                    raise ValueError(f"Step '{step.name}' depends on undefined step '{dep}'")

    def _validate_no_cycles(self):
        """Validate no circular dependencies exist."""
        visited = set()
        rec_stack = set()

        def has_cycle(step_name: str) -> bool:
            visited.add(step_name)
            rec_stack.add(step_name)

            step = self._get_step_by_name(step_name)
            if step and step.depends_on:
                for dep in step.depends_on:
                    if dep not in visited:
                        if has_cycle(dep):
                            return True
                    elif dep in rec_stack:
                        return True

            rec_stack.remove(step_name)
            return False

        for step in self.steps:
            if step.name not in visited:
                if has_cycle(step.name):
                    raise ValueError(f"Circular dependency detected involving step '{step.name}'")

    def _get_step_by_name(self, name: str) -> Optional[WorkflowStep]:
        """Get step by name."""
        for step in self.steps:
            if step.name == name:
                return step
        return None

    def get_root_steps(self) -> List[WorkflowStep]:
        """Get steps with no dependencies (root steps)."""
        return [step for step in self.steps if not step.depends_on]

    def get_step_by_name(self, name: str) -> Optional[WorkflowStep]:
        """Get step by name."""
        return self._get_step_by_name(name)

    def get_dependent_steps(self, step_name: str) -> List[WorkflowStep]:
        """Get all steps that depend on given step."""
        dependent = []
        for step in self.steps:
            if step.depends_on and step_name in step.depends_on:
                dependent.append(step)
        return dependent

    def get_step_dependencies(self, step_name: str) -> List[WorkflowStep]:
        """Get all steps that given step depends on."""
        step = self.get_step_by_name(step_name)
        if not step or not step.depends_on:
            return []

        dependencies = []
        for dep_name in step.depends_on:
            dep_step = self.get_step_by_name(dep_name)
            if dep_step:
                dependencies.append(dep_step)

        return dependencies

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "name": self.name,
            "version": self.version,
            "description": self.description,
            "execution_mode": self.execution_mode.value,
            "global_timeout": self.global_timeout_seconds,
            "steps": [step.to_dict() for step in self.steps],
        }

    def print_summary(self):
        """Print workflow summary."""
        print("\n" + "=" * 80)
        print(f"WORKFLOW: {self.name}")
        print("=" * 80)

        print(f"\nVersion: {self.version}")
        print(f"Description: {self.description}")
        print(f"Execution Mode: {self.execution_mode.value}")
        print(f"Global Timeout: {self.global_timeout_seconds}s")

        print(f"\nSteps ({len(self.steps)}):")
        for i, step in enumerate(self.steps, 1):
            print(f"\n  {i}. {step.name} ({step.step_type.value})")
            if step.depends_on:
                print(f"     Depends on: {', '.join(step.depends_on)}")
            if step.params:
                print(f"     Params: {step.params}")
            if step.retry_count > 0:
                print(f"     Retry: {step.retry_count} times")
            if step.skip_on_error:
                print(f"     Skip on error: Yes")

        print("=" * 80)
