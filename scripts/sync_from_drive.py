#!/usr/bin/env python3
"""
Build the uploadable Frankly test site bundle.

The public website bundle is intentionally small: a test-lab landing page,
allowlisted HTML/tool experiments, the approved Start here preview, the approved
online coverage overview and gated/noindex blog draft previews. Internal
operating surfaces and all other product/legal drafts stay local and are not
copied into ./site.

Environment variables:
  SITE_DOMAIN  Optional domain; otherwise the committed CNAME is copied.
  SITE_CODE    Optional access code for the lightweight preview gate.
"""

import base64
import json
import os
import pathlib
import re
import shutil

SITE_DIR = pathlib.Path("site")
ENTRY_FILE = pathlib.Path("index.html")
TOOLS_SHELF_FEED = pathlib.Path("data/tools-shelf.json")
UPLOADABLE_HTML = (
    pathlib.Path("frankly-signature-generator.html"),
    pathlib.Path("frankly-brand-reference.html"),
    pathlib.Path("frankly-brand-assistant.html"),
    pathlib.Path("frankly-ribbon-lab.html"),
    pathlib.Path("frankly-business-card.html"),
    pathlib.Path("frankly-dictionary.html"),
    pathlib.Path("frankly-qr-link.html"),
    pathlib.Path("frankly-image-resizer.html"),
    pathlib.Path("frankly-drop-protection.html"),
    pathlib.Path("franklys-bmw.html"),
    pathlib.Path("the-decision-chicken.html"),
    pathlib.Path("frankly-quiz.html"),
    pathlib.Path("onboarding.html"),
    pathlib.Path("frankly-daekningsoverblik.html"),
    pathlib.Path("om-frankly-lab.html"),
    pathlib.Path("frankly-instore-onepager.html"),
    pathlib.Path("frankly-instore-salgsguide.html"),
    # v2 (Jonas 2026-12-02 "ligge v2 op i frankly lab"): progressive-disclosure
    # version beside the current guide, for feedback; robots-Disallowed like v1.
    pathlib.Path("frankly-instore-salgsguide-v2.html"),
    # Danish-native test copy of v2 (Jonas 2026-12-07 "Ja, byg preview"; run
    # 20261207-danish-native-instore-preview): read-in-context preview, noindex meta +
    # robots-Disallowed, no links from other pages, no shelf card.
    pathlib.Path("frankly-instore-salgsguide-v2-native-preview.html"),
    # v3 = v2 with the Danish-native copy (Jonas 2026-12-07 "ja lig den ind men lav en v 3
    # tak"; run 20261207-instore-salgsguide-v3): v2 unchanged; robots-Disallowed like v2.
    pathlib.Path("frankly-instore-salgsguide-v3.html"),
    # Look test (Jonas 2026-12-08 "tager en underside som test, den med fakta"; run
    # 20261208-instore-fakta-website-look-test): only v3's Forsikringsinfo section, set in the
    # new website's /partnere design language. Uses the v3 media in assets/instore-guide/.
    # noindex meta + robots-Disallowed like the native preview; no links from other pages.
    pathlib.Path("frankly-instore-fakta-test.html"),
    pathlib.Path("frankly-attach-rate.html"),
    pathlib.Path("glass-lab.html"),
    pathlib.Path("glass-surface.html"),
    pathlib.Path("liquid-glass-hover.html"),
    # Reopened by Jonas 2026-08-21 (card lab-glass-folders-shelf-feed-2026-07-24):
    # public Play experiment again, in lockstep with the shelf feed.
    pathlib.Path("glass-folders.html"),
    # Internal teammate onboarding page (full-crew build 2026-08-21): gated + noindex
    # + robots-Disallowed like onboarding.html; describes the OS only, no claims copy.
    pathlib.Path("frankly-os-onboarding.html"),
    # Lab completeness (Jonas 2026-08-23 "sikre dig at alt vores arbejde rent faktisk
    # ligger i lab" + "andre widgets skal i lab"; run 20260823-lab-completeness-audit,
    # R11 CLEAR): gated + robots-Disallowed like frankly-os-onboarding.html; Holdet also
    # carries the noindex meta, the LinkedIn checker does NOT (robots Disallow is its only
    # crawl protection — measured 2026-09-18).
    # The deck is a self-contained single file; Holdet is the agent-crew page; the
    # LinkedIn checker's 2026-07-13 hold ("until Jonas explicitly reopens") is lifted
    # by that instruction.
    pathlib.Path("frankly-os-holdet.html"),
    pathlib.Path("frankly-linkedin-checker.html"),
    # Jonas 2026-08-23: released as-is behind the curtain; claims lock relaxed for gated
    # Lab pages (CLAUDE.md §Gates). OS deck slide 06 unchanged, support widget FAQ
    # unchanged, CX analysis as it is; gated + noindex + robots-Disallowed. Security
    # lift parked: backlog card lab-security-lift-2026-08-23.
    pathlib.Path("frankly-os-deck.html"),
    pathlib.Path("frankly-support-widget.html"),
    # Jonas 2026-09-22: v2 of the support widget — same gate posture as v1
    # (gated + noindex + robots-Disallowed). Built as an embeddable widget
    # (shadow DOM); the cancel flow is a four-route guide with no phone-number
    # lookup. v1 stays online unchanged for comparison; the local-only
    # frankly-support-widget-v1-arkiv.html is the frozen copy of it.
    pathlib.Path("frankly-support-widget-v2.html"),
    pathlib.Path("frankly-kundeoplevelse-strategi.html"),
    # Jonas 2026-08-24: the team onboarding guide (7-step self-guided setup, English,
    # embedded brand fonts) onto the Lab — gated + noindex + robots-Disallowed like
    # frankly-os-onboarding.html. Describes the system only, no claims copy.
    pathlib.Path("frankly-team-onboarding.html"),
    # Jonas 2026-08-24: the Claude Code (terminal) variant of the team onboarding guide
    # (7 steps, English, embedded brand fonts) — gated + noindex + robots-Disallowed like
    # frankly-team-onboarding.html. Describes the system only, no claims copy.
    pathlib.Path("frankly-team-claude-code.html"),
    # Jonas 2026-09-24 ("ligerne siden op på lab ... du har tilladelse"): the simple
    # Frankly OS explainer one-pager with the explainer film on top — gated + noindex
    # + robots-Disallowed like frankly-team-onboarding.html. Describes the system only,
    # no claims copy.
    pathlib.Path("frankly-os-simply.html"),
)
STATIC_FILES = (
    pathlib.Path("robots.txt"),
    pathlib.Path("sitemap.xml"),
    # 404.html ships UNGATED on purpose (a code-gated error page is useless);
    # it is noindex and deliberately absent from sitemap.xml per gate posture.
    pathlib.Path("404.html"),
    pathlib.Path("frankly-lab-brand.css"),
    pathlib.Path("frankly-surfaces.css"),
    pathlib.Path("frankly-ribbon-lab.css"),
    pathlib.Path("frankly-ribbon-lab.js"),
    pathlib.Path("assets/frankly-logo-small.png"),
    pathlib.Path("assets/frankly-wordmark.png"),
    pathlib.Path("assets/three.module.min.js"),
    # The explainer film shown at the top of frankly-os-simply.html.
    pathlib.Path("assets/video/frankly-os-simply-explainer.mp4"),
)

