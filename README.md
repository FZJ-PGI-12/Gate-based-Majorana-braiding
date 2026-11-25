# Gate-based-Majorana-braiding

This repositiory provides code and data for "Gate-based Majorana braiding: Quantum simulation and top-transmon proposal"

## Setting up the environment

### Prerequisites

Install a conda distribution if you do not have one yet. We use
[conda-forge](https://conda-forge.org/) (for example via Miniforge).

A working [LaTeX](https://www.latex-project.org/get/) installation is also required. Common distributions
are [TeX Live](https://tug.org/texlive/) (Linux/macOS, via MacTeX on macOS)
and [MiKTeX](https://miktex.org/) (Windows).

### Installation

Clone the repository and run the setup script for your operating system
from the repository root:

| OS          | Command                  |
|-------------|--------------------------|
| Linux/macOS | `bash env-setup.sh` |
| Windows     | `env-setup-windows.bat`  |

On Windows, run the script from an Anaconda/Miniconda/Miniforge Prompt so
that `conda` is available.

The script creates the conda environment `gate-based-majorana-braiding`
with all required packages. Activate it with:

```bash
conda activate gate-based-majorana-braiding
```

### IBM Quantum account (optional)

To run experiments on the [IBM Quantum Platform](https://quantum.cloud.ibm.com/),
you need an account whose credentials are saved on your local machine.

1. Create an account on the IBM Quantum Platform and copy your API token.
2. Open `account.py` and insert your API token.
3. Activate the environment and run the script once:

   ```bash
   conda activate gate-based-majorana-braiding
   python account.py
   ```

The credentials are then stored locally, so you do not need to repeat this step.


## How to use

The repository is organized as follows:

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

- `root/circuits/` contains code to generate the native Trotterized time evolution circuits
- `root/data/` contains the full input and output data of our 3 qubit and 4 qubit experiments on `ibm_fez` and the numerical data for evaluating the minimum gate fidelity in dependance of $N$ and $\tau$
- `root/evaluate/experiments` contains code to evaluate experimental output data of real and fake backends
- `root/evaluate/numerics` contains code to generate and evaluate numerical data of the minimum gate fidelity in dependance of $N$ and $\tau$
- `root/submit` contains code to prepare circuits with error-mitigation and submit them to the IBM Quantum Platform of running them locally on a fake backend. The subfolder `transpiler_tools/` contains additional settings and methods for error-mitigation

### Reproduction of paper figures



### Generate new data

