# OpenModelica Simulation Runner

A desktop application built with **Python** and **PyQt6** that launches OpenModelica-compiled simulation executables with configurable time parameters — no command line required.

> Built as part of the FOSSEE OpenModelica screening task.

---
###  Modeling & Portability Fixes

1. Numerical Stability (Tank2.mo)
- Issue: The simulation crashed at $t = 0$ due to a "Division by Zero" error in the time constant calculation ($T = V/Q1$).

- Fix: Implemented a safety threshold: T = if Q1 > 0.001 then V/Q1 else 0;

- Reasoning: Since $Q1$ is $0$ during the initial startup phase, this guard ensures the simulation initializes correctly and remains stable during "dry" periods.

2. Physical Consistency (FlowConnect.mo)
- Issue: Mass flow was not balancing correctly across connected components.

- Fix: Added the flow keyword to the Real F variable within the connector.

- Reasoning: In Modelica, the flow prefix is critical for enforcing Kirchhoff’s Current Law (conservation of mass). Without it, the variable is treated as a potential (like pressure), leading to non-physical simulation results.

3. Environment Portability & Deployment
Self-Contained Launcher: Modified the execution logic (and TwoConnectedTanks.bat) to use relative paths. This ensures the simulation does not attempt to reference C:/Program Files/OpenModelica, making it truly portable.

Dependency Mapping: Verified and bundled all runtime DLLs (GCC and GFortran runtimes) to allow execution on machines without an OpenModelica installation. See FRESH_ENV_REQUIREMENTS.md for the full dependency list.

## Features

- **Browse & select** any OpenModelica-compiled executable via file dialog
- **Configurable time range** — set integer start and stop times
- **Input validation** — enforces `0 ≤ startTime < stopTime < 5` before execution
- **Non-blocking UI** — simulation runs in a background thread; the window stays responsive
- **Live output log** — colour-coded stdout/stderr displayed in real time
- **Result path display** — shows where `.mat` output files are saved after a successful run

---

## Requirements

| Requirement | Version |
|---|---|
| Python | 3.10+ |
| PyQt6 | 6.0+ |
| OpenModelica | 1.21+ (to compile models) |
| OS | Windows 10/11 or Linux |

---

## Installation & Setup
This repository uses Git LFS for large simulation binaries. To clone the full project including DLLs:

**1. Installing required tools**

Install Git LFS.
```bash
Run git lfs install.
```

Clone the repo:
```bash
git clone https://github.com/ahmadhomam/openmodelica-simulation-gui.git.
```

**2. (Recommended) Create a virtual environment**
```bash
python -m venv venv

# Windows
venv\Scripts\activate

# Linux / macOS
source venv/bin/activate
```

**3. Install dependencies**
Navigate to the folder and run:
```bash
pip install -r requirements.txt
```

**4. Run the application**
```bash
python main.py
```

---

## Usage

1. Click **Browse** and select the `TwoConnectedTanks.exe` (or any OpenModelica executable)
2. Enter a **Start Time** (integer, ≥ 0)
3. Enter a **Stop Time** (integer, < 5)
4. Click **▶ Run Simulation**
5. View live output in the log panel below
6. On success, the path to the generated `.mat` result file is displayed

> **Screenshot**
> ![App Screenshot](Screenshots/Screenshot 2026-04-08 170108.png)
> ![App Screenshot](Screenshots/Screenshot 2026-04-08 170030.png)

---

## How It Works

OpenModelica-compiled executables accept runtime flags via the command line.  
This app constructs and runs the following command internally:

```bash
TwoConnectedTanks.exe -override=startTime=0,stopTime=3
```

The `-override` flag lets you override variables defined in the model's `_init.xml` setup file without recompiling.  
Reference: [OpenModelica Simulation Runtime Flags](https://openmodelica.org/doc/OpenModelicaUsersGuide/latest/simulationflags.html#simflag-override)

The subprocess is executed inside a `QThread` worker so the GUI never freezes during simulation.

## Code Architecture

The application is structured around three classes:

| Class | Role |
|---|---|
| `InputValidator` | Validates executable path and time parameters; raises descriptive errors |
| `SimulationWorker` | Runs the subprocess in a `QThread`; emits signals for output, success, and failure |
| `SimulationApp` | Main `QMainWindow`; builds UI, connects signals, handles user interaction |

This separation of concerns keeps validation, execution, and presentation independent — making each component individually testable.

---

## Simulation Constraint

The application enforces the following condition on all inputs before execution:

```
0  ≤  startTime  <  stopTime  <  5
```

If this condition is not met, a descriptive error is shown in the output log and the simulation does not run.

---

## Dependencies

```
PyQt6>=6.0
```

Install with:
```bash
pip install -r requirements.txt
```

---

## License

MIT License