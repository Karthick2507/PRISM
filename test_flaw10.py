#!/usr/bin/env python3
"""Test FLAW #10: CLI Workflow Engine"""

from prism.cli.workflow import (
    WorkflowDefinition,
    WorkflowStep,
    StepType,
    WorkflowParser,
    WorkflowExecutor,
)
from prism.cli.workflow.definition import ExecutionMode


def test_step_definition():
    """Test workflow step definition."""
    print("\n" + "=" * 80)
    print("TEST: Step Definition")
    print("=" * 80)

    # Create a step
    step = WorkflowStep(
        name="scan_app",
        step_type=StepType.SCAN,
        params={"url": "http://localhost:3000", "depth": 3},
        timeout_seconds=1800
    )

    print(f"\nStep: {step.name}")
    print(f"  Type: {step.step_type.value}")
    print(f"  Params: {step.params}")
    print(f"  Timeout: {step.timeout_seconds}s")

    assert step.name == "scan_app"
    assert step.step_type == StepType.SCAN
    assert step.timeout_seconds == 1800

    # Test dependency
    step_with_dep = WorkflowStep(
        name="generate_tests",
        step_type=StepType.GENERATE,
        depends_on=["scan_app", "learn_patterns"],
        retry_count=2
    )

    print(f"\nStep with dependencies: {step_with_dep.name}")
    print(f"  Depends on: {step_with_dep.depends_on}")
    print(f"  Retry count: {step_with_dep.retry_count}")

    assert step_with_dep.depends_on == ["scan_app", "learn_patterns"]
    assert step_with_dep.retry_count == 2

    print("✓ Step Definition tests passed")


def test_workflow_definition():
    """Test workflow definition."""
    print("\n" + "=" * 80)
    print("TEST: Workflow Definition")
    print("=" * 80)

    # Create steps
    steps = [
        WorkflowStep(
            name="scan",
            step_type=StepType.SCAN,
            params={"url": "http://localhost:3000"}
        ),
        WorkflowStep(
            name="learn",
            step_type=StepType.LEARN,
            depends_on=["scan"]
        ),
        WorkflowStep(
            name="generate",
            step_type=StepType.GENERATE,
            depends_on=["learn"]
        ),
    ]

    # Create workflow
    workflow = WorkflowDefinition(
        name="test_workflow",
        version="1.0.0",
        description="Test workflow",
        steps=steps,
        execution_mode=ExecutionMode.SEQUENTIAL
    )

    print(f"\nWorkflow: {workflow.name}")
    print(f"  Version: {workflow.version}")
    print(f"  Steps: {len(workflow.steps)}")
    print(f"  Execution Mode: {workflow.execution_mode.value}")

    assert workflow.name == "test_workflow"
    assert len(workflow.steps) == 3

    # Test root steps
    root_steps = workflow.get_root_steps()
    print(f"\nRoot steps: {[s.name for s in root_steps]}")
    assert len(root_steps) == 1
    assert root_steps[0].name == "scan"

    # Test dependencies
    gen_step = workflow.get_step_by_name("generate")
    deps = workflow.get_step_dependencies("generate")
    print(f"Dependencies of 'generate': {[s.name for s in deps]}")
    assert len(deps) == 1
    assert deps[0].name == "learn"

    # Test dependent steps
    scan_step = workflow.get_step_by_name("scan")
    dependents = workflow.get_dependent_steps("scan")
    print(f"Steps depending on 'scan': {[s.name for s in dependents]}")
    assert len(dependents) == 1
    assert dependents[0].name == "learn"

    workflow.print_summary()

    print("✓ Workflow Definition tests passed")


def test_workflow_validation():
    """Test workflow validation."""
    print("\n" + "=" * 80)
    print("TEST: Workflow Validation")
    print("=" * 80)

    # Test circular dependency detection
    print("\nTesting circular dependency detection...")

    steps = [
        WorkflowStep(
            name="step_a",
            step_type=StepType.SCAN,
            depends_on=["step_c"]
        ),
        WorkflowStep(
            name="step_b",
            step_type=StepType.LEARN,
            depends_on=["step_a"]
        ),
        WorkflowStep(
            name="step_c",
            step_type=StepType.GENERATE,
            depends_on=["step_b"]
        ),
    ]

    try:
        workflow = WorkflowDefinition(
            name="circular",
            version="1.0.0",
            description="Workflow with circular dependency",
            steps=steps
        )
        print("✗ Should have detected circular dependency")
        assert False
    except ValueError as e:
        print(f"✓ Circular dependency detected: {e}")

    # Test undefined dependency detection
    print("\nTesting undefined dependency detection...")

    steps = [
        WorkflowStep(
            name="step_a",
            step_type=StepType.SCAN,
            depends_on=["undefined_step"]
        ),
    ]

    try:
        workflow = WorkflowDefinition(
            name="undefined",
            version="1.0.0",
            description="Workflow with undefined dependency",
            steps=steps
        )
        print("✗ Should have detected undefined dependency")
        assert False
    except ValueError as e:
        print(f"✓ Undefined dependency detected: {e}")

    print("✓ Workflow Validation tests passed")


def test_workflow_parser():
    """Test workflow parser."""
    print("\n" + "=" * 80)
    print("TEST: Workflow Parser")
    print("=" * 80)

    # Test parsing from dictionary
    workflow_dict = {
        "name": "parsed_workflow",
        "version": "2.0.0",
        "description": "Workflow from dict",
        "execution_mode": "sequential",
        "steps": [
            {
                "name": "step1",
                "type": "scan",
                "params": {"url": "http://localhost"},
                "timeout": 1800
            },
            {
                "name": "step2",
                "type": "learn",
                "depends_on": ["step1"],
                "retry": 2
            }
        ]
    }

    workflow = WorkflowParser.parse_dict(workflow_dict)

    print(f"\nParsed workflow: {workflow.name}")
    print(f"  Version: {workflow.version}")
    print(f"  Steps: {len(workflow.steps)}")

    assert workflow.name == "parsed_workflow"
    assert len(workflow.steps) == 2
    assert workflow.steps[1].retry_count == 2

    # Test to_dict conversion
    output_dict = workflow.to_dict()
    print(f"\nConverted back to dict: {output_dict['name']}")
    assert output_dict['name'] == "parsed_workflow"
    assert len(output_dict['steps']) == 2

    print("✓ Workflow Parser tests passed")


def test_workflow_executor():
    """Test workflow executor."""
    print("\n" + "=" * 80)
    print("TEST: Workflow Executor")
    print("=" * 80)

    # Create simple workflow
    steps = [
        WorkflowStep(
            name="step1",
            step_type=StepType.SCAN
        ),
        WorkflowStep(
            name="step2",
            step_type=StepType.LEARN,
            depends_on=["step1"]
        ),
    ]

    workflow = WorkflowDefinition(
        name="test_exec",
        version="1.0.0",
        description="Test executor workflow",
        steps=steps
    )

    # Create executor
    executor = WorkflowExecutor(dry_run=True)

    # Register handlers
    def scan_handler(step, workflow):
        return {"scanned": True}

    def learn_handler(step, workflow):
        return {"learned": True}

    executor.register_handler("scan", scan_handler)
    executor.register_handler("learn", learn_handler)

    print("\nExecuting workflow (dry run)...")

    # Execute
    result = executor.execute(workflow)

    print(f"\nExecution Result:")
    print(f"  Workflow: {result.workflow_name}")
    print(f"  Success: {result.success}")
    print(f"  Duration: {result.total_duration_seconds:.2f}s")
    print(f"  Successful steps: {result.successful_steps}")

    assert result.workflow_name == "test_exec"
    assert result.total_steps == 2

    # Print result
    executor.print_result(result)

    print("✓ Workflow Executor tests passed")


