# Pulserver plugin template

A minimal 2D spoiled GRE sequence plugin and Cartesian reconstruction entry for
[Pulserver](https://github.com/pulserver/pulserver). The example delegates sequence
design to pypulseqpp and reconstruction to Pulserver's PICS handler.

## Starting a plugin repository

Create a repository from this template, then rename the distribution and import
package in `pyproject.toml`, `src/` and `plugin-release.json`. Replace the example
acquisition and reconstruction entries. Retain the package and tooling licences.

```bash
python -m pip install '.[dev]' -r requirements-release.txt
pulserver design list --plugins sequences --plugin example_gre
pulserver design generate --plugins sequences --plugin example_gre \
    --limits examples/limits.txt --store ./designs --scan example \
    < examples/protocol.txt
python -m pytest -q
```

The example is single-slice and fully sampled, with no dummy scans or noise
prescan. It demonstrates the plugin interface; its initial transient is part
of the acquired data. [docs/manual.md](docs/manual.md) covers the protocol
and scanner installation.

## Repository layout

| Path | Content |
| --- | --- |
| `src/` | Installable Python package imported by the plugins |
| `sequences/` | One `SequencePlugin` subclass per file |
| `recon/` | Reconstruction entry files exposing `PLUGIN` |
| `examples/` | Limits and a protocol value block for design |
| `tests/` | Acquisition and reconstruction checks |
| `docs/manual.md` | Source of the release PDF |
| `plugin-release.json` | Explicit sequence/reconstruction pairing |
| `requirements-release.txt` | Core versions used by release CI |
| `tools/` | Vendor-independent release packaging and installation |
| `.github/workflows/` | CI and release asset publication |

## Release assets

Bump the package version, check the dependency lock and manual, then create a
GitHub release with a matching `vX.Y.Z` tag. The release workflow tests the
package and attaches a wheel, a self-extracting Linux installer, the PDF manual,
a manifest and `SHA256SUMS`. Manual workflow runs produce Actions artifacts
without publishing a release.

The installer needs the matching installed scanner interpreter. The site
selects a plugin and an index of at least 50. It refuses an occupied index
unless `--replace` is explicit. Core packages are checked against the release
requirements; the installer carries the plugin wheel and does not upgrade the
core environment or download dependencies.

`evaluate()` must describe a representative repetition and count the rest;
`generate()` builds the acquisition. Use the shared sequence, signal and
reconstruction libraries for numerical work. A custom acquisition needs its
own timing, label, reconstruction and scanner validation.

## License

[MIT](LICENSE).
