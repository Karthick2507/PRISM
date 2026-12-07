from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional, Callable
from datetime import datetime
from prism.core.errors import ValidationError


class StepType(str, Enum):
    API_SCAN = "api_scan"
    PATTERN_EXTRACT = "pattern_extract"
    NETWORK_INTERCEPT = "network_intercept"
    CORRELATE = "correlate"
    GENERATE_TESTS = "generate_tests"
    GENERATE_MODELS = "generate_models"
    GENERATE_HYBRID_TESTS = "generate_hybrid_tests"
    EXECUTE_TESTS = "execute_tests"
    RECORD_SESSION = "record_session"
    REPLAY_SESSION = "replay_session"
    CUSTOM = "custom"


class WorkflowState(str, Enum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    PAUSED = "paused"
    CANCELLED = "cancelled"


class ExecutionMode(str, Enum):
    SEQUENTIAL = "sequential"
    PARALLEL = "parallel"
    CONDITIONAL = "conditional"


@dataclass
class StepResult:
    step_name: str
    step_type: StepType
    status: WorkflowState
    start_time: datetime = field(default_factory=datetime.now)
    end_time: Optional[datetime] = None
    duration_ms: float = 0.0
    output: Dict[str, Any] = field(default_factory=dict)
    error_message: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)

    def is_success(self) -> bool:
        return self.status == WorkflowState.COMPLETED

    def is_failed(self) -> bool:
        return self.status == WorkflowState.FAILED

    def elapsed_seconds(self) -> float:
        if self.end_time:
            delta = self.end_time - self.start_time
            return delta.total_seconds()
        return self.duration_ms / 1000.0


@dataclass
class WorkflowStep:
    name: str
    step_type: StepType
    config: Dict[str, Any] = field(default_factory=dict)
    dependencies: List[str] = field(default_factory=list)
    execution_mode: ExecutionMode = ExecutionMode.SEQUENTIAL
    timeout_seconds: int = 300
    retry_count: int = 0
    description: str = ""
    handler: Optional[Callable] = None

    def __post_init__(self):
        if not self.name or not self.name.strip():
            raise ValidationError("WorkflowStep", "__init__", "Step name cannot be empty")
        if self.timeout_seconds <= 0:
            raise ValidationError("WorkflowStep", "__init__", f"Timeout must be positive, got {self.timeout_seconds}")
        if self.retry_count < 0:
            raise ValidationError("WorkflowStep", "__init__", f"Retry count cannot be negative, got {self.retry_count}")

    def has_dependencies(self) -> bool:
        return len(self.dependencies) > 0

    def __str__(self) -> str:
        return f"{self.name} ({self.step_type.value})"


@dataclass
class PipelineConfig:
    name: str
    description: str = ""
    base_url: str = "http://localhost:3000"
    timeout_seconds: int = 3600
    enable_caching: bool = True
    enable_parallel_execution: bool = False
    max_parallel_steps: int = 4
    continue_on_error: bool = False
    tags: List[str] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)

    def __post_init__(self):
        if not self.name or not self.name.strip():
            raise ValidationError("PipelineConfig", "__init__", "Pipeline name cannot be empty")
        if self.timeout_seconds <= 0:
            raise ValidationError("PipelineConfig", "__init__", f"Timeout must be positive, got {self.timeout_seconds}")
        if self.max_parallel_steps <= 0:
            raise ValidationError("PipelineConfig", "__init__", f"Max parallel steps must be positive, got {self.max_parallel_steps}")


@dataclass
class Workflow:
    workflow_id: str
    name: str
    steps: List[WorkflowStep] = field(default_factory=list)
    config: PipelineConfig = field(default_factory=lambda: PipelineConfig("default"))
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)
    enabled: bool = True

    def add_step(self, step: WorkflowStep) -> None:
        self.steps.append(step)

    def get_step(self, name: str) -> Optional[WorkflowStep]:
        return next((s for s in self.steps if s.name == name), None)

    def step_count(self) -> int:
        return len(self.steps)

    def get_initial_steps(self) -> List[WorkflowStep]:
        return [s for s in self.steps if not s.has_dependencies()]

    def get_dependent_steps(self, step_name: str) -> List[WorkflowStep]:
        return [s for s in self.steps if step_name in s.dependencies]


@dataclass
class WorkflowResult:
    workflow_id: str
    workflow_name: str
    state: WorkflowState
    start_time: datetime = field(default_factory=datetime.now)
    end_time: Optional[datetime] = None
    total_duration_ms: float = 0.0
    step_results: List[StepResult] = field(default_factory=list)
    aggregated_output: Dict[str, Any] = field(default_factory=dict)
    errors: List[str] = field(default_factory=list)
    success_rate: float = 0.0
    total_steps: int = 0
    completed_steps: int = 0
    failed_steps: int = 0

    def add_step_result(self, result: StepResult) -> None:
        self.step_results.append(result)
        self.total_steps += 1
        if result.is_success():
            self.completed_steps += 1
        elif result.is_failed():
            self.failed_steps += 1
        self._update_success_rate()

    def _update_success_rate(self) -> None:
        if self.total_steps > 0:
            self.success_rate = (self.completed_steps / self.total_steps) * 100.0

    def is_successful(self) -> bool:
        return self.state == WorkflowState.COMPLETED and self.failed_steps == 0

    def elapsed_seconds(self) -> float:
        if self.end_time:
            delta = self.end_time - self.start_time
            return delta.total_seconds()
        return self.total_duration_ms / 1000.0

    def get_failed_steps(self) -> List[StepResult]:
        return [r for r in self.step_results if r.is_failed()]

    def get_step_result(self, step_name: str) -> Optional[StepResult]:
        return next((r for r in self.step_results if r.step_name == step_name), None)

    def summary(self) -> str:
        return (
            f"Workflow: {self.workflow_name} | "
            f"State: {self.state.value} | "
            f"Steps: {self.completed_steps}/{self.total_steps} | "
            f"Success: {self.success_rate:.1f}%"
        )