def test_parallel_execution():
    """Test parallel workflow execution."""
    print("\n" + "=" * 80)
    print("TEST: Parallel Execution")
    print("=" * 80)

    # Create workflow with parallel steps
    steps = [
        WorkflowStep(
            name="root_step",
            step_type=StepType.SCAN
        ),
        WorkflowStep(
            name="parallel_step1",
            step_type=StepType.LEARN,
            depends_on=["root_step"]
        ),
        WorkflowStep(
            name="parallel_step2",
            step_type=StepType.GENERATE,
            depends_on=["root_step"]
        ),
        WorkflowStep(
            name="final_step",
            step_type=StepType.TRAIN_MODEL,
            depends_on=["parallel_step1", "parallel_step2"]
        ),
    ]

    workflow = WorkflowDefinition(
        name="parallel_test",
        version="1.0.0",
        description="Parallel workflow",
        steps=steps,
        execution_mode=ExecutionMode.PARALLEL
    )

    # Create executor
    executor = WorkflowExecutor(max_parallel=2, dry_run=True)

    # Register dummy handlers
    for step_type in [StepType.SCAN, StepType.LEARN, StepType.GENERATE, StepType.TRAIN_MODEL]:
        executor.register_handler(step_type.value, lambda s, w: {})

    print(f"\nExecuting parallel workflow...")
    print(f"  Max parallel: {executor.max_parallel}")

    result = executor.execute(workflow)

    print(f"\nParallel Execution Result:")
    print(f"  Total steps: {result.total_steps}")
    print(f"  Successful: {result.successful_steps}")
    print(f"  Duration: {result.total_duration_seconds:.2f}s")

    assert result.total_steps == 4
    assert result.successful_steps == 4

    print("✓ Parallel Execution tests passed")


def test_error_handling():
    """Test error handling in workflow execution."""
    print("\n" + "=" * 80)
    print("TEST: Error Handling")
    print("=" * 80)

    # Create workflow
    steps = [
        WorkflowStep(
            name="good_step",
            step_type=StepType.SCAN
        ),
        WorkflowStep(
            name="bad_step",
            step_type=StepType.LEARN,
            depends_on=["good_step"],
            skip_on_error=True  # Skip on error
        ),
    ]

    workflow = WorkflowDefinition(
        name="error_test",
        version="1.0.0",
        description="Test error handling",
        steps=steps
    )

    # Create executor
    executor = WorkflowExecutor(dry_run=False)

    # Register handlers - second one fails
    def good_handler(step, workflow):
        return {"result": "ok"}

    def bad_handler(step, workflow):
        raise Exception("Intentional error for testing")

    executor.register_handler("scan", good_handler)
    executor.register_handler("learn", bad_handler)

    print("\nExecuting workflow with error handling...")

    result = executor.execute(workflow)

    print(f"\nError Handling Result:")
    print(f"  Failed steps: {result.failed_steps}")
    print(f"  Skipped steps: {result.skipped_steps}")

    # Second step should be skipped (not failed) because skip_on_error=True
    assert result.skipped_steps == 1

    print("✓ Error Handling tests passed")


if __name__ == "__main__":
    print("\n" + "=" * 80)
    print("FLAW #10: CLI WORKFLOW ENGINE TESTS")
    print("=" * 80)

    try:
        test_step_definition()
        test_workflow_definition()
        test_workflow_validation()
        test_workflow_parser()
        test_workflow_executor()
        test_parallel_execution()
        test_error_handling()

        print("\n" + "=" * 80)
        print("✓ ALL TESTS PASSED")
        print("=" * 80)

    except AssertionError as e:
        print(f"\n✗ TEST FAILED: {e}")
        raise
    except Exception as e:
        print(f"\n✗ UNEXPECTED ERROR: {e}")
        raise
