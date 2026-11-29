# -*- coding: utf-8 -*-
"""ReadLadder: photometric/geometric conditioning and frozen readout for LFA strips.

Public API
----------
>>> from readladder import read_photo
>>> read_photo("strip.jpg")["verdict"]["A"]["positive"]
True

Everything below runs on numpy + OpenCV only; no GPU, no pretrained weights.
"""
from .core import Readout, read_photo, read_batch, __version__

__all__ = ["Readout", "read_photo", "read_batch", "__version__"]