# Simple preview curtain. This is not security; it only prevents casual browsing.
GATE_CODE = (os.environ.get("SITE_CODE") or "frankly").strip()
GATE_CODE_B64 = base64.b64encode(GATE_CODE.encode("utf-8")).decode("ascii")

GATE_TEMPLATE = """<script>(function(){
  if(window.top!==window.self) return;
  try{ if(sessionStorage.getItem('flab_ok')==='1') return; }catch(e){}
  var OK="__OKB64__";
  var de=document.documentElement; de.style.visibility='hidden';
  function mount(){
    de.style.visibility='';
    var s=document.createElement('style');
    s.textContent='@media (max-width:540px){#__flab_gate{justify-content:flex-start!important}#__flab_card{margin-left:20px!important;margin-right:20px!important}}';
    document.head.appendChild(s);
    var o=document.createElement('div'); o.id='__flab_gate';
    o.setAttribute('style','position:fixed;inset:0;z-index:2147483647;background:radial-gradient(1200px 600px at 75% -10%,#FFE4EF,#F5F4F1 45%);display:flex;align-items:center;justify-content:center;font-family:Inter,-apple-system,Segoe UI,sans-serif');
    o.innerHTML='<div id="__flab_card" style="background:#fff;padding:36px 32px;border-radius:20px;box-shadow:0 20px 60px rgba(45,0,17,.12);width:min(340px,calc(100vw - 40px));box-sizing:border-box;text-align:center"><div style="font-size:12px;letter-spacing:.14em;text-transform:uppercase;color:#b06">Frankly Test Lab</div><h1 style="font-size:23px;margin:8px 0 4px;color:#2D0011;letter-spacing:-.3px">Access code</h1><p style="color:#7a5563;font-size:14px;margin:0 0 18px">Enter the code to continue.</p><input id="__flab_in" type="password" style="width:100%;padding:12px 14px;border:1px solid #f0d6e0;border-radius:12px;font-size:16px;box-sizing:border-box" /><div id="__flab_err" style="color:#d8607a;font-size:13px;height:18px;margin-top:6px"></div><button id="__flab_b" style="margin-top:6px;width:100%;padding:12px;border:0;border-radius:12px;background:#2D0011;color:#fff;font-weight:700;font-size:15px;cursor:pointer">Unlock</button></div>';
    document.body.appendChild(o);
    var i=o.querySelector('#__flab_in'), b=o.querySelector('#__flab_b'), e=o.querySelector('#__flab_err');
    function go(){ var v=''; try{ v=btoa(i.value); }catch(x){ v=''; } if(v===OK){ try{ sessionStorage.setItem('flab_ok','1'); }catch(x){} o.remove(); } else { e.textContent='Wrong code'; i.value=''; i.focus(); } }
    b.onclick=go; i.addEventListener('keydown',function(ev){ if(ev.key==='Enter') go(); }); i.focus();
  }
  if(document.readyState==='loading') document.addEventListener('DOMContentLoaded',mount); else mount();
})();</script>"""

