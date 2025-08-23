'''
Created on 14.10.2010

@author: jequit
'''
from __future__ import unicode_literals
import os
import sys
from multiprocessing import Process

from PyQt5.QtCore import QObject

from src.core.DebugOutput import DebugAndLog

#from src.lupy.StartLuPy import start_gui

from src.lupy.coupling_window import start_gui


class RunLuPyModel(QObject):
    '''
    Initiate a model run in a separate process
    '''
    def __init__(self, _parent, mapPath, scenarioName, **keyargs):

        # Run lucia as a separate independent process if running on windows
        # by setting parent to None
        
        # to debug and to step into the MainWindow of the control windows set the parent 
        
        parent = _parent
        if os.name == 'nt':
            parent = None
        elif os.name == 'posix':
            pass
        else:
            raise OSError('Lucia not configured to run on os:', os.name)

#         print("Debugging Reggae Windows and I'll pass a parent \nFile: {}  \nFunction: {}".format(__file__, sys._getframe().f_code.co_name))
#         parent = _parent 

        if not parent:
            try:
                self.p = Process(name="{0}_{1}".format("lucia", scenarioName),
                                 target=start_gui,
                                 args=(parent, str(mapPath), str(scenarioName)),
                                 kwargs=keyargs)
                self.p.start()

            except IOError as e:
                DebugAndLog().writeLog("Error in: ## LuciaPCRPyModel ###:", __name__, str(e))
                print("Error calling extern process")
            except (SyntaxError) as e:
                DebugAndLog().writeLog("Error in: ## LuciaPCRPyModel ###:", __name__, str(e))
                print("Error calling extern process")
            except:
                DebugAndLog().writeLog("Error in: ## LuciaPCRPyModel ###:")
                print("LuciaPCRPyModel " + str(sys.exc_info()[0]) + str(sys.exc_info()[1]))
        else:
            start_gui(parent, str(mapPath), str(scenarioName), **keyargs)

        return
