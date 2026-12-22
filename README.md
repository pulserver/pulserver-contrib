# pulserver-contrib

Sequence and reconstruction plugins for [Pulserver](https://github.com/pulserver/pulserver),
covering non-Cartesian acquisitions, phase-cycled bSSFP, angiography and navigators.
Sequence functions live in `pulserver_contrib.apps`; reconstruction handlers live
in `pulserver_contrib.handlers`.

## Acquisitions

| Sequence plugin | Acquisition | Reconstruction |
| --- | --- | --- |
| `gre_propeller2d`, `se_propeller2d`, `se_epi_propeller2d` | 2D PROPELLER with GRE, SE or SE-EPI blades | Pulserver non-Cartesian reconstruction |
| `gre_stack_of_blades3d`, `se_stack_of_blades3d` | 3D stack of PROPELLER blades | Pulserver non-Cartesian reconstruction |
| `se_stack_of_stars3d`, `se_stack_of_spirals3d` | 3D spin-echo stack of stars or spirals | Pulserver non-Cartesian reconstruction |
| `bssfp3d` | Phase-cycled 3D balanced SSFP | `recon/phase_cycles.py` |
| `coronary_mra3d` | Segmented, ECG-triggered coronary MRA | `recon/coronary.py` |
| `inflow_mra3d` | Non-contrast inflow MRA | Pulserver Cartesian reconstruction |
| `zte3d` | 3D zero echo time | Pulserver non-Cartesian reconstruction |
| `mprage3d_navigated`, `fse3d_navigated` | 3D MPRAGE or FSE with three-plane navigators | `recon/pmc.py` |

## Installation

Use Python 3.10 or later. Linux is the scanner-service platform; Windows supports
sequence design. macOS support is suspended.

```bash
git clone https://github.com/pulserver/pulserver-contrib.git
cd pulserver-contrib
python -m pip install .
```

The checkout supplies `sequences/` and `recon/`, which Pulserver discovers by
directory. Installing the Python package alone does not register these files.
Dependency ranges are recorded in [pyproject.toml](pyproject.toml).

## Sequence design

From the checkout, inspect a plugin's parameters and units:

```bash
pulserver design list --plugins sequences --plugin gre_propeller2d
```

For generation, provide the scanner limits and a protocol value block:

```bash
pulserver design generate --plugins sequences --plugin gre_propeller2d \
    --limits /path/to/limits.txt --store ./designs --scan example \
    < /path/to/protocol.txt
```

Use the matching reconstruction from the table when configuring the reconstruction
service. Pulserver's [documentation](https://pulserver.github.io/pulserver/)
describes the protocol format, reconstruction service and scanner deployment.

## Validation and development

The tests cover plugin discovery, evaluation versus generated scan duration,
acquisition functions and reconstruction handlers. Passing these tests does not
establish scanner performance or image quality on acquired data. Check each
acquisition under the limits, calibration and reconstruction of its intended site.

```bash
python -m pip install '.[dev]'
python -m pytest -q
```

## Release bundles

The release workflow builds a self-extracting Linux installer, wheel, short PDF
manual, dependency manifest and checksums for a matching GitHub release tag.
[docs/manual.md](docs/manual.md) is the manual source. The site selects a plugin
and an unused index of at least 50 during installation. Several entries install
only a sequence; the manual states which reconstruction must be configured.

## License

[MIT](LICENSE). Third-party software and datasets retain their own terms.
