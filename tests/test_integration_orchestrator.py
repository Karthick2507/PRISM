import pytest
from datetime import datetime

from prism.integration_orchestrator.models import (
    ExecutionMode,
    PipelineConfig,
    StepResult,
    StepType,
    Workflow,
    WorkflowResult,
    WorkflowState,
    WorkflowStep,
)
from prism.integration_orchestrator.orchestrator import (
    DependencyResolver,
    IntegrationOrchestrator,
    StepExecutor,
    WorkflowCache,
    WorkflowExecutor,
)


class TestStepType:
    def test_step_type_values(self):
        assert StepType.API_SCAN.value == "api_scan"
        assert StepType.PATTERN_EXTRACT.value == "pattern_extract"
        assert StepType.GENERATE_TESTS.value == "generate_tests"


class TestWorkflowState:
    def test_state_values(self):
        assert WorkflowState.PENDING.value == "pending"
        assert WorkflowState.RUNNING.value == "running"
        assert WorkflowState.COMPLETED.value == "completed"


class TestStepResult:
    def test_step_result_creation(self):
        result = StepResult(
            step_name="scan_apis",
            step_type=StepType.API_SCAN,
            status=WorkflowState.COMPLETED,
        )
        assert result.step_name == "scan_apis"
        assert result.is_success()

    def test_step_result_failed(self):
        result = StepResult(
            step_name="scan",
            step_type=StepType.API_SCAN,
            status=WorkflowState.FAILED,
            error_message="Scan failed",
        )
        assert result.is_failed()
        assert result.error_message == "Scan failed"

    def test_step_result_elapsed_seconds(self):
        result = StepResult(
            step_name="test",
            step_type=StepType.API_SCAN,
            status=WorkflowState.COMPLETED,
            duration_ms=5000.0,
        )
        assert result.elapsed_seconds() == 5.0

    def test_step_result_with_output(self):
        result = StepResult(
            step_name="scan",
            step_type=StepType.API_SCAN,
            status=WorkflowState.COMPLETED,
            output={"endpoints": 5, "patterns": 3},
        )
        assert result.output["endpoints"] == 5


class TestWorkflowStep:
    def test_step_creation(self):
        step = WorkflowStep(
            name="scan_apis",
            step_type=StepType.API_SCAN,
            description="Scan for API definitions",
        )
        assert step.name == "scan_apis"
        assert not step.has_dependencies()

    def test_step_with_dependencies(self):
        step = WorkflowStep(
            name="extract_patterns",
            step_type=StepType.PATTERN_EXTRACT,
            dependencies=["scan_apis"],
        )
        assert step.has_dependencies()
        assert "scan_apis" in step.dependencies

    def test_step_string_representation(self):
        step = WorkflowStep(
            name="test",
            step_type=StepType.API_SCAN,
        )
        assert "test" in str(step)
        assert "api_scan" in str(step)

    def test_step_with_config(self):
        step = WorkflowStep(
            name="scan",
            step_type=StepType.API_SCAN,
            config={"language": "python", "timeout": 300},
        )
        assert step.config["language"] == "python"


class TestPipelineConfig:
    def test_config_creation(self):
        config = PipelineConfig(
            name="Test Pipeline",
            base_url="http://localhost:3000",
        )
        assert config.name == "Test Pipeline"
        assert config.timeout_seconds == 3600

    def test_config_with_options(self):
        config = PipelineConfig(
            name="Test",
            enable_caching=False,
            enable_parallel_execution=True,
            max_parallel_steps=8,
        )
        assert config.enable_caching is False
        assert config.enable_parallel_execution is True
        assert config.max_parallel_steps == 8


