# Host-side checks for the hardware-independent firmware logic. The ESP32 build itself uses PlatformIO:
#   pio run            build
#   pio run -t upload  flash over USB-C
CXX ?= g++
CXXFLAGS ?= -std=c++17 -Wall -Wextra -Werror -O1

test: build/test_core
	./build/test_core

build/test_core: test/test_core.cpp lib/departures_core/departures_core.cpp lib/departures_core/departures_core.h
	mkdir -p build
	$(CXX) $(CXXFLAGS) -Ilib/departures_core test/test_core.cpp lib/departures_core/departures_core.cpp -o $@

clean:
	rm -rf build

.PHONY: test clean
