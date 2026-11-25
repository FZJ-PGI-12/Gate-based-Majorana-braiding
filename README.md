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
Gate-based-Majorana-braiding/
├── circuits/
├── data/
├── evaluate/
│   ├── experiments/
│   └── numerics/
└── submit/
    └── transpiler_tools/
```

### Reproduction of paper figures



### Generate new data

