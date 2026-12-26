"""Check the two language editions before publishing. Requires Python 3 and PyYAML."""

import argparse
import hashlib
import json
import re
import sys
import xml.etree.ElementTree as ET
from collections import Counter
from datetime import date
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urljoin, urlsplit

import yaml


DOCS = Path(__file__).resolve().parents[1] / "docs"


def source_hash(path):
    # Normalize checkout line endings on Windows and Linux.
    return hashlib.sha256(path.read_text(encoding="utf-8-sig").encode("utf-8")).hexdigest()


def read_article(path):
    lines = path.read_text(encoding="utf-8-sig").splitlines(keepends=True)
    markers = [i for i, line in enumerate(lines) if line.rstrip() == "---"]
    if len(markers) < 2 or markers[0] != 0:
        raise ValueError(f"{path.name}: invalid YAML front matter")
    end = markers[1]
    return yaml.safe_load("".join(lines[1:end])), "".join(lines[end + 1:]).strip()


def article_paths(folder):
    return {p.name: p for p in folder.iterdir() if p.is_file() and not p.name.startswith(".")}


def check_sources():
    originals = article_paths(DOCS / "_posts")
    translations = article_paths(DOCS / "_en_posts")
    errors, pairs = [], {}
    for name in sorted(originals.keys() ^ translations.keys()):
        missing = "English translation" if name in originals else "Chinese original"
        errors.append(f"{name}: missing {missing}")
    for name in sorted(originals.keys() & translations.keys()):
        zh, zh_text = read_article(originals[name])
        en, en_text = read_article(translations[name])
        stamp, slug = Path(name).stem[:10], Path(name).stem[11:]
        date.fromisoformat(stamp)
        zh_url = zh.get("permalink", f"/{stamp.replace('-', '/')}/{slug}/")
        en_url = "/en" + zh_url
        if en.get("permalink") != en_url:
            errors.append(f"{name}: expected English permalink {en_url}")
        if en.get("source_sha256") != source_hash(originals[name]):
            errors.append(f"{name}: review the translation against the current Chinese source")
        if (not en_text or zh_text == en_text or en_text == en.get("summary")
                or not en.get("title") or not en.get("summary")):
            errors.append(f"{name}: missing English editorial content")
        try:
            date.fromisoformat(str(en.get("translated_on")))
        except ValueError:
            errors.append(f"{name}: missing or invalid translated_on date")
        for key in ("section", "demo"):
            if zh.get(key) != en.get(key):
                errors.append(f"{name}: {key} differs between editions")
        if str(zh.get("date")).replace("T", " ") != str(en.get("date")).replace("T", " "):
            errors.append(f"{name}: original publication date differs")
        if [s["url"] for s in zh.get("sources", [])] != [s["url"] for s in en.get("sources", [])]:
            errors.append(f"{name}: the source list differs between editions")
        if zh_url in pairs:
            errors.append(f"{name}: duplicate article URL {zh_url}")
        pairs[zh_url] = en_url
    return pairs, errors


class PageLinks(HTMLParser):
    def __init__(self, path):
        super().__init__(convert_charrefs=True)
        self.language = ""
        self.canonicals = []
        self.feeds = []
        self.alternates = {}
        self.anchors = set()
        self.listing = []
        self.switches = []
        self.version_options = []
        self.robots = []
        self.images = set()
        self.body_structure = Counter()
        self.body_refs = Counter()
        self.body_div_depth = 0
        self.feed(path.read_text(encoding="utf-8"))

    def handle_starttag(self, tag, attributes):
        attrs = dict(attributes)
        href = attrs.get("href", "")
        classes = attrs.get("class", "").split()
        if tag == "div" and "article-body" in classes:
            self.body_div_depth = 1
        elif self.body_div_depth:
            if any(k in classes for k in ("source-list", "article-tags", "article-disclaimer")):
                self.body_div_depth = 0  # End of the authored content.
            elif tag == "div":
                self.body_div_depth += 1
            elif tag in ("h1", "h2", "h3", "h4", "h5", "h6", "table", "tr", "pre", "p"):
                self.body_structure[tag] += 1
            elif tag in ("img", "a"):
                self.body_refs[(tag, attrs.get("src", "") if tag == "img" else href)] += 1
        if tag == "html":
            self.language = attrs.get("lang")
        elif tag == "meta" and attrs.get("name") == "robots":
            self.robots.append(attrs.get("content", ""))
        elif tag == "link" and attrs.get("rel") == "canonical":
            self.canonicals.append(href)
        elif tag == "link" and attrs.get("hreflang") and attrs.get("rel") == "alternate":
            self.alternates[attrs["hreflang"]] = href
        elif tag == "link" and attrs.get("rel") == "alternate" and attrs.get("type") == "application/rss+xml":
            self.feeds.append(href)
        elif tag == "a":
            self.anchors.add(href)
            if "story-arrow" in classes:
                self.listing.append(href)
            if "language-switch" in classes:
                self.switches.append(href)
            if "version-option" in classes:
                self.version_options.append((href, attrs.get("aria-current")))
        elif tag == "img":
            self.images.add(attrs.get("src", ""))

    def handle_endtag(self, tag):
        if tag == "div" and self.body_div_depth:
            self.body_div_depth -= 1


