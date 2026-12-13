# ----------------------------------------------------------------------------
# Author :  l.heywang <leonard.heywang@proton.me>
# Date :    18/09/2026
#
# Brief :   Define the standard interface between the different parsers for the
#           different supported languages.
# ----------------------------------------------------------------------------

# Imports
import json
import copy
from dataclasses import dataclass, field, fields
from typing import Any, Self
from pprint import pformat
from pathlib import Path
from cattrs import Converter
from collections.abc import Sequence
from .RTLConfig import RTLConfig


# ----------------------------------------------------------------------------
# CLASSES
# ----------------------------------------------------------------------------
@dataclass(slots=True)
class Element:
    """
    Basic config for an element to be defined. Shall not be used as it.
    This ensure that Python will always find these elements in all class, regardless of the type.

    Inherit from : None

    Fields :
        - name :            Store the name of the element.
        - description :     Store the description of the element, typically the comment that is known to be attached for.
        - line :            The line where the definition was found.
    """

    name: str = ""
    description: str = ""
    line: int | tuple[int, int] = -1

    def __iter__(self):
        """
        Enable to iterate over each lists within the dataclasses
        """
        for field in fields(self):
            if isinstance(field, list):
                yield getattr(self, field.name)


@dataclass(slots=True)
class Comment(Element):
    """
    Define a comment object with it's associated metadata.

    Inherit from : Element

    Fields :
        - content : The content of the comment
        - merge_authorized : Is this comment authorized to be merged ?
    """

    content: str = ""
    merge_authorized: bool = True


@dataclass(slots=True)
class Parameter(Element):
    """
    Store the different values for a single parameter (or generic in VHDL) entry.

    Inherit from : Element

    Fields :
        - hdl_type :        The type of the Parameter.
        - hdl_value :       The default value of the parameter (may also be the assigned value if called from a Module class)
        - constant :        Is this element a constant ? Is True, could not be modified from the instantiation.
    """

    hdl_type: str = ""
    hdl_value: str = ""
    constant: bool = False


@dataclass(slots=True)
class Port(Element):
    """
    Store the different values for a single port entry.

    Inherit from : Element

    Fields :
        - direction :       The direction of the port (input, output, inout...)
        - fanout :          How many times this fanout is rode ?
        - hdl_type :        The type of the port, as passed on the file. May be standard or custom ports.
        - hdl_size :        An array of N pairs of size, typically MSB:LSB. Single bit ports are expressed as "0", "0" (or any same value pair)
        - hdl_value :       The default value given for the port.
        - hdl_sync :        The clock to which this port is linked, in both reading and writing. This is inferred by the IR reduction pass.
        - hdl_reset :       The reset port to which this port is linked, in writing only.
        - hdl_polarity :    The level to which this port is sensible. Only inferred by the "name" on it...
        - group :           Inferred by the group selection.
        - pair :            Did we found some ports that can be matched in differential pairs ?
    """

    direction: str = ""
    fanout: int = 0
    hdl_type: str = ""
    hdl_size: list[str] = field(default_factory=list)
    hdl_value: str = ""
    hdl_sync: str = ""
    hdl_reset: str = ""
    hdl_polarity: str = ""
    group: str = ""
    pair: str = ""


@dataclass(slots=True)
class Enum(Element):
    """
    Store the different values for single enumeration (or type in VHDL) entry.

    Inherit from : Element

    Fields :
        - type :            Is there an attached type to it ?
        - values :          The different elaboration resolved values for the enum.
        - members :         The different members to be available on the file for this enum.
    """

    hdl_type: str = ""
    values: list[str] = field(default_factory=list)
    members: list[str] = field(default_factory=list)


@dataclass(slots=True)
class Import(Element):
    """
    Store the different values for a single import (Verilog Only) entry.

    Inherit from : Element

    Fields :
        - library :         The name of the element to be imported.
        - element :         The name of the element to be imported within the provided library.
    """

    library: str = ""
    element: list[str] = field(default_factory=list)


