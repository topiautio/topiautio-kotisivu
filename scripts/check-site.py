#!/usr/bin/env python3
"""Tarkistaa rakennetun sivuston (oletuksena public/).

1. Sisäiset linkit: jokainen sivuston sisäinen href/src osoittaa olemassa olevaan
   tiedostoon, ja #ankkuri löytyy kohdesivulta.
2. CSP-yhteensopivuus: sivuilla ei ole inline-tyylejä, inline-skriptejä eikä
   on*-tapahtumankäsittelijöitä, joita Content-Security-Policy estäisi.
3. Pakolliset tiedostot: Cloudflare Pagesin _headers ja 404.html, security.txt, PGP-avain,
   jakokuva ja blogin RSS-syöte.
4. CV-datan synkronointi: data/cv.yaml ja data/cv_en.yaml pitävät samat opintopisteet,
   TryHackMe-luvut ja merkintöjen määrät.

Ulkoisia linkkejä ei tarkisteta, koska niiden vastaukset vaihtelevat (esim.
LinkedIn estää botit) ja tekisivät tarkistuksesta epäluotettavan.
"""

import re
import sys
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit

SITE_HOSTS = {"topiautio.fi", "www.topiautio.fi"}
LINK_ATTRS = {"href", "src"}
# JSON-LD ja muut data-lohkot eivät ole suoritettavaa koodia, joten CSP ei estä niitä.
DATA_SCRIPT_TYPES = {"application/ld+json"}
REQUIRED_FILES = [
    "_headers",
    # Ilman 404.html:ää Cloudflare Pages palauttaa etusivun koodilla 200 kaikkiin polkuihin.
    "404.html",
    ".well-known/security.txt",
    "pgp-key.asc",
    "og-image.png",
    "blogi/index.xml",
]


class PageParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.links = []
        self.ids = set()
        self.problems = []
        self._script_type = None
        self._script_has_src = False

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if "id" in attrs:
            self.ids.add(attrs["id"])
        if tag == "a" and "name" in attrs:
            self.ids.add(attrs["name"])
        for name, value in attrs.items():
            if name in LINK_ATTRS and value is not None:
                self.links.append((tag, value))
            if name == "style":
                self.problems.append(f"inline-tyyli <{tag} style=…>")
            if name.startswith("on"):
                self.problems.append(f"tapahtumankäsittelijä <{tag} {name}=…>")
        if tag == "style":
            self.problems.append("<style>-lohko")
        if tag == "script":
            self._script_type = (attrs.get("type") or "text/javascript").lower()
            self._script_has_src = "src" in attrs

    def handle_endtag(self, tag):
        if tag == "script":
            self._script_type = None

    def handle_data(self, data):
        if (
            self._script_type is not None
            and not self._script_has_src
            and self._script_type not in DATA_SCRIPT_TYPES
            and data.strip()
        ):
            self.problems.append("inline-skripti <script>")


def resolve(site: Path, page: Path, url: str):
    """Palauttaa (tiedosto, ankkuri) sisäiselle linkille tai None ulkoiselle."""
    parts = urlsplit(url)
    if parts.scheme in ("mailto", "tel", "data", "javascript"):
        return None
    if parts.scheme or parts.netloc:
        if parts.netloc not in SITE_HOSTS:
            return None
    path = unquote(parts.path)
    if not path:
        target = page
    elif path.startswith("/"):
        target = site / path.lstrip("/")
    else:
        target = page.parent / path
    if target.is_dir() or path.endswith("/"):
        target = target / "index.html"
    return target.resolve(), parts.fragment


