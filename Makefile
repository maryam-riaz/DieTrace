# CPU Detective - build and test
# Works with GNU make on Linux and on Windows (MSYS2). CFLAGS and LDLIBS here are the single source of
# build flags: scripts/build.ps1 reads them from this file.
CC     ?= gcc
CFLAGS ?= -O2 -std=gnu11 -Wall -Wextra -D_GNU_SOURCE
LDLIBS ?= -lm

BENCHES := build/bench_cache_latency build/bench_line_size

.PHONY: all clean test
all: $(BENCHES)

build/%: src/%.c src/common/timer.h
	@mkdir -p build
	$(CC) $(CFLAGS) -Isrc $< -o $@ $(LDLIBS)

test:
	python3 -m pytest -q sim || python3 sim/test_cache_sim.py

clean:
	rm -rf build
