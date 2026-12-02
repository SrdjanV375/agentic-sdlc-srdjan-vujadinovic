"""Sphinx configuration adapted from the Module 6 course starter."""

project = "CQRS Booking"
copyright = "2026, Srdjan Vujadinovic"
author = "Srdjan Vujadinovic"
release = "0.1.0"
extensions = ["sphinx_wagtail_theme", "myst_parser", "sphinx_new_tab_link"]
new_tab_link_show_external_link_icon = True
exclude_patterns = ["_build", "Thumbs.db", ".DS_Store"]
html_theme = "sphinx_wagtail_theme"
html_theme_options = {
    "project_name": project,
    "github_url": ("https://github.com/SrdjanV375/agentic-sdlc-srdjan-vujadinovic"),
    "footer_links": "",
}
html_show_copyright = True
html_show_sphinx = False
myst_enable_extensions = ["colon_fence", "deflist", "tasklist"]
myst_heading_anchors = 6
