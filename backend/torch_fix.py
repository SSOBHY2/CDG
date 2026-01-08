"""
PyTorch 2.6+ weights_only fix.
This module MUST be imported before any other torch/pyannote imports.
"""
import os

# Set environment variable to use unsafe loading (for trusted models like pyannote)
os.environ["TORCH_FORCE_WEIGHTS_ONLY_LOAD"] = "0"

import torch
import typing
import functools

# Add typing.Any and other common types to safe globals
try:
    torch.serialization.add_safe_globals([typing.Any])
except Exception:
    pass

# Add omegaconf types
try:
    import omegaconf
    from omegaconf import DictConfig, ListConfig
    torch.serialization.add_safe_globals([DictConfig, ListConfig])
    
    from omegaconf.base import ContainerMetadata, Metadata
    torch.serialization.add_safe_globals([ContainerMetadata, Metadata])
except Exception:
    pass

# Monkey-patch torch.load to always use weights_only=False
_original_load = torch.load

@functools.wraps(_original_load)
def patched_load(*args, **kwargs):
    kwargs['weights_only'] = False
    return _original_load(*args, **kwargs)

torch.load = patched_load
