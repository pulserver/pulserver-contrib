"""The evaluation of a contributed scanner sequence from the design of a few repetitions, extrapolated to the scan."""

from __future__ import annotations

import math
from collections.abc import Callable
from typing import Any

import pypulseqpp as pp
from pulserver.design import (
    Evaluation,
    GradLayout,
    GradRepetition,
    Protocol,
    RfLayout,
    SequencePlugin,
)
from pulserver.protocol import ImagingMode, UIParam
from pulserver.tools import dummy_count, readout_bandwidth

#: Arguments that design the repetitions an evaluation reads, and the number
#: of repetitions the scan plays, from the arguments of the full design.
Repetition = Callable[[dict[str, Any]], tuple[dict[str, Any], int]]


def evaluation(
    plugin: SequencePlugin,
    system: pp.Opts,
    protocol: Protocol,
    app: Callable[..., Any],
    args: dict[str, Any],
    repetition: Repetition,
) -> Evaluation:
    """Return the evaluation of a protocol from the design of a few repetitions.

    ``args`` are the arguments ``generate()`` designs ``protocol`` with by
    ``app(system, **args)``. ``repetition`` gives the arguments that design them, with no dummy
    before them, and the number of repetitions the scan acquires; the dummies
    are played before them (:func:`~pulserver.tools.dummy_count`). The entries the design achieves
    are read from it, the RF layout is its first TR, and it is the
    evaluation's representative sequence: a Cartesian sequence plays the
    centre line and the edge line of k-space (the largest phase encode) of each
    axis, and one that turns a readout about the slice
    axis plays it in :data:`DIRECTIONS` directions (:func:`_turned`).

    A sequence with slices is designed for one slice at the shortest TR,
    which is one shot, and the TR and the scan time follow from the packets
    the shot deals the slices into (:func:`pypulseqpp.make_slice_packets`). The layout repeats the
    shot once per slice of the largest packet.

    Where the plugin declares the TR, the gradient layout is the heaviest
    repetition of that design (:meth:`~pulserver.design.GradRepetition.from_sequence`) over the TR: once,
    or once per shot of the largest packet.

    Raises
    ------
    ValueError
        If the requested TR is shorter than one shot.
    """
    one, repetitions = repetition(args)
    banded = UIParam.EXSAT_MASK in plugin.protocol
    timed = UIParam.TR in plugin.protocol
    if "n_slices" not in args:
        designed = dict(args)
        designed.update(one)
        main = app(system, **designed)
        _, duration = _repetitions_of(main)
        values = designed_values(plugin, main)
        grad = timed and GradRepetition.from_sequence(main, "main", values[UIParam.TR])
        return Evaluation(
            protocol.replace(values),
            (dummy_count(args, duration) + repetitions) * duration,
            rf_layout=RfLayout.from_sequence(main, banded=banded),
            grad_layout=GradLayout.from_repetitions([grad or None]),
            sequence=main,
        )
    designed = dict(args)
    designed.update(one)
    designed["n_slices"] = 1
    designed["tr"] = None
    main = app(system, **designed)
    shot, tr = main.definitions["TR"][0], args["tr"]
    raster = system.block_duration_raster
    if tr is not None and pp.round_to_raster(tr - shot, raster) < 0:
        raise ValueError(
            f"the requested TR of {tr * 1e3:.3f} ms is shorter than the "
            f"{shot * 1e3:.3f} ms one slice takes"
        )
    # The slices one TR cannot hold are dealt into packets; every packet plays
    # all its repetitions, each over one TR.
    per_packet = args["n_slices"] if tr is None else max(1, int(tr / shot + 1e-9))
    packets = pp.make_slice_packets(args["n_slices"], per_packet)
    per_tr = max(len(packet) for packet in packets)
    if tr is None:
        tr = per_tr * shot
    tr = pp.round_to_raster(tr, raster)
    values = designed_values(plugin, main)
    if UIParam.TR in values:
        values[UIParam.TR] = tr
    grad = timed and GradRepetition.from_sequence(
        main,
        "main",
        tr,
        copies=per_tr,
    )
    return Evaluation(
        protocol.replace(values),
        len(packets) * (dummy_count(args, tr) + repetitions) * tr,
        rf_layout=RfLayout.from_sequence(main, copies=per_tr, period=tr, banded=banded),
        grad_layout=GradLayout.from_repetitions([grad or None]),
        sequence=main,
    )


