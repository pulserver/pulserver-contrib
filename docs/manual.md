# Contributed acquisition plugins

Pulserver acquisitions for non-Cartesian imaging, phase-cycled bSSFP,
angiography and navigation. Select one entry when installing the bundle.

| Plugin | Acquisition | Bundled reconstruction |
| --- | --- | --- |
| gre_propeller2d | GRE PROPELLER | None |
| se_propeller2d | SE PROPELLER | None |
| se_epi_propeller2d | SE-EPI PROPELLER | None |
| gre_stack_of_blades3d | GRE stack of blades | None |
| se_stack_of_blades3d | SE stack of blades | None |
| se_stack_of_stars3d | SE stack of stars | None |
| se_stack_of_spirals3d | SE stack of spirals | None |
| bssfp3d | Phase-cycled bSSFP | phase_cycles |
| coronary_mra3d | Coronary MRA | coronary |
| inflow_mra3d | Inflow angiography | None |
| zte3d | Zero echo time | None |
| mprage3d_navigated | Navigated MPRAGE | pmc |
| fse3d_navigated | Navigated FSE | pmc |

For entries marked None, configure the matching Pulserver Cartesian or
non-Cartesian reconstruction at the selected index before acquiring.

## Installation

Install between exams, using the account that owns the Pulserver interpreter.
The scanner must already have the core package versions listed in the release
manifest. The bundle installs the application wheel and plugin files; it uses
the existing core libraries without downloading dependencies or compiling code.

Download the installer and `SHA256SUMS` into the same directory. Check the
download, then select an unused plugin index of 50 or higher. For example:

```bash
sha256sum --ignore-missing -c SHA256SUMS
bash {{archive}} \
    --plugin gre_propeller2d --index 50
```

This installs the selected acquisition as PSD `pulserver50`. A different index
changes the suffix. The installer checks package versions and imports before
linking the plugin. It stops the design service; the next prescription starts
it again. Restart any separately managed reconstruction service after installation.

An occupied index is refused. Choose another index, or add `--replace` to replace
its sequence/reconstruction pairing. For a sequence-only entry, replacement also
removes the old reconstruction link: configure the required reconstruction before
using that slot.

## Use on the scanner

Select PSD `pulserver50` for the example installation above. To use another
acquisition, substitute its plugin name from the table. Install additional
acquisitions at separate free indices and select the PSD with the matching suffix.

Prescribe geometry, sampling, flip angle and acquisition timing as exposed by
the selected plugin. Then set its readout, preparation, phase-cycle, triggering
or navigator options. Review the achieved timing and reconstruction assignment
before completing the site's usual prescan and acquisition workflow.

Phase-cycled bSSFP uses the bundled cycle-combination reconstruction. Coronary
MRA requires the corresponding triggering setup and gated reconstruction.
Navigated MPRAGE and FSE use the `pmc` route to estimate pose for subsequent
acquisition. Check the expected series and calibration for the selected mode.

To inspect the complete protocol in a source checkout:

```bash
pulserver design list --plugins sequences --plugin gre_propeller2d
```

## Installation reference

To inspect the bundle without installing it:

```bash
bash {{archive}} --extract extracted-plugin
```

The extraction directory must not already exist. On the scanner, the default
installation base is `/export/home/sdc/pulserver`; `--base-dir` selects another
base, and `--root` prefixes the scanner filesystem for a staged installation.
The installed manual and manifest are under `BASE/plugins/{{package}}/{{version}}`.
The manifest records the source commit, package versions and file checksums.

| Problem | Action |
| --- | --- |
| Index occupied | Choose another index or use `--replace` deliberately. |
| Core version mismatch | Use a bundle built for the installed interpreter environment. |
| Import check fails | Correct the site library before retrying. Plugin links stay unchanged, but the wheel may already have been updated. |
| Interpreter or PSD missing | Check the interpreter installation and selected base directory. |
| Data acquired without images | Check the reconstruction assigned to the index and its calibration. |

Software tests check packaging and plugin behaviour. Validate timing, scanner
playback and reconstruction for the prescribed protocol at the site; a successful
installation is not a scanner acceptance test.

MIT licence. Third-party software and datasets retain their own terms.