GATE_SNIPPET = GATE_TEMPLATE.replace("__OKB64__", GATE_CODE_B64)


def inject_gate(html_bytes):
    html = html_bytes.decode("utf-8", "ignore")
    low = html.lower()
    if "__flab_gate" in html:
        html = re.sub(
            r"<script>\(function\(\)\{.*?__flab_gate.*?\}\)\(\);</script>",
            "",
            html,
            flags=re.S,
        )
        low = html.lower()

    idx = low.find("</head>")
    if idx != -1:
        return (html[:idx] + GATE_SNIPPET + html[idx:]).encode("utf-8")

    m = re.search(r"<body[^>]*>", html, re.I)
    if m:
        return (html[: m.end()] + GATE_SNIPPET + html[m.end():]).encode("utf-8")

    return (GATE_SNIPPET + html).encode("utf-8")


def copy_file(src, dst, gated=False):
    if not src.exists():
        raise SystemExit(f"Required upload source missing: {src}")

    dst.parent.mkdir(parents=True, exist_ok=True)
    if gated and src.suffix.lower() in {".html", ".htm"}:
        dst.write_bytes(inject_gate(src.read_bytes()))
    else:
        shutil.copy2(src, dst)
    print(f"{src} -> {dst}")


def build_manifest(root=pathlib.Path(".")):
    """Pure function: return the exact destination relpaths (POSIX, relative to the built
    `site/` root) the build would produce, mapped to their source Path — or None for
    build-generated files (.nojekyll, CNAME). Mirrors main()'s copy steps and writes
    nothing. Used by run-local-site-qa's boundary check to diff intended vs actual output.

    Keep this in lockstep with main(): if main()'s copy set changes, update this too.
    """
    manifest = {}
    manifest["index.html"] = root / ENTRY_FILE
    for page in UPLOADABLE_HTML:
        manifest[page.as_posix()] = root / page
    for static_file in STATIC_FILES:
        src = root / static_file
        if src.exists():
            manifest[static_file.as_posix()] = src
    tools_dir = root / "assets" / "tools"
    if tools_dir.exists():
        for src in sorted(tools_dir.glob("*.png")):
            manifest[src.relative_to(root).as_posix()] = src
    # Design-reference assets belong to the gated frankly-brand-reference.html page.
    design_ref_dir = root / "assets" / "design-reference"
    if design_ref_dir.exists():
        for src in sorted(design_ref_dir.iterdir()):
            if src.is_file():
                manifest[src.relative_to(root).as_posix()] = src
    # Instore sales guide v3 media (run 20261207-instore-salgsguide-v3, round 3): the object
    # films, their posters and the 1080p explainer, served next to the page instead of inline.
    guide_dir = root / "assets" / "instore-guide"
    if guide_dir.exists():
        for src in sorted(guide_dir.iterdir()):
            if src.is_file():
                manifest[src.relative_to(root).as_posix()] = src
    # Partner logos — the support widget's signup screen names the shops that sell
    # Frankly, and the widget loads them by absolute URL so they also resolve when
    # it is embedded on a partner's own site.
    partners_dir = root / "assets" / "partners"
    if partners_dir.exists():
        for src in sorted(partners_dir.iterdir()):
            if src.is_file():
                manifest[src.relative_to(root).as_posix()] = src
    # Team portraits — the widget shows the people who answer the phone.
    team_dir = root / "assets" / "team"
    if team_dir.exists():
        for src in sorted(team_dir.iterdir()):
            if src.is_file():
                manifest[src.relative_to(root).as_posix()] = src
    journal_dir = root / "journal"
    if journal_dir.exists():
        for src in sorted(journal_dir.rglob("*")):
            if src.is_dir():
                continue
            manifest[src.relative_to(root).as_posix()] = src
    # Effekt-lab: main()'s copy loop rglob-copies the whole effekt-lab/ tree, so the manifest
    # must account for it too (lockstep with main()). Missing here since origin added effekt-lab
    # without updating build_manifest → manifestBoundary count-mismatch. (2026-07-24 fix.)
    lab_dir = root / "effekt-lab"
    if lab_dir.exists():
        for src in sorted(lab_dir.rglob("*")):
            if src.is_dir():
                continue
            manifest[src.relative_to(root).as_posix()] = src
    # Marketing Engine status surface — same directory-page shape as effekt-lab:
    # main() rglob-copies the whole marketing/ tree, so the manifest must too, or
    # manifestBoundary count-mismatches (the exact 2026-07-24 effekt-lab bug above).
    # Its data is an INLINE snapshot inside index.html; there is deliberately no
    # marketing/data/ folder (check_upload_boundary.py hard-fails on any .json whose
    # parent dir is named "data"), and no generator script lives in the tree either —
    # scripts/build-marketing-snapshot.py stays in scripts/, which is never copied.
    marketing_dir = root / "marketing"
    if marketing_dir.exists():
        for src in sorted(marketing_dir.rglob("*")):
            if src.is_dir():
                continue
            manifest[src.relative_to(root).as_posix()] = src
    # GreenMind In-Store prototype (Mickey's build, Lab 2026-12-08) — same directory-page
    # shape as effekt-lab/marketing: main() rglob-copies the whole instore/ tree (HTML gated,
    # images/fonts verbatim), so the manifest must too. KEEP IN LOCKSTEP with main().
    # slack-link.js (Slack workflow link -> #partners) is in the tree: Jonas approved it in chat
    # 2026-12-08 knowing the repo is public (backlog card instore-slack-webhook-public-20261208).
    instore_dir = root / "instore"
    if instore_dir.exists():
        for src in sorted(instore_dir.rglob("*")):
            if src.is_dir():
                continue
            manifest[src.relative_to(root).as_posix()] = src
    manifest[".nojekyll"] = None
    domain = os.environ.get("SITE_DOMAIN", "").strip()
    if not domain and (root / "CNAME").exists():
        domain = (root / "CNAME").read_text(encoding="utf-8").strip()
    if domain:
        manifest["CNAME"] = None
    return manifest