class TestWorkflow:
    def test_workflow_creation(self):
        workflow = Workflow(
            workflow_id="wf_001",
            name="Test Workflow",
        )
        assert workflow.workflow_id == "wf_001"
        assert workflow.step_count() == 0

    def test_add_step(self):
        workflow = Workflow(workflow_id="wf_001", name="Test")
        step = WorkflowStep(name="step1", step_type=StepType.API_SCAN)
        workflow.add_step(step)

        assert workflow.step_count() == 1

    def test_get_step(self):
        workflow = Workflow(workflow_id="wf_001", name="Test")
        step = WorkflowStep(name="scan", step_type=StepType.API_SCAN)
        workflow.add_step(step)

        retrieved = workflow.get_step("scan")
        assert retrieved is not None
        assert retrieved.name == "scan"

    def test_get_initial_steps(self):
        workflow = Workflow(workflow_id="wf_001", name="Test")
        workflow.add_step(WorkflowStep(name="step1", step_type=StepType.API_SCAN))
        workflow.add_step(WorkflowStep(
            name="step2",
            step_type=StepType.PATTERN_EXTRACT,
            dependencies=["step1"],
        ))

        initial = workflow.get_initial_steps()
        assert len(initial) == 1
        assert initial[0].name == "step1"

    def test_get_dependent_steps(self):
        workflow = Workflow(workflow_id="wf_001", name="Test")
        workflow.add_step(WorkflowStep(name="step1", step_type=StepType.API_SCAN))
        workflow.add_step(WorkflowStep(
            name="step2",
            step_type=StepType.PATTERN_EXTRACT,
            dependencies=["step1"],
        ))
        workflow.add_step(WorkflowStep(
            name="step3",
            step_type=StepType.GENERATE_TESTS,
            dependencies=["step1"],
        ))

        dependents = workflow.get_dependent_steps("step1")
        assert len(dependents) == 2


class TestWorkflowResult:
    def test_result_creation(self):
        result = WorkflowResult(
            workflow_id="wf_001",
            workflow_name="Test",
            state=WorkflowState.RUNNING,
        )
        assert result.workflow_id == "wf_001"
        assert result.total_steps == 0

    def test_add_step_result(self):
        result = WorkflowResult(
            workflow_id="wf_001",
            workflow_name="Test",
            state=WorkflowState.RUNNING,
        )
        step_result = StepResult(
            step_name="step1",
            step_type=StepType.API_SCAN,
            status=WorkflowState.COMPLETED,
        )
        result.add_step_result(step_result)

        assert result.total_steps == 1
        assert result.completed_steps == 1
        assert result.success_rate == 100.0

    def test_add_failed_step(self):
        result = WorkflowResult(
            workflow_id="wf_001",
            workflow_name="Test",
            state=WorkflowState.RUNNING,
        )
        step_result = StepResult(
            step_name="step1",
            step_type=StepType.API_SCAN,
            status=WorkflowState.FAILED,
            error_message="Scan failed",
        )
        result.add_step_result(step_result)

        assert result.failed_steps == 1
        assert result.success_rate == 0.0

    def test_mixed_results(self):
        result = WorkflowResult(
            workflow_id="wf_001",
            workflow_name="Test",
            state=WorkflowState.RUNNING,
        )
        result.add_step_result(StepResult("step1", StepType.API_SCAN, WorkflowState.COMPLETED))
        result.add_step_result(StepResult("step2", StepType.PATTERN_EXTRACT, WorkflowState.COMPLETED))
        result.add_step_result(StepResult("step3", StepType.GENERATE_TESTS, WorkflowState.FAILED))

        assert result.total_steps == 3
        assert result.completed_steps == 2
        assert result.failed_steps == 1
        assert result.success_rate == pytest.approx(66.67, rel=1e-1)

    def test_is_successful(self):
        result = WorkflowResult(
            workflow_id="wf_001",
            workflow_name="Test",
            state=WorkflowState.COMPLETED,
        )
        result.add_step_result(StepResult("step1", StepType.API_SCAN, WorkflowState.COMPLETED))

        assert result.is_successful()

    def test_get_failed_steps(self):
        result = WorkflowResult(
            workflow_id="wf_001",
            workflow_name="Test",
            state=WorkflowState.RUNNING,
        )
        result.add_step_result(StepResult("step1", StepType.API_SCAN, WorkflowState.COMPLETED))
        result.add_step_result(StepResult("step2", StepType.PATTERN_EXTRACT, WorkflowState.FAILED))

        failed = result.get_failed_steps()
        assert len(failed) == 1
        assert failed[0].step_name == "step2"

    def test_summary(self):
        result = WorkflowResult(
            workflow_id="wf_001",
            workflow_name="Test",
            state=WorkflowState.COMPLETED,
        )
        result.add_step_result(StepResult("step1", StepType.API_SCAN, WorkflowState.COMPLETED))

        summary = result.summary()
        assert "Test" in summary
        assert "1/1" in summary


