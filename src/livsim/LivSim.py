

try:
    from . Herd import Herd
    from . OutputLivSim import WriteOutput
    from . Simulation import Simulation
except ImportError:
    from Herd import Herd
    from OutputLivSim import WriteOutput
    from Simulation import Simulation

if __name__ == '__main__':

    simulation = Simulation(model='gfe', sim_length=5, tolerance=1E-3, GHG=True)
    simulation.load_parameters(filename='input_pyLivSim.xlsx')

    herd = Herd(simulation=simulation)
    herd.run()

    print("Writing results...")
    write_output = WriteOutput()
    write_output.write_output_full_livsim(herd=herd)
    print("Done")
