# ----------------------------------------------------------------------------
# Author :  l.heywang <leonard.heywang@proton.me>
# Date :    13/12/2026
#
# Brief :   Render the Hierarchy section of the page.
# ----------------------------------------------------------------------------

# Imports
from collections import Counter
from docutils import nodes

from sphinx_rtl.models import Component, Signal
from sphinx_rtl.RTLRender.helpers import (
    BadgeColor,
    render_badge,
    render_dropdown,
    use_ref,
    render_bullet_list,
)


# Class
class HierarchyRTLRender:
    """
    Define the renderer for the Hierarchy block.
    """

    def __init__(self, parent):
        """
        Init the class. The parent must be a reference to the parent class 'self'.
        Used to access variables within the root.
        """
        self.parent = parent

    def render(self, root: nodes.section, comp: Component) -> None:
        """
        Render the component modules.
        """

        # Do we have anything to render ?
        if (len(comp.parents) == 0) and (len(comp.modules) == 0):
            return

        # Fetch all the components for it
        all_components: dict[str, Component] = getattr(self.parent, "components", {})
        direct_children = Counter(mod.entity for mod in comp.modules if mod.entity)

        if not comp.parents and not direct_children:
            return

        section = self.parent.create_section(
            root, "Hierarchy", comp.file.name.rsplit(".", 1)[0]
        )

        # Header title with parent/child badges
        title = nodes.paragraph()
        title += nodes.Text("Hierarchy")
        title += nodes.inline(" ", " ")
        title += render_badge(
            f"{len(comp.parents)} parent{'s' if len(comp.parents) > 1 else ''}",
            BadgeColor.BLUE,
            outline=True,
        )
        title += nodes.inline(" ", " ")
        title += render_badge(
            f"{len(direct_children)} child{'ren' if len(direct_children) > 1 else ''}",
            BadgeColor.GREEN,
            outline=True,
        )

        dd, body = render_dropdown(title, is_open=True)
        body += self._build_tree(comp, direct_children, all_components)
        section += dd

    def _build_tree(
        self,
        comp: Component,
        direct_children: Counter[str],
        all_components: dict[str, Component],
    ) -> nodes.bullet_list:
        """
        Build a flat 1-hop tree: [parents ('..')] -> current -> [direct children].
        """
        current_ul = render_bullet_list(
            [self._format_node(comp.name, comp.name, True)],
            classes=[] if comp.parents else ["rtl-tree", "sd-m-3"],
        )

        if direct_children:
            child_labels = [
                self._format_node(
                    child_name,
                    child_name,
                )
                for child_name, count in direct_children.items()
            ]
            current_ul[0] += render_bullet_list(child_labels, classes=[])  # type: ignore

        if not comp.parents:
            return current_ul

        parent_labels = [
            self._format_node(p_name, f"{p_name}") for p_name in comp.parents
        ]
        root_ul = render_bullet_list(parent_labels, classes=["rtl-tree", "sd-m-3"])
        root_ul[0] += current_ul  # type: ignore
        return root_ul

    def _format_node(
        self,
        target: str,
        display: str,
        is_current: bool = False,
    ) -> nodes.paragraph:
        """
        Format a single node label with badges and cross-references.
        """
        inline_nodes = nodes.paragraph()

        if is_current:
            inline_nodes += render_badge(display, BadgeColor.BLUE, outline=False)
        else:
            inline_nodes += use_ref(
                "",
                target,
                "",
                render_badge(display, BadgeColor.CYAN, outline=True),
                False,
            )

        return inline_nodes