def _parse_cv_summary(path: Path) -> dict:
    """Lukee CV-YAML:sta synkronoinnin kannalta oleelliset rakenteet ilman ulkoisia riippuvuuksia."""
    section = None
    subsection = None
    list_key = None
    counts = {
        "experience": 0,
        "education": 0,
        "tryhackme": 0,
        "projects": 0,
        "languages": 0,
        "certificates": 0,
    }
    skill_counts = {}
    progress = {}
    thm_numbers = []

    for raw in path.read_text(encoding="utf-8").splitlines():
        if not raw.strip() or raw.lstrip().startswith("#"):
            continue
        indent = len(raw) - len(raw.lstrip(" "))
        stripped = raw.strip()

        if indent == 0 and stripped.endswith(":"):
            section = stripped[:-1]
            subsection = None
            list_key = None
            continue

        if section in counts and indent == 2 and stripped.startswith("- "):
            counts[section] += 1
        if section == "education" and indent == 6:
            m = re.match(r"^(completed|total|as_of):\s*\"?([^\"]+)\"?$", stripped)
            if m:
                progress[m.group(1)] = m.group(2).strip()
        if section == "tryhackme" and indent == 4 and stripped.startswith("value:"):
            val = stripped.split(":", 1)[1].strip().strip('"')
            thm_numbers.append(tuple(re.findall(r"\d+", val)))
        if section == "skills":
            if indent == 2 and stripped.endswith(":"):
                subsection = stripped[:-1]
                list_key = None
            elif indent == 4 and stripped.endswith(":"):
                list_key = stripped[:-1]
                skill_counts[f"{subsection}.{list_key}"] = 0
            elif indent == 6 and stripped.startswith("- ") and subsection and list_key:
                skill_counts[f"{subsection}.{list_key}"] += 1

    return {
        "counts": counts,
        "progress": progress,
        "thm_numbers": thm_numbers,
        "skill_counts": skill_counts,
    }


def check_cv_parity(repo_root: Path) -> list[str]:
    """Varmistaa, että suomen- ja englanninkielisen CV:n luvut ja rakenne vastaavat toisiaan."""
    fi_path = repo_root / "data" / "cv.yaml"
    en_path = repo_root / "data" / "cv_en.yaml"
    if not (fi_path.is_file() and en_path.is_file()):
        return []

    fi = _parse_cv_summary(fi_path)
    en = _parse_cv_summary(en_path)
    errors = []

    if fi["progress"] != en["progress"]:
        errors.append(
            f"CV-synkronointi: opintopisteet eriävät (cv.yaml={fi['progress']}, cv_en.yaml={en['progress']})"
        )
    if fi["thm_numbers"] != en["thm_numbers"]:
        errors.append(
            f"CV-synkronointi: TryHackMe-luvut eriävät (cv.yaml={fi['thm_numbers']}, cv_en.yaml={en['thm_numbers']})"
        )
    for key, fi_count in fi["counts"].items():
        en_count = en["counts"][key]
        if fi_count != en_count:
            errors.append(
                f"CV-synkronointi: osion '{key}' merkintöjen määrä eriää (cv.yaml={fi_count}, cv_en.yaml={en_count})"
            )
    if fi["skill_counts"] != en["skill_counts"]:
        errors.append(
            f"CV-synkronointi: taitotagien määrät eriävät (cv.yaml={fi['skill_counts']}, cv_en.yaml={en['skill_counts']})"
        )
    return errors


def main() -> int:
    site = Path(sys.argv[1] if len(sys.argv) > 1 else "public").resolve()
    if not site.is_dir():
        print(f"Hakemistoa '{site}' ei ole. Rakenna sivusto ensin.", file=sys.stderr)
        return 1

    pages = {}
    for html in sorted(site.rglob("*.html")):
        parser = PageParser()
        parser.feed(html.read_text(encoding="utf-8"))
        pages[html.resolve()] = parser

    errors = [f"puuttuva tiedosto: {name}" for name in REQUIRED_FILES if not (site / name).is_file()]
    errors.extend(check_cv_parity(Path(__file__).resolve().parent.parent))
    for page, parser in pages.items():
        rel = page.relative_to(site)
        for problem in parser.problems:
            errors.append(f"{rel}: CSP estäisi: {problem}")
        for tag, url in parser.links:
            resolved = resolve(site, page, url)
            if resolved is None:
                continue
            target, fragment = resolved
            if not target.is_file():
                errors.append(f"{rel}: rikkinäinen linkki <{tag}> {url}")
                continue
            if fragment and target.suffix == ".html":
                target_ids = pages[target].ids if target in pages else set()
                if fragment not in target_ids:
                    errors.append(f"{rel}: ankkuria #{fragment} ei löydy: {url}")

    if errors:
        print("\n".join(errors))
        print(f"\n{len(errors)} virhettä {len(pages)} sivulla.", file=sys.stderr)
        return 1
    print(f"OK: {len(pages)} sivua, sisäiset linkit ja CSP-yhteensopivuus kunnossa.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
