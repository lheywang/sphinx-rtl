# ----------------------------------------------------------------------------
# Author :  l.heywang <leonard.heywang@proton.me>
# Date :    09/10/2026
#
# Brief :   Handle the config for our rendering pass
# ----------------------------------------------------------------------------

# Imports
import traceback
from graphlib import CycleError, TopologicalSorter
from sphinx.util import logging
from sphinx._cli.util.colour import bold, blue, yellow
from sphinx.application import Sphinx
from sphinx.environment import BuildEnvironment
from sphinx_rtl.models import Component, RTLConfig
import time

from .modules import (
    infer_assigns,
    infer_clocks,
    infer_groups,
    infer_type,
    infer_polarity,
    infer_process,
    infer_resets,
    infer_vendors,
    infer_submodules,
    infer_clocksdomains,
)

from .common import bind_modports, clean, bind_libraries

# Configure the logger
logger = logging.getLogger(__name__)


# Class
class RTLAnalyse:
    """
    Handle the analyse of the different components within the project.
    """

    # --------------------------------------------------------------------------------
    # PUBLIC FUNCTIONS
    # --------------------------------------------------------------------------------

    def __init__(self, app: Sphinx | None, env: BuildEnvironment | None):
        """
        Build the analyse class.
        """

        # Fetch the sphinx elements
        self.app = app
        self.env = env

    def analyse(self, components: dict[str, Component]):
        """
        Launch the analysis of the different components, following the best order to ensure no elements will be forgotten.
        """

        # First, logs.
        logger.info(
            bold(
                f"[INFO] Running analysis for {len(components)} component{"s" if len(components) > 1 else ""}"
            )
        )

        # Emit an event before doing anything
        if self.app is not None:
            self.app.emit("rtl-pre-analysis", self.app, self.env, components)

        # Then, build the component internal dict
        component_order = self._sort(components)

        # Iterating over the components
        for component in component_order:

            try:
                target = components.get(component)
                if target is not None:
                    output = self._advanced_analyse_component(target, components)
                    output = bind_libraries(output)
                    components[component] = clean(output)
                else:
                    if component:
                        logger.warning(
                            f"Could not fetch a component ({component}) from the global dict. Ignoring analysis for it."
                        )
            except KeyError as e:
                logger.error(
                    f"Missing key error while analysing component '{component}': missing attribute/key {e}"
                )
            except Exception as e:
                logger.error(
                    f"Failed to analyse component '{component}': {type(e).__name__} - {e}"
                )
                logger.debug(traceback.format_exc())

        # Do we need to resolve the parents ?
        if any(comp.render.resolveModules == True for comp in components.values()):
            self._resolve_parents(components)

        # Emit an event before returning
        if self.app is not None:
            self.app.emit("rtl-post-analysis", self.app, self.env, components)
        return

    # --------------------------------------------------------------------------------
    # PRIVATE FUNCTIONS
    # --------------------------------------------------------------------------------
    def _sort(self, components: dict[str, Component]) -> list[str]:
        """
        Sort the components to optimize the analysis while ensuring no information will be forgotten.
        """

        # Build the sorter
        sorter = TopologicalSorter()

        # Allocate memory for the output
        order: list[str] = []

        # Build the tree
        for name, component in components.items():

            # Add ourselves as a node.
            sorter.add(name)

            for modules in component.modules:

                # If unknown, let's skip rather than building it.
                if modules.entity not in components:
                    logger.info(
                        yellow(
                            f"[WARN] {component.name}/{modules.entity if modules.entity else modules.name} is missing from the analyzed files. Elements using is will be incomplete."
                        )
                    )
                    continue

                sorter.add(component.name, modules.entity)

        # Fetch the order
        try:
            order = list(sorter.static_order())
        except CycleError as err:
            cycle_chain = " -> ".join(err.args[1])
            logger.error(
                f"Could not determine order due to the cycle error : {cycle_chain}. No module will be analyzed."
            )
            return []

        # Return the elements
        return order

    def _advanced_analyse_component(
        self, component: Component, all: dict[str, Component]
    ) -> Component:
        """
        Perform the analysis from a single component, according the passed configuration element.
        """
        logger.info(bold(f"[INFO] --- Running analysis for {component.name}."))
        ts = time.time()

        cfg: RTLConfig = component.render

        # ------------------------------
        # COMMON ANALYSIS
        # ------------------------------
        self._standard_analyse_component(component, all)

        # ------------------------------
        # INFER IOs
        # ------------------------------
        if cfg.inferIOs:

            # Inferring processes are required for the others to operate properly.
            component = infer_process(component)

            # ------------------------------
            # INFER CLOCKS
            # ------------------------------
            if cfg.inferClocks:
                component = infer_clocks(component)

            # ------------------------------
            # INFER RESETS
            # ------------------------------
            if cfg.inferResets:
                component = infer_resets(component)

            # Finally infer assignments.
            component = infer_assigns(component)

        else:
            if cfg.inferClocks:
                logger.warning(
                    "Could not infer clocks. IO inferring is required for this feature to be available."
                )
            if cfg.inferResets:
                logger.warning(
                    "Could not infer resets. IO inferring is required for this feature to be available."
                )

        # ------------------------------
        # GROUP SIGNALS
        # ------------------------------
        if cfg.inferGroups:
            component = infer_groups(component)

        # ------------------------------
        # INFER POLARITY
        # ------------------------------
        if cfg.inferPolarity:
            component = infer_polarity(component)

        # ------------------------------
        # INFER COMPONENT TYPE
        # ------------------------------
        if cfg.inferType:
            component = infer_type(component)

        # ------------------------------
        # INFER MODULE RESOLUTION
        # ------------------------------
        if cfg.resolveModules:
            component = infer_submodules(component, all)

        # ------------------------------
        # INFER VENDORS
        # ------------------------------
        if cfg.inferVendor:
            component = infer_vendors(component)

            # Re-assigning assigns may be needed then
            component = infer_assigns(component)

        # ------------------------------
        # CLOCK DOMAINS
        # ------------------------------
        if cfg.inferClockDomains:
            component = infer_clocksdomains(component)

        # As the fanout is inferred in different spots, it's easier to
        # clear it AFTER rather than enabling it everywhere ...
        for signal in component.signals:
            signal.fanout = 0
        for port in component.ports:
            port.fanout = 0

        # Final logs
        tt = time.time()
        logger.info(
            blue(
                f"[INFO] Finished analysis for {component.name} in {(tt - ts) * 1000:.1f} ms."
            )
        )
        return component

    def _standard_analyse_component(
        self, component: Component, all: dict[str, Component]
    ) -> Component:
        """
        Perform the standard analyse on the passed component.
        This is not "fancy", but this is required for the system to operate !
        """

        return bind_modports(component)

    def _resolve_parents(self, components: dict[str, Component]) -> None:
        """
        Fill the parents fields from the Components, if needed.
        This enable the hierarchy printing on the pages !
        """

        # All all uniques parents for the modules
        for p_name, p_comp in components.items():

            # is the component enabled ?
            if not p_comp.render.resolveModules:
                continue

            # Build an array of unique children
            unique_childrens = {
                mod.entity
                for mod in p_comp.modules
                if mod.entity and mod.entity in components
            }
            for c_name in unique_childrens:
                components[c_name].parents.append(p_name)

        # Sort them to ensure the system remains deterministic
        for comp in components.values():
            comp.parents.sort()