def designed_values(plugin: SequencePlugin, main: pp.Sequence) -> dict[Any, float]:
    """Return the TE, TR, bandwidth and slice thickness of the design ``main``, for the entries the plugin declares.

    TE and TR are its ``TE`` and ``TR`` definitions, the bandwidth the receiver
    bandwidth in Hz. The slice thickness of a 3D plugin is the ``z`` of the
    ``FOV`` definition over the ``z`` of the ``Matrix``, that of a 2D plugin
    its ``SliceThickness`` definition.
    """
    definitions = main.definitions
    values = {}
    if UIParam.TE in plugin.protocol:
        values[UIParam.TE] = definitions["TE"][0]
    if UIParam.TR in plugin.protocol:
        values[UIParam.TR] = definitions["TR"][0]
    if UIParam.BANDWIDTH in plugin.protocol:
        values[UIParam.BANDWIDTH] = readout_bandwidth(main)
    if UIParam.SLICE_THICKNESS in plugin.protocol:
        if plugin.protocol.get(UIParam.IMAGING_MODE) == ImagingMode.THREE_D:
            values[UIParam.SLICE_THICKNESS] = (
                definitions["FOV"][2] / definitions["Matrix"][2]
            )
        elif "SliceThickness" in definitions:
            values[UIParam.SLICE_THICKNESS] = definitions["SliceThickness"][0]
    return values


def _views(n: int, acceleration: int, n_acs: int, partial_fourier: float) -> int:
    calibrating, imaging = pp.make_cartesian_axis_sampling(
        n, acceleration, n_acs, partial_fourier=partial_fourier
    )
    return len(calibrating) + len(imaging)


