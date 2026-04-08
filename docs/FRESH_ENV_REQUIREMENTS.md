# TwoConnectedTanks Fresh Environment Requirements (No OpenModelica Install)

This build is self-contained for running `TwoConnectedTanks.exe` on Windows x64.

## Required External Dependencies

- Windows 64-bit (tested in PowerShell).
- Standard Windows system DLLs (already present on Windows).

No OpenModelica installation is required to run `TwoConnectedTanks.exe`.

## Files That Must Stay Together

Keep `TwoConnectedTanks.exe` and all `*.dll` files in the same folder.

The simulation binary dynamically loads many runtime DLLs (Boost, SUNDIALS, OpenModelica runtime, Qt, etc.) from this directory.

## How To Run On A Fresh Machine

1. Copy the whole folder to the target machine.
2. Open a terminal in that folder.
3. Run:

```bat
TwoConnectedTanks.bat
```

or directly:

```bat
TwoConnectedTanks.exe
```

## Optional: Python Wrapper

`OMSimulatorPython3.bat` requires an external Python interpreter (`python3` on PATH).

If you only need the simulation executable, Python is not required.

## Verification Performed

- `TwoConnectedTanks.exe` runs successfully directly.
- `TwoConnectedTanks.exe` also runs successfully with a minimal PATH (`C:\Windows\System32;C:\Windows`), confirming it does not depend on an installed OpenModelica path.