@dataclass(slots=True)
class Signal(Port):
    """
    Store the different values for a single single reg / wire (or signal in VHDL) entry.

    Inherit from : Port

    Fields :
        isImplicit :        Was this signal declared by the user or by some superior entity ?
    """

    isImplicit: bool = False


@dataclass(slots=True)
class Assignment(Element):
    """
    Store a constant assignment for a variable.

    Inherit from : Element

    Fields :
        - target :          The target signal name to be assigned.
        - source :          The list of the source signals to be involved into this assignment.
        - isComb :          Indicate that this assignment include more than a source, meaning the assignment require combinatorial logic. This will be evaluated for the output type.
    """

    target: str = ""
    source: list[str] = field(default_factory=list)
    isComb: bool = True


@dataclass(slots=True)
class Process(Element):
    """
    Store the different values for a single process / alway entry.

    Inherit from : Element

    Fields :
        - hdl_type :        The type of process, could be "comb" or "flipflop". This indicate the structure of the process for the IR.
        - signals_write :   The signals to be affected by the process in write mode.
        - signals :         The list of signals to be read by the process. Before the IR pass, this store all the keywords, they'll be passed to the reducer before being outputted.
        - hdl_clock :       The list of signals to be seen as clocks for this process.
        - hdl_reset :       The list of signals to be seen as resets for this process. They'll all include "rst" or "reset" in their name, in any place.
    """

    hdl_type: str = ""
    signals_write: list[str] = field(default_factory=list)
    signals: list[str] = field(default_factory=list)
    hdl_clock: list[str] = field(default_factory=list)
    hdl_reset: list[str] = field(default_factory=list)


@dataclass(slots=True)
class Modport(Element):
    """
    Store a modport informations.
    This class could only be used in xVerilog parser.

    Inherit from : Element

    Fields :
        signals :           The list of ports objects to be defined within the selected modport.
    """

    signals: list[Port] = field(default_factory=list)


@dataclass(slots=True)
class Module(Element):
    """
    Store the config for a known module, instantiated within the passed design.

    Inherit from : Element

    Fields :
        - entity :          The entity name of the included module.
        - architecture:     The entity architecture (VHDL).
        - connections :     A list of string tuples that match the port name and the actual connection name.
        - params :          The list of parameters passed to this module.
        - isVendor :        Does the module target something that looks like a vendor primitive ?
        - vendor :          The name of the vendor of this module, if applicable.
        - isConditionnal:   Is this module member of a conditionnal generate loop ?
        - isRepeated :      Is this module repeated in a for generate structure ?
        - count :           If fixed, the number of repetitions.
        - condition :       The condition for this instance to be instantiated.
    """

    entity: str = ""
    architecture: str = ""
    connections: list[tuple[str, str]] = field(default_factory=list)
    params: list[Parameter] = field(default_factory=list)
    isVendor: bool = False
    vendor: str = ""
    isConditionnal: bool = False
    isRepeated: bool = False
    count: str = "None"
    condition: str = "None"


@dataclass(slots=True)
class Function(Element):
    """
    Store the config for a known function, instantiated within the passed design.

    Inherit from : Element

    Fields :
        - func_inputs :     List of ports that are used as function inputs.
        - func_outputs :    List of ports that are used as function outputs.
    """

    func_inputs: list[Port] = field(default_factory=list)
    func_outputs: list[Port] = field(default_factory=list)


@dataclass(slots=True)
class Structure(Element):
    """
    Store the element contained within a structure.

    Inherit from : Element

    Fields :
        - signals:          A list of signals to be stored within the struct.
        - isPacked :        Is the struct packed ?
    """

    signals: list[Signal] = field(default_factory=list)
    isPacked: bool = False


