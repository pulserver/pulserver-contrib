"""Single-slice, fully sampled 2D spoiled gradient echo."""

from pulserver.design import Evaluation, Float, GradLayout, Int, RfLayout, SequencePlugin
from pulserver.protocol import ImagingMode, UIParam
from pypulseqpp.sequences.sequence.gre2D_sequence import gre2d


class ExampleGre(SequencePlugin):
    protocol = {
        UIParam.IMAGING_MODE: ImagingMode.TWO_D,
        UIParam.FLIP: Float("flip_angle_deg", default=12.0, unit="deg",
                           range_min=1.0, range_max=90.0),
        UIParam.TE: Float("te", default=8.0, unit="ms", scale=1e-3,
                         range_min=1.0, range_max=80.0),
        UIParam.TR: Float("tr", default=250.0, unit="ms", scale=1e-3,
                         range_min=5.0, range_max=5000.0),
        UIParam.FOV: Float("fov_x", default=220.0, unit="mm", scale=1e-3,
                          range_min=50.0, range_max=500.0),
        UIParam.PHASE_FOV: Float("fov_y", default=220.0, unit="mm", scale=1e-3,
                                range_min=50.0, range_max=500.0),
        UIParam.NX: Int("n_x", default=64, range_min=32, range_max=256, range_incr=2),
        UIParam.NY: Int("n_y", default=64, range_min=32, range_max=256, range_incr=2),
    }

    def evaluate(self, system, protocol):
        args = _arguments(protocol)
        representative = dict(args, ry=max(1, args["n_y"] // 2))
        sequence = gre2d(system, **representative)
        tr = sequence.definitions["TR"][0]
        return Evaluation(
            protocol.replace({UIParam.TE: sequence.definitions["TE"][0], UIParam.TR: tr}),
            args["n_y"] * tr,
            rf_layout=RfLayout.from_sequence(sequence, period=tr),
            grad_layout=GradLayout.from_sequence(sequence, tr),
            sequence=sequence,
        )

    def generate(self, system, protocol):
        return gre2d(system, **_arguments(protocol))


def _arguments(protocol):
    return dict(protocol.arguments, n_slices=1, n_dummy=0, n_acs_y=0, ry=1,
                readout_oversampling=1.0, partial_fourier_x=1.0, partial_fourier_y=1.0)
