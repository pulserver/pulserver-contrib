"""The navigated MPRAGE and fast spin echo play their navigators at the shortest TR."""

from pathlib import Path

import pypulseqpp as pp
import pytest
from pulserver.design import Protocol, load_sequence_plugin
from pulserver.host._limits import design_system
from pulserver.protocol import TRPreset

ROOT = Path(__file__).resolve().parents[1]
SYSTEM = design_system(
    {
        "max_grad": 40.0,
        "grad_unit": "mT/m",
        "max_slew": 150.0,
        "slew_unit": "T/m/s",
        "B0": 3.0,
    }
)
SMALL = {"nx": 64, "ny": 32, "nslices": 16, "TR": TRPreset.MINIMUM}


def _excitations(path):
    plugin = load_sequence_plugin(path)
    wire = {k: e.value for k, e in plugin.listing().items() if e.editable}
    wire.update(SMALL)
    protocol = Protocol.from_wire(plugin.protocol, wire, SYSTEM)
    designed = plugin.generate(SYSTEM, protocol)
    main = designed if isinstance(designed, pp.Sequence) else designed[-1]
    instances = main.rf_instances()
    uses = [d.use for d in instances.definitions]
    return sum(uses[n] == "excitation" for n in instances.definition), main


@pytest.mark.parametrize("name", ["mprage3d", "fse3d"])
def test_a_navigated_scan_at_its_shortest_tr_plays_its_navigators_and_asks_for_pmc(
    name,
):
    from pulserver import _plugins

    navigated, main = _excitations(ROOT / "sequences" / f"{name}_navigated.py")
    plain, _ = _excitations(_plugins.SEQUENCES / f"{name}.py")

    assert navigated > plain
    assert main.definitions["EnablePmc"][0] == 1
