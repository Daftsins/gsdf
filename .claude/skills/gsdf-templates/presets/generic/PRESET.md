# generic preset
For anything that isn't a plugin, Mac app or website — e.g. a game engine or a CLI. The project's own
build, test and run rules live in its repo; new-project reads them (README, Makefile/CMake/package.json,
CONTRIBUTING, CLAUDE.md) and writes them into `verify` and `rebuild`, asking only what it can't find.
