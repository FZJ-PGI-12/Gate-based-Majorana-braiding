<h1 align="center">Gate-based Majorana braiding: Quantum simulation and top-transmon proposal</h1>

<p align="center">
  <a href="https://arxiv.org/abs/2612.07481"><img src="https://img.shields.io/badge/arXiv-2612.07481-b31b1b.svg" alt="arXiv"></a>
  <a href="https://doi.org/10.5281/zenodo.24934788"><img src="https://zenodo.org/badge/DOI/10.5281/zenodo.24934788.svg" alt="DOI"></a>
</p>

<p align="center">
  Stefan Schmitz <a href="https://orcid.org/0009-0000-3560-0856"><img alt="ORCID iD" src="https://info.orcid.org/wp-content/uploads/2019/11/orcid_16x16.png" width="16" height="16" /></a>,
  Kevin Lively <a href="https://orcid.org/0000-0003-2098-1494"><img alt="ORCID iD" src="https://info.orcid.org/wp-content/uploads/2019/11/orcid_16x16.png" width="16" height="16" /></a>,
  Maike Drieb-Schön <a href="https://orcid.org/0009-0000-6849-3145"><img alt="ORCID iD" src="https://info.orcid.org/wp-content/uploads/2019/11/orcid_16x16.png" width="16" height="16" /></a>,
  Tim Bode <a href="https://orcid.org/0000-0001-8280-3891"><img alt="ORCID iD" src="https://info.orcid.org/wp-content/uploads/2019/11/orcid_16x16.png" width="16" height="16" /></a>,
  Benedikt Fauseweh <a href="https://orcid.org/0000-0002-4861-7101"><img alt="ORCID iD" src="https://info.orcid.org/wp-content/uploads/2019/11/orcid_16x16.png" width="16" height="16" /></a>,
  Dmitry Bagrets <a href="https://orcid.org/0000-0002-3985-4834"><img alt="ORCID iD" src="https://info.orcid.org/wp-content/uploads/2019/11/orcid_16x16.png" width="16" height="16" /></a>
</p>


<p align="center">
  Code and data accompanying the paper.
</p>

---


## Setting up the environment

### Prerequisites

- **Conda distribution.** Install one if you do not have one yet. We use [conda-forge](https://conda-forge.org/), for example via Miniforge.
- **LaTeX.** A working [LaTeX](https://www.latex-project.org/get/) installation is required. Common distributions are [TeX Live](https://tug.org/texlive/) (Linux, and macOS via MacTeX) and [MiKTeX](https://miktex.org/) (Windows).

### Installation

Clone the repository and run the setup script for your operating system from the repository root:

| OS        | Command                   |
|-----------|---------------------------|
| Linux | `bash env-setup.sh`       |
| macOS | `bash env-setup-macos.sh` |
| Windows   | `env-setup-windows.bat`   |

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
├── code/
│   ├── circuits/
│   ├── experiments/
|   |   └── transpiler_tools/
│   └── numerics/
├── data/
└── plots/
```

- `code/circuits/`: code to generate the native Trotterized time-evolution circuits.
- `code/experiments/`: code to submit jobs and evaluate experimental output data from real and fake backends. The subfolder `transpiler_tools/` contains additional settings and methods for error mitigation.
- `code/numerics/`: code to generate and evaluate numerical data for the minimum gate fidelity as a function of $N$ and $\tau$.
- `data/`: full input and output data of our 3-qubit and 4-qubit experiments on `ibm_fez`, and the numerical data for the minimum gate fidelity as a function of $N$ and $\tau$.
- `plots/`: empty directory to store generated figures.

### Reproduction of paper figures

Open a terminal in `root/` and run:

```bash
conda activate gate-based-majorana-braiding
python paper-figures.py
```

The script wraps functions from `./code/experiments/evaluate_experiment.py` and `./code/numerics/evaluate_fidelity_matrix.py` to generate the numerical and experimental figures of the paper. The figures are exported as PDF files to `root/plots/`.

### Generate new data

The following scripts produce data automatically.

#### Numerical data

The script `code/numerics/generate_fidelity_matrix.py` is preconfigured to produce numerical data for the minimum gate fidelity at medium resolution, for $N = 1, \dots, 7$ and $\tau \in [0, 7]$. Open a terminal in `root/` and run:

```bash
conda activate gate-based-majorana-braiding
python -m code.numerics.generate_fidelity_matrix
```

The data are exported to `root/data/fidelity_matrix_data.json` and automatically evaluated in `root/plots/fidelity_matrix.pdf`.

#### Experimental data

The script `code/experiments/submit.py` is preconfigured to run a fake experiment locally on `FakeFez()`, which produces data analogous to our 4-qubit experiment. Open a terminal in `root/` and run:

```bash
conda activate gate-based-majorana-braiding
python -m  code.experiments.submit
```

The data are exported to `root/data/fake_job_results.json`. They are automatically evaluated, and the figures are saved in `root/plots/`. These include the scan of the minimum gate fidelity and all corresponding zero-noise extrapolations.

##### Running on real hardware

To run real experiments on `ibm_fez` via the IBM Quantum Platform, set `FakeRun = False` in the configuration of `submit.py`. The jobs are submitted through your IBM Quantum account, which you must set up beforehand.
In this mode, only the job IDs are exported to `root/data/`. Once the jobs have finished on the cloud, you need to load and evaluate the results separately.

## Citation

If you use this code or data, please cite the [associated paper](https://arxiv.org/abs/2612.07481).

## License

Code: MIT (see `LICENSE`); Data and Figures: CC-BY 4.0
