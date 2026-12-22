# Pulserver organization website

Static landing page for the public Pulserver ecosystem. It links to each
package's documentation, the MaRGE console and the public application repositories.

This source is intended for the `pulserver/pulserver.github.io` repository.
It uses plain HTML and CSS; there is no framework, build dependency or external
font service.

## Preview and checks

```bash
python scripts/check_site.py
python -m http.server 3000
```

Open http://127.0.0.1:3000/. The checker validates local asset paths, unique
anchors, internal navigation and the allowlist of public project links.

## Publishing

The Pages workflow uploads the static files and deploys after a push to main.
Select GitHub Actions as the repository's Pages source. Pull requests validate
the source without deploying. The site does not change any package's docs URL
or the MaRGE console URL.

## Catalogue maintenance

Keep package descriptions focused on their responsibilities. Link to release
downloads only when a release supplies them. The public catalogue lists public
repositories; access-controlled research work remains in its own repository.

## License

[MIT](LICENSE).
