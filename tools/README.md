# Plugin release tools

Shared source for the initial Pulserver plugin template and its release-workflow
consumers. Synchronize changes to these files across the consumers. No numerical
operations or scanner SDK components are implemented here.

The builder creates a self-extracting Linux archive and records source, package
versions and payload checksums. The installer delegates wheel installation and
dependency/import checks to the installed `pulserver site` command. It expects
the existing scanner interpreter's filesystem layout.

`test_release_tools.py` checks payload integrity, reserved indices, collision
refusal and path confinement. `check_plugins.py` loads the declared sequence and
reconstruction entries. `check_archive.py` verifies packaged file hashes and,
on Linux, checks shell syntax and extracts an archive without installing it.

The numerical acquisition tests and site scanner acceptance remain separate.
