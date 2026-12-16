"""The evaluation of the triggered, segmented 3D balanced SSFP of the MRA plugins."""

from __future__ import annotations

import math
from collections.abc import Callable
from typing import Any

import numpy as np
import pypulseqpp as pp
from pulserver.design import Evaluation, RfLayout

from ._evaluation import designed_values


def segmented_evaluation(
    plugin: Any,
    system: Any,
    protocol: Any,
    app: Callable[..., Any],
    args: dict[str, Any],
) -> Evaluation:
    """Evaluate a segmented scan from the design of one segment of its centre and edge views.

    The scan deals its views into segments of equal size, one per trigger,
    the largest the length of the designed segment and the views it leaves
    out, one repetition each; its duration is the number of segments times
    the nominal trigger period. The RF of one period is that of the largest
    segment: the designed segment's preparations, ramp and views, and one
    excitation more per view left out.

    ``args`` are the arguments ``generate()`` designs ``protocol`` with by
    ``app(system, **args)``.

    Raises
    ------
    ValueError
        If a segment is longer than the trigger period.
    """
    one = dict(args)
    one["ry"] = max(1, args["n_y"] // 2)
    one["n_acs_y"] = 0
    one["partial_fourier_y"] = 1.0
    one["rz"] = max(1, args["n_z"] // 2)
    one["n_acs_z"] = 0
    one["partial_fourier_z"] = 1.0
    one["caipi_shift"] = 0
    one["views_per_segment"] = 1 << 20
    [designed] = app(system, **one)
    tr = designed.definitions["TR"][0]
    period = designed.definitions["TriggerPeriod"][0]
    adc = designed.evaluate_labels(evolution="adc")
    navigators = np.atleast_1d(adc.get("NAV", 0))
    lines = np.atleast_1d(adc["LIN"])
    views = int(lines.size - np.count_nonzero(np.broadcast_to(navigators, lines.shape)))
    calibrating, imaging = pp.count_cartesian_plane_sampling(
        (args["n_y"], args["n_z"]),
        (args["ry"], args["rz"]),
        (args["n_acs_y"], args["n_acs_z"]),
        caipi_shift=args["caipi_shift"],
        partial_fourier=(args["partial_fourier_y"], args["partial_fourier_z"]),
        elliptical=True,
    )
    total = calibrating + imaging
    segments = math.ceil(total / int(args["views_per_segment"]))
    # The views are dealt into segments of equal size, the first the largest.
    per_segment = math.ceil(total / segments)
    left_out = max(per_segment - views, 0)
    segment = designed.definitions["SegmentDuration"][0] + left_out * tr
    if segment > period + 1e-9:
        raise ValueError(
            f"a segment of {per_segment} views takes {segment * 1e3:.0f} ms, longer "
            f"than the {period * 1e3:.0f} ms trigger period"
        )
    return Evaluation(
        protocol.replace(designed_values(plugin, designed)),
        segments * period,
        rf_layout=_segment_layout(designed, left_out, period),
        sequence=designed,
    )


def _segment_layout(designed: pp.Sequence, left_out: int, period: float) -> RfLayout:
    """Return the RF of one trigger period: the designed segment's and ``left_out`` excitations at the nominal flip.

    The definitions are numbered by first play with the saturation pulses
    last, so a fat saturation removed leaves the numbers of the others as the
    listing, made with it placed, states them.
    """
    instances = designed.rf_instances()
    definitions = instances.definitions
    order = sorted(
        range(len(definitions)), key=lambda d: (definitions[d].use == "saturation", d)
    )
    number = np.argsort(order)
    excitation = int(number[instances.definition[-1]])
    nominal = float(instances.amplitude[-1])
    instances = pp.RfInstances(
        tuple(definitions[d] for d in order),
        np.concatenate([number[instances.definition], np.full(left_out, excitation)]),
        np.concatenate([instances.amplitude, np.full(left_out, nominal)]),
    )
    return RfLayout(instances, period)
