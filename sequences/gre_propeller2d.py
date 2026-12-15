"""pypulseqpp's 2D PROPELLER gradient echo bound to the scanner UI."""

from pulserver.design import DropdownFloat, SequencePlugin, TypeInFloat, TypeInInt
from pulserver.protocol import ImagingMode, TEPreset, TRPreset, UIParam, UserKey

from pulserver_contrib._evaluation import evaluation, propeller_2d
from pulserver_contrib.apps.gre_propeller2d import gre_propeller2d


class GrePropeller2D(SequencePlugin):
    app = gre_propeller2d
    protocol = {
        UIParam.IMAGING_MODE: ImagingMode.TWO_D,
        UIParam.FLIP: TypeInFloat(
            "flip_angle_deg", unit="deg", range_min=1.0, range_max=90.0
        ),
        UIParam.TE: DropdownFloat(
            "te",
            unit="ms",
            scale=1e-3,
            range_min=1.0,
            range_max=80.0,
            presets={TEPreset.MINIMUM: None},
        ),
        UIParam.TR: DropdownFloat(
            "tr",
            unit="ms",
            scale=1e-3,
            range_min=2.0,
            range_max=5000.0,
            presets={TRPreset.MINIMUM: None},
        ),
        UIParam.BANDWIDTH: TypeInFloat(
            "readout_bandwidth_hz", unit="Hz", range_min=1e3, range_max=1e6
        ),
        UIParam.FOV: TypeInFloat(
            "fov", unit="mm", scale=1e-3, range_min=50.0, range_max=500.0
        ),
        UIParam.NX: TypeInInt("n", range_min=32, range_max=512, range_incr=2),
        UIParam.NSLICES: TypeInInt("n_slices", range_min=1, range_max=64),
        UIParam.SLICE_SPACING: TypeInFloat(
            "slice_spacing",
            unit="mm",
            scale=1e-3,
            range_min=0.0,
            range_max=100.0,
            range_incr=0.1,
        ),
        UIParam.ETL: TypeInInt("blade_width", range_min=4, range_max=128, range_incr=2),
        UIParam.SLICE_THICKNESS: TypeInFloat(
            "slice_thickness", unit="mm", scale=1e-3, range_min=1.0, range_max=20.0
        ),
        UIParam.RY: TypeInInt("ry", range_min=1, range_max=4),
        UserKey.USER0: TypeInInt(
            "n_dummy",
            range_min=-1,
            range_max=4096,
            automatic=-1,
            description="Dummy scans, -1 until steady state",
        ),
        UIParam.NEX: TypeInInt(range_min=1, range_max=16),
    }

    def evaluate(self, system, protocol):
        args = protocol.arguments
        return evaluation(self, system, protocol, gre_propeller2d, args, propeller_2d)

    def generate(self, system, protocol):
        args = protocol.arguments
        return gre_propeller2d(system, **args)
