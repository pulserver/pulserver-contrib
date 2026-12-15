"""pypulseqpp's 3D zero echo time bound to the scanner UI."""

import math

import numpy as np
import pypulseqpp as pp
from pulserver.design import (
    DropdownFloat,
    Evaluation,
    RfLayout,
    SequencePlugin,
    TypeInFloat,
    TypeInInt,
)
from pulserver.protocol import ImagingMode, TRPreset, UIParam, UserKey
from pulserver.tools import readout_bandwidth
from pypulseqpp import sequences

from pulserver_contrib.apps.zte3d import (
    HARD_PULSE_DURATION,
    MAX_GRAD,
    MAX_SLEW,
    zte3d,
)

#: Order of the spokes over the sphere, by the value of the ``scheme`` option.
SCHEMES = ("spiral", "meridian", "quiet")

#: Order of the shells, by the value of the ``ordering`` option: under golden
#: ratio order every run of consecutive shells covers the sphere evenly, for a
#: sliding-window reconstruction, and ``r`` keeps the first shells. ``"raga"``
#: plays the same order on the nearest generalized Fibonacci number of shells,
#: where it also stays golden from one repetition of the set into the next.
ORDERINGS = ("sequential", "golden", "raga")


class Zte3D(SequencePlugin):
    protocol = {
        UIParam.IMAGING_MODE: ImagingMode.THREE_D,
        UIParam.FLIP: TypeInFloat(
            "flip_angle_deg", default=2.5, unit="deg", range_min=0.5, range_max=30.0
        ),
        UIParam.TR: DropdownFloat(
            "tr",
            default=TRPreset.MINIMUM,
            unit="ms",
            scale=1e-3,
            range_min=0.1,
            range_max=20.0,
            presets={TRPreset.MINIMUM: None},
        ),
        UIParam.BANDWIDTH: TypeInFloat(
            "readout_bandwidth_hz",
            default=100000.0,
            unit="Hz",
            range_min=1e4,
            range_max=1e6,
        ),
        UIParam.FOV: TypeInFloat(
            "fov", default=220.0, unit="mm", scale=1e-3, range_min=50.0, range_max=500.0
        ),
        UIParam.NX: TypeInInt(
            "n", default=128, range_min=32, range_max=512, range_incr=2
        ),
        UIParam.RY: TypeInInt("r", default=1, range_min=1, range_max=8),
        UserKey.USER0: TypeInInt(
            "n_dummy",
            default=-1,
            range_min=-1,
            range_max=4096,
            automatic=-1,
            description="Dummy scans, -1 until steady state",
        ),
        UserKey.USER6: TypeInFloat(
            "readout_oversampling",
            default=2.0,
            range_min=1.0,
            range_max=4.0,
            range_incr=0.1,
            description="Readout oversampling",
        ),
        UserKey.USER43: TypeInInt(
            "scheme",
            range_min=0,
            range_max=len(SCHEMES) - 1,
            default=SCHEMES.index("quiet"),
            reload=True,
            description="Spoke order: 0 spiral, 1 meridian, 2 quiet",
        ),
        UserKey.USER39: TypeInInt(
            "ordering",
            range_min=0,
            range_max=len(ORDERINGS) - 1,
            default=0,
            reload=True,
            description="View order: 0 sequential, 1 golden, 2 raga",
        ),
        UIParam.NEX: TypeInInt(range_min=1, range_max=16),
    }

    def evaluate(self, system, protocol):
        # A TR is one view: a pulse on the held gradient, then the readout,
        # which turns the gradient onto the next view. Every turn is allotted
        # the time of the widest, so the two views that bound the widest turn
        # are designed, with the TR of the scan, and a shell lasts that design
        # and one TR for each view after its second.
        args = protocol.arguments
        args["scheme"] = SCHEMES[self.options["scheme"]]
        args["ordering"] = ORDERINGS[self.options["ordering"]]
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
        values = {
            UIParam.TR: main.definitions["TR"][0],
            UIParam.BANDWIDTH: readout_bandwidth(main),
        }
        return Evaluation(
            protocol.replace(values),
            shells * shell,
            rf_layout=RfLayout.from_sequence(main),
            sequence=main,
        )

    def generate(self, system, protocol):
        args = protocol.arguments
        args["scheme"] = SCHEMES[self.options["scheme"]]
        args["ordering"] = ORDERINGS[self.options["ordering"]]
        return zte3d(system, **args)