class TestWorkflowCache:
    def test_cache_enabled(self):
        cache = WorkflowCache(enable=True)
        cache.set("key1", "value1")
        assert cache.get("key1") == "value1"

    def test_cache_disabled(self):
        cache = WorkflowCache(enable=False)
        cache.set("key1", "value1")
        assert cache.get("key1") is None

    def test_cache_clear(self):
        cache = WorkflowCache(enable=True)
        cache.set("key1", "value1")
        cache.clear()
        assert cache.get("key1") is None

    def test_cache_has(self):
        cache = WorkflowCache(enable=True)
        cache.set("key1", "value1")
        assert cache.has("key1")
        assert not cache.has("key2")


class TestStepExecutor:
    def test_executor_creation(self):
        executor = StepExecutor()
        assert executor is not None

    def test_register_handler(self):
        executor = StepExecutor()
        handler = lambda config: {"result": "success"}
        executor.register_handler(StepType.API_SCAN, handler)

        assert StepType.API_SCAN in executor.handlers

    def test_execute_step_with_handler(self):
        executor = StepExecutor()
        handler = lambda config: {"endpoints": 5}
        executor.register_handler(StepType.API_SCAN, handler)

        step = WorkflowStep(name="scan", step_type=StepType.API_SCAN)
        result = executor.execute_step(step)

        assert result.is_success()
        assert result.output["endpoints"] == 5


class TestDependencyResolver:
    def test_resolve_simple_dependencies(self):
        workflow = Workflow(workflow_id="wf_001", name="Test")
        workflow.add_step(WorkflowStep(name="step1", step_type=StepType.API_SCAN))
        workflow.add_step(WorkflowStep(
            name="step2",
            step_type=StepType.PATTERN_EXTRACT,
            dependencies=["step1"],
        ))

        resolver = DependencyResolver(workflow)
        order = resolver.get_execution_order()

        assert len(order) == 2
        assert order[0] == ["step1"]
        assert order[1] == ["step2"]

    def test_resolve_parallel_steps(self):
        workflow = Workflow(workflow_id="wf_001", name="Test")
        workflow.add_step(WorkflowStep(name="step1", step_type=StepType.API_SCAN))
        workflow.add_step(WorkflowStep(name="step2", step_type=StepType.PATTERN_EXTRACT))

        resolver = DependencyResolver(workflow)
        order = resolver.get_execution_order()

        assert len(order) == 1
        assert len(order[0]) == 2

    def test_circular_dependency_detection(self):
        workflow = Workflow(workflow_id="wf_001", name="Test")
        workflow.add_step(WorkflowStep(
            name="step1",
            step_type=StepType.API_SCAN,
            dependencies=["step2"],
        ))
        workflow.add_step(WorkflowStep(
            name="step2",
            step_type=StepType.PATTERN_EXTRACT,
            dependencies=["step1"],
        ))

        resolver = DependencyResolver(workflow)
        assert resolver.has_circular_dependency()


class TestWorkflowExecutor:
    def test_executor_creation(self):
        executor = WorkflowExecutor()
        assert executor is not None

    def test_execute_simple_workflow(self):
        executor = WorkflowExecutor()
        executor.register_step_handler(StepType.API_SCAN, lambda config: {"result": "ok"})

        workflow = Workflow(workflow_id="wf_001", name="Test")
        workflow.add_step(WorkflowStep(name="scan", step_type=StepType.API_SCAN))

        result = executor.execute_workflow(workflow)
        assert result.is_successful()
        assert result.completed_steps == 1

    def test_execute_dependent_workflow(self):
        executor = WorkflowExecutor()
        executor.register_step_handler(StepType.API_SCAN, lambda config: {"endpoints": 5})
        executor.register_step_handler(
            StepType.PATTERN_EXTRACT,
            lambda config: {"patterns": 3},
        )

        workflow = Workflow(workflow_id="wf_001", name="Test")
        workflow.add_step(WorkflowStep(name="scan", step_type=StepType.API_SCAN))
        workflow.add_step(WorkflowStep(
            name="extract",
            step_type=StepType.PATTERN_EXTRACT,
            dependencies=["scan"],
        ))

        result = executor.execute_workflow(workflow)
        assert result.completed_steps == 2


