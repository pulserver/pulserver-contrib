"""Non-contrast inflow MRA: pypulseqpp's 3D balanced SSFP in respiratory-triggered segments, each after a slab-selective inversion and fat saturation."""

import math

import numpy as np
from pulserver.design import (
    Choice,
    Flag,
    Float,
    Int,
    SequencePlugin,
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

#: Breathing rate the respiratory trigger is timed to (breaths per minute).
RESPIRATORY_RATE_BPM = 15.0
#: Longitudinal relaxation time of blood (s) at the fields (T) it is tabulated
#: at, interpolated linearly in between and held beyond.
BLOOD_T1_S = {1.5: 1.55, 3.0: 1.932, 7.0: 2.587}


def venous_null_inversion_time(field_t: float) -> float:
    """Return the inversion time (s) that nulls blood inverted from equilibrium at ``field_t`` tesla, ``ln 2`` times its T1."""
    fields = sorted(BLOOD_T1_S)
    t1 = float(np.interp(field_t, fields, [BLOOD_T1_S[f] for f in fields]))
    return math.log(2.0) * t1


class InflowMra3D(SequencePlugin):
    protocol = {
        UIParam.IMAGING_MODE: ImagingMode.THREE_D,
        UIParam.TRIGGER_TYPE: TriggerType.RESPIRATORY,
        UIParam.EXCITATION: Choice("excitation", Excitation, default=Excitation.SLAB),
        UIParam.FLIP: Float(
            "flip_angle_deg", unit="deg", range_min=1.0, range_max=110.0, default=90.0
        ),
        UIParam.TR: Float(
            "tr",
            default=TRPreset.MINIMUM,
            unit="ms",
            scale=1e-3,
            range_min=2.0,
            range_max=20.0,
            presets={TRPreset.MINIMUM: None},
        ),
        UIParam.BANDWIDTH: Float(
            "readout_bandwidth_hz",
            unit="Hz",
            range_min=1e3,
            range_max=1e6,
            default=250000.0,
        ),
        UIParam.FOV: Float(
            "fov_x",
            unit="mm",
            scale=1e-3,
            range_min=50.0,
            range_max=500.0,
            default=360.0,
        ),
        UIParam.PHASE_FOV: Float(
            "fov_y",
            unit="mm",
            scale=1e-3,
            range_min=50.0,
            range_max=500.0,
            default=360.0,
        ),
        UIParam.NX: Int("n_x", range_min=32, range_max=512, range_incr=2, default=240),
        UIParam.NY: Int("n_y", range_min=32, range_max=512, range_incr=2, default=240),
        UIParam.NSLICES: Int("n_z", range_min=4, range_max=256, default=64),
        UIParam.SLICE_THICKNESS: Float(
            "slice_thickness",
            unit="mm",
            scale=1e-3,
            range_min=0.1,
            range_max=20.0,
            range_incr=0.1,
            default=1.5,
        ),
        UIParam.RY: Int("ry", range_min=1, range_max=4, default=2),
        UIParam.RZ: Int("rz", default=1, range_min=1, range_max=4),
        UIParam.FAT_SAT: Flag("fat_saturation", default=True),
        UIParam.TRIGGER_DELAY: Float(
            "trigger_delay",
            default=0.0,
            unit="ms",
            scale=1e-3,
            range_min=0.0,
            range_max=2000.0,
        ),
        UIParam.PREP_TIME: Float(
            "inversion_time",
            unit="ms",
            scale=1e-3,
            range_min=100.0,
            range_max=3000.0,
            default=1200.0,
        ),
        UserKey.USER12: Int(
            "views_per_segment",
            range_min=4,
            range_max=512,
            default=80,
            description="Views per breath",
        ),
        UserKey.USER13: Float(
            "inversion_thickness",
            unit="mm",
            scale=1e-3,
            range_min=0.0,
            range_max=500.0,
            default=150.0,
            description="Inversion slab, mm",
        ),
        UserKey.USER14: Float(
            "inversion_offset",
            unit="mm",
            scale=1e-3,
            range_min=-250.0,
            range_max=250.0,
            default=-50.0,
            description="Inversion slab offset along readout, mm",
        ),
        UserKey.USER15: Int(
            "null_venous_blood",
            range_min=0,
            range_max=1,
            default=1,
            description="TI nulls venous blood at B0: 0 off, 1 on",
        ),
        UserKey.USER0: Int(
            "n_dummy",
            default=-1,
            range_min=-1,
            range_max=4096,
            automatic=-1,
            description="Dummy scans, -1 until steady state",
        ),
        UserKey.USER2: Float(
            "partial_fourier_y",
            default=1.0,
            range_min=0.75,
            range_max=1.0,
            range_incr=0.01,
            description="Partial Fourier y",
        ),
        UserKey.USER3: Float(
            "partial_fourier_z",
            default=1.0,
            range_min=0.75,
            range_max=1.0,
            range_incr=0.01,
            description="Partial Fourier z",
        ),
        UserKey.USER4: Int(
            "n_acs_y", default=24, range_min=0, range_max=128, description="ACS lines y"
        ),
        UserKey.USER5: Int(
            "n_acs_z", default=16, range_min=0, range_max=128, description="ACS lines z"
        ),
        UserKey.USER6: Float(
            "readout_oversampling",
            default=2.0,
            range_min=1.0,
            range_max=4.0,
            range_incr=0.1,
            description="Readout oversampling",
        ),
        UserKey.USER9: Int(
            "caipi_shift",
            default=0,
            range_min=0,
            range_max=3,
            description="CAIPI shift",
        ),
        UIParam.NEX: Int(range_min=1, range_max=16),
    }

    def generate(self, system, protocol):
        args = protocol.arguments
        args["fov_z"] = args["n_z"] * args.pop("slice_thickness")
        if args.pop("null_venous_blood"):
            args["inversion_time"] = venous_null_inversion_time(system.B0)
        args["trigger_period"] = 60.0 / RESPIRATORY_RATE_BPM
        args["gating"] = "prospective"
        args["trigger_channel"] = "physio1"
        args["n_phase_cycles"] = 1
        args["navigator"] = False
        args["t2_prep_te"] = 0.0
        args["inversion_axis"] = "x"
        [seq] = bssfp3d(system, **args)
        set_recon_parameters(seq, Gating="prospective", Navigator=0)
        return seq

    def evaluate(self, system, protocol):
        args = protocol.arguments
        args["fov_z"] = args["n_z"] * args.pop("slice_thickness")
        if args.pop("null_venous_blood"):
            args["inversion_time"] = venous_null_inversion_time(system.B0)
        args["trigger_period"] = 60.0 / RESPIRATORY_RATE_BPM
        args["gating"] = "prospective"
        args["trigger_channel"] = "physio1"
        args["n_phase_cycles"] = 1
        args["navigator"] = False
        args["t2_prep_te"] = 0.0
        args["inversion_axis"] = "x"
        return segmented_evaluation(self, system, protocol, bssfp3d, args)
