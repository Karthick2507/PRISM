"""Shadow coding module - Record interactions and generate test code."""
from prism.shadow_coder.recorder import RecordingSession
from prism.shadow_coder.transpiler import EventTranspiler
from prism.shadow_coder.locator_extractor import LocatorExtractor

__all__ = ["RecordingSession", "EventTranspiler", "LocatorExtractor"]
