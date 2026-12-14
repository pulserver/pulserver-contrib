"""The evaluation of a contributed scanner sequence from the design of a few repetitions, extrapolated to the scan."""

from __future__ import annotations

import math
from collections.abc import Callable
from typing import Any

import pypulseqpp as pp
from pulserver.design import Evaluation, GradLayout, Protocol, SequencePlugin
from pulserver.protocol import UIParam
from pulserver.tools import (
    achieved,
    arguments,
    dummies,
    extremes,
    grad_repetition,
    packets,
    repetitions_of,
    rf_layout,
    turned,
    waved,
)

#: Arguments that design the repetitions an evaluation reads, and the number
#: of repetitions the scan plays, from the arguments of the full design.
Repetition = Callable[[dict[str, Any]], tuple[dict[str, Any], int]]


def evaluation(
    plugin: SequencePlugin, system: pp.Opts, protocol: Protocol, repetition: Repetition
) -> Evaluation:
    """Return the evaluation of a protocol from the design of a few repetitions.

    ``repetition`` gives the arguments that design them, with no dummy
    before them, and the number of repetitions the scan acquires; the dummies
    are played before them (:func:`dummies`). The entries the design achieves
    are read from it, the RF layout is its first TR, and it is the
    evaluation's representative sequence: a Cartesian sequence plays the
    views of :func:`extremes`, and one that turns a readout about the slice
    axis plays it in :data:`DIRECTIONS` directions (:func:`turned`).

    A sequence with slices is designed for one slice at the shortest TR,
    which is one shot, and the TR and the scan time follow from the packets
    the shot deals the slices into (:func:`packets`). The layout repeats the
    shot once per slice of the largest packet.

    Where the plugin declares the TR, the gradient layout is the heaviest
    repetition of that design (:func:`grad_repetition`) over the TR: once,
    or once per shot of the largest packet.

    Raises
    ------
    ValueError
        If the requested TR is shorter than one shot.
    """
    a = arguments(plugin, protocol)
    one, repetitions = repetition(a)
    scaled = UIParam.FLIP in plugin.protocol
    banded = UIParam.EXSAT_MASK in plugin.protocol
    timed = UIParam.TR in plugin.protocol
    if "n_slices" not in a:
        main = plugin.app(system, **(protocol.arguments | one))
        _, duration = repetitions_of(main)
        values = achieved(plugin, main)
        grad = timed and grad_repetition(
            main, "main", values[UIParam.TR], control=UIParam.TR
        )
        return Evaluation(
            protocol.replace(values),
            (dummies(a, duration) + repetitions) * duration,
            rf_layout=rf_layout(main, scaled, banded=banded),
            grad_layout=GradLayout.of([grad or None]),
            sequence=main,
        )
    one |= {"n_slices": 1, "tr": None}
    main = plugin.app(system, **(protocol.arguments | one))
    shot, tr = main.definitions["TR"][0], a["tr"]
    raster = system.block_duration_raster
    if tr is not None and pp.round_to_raster(tr - shot, raster) < 0:
        raise ValueError(
            f"the requested TR of {tr * 1e3:.3f} ms is shorter than the "
            f"{shot * 1e3:.3f} ms one slice takes"
        )
    sizes, cycles = packets(a["n_slices"], tr, shot, raster)
    values = achieved(plugin, main)
    if UIParam.TR in values:
        values[UIParam.TR] = max(cycles)
    grad = timed and grad_repetition(
        main,
        "main",
        max(cycles),
        copies=max(sizes),
        control=UIParam.TR,
    )
    return Evaluation(
        protocol.replace(values),
        (dummies(a, max(cycles)) + repetitions) * sum(cycles),
        rf_layout=rf_layout(
            main, scaled, copies=max(sizes), period=max(cycles), banded=banded
        ),
        grad_layout=GradLayout.of([grad or None]),
        sequence=main,
    )


def _views(n: int, acceleration: int, n_acs: int, partial_fourier: float) -> int:
    calibrating, imaging = pp.make_cartesian_axis_sampling(
        n, acceleration, n_acs, partial_fourier=partial_fourier
    )
    return len(calibrating) + len(imaging)


def cartesian_2d(a: dict[str, Any]) -> tuple[dict[str, Any], int]:
    """Centre and edge lines of a 2D Cartesian scan, and its lines."""
    lines = _views(a["n_y"], a["ry"], a["n_acs_y"], a["partial_fourier_y"])
    return {"n_dummy": 0} | extremes(a, "y"), lines


def cartesian_3d(a: dict[str, Any]) -> tuple[dict[str, Any], int]:
    """Centre and edge views of a 3D Cartesian scan, and its views.

    Under the wave the views include the wave-free calibration region. The
    views are counted with the app's ``sampling``, a lattice where it takes
    none; the views designed are a lattice's (:func:`extremes`).
    """
    calibrating, imaging = pp.count_cartesian_plane_sampling(
        (a["n_y"], a["n_z"]),
        (a["ry"], a["rz"]),
        (a["n_acs_y"], a["n_acs_z"]),
        caipi_shift=a["caipi_shift"],
        partial_fourier=(a["partial_fourier_y"], a["partial_fourier_z"]),
        elliptical=a["elliptical_sampling"],
        elliptical_acs=a["elliptical_acs"],
        sampling=a.get("sampling", "lattice"),
    )
    references = calibrating if waved(a) else 0
    one = {"n_dummy": 0} | extremes(a, "y", "z")
    return one, references + calibrating + imaging


def _nyquist_spokes(n: int) -> int:
    """Return the full spokes that sample a matrix of ``n`` at Nyquist."""
    return math.ceil(math.pi / 2 * n)


def propeller_2d(a: dict[str, Any]) -> tuple[dict[str, Any], int]:
    """One line of one blade of a 2D PROPELLER scan, and its lines.

    A blade is ``blade_width`` lines and the Nyquist set is
    ``ceil(pi * n / (2 * blade_width))`` blades, so a blade of one line has
    the set of ``_nyquist_spokes(n)``, of which one in that many is played.
    """
    blades = math.ceil(math.pi * a["n"] / (2 * a["blade_width"]))
    lines = len(range(0, blades, a["ry"])) * a["blade_width"]
    one = {"n_dummy": 0, "blade_width": 1, "ry": turned(_nyquist_spokes(a["n"]))}
    return one, lines


def radial_2d(a: dict[str, Any]) -> tuple[dict[str, Any], int]:
    """One spoke of a 2D radial scan, and its spokes."""
    nyquist = _nyquist_spokes(a["n"])
    spokes = len(range(0, nyquist, a["ry"]))
    return {"n_dummy": 0, "ry": turned(nyquist)}, spokes


def spiral_2d(a: dict[str, Any]) -> tuple[dict[str, Any], int]:
    """One interleaf of a 2D spiral scan, and its interleaves."""
    interleaves = len(range(0, a["n_shots"], a["ry"]))
    return {"n_dummy": 0, "ry": turned(a["n_shots"])}, interleaves


def stack_of_stars(a: dict[str, Any]) -> tuple[dict[str, Any], int]:
    """One spoke at the centre and edge partitions of a stack of stars, and its views."""
    nyquist = _nyquist_spokes(a["n"])
    spokes = len(range(0, nyquist, a["ry"]))
    partitions = _views(a["n_z"], a["rz"], a["n_acs_z"], a["partial_fourier_z"])
    one = {"n_dummy": 0} | extremes(a, "z") | {"ry": turned(nyquist)}
    return one, spokes * partitions


def stack_of_blades(a: dict[str, Any]) -> tuple[dict[str, Any], int]:
    """One line of one blade at the centre and edge partitions of a stack of blades, and its views.

    The scan plays every ``ry``-th blade of the Nyquist set of ``ceil(pi n /
    (2 blade_width))``, each of its ``blade_width`` lines at every acquired
    partition. A blade of one line, with ``ry`` the size of its Nyquist set,
    leaves the first blade and its one line.
    """
    width = a["blade_width"]
    blades = len(range(0, math.ceil(math.pi * a["n"] / (2 * width)), a["ry"]))
    partitions = _views(a["n_z"], a["rz"], a["n_acs_z"], a["partial_fourier_z"])
    one = (
        {"n_dummy": 0}
        | extremes(a, "z")
        | {"ry": turned(_nyquist_spokes(a["n"])), "blade_width": 1}
    )
    return one, blades * width * partitions


def stack_of_spirals(a: dict[str, Any]) -> tuple[dict[str, Any], int]:
    """One interleaf at the centre and edge partitions of a stack of spirals, and its views."""
    interleaves = len(range(0, a["n_shots"], a["ry"]))
    partitions = _views(a["n_z"], a["rz"], a["n_acs_z"], a["partial_fourier_z"])
    one = {"n_dummy": 0} | extremes(a, "z") | {"ry": turned(a["n_shots"])}
    return one, interleaves * partitions
