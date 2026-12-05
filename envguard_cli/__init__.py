"""
envguard-cli: encrypt your .env secrets and share them safely.

    import envguard_cli
    envguard_cli.load()
"""

__version__ = "0.1.0"

from .loader import load, read

__all__ = ["load", "read", "__version__"]