@dataclass(slots=True)
class FileInfo:
    """
    Store the different values for a single file info entry.
    Most of these fields are targeted by a git repo to be fetched, therefore it is the most complete within a repo.
    A fallback from the OS filesystem may be used.

    Inherit from : None

    Fields :
        - name :            The name of the file
        - path :            The path of the file
        - repo_path :       The path of the first parent of the git file. Used as title on the sections.
        - creation_author : The name of the author which created the file, ie the name of the first committer for this file. This field remain unresolved when the FS fallback is used.
        - creation_hash :   The hash of the first commit which affected this file. This field remain unresolved when the FS fallback is used.
        - creation_date :   The date of the first commit which was affected by this file. This field remain unresolved when the FS fallback is used.
        - creation_tag :    The first tag that was applied to this file. This field remain unresolved when the FS fallback is used.
        - edit_author :     The name of the latest author which committed this file. This field is resolved to the current user logged when building the doc. Therefore may be wrong for CICD based systems.
        - edit_hash :       The hash of the latest commit which included this file. This field remain unresolved when the FS fallback is used.
        - edit_date :       The date of the latest commit which included this file. This field is resolved to the latest date known to the OS.
        - edit_tag :        The latest tag of this file. This field remain unresolved when the FS fallback is used.
        - is_dirty :        Does this file contain changes that are not committed when building the doc ?
        - message :         The latest commit message.
    """

    name: str = ""
    path: str = ""
    repo_path: str = ""
    creation_author: str = ""
    creation_hash: str = ""
    creation_date: str = ""
    creation_tag: str = ""
    edit_date: str = ""
    edit_hash: str = ""
    edit_author: str = ""
    edit_tag: str = ""
    is_dirty: bool = False
    message: str = ""

    # ----------------------------------------------------------------------
    # FUNCTIONS
    # ----------------------------------------------------------------------
    def __repr__(self) -> str:
        data = {f.name: getattr(self, f.name) for f in fields(self)}
        formatted = pformat(data, indent=2, width=120, sort_dicts=False)
        return f"{self.__class__.__name__} (\n{formatted}\n)"


