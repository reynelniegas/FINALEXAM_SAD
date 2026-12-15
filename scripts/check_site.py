from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit


ROOT = Path(__file__).resolve().parents[1]
PAGE = ROOT / "index.html"


class SiteChecker(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids = set()
        self.duplicate_ids = set()
        self.fragments = []
        self.local_assets = []

    def handle_starttag(self, tag, attrs):
        attributes = dict(attrs)
        element_id = attributes.get("id")
        if element_id:
            if element_id in self.ids:
                self.duplicate_ids.add(element_id)
            self.ids.add(element_id)

        href = attributes.get("href", "")
        if tag == "a" and href:
            target = urlsplit(href)
            if target.fragment and target.path in ("", PAGE.name):
                self.fragments.append(unquote(target.fragment))

        asset_url = attributes.get("src", "")
        if tag == "link" and "stylesheet" in attributes.get("rel", "").split():
            asset_url = href
        if tag in ("img", "script") or (
            tag == "link" and "stylesheet" in attributes.get("rel", "").split()
        ):
            target = urlsplit(asset_url)
            if asset_url and not target.scheme and not target.netloc and target.path:
                self.local_assets.append(ROOT / unquote(target.path))


def main():
    if not PAGE.is_file():
        raise SystemExit("Missing index.html")

    source = PAGE.read_text(encoding="utf-8")
    if not source.lstrip().lower().startswith("<!doctype html>"):
        raise SystemExit("index.html must start with an HTML doctype")

    checker = SiteChecker()
    checker.feed(source)
    checker.close()

    errors = []
    if checker.duplicate_ids:
        errors.append("Duplicate IDs: " + ", ".join(sorted(checker.duplicate_ids)))

    missing_fragments = sorted(set(checker.fragments) - checker.ids)
    if missing_fragments:
        errors.append("Broken in-page links: " + ", ".join(missing_fragments))

    missing_assets = sorted(
        {str(asset.relative_to(ROOT)) for asset in checker.local_assets if not asset.is_file()}
    )
    if missing_assets:
        errors.append("Missing local assets: " + ", ".join(missing_assets))

    if errors:
        raise SystemExit("\n".join(errors))

    print(
        f"Site checks passed: {len(checker.fragments)} in-page links and "
        f"{len(checker.local_assets)} local assets checked."
    )


if __name__ == "__main__":
    main()
