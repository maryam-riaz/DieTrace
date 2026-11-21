# Setup guide (Ubuntu and Windows)

The ThinkPad is dual boot, so we run the same code natively on **both** OSes (proposal Objective 1). Use a separate results folder per OS: `thinkpad-ubuntu`, `thinkpad-windows`. One `machines/thinkpad.md` covers the hardware.

Repo: https://github.com/maryam-riaz/CPU_Detective.git (cloning it creates a folder named `CPU_Detective`).

**Every command below is run from the repo root**, the folder that contains `Makefile`, `PLAN.md` and `scripts/`. The scripts also find the repo root by themselves, but staying in the root keeps paths like `results/...` simple.

## Before every measurement run
- Plugged in; power mode "Best performance" (Windows) or `performance` governor (Ubuntu, optional).
- Close browser, chat, Teams/Zoom, updates, cloud sync. Do not touch the laptop during the run.
- Same logical CPU for both OSes where possible.

## A. Ubuntu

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
| `python3-pytest` | simulator tests (optional; `make test` works without it) |

Later (branch experiments, optional cross-check of mispredict counts): `sudo apt install linux-tools-common linux-tools-generic` for `perf`.

**Get the code and check the setup**
```bash
cd ~
git clone https://github.com/maryam-riaz/CPU_Detective.git
cd CPU_Detective                  # <- the repo root: run everything from here
bash scripts/check_setup.sh       # lists anything missing, builds, and runs a tiny test
make test
```
Clone from GitHub inside Ubuntu (do not use the Windows copy of the folder).

**Which CPU to pin to.** Check whether the CPU is hybrid (12th-gen Intel or newer, or Core Ultra: P-cores plus E-cores):
```bash
lscpu | grep "Model name"
lscpu -e          # columns CPU, CORE, MAXMHZ: P-cores have the highest MAXMHZ and appear in pairs (hyper-threads)
```
Pick one logical CPU on a P-core. On an older non-hybrid CPU any number works (use 2).

**Run E2 and plot** (from the repo root)
```bash
scripts/run_cache_latency.sh thinkpad-ubuntu 2
python3 analysis/plot_latency.py results/thinkpad-ubuntu/cache_latency_<timestamp>.csv --mark L1=48K --mark L2=1M --out results/thinkpad-ubuntu/plot.png
```
Use the real file name for `<timestamp>`, and put the ground-truth sizes from `results/thinkpad-ubuntu/ground_truth.txt` in the `--mark` options.

## B. Windows (MSYS2 + PowerShell)

1. Install **Git for Windows** (git-scm.com) and **MSYS2** (msys2.org, default location `C:\msys64`).
2. Open **"MSYS2 UCRT64"** from the Start menu and run:
   ```bash
   pacman -Syu                      # may ask you to close the window; reopen UCRT64 and repeat once
   pacman -S --needed mingw-w64-ucrt-x86_64-gcc make
   ```
3. Add `C:\msys64\ucrt64\bin` to your **Windows PATH** (Start, "Edit environment variables for your account", Path, New). Open a **new** PowerShell.
4. From the repo root in PowerShell, check everything:
   ```powershell
   powershell -ExecutionPolicy Bypass -File scripts\check_setup.ps1
   ```
   It reports what is missing, compiles the benchmark, runs a tiny sweep, and shows whether you are plugged in.
5. Run the real thing:
   ```powershell
   powershell -ExecutionPolicy Bypass -File scripts\run_cache_latency.ps1 -Name thinkpad-windows -Cpu 2
   ```
   It writes `ground_truth.txt` and the CSV into `results\thinkpad-windows\`.
6. **Which CPU:** on hybrid Intel CPUs, Windows normally numbers the P-core threads first (0 to 2 x P-cores - 1). Use one of those.
7. **Plotting:** simplest is to commit the CSV from Windows, `git pull` in Ubuntu, and plot there.
8. **Ground truth on Windows:** the script's `Win32_CacheMemory` section can be empty. Also read L1/L2/L3 from **CPU-Z** (Caches tab) or Sysinternals **Coreinfo** (`coreinfo -c`), and copy the numbers into `machines/thinkpad.md`.

## C. After each run
1. Open `ground_truth.txt` and check it has no hostname, username or serial number.
2. `git add results machines && git commit -m "E2: ThinkPad Ubuntu run" && git push`
3. Add a line to `docs/research-notes.md`: what you saw (knees at what sizes, any surprises) and anything odd (noise, throttling).

## Troubleshooting
- `gcc: command not found` on Windows: PATH not set, or the PowerShell window was opened before you changed it.
- "running scripts is disabled": use the `powershell -ExecutionPolicy Bypass -File ...` form shown above.
- `warning: could not pin to CPU n`: that CPU number does not exist. Use `nproc` (Ubuntu) to see the count.
- Curves that look wildly different between runs: laptop on battery, thermal throttling, or background apps. Rerun after closing everything.
- Windows and Ubuntu cannot both have the repo open at once on the same files; keep two clones (one per OS) and sync through GitHub.