@dataclass(slots=True)
class ComponentConfig:
    """
    Store additional elements for the Component object, that are more
    linked to the user config rather than pure HDL elements.

    Inherit from : None

    Fields :
        - warning :         Is there anything we need to add on the top of the page ?
        - notes :           Any notes to be added ?
        - isTestbench :     Define the current component as a testbench. This change some behaviors when the rendering pass is done*.
        - testbenchTarget : The name of the component to be tested. Only evaluated if this module is a testbench.
        - isPackage :       Define the current component as a package. This does change some behaviors when the rendering pass is done*.
        - isInterface:      Define the current component as an interface. This does change some behaviors when the rendering pass is done*.
        - hasCDC:           Does this component has a clock domain crossing in it ?
        - constraints :     The different constraints to be applied to this module.
        - clock :           Define the clock and the associated frequency.
        - latency :         How many cycles will be needed for a result to be computed ?
        - throughput :      What's the throughput of the module ?
        - registers :       What's the register map of the module, if applicable ?
        - target:           Define the target to be used (Intel FPGA, Zynq ... ). Free string.
        - sim :             Did this module runned correctly on a simulator ?
        - tool :            The tool used to synth this module.
        - compliance:       Is this module compliant to any standard (PCIe, AXI ... ?)
        - burst :           Is there any forms of burst to be supported ?
        - security :        Does this module support any form of security options ?
        - status :          The status of the component. Could be any string, but standard (beta, release, stable ...) shall be preferred.
        - deprecrated:      Is the current module deprecated ? If yes, an alternative could be proposed.
        - version :         The version of the module.
        - task :            Insert here the current task this module is relevant to. Could be @task Project XX or @task Client YY
        - license:          Specify the license to be used.
        - copyright :       Is this module copyrighted to anything ?
        - tags :            A list of free tags to be used anywhere.

    * : Different elements may or may not be useful for the different kind of objects. Therefore, these flags are checking them
        to configure the optimal render method for the current component.
    """

    # Set by the apply_flag function for any changes done.
    # This will trigger the rendering pass !
    changed: bool = False

    # @warning
    warning: list[str] = field(default_factory=list)

    # @notes
    notes: list[str] = field(default_factory=list)

    # @testbench
    isTestbench: bool = False

    # @target module_xx
    testbenchTarget: str = ""

    # @package
    isPackage: bool = False

    # @interface
    isInterface: bool = False

    # @cdc
    hasCDC: bool = True

    # @constraint
    constraints: list[str] = field(default_factory=list)

    # @version 1.0.0
    version: str = ""

    # @task JIRA-928
    task: str = ""

    # @compliance
    compliance: list[str] = field(default_factory=list)

    # @security <name>
    security: str = ""

    # @clock <name> <frequency>
    clock: list[tuple[str, str, str]] = field(default_factory=list)

    # @latency <cycles>
    latency: int = 0

    # @throughput <str>
    throughput: str = ""

    # @burst <size>
    burst: int = 0

    # @register <name> <offset> <size> <description>
    register: list[tuple[str, int, int, str]] = field(default_factory=list)

    # @target <name>
    target: list[str] = field(default_factory=list)

    # @tool <name>
    tool: list[str] = field(default_factory=list)

    # @sim <name>
    sim: list[str] = field(default_factory=list)

    # @status released
    status: str = ""

    # @deprecated <alternative>
    deprecated: str = ""

    # @license
    license: list[str] = field(default_factory=list)

    # @copyright Altera Corp.
    copyright: str = ""

    # @tags Done
    tags: list[str] = field(default_factory=list)

    # ----------------------------------------------------------------------
    # FUNCTIONS
    # ----------------------------------------------------------------------
    def __repr__(self) -> str:
        data = {f.name: getattr(self, f.name) for f in fields(self)}  # type: ignore
        formatted = pformat(data, indent=2, width=120, sort_dicts=False)
        return f"{self.__class__.__name__} (\n{formatted}\n)\n"

    def merge(self, override: Self) -> Self:
        """
        Merge two elements into ourselves, and return a copy of us.
        """

        # Merge the elements
        self.changed = self.changed or override.changed

        self.warning.extend(override.warning)
        self.notes.extend(override.notes)

        self.isTestbench = self.isTestbench or override.isTestbench
        self.isPackage = self.isPackage or override.isPackage
        self.isInterface = self.isInterface or override.isInterface

        self.hasCDC = self.hasCDC or override.hasCDC

        self.testbenchTarget = override.testbenchTarget

        self.constraints.extend(override.constraints)
        self.clock.extend(override.clock)

        self.latency = override.latency
        self.throughput = override.throughput

        self.register.extend(override.register)

        self.target.extend(override.target)
        self.tool.extend(override.tool)
        self.sim.extend(override.sim)

        self.compliance.extend(override.compliance)

        self.burst = override.burst

        self.security = override.security
        self.status = override.status
        self.deprecated = override.deprecated
        self.version = override.version
        self.task = override.task

        self.license.extend(override.license)

        self.copyright = override.copyright

        self.tags.extend(override.tags)

        # Return a copy
        return copy.deepcopy(self)

    # ----------------------------------------------------------------------
    # CONFIGURATION FUNCTIONS
    # ----------------------------------------------------------------------
    def set_toolchain(
        self, target: str | None = None, tool: str | None = None, sim: str | None = None
    ):
        """
        Configure the toolchain in the component config. Used at the scope level.

        This include :
            - tool (i.e. Quartus 25.1) (any str is valid).
            - target (i.e. MAX10, Sky180 ...) (any str is valid).
            - sim (i.e. Verilator) (any str is valid).
        """
        self.target.append(target) if target is not None else None
        self.tool.append(tool) if tool is not None else None
        self.sim.append(sim) if sim is not None else None
        return

    def set_legal(
        self,
        compliance: str | None = "",
        security: str | None = "",
        copyright: str | None = "",
        license: str | None = "",
    ):
        """
        Configure the "legal" information about the component.

        This include :
            - compliance (any str is valid).
            - security (any str is valid).
            - copyright (any str is valid).
            - license (any str is valid).
        """
        self.compliance.append(compliance) if compliance is not None else None
        self.security = security if security is not None else self.security
        self.copyright = copyright if copyright is not None else self.copyright
        self.license.append(license) if license is not None else None
        return

    def set_status(
        self,
        status: str | None = None,
        deprecated: str | None = None,
        task: str | None = None,
    ):
        """
        Set the component status.

        This include :
            - status : The component status. (any str is valid).
            - deprecated : The component deprecation status. (any str is valid).
            - task : The component related task. (any str is valid).
        """
        self.status = status if status is not None else self.status
        self.deprecated = deprecated if deprecated is not None else self.deprecated
        self.task = task if task is not None else self.task
        return

    # ----------------------------------------------------------------------
    # CONFIGURATION FUNCTIONS
    # ----------------------------------------------------------------------
    @property
    def iter_differences(self):
        """
        Iter over the fields that are different for within the config.
        Especially useful for the final rendering pass.
        """

        # Build the initial version.
        ref = ComponentConfig()

        for f in fields(self):
            if getattr(self, f.name) != getattr(ref, f.name):
                yield f


