import os
import sys

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
EXP_DIR = os.path.join(BASE_DIR, "evaluate/experiments")
NUM_DIR = os.path.join(BASE_DIR, "evaluate/numerics")

sys.path.insert(0, NUM_DIR)
import evaluate_fidelity_matrix

evaluate_fidelity_matrix.plot_paper_matrix()

sys.path.insert(0, EXP_DIR)
import evaluate_experiment

evaluate_experiment.create_plots(3)
evaluate_experiment.create_plots(4)