def has_chinese_labels(path):
    if path.suffix.lower() == ".svg":
        root = ET.parse(path).getroot()
        text = " ".join("".join(el.itertext()) for el in root.iter()
                        if el.tag.rsplit("}", 1)[-1] in ("text", "title", "desc"))
        text += " " + " ".join(el.get("aria-label", "") for el in root.iter())
    elif path.suffix.lower() == ".json":
        text = json.dumps(json.loads(path.read_text(encoding="utf-8-sig")), ensure_ascii=False)
    elif path.suffix.lower() == ".csv":
        text = path.read_text(encoding="utf-8-sig")
    else:
        return False
    return re.search(r"[\u3400-\u9fff]", text) is not None


def article_assets(page, page_url, base):
    assets = Counter()
    prefix = base + "/assets/"
    for (tag, href), count in page.body_refs.items():
        target = urlsplit(urljoin(page_url, href))
        if target.netloc == urlsplit(page_url).netloc and target.path.startswith(prefix):
            assets[(tag, unquote(target.path[len(prefix):]))] += count
    return assets


def check_article_body(site, zh, en, original, translation, origin, base):
    errors = []
    for tag, count in original.body_structure.items():
        # Paragraphs may be combined or split during translation.
        minimum = min(2, count) if tag == "p" else count
        if translation.body_structure[tag] < minimum:
            errors.append(f"{en}: fewer <{tag}> blocks than the original requires ({minimum})")
    english_assets = article_assets(translation, origin + base + en, base)
    for (tag, relative), count in article_assets(original, origin + base + zh, base).items():
        asset = site / "assets" / relative
        if not asset.is_file():
            errors.append(f"{zh}: missing article asset {relative}")
            continue
        mirror = "en/" + relative
        if (site / "assets" / mirror).is_file():
            expected = mirror
        elif has_chinese_labels(asset):
            errors.append(f"{en}: missing English asset for {relative}")
            continue
        else:
            expected = relative
        if english_assets[(tag, expected)] < count:
            errors.append(f"{en}: missing <{tag}> reference to assets/{expected}")
    return errors

def page_file(site, route):
    return site / route.strip("/") / "index.html"


def check_internal_targets(page, site, route, source_route, origin, base, chinese_links):
    errors = []
    source_host = urlsplit(origin).netloc
    for link in page.anchors | page.images:
        if not link:
            continue
        url = urlsplit(urljoin(origin + base + route, link))
        if url.scheme not in ("http", "https") or url.netloc != source_host:
            continue
        if not url.path.startswith(base + "/"):
            # Other AI V5 projects have their own root-relative paths on this host.
            if url.path.startswith(("/assets/", "/en/", "/20")):
                errors.append(f"{route}: missing project prefix in {link}")
            continue
        relative = unquote(url.path[len(base) + 1:])
        local = site / relative
        if not local.is_file() and not (local / "index.html").is_file():
            errors.append(f"{route}: missing internal target {url.path}")
        if relative.startswith("assets/") and not relative.startswith("assets/en/"):
            english_asset = site / "assets/en" / relative.removeprefix("assets/")
            if english_asset.is_file():
                errors.append(f"{route}: use the English asset for {relative}")
        if url.path in chinese_links and url.path != base + source_route:
            errors.append(f"{route}: article link points to the Chinese edition {url.path}")
    return errors