@dataclass(slots=True)
class Component:
    """
    Store all the infos for a component. Include all infos to be shared.

    Inherit from : None

    Fields :
        - file :            The FileInfo class that store all elements.
        - name :            The name of the component to be used.
        - brief :           The brief description of the component.
        - details :         The long description of the component.
        - config :          The extended config file to be used.
        - comp_type :       The component type, to eventually be inferred by the IR.
        - is_stub:          Is the component coming from a json import ? Is yes, must not be rendered.
        - doc_url:          A user available URL to link to anything external. Any links inside the description will be added to this list.

        - parameters :      The list of available parameters for this component.
        - ports :           The list of module ports.
        - enums :           The list of module enums.
        - imports :         The list of imports for the module.
        - signals :         The list of internal signals.
        - process :         The list of internal process within the module.
        - assigns :         The list of internal assignments.
        - interfaces :      The list of available interfaces. Only exposed when this file describe at least an interface.
        - modules :         The list of included elements within the design.
        - parents :         The list of modules that include this component.
        - functions :       The list of functions the element may define.
        - structures :      The list of structures the element may define.

        - flags :           The list of unresolved flags, to be passed to the render stage(s).

        - isVendor :        Define the current component as a dependant of some vendors.
        - vendors :         Store the different vendors involved.

        - user :            A user defined element, for a better plugin support. Not used by the default extension.
    """

    # ----------------------------------------------------------------------
    # FIELDS
    # ----------------------------------------------------------------------

    # File infos
    file: FileInfo

    # Basic infos
    name: str = ""
    brief: str = ""
    details: str = ""
    comp_type: str = ""
    is_stub: bool = False
    doc_url: list[str] = field(default_factory=list)
    lang: str = ""

    # Render config
    config: ComponentConfig = field(default_factory=ComponentConfig)
    render: RTLConfig = field(default_factory=RTLConfig)

    # HDL elements
    parameters: list[Parameter] = field(default_factory=list)
    ports: list[Port] = field(default_factory=list)
    enums: list[Enum] = field(default_factory=list)
    imports: list[Import] = field(default_factory=list)
    signals: list[Signal] = field(default_factory=list)
    process: list[Process] = field(default_factory=list)
    assigns: list[Assignment] = field(default_factory=list)
    modports: list[Modport] = field(default_factory=list)
    modules: list[Module] = field(default_factory=list)
    parents: list[str] = field(default_factory=list)
    functions: list[Function] = field(default_factory=list)
    structures: list[Structure] = field(default_factory=list)

    # Unknown flags
    flags: list[str] = field(default_factory=list)

    # User custom element
    user: Any = None

    # ----------------------------------------------------------------------
    # PROPERTIES
    # ----------------------------------------------------------------------

    @property
    def vendors(self) -> set[str]:
        """Fetch the vendors known for the entity"""
        return {mod.vendor for mod in self.modules if mod.isVendor and mod.vendor}

    # ----------------------------------------------------------------------
    # FUNCTIONS
    # ----------------------------------------------------------------------
    def __repr__(self) -> str:
        data = {
            f.name: _summarize_for_repr(getattr(self, f.name)) for f in fields(self)  # type: ignore
        }
        formatted = pformat(data, indent=2, width=120, sort_dicts=False)
        return f"{self.__class__.__name__} (\n{formatted}\n)"


