# Changelogs

The changelogs are tied to git tags.
Each version is available on git, except when specified.

## [v0.1.0]

_Note : This version is not available under a git tag_

- Initial commit for most of the files.
- PyPi name reservation.

## [v0.2.0]

_Note : This version is not available under a git tag_

- Finished the base models for all the structures
- Finished the xVerilog support.

## [v0.3.0] / [v0.3.1]

- Finished the IR inferring engine, to extract more data than the AST could say.
- Updated models for some structures.

## [v0.4.0] / v[0.4.1]

- Finished the first render engine.
- Updated models to be inherited from others to ensure properties are presents in important places. This especially target the signals.
- Forgot to update the PyPi version. Updated it into v0.4.1. The later one was the only being pushed to the PyPi.

## [v0.4.2]

- Patched different bugs (modport support in ports, comments that where leaking ...)
- Refactored the grouping system to be more robust, and cleaner when rendered !

## [v0.5.0] / v[0.5.1]

### Added

- Added events ability to add custom features to the rendering and analysis passes. This enable custom notes (Logos, NDA status, or more CI/CD integrations directly into the app !).
- Added the ability to export and imports JSON components from a previous / different run. Ensure NDA information aren't shared !
- Moved the configuration from a sphinx_rtl.toml file to a configuration done at the runtime within the conf.py file.
- Added support for automated dependency check
- Added support for multi top-level entities.

### Changed

- Changed the project structure to exploit the sphinx BuildEnvironment feature. This enable higher quality builds (faster due to the cache,
  more analysis possibles as the elements are analyzed after parsing all of them ...).
- Updated log colors for a better readability of the console. This does indeed come with others logs under warnings and errors.
  - white bold for the most important logs.
  - blue for standard informations
  - darkgray for the least important informations.
- Corrected some missing links here and there in the web page. Shall be good now !

## [v0.7.0]

### Added

- Added support for the VHDL language.
- Added support for the configuration flags with the associated actions (render, analyzes...).
- Added support for the configuration levels and merging.
- Added support for the rendering configuration flags.
- Added the register map generator support.
- Added the instantiator and C/Rust struct generators.

### Changed

- Changed the architecture of RTLParser to "plugin" based ones.
- Changed the xVerilog parser to Tree-sitter based one.

### Corrected

- Corrected the missing SystemVerilog interface parsing.
- Various bugs corrections.

## [v1.0.0]

### Added

- Added support for CocoTB files (minimal support).
- Added a CLI tool to export the data to our internal JSON format.
- Added clock domain crossing detection.
- Added a FanIn / FanOut computation
- Added an example website

### Corrected

- Corrected rendering of dropdowns on dark mode
- Corrected the VHDL parser that would ignore "records"
- Corrected the analysis pass that would crash on unhandled object (loop variables for example).

## [v1.0.1]

### Related issues

- [Some bugs on Windows](https://github.com/lheywang/sphinx-rtl/issues/2)

### Added

- Added a `resolve_any_ref method` method to the RTLDomain feature to catch and link early the references. This suppresses an MyST-Parser warning.
- Added a regex expression to remove the Doxygen markers from VHDL Strings (@, !, or <) at the start of the content. This makes the doc cleaner. These comments are still rendered as text.

### Corrected

- Corrected errors on Windows systems with the import system (and most precisely, typings hints).
- Corrected an issue with the types of data when registering images
- Corrected the VHDL Parser to not include ports and generics defined in component based instantiation (component xxx in the architecture.). Now, ports and signals must belong to an entity header.
- Corrected the assignment render that would sometimes show a `<br` raw text.

### Changed

- Changed the warning "WARNING: Duplicate component ..." from a sphinx warning to a sphinx info colored in Yellow. This place the warning closer to the source, while still be seen.
- The RTLRender now show the instantiation template that correspond to the source language, rather than defaulting to "Verilog". This makes the usage of the doc for VHDL sources more intuitive, while maintaining the original cross template engine.

## [v1.0.2]

### Related issues

- [Instantiation order](https://github.com/lheywang/sphinx-rtl/issues/4)

### Corrected

- Corrected the instantiation order in the models.py file. This was causing a fatal error on Windows systems.

## [v1.1.0] / [v1.1.1]

### Related issues

- [Idea : SVG Instantiation graphs](https://github.com/lheywang/sphinx-rtl/issues/3)

### Added

- Added hierarchy displaying for modules, included in the native configuration (as an HTML list + some CSS).

### Changed

- Changed the module names to a nice cyan badge.

### Corrected

- Corrected some broken links on module names
- Corrected the missing .css file for the custom theme, to make the render a bit more "compact".
- Removed an unwanted print in the VHDL Transformer file
