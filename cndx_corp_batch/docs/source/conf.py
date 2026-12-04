# Configuration file for the Sphinx documentation builder.
#
# For the full list of built-in configuration values, see the documentation:
# https://www.sphinx-doc.org/en/master/usage/configuration.html

import os
import sys

current_dir = os.path.abspath(os.path.dirname(__file__))

project_root = os.path.abspath(os.path.join(current_dir, "..", ".."))

sys.path.insert(0, project_root)

sys.path.insert(0, os.path.abspath(os.path.join(project_root, "..")))

# -- Project information -----------------------------------------------------
# https://www.sphinx-doc.org/en/master/usage/configuration.html#project-information

project = "cndx_corp_batch"
copyright = "2026, cndx"
author = "cndx"
release = "1.0.0"

# -- General configuration ---------------------------------------------------
# https://www.sphinx-doc.org/en/master/usage/configuration.html#general-configuration

extensions = ["sphinx.ext.autodoc", "sphinx.ext.autosummary", "sphinx.ext.napoleon"]


html_theme_options = {}

autosummary_generate = True

templates_path = ["_templates"]
exclude_patterns = []

autodoc_mock_imports = [
    "config",
    "context",
]

autodoc_default_options = {
    "members": True,  # クラス内の関数や変数を含める
    "undoc-members": True,  # Docstringがない関数も含める
    "show-inheritance": True,  # 継承関係を表示する
    "inherited-members": False,  # 親クラスから継承したメソッドも含める
    "special-members": "__init__",  # __init__ メソッドも含める
}


# -- Options for HTML output -------------------------------------------------
# https://www.sphinx-doc.org/en/master/usage/configuration.html#options-for-html-output

html_theme = "furo"
html_static_path = ["_static"]
