"""Base command class for all PRISM CLI commands."""
from abc import ABC, abstractmethod
from dataclasses import dataclass
import argparse
import logging
from typing import Optional


@dataclass
class CommandResult:
    """Result of command execution."""
    success: bool
    message: str
    exit_code: int = 0
    data: Optional[dict] = None


class BaseCommand(ABC):
    """Abstract base class for all CLI commands."""

    name: str = ""
    description: str = ""

    def __init__(self, logger: Optional[logging.Logger] = None):
        self.logger = logger or logging.getLogger(self.name or self.__class__.__name__)

    @abstractmethod
    def add_arguments(self, parser: argparse.ArgumentParser) -> None:
        """Add subcommand-specific arguments to parser."""
        pass

    @abstractmethod
    def execute(self, args: argparse.Namespace) -> CommandResult:
        """Execute the command. Return CommandResult."""
        pass

    def setup_logging(self, verbose: bool = False, debug: bool = False):
        """Configure logging level for this command."""
        if debug:
            logging.basicConfig(
                level=logging.DEBUG,
                format="[%(levelname)s] %(message)s"
            )
        elif verbose:
            logging.basicConfig(
                level=logging.INFO,
                format="[%(levelname)s] %(message)s"
            )
