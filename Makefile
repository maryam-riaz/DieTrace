# CPU Detective - build and test
# Works with GNU make on Linux, macOS, and Windows (MinGW / MSYS2 / WSL).
CC     ?= gcc
CFLAGS ?= -O2 -std=gnu11 -Wall -Wextra -D_GNU_SOURCE
LDLIBS ?= -lm

BENCHES := build/bench_cache_latency
# add new benchmarks here, e.g. build/bench_assoc build/bench_branch

.PHONY: all clean test
all: $(BENCHES)

build/%: src/%.c src/common/timer.h
	@mkdir -p build
	$(CC) $(CFLAGS) -Isrc $< -o $@ $(LDLIBS)

test:
	python3 -m pytest -q sim || python3 sim/test_cache_sim.py

clean:
	rm -rf build
