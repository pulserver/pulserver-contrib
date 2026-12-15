"""pypulseqpp's 3D zero echo time bound to the scanner UI."""

import math

import numpy as np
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
    declare_option,
)
from pulserver.protocol import ImagingMode, TRPreset, UIParam
from pulserver.tools import achieved_values
from pypulseqpp import sequences

from pulserver_contrib.apps.zte3d import (
    HARD_PULSE_DURATION,
    MAX_GRAD,
    MAX_SLEW,
    zte3d,
)

#: Order of the spokes over the sphere, ``"spiral"``, ``"meridian"`` or ``"quiet"``.
SCHEME = declare_option(
    "scheme",
    "quiet",
    choices=("spiral", "meridian", "quiet"),
    user=43,
    label="Spoke order",
)

#: Order of the shells, ``"sequential"``, ``"golden"`` or ``"raga"``: under golden ratio
#: order every run of consecutive shells covers the sphere evenly, for a
#: sliding-window reconstruction, and ``r`` keeps the first shells. ``"raga"``
#: plays the same order on the nearest generalized Fibonacci number of shells,
#: where it also stays golden from one repetition of the set into the next.
ORDERING = declare_option(
    "ordering",
    "sequential",
    choices=("sequential", "golden", "raga"),
    user=39,
    label="View order",
)


class Zte3D(SequencePlugin):
    app = zte3d
    protocol = {
        UIParam.IMAGING_MODE: StatedParam(ImagingMode.THREE_D),
        UIParam.FLIP: FloatParam(
            "flip_angle_deg", unit="deg", range_min=0.5, range_max=30.0
        ),
        UIParam.TR: TimeParam(
            "tr", range_min=100, range_max=20_000, presets={TRPreset.MINIMUM: None}
        ),
        UIParam.BANDWIDTH: FloatParam(
            "readout_bandwidth_hz", unit="Hz", range_min=1e4, range_max=1e6
        ),
        UIParam.FOV: FloatParam(
            "fov", unit="mm", scale=1e-3, range_min=50.0, range_max=500.0
        ),
        UIParam.NX: IntParam("n", range_min=32, range_max=512, range_incr=2),
        UIParam.RY: IntParam("r", range_min=1, range_max=8),
        UIParam.user_name(0): Description("Dummy scans, -1 until steady state"),
        UIParam.user_value(0): IntParam(
            "n_dummy", range_min=-1, range_max=4096, automatic=-1
        ),
        UIParam.user_name(6): Description("Readout oversampling"),
        UIParam.user_value(6): FloatParam(
            "readout_oversampling", range_min=1.0, range_max=4.0, range_incr=0.1
        ),
        UIParam.NEX: AveragesParam(),
    }

    def evaluate(self, system, protocol):
        # A TR is one view: a pulse on the held gradient, then the readout,
        # which turns the gradient onto the next view. Every turn is allotted
        # the time of the widest, so the two views that bound the widest turn
        # are designed, with the TR of the scan, and a shell lasts that design
        # and one TR for each view after its second.
        args = protocol.arguments
        args["scheme"] = SCHEME
        args["ordering"] = ORDERING
        n_shots = max(1, math.ceil(math.pi * (args["n"] - 1)))
        if args["ordering"] == "raga":
            n_shots = pp.calc_raga_size(n_shots, tiny_index=1)
        n_views = max(3, -(-math.ceil(math.pi * args["n"] ** 2) // n_shots))
        directions, _ = pp.calc_projection_shell(
            n_views, n_shots, scheme=args["scheme"]
        )
        widest = int(np.argmax(np.linalg.norm(np.diff(directions, axis=0), axis=1)))
        system = pp.cap_system(system, max_grad=MAX_GRAD, max_slew=MAX_SLEW)
        pulse = sequences.NonSelectiveExcitation(
            system, args["flip_angle_deg"], duration_s=HARD_PULSE_DURATION
        )
        turn = sequences.ZteReadout(
            system,
            pulse.rf,
            fov=args["fov"],
            matrix=args["n"],
            directions=directions[widest : widest + 2],
            oversampling=args["readout_oversampling"],
            readout_bandwidth_hz=args["readout_bandwidth_hz"],
            tr=args["tr"],
        )
        main = turn.seq
        main.set_definition(key="TR", value=turn.tr)
        shell = main.duration()[0] + (n_views - 2) * turn.tr
        repetitions = sequences.steady_state_dummies(turn.tr, args["flip_angle_deg"])
        n_dummy = -(-repetitions // n_views)
        shells = n_dummy + len(range(0, n_shots, args["r"]))
        return Evaluation(
            protocol.replace(achieved_values(self, main)),
            shells * shell,
            rf_layout=RfLayout.from_sequence(main),
            sequence=main,
        )

    def generate(self, system, protocol):
        args = protocol.arguments
        args["scheme"] = SCHEME
        args["ordering"] = ORDERING
        return zte3d(system, **args)
