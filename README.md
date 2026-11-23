# Gate-based-Majorana-braiding
Code and data for "Gate-based Majorana braiding: Quantum simulation and top-transmon proposal"

## Setting up the environment

### Prerequisites

Install a conda distribution if you do not have one yet. We use
[conda-forge](https://conda-forge.org/) (for example via Miniforge).

### Installation

Clone the repository and run the setup script for your operating system
from the repository root:

| OS          | Command                  |
|-------------|--------------------------|
| Linux/macOS | `bash env-setup-bash.sh` |
| Windows     | `env-setup-windows.bat`  |

On Windows, run the script from an Anaconda/Miniconda/Miniforge Prompt so
that `conda` is available.

The script creates the conda environment `gate-based-majorana-braiding`
with all required packages. Activate it with:

```bash
conda activate gate-based-majorana-braiding
```