"""The example reports the duration of its generated acquisition."""

from pathlib import Path

import pypulseqpp as pp
import pytest
from pulserver.design import Protocol, load_sequence_plugin
from pulserver.recon import load_recon_plugin


ROOT = Path(__file__).resolve().parents[1]


def test_evaluation_matches_generated_scan_duration():
    system = pp.Opts(max_grad=40, grad_unit="mT/m", max_slew=150, slew_unit="T/m/s",
                     rf_dead_time=100e-6, rf_ringdown_time=30e-6)
    plugin = load_sequence_plugin(ROOT / "sequences/example_gre.py")
    wire = {key: entry.value for key, entry in plugin.listing().items() if entry.editable}
    protocol = Protocol.from_wire(plugin.protocol, wire, system)
    evaluation = plugin.evaluate(system, protocol)
    sequence = plugin.generate(system, protocol)
    assert evaluation.duration == pytest.approx(sequence.duration()[0], abs=64 * system.block_duration_raster)
    assert sequence.check_timing()[0]


def test_reconstruction_entry_loads():
    assert load_recon_plugin(ROOT / "recon/example_gre.py") is not None
