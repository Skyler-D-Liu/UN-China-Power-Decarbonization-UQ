# LEAP / NEMO Runtime Setup (Windows)

Real-model runs drive LEAP through its COM interface, so they require Windows.
The mock backend (`--mock`, `--demo`, tests) runs on any OS.

## Requirements

- Windows with LEAP installed
- Python 3.8+ with `pywin32`
- Julia 1.9.x (used by LEAP to run NEMO)
- NEMO Julia depot at `C:\ProgramData\NEMO\depot`
- LEAP settings folder at `C:\Users\<YourUser>\Documents\LEAP Areas\_Settings`

## Why NEMO matters even for the BAU scenario

The `TEST 24` area contains an `Optimization` scenario with
`Transformation\Electricity Generation -> Optimize = NEMO(...)`. LEAP may invoke
NEMO during calculation even when the analysis targets **Business as Usual**, so
the NEMO runtime has to work.

## Runtime paths

`LEAPConnection._configure_runtime_environment()` in
`src/power_decarb_uq/leap/connection.py` prepends the following to `PATH` before
connecting, if they exist, and sets `JULIA_DEPOT_PATH` to the NEMO depot:

- Julia `bin` and `libexec\julia` (the latter contains `lld.exe`, needed for package precompilation). Recognized installs:
  - `C:\ProgramData\Julia\Julia-1.9.3\`
  - `%LOCALAPPDATA%\Programs\julia-1.9.4\`
- the LEAP settings folder
- the HiGHS / Cbc / GLPK solver `bin` directories inside the NEMO depot

If you change Julia or `PATH` settings while LEAP is open, restart LEAP.

## Solver

The `Optimization` scenario originally used `NEMO(Cbc)`. On the reference machine
Cbc's runtime dependencies were incomplete after reinstalling Julia, so the solver
was switched to `NEMO(HiGHS)`.

## Troubleshooting

Typical errors:

- `NEMO optimization framework not properly installed`
- `Cbc solver failed but did not report any error`
- `HiGHS solver failed but did not report any error`
- `could not spawn lld.exe`

Check, in order:

1. Julia is installed and visible to LEAP.
2. `JULIA_DEPOT_PATH` points to `C:\ProgramData\NEMO\depot`.
3. `C:\ProgramData\Julia\Julia-1.9.3\libexec\julia\lld.exe` exists.
4. The `Optimization` scenario uses a solver that works on the current machine.

## Long runs

- Each LEAP evaluation takes about 6 s; the default budget (~6,700 evaluations) takes about 11 hours.
- The evaluator recycles the LEAP session every 250 evaluations to avoid long-session instability.
  Override with the environment variable `LEAP_UQ_RECONNECT_EVERY` (`0` disables it).
- Fatal NexusDB/Vintage calculation errors trigger an automatic reconnect, then a full LEAP restart.
- Progress is checkpointed to `<output>/checkpoint.pkl`; rerunning the same command resumes from it.
- `--use-current-leap-state` attaches to an already-open LEAP without switching area or scenario;
  `--wait-for-manual-scenario` opens LEAP and waits until you select the scenario in the GUI.
