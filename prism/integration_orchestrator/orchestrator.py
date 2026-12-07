import time
import signal
from datetime import datetime
from typing import Dict, List, Optional, Any, Callable
from collections import defaultdict, deque

from .models import (
    ExecutionMode,
    PipelineConfig,
    StepResult,
    StepType,
    Workflow,
    WorkflowResult,
    WorkflowState,
    WorkflowStep,
)
from prism.core.errors import (
    TimeoutError as PrismTimeoutError,
    DependencyError,
    ExecutionError,
)


class StepExecutor:
    def __init__(self):
        self.handlers: Dict[StepType, Callable] = {}

    def register_handler(self, step_type: StepType, handler: Callable) -> None:
        self.handlers[step_type] = handler

    def execute_step(self, step: WorkflowStep) -> StepResult:
        result = StepResult(
            step_name=step.name,
            step_type=step.step_type,
            status=WorkflowState.RUNNING,
            start_time=datetime.now(),
        )

        def timeout_handler(signum, frame):
            raise PrismTimeoutError("StepExecutor", "execute_step", step.timeout_seconds)

        try:
            signal.signal(signal.SIGALRM, timeout_handler)
            signal.alarm(step.timeout_seconds)

            try:
                if step.handler:
                    output = step.handler(step.config)
                    result.output = output or {}
                elif step.step_type in self.handlers:
                    handler = self.handlers[step.step_type]
                    result.output = handler(step.config) or {}
                else:
                    result.output = {"message": f"No handler for {step.step_type.value}"}

                result.status = WorkflowState.COMPLETED

            finally:
                signal.alarm(0)

        except PrismTimeoutError as e:
            result.status = WorkflowState.TIMEOUT
            result.error_message = str(e)
        except Exception as e:
            result.status = WorkflowState.FAILED
            result.error_message = str(e)

        result.end_time = datetime.now()
        return result


class DependencyResolver:
    def __init__(self, workflow: Workflow):
        self.workflow = workflow
        self._validate_dependencies()
        self.graph = self._build_graph()

    def _validate_dependencies(self) -> None:
        """Validate that all dependencies reference existing steps"""
        step_names = {step.name for step in self.workflow.steps}

        for step in self.workflow.steps:
            for dep in step.dependencies:
                if dep not in step_names:
                    raise DependencyError(
                        "DependencyResolver",
                        "__init__",
                        f"Step '{step.name}' depends on non-existent step '{dep}'",
                    )

    def _build_graph(self) -> Dict[str, List[str]]:
        graph = defaultdict(list)
        for step in self.workflow.steps:
            graph[step.name] = step.dependencies
        return graph

    def get_execution_order(self) -> List[List[str]]:
        graph = dict(self.graph)
        result = []

        while graph:
            current_level = [name for name, deps in graph.items() if not deps]

            if not current_level:
                break

            result.append(current_level)

            for name in current_level:
                del graph[name]

            for name in graph:
                graph[name] = [d for d in graph[name] if d not in current_level]

        return result

    def has_circular_dependency(self) -> bool:
        visited = set()
        rec_stack = set()

        def has_cycle(node: str) -> bool:
            visited.add(node)
            rec_stack.add(node)

            for neighbor in self.graph.get(node, []):
                if neighbor not in visited:
                    if has_cycle(neighbor):
                        return True
                elif neighbor in rec_stack:
                    return True

            rec_stack.remove(node)
            return False

        for step_name in self.graph:
            if step_name not in visited:
                if has_cycle(step_name):
                    return True

        return False


class WorkflowCache:
    def __init__(self, enable: bool = True):
        self.enable = enable
        self.cache: Dict[str, Any] = {}

    def get(self, key: str) -> Optional[Any]:
        if not self.enable:
            return None
        return self.cache.get(key)

    def set(self, key: str, value: Any) -> None:
        if self.enable:
            self.cache[key] = value

    def clear(self) -> None:
        self.cache.clear()

    def has(self, key: str) -> bool:
        return self.enable and key in self.cache


