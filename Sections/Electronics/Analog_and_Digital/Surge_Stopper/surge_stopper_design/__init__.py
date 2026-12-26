"""LTC4364-2 surge-stopper analysis.

Notebook BOM cells build a ``CircuitParams`` and pass it into these functions.
Shipped defaults live in ``params``. A notebook run uses the values in that notebook.
"""

from .params import CHIP, CircuitParams, format_eng

__all__ = ["CHIP", "CircuitParams", "format_eng"]
__version__ = "0.1.0"
