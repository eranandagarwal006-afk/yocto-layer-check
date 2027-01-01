#!/usr/bin/env python3
"""Scan a Yocto layer for common hygiene issues. Stdlib only."""
import argparse, json, re, sys
from pathlib import Path

VOLATILE = ("DATE", "TIME", "DATETIME", "SRCDATE")
ISSUES = []

def add(level, path, line, code, msg):
    ISSUES.append({"level": level, "file": str(path), "line": line, "code": code, "message": msg})

def read(p):
    try:
        return p.read_text(encoding="utf-8", errors="replace")
    except OSError as e:
        add("error", p, 0, "read-error", str(e)); return ""

def check_layer_conf(root):
    conf = root / "conf" / "layer.conf"
    if not conf.is_file():
        add("error", conf, 0, "missing-layer-conf", "conf/layer.conf not found; is this a Yocto layer?")
        return
    text = read(conf)
    for var, code in [("BBPATH","missing-bbpath"),("BBFILES","missing-bbfiles"),
                      ("BBFILE_COLLECTIONS","missing-collections"),
                      ("LAYERSERIES_COMPAT","missing-layerseries")]:
        if not re.search(rf"^\s*{var}(_\w+)?\s*[:?+.]?=", text, re.M):
            add("warning", conf, 0, code, f"{var} not set in layer.conf")

def check_recipe(p):
    text = read(p); lines = text.splitlines()
    for i, line in enumerate(lines, 1):
        if line.lstrip().startswith("#"):
            continue
        for v in VOLATILE:
            if re.search(rf"\$\{{{v}\}}", line):
                add("warning", p, i, "volatile-variable",
                    f"${{{v}}} is volatile; it breaks sstate reuse and reproducibility")
        if re.search(r"SRCREV\s*[:?+.]?=\s*.*AUTOREV", line):
            add("warning", p, i, "autorev",
                "SRCREV uses AUTOREV; pin a fixed revision for reproducible builds")
    if p.suffix == ".bb":
        lic = re.search(r'^\s*LICENSE\s*[:?+]?=\s*"?([^"\n]*)', text, re.M)
        if not lic:
            add("warning", p, 0, "missing-license", "LICENSE not set")
        elif lic.group(1).strip() not in ("CLOSED", "") and "LIC_FILES_CHKSUM" not in text:
            add("warning", p, 0, "missing-lic-checksum",
                "LICENSE set but LIC_FILES_CHKSUM missing")

def check_bbappend(root, appends, recipes):
    names = [r.name for r in recipes]
    for a in appends:
        base = re.sub(r"(_%|_[0-9][^_]*)?\.bbappend$", "", a.name)
        if not any(n == base + ".bb" or n.startswith(base + "_") for n in names):
            add("info", a, 0, "bbappend-no-local-recipe",
                f"no recipe matching '{base}' in this layer (may match another layer)")

def scan(root):
    ISSUES.clear()
    check_layer_conf(root)
    recipes = sorted(root.rglob("*.bb")); appends = sorted(root.rglob("*.bbappend"))
    for p in recipes + appends:
        check_recipe(p)
    check_bbappend(root, appends, recipes)
    return {"layer": str(root), "recipes": len(recipes), "bbappends": len(appends),
            "issues": sorted(ISSUES, key=lambda x: (x["file"], x["line"], x["code"]))}

def main(argv=None):
    ap = argparse.ArgumentParser(description="Scan a Yocto layer for common hygiene issues.")
    ap.add_argument("layer", help="path to layer directory (contains conf/layer.conf)")
    ap.add_argument("--format", choices=("text", "json"), default="text")
    args = ap.parse_args(argv)
    root = Path(args.layer)
    if not root.is_dir():
        print(f"error: '{args.layer}' is not a directory", file=sys.stderr); return 2
    result = scan(root)
    if args.format == "json":
        print(json.dumps(result, indent=2))
    else:
        print(f"Layer: {result['layer']}  recipes={result['recipes']} bbappends={result['bbappends']}")
        for i in result["issues"]:
            loc = f"{i['file']}:{i['line']}" if i["line"] else i["file"]
            print(f"{i['level'].upper():7} {loc} [{i['code']}] {i['message']}")
        n = len(result["issues"])
        print(f"{n} issue(s) found" if n else "No issues found. Clean layer.")
    return 1 if any(i["level"] in ("error", "warning") for i in result["issues"]) else 0

if __name__ == "__main__":
    raise SystemExit(main())