def check_build(site, articles):
    errors = []
    config = yaml.safe_load((DOCS / "_config.yml").read_text(encoding="utf-8"))
    base = config["baseurl"].rstrip("/")
    origin = config["url"].rstrip("/")
    all_pairs = {**articles, "/": "/en/", "/privacy/": "/en/privacy/", "/disclaimer/": "/en/disclaimer/"}
    english_links = {base + url for url in articles.values()}
    chinese_links = {base + url for url in articles}
    listings = {}
    for zh, en in all_pairs.items():
        alternatives = {"zh-CN": origin + base + zh, "en": origin + base + en}
        pages = {}
        for lang, route, other in (("zh-CN", zh, en), ("en", en, zh)):
            path = page_file(site, route)
            if not path.is_file():
                errors.append(f"{route}: missing built page")
                continue
            page = PageLinks(path)
            pages[lang] = page
            rss = "/en/feed.xml" if lang == "en" else "/feed.xml"
            if page.feeds != [origin + base + rss]:
                errors.append(f"{route}: incorrect RSS discovery link")
            if (page.language != lang or page.canonicals != [origin + base + route]
                    or page.alternates != alternatives or page.switches != [base + other]):
                errors.append(f"{route}: language, canonical or reciprocal alternate link is incorrect")
            if route in ("/", "/en/"):
                expected = english_links if lang == "en" else chinese_links
                excluded = chinese_links if lang == "en" else english_links
                listings[lang] = page.listing
                if (len(page.listing) != len(expected) or set(page.listing) != expected
                        or excluded.intersection(page.anchors)):
                    errors.append(f"{route}: article listing has missing or wrong-language entries")
            if lang == "en":
                errors.extend(check_internal_targets(page, site, route, other, origin, base, chinese_links))
        if zh in articles and len(pages) == 2:
            errors.extend(check_article_body(site, zh, en, pages["zh-CN"], pages["en"], origin, base))
    for lang, route, home in (("zh-CN", "feed.xml", "/"), ("en", "en/feed.xml", "/en/")):
        channel = ET.parse(site / route).find("channel")
        if channel is None or channel.findtext("language") != lang or channel.findtext("link") != origin + base + home:
            errors.append(f"{route}: incorrect RSS channel language or home URL")
            continue
        urls = [el.text for el in channel.findall("item/link")]
        if urls != [origin + p for p in listings.get(lang, [])[:30]]:
            errors.append(f"{route}: feed items differ from the first 30 stories on the homepage")
    sitemap = [el.text for el in ET.parse(site / "sitemap.xml").findall("./{*}url/{*}loc")]
    expected = {origin + base + u for pair in all_pairs.items() for u in pair}
    if not expected.issubset(sitemap) or len(sitemap) != len(set(sitemap)):
        errors.append("sitemap.xml: missing or duplicate URLs")
    return errors


def editorial_tokens(text):
    """Literal preservation checks. Human review is still required for semantics."""
    return {
        "numbers": Counter(re.findall(r"\d+(?:[.,]\d+)*", text)),
        "links and images": re.findall(r"!?\[[^\]\n]*\]\([^\n]*?\)", text),
        "bare URLs": re.findall(r"https?://[^\s<>\)\]\"`]+", text),
        "explicit anchors": re.findall(r"(?:\{(?::\s*)?#|id=[\"'])(([A-Za-z0-9_-]+))", text),
        "table rows": re.findall(r"^\|[^\n]+", text, re.M),
        "code spans": Counter(re.findall(r"`+[^`\n]+`+", text)),
        "code blocks": re.findall(r"^\s*```[^\n]*\n.*?^\s*```[^\n]*", text, re.M | re.S),
        "heading levels": re.findall(r"^(#{1,6})\s", text, re.M),
    }


