"""The sequence functions of this package and pypulseqpp's, reached by their pypulseqpp module names."""

import importlib

from pypulseqpp import sequences as _shipped
from pypulseqpp.sequences import _as_script

#: pypulseqpp's module name of each sequence function here.
HERE = {
    "gre_propeller2D_sequence": "gre_propeller2d",
    "se_propeller2D_sequence": "se_propeller2d",
    "se_epi_propeller2D_sequence": "se_epi_propeller2d",
    "gre_stack_of_blades3D_sequence": "gre_stack_of_blades3d",
    "se_stack_of_blades3D_sequence": "se_stack_of_blades3d",
    "se_stack_of_stars3D_sequence": "se_stack_of_stars3d",
    "se_stack_of_spirals3D_sequence": "se_stack_of_spirals3d",
    "bssfp3D_sequence": "bssfp3d",
    "zte3D_sequence": "zte3d",
}


def module(name):
    """The module of the sequence function ``name``, callable as its ``main``."""
    if name in HERE:
        return _as_script(
            importlib.import_module(f"pulserver_contrib.apps.{HERE[name]}")
        )
    return getattr(_shipped, name)


class _Sequences:
    def __getattr__(self, name):
        return module(name)


sequences = _Sequences()
