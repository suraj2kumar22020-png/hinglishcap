"""HinglishCap — Hindi/Hinglish captions the way creators actually type."""
from .romanize import contains_devanagari, devanagari_to_roman

__version__ = "0.1.0"
__all__ = ["devanagari_to_roman", "contains_devanagari", "__version__"]