def _robots_disallow_paths(site_dir):
    robots = site_dir / "robots.txt"
    paths = set()
    if robots.exists():
        for line in robots.read_text(encoding="utf-8").splitlines():
            if line.strip().lower().startswith("disallow:"):
                value = line.split(":", 1)[1].strip()
                if value:
                    paths.add(value)
    return paths


def _sitemap_paths(site_dir):
    sitemap = site_dir / "sitemap.xml"
    paths = set()
    if sitemap.exists():
        for loc in re.findall(r"<loc>\s*(.*?)\s*</loc>", sitemap.read_text(encoding="utf-8"), re.I | re.S):
            path = re.sub(r"^[a-z]+://[^/]+", "", loc.strip())
            path = path.split("?", 1)[0].split("#", 1)[0].lstrip("/")
            paths.add(path or "index.html")
    return paths


def _has_noindex(text):
    return bool(re.search(r'<meta\s+name=["\']robots["\']\s+content=["\'][^"\']*noindex', text, re.I))


def _is_disallowed(rel, disallow_paths):
    candidate = "/" + rel
    for directive in disallow_paths:
        if directive.endswith("/"):
            if candidate.startswith(directive):
                return True
        elif candidate == directive:
            return True
    return False


def assert_gate_posture(site_dir, gated_rel):
    """Fail-closed post-build check on the built ./site tree:
      (a) every gated output carries the preview curtain (__flab_gate + GATE_CODE_B64);
      (b) every gated non-sitemap page is robots-Disallowed OR carries a noindex meta;
      and the public journal/ stays un-gated and indexable.
    Raises SystemExit on any violation so a malformed build never ships.
    """
    disallow = _robots_disallow_paths(site_dir)
    sitemap = _sitemap_paths(site_dir)
    for rel in sorted(gated_rel):
        page = site_dir / rel
        if not page.exists():
            raise SystemExit(f"Gate assertion FAILED: gated page {rel} missing from built site/")
        text = page.read_text(encoding="utf-8", errors="ignore")
        if "__flab_gate" not in text or GATE_CODE_B64 not in text:
            raise SystemExit(f"Gate assertion FAILED: {rel} is missing the preview curtain (__flab_gate / GATE_CODE_B64)")
        if rel not in sitemap and not (_is_disallowed(rel, disallow) or _has_noindex(text)):
            raise SystemExit(f"Gate assertion FAILED: gated page {rel} is neither robots-Disallowed nor noindex — it would be crawlable")
    journal_dir = site_dir / "journal"
    if journal_dir.exists():
        for jp in sorted(journal_dir.rglob("*.html")):
            jtext = jp.read_text(encoding="utf-8", errors="ignore")
            rel = jp.relative_to(site_dir).as_posix()
            if "__flab_gate" in jtext:
                raise SystemExit(f"Gate assertion FAILED: journal page {rel} carries the gate curtain (must stay public)")
            if _has_noindex(jtext):
                raise SystemExit(f"Gate assertion FAILED: journal page {rel} is noindex (must stay indexable)")
    print(f"Gate assertion OK: {len(gated_rel)} gated pages curtained + index-blocked; journal public/indexable.")