class TestIntegrationOrchestrator:
    def test_orchestrator_creation(self):
        orchestrator = IntegrationOrchestrator()
        assert orchestrator is not None

    def test_create_workflow(self):
        orchestrator = IntegrationOrchestrator()
        workflow = orchestrator.create_workflow("wf_001", "Test Workflow")

        assert workflow.workflow_id == "wf_001"
        assert orchestrator.get_workflow("wf_001") is not None

    def test_add_step_to_workflow(self):
        orchestrator = IntegrationOrchestrator()
        orchestrator.create_workflow("wf_001", "Test")

        step = WorkflowStep(name="scan", step_type=StepType.API_SCAN)
        orchestrator.add_step("wf_001", step)

        workflow = orchestrator.get_workflow("wf_001")
        assert workflow.step_count() == 1

    def test_execute_workflow(self):
        orchestrator = IntegrationOrchestrator()
        orchestrator.register_step_handler(StepType.API_SCAN, lambda config: {"ok": True})

        workflow = orchestrator.create_workflow("wf_001", "Test")
        workflow.add_step(WorkflowStep(name="scan", step_type=StepType.API_SCAN))

        result = orchestrator.execute_workflow("wf_001")
        assert result.is_successful()

    def test_execution_history(self):
        orchestrator = IntegrationOrchestrator()
        orchestrator.register_step_handler(StepType.API_SCAN, lambda config: {})

        workflow = orchestrator.create_workflow("wf_001", "Test")
        workflow.add_step(WorkflowStep(name="scan", step_type=StepType.API_SCAN))

        orchestrator.execute_workflow("wf_001")
        orchestrator.execute_workflow("wf_001")

        history = orchestrator.get_execution_history("wf_001")
        assert len(history) == 2

    def test_build_api_analysis_pipeline(self):
        orchestrator = IntegrationOrchestrator()
        pipeline = orchestrator.build_api_analysis_pipeline()

        assert pipeline.step_count() == 4
        assert pipeline.name == "API Analysis Pipeline"

    def test_build_hybrid_testing_pipeline(self):
        orchestrator = IntegrationOrchestrator()
        pipeline = orchestrator.build_hybrid_testing_pipeline()

        assert pipeline.step_count() == 5
        assert pipeline.name == "Hybrid Testing Pipeline"

    def test_build_regression_testing_pipeline(self):
        orchestrator = IntegrationOrchestrator()
        pipeline = orchestrator.build_regression_testing_pipeline()

        assert pipeline.step_count() == 2

    def test_get_workflow_status(self):
        orchestrator = IntegrationOrchestrator()
        workflow = orchestrator.create_workflow("wf_001", "Test")

        status = orchestrator.get_workflow_status("wf_001")
        assert status["workflow_id"] == "wf_001"
        assert status["step_count"] == 0

    def test_get_execution_summary(self):
        orchestrator = IntegrationOrchestrator()
        orchestrator.register_step_handler(StepType.API_SCAN, lambda config: {})

        workflow = orchestrator.create_workflow("wf_001", "Test")
        workflow.add_step(WorkflowStep(name="scan", step_type=StepType.API_SCAN))

        orchestrator.execute_workflow("wf_001")

        summary = orchestrator.get_execution_summary("wf_001")
        assert summary["total_executions"] == 1
        assert summary["successful"] == 1


class TestComplexScenarios:
    def test_full_pipeline_execution(self):
        orchestrator = IntegrationOrchestrator()

        handlers = {
            StepType.API_SCAN: lambda config: {"found": 10},
            StepType.PATTERN_EXTRACT: lambda config: {"patterns": 5},
            StepType.GENERATE_MODELS: lambda config: {"models": 8},
            StepType.GENERATE_TESTS: lambda config: {"tests": 12},
        }

        for step_type, handler in handlers.items():
            orchestrator.register_step_handler(step_type, handler)

        pipeline = orchestrator.build_api_analysis_pipeline()
        result = orchestrator.execute_workflow("api_analysis_pipeline")

        assert result.is_successful()
        assert result.completed_steps == 4

    def test_workflow_with_error_handling(self):
        orchestrator = IntegrationOrchestrator()

        def failing_handler(config):
            raise Exception("Scan failed")

        orchestrator.register_step_handler(StepType.API_SCAN, failing_handler)

        workflow = orchestrator.create_workflow("wf_001", "Test")
        workflow.add_step(WorkflowStep(name="scan", step_type=StepType.API_SCAN))

        result = orchestrator.execute_workflow("wf_001")
        assert not result.is_successful()
        assert result.failed_steps == 1

    def test_multiple_pipeline_executions(self):
        orchestrator = IntegrationOrchestrator()
        orchestrator.register_step_handler(StepType.API_SCAN, lambda config: {})

        pipeline = orchestrator.build_api_analysis_pipeline()

        for _ in range(3):
            orchestrator.execute_workflow("api_analysis_pipeline")

        summary = orchestrator.get_execution_summary("api_analysis_pipeline")
        assert summary["total_executions"] >= 1
