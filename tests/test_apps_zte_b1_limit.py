"""ZTE under a peak-B1 limit."""

import numpy as np
import pypulseqpp as pp
import pytest
from apps import module


def _rf_peaks(seq):
    return [
        float(np.abs(np.asarray(block.rf.signal)).max())
        for block in (seq.get_block(i) for i in range(1, seq.num_blocks + 1))
        if getattr(block, "rf", None) is not None
    ]


def test_a_zte_designs_under_the_7t_limit_at_its_default_flip():
    """At 2.5 degrees the 10 us pulse fits 10.08 uT in 18 us; at 3 it needs 20 us, two dwells."""
    zte3d = module("zte3D_sequence")
    system = pp.Opts(max_b1=11.2)
    with pytest.raises(ValueError, match="dwell"):
        zte3d.main(system, n=32, n_shots=2, n_dummy=0, flip_angle_deg=3.0)
    held = zte3d.main(system, n=32, n_shots=2, n_dummy=0)
    seq = held[-1] if isinstance(held, list) else held
    assert seq.check_timing()[0]
    assert max(_rf_peaks(seq)) <= pp.MAX_B1_DERATE * system.max_b1