class WorkflowExecutor:
    def __init__(self, enable_caching: bool = True):
        self.step_executor = StepExecutor()
        self.cache = WorkflowCache(enable_caching)
        self.results: Dict[str, StepResult] = {}

    def execute_workflow(self, workflow: Workflow) -> WorkflowResult:
        result = WorkflowResult(
            workflow_id=workflow.workflow_id,
            workflow_name=workflow.name,
            state=WorkflowState.RUNNING,
            start_time=datetime.now(),
            total_steps=workflow.step_count(),
        )

        dependency_resolver = DependencyResolver(workflow)

        if dependency_resolver.has_circular_dependency():
            result.state = WorkflowState.FAILED
            result.errors.append("Circular dependency detected in workflow")
            result.end_time = datetime.now()
            return result

        execution_order = dependency_resolver.get_execution_order()

        try:
            for level in execution_order:
                for step_name in level:
                    step = workflow.get_step(step_name)
                    if not step:
                        continue

                    if workflow.config.continue_on_error or not result.get_failed_steps():
                        step_result = self.step_executor.execute_step(step)
                        self.results[step_name] = step_result
                        result.add_step_result(step_result)

                        if step_result.output:
                            result.aggregated_output[step_name] = step_result.output

                        if step_result.is_failed():
                            result.errors.append(f"{step_name}: {step_result.error_message}")

            result.state = WorkflowState.COMPLETED if not result.get_failed_steps() else WorkflowState.FAILED

        except Exception as e:
            result.state = WorkflowState.FAILED
            result.errors.append(str(e))

        result.end_time = datetime.now()
        return result

    def register_step_handler(self, step_type: StepType, handler: Callable) -> None:
        self.step_executor.register_handler(step_type, handler)

    def get_step_result(self, step_name: str) -> Optional[StepResult]:
        return self.results.get(step_name)

    def clear_results(self) -> None:
        self.results.clear()
        self.cache.clear()