# ----------------------------------------------------------------------------
# CATTRS HOOKS
# ----------------------------------------------------------------------------
ALL_MODELS = (
    Port
    | Enum
    | Parameter
    | Structure
    | Import
    | Signal
    | Process
    | Assignment
    | Module
    | Function
    | Modport
)


# ----------------------------------------------------------------------------
# CATTRS HOOKS
# ----------------------------------------------------------------------------
def _cattrs_line_fmt(value, type_):
    """
    Build the elements for the int | tuple[int, int] structure for the JSON elements.
    """
    if isinstance(value, int):
        return value
    if isinstance(value, (list, tuple)):
        if len(value) == 1:
            return int(value[0])
        return tuple(int(x) for x in value)
    raise ValueError(f"Could not structure the line {value}")


# ----------------------------------------------------------------------------
# FUNCTIONS FOR EXPORT / IMPORT
# ----------------------------------------------------------------------------
def _make_converter() -> Converter:
    """
    Build and configure the converter engine, used to serialize / deserialize structures.
    """
    conv = Converter()

    conv.register_structure_hook(Path, lambda s, _: Path(s))
    conv.register_unstructure_hook(Path, lambda p: str(p))
    conv.register_structure_hook(int | tuple[int, int], _cattrs_line_fmt)
    conv.register_unstructure_hook(
        int | tuple[int, int], lambda x: list(x) if isinstance(x, tuple) else x
    )

    return conv


# Instantiate the main converter function
_converter = _make_converter()


def serialize_components(comps: list[Component], output: Path) -> None:
    """
    Serialize a list of components to a given JSON file.
    """

    raw_data = _converter.unstructure(comps)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        json.dumps(raw_data, indent=2, ensure_ascii=True), encoding="utf-8"
    )


def load_components(source: Path) -> list[Component]:
    """
    Load components from a json file and return the list of associated components.
    """

    # Load the components
    raw_text = source.read_text(encoding="utf-8")
    raw_data: Any = json.loads(raw_text)

    # Build the list and update the settings
    elements = _converter.structure(raw_data, list[Component])

    for element in elements:
        element.is_stub = True

    return elements


# ----------------------------------------------------------------------------
# BASIC CLEANUP FUNCTION FOR PRIVATE EXPORT
# ----------------------------------------------------------------------------
def standard_cleanup(comps: list[Component]) -> list[Component]:
    """
    Remove internals and comments from objects on the list.
    """
    for component in comps:

        # Clear internals
        component.signals.clear()
        component.modules.clear()
        component.assigns.clear()
        component.enums.clear()
        component.functions.clear()
        component.imports.clear()
        component.modports.clear()
        component.structures.clear()
        component.flags.clear()
        component.process.clear()

        # Reset file infos and parameters
        component.file = FileInfo()
        component.config = ComponentConfig()
        component.render = RTLConfig()

        # Clear the user field name
        component.user = None

        # Clear port and parameters comments
        for port in component.ports:
            port.description = ""
            port.line = -1

        for param in component.parameters:
            param.description = ""
            param.line = -1

    return comps


def _summarize_for_repr(val: Any) -> Any:
    if isinstance(val, Element):
        name = getattr(val, "name", "")
        return (
            f"<{val.__class__.__name__}: {name}>"
            if name
            else f"<{val.__class__.__name__}>"
        )

    if (
        isinstance(val, Sequence)
        and not isinstance(val, (str, bytes))
        and val
        and isinstance(val[0], Element)
    ):
        elem_cls = val[0].__class__.__name__
        return f"[{len(val)} instances of {elem_cls}]"

    if (
        isinstance(val, dict)
        and val
        and any(isinstance(v, Element) for v in val.values())
    ):
        return f"{{{len(val)} items ({type(next(iter(val.values()))).__name__})}}"

    return val
