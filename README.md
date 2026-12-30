# seeds

Starter corpus for the yadgar seeder (seeds plan SD2, ADR-1707, ADR-1710).
SYSTEM content is not here: it is chart files in the seeder chart (ADR-1618).

## Layout

```
content/<module>/<key>.md     YAML front-matter, then the body
content/dashboards/<key>.json a JSON object
manifest.json                 built: out/manifest.json, inside the image at /seeds/manifest.json
Containerfile                 FROM scratch + /seeds-export + /seeds
```

Modules and their required front-matter fields:

| Module       | Directory             | Required fields           | Seed key                |
| ------------ | --------------------- | ------------------------- | ----------------------- |
| agent-prompt | `content/prompts/`    | `kind`, `name`, `purpose` | `starter/<kind>/<name>` |
| block        | `content/blocks/`     | none                      | `starter/<key>`         |
| wiki         | `content/wiki/`       | `title`                   | `starter/<key>`         |
| memory       | `content/memory/`     | none                      | `starter/<key>`         |
| viz          | `content/dashboards/` | `name`                    | `starter/<key>`         |

`<key>` is the optional `key:` field, else the path under the module
directory without its extension. It matches `^[a-z0-9][a-z0-9._/-]{0,95}$`.
`kind` is `pattern` or `discipline`. `content/prompts/ask/` and
`content/system/` are refused. Files named `contract` or `capture-routing`
are SYSTEM and are refused.

## Commands

- `make check` validates `content/`.
- `make check-release` also needs the `review-pr` pattern. Run it before
  the first `v*` tag.
- `make build` writes `out/manifest.json` (`"format": 1`, per module the
  files and their SHA-256) and fails if one module is over 3,670,016 bytes
  (ADR-1708).
- `make test` runs `scripts/tests/` (pytest, and `test_export.sh`, which needs
  `cargo`).

## Image

A `v*` tag runs the shared `ci-release` workflow, which publishes
`ghcr.io/yadgarhq/seeds` by digest and signs it with cosign (keyless).
`docker run <image> /out` copies `/seeds` into `/out` as UID 65532.