def cartesian_2d(args: dict[str, Any]) -> tuple[dict[str, Any], int]:
    """Centre and edge lines of a 2D Cartesian scan, and its lines."""
    lines = _views(args["n_y"], args["ry"], args["n_acs_y"], args["partial_fourier_y"])
    one = {"n_dummy": 0}
    one["ry"] = max(1, args["n_y"] // 2)
    one["n_acs_y"] = 0
    one["partial_fourier_y"] = 1.0
    if "caipi_shift" in args:
        one["caipi_shift"] = 0
    if "sampling" in args:
        one["sampling"] = "lattice"
    return one, lines


def cartesian_3d(args: dict[str, Any]) -> tuple[dict[str, Any], int]:
    """Centre and edge views of a 3D Cartesian scan, and its views.

    Under the wave the views include the wave-free calibration region. The
    views are counted with the app's ``sampling``, a lattice where it takes
    none; the views designed are a lattice's.
    """
    calibrating, imaging = pp.count_cartesian_plane_sampling(
        (args["n_y"], args["n_z"]),
        (args["ry"], args["rz"]),
        (args["n_acs_y"], args["n_acs_z"]),
        caipi_shift=args["caipi_shift"],
        partial_fourier=(args["partial_fourier_y"], args["partial_fourier_z"]),
        elliptical=args["elliptical_sampling"],
        sampling=args.get("sampling", "lattice"),
    )
    waved = args.get("wave_amplitude", 0.0) > 0 and args.get("wave_cycles", 0) > 0
    references = calibrating if waved else 0
    one = {"n_dummy": 0}
    one["ry"] = max(1, args["n_y"] // 2)
    one["n_acs_y"] = 0
    one["partial_fourier_y"] = 1.0
    one["rz"] = max(1, args["n_z"] // 2)
    one["n_acs_z"] = 0
    one["partial_fourier_z"] = 1.0
    one["caipi_shift"] = 0
    if "sampling" in args:
        one["sampling"] = "lattice"
    return one, references + calibrating + imaging


#: The directions a readout turned about the slice axis is designed in: the
#: physical axis an oblique prescription puts most of a readout on reads, of
#: the nearest of them, the cosine of half their spacing, within 2 %.
DIRECTIONS = 8


def _turned(count: int) -> int:
    """Return the undersampling at which ``count`` readouts spread evenly in angle leave :data:`DIRECTIONS` of them, or all where they are fewer."""
    return max(1, count // DIRECTIONS)


def _repetitions_of(main: pp.Sequence) -> tuple[int, float]:
    """Return how many repetitions ``main`` plays and how long each lasts, in seconds.

    ``main`` plays whole repetitions of its ``TR`` definition and nothing
    else; the delay closing each is rounded to the block raster, so one lasts
    the definition or a raster more.
    """
    total = main.duration()[0]
    count = max(1, round(total / main.definitions["TR"][0]))
    return count, total / count


def _nyquist_spokes(n: int) -> int:
    """Return the full spokes that sample a matrix of ``n`` at Nyquist."""
    return math.ceil(math.pi / 2 * n)


def propeller_2d(args: dict[str, Any]) -> tuple[dict[str, Any], int]:
    """One line of one blade of a 2D PROPELLER scan, and its lines.

    A blade is ``blade_width`` lines and the Nyquist set is
    ``ceil(pi * n / (2 * blade_width))`` blades, so a blade of one line has
    the set of ``_nyquist_spokes(n)``, of which one in that many is played.
    """
    blades = math.ceil(math.pi * args["n"] / (2 * args["blade_width"]))
    lines = len(range(0, blades, args["ry"])) * args["blade_width"]
    one = {"n_dummy": 0, "blade_width": 1, "ry": _turned(_nyquist_spokes(args["n"]))}
    return one, lines


def radial_2d(args: dict[str, Any]) -> tuple[dict[str, Any], int]:
    """One spoke of a 2D radial scan, and its spokes."""
    nyquist = _nyquist_spokes(args["n"])
    spokes = len(range(0, nyquist, args["ry"]))
    return {"n_dummy": 0, "ry": _turned(nyquist)}, spokes


def spiral_2d(args: dict[str, Any]) -> tuple[dict[str, Any], int]:
    """One interleaf of a 2D spiral scan, and its interleaves."""
    interleaves = len(range(0, args["n_shots"], args["ry"]))
    return {"n_dummy": 0, "ry": _turned(args["n_shots"])}, interleaves


def stack_of_stars(args: dict[str, Any]) -> tuple[dict[str, Any], int]:
    """One spoke at the centre and edge partitions of a stack of stars, and its views."""
    nyquist = _nyquist_spokes(args["n"])
    spokes = len(range(0, nyquist, args["ry"]))
    partitions = _views(
        args["n_z"], args["rz"], args["n_acs_z"], args["partial_fourier_z"]
    )
    one = {"n_dummy": 0}
    one["rz"] = max(1, args["n_z"] // 2)
    one["n_acs_z"] = 0
    one["partial_fourier_z"] = 1.0
    one["ry"] = _turned(nyquist)
    return one, spokes * partitions


def stack_of_blades(args: dict[str, Any]) -> tuple[dict[str, Any], int]:
    """One line of one blade at the centre and edge partitions of a stack of blades, and its views.

    The scan plays every ``ry``-th blade of the Nyquist set of ``ceil(pi n /
    (2 blade_width))``, each of its ``blade_width`` lines at every acquired
    partition. A blade of one line, with ``ry`` the size of its Nyquist set,
    leaves the first blade and its one line.
    """
    width = args["blade_width"]
    blades = len(range(0, math.ceil(math.pi * args["n"] / (2 * width)), args["ry"]))
    partitions = _views(
        args["n_z"], args["rz"], args["n_acs_z"], args["partial_fourier_z"]
    )
    one = {"n_dummy": 0}
    one["rz"] = max(1, args["n_z"] // 2)
    one["n_acs_z"] = 0
    one["partial_fourier_z"] = 1.0
    one["ry"] = _turned(_nyquist_spokes(args["n"]))
    one["blade_width"] = 1
    return one, blades * width * partitions


def stack_of_spirals(args: dict[str, Any]) -> tuple[dict[str, Any], int]:
    """One interleaf at the centre and edge partitions of a stack of spirals, and its views."""
    interleaves = len(range(0, args["n_shots"], args["ry"]))
    partitions = _views(
        args["n_z"], args["rz"], args["n_acs_z"], args["partial_fourier_z"]
    )
    one = {"n_dummy": 0}
    one["rz"] = max(1, args["n_z"] // 2)
    one["n_acs_z"] = 0
    one["partial_fourier_z"] = 1.0
    one["ry"] = _turned(args["n_shots"])
    return one, interleaves * partitions