def check_versions(articles, site=None):
    """Require a preserved v1 for every default v2 article."""
    registry = DOCS / "_data" / "article_versions.yml"
    roots = yaml.safe_load(registry.read_text(encoding="utf-8")) or [] if registry.exists() else []
    errors = []
    originals = {}
    for name, path in article_paths(DOCS / "_posts").items():
        front, _ = read_article(path)
        stamp, slug = name[:10], Path(name).stem[11:]
        originals[front.get("permalink", f"/{stamp.replace('-', '/')}/{slug}/")] = name
    if not isinstance(roots, list) or any(not isinstance(r, str) for r in roots):
        return ["article_versions.yml: expected a list of Chinese canonical routes"]
    if len(set(roots)) != len(roots) or set(roots) != set(articles):
        errors.append("article_versions.yml: must register every canonical article exactly once")
    config = yaml.safe_load((DOCS / "_config.yml").read_text(encoding="utf-8"))
    base, origin = config["baseurl"].rstrip("/"), config["url"].rstrip("/")
    expected_paths = set()
    for zh in roots:
        if zh not in articles or zh not in originals:
            errors.append(f"{zh}: unknown versioned article")
            continue
        en = articles[zh]
        name = originals[zh]
        variants = {}
        for lang, directory, source, other in (("zh-CN", "zh", zh, en), ("en", "en", en, zh)):
            path = DOCS / "versions" / directory / name
            expected_paths.add(path)
            if not path.is_file():
                errors.append(f"{source}: missing v1 source")
                continue
            front, body = read_article(path)
            variants[lang] = path, front, body
            published, published_body = read_article(DOCS / ("_posts" if directory == "zh" else "_en_posts") / name)
            route = source + "v1/"
            if (front.get("permalink") != route or front.get("version_of") != source
                    or front.get("alternate") != other + "v1/" or front.get("lang") != lang
                    or front.get("layout") != "post" or published.get("editorial_version") != "v2"):
                errors.append(f"{route}: incorrect version or language metadata")
            for key in ("date", "section", "demo", "sources"):
                if front.get(key) != published.get(key):
                    errors.append(f"{route}: {key} differs from v2")
            if not body or not front.get("title") or not front.get("summary") or body == published_body:
                errors.append(f"{route}: missing distinct editorial content")
            # Preserve machine-checkable invariants; do not pretend to certify semantics.
            v1, v2 = editorial_tokens(body), editorial_tokens(published_body)
            for key in v1:
                if v1[key] != v2[key]:
                    errors.append(f"{source}: v2 changes protected {key}")
            if site:
                for view, current in ((source, "v2"), (route, "v1")):
                    built = page_file(site, view)
                    if not built.is_file():
                        errors.append(f"{view}: missing rendered version")
                        continue
                    page = PageLinks(built)
                    expected_options = [(base + route, "page" if current == "v1" else None),
                                        (base + source, "page" if current == "v2" else None)]
                    expected_switch = base + other + ("v1/" if current == "v1" else "")
                    if page.version_options != expected_options or page.switches != [expected_switch]:
                        errors.append(f"{view}: incorrect version navigation or language switch")
                    if current == "v1":
                        if (page.language != lang or page.canonicals != [origin + base + source]
                                or page.robots != ["noindex,follow"] or page.alternates):
                            errors.append(f"{view}: v1 must be non-indexed with canonical v2")
                        if lang == "en":
                            errors.extend(check_internal_targets(page, site, view, other + "v1/",
                                                                 origin, base, {base + x for x in articles}))
            if site and all(page_file(site, view).is_file() for view in (source, route)):
                default = PageLinks(page_file(site, source))
                archived = PageLinks(page_file(site, route))
                for tag in ("h1", "h2", "h3", "h4", "h5", "h6", "table", "tr", "pre"):
                    if default.body_structure[tag] != archived.body_structure[tag]:
                        errors.append(f"{source}: rendered v2 changes protected <{tag}> count")
                if default.body_refs != archived.body_refs:
                    errors.append(f"{source}: rendered v2 changes protected link or image references")
        if len(variants) == 2:
            zpath, _, _ = variants["zh-CN"]
            _, efront, _ = variants["en"]
            if efront.get("source_sha256") != source_hash(zpath):
                errors.append(f"{en}v1/: review the translation against the preserved Chinese v1")
            if site and all(page_file(site, r + "v1/").is_file() for r in (zh, en)):
                errors.extend(check_article_body(site, zh + "v1/", en + "v1/",
                                                PageLinks(page_file(site, zh + "v1/")),
                                                PageLinks(page_file(site, en + "v1/")), origin, base))
    actual_paths = set((DOCS / "versions").glob("*/*.md"))
    if actual_paths != expected_paths:
        errors.append("versions/: missing or unregistered v1 source files")
    if site:
        sitemap = [el.text for el in ET.parse(site / "sitemap.xml").findall("./{*}url/{*}loc")]
        if any(origin + base + r + suffix in sitemap for z in roots for r in (z, articles.get(z, z))
               for suffix in ("v1/", "v2/")):
            errors.append("sitemap.xml: editorial alternate routes must stay out of the index")
    return errors


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--site", type=Path, help="also verify the rendered Jekyll output")
    parser.add_argument("--source-hash", metavar="POST", help="print the source hash for a reviewed translation")
    args = parser.parse_args()
    if args.source_hash:
        print(source_hash(DOCS / "_posts" / Path(args.source_hash).name))
        return 0
    articles, errors = check_sources()
    errors.extend(check_versions(articles, args.site))
    if args.site:
        errors.extend(check_build(args.site, articles))
    if errors:
        print("\n".join(dict.fromkeys(errors)), file=sys.stderr)
        return 1
    print(f"Verified {len(articles)} Chinese/English article pairs" + (" and the rendered site." if args.site else "."))
    return 0


if __name__ == "__main__":
    sys.exit(main())
