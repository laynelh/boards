# Family Departures Board - regenerate everything from tools/gen_board.py + hardware/scripts/design.py.
#
# KiCad steps run inside the official KiCad 8 image (docker pull kicad/kicad:8.0). Set KICAD to run them
# some other way, e.g. KICAD="" if kicad-cli and KiCad's python are on your PATH.
#
#   make            geometry, footprints, schematic, all four boards, fab outputs, stack check
#   make route      autoroute the main board with Freerouting, then refill zones   (needs FREEROUTING_JAR)
#                   NOTE: `make hardware` re-places the main board from scratch and drops its routing,
#                   so run `make route` again after it.
#   make fab        DRC + Gerbers/drills (+ BOM/CPL for main). Main-board Gerbers only once it is routed.
#   make test       firmware logic tests (host g++)

ROOT      := $(abspath $(dir $(lastword $(MAKEFILE_LIST)))/..)
KICAD     ?= docker run --rm -u $(shell id -u) -e HOME=/tmp -v $(ROOT):$(ROOT) -w $(CURDIR)/hardware/scripts kicad/kicad:8.0
PY        := cd hardware/scripts && $(KICAD) python3
FREEROUTING_JAR ?= freerouting-2.1.0.jar

all: geometry hardware fab stack

geometry:
	python3 tools/gen_board.py

footprints:
	python3 hardware/scripts/gen_footprints.py

schematic: geometry
	$(PY) gen_schematic.py

hardware: geometry footprints schematic
	$(PY) gen_pcb.py bezel
	$(PY) gen_pcb.py spacer
	$(PY) gen_pcb.py spacer_rear
	$(PY) gen_pcb.py main-place

# Freerouting reads the DSN that main-place exports and writes a session file we import back.
route:
	cd hardware/main && java -jar $(FREEROUTING_JAR) -de main.dsn -do main.ses -mp 40 --gui.enabled=false
	$(PY) gen_pcb.py main-finish ../main/main.ses

fab:
	$(PY) fab.py

stack:
	python3 tools/stack_check.py

images:
	node tools/svg2png.js out/front_mockup.svg out/layers.svg

test:
	$(MAKE) -C firmware test

.PHONY: all geometry footprints schematic hardware route fab stack images test
