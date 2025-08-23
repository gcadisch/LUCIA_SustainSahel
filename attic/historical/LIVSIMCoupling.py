import datetime as dt
import calendar
import os

from pcraster import (pcr2numpy, numpy2pcr, Scalar, scalar, max, min, 
                      ifthenelse, cellarea, report)
import numpy as np

#
# Try to import the LIVSIM stuff
try:
    from src.pyLivSim.LivsimExtended import LivsimExtended
except ImportError:
    import sys

    liv_sim_loc = os.path.dirname(__file__)
    liv_sim_loc = os.path.dirname(liv_sim_loc)
    liv_sim_loc = os.path.join(liv_sim_loc, 'pyLivSim')

    if liv_sim_loc not in sys.path:
        sys.path.append(liv_sim_loc)

    from LivsimExtended import LivsimExtended

from BaseClassLuPy_Run import BaseClassLuPy_Run


class LuPy_LIVSIM_Run(BaseClassLuPy_Run):

    def __init__(self):
        print "INIT LuPy_LIVSIM_Run .........................."
        super(LuPy_LIVSIM_Run, self).__init__()
        self.livsim_instance = None
        self.luciaModel = None
        return

    def init_livsim(self):
        self.first_livsim_run = True
        self.run_livsim_coup = False
        self.pylivsim_input_path = None
        if "ModelName" in self.arg_LuPy:
            _cond_1 = self.arg_LuPy["ModelName"] == "LivSim"
            _cond_2 = self.arg_LuPy["RunModel"] == "True"
            if _cond_1 and _cond_2:
                self.run_livsim_coup = True
                self.pylivsim_input_path = \
                    os.path.join(self.arg_LuPy['map_path'],
                                 'input_pyLivSim.xlsx')
                    
                nrTimeSteps = int(self.arg_LuPy["End="])
                livisim_length = int(round((nrTimeSteps / 365)))

                self.livsim_instance = LivsimExtended(self.pylivsim_input_path,
                                                     sim_length=livisim_length,
                                                     GHG=True,
                                                     print_callback=self.print_out_callback)

                self.print_out_callback(self.pylivsim_input_path)
        
    def init_coupling(self, nrTimeSteps, SecondCrop, waitForMap=True):
        self.init_livsim()
    
    def call_back_current_timestep(self,
                                   timeStep=None,
                                   nrTimeSteps=None,
                                   SecondCrop=None,
                                   dataExchangeDay=None,
                                   luciaModel=None,
                                   choiceModel=None):

            if luciaModel is not None:
                self.luciaModel = luciaModel

            if timeStep < 0:
                self.init_coupling(nrTimeSteps, SecondCrop, waitForMap=True)
            else:
                self.dynamic_coupling(timeStep, nrTimeSteps,
                                  SecondCrop, dataExchangeDay)
            return


    def get_current_date(self, current_timestep):
        start_year = 1999
        day_time_delta = dt.timedelta(days=((current_timestep - 1) % 365))
        curr_date = dt.date(start_year, 1, 1) + day_time_delta
        curr_month = curr_date.month
        curr_day = curr_date.day
        curr_year = curr_date.year + int((current_timestep - 1)/CONST_YEAR)
        
        return (curr_day, curr_month, curr_year, start_year)


    def dynamic_coupling(self, timeStep, nrTimeSteps, SecondCrop, dataExchangeDay):
        self.print_out_callback("dynamic coupling LIVSIM {}".format(timeStep))
        
        loopIndex = 0
        
        (curr_day, curr_month, curr_year, start_year) = self.get_current_date(timeStep)
        if curr_day == 1:
            dict_livsim_input = self.process_livsim_vars(loopIndex)
            
            dict_livsim_output = self.livsim_instance.run_time_step(dict_livsim_input=dict_livsim_input,
                                                                    coupling=self,
                                                                    lupy=None,
                                                                    curr_month=curr_month, 
                                                                    curr_year=curr_year, 
                                                                    start_year=start_year)
            
            
            self.process_livsim_output(dict_livsim_output)


    def process_livsim_output(self, livsim_model, dict_outputs):
        return None
