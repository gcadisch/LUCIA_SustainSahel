import sys
import traceback

from pathos.multiprocessing import ProcessPool
from pcraster.framework import MonteCarloFramework

class MyMonteCarloFramework(MonteCarloFramework):
    '''
    This class takes the MC class from pcraster and
    overrides the run method and defines the a_mc_loop
    new method. We use this class to have a mc loop that
    is multiprocessed. So whenever we need a multiprocessed
    loop use this class instead. Also, I think, this works
    for windows only
    '''
    def __init__(self, userModel, nrSamples=0, ncpus=1):
        MonteCarloFramework.__init__(self, userModel, nrSamples)
        self.ncpus = int(ncpus)
        self.nrSamples = nrSamples

        #self._userModel().call_back_function(str('inside mp_mc'))
        return

    def a_mc_loop(self, sample):
        try:
            #self._userModel().call_back_function(str('begin a_mc_loop'))
            self._incrementIndentLevel()
            self._atStartOfSample(sample)
            self._userModel()._setCurrentSample(sample)

            self._d_model.run()

            self._sampleFinished()
            self._decrementIndentLevel()
            #self._userModel().call_back_function(str('end a_mc_loop'))
        except:
            exc_type, exc_value, exc_traceback = sys.exc_info()
            tb_fmt_obj = traceback.format_exception(exc_type, exc_value, exc_traceback)
            self._userModel().call_back_function(str('The following error occurred during the Sensitivity/MonteCarlo simulation.'))
            for trc in tb_fmt_obj:
                self._userModel().call_back_function(str(trc))
            raise Exception
        return True

    def run(self, premc=True, postmc=True):
        try:
            self._atStartOfScript()
            self._check()

            if premc:
                self._runPremcloop()

            conds_lst = [False]

            self.pp = ProcessPool(nodes=self.ncpus)
            conds_lst = list(self.pp.uimap(self.a_mc_loop, list(range(1, self.nrSamples + 1))))

            self.pp.clear()

            if all(conds_lst):
                if postmc:
                    self._runPostmcloop()
            elif postmc:
                self._userModel().call_back_function(str('Could not do postmc!'))
        except:
            exc_type, exc_value, exc_traceback = sys.exc_info()
            tb_fmt_obj = traceback.format_exception(exc_type, exc_value, exc_traceback)
            self._userModel().call_back_function(str('The following error occurred during Sensitivity/MonteCarlo simulation.'))
            for trc in tb_fmt_obj:
                self._userModel().call_back_function(str(trc))
            raise Exception

        return

if __name__ == '__main__':
    from pathos.multiprocessing import freeze_support
    freeze_support()
