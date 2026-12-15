"""pypulseqpp's 3D balanced SSFP bound to the scanner UI, its partitions counted by the number of slices."""

import pypulseqpp as pp
from pulserver.design import (
    AveragesParam,
    ChoiceParam,
    Description,
    Evaluation,
    FloatParam,
    GradLayout,
    GradRepetition,
    IntParam,
    RfLayout,
    SequencePlugin,
    StatedParam,
    TimeParam,
)
from pulserver.protocol import Excitation, ImagingMode, TRPreset, UIParam
from pulserver.tools import (
    achieved_values,
    design_clear_of_forbidden_bands,
    edge_arguments,
)

from pulserver_contrib.apps.bssfp3d import bssfp3d


class Bssfp3D(SequencePlugin):
    app = bssfp3d
    protocol = {
        UIParam.IMAGING_MODE: StatedParam(ImagingMode.THREE_D),
        UIParam.EXCITATION: ChoiceParam(
            "excitation", Excitation, default=Excitation.SLAB
        ),
        UIParam.FLIP: FloatParam(
            "flip_angle_deg", unit="deg", range_min=1.0, range_max=90.0
        ),
        UIParam.TR: TimeParam(
            "tr", range_min=2000, range_max=20000, presets={TRPreset.MINIMUM: None}
        ),
        UIParam.BANDWIDTH: FloatParam(
            "readout_bandwidth_hz", unit="Hz", range_min=1e3, range_max=1e6
        ),
        UIParam.FOV: FloatParam(
            "fov_x", unit="mm", scale=1e-3, range_min=50.0, range_max=500.0
        ),
        UIParam.PHASE_FOV: FloatParam(
            "fov_y", unit="mm", scale=1e-3, range_min=50.0, range_max=500.0
        ),
        UIParam.NX: IntParam("n_x", range_min=32, range_max=512, range_incr=2),
        UIParam.NY: IntParam("n_y", range_min=32, range_max=512, range_incr=2),
        UIParam.NSLICES: IntParam("n_z", range_min=4, range_max=256),
        UIParam.SLICE_THICKNESS: FloatParam(
            "slice_thickness",
            default=1.0,
            unit="mm",
            scale=1e-3,
            range_min=0.1,
            range_max=20.0,
            range_incr=0.1,
        ),
        UIParam.RY: IntParam("ry", range_min=1, range_max=4),
        UIParam.RZ: IntParam("rz", range_min=1, range_max=4),
        UIParam.user_name(12): Description("Phase cycles"),
        UIParam.user_value(12): IntParam("n_phase_cycles", range_min=1, range_max=4),
        UIParam.user_name(0): Description("Dummy scans, -1 until steady state"),
        UIParam.user_value(0): IntParam(
            "n_dummy", range_min=-1, range_max=4096, automatic=-1
        ),
        UIParam.user_name(2): Description("Partial Fourier y"),
        UIParam.user_value(2): FloatParam(
            "partial_fourier_y", range_min=0.75, range_max=1.0, range_incr=0.01
        ),
        UIParam.user_name(3): Description("Partial Fourier z"),
        UIParam.user_value(3): FloatParam(
            "partial_fourier_z", range_min=0.75, range_max=1.0, range_incr=0.01
        ),
        UIParam.user_name(4): Description("ACS lines y"),
        UIParam.user_value(4): IntParam("n_acs_y", range_min=0, range_max=128),
        UIParam.user_name(5): Description("ACS lines z"),
        UIParam.user_value(5): IntParam("n_acs_z", range_min=0, range_max=128),
        UIParam.user_name(6): Description("Readout oversampling"),
        UIParam.user_value(6): FloatParam(
            "readout_oversampling", range_min=1.0, range_max=4.0, range_incr=0.1
        ),
        UIParam.user_name(9): Description("CAIPI shift"),
        UIParam.user_value(9): IntParam("caipi_shift", range_min=0, range_max=3),
        UIParam.NEX: AveragesParam(),
    }

    def evaluate(self, system, protocol):
        # Each phase cycle is a catalyst, which plays the half flip, and one
        # repetition per view of the ky-kz ellipse. The design of the centre
        # and edge views plays one catalyst and a repetition for each, whose
        # phase encodes are the largest of the scan.
        args = protocol.arguments
        args["fov_z"] = args["n_z"] * args.pop("slice_thickness")
        one = {"n_phase_cycles": 1} | edge_arguments(args, "y", "z")
        catalyst, views = design_clear_of_forbidden_bands(bssfp3d, system, args | one)
        total = views.duration()[0]
        repetition = total / max(1, round(total / views.definitions["TR"][0]))
        calibrating, imaging = pp.count_cartesian_plane_sampling(
            (args["n_y"], args["n_z"]),
            (args["ry"], args["rz"]),
            (args["n_acs_y"], args["n_acs_z"]),
            caipi_shift=args["caipi_shift"],
            partial_fourier=(args["partial_fourier_y"], args["partial_fourier_z"]),
            elliptical=True,
        )
        cycle = catalyst.duration()[0] + (calibrating + imaging) * repetition
        values = achieved_values(self, views)
        heaviest = GradRepetition.from_sequence(views, "main", values[UIParam.TR])
        return Evaluation(
            protocol.replace(values),
            args["n_phase_cycles"] * cycle,
            rf_layout=RfLayout.from_sequence(views),
            grad_layout=GradLayout.from_repetitions([heaviest]),
            sequence=views,
        )

    def generate(self, system, protocol):
        args = protocol.arguments
        args["fov_z"] = args["n_z"] * args.pop("slice_thickness")
        return design_clear_of_forbidden_bands(bssfp3d, system, args)
