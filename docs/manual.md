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

## Acquisitions

### gre_propeller2d

RF-spoiled gradient echo acquires one Cartesian line per excitation. A blade
contains several adjacent lines through central k-space; subsequent blades
rotate that rectangle in the slice plane. Use it for gradient-echo contrast
with overlapping central coverage. The ETL field sets blade width here, not
the number of echoes following one RF pulse. Prescribe slices, flip, TE and
TR, then blade width and angular sampling. Reconstruct the rotated trajectory
with the matching non-Cartesian handler to obtain one image per slice.

### se_propeller2d

Each excitation has one slice-selective refocusing pulse and acquires one
line at the spin echo. Lines from successive excitations form a rotated
blade. TE controls the refocused contrast, while TR and slice packing set
the repetition history. Set blade width and angular sampling after choosing
the slice prescription. Reconstruction uses the played trajectory and coil
calibration; this bundle does not supply a blade-registration motion correction.

### se_epi_propeller2d

One excitation and refocusing pulse acquire an EPI blade, with its central
line at the spin echo. The next shot rotates the blade. This collects several
lines per excitation and introduces EPI phase and off-resonance behaviour
within each blade. Prescribe TE, TR, blade width and slice coverage together.
Use a reconstruction that handles the alternating EPI readout and rotated
trajectory; inspect ghosting and distortion before increasing blade width.

### gre_stack_of_blades3d

RF-spoiled gradient echo combines rotating in-plane Cartesian blades with
Cartesian encoding along the slab. Each blade line is acquired at the selected
partitions before moving to the next line. Prescribe the slab, in-plane matrix,
partitions and flip, then blade width and angular/partition acceleration.
The acquired volume needs non-Cartesian reconstruction using the actual
trajectory; retain the central partition calibration when undersampling.

### se_stack_of_blades3d

A slab excitation, nonselective refocusing pulse and one readout acquire a
blade line at one partition. The blade rotates between groups of lines, with
Cartesian partition encoding providing the third dimension. This gives a
refocused volume using blade sampling. Set TE and TR for the intended contrast,
then slab coverage and sampling. As in the GRE version, central partitions
provide calibration and the output is a reconstructed 3D volume.

### se_stack_of_stars3d

One refocused spoke crosses the centre of an in-plane partition after each
excitation. Radial spoke angles sample the plane; Cartesian partitions cover
the slab. TE is measured to the spoke's centre crossing. Choose TE/TR, slab
coverage and radial/partition acceleration, retaining suitable calibration.
Non-Cartesian reconstruction produces the volume. Central overlap provides
redundancy, but the supplied entry does not add a motion-estimation pipeline.

### se_stack_of_spirals3d

A spin echo is followed by an outward spiral interleaf at one Cartesian
partition. TE refers to the start of that spiral. Interleaves cover each plane
and partition encodes cover the slab. Choose the number of interleaves with
the desired resolution and readout duration, then set TE/TR and acceleration.
Reconstruction must use the designed spiral trajectory. Long spiral readouts
make field-map and trajectory accuracy particularly relevant to image sharpness.

### bssfp3d

Each repetition balances all gradient moments and samples at half the TR.
A half-flip preparation and dummy repetitions precede each phase cycle.
Changing the RF phase increment shifts the off-resonance bands. The example
uses two cycles; the bundled `phase_cycles` handler reconstructs both with
shared sensitivities and combines them by their maximum, the CISS route.
More than two cycles use root-sum-of-squares combination by default. Choose
TR, flip and shim for the desired passband, then verify the combined volume.

### coronary_mra3d

An ECG trigger opens a segmented balanced-SSFP acquisition with T2 preparation,
fat saturation and an image navigator. Set the trigger delay and segment
window for the intended cardiac phase, then prescribe the coronary volume.
The bundled `coronary` handler estimates respiratory translation from the
image navigators, applies the corresponding k-space correction and performs
the volume reconstruction. Check trigger capture and navigator registration
before using the resulting angiographic volume.

### inflow_mra3d

Respiratory-triggered segments combine a selective inversion, recovery,
fat saturation and balanced-SSFP readout. Inflow of spins with a different
inversion history provides the angiographic contrast. Place the inversion
and imaging slabs for the vessel territory, then choose inversion timing,
trigger delay and segment size. The bundle installs the sequence only.
Configure the appropriate Cartesian reconstruction and inspect suppression
and inflow contrast in the resulting volume.

### zte3d

Small hard pulses excite radial centre-out readouts while the read gradient
remains on across a shell. Transmit/receive dead time leaves central samples
unmeasured; the reconstruction must account for that gap. The quiet shell
order alternates the traversal direction so successive shells meet at the
same pole. Prescribe volume, resolution, flip and angular acceleration, and
use the matching ZTE reconstruction with its central-gap treatment. Inspect
the reconstructed centre and residual streaks before increasing acceleration.

### mprage3d_navigated

Inversion preparation is followed by a spoiled gradient-echo train and
three-plane navigators. Inversion timing and the centre of the train determine
the T1-weighted contrast. The bundled `pmc` route registers the navigators and
reports pose for subsequent acquisition while reconstructing the imaging data.
Prescribe the volume and inversion timing, establish a stable navigator
reference and inspect both registration and the reconstructed T1-weighted volume.

### fse3d_navigated

Variable-refocusing FSE acquires a 3D volume with three-plane navigators
following the echo trains. Choose the refocusing train, effective TE, TR and
echo-train length for the intended contrast, then the navigator settings.
The `pmc` handler estimates pose for subsequent acquisition and reconstructs
the imaging trains. Review navigator registration and residual motion in the
volume. This entry is separate from the dedicated dual-region PD-FSE package.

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

## Example protocols

The bundle includes small-matrix starting prescriptions for each sequence.
Their source is in `examples/protocols/`; the build resolves the complete
parameter listing and records its units. The installed copy is
`BASE/plugins/{{package}}/{{version}}/example-protocols.json`.

With an interpreter that includes `install_plugin_protocols.py`, installation
adds the selected sequence's examples to the scanner protocol library at the
chosen index and runs the protocol-registration command. The examples appear
in the same category as the interpreter's Pulserver-Example protocol, with
their acquisition name and index in the title. Open the example, select the
site's coil and prescribe its position and coverage before Save Rx and prescan.

An older interpreter still receives the portable prescriptions; update its
protocol-import helper to add them to the native library. `--protocol-template`
selects another compatible site-exported template. Site protocols without the
installer's ownership marker are preserved. Replacing a slot retires its old
managed examples, keeping a recoverable backup.

These are starting prescriptions for functional checks, not clinical protocols.
The scanner evaluates the timing and hardware limits when the series is opened
and when Save Rx prepares the acquisition.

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

