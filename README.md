# Gate-based-Majorana-braiding

This repository provides code and data for "Gate-based Majorana braiding: Quantum simulation and top-transmon proposal".


## Setting up the environment

### Prerequisites

- **Conda distribution.** Install one if you do not have one yet. We use [conda-forge](https://conda-forge.org/), for example via Miniforge.
- **LaTeX.** A working [LaTeX](https://www.latex-project.org/get/) installation is required. Common distributions are [TeX Live](https://tug.org/texlive/) (Linux, and macOS via MacTeX) and [MiKTeX](https://miktex.org/) (Windows).

### Installation

Clone the repository and run the setup script for your operating system from the repository root:

| OS          | Command                 |
|-------------|-------------------------|
| Linux/macOS | `bash env-setup.sh`     |
| Windows     | `env-setup-windows.bat` |

On Windows, run the script from an Anaconda/Miniconda/Miniforge Prompt so that `conda` is available.

The script creates the conda environment `gate-based-majorana-braiding` with all required packages. Activate it with:

```bash
conda activate gate-based-majorana-braiding
```

### IBM Quantum account (optional)

To run experiments on the [IBM Quantum Platform](https://quantum.cloud.ibm.com/), you need an account whose credentials are saved on your local machine.

1. Create an account on the IBM Quantum Platform and copy your API token.
2. Open `account.py` and insert your API token.
3. Activate the environment and run the script once:

   ```bash
   conda activate gate-based-majorana-braiding
   python account.py
   ```

The credentials are then stored locally, so you do not need to repeat this step.


## How to use

### Repository structure

```text
root/
├── circuits/
├── data/
├── evaluate/
│   ├── experiments/
│   └── numerics/
└── submit/
    └── transpiler_tools/
```

- `circuits/`: code to generate the native Trotterized time-evolution circuits.
- `data/`: full input and output data of our 3-qubit and 4-qubit experiments on `ibm_fez`, and the numerical data for the minimum gate fidelity as a function of $N$ and $\tau$.
- `evaluate/experiments/`: code to evaluate experimental output data from real and fake backends.
- `evaluate/numerics/`: code to generate and evaluate numerical data for the minimum gate fidelity as a function of $N$ and $\tau$.
- `submit/`: code to prepare circuits with error mitigation and to submit them to the IBM Quantum Platform or run them locally on a fake backend. The subfolder `transpiler_tools/` contains additional settings and methods for error mitigation.

### Reproduction of paper figures

Open a terminal in `root/` and run:

```bash
conda activate gate-based-majorana-braiding
python paper-figures.py
```

The script wraps functions from `evaluate/experiments/evaluate_experiment.py` and `evaluate/numerics/evaluate_fidelity_matrix` to generate the numerical and experimental figures of the paper. The figures are exported as PDF files to `root/plots/`.

### Generate new data

The following scripts reproduce the data automatically.

#### Numerical data

Go to `root/evaluate/numerics/`. The script `generate_fidelity_matrix.py` is preconfigured to produce numerical data for the minimum gate fidelity at medium resolution, for $N = 1, \dots, 7$ and $\tau \in [0, 7]$. Open a terminal and run:

```bash
conda activate gate-based-majorana-braiding
python generate_fidelity_matrix.py
```

The data are exported to `root/data/fidelity_matrix_data.json` and automatically evaluated in `root/plots/fidelity_matrix.pdf`.

#### Experimental data

Go to `root/submit/`. The script `submit.py` is preconfigured to run a fake experiment locally on `FakeFez()`, which produces data analogous to our 4-qubit experiment. Open a terminal and run:

```bash
conda activate gate-based-majorana-braiding
python submit.py
```

The data are exported to `root/data/fake_job_results.json`. They are automatically evaluated, and the figures are saved in `root/plots/`. These include the scan of the minimum gate fidelity and all corresponding zero-noise extrapolations.

##### Running on real hardware

To run real experiments on `ibm_fez` via the IBM Quantum Platform, set `FakeRun = False` in the configuration of `submit.py`. The jobs are submitted through your IBM Quantum account, which you must set up beforehand (see [IBM Quantum account](#ibm-quantum-account-optional)).
In this mode, only the job IDs are exported to `root/data/`. Once the jobs have finished on the cloud, you need to load and evaluate the results separately.