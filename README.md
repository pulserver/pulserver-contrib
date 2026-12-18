# pulserver-contrib

Pulserver scanner-sequence and reconstruction plugins outside the core zoo.

| Plugin | Sequence | Reconstruction |
|---|---|---|
| `sequences/gre_propeller2d.py`, `se_propeller2d.py`, `se_epi_propeller2d.py` | 2D PROPELLER (GRE, SE, SE-EPI blades) | `nufft` |
| `sequences/gre_stack_of_blades3d.py`, `se_stack_of_blades3d.py` | 3D stack of PROPELLER blades | `nufft` |
| `sequences/se_stack_of_stars3d.py`, `se_stack_of_spirals3d.py` | 3D spin-echo stack of stars / spirals | `nufft` |
| `sequences/bssfp3d.py` | 3D balanced SSFP, phase cycles (CISS) | `recon/phase_cycles.py` |
| `sequences/coronary_mra3d.py` | Whole-heart coronary MRA, segmented and gated | `recon/coronary.py` |
| `sequences/inflow_mra3d.py` | Non-contrast inflow MRA | `pics` |
| `sequences/zte3d.py` | 3D zero echo time | `nufft` |
| `sequences/mprage3d_navigated.py`, `fse3d_navigated.py` | 3D MPRAGE / FSE with three-plane navigators | `recon/pmc.py` |

The sequence functions the plugins bind are in `pulserver_contrib.apps`, the
reconstruction handlers in `pulserver_contrib.handlers`.

## Install and use

Linux is the supported scanner-service platform; Windows is limited to sequence
design as in Pulserver. macOS support is temporarily suspended and unvalidated.

```bash
pip install git+https://github.com/pulserver/pulserver-contrib
pulserver design --plugins path/to/pulserver-contrib/sequences --recon-plugins path/to/pulserver-contrib/recon ...
```

A protocol names a plugin here by its file name, as it names a core plugin.
