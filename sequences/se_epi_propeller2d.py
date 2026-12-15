"""pypulseqpp's 2D PROPELLER spin echo with EPI blades bound to the scanner UI."""

import math

import pypulseqpp as pp
from pulserver.design import (
    AveragesParam,
    Description,
    Evaluation,
    FloatParam,
    IntParam,
    RfLayout,
    SequencePlugin,
    StatedParam,
    TimeParam,
)
from pulserver.protocol import ImagingMode, TEPreset, TRPreset, UIParam
from pulserver.tools import achieved_values, dummy_count

from pulserver_contrib.apps.se_epi_propeller2d import (
    se_epi_propeller2d,
)


class SeEpiPropeller2D(SequencePlugin):
    app = se_epi_propeller2d
    protocol = {
        UIParam.IMAGING_MODE: StatedParam(ImagingMode.TWO_D),
        UIParam.TE: TimeParam(
            "te",
            range_min=1000,
            range_max=200000,
            presets={TEPreset.MINIMUM: None},
            default=TEPreset.MINIMUM,
        ),
        UIParam.TR: TimeParam(
            "tr",
            range_min=10000,
            range_max=10_000_000,
            presets={TRPreset.MINIMUM: None},
        ),
        UIParam.BANDWIDTH: FloatParam(
            "readout_bandwidth_hz", unit="Hz", range_min=1e3, range_max=2e6
        ),
        UIParam.FOV: FloatParam(
            "fov", unit="mm", scale=1e-3, range_min=50.0, range_max=500.0
        ),
        UIParam.NX: IntParam("n_x", range_min=32, range_max=512, range_incr=2),
        UIParam.ETL: IntParam("blade_width", range_min=2, range_max=64),
        UIParam.NSLICES: IntParam("n_slices", range_min=1, range_max=64),
        UIParam.SLICE_SPACING: FloatParam(
            "slice_gap",
            unit="mm",
            scale=1e-3,
            range_min=0.0,
            range_max=100.0,
            range_incr=0.1,
        ),
        UIParam.SLICE_THICKNESS: FloatParam(
            "slice_thickness",
            unit="mm",
            scale=1e-3,
            range_min=0.1,
            range_max=20.0,
            range_incr=0.1,
        ),
        UIParam.user_name(0): Description("Dummy scans, -1 until steady state"),
        UIParam.user_value(0): IntParam(
            "n_dummy", range_min=-1, range_max=4096, automatic=-1
        ),
        UIParam.NEX: AveragesParam(),
    }

    def evaluate(self, system, protocol):
        # One TR of the scan is a shot: an excitation, a refocusing pulse and
        # a blade, for each slice of a pass. The design of one slice and one
        # blade at the shortest TR is that shot, and the scan plays each pass
        # once per blade, the dummy blades included.
        args = protocol.arguments
        one = {"n_slices": 1, "tr": None, "n_blades": 1, "n_dummy": 0}
        main = se_epi_propeller2d(system, **(args | one))
        shot = main.definitions["TR"][0]
        sizes, passes = _passes(
            args["n_slices"], args["tr"], shot, system.block_duration_raster
        )
        blades = max(1, math.ceil(math.pi * args["n_x"] / (2 * args["blade_width"])))
        return Evaluation(
            protocol.replace(achieved_values(self, main) | {UIParam.TR: max(passes)}),
            (dummy_count(args, max(passes)) + blades) * sum(passes),
            rf_layout=RfLayout.from_sequence(
                main, copies=max(sizes), period=max(passes)
            ),
            sequence=main,
        )

    def generate(self, system, protocol):
        args = protocol.arguments
        return se_epi_propeller2d(system, **args)


def _passes(
    n_slices: int, tr: float | None, shot: float, raster: float
) -> tuple[list[int], list[float]]:
    """Return the slices of each pass, and the duration of one repetition of each.

    Slices one ``tr`` cannot hold are dealt round-robin into passes, and each
    slice of a pass closes with the wait, on the block raster, that makes its
    shot of ``shot`` seconds ``tr`` over the slices of the pass.

    Raises
    ------
    ValueError
        If ``tr`` is shorter than one shot.
    """
    if tr is not None and tr < shot - 1e-9:
        raise ValueError(
            f"TR {tr * 1e3:.1f} ms is shorter than one blade takes "
            f"({shot * 1e3:.1f} ms)"
        )
    per_pass = n_slices if tr is None else max(1, int(tr / shot))
    count = -(-n_slices // per_pass)
    sizes = [len(range(start, n_slices, count)) for start in range(count)]
    waits = [
        0.0 if tr is None else max(pp.round_to_raster(tr / size - shot, raster), 0.0)
        for size in sizes
    ]
    return sizes, [
        size * (shot + wait) for size, wait in zip(sizes, waits, strict=True)
    ]