class IntegrationOrchestrator:
    def __init__(self, enable_caching: bool = True):
        self.executor = WorkflowExecutor(enable_caching)
        self.workflows: Dict[str, Workflow] = {}
        self.execution_history: List[WorkflowResult] = []

    def create_workflow(self, workflow_id: str, name: str, config: Optional[PipelineConfig] = None) -> Workflow:
        workflow = Workflow(
            workflow_id=workflow_id,
            name=name,
            config=config or PipelineConfig(name),
        )
        self.workflows[workflow_id] = workflow
        return workflow

    def add_step(self, workflow_id: str, step: WorkflowStep) -> None:
        if workflow_id in self.workflows:
            self.workflows[workflow_id].add_step(step)

    def execute_workflow(self, workflow_id: str) -> WorkflowResult:
        if workflow_id not in self.workflows:
            result = WorkflowResult(
                workflow_id=workflow_id,
                workflow_name="unknown",
                state=WorkflowState.FAILED,
            )
            result.errors.append(f"Workflow {workflow_id} not found")
            return result

        workflow = self.workflows[workflow_id]
        result = self.executor.execute_workflow(workflow)
        self.execution_history.append(result)
        return result

    def register_step_handler(self, step_type: StepType, handler: Callable) -> None:
        self.executor.register_step_handler(step_type, handler)

    def get_workflow(self, workflow_id: str) -> Optional[Workflow]:
        return self.workflows.get(workflow_id)

    def get_execution_history(self, workflow_id: Optional[str] = None) -> List[WorkflowResult]:
        if workflow_id:
            return [r for r in self.execution_history if r.workflow_id == workflow_id]
        return self.execution_history

    def build_api_analysis_pipeline(self) -> Workflow:
        config = PipelineConfig(
            name="API Analysis Pipeline",
            description="Complete API analysis and test generation workflow",
        )
        workflow = self.create_workflow("api_analysis_pipeline", "API Analysis Pipeline", config)

        workflow.add_step(WorkflowStep(
            name="scan_apis",
            step_type=StepType.API_SCAN,
            description="Scan codebase for API definitions",
            config={"language": "python"},
        ))

        workflow.add_step(WorkflowStep(
            name="extract_patterns",
            step_type=StepType.PATTERN_EXTRACT,
            description="Extract API patterns and conventions",
            dependencies=["scan_apis"],
            config={},
        ))

        workflow.add_step(WorkflowStep(
            name="generate_models",
            step_type=StepType.GENERATE_MODELS,
            description="Generate type-safe models",
            dependencies=["extract_patterns"],
            config={"language": "python"},
        ))

        workflow.add_step(WorkflowStep(
            name="generate_tests",
            step_type=StepType.GENERATE_TESTS,
            description="Generate API tests",
            dependencies=["generate_models"],
            config={"language": "python"},
        ))

        return workflow

    def build_hybrid_testing_pipeline(self) -> Workflow:
        config = PipelineConfig(
            name="Hybrid Testing Pipeline",
            description="UI and API integration testing workflow",
        )
        workflow = self.create_workflow("hybrid_testing_pipeline", "Hybrid Testing Pipeline", config)

        workflow.add_step(WorkflowStep(
            name="record_session",
            step_type=StepType.RECORD_SESSION,
            description="Record user session",
            config={},
        ))

        workflow.add_step(WorkflowStep(
            name="intercept_network",
            step_type=StepType.NETWORK_INTERCEPT,
            description="Intercept network calls",
            dependencies=["record_session"],
            config={},
        ))

        workflow.add_step(WorkflowStep(
            name="correlate_interactions",
            step_type=StepType.CORRELATE,
            description="Correlate UI and API interactions",
            dependencies=["intercept_network"],
            config={},
        ))

        workflow.add_step(WorkflowStep(
            name="generate_hybrid_tests",
            step_type=StepType.GENERATE_HYBRID_TESTS,
            description="Generate hybrid tests",
            dependencies=["correlate_interactions"],
            config={"language": "python"},
        ))

        workflow.add_step(WorkflowStep(
            name="execute_tests",
            step_type=StepType.EXECUTE_TESTS,
            description="Execute generated tests",
            dependencies=["generate_hybrid_tests"],
            config={},
        ))

        return workflow

    def build_regression_testing_pipeline(self) -> Workflow:
        config = PipelineConfig(
            name="Regression Testing Pipeline",
            description="Session replay and regression testing workflow",
        )
        workflow = self.create_workflow("regression_testing_pipeline", "Regression Testing Pipeline", config)

        workflow.add_step(WorkflowStep(
            name="replay_session",
            step_type=StepType.REPLAY_SESSION,
            description="Replay recorded session",
            config={},
        ))

        workflow.add_step(WorkflowStep(
            name="execute_regression_tests",
            step_type=StepType.EXECUTE_TESTS,
            description="Execute regression tests",
            dependencies=["replay_session"],
            config={},
        ))

        return workflow

    def get_workflow_status(self, workflow_id: str) -> Dict[str, Any]:
        workflow = self.get_workflow(workflow_id)
        if not workflow:
            return {"error": f"Workflow {workflow_id} not found"}

        return {
            "workflow_id": workflow_id,
            "name": workflow.name,
            "step_count": workflow.step_count(),
            "enabled": workflow.enabled,
            "created_at": workflow.created_at.isoformat(),
            "updated_at": workflow.updated_at.isoformat(),
        }

    def get_execution_summary(self, workflow_id: str) -> Dict[str, Any]:
        history = self.get_execution_history(workflow_id)
        if not history:
            return {"total_executions": 0}

        successful = sum(1 for r in history if r.is_successful())
        failed = sum(1 for r in history if not r.is_successful())
        total_duration = sum(r.total_duration_ms for r in history)

        return {
            "total_executions": len(history),
            "successful": successful,
            "failed": failed,
            "success_rate": (successful / len(history) * 100) if history else 0,
            "total_duration_ms": total_duration,
            "avg_duration_ms": total_duration / len(history) if history else 0,
            "last_execution": history[-1].end_time.isoformat() if history[-1].end_time else None,
        }
