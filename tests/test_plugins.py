"""Every plugin here lists, evaluates one repetition and states the scan time of its design."""

from pathlib import Path

import pypulseqpp as pp
import pytest
from pulserver.design import Protocol, load_sequence_plugin
from pulserver.host._limits import design_system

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
SEQUENCES = sorted(path.stem for path in (ROOT / "sequences").glob("*.py"))
RECONS = sorted(path.stem for path in (ROOT / "recon").glob("*.py"))

#: A protocol small enough to design in a moment, by wire name.
CHANGED = {
    "bssfp3d": {"flip": 30.0, "ny": 32, "nslices": 8},
    "coronary_mra3d": {"flip": 60.0, "ny": 32, "nslices": 8},
    "inflow_mra3d": {"flip": 70.0, "ny": 32, "nslices": 8},
    "gre_propeller2d": {"flip": 20.0, "nx": 64},
    "gre_stack_of_blades3d": {"flip": 20.0, "nx": 64, "nslices": 8},
    "se_epi_propeller2d": {"nx": 64, "etl": 8},
    "se_propeller2d": {"nx": 64},
    "se_stack_of_blades3d": {"nx": 64, "nslices": 8},
    "se_stack_of_spirals3d": {"nx": 64, "nslices": 8},
    "se_stack_of_stars3d": {"nx": 64, "nslices": 8},
    "zte3d": {"flip": 2.0, "nx": 32, "Ry": 4},
    "mprage3d_navigated": {"nx": 64, "ny": 32, "nslices": 8},
    "fse3d_navigated": {"nx": 64, "ny": 32, "nslices": 8},
}


def _chain(designed):
    return [designed] if isinstance(designed, pp.Sequence) else list(designed)


def test_every_sequence_plugin_has_a_small_protocol():
    assert sorted(CHANGED) == SEQUENCES


@pytest.mark.parametrize("name", RECONS)
def test_a_recon_plugin_file_exposes_its_handler(name):
    namespace = {}
    exec(compile((ROOT / "recon" / f"{name}.py").read_text(), name, "exec"), namespace)  # noqa: S102
    assert hasattr(namespace["PLUGIN"], "reconstruct") or callable(namespace["PLUGIN"])


@pytest.mark.parametrize("name", SEQUENCES)
def test_an_evaluation_states_the_scan_time_of_the_design(name):
    plugin = load_sequence_plugin(ROOT / "sequences" / f"{name}.py")
    wire = {
        key: entry.value for key, entry in plugin.listing().items() if entry.editable
    }
    wire.update(CHANGED[name])
    protocol = Protocol.from_wire(plugin.protocol, wire, SYSTEM)

    evaluation = plugin.evaluate(SYSTEM, protocol)
    chain = _chain(plugin.generate(SYSTEM, protocol))

    definitions = chain[-1].definitions
    if "TriggerPeriod" in definitions:
        segments, period = (
            definitions["NumSegments"][0],
            definitions["TriggerPeriod"][0],
        )
        assert evaluation.duration == pytest.approx(segments * period)
        return
    played = sum(sequence.duration()[0] for sequence in chain)
    # The delay closing a TR is rounded up to the block raster, so each TR
    # lasts the TR it states or one raster more.
    excitations = 0
    for sequence in chain:
        instances = sequence.rf_instances()
        uses = [instances.definitions[n].use for n in instances.definition]
        excitations += uses.count("excitation")
    assert (
        abs(evaluation.duration - played)
        <= SYSTEM.block_duration_raster * excitations + 1e-9
    )
