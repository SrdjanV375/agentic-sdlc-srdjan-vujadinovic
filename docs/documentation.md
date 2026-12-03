# Building and publishing documentation

The Sphinx configuration, Makefile, navigation and Pages workflow are adapted from
the [Module 6 starter](https://github.com/LabSoft-AI/Agentic-SDLC-Software-Factory-2026-11-16/tree/main/modules/module-6-project/starter).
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
Navigation includes all 12 architecture chapters and all five story bundles, orchestrator usage and verification evidence.

## GitHub Pages

In repository **Settings → Pages → Build and deployment**, select **GitHub Actions**.
The Documentation workflow reacts to README, documentation and its own workflow
changes on `main` and `feature/final-project`, to matching pull requests targeting
`main`, and to manual dispatch. Both named branches can deploy after a successful
build. Pull requests never deploy.

During Module 6 review the project branch publishes the review documentation at
<https://srdjanv375.github.io/agentic-sdlc-srdjan-vujadinovic/>.
This is one shared site: the latest successful deployment replaces the previous
version. The deployed `build-revision.txt` records the source commit.

The `github-pages` environment must allow deployment from the project branch.
When selected-branch policies are enabled, add `feature/final-project` alongside
`main` without removing other protection rules. Required reviewers, if configured,
must approve the deployment in GitHub Actions.

After the project is merged, remove `feature/final-project` from the workflow's
push branches, deployment condition and environment branch policy, leaving `main`
as the publication source. No merge is required for the initial review website.

Inspect the Documentation workflow's deploy job and open its environment URL.
A successful build alone does not establish publication. Verify that the public
`build-revision.txt` matches the intended commit and that the overview, architecture
chapters, diagrams and story pages load.

Application CI is separate and remains enabled for every push. The documentation
workflow grants deployment permissions only to its deployment job.
