"""Parse workflow definitions from YAML/JSON files."""
import logging
import json
from pathlib import Path
from typing import Dict, Any, Optional, Union

logger = logging.getLogger(__name__)

try:
    import yaml
    HAS_YAML = True
except ImportError:
    HAS_YAML = False

from prism.cli.workflow.definition import (
    WorkflowDefinition,
    WorkflowStep,
    StepType,
    ExecutionMode,
)


class WorkflowParser:
    """Parse workflow definitions from files."""

    @staticmethod
    def parse_file(file_path: Union[str, Path]) -> WorkflowDefinition:
        """Parse workflow from file (YAML or JSON).

        Args:
            file_path: Path to workflow file

        Returns:
            WorkflowDefinition

        Raises:
            ValueError: If file format invalid or parsing fails
            FileNotFoundError: If file not found
        """
        file_path = Path(file_path)

        if not file_path.exists():
            raise FileNotFoundError(f"Workflow file not found: {file_path}")

        logger.info(f"Parsing workflow from {file_path}")

        if file_path.suffix in ['.yaml', '.yml']:
            if not HAS_YAML:
                raise ImportError("PyYAML not installed. Install with: pip install pyyaml")

            with open(file_path, 'r') as f:
                data = yaml.safe_load(f)

        elif file_path.suffix == '.json':
            with open(file_path, 'r') as f:
                data = json.load(f)

        else:
            raise ValueError(f"Unsupported file format: {file_path.suffix}")

        return WorkflowParser.parse_dict(data)

    @staticmethod
    def parse_dict(data: Dict[str, Any]) -> WorkflowDefinition:
        """Parse workflow from dictionary.

        Args:
            data: Dictionary with workflow definition

        Returns:
            WorkflowDefinition

        Raises:
            ValueError: If data invalid
        """
        # Validate required fields
        if 'name' not in data:
            raise ValueError("Workflow must have 'name'")

        if 'steps' not in data or not isinstance(data['steps'], list):
            raise ValueError("Workflow must have 'steps' (list)")

        # Parse workflow metadata
        name = data['name']
        version = data.get('version', '1.0.0')
        description = data.get('description', '')
        execution_mode_str = data.get('execution_mode', 'sequential').lower()
        global_timeout = data.get('global_timeout', 86400)

        # Parse execution mode
        try:
            execution_mode = ExecutionMode[execution_mode_str.upper()]
        except KeyError:
            raise ValueError(f"Invalid execution mode: {execution_mode_str}")

        # Parse steps
        steps = []
        for step_data in data['steps']:
            step = WorkflowParser._parse_step(step_data)
            steps.append(step)

        # Create workflow
        workflow = WorkflowDefinition(
            name=name,
            version=version,
            description=description,
            steps=steps,
            execution_mode=execution_mode,
            global_timeout_seconds=global_timeout,
        )

        logger.info(f"Parsed workflow: {name} with {len(steps)} steps")

        return workflow

    @staticmethod
    def _parse_step(step_data: Dict[str, Any]) -> WorkflowStep:
        """Parse a workflow step.

        Args:
            step_data: Step dictionary

        Returns:
            WorkflowStep

        Raises:
            ValueError: If step data invalid
        """
        # Validate required fields
        if 'name' not in step_data:
            raise ValueError("Step must have 'name'")

        if 'type' not in step_data:
            raise ValueError(f"Step '{step_data.get('name')}' must have 'type'")

        # Parse step type
        step_type_str = step_data['type'].upper()
        try:
            step_type = StepType[step_type_str]
        except KeyError:
            raise ValueError(f"Invalid step type: {step_data['type']}")

        # Create step
        step = WorkflowStep(
            name=step_data['name'],
            step_type=step_type,
            params=step_data.get('params', {}),
            depends_on=step_data.get('depends_on', None),
            timeout_seconds=step_data.get('timeout', 3600),
            retry_count=step_data.get('retry', 0),
            skip_on_error=step_data.get('skip_on_error', False),
        )

        return step

    @staticmethod
    def parse_string(yaml_str: str) -> WorkflowDefinition:
        """Parse workflow from YAML string.

        Args:
            yaml_str: YAML string

        Returns:
            WorkflowDefinition

        Raises:
            ValueError: If parsing fails
        """
        if not HAS_YAML:
            raise ImportError("PyYAML not installed. Install with: pip install pyyaml")

        data = yaml.safe_load(yaml_str)
        return WorkflowParser.parse_dict(data)


def parse_workflow_file(file_path: Union[str, Path]) -> WorkflowDefinition:
    """Convenience function to parse workflow file.

    Args:
        file_path: Path to workflow file

    Returns:
        WorkflowDefinition
    """
    return WorkflowParser.parse_file(file_path)
