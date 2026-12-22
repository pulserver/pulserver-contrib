"""Validate the static site's anchors, asset paths and public project links."""

from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlparse


ROOT = Path(__file__).resolve().parents[1]
PUBLIC = {"pulserver", "pypulseqpp", "blochsim", "bartorch", "pulserver-virtual-scanner",
          "MaRGE", "pulserver-contrib", "pulserver-shuffling", "pulserver-experiments"}


class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids = set()
        self.links = []

    def handle_starttag(self, tag, attributes):
        values = dict(attributes)
        if "id" in values:
            assert values["id"] not in self.ids, f"duplicate ID {values['id']}"
            self.ids.add(values["id"])
        for key in ("href", "src"):
            if key in values:
                self.links.append(values[key])


page = Page()
page.feed((ROOT / "index.html").read_text(encoding="utf-8"))
for link in page.links:
    parsed = urlparse(link)
    if link.startswith("#"):
        assert link[1:] in page.ids, f"missing anchor {link}"
    elif not parsed.scheme:
        assert (ROOT / parsed.path).exists(), f"missing asset {link}"
    elif parsed.netloc == "github.com" and parsed.path.startswith("/pulserver/"):
        project = parsed.path.split("/")[2]
        assert project in PUBLIC, f"unlisted public repository {project}"
assert len(page.ids) >= 5
print(f"Validated {len(page.links)} links/assets and {len(page.ids)} anchors")
