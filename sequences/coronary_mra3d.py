"""Whole-heart coronary MRA: pypulseqpp's 3D balanced SSFP in ECG-triggered segments with a T2 preparation, fat saturation and an image navigator."""

from pulserver.design import (
    Checkbox,
    Dropdown,
    DropdownFloat,
    SequencePlugin,
    TypeInFloat,
    TypeInInt,
    set_recon_parameters,
)
from pulserver.protocol import (
    Excitation,
    ImagingMode,
    TriggerType,
    TRPreset,
    UIParam,
    UserKey,
)

from pulserver_contrib._segmented import segmented_evaluation
from pulserver_contrib.apps.bssfp3d import bssfp3d


class CoronaryMra3D(SequencePlugin):
    protocol = {
        UIParam.IMAGING_MODE: ImagingMode.THREE_D,
        UIParam.TRIGGER_TYPE: TriggerType.ECG,
        UIParam.EXCITATION: Dropdown("excitation", Excitation, default=Excitation.SLAB),
        UIParam.FLIP: TypeInFloat(
            "flip_angle_deg", unit="deg", range_min=1.0, range_max=110.0, default=70.0
        ),
        UIParam.TR: DropdownFloat(
            "tr",
            default=TRPreset.MINIMUM,
            unit="ms",
            scale=1e-3,
            range_min=2.0,
            range_max=20.0,
            presets={TRPreset.MINIMUM: None},
        ),
        UIParam.BANDWIDTH: TypeInFloat(
            "readout_bandwidth_hz",
            unit="Hz",
            range_min=1e3,
            range_max=1e6,
            default=250000.0,
        ),
        UIParam.FOV: TypeInFloat(
            "fov_x",
            unit="mm",
            scale=1e-3,
            range_min=50.0,
            range_max=500.0,
            default=300.0,
        ),
        UIParam.PHASE_FOV: TypeInFloat(
            "fov_y",
            unit="mm",
            scale=1e-3,
            range_min=50.0,
            range_max=500.0,
            default=300.0,
        ),
        UIParam.NX: TypeInInt(
            "n_x", range_min=32, range_max=512, range_incr=2, default=240
        ),
        UIParam.NY: TypeInInt(
            "n_y", range_min=32, range_max=512, range_incr=2, default=240
        ),
        UIParam.NSLICES: TypeInInt("n_z", range_min=4, range_max=256, default=60),
        UIParam.SLICE_THICKNESS: TypeInFloat(
            "slice_thickness",
            unit="mm",
            scale=1e-3,
            range_min=0.1,
            range_max=20.0,
            range_incr=0.1,
            default=1.5,
        ),
        UIParam.RY: TypeInInt("ry", range_min=1, range_max=4, default=2),
        UIParam.RZ: TypeInInt("rz", default=1, range_min=1, range_max=4),
        UIParam.FAT_SAT: Checkbox("fat_saturation", default=True),
        UIParam.TRIGGER_DELAY: TypeInFloat(
            "trigger_delay",
            unit="ms",
            scale=1e-3,
            range_min=0.0,
            range_max=2000.0,
            default=600.0,
        ),
        UIParam.HEART_RATE: TypeInInt(
            "heart_rate_bpm", unit="bpm", range_min=30, range_max=200, default=60
        ),
        UIParam.PREP_TIME: TypeInFloat(
            "t2_prep_te",
            unit="ms",
            scale=1e-3,
            range_min=0.0,
            range_max=100.0,
            default=50.0,
        ),
        UserKey.USER12: TypeInInt(
            "views_per_segment",
            range_min=4,
            range_max=256,
            default=30,
            description="Views per heartbeat",
        ),
        UserKey.USER0: TypeInInt(
            "n_dummy",
            default=-1,
            range_min=-1,
            range_max=4096,
            automatic=-1,
            description="Dummy scans, -1 until steady state",
        ),
        UserKey.USER2: TypeInFloat(
            "partial_fourier_y",
            default=1.0,
            range_min=0.75,
            range_max=1.0,
            range_incr=0.01,
            description="Partial Fourier y",
        ),
        UserKey.USER3: TypeInFloat(
            "partial_fourier_z",
            default=1.0,
            range_min=0.75,
            range_max=1.0,
            range_incr=0.01,
            description="Partial Fourier z",
        ),
        UserKey.USER4: TypeInInt(
            "n_acs_y", default=24, range_min=0, range_max=128, description="ACS lines y"
        ),
        UserKey.USER5: TypeInInt(
            "n_acs_z", default=16, range_min=0, range_max=128, description="ACS lines z"
        ),
        UserKey.USER6: TypeInFloat(
            "readout_oversampling",
            default=2.0,
            range_min=1.0,
            range_max=4.0,
            range_incr=0.1,
            description="Readout oversampling",
        ),
        UserKey.USER9: TypeInInt(
            "caipi_shift",
            default=0,
            range_min=0,
            range_max=3,
            description="CAIPI shift",
        ),
        # An image navigator read during each segment's catalyst ramp: the
        # reconstruction corrects each segment's respiratory displacement from
        # it.
        UserKey.USER36: TypeInInt(
            "navigator",
            range_min=0,
            range_max=1,
            default=1,
            reload=True,
            description="Navigator: 0 off, 1 on",
        ),
        UIParam.NEX: TypeInInt(range_min=1, range_max=16),
    }

    def generate(self, system, protocol):
        args = protocol.arguments
        args["fov_z"] = args["n_z"] * args.pop("slice_thickness")
        args["trigger_period"] = 60.0 / args.pop("heart_rate_bpm")
        args["gating"] = "prospective"
        args["trigger_channel"] = "physio2"
        args["n_phase_cycles"] = 1
        args["navigator"] = bool(self.options["navigator"])
        [seq] = bssfp3d(system, **args)
        set_recon_parameters(
            seq, Gating="prospective", Navigator=self.options["navigator"]
        )
        return seq

    def evaluate(self, system, protocol):
        args = protocol.arguments
        args["fov_z"] = args["n_z"] * args.pop("slice_thickness")
        args["trigger_period"] = 60.0 / args.pop("heart_rate_bpm")
        args["gating"] = "prospective"
        args["trigger_channel"] = "physio2"
        args["n_phase_cycles"] = 1
        args["navigator"] = bool(self.options["navigator"])
        return segmented_evaluation(self, system, protocol, bssfp3d, args)
