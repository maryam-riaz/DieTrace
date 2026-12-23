# Setup and reproduction

Run the commands from the repository root. You can analyse the archived CSVs on any machine with Python 3, pandas and Matplotlib. New measurements require an Intel x86-64 processor with `rdtscp` and a native Windows or Linux installation.

## Rebuild from saved data

On Ubuntu or Linux Mint, install the analysis tools and run the tests.

```bash
sudo apt update
sudo apt install -y make python3 python3-pandas python3-matplotlib python3-pytest
make test
```

On Windows, use PowerShell with a Python installation that includes pip. If MSYS2 also supplies a Python interpreter, check which one runs with `Get-Command python`.

```powershell
python -m pip install pandas matplotlib pytest
python -m pytest -q sim analysis
python analysis/report.py results/t480-mint
```

To regenerate all four reports, the platform comparison and both Mint follow-ups, run the commands in [Appendix A](../report/CPU_Detective_Report.pdf) on Linux. Each report reads the corresponding [machine table](../machines/) and the CSVs directly inside its results folder. The plot and report scripts replace generated files. Use a separate copy if you want to compare them with the originals.

## Measurement protocol

1. Choose a new machine name such as `mycpu`. Copy [the template](../machines/TEMPLATE.md) to `machines/mycpu.md`. Record the hardware, OS, compiler and power settings. Check for an invariant timestamp counter with `constant_tsc` and `nonstop_tsc` on Linux or Coreinfo on Windows.
2. Use a fresh folder name for each machine and OS, such as `mycpu-linux`. **Avoid the four archived names.** The runner writes `ground_truth.txt` on every pass and adds timestamped CSVs. Reusing an archived folder mixes measurements and replaces its hardware record.
3. Plug in the laptop, select the performance profile, close other applications and prevent sleep. Record the turbo setting. Leave Windows security settings as installed.
4. Pin every pass to the same logical CPU. On Linux, check the topology with `lscpu -e`. On hybrid processors, choose a performance core. Replace the example CPU numbers below with yours.
5. Build with the supplied `-O2` flags. If you change the compiler or benchmarks, inspect the E2, E4 and E9 load chains and the E6 conditional branch with `objdump`. The benchmarks warm up before timing and record the minimum and median over seven repetitions by default.
6. Run the suite three times with the default timer and once with `--timer wall` in the same new folder. Let each pass finish. Check the CSV headers for successful pinning and keep unusual runs with a note about what happened.
7. Fill in the machine table from `ground_truth.txt` before generating the report. Check that the hardware record contains no username, hostname or serial number before sharing it.

## Ubuntu and Linux Mint

Install the compiler, check the setup and build the suite.

```bash
sudo apt install -y build-essential
bash scripts/check_setup.sh
make
```

On systems with Intel P-state, `cat /sys/devices/system/cpu/intel_pstate/no_turbo` prints `1` when turbo is disabled. The runner records the governor, turbo and transparent huge page settings.

```bash
# Run three times
bash scripts/run_experiments.sh mycpu-linux 1
# Run once
bash scripts/run_experiments.sh mycpu-linux 1 --timer wall
# After completing the machine table
python3 analysis/report.py results/mycpu-linux
```

The optional [E7 counter check](../results/v15-ubuntu/perf/README.md) uses the Linux helper built by make.

## Windows

Install [MSYS2](https://www.msys2.org/). Open its UCRT64 terminal, run `pacman -Syu` and reopen the terminal if prompted. Install the compiler with `pacman -S --needed mingw-w64-ucrt-x86_64-gcc make`.

Put `C:\msys64\ucrt64\bin` ahead of other MinGW directories on PATH. Open a new PowerShell window in the repository root. The runner builds the suite automatically.

```powershell
powershell -ExecutionPolicy Bypass -File scripts\check_setup.ps1
# Run three times
powershell -ExecutionPolicy Bypass -File scripts\run_experiments.ps1 -Name mycpu-windows -Cpu 2
# Run once
powershell -ExecutionPolicy Bypass -File scripts\run_experiments.ps1 -Name mycpu-windows -Cpu 2 --timer wall
# After completing the machine table
python analysis/report.py results/mycpu-windows
```

## Troubleshooting

- If GCC exits silently, check whether another MinGW installation or Git supplies a conflicting DLL.
- If Python cannot import pandas, run `python -m pip show pandas` with the interpreter you use for analysis.
- If pinning fails, check the logical CPU number and the cores available to the process.