def assert_shelf_boundary(manifest):
    """The canonical local shelf may describe public, local and archived entries.
    Only active public-lab targets may enter the upload bundle."""
    if not TOOLS_SHELF_FEED.exists():
        raise SystemExit(
            "Shelf boundary FAILED: data/tools-shelf.json mangler; kør sync-site-data-feeds.py først."
        )
    feed = json.loads(TOOLS_SHELF_FEED.read_text(encoding="utf-8"))
    tools = feed.get("tools", [])
    manifest_paths = set(manifest)
    public_targets = {
        str(tool.get("href", "")).split("#", 1)[0]
        for tool in tools
        if tool.get("lane") == "public-lab" and not tool.get("retired")
    }
    local_targets = {
        str(tool.get("href", "")).split("#", 1)[0]
        for tool in tools
        if tool.get("lane") != "public-lab" or tool.get("retired")
    }
    missing = sorted(path for path in public_targets if path not in manifest_paths)
    leaked = sorted(path for path in local_targets if path in manifest_paths)
    retired_runtime = sorted(
        path for path in {"lab-registry.html", "frankly-lab-tools.css", "frankly-lab-tools.js"}
        if path in manifest_paths
    )
    index_text = ENTRY_FILE.read_text(encoding="utf-8")
    if "href=\"lab-registry.html\"" in index_text:
        raise SystemExit("Shelf boundary FAILED: index.html linker stadig til den pensionerede Registry.")
    if missing or leaked or retired_runtime:
        raise SystemExit(
            "Shelf boundary FAILED: "
            f"missing-public={missing}, leaked-local={leaked}, retired-runtime={retired_runtime}"
        )
    print(
        f"Shelf boundary OK: {len(public_targets)} public-lab targets present; "
        f"{len(local_targets)} local/retired targets excluded."
    )


