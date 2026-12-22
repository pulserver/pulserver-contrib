# Example GRE plugin

A minimal single-slice, fully sampled 2D spoiled GRE sequence with a Cartesian
PICS reconstruction entry. The example uses pypulseqpp for acquisition design
and Pulserver's reconstruction handler for image formation.

## Plugin selection

| Plugin name | Acquisition | Bundled reconstruction |
| --- | --- | --- |
| example_gre | Single-slice spoiled GRE | PICS |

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
## Prescription

The example has no dummy scans, noise prescan, acceleration or partial Fourier.
It acquires the initial transient. Its parameters are:

| Console parameter | Default | Units |
| --- | --- | --- |
| Flip | 12 | degrees |
| TE | 8 | ms |
| TR | 250 | ms |
| Readout FOV | 220 | mm |
| Phase FOV | 220 | mm |
| Readout matrix | 64 | samples |
| Phase matrix | 64 | lines |

The protocol wire uses integer microseconds for TE and TR. The example value
block therefore uses TE: 8000 and TR: 250000. FOV values remain in mm.

```bash
pulserver design list --plugins sequences --plugin example_gre
pulserver design generate --plugins sequences --plugin example_gre \
    --limits examples/limits.txt --store ./designs --scan example \
    < examples/protocol.txt
```

## Extending the example

Rename the package and plugin entries, update plugin-release.json, and add tests
for the intended acquisition and reconstruction. evaluate() must examine a
representative repetition and count the acquisition; generate() creates the
full sequence. Keep numerical operations in the shared libraries.

The supplied tests compare reported and generated scan duration and load the
reconstruction entry. Add reconstruction tests with independently specified
data before relying on a custom reconstruction.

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
