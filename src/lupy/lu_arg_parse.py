import os
import sys
import traceback
import argparse

import warnings
warnings.filterwarnings("ignore", category=DeprecationWarning) 
import imp

from pcraster.framework import DynamicFramework, MonteCarloFramework

if os.name == 'nt':
    from pathos.multiprocessing import freeze_support
elif os.name == 'posix':
    from multiprocessing import freeze_support
else:
    raise OSError('Lucia not configured to run on os:', os.name)

freeze_support()

if os.name == 'nt':
    from mp_mc import MyMonteCarloFramework
from lucia import LuPy as LuPy_built_in

CONST_YEAR = 365


class LuPy_argparse(object):
    def __init__(self, arg_LuPy):
        self.arg_LuPy = arg_LuPy
        os.chdir(self.arg_LuPy['map_path'])
        self.areaMap = self.arg_LuPy["AreaMap="]
        return

    def run(self):
        self.breakConnection = False
        self.myModel = None
        try:
            try:
                lucia_local_import = imp.load_source('lucia', os.path.join(self.arg_LuPy['map_path'], 'lucia.py')).LuPy
                self.myModel = lucia_local_import(self.areaMap, self.call_me_back, self.call_back_current_timestep, **self.arg_LuPy)
                self.call_me_back('Using custom lucia.py engine in maps folder')
            except (ImportError, IOError):
                self.myModel = LuPy_built_in(self.areaMap, self.call_me_back, self.call_back_current_timestep, **self.arg_LuPy)
                self.call_me_back('Using normal built-in lucia.py engine')
            except Exception as msg:
                self.call_me_back(str('Error in lu_arg_parse: ' + str(msg)))
                return

            dynModelFw = DynamicFramework(self.myModel, lastTimeStep=int((self.arg_LuPy["End="])), firstTimestep=1)

            assert self.myModel, self.call_me_back('myModel not defined!')

            if os.name == 'nt':
                self.call_me_back(str('calling mp_mc'))
                mcModel = MyMonteCarloFramework(dynModelFw, nrSamples=int(self.arg_LuPy['variation_nr']), ncpus=self.arg_LuPy["ncpus"])
#                mcModel = MonteCarloFramework(dynModelFw, nrSamples=int(self.arg_LuPy['variation_nr']))
            elif os.name == 'posix':
                mcModel = MonteCarloFramework(dynModelFw, nrSamples=int(self.arg_LuPy['variation_nr']))
                mcModel.setForkSamples(True, int(self.arg_LuPy["ncpus"]))
            else:
                raise OSError('Lucia not configured to run on os:', os.name)
            self.myModel.markAsRunning(True)
            self.call_me_back(str('calling run'))
            mcModel.run()
        except:
            exc_type, exc_value, exc_traceback = sys.exc_info()
            tb_fmt_obj = traceback.format_exception(exc_type, exc_value, exc_traceback)
            for trc in tb_fmt_obj:
                self.call_me_back(str(trc))
        return

    def call_me_back(self, msg):
        print('CCC;' + msg)
        return

    def call_back_current_timestep(self,
                                   timeStep=None,
                                   nrTimeSteps=None,
                                   SecondCrop=None,
                                   dataExchangeDay=None,
                                   luciaModel=None,
                                   choiceModel=None):
        #if timeStep == 1:
            #self.init_coupling(nrTimeSteps, SecondCrop, waitForMap=True)
        #self.dynamic_coupling(timeStep, nrTimeSteps, SecondCrop, dataExchangeDay)
        return


if __name__ == '__main__':
    import pickle

    parser = argparse.ArgumentParser()
    parser.add_argument('-d', '--my_dict', help='get dict', type=str)
    args = parser.parse_args()

    with open(args.my_dict, 'rb') as arg_pkl_cur:
        arg_LuPy = pickle.load(arg_pkl_cur)

    my_LuPy = LuPy_argparse(arg_LuPy)
    my_LuPy.run()