def main():
    if not ENTRY_FILE.exists():
        raise SystemExit("index.html is required as the uploadable test-site entry.")

    manifest = build_manifest()
    assert_shelf_boundary(manifest)

    if SITE_DIR.exists():
        shutil.rmtree(SITE_DIR)
    SITE_DIR.mkdir(parents=True, exist_ok=True)

    copy_file(ENTRY_FILE, SITE_DIR / "index.html", gated=True)

    for page in UPLOADABLE_HTML:
        copy_file(page, SITE_DIR / page, gated=True)

    for static_file in STATIC_FILES:
        if static_file.exists():
            copy_file(static_file, SITE_DIR / static_file)

    # Tool object renders (Frankly 3D objects used as card thumbnails).
    tools_dir = pathlib.Path("assets/tools")
    if tools_dir.exists():
        for src in sorted(tools_dir.glob("*.png")):
            copy_file(src, SITE_DIR / src)

    # Design-reference assets — belong to the gated frankly-brand-reference.html page.
    design_ref_dir = pathlib.Path("assets/design-reference")
    if design_ref_dir.exists():
        for src in sorted(design_ref_dir.iterdir()):
            if src.is_file():
                copy_file(src, SITE_DIR / src)

    # Instore sales guide v3 media — films, posters, 1080p explainer (see build_manifest).
    guide_dir = pathlib.Path("assets/instore-guide")
    if guide_dir.exists():
        for src in sorted(guide_dir.iterdir()):
            if src.is_file():
                copy_file(src, SITE_DIR / src)

    # Partner logos — used by the support widget's signup screen (see build_manifest).
    partners_dir = pathlib.Path("assets/partners")
    if partners_dir.exists():
        for src in sorted(partners_dir.iterdir()):
            if src.is_file():
                copy_file(src, SITE_DIR / src)

    # Team portraits — used by the support widget (see build_manifest).
    team_dir = pathlib.Path("assets/team")
    if team_dir.exists():
        for src in sorted(team_dir.iterdir()):
            if src.is_file():
                copy_file(src, SITE_DIR / src)

    # Journal (Frankly blog suite) — copy the whole directory tree.
    # The Journal is the one PUBLIC surface of the Lab: pages are NOT gated and
    # are indexable (see robots.txt + sitemap.xml). Images and fonts copy verbatim.
    journal_dir = pathlib.Path("journal")
    if journal_dir.exists():
        journal_pages = 0
        for src in sorted(journal_dir.rglob("*")):
            if src.is_dir():
                continue
            is_html = src.suffix.lower() in {".html", ".htm"}
            copy_file(src, SITE_DIR / src, gated=False)
            if is_html:
                journal_pages += 1
        print(f"journal/ -> {journal_pages} public page(s) + assets")

    # Effekt-lab (motion/effect showcase) — copy the whole tree; HTML is gated
    # like the other Lab tools (the gate no-ops inside iframes, so the gallery's
    # embedded effects still play once the gallery itself is unlocked).
    lab_dir = pathlib.Path("effekt-lab")
    if lab_dir.exists():
        lab_pages = 0
        for src in sorted(lab_dir.rglob("*")):
            if src.is_dir():
                continue
            is_html = src.suffix.lower() in {".html", ".htm"}
            copy_file(src, SITE_DIR / src, gated=is_html)
            if is_html:
                lab_pages += 1
        print(f"effekt-lab/ -> {lab_pages} page(s) + assets")

    # Marketing Engine status surface — copy the whole tree; HTML is gated like the
    # other Lab surfaces. The page is also noindex and robots-Disallowed (/marketing/).
    # KEEP IN LOCKSTEP with the matching block in build_manifest() above — adding a
    # directory to only one of the two is what caused the 2026-07-24 effekt-lab
    # manifestBoundary count-mismatch.
    marketing_dir = pathlib.Path("marketing")
    if marketing_dir.exists():
        marketing_pages = 0
        for src in sorted(marketing_dir.rglob("*")):
            if src.is_dir():
                continue
            is_html = src.suffix.lower() in {".html", ".htm"}
            copy_file(src, SITE_DIR / src, gated=is_html)
            if is_html:
                marketing_pages += 1
        print(f"marketing/ -> {marketing_pages} page(s) + assets")

    # GreenMind In-Store prototype — copy the whole tree; HTML is gated, noindex and
    # robots-Disallowed (/instore/). KEEP IN LOCKSTEP with build_manifest() above.
    instore_dir = pathlib.Path("instore")
    instore_html = set()
    if instore_dir.exists():
        for src in sorted(instore_dir.rglob("*")):
            if src.is_dir():
                continue
            is_html = src.suffix.lower() in {".html", ".htm"}
            copy_file(src, SITE_DIR / src, gated=is_html)
            if is_html:
                instore_html.add(src.as_posix())
        print(f"instore/ -> {len(instore_html)} page(s) + assets")

    (SITE_DIR / ".nojekyll").write_text("", encoding="utf-8")
    domain = os.environ.get("SITE_DOMAIN", "").strip()
    if not domain and pathlib.Path("CNAME").exists():
        domain = pathlib.Path("CNAME").read_text(encoding="utf-8").strip()
    if domain:
        (SITE_DIR / "CNAME").write_text(domain + "\n", encoding="utf-8")

    gated_rel = {ENTRY_FILE.as_posix()} | {p.as_posix() for p in UPLOADABLE_HTML} | instore_html
    assert_gate_posture(SITE_DIR, gated_rel)

    print(
        "Built uploadable test bundle with 1 entry page, "
        f"{len(UPLOADABLE_HTML)} allowlisted HTML page(s), no internal operating surfaces "
        "and only Jonas-approved preview scopes beyond Lab tools."
    )


if __name__ == "__main__":
    main()
