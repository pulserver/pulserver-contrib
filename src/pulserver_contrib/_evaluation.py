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
from pulserver.protocol import UIParam
from pulserver.tools import achieved_values, dummy_count, edge_arguments, slice_packets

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
    views of :func:`~pulserver.tools.edge_arguments`, and one that turns a readout about the slice
    axis plays it in :data:`DIRECTIONS` directions (:func:`_turned`).

    A sequence with slices is designed for one slice at the shortest TR,
    which is one shot, and the TR and the scan time follow from the packets
    the shot deals the slices into (:func:`~pulserver.tools.slice_packets`). The layout repeats the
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
        values = achieved_values(plugin, main)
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
    sizes, cycles = slice_packets(args["n_slices"], tr, shot, raster)
    values = achieved_values(plugin, main)
    if UIParam.TR in values:
        values[UIParam.TR] = max(cycles)
    grad = timed and GradRepetition.from_sequence(
        main,
        "main",
        max(cycles),
        copies=max(sizes),
    )
    return Evaluation(
        protocol.replace(values),
        (dummy_count(args, max(cycles)) + repetitions) * sum(cycles),
        rf_layout=RfLayout.from_sequence(
            main, copies=max(sizes), period=max(cycles), banded=banded
        ),
        grad_layout=GradLayout.from_repetitions([grad or None]),
        sequence=main,
    )


def _views(n: int, acceleration: int, n_acs: int, partial_fourier: float) -> int:
    calibrating, imaging = pp.make_cartesian_axis_sampling(
        n, acceleration, n_acs, partial_fourier=partial_fourier
    )
    return len(calibrating) + len(imaging)


def cartesian_2d(args: dict[str, Any]) -> tuple[dict[str, Any], int]:
    """Centre and edge lines of a 2D Cartesian scan, and its lines."""
    lines = _views(args["n_y"], args["ry"], args["n_acs_y"], args["partial_fourier_y"])
    one = {"n_dummy": 0}
    one.update(edge_arguments(args, "y"))
    return one, lines


def cartesian_3d(args: dict[str, Any]) -> tuple[dict[str, Any], int]:
    """Centre and edge views of a 3D Cartesian scan, and its views.

    Under the wave the views include the wave-free calibration region. The
    views are counted with the app's ``sampling``, a lattice where it takes
    none; the views designed are a lattice's (:func:`~pulserver.tools.edge_arguments`).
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
    one.update(edge_arguments(args, "y", "z"))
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
    one.update(edge_arguments(args, "z"))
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
    one.update(edge_arguments(args, "z"))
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
    one.update(edge_arguments(args, "z"))
    one["ry"] = _turned(args["n_shots"])
    return one, interleaves * partitions
