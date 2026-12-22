# Pulserver contributed acquisitions

Sequence and reconstruction plugins for non-Cartesian imaging, phase-cycled
bSSFP, angiography and navigator acquisitions. Sequence design uses pypulseqpp;
reconstruction uses Pulserver and BARTorch.

## Plugin selection

| Plugin name | Acquisition | Bundled reconstruction |
| --- | --- | --- |
| gre_propeller2d | GRE PROPELLER | None |
| se_propeller2d | SE PROPELLER | None |
| se_epi_propeller2d | SE-EPI PROPELLER | None |
| gre_stack_of_blades3d | GRE stack of blades | None |
| se_stack_of_blades3d | SE stack of blades | None |
| se_stack_of_stars3d | SE stack of stars | None |
| se_stack_of_spirals3d | SE stack of spirals | None |
| bssfp3d | Phase-cycled bSSFP | phase_cycles |
| coronary_mra3d | Segmented coronary MRA | coronary |
| inflow_mra3d | Inflow angiography | None |
| zte3d | Zero echo time | None |
| mprage3d_navigated | Navigated MPRAGE | pmc |
| fse3d_navigated | Navigated FSE | pmc |

Entries marked None install the sequence only. Configure the matching Pulserver
Cartesian or non-Cartesian reconstruction at the selected index before acquiring.
This bundle does not supply a default reconstruction for those entries.
## Installation

The release contains a Linux self-extracting installer, the package wheel,
this PDF, a manifest and SHA256SUMS. Check the release checksums after download.
Install between exams using the account that owns the installed interpreter.

The archive requires an existing Pulserver interpreter and the core package
versions in requirements-release.txt. It carries the application wheel; core
packages, native libraries and optional model weights are prerequisites.
No compiler or dependency download is needed on the scanner.

Choose a free plugin index of at least 50. Indices below 50 belong to the
interpreter's shipped plugins. Select the sequence by the name in the table:

```bash
bash PACKAGE-VERSION.run --plugin PLUGIN_NAME --index 50
```

The installer verifies the payload and dependency versions, stops the matching
design service, installs the wheel into the site library and checks imports
before linking plugin files. An import failure leaves plugin links unchanged;
the site library may already contain the new wheel. Resolve that failure before
opening another prescription. The next prescription starts the design service.

An occupied sequence or reconstruction index is refused. Choose another index,
or use --replace when intentionally replacing that slot. This removes a previous
sequence/reconstruction pairing at the selected index. A plugin that has no
reconstruction entry does not retain a previous slot's reconstruction.

For inspection without installation, extract into a directory that does not
exist:

```bash
bash PACKAGE-VERSION.run --extract extracted-plugin
```

The installed manual and manifest are under
BASE/plugins/PACKAGE/VERSION. The default BASE is
/export/home/sdc/pulserver. --base-dir selects another installed base;
--root prefixes the scanner filesystem for a staged installation.
## Prescription and outputs

List the selected plugin from a checkout to see its complete default protocol:

```bash
pulserver design list --plugins sequences --plugin gre_propeller2d
```

The listing reports names, defaults, ranges and units. Option-dependent controls
must be listed with the intended option values. The shared controls include:

| Controls | Meaning |
| --- | --- |
| FOV and matrix | Acquired geometry and sampling |
| Flip, TE and TR where offered | RF rotation and acquisition timing |
| Partitions or slices | Through-plane coverage |
| Acceleration and calibration | Sampling density and calibration support |
| Sequence-specific user controls | Readout, preparation, gating, cycles or navigation |

Use the installed PSD name pulserverN for sequence index N. Pair acquisition
and reconstruction using the plugin table. Triggered angiography needs the
corresponding triggering setup; navigator acquisitions need the pose-producing
reconstruction route.

Image outputs depend on the reconstruction: phase-cycled bSSFP combines phase
cycles, coronary reconstruction processes its gated data, and the navigation
handler estimates pose for subsequent acquisition. Review the acquisition's
expected series and calibration before a scanner run.

## Compatibility and validation

The release manifest records source commit, file checksums and the CI package
versions. The dependency lock describes the build environment. Match it to
the interpreter environment before installing; this archive does not upgrade
that environment.

Package tests and plugin import checks cover software behaviour. They do not
establish scanner playback, RF/gradient limits, GPU performance or image quality
for a site's acquisition. Record the prescribed protocol, scanner limits,
reconstruction settings and dependency versions with each acceptance run.

Restart any independently managed reconstruction service after changing its
packages. A failure during wheel installation or import requires correction in
the site library before the plugin is used.

## Troubleshooting

| Message or symptom | Action |
| --- | --- |
| Index is occupied | Choose another index; use --replace only for an intentional replacement |
| Needs a different core package version | Select a compatible interpreter release and plugin bundle |
| Import or ABI failure | Check the installed Python, native libraries and package versions |
| No PSD directory | Install the scanner interpreter first or select its root/base directory |
| Acquisition without images | Check the reconstruction pairing and its dependencies |
| Slow or memory-limited reconstruction | Measure the intended protocol on the reconstruction hardware |

## License

The application and release tools are distributed under the repository's MIT
licence. Third-party dependencies and datasets retain their own terms.
