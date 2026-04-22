"""App modules - command-line entry points."""

from .bag_evaluator import main as bag_evaluator
from .csv_evaluator import main as csv_evaluator

__all__ = ['bag_evaluator', 'csv_evaluator']