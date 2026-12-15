"""pypulseqpp's 2D PROPELLER spin echo with EPI blades bound to the scanner UI."""

import math

import pypulseqpp as pp
from pulserver.design import (
    DropdownFloat,
    Evaluation,
    RfLayout,
    SequencePlugin,
    TypeInFloat,
    TypeInInt,
)
from pulserver.protocol import ImagingMode, TEPreset, TRPreset, UIParam, UserKey
from pulserver.tools import dummy_count, readout_bandwidth

from pulserver_contrib.apps.se_epi_propeller2d import (
    se_epi_propeller2d,
)


class SeEpiPropeller2D(SequencePlugin):
    protocol = {
        UIParam.IMAGING_MODE: ImagingMode.TWO_D,
        UIParam.TE: DropdownFloat(
            "te",
            unit="ms",
            scale=1e-3,
            range_min=1.0,
            range_max=200.0,
            presets={TEPreset.MINIMUM: None},
            default=TEPreset.MINIMUM,
        ),
        UIParam.TR: DropdownFloat(
            "tr",
            default=2000.0,
            unit="ms",
            scale=1e-3,
            range_min=10.0,
            range_max=10000.0,
            presets={TRPreset.MINIMUM: None},
        ),
        UIParam.BANDWIDTH: TypeInFloat(
            "readout_bandwidth_hz",
            default=250000.0,
            unit="Hz",
            range_min=1e3,
            range_max=2e6,
        ),
        UIParam.FOV: TypeInFloat(
            "fov", default=220.0, unit="mm", scale=1e-3, range_min=50.0, range_max=500.0
        ),
        UIParam.NX: TypeInInt(
            "n_x", default=128, range_min=32, range_max=512, range_incr=2
        ),
        UIParam.ETL: TypeInInt("blade_width", default=16, range_min=2, range_max=64),
        UIParam.NSLICES: TypeInInt("n_slices", default=1, range_min=1, range_max=64),
        UIParam.SLICE_SPACING: TypeInFloat(
            "slice_gap",
            default=0.0,
            unit="mm",
            scale=1e-3,
            range_min=0.0,
            range_max=100.0,
            range_incr=0.1,
        ),
        UIParam.SLICE_THICKNESS: TypeInFloat(
            "slice_thickness",
            default=5.0,
            unit="mm",
            scale=1e-3,
            range_min=0.1,
            range_max=20.0,
            range_incr=0.1,
        ),
        UserKey.USER0: TypeInInt(
            "n_dummy",
            default=-1,
            range_min=-1,
            range_max=4096,
            automatic=-1,
            description="Dummy scans, -1 until steady state",
        ),
        UIParam.NEX: TypeInInt(range_min=1, range_max=16),
    }

    def evaluate(self, system, protocol):
        # One TR of the scan is a shot: an excitation, a refocusing pulse and
        # a blade, for each slice of a pass. The design of one slice and one
        # blade at the shortest TR is that shot, and the scan plays each pass
        # once per blade, the dummy blades included.
        args = protocol.arguments
        one = dict(args)
        one["n_slices"] = 1
        one["tr"] = None
        one["n_blades"] = 1
        one["n_dummy"] = 0
        main = se_epi_propeller2d(system, **one)
        shot = main.definitions["TR"][0]
        sizes, passes = _passes(
            args["n_slices"], args["tr"], shot, system.block_duration_raster
        )
        blades = max(1, math.ceil(math.pi * args["n_x"] / (2 * args["blade_width"])))
        values = {
            UIParam.TE: main.definitions["TE"][0],
            UIParam.TR: max(passes),
            UIParam.BANDWIDTH: readout_bandwidth(main),
        }
        return Evaluation(
            protocol.replace(values),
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
