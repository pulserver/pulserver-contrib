"""pypulseqpp's 3D balanced SSFP bound to the scanner UI, its partitions counted by the number of slices."""

import pypulseqpp as pp
from pulserver.design import (
    Dropdown,
    DropdownFloat,
    Evaluation,
    GradLayout,
    GradRepetition,
    RfLayout,
    SequencePlugin,
    TypeInFloat,
    TypeInInt,
)
from pulserver.protocol import Excitation, ImagingMode, TRPreset, UIParam, UserKey
from pulserver.tools import (
    design_clear_of_forbidden_bands,
    readout_bandwidth,
)

from pulserver_contrib.apps.bssfp3d import bssfp3d


class Bssfp3D(SequencePlugin):
    protocol = {
        UIParam.IMAGING_MODE: ImagingMode.THREE_D,
        UIParam.EXCITATION: Dropdown("excitation", Excitation, default=Excitation.SLAB),
        UIParam.FLIP: TypeInFloat(
            "flip_angle_deg", default=45.0, unit="deg", range_min=1.0, range_max=90.0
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
            default=125000.0,
            unit="Hz",
            range_min=1e3,
            range_max=1e6,
        ),
        UIParam.FOV: TypeInFloat(
            "fov_x",
            default=220.0,
            unit="mm",
            scale=1e-3,
            range_min=50.0,
            range_max=500.0,
        ),
        UIParam.PHASE_FOV: TypeInFloat(
            "fov_y",
            default=220.0,
            unit="mm",
            scale=1e-3,
            range_min=50.0,
            range_max=500.0,
        ),
        UIParam.NX: TypeInInt(
            "n_x", default=256, range_min=32, range_max=512, range_incr=2
        ),
        UIParam.NY: TypeInInt(
            "n_y", default=256, range_min=32, range_max=512, range_incr=2
        ),
        UIParam.NSLICES: TypeInInt("n_z", default=128, range_min=4, range_max=256),
        UIParam.SLICE_THICKNESS: TypeInFloat(
            "slice_thickness",
            default=1.0,
            unit="mm",
            scale=1e-3,
            range_min=0.1,
            range_max=20.0,
            range_incr=0.1,
        ),
        UIParam.RY: TypeInInt("ry", default=1, range_min=1, range_max=4),
        UIParam.RZ: TypeInInt("rz", default=1, range_min=1, range_max=4),
        UserKey.USER12: TypeInInt(
            "n_phase_cycles",
            default=1,
            range_min=1,
            range_max=4,
            description="Phase cycles",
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
        UIParam.NEX: TypeInInt(range_min=1, range_max=16),
    }

    def evaluate(self, system, protocol):
        # Each phase cycle is a catalyst, which plays the half flip, and one
        # repetition per view of the ky-kz ellipse. The design of the centre
        # and edge views plays one catalyst and a repetition for each, whose
        # phase encodes are the largest of the scan.
        args = protocol.arguments
        args["fov_z"] = args["n_z"] * args.pop("slice_thickness")
        one = dict(args)
        one["n_phase_cycles"] = 1
        # Worst case: the centre and edge views of both phase-encoding axes (the
        # largest phase encodes), without calibration views or partial Fourier.
        one["ry"] = max(1, args["n_y"] // 2)
        one["n_acs_y"] = 0
        one["partial_fourier_y"] = 1.0
        one["rz"] = max(1, args["n_z"] // 2)
        one["n_acs_z"] = 0
        one["partial_fourier_z"] = 1.0
        one["caipi_shift"] = 0
        catalyst, views = design_clear_of_forbidden_bands(bssfp3d, system, one)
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
        tr = views.definitions["TR"][0]
        values = {
            UIParam.TR: tr,
            UIParam.BANDWIDTH: readout_bandwidth(views),
            UIParam.SLICE_THICKNESS: views.definitions["FOV"][2]
            / views.definitions["Matrix"][2],
        }
        heaviest = GradRepetition.from_sequence(views, "main", tr)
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
