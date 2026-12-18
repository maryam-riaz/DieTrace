# Setup guide (Ubuntu and Windows)

Run the same code natively on each laptop, and on both OSes where the laptop dual boots (decision D7). Results go in one folder per machine and OS, `results/<machine>-<os>/`: for example `results/v15-ubuntu/`, `results/v15-windows/`, `results/t480-mint/`. One `machines/<machine>.md` covers the hardware. The examples below use the Lenovo V15 (`v15`); replace it with your machine's name.

Repo: https://github.com/maryam-riaz/CPU_Detective.git (cloning it creates a folder named `CPU_Detective`).

**Run every command below from the repo root**, the folder that contains `Makefile`, `PLAN.md` and `scripts/`. The scripts find the repo root by themselves, but staying in the root keeps paths like `results/...` simple.

## First time on a new machine
1. Install the tools and clone the repo (section A or B).
2. Copy `machines/TEMPLATE.md` to `machines/<machine>.md` and fill it in, including the invariant-TSC check.
3. Run the setup check, then the first E2 run and plot.
4. Commit the results (section C).

Before every measurement run, follow the measurement rules in [PLAN.md §5](../PLAN.md#5-measurement-rules-follow-on-every-run). A full measurement is the suite run 3 times, then once more with `--timer wall` (decision D13).

## A. Ubuntu (also Ubuntu-based distros such as Linux Mint)

**What to install** (one command):
```bash
sudo apt update
sudo apt install -y build-essential git python3 python3-pandas python3-matplotlib python3-pytest
```
| Package | Why |
|---|---|
| `build-essential` | gcc, make, binutils (`objdump` to inspect compiled loops) |
| `git` | clone and push the repo |
| `python3`, `python3-pandas`, `python3-matplotlib` | analysis and plots |
| `python3-pytest` | unit tests (`make test`) |

For the E7 counter cross-check, install `perf` with `sudo apt install linux-tools-common linux-tools-generic`. If your kernel has no `perf` package, `make` also builds `build/pmc`, which reads the same counters ([how we used it](../results/v15-ubuntu/perf/README.md)).

**Get the code and check the setup**
```bash
cd ~
git clone https://github.com/maryam-riaz/CPU_Detective.git
cd CPU_Detective                  # <- the repo root: run everything from here
bash scripts/check_setup.sh       # lists anything missing, builds, and runs a tiny test
make test
```
Clone from GitHub inside Ubuntu (do not use the Windows copy of the folder).

**Turbo.** Some Ubuntu installs start with turbo off (`cat /sys/devices/system/cpu/intel_pstate/no_turbo` prints `1`). Turn it on before measuring with `echo 0 | sudo tee /sys/devices/system/cpu/intel_pstate/no_turbo`, and record it in the machine file.

**Power.** Plug in and choose the performance power profile (`powerprofilesctl set performance` where it exists). Check the governor with `cat /sys/devices/system/cpu/cpu*/cpufreq/scaling_governor`; if it is not `performance`, set it with `echo performance | sudo tee /sys/devices/system/cpu/cpu*/cpufreq/scaling_governor`. The run script records turbo, governor and transparent huge pages in `ground_truth.txt`.

**Which CPU to pin to.** Check whether the CPU is hybrid (12th-gen Intel or newer, or Core Ultra: P-cores plus E-cores):
```bash
lscpu | grep "Model name"
lscpu -e          # columns CPU, CORE, MAXMHZ: P-cores have the highest MAXMHZ and appear in pairs (hyper-threads)
```
Pick one logical CPU on a P-core. On a non-hybrid CPU any number works. Use the same physical core on both OSes where you can.

**Run the experiments and make the report** (from the repo root)
```bash
scripts/run_experiments.sh v15-ubuntu 1
python3 analysis/report.py results/v15-ubuntu
```
The script runs every experiment; to run some only, name them after the CPU number (e.g. `line_size`). Its header comment lists the options. The report (plots plus inferred vs documented values) goes to `results/v15-ubuntu/report/`; the documented values come from `machines/v15.md`.

## B. Windows (MSYS2 + PowerShell)

1. Install **Git for Windows** (git-scm.com) and **MSYS2** (msys2.org, default location `C:\msys64`).
2. Open **"MSYS2 UCRT64"** from the Start menu and run:
   ```bash
   pacman -Syu                      # may ask you to close the window; reopen UCRT64 and repeat once
   pacman -S --needed mingw-w64-ucrt-x86_64-gcc make
   ```
3. Add `C:\msys64\ucrt64\bin` to your **Windows PATH** (Start, "Edit environment variables for your account", Path, New), **above** any other folder that contains MinGW or Git DLLs. Open a **new** PowerShell.
4. From the repo root in PowerShell, check everything:
   ```powershell
   powershell -ExecutionPolicy Bypass -File scripts\check_setup.ps1
   ```
   It reports what is missing, compiles the benchmark (`scripts\build.ps1`, flags from the Makefile), runs a tiny sweep, and shows whether you are plugged in.
5. Run the real thing:
   ```powershell
   powershell -ExecutionPolicy Bypass -File scripts\run_experiments.ps1 -Name v15-windows -Cpu 2
   ```
   It runs every experiment and writes `ground_truth.txt` and one CSV per experiment into `results\v15-windows\`. To run some only, name them after `-Cpu 2` (e.g. `line_size`).
6. **Which CPU:** on hybrid Intel CPUs, Windows normally numbers the P-core threads first (0 to 2 x P-cores - 1). Use one of those.
7. **Report:** `python analysis\report.py results\v15-windows` (needs Python with `pandas` and `matplotlib` on Windows), or commit the CSVs, `git pull` in Ubuntu and run it there.

## C. After each run
1. Open `ground_truth.txt` and check it has no hostname, username or serial number.
2. Commit the results on a branch, following [CONVENTIONS.md §9](../CONVENTIONS.md#9-git), e.g. `chore(results): add E2 V15 Ubuntu run`.
3. Add a row to `docs/research-notes.md`: what you saw (knees at what sizes, any surprises) and anything odd (noise, throttling).
4. Update the Status column in PLAN.md §4 if the experiment's state changed.

## Troubleshooting
- `gcc: command not found` on Windows: PATH not set, or the PowerShell window was opened before you changed it.
- gcc on Windows exits with code 1 and prints nothing: `cc1.exe` loaded a wrong DLL (for example `libzstd.dll` from Git's `mingw64\bin`). Move `C:\msys64\ucrt64\bin` above that folder in PATH.
- "running scripts is disabled": use the `powershell -ExecutionPolicy Bypass -File ...` form shown above.
- The setup check says `pandas` is missing although you installed it: `python` starts a different Python from the one you installed into. Run `python -m pip install pandas matplotlib pytest` so the packages go to the Python that `python` starts.
- `warning: could not pin to CPU n`: that CPU number does not exist. Use `nproc` (Ubuntu) to see the count.
- Curves that look wildly different between runs: laptop on battery, thermal throttling, or background apps. Rerun after closing everything.
- Windows and Ubuntu cannot both have the repo open at once on the same files; keep two clones (one per OS) and sync through GitHub.
