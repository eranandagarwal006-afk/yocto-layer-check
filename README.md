# yocto-layer-check

Scan a Yocto layer for common hygiene issues that break sstate reuse,
reproducibility and clean builds. Python 3 standard library only, no install.

## What it checks

- Volatile variables `${DATE}`, `${TIME}`, `${DATETIME}`, `${SRCDATE}` in recipes/appends
- `SRCREV` using `AUTOREV` (unpinned source revision)
- Missing `LICENSE`, or `LICENSE` without `LIC_FILES_CHKSUM`
- `conf/layer.conf` missing, or missing `BBPATH` / `BBFILES` /
  `BBFILE_COLLECTIONS` / `LAYERSERIES_COMPAT`
- `.bbappend` with no matching recipe in the same layer (info only;
  it may legitimately match a recipe from another layer)

## Usage

```bash
python3 yocto_layer_check.py /path/to/meta-mylayer
python3 yocto_layer_check.py --format json /path/to/meta-mylayer
```

Exit codes: `0` clean (info notes allowed), `1` warnings/errors found,
`2` bad input (not a directory). Suitable as a CI gate.

## Sample output (verified)

Running against the bundled `examples/meta-demo` layer:

```text
$ python3 yocto_layer_check.py examples/meta-demo
Layer: examples/meta-demo  recipes=2 bbappends=1
WARNING examples/meta-demo/recipes-demo/bad/bad_1.0.bb [missing-lic-checksum] LICENSE set but LIC_FILES_CHKSUM missing
WARNING examples/meta-demo/recipes-demo/bad/bad_1.0.bb:3 [autorev] SRCREV uses AUTOREV; pin a fixed revision for reproducible builds
WARNING examples/meta-demo/recipes-demo/bad/bad_1.0.bb:4 [volatile-variable] ${DATE} is volatile; it breaks sstate reuse and reproducibility
INFO    examples/meta-demo/recipes-demo/bad/orphan_%.bbappend [bbappend-no-local-recipe] no recipe matching 'orphan' in this layer (may match another layer)
4 issue(s) found
```

## Tests

```bash
python3 -m unittest discover -s tests -v
```

## Licence

MIT. See [LICENSE](LICENSE).
