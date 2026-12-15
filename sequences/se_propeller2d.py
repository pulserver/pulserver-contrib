"""pypulseqpp's 2D PROPELLER spin echo bound to the scanner UI."""

from pulserver.design import DropdownFloat, SequencePlugin, TypeInFloat, TypeInInt
from pulserver.protocol import ImagingMode, TEPreset, TRPreset, UIParam, UserKey

from pulserver_contrib._evaluation import evaluation, propeller_2d
from pulserver_contrib.apps.se_propeller2d import se_propeller2d


class SePropeller2D(SequencePlugin):
    protocol = {
        UIParam.IMAGING_MODE: ImagingMode.TWO_D,
        UIParam.TE: DropdownFloat(
            "te",
            unit="ms",
            scale=1e-3,
            range_min=2.0,
            range_max=200.0,
            presets={TEPreset.MINIMUM: None},
            default=TEPreset.MINIMUM,
        ),
        UIParam.TR: DropdownFloat(
            "tr",
            default=500.0,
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
            range_max=1e6,
        ),
        UIParam.FOV: TypeInFloat(
            "fov", default=220.0, unit="mm", scale=1e-3, range_min=50.0, range_max=500.0
        ),
        UIParam.NX: TypeInInt(
            "n", default=128, range_min=32, range_max=512, range_incr=2
        ),
        UIParam.NSLICES: TypeInInt("n_slices", default=1, range_min=1, range_max=64),
        UIParam.SLICE_SPACING: TypeInFloat(
            "slice_spacing",
            default=0.0,
            unit="mm",
            scale=1e-3,
            range_min=0.0,
            range_max=100.0,
            range_incr=0.1,
        ),
        UIParam.ETL: TypeInInt(
            "blade_width", default=16, range_min=4, range_max=128, range_incr=2
        ),
        UIParam.SLICE_THICKNESS: TypeInFloat(
            "slice_thickness",
            default=5.0,
            unit="mm",
            scale=1e-3,
            range_min=1.0,
            range_max=20.0,
        ),
        UIParam.RY: TypeInInt("ry", default=1, range_min=1, range_max=4),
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
        args = protocol.arguments
        return evaluation(self, system, protocol, se_propeller2d, args, propeller_2d)

    def generate(self, system, protocol):
        args = protocol.arguments
        return se_propeller2d(system, **args)
