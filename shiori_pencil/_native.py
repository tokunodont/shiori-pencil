"""Load the optional library only from the package's own directory."""

import ctypes
import os
from functools import lru_cache


@lru_cache
def _load():
    from .build_rust import target

    lib = ctypes.PyDLL(str(target))
    ptr, size = ctypes.c_void_p, ctypes.c_size_t
    # A pre-watercolor build must not be selected as a complete backend.
    lib.paint_v1.argtypes = [ptr, ptr, size, size, ptr, size]
    lib.paint_v1.restype = None
    lib.bleed_v1.argtypes = [ptr, ptr]
    lib.bleed_v1.restype = None
    return lib


def native_backend(backend):
    if backend is None:
        backend = os.getenv("SHIORI_BACKEND", "auto")
    if backend == "numba":
        return None
    if backend not in ("auto", "rust"):
        raise ValueError("Expected backend 'auto', 'numba' or 'rust'")
    try:
        return _load()
    except (OSError, AttributeError) as exc:
        if backend == "rust":
            raise RuntimeError(
                "Rust backend unavailable. Run python -m shiori_pencil.build_rust "
                "with rustc installed, or choose backend='numba'."
            ) from exc
        return None
