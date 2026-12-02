# Build a CubeSat – Documentation

Documentation for the Build a CubeSat (BAC) project: the source of the docs site, [docs.buildacubesat.space](https://docs.buildacubesat.space), and the document templates the other repositories use.

The site is being filled ahead of the Dev Kit v1 release. A page that is not written yet says so.

Subscribe to the [YouTube channel](https://www.youtube.com/@buildacubesat) for progress updates and [join the Discord](https://bac.page/discord) for current discussions.

## Repository Layout

| Path | Holds |
| --- | --- |
| `docs/` | The pages of the site, in Markdown |
| `data/values.toml` | Values that more than one page uses: links, repositories, status labels, fastener lengths and torques |
| `data/boards.toml` | The boards that have a page of their own, with their folder in bac-hardware |
| `data/dev-kit.toml` | What ships in the Dev Kit, for the In the Box page; a board takes its revision and status from its board page |
| `main.py` | The macros that bring those values into the pages, and the code that finds each board's newest release summary |
| `mkdocs.yml` | The configuration of the site and its navigation |
| `overrides/` | The BAC symbol, as the icon in the site header; three theme partials (eyebrow above the title, Lucide date icons, one-line footer) |
| `ext/` | Not in git: the checkout of bac-hardware that pages pull text from, and `ext/boards/`, the release summaries as the build prepares them |
| `templates/` | Templates for board READMEs, release summaries, and fabrication and assembly instructions |
| `content/` | Working files of the video episodes |
| `production/` | Quality control material |
| `store/` | The Dev Kit v1 product sheet |
| `archive/` | Superseded documents |

## Building the Site

The site is built with [Zensical](https://zensical.org), the successor of Material for MkDocs; it reads `mkdocs.yml` in the MkDocs format. [uv](https://docs.astral.sh/uv/) manages the environment.

```sh
uv run zensical serve            # preview on http://localhost:8000
uv run zensical build --strict   # the build the workflow runs; a broken link or a failing macro stops it
```

A pull request builds the site as a check. A push to `main` builds it and publishes it, and so does a nightly run, which picks up what changed in bac-hardware.

Some pages pull text in from bac-hardware. The build looks for that repository at `ext/bac-hardware`; link your checkout there once:

```sh
mkdir -p ext && ln -sfn ~/bac/bac-hardware-main ext/bac-hardware
```

## Writing Pages

- Headings in Title Case, American spelling, no emoji – the conventions of the [BAC Project & Tooling Guide](https://github.com/buildacubesat/bac-design/blob/main/guides/bac-project-and-tooling-guide.md) apply to every page.
- Link into the repositories; do not copy from them. A board's README and its release notes are the authority on that board.
- A value that more than one page uses goes into `data/values.toml` and reaches the pages through a macro.
- A page that is not written yet carries the `stub` macro with what it will hold.
- Text that belongs to a board stays in its folder in bac-hardware and is pulled in with a snippet line, such as `--8<-- "README.md:board-index"` for a marked section. Such text uses full URLs, because a relative link breaks once the text is shown here.
- A board page under `docs/reference/boards/` shows the release summary of the board's newest revision, `releases/vXrX.md` in its folder. The build finds the newest one, so a new release needs no change here. A new board needs three things: an entry in `data/boards.toml`, a page (copy an existing one and change the two names) and a line in the navigation of `mkdocs.yml`.
- A status label is written with the `status` macro, such as `{{ status("TESTING") }}`: it renders the chip of its state (shape, color, word) and stops the build on an unknown label.
- Callouts use the admonition kinds `note`, `tip`, `warning` and `danger`; they render as info, pass, caution and alarm in the colors of the Interface Design Guide.

Three things under `docs/` and `overrides/` are copies and are not edited here:

- `docs/stylesheets/tokens.css` is generated from the design tokens in [bac-design](https://github.com/buildacubesat/bac-design) by `bac-design-tokens` in [bac-utils](https://github.com/buildacubesat/bac-utils): `uv run --no-sync bac-design-tokens --export ../bac-docs/docs/stylesheets/tokens.css --self-hosted-fonts`.
- `docs/assets/fonts/` holds Nunito Sans and IBM Plex Mono from bac-design, each under the SIL Open Font License, with the license texts beside them.
- `overrides/.icons/bac/symbol.svg` is the BAC symbol from bac-design.

The three files in `overrides/partials/` are the theme's own partials with small changes, each named in its first line; compare them with the theme's after a Zensical update.

## Contributing

Contributions are welcome – see [CONTRIBUTING.md](CONTRIBUTING.md) for how changes land and the sign-off every commit needs. Everyone in BAC's spaces follows the [BAC Code of Conduct](https://bac.page/conduct).

## License

The documentation in this repository is licensed under [CC BY-SA 4.0](LICENSE). Documentation that ships with a design lives in that design's repository and follows its license. The code that builds the site, `main.py` and `pyproject.toml`, is licensed under the MIT License.

Copyright (c) 2025–2026 nihil.space GmbH and Build a CubeSat contributors.

The Build a CubeSat and Rocinante names and logos are not covered by this license; see the [BAC Trademark Policy](https://github.com/buildacubesat/bac-design/blob/main/guides/bac-trademark-policy.md). The fonts in `docs/assets/fonts/` keep their own license, the SIL Open Font License 1.1.
