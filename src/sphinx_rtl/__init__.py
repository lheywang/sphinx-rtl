# ----------------------------------------------------------------------------
# Author :  l.heywang <leonard.heywang@proton.me>
# Date :    18/09/2026
#
# Brief :   Initialize sphinx to find our module
# ----------------------------------------------------------------------------

# Imports
from sphinx_rtl.nodes import RTLPlaceholderNode
from sphinx_rtl.RTLDomain import RTLDomain
from sphinx_rtl.RTLRender import RTLRenderTransform
from sphinx_rtl.RTLConfig import RTLConfig
from sphinx_rtl.models import ComponentConfig
from sphinx_rtl.directive import RTLAutodocDirective
from sphinx_rtl.callbacks import (
    on_builder_inited,
    on_env_get_outdated,
    on_env_updated,
    on_build_finished,
    on_missing_reference,
)

# Try to fetch the current version
from importlib.metadata import PackageNotFoundError, version

try:
    __version__ = version("sphinx-rtl")
except PackageNotFoundError:
    __version__ = "0.0.0-dev"


# Setup
def setup(app):

    # Add the custom node
    app.add_node(RTLPlaceholderNode)

    # Declare our events
    app.add_event("rtl-pre-analysis")
    app.add_event("rtl-post-analysis")
    app.add_event("rtl-card-rendered")
    app.add_event("rtl-pre-elements-rendered")
    app.add_event("rtl-post-elements-rendered")

    # Add our configuration values
    app.add_config_value("rtl_config", default=RTLConfig(), rebuild="env")
    app.add_config_value("comp_config", default=ComponentConfig(), rebuild="env")

    # Load the extensions
    app.setup_extension("myst_parser")
    app.setup_extension("sphinx_design")
    app.setup_extension("sphinx_copybutton")

    # Add the domain
    app.add_domain(RTLDomain)

    # Register the callbacks
    app.connect("builder-inited", on_builder_inited)
    app.connect("env-get-outdated", on_env_get_outdated)
    app.connect("env-updated", on_env_updated)
    app.connect("build-finished", on_build_finished)
    app.connect("missing-reference", on_missing_reference)

    # Add the post transform
    app.add_post_transform(RTLRenderTransform)

    # Add the custom CSS file
    app.add_css_file("rtl.css")

    # Add the name and aliases
    app.add_directive("rtl-autodoc", RTLAutodocDirective)
    app.add_directive("vhdl-autodoc", RTLAutodocDirective)
    app.add_directive("sv-autodoc", RTLAutodocDirective)

    # Return
    return {
        "version": __version__,
        "parallel_read_safe": True,
        "parallel_write_safe": True,
    }
