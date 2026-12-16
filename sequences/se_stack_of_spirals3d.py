"""pypulseqpp's stack-of-spirals spin echo bound to the scanner UI, its partitions counted by the number of slices."""

from pulserver.design import (
    Choice,
    Float,
    Int,
    SequencePlugin,
)
from pulserver.protocol import (
    Excitation,
    ImagingMode,
    TEPreset,
    TRPreset,
    UIParam,
    UserKey,
)

from pulserver_contrib._evaluation import evaluation, stack_of_spirals
from pulserver_contrib.apps.se_stack_of_spirals3d import (
    se_stack_of_spirals3d,
)


class SeStackOfSpirals3D(SequencePlugin):
    protocol = {
        UIParam.IMAGING_MODE: ImagingMode.THREE_D,
        UIParam.EXCITATION: Choice("excitation", Excitation, default=Excitation.SLAB),
        UIParam.TE: Float(
            "te",
            unit="ms",
            scale=1e-3,
            range_min=2.0,
            range_max=200.0,
            presets={TEPreset.MINIMUM: None},
            default=TEPreset.MINIMUM,
        ),
        UIParam.TR: Float(
            "tr",
            default=100.0,
            unit="ms",
            scale=1e-3,
            range_min=10.0,
            range_max=10000.0,
            presets={TRPreset.MINIMUM: None},
        ),
        UIParam.BANDWIDTH: Float(
            "readout_bandwidth_hz",
            default=250000.0,
            unit="Hz",
            range_min=1e3,
            range_max=1e6,
        ),
        UIParam.FOV: Float(
            "fov", default=220.0, unit="mm", scale=1e-3, range_min=50.0, range_max=500.0
        ),
        UIParam.NX: Int("n", default=128, range_min=32, range_max=512, range_incr=2),
        UIParam.NUM_SHOTS: Int("n_shots", default=16, range_min=1, range_max=128),
        UIParam.NSLICES: Int("n_z", default=64, range_min=4, range_max=256),
        UIParam.SLICE_THICKNESS: Float(
            "slice_thickness",
            default=2.0,
            unit="mm",
            scale=1e-3,
            range_min=0.1,
            range_max=20.0,
            range_incr=0.1,
        ),
        UIParam.RY: Int("ry", default=1, range_min=1, range_max=4),
        UIParam.RZ: Int("rz", default=1, range_min=1, range_max=4),
        UserKey.USER0: Int(
            "n_dummy",
            default=-1,
            range_min=-1,
            range_max=4096,
            automatic=-1,
            description="Dummy scans, -1 until steady state",
        ),
        UserKey.USER3: Float(
            "partial_fourier_z",
            default=1.0,
            range_min=0.75,
            range_max=1.0,
            range_incr=0.01,
            description="Partial Fourier z",
        ),
        UserKey.USER5: Int(
            "n_acs_z", default=16, range_min=0, range_max=128, description="ACS lines z"
        ),
        # Variable-density spirals add how much sparser the periphery is
        # sampled than the centre as a user entry.
        UserKey.USER42: Int(
            "variable_density",
            range_min=0,
            range_max=1,
            default=0,
            reload=True,
            description="Variable density: 0 off, 1 on",
        ),
        UIParam.NEX: Int(range_min=1, range_max=16),
    }

    def protocol_entries(self, options):
        entries = dict(self.protocol)
        if options["variable_density"]:
            entries[UserKey.USER12] = Float(
                "periphery_undersampling",
                default=2.0,
                range_min=1.0,
                range_max=8.0,
                range_incr=0.1,
                description="Periphery undersampling",
            )
        return entries

    def evaluate(self, system, protocol):
        args = protocol.arguments
        args["fov_z"] = args["n_z"] * args.pop("slice_thickness")
        if self.options["variable_density"]:
            args["density"] = "variable"
        else:
            args["density"] = "constant"
        return evaluation(
            self, system, protocol, se_stack_of_spirals3d, args, stack_of_spirals
        )

    def generate(self, system, protocol):
        args = protocol.arguments
        args["fov_z"] = args["n_z"] * args.pop("slice_thickness")
        if self.options["variable_density"]:
            args["density"] = "variable"
        else:
            args["density"] = "constant"
        return se_stack_of_spirals3d(system, **args)
