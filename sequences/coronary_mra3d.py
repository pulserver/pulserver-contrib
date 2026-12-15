"""Whole-heart coronary MRA: pypulseqpp's 3D balanced SSFP in ECG-triggered segments with a T2 preparation, fat saturation and an image navigator."""

from pulserver.design import (
    AveragesParam,
    BoolParam,
    ChoiceParam,
    Description,
    FloatParam,
    IntParam,
    SequencePlugin,
    StatedParam,
    TimeParam,
    option,
    recon_parameters,
)
from pulserver.protocol import Excitation, ImagingMode, TriggerType, TRPreset, UIParam
from pulserver.tools._user import OPTIONS, OWN

from pulserver_contrib._segmented import segmented_evaluation
from pulserver_contrib.apps.bssfp3d import bssfp3d

#: An image navigator read during each segment's catalyst ramp: the
#: reconstruction corrects each segment's respiratory displacement from it.
NAVIGATOR = option("navigator", True, **OPTIONS["navigator"])


class CoronaryMra3D(SequencePlugin):
    app = bssfp3d
    protocol = {
        UIParam.IMAGING_MODE: StatedParam(ImagingMode.THREE_D),
        UIParam.TRIGGER_TYPE: StatedParam(TriggerType.ECG),
        UIParam.EXCITATION: ChoiceParam(
            "excitation", Excitation, default=Excitation.SLAB
        ),
        UIParam.FLIP: FloatParam(
            "flip_angle_deg", unit="deg", range_min=1.0, range_max=110.0, default=70.0
        ),
        UIParam.TR: TimeParam(
            "tr", range_min=2000, range_max=20000, presets={TRPreset.MINIMUM: None}
        ),
        UIParam.BANDWIDTH: FloatParam(
            "readout_bandwidth_hz",
            unit="Hz",
            range_min=1e3,
            range_max=1e6,
            default=250000.0,
        ),
        UIParam.FOV: FloatParam(
            "fov_x",
            unit="mm",
            scale=1e-3,
            range_min=50.0,
            range_max=500.0,
            default=300.0,
        ),
        UIParam.PHASE_FOV: FloatParam(
            "fov_y",
            unit="mm",
            scale=1e-3,
            range_min=50.0,
            range_max=500.0,
            default=300.0,
        ),
        UIParam.NX: IntParam(
            "n_x", range_min=32, range_max=512, range_incr=2, default=240
        ),
        UIParam.NY: IntParam(
            "n_y", range_min=32, range_max=512, range_incr=2, default=240
        ),
        UIParam.NSLICES: IntParam("n_z", range_min=4, range_max=256, default=60),
        UIParam.SLICE_THICKNESS: FloatParam(
            "slice_thickness",
            unit="mm",
            scale=1e-3,
            range_min=0.1,
            range_max=20.0,
            range_incr=0.1,
            default=1.5,
        ),
        UIParam.RY: IntParam("ry", range_min=1, range_max=4, default=2),
        UIParam.RZ: IntParam("rz", range_min=1, range_max=4),
        UIParam.FAT_SAT: BoolParam("fat_saturation", default=True),
        UIParam.TRIGGER_DELAY: FloatParam(
            "trigger_delay",
            unit="ms",
            scale=1e-3,
            range_min=0.0,
            range_max=2000.0,
            default=600.0,
        ),
        UIParam.HEART_RATE: IntParam(
            "heart_rate_bpm", unit="bpm", range_min=30, range_max=200, default=60
        ),
        UIParam.PREP_TIME: TimeParam(
            "t2_prep_te", range_min=0, range_max=100_000, default=50_000
        ),
        UIParam.user_name(OWN): Description("Views per heartbeat"),
        UIParam.user_value(OWN): IntParam(
            "views_per_segment", range_min=4, range_max=256, default=30
        ),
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

    def generate(self, system, protocol):
        args = protocol.arguments
        args["fov_z"] = args["n_z"] * args.pop("slice_thickness")
        args["trigger_period"] = 60.0 / args.pop("heart_rate_bpm")
        args["gating"] = "prospective"
        args["trigger_channel"] = "physio2"
        args["n_phase_cycles"] = 1
        args["navigator"] = NAVIGATOR
        [seq] = bssfp3d(system, **args)
        recon_parameters(seq, Gating="prospective", Navigator=int(NAVIGATOR))
        return seq

    def evaluate(self, system, protocol):
        args = protocol.arguments
        args["fov_z"] = args["n_z"] * args.pop("slice_thickness")
        args["trigger_period"] = 60.0 / args.pop("heart_rate_bpm")
        args["gating"] = "prospective"
        args["trigger_channel"] = "physio2"
        args["n_phase_cycles"] = 1
        args["navigator"] = NAVIGATOR
        return segmented_evaluation(self, system, protocol, bssfp3d, args)
