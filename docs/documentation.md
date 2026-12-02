# Building and publishing documentation

The Sphinx configuration, Makefile, navigation and Pages workflow are adapted from
the [Module 6 starter](https://github.com/LabSoft-AI/Agentic-SDLC-Software-Factory-2026-11-16/tree/chore/track-bagi002-module-1/modules/module-6-project/starter).
Markdown uses MyST and the site uses the Wagtail theme. Existing SVG diagrams are
included; PlantUML sources remain next to them for maintenance.

## Local build

At the repository root, in Bash:

```bash
python3 -m venv .venv-docs
.venv-docs/bin/python -m pip install -r docs/requirements.txt
.venv-docs/bin/python -m sphinx -n -W --keep-going -b html docs docs/_build/html
.venv-docs/bin/python -m http.server 8000 --directory docs/_build/html
```

Open <http://localhost:8000>. Warnings fail the build. Generated HTML is not committed.
On Windows PowerShell use `python` and `.venv-docs/Scripts/python.exe` instead.

The website overview includes the root README, so it has a single maintained source.
Navigation includes all 12 architecture chapters and all three story bundles.

## GitHub Pages

In repository **Settings → Pages → Build and deployment**, select **GitHub Actions**.
The Documentation workflow builds on pushes to `main` and `feature/final-project`,
on pull requests to `main`, and on manual dispatch. Only a successful run on `main`
deploys to the `github-pages` environment. Feature-branch builds validate the site
without replacing the published main-branch documentation.

After the documentation change is reviewed and merged, inspect that workflow's
deployment URL. The intended URL is
<https://srdjanv375.github.io/agentic-sdlc-srdjan-vujadinovic/>.
A local build does not mean the site has been deployed. If Pages is not enabled,
enable it and rerun the failed deployment or dispatch the workflow on `main`.

Application CI is separate and remains enabled for every push. The documentation
workflow grants deployment permissions only to its deployment job.
