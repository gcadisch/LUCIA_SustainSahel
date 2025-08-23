import sys
import os.path

try:
    from . InitLivSimExcel import InitLivSim
except ImportError:
    from InitLivSimExcel import InitLivSim

class Simulation(object):

    def __init__(self, model='gfe', sim_length=5, GHG=False, tolerance=1E-3):
        self.model = model
        self.parameters = None
        self.tolerance = tolerance
        self.GHG = GHG
        self.print_function = None

        # Time related variables
        month_step = 1.0 / 12.0
        delta_t = 1.0
        timer = dict(simulation_length=sim_length, month_step=month_step, delta_t=delta_t, 
                     y_len=365, t_factor=365 / 12, age_step=month_step * delta_t)
        self.timer = timer

    def load_parameters(self, filename):
        if not os.path.isfile(filename):
            print("Fatal error: Cannot open input parameter file " + filename)
            sys.exit(1)
        self.parameters = InitLivSim(filename=filename)

    # `parameters` represents an InitLivSim object
    def set_parameters(self, parameters):
        self.parameters = parameters

    def set_print_function(self, func):
        self.print_function = func

    def livsim_print(self, message):
        if self.print_function is not None:
            self.print_function(message)
        else:
            print(message)
    
    def log(self, message):
        sys.stderr.write(message + "\n")
