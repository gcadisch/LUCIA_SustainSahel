#!/usr/bin/python2.7
# -*- coding: utf-8 -*-

# preamble to allow importing of modules relative to base folder
import os, sys, inspect
currentdir = os.path.dirname(os.path.abspath(inspect.getfile(inspect.currentframe())))
basedir = os.path.dirname(os.path.dirname(currentdir))
sys.path.insert(0,basedir) 

import os
import shutil
import pprint
import pickle
import cProfile
import time
import datetime
from collections import deque, OrderedDict
import xml.dom.minidom as xml_dom
from fnmatch import fnmatch
import datetime as dt
import calendar
import sys

unicode = unicode if sys.version_info < (3, 0) else __import__("builtins").str

# try:
    # from src.grassland.grasslandModule import readGrasslandDynamic
# except ImportError:
    # _rel_path = os.path.dirname(__file__)
    # _rel_path = os.path.dirname(_rel_path)
    # # sys.path.insert(0, '..')
    # if _rel_path not in sys.path:
        # sys.path.append(str(_rel_path))
    # from grassland.grasslandModule import readGrasslandDynamic
    
import numpy as np
from pcraster import pcraster, Scalar, scalar, slope, report, \
                     ifthenelse, atan, boolean, lookupscalar, \
                     cellarea, celllength, upstream, pcrand, ldd, \
                     windowtotal, subcatchment, lddmask, areaarea, \
                     sqrt, pcror, nominal, timeinputscalar, exp, \
                     pcr2numpy, mapmaximum, maptotal, cover, \
                     areaaverage, accuthresholdflux, ln, sin, acos, \
                     accuthresholdstate, tan, cos, accucapacityflux, \
                     accucapacitystate, accuflux, slopelength, numpy2pcr, \
                     setglobaloption, min, max, abs
from pcraster.framework import DynamicModel, MonteCarloModel, \
                               TimeoutputTimeseries, mcaveragevariance, \
                               mcpercentiles, MonteCarloFramework, \
                               DynamicFramework
print("#####################################")
print(os.getcwd())
print("#####################################")
# try:
#     IC_path = os.path.join(os.path.dirname(__file__), 'initial_ic_part.py')
#     print(IC_path)
#     IC_Initial = imp.load_source('readListInitialisation', IC_path)
# except IOError:
#     print("unable to locate module: " + IC_path)
#     IC_Initial = imp.load_source('readListInitialisation', 'initial_ic_part.py')

try:
    from src.lupy import initial_ic_part as IC_Initial
except ImportError:
    import initial_ic_part as IC_Initial

#===============================================================================
# try:
#     from src.erodep.erodepModule import Erodep as erodep 
# except ImportError:
#     import Erodep as erodep
#===============================================================================


CONST_YEAR = 365

setglobaloption("unittrue")
setglobaloption("matrixtable")
setglobaloption("diagonal")
setglobaloption("radians")

# Oct 2016: This version contains first and second yield and flexible self.dataExchangeDay (self.DecisionDay) for coupling with MP-MAS
# 151214: Version for GUI 2.2. Debugged Plantation_Switch and subsequently self.PlantDensity, which became zero (--> mv)
# 091214: Version merging LuPy with GC rubber version 22.8.DBH; changed lines marked here by tag "#GC"
# 271114: + self.P_LeachTopSub in self.P_Soil_Av_Sub eingefÃ¼gt
# RS: based on following version (Feb 2014):
# Bugfixes in PlantDist_a und RootingDepth
# 150214: Contains second crop, new land cover change logic, weed soil cover (so far without plant competition for resources), planting distances and canopy closure geometry
# 300114: Bugfixes in self.N_Soil_Av_Top etc: max(0, TopSDepth - SoilLoss), so that case SoilLoss > TopSDepth is defined. Same for P and K.
# Further: Planting patterns for soil cover, weed cover, second crop, pedotransfer debug, BDSub debug
# This version contains site - specific changes to RainDuration! self.N_SoluteCon_Leach_Top reduced again (factor 1000 instead of 10)
# 050114: Changed factor in self.N_SoluteCon_Leach_Top from 10 to 1000
# 050114: Run - on, lateral inflow set zero on LDD endpoints to avoid increasing topsoil thickness.
# 260913: New planting pattern and canopy closure routines
# 260713: Version fuer Hanoi - Kurs vom Server (model paper) plus Sergeys / Rebeccas Aenderungen im rubber Modul, bugfix in C_Eroded und self.C_Total_Top
# 020513: self.Infiltration defined for subsoil once topsoil is gone (before used to become 0)
# 150413: Bugfixes in BDTop and self.N_Soil_Av_Top_Conc
# Contains RainDuration to limit infiltration (Ksat) to a fraction of the entire day (as long as hourly loop is not implemented)
# 020413: Erosion can be switched off using self.Terrestrial eq 0
# 27/03/13 contains bugfix in self.SedLoadPix
# 26/03/13 changes in self.dWDst
# Compatible with GUI > 1.2.6
# Contains GC leaching module
# Version: 1.2.2 28.Jan 2013 Contains GC's corrections regarding pixel water balance
# Version: 1.2.1.1 14. Nov 2012 contains bugfixes: Year =  ... , which switched one day too early, and self.CutTreeThisYear =  ... , which partly impeded LUC. LAItot perennials after LUC increased (line 708)
# Version: 1.2.1 13.Oct 2012 contains the rubber module (latex production), bugfix (SubSDepth cannot become zero wrong parameter assignment from GUI to soil.lut)
# Version 1.2, Sep 2012
# Contains P module, changed NPK Plant and Soil reserves, daily updates of bulk density, TPV, FC and PWP, P leaching, no soil water loop
# Update of development - dependent plant parameters from lut in the dynamic, tree age fix. Improved maintenance respiration, soil respiration and leaf shedding functions.
# April 2019: Contains grassland functions written by B Warth originally in external grassland module
# April 2019: Contains monthly outputs for coupled model (heat map for grazed pixels, edible AGB per grazed pixel, managed and free ranging area 

def getLuciaVersionNumber():
    return "11.11.2015"

def loop_index_string(loopIndex):
    if loopIndex == 0:
        return 'SC'
    elif loopIndex == 1:
        return 'IC'
    else:
        return 'XX' # unknown

class LuPy(DynamicModel, MonteCarloModel):  # Uebersetzung von luciaMaster_nc_GUEST.txt vom 29/09/2011 in Python

    def __init__(self, cloneMap, call_back_function, call_back_time_steps, **my_args_Lupy):

        DynamicModel.__init__(self)
        MonteCarloModel.__init__(self)
        #################################################################
        # Schalter zum an und ausmachen der Karten Validierung
        # muss direkt nach dem MonteCarloModel Aufruf initialisiert werden
        self.debug_mode = False
        if self.debug_mode:
            self._Field_members = OrderedDict()
        #################################################################

        self.pause = False
        self.dict_args = my_args_Lupy
        self.myCloneMap = cloneMap
        pcraster.setclone(self.myCloneMap.encode("utf-8"))
        self._cancel_this_run = False
        self.call_back_function = call_back_function
        self.call_back_time_steps = call_back_time_steps

        # self.modules contains a list of module object instances
        # which allow customized processing during iterations
        self.modules = []


        # create a set of active modules that are specified in the lupy args (coming from the GUI)
        if 'modules' in self.dict_args:
            self.active_modules = set(self.dict_args['modules'])
        else:
            self.active_modules = set()


        # das initialisieren der outputs muss am Ende des Dynmaischen Teils gemacht werden da erst dann alle Variablen bekannt sind
        # in der initialisierung wird dann das Flag auf False gesetzt um nicht jedesmal die initialaisierung zu machen
        self.init_output_flag = True
        self.lastPrintedYear = -1

        # prefix of the yield maps.
        # should be unique because I use these to match strings
            # and later on move them to new directory in the postmcloop
            # Also, no underscores allowed
        self.yld_pref = "YldC"

        # list of names for the statistical variables.
            # we just have yield at this point
        self.stat_names = []

        # fill the stat_names with names from the GUIreport.xml
        xml_file = os.path.join(os.getcwd(), "GUIReport.xml")
        if os.path.exists(xml_file):
            with open(xml_file, "r") as f:
                dom = xml_dom.parse(f)
                report_lines = dom.getElementsByTagName("report")

            for report_line in report_lines:
                try:
                    out_name = unicode('')
                    prm_name = unicode(report_line.getAttribute('outfile_name'))
                    suff_Y = unicode(report_line.getAttribute('Y'))
                    suff_D = unicode(report_line.getAttribute('D'))

                    if suff_Y == unicode('True'):
                        out_name = prm_name + 'Y'
                    elif suff_D == unicode('True'):
                        out_name = prm_name + 'D'

                    if len(out_name) > 0:
                        self.stat_names.append(out_name)

                except Exception as msg:
                    self.call_back_function('Error while appending parameter '
                    'output names to stat_names in LuPy from the '
                    'GUIreport.xml:', msg)

        if len(self.stat_names) > 0:
            self.stat_names = [str(i) for i in self.stat_names]

        # list with the confidence intervals of yield for postmcloop
        self.percentiles = list(np.arange(0.1, 0.91, 0.1))

        IC_Initial.readListInitialisation(self)

        if 'grassland' in self.active_modules:
            from src.grassland.grasslandModule import GrasslandModule 
            self.call_back_function('Instantiating Grassland Module')
            grassland_module = GrasslandModule()
            self.add_module('grasslandModule', grassland_module)


        if 'erosion' in self.active_modules:
            from src.erodep.erodepModule import Erodep
            self.call_back_function('Instantiating Erosion Module')
            erosion_module = Erodep()
            self.add_module('erosionModule', erosion_module)


    def __setattr__(self, name, value):
        object.__setattr__(self, name, value)
        if isinstance(value, pcraster._pcraster.Field):
            if self.debug_mode:
                self._Field_members[name] = value


    # this method is used to register a module instance, e.g. grassland module, etc.
    def add_module(self, tag, module):
        module.tag = tag
        self.modules.append(module)
        # instantiate the module

    def get_module(self, tag):
        for module in self.modules:
            if module.tag == tag:
                return module
        return None

    def getCurrentOutputPath(self):
        cd = "."
        if not os.path.exists(cd):
            os.mkdir(cd)
        return cd
    
    def make_a_map_name(self, map_name, map_if_it_fails="standalone_yields.map"):
        # if the new map is needed, we are already one time step further (plus one day). So I need to do minus 1
        suffix = (int((self.currentTimeStep() - 1)) / CONST_YEAR)


        self.call_back_function("timeSuffix {} ".format(suffix))
        fillup_count = 8 + 3 - len(map_name)
        suffix = '{}'.format(suffix).rjust(fillup_count, '0')
        l = list(suffix)
        l.insert(-3, '.')
        suffix = ''.join(l)

        _map_name = os.path.join('1', '{}{}'.format(map_name, suffix))

        self.call_back_function("MapName generated: {}".format(os.path.join(os.getcwd(), _map_name)))
        if not os.path.exists(os.path.join(os.getcwd(), _map_name)):
            self.call_back_function("Map not found !!!    {}".format(_map_name))
            _map_name = map_if_it_fails
            self.call_back_function("I will fall back to this map:    {}".format(_map_name))
        
        return _map_name
    
    def setCouplingMapNameFromMPMAS(self, map_name):
        self.LandCover = nominal(map_name)
        self.LandCoverNameString = map_name
        self.call_back_function("LandCover MapName: {}".format(self.LandCoverNameString))
        
        return
#         if self.currentTimeStep() <= int(self.dataExchangeDay):
#             # suffix = 1
#             self.LandCoverNameString = _map_name = self.my_to_string("LandCoverMPMAS=")
#             self.LandCover = nominal(_map_name)
#             
#         elif (self.currentTimeStep() % CONST_YEAR) ==  (1 + int(self.dataExchangeDay)):
#             suffix = self.currentTimeStep()
#             _map_name = map_name + str(suffix) + ".map"    
#             self.LandCoverNameString = _map_name
#             self.LandCover = nominal(_map_name)
#         
#         
#         self.call_back_function("LandCover MapName: {}".format(self.LandCoverNameString))
#         return
         
    def generateCouplingMapNameFromChoice(self, map_name):
        # a pcraster map is in 8.3 format.
        # 8 char for the file name and 3 for the suffix
        # extra chars of the file name can be time steps values as well. So I need to calculate the suffix lenght
        if len(map_name) < 1 or len(map_name) > 8:
            return "MAP_NAME_ERROR"

        if self.currentTimeStep() <= int(self.dataExchangeDay):
            # suffix = 1
            _map_name = self.my_to_string("LandCover=")
        else:
            _map_name = self.make_a_map_name(map_name)
            
        return _map_name

######################## GUIReport    Anfang ##################

    def handle_report(self, gui_report, locals_from_caller):
#          print(gui_report.getAttribute("outfile_name"))
#          print(gui_report.getAttribute("parameter_name"))

        if gui_report.getAttribute("T") == "True":
            self.add_total_output(gui_report, locals_from_caller)

        if gui_report.getAttribute("TP") == "True":
            self.add_test_point_output(gui_report, locals_from_caller)

        ################################################
        if gui_report.getAttribute("Y") == "True":
            self.add_map_output(gui_report, locals_from_caller, self.yearly_output_list, "Y")

        if gui_report.getAttribute("D") == "True":
            self.add_map_output(gui_report, locals_from_caller, self.daily_output_list, "D")

        if gui_report.getAttribute("EROSION") == "True":
            self.add_map_output(gui_report, locals_from_caller, self.erosion_output_list, "E")


############ ADD Functions #####################################
    def add_total_output(self, gui_report, locals_from_caller):
        if os.path.exists(os.path.join(os.getcwd(), "outflow.map")):
            var = []
            output_file = os.path.join(self.getCurrentOutputPath() , str(gui_report.getAttribute("outfile_name") + "_t.out"))
            x = TimeoutputTimeseries(output_file, self, self.my_to_string("TestPoints="), noHeader=False)
            y = gui_report.getAttribute("parameter_name")
            if x is not None and y is not None:
                var.append(x)
                var.append(y)
                self.total_output_list.append(var)
            else:
                self.call_back_function("Error in add total outputs")
        else:
            self.call_back_function("there is no outflow map ......")

    def add_test_point_output(self, gui_report, locals_from_caller):
        var = []
        output_file = os.path.join(self.getCurrentOutputPath(), str(gui_report.getAttribute("outfile_name") + "_p.out"))
        x = TimeoutputTimeseries(output_file, self, self.my_to_string("TestPoints="), noHeader=False)
        y = gui_report.getAttribute("parameter_name")
        if x is not None and y is not None:
            var.append(x)
            var.append(y)
            self.total_output_list.append(var)
        else:
            self.call_back_function("add testpoint failed")



    def add_map_output(self, gui_report, locals_from_caller, output_list, identifier):
        var = []
        x = gui_report.getAttribute("parameter_name")
        y = os.path.join(self.getCurrentOutputPath(), str(gui_report.getAttribute("outfile_name") + identifier))
        if x is not None and y is not None:
            var.append(x)
            var.append(y)
            output_list.append(var)
        else:
            self.call_back_function("Error add_map_output")


    def get_evaluated_var(self, para_name, locals_from_caller):
        try:
            x = eval(para_name, globals(), locals_from_caller)
        except NameError:
            try:
                x = getattr(self, para_name)
            except    AttributeError:
                x = None
                self.call_back_function("Error unpack Output-Var-Name {0}".format(para_name))
        return x
############# GENERATE Functions ###################################
    def generate_map_outputs(self, output_list, locals_from_caller):
#          if not os.path.exists("./1"):
#              os.mkdir("./1")
        for i in output_list:
            if len(i) == 2:
                var = self.get_evaluated_var(i[0], locals_from_caller)
                if var is not None:
                    file_name = str(i[1])
                    self.report(var, file_name)
                else:
                    self.call_back_function("Error generate_map_outputs_1 {0}".format(i[0]))
            else:
                self.call_back_function("Error generate_map_outputs_2 {0}".format(i[0]))


    def generate_timesseries_output(self, output_list, locals_from_caller):
#          if not os.path.exists("./1"):
#              os.mkdir("./1")
        for t in output_list:
            if len(t) == 2:
                var1 = t[0]  # TimeSeries
                var2 = self.get_evaluated_var(t[1], locals_from_caller)  # Parameter
                if var2 is not None:
                    var1.sample(scalar(var2))
                else:
                    self.call_back_function("Error in generate_times_and_total_series_output {0}".format(t[1]))
            else:
                self.call_back_function("Error in generate_times_and_total_series_output {0}".format(t[1]))

###############################################
    def isMPMAS(self):
        ret = False
        model_name = ""
        if self.dict_args.has_key('ModelName'):
            model_name = self.dict_args['ModelName']
            if model_name == 'MPMAS': 
                ret = True
        return ret
    
    def isChoice(self):
        ret = False
        model_name = ""
        if self.dict_args.has_key('ModelName'):
            model_name = self.dict_args['ModelName']
            if model_name == 'Choice':
                ret = True
        return ret
    
    def isMLL(self):
        ret = False
        model_name = ""
        if self.dict_args.has_key('ModelName'):
            model_name = self.dict_args['ModelName']
            if model_name == 'MLL': 
                ret = True
        return ret
    
    def isLIVSIM(self):
        ret = False
        model_name = ""
        if self.dict_args.has_key('ModelName'):
            model_name = self.dict_args['ModelName']
            if model_name == 'LivSim': 
                ret = True
        return ret
###############################################
    def init_outputs(self, locals_from_caller):
        self.yearly_output_list = []
        self.daily_output_list = []
        self.erosion_output_list = []
        self.testpoint_output_list = []
        self.total_output_list = []

        xml_file = os.path.join(os.getcwd(), "GUIReport.xml")
        if os.path.exists(xml_file):
            with open(xml_file, "r") as f:
                dom = xml_dom.parse(f)
                report_lines = dom.getElementsByTagName("report")

            for report_line in report_lines:
                self.handle_report(report_line, locals_from_caller)
        else:
            self.call_back_function("No GUIReport found")

######################## GUIReport    ENDE ##################
    def isErosionToday(self):
        if self.currentTimeStep() in self.erosion_days:
            return True
        else: False

    def my_to_float(self, key_string):
        if self.dict_args.has_key(key_string):
            return float(str(self.dict_args[key_string]).replace(",", "."))
        else:
            self.call_back_function("{0} is not in export dict".format(key_string))
            return -1.1

    def my_to_int(self, key_string):
        if self.dict_args.has_key(key_string):
            return int(self.dict_args[key_string])
        else:
            self.call_back_function("{0} is not in export dict".format(key_string))
            return -1


    def my_to_string(self, key_string):
        if self.dict_args.has_key(key_string):
            return str(self.dict_args[key_string]).encode("utf-8")
        else:
            self.call_back_function("{0} is not in export dict".format(key_string))
            return "NO"

    def my_string_to_list(self, key_string):
        if self.dict_args.has_key(key_string):
            list_string = str(self.dict_args[key_string]).encode("utf-8")
            list_string = list_string.replace('[', '')
            list_string = list_string.replace(']', '')
            list_string = list_string.replace('\'', '')
            list_string = list_string.split(",")
            return list_string
        else:
            self.call_back_function("{0} is not in export dict".format(key_string))
            return []

    def my_stringlist_to_int(self, key_string):
        return [int(i) for i in self.my_string_to_list(key_string)]

    def getLandcoverMapForYear(self, year):
        landcoverList = self.my_string_to_list("LandCoverMapList=")
        if len(landcoverList) > 0:
            listIndex = year % len(landcoverList)
            if listIndex != self.lastPrintedYear:
                self.call_back_function("Year: {0} Landcover MapIndex {1} -> Mapname: {2}".format(year + 1, listIndex, str(landcoverList[listIndex]).strip()))
            self.lastPrintedYear = listIndex
            return str(landcoverList[listIndex]).strip()
        else:
            return self.my_to_string("LandCover=")

    def my_to_bool(self, key_string):
        if self.dict_args.has_key(key_string):
            if self.dict_args[key_string] == "True":
                return True
            else:
                return False

    def initial_values_from_gui(self):
        # self.End = 365    # [d]
        self.soilTmpAutoFlag = self.my_to_bool(u"SoilTmpAuto=")
        self.nitrogenOnFlag = self.my_to_bool(u"UseNitrogen=")
        self.phosphorusOnFlag = self.my_to_bool(u"UsePhosphorus=")
        self.potassiumOnFlag = self.my_to_bool(u"UsePotassium=")
        self.erosion_days = self.my_stringlist_to_int("erosion=")
        # ------ Maps ------------------------------------------------------------------

        self.AreaMap = self.my_to_string("AreaMap=")
        self.AreaScal = scalar(self.my_to_string("AreaMap="))

        self.SoilUnit = (self.my_to_string("SoilUnit="))  # ("soil.map")                    ## in dynamic nicht ben?tigt, daher kann self. wegbleiben
        self.LandCover = (self.my_to_string("LandCover="))  # ("landcover1.map") ##7.3.14
        
        if self.isMLL():
            self.LandCover = (self.my_to_string("LandCoverMPMAS=")) 
            
        self.LandCoverNameString = self.LandCover
#             self.LandCover = (self.my_to_string("LandCover=")) 
        
        self.TestPoints = (self.my_to_string("TestPoints="))  # ("testpoints.map")    # one point per land use, identical indexing
        self.DEM = (self.my_to_string("DEM="))  # ("dem.map")                      # elevation model
        self.LDD = (self.my_to_string("LDD="))  # ("ldd.map")                      # local drain direction map
        self.Outflow = (self.my_to_string("OUTFLOW="))  # ("outflow.map")              ### ?ndern
        self.Lakes = (self.my_to_string("Lakes="))  # ("lakes.map")                  # lakes (boolean)

        # ------ Initialise daily timeoutputs of  -----------------------------------
        # #self.report(self.LDD, "ldd2")               ##11.3.14

                # ------ CN and CP ratios  -------------------------------
        self.CNtarget_Metab = self.my_to_int("CNtarget_Metab=")  # [] CENTURY 11 - 25. Wanulcas 8
        self.CN_Struc = self.my_to_int("CN_Struc=")  # [] CENTURY fixed ratio, same for soil and surface litter
        self.CN_Active = self.my_to_int("CN_Active=")  # [] CENTURY same for top -    and subsoil
        self.CN_Slow = self.my_to_int("CN_Slow=")  # [] CENTURY same for top -  and subsoil
        self.CN_Passive = self.my_to_int("CN_Passive=")  # [] CENTURY same for top -    and subsoil
        self.CP_Struc = self.my_to_int("CP_Struc=")  # [] same for top -     and subsoil
        self.CP_Active = self.my_to_int("CP_Active=")  # [] same for top -  and subsoil     http://www.ctahr.hawaii.edu/mauisoil/c_nutrients02.aspx
        self.CP_Slow = self.my_to_int("CP_Slow=")  # [] same for top -  and subsoil
        self.CP_Passive = self.my_to_int("CP_Passive=")  # [] same for top -  and subsoil

        # ---------------------------------------------------------------------
        # ------ Decomposition    -----------------------------------------------
        # ---------------------------------------------------------------------
        #  ------  Decomposition constants same for top- and subsoil
        self.k_SurfLitterMetab = self.my_to_float("k_SurfLitterMetab=")  # [] def 0.025
        self.k_SurfLitterStruc = self.my_to_float("k_SurfLitterStruc=")  # [] def 0.0042
        self.k_SoilLitterMetabTop = self.my_to_float("k_SoilLitterMetabTop=")  # []     def 0.05
        self.k_SoilLitterStrucTop = self.my_to_float("k_SoilLitterStrucTop=")  # [] def 0.013429
        self.k_SoilLitterMetabSub = self.my_to_float("k_SoilLitterMetabSub=")  # [] def 0.005
        self.k_SoilLitterStrucSub = self.my_to_float("k_SoilLitterStrucSub=")  # [] def 0.0013429
        self.k_ActiveTop = self.my_to_float("k_ActiveTop=")  # [] def 0.02
        self.k_SlowTop = self.my_to_float("k_SlowTop=")  # [] def 0.000443
        self.k_PassiveTop = self.my_to_float("k_PassiveTop=")  # [] def 0.0000186
        self.k_ActiveSub = self.my_to_float("k_ActiveSub=")  # [] def 0.002
        self.k_SlowSub = self.my_to_float("k_SlowSub=")  # [] def 0.0000443
        self.k_PassiveSub = self.my_to_float("k_PassiveSub=")  # [] def 0.00000186

        self.K_relrate = 0.8  # [] K release on the day of litterfall
        # ------ Respiration fractions    -------------------------------
        self.RespFracGeneral = 0.55  # [] Share of available C respired. If this is changed, then other respiration fractions may need to be changed too (add up to 1).
        self.RespFracSurfLitterStruc2Active = 0.45  # []
        self.RespFracLitterStruc2Slow = 0.30  # []

        self.PI = scalar(3.141592653)  # 5897932384626433832795
        # self.report(self.PI, "PI")           #in repor nach 3.14159 Ende
        # ------ Catchment    -----------------------------------------------
        self.lat = self.my_to_float("lat=")  # radians latitude     ##ben?tigt?
        self.ElevationWeatherStation = scalar(self.my_to_int("ElevationWeatherStation="))  # #scalar muss angebeben sein, sonst kanns nicht mit DEM verrechnet werden

    def initLookupTables(self):

        self.ManagementLUT = ("management.lut")
        self.FertiliserLUT = ("fertiliser.lut")
        self.ManureLUT = ("manure.lut")
        self.IrrigationLUT = ("irrigation.lut")
        self.PlantStressLUT = ("plantstress.lut")
        self.BurnLUT = ("burn.lut")
        self.LandcoverLUT = ("landcover.lut")
        self.AssimilatesLUT = ("assimilates.lut")
        self.NPKPlantLUT = ("npkplant.lut")
        self.PlantQualityLUT = ("plantquality.lut")
        self.SuccessionLUT = ("succession.lut")
        self.LU_SOMInitLUT = ("lusomInit.lut")  # #in dynamic nicht ben?tigt,
        self.PlantImpactLUT = ("plantimpact.lut")
        self.LitterInitLUT = ("litterinit.lut")  # #in dynamic nicht ben?tigt,
        self.SoilLUT = ("soil.lut")  # #in dynamic nicht ben?tigt, daher kann self. wegbleiben
        self.RubberLUT = ("rubber.lut")
        # self.CanopyLUT =          ("singleplant.lut")
        self.CanopyStructureLUT = ("canopystructure.lut")  # currently contains all input parameters for canopy, planting, plantation, other updates #GC
        self.HarvResiduesLUT = ("harvestresidues.lut")
        self.PlantationLUT = ("plantation.lut")  # GC
        self.WeedLUT = ("weeds.lut")  # GC
        self.PruneLUT = ("prune.lut")

        if self.dict_args.has_key('SensitivityRun'):
            if self.dict_args['SensitivityRun']:
                if self.dict_args.has_key("destination_folder"):
                    folder = self.dict_args['destination_folder']
                    s = str(self.dict_args['lut']).replace(".lut", "{0}.lut".format(self.currentSampleNumber() - 1))
                    p = os.path.normpath(os.path.join(folder, s))
                    p = str("./" + os.path.relpath(p, os.getcwd())).replace("\\", "/")

                    if self.dict_args['lut'] == "management.lut":
                        self.ManagementLUT = (p)

                    elif self.dict_args['lut'] == "assimilates.lut":
                        self.AssimilatesLUT = (p)

                    elif self.dict_args['lut'] == "npkplant.lut":
                        self.NPKPlantLUT = (p)

                    elif self.dict_args['lut'] == "landcover.lut":
                        self.LandcoverLUT = (p)

                    elif self.dict_args['lut'] == "soil.lut":
                        self.SoilLUT = (p)

                    elif self.dict_args['lut'] == "plantation.lut":
                        self.PlantationLUT = (p)

                    elif self.dict_args['lut'] == "canopystructure.lut":
                        self.CanopyStructureLUT = (p)

                    elif self.dict_args['lut'] == "fertiliser.lut":
                        self.FertiliserLUT = (p)

                    elif self.dict_args['lut'] == "litterinit.lut":
                        self.LitterInitLUT = (p)

                    elif self.dict_args['lut'] == "manure.lut":
                        self.ManureLUT = (p)

                    elif self.dict_args['lut'] == "prune.lut":
                        self.PruneLUT = (p)

                    elif self.dict_args['lut'] == "lusomInit.lut":
                        self.LU_SOMInitLUT = (p)

                    elif self.dict_args['lut'] == "harvestresidues.lut":
                        self.HarvResiduesLUT = (p)

                    elif self.dict_args['lut'] == "plantimpact.lut":
                        self.PlantImpactLUT = (p)

                    else:
                        raise ValueError('Sensitivity LUT (%s) not updated!' % 
                                         self.dict_args['lut'])


                    self.call_back_function("Current SensitivityRun variation LUT File name{0}".format((p)))

    def initial(self):
        self.initial_values_from_gui()
        if self.dict_args.has_key('coupling_sequence'):
            try:
                dday = int(self.dict_args['coupling_sequence'])
            except ValueError:
                dday = 305

            self.DecisionDay = scalar(dday)  # (305)  # Julian day when decisions on land use are taken
        else:
            self.DecisionDay = scalar(305)  # Julian day when decisions on land use are taken


        # ---------------------------------------------------------------------
        # ------ LandCover    ---------------------------------------------------
        # ---------------------------------------------------------------------
        # ------ Crop rotation: Check whether a second crop per season is grown in any land use ---------------------------------------------------------------------------------------------------------------------
        self.SecondCrop_YesNoList = np.genfromtxt(r'management.lut', dtype=int, skip_header=True, usecols=13)
        self.sum_SecondCrop_YesNoList = sum(self.SecondCrop_YesNoList)  # OK
        if self.sum_SecondCrop_YesNoList > 0:
            self.SecondCrop_On = 1
            # print( "Second crop found in one or more land uses, total is %d" % self.sum_SecondCrop_YesNoList)
        else:
            self.SecondCrop_On = 0
            # print("No second crop found in any land use")

        if self.isMPMAS() or self.isChoice() or self.isLIVSIM() or self.isMLL():
            self.call_back_time_steps(-1, -1, self.SecondCrop_On, -1, self)

        # ------ Time series (Weather data) -----------------------------------
        self.Rainfall = ("rain1.tss")  # [mm/d] Measured rainfall
        self.I_ET0 = ("eto1.tss")  # [mm/d] Measured reference ETP
        self.Radiation = ("solarradiation1.tss")  # [W/m^2] Measured radiation (daily)
        self.Temp = ("airtemperature1.tss")  # [°C]     Measured daily air temperature
        self.SoilTemp = ("soiltemperature1.tss")  # [°C] Measured daily soil temperature at ~5cm depth

        if self.soilTmpAutoFlag == True:
            print("Automatic soil temp is on")
        else:
            print("Automatic soil temp is off")
        self.initLookupTables()
        # --------------------------------------------------------------------------------------------------------------
        # ------ Topography     -------------------------------------------------------------------------------------------
        # --------------------------------------------------------------------------------------------------------------
        self.pixelsize = cellarea()  # [m^2]
        self.Slope = slope(self.DEM)  # [dec %] must be range 0 - 1 (else check DEM resolution)
        self.SlopeDegrees = scalar(atan(self.Slope)) * 180. / self.PI
        self.SlopeLengthMin = scalar(100.)
        self.SlopeLength = scalar(slopelength(self.LDD, 1))
        self.SlopeAngle = scalar(cos(self.Slope))
        self.SlopeLenghtEffective = ifthenelse(self.SlopeAngle == 0, 0, scalar(self.SlopeLength / self.SlopeAngle))

        self.RainMap = scalar(self.AreaMap)  # defining area for rainfall (scalar)
        # Pixelnumber = maptotal(self.RainMap)
        # Area = areaarea(self.AreaMap)/10000. # [ha]
        self.Pits = ifthenelse(scalar(self.LDD) == 5, boolean(1), 0)
        self.LDD_Endpoints = ifthenelse(upstream(self.LDD, self.RainMap) == 0, boolean(1), 0)
        self.pixelLength = celllength()
        self.Pits_scal = ifthenelse(self.LDD == ldd(5), scalar(0), 1)  # Pits sind 0,  alles andere 1,    scalar für windowtotal
        self.CentrePit = ifthenelse(pcrand(self.Pits_scal == 0, windowtotal(self.Pits_scal, 3 * self.pixelLength) == 8), boolean(1), 0)  # wenn Pits_scal/Out und ganz umringt von anderen Pixeln (8),    1,    0
        self.Outflows = ifthenelse(pcrand(self.Pits_scal == 0, windowtotal(self.Pits_scal, 3 * self.pixelLength) != 8), boolean(1), 0)
        # self.report (self.CentrePit, "centrepit")
        # self.report (self.Outflows, "outflows")

        # ------ Lake-related  -----------------------------------------------
        self.LakeCatchment = subcatchment(self.LDD, self.Lakes)  # Catchment area feeding into lake
        self.LakeLDD = lddmask(self.LDD, self.LakeCatchment)  # - nichts                                        # Local drain direction map for area feeding into the lake
        self.NoLakeCatch = scalar(self.AreaMap) - scalar(self.LakeCatchment)  # Rest of catchment, not feeding into lake
        self.LakeArea = areaarea(self.Lakes)  # [m^2]  aber wirklich area von nicht-Lake gewünscht?
        self.rLake = ifthenelse(self.LakeArea == 0, 0, sqrt(self.LakeArea / self.PI))  # [m]

        # --------------------------------------------------------------------------------------------------------------
        # ------ Constants (generic rates and initialisation of stocks)     -----------------------------------------------
        # --------------------------------------------------------------------------------------------------------------
        # ------ Meteo ------------------------------------------------------------------------------------------
        self.k_diff = scalar(0.72)  # []
        self.k_dirblack = scalar(0.6)
        self.k_global = scalar(0.54)  # [] Corresponds to k_dirtotal in WOFOST
        # ------ Soil related ------------------------------------------------------------------------------------------
        self.numberOfHorizons = 2.
        # ------ Soil temperature --------------------------------------------------------------------------------------
        self.SoilTTop = scalar(20)
        self.SoilTSub = scalar(15)
        self.TempLimSub = scalar(1)
        self.WatLimSub = scalar(1)

        # ------ Soil chemical    -----------------------------------------------
        self.N_MinImm_Top = scalar(0)
        self.N_MinImm_Top_Cum = scalar(0)
        self.N_MinImm_Sub = scalar(0)
        self.N_MinImm_Sub_Cum = scalar(0)
        self.P_MinImm_Top = scalar(0)  # [Mg/ha]
        self.P_MinImm_Sub = scalar(0)  # [Mg/ha]
        self.K_min_Top = scalar(0)
        self.K_min_Sub = scalar(0)

        self.P_Soil_Stable_Top = scalar(0.5)  # [Mg/ha]
        self.P_Soil_Stable_Sub = scalar(1)  # 4 * self.P_Soil_Av_Sub # [Mg/ha]
        self.Al_ox_Top = scalar(0.01)  # [] oxalate extractable Al in kg/kg soil
        self.Al_ox_Sub = scalar(0.05)  # [] oxalate extractable Al in kg/kg soil

        # ------ Hydrological constants -------------------------------------------------------------------------------
        self.PondMax = scalar(2)  # Maximum ponding volume [mm]
        self.SurfaceStorage = scalar(1.5)  # [mm] # Actual ponding volume
        self.Capillary = scalar(0)  # [mm]
        self.Overflow = scalar(0)  # [mm] # Saturation overflow
        self.alpha_infilt = scalar(0.85)  # [] Constant referring to texture
        self.RainDuration = scalar(2)  # [h] Average duration of heavy erosive events

        self.DailyRain_Cum = scalar(0)
        self.Infiltration_Cum = scalar(0)
        self.DeepInfiltration_Cum = scalar(0)
        self.Percolation_Cum = scalar(0)
        self.Capillary_Cum = scalar(0)
        self.TranspAct_Cum = scalar(0)
        self.EvapSoil_Cum = scalar(0)
        self.EvapTransp_Cum = scalar(0)
        self.DischargeOut_Cum = scalar(0)
        self.SubsoilWaterLoss_Cum = scalar(0)
        self.PixelRunoff_Cum = scalar(0)
        self.Hortonian_Cum = scalar(0)
        self.Overflow_Cum = scalar(0)
        self.LandscapeRunoff_mm_Cum = scalar(0)
        self.LandscapeRunon_mm_Cum = scalar(0)
        self.LandscapeLateral_Cum = scalar(0)

        # ------ Leaching ------------------------
        self.K_LeachTopSub = scalar(self.AreaMap) * 0  # [Mg/ha]
        self.N_LeachTopSub_Cum = scalar(0)
        self.P_LeachTopSub_Cum = scalar(0)
        self.N_LeachLatOutTop_Cum = scalar(0)
        self.N_LeachVertOutSub_Cum = scalar(0)
        self.P_LeachVertOutSub_Cum = scalar(0)
        self.P_LeachLatOutTop_Cum = scalar(0)
        self.N_LeachLatInTop_Cum = scalar(0)
        self.N_LeachLatOutSub_Cum = scalar(0)
        self.N_LeachLatInSub_Cum = scalar(0)

        # ------ Erosion / self.Deposition ----------------------------
        self.SedConc_thresh = scalar(0.25)  # [Mg/m^3] Yu, Soil Sci. Soc. Am. J. 67:251 to 257 (2003) gives 100kg/m^3 for 10% slope.
        self.EntrainmentCoeffBarePlotTop = scalar(26)  # [Mg soil / mm rain / ha] Entrainment coefficient, erosive force of flow in Wanulcas 0.002 [Mg soil mm - 1 m - 2]
        self.EntrainmentCoeffBarePlotSub = scalar(8)  # [Mg soil / mm rain / ha] Entrainment coefficient, erosive force of flow in Wanulcas 0.002 [Mg soil mm - 1 m - 2]
        self.SedLoadLand_Cum = scalar(0)
        self.Deposition_Cum = scalar(0)
        self.C_Eroded = scalar(0)  # needed?
        self.EnrichmentFactor_N = scalar(1.9)
        self.EnrichmentFactor_P = scalar(1)
        self.EnrichmentFactor_K = scalar(1)
        self.SedLoadPixCum = scalar(0)
        self.SoilLoss = scalar(0)
        self.SoilLossCum = self.SoilLoss
        self.Sed_N_av_PixTop = scalar(0)
        self.Sed_N_av_PixSub = scalar(0)
        self.Sed_P_av_PixTop = scalar(0)
        self.Sed_P_av_PixSub = scalar(0)
        self.Sed_K_av_PixTop = scalar(0)
        self.Sed_K_av_PixSub = scalar(0)
        self.N_depos_runon = scalar(0)
        self.P_depos_runon = scalar(0)
        self.K_depos_runon = scalar(0)

        # ------ Lake-related  -----------------------------------------------
        self.WatLake = scalar(0)  # [m^3]
        self.MaxResrDepth = scalar(5)  # [m]     # Maximum depth at centre of a (circular) pond
        self.ActWatLake = scalar(0)
        self.LakeLeak = scalar(0)  # [mm]
        self.LakeLeakFraction = scalar(0.005)  # [] share of 1
        self.LakeOverFlow = scalar(0)
        self.LakeOverTot = scalar(0)  # m^3/pixel

        # ------ Stream-related     ----------------------------------------------
        self.I_SurfLossFrac = scalar(0.05)  # []

        # ------ Management related constants ---------------------------------
        # ------ Burning ------------------------------------------------------
        # self.RatioStrucInCollected = 0.85        # []
        self.N_Burn2Ash = scalar(0.025)  # []
        self.P_Burn2Ash = scalar(0.222)  # []
        self.K_Burn2Ash = scalar(0.497)  # []
        self.N_Ash = scalar(0)
        self.N_Ash_Cum = scalar(0)
        self.P_Ash = scalar(0)
        self.K_Ash = scalar(0)
        self.N2Air = scalar(0)
        self.P2Air = scalar(0)
        self.K2Air = scalar(0)
        self.N2Air_Cum = scalar(0)
        self.P2Air_Cum = scalar(0)
        self.K2Air_Cum = scalar(0)

        # ------ Fertiliser and manure application --------------------------------------------------------------------
        self.N_FertiliserApplication1 = scalar(0)
        self.N_FertiliserApplication2 = scalar(0)
        self.N_FertiliserApplication3 = scalar(0)
        self.N_FertiliserApplication4 = scalar(0)
        self.N_FertiliserApplication5 = scalar(0)
        self.N_FertiliserApplication6 = scalar(0)
        self.P_FertiliserApplication1 = scalar(0)
        self.P_FertiliserApplication2 = scalar(0)
        self.P_FertiliserApplication3 = scalar(0)
        self.P_FertiliserApplication4 = scalar(0)
        self.P_FertiliserApplication5 = scalar(0)
        self.P_FertiliserApplication6 = scalar(0)
        self.K_FertiliserApplication1 = scalar(0)
        self.K_FertiliserApplication2 = scalar(0)
        self.K_FertiliserApplication3 = scalar(0)
        self.K_FertiliserApplication4 = scalar(0)
        self.K_FertiliserApplication5 = scalar(0)
        self.K_FertiliserApplication6 = scalar(0)
        self.N_Fert_Cum = scalar(0)
        self.P_Fert_Cum = scalar(0)
        self.K_Fert_Cum = scalar(0)

        # ------ Plant-related constants ---------------------------------------
        # self.CutTreeThisYear = 0
        self.PlantPlant = 0
        # ------ Initial age of present vegetation needed in GUI
        self.PlantAge = scalar(0)

        self.Tcum = scalar(0)  # [degreeday]     # Cumulative temperature sum
        self.Q10 = scalar(1.8)  # []
        self.YieldCum = scalar(0)
        # self.dataExchangeDay = ifthenelse(self.DecisionDay == 1, 365, self.DecisionDay - 1)      # day of data transfer to decision-making model
        self.dataExchangeDay = ifthenelse(self.DecisionDay == 1, 365, self.DecisionDay)  # day of data transfer to decision-making model

        self.rootExtFact = scalar(0.1)
        self.y0FineRoots = scalar(0.01)
        self.coeffFineRoots = scalar(0.4)
        self.expoFineRoots = scalar(0.5)
        self.rootTortuosity = scalar(1.5)
        self.Wso = scalar(0)  # [Mg/ha] at beginning of the year
        self.WDst = scalar(0)  # [Mg/ha] death stems at beginning of the year #GC
        self.NFix = scalar(0)
        self.N_PlantUptake = scalar(0)  # [Mg/ha]
        self.N_PlantUpCum = scalar(0)  # [Mg/ha]
        self.P_PlantUpCum = scalar(0)  # [Mg/ha]
        self.K_PlantUpCum = scalar(0)  # [Mg/ha]
        self.N_PlantUptake_Top = scalar(0)
        self.P_PlantUptake_Top = scalar(0)
        self.K_PlantUptake_Top = scalar(0)
        self.N_PlantUptake_Sub = scalar(0)
        self.P_PlantUptake_Sub = scalar(0)
        self.K_PlantUptake_Sub = scalar(0)

        self.NFix_Cum = scalar(0)
        self.N_Exported_Cum = scalar(0)
        self.P_Exported_Cum = scalar(0)
        self.K_Exported_Cum = scalar(0)

        # ------ Rubber related ---------------------
        self.LatexTapping_cum = scalar(0)  # GC
        self.LatexTapping_yearly = scalar(0)  # GC

        # ------ Weeds ------------------
        self.LAIWeedun = scalar(0)
        self.LAIWeedop = scalar(0)
        self.LAIWeed = scalar(0)


        # ------ SOM  ---------------------------------------------------------
        self.Act_C_Dep = scalar(0)
        self.Slow_C_Dep = scalar(0)
        self.Pass_C_Dep = scalar(0)
        self.Active_C_Erod_PixTop = scalar(0)
        self.Active_C_Erod_PixSub = scalar(0)
        self.Slow_C_Erod_PixTop = scalar(0)
        self.Slow_C_Erod_PixSub = scalar(0)
        self.Passive_C_Erod_PixTop = scalar(0)
        self.Passive_C_Erod_PixSub = scalar(0)

        #  ------  Decomposition constants same for top- and subsoil - do not uncomment, if used with GUI!
        # self.k_SurfLitterMetab = scalar(0.025)    # [] def 0.025
        # self.k_SurfLitterStruc = scalar(0.0042)     # [] def 0.0042
        # self.k_SoilLitterMetabTop = scalar(0.05)  # []    def 0.05
        # self.k_SoilLitterStrucTop = scalar(0.013429)  # [] def 0.013429
        # self.k_SoilLitterMetabSub = scalar(0.005)  # [] def 0.005
        # self.k_SoilLitterStrucSub = scalar(0.0013429)  # [] def 0.0013429
        # self.k_ActiveTop = scalar(0.02)     # [] def 0.02
        # self.k_SlowTop = scalar(0.000443)  # [] def 0.000443
        # self.k_PassiveTop = scalar(0.0000186)  # [] def 0.0000186
        # self.k_ActiveSub = scalar(0.002)  # [] def 0.002
        # self.k_SlowSub = scalar(0.0000443)    # [] def 0.0000443
        # self.k_PassiveSub = scalar(0.00000186)    # [] def 0.00000186

        self.K_relrate = scalar(0.8)  # [] K release on the day of litterfall
        self.CO2_C_Profile_Cum = scalar(0)

        # ------ Respiration fractions    -------------------------------
        self.RespFracGeneral = scalar(0.55)  # [] Share of available C respired. If this is changed, then other respiration fractions may need to be changed too (add up to 1).
        self.RespFracSurfLitterStruc2Active = scalar(0.45)  # []
        self.RespFracLitterStruc2Slow = scalar(0.30)  # []

        # ------ CN and CP ratios  -------------------------------
        # self.CNtarget_Metab = scalar(25)  # [] CENTURY 11 - 25. Wanulcas 8
        # self.CN_Struc = scalar(150)     # [] CENTURY fixed ratio, same for soil and surface litter
        # self.CN_Active = scalar(8)    # [] CENTURY same for top -     and subsoil
        # self.CN_Slow = scalar(11)  # [] CENTURY same for top -    and subsoil
        # self.CN_Passive = scalar(11)  # [] CENTURY same for top -  and subsoil
        # self.CP_Struc = scalar(1000)  # [] same for top -  and subsoil
        # self.CP_Active = scalar(250)  # [] same for top -  and subsoil     http://www.ctahr.hawaii.edu/mauisoil/c_nutrients02.aspx
        # self.CP_Slow = scalar(300)    # [] same for top -     and subsoil
        # self.CP_Passive = scalar(400)  # [] same for top -    and subsoil

        # -------------------------------------------------------------------------------------------------------------
        # ------ Values read from look-up tables  ----------------------------------------------------------------------
        # --------------------------------------------------------------------------------------------------------------

        # ------ Soil related ------------------------------------------------------------------------------------------
        # ------ Soil physical    -----------------------------------------------
        self.TopSDepth_ini = lookupscalar(self.SoilLUT, 1, self.SoilUnit)  # [cm]
        self.TopSDepth = lookupscalar(self.SoilLUT, 1, self.SoilUnit)  # [cm]
        self.SubSDepth = lookupscalar(self.SoilLUT, 2, self.SoilUnit)  # [cm]
        self.SoilDepth = self.TopSDepth + self.SubSDepth  # [cm]
        self.StonesTop = lookupscalar(self.SoilLUT, 3, self.SoilUnit)  # [dec % vol] Stone contents
        self.StonesSub = lookupscalar(self.SoilLUT, 4, self.SoilUnit)  # [dec % vol]
        # Column 5 and 6 used internally in GUI, not read by script
        self.BDTop = lookupscalar(self.SoilLUT, 29, self.SoilUnit)  # Bulk density [g cm^ - 3] = [Mg m^ - 3]
        self.BDSub = lookupscalar(self.SoilLUT, 30, self.SoilUnit)  # [g cm^ - 3]
        self.SandTop = lookupscalar(self.SoilLUT, 7, self.SoilUnit)  # [dec % vol] Sand contents
        self.SandSub = lookupscalar(self.SoilLUT, 8, self.SoilUnit)  # [dec % vol]
        self.ClayTop = lookupscalar(self.SoilLUT, 9, self.SoilUnit)  # [dec % vol] Clay contents
        self.ClaySub = lookupscalar(self.SoilLUT, 10, self.SoilUnit)  # [dec % vol] Clay contents
        self.P_Sorp_Clay_Top = self.ClayTop  # []  hier kann ein Koeffizient fuer Tongehalt eingebaut werden
        self.P_Sorp_Clay_Sub = self.ClaySub  # []  hier kann ein Koeffizient fuer Tongehalt eingebaut werden
        self.Corg_Top = lookupscalar(self.SoilLUT, 11, self.SoilUnit)  # Soil organic carbon:  [% weight]
        self.Corg_Sub = lookupscalar(self.SoilLUT, 12, self.SoilUnit)  # [% weight]
        self.C_SOMTop = self.Corg_Top * self.TopSDepth * self.BDTop  #       # [Mg/ha] =    [%] * [cm] * [Mg/m^3]
        self.C_SOMSub = self.Corg_Sub * self.SubSDepth * self.BDSub  # [Mg/ha]
        self.NT_Top = lookupscalar(self.SoilLUT, 13, self.SoilUnit) * self.BDTop * self.TopSDepth / 10.  # [Mg/ha]
        self.NT_Sub = lookupscalar(self.SoilLUT, 14, self.SoilUnit) * self.BDSub * self.SubSDepth / 10.  # [Mg/ha]
        self.CN_Soil_Top = ifthenelse(self.NT_Top == 0, 25, min(100, max(3, self.C_SOMTop / self.NT_Top)))
        # self.report(self.CN_Soil_Top,"cn_sot")
        self.CN_Soil_Sub = ifthenelse(self.NT_Sub == 0, 25, self.C_SOMSub / self.NT_Sub)
        self.N_Soil_Av_Top = lookupscalar(self.SoilLUT, 15, self.SoilUnit) * self.BDTop * self.TopSDepth / 10.  # [Mg/ha]
        self.N_Soil_Av_Sub = lookupscalar(self.SoilLUT, 16, self.SoilUnit) * self.BDSub * self.SubSDepth / 10.  # [Mg/ha]
        self.P_Soil_Av_Top = lookupscalar(self.SoilLUT, 17, self.SoilUnit) * self.BDTop * self.TopSDepth / 10000.  # Conversion [mg/kg] to [Mg/ha]
        self.P_Soil_Av_Sub = lookupscalar(self.SoilLUT, 18, self.SoilUnit) * self.BDSub * self.SubSDepth / 10000.  # [Mg/ha]
        self.K_Soil_Av_Top = lookupscalar(self.SoilLUT, 19, self.SoilUnit) * self.BDTop * self.TopSDepth / 10.
        self.K_Soil_Av_Sub = lookupscalar(self.SoilLUT, 20, self.SoilUnit) * self.BDTop * self.TopSDepth / 10.  # [Mg/ha]
        # self.Al_ox_Top = lookupscalar(self.SoilLUT, 38, self.SoilUnit) # [] oxalate extractable Al in kg/kg soil
        self.P_Sorp_Alox_Top = 1 * self.Al_ox_Top  # [] hier kann ein Koeffizient fuer den Sorptionsfaktor eingebaut werden
        # self.Al_ox_Sub = lookupscalar(self.SoilLUT, 39, self.SoilUnit) # [] oxalate extractable Al in kg/kg soil
        self.P_Sorp_Alox_Sub = 1 * self.Al_ox_Sub  # [] hier kann ein Koeffizient fuer den Sorptionsfaktor eingebaut werden
        self.pH_Top = lookupscalar(self.SoilLUT, 21, self.SoilUnit)
        self.pH_Sub = lookupscalar(self.SoilLUT, 22, self.SoilUnit)
        self.KsatParent = lookupscalar(self.SoilLUT, 23, self.SoilUnit)  # [mm/d]
        self.P_Desorp_Scaling = scalar(0.00015)  # 0.00005 # []
        self.P_conc_in_leachate = scalar(0.01)  # [mg/L]
        self.P_SorpCoeff = lookupscalar(self.SoilLUT, 26, self.SoilUnit)  # [] share of 1
        self.P_Release_Parent = lookupscalar(self.SoilLUT, 27, self.SoilUnit)  # [mg/kg/d]
        self.K_Release_Parent = lookupscalar(self.SoilLUT, 28, self.SoilUnit)  # [mg/kg/d]
        self.TPVTop_rel = lookupscalar(self.SoilLUT, 31, self.SoilUnit)  # [dec % vol]
        self.TPVTop = self.TPVTop_rel * self.TopSDepth * 10  # [] * 10 * Depth[cm] = [mm] Water contents at total pore volume
        self.TPVSub_rel = lookupscalar(self.SoilLUT, 32, self.SoilUnit)  # [dec % vol]
        self.TPVSub = self.TPVSub_rel * self.SubSDepth * 10  # [mm]
        self.FCTop = lookupscalar(self.SoilLUT, 33, self.SoilUnit) * self.TopSDepth * 10  # [mm] Water contents at field capacity
        self.FCSub = lookupscalar(self.SoilLUT, 34, self.SoilUnit) * self.SubSDepth * 10  # [mm]
        self.PWPTop = lookupscalar(self.SoilLUT, 35, self.SoilUnit) * self.TopSDepth * 10  # [mm] Water contents at permanent wilting point
        self.PWPSub = lookupscalar(self.SoilLUT, 36, self.SoilUnit) * self.SubSDepth * 10  # [mm]
        self.lambdaTop = lookupscalar(self.SoilLUT, 37, self.SoilUnit)  # [] Poresize distribution index
        self.lambdaSub = lookupscalar(self.SoilLUT, 38, self.SoilUnit)  # []
        self.KsatTop = lookupscalar(self.SoilLUT, 39, self.SoilUnit)  # [mm/d] Saturated hydraulic conductivity
        self.KsatSub = lookupscalar(self.SoilLUT, 40, self.SoilUnit)  # [mm/d]
        self.PsiETop = lookupscalar(self.SoilLUT, 41, self.SoilUnit)  # [kPa] Matric potential at air entry or [m] water column above groundwater
        self.PsiESub = lookupscalar(self.SoilLUT, 42, self.SoilUnit)    # [kPa] Matric potential at air entry or [m] water column above groundwater
        self.TopWat = lookupscalar(self.SoilLUT, 24, self.SoilUnit) * self.TPVTop  # [mm]
        self.SubWat = lookupscalar(self.SoilLUT, 25, self.SoilUnit) * self.TPVSub  # [mm]

        # ------ Derived soil variables -------------------------------------------------------------
        self.P_min_Top = 0.01 / self.BDTop * (self.TopSDepth / 100)  # originally 0.01 / ...., which prevented P stress
        self.P_min_Sub = 0.01 / self.BDSub * (self.SubSDepth / 100)

        # ------ Hydrological variables ---------------------------------------------------------------------
        # ------ Derived hydrological variables -------------------------------------------------------------
        self.NetCapillTop = ifthenelse(1 + 3 * self.lambdaTop == 0, 0, 101.2 * self.PsiETop * (2 + 3. * self.lambdaTop) / (1 + 3. * self.lambdaTop))  # #passt 14.3.14     # [mm] Net capillary drive 101.2 is conversion from [kPa] to [mm] head
        self.NetCapillSub = ifthenelse(1 + 3 * self.lambdaSub == 0, 0, 101.2 * self.PsiESub * (2 + 3. * self.lambdaSub) / (1 + 3. * self.lambdaSub))  # #passt 14.3.14     # [mm] Net capillary drive 101.2 is conversion from [kPa] to [mm] head
        # self.report(self.NetCapillSub,"netcaps")

        # ------ Derived leaching variables -----------------------------------------------
        self.NO3_in_N_Conc_Top = 0.1 + 0.1 * self.pH_Top  # #nur in initial
        self.NO3_in_N_Conc_Sub = 0.1 + 0.1 * self.pH_Sub  # #nur in initial
        self.AdsCoeffNO3_Top = (max(0, 0.7 - 0.14 * self.pH_Top) + (0.002 * self.ClayTop * 100))  # adopted from Suprayogo et al 2002, changed min to max, otherwise negative values
        self.AdsCoeffNO3_Sub = (max(0, 0.7 - 0.14 * self.pH_Sub) + (0.002 * self.ClaySub * 100))  # adopted from Suprayogo et al 2002, changed min to max, otherwise negative values
        self.AdsCoeffNH4_Top = 0.18 * self.pH_Top + 0.02 * (1 - self.SandTop) * 100 + 0.16 * self.C_SOMTop  # adopted from Suprayogo et al 2002
        self.AdsCoeffNH4_Sub = 0.18 * self.pH_Sub + 0.02 * (1 - self.SandSub) * 100 + 0.16 * self.C_SOMSub
        self.Adsorption_Coeff_N_Top = max(0, ((self.AdsCoeffNO3_Top + self.TPVTop_rel) * (self.AdsCoeffNH4_Top + self.TPVTop_rel)) / (self.AdsCoeffNO3_Top + self.NO3_in_N_Conc_Top * (self.AdsCoeffNH4_Top - self.AdsCoeffNO3_Top) + self.TPVTop_rel))  # #passt 14.3.14
        self.Adsorption_Coeff_N_Sub = max(0, ((self.AdsCoeffNO3_Sub + self.TPVSub_rel) * (self.AdsCoeffNH4_Sub + self.TPVSub_rel)) / (self.AdsCoeffNO3_Sub + self.NO3_in_N_Conc_Sub * (self.AdsCoeffNH4_Sub - self.AdsCoeffNO3_Sub) + self.TPVSub_rel))  # #passt 14.3.14

        # ------ Derived erosion variables -----------------------------------------------
        self.TopSDepthOnceEroded = self.TopSDepth
        self.SubSDepthEroded = self.SubSDepth

        # Initialisation after CM erosion initialisation
        for module in self.modules:
            if callable(getattr(module, 'erodepInitial', None)):
                module.erodepInitial(self)
      

        # ------ Weeds    --------------------------------------------------------
        # Weed always applies to both intercropped species, thus not in IC block. lookupscalar ends on self.LandCover, not self.LandCoverSwitch
        self.Weed_Switch = lookupscalar(self.ManagementLUT, 9, self.LandCover)  # at the moment only weeds in rubber
        self.LAIRGRmax = ifthenelse(self.Weed_Switch == 1, lookupscalar(self.WeedLUT, 1, self.LandCover), 0.000001)  # [ha ha-1 d-1] Maximum relative increase in weed LAI [ha ha-1 d-1] WOFOST RGRLAI = 0.0294 for maize
        # self.Weeding1st = ifthenelse(self.Weed_Switch == 1, lookupscalar(self.WeedLUT, 2, self.LandCover), 0.000001)    # [days after planting] First weeding after planting annual crop
        # self.Weeding2nd = ifthenelse(self.Weed_Switch == 1, lookupscalar(self.WeedLUT, 3, self.LandCover), 0.000001)    # [days after planting] Second weeding after planting annual crop
        # self.Weedingyearly1 = ifthenelse(self.Weed_Switch == 1, lookupscalar(self.WeedLUT, 4, self.LandCover), 0.000001)    # [Julian Day] First yearly weeding in perenials
        # self.Weedingyearly2 = ifthenelse(self.Weed_Switch == 1, lookupscalar(self.WeedLUT, 5, self.LandCover), 0.000001)    # [Julian Day] First yearly weeding in perenials

        # ------ Intercrop-Teil ---------------------------------------------------------------------------------------------------------------------
        # Definiere 2 landnutzungskarten, denen Werte aus den LUT zugeordnet werden. self.LandCover für Sole cropping (SC), self.LandCover_IC für intercropping (IC)
        self.LC_Intercropped = nominal(lookupscalar(self.PlantationLUT, 5, self.LandCover))
        # self.report(self.LC_Intercropped, "lc_ic")  # OK
        # self.LandCover_SC = self.LandCover
        # self.LandCover_IC = ifthenelse(self.LC_Intercropped != 0, self.LC_Intercropped, self.LandCover)
        self.IC_YesNoList = np.genfromtxt(r'plantation.lut', dtype=int, skip_header=True, usecols=4)
        self.sum_IC_YesNoList = sum(self.IC_YesNoList)  # OK
        if self.sum_IC_YesNoList > 0:
            self.IntercropModuleOn = 1
        else:
            self.IntercropModuleOn = 0

        # Definiere wie oft der folgende loop durchläuft: 1 x bei SC, 2 x bei Intercropping
        if self.IntercropModuleOn == 0:
            # print("Intercrop in initial off")      # OK
            self.IC_rounds = 1
        else:
            # print("Intercrop in initial on")     # OK
            self.IC_rounds = 2
        # Loop Runden definieren
        SC = 0
        IC = 1
        # Landcover maps für beide loop-Runden definieren
        self.LandCoverList = [None, None]
        self.LandCoverList[SC] = self.LandCover
        # self.report(self.LandCoverList[SC], "lcliSC")
        self.LandCoverList[IC] = ifthenelse(self.LC_Intercropped != 0, self.LC_Intercropped, self.LandCover)
        # self.report(self.LandCoverList[IC], "lcliIC")
        # self.LC_IC_bool == 1 are the intercropped land covers
        self.Intercropped = lookupscalar(self.PlantationLUT, 4, self.LandCover)
        self.LC_Intercropped = ifthenelse(self.Intercropped == 0, 0, nominal(lookupscalar(self.PlantationLUT, 5, self.LandCover)))
        self.LC_IC = ifthenelse(self.Intercropped != 0, self.LC_Intercropped, 0)  # Ansatz hier war, LC_IC_bool überflüssig zu machen
        self.LC_IC_bool = ifthenelse(self.Intercropped != 0, boolean(1), 0)
        # self.report(self.LC_IC_bool, "lcic1boo")
        # self.LC_IC_bool_mv = ifthenelse(self.Intercropped != 0, 1, self.RainMap / scalar(self.LC_IC_bool))
        # self.report(self.LC_IC_bool_mv, "lcICmv")
        self.LandCoverList[IC] = ifthenelse(self.Intercropped == 0, 0, self.LC_IC)
        # ------------------------------------------------------------------------------------------
        # ------ Instantiate lists -----------------------------------------------------------------
        # ------------------------------------------------------------------------------------------
        # This function calls function readListInitialisation(self) in the file initial_ic_part.py, in the same folder as this luciaMaster file
        # The  ~ 700 lines in initial_ic_part.py initialise lists (all parameters ending on [loopIndex]) that are used below for the intercropping section
        # IC_Initial.readListInitialisation(self) # initializing somewhere above
        # ------------------------------------------------------------------------------------------
        # ------------------------------------------------------------------------------------------
        # ------------------------------------------------------------------------------------------
        # --- Livsim ------------------------------
        self.grazed_paddock_by_herd = {}
        self.total_faeces_metab_c = self.RainMap * 0
        self.total_faeces_struc_c = self.RainMap * 0
        self.total_faeces_metab_n = self.RainMap * 0
        self.total_faeces_struc_n = self.RainMap * 0
        self.total_faeces_metab_p = self.RainMap * 0
        self.total_faeces_struc_p = self.RainMap * 0
        self.total_faeces_k = self.RainMap * 0
        self.total_urine_n = self.RainMap * 0
        self.total_urine_p = self.RainMap * 0
        self.total_urine_k = self.RainMap * 0
        # Initialise variables for both loop rounds, 0 and 1, or Sole Crop [SC] and Intercrop [IC]
        for loopIndex in range(self.IC_rounds):
            if loopIndex == SC:
                self.ManDay1_L[loopIndex] = lookupscalar(self.ManureLUT, 1, self.LandCoverList[loopIndex])  # [] Julian day
                self.ManDay2_L[loopIndex] = lookupscalar(self.ManureLUT, 9, self.LandCoverList[loopIndex])  # [] Julian day
                self.ManDay3_L[loopIndex] = lookupscalar(self.ManureLUT, 17, self.LandCoverList[loopIndex])  # [] Julian day
                self.FertDay1_L[loopIndex] = lookupscalar(self.FertiliserLUT, 1, self.LandCoverList[loopIndex])  # [] Julian day
                self.FertDay2_L[loopIndex] = lookupscalar(self.FertiliserLUT, 6, self.LandCoverList[loopIndex])  # [] Julian day
                self.FertDay3_L[loopIndex] = lookupscalar(self.FertiliserLUT, 11, self.LandCoverList[loopIndex])  # [] Julian day
                self.FertDay4_L[loopIndex] = lookupscalar(self.FertiliserLUT, 16, self.LandCoverList[loopIndex])  # [] Julian day
                self.FertDay5_L[loopIndex] = lookupscalar(self.FertiliserLUT, 21, self.LandCoverList[loopIndex])  # [] Julian day
                self.FertDay6_L[loopIndex] = lookupscalar(self.FertiliserLUT, 26, self.LandCoverList[loopIndex])  # [] Julian day
                # self.report(self.FertDay1_L[loopIndex], "ferD1SC")
            if loopIndex == IC:
                self.ManDay1_L[loopIndex] = ifthenelse(self.LC_IC_bool == 0, 0, lookupscalar(self.ManureLUT, 1, self.LandCoverList[loopIndex]))  # [] Julian day
                self.ManDay2_L[loopIndex] = ifthenelse(self.LC_IC_bool == 0, 0, lookupscalar(self.ManureLUT, 9, self.LandCoverList[loopIndex]))  # [] Julian day
                self.ManDay3_L[loopIndex] = ifthenelse(self.LC_IC_bool == 0, 0, lookupscalar(self.ManureLUT, 17, self.LandCoverList[loopIndex]))  # [] Julian day
                self.FertDay1_L[loopIndex] = ifthenelse(self.LC_IC_bool == 0, 0, lookupscalar(self.FertiliserLUT, 1, self.LandCoverList[loopIndex]))  # [] Julian day
                self.FertDay2_L[loopIndex] = ifthenelse(self.LC_IC_bool == 0, 0, lookupscalar(self.FertiliserLUT, 6, self.LandCoverList[loopIndex]))  # [] Julian day
                self.FertDay3_L[loopIndex] = ifthenelse(self.LC_IC_bool == 0, 0, lookupscalar(self.FertiliserLUT, 11, self.LandCoverList[loopIndex]))  # [] Julian day
                self.FertDay4_L[loopIndex] = ifthenelse(self.LC_IC_bool == 0, 0, lookupscalar(self.FertiliserLUT, 16, self.LandCoverList[loopIndex]))  # [] Julian day
                self.FertDay5_L[loopIndex] = ifthenelse(self.LC_IC_bool == 0, 0, lookupscalar(self.FertiliserLUT, 21, self.LandCoverList[loopIndex]))  # [] Julian day
                self.FertDay6_L[loopIndex] = ifthenelse(self.LC_IC_bool == 0, 0, lookupscalar(self.FertiliserLUT, 26, self.LandCoverList[loopIndex]))  # [] Julian day
                # self.report(self.FertDay1_L[loopIndex], "ferD1IC")

            # For testing resprouting functions and grazing only
            self.reallocate_count_L[loopIndex] = self.RainMap * 0
            self.Wlv_ref_L[loopIndex] = self.RainMap * 0
            self.ReserveCrit_L[loopIndex] = 0.01
            # ------ Fire  --------------------------------------------------------
            self.Burn_L[loopIndex] = lookupscalar(self.ManagementLUT, 3, self.LandCoverList[loopIndex])
            self.BurnDay_L[loopIndex] = ifthenelse(self.Burn_L[loopIndex] == 0, 0, lookupscalar(self.BurnLUT, 1, self.LandCoverList[loopIndex]))  # [d]
            self.BurnEfficacy_L[loopIndex] = lookupscalar(self.BurnLUT, 2, self.LandCoverList[loopIndex])  # []
            self.Collect_L[loopIndex] = lookupscalar(self.BurnLUT, 3, self.LandCoverList[loopIndex])  # switch
            self.CollectDay_L[loopIndex] = lookupscalar(self.BurnLUT, 4, self.LandCoverList[loopIndex])  # [d]
            self.RatioCollected_L[loopIndex] = lookupscalar(self.BurnLUT, 5, self.LandCoverList[loopIndex])  # []
            # print("IC ini loop round %d" % (loopIndex + 1))  # ## <<<<< Hier für den Menschen lesbar machen mit Plus 1. Der Computer nimmt aber immer 0 oder 1
            self.LAIini_L[loopIndex] = lookupscalar(self.LandcoverLUT, 1, self.LandCoverList[loopIndex])
            self.LAIcrit_L[loopIndex] = max(0.01, lookupscalar(self.LandcoverLUT, 2, self.LandCoverList[loopIndex]))  # [] #GC
            # self.report(self.LAIcrit_L[loopIndex], "laicrit")
            self.rootSysDepthMax_L[loopIndex] = min(self.SoilDepth, lookupscalar(self.LandcoverLUT, 3, self.LandCoverList[loopIndex]))  # [cm] Maximum rooting depth determined by species
            self.NFixRatio_L[loopIndex] = lookupscalar(self.LandcoverLUT, 6, self.LandCoverList[loopIndex])  # []
            self.NFix_Cum_L[loopIndex] = scalar(0)
            # http://www.fao.org/docrep/X0490E/x0490e0b.htm#tabulated%20kc%20values
            self.kC_L[loopIndex] = lookupscalar(self.LandcoverLUT, 7, self.LandCoverList[loopIndex])  # Empirical single crop coefficient for evapotranspiration []
            self.CropDrought_L[loopIndex] = lookupscalar(self.LandcoverLUT, 8, self.LandCoverList[loopIndex])  # []
            self.WUE_L[loopIndex] = lookupscalar(self.LandcoverLUT, 9, self.LandCoverList[loopIndex])  # [l/kg biomass] Water use efficiency
            self.TDbase_L[loopIndex] = lookupscalar(self.LandcoverLUT, 10, self.LandCoverList[loopIndex])  # [°C] Base temperature for plant development
            self.Toptlow_L[loopIndex] = lookupscalar(self.LandcoverLUT, 11, self.LandCoverList[loopIndex])  # optimal lower Temperature for AMD upper T     =    TDmax1, GC suggests 25 maize, 23 cassava
            # self.Topthigh = lookupscalar(self.LandcoverLUT, 11, self.LandCoverList[loopIndex])              # optimal higher Temperature for AMD upper T    =  TDmax1, GC suggests 25 maize, 23 cassava
            self.TDmax1_L[loopIndex] = lookupscalar(self.LandcoverLUT, 12, self.LandCoverList[loopIndex])  # [°C] Above this temperature growth is linear
            self.TDmax2_L[loopIndex] = lookupscalar(self.LandcoverLUT, 13, self.LandCoverList[loopIndex])  # [°C] Above this temperature growth stagnates
            self.TDmaxCheck = ifthenelse(self.TDmax2_L[loopIndex] - self.TDmax1_L[loopIndex] < 0, boolean(1), 0)
            if mapmaximum(scalar(self.TDmaxCheck)) > 0:
                self.call_back_function("Tmax2 must be >= Toptlow")

            self.DD2Flower_L[loopIndex] = lookupscalar(self.LandcoverLUT, 14, self.LandCoverList[loopIndex])  # [üd]
            self.DD2Harvest_L[loopIndex] = lookupscalar(self.LandcoverLUT, 15, self.LandCoverList[loopIndex])  # [üd]
            self.Day1stFlower_L[loopIndex] = lookupscalar(self.LandcoverLUT, 16, self.LandCoverList[loopIndex])  # [] Julian day
            self.StartFlowPer_L[loopIndex] = lookupscalar(self.LandcoverLUT, 17, self.LandCoverList[loopIndex])  # [] Julian day
            self.EndFlowPer_L[loopIndex] = lookupscalar(self.LandcoverLUT, 18, self.LandCoverList[loopIndex])  # [] Julian day
            self.AlbedoPlant_L[loopIndex] = lookupscalar(self.LandcoverLUT, 19, self.LandCoverList[loopIndex])  # [] Reflection of diffuse light
# GC: Was bringt es, spezifische Koeffizienten zu haben, wenn diese nachher gemittelt werden?
            self.MaintRespCoeffStem_L[loopIndex] = lookupscalar(self.LandcoverLUT, 20, self.LandCoverList[loopIndex])  # [] maintenance respiration of stem, daily proportion of stem weight
            self.MaintRespCoeffLeaves_L[loopIndex] = lookupscalar(self.LandcoverLUT, 21, self.LandCoverList[loopIndex])
            self.MaintRespCoeff_L[loopIndex] = (self.MaintRespCoeffStem_L[loopIndex] + self.MaintRespCoeffLeaves_L[loopIndex]) / 2.  # Maintenance respiration [kgCO2/day/ha].
            self.LeafTurnoverTime_L[loopIndex] = lookupscalar(self.LandcoverLUT, 23, self.LandCoverList[loopIndex])  # turnover time [d] of leaves
            self.FineRootTurnoverTime_L[loopIndex] = lookupscalar(self.LandcoverLUT, 24, self.LandCoverList[loopIndex])  # turnover time [d] of fine roots
            self.wrt_fine_to_coarse_L[loopIndex] = lookupscalar(self.LandcoverLUT, 25, self.LandCoverList[loopIndex])
            # self.wrt_fine_to_coarse_top_L[loopIndex] = scalar(self.AreaMap) * 0

            self.FodderIndex_lv_L[loopIndex] = lookupscalar(self.HarvResiduesLUT, 1, self.LandCoverList[loopIndex])  # [] share of 1, part of leaves used as fodder
            self.FodderIndex_st_L[loopIndex] = lookupscalar(self.HarvResiduesLUT, 2, self.LandCoverList[loopIndex])  # [] share of 1, part of stems used as fodder
            self.FodderIndex_so_L[loopIndex] = lookupscalar(self.HarvResiduesLUT, 3, self.LandCoverList[loopIndex])  # [] share of 1, part of stems used as fodder

            self.CovEffLitter_L[loopIndex] = lookupscalar(self.PlantImpactLUT, 1, self.LandCoverList[loopIndex])  # []
            self.BDBDRefVeg_L[loopIndex] = lookupscalar(self.PlantImpactLUT, 2, self.LandCoverList[loopIndex])  # []

            self.Annual_L[loopIndex] = lookupscalar(self.ManagementLUT, 1, self.LandCoverList[loopIndex])  # []
            self.PresVeg_L[loopIndex] = lookupscalar(self.ManagementLUT, 2, self.LandCoverList[loopIndex])  # GC
            self.Plough_L[loopIndex] = lookupscalar(self.ManagementLUT, 4, self.LandCoverList[loopIndex])  # [] switch, ploughing yes/no
            self.PloughEffect = 0
            self.plough_span = 0
            self.plough_erodibility = 0
            # self.Fertiliser_switch_L[loopIndex] = lookupscalar(self.ManagementLUT, 5, self.LandCoverList[loopIndex])      # [] internal switch for GUI, not used in script
            # self.Manure_switch_L[loopIndex] = lookupscalar(self.ManagementLUT, 6, self.LandCoverList[loopIndex])      # [] internal switch for GUI, not used in script
            # self.Irrigation_switch_L[loopIndex] = lookupscalar(self.ManagementLUT, 7, self.LandCoverList[loopIndex])      # [] internal switch for GUI, not used in script
            self.Rubber_Switch_L[loopIndex] = lookupscalar(self.ManagementLUT, 8, self.LandCoverList[loopIndex])  # [] Rubber_Switch_L[loopIndex]  =  1 for rubber Rubber_Switch_L[loopIndex]  =  0 for plants other than rubber
            self.Terrestrial_L[loopIndex] = lookupscalar(self.ManagementLUT, 11, self.LandCoverList[loopIndex])  # []
            # self.IntercropModuleOn_L[loopIndex] = lookupscalar(self.ManagementLUT, 11, self.LandCoverList[loopIndex])     # []
            self.PlantingDay1_L[loopIndex] = lookupscalar(self.ManagementLUT, 13, self.LandCoverList[loopIndex])  # [] Julian day
            self.PlantingDay2_L[loopIndex] = lookupscalar(self.ManagementLUT, 14, self.LandCoverList[loopIndex])  # [] Julian day
            self.SecondCropID_L[loopIndex] = lookupscalar(self.ManagementLUT, 15, self.LandCoverList[loopIndex])
            self.SlashingDay_L[loopIndex] = lookupscalar(self.ManagementLUT, 16, self.LandCoverList[loopIndex])  # [] Julian
            self.CutTreeThisYear_L[loopIndex] = 0
            self.Tcum_L[loopIndex] = 0

            # ------ Pruning ---------------------------------------------------------------------------------
            self.Prune_Switch_L[loopIndex] = lookupscalar(self.PruneLUT, 1, self.LandCoverList[loopIndex])
            self.PruneDay1_L[loopIndex] = lookupscalar(self.PruneLUT, 2, self.LandCoverList[loopIndex])
            self.PruneDay2_L[loopIndex] = lookupscalar(self.PruneLUT, 3, self.LandCoverList[loopIndex])
            self.PruningRateStem_L[loopIndex] = lookupscalar(self.PruneLUT, 4, self.LandCoverList[loopIndex])
            self.PruningRateLeaf_L[loopIndex] = lookupscalar(self.PruneLUT, 5, self.LandCoverList[loopIndex])
            self.PruningRateMulchStem_L[loopIndex] = lookupscalar(self.PruneLUT, 6, self.LandCoverList[loopIndex])
            self.PruningRateMulchLeaf_L[loopIndex] = lookupscalar(self.PruneLUT, 7, self.LandCoverList[loopIndex])

            # ------ Options for unconstrained growth  -----------------------------------------------
            self.N_Limit_L[loopIndex] = lookupscalar(self.PlantStressLUT, 1, self.LandCoverList[loopIndex])  # []
            self.P_Limit_L[loopIndex] = lookupscalar(self.PlantStressLUT, 2, self.LandCoverList[loopIndex])  # []
            self.K_Limit_L[loopIndex] = lookupscalar(self.PlantStressLUT, 3, self.LandCoverList[loopIndex])  # []
            self.WaterLimit_L[loopIndex] = lookupscalar(self.PlantStressLUT, 4, self.LandCoverList[loopIndex])  # []

            # ------ Succession tab     -------------------------------------------------------------------
            # For non-present vegetation, these are 0
            self.W_L[loopIndex] = lookupscalar(self.SuccessionLUT, 2, self.LandCoverList[loopIndex])  # [Mg/ha]
            # self.report(self.W_L[loopIndex], "w")
            self.VegPer_L[loopIndex] = ifthenelse(self.W_L[loopIndex] > 0, boolean(1), boolean(0))
            self.Wrt_L[loopIndex] = lookupscalar(self.SuccessionLUT, 3, self.LandCoverList[loopIndex])  # [Mg/ha]
            self.Wlv_L[loopIndex] = lookupscalar(self.SuccessionLUT, 4, self.LandCoverList[loopIndex])  # [Mg/ha]
            self.Wso_L[loopIndex] = scalar(0)
            self.Wst_L[loopIndex] = max(0, self.W_L[loopIndex] - self.Wrt_L[loopIndex] - self.Wlv_L[loopIndex] - self.Wso_L[loopIndex])  # [Mg/ha]
            self.AGB_L[loopIndex] = self.Wlv_L[loopIndex] + self.Wst_L[loopIndex] + self.Wso_L[loopIndex]
            
            # For present vegetation, this is not true, an additional input parameter would be needed
            self.PlantAge_L[loopIndex] = scalar(0)
            self.dWDrtTop_L[loopIndex] = scalar(0)
            self.dWDrtSub_L[loopIndex] = scalar(0)
            self.grazed_lv_mass_L[loopIndex] = self.RainMap * scalar(0)
            self.grazed_st_mass_L[loopIndex] = self.RainMap * scalar(0)
            self.grazed_so_mass_L[loopIndex] = self.RainMap * scalar(0)

            # First approximation, assuming that WrtFine / WrtCoarse = Wleaf / Wstem and WrtCoarse = Wrt - WrtFine
            self.WrtFine_L[loopIndex] = ifthenelse(self.Annual_L[loopIndex] == 1, self.Wrt_L[loopIndex],\
            ifthenelse(self.Wst_L[loopIndex] == 0, self.Wrt_L[loopIndex],\
            self.Wlv_L[loopIndex] / self.Wst_L[loopIndex] * self.Wrt_L[loopIndex] / (1 + self.Wlv_L[loopIndex] / self.Wst_L[loopIndex])))  # [Mg/ha]
            self.WrtCoarse_L[loopIndex] = ifthenelse(self.Annual_L[loopIndex] == 1, 0, self.Wrt_L[loopIndex] - self.WrtFine_L[loopIndex])
            # self.report(self.WrtFine_L[loopIndex], "wrtfin") # scheint OK, kann Null werden; IC komplett Null
            # -------------Parameters - single plant plantation canopy approach ------------ #GC
            self.CrownRadiusMax_L[loopIndex] = lookupscalar(self.CanopyStructureLUT, 3, self.LandCoverList[loopIndex])  # [m] maximum radius in open space
            self.CrownRadiusini_L[loopIndex] = ifthenelse(self.PresVeg_L[loopIndex] == 1, lookupscalar(self.SuccessionLUT, 6, self.LandCoverList[loopIndex]), lookupscalar(self.CanopyStructureLUT, 4, self.LandCoverList[loopIndex]))  # [m] initial crown radius equal lenght of leave and petiole of seedling if planted new, otherwise actual radius
            self.LAIcritBranching_L[loopIndex] = max(0.5, lookupscalar(self.CanopyStructureLUT, 5, self.LandCoverList[loopIndex]))  # [] LAI at which branching (crown radius expansion) starts
            self.CrownShape_L[loopIndex] = lookupscalar(self.CanopyStructureLUT, 6, self.LandCoverList[loopIndex])  # Green canopy CrownRadius/Height ratio
            self.TrunkShape_L[loopIndex] = lookupscalar(self.CanopyStructureLUT, 7, self.LandCoverList[loopIndex])  # [] assuming conical trunk shape, factor estimating top trunk diam. = self.DBH * Trunkshape or Trunkshape = TopDiam/self.DBH
            self.WoodDensity_L[loopIndex] = lookupscalar(self.CanopyStructureLUT, 8, self.LandCoverList[loopIndex])  # [] wood density g/cm3
            self.aStemAllometry_L[loopIndex] = lookupscalar(self.CanopyStructureLUT, 9, self.LandCoverList[loopIndex])  # [] a constant of allometric equation Wstem=a*self.DBH*exp(b)
            self.bStemAllometry_L[loopIndex] = lookupscalar(self.CanopyStructureLUT, 10, self.LandCoverList[loopIndex])  # [] b constant of allometric equation Wstem=a*self.DBH*exp(b)

            # -------------Parameters plantation lut ------------ #GC
            self.RowDistance_L[loopIndex] = lookupscalar(self.PlantationLUT, 1, self.LandCoverList[loopIndex])  # [m] distance between rows
            self.RowDistanceWithin_L[loopIndex] = max(0.05, lookupscalar(self.PlantationLUT, 3, self.LandCoverList[loopIndex]))  # [m]
            # self.report(self.RowDistanceWithin_L[loopIndex], "rowdiw")
            if loopIndex == SC:
# Sollte auch Null sein können (alle folgenden gegen Div 0 absichern)
                self.PlantDensity_L[loopIndex] = max(1, (100 / self.RowDistance_L[loopIndex]) * (100 / self.RowDistanceWithin_L[loopIndex]))  # [ha^-1]
            # ------ Intercrop tab --------------------------------------------------
            # ------ Aboveground ----------------------------------------------------
# Absicherung in der GUI, so dass immer mindestens 1 Reihe gepflanzt wird
            if loopIndex == IC:
                self.interSpeciesDist = ifthenelse(self.LC_IC_bool, lookupscalar(self.PlantationLUT, 6, self.LandCoverList[SC]), 0)  # [m]
# Not generic for SC / IC
# Validate in GUI and report error and / or show parameter as non-editable column
                self.interplantedRows = ifthenelse(self.RowDistance_L[IC] == 0, 0, max(0, (self.RowDistance_L[SC] - 2 * self.interSpeciesDist) / self.RowDistance_L[IC]))
                # self.report(self.interplantedRows, "intPlR")
                # Achtung: This refers to the intercropped species, so this must refer to self.LandCoverList[SC], although we are in loop index IC. In the GUI the value must be entered in the correct row [SC]!
                # self.interplantedRows = ifthenelse(self.LC_IC_bool, lookupscalar(self.PlantationLUT, 6, self.LandCoverList[SC]), 0) # []
                # Distance between rows of both intercropped species
                # self.interSpeciesDist = ifthenelse(self.LC_IC_bool, max(0, (self.RowDistance_L[SC] - self.RowDistance_L[IC] * (self.interplantedRows - 1)) / 2.), 0)    # [m]
                # self.report(self.interSpeciesDist, "intSpD")
                # Equation for IC contains number of interplanted rows, and number of IC blocks is calculated as spaces between SC rows!!!
                # self.PlantDensity_L[loopIndex] = max(1, ifthenelse(self.LC_IC_bool, (100 / self.RowDistance_L[SC] - 1) * (100 / self.RowDistanceWithin_L[IC] * self.interplantedRows), self.PlantDensity_L[SC]))    # [ha^-1]
                self.PlantDensity_L[loopIndex] = max(1, ifthenelse(self.LC_IC_bool,
                (100 / self.RowDistance_L[SC] - 1) * (100 / self.RowDistanceWithin_L[IC] - 1) * self.interplantedRows, 0)) 
# Not generic for SC / IC
            if loopIndex == SC:
                # Calculate row orientation of SC species
                # User input: 0 - 90 degrees, 0 degrees is West - East orientation of rows, shading only by individuals of the same species
                # 90 degrees is N-S, 180 degrees is E-W, 270 degrees is S-N
                self.rowOrientation = ifthenelse(self.LC_IC_bool, lookupscalar(self.PlantationLUT, 7, self.LandCoverList[loopIndex]), 0)  # [degrees]
                # Modulo angle
                self.mod_angle = self.rowOrientation % 180  # [degrees]
                # self.report(self.mod_angle, "modangle")  # korrekt
                # Mirrored angle
                self.mod_orientation = ifthenelse(self.mod_angle > scalar(90), scalar(180) - self.mod_angle, self.mod_angle)  # [degrees]
                # self.report(self.mod_orientation, "rowangle")       # korrekt

            # ------ Belowground, extension and proportions of root system ----------------------------------------------------
            # Adapt canopy shape to light conditions. Input value 1 for shade tolerant species, which will not adapt their canopy shape to light conditions, 0.5 half-shade tolerant species and 0 for full-sun species
            self.ShadeToleranceInput_L[loopIndex] = lookupscalar(self.PlantationLUT, 8, self.LandCoverList[loopIndex])
            # self.rootSysRadMax_L[loopIndex] = lookupscalar(self.IntercropLUT, 5, self.LandCoverList[loopIndex])      # [cm] max radius of root system

# Überschreibt die Parameterisierung aus der GUI, sollte dort schon abgefangen werden
            self.CrownRadiusini_L[loopIndex] = min(sqrt(10000 / self.PlantDensity_L[loopIndex] / self.PI),
            ifthenelse(pcrand(self.RowDistanceWithin_L[loopIndex] > self.CrownRadiusini_L[loopIndex] * 2, self.RowDistance_L[loopIndex] >= self.CrownRadiusini_L[loopIndex] * 2), self.CrownRadiusini_L[loopIndex],
            sqrt((ifthenelse(self.RowDistance_L[loopIndex] > self.CrownRadiusini_L[loopIndex] * 2, self.CrownRadiusini_L[loopIndex] * 2, self.RowDistance_L[loopIndex]) * ifthenelse(self.RowDistanceWithin_L[loopIndex] > self.CrownRadiusini_L[loopIndex] * 2, self.CrownRadiusini_L[loopIndex] * 2, self.RowDistanceWithin_L[loopIndex])) / self.PI)))  # adjusting to high density planting where CRini is larger than RDistance or RDistandWithin
            # Einfacher, vergleichen mit obigem code:
            # self.CrownRadiusini_L[loopIndex]=min(sqrt(10000/self.PlantDensity_L[loopIndex]/3.14),
            # ifthenelse(pcrand(self.RowDistanceWithin_L[loopIndex] >= self.CrownRadiusini_L[loopIndex]*2, self.RowDistance_L[loopIndex] >= self.CrownRadiusini_L[loopIndex]*2),self.CrownRadiusini_L[loopIndex],
            # sqrt(min(self.RowDistance_L[loopIndex],self.CrownRadiusini_L[loopIndex]*2)*min(self.RowDistanceWithin_L[loopIndex],self.CrownRadiusini_L[loopIndex]*2)/3.14)))  # adjusting to high density planting where CRini is larger than RDistance or RDistandWithin

            # Sollte CrownCoverAreaPot oder so heissen
            self.CrownCoverAreaMax_L[loopIndex] = ifthenelse(pcrand(self.RowDistanceWithin_L[loopIndex] >= self.CrownRadiusMax_L[loopIndex] * 2, self.RowDistance_L[loopIndex] >= self.CrownRadiusMax_L[loopIndex] * 2), (self.CrownRadiusMax_L[loopIndex]) ** 2 * self.PI * self.PlantDensity_L[loopIndex],
            ifthenelse(self.RowDistance_L[loopIndex] > (self.CrownRadiusMax_L[loopIndex] * 2), self.CrownRadiusMax_L[loopIndex] * 2, self.RowDistance_L[loopIndex]) * ifthenelse(self.RowDistanceWithin_L[loopIndex] > (self.CrownRadiusMax_L[loopIndex] * 2), self.CrownRadiusMax_L[loopIndex] * 2, self.RowDistanceWithin_L[loopIndex]) * self.PI * self.PlantDensity_L[loopIndex])  # [m^2 / ha]
            # self.report(self.CrownCoverAreaMax_L[loopIndex], "croc1max")
            # Einfacher:
            # self.CrownCoverAreaMax_L[loopIndex] = ifthenelse(pcrand(self.RowDistanceWithin_L[loopIndex] >= self.CrownRadiusMax_L[loopIndex] * 2, self.RowDistance_L[loopIndex] >= self.CrownRadiusMax_L[loopIndex] * 2), self.CrownRadiusMax_L[loopIndex] ** 2 * self.PI * self.PlantDensity_L[loopIndex],
            # min(self.RowDistance_L[loopIndex], self.CrownRadiusMax_L[loopIndex] * 2) * min(self.RowDistanceWithin_L[loopIndex], self.CrownRadiusMax_L[loopIndex] * 2) * self.PlantDensity_L[loopIndex])
            # self.report(self.CrownCoverAreaMax_L[loopIndex], "croc2max")

            self.CrownRadiusMaxEff_L[loopIndex] = sqrt(self.CrownCoverAreaMax_L[loopIndex] / (self.PlantDensity_L[loopIndex] * self.PI))  # [m] average maximum radius (effective) given the individual area available
# Sollte Null sein können (ausserhalb VegPer); crash unwahrscheinlich, aber Wachstum möglich? Zweite Zeile macht wenig Sinn, sollte aus der GUI kommen
            self.CrownRadius_L[loopIndex] = ifthenelse(self.PresVeg_L[loopIndex] == 0, self.CrownRadiusini_L[loopIndex],
            min(self.CrownRadiusMaxEff_L[loopIndex], self.CrownRadiusini_L[loopIndex]))  # [m] initial plant crown diameter with given diam for existing vegetation - see canopystructureLUT
            # Root system radius cannot be > 1.5 x canopy radius, unless for very small plants, where the minimum is 30 cm

            # ------ Canopy cover  -----------------------------------------------
            # ------ Planting distances and ground cover  -----------------------------------------------
            # Overlap between canopies (height of circle segment)
            self.canopyOverlapRows_L[loopIndex] = max(0, self.CrownRadius_L[loopIndex] - 0.5 * self.RowDistance_L[loopIndex])  # [m]
            # self.report(self.canopyOverlapRows_L[loopIndex], "canOvA")
            self.canopyOverlapLine_L[loopIndex] = max(0, self.CrownRadius_L[loopIndex] - 0.5 * self.RowDistanceWithin_L[loopIndex])  # [m]
            # self.report(self.canopyOverlapLine_L[loopIndex], "canOvB")
            # Centre angle to calculate circle segment area
            # self.alphaA_L[loopIndex] = ifthenelse(self.CrownRadius_L[loopIndex] == 0, 0, 2 * scalar(acos(1 - self.canopyOverlapRows_L[loopIndex]/self.CrownRadius_L[loopIndex])) * self.PI/180)
            self.alphaRows_L[loopIndex] = ifthenelse(self.CrownRadius_L[loopIndex] == 0, 0, 2 * scalar(acos(1 - self.canopyOverlapRows_L[loopIndex] / self.CrownRadius_L[loopIndex])))  # [rad]
            # self.report(self.alphaRows_L[loopIndex], "alphaA")
            self.alphaLine_L[loopIndex] = ifthenelse(self.CrownRadius_L[loopIndex] == 0, 0, 2 * scalar(acos(1 - self.canopyOverlapLine_L[loopIndex] / self.CrownRadius_L[loopIndex])))  # [rad]
            # self.report(self.alphaLine_L[loopIndex], "alphaB")

            # Segment area of overlaps
            self.canOverlapSegAreaRows_L[loopIndex] = ifthenelse(pcror(self.CrownRadius_L[loopIndex] == 0, self.VegPer_L[loopIndex] == 0), 0,
            ifthenelse(self.alphaRows_L[loopIndex] - sin(self.alphaRows_L[loopIndex]) == 0, 0,
            min((self.PI * self.CrownRadius_L[loopIndex] ** 2), (self.CrownRadius_L[loopIndex] ** 2) / 2. * (self.alphaRows_L[loopIndex] - sin(self.alphaRows_L[loopIndex])))))  # [m^2]
            # self.report(self.canOverlapSegAreaRows_L[loopIndex], "canOvSgA")

            self.canOverlapSegAreaLine_L[loopIndex] = ifthenelse(pcror(self.CrownRadius_L[loopIndex] == 0, self.VegPer_L[loopIndex] == 0), 0,
            ifthenelse(self.alphaLine_L[loopIndex] - sin(self.alphaLine_L[loopIndex]) == 0, 0,
            min((self.PI * self.CrownRadius_L[loopIndex] ** 2), (self.CrownRadius_L[loopIndex] ** 2) / 2. * (self.alphaLine_L[loopIndex] - sin(self.alphaLine_L[loopIndex])))))  # [m^2]
            # self.report(self.canOverlapSegAreaLine_L[loopIndex], "canOvSgB")

            # self.Uncovered = max(0, min(1, if(self.CrownRadius_L[loopIndex] == 0, 0, ifthenelse(0.5 * sqrt(self.RowDistance_L[loopIndex] ** 2 + self.RowDistanceWithin_L[loopIndex] ** 2) > self.CrownRadius_L[loopIndex], self.RowDistance_L[loopIndex] * self.RowDistanceWithin_L[loopIndex] - self.PI * self.CrownRadius_L[loopIndex] ** 2 + 2 * self.canOverlapSegAreaRows_L[loopIndex] + 2 * self.canOverlapSegAreaLine_L[loopIndex], 0))))
            # Calculate area covered by canopies of one species [nicht ganz korrekt, cover wird unterschätzt, wenn Kreissegmente in beide Richtungen abgezogen werden]
            self.canopyCover_L[loopIndex] = min(1, ifthenelse(self.CrownRadius_L[loopIndex] == 0, 0,
            ifthenelse(0.5 * sqrt(self.RowDistance_L[loopIndex] ** 2 + self.RowDistanceWithin_L[loopIndex] ** 2) > self.CrownRadius_L[loopIndex],
            (self.PI * self.CrownRadius_L[loopIndex] ** 2 - 2 * self.canOverlapSegAreaRows_L[loopIndex]\
            - 2 * self.canOverlapSegAreaLine_L[loopIndex]) / (self.RowDistance_L[loopIndex] * self.RowDistanceWithin_L[loopIndex]), 1)))  # [sqm/sqm]
################################################################################
            if self.IntercropModuleOn == 1:
                if loopIndex == IC:
    
                    # Calculate width of rectangular block of SpB in between two rows of SpA (note: Block width depends on radius and is thus dynamic)
                    self.widthSpBZone = self.RowDistance_L[SC] - 2 * self.interSpeciesDist + 2 * self.CrownRadius_L[IC]  # [m]
                    # self.report(self.widthSpBZone, "widthB")
        
                    # Calculate area in block B that is not under canopies of SpA: Area of block B - canopy segment SpA covering block B * number of SpA in a row * number of SpA rows per ha
                    self.unshadedAreaBySpA = max(0, (self.widthSpBZone * 100. - 2. * self.canOverlapSegAreaRows_L[SC] * (100. / self.RowDistanceWithin_L[SC])) * (100. / self.RowDistance_L[SC]) / 10000.)  # [(m - m^2/m)/m] = []
                    # self.report(self.unshadedAreaBySpA, "unshadA")
                    # Cover of SpB in the area not shaded by SpA
                    self.Canopy_coverSpB_unshaded = min(1, self.canopyCover_L[IC] * self.unshadedAreaBySpA) # []
        
                    # Cover of SpB in the area not shaded by SpA
                    # self.canopyCover_L[IC] = min(1, self.canopyCover_L[IC] * self.unshadedAreaBySpA)  # [] * [m^2/ha]

##############################################################################

            # Update in dynamic needed after LUC not needed as long as this is not read from lut
# Aus der GUI rausnehmen?
            self.rootSysRadMax_L[loopIndex] = min(self.RowDistance_L[loopIndex], self.RowDistanceWithin_L[loopIndex], max(0.3, 1.5 * self.CrownRadius_L[loopIndex])) * 100  # [cm] max radius of root system
            # self.report(self.rootSysRadMax_L[loopIndex], "rSRmx" + loopIndex_string(loopIndex))

            self.rootSysShape_L[loopIndex] = self.rootSysRadMax_L[loopIndex] / self.rootSysDepthMax_L[loopIndex]  # Genetic root system shape (e.g. tap root, shallow rooting) # [cm / cm]
            # self.report(self.rootSysShape_L[loopIndex], "shape")
            self.rootSysBiomass2Vol_L[loopIndex] = lookupscalar(self.PlantationLUT, 13, self.LandCoverList[loopIndex])  # [m^3 / Mg] Volume extension of root system depending on root biomass. Potential default 3000
            # self.report(self.rootSysBiomass2Vol_L[SC], "rSysLEfSC")
            self.fineRootRad_L[loopIndex] = lookupscalar(self.PlantationLUT, 11, self.LandCoverList[loopIndex])  # [mm]
            self.rhizosphereRad_L[loopIndex] = lookupscalar(self.PlantationLUT, 12, self.LandCoverList[loopIndex])  # [mm] Cross-section of rhizosphere accounts for cross-section of fine root + rhizosphere minus cross-section of fine root
            self.rootMassDensityFine_L[loopIndex] = lookupscalar(self.PlantationLUT, 9, self.LandCoverList[loopIndex])  # [Mg/m^3] Density to convert root biomass into volume (or vice versa)
            self.rootMassDensityCoarse_L[loopIndex] = lookupscalar(self.PlantationLUT, 10, self.LandCoverList[loopIndex])  # [Mg/m^3]
            self.rootBranchFact_L[loopIndex] = lookupscalar(self.PlantationLUT, 14, self.LandCoverList[loopIndex])  # [] Morphological factor to convert root system volume into rhizosphere volume. potential default 0.01

            self.WPlant_L[loopIndex] = self.W_L[loopIndex] / self.PlantDensity_L[loopIndex]  # [Mg/plant]
            # self.report(self.WPlant_L[loopIndex], "wPlanIC")
            # self.WDst_L[loopIndex] = scalar(0)
            self.dWDso_L[loopIndex] = scalar(0)
            self.WstPlant_L[loopIndex] = self.Wst_L[loopIndex] / self.PlantDensity_L[loopIndex]  # [Mg/plant]
            # self.report(self.WstPlant_L[loopIndex], "wstPlIC")
            self.WbrPlant_L[loopIndex] = self.WstPlant_L[loopIndex] * 0.3 * self.CrownShape_L[loopIndex]  # [Mg/plant] tree branches in relation to canopy shape
            # self.report(self.WbrPlant_L[loopIndex], "wbrPlIC")
            self.WtrPlant_L[loopIndex] = self.WstPlant_L[loopIndex] - self.WbrPlant_L[loopIndex]  # [Mg/plant] tree trunk weight
            # self.report(self.WtrPlant_L[loopIndex], "wtrPlIC")
            self.DBH_L[loopIndex] = ifthenelse(self.Wst_L[loopIndex] <= 0, 0, max(0.3, exp(ln(self.Wst_L[loopIndex] * 1000 / self.PlantDensity_L[loopIndex] / self.aStemAllometry_L[loopIndex]) / self.bStemAllometry_L[loopIndex])))  # Tree diameter breast height [cm],    a + b constants allometrice equation,  W  -     stem biomass,    1000  -     conversion from Mg to kg  Wstem = a * exp(b * self.DBH_L[loopIndex]}exp(b))
            # self.report(self.DBH_L[loopIndex], "dbhIC")
            # Orig GC gave wrong values: self.HeightCanopy_L[loopIndex] = ifthenelse(pcrand(self.D_L[loopIndex] > 0, self.D_L[loopIndex] <= 2), ifthenelse(self.Plantation_Switch_L[loopIndex] == 1, self.CrownRadius_L[loopIndex] / self.CrownShape_L[loopIndex], 0.000001), 0.000001)     # [m]
            self.HeightCanopy_L[loopIndex] = ifthenelse(self.VegPer_L[loopIndex] == 1, self.CrownRadius_L[loopIndex] / self.CrownShape_L[loopIndex], scalar(0.000001))  # [m]
            # self.report(self.HeightCanopy_L[loopIndex], "HCan")
            self.HeightTrunk_L[loopIndex] = ifthenelse(self.DBH_L[loopIndex] == 0, 0, self.WtrPlant_L[loopIndex] * 1000 * 1000 / 100. / (((self.DBH_L[loopIndex] / 2) ** 2 * self.PI + (self.DBH_L[loopIndex] / 2 * self.TrunkShape_L[loopIndex]) ** 2 * self.PI) / 2 * self.WoodDensity_L[loopIndex]))  # [m]
            self.HeightPlant_L[loopIndex] = self.HeightCanopy_L[loopIndex] + self.HeightTrunk_L[loopIndex]  # [m] max. tree height to top of crown
            # self.report(self.HeightPlant_L[loopIndex], "HTree")
            self.rhRatioCanopy_L[loopIndex] = ifthenelse(self.HeightCanopy_L[loopIndex] == 0, 1, self.CrownRadius_L[loopIndex] / self.HeightCanopy_L[loopIndex])
            # ------ Rubber module    -----------------------------------------------
            self.Tapping_frequency_L[loopIndex] = lookupscalar(self.RubberLUT, 1, self.LandCoverList[loopIndex])  # [1/day] e.g. 0.5 is tapping every other day, 1 tapping every day etc
            self.Tapping_season_start_L[loopIndex] = lookupscalar(self.RubberLUT, 2, self.LandCoverList[loopIndex])  # Julian day when tapping season starts (range 1 - 365). This value can be > Tapping_season_end.
            # 150 refers to an example from North Thailand, where tapping starts beginning of May (Chantuma et al. 2009).
            self.Tapping_season_end_L[loopIndex] = lookupscalar(self.RubberLUT, 3, self.LandCoverList[loopIndex])  # Julian day when tapping season ends (range 1 - 365). This value can be < Tapping_season_start_L[loopIndex].
            # 120 is for an example from North Thailand, where tapping stops by end of April for a month (Chantuma et al. 2009).
            self.Potential_Latex_flow_L[loopIndex] = lookupscalar(self.RubberLUT, 4, self.LandCoverList[loopIndex])  # An estimated maximum latex flow per day (default 10 g per tree at 500 trees per hectare)
            self.StemFractionFactor_L[loopIndex] = lookupscalar(self.RubberLUT, 5, self.LandCoverList[loopIndex])  # Default 1% of the stem biomass (feel free to modify)
            self.DBHstartTapping_L[loopIndex] = lookupscalar(self.RubberLUT, 6, self.LandCoverList[loopIndex])  # [cm] diamter stem at breast height when rubber tapping will start,  should be added to rubber tab
            self.LatexTapping_cum_L[loopIndex] = scalar(0)
            self.LatexTapping_yearly_L[loopIndex] = scalar(0)
            # ----Weed canopy development (LAI) ---
            # ------- Weed tab ------------------------ #GC
            self.LAIRGRmax_L[loopIndex] = lookupscalar(self.WeedLUT, 1, self.LandCoverList[loopIndex])  # [ha ha-1 d-1] Maximum relative increase in weed LAI [ha ha-1 d-1] WOFOST RGRLAI = 0.0294 for maize
            self.Weeding1st_L[loopIndex] = lookupscalar(self.WeedLUT, 2, self.LandCoverList[loopIndex])  # [days after planting] First weeding after planting annual crop
            self.Weeding2nd_L[loopIndex] = lookupscalar(self.WeedLUT, 3, self.LandCoverList[loopIndex])  # [days after planting] Second weeding after planting annual crop
            self.Weedingyearly1_L[loopIndex] = lookupscalar(self.WeedLUT, 4, self.LandCoverList[loopIndex])  # [Julian Day] First yearly weeding in perennials
            self.Weedingyearly2_L[loopIndex] = lookupscalar(self.WeedLUT, 5, self.LandCoverList[loopIndex])  # [Julian Day] Second yearly weeding in perennials
            self.LAIWeedun_L[loopIndex] = scalar(0)
            self.LAIWeedop_L[loopIndex] = scalar(0)
            self.LAIWeed_L[loopIndex] = scalar(0)
            # GC - zu einer Funktion mit gemeinsamem Schalter Weed_Switch zusammenfassen

            # ------ Canopy diameter  -----------------------------------------------
            # self.CrownRadiusMax_L[loopIndex] = lookupscalar(self.CanopyLUT, 2, self.LandCoverList[loopIndex])       #  [m] this shall be in LandCoverLUT
            # self.CanopyExpansionRateMax = lookupscalar(self.CanopyLUT, 3, self.LandCoverList[loopIndex])     # [cm/day]     this shall be in LandCoverLUT
            # --------------------------------------------------------------------------
            # ------ Initialisation of root characteristics for present vegetation, zero for Annuals and recently planted perennials ------------------
            # --------------------------------------------------------------------------
            self.fineRootLengthTop_ini_L[loopIndex] = 0.01 * self.PlantDensity_L[loopIndex]  # [m/ha]
            # Alternative calculation of rootSysDepth. Assumptions: Cylindrical root system, radius top and subsoil equal.
            self.rootSysVol_L[loopIndex] = self.Wrt_L[loopIndex] / self.PlantDensity_L[loopIndex] * self.rootSysBiomass2Vol_L[loopIndex]  # [Mg/ha * ha/1 * m^3/Mg = m^3] VOlume of individual rootstock

            # Alternative
            # self.rootSysVol_L[loopIndex] = self.WrtFine_L[loopIndex] / self.PlantDensity_L[loopIndex] * self.rootSysBiomass2Vol_L[loopIndex]      # [Mg/ha] / [1/ha] * [m^3 / Mg] = [m^3]
            # self.report(self.rootSysVol_L[loopIndex], "rSV" + loopIndex_string(loopIndex))

# Aus der GUI rausnehmen
            # From (cylindrical) rootSysShape = radius / depth it follows that radius = shape * depth. This substitutes radius in Volume = depth * PI * radius^2
            # Then depth = (Vol / (PI*shape^2))^(1/3)
            self.rootSysDepth_L[loopIndex] = (self.rootSysVol_L[loopIndex] / (self.PI * self.rootSysShape_L[loopIndex])) ** (1 / 3.) * 100  # [m^3/plant] ** (1/3) * 100 = [cm / plant ]
            self.rootSysDepthTop_L[loopIndex] = min(self.TopSDepth, self.rootSysDepth_L[loopIndex])  # [cm]
            # Rooted depth in subsoil (not including topsoil!)
            self.rootSysDepthSub_L[loopIndex] = min(self.SubSDepth, max(0, self.rootSysDepth_L[loopIndex] - self.TopSDepth))  # [cm]
            self.rootSysVolTop_L[loopIndex] = ifthenelse(self.rootSysDepth_L[loopIndex] == 0, 0, self.rootSysVol_L[loopIndex] * self.rootSysDepthTop_L[loopIndex] / self.rootSysDepth_L[loopIndex])  # [m^3/ individual rootstock]
            # Volume of the root system only in the subsoil is the difference between total and topsoil root system volume
            self.rootSysVolSub_L[loopIndex] = max(0, self.rootSysVol_L[loopIndex] - self.rootSysVolTop_L[loopIndex])  # [m^3/ individual rootstock]

            # Root volume per ha, used for BD calculation, cannot become > 70 % of the soil volume
            self.rootSysVolTopHa_L[loopIndex] = min(0.7 * self.TopSDepth * 100, self.rootSysVolTop_L[loopIndex] * self.PlantDensity_L[loopIndex])  # [m^3 / ha]
            self.rootSysVolSubHa_L[loopIndex] = min(0.7 * self.SubSDepth * 100, self.rootSysVolSub_L[loopIndex] * self.PlantDensity_L[loopIndex])  # [m^3 / ha]
            # --------------------------------------------------------------------------
            #===================================================================
            # self.rootSysDepth_L[loopIndex] = lookupscalar(self.SuccessionLUT, 7, self.LandCoverList[loopIndex]) * 100        # [cm], GUI entry is in [m]
            # self.rootSysDepthTop_L[loopIndex] = min(self.TopSDepth, self.rootSysDepth_L[loopIndex])     # [cm]
            # self.rootSysDepthSub_L[loopIndex] = min(self.SubSDepth, max(0, self.rootSysDepth_L[loopIndex] - self.TopSDepth))      # [cm]
            #===================================================================

            # Root radius at soil surface
            self.rootSysRadTop_L[loopIndex] = min(self.rootSysRadMax_L[loopIndex], self.rootSysShape_L[loopIndex] * self.rootSysDepth_L[loopIndex])  # [cm]
            # self.report(self.rootSysRadTop_L[loopIndex], "rSRT" + loopIndex_string(loopIndex))

            # Root radius at boundary of both horizons. Root system is modelled as a half ellipsoid
            self.rootSysRadSub_L[loopIndex] = ifthenelse(self.rootSysDepth_L[loopIndex] == 0, 0, self.rootSysRadTop_L[loopIndex] * sqrt(1 - self.rootSysDepthTop_L[loopIndex] ** 2. / self.rootSysDepth_L[loopIndex] ** 2.))
            # if loopIndex == SC:
                # self.report(self.rootSysRadSub_L[loopIndex], "rSysRSSC")

            #===================================================================
            # Previous version calculated root system as ellipsoid --> inconsistent with dynamic section
            # self.rootSysVol_L[loopIndex] = 2 / 3. * self.PI * self.rootSysRadTop_L[loopIndex] ** 2. * self.rootSysDepth_L[loopIndex] / 1000000    # [m^3]
            # # self.report(self.rootSysVol_L[loopIndex],"root2vol")
            # # Secondly, lower part of the ellipsoid is calculated as for entire root system above
            # self.rootSysVolSub_L[loopIndex] = 2 / 3. * self.PI * self.rootSysRadSub_L[loopIndex] ** 2. * self.rootSysDepthSub_L[loopIndex] / 1000000      # [m^3]
            # # self.report(self.rootSysVolSub_L[loopIndex],"rootvolS")
            # # Volume of the root system only in the topsoil is the difference between total and subsoil root system volume
            # self.rootSysVolTop_L[loopIndex] = self.rootSysVol_L[loopIndex] - self.rootSysVolSub_L[loopIndex]      # [m^3]
            #===================================================================
            # Horizon-wise root weight is initialised proportionally to volume; the following are stand level [Mg/ha]
            # self.WrtTop_L[loopIndex] = ifthenelse(self.rootSysVol_L[loopIndex] == 0, 0, self.rootSysVolTop_L[loopIndex] / self.rootSysBiomass2Vol_L[loopIndex] * self.PlantDensity_L[loopIndex])
            self.WrtTop_L[loopIndex] = ifthenelse(self.rootSysVol_L[loopIndex] == 0, 0, self.Wrt_L[loopIndex] * (self.rootSysVolTop_L[loopIndex] / self.rootSysVol_L[loopIndex]))  # [Mg / ha]
            # self.report(self.WrtTop_L[loopIndex], "wrtT" + loopIndex_string(loopIndex))

            self.WrtSub_L[loopIndex] = self.Wrt_L[loopIndex] - self.WrtTop_L[loopIndex]  # [Mg / ha]
            # self.report(self.WrtSub_L[loopIndex], "wrtS" + loopIndex_string(loopIndex))

# Entsprechend dem dynamischen Teil umschreiben?
            self.WrtFineTop_L[loopIndex] = ifthenelse(self.PresVeg_L[loopIndex] == 0, self.WrtTop_L[loopIndex], min(self.WrtTop_L[loopIndex], self.y0FineRoots + self.coeffFineRoots * self.WrtTop_L[loopIndex] ** self.expoFineRoots))  # [Mg/ha]
            # self.report(self.WrtFineTop_L[loopIndex], "wrtFT" + loopIndex_string(loopIndex))

            self.WrtFineSub_L[loopIndex] = ifthenelse(self.PresVeg_L[loopIndex] == 0, self.WrtSub_L[loopIndex], min(self.WrtSub_L[loopIndex], self.y0FineRoots + self.coeffFineRoots * self.WrtSub_L[loopIndex] ** self.expoFineRoots))  # [Mg/ha]
            # self.report(self.WrtFineSub_L[loopIndex], "wrtFS" + loopIndex_string(loopIndex))

            self.WrtCoarseTop_L[loopIndex] = self.WrtTop_L[loopIndex] - self.WrtFineTop_L[loopIndex]
            self.WrtCoarseSub_L[loopIndex] = self.WrtSub_L[loopIndex] - self.WrtFineSub_L[loopIndex]

            # Following two are first approximations only (based on previous approach), detailed equations in dynamic
            # Orig: self.PlantAvWatTop_L[loopIndex] = self.TopWat * (min(self.TopSDepth, self.rootSysDepthTop_L[loopIndex]) / self.TopSDepth) * min(1, self.PI * (0.01 * self.rootSysRadTop_L[loopIndex]) ** 2 * self.PlantDensity_L[loopIndex])  # [mm]
            self.PlantAvWatTop_L[loopIndex] = self.TopWat * min(1, (self.rootSysDepthTop_L[loopIndex] * self.PI * self.rootSysRadTop_L[loopIndex] ** 2 * self.PlantDensity_L[loopIndex]) / (self.TopSDepth * 100000000))  # [mm]
            # self.report(self.PlantAvWatTop_L[loopIndex], "plavWT")   # OK SC und IC
            self.PlantAvWatSub_L[loopIndex] = self.SubWat * min(1, (self.rootSysDepthSub_L[loopIndex] * self.PI * self.rootSysRadSub_L[loopIndex] ** 2 * self.PlantDensity_L[loopIndex]) / (self.SubSDepth * 100000000))  # [mm]
            # self.report(self.PlantAvWatSub_L[loopIndex], "plavWS")  # OK SC und IC
            self.PlantAvWatProfile_L[loopIndex] = self.PlantAvWatTop_L[loopIndex] + self.PlantAvWatSub_L[loopIndex]
            # self.report(self.PlantAvWatProfile_L[loopIndex], "plavWPrf")
            # self.PlantAvWat_L[loopIndex] = ifthenelse(pcror(self.TopSDepth == 0, self.SubSDepth == 0), 0, self.TopWat * (min(self.TopSDepth, self.rootSysDepth_L[loopIndex]) / self.TopSDepth) + self.SubWat * (max(0, self.rootSysDepth_L[loopIndex] - self.TopSDepth) / self.SubSDepth)) * self.CrownCoverAreaFraction_L[loopIndex]     # [mm] #GC
            # self.report(self.PlantAvWat_L[loopIndex],"plavw")

            # ---------------------------------------------------------------------
            # ------ Plant available nutrient stocks  -----------------------------
            # ---------------------------------------------------------------------
            self.N_PlantAvTop_L[loopIndex] = ifthenelse(pcror(self.TopSDepth == 0, self.VegPer_L[loopIndex] == 0), 0, self.N_Soil_Av_Top * min(self.TopSDepth, self.rootSysDepth_L[loopIndex]) / (self.TopSDepth))  # [Mg/ha]
            # self.report(self.N_PlantAvTop_L[loopIndex], "NPlavT")
            self.N_PlantAvSub_L[loopIndex] = ifthenelse(self.VegPer_L[loopIndex] == 0, 0, self.N_Soil_Av_Sub * max(0, (self.rootSysDepth_L[loopIndex] - self.TopSDepth) / (self.SubSDepth)))  # [Mg/ha]
            # self.report(self.N_PlantAvSub_L[loopIndex], "NPlavS")
            self.N_PlantAvStocks_L[loopIndex] = self.N_PlantAvTop_L[loopIndex] + self.N_PlantAvSub_L[loopIndex]  # [Mg/ha]
            # self.report(self.N_PlantAvStocks_L[loopIndex], "NPlAv")
            self.P_PlantAvTop_L[loopIndex] = ifthenelse(pcror(self.TopSDepth == 0, self.VegPer_L[loopIndex] == 0), 0, self.P_Soil_Av_Top * min(self.TopSDepth, self.rootSysDepth_L[loopIndex]) / (self.TopSDepth))  # [Mg/ha]
            self.P_PlantAvSub_L[loopIndex] = ifthenelse(self.VegPer_L[loopIndex] == 0, 0, self.P_Soil_Av_Sub * max(0, (self.rootSysDepth_L[loopIndex] - self.TopSDepth) / (self.SubSDepth)))  # [Mg/ha]
            self.P_PlantAvStocks_L[loopIndex] = self.P_PlantAvTop_L[loopIndex] + self.P_PlantAvSub_L[loopIndex]  # [Mg/ha]
            # self.report(self.P_PlantAvStocks_L[loopIndex], "PPlAv")
            # --------------------------------------------------------------------
            self.K_PlantAvTop_L[loopIndex] = ifthenelse(pcror(self.TopSDepth == 0, self.VegPer_L[loopIndex] == 0), 0, self.K_Soil_Av_Top * min(self.TopSDepth, self.rootSysDepth_L[loopIndex]) / (self.TopSDepth))  # [Mg/ha]
            self.K_PlantAvSub_L[loopIndex] = ifthenelse(self.VegPer_L[loopIndex] == 0, 0, self.K_Soil_Av_Sub * max(0, (self.rootSysDepth_L[loopIndex] - self.TopSDepth) / (self.SubSDepth)))
            self.K_PlantAvStocks_L[loopIndex] = self.K_PlantAvTop_L[loopIndex] + self.K_PlantAvSub_L[loopIndex]
            # self.report(self.K_PlantAvStocks_L[loopIndex], "KPlavIC")
            self.N_Demand_L[loopIndex] = self.N_PlantAvStocks_L[loopIndex]
            self.P_Demand_L[loopIndex] = self.P_PlantAvStocks_L[loopIndex]
            self.K_Demand_L[loopIndex] = self.K_PlantAvStocks_L[loopIndex]
            self.K_Demand_L[loopIndex] = self.K_PlantAvStocks_L[loopIndex]

            # ------ Vegetation period    -----------------------------------------------
            self.N_constraint_L[loopIndex] = ifthenelse(self.N_Limit_L[loopIndex] > 0, self.N_Limit_L[loopIndex], 1)
            self.P_constraint_L[loopIndex] = ifthenelse(self.P_Limit_L[loopIndex] > 0, self.P_Limit_L[loopIndex], 1)
            self.K_constraint_L[loopIndex] = ifthenelse(self.K_Limit_L[loopIndex] > 0, self.K_Limit_L[loopIndex], 1)
            self.N_PlantUptakeTop_L[loopIndex] = scalar(0)
            self.N_PlantUptakeSub_L[loopIndex] = scalar(0)
            self.P_PlantUptakeTop_L[loopIndex] = scalar(0)
            self.P_PlantUptakeSub_L[loopIndex] = scalar(0)
            self.K_PlantUptakeTop_L[loopIndex] = scalar(0)
            self.K_PlantUptakeSub_L[loopIndex] = scalar(0)
            self.N_PlantUptake_L[loopIndex] = scalar(0)
            self.N_PlantUpCum_L[loopIndex] = scalar(0)
            self.P_PlantUpCum_L[loopIndex] = scalar(0)
            self.K_PlantUpCum_L[loopIndex] = scalar(0)
            self.SetBack_L[loopIndex] = nominal(0)
            self.YieldCum_L[loopIndex] = scalar(0)
            self.FirstYield_L[loopIndex] = scalar(0)
            self.SecondYield_L[loopIndex] = scalar(0)
            self.monthly_yieldCum_L[loopIndex] = scalar(0)
            self.LastYield_L[loopIndex] = self.RainMap * 0

            self.NFix_L[loopIndex] = scalar(0)

            # ---------------------------------------------------------------------
            # ------ Development-dependent plant parameters     ----------------------
            # ---------------------------------------------------------------------
            # Partitioning as depending on plant development stages
            self.PRT_D1_L[loopIndex] = lookupscalar(self.AssimilatesLUT, 1, self.LandCoverList[loopIndex])  # [] root allocation, cardinal point 1, development
            self.PRT_P1_L[loopIndex] = lookupscalar(self.AssimilatesLUT, 2, self.LandCoverList[loopIndex])  # [] root allocation, cardinal point 2, development
            self.PRT_D2_L[loopIndex] = lookupscalar(self.AssimilatesLUT, 3, self.LandCoverList[loopIndex])  # [] root allocation, cardinal point 1, allocation
            self.PRT_P2_L[loopIndex] = lookupscalar(self.AssimilatesLUT, 4, self.LandCoverList[loopIndex])  # [] root allocation, cardinal point 2, allocation
            self.PLV_D1_L[loopIndex] = lookupscalar(self.AssimilatesLUT, 5, self.LandCoverList[loopIndex])  # [] leaf allocation, cardinal point 1, development
            self.PLV_P1_L[loopIndex] = lookupscalar(self.AssimilatesLUT, 6, self.LandCoverList[loopIndex])  # [] leaf allocation, cardinal point 2, development
            self.PLV_D2_L[loopIndex] = lookupscalar(self.AssimilatesLUT, 7, self.LandCoverList[loopIndex])  # [] leaf allocation, cardinal point 1, allocation
            self.PLV_P2_L[loopIndex] = lookupscalar(self.AssimilatesLUT, 8, self.LandCoverList[loopIndex])  # [] leaf allocation, cardinal point 2, allocation
            self.PSO_D1_L[loopIndex] = lookupscalar(self.AssimilatesLUT, 9, self.LandCoverList[loopIndex])  # [] storage organ allocation, cardinal point 1, development
            self.PSO_P1_L[loopIndex] = lookupscalar(self.AssimilatesLUT, 10, self.LandCoverList[loopIndex])  # [] storage organ allocation, cardinal point 2, development
            self.PSO_D2_L[loopIndex] = lookupscalar(self.AssimilatesLUT, 11, self.LandCoverList[loopIndex])  # [] storage organ allocation, cardinal point 1, allocation
            self.PSO_P2_L[loopIndex] = lookupscalar(self.AssimilatesLUT, 12, self.LandCoverList[loopIndex])  # [] storage organ allocation, cardinal point 2, allocation
            self.AMD_D1_L[loopIndex] = lookupscalar(self.AssimilatesLUT, 13, self.LandCoverList[loopIndex])  # [kgCO2 ha - 1 h - 1] max assimilation, cardinal point 1, development
            self.AMD_P1_L[loopIndex] = lookupscalar(self.AssimilatesLUT, 14, self.LandCoverList[loopIndex])  # [kgCO2 ha - 1 h - 1] max assimilation, cardinal point 2, development
            self.AMD_D2_L[loopIndex] = lookupscalar(self.AssimilatesLUT, 15, self.LandCoverList[loopIndex])  # [kgCO2 ha - 1 h - 1] max assimilation, cardinal point 1, rate
            self.AMD_P2_L[loopIndex] = lookupscalar(self.AssimilatesLUT, 16, self.LandCoverList[loopIndex])  # [kgCO2 ha - 1 h - 1] max assimilation, cardinal point 1, rate
            self.SLA_D1_L[loopIndex] = lookupscalar(self.AssimilatesLUT, 17, self.LandCoverList[loopIndex])  # [m^2/kg] specific leaf area, cardinal point 1, development
            self.SLA_P1_L[loopIndex] = lookupscalar(self.AssimilatesLUT, 18, self.LandCoverList[loopIndex])  # [m^2/kg] specific leaf area, cardinal point 2, development
            self.SLA_D2_L[loopIndex] = lookupscalar(self.AssimilatesLUT, 19, self.LandCoverList[loopIndex])  # [m^2/kg] specific leaf area, cardinal point 1, SLA
            self.SLA_P2_L[loopIndex] = lookupscalar(self.AssimilatesLUT, 20, self.LandCoverList[loopIndex])  # [m^2/kg] specific leaf area, cardinal point 2, SLA

            # self.LAItot_L[loopIndex] = ifthenelse(self.CrownCoverArea_L[loopIndex] == 0, 0, ifthenelse(self.PresVeg_L[loopIndex] == 0, 0, ifthenelse(self.Plantation_Switch_L[loopIndex] == 1, self.Wlv_L[loopIndex] * ((self.SLA_P1_L[loopIndex] / 10. + self.SLA_P2_L[loopIndex] / 10.) / 2.) * 10000 / self.CrownCoverArea_L[loopIndex], self.Wlv_L[loopIndex] * ((self.SLA_P1_L[loopIndex] / 10. + self.SLA_P2_L[loopIndex] / 10.) / 2.))))  # assuming SLA is avg of given input values
            # Previously: self.LAItot_L[loopIndex] = ifthenelse(self.PresVeg_L[loopIndex] == 0, 0, self.Wlv_L[loopIndex] * ((self.SLA_P1_L[loopIndex] / 10. + self.SLA_P2_L[loopIndex] / 10.) / 2.) * 10000 / self.CrownCoverArea_L[loopIndex])
            self.LAItot_L[loopIndex] = ifthenelse(self.PresVeg_L[loopIndex] == 0, 0, self.Wlv_L[loopIndex] * ((self.SLA_P1_L[loopIndex] / 10. + self.SLA_P2_L[loopIndex] / 10.) / 2.) / self.canopyCover_L[loopIndex])

            self.LAItotArea_L[loopIndex] = self.LAItot_L[loopIndex] * self.canopyCover_L[loopIndex]
            # # # self.Cover_L[loopIndex] = ifthenelse(self.Annual_L[loopIndex] == 1, (1 - exp(-0.7 * self.LAItot_L[loopIndex])) * self.canopyCover_L[loopIndex], (1 - exp(-0.4 * self.LAItot_L[loopIndex])) * self.canopyCover_L[loopIndex])     # GC
            # self.uptakeWaterTop_L[loopIndex] = scalar(0)    # [mm]
            self.uptakeWaterTop_L[loopIndex] = max(0, min(self.PlantAvWatProfile_L[loopIndex], 3 * (1 - exp(-self.k_global * self.LAItot_L[loopIndex])) * self.canopyCover_L[loopIndex]))  # [mm]

            if loopIndex == SC:
                self.uptakeWaterTop = self.uptakeWaterTop_L[SC]
                # self.report(self.uptakeWaterTop, "upWTopSC")
            if loopIndex == IC:
                self.uptakeWaterTop = self.uptakeWaterTop_L[SC] + ifthenelse(self.LC_IC_bool != 0, self.uptakeWaterTop_L[IC], 0)
                # self.report(self.uptakeWaterTop, "upWTopIC")

            self.uptakeWaterSub_L[loopIndex] = scalar(0)
            self.uptakeWaterSub = scalar(0)

            # ------ NPK target concentrations in tissues as depending on plant development stages--------------------
            self.NTar_lvD1_L[loopIndex] = lookupscalar(self.NPKPlantLUT, 1, self.LandCoverList[loopIndex])  # all in [g/g]
            self.NTar_lvP1_L[loopIndex] = lookupscalar(self.NPKPlantLUT, 2, self.LandCoverList[loopIndex])
            self.NTar_lvD2_L[loopIndex] = lookupscalar(self.NPKPlantLUT, 3, self.LandCoverList[loopIndex])
            self.NTar_lvP2_L[loopIndex] = lookupscalar(self.NPKPlantLUT, 4, self.LandCoverList[loopIndex])

            self.NTar_rtD1_L[loopIndex] = lookupscalar(self.NPKPlantLUT, 5, self.LandCoverList[loopIndex])
            self.NTar_rtP1_L[loopIndex] = lookupscalar(self.NPKPlantLUT, 6, self.LandCoverList[loopIndex])
            self.NTar_rtD2_L[loopIndex] = lookupscalar(self.NPKPlantLUT, 7, self.LandCoverList[loopIndex])
            self.NTar_rtP2_L[loopIndex] = lookupscalar(self.NPKPlantLUT, 8, self.LandCoverList[loopIndex])

            self.NTar_stD1_L[loopIndex] = lookupscalar(self.NPKPlantLUT, 9, self.LandCoverList[loopIndex])
            self.NTar_stP1_L[loopIndex] = lookupscalar(self.NPKPlantLUT, 10, self.LandCoverList[loopIndex])
            self.NTar_stD2_L[loopIndex] = lookupscalar(self.NPKPlantLUT, 11, self.LandCoverList[loopIndex])
            self.NTar_stP2_L[loopIndex] = lookupscalar(self.NPKPlantLUT, 12, self.LandCoverList[loopIndex])

            self.NTar_soD1_L[loopIndex] = lookupscalar(self.NPKPlantLUT, 13, self.LandCoverList[loopIndex])
            self.NTar_soP1_L[loopIndex] = lookupscalar(self.NPKPlantLUT, 14, self.LandCoverList[loopIndex])
            self.NTar_soD2_L[loopIndex] = lookupscalar(self.NPKPlantLUT, 15, self.LandCoverList[loopIndex])
            self.NTar_soP2_L[loopIndex] = lookupscalar(self.NPKPlantLUT, 16, self.LandCoverList[loopIndex])

            self.PTar_lvD1_L[loopIndex] = lookupscalar(self.NPKPlantLUT, 17, self.LandCoverList[loopIndex])
            self.PTar_lvP1_L[loopIndex] = lookupscalar(self.NPKPlantLUT, 18, self.LandCoverList[loopIndex])
            self.PTar_lvD2_L[loopIndex] = lookupscalar(self.NPKPlantLUT, 19, self.LandCoverList[loopIndex])
            self.PTar_lvP2_L[loopIndex] = lookupscalar(self.NPKPlantLUT, 20, self.LandCoverList[loopIndex])

            self.PTar_rtD1_L[loopIndex] = lookupscalar(self.NPKPlantLUT, 21, self.LandCoverList[loopIndex])
            self.PTar_rtP1_L[loopIndex] = lookupscalar(self.NPKPlantLUT, 22, self.LandCoverList[loopIndex])
            self.PTar_rtD2_L[loopIndex] = lookupscalar(self.NPKPlantLUT, 23, self.LandCoverList[loopIndex])
            self.PTar_rtP2_L[loopIndex] = lookupscalar(self.NPKPlantLUT, 24, self.LandCoverList[loopIndex])

            self.PTar_stD1_L[loopIndex] = lookupscalar(self.NPKPlantLUT, 25, self.LandCoverList[loopIndex])
            self.PTar_stP1_L[loopIndex] = lookupscalar(self.NPKPlantLUT, 26, self.LandCoverList[loopIndex])
            self.PTar_stD2_L[loopIndex] = lookupscalar(self.NPKPlantLUT, 27, self.LandCoverList[loopIndex])
            self.PTar_stP2_L[loopIndex] = lookupscalar(self.NPKPlantLUT, 28, self.LandCoverList[loopIndex])

            self.PTar_soD1_L[loopIndex] = lookupscalar(self.NPKPlantLUT, 29, self.LandCoverList[loopIndex])
            self.PTar_soP1_L[loopIndex] = lookupscalar(self.NPKPlantLUT, 30, self.LandCoverList[loopIndex])
            self.PTar_soD2_L[loopIndex] = lookupscalar(self.NPKPlantLUT, 31, self.LandCoverList[loopIndex])
            self.PTar_soP2_L[loopIndex] = lookupscalar(self.NPKPlantLUT, 32, self.LandCoverList[loopIndex])

            self.KTar_lvD1_L[loopIndex] = lookupscalar(self.NPKPlantLUT, 33, self.LandCoverList[loopIndex])
            self.KTar_lvP1_L[loopIndex] = lookupscalar(self.NPKPlantLUT, 34, self.LandCoverList[loopIndex])
            self.KTar_lvD2_L[loopIndex] = lookupscalar(self.NPKPlantLUT, 35, self.LandCoverList[loopIndex])
            self.KTar_lvP2_L[loopIndex] = lookupscalar(self.NPKPlantLUT, 36, self.LandCoverList[loopIndex])

            self.KTar_rtD1_L[loopIndex] = lookupscalar(self.NPKPlantLUT, 37, self.LandCoverList[loopIndex])
            self.KTar_rtP1_L[loopIndex] = lookupscalar(self.NPKPlantLUT, 38, self.LandCoverList[loopIndex])
            self.KTar_rtD2_L[loopIndex] = lookupscalar(self.NPKPlantLUT, 39, self.LandCoverList[loopIndex])
            self.KTar_rtP2_L[loopIndex] = lookupscalar(self.NPKPlantLUT, 40, self.LandCoverList[loopIndex])

            self.KTar_stD1_L[loopIndex] = lookupscalar(self.NPKPlantLUT, 41, self.LandCoverList[loopIndex])
            self.KTar_stP1_L[loopIndex] = lookupscalar(self.NPKPlantLUT, 42, self.LandCoverList[loopIndex])
            self.KTar_stD2_L[loopIndex] = lookupscalar(self.NPKPlantLUT, 43, self.LandCoverList[loopIndex])
            self.KTar_stP2_L[loopIndex] = lookupscalar(self.NPKPlantLUT, 44, self.LandCoverList[loopIndex])

            self.KTar_soD1_L[loopIndex] = lookupscalar(self.NPKPlantLUT, 45, self.LandCoverList[loopIndex])
            self.KTar_soP1_L[loopIndex] = lookupscalar(self.NPKPlantLUT, 46, self.LandCoverList[loopIndex])
            self.KTar_soD2_L[loopIndex] = lookupscalar(self.NPKPlantLUT, 47, self.LandCoverList[loopIndex])
            self.KTar_soP2_L[loopIndex] = lookupscalar(self.NPKPlantLUT, 48, self.LandCoverList[loopIndex])

            self.Recollect_SurfMetabC_L[loopIndex] = scalar(0)
            self.Recollect_SurfStrucC_L[loopIndex] = scalar(0)
            self.Burn_SurfMetabC_L[loopIndex] = scalar(0)
            self.Burn_SurfStrucC_L[loopIndex] = scalar(0)
            self.Burn_SurfMetabN_L[loopIndex] = scalar(0)
            self.Burn_SurfStrucN_L[loopIndex] = scalar(0)
            self.Burn_SurfMetabP_L[loopIndex] = scalar(0)
            self.Burn_SurfStrucP_L[loopIndex] = scalar(0)
            self.Burn_SurfStrucK_L[loopIndex] = scalar(0)
            # self.Recollect_SurfStrucK_L[loopIndex] = scalar(0)
            
            # ===================================================================
            # self.edible_CP_AGB = self.RainMap * scalar(0.0)
            # self.P_Conc_AGB = self.RainMap * scalar(0.0)
            # self.K_Conc_AGB = self.RainMap * scalar(0.0)
            # self.Lig_Conc_AGB = self.RainMap * scalar(0.0)
            # self.CP_Conc_AGB = self.RainMap * scalar(0.0)
            # self.total_pasture_demand = self.RainMap * scalar(0)
            #===================================================================

            # ---------------------------------------------------------------------
            # ------ Decomposition    -----------------------------------------------
            # ---------------------------------------------------------------------
            #  ------  Decomposition constants same for top- and subsoil
            # ------ Plant Quality and remobilisation of NPK before abscission    ---------------
            self.Leaf_Lignin_L[loopIndex] = lookupscalar(self.PlantQualityLUT, 1, self.LandCoverList[loopIndex])  # []
            self.Stem_Lignin_L[loopIndex] = lookupscalar(self.PlantQualityLUT, 2, self.LandCoverList[loopIndex])  # []
            self.Root_Lignin_L[loopIndex] = lookupscalar(self.PlantQualityLUT, 3, self.LandCoverList[loopIndex])  # []
# DUMMY!
# Implement in GUI and shift all following one index number up
            # self.Storage_Lignin_L[loopIndex] = lookupscalar(self.PlantQualityLUT, 4, self.LandCoverList[loopIndex])  # []
            self.Storage_Lignin_L[loopIndex] = self.Root_Lignin_L[loopIndex]
            
            # Here we use LeafLignin for both leaves and fruits / seeds
            self.Lig_Conc_AGB = ifthenelse(self.AGB_L[loopIndex] == 0, 0, (self.Leaf_Lignin_L[loopIndex] * (self.Wlv_L[loopIndex] + self.Wso_L[loopIndex]) \
            + self.Stem_Lignin_L[loopIndex] * self.Wst_L[loopIndex]) / self.AGB_L[loopIndex]) # [] 
            # self.Leaf_PP_L[loopIndex] = lookupscalar(self.PlantQualityLUT, 4, self.LandCoverList[loopIndex])    # []    # to be implemented
            # self.Stem_PP_L[loopIndex] = lookupscalar(self.PlantQualityLUT, 5, self.LandCoverList[loopIndex])    # []    # to be implemented
            # self.Root_PP_L[loopIndex] = lookupscalar(self.PlantQualityLUT, 6, self.LandCoverList[loopIndex])    # []    # to be implemented
            self.RemobilisationEfficiency_N_L[loopIndex] = lookupscalar(self.PlantQualityLUT, 7, self.LandCoverList[loopIndex])  # [] # share that goes back into the plant before abscission
            self.RemobilisationEfficiency_P_L[loopIndex] = lookupscalar(self.PlantQualityLUT, 8, self.LandCoverList[loopIndex])  # []
            self.RemobilisationEfficiency_K_L[loopIndex] = lookupscalar(self.PlantQualityLUT, 9, self.LandCoverList[loopIndex])  # []

            # ------ Surface litter     ------------------------------------------------------
            self.SurfLitter_DM_L[loopIndex] = lookupscalar(self.LitterInitLUT, 1, self.LandCoverList[loopIndex])  # [Mg/ha], LU - specific
            self.SurfLitter_Lignin_L[loopIndex] = lookupscalar(self.LitterInitLUT, 2, self.LandCoverList[loopIndex])  # []
            self.SurfLitter_N_L[loopIndex] = lookupscalar(self.LitterInitLUT, 3, self.LandCoverList[loopIndex])  # []
            self.SurfLitter_C_L[loopIndex] = self.SurfLitter_DM_L[loopIndex] * 0.42  # [Mg/ha]
            self.SurfLitterMetab_Share_L[loopIndex] = ifthenelse(self.SurfLitter_N_L[loopIndex] == 0, 0, max(0, min(1, 0.85 - 0.018 * self.SurfLitter_Lignin_L[loopIndex] / self.SurfLitter_N_L[loopIndex])))  # []
            # self.report(self.SurfLitterMetab_Share_L[loopIndex], "slms")
            self.SurfLitterMetab_C_L[loopIndex] = self.SurfLitterMetab_Share_L[loopIndex] * self.SurfLitter_C_L[loopIndex]  # [Mg/ha]
            self.SurfLitterStruc_C_L[loopIndex] = self.SurfLitter_C_L[loopIndex] - self.SurfLitterMetab_C_L[loopIndex]  # [Mg/ha]
            self.SurfLitterStruc_N_L[loopIndex] = self.SurfLitterStruc_C_L[loopIndex] / self.CN_Struc  # [Mg/ha]
            self.SurfLitterMetab_N_L[loopIndex] = max(0.0001, self.SurfLitter_N_L[loopIndex] * self.SurfLitter_DM_L[loopIndex] - self.SurfLitterStruc_N_L[loopIndex])  # [Mg/ha]
            self.CN_SurfLitterMetab_L[loopIndex] = ifthenelse(self.SurfLitterMetab_N_L[loopIndex] == 0, 25, self.SurfLitterMetab_C_L[loopIndex] / self.SurfLitterMetab_N_L[loopIndex])  # []
            # self.report(self.CN_SurfLitterMetab_L[loopIndex], "cnslm")
            self.SurfLitter_P_L[loopIndex] = lookupscalar(self.LitterInitLUT, 4, self.LandCoverList[loopIndex]) * self.SurfLitter_DM_L[loopIndex]  # [Mg/ha]
            self.SurfLitterStruc_P_L[loopIndex] = self.SurfLitterStruc_C_L[loopIndex] / self.CP_Struc  # [Mg/ha]
            # ?# Kann negativ werden, wenn die vorigen schlecht parametrisiert sind:
            self.SurfLitterMetab_P_L[loopIndex] = max(0, self.SurfLitter_P_L[loopIndex] - self.SurfLitterStruc_P_L[loopIndex])  # [Mg/ha]
            self.SurfLitterMetab_K_L[loopIndex] = lookupscalar(self.LitterInitLUT, 5, self.LandCoverList[loopIndex]) * self.SurfLitter_DM_L[loopIndex]  # [Mg/ha] all K is metabolic
            self.CP_SurfLitterMetab_L[loopIndex] = ifthenelse(self.SurfLitterMetab_P_L[loopIndex] == 0, 500, min(500, max(90, self.SurfLitterMetab_C_L[loopIndex] / self.SurfLitterMetab_P_L[loopIndex])))  # []
            # self.report(self.CP_SurfLitterMetab_L[loopIndex], "cpslm")

            # ------ Topsoil litter     ------------------------------------------------------
            self.SoilLitter_DM_Top_L[loopIndex] = lookupscalar(self.LitterInitLUT, 6, self.LandCoverList[loopIndex])  # [Mg/ha], LU - specific
            self.SoilLitter_C_Top_L[loopIndex] = self.SoilLitter_DM_Top_L[loopIndex] * 0.42  # [Mg/ha]
            self.SoilLitter_Lignin_Top_L[loopIndex] = lookupscalar(self.LitterInitLUT, 7, self.LandCoverList[loopIndex])  # [] dimensionless concentration
            self.SoilLitter_N_Conc_Top_L[loopIndex] = lookupscalar(self.LitterInitLUT, 8, self.LandCoverList[loopIndex])  # [] dimensionless concentration
            self.SoilLitterMetab_Share_Top_L[loopIndex] = ifthenelse(self.SoilLitter_N_Conc_Top_L[loopIndex] == 0, 0, max(0, min(1, 0.85 - 0.018 * self.SoilLitter_Lignin_Top_L[loopIndex] / self.SoilLitter_N_Conc_Top_L[loopIndex])))  # []
            self.SoilLitter_N_Top_L[loopIndex] = ifthenelse(self.SoilLitter_N_Conc_Top_L[loopIndex] == 0, 0, self.SoilLitter_C_Top_L[loopIndex] / 0.42 * self.SoilLitter_N_Conc_Top_L[loopIndex])  # [Mg/ha]
            self.CN_SoilLitter_Top_L[loopIndex] = ifthenelse(self.SoilLitter_N_Top_L[loopIndex] == 0, 80, self.SoilLitter_C_Top_L[loopIndex] / self.SoilLitter_N_Top_L[loopIndex])
            # self.report(self.CN_SoilLitter_Top_L[loopIndex], "cnslt")
            self.SoilLitterMetab_C_Top_L[loopIndex] = self.SoilLitter_C_Top_L[loopIndex] * self.SoilLitterMetab_Share_Top_L[loopIndex]  # [Mg/ha]
            self.SoilLitterStruc_C_Top_L[loopIndex] = self.SoilLitter_C_Top_L[loopIndex] - self.SoilLitterMetab_C_Top_L[loopIndex]  # [Mg/ha]
            self.ResiduePotInput_C_top_CumAnn_L[loopIndex] = scalar(0)
            self.SoilLitterStruc_N_Top_L[loopIndex] = self.SoilLitterStruc_C_Top_L[loopIndex] / self.CN_Struc  # [Mg/ha]
            self.SoilLitterMetab_N_Top_L[loopIndex] = max(0, self.SoilLitter_N_Top_L[loopIndex] - self.SoilLitterStruc_N_Top_L[loopIndex])  # [Mg/ha]

            self.SoilLitter_P_Top_L[loopIndex] = (lookupscalar(self.LitterInitLUT, 9, self.LandCoverList[loopIndex]) / 1000000) * self.SoilLitter_C_Top_L[loopIndex] / 0.42  # [Mg/ha]
            self.SoilLitterStruc_P_Top_L[loopIndex] = self.SoilLitterStruc_C_Top_L[loopIndex] / self.CP_Struc  # [Mg/ha]
            self.SoilLitterMetab_P_Top_L[loopIndex] = max(0, self.SoilLitter_P_Top_L[loopIndex] - self.SoilLitterStruc_P_Top_L[loopIndex])  # ?#negativ?            # [Mg/ha]
            # ?# Diese Limitierung auf 500 ist ein Artefakt
            self.CP_SoilLitterMetab_Top_L[loopIndex] = ifthenelse(self.SoilLitterMetab_P_Top_L[loopIndex] == 0, 500, self.SoilLitterMetab_C_Top_L[loopIndex] / self.SoilLitterMetab_P_Top_L[loopIndex])  # ?#negativ?      # []
            # self.report(self.CP_SoilLitterMetab_Top_L[loopIndex], "cpslt")
            self.SoilLitterMetab_K_Top_L[loopIndex] = lookupscalar(self.LitterInitLUT, 10, self.LandCoverList[loopIndex]) * self.SoilLitter_C_Top_L[loopIndex] / 0.42  # [] * [Mg/ha]/0.42 = [Mg/ha] all K is metabolic

            # ------ Subsoil litter     ------------------------------------------------------
            self.SoilLitter_DMSub_L[loopIndex] = lookupscalar(self.LitterInitLUT, 11, self.LandCoverList[loopIndex])  # [Mg/ha], LU - specific
            self.SoilLitter_C_Sub_L[loopIndex] = self.SoilLitter_DMSub_L[loopIndex] * 0.42  # [Mg/ha]
            self.SoilLitter_Lignin_Sub_L[loopIndex] = lookupscalar(self.LitterInitLUT, 12, self.LandCoverList[loopIndex])  # [] dimensionless concentration
            self.SoilLitter_N_Conc_Sub_L[loopIndex] = lookupscalar(self.LitterInitLUT, 13, self.LandCoverList[loopIndex])  # [] dimensionless concentration
            self.SoilLitterMetab_Share_Sub_L[loopIndex] = ifthenelse(self.SoilLitter_N_Conc_Sub_L[loopIndex] == 0, 0, max(0, min(1, 0.85 - 0.018 * self.SoilLitter_Lignin_Sub_L[loopIndex] / self.SoilLitter_N_Conc_Sub_L[loopIndex])))  # #passt 20.3.14 # []
            self.SoilLitter_N_Sub_L[loopIndex] = ifthenelse(self.SoilLitter_N_Conc_Sub_L[loopIndex] == 0, 0, self.SoilLitter_C_Sub_L[loopIndex] / 0.42 * self.SoilLitter_N_Conc_Sub_L[loopIndex])  # [Mg/ha]
            self.CN_SoilLitter_Sub_L[loopIndex] = self.SoilLitter_C_Sub_L[loopIndex] / self.SoilLitter_N_Sub_L[loopIndex]
            # self.report(self.CN_SoilLitter_Sub_L[loopIndex], "cnsls")
            self.SoilLitterMetab_C_Sub_L[loopIndex] = self.SoilLitter_C_Sub_L[loopIndex] * self.SoilLitterMetab_Share_Sub_L[loopIndex]  # [Mg/ha]
            self.SoilLitterStruc_C_Sub_L[loopIndex] = self.SoilLitter_C_Sub_L[loopIndex] - self.SoilLitterMetab_C_Sub_L[loopIndex]  # [Mg/ha]
            self.SoilLitterStruc_N_Sub_L[loopIndex] = self.SoilLitterStruc_C_Sub_L[loopIndex] / self.CN_Struc  # [Mg/ha]
            self.SoilLitterMetab_N_Sub_L[loopIndex] = max(0, self.SoilLitter_N_Sub_L[loopIndex] - self.SoilLitterStruc_N_Sub_L[loopIndex])  # #passt 20.3.14     # [Mg/ha]

            self.SoilLitter_P_Sub_L[loopIndex] = (lookupscalar(self.LitterInitLUT, 14, self.LandCoverList[loopIndex]) / 1000000) * self.SoilLitter_C_Sub_L[loopIndex] / 0.42  # [Mg/ha]
            self.SoilLitterStruc_P_Sub_L[loopIndex] = self.SoilLitterStruc_C_Sub_L[loopIndex] / self.CP_Struc  # [Mg/ha]
            self.SoilLitterMetab_P_Sub_L[loopIndex] = max(0, self.SoilLitter_P_Sub_L[loopIndex] - self.SoilLitterStruc_P_Sub_L[loopIndex])  # [Mg/ha]
            # Diese Limitierung auf 500 ist ein Artefakt
            self.CP_SoilLitterMetab_Sub_L[loopIndex] = ifthenelse(self.SoilLitterMetab_P_Sub_L[loopIndex] == 0, 500, self.SoilLitterMetab_C_Sub_L[loopIndex] / self.SoilLitterMetab_P_Sub_L[loopIndex])  # []
            self.SoilLitterMetab_K_Sub_L[loopIndex] = lookupscalar(self.LitterInitLUT, 15, self.LandCoverList[loopIndex])  # [] * [Mg/ha]/0.42 = [Mg/ha]

            # ------ Management options     -----------------------------------------------
            # Only two common PloughDays for both intercropped species (entered with Main crop)
            self.PloughDay1_L[loopIndex] = ifthenelse(self.Plough_L[loopIndex] != 0, (self.PlantingDay1_L[loopIndex] + 358) % 365, 0)  # [] Julian day of ploughing
            # Könnte man auch einfacher wie PloughDay1 schreiben
            self.PloughDay2_L[loopIndex] = ifthenelse(pcrand(self.Plough_L[loopIndex] != 0, self.PlantingDay2_L[loopIndex] != 0), (self.PlantingDay2_L[loopIndex] + 358) % 365, 0)  # [] Julian day of ploughing
            # self.report(self.PloughDay2_L[loopIndex],"plotwo")
            self.ActiveFracSOMTop_L[loopIndex] = lookupscalar(self.LU_SOMInitLUT, 1, self.LandCoverList[loopIndex])  # [] LandCover - specific share of active fraction in SOM
            self.SlowFracSOMTop_L[loopIndex] = lookupscalar(self.LU_SOMInitLUT, 2, self.LandCoverList[loopIndex])  # [] LandCover - specific share of slow fraction in SOM
            self.ActiveFracSOMSub_L[loopIndex] = lookupscalar(self.LU_SOMInitLUT, 3, self.LandCoverList[loopIndex])  # [] LandCover - specific share of active fraction in SOM
            self.SlowFracSOMSub_L[loopIndex] = lookupscalar(self.LU_SOMInitLUT, 4, self.LandCoverList[loopIndex])  # [] LandCover - specific share of slow fraction in SOM

        # ------ Sum up or average some decomposed IC parameters -------------------------
        if self.IntercropModuleOn == 1:
# This needs to become generic for SC and IC as taller species
# Sollte sich nicht während der Simulation ändern - Lösung evtl: SC ist die Art mit dem größeren Reihenabstand
            # Calculate width of rectangular block of SpB in between to rows of SpA (note: Block width depends on radius and is thus dynamic)
            self.widthSpBZone = self.RowDistance_L[SC] - 2 * self.interSpeciesDist + 2 * self.CrownRadius_L[IC]
            # Planting density of SpB, if existing: Number of zones between SpA rows * intrarow distance SpB * number of interplanted rows SpB
            self.PlantDensity_L[loopIndex] = max(1, ifthenelse(self.LC_IC_bool, (100 / self.RowDistance_L[SC] - 1) * (100 / self.RowDistanceWithin_L[IC] - 1) * self.interplantedRows, self.PlantDensity_L[SC]))  # [ha^-1]

            # Calculate area in block B that is not under canopies of SpA: Area of block B - canopy segment SpA covering block B * number of SpA in a row * number of SpA rows per ha
            self.unshadedAreaBySpA = (self.widthSpBZone * 100 - 2. * self.canOverlapSegAreaRows_L[SC]\
            * (100 / self.RowDistanceWithin_L[SC])) * (100. / self.RowDistance_L[SC])   # [(m-m^2/m)/m] = []

            # Cover of SpB in the area not shaded by SpA
            self.Canopy_coverSpB_unshaded = min(1, self.canopyCover_L[IC] * self.unshadedAreaBySpA)  #  []

            # Add up cover of SpA and - in the block not shaded by SpA - of SpB
            self.canopyCover = min(1, ifthenelse(self.LC_IC_bool == 0, self.canopyCover_L[SC], self.canopyCover_L[SC] + self.Canopy_coverSpB_unshaded)) # []
            # self.report(self.canopyCover, "canICcov")

            
            self.SurfLitterStruc_C = self.SurfLitterStruc_C_L[SC] + ifthenelse(self.LC_IC_bool != 0, self.SurfLitterStruc_C_L[IC], 0)  # needed for Soil T
            self.SurfLitterMetab_C = self.SurfLitterMetab_C_L[SC] + ifthenelse(self.LC_IC_bool != 0, self.SurfLitterMetab_C_L[IC], 0)  # needed for Soil T
            self.AGB = self.AGB_L[SC] + ifthenelse(self.LC_IC_bool != 0, self.AGB_L[IC], 0)
            self.LAItotArea = self.LAItotArea_L[SC] + ifthenelse(self.LC_IC_bool != 0, self.LAItotArea_L[IC], 0)  # needed for Soil T
            self.N_PlantUptake_Top4SoilAvN = self.N_PlantUptakeTop_L[SC] + ifthenelse(self.LC_IC_bool != 0, self.N_PlantUptakeTop_L[IC], 0)
            self.N_PlantUptake_Sub4SoilAvN = self.N_PlantUptakeSub_L[SC] + ifthenelse(self.LC_IC_bool != 0, self.N_PlantUptakeSub_L[IC], 0)
            self.P_PlantUptake_Top4SoilAvP = self.P_PlantUptakeTop_L[SC] + ifthenelse(self.LC_IC_bool != 0, self.P_PlantUptakeTop_L[IC], 0)
            self.P_PlantUptake_Sub4SoilAvP = self.P_PlantUptakeSub_L[SC] + ifthenelse(self.LC_IC_bool != 0, self.P_PlantUptakeSub_L[IC], 0)
            self.K_PlantUptake_Top4SoilAvK = self.K_PlantUptakeTop_L[SC] + ifthenelse(self.LC_IC_bool != 0, self.K_PlantUptakeTop_L[IC], 0)
            self.K_PlantUptake_Sub4SoilAvK = self.K_PlantUptakeSub_L[SC] + ifthenelse(self.LC_IC_bool != 0, self.K_PlantUptakeSub_L[IC], 0)
            self.rootSysDeeper_IC = ifthenelse(self.LC_IC_bool != 0, max(self.rootSysDepth_L[SC], self.rootSysDepth_L[IC]), self.rootSysDepth_L[SC])
            self.NFix4NAvTop = self.NFix_L[SC] + ifthenelse(self.LC_IC_bool != 0, self.NFix_L[IC], 0)  # needed for NSoilAvTop
            # self.report(self.NFix4NAvTop, "nfixIC")

            self.ActiveFracSOMTop = self.ActiveFracSOMTop_L[SC] + ifthenelse(self.LC_IC_bool != 0, self.ActiveFracSOMTop_L[IC], 0)
            self.SlowFracSOMTop = self.SlowFracSOMTop_L[SC] + ifthenelse(self.LC_IC_bool != 0, self.SlowFracSOMTop_L[IC], 0)
            self.ActiveFracSOMSub = self.ActiveFracSOMSub_L[SC] + ifthenelse(self.LC_IC_bool != 0, self.ActiveFracSOMSub_L[IC], 0)
            self.SlowFracSOMSub = self.SlowFracSOMSub_L[SC] + ifthenelse(self.LC_IC_bool != 0, self.SlowFracSOMSub_L[IC], 0)


        else:
            self.canopyCover = min(1, self.canopyCover_L[SC])
            # self.report(self.canopyCover, "canSCcov")

            self.SurfLitterStruc_C = self.SurfLitterStruc_C_L[SC]  # needed for Soil T
            self.SurfLitterMetab_C = self.SurfLitterMetab_C_L[SC]  # needed for Soil T
            self.AGB = self.AGB_L[SC]
            self.LAItotArea = self.LAItotArea_L[SC]  # needed for Soil T
            self.N_PlantUptake_Top4SoilAvN = self.N_PlantUptakeTop_L[SC]
            self.N_PlantUptake_Sub4SoilAvN = self.N_PlantUptakeSub_L[SC]
            self.P_PlantUptake_Top4SoilAvP = self.P_PlantUptakeTop_L[SC]
            self.P_PlantUptake_Sub4SoilAvP = self.P_PlantUptakeSub_L[SC]
            self.K_PlantUptake_Top4SoilAvK = self.K_PlantUptakeTop_L[SC]
            self.K_PlantUptake_Sub4SoilAvK = self.K_PlantUptakeSub_L[SC]
            self.rootSysDeeper_IC = self.rootSysDepth_L[SC]  # OK
            self.NFix4NAvTop = self.NFix_L[SC]  # needed for NSoilAvTop
            # self.report(self.NFix4NAvTop, "nfixSC")
            self.ActiveFracSOMTop = self.ActiveFracSOMTop_L[SC]
            self.SlowFracSOMTop = self.SlowFracSOMTop_L[SC]
            self.ActiveFracSOMSub = self.ActiveFracSOMSub_L[SC]
            self.SlowFracSOMSub = self.SlowFracSOMSub_L[SC]
            
        # ---------------------------------------------------------------------
        # ------ SOM section  -------------------------------------------------
        # ---------------------------------------------------------------------
        # LUSOM_modifier = lookupscalar(self.LU_SOMInitLUT, 5, self.LandCoverList[loopIndex])
        self.PassiveFracSOMTop = 1 - self.ActiveFracSOMTop - self.SlowFracSOMTop
        self.PassiveFracSOMSub = 1 - self.ActiveFracSOMSub - self.SlowFracSOMSub

        self.Active_C_Top = self.C_SOMTop * self.ActiveFracSOMTop  # [Mg/ha] * [] = [Mg/ha]
        self.Active_C_Sub = self.C_SOMSub * self.ActiveFracSOMSub  # [Mg/ha]
        self.Active_N_Top = self.Active_C_Top / self.CN_Active  # [Mg/ha]/[] = [Mg/ha]
        self.Active_N_Sub = self.Active_C_Sub / self.CN_Active  # [Mg/ha]
        self.Active_P_Top = self.Active_C_Top / self.CP_Active  # [Mg/ha]
        self.Active_P_Sub = self.Active_C_Sub / self.CP_Active  # [Mg/ha]

        self.Slow_C_Top = self.C_SOMTop * self.SlowFracSOMTop  # [Mg/ha] * [] = [Mg/ha]
        self.Slow_C_Sub = self.C_SOMSub * self.SlowFracSOMSub  # [Mg/ha]
        self.Slow_N_Top = self.Slow_C_Top / self.CN_Slow  # [Mg/ha]/[] = [Mg/ha]
        self.Slow_N_Sub = self.Slow_C_Sub / self.CN_Slow  # [Mg/ha]
        self.Slow_P_Top = self.Slow_C_Top / self.CP_Slow  # [Mg/ha]
        self.Slow_P_Sub = self.Slow_C_Sub / self.CP_Slow  # [Mg/ha]

        self.Passive_C_Top = self.C_SOMTop * self.PassiveFracSOMTop  # [Mg/ha] * [] = [Mg/ha]
        self.Passive_C_Sub = self.C_SOMSub * self.PassiveFracSOMSub  # [Mg/ha]
        self.Passive_N_Top = self.Passive_C_Top / self.CN_Passive  # [Mg/ha]/[] = [Mg/ha]
        self.Passive_N_Sub = self.Passive_C_Sub / self.CN_Passive  # [Mg/ha]
        self.Passive_P_Top = self.Passive_C_Top / self.CP_Passive  # [Mg/ha]
        self.Passive_P_Sub = self.Passive_C_Sub / self.CP_Passive  # [Mg/ha]
        
        if self.IntercropModuleOn == 1:
            self.SoilLitterMetab_C_Top = self.SoilLitterMetab_C_Top_L[SC] + ifthenelse(self.LC_IC_bool != 0, self.SoilLitterMetab_C_Top_L[IC], 0)
            self.SoilLitterStruc_C_Top = self.SoilLitterStruc_C_Top_L[SC] + ifthenelse(self.LC_IC_bool != 0, self.SoilLitterStruc_C_Top_L[IC], 0)
            self.SoilLitterMetab_C_Sub = self.SoilLitterMetab_C_Sub_L[SC] + ifthenelse(self.LC_IC_bool != 0, self.SoilLitterMetab_C_Sub_L[IC], 0)
            self.SoilLitterStruc_C_Sub = self.SoilLitterStruc_C_Sub_L[SC] + ifthenelse(self.LC_IC_bool != 0, self.SoilLitterStruc_C_Sub_L[IC], 0)
        else:
            self.SoilLitterMetab_C_Top = self.SoilLitterMetab_C_Top_L[SC]
            self.SoilLitterStruc_C_Top = self.SoilLitterStruc_C_Top_L[SC]
            self.SoilLitterMetab_C_Sub = self.SoilLitterMetab_C_Sub_L[SC]
            self.SoilLitterStruc_C_Sub = self.SoilLitterStruc_C_Sub_L[SC]
            
        self.C_Total_Top = max(0, self.SurfLitterMetab_C + self.SurfLitterStruc_C\
        + self.SoilLitterMetab_C_Top + self.SoilLitterStruc_C_Top\
        + self.Active_C_Top + self.Slow_C_Top + self.Passive_C_Top)  # [Mg/ha] # Initialisation is needed for erodep module
        # self.report(self.C_Total_Top, "ctt_ini") # anderes Format in txt
 
        self.C_Total_Sub = self.SoilLitterMetab_C_Sub + self.SoilLitterStruc_C_Sub\
        + self.Active_C_Sub + self.Slow_C_Sub + self.Passive_C_Sub  # [Mg/ha] # Initialisation is needed for erodep module
        # self.report(self.C_Total_Sub, "cts_ini")
 
 # Grassland initialisation - provisional
        self.GrasslandLUT = ("grassland.lut")   
# Messbarer oder ableitbarer Wert wäre für Response RootRatio wichtig
        self.Response_RootRatio_L[loopIndex] = lookupscalar(self.GrasslandLUT, 1, self.LandCoverList[loopIndex])  #
        self.Wreserves_L[loopIndex] = lookupscalar(self.GrasslandLUT, 2, self.LandCoverList[loopIndex])  # Mg/ha
        self.ReserveFraction_max_L[loopIndex] = lookupscalar(self.GrasslandLUT, 3, self.LandCoverList[loopIndex])     # max fraction of growth reserves, related to root mass Mg/Mg
        self.ReserveRemobMax_L[loopIndex] = lookupscalar(self.GrasslandLUT, 4, self.LandCoverList[loopIndex])   # Mg/ha/d
        self.DormancyCount_L[loopIndex] = lookupscalar(self.GrasslandLUT, 5, self.LandCoverList[loopIndex])  # days
        self.DormancyCountMax_L[loopIndex] = lookupscalar(self.GrasslandLUT, 6, self.LandCoverList[loopIndex])  # days
        self.ThetaCrit_Dorm_L[loopIndex] = lookupscalar(self.GrasslandLUT, 7, self.LandCoverList[loopIndex])  # mm
        self.StemTurnoverTime_L[loopIndex] = max(1, lookupscalar(self.GrasslandLUT, 8, self.LandCoverList[loopIndex]))  # days
        self.IsTree_L[loopIndex] = boolean(lookupscalar(self.GrasslandLUT, 9, self.LandCoverList[loopIndex]))
        self.Root_Sink_L[loopIndex] = 0
        self.Seed_Sink_L[loopIndex] = 0
        self.Leaf_Sink_L[loopIndex] = 0
        self.Stem_Sink_L[loopIndex] = 0
        for loopIndex in range(self.IC_rounds):
            self.DormancyFactor_L[loopIndex] = scalar(0)
            self.NPK_Const_L[loopIndex] = scalar(0)
            self.Response_RootRatio_L[loopIndex] = scalar(0)
            self.ReserveRemobMax_L[loopIndex] = scalar(0)
            self.Wreserves_L[loopIndex] = scalar(0)
            self.ReserveFraction_max_L[loopIndex] = scalar(0)
            self.SinkLimited_L[loopIndex] = scalar(0)

#===============================================================================
#         # initialise timeoutput: left side defines par for later, right side No1 any output name
#         # self.wlvICtss = TimeoutputTimeseries("wlvIC", self, self.my_to_string("TestPoints="), noHeader=False)
#         self.agbICtss = TimeoutputTimeseries("AGBIC", self, self.my_to_string("TestPoints="), noHeader=False)
#         self.agbSCtss = TimeoutputTimeseries("AGBSC", self, self.my_to_string("TestPoints="), noHeader=False)
#         self.firYSCTss = TimeoutputTimeseries("firYSC", self, self.my_to_string("TestPoints="), noHeader=False)
#         self.secYSCTss = TimeoutputTimeseries("secYSC", self, self.my_to_string("TestPoints="), noHeader=False)
#         self.firYICTss = TimeoutputTimeseries("firYIC", self, self.my_to_string("TestPoints="), noHeader=False)
#         self.secYICTss = TimeoutputTimeseries("secYIC", self, self.my_to_string("TestPoints="), noHeader=False)
#         self.foddICtss = TimeoutputTimeseries("fodIC", self, self.my_to_string("TestPoints="), noHeader=False)
#         self.hPlntSCtss = TimeoutputTimeseries("hPlntSC", self, self.my_to_string("TestPoints="), noHeader=False)
#         self.hPlntICtss = TimeoutputTimeseries("hPlntIC", self, self.my_to_string("TestPoints="), noHeader=False)
#         self.crwnRdSCtss = TimeoutputTimeseries("crwnRdSC", self, self.my_to_string("TestPoints="), noHeader=False)
#         self.crwnRdICtss = TimeoutputTimeseries("crwnRdIC", self, self.my_to_string("TestPoints="), noHeader=False)
#         self.wrtSCtss = TimeoutputTimeseries("wrtSC", self, self.my_to_string("TestPoints="), noHeader=False)
#         self.wrtICtss = TimeoutputTimeseries("wrtIC", self, self.my_to_string("TestPoints="), noHeader=False)
#         self.rDepSCtss = TimeoutputTimeseries("rDepSC", self, self.my_to_string("TestPoints="), noHeader=False)
#         self.rDepICtss = TimeoutputTimeseries("rDepIC", self, self.my_to_string("TestPoints="), noHeader=False)
#         self.rhVTSCtss = TimeoutputTimeseries("rhVTSC", self, self.my_to_string("TestPoints="), noHeader=False)
#         self.rhVTICtss = TimeoutputTimeseries("rhVTIC", self, self.my_to_string("TestPoints="), noHeader=False)
#         self.rhVSSCtss = TimeoutputTimeseries("rhVSSC", self, self.my_to_string("TestPoints="), noHeader=False)
#         self.rhVSICtss = TimeoutputTimeseries("rhVSIC", self, self.my_to_string("TestPoints="), noHeader=False)
#         self.pUpTSCtss = TimeoutputTimeseries("pUpTSC", self, self.my_to_string("TestPoints="), noHeader=False)
#         self.pUpTICtss = TimeoutputTimeseries("pUpTIC", self, self.my_to_string("TestPoints="), noHeader=False)
#         self.pUpSSCtss = TimeoutputTimeseries("pUpSSC", self, self.my_to_string("TestPoints="), noHeader=False)
#         self.pUpSICtss = TimeoutputTimeseries("pUpSIC", self, self.my_to_string("TestPoints="), noHeader=False)
# 
#         self.pSAvT1tss = TimeoutputTimeseries("pSAv1T", self, self.my_to_string("TestPoints="), noHeader=False)
#         self.pSAvT2tss = TimeoutputTimeseries("pSAv2T", self, self.my_to_string("TestPoints="), noHeader=False)
#         self.pSAvS1tss = TimeoutputTimeseries("pSAv1S", self, self.my_to_string("TestPoints="), noHeader=False)
#         self.pSAvS2tss = TimeoutputTimeseries("pSAvS2", self, self.my_to_string("TestPoints="), noHeader=False)
#         self.PplavTSCtss = TimeoutputTimeseries("PplavTSC", self, self.my_to_string("TestPoints="), noHeader=False)
#         self.PplavTICtss = TimeoutputTimeseries("PplavTIC", self, self.my_to_string("TestPoints="), noHeader=False)
#         self.PplavSSCtss = TimeoutputTimeseries("PplavSSC", self, self.my_to_string("TestPoints="), noHeader=False)
#         self.PplavSICtss = TimeoutputTimeseries("PplavSIC", self, self.my_to_string("TestPoints="), noHeader=False)
# 
#         self.pMintss = TimeoutputTimeseries("pMin", self, self.my_to_string("TestPoints="), noHeader=False)
#         # self.pMinImmTtss = TimeoutputTimeseries("pMinImmT", self, self.my_to_string("TestPoints="), noHeader=False)
#         # self.pLeaLIntss = TimeoutputTimeseries("pLeaLIn", self, self.my_to_string("TestPoints="), noHeader=False)
#         # self.rommtss = TimeoutputTimeseries("romm", self, self.my_to_string("TestPoints="), noHeader=False)
#         # self.call_back_function("printtest")
#===============================================================================
        
        print("INITIAL LANDCOVER MAP NAME " + self.LandCoverNameString)
        
        for module in self.modules:
            if callable(getattr(module, 'initial', None)):
                module.initial(self)

    def dynamic(self):

        self.call_back_function("dynamic Start Timestep: {}".format(self.currentTimeStep()))

        # invoke 'dynamic' method for each registered module
        for module in self.modules:
            if callable(getattr(module, 'dynamic', None)):
                module.dynamic(self)

        self.print_pause = True
        while self.pause and not self._cancel_this_run:
            if self.print_pause:
                self.call_back_function("Pause ...")
            self.print_pause = False
            time.sleep(5)

        if self._cancel_this_run:
            self.markAsRunning(False)
            return

        if self.currentTimeStep() == 1:
            self.startTime = time.time()
            self.elapsedTimeStepTime = deque()
            self.elapsedTime = 0
            # self.call_back_function("dynamic first LandCover MapName: {}".format(self.LandCoverNameString))
            print("dynamic start")

        self.startTimeTimeStep = time.time()
        # §§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§
        # §§§§§§ DAYS and YEARS §§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§
        # §§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§
        self.JulianDay = scalar(self.currentTimeStep()) % 365  # korrekt 28082012
        self.JulianDay = ifthenelse(self.JulianDay > 0, self.JulianDay, 365)  # korrekt 28082012
        JulianNonSpat = self.currentTimeStep() % 365
        if JulianNonSpat == 0:
            JulianNonSpat = 365
        # print("Julian day %d"      % JulianNonSpat)
        self.Year = (self.currentTimeStep() - 1) // 365 + 1  # korrekt 28082012

        # Time steps for LiVsim coupling (end of month)
        strt_year = 1999
        doy_time_delta = dt.timedelta(days=(self.currentTimeStep() % 365) - 1)
        curr_date = dt.date(strt_year, 1, 1) + doy_time_delta
        curr_month = curr_date.month
        curr_day = curr_date.day
        curr_year = curr_date.year
        # if dt.date.day == 2:
        if curr_day == 28:
            self.LivsimExchangeDay = True
        else:
            self.LivsimExchangeDay = False
        
        # §§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§
        # §§§§§§ BASIC SETTINGS FOR INTERCROPPING §§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§
        # §§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§
        # ---------------------------------------------------------------------------------------------------------------------------------------------------
        # ------ Read Intercrop-related data (from initial and dynamic, respectively): LC, fertiliser, and plant physiology ---------------------------------
        # ---------------------------------------------------------------------------------------------------------------------------------------------------
        

        if self.isMPMAS() or self.isChoice() or self.isLIVSIM() or self.isMLL():         
            if self.isMLL():
                # this line  should work... 
                # Right now there is a bug in MPMAS so I override it
                pass
                #self.LandCover = readmap('F:\Savanna friends\Modelling\Case studies\Savanna_CaseStudy_BanTat -Large_pixels\Baseline\maps\mpmas_LU0.map')
                # self.LandCover = readmap('C:\src\uh\Savanna_CaseStudy_BanTat_Large_pixels\Baseline\maps\mpmas_LU0.map')
                #self.setCouplingMapNameFromMPMAS(map_name='mpmas_LU')
                
            elif self.JulianDay == self.dataExchangeDay:
                # LCYear comes from Choice, MPMAS or LUCGenerator
                self.LandCover = nominal(self.generateCouplingMapNameFromChoice(map_name='LCYear'))

                # self.LandCover = self.getLandcoverMapForYear(self.Year - 1)
            else:
                pass
                # self.LandCover = ('1/LCYear00.00%d') % self.Year
                self.LandCover = ifthenelse(self.JulianDay == 1, self.getLandcoverMapForYear(self.Year - 1), self.LandCover)
        else:
            self.LandCover = ifthenelse(self.JulianDay == 1, self.getLandcoverMapForYear(self.Year - 1), self.LandCover)
# deleted call back CM 20190313
        # self.call_back_function("LandCover MapName: {}".format(self.LandCoverNameString))
        # self.LandCover = ifthenelse(self.JulianDay == 1, self.getLandcoverMapForYear(self.Year - 1), self.LandCover)
        # Generate map that contains second crop on intercropped pixels and sole crop on sole cropped pixels
        # Determines the index number(s) of the intercropped species
        # Nur ein Test
        self.Intercropped = lookupscalar(self.PlantationLUT, 4, self.LandCover)
        self.LC_Intercropped = ifthenelse(self.Intercropped == 0, 0, nominal(lookupscalar(self.PlantationLUT, 5, self.LandCover)))
        # Read intercropped second species from lut and export to list
        self.IC_YesNoList = np.genfromtxt(r'plantation.lut', dtype=int, skip_header=True, usecols=4)
        # Sum up second crop ID to determine, whether intercrop is practised at all (number of IC_loops depends on this)
        self.sum_IC_YesNoList = sum(self.IC_YesNoList)
        if self.sum_IC_YesNoList > 0:
            self.IntercropModuleOn = 1
        else:
            self.IntercropModuleOn = 0

        # Define number of loops: 1 x for Sole Cropping (SC), 2 x for Intercropping (IC)
        if self.IntercropModuleOn == 0:
            self.IC_rounds = 1
            if self.currentTimeStep() == 1:
                print("Intercrop in dynamic off")
        else:
            self.IC_rounds = 2
            if self.currentTimeStep() == 1:
                print("Intercrop in dynamic on")
        # Name convention for loop rounds:
        SC = 0
        IC = 1  #
        # Define land cover maps for both rounds. For sole-cropped areas the sole crops are used in the intercrop map.
        self.PastLandCover_L[SC] = self.LandCoverList[SC]
        self.LandCoverList[SC] = self.LandCover
        self.LandCoverList[IC] = ifthenelse(self.LC_Intercropped != 0, self.LC_Intercropped, self.LandCover)
        # self.report(self.LandCoverList[SC], "LClistSC")
        # Mark intercropped areas in a boolean map (switch) for later merging of variables from both IC rounds
        self.LC_IC_bool = ifthenelse(self.Intercropped != 0, boolean(1), 0)
        # self.report(self.LC_IC_bool, "lcicb")
        self.LC_IC = ifthenelse(self.Intercropped != 0, self.LC_Intercropped, 0)
        # self.report(self.LC_IC, "lcic")
        self.PastLandCover_L[IC] = self.LandCoverList[IC]
        self.LandCoverList[IC] = ifthenelse(self.Intercropped == 0, 0, self.LC_IC)
        # self.report(self.LandCoverList[IC], "LClistIC")

        # §§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§
        # §§§§§§ LUCIA WEATHER §§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§
        # §§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§

        self.DailyRain = timeinputscalar(self.Rainfall, self.AreaMap)  # [mm]
        self.daily_rain_np = pcr2numpy(self.DailyRain, -9999)
        self.daily_rain_nonspat = np.max(self.daily_rain_np)
        self.DailyRain_Cum = self.DailyRain_Cum + self.DailyRain  # [mm]

        self.GlobalRad = timeinputscalar(self.Radiation, self.AreaMap)  # [W/m^2]
        self.T = timeinputscalar(self.Temp, self.AreaMap) + 0.005 * (self.ElevationWeatherStation - self.DEM)  # [degrees C]
        self.ET0 = timeinputscalar(self.I_ET0, self.AreaMap)  # [mm]                # Measured daily self.ET0
        self.MiddleSubsoil = self.TopSDepth + (self.SubSDepth - self.TopSDepth) / 2.0  # [cm]

        # Check whether automatic soil temp calculation has been ticked in the GUI (weather tab)
        if self.soilTmpAutoFlag == True:
            if self.currentTimeStep() == 1:
                print("Automatic soil temp is on")
            #---------------- Hybrid model, Kang et al (2000) for soil temperature calculation ----------------------------
            self.SoilTTopold = ifthenelse(self.currentTimeStep() == 1, self.T, self.SoilTTop)
            # Dampening ratio at given soil depth, 0.005 = ksj, mean thermal diffusivity [cm^2*s], 31536000 s per year:
            self.DampRTop = exp(-self.TopSDepth / 2.0 * (self.PI / (0.005 * 31536000)) ** 0.5)
            # self.report(self.DampRTop, "dampt")

            self.SoilTTop = ifthenelse (self.currentTimeStep() == 1, self.T, ifthenelse(self.T > self.SoilTTopold, self.SoilTTopold + (self.T - self.SoilTTopold) * self.DampRTop * exp(-0.45 * (self.LAItotArea + (self.SurfLitterMetab_C + self.SurfLitterMetab_C))),
            self.SoilTTopold + (self.T - self.SoilTTopold) * self.DampRTop * exp(-0.45 * (self.SurfLitterStruc_C + self.SurfLitterMetab_C))))  # [°C], 0.45 = Extinction coefficient
            # self.report(self.SoilTTop, "soiltt")

            self.SoilTSubold = ifthenelse(self.currentTimeStep() == 1, self.T, self.SoilTSub)
            self.DampRSub = exp(-self.MiddleSubsoil * (self.PI / (0.005 * 31536000)) ** 0.5)
            self.SoilTSub = ifthenelse(self.MiddleSubsoil == 0, self.SoilTTop, ifthenelse(self.currentTimeStep() == 1, self.T, ifthenelse(self.T > self.SoilTSubold, self.SoilTSubold + (self.T - self.SoilTSubold) * self.DampRSub * exp(-0.45 * (self.LAItotArea + (self.SurfLitterMetab_C + self.SurfLitterMetab_C))),
            self.SoilTSubold + (self.T - self.SoilTSubold) * self.DampRSub * exp(-0.45 * (self.SurfLitterStruc_C + self.SurfLitterMetab_C)))))
            # self.report(self.SoilTSub, "soilts")
        else:
            if self.currentTimeStep() == 1:
                print("Soil temp is read from lut")
            self.SoilTTop = timeinputscalar(self.SoilTemp, self.AreaMap)
            self.SoilTSub = timeinputscalar(self.SoilTemp, self.AreaMap)

        self.N_atmo = 0.14 * sqrt(self.DailyRain) / 1000  # [Mg/ha/d]

        # ------ Meteorology  -----------------------------------------------
        self.declin = 0.409 * sin(2 * self.PI * self.JulianDay / 365. - 1.39)  # [rad] solar declination
        self.omega = scalar(acos(-tan(self.lat) * tan(self.declin)))  # [rad] self.omega  =     sunset hour angle
        self.DayLength = (24 / self.PI) * self.omega  # [h]
        self.SolarConstant = 1370 * (1 + 0.033 * cos(2 * self.PI * self.JulianDay / 365))  # [W m^ - 2]
        self.sinld = sin(self.lat) * sin(self.declin)  # []
        self.cosld = cos(self.lat) * cos(self.declin)  # []
        self.AOB = ifthenelse(self.cosld == 0, 0, self.sinld / self.cosld)  # []
        self.dsinbeta = 3600 * (self.DayLength * self.sinld + 24 * self.cosld * sqrt(1 - self.AOB ** 2) / self.PI)  # [s]
        self.dsinbeta_corr = 3600 * (self.DayLength * (self.sinld + 0.4 * (self.sinld ** 2 + self.cosld ** 2 * 0.5)) +  # [s]
        12 * self.cosld * (2 + 3 * 0.4 * self.sinld) * sqrt(1 - self.AOB ** 2) / self.PI)
        self.ExtraterrRad = self.SolarConstant * self.dsinbeta  # [J m^ - 2 d^ - 1] Daily extra - terrestrial radiation (Angot)
        self.AtmosTransmission = ifthenelse(self.ExtraterrRad == 0, 0, self.GlobalRad * 86400 / self.ExtraterrRad)  # self.GlobalRad in []
        self.DiffFrac = ifthenelse(self.AtmosTransmission > 0.75, 0.23,  # [] Fraction of diffuse irradiation in global radiation
        ifthenelse(pcrand(self.AtmosTransmission <= 0.75, self.AtmosTransmission > 0.35), 1.33 - 1.46 * self.AtmosTransmission,
        ifthenelse(pcrand(self.AtmosTransmission <= 0.35, self.AtmosTransmission > 0.07), 1 - 2.3 * (self.AtmosTransmission - 0.07) ** 2, 1)))  # []
        self.DiffPerpend = self.DiffFrac * self.AtmosTransmission * 0.5 * self.SolarConstant  # [W m^ - 2] WOFOST: DiffPP. Diffuse irradiation perpendicular to direction of light

        # ------ Gaussian integration over different day times (sun angles)
        self.Hour1 = 12 + 0.5 * self.DayLength * 0.1127017
        self.Hour2 = 12 + 0.5 * self.DayLength * 0.5
        self.Hour3 = 12 + 0.5 * self.DayLength * 0.8872983

        self.sinbeta1 = max(0, self.sinld + self.cosld * cos(2 * self.PI * (self.Hour1 + 12) / 24.))  # [] sine of solar elevation during certain daytime
        self.sinbeta2 = max(0, self.sinld + self.cosld * cos(2 * self.PI * (self.Hour2 + 12) / 24.))
        self.sinbeta3 = max(0, self.sinld + self.cosld * cos(2 * self.PI * (self.Hour3 + 12) / 24.))
        self.PAR1 = ifthenelse(self.dsinbeta_corr == 0, 0, 0.5 * self.GlobalRad * 86400 * self.sinbeta1 * (1 + 0.4 * self.sinbeta1) / self.dsinbeta_corr)  # [W m^ - 2]
        self.PAR2 = ifthenelse(self.dsinbeta_corr == 0, 0, 0.5 * self.GlobalRad * 86400 * self.sinbeta2 * (1 + 0.4 * self.sinbeta2) / self.dsinbeta_corr)
        self.PAR3 = ifthenelse(self.dsinbeta_corr == 0, 0, 0.5 * self.GlobalRad * 86400 * self.sinbeta3 * (1 + 0.4 * self.sinbeta3) / self.dsinbeta_corr)

        # ------ Splitting into diffuse and direct for later canopy differentiation
        # ------ Diffuse sky light, with incidence under various angles
        # PARdirect and PARdiffuse can be further reduced by a higher canopy (intercropping section) - no double-accounting
        self.PARdiffuse1 = min(self.PAR1, self.sinbeta1 * self.DiffPerpend)  # [W m^ - 2] Empirical function
        self.PARdiffuse2 = min(self.PAR2, self.sinbeta2 * self.DiffPerpend)
        self.PARdiffuse3 = min(self.PAR3, self.sinbeta3 * self.DiffPerpend)
        self.PARdiffuse = self.PARdiffuse1 * 0.2777778 + self.PARdiffuse2 * 0.4444444 + self.PARdiffuse3 * 0.2777778  # [W m^ - 2]
        # self.report(self.PARdiffuse, "pardiff")
        # ------ Direct sunlight, with an angle of incidence equal to the solar declination
        self.PARdirect1 = self.PAR1 - self.PARdiffuse1  # [W m^ - 2]
        self.PARdirect2 = self.PAR2 - self.PARdiffuse2
        self.PARdirect3 = self.PAR3 - self.PARdiffuse3
        self.PARdirect = self.PARdirect1 * 0.2777778 + self.PARdirect2 * 0.4444444 + self.PARdirect3 * 0.2777778  # [W m^ - 2]

        # §§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§
        # §§§§§§ LUCIA SOIL §§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§
        # §§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§
        # ---------------------------------------------------------------------
        # ------ Pore update w/ BDBDRefVeg    -----------------------------------
        # ---------------------------------------------------------------------
        # For intercropped areas, root volume of both species influences bulk density. With belowground-IC module this can be weighted by self.Wrt individually per species.
        self.BDTop_prev = self.BDTop
        # self.BDTop = ifthenelse(self.TopSDepth > 0, min(1.8, max(0.8, (self.BDTop + self.dWrtTop_L[loopIndex]/10000)/(1. + abs(self.dRootVol_Top/10000))
        #  - (1.8 - self.BDTop) * (1 - exp(0.0001))            # term per se is negative
        #  - ifthenelse(pcror(pcror(self.JulianDay == self.PloughDay1, self.PloughDay2 == 1), self.JulianDay == self.PloughDay3), 0.05 * abs(0.8 - self.BDTop), 0))), 0)
        # self.BDTop = min(2.1, max(0.8, ifthenelse(self.TopSDepth > 0, (self.BDTop + self.dWrtTop_L[loopIndex]/10000)/(1. + abs(self.dRootVol_Top/10000))
        # - (2.1 - self.BDTop) * (1 - exp(0.0001))           # term per se is negative
        # - ifthenelse(pcror(self.JulianDay == self.PloughDay1, self.PloughDay2 == 1), 0.05 * abs(0.8 - self.BDTop), 0), 0)))
        if self.IntercropModuleOn == 1:
            # Einfacher: self.PloughDay1 = ifthenelse(self.LC_IC_bool != 0, ifthenelse(pcror(self.PloughDay1_L[SC] == self.JulianDay, self.PloughDay1_L[IC] == self.JulianDay), boolean(1), 0), ifthenelse(self.PloughDay1_L[SC] == self.JulianDay, boolean(1), 0))
            self.PloughDay1 = boolean(min(1, ifthenelse(self.PloughDay1_L[SC] == self.JulianDay, scalar(1), 0)
            + ifthenelse(self.LC_IC_bool != 0, ifthenelse(self.PloughDay1_L[IC] == self.JulianDay, scalar(1), 0), 0)))

            self.PloughDay2 = boolean(min(1, ifthenelse(self.PloughDay2_L[SC] == self.JulianDay, scalar(1), 0)
            + ifthenelse(self.LC_IC_bool != 0, ifthenelse(self.PloughDay2_L[IC] == self.JulianDay, scalar(1), 0), 0)))

            self.dWDrtTop = self.dWDrtTop_L[SC] + ifthenelse(self.LC_IC_bool != 0, self.dWDrtTop_L[IC], 0)
            self.dWDrtSub = self.dWDrtSub_L[SC] + ifthenelse(self.LC_IC_bool != 0, self.dWDrtSub_L[IC], 0)

            # This replaces self.rootSysDeeper, because BD should be influenced by root volume rather than depth
            self.rootSysVolTopHa = self.rootSysVolTopHa_L[SC] + ifthenelse(self.LC_IC_bool != 0, self.rootSysVolTopHa_L[IC], 0)
            self.rootSysVolSubHa = self.rootSysVolSubHa_L[SC] + ifthenelse(self.LC_IC_bool != 0, self.rootSysVolSubHa_L[IC], 0)
        else:
            self.PloughDay1 = ifthenelse(self.PloughDay1_L[SC] == self.JulianDay, boolean(1), 0)
            self.PloughDay2 = ifthenelse(self.PloughDay2_L[SC] == self.JulianDay, boolean(1), 0)
            self.dWDrtTop = self.dWDrtTop_L[SC]
            self.dWDrtSub = self.dWDrtSub_L[SC]
            self.rootSysVolTopHa = self.rootSysVolTopHa_L[SC]
            self.rootSysVolSubHa = self.rootSysVolSubHa_L[SC]
        # Orig: self.BDTop = ifthenelse(self.TopSDepth <= 0, self.BDSub, min(2.0, max(0.7,
        # self.BDTop - self.dWDrtTop * self.k_SoilLitterMetabTop * 0.01 * min(self.TopSDepth, self.rootSysDeeper_IC) / (self.TopSDepth)
        # - ifthenelse(pcror(self.JulianDay == self.PloughDay1, self.PloughDay2 == 1), 0.05 * abs(0.8 - self.BDTop), 0))))
        # self.BDTop = ifthenelse(self.TopSDepth <= 0, self.BDSub, min(2.0, max(0.7,
# Nach Pflügen und mit der Zeit sollte wieder Verdichtung erfolgen
        self.BDTop = ifthenelse(self.TopSDepth <= 0, self.BDSub, min(2.0, max(0.7,
        self.BDTop - self.dWDrtTop * self.k_SoilLitterMetabTop * self.rootSysVolTopHa / (self.TopSDepth * 100)
        - ifthenelse(pcror(self.PloughDay1 == 1, self.PloughDay2 == 1), 0.05 * abs(0.8 - self.BDTop), 0))))
        # self.report(self.BDTop, "bdtop")

        self.TPVTop = ifthenelse(pcror(self.TopSDepth <= 0, self.BDTop <= 0), 0, self.TPVTop * (self.BDTop_prev / self.BDTop) * (self.TopSDepthOnceEroded / self.TopSDepth))  # [mm]
        # self.report(self.TPVTop, "tpvtop")
        self.FCTop = ifthenelse(pcror(self.TopSDepth <= 0, self.BDTop <= 0), 0, self.FCTop * (self.BDTop_prev / self.BDTop) * (self.TopSDepthOnceEroded / self.TopSDepth))  # [mm]
        self.PWPTop = ifthenelse(pcror(self.TopSDepth <= 0, self.BDTop <= 0), 0, self.PWPTop * (self.BDTop_prev / self.BDTop) * (self.TopSDepthOnceEroded / self.TopSDepth))  # [mm]
        self.BDSub_prev = self.BDSub
        self.BDSub = min(2.0, max(0.7, self.BDSub - self.dWDrtSub * self.k_SoilLitterMetabSub * self.rootSysVolSubHa / (self.SubSDepth * 100)))
        # self.report(self.BDSub, "bdsub")
        # self.BDSub = min(2.1, max(0.8, (self.BDSub + self.dWrtSub_L[loopIndex]/10000)/(1. + abs(self.dRootVol_Sub/10000))- (2.1 - self.BDSub) * (1 - exp(0.0001))))
        self.TPVSub = ifthenelse(self.BDSub > 0, self.TPVSub * self.BDSub_prev / self.BDSub, 0)  # [mm]
        # self.report(self.TPVSub, "tpvsub")
        self.FCSub = ifthenelse(self.BDSub > 0, self.FCSub * self.BDSub_prev / self.BDSub, 0)  # [mm]
        # self.report(self.FCSub, "fcsub")
        self.PWPSub = ifthenelse(pcrand(self.BDSub > 0, self.SubSDepth > 0), self.PWPSub * (self.BDSub_prev / self.BDSub) * (self.SubSDepthEroded / self.SubSDepth), 0)  # [mm]
        # self.report(self.PWPSub, "pwpsub")
        # ------ Sum up for entire profile depth  ---------------------------------
        self.TPVProfile = self.TPVTop + self.TPVSub  # [mm]              # Water holding capacity of the profile at saturation
        self.FCProfile = self.FCTop + self.FCSub  # [mm]           # Field capacity over whole profile
        self.PWPProfile = self.PWPTop + self.PWPSub  # [mm]              # PWP over the whole profile
        # ------ Soil mass needed for concentrations of sediment contents  --------------------------------
        self.TopSoilMass = self.TopSDepth * self.BDTop * 100  # [cm] * [Mg/m3]    =  [Mg/ha] factors 0.01 cm    --> m 10000 m2    --> ha
        # self.report(self.TopSoilMass, "masstop")
        self.SubSoilMass = self.SubSDepth * self.BDSub * 100  # [cm] * [Mg/m3]    =  [Mg/ha] factors 0.01 cm    --> m 10000 m2    --> ha
        # self.report(self.SubSoilMass, "masssub")

        # ---------------------------------------------------------------------
        # ------ Soil cover, Albedo, Intercepted Evaporation  ----------------------
        # ---------------------------------------------------------------------
        # For interception LAI of both intercropped species must be considered: Loop and afterwards sum up LAI and cover of both rounds
        # for loopIndex in range(self.IC_rounds):
            # Für beide loop-Durchgänge getestet und für CoverOut. Alles OK
            # # # self.Cover_L[loopIndex] = ifthenelse(self.Annual_L[loopIndex] == 1, (1 - exp(-0.7 * self.LAItot_L[loopIndex])) * self.canopyCover_L[loopIndex], (1 - exp(-0.4 * self.LAItot_L[loopIndex])) * self.canopyCover_L[loopIndex])     # GC
            # self.Cover = ifthenelse(self.Annual_L[loopIndex] == 1, 1 - exp( - 0.7 * self.LAItot), 1 - exp( - 0.4 * self.LAItot))                                 # [] share of 1
        if self.IntercropModuleOn == 1:
            self.LAItot4StorEvap = self.LAItot_L[SC] + ifthenelse(self.LC_IC_bool != 0, self.LAItot_L[IC], 0)
            # # # self.Cover = min(1, self.Cover_L[SC] + ifthenelse(self.LC_IC_bool != 0, self.Cover_L[IC], 0))
        else:
            self.LAItot4StorEvap = self.LAItot_L[SC]
            # # # self.Cover = self.Cover_L[SC]
            # self.report(self.LAItot4StorEvap, "lai2stor")
            # self.report(self.Cover, "cover")
        self.potStorage = self.LAItot4StorEvap * self.canopyCover * 0.8
        # self.potStorage = self.LAItot4StorEvap * self.Cover * 0.8
        # self.report(self.potStorage, "potstore")
        self.InterceptEvap = ifthenelse(self.potStorage == 0, 0, min(self.DailyRain, max(self.potStorage * (1 - exp(-0.7 * self.DailyRain / self.potStorage)), 0)))  # [mm] Evaporation of intercepted water hoeher bei viel ( = langanhaltendem) Regen, weil Wasser an einem Tag mehrfach verdunsten kann)
        # self.report(self.InterceptEvap, "intevap")
        self.EffRain = self.DailyRain - self.InterceptEvap
        # self.report(self.EffRain, "EffRain")

        # ---------------------------------------------------------------------
        # ------ self.Infiltration, Deep self.Infiltration    -----------------------------
        # ---------------------------------------------------------------------
        self.K_thetaTop = ifthenelse(pcror(self.TPVTop == 0, self.lambdaTop == 0), 0, max(self.SurfaceStorage, min(self.KsatTop, self.KsatTop * ((self.TopWat / self.TPVTop) ** (3 + 2. / self.lambdaTop)))))  # [mm/d]
        self.K_thetaSub = ifthenelse(pcror(self.TPVSub == 0, self.lambdaSub == 0), 0, min(self.KsatSub, self.KsatSub * ((self.SubWat / self.TPVSub) ** (3 + 2. / self.lambdaSub))))  # [mm/d]
        # self.report(self.K_thetaTop, "KthetT")
        # self.report(self.K_thetaSub, "KthetS")
        # self.SatDeficit = max(0.00001, ifthenelse(self.TopSDepth > 0, self.NetCapillTop * (self.TPVTop - self.TopWat), self.NetCapillSub * (self.TPVSub - self.SubWat)))    # [mm]
        # new version using scaled SatDef as in KINEROS2:

        self.SatDeficit = ifthenelse(pcror(self.TPVTop == 0, self.TPVSub == 0), 0, max(0.00001, ifthenelse(self.TopSDepth > 0, self.NetCapillTop * (self.TPVTop - self.TopWat) / self.TPVTop, self.NetCapillSub * (self.TPVSub - self.SubWat) / self.TPVSub)))  # [mm]
        # self.report(self.SatDeficit, "satdef")
        self.InfCumPrev = ifthenelse(self.TopSDepth > 0, self.TopWat, self.SubWat)
        # Previously: self.Infiltrability_K_two = ifthenelse(pcror(self.SatDeficit == 0, exp(self.alpha_infilt * self.InfCumPrev / self.SatDeficit) == 1), scalar(0),                      # [mm]
        # However, second term in pcror is not deteceted correctly, and self.infCumPrev == 0 is the only case the exponent becomes 1 and the denominator becomes 0
        # Cases: SatDef == 0 --> no infiltrability; InfCumPrev == 0 -->     min(K_thetaTop, k_thetaSub) (needed to avoid div 0)...

# Max und Min nochmal durchrechnen bis Infiltrability, dazu braucht man aber den range von SatDef
        self.Inf_denominator = max(0.01, min(25, ifthenelse(self.SatDeficit == 0, 0, exp(self.alpha_infilt * self.InfCumPrev / self.SatDeficit) - 1)))  # sollte wohl max bei 0.6 liegen
        # self.report(self.Inf_denominator, "infDen")
# Limitierung auf maximal 3 wieder rausgenommen - test (zuvor im 1. Jahr max 86b mm, bei min(15) waren es ca 104 mm maximal)
        self.Inf_factor = max(0, ifthenelse(self.Inf_denominator == 0, 0, 1 + self.alpha_infilt / self.Inf_denominator))  # Sollte max bei 3 liegen, dann wird Inf nicht > Ksat??!
        # self.report(self.Inf_factor, "infFac")
        # Ksat laut https://www.nrcs.usda.gov/wps/portal/nrcs/detail/soils/survey/office/ssr10/tr/?cid=nrcs144p2_074846: For sands 42.34-141.14µm/s = 3629 - 12194 mm/d
# Sollte das nicht min(min(self.K_thetaTop, self.K_thetaSub) heissen? Oder das Minimum + ggf available pore space top?
        self.Infiltrability_K_two = min(max(self.K_thetaTop, self.K_thetaSub),  # [mm]
        ifthenelse(self.TopSDepth > 0, self.KsatTop / 24., self.KsatSub / 24.) * self.RainDuration * ifthenelse(self.InfCumPrev == 0, 1, self.Inf_factor))
        # self.report(self.Infiltrability_K_two, "infktwo")

        self.Infiltration = max(0, min(self.DailyRain - self.InterceptEvap,  # [mm]
        ifthenelse(self.TopSDepth > 0, self.TPVTop - self.TopWat, self.TPVSub - self.SubWat),
        self.Infiltrability_K_two))
        # self.report(self.Infiltration, "Infiltr")

        self.Infiltration_K_twoTot = maptotal(self.Infiltration) / 1000 * self.pixelsize  # [cbm]
        self.Infiltration_Cum = self.Infiltration_Cum + self.Infiltration
        self.SurfaceStorage = max(0, (min(self.DailyRain - self.InterceptEvap - self.Infiltration, self.PondMax)))  # [mm]
        # self.report(self.SurfaceStorage, "SurSto")
        # ---------------------------------------------------------------------
        # ------ Deep infiltration    -------------------------------------------
        # ---------------------------------------------------------------------
        self.DeepInfiltration = ifthenelse(pcror(self.SatDeficit == 0, self.InfCumPrev == 0), 0, max(0, min(self.TPVSub - self.SubWat,  # [mm]
        self.KsatSub / 24. * self.RainDuration, self.TopWat - self.TPVTop + self.KsatTop * self.Inf_factor,
        self.DailyRain - self.InterceptEvap - self.Infiltration)))
        # self.report(self.DeepInfiltration, "DeepInf")
        self.DeepInfiltration_Cum = self.DeepInfiltration_Cum + self.DeepInfiltration

        # report checkinf = self.DailyRain - self.Infiltration - self.DeepInfiltration

        # ---------------------------------------------------------------------
        # ------ Surface flow  ------------------------------------------------
        # ---------------------------------------------------------------------
        self.Hortonian = max(0, self.EffRain - self.Infiltration - self.DeepInfiltration - self.SurfaceStorage)  # [mm]
        self.Hortonian_Cum = self.Hortonian_Cum + self.Hortonian
        # self.report(self.Hortonian, "Hort")
        # ---------------------------------------------------------------------
        # ------ Soil Evaporation  --------------------------------------------
        # ---------------------------------------------------------------------
        self.kR = ifthenelse(pcrand(self.TopSDepth > 0, self.FCTop > 0), ifthenelse(self.TopWat >= 0.9 * self.FCTop, 1, self.TopWat / self.FCTop),
        ifthenelse(self.SubWat >= 0.9 * self.FCSub, 1, self.SubWat / self.FCSub))  # [] reduction factor for low water contents
        # self.report(self.kR, "kR")
        self.BareSoilEvap = min(1.2 * self.ET0 * self.kR, self.TopWat - self.PWPTop)  # [mm] Evaporation from bare soil.
        self.ShadedSoilEvap = self.BareSoilEvap * exp(-self.k_global * self.LAItot4StorEvap)  # [mm] Evaporation from shaded soil
        # self.report(self.ShadedSoilEvap, "shadevap")
        self.EvapSoil = min(self.TopWat, (1 - self.canopyCover) * self.BareSoilEvap + self.canopyCover * self.ShadedSoilEvap)  # [mm]
        # self.report(self.EvapSoil, "evapsoil")
        self.EvapSoilTot = maptotal(self.EvapSoil) * self.pixelsize / 1000  # [cbm]
        self.EvapSoil_Cum = self.EvapSoil_Cum + self.EvapSoil
        # self.report(self.EvapSoil_Cum, "EvapSC")
        # ---------------------------------------------------------------------
        # ------ Potential and actual transpiration     --------------------------
        # ---------------------------------------------------------------------
        for loopIndex in range(self.IC_rounds):
            # Optional: Weighted average of kC for both species, based on leaf weight
            # self.kC = (self.kC_L[SC] * self.Wlv_L[SC] / (self.Wlv_L[SC] + self.Wlv_L[IC]) + self.kC_L[IC] * self.Wlv_L[IC] /    (self.Wlv_L[SC] + self.Wlv_L[IC])) / 2.
            self.ETc_L[loopIndex] = self.ET0 * self.kC_L[loopIndex]  # [mm]
            self.TranspPot_L[loopIndex] = max(0, self.ETc_L[loopIndex] * (1 - exp(-self.k_global * self.LAItot_L[loopIndex])) * self.canopyCover_L[loopIndex])  # [mm]
            # self.report(self.TranspPot_L[loopIndex], "transpot")
            self.DeplFract_L[loopIndex] = max(0, min(0.99, 1. / (0.76 + 0.15 * self.ET0) - 0.1 * (5 - self.CropDrought_L[loopIndex])))  # []
            self.DeplFract_L[loopIndex] = max(0, min(0.99, ifthenelse(self.CropDrought_L[loopIndex] < 3, self.DeplFract_L[loopIndex] + (self.ET0 - 0.6) / (self.CropDrought_L[loopIndex] * (self.CropDrought_L[loopIndex] + 3.)), self.DeplFract_L[loopIndex])))  # [] update
            self.ThetaCritTop_L[loopIndex] = ifthenelse(self.TopSDepth > 0, (1 - self.DeplFract_L[loopIndex]) * (self.FCTop - self.PWPTop) + self.PWPTop,
            (1 - self.DeplFract_L[loopIndex]) * (self.FCSub - self.PWPSub) + self.PWPSub)  # [mm]
            self.ThetaCritSub_L[loopIndex] = (1 - self.DeplFract_L[loopIndex]) * (self.FCSub - self.PWPSub) + self.PWPSub  # [mm]

            # Previous algorithm was driven only by theta rooting depth
            # self.PlantAvWat_L[loopIndex] = (ifthenelse(self.TopSDepth == 0, 0,
            # max(0, self.TopWat - self.ThetaCritTop_L[loopIndex]) * min(self.rootSysDepth_L[loopIndex], self.TopSDepth) / self.TopSDepth)
            # + ifthenelse(pcrand(self.rootSysDepth_L[loopIndex] > self.TopSDepth, self.SubSDepth != 0),
            # max(0, self.SubWat - self.ThetaCritSub_L[loopIndex]) * (self.rootSysDepth_L[loopIndex] - self.TopSDepth) / self.SubSDepth, 0)) * self.canopyCover_L[loopIndex]

            # This equation includes rhizosphere and competition, see below
            # self.PlantAvWatTop_L[loopIndex] = max(0, self.TopWat - self.ThetaCritTop_L[loopIndex]) * (self.rhizosphereVolTop_L[loopIndex] + self. rhizoShareInOverlapTop_L[loopIndex] * self.overlapVolumeTop) / self.TopSDepth * 10000
            # self.PlantAvWatSub_L[loopIndex] = max(0, self.SubWat - self.ThetaCritSub_L[loopIndex]) * (self.rhizosphereVolSub_L[loopIndex] + self. rhizoShareInOverlapSub_L[loopIndex] * self.overlapVolumeSub) / self.SubSDepth * 10000
            # self.PlantAvWatProfile_L[loopIndex] = self.PlantAvWatTop_L[loopIndex] + self.PlantAvWatSub_L[loopIndex]
            # self.report(self.PlantAvWat_L[loopIndex], "PlAvWat")
            # PlavWat_asc = pcr2numpy(self.PlantAvWat_L[loopIndex], 1e31)
            # "plav_as%d.map"=PlavWat_asc    %self.currentTimeStep()

            self.TranspRedDrought_L[loopIndex] = ifthenelse(self.ThetaCritTop_L[loopIndex] == self.PWPTop, 0, max(0.001, min(1, (self.TopWat - self.PWPTop) / (self.ThetaCritTop_L[loopIndex] - self.PWPTop) + 
            ifthenelse(pcror(self.rootSysDepth_L[loopIndex] <= self.TopSDepth, self.ThetaCritSub_L[loopIndex] == self.PWPSub), 0, (self.SubWat - self.PWPSub) / (self.ThetaCritSub_L[loopIndex] - self.PWPSub)))))
            self.TranspRedStagnic = ifthenelse(self.TPVProfile == self.FCProfile, 0, max(0, min(1, (self.TPVProfile - self.TopWat - self.SubWat) / (self.TPVProfile - self.FCProfile))))  # []
            self.TranspAct_L[loopIndex] = min(self.PlantAvWatProfile_L[loopIndex], min(self.TranspRedDrought_L[loopIndex], self.TranspRedStagnic) * self.TranspPot_L[loopIndex])  # [mm/d]
        # The following equation for overall TranspAct has been replaced by horizon-specific plant water uptake (self.uptakeWaterTop and Sub)
        # self.TranspAct4ET = ifthenelse(self.LC_IC_bool, self.TranspAct_L[SC] + self.TranspAct_L[IC], self.TranspAct_L[SC])
        # TranspActTot = maptotal(self.TranspAct) * self.pixelsize / 1000  # [cbm]
        # self.TrActT.sample(scalar(TranspActTot))
        # self.TranspAct_Cum = self.TranspAct_Cum + self.TranspAct
        # Original: self.EvapTransp = max(0, min(self.FCProfile - self.PWPProfile, self.EvapSoil + self.TranspAct4ET + self.InterceptEvap))     # [mm/d]                   # Evapotranspiration
        self.EvapTransp = max(0, min(self.FCProfile - self.PWPProfile, self.EvapSoil + self.uptakeWaterTop + self.uptakeWaterSub + self.InterceptEvap))  # [mm/d]                   # Evapotranspiration
        # self.report(self.EvapTransp, "evaptran")
        self.EvapTranspTot = maptotal(self.EvapTransp) * self.pixelsize / 1000  # [cbm]
        self.EvapTransp_Cum = self.EvapTransp_Cum + self.EvapTransp
        # self.report(self.EvapTransp_Cum, "ETC")

        # ---------------------------------------------------------------------
        # ------ Preliminary Topsoil Water Stocks  ----------------------------
        # ---------------------------------------------------------------------
        # Orirginal: self.TopWatPrel = ifthenelse(self.TopSDepth <= 0, 0, max(0, min(self.TPVTop, self.TopWat * (self.TopSDepthOnceEroded / self.TopSDepth) + self.Infiltration + self.Capillary - self.EvapSoil - self.TranspAct4ET)))     # [mm]
        self.TopWatPrel = ifthenelse(self.TopSDepth <= 0, 0, max(0, min(self.TPVTop, self.TopWat * (self.TopSDepthOnceEroded / self.TopSDepth) + self.Infiltration + self.Capillary - self.EvapSoil - self.uptakeWaterTop)))  # [mm]
        # self.report(self.TopWatPrel, "TopWPr")
        # ---------------------------------------------------------------------
        # ------ self.Percolation into Subsoil    ------------------------------------
        # ---------------------------------------------------------------------
        self.PercoLat = min(max(0, self.TopWatPrel - self.FCTop), self.KsatTop, self.KsatSub, max(0, self.TPVSub - self.SubWat))  # [mm/d]
        # self.report(self.PercoLat, "perclat")
        self.Percolation = ifthenelse((self.K_thetaTop + self.K_thetaSub) == 0, 0, min(max(0, self.TPVSub - self.SubWat),  # [mm]
        self.PercoLat * (self.K_thetaSub / (self.K_thetaTop + self.K_thetaSub)) * (1 - self.SlopeDegrees / 90.), self.K_thetaSub))
        # self.report(self.Percolation, "perco")
        self.Percolation_Cum = self.Percolation_Cum + self.Percolation
        # ---------------------------------------------------------------------
        # ------ Lateral Flow  ------------------------------------------------
        # ---------------------------------------------------------------------
        self.PixelLateral = min(self.K_thetaTop, self.PercoLat - self.Percolation)  # [mm]
        # self.report(self.PixelLateral, "pixlat")
        self.LatFlow = max(0, cover(self.PixelLateral, areaaverage(self.PixelLateral, self.AreaMap)))  # [mm]
        # self.report(self.LatFlow, "LatFlow")
        lat_thresh_top = self.FCTop - self.TopWat
        lat_thresh_top_cov = max(0, cover(lat_thresh_top, areaaverage(lat_thresh_top, self.AreaMap)))
        self.LandscapeLateral = accuthresholdflux(self.LDD, self.LatFlow, lat_thresh_top_cov) * 0.001 * self.pixelsize / 86400.  # [m^3/s]
        # Orig: self.LandscapeLateral = accuthresholdflux(self.LDD, self.LatFlow, max(0, self.FCTop - self.TopWat)) * 0.001 * self.pixelsize / 86400.  # [m^3/s]
        self.LandscapeLateral_Cum = self.LandscapeLateral_Cum + self.LandscapeLateral
        # self.report(self.LandscapeLateral_Cum, "LLatC")
        self.LateralOutflow = accuthresholdflux(self.LDD, self.LatFlow, lat_thresh_top_cov)  # [mm]
        # Orig: self.LateralOutflow = accuthresholdflux(self.LDD, self.LatFlow, max(0, self.FCTop - self.TopWat))  # [mm]
        # self.report(self.LateralOutflow, "latout")
        self.LateralInflow = ifthenelse(self.LDD_Endpoints == 1, 0, accuthresholdstate(self.LDD, self.LatFlow, lat_thresh_top_cov))  # [mm]
        # Orig: self.LateralInflow = ifthenelse(self.LDD_Endpoints == 1, 0, accuthresholdstate(self.LDD, self.LatFlow, max(0, self.FCTop - self.TopWat)))  # [mm]
        # self.report(self.LateralInflow, "LatIn")
        # ---------------------------------------------------------------------
        # ------ Topsoil Water Stocks  ----------------------------------------
        # ---------------------------------------------------------------------
        self.TopWat = max(self.PWPTop, min(self.TPVTop, self.TopWatPrel + self.LateralInflow - self.Percolation - self.PixelLateral))  #                        # [mm]
        # ---------------------------------------------------------------------
        # ------ Leaching from topsoil    ---------------------------------------
        # ---------------------------------------------------------------------
        self.N_SoluteCon_Leach_Top = ifthenelse(self.Adsorption_Coeff_N_Top * self.TopSDepth * self.BDTop * 10 == self.TopWat, 0, (self.N_Soil_Av_Top / (self.Adsorption_Coeff_N_Top * self.TopSDepth * self.BDTop * 10 + self.TopWat)))  # [Mg/ha]/[mm] Solute N conc. in leachate
        # self.report(self.N_SoluteCon_Leach_Top, "nSolCnT")
        self.N_LeachTopSub = (self.DeepInfiltration * self.N_SoluteCon_Leach_Top) + (self.Percolation * self.N_SoluteCon_Leach_Top)  # [Mg/ha]
        # self.report(self.N_LeachTopSub, "nLchTS")
        self.N_LeachTopSub_Cum = self.N_LeachTopSub_Cum + self.N_LeachTopSub
        # self.report(self.N_LeachTopSub_Cum, "NLTopSC")
        self.PixelN_LeachLatOutTop = ifthenelse(self.TopSDepth == 0, 0, self.LateralOutflow * self.N_SoluteCon_Leach_Top)  # [Mg/ha]

        self.N_LeachLatOutTopPot = max(0, cover(self.PixelN_LeachLatOutTop, areaaverage(self.PixelN_LeachLatOutTop, self.AreaMap)))  # [mm]
        self.N_LeachLatOutTop = accuthresholdflux(self.LDD, self.N_LeachLatOutTopPot, lat_thresh_top_cov)  # [mm]
        self.N_LeachLatInTop = accuthresholdstate(self.LDD, self.N_LeachLatOutTopPot, lat_thresh_top_cov)  # [mm]
        
        self.N_LeachLatOutTop_Cum = self.N_LeachLatOutTop_Cum + self.N_LeachLatOutTop
        # self.report(self.N_LeachLatOutTop_Cum, "NLLtOTC")
        self.N_LeachLatInTop_Cum = self.N_LeachLatInTop_Cum + self.N_LeachLatInTop
        # self.report(self.N_LeachLatInTop_Cum, "NLLInTC")
        self.P_LeachTopSub = ifthenelse(pcror(self.TopSDepth == 0, self.P_Soil_Av_Top <= self.P_min_Top), 0, 0.00001 * self.Percolation * self.P_conc_in_leachate)  # [Mg/ha] 0.00001 converts mg/L * L/m^2, i.e. mg/m^2, into Mg/ha
        # self.report(self.P_LeachTopSub, "PLTopSC")
        self.P_LeachTopSub_Cum = self.P_LeachTopSub_Cum + self.P_LeachTopSub
        self.P_LeachLatIn = ifthenelse(self.TopSDepth == 0, 0, 0.00001 * self.LateralInflow * self.P_conc_in_leachate)  # [Mg/ha] 0.00001 converts mg/L * L/m^2, i.e. mg/m^2, into Mg/ha
        # self.report(self.P_LeachLatIn, "PLLatIn")
        self.P_LeachLatOut = ifthenelse(pcror(self.TopSDepth == 0, self.P_Soil_Av_Top <= self.P_min_Top), 0, 0.00001 * self.LateralOutflow * self.P_conc_in_leachate)  # [Mg/ha] 0.00001 converts mg/L * L/m^2, i.e. mg/m^2, into Mg/ha
        # self.report(self.P_LeachLatOut, "PLLtOut")
        # ---------------------------------------------------------------------
        # ------ Preliminary Subsoil Water    -----------------------------------
        # ---------------------------------------------------------------------
        self.SubWatPrel = self.SubWat + self.Percolation + self.DeepInfiltration - self.uptakeWaterSub
        # self.report(self.SubWatPrel, "SubWatP")
        # ---------------------------------------------------------------------
        # ------ Capillary Rise, Loss and Discharge     --------------------------
        # ---------------------------------------------------------------------
        self.GWdepth = ifthenelse(pcror(self.TPVTop == 0, self.TPVSub == 0), self.SubSDepth, ifthenelse(self.SubWat >= self.TPVSub, self.TopSDepth - (self.TopWat / self.TPVTop) * self.TopSDepth, self.TopSDepth + self.SubSDepth - (self.SubWat / self.TPVSub) * self.SubSDepth))  # [cm]
        # self.report(self.GWdepth, "GWdepth")

        # Coefficient for moisture - tension relationship
        self.coeffMoistTens = ifthenelse(pcror(self.TopSDepth == 0, self.FCTop == 0),
        exp(ln(33) + (1. / self.lambdaSub) * ln(0.1 * self.FCSub / self.SubSDepth)),
        exp(ln(33) + (1. / self.lambdaTop) * ln(0.1 * self.FCTop / self.TopSDepth)))
        # self.report(self.coeffMoistTens, "self.coeffMoistTens")

        # PsiTop can assume extreme values and must be limited. From self.Capillary the maximum can be inferred. Theoretical max of Capillary ~ 300mm (TPVTop - self.TopWat).
        # Then [Capillary =] self.K_thetaTop * (0.1 * ifthenelse(self.TopSDepth > 0, self.PsiTop, self.PsiSub) / self.GWdepth - 1.) < 300mm
        # Then: PsiTop < 3000 / K_thetaSub * (self.GWdepth -1). Plausible maxima for K_thetaSub = 500 mm, GWDepth 10000mm --> Psi < 3000/500*10000 = 60000 mm.
        # Empirically, matric potential is set above -150000 mm head, corresponding to 1500 kPa (PWP).
        # Psi is positive; if this is changed, it will have implications on Capillary rise and soil ranking!
        self.PsiTop = ifthenelse(pcror(self.TopSDepth <= 0, self.TPVTop == self.FCTop), 0,
         max(0, min(150000, 101.971621 * ifthenelse(self.TopWat < self.FCTop, self.coeffMoistTens * (0.1 * self.TopWat / self.TopSDepth) ** (-1. / self.lambdaTop),
        33 - (0.1 * (self.TopWat - self.FCTop) / self.TopSDepth) * (33 - self.PsiETop) / (0.1 * (self.TPVTop - self.FCTop) / self.TopSDepth)))))  # [mm] Values are positive
        # self.report(self.PsiTop, "psitop")
# Replace PsiETop with PsiESub once it has been correctly implemented in the GUI
        self.PsiSub = max(0, min(150000, 101.971621 * ifthenelse(self.SubWat <= self.FCSub, self.coeffMoistTens * (0.1 * self.SubWat / self.SubSDepth) ** (-1. / self.lambdaSub),
        33 - (0.1 * (self.SubWat - self.FCSub) / self.SubSDepth) * (33 - self.PsiETop) / (0.1 * (self.TPVSub - self.FCSub) / self.SubSDepth))))  # [mm] Values are positive
        # self.report(self.PsiSub, "psisub")

        self.PsiMean_Profile = (self.PsiTop + self.PsiSub) / 2.
        self.Capillary = ifthenelse(pcror(self.GWdepth == 0, self.TopSDepth == 0), 0, max(0, min(self.SubWatPrel - self.PWPSub,  # [mm]
        self.TPVTop - self.TopWat,  # [mm]
        self.K_thetaTop * (0.1 * ifthenelse(self.TopSDepth > 0, self.PsiTop, self.PsiSub) / self.GWdepth - 1.),
        self.K_thetaTop)))  # [mm/d]
        # self.report(self.Capillary, "Capill")

        self.Capillary_Cum = self.Capillary_Cum + self.Capillary

        self.LossDischarge = min(max(0, self.SubWatPrel - self.FCSub - self.Capillary), self.K_thetaSub)  # [mm]
        self.SubsoilWaterLoss = ifthenelse(pcror((self.SubWatPrel - self.Capillary) <= self.FCSub, (self.K_thetaSub + self.KsatParent) == 0), 0,
        min(self.LossDischarge * (self.KsatParent / (self.K_thetaSub + self.KsatParent)) * (1 - 0.5 / 45. * self.SlopeDegrees),
        self.KsatParent))  # [mm/d]

        self.SubsoilWaterLoss_Cum = self.SubsoilWaterLoss_Cum + self.SubsoilWaterLoss
        # self.report(self.SubsoilWaterLoss_Cum, "SSWatLC")
        self.PixelDischarge = min(self.K_thetaSub, self.LossDischarge - self.SubsoilWaterLoss)  # [mm]
        self.DischargePatch = max(0, cover(self.PixelDischarge, areaaverage(self.PixelDischarge, self.AreaMap)))  # [mm]
        lat_thresh_sub = self.FCSub - self.SubWat
        lat_thresh_sub_cov = max(0, cover(lat_thresh_sub, areaaverage(lat_thresh_sub, self.AreaMap)))
        self.LandscapeDischarge = accuthresholdflux(self.LDD, self.DischargePatch, lat_thresh_sub_cov) * 0.001 * self.pixelsize / 86400.  # [m^3/s]
        # self.report(self.LandscapeDischarge, "landdis")
        self.DischargeOut = accuthresholdflux(self.LDD, self.DischargePatch, lat_thresh_sub_cov)  # [mm]
        # self.report(self.DischargeOut, "disout")
        self.DischargeOut_Cum = self.DischargeOut_Cum + self.DischargeOut
        self.DischargeIn = ifthenelse(self.LDD_Endpoints == 1, 0, accuthresholdstate(self.LDD, self.DischargePatch, lat_thresh_sub_cov))  # [mm]
        # self.report(self.DischargeIn, "disin")
        # ---------------------------------------------------------------------
        # ------ Subsoil Water Stocks  ----------------------------------------
        # ---------------------------------------------------------------------
        self.SubWat = max(self.PWPSub, self.SubWatPrel + self.DischargeIn - self.Capillary - self.SubsoilWaterLoss - self.PixelDischarge - self.Overflow)  # [mm]
        # self.report(self.SubWat, "SubWat")
        # ------ Leaching from subsoil    -----------------------------------------------
        self.N_Soil_Av_Sub = self.N_Soil_Av_Sub + self.N_LeachTopSub  # updating incoming leachate from topsoil
        self.N_SoluteCon_Leach_Sub = ifthenelse(self.Adsorption_Coeff_N_Sub * self.SubSDepth * self.BDSub * 10. == self.SubWat, 0, (self.N_Soil_Av_Sub / (self.Adsorption_Coeff_N_Sub * self.SubSDepth * self.BDSub * 10. + self.SubWat)))  # [Mg/ha]/[mm]
        self.N_LeachVertOutSub = self.SubsoilWaterLoss * self.N_SoluteCon_Leach_Sub  # [Mg/ha]
        self.N_LeachVertOutSub_Cum = self.N_LeachVertOutSub_Cum + self.N_LeachVertOutSub
        # self.report(self.N_LeachVertOutSub_Cum, "NLVOutC")
        self.PixelN_LeachLatOutSub = ifthenelse(self.SubSDepth == 0, 0, self.DischargeOut * self.N_SoluteCon_Leach_Sub)  # [Mg/ha]
        self.N_LeachLatOutSubPot = max(0, cover(self.PixelN_LeachLatOutSub, areaaverage(self.PixelN_LeachLatOutSub, self.AreaMap)))  # [mm]
        self.N_LeachLatOutSub = accuthresholdflux(self.LDD, self.N_LeachLatOutSubPot, lat_thresh_sub_cov)  # [mm]
        # self.report(self.N_LeachLatOutSub, "NLeaLOS")
        # Orig: self.N_LeachLatOutSub = accuthresholdflux(self.LDD, self.N_LeachLatOutSubPot, max(0, self.FCTop - self.TopWat))  # [mm]
        self.N_LeachLatInSub = accuthresholdstate(self.LDD, self.N_LeachLatOutSubPot, lat_thresh_top_cov)  # [mm]
        # Orig: self.N_LeachLatInSub = accuthresholdstate(self.LDD, self.N_LeachLatOutSubPot, max(0, self.FCTop - self.TopWat))  # [mm]
        # self.report(self.N_LeachLatInSub, "NLeaLIS")
        self.N_LeachLatOutSub_Cum = self.N_LeachLatOutSub_Cum + self.N_LeachLatOutSub
        # self.report(self.N_LeachLatOutSub_Cum, "NLLtOSC")
        self.N_LeachLatInSub_Cum = self.N_LeachLatInSub_Cum + self.N_LeachLatInSub
        # self.report(self.N_LeachLatInSub_Cum, "NLLInSC")     # outputdefekt
        self.P_LeachSubOut = ifthenelse(self.P_Soil_Av_Sub <= self.P_min_Sub, 0, 0.00001 * self.SubsoilWaterLoss * self.P_conc_in_leachate)  # [Mg/ha] 0.00001 converts mg/L * L/m^2, i.e. mg/m^2, into Mg/ha
        # self.report(self.P_LeachSubOut, "PLSOut")
        self.P_LeachBaseIn = 0.00001 * self.DischargeIn * self.P_conc_in_leachate  # [Mg/ha] 0.00001 converts mg/L * L/m^2, i.e. mg/m^2, into Mg/ha
        # self.report(self.P_LeachBaseIn, "PLBaIn")
        self.P_LeachBaseOut = ifthenelse(self.P_Soil_Av_Sub <= self.P_min_Sub, 0, 0.00001 * self.DischargeOut * self.P_conc_in_leachate)  # [Mg/ha] 0.00001 converts mg/L * L/m^2, i.e. mg/m^2, into Mg/ha
        # self.report(self.P_LeachBaseOut, "PLBaOut")
        # ---------------------------------------------------------------------
        # ------ Overflow and Surface Runoff  ---------------------------------
        # ---------------------------------------------------------------------
        self.Overflow = max(0, (self.TopWat + self.SubWat) - (self.TPVTop + self.TPVSub) + self.PercoLat - self.Percolation - self.PixelLateral + self.LossDischarge - self.SubsoilWaterLoss - self.PixelDischarge)  # [mm]
        self.Overflow_Cum = self.Overflow_Cum + self.Overflow
        # self.report(self.Overflow_Cum, "OverC")
        self.PixelRunoff = max(0, self.Hortonian + self.Overflow - self.SurfaceStorage)
        # self.report(self.PixelRunoff, "pixRO")
        self.PixelRunoff_Cum = self.PixelRunoff_Cum + self.PixelRunoff
        # self.report(self.PixelRunoff_Cum, "PixRO_C")
        self.RunoffPatch = max(0, cover(self.PixelRunoff, areaaverage(self.PixelRunoff, self.AreaMap)))  # [mm/d]
        # self.report(self.RunoffPatch, "ROP")
        self.PotInf = ifthenelse(pcror(self.SatDeficit == 0, self.InfCumPrev == 0), scalar(0),
        ifthenelse(self.TopSDepth > 0,
        max(0, min(self.TPVTop - self.TopWat, self.KsatTop * self.Inf_factor)),
        max(0, min(self.TPVSub - self.SubWat, self.KsatSub * self.Inf_factor))))
        # self.report(self.PotInf, "PotInf")


        self.PotDeep = ifthenelse(pcror(self.SatDeficit == 0, self.InfCumPrev == 0), scalar(0),
        max(0.01, min(self.KsatSub, self.TopWat - self.TPVTop + self.KsatTop * self.Inf_factor, self.TPVSub - self.SubWat)))  # [mm]
        # self.report(self.PotDeep, "PotDeep")
        self.Space = max(0, min(self.KsatTop, self.PotInf + self.PotDeep + self.SurfaceStorage - self.Infiltration - self.DeepInfiltration))  # [mm]
        space_cov = max(0, cover(self.Space, areaaverage(self.Space, self.AreaMap)))
        self.LandscapeRunoff_m3 = accuthresholdflux(self.LDD, self.RunoffPatch, space_cov) * 0.001 * self.pixelsize / 86400.  # [m^3/s/pixel]
        self.LandscapeRunoff_mm = accuthresholdflux(self.LDD, self.RunoffPatch, space_cov)  # [mm]
        # self.report(self.LandscapeRunoff_mm, "ROmm")
        self.LandscapeRunoff_mm_Cum = self.LandscapeRunoff_mm_Cum + self.LandscapeRunoff_mm
        # self.report(self.LandscapeRunoff_mm_Cum, "ROmmC")
        # self.rommtss.sample(self.LandscapeRunoff_mm_Cum)
        # self.report(self.LDD_Endpoints, "lddEnd")
        self.LandscapeRunon_mm = ifthenelse(self.LDD_Endpoints == 1, 0, accuthresholdstate(self.LDD, self.RunoffPatch, space_cov))  # [mm]
        self.LandscapeRunon_mm_Cum = self.LandscapeRunon_mm_Cum + self.LandscapeRunon_mm
        # self.report(self.LandscapeRunon_mm, "runonmm")
        self.TopWat = ifthenelse(self.TopSDepth <= 0, 0, ifthenelse((self.PotInf + self.PotDeep) <= 0, self.TopWat, self.TopWat + self.LandscapeRunon_mm * (self.PotInf / (self.PotInf + self.PotDeep))))  # [mm]
        # self.report(self.TopWat, "TopWat")
        self.SubWat = ifthenelse((self.PotInf + self.PotDeep) <= 0, self.SubWat, self.SubWat + self.LandscapeRunon_mm * (self.PotDeep / (self.PotInf + self.PotDeep)))  # [mm]
        # CheckWB = self.EffRain - self.Infiltration - self.DeepInfiltration - self.PixelRunoff
        # self.report(CheckWB, "checkwb")
        # ---------------------------------------------------------------------
        # ------ Mineral nutrient stocks  -----------------
        # ---------------------------------------------------------------------
        # self.report(self.urine_n, "urN")
        self.N_Soil_Av_Top = ifthenelse(self.TopSDepth == 0, 0, (max(0, self.TopSDepth - self.SoilLoss)) / self.TopSDepth * (max(0, self.N_Soil_Av_Top + self.N_MinImm_Top + self.N_atmo + self.N_Ash
        + self.N_FertiliserApplication1 + self.N_FertiliserApplication2 + self.N_FertiliserApplication3 + self.N_FertiliserApplication4 + self.N_FertiliserApplication5 + self.N_FertiliserApplication6
        + self.total_urine_n
        - self.N_LeachTopSub + self.N_LeachLatInTop - self.N_LeachLatOutTop - self.N2Air - self.N_PlantUptake_Top4SoilAvN - self.Sed_N_av_PixTop + self.N_depos_runon)))  # [Mg/ha]

        self.P_Soil_Av_Top = ifthenelse(self.TopSDepth == 0, 0, (max(0, self.TopSDepth - self.SoilLoss)) / self.TopSDepth * max(self.P_min_Top, self.P_Soil_Av_Top + self.P_MinImm_Top + self.P_Ash
        + self.P_FertiliserApplication1 + self.P_FertiliserApplication2 + self.P_FertiliserApplication3 + self.P_FertiliserApplication4 + self.P_FertiliserApplication5 + self.P_FertiliserApplication6
        + self.total_urine_p
        - self.P2Air - self.P_PlantUptake_Top4SoilAvP - self.P_LeachTopSub + self.P_LeachLatIn - self.P_LeachLatOut - self.Sed_P_av_PixTop + self.P_depos_runon))

        self.K_Soil_Av_Top = ifthenelse(self.TopSDepth == 0, 0, (max(0, self.TopSDepth - self.SoilLoss)) / self.TopSDepth * max(0, self.K_Soil_Av_Top + self.K_min_Top + self.K_Ash
        + self.K_FertiliserApplication1 + self.K_FertiliserApplication2 + self.K_FertiliserApplication3 + self.K_FertiliserApplication4 + self.K_FertiliserApplication5 + self.K_FertiliserApplication6
        + self.total_urine_k
        - self.K2Air - self.K_PlantUptake_Top4SoilAvK - self.Sed_K_av_PixTop + self.K_depos_runon))

        #=======================================================================
        # else:
        #     self.N_Soil_Av_Top = ifthenelse(self.TopSDepth == 0, 0, (max(0, self.TopSDepth - self.SoilLoss)) / self.TopSDepth * (max(0, self.N_Soil_Av_Top + self.N_MinImm_Top + self.N_atmo + self.N_Ash
        #     + self.N_FertiliserApplication1 + self.N_FertiliserApplication2 + self.N_FertiliserApplication3 + self.N_FertiliserApplication4 + self.N_FertiliserApplication5 + self.N_FertiliserApplication6
        #     - self.N_LeachTopSub + self.N_LeachLatInTop - self.N_LeachLatOutTop - self.N2Air - self.N_PlantUptake_Top4SoilAvN - self.Sed_N_av_PixTop + self.N_depos_runon)))  # [Mg/ha]
        #     self.P_Soil_Av_Top = ifthenelse(self.TopSDepth == 0, 0, (max(0, self.TopSDepth - self.SoilLoss)) / self.TopSDepth * max(self.P_min_Top, self.P_Soil_Av_Top + self.P_MinImm_Top + self.P_Ash + self.P_FertiliserApplication1 + self.P_FertiliserApplication2 + self.P_FertiliserApplication3 + self.P_FertiliserApplication4 + self.P_FertiliserApplication5 + self.P_FertiliserApplication6
        #     - self.P2Air - self.P_PlantUptake_Top4SoilAvP - self.P_LeachTopSub + self.P_LeachLatIn - self.P_LeachLatOut - self.Sed_P_av_PixTop + self.P_depos_runon))
        #     self.K_Soil_Av_Top = ifthenelse(self.TopSDepth == 0, 0, (max(0, self.TopSDepth - self.SoilLoss)) / self.TopSDepth * max(0, self.K_Soil_Av_Top + self.K_min_Top + self.K_Ash +
        #     self.K_FertiliserApplication1 + self.K_FertiliserApplication2 + self.K_FertiliserApplication3 + self.K_FertiliserApplication4 + self.K_FertiliserApplication5 + self.K_FertiliserApplication6
        #     - self.K2Air - self.K_PlantUptake_Top4SoilAvK - self.Sed_K_av_PixTop + self.K_depos_runon))
        #=======================================================================
        # Outputs integrate coupling and non-coupling dates in one map series
        # self.report(self.N_Soil_Av_Top, "soilAvN")
        # self.report(self.P_Soil_Av_Top, "PSo1AvT")
        
        # self.N_Soil_Av_Top = ifthenelse(self.TopSDepth == 0, 0, (max(0, self.TopSDepth - self.SoilLoss)) / self.TopSDepth * (max(0, self.N_Soil_Av_Top + self.N_MinImm_Top + self.NFix4NAvTop + self.N_atmo + self.N_Ash
        # + self.N_FertiliserApplication1 + self.N_FertiliserApplication2 + self.N_FertiliserApplication3 + self.N_FertiliserApplication4 + self.N_FertiliserApplication5 + self.N_FertiliserApplication6
        # - self.N_LeachTopSub + self.N_LeachLatInTop - self.N_LeachLatOutTop - self.N2Air - self.N_PlantUptake_Top4SoilAvN - self.Sed_N_av_PixTop + self.N_depos_runon)))  # [Mg/ha]
        # self.report(self.N_Soil_Av_Top, "NSoAvT")

        # --- Subsoil ---------------
        self.N_Soil_Av_Sub = max(0, self.N_Soil_Av_Sub + self.N_MinImm_Sub\
        + self.N_LeachTopSub + self.N_LeachLatInSub - self.N_LeachVertOutSub - self.N_LeachLatOutSub\
        - self.N_PlantUptake_Sub4SoilAvN - self.Sed_N_av_PixSub)  # [Mg/ha]
        # self.report(self.N_Soil_Av_Sub, "NSoAvS")
        self.N_SoilAvProfile = self.N_Soil_Av_Top + self.N_Soil_Av_Sub  # [Mg/ha]
        # self.report(self.N_SoilAvProfile, "NSoAv")

        self.P_Soil_Av_Sub = max(self.P_min_Sub, self.P_Soil_Av_Sub + self.P_MinImm_Sub\
        - self.P_PlantUptake_Sub4SoilAvP - self.P_LeachSubOut + self.P_LeachTopSub\
        + self.P_LeachBaseIn - self.P_LeachBaseOut + self.P_Release_Parent - self.Sed_P_av_PixSub)  # [Mg/ha]
        # self.report(self.P_Soil_Av_Sub, "PSo1AvS")
        # self.pSAvS1tss.sample(self.P_Soil_Av_Sub)

        # ------ P sorption and desorption    -----------------------------------------------
        self.P_Desorp_TopWat = ifthenelse(self.TPVTop <= 0, 0, min(1, 1.03 - exp(-4. * self.TopWat / self.TPVTop)))  # []
        # self.report(self.P_Desorp_TopWat, "PDesWT")
        self.P_Desorp_pH_Top = min(1, max(0, 1 - ifthenelse(self.pH_Top < 5.5, 0.6 + 0.27 * (self.pH_Top - 4), ifthenelse(self.pH_Top > 6.5, 1 - 0.4 * (self.pH_Top - 6.5), 1))))  # []
        self.P_Desorption_Top = 0.1 * (ifthenelse(pcror(self.P_Soil_Av_Top <= self.P_min_Top, self.P_Soil_Av_Top == 0), self.P_Desorp_pH_Top * self.P_Desorp_Scaling ** self.P_Desorp_TopWat, self.P_Desorp_Scaling * self.P_Desorp_pH_Top * (1 / self.P_Soil_Av_Top) ** self.P_Desorp_TopWat))  # S14 [Mg/ha/timestep]
        # self.P_Desorption_Top = 0.1 * (ifthenelse(self.P_Soil_Av_Top == 0, 0, ifthenelse(self.P_Soil_Av_Top <= self.P_min_Top, self.P_Desorp_pH_Top * self.P_Desorp_Scaling ** self.P_Desorp_TopWat, self.P_Desorp_Scaling * self.P_Desorp_pH_Top * (1 / self.P_Soil_Av_Top) ** self.P_Desorp_TopWat)))  # S14 [Mg/ha/timestep]
        # self.report(self.P_Desorption_Top, "PDesT")
        self.P_Sorption_Top = 0.1 * self.P_Sorp_Alox_Top * self.P_Soil_Av_Top ** self.P_Sorp_Clay_Top  # [Mg/ha/timestep]
        # self.report(self.P_Sorption_Top, "PSorpT")

        self.P_Desorp_SubWat = ifthenelse(self.TPVSub == 0, 0, 1.03 - exp(-4 * self.SubWat / self.TPVSub))  # []
        self.P_Desorp_pH_Sub = ifthenelse(self.pH_Sub < 5.5, 0.6 + 0.27 * (self.pH_Sub - 4), ifthenelse(self.pH_Sub > 6.5, 1 - 0.4 * (self.pH_Sub - 6.5), 1))  # []
        self.P_Desorption_Sub = 0.1 * (ifthenelse(pcror(self.P_Soil_Av_Sub <= self.P_min_Sub, self.P_Soil_Av_Sub == 0), self.P_Desorp_pH_Sub * self.P_Desorp_Scaling ** self.P_Desorp_SubWat, self.P_Desorp_Scaling * self.P_Desorp_pH_Sub * (1 / self.P_Soil_Av_Sub) ** self.P_Desorp_SubWat))  # [Mg/ha/timestep]
        # self.P_Desorption_Sub = 0.1 * (ifthenelse(self.P_Soil_Av_Sub == 0, 0, ifthenelse(self.P_Soil_Av_Sub <= self.P_min_Sub, self.P_Desorp_pH_Sub * self.P_Desorp_Scaling ** self.P_Desorp_SubWat, self.P_Desorp_Scaling * self.P_Desorp_pH_Sub * (1 / self.P_Soil_Av_Sub) ** self.P_Desorp_SubWat)))  # [Mg/ha/timestep]
        self.P_Sorption_Sub = 0.1 * self.P_Sorp_Alox_Sub * self.P_Soil_Av_Sub ** self.P_Sorp_Clay_Sub  # [Mg/ha/timestep]
        # ------ P update  -----------------------------------------------
        self.P_Soil_Av_Top = max(self.P_min_Top, self.P_Soil_Av_Top - self.P_Sorption_Top + self.P_Desorption_Top)  # [Mg/ha]
        # self.pSAvT2tss.sample(self.P_Soil_Av_Top)
        # self.report(self.P_Soil_Av_Top, "PSo2AvT")
        self.P_Soil_Stable_Top = self.P_Soil_Stable_Top + self.P_Sorption_Top - self.P_Desorption_Top  # [Mg/ha]
        # self.report(self.P_Soil_Stable_Top, "PStabT")
        self.P_Soil_Av_Sub = max(self.P_min_Sub, self.P_Soil_Av_Sub - self.P_Sorption_Sub + self.P_Desorption_Sub)  # [Mg/ha]
        # self.pSAvS2tss.sample(self.P_Soil_Av_Sub)
        # self.report(self.P_Soil_Av_Sub, "PSo2AvS")
        self.P_Soil_Stable_Sub = self.P_Soil_Stable_Sub + self.P_Sorption_Sub - self.P_Desorption_Sub  # [Mg/ha]
        self.P_SoilAvProfile = self.P_Soil_Av_Top + self.P_Soil_Av_Sub  # [Mg/ha]

        self.K_Soil_Av_Sub = max(0, self.K_Soil_Av_Sub + self.K_min_Sub - self.K_PlantUptake_Sub4SoilAvK + self.K_Release_Parent - self.Sed_K_av_PixSub)  # [Mg/ha]
        # self.report(self.K_Soil_Av_Sub, "KSoAvS")
        self.K_SoilAvProfile = self.K_Soil_Av_Top + self.K_Soil_Av_Sub

        # Calculate soil nutrient concentrations
        self.N_conc_av_Top = ifthenelse(pcror(self.BDTop == 0, self.TopSDepth == 0), 0, self.N_Soil_Av_Top * 0.1 / (self.TopSDepth * self.BDTop))  # [Mg/ha / 100 / (cm * Mg / m3)]
        # self.report(self.N_conc_av_Top, "nConcT")
        self.N_conc_av_Sub = self.N_Soil_Av_Sub * 0.1 / (self.SubSDepth * self.BDSub)  # []
        self.N_mean_conc_Profile = (self.N_conc_av_Top + self.N_conc_av_Sub) / 2.  # []
        self.P_conc_av_Top = ifthenelse(pcror(self.BDTop == 0, self.TopSDepth == 0), 0, self.P_Soil_Av_Top * 0.1 / (self.TopSDepth * self.BDTop))  # []
        self.P_conc_av_Sub = self.P_Soil_Av_Sub * 0.1 / (self.SubSDepth * self.BDSub)  # []
        self.P_mean_conc_Profile = (self.P_conc_av_Top + self.P_conc_av_Sub) / 2.  # []
        self.K_conc_av_Top = ifthenelse(pcror(self.BDTop == 0, self.TopSDepth == 0), 0, self.K_Soil_Av_Top * 0.1 / (self.TopSDepth * self.BDTop))  # []
        self.K_conc_av_Sub = self.K_Soil_Av_Sub * 0.1 / (self.SubSDepth * self.BDSub)  # []
        self.K_mean_conc_Profile = (self.K_conc_av_Top + self.K_conc_av_Sub) / 2.  # []
        # §§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§
        # §§§§§§ LAKES §§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§
        # §§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§

        # §§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§
        # §§§§§§ MANAGEMENT - SLASHING, PLANTING, PLOUGHING §§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§
        # §§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§

        # ---------------------------------------------------------------------------------------------------------------------------------------------------
        # ------ Read Intercrop-related data (from initial and dynamic, respectively): LC, fertiliser, and plant physiology ---------------------------------
        # ---------------------------------------------------------------------------------------------------------------------------------------------------
        for loopIndex in range(self.IC_rounds):
            # print("read IC land cover block 1, round %d" % (loopIndex + 1))
            # ------ LUC block    -----------------------------------------------
            self.PlantParameters_L[loopIndex] = self.LandCoverList[loopIndex]
            self.SecondCrop_L[loopIndex] = ifthenelse(self.SecondCropID_L[loopIndex] == 0,\
            self.LandCoverList[loopIndex], nominal(self.SecondCropID_L[loopIndex]))

            if self.JulianDay == 1:
                self.SlashingDay_L[loopIndex] = ifthenelse(self.JulianDay == 1, lookupscalar(self.ManagementLUT, 16, self.LandCoverList[loopIndex]), self.SlashingDay_L[loopIndex])  # [] Julian
                self.CutTreeThisYear_L[loopIndex] = ifthenelse(self.JulianDay == 1, ifthenelse(pcrand(self.Annual_L[loopIndex] == 0, self.LandCoverList[loopIndex] != self.PastLandCover_L[loopIndex]), boolean(1), 0), self.CutTreeThisYear_L[loopIndex])

                # ------ Management tab     -----------------------------------------------
                self.Annual_L[loopIndex] = ifthenelse(self.JulianDay == 1, lookupscalar(self.ManagementLUT, 1, self.LandCoverList[loopIndex]), self.Annual_L[loopIndex])  # []
                # self.report(self.Annual_L[loopIndex], "annual")
                self.Plough_L[loopIndex] = ifthenelse(self.JulianDay == 1, lookupscalar(self.ManagementLUT, 4, self.LandCoverList[loopIndex]), self.Plough_L[loopIndex])  # [] switch, ploughing yes/no
                # self.report(self.Plough_L[loopIndex], "Plough")
                self.PlantingDay1_L[loopIndex] = ifthenelse(self.JulianDay == 1, lookupscalar(self.ManagementLUT, 13, self.LandCoverList[loopIndex]), self.PlantingDay1_L[loopIndex])
                # self.report(self.PlantingDay1_L[loopIndex], "PlantOn") # OK
                self.PlantingDay2_L[loopIndex] = ifthenelse(self.JulianDay == 1, lookupscalar(self.ManagementLUT, 14, self.LandCoverList[loopIndex]), self.PlantingDay2_L[loopIndex])
                # self.report(self.PlantingDay2_L[loopIndex], "PlantTw")    # OK
            self.PresVeg_L[loopIndex] = ifthenelse(self.VegPer_L[loopIndex] == 0, 0, self.PresVeg_L[loopIndex])
                # Orig: self.PresVeg_L[loopIndex] = ifthenelse(self.Year > 1, 0, ifthenelse(self.JulianDay == 1,\
                # lookupscalar(self.ManagementLUT, 2, self.LandCoverList[loopIndex]), self.PresVeg_L[loopIndex]))
# Bedingung ifthenelse(self.Year > 1, 0 prüfen: Alle Parameter in mehrjährigem Lauf prüfen, die direkt von PresVeg abhängen, ds VegPer und CrownRadiusini_L. dWDrt und dWDAgeLeaf sind schon berücksichtigt
            # ------ Planting and slashing times  -----------------------------------------------
            self.VegPer_Last_L[loopIndex] = self.VegPer_L[loopIndex]
            # self.report(self.VegPer_Last_L[loopIndex], "VegPerL") stimmt
            # ------ Slashing  -----------------------------------------------
            self.CutTree_L[loopIndex] = ifthenelse(pcrand(self.CutTreeThisYear_L[loopIndex] == 1, self.JulianDay == self.SlashingDay_L[loopIndex]), boolean(1), 0)
            self.CutAnnual_L[loopIndex] = ifthenelse(pcrand(self.Annual_L[loopIndex] != 0, self.D_L[loopIndex] >= 2), boolean(1), 0)
            self.VegPer_L[loopIndex] = ifthenelse(pcror(self.CutAnnual_L[loopIndex] == 1, self.CutTree_L[loopIndex] == 1), boolean(0), self.VegPer_L[loopIndex])  # [] switch
            # Additional constraint: If no intercropping checked, there is no growth of intercropped plants
            self.VegPer_L[loopIndex] = ifthenelse(pcrand(loopIndex == IC, self.LC_IC_bool == 0), boolean(0), self.VegPer_L[loopIndex])
            # self.report(self.VegPer_L[loopIndex], "VegPer_L[loopIndex]") #muss stimmen, wenn VegPerL stimmt

            # ------ Planting and vegetation period     -----------------------------------------------
            self.Tcum_L[loopIndex] = ifthenelse(self.VegPer_L[loopIndex] == 0, scalar(0), self.Tcum_L[loopIndex])
            # self.report(self.Tcum_L[loopIndex], "TcumOne") stimmt
            self.WrtTop_L[loopIndex] = ifthenelse(self.VegPer_L[loopIndex] == 0, scalar(0), self.WrtTop_L[loopIndex])  # [Mg/ha]
            # self.report(self.WrtTop_L[loopIndex], "wrtT" + loopIndex_string(loopIndex))
            
            self.WrtSub_L[loopIndex] = ifthenelse(self.VegPer_L[loopIndex] == 0, scalar(0), self.WrtSub_L[loopIndex])  # [Mg/ha]
            self.Wrt_L[loopIndex] = ifthenelse(self.VegPer_L[loopIndex] == 0, scalar(0), self.Wrt_L[loopIndex])  # [Mg/ha]
            # self.report(self.Wrt_L[loopIndex], "Wr1t")
            self.Wlv_L[loopIndex] = ifthenelse(self.VegPer_L[loopIndex] == 0, scalar(0), self.Wlv_L[loopIndex])  # [Mg/ha]
            # self.report(self.Wlv_L[loopIndex], "Wlv_L[loopIndex]")
            self.Wst_L[loopIndex] = scalar(ifthenelse(self.VegPer_L[loopIndex] == 0, 0, self.Wst_L[loopIndex]))  # [Mg/ha]
            # self.report(self.Wst_L[loopIndex], "Wst_L[loopIndex]")-> write tss
            self.Wso_L[loopIndex] = ifthenelse(self.VegPer_L[loopIndex] == 0, scalar(0), self.Wso_L[loopIndex])
            # self.report(self.Wso_L[loopIndex], "Wso_L[loopIndex]")-> write tss
            self.PlantAge_L[loopIndex] = ifthenelse(pcror(self.CutTree_L[loopIndex] == 1, self.CutAnnual_L[loopIndex] == 1), scalar(0), self.PlantAge_L[loopIndex])
            # self.report(self.PlantAge_L[loopIndex], "PlantAge_L[loopIndex]")
            self.PlantPlant_L[loopIndex] = ifthenelse(self.VegPer_L[loopIndex] == 0,\
            ifthenelse(pcror(self.JulianDay == self.PlantingDay1_L[loopIndex], self.JulianDay == self.PlantingDay2_L[loopIndex]), boolean(1), 0), 0)
            
            # Additional constraint: If no intercropping checked, no crops are planted in IC
            if loopIndex == IC:
                self.PlantPlant_L[loopIndex] = ifthenelse(self.LC_IC_bool == 0, boolean(0), self.PlantPlant_L[loopIndex])
            self.PlantAge_L[loopIndex] = ifthenelse(self.PlantPlant_L[loopIndex] == 1, scalar(1), self.PlantAge_L[loopIndex])
            # self.report(self.PlantAge_L[loopIndex], "PlaAge")
            self.PlantAge_L[loopIndex] = ifthenelse(self.VegPer_L[loopIndex] == 1,\
            self.PlantAge_L[loopIndex] + 1, self.PlantAge_L[loopIndex])
            # self.report(self.PlantAge_L[loopIndex], "PlanAge")
            # Orig: self.VegPer_L[loopIndex] = ifthenelse(self.PlantPlant_L[loopIndex] == 1, 1, self.VegPer_L[loopIndex])  # [] switch
# Nochmal original anschauen, wechselt jetzt im 2. Jahr von cookie auf ganzes WS
            self.VegPer_L[loopIndex] = ifthenelse(pcror(self.PresVeg_L[loopIndex] == 1,\
            self.PlantPlant_L[loopIndex] == 1), 1, self.VegPer_L[loopIndex])

            # ------ Nutrient inputs  -----------------------------------------------
# Original            # self.NFix_L[loopIndex] = self.NFixRatio_L[loopIndex] * self.N_PlantUptake_L[loopIndex]    # [Mg/ha/d]
            self.NFix_L[loopIndex] = self.NFixRatio_L[loopIndex] * self.N_Demand_L[loopIndex]  # [Mg/ha/d]
            # self.report(self.NFix_L[loopIndex], "nfixC")
            
            self.NFix_Cum_L[loopIndex] = self.NFix_Cum_L[loopIndex] + self.NFix_L[loopIndex]
            # ?# self.report(self.NFix_Cum, "NFixC")   # differiert ab timestep 5

            # ------ Fertiliser and manure application and ploughing dates    -----------------------------------------------
# Once MPMAS is fully coupled, this will be: if JulianDay == 1 or JulianDay == DataExchangeDay
            # Once a year or decision date, fertiliser and manure application dates are updated
            if self.JulianDay == 1:
                if loopIndex == SC:
                    self.ManDay1_L[loopIndex] = ifthenelse(self.JulianDay == 1, lookupscalar(self.ManureLUT, 1, self.LandCoverList[loopIndex]), self.ManDay1_L[loopIndex])  # [] Julian day
                    self.ManDay2_L[loopIndex] = ifthenelse(self.JulianDay == 1, lookupscalar(self.ManureLUT, 9, self.LandCoverList[loopIndex]), self.ManDay2_L[loopIndex])  # [] Julian day
                    self.ManDay3_L[loopIndex] = ifthenelse(self.JulianDay == 1, lookupscalar(self.ManureLUT, 17, self.LandCoverList[loopIndex]), self.ManDay3_L[loopIndex])  # [] Julian day

                    self.FertDay1_L[loopIndex] = ifthenelse(self.JulianDay == 1, lookupscalar(self.FertiliserLUT, 1, self.LandCoverList[loopIndex]), self.FertDay1_L[loopIndex])  # [] Julian day
                    # self.report(self.FertDay1_L[loopIndex], "FerD1SC")
                    self.FertDay2_L[loopIndex] = ifthenelse(self.JulianDay == 1, lookupscalar(self.FertiliserLUT, 6, self.LandCoverList[loopIndex]), self.FertDay2_L[loopIndex])  # [] Julian day
                    # self.report(self.FertDay2_L[loopIndex], "FerD2SC")
                    self.FertDay3_L[loopIndex] = ifthenelse(self.JulianDay == 1, lookupscalar(self.FertiliserLUT, 11, self.LandCoverList[loopIndex]), self.FertDay3_L[loopIndex])  # [] Julian day
                    # self.report(self.FertDay3_L[loopIndex], "FertDTh")
                    self.FertDay4_L[loopIndex] = ifthenelse(self.JulianDay == 1, lookupscalar(self.FertiliserLUT, 16, self.LandCoverList[loopIndex]), self.FertDay4_L[loopIndex])  # [] Julian day
                    # self.report(self.FertDay4_L[loopIndex], "FertDFo")
                    self.FertDay5_L[loopIndex] = ifthenelse(self.JulianDay == 1, lookupscalar(self.FertiliserLUT, 21, self.LandCoverList[loopIndex]), self.FertDay5_L[loopIndex])  # [] Julian day
                    # self.report(self.FertDay5_L[loopIndex], "FertDFi")
                    self.FertDay6_L[loopIndex] = ifthenelse(self.JulianDay == 1, lookupscalar(self.FertiliserLUT, 26, self.LandCoverList[loopIndex]), self.FertDay6_L[loopIndex])  # [] Julian day
                    # self.report(self.FertDay6_L[loopIndex], "FertDSi")
                if loopIndex == IC:
                    # Kann evtl ersetzt werden durch : self.ManDay1_L[loopIndex] = lookupscalar(self.ManureLUT, 1, self.LandCoverList[loopIndex]) # Karten cookie
                    self.ManDay1_L[loopIndex] = ifthenelse(self.LC_IC_bool == 0, 0, ifthenelse(self.JulianDay == 1, lookupscalar(self.ManureLUT, 1, self.LandCoverList[loopIndex]), self.ManDay1_L[loopIndex]))  # [] Julian day
                    self.ManDay2_L[loopIndex] = ifthenelse(self.LC_IC_bool == 0, 0, ifthenelse(self.JulianDay == 1, lookupscalar(self.ManureLUT, 9, self.LandCoverList[loopIndex]), self.ManDay2_L[loopIndex]))  # [] Julian day
                    self.ManDay3_L[loopIndex] = ifthenelse(self.LC_IC_bool == 0, 0, ifthenelse(self.JulianDay == 1, lookupscalar(self.ManureLUT, 17, self.LandCoverList[loopIndex]), self.ManDay3_L[loopIndex]))  # [] Julian day

                    self.FertDay1_L[loopIndex] = ifthenelse(self.LC_IC_bool == 0, 0, ifthenelse(self.JulianDay == 1, lookupscalar(self.FertiliserLUT, 1, self.LandCoverList[loopIndex]), self.FertDay1_L[loopIndex]))  # [] Julian day
                    # self.report(self.FertDay1_L[loopIndex], "FerD1IC")
                    self.FertDay2_L[loopIndex] = ifthenelse(self.LC_IC_bool == 0, 0, ifthenelse(self.JulianDay == 1, lookupscalar(self.FertiliserLUT, 6, self.LandCoverList[loopIndex]), self.FertDay2_L[loopIndex]))  # [] Julian day
                    # self.report(self.FertDay2_L[loopIndex], "FerD2IC")
                    self.FertDay3_L[loopIndex] = ifthenelse(self.LC_IC_bool == 0, 0, ifthenelse(self.JulianDay == 1, lookupscalar(self.FertiliserLUT, 11, self.LandCoverList[loopIndex]), self.FertDay3_L[loopIndex]))  # [] Julian day
                    # self.report(self.FertDay3_L[loopIndex], "FertDTh")
                    self.FertDay4_L[loopIndex] = ifthenelse(self.LC_IC_bool == 0, 0, ifthenelse(self.JulianDay == 1, lookupscalar(self.FertiliserLUT, 16, self.LandCoverList[loopIndex]), self.FertDay4_L[loopIndex]))  # [] Julian day
                    # self.report(self.FertDay4_L[loopIndex], "FertDFo")
                    self.FertDay5_L[loopIndex] = ifthenelse(self.LC_IC_bool == 0, 0, ifthenelse(self.JulianDay == 1, lookupscalar(self.FertiliserLUT, 21, self.LandCoverList[loopIndex]), self.FertDay5_L[loopIndex]))  # [] Julian day
                    # self.report(self.FertDay5_L[loopIndex], "FertDFi")
                    self.FertDay6_L[loopIndex] = ifthenelse(self.LC_IC_bool == 0, 0, ifthenelse(self.JulianDay == 1, lookupscalar(self.FertiliserLUT, 26, self.LandCoverList[loopIndex]), self.FertDay6_L[loopIndex]))  # [] Julian day
                    # self.report(self.FertDay6_L[loopIndex], "FertDSi")

                # self.PlantParameters_L[loopIndex] = ifthenelse(self.JulianDay == 1, self.LandCoverList[loopIndex], ifthenelse(self.JulianDay == self.PlantingDay2_L[loopIndex], self.SecondCrop_L[loopIndex], self.PlantParameters_L[loopIndex]))
                # self.report(self.PlantParameters_L[loopIndex], "plapa")     # OK
            # Given intercropped plots, ploughing can happen 4 times per year. Ideally ploughing would be scheduled independently of planting and crops (so it could be used as weeding)
            # Ploughing should include weeding operations and mixing top- into subsoil, but not necessarily mean uprooting crops.
            self.PloughDay1_L[loopIndex] = ifthenelse(pcrand(self.Plough_L[loopIndex] != 0, self.PlantingDay1_L[loopIndex] != 0), (self.PlantingDay1_L[loopIndex] + 358) % 365, 0)  # [] Julian day of ploughing
            self.PloughDay2_L[loopIndex] = ifthenelse(pcrand(self.Plough_L[loopIndex] != 0, self.PlantingDay2_L[loopIndex] != 0), (self.PlantingDay2_L[loopIndex] + 358) % 365, 0)  # [] Julian day of ploughing
            self.plough_event_L[loopIndex] = ifthenelse(pcror(self.JulianDay == self.PloughDay1_L[loopIndex], self.JulianDay == self.PloughDay2_L[loopIndex]), boolean(1), 0)
            # §§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§
            # §§§§§§ FERTILISER and MANURE INPUTS §§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§
            # §§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§
            # Fertiliser is applied on species-specific dates, but can spatially only be applied to both intercropped species at the same time.
            # ------ Fertiliser inputs    -----------------------------------------------
            # Create a non-spatial list of all fertiliser day 1 in the catchment
            self.fertDayOne = pcr2numpy(self.FertDay1_L[loopIndex], -9999)
            uniqueValues = np.unique(self.fertDayOne)
            fertDayOneList = list(uniqueValues)
            # print(self.fertDayOneList)
            self.fertDayTwo = pcr2numpy(self.FertDay2_L[loopIndex], -9999)
            uniqueValues = np.unique(self.fertDayTwo)
            fertDayTwoList = list(uniqueValues)

            fertDayThree = pcr2numpy(self.FertDay3_L[loopIndex], -9999)
            uniqueValues = np.unique(fertDayThree)
            fertDayThreeList = list(uniqueValues)

            fertDayFour = pcr2numpy(self.FertDay4_L[loopIndex], -9999)
            uniqueValues = np.unique(fertDayFour)
            fertDayFourList = list(uniqueValues)

            fertDayFive = pcr2numpy(self.FertDay5_L[loopIndex], -9999)
            uniqueValues = np.unique(fertDayFive)
            fertDayFiveList = list(uniqueValues)

            fertDaySix = pcr2numpy(self.FertDay6_L[loopIndex], -9999)
            uniqueValues = np.unique(fertDaySix)
            fertDaySixList = list(uniqueValues)
            # Check if any land use is fertilised today
            if JulianNonSpat in fertDayOneList:
            # Check again for every pixel, whether it is fertilised today and add amount defined for 1st fertiliser day
                if loopIndex == SC:
                    self.N_FertiliserApplication1_L[loopIndex] = ifthenelse(self.JulianDay == self.FertDay1_L[loopIndex], lookupscalar(self.FertiliserLUT, 3, self.LandCoverList[loopIndex]) / 1000., 0)  # [Mg/ha]
                    self.P_FertiliserApplication1_L[loopIndex] = ifthenelse(self.JulianDay == self.FertDay1_L[loopIndex], lookupscalar(self.FertiliserLUT, 4, self.LandCoverList[loopIndex]) * (1 - self.P_SorpCoeff) / 1000., 0)  # [Mg/ha]
                    self.K_FertiliserApplication1_L[loopIndex] = ifthenelse(self.JulianDay == self.FertDay1_L[loopIndex], lookupscalar(self.FertiliserLUT, 5, self.LandCoverList[loopIndex]) / 1000., 0)  # [Mg/ha]
                    # self.report(self.N_FertiliserApplication1_L[loopIndex], "NFer1SC")
                    # self.report(self.P_FertiliserApplication1_L[loopIndex], "PFer1SC")
                    # self.report(self.K_FertiliserApplication1_L[loopIndex], "KFer1SC")
                # Same as for SC, but pixels that are not intercropped are additionally filtered out and set zero
                if loopIndex == IC:
                    self.N_FertiliserApplication1_L[loopIndex] = ifthenelse(self.LC_IC_bool == 0, 0, ifthenelse(self.JulianDay == self.FertDay1_L[loopIndex], lookupscalar(self.FertiliserLUT, 3, self.LandCoverList[loopIndex]) / 1000., 0))  # [Mg/ha]
                    # self.report(self.N_FertiliserApplication1_L[loopIndex], "NFer1IC")
                    self.P_FertiliserApplication1_L[loopIndex] = ifthenelse(self.LC_IC_bool == 0, 0, ifthenelse(self.JulianDay == self.FertDay1_L[loopIndex], lookupscalar(self.FertiliserLUT, 4, self.LandCoverList[loopIndex]) * (1 - self.P_SorpCoeff) / 1000., 0))  # [Mg/ha]
                    self.K_FertiliserApplication1_L[loopIndex] = ifthenelse(self.LC_IC_bool == 0, 0, ifthenelse(self.JulianDay == self.FertDay1_L[loopIndex], lookupscalar(self.FertiliserLUT, 5, self.LandCoverList[loopIndex]) / 1000., 0))  # [Mg/ha]
                    # self.report(self.K_FertiliserApplication1_L[loopIndex], "KFer1IC")
# Wäre gut, wenn man sich dies sparen könnte (testen mittels hoher Menge und N_Soil_Av)
            else:
                self.N_FertiliserApplication1_L[loopIndex] = self.AreaScal * 0
                self.P_FertiliserApplication1_L[loopIndex] = self.AreaScal * 0
                self.K_FertiliserApplication1_L[loopIndex] = self.AreaScal * 0

            if JulianNonSpat in fertDayTwoList:
            # Check again for every pixel, whether it is fertilised today and add amount defined for 1st fertiliser day
                if loopIndex == SC:
                    self.N_FertiliserApplication2_L[loopIndex] = ifthenelse(self.JulianDay == self.FertDay2_L[loopIndex], lookupscalar(self.FertiliserLUT, 8, self.LandCoverList[loopIndex]) / 1000., 0)  # [Mg/ha]
                    self.P_FertiliserApplication2_L[loopIndex] = ifthenelse(self.JulianDay == self.FertDay2_L[loopIndex], lookupscalar(self.FertiliserLUT, 9, self.LandCoverList[loopIndex]) * (1 - self.P_SorpCoeff) / 1000., 0)  # [Mg/ha]
                    self.K_FertiliserApplication2_L[loopIndex] = ifthenelse(self.JulianDay == self.FertDay2_L[loopIndex], lookupscalar(self.FertiliserLUT, 10, self.LandCoverList[loopIndex]) / 1000., 0)  # [Mg/ha]
                if loopIndex == IC:
                    self.N_FertiliserApplication2_L[loopIndex] = ifthenelse(self.LC_IC_bool == 0, 0, ifthenelse(self.JulianDay == self.FertDay2_L[loopIndex], lookupscalar(self.FertiliserLUT, 8, self.LandCoverList[loopIndex]) / 1000., 0))  # [Mg/ha]
                    self.P_FertiliserApplication2_L[loopIndex] = ifthenelse(self.LC_IC_bool == 0, 0, ifthenelse(self.JulianDay == self.FertDay2_L[loopIndex], lookupscalar(self.FertiliserLUT, 9, self.LandCoverList[loopIndex]) * (1 - self.P_SorpCoeff) / 1000., 0))  # [Mg/ha]
                    self.K_FertiliserApplication2_L[loopIndex] = ifthenelse(self.LC_IC_bool == 0, 0, ifthenelse(self.JulianDay == self.FertDay2_L[loopIndex], lookupscalar(self.FertiliserLUT, 10, self.LandCoverList[loopIndex]) / 1000., 0))  # [Mg/ha]
            else:
                self.N_FertiliserApplication2_L[loopIndex] = self.AreaScal * 0
                self.P_FertiliserApplication2_L[loopIndex] = self.AreaScal * 0
                self.K_FertiliserApplication2_L[loopIndex] = self.AreaScal * 0

            if JulianNonSpat in fertDayThreeList:
            # Check again for every pixel, whether it is fertilised today and add amount defined for 1st fertiliser day
                if loopIndex == SC:
                    self.N_FertiliserApplication3_L[loopIndex] = ifthenelse(self.JulianDay == self.FertDay3_L[loopIndex], lookupscalar(self.FertiliserLUT, 13, self.LandCoverList[loopIndex]) / 1000., 0)  # [Mg/ha]
                    self.P_FertiliserApplication3_L[loopIndex] = ifthenelse(self.JulianDay == self.FertDay3_L[loopIndex], lookupscalar(self.FertiliserLUT, 14, self.LandCoverList[loopIndex]) * (1 - self.P_SorpCoeff) / 1000., 0)  # [Mg/ha]
                    self.K_FertiliserApplication3_L[loopIndex] = ifthenelse(self.JulianDay == self.FertDay3_L[loopIndex], lookupscalar(self.FertiliserLUT, 15, self.LandCoverList[loopIndex]) / 1000., 0)  # [Mg/ha]
                if loopIndex == IC:
                    self.N_FertiliserApplication3_L[loopIndex] = ifthenelse(self.LC_IC_bool == 0, 0, ifthenelse(self.JulianDay == self.FertDay3_L[loopIndex], lookupscalar(self.FertiliserLUT, 13, self.LandCoverList[loopIndex]) / 1000., 0))  # [Mg/ha]
                    self.P_FertiliserApplication3_L[loopIndex] = ifthenelse(self.LC_IC_bool == 0, 0, ifthenelse(self.JulianDay == self.FertDay3_L[loopIndex], lookupscalar(self.FertiliserLUT, 14, self.LandCoverList[loopIndex]) * (1 - self.P_SorpCoeff) / 1000., 0))  # [Mg/ha]
                    self.K_FertiliserApplication3_L[loopIndex] = ifthenelse(self.LC_IC_bool == 0, 0, ifthenelse(self.JulianDay == self.FertDay3_L[loopIndex], lookupscalar(self.FertiliserLUT, 15, self.LandCoverList[loopIndex]) / 1000., 0))  # [Mg/ha]
            else:
                self.N_FertiliserApplication3_L[loopIndex] = self.AreaScal * 0
                self.P_FertiliserApplication3_L[loopIndex] = self.AreaScal * 0
                self.K_FertiliserApplication3_L[loopIndex] = self.AreaScal * 0

            if JulianNonSpat in fertDayFourList:
            # Check again for every pixel, whether it is fertilised today and add amount defined for 1st fertiliser day
                if loopIndex == SC:
                    self.N_FertiliserApplication4_L[loopIndex] = ifthenelse(self.JulianDay == self.FertDay4_L[loopIndex], lookupscalar(self.FertiliserLUT, 18, self.LandCoverList[loopIndex]) / 1000., 0)  # [Mg/ha]
                    self.P_FertiliserApplication4_L[loopIndex] = ifthenelse(self.JulianDay == self.FertDay4_L[loopIndex], lookupscalar(self.FertiliserLUT, 19, self.LandCoverList[loopIndex]) * (1 - self.P_SorpCoeff) / 1000., 0)  # [Mg/ha]
                    self.K_FertiliserApplication4_L[loopIndex] = ifthenelse(self.JulianDay == self.FertDay4_L[loopIndex], lookupscalar(self.FertiliserLUT, 20, self.LandCoverList[loopIndex]) / 1000., 0)  # [Mg/ha]
                if loopIndex == IC:
                    self.N_FertiliserApplication4_L[loopIndex] = ifthenelse(self.LC_IC_bool == 0, 0, ifthenelse(self.JulianDay == self.FertDay4_L[loopIndex], lookupscalar(self.FertiliserLUT, 18, self.LandCoverList[loopIndex]) / 1000., 0))  # [Mg/ha]
                    self.P_FertiliserApplication4_L[loopIndex] = ifthenelse(self.LC_IC_bool == 0, 0, ifthenelse(self.JulianDay == self.FertDay4_L[loopIndex], lookupscalar(self.FertiliserLUT, 19, self.LandCoverList[loopIndex]) * (1 - self.P_SorpCoeff) / 1000., 0))  # [Mg/ha]
                    self.K_FertiliserApplication4_L[loopIndex] = ifthenelse(self.LC_IC_bool == 0, 0, ifthenelse(self.JulianDay == self.FertDay4_L[loopIndex], lookupscalar(self.FertiliserLUT, 20, self.LandCoverList[loopIndex]) / 1000., 0))  # [Mg/ha]
            else:
                self.N_FertiliserApplication4_L[loopIndex] = self.AreaScal * 0
                self.P_FertiliserApplication4_L[loopIndex] = self.AreaScal * 0
                self.K_FertiliserApplication4_L[loopIndex] = self.AreaScal * 0

            if JulianNonSpat in fertDayFiveList:
            # Check again for every pixel, whether it is fertilised today and add amount defined for 1st fertiliser day
                if loopIndex == SC:
                    self.N_FertiliserApplication5_L[loopIndex] = ifthenelse(self.JulianDay == self.FertDay5_L[loopIndex], lookupscalar(self.FertiliserLUT, 23, self.LandCoverList[loopIndex]) / 1000., 0)  # [Mg/ha]
                    self.P_FertiliserApplication5_L[loopIndex] = ifthenelse(self.JulianDay == self.FertDay5_L[loopIndex], lookupscalar(self.FertiliserLUT, 24, self.LandCoverList[loopIndex]) * (1 - self.P_SorpCoeff) / 1000., 0)  # [Mg/ha]
                    self.K_FertiliserApplication5_L[loopIndex] = ifthenelse(self.JulianDay == self.FertDay5_L[loopIndex], lookupscalar(self.FertiliserLUT, 25, self.LandCoverList[loopIndex]) / 1000., 0)  # [Mg/ha]
                if loopIndex == IC:
                    self.N_FertiliserApplication5_L[loopIndex] = ifthenelse(self.LC_IC_bool == 0, 0, ifthenelse(self.JulianDay == self.FertDay5_L[loopIndex], lookupscalar(self.FertiliserLUT, 23, self.LandCoverList[loopIndex]) / 1000., 0))  # [Mg/ha]
                    self.P_FertiliserApplication5_L[loopIndex] = ifthenelse(self.LC_IC_bool == 0, 0, ifthenelse(self.JulianDay == self.FertDay5_L[loopIndex], lookupscalar(self.FertiliserLUT, 24, self.LandCoverList[loopIndex]) * (1 - self.P_SorpCoeff) / 1000., 0))  # [Mg/ha]
                    self.K_FertiliserApplication5_L[loopIndex] = ifthenelse(self.LC_IC_bool == 0, 0, ifthenelse(self.JulianDay == self.FertDay5_L[loopIndex], lookupscalar(self.FertiliserLUT, 25, self.LandCoverList[loopIndex]) / 1000., 0))  # [Mg/ha]
            else:
                self.N_FertiliserApplication5_L[loopIndex] = self.AreaScal * 0
                self.P_FertiliserApplication5_L[loopIndex] = self.AreaScal * 0
                self.K_FertiliserApplication5_L[loopIndex] = self.AreaScal * 0

            if JulianNonSpat in fertDaySixList:
            # Check again for every pixel, whether it is fertilised today and add amount defined for 1st fertiliser day
                if loopIndex == SC:
                    self.N_FertiliserApplication6_L[loopIndex] = ifthenelse(self.JulianDay == self.FertDay6_L[loopIndex], lookupscalar(self.FertiliserLUT, 28, self.LandCoverList[loopIndex]) / 1000., 0)  # [Mg/ha]
                    self.P_FertiliserApplication6_L[loopIndex] = ifthenelse(self.JulianDay == self.FertDay6_L[loopIndex], lookupscalar(self.FertiliserLUT, 29, self.LandCoverList[loopIndex]) * (1 - self.P_SorpCoeff) / 1000., 0)  # [Mg/ha]
                    self.K_FertiliserApplication6_L[loopIndex] = ifthenelse(self.JulianDay == self.FertDay6_L[loopIndex], lookupscalar(self.FertiliserLUT, 30, self.LandCoverList[loopIndex]) / 1000., 0)  # [Mg/ha]
                if loopIndex == IC:
                    self.N_FertiliserApplication6_L[loopIndex] = ifthenelse(self.LC_IC_bool == 0, 0, ifthenelse(self.JulianDay == self.FertDay6_L[loopIndex], lookupscalar(self.FertiliserLUT, 28, self.LandCoverList[loopIndex]) / 1000., 0))  # [Mg/ha]
                    self.P_FertiliserApplication6_L[loopIndex] = ifthenelse(self.LC_IC_bool == 0, 0, ifthenelse(self.JulianDay == self.FertDay6_L[loopIndex], lookupscalar(self.FertiliserLUT, 29, self.LandCoverList[loopIndex]) * (1 - self.P_SorpCoeff) / 1000., 0))  # [Mg/ha]
                    self.K_FertiliserApplication6_L[loopIndex] = ifthenelse(self.LC_IC_bool == 0, 0, ifthenelse(self.JulianDay == self.FertDay6_L[loopIndex], lookupscalar(self.FertiliserLUT, 30, self.LandCoverList[loopIndex]) / 1000., 0))  # [Mg/ha]
            else:
                self.N_FertiliserApplication6_L[loopIndex] = self.AreaScal * 0
                self.P_FertiliserApplication6_L[loopIndex] = self.AreaScal * 0
                self.K_FertiliserApplication6_L[loopIndex] = self.AreaScal * 0


            # ------ Manure inputs, metabolic and structural----------------------------------------------
            manDayOne = pcr2numpy(self.ManDay1_L[loopIndex], -9999)
            uniqueValues = np.unique(manDayOne)
            manDayOneList = list(uniqueValues)
            if JulianNonSpat in manDayOneList:
            # Check again for every pixel, whether it is fertilised today and add amount defined for 1st fertiliser day
                if loopIndex == SC:
                    self.ManureApp1_DM_L[loopIndex] = ifthenelse(self.JulianDay == self.ManDay1_L[loopIndex], lookupscalar(self.ManureLUT, 2, self.LandCoverList[loopIndex]) / 1000., 0)  # [Mg/ha]
                    # self.report(self.ManureApp1_DM_L[loopIndex], "ManDM1SC")
                    self.ManureApp1_C_L[loopIndex] = self.ManureApp1_DM_L[loopIndex] * lookupscalar(self.ManureLUT, 3, self.LandCoverList[loopIndex])  # Mg/ha
                    self.ManureApp1_N_Conc_L[loopIndex] = lookupscalar(self.ManureLUT, 4, self.LandCoverList[loopIndex])  # []
                    self.ManureApp1_N_L[loopIndex] = self.ManureApp1_DM_L[loopIndex] * self.ManureApp1_N_Conc_L[loopIndex]  # [Mg/ha]
                    self.ManureApp1_P_L[loopIndex] = self.ManureApp1_DM_L[loopIndex] * lookupscalar(self.ManureLUT, 5, self.LandCoverList[loopIndex])  # Mg/ha
                    self.ManureApp1_K_L[loopIndex] = self.ManureApp1_DM_L[loopIndex] * lookupscalar(self.ManureLUT, 6, self.LandCoverList[loopIndex])  # Mg/ha
                    self.ManureApp1_Lignin_Conc_L[loopIndex] = lookupscalar(self.ManureLUT, 7, self.LandCoverList[loopIndex])  # []
                    # Not used later on:
                    self.ManureApp1_PP_L[loopIndex] = self.ManureApp1_DM_L[loopIndex] * lookupscalar(self.ManureLUT, 8, self.LandCoverList[loopIndex])  # Mg/ha
                    # self.report(self.ManureApp1_PP_L[loopIndex], "ManA1OS")

                    self.ManureApp1_MetabShare_L[loopIndex] = ifthenelse(self.ManureApp1_N_Conc_L[loopIndex] == 0, 0, max(0, min(1, 0.85 - 0.018 * self.ManureApp1_Lignin_Conc_L[loopIndex] / self.ManureApp1_N_Conc_L[loopIndex])))  # []
                    # self.report(self.ManureApp1_MetabShare_L[loopIndex], "MA1MSSC")
                    self.ManureApp1_Metab_C_L[loopIndex] = self.ManureApp1_MetabShare_L[loopIndex] * self.ManureApp1_C_L[loopIndex]
                    self.ManureApp1_Struc_C_L[loopIndex] = self.ManureApp1_C_L[loopIndex] - self.ManureApp1_Metab_C_L[loopIndex]  # [Mg/ha]
                    self.ManureApp1_Struc_N_L[loopIndex] = self.ManureApp1_Struc_C_L[loopIndex] / self.CN_Struc  # [Mg/ha]
                    # self.report(self.ManureApp1_Struc_N_L[loopIndex], "MA1SNSC")
                    self.ManureApp1_Metab_N_L[loopIndex] = max(0.0001, self.ManureApp1_N_L[loopIndex] - self.ManureApp1_Struc_N_L[loopIndex])  # [Mg/ha]
                    # self.report(self.ManureApp1_Metab_N_L[loopIndex], "MA1MNSC")
                    self.ManureApp1_Struc_P_L[loopIndex] = self.ManureApp1_Struc_C_L[loopIndex] / self.CP_Struc  # [Mg/ha]
                    # self.report(self.ManureApp1_Struc_P_L[loopIndex], "MA1SPSC")
                    self.ManureApp1_Metab_P_L[loopIndex] = max(0, self.ManureApp1_P_L[loopIndex] - self.ManureApp1_Struc_P_L[loopIndex])  # [Mg/ha]
                    # self.report(self.ManureApp1_Metab_P_L[loopIndex], "MA1MPSC")

                if loopIndex == IC:
                    self.ManureApp1_DM_L[loopIndex] = ifthenelse(self.LC_IC_bool == 0, 0, ifthenelse(self.JulianDay == self.ManDay1_L[loopIndex], lookupscalar(self.ManureLUT, 2, self.LandCoverList[loopIndex]) / 1000., 0))  # [Mg/ha]
                    self.ManureApp1_C_L[loopIndex] = ifthenelse(self.LC_IC_bool == 0, 0, self.ManureApp1_DM_L[loopIndex] * lookupscalar(self.ManureLUT, 3, self.LandCoverList[loopIndex]))  # Mg/ha
                    self.ManureApp1_N_Conc_L[loopIndex] = ifthenelse(self.LC_IC_bool == 0, 0, lookupscalar(self.ManureLUT, 4, self.LandCoverList[loopIndex]))  # []
                    self.ManureApp1_N_L[loopIndex] = ifthenelse(self.LC_IC_bool == 0, 0, self.ManureApp1_DM_L[loopIndex] * self.ManureApp1_N_Conc_L[loopIndex])  # [Mg/ha]
                    self.ManureApp1_P_L[loopIndex] = ifthenelse(self.LC_IC_bool == 0, 0, self.ManureApp1_DM_L[loopIndex] * lookupscalar(self.ManureLUT, 5, self.LandCoverList[loopIndex]))  # Mg/ha
                    self.ManureApp1_K_L[loopIndex] = ifthenelse(self.LC_IC_bool == 0, 0, self.ManureApp1_DM_L[loopIndex] * lookupscalar(self.ManureLUT, 6, self.LandCoverList[loopIndex]))  # Mg/ha
                    self.ManureApp1_Lignin_Conc_L[loopIndex] = ifthenelse(self.LC_IC_bool == 0, 0, lookupscalar(self.ManureLUT, 7, self.LandCoverList[loopIndex]))  # []
                    self.ManureApp1_PP_L[loopIndex] = ifthenelse(self.LC_IC_bool == 0, 0, self.ManureApp1_DM_L[loopIndex] * lookupscalar(self.ManureLUT, 8, self.LandCoverList[loopIndex]))  # Mg/ha

                    self.ManureApp1_MetabShare_L[loopIndex] = ifthenelse(self.ManureApp1_N_Conc_L[loopIndex] == 0, 0, max(0, min(1, 0.85 - 0.018 * self.ManureApp1_Lignin_Conc_L[loopIndex] / self.ManureApp1_N_Conc_L[loopIndex])))  # []
                    self.ManureApp1_Metab_C_L[loopIndex] = self.ManureApp1_MetabShare_L[loopIndex] * self.ManureApp1_C_L[loopIndex]
                    # self.report(self.ManureApp1_Metab_C_L[loopIndex], "ManAMC")
                    self.ManureApp1_Struc_C_L[loopIndex] = self.ManureApp1_C_L[loopIndex] - self.ManureApp1_Metab_C_L[loopIndex]  # [Mg/ha]
                    self.ManureApp1_Struc_N_L[loopIndex] = self.ManureApp1_Struc_C_L[loopIndex] / self.CN_Struc  # [Mg/ha]
                    self.ManureApp1_Metab_N_L[loopIndex] = max(0.0001, self.ManureApp1_N_L[loopIndex] - self.ManureApp1_Struc_N_L[loopIndex])  # [Mg/ha]
                    self.ManureApp1_Struc_P_L[loopIndex] = self.ManureApp1_Struc_C_L[loopIndex] / self.CP_Struc  # [Mg/ha]
                    self.ManureApp1_Metab_P_L[loopIndex] = max(0, self.ManureApp1_P_L[loopIndex] - self.ManureApp1_Struc_P_L[loopIndex])  # [Mg/ha]

            else:
                self.ManureApp1_Metab_C_L[loopIndex] = self.AreaScal * 0
                self.ManureApp1_Struc_C_L[loopIndex] = self.AreaScal * 0
                self.ManureApp1_Struc_N_L[loopIndex] = self.AreaScal * 0
                self.ManureApp1_Metab_N_L[loopIndex] = self.AreaScal * 0
                self.ManureApp1_Struc_P_L[loopIndex] = self.AreaScal * 0
                self.ManureApp1_Metab_P_L[loopIndex] = self.AreaScal * 0
                self.ManureApp1_K_L[loopIndex] = self.AreaScal * 0

            manDayTwo = pcr2numpy(self.ManDay2_L[loopIndex], -9999)
            uniqueValues = np.unique(manDayTwo)
            manDayTwoList = list(uniqueValues)
            if JulianNonSpat in manDayTwoList:
                if loopIndex == SC:
                    self.ManureApp2_DM_L[loopIndex] = ifthenelse(self.JulianDay == self.ManDay2_L[loopIndex], lookupscalar(self.ManureLUT, 10, self.LandCoverList[loopIndex]) / 1000., 0)  # [Mg/ha]
                    self.ManureApp2_C_L[loopIndex] = self.ManureApp2_DM_L[loopIndex] * lookupscalar(self.ManureLUT, 11, self.LandCoverList[loopIndex])  # Mg/ha
                    self.ManureApp2_N_Conc_L[loopIndex] = lookupscalar(self.ManureLUT, 12, self.LandCoverList[loopIndex])  # []
                    self.ManureApp2_N_L[loopIndex] = self.ManureApp2_DM_L[loopIndex] * self.ManureApp2_N_Conc_L[loopIndex]  # [Mg/ha]
                    self.ManureApp2_P_L[loopIndex] = self.ManureApp2_DM_L[loopIndex] * lookupscalar(self.ManureLUT, 13, self.LandCoverList[loopIndex])  # Mg/ha
                    self.ManureApp2_K_L[loopIndex] = self.ManureApp2_DM_L[loopIndex] * lookupscalar(self.ManureLUT, 14, self.LandCoverList[loopIndex])  # Mg/ha
                    self.ManureApp2_Lignin_Conc_L[loopIndex] = lookupscalar(self.ManureLUT, 15, self.LandCoverList[loopIndex])  # []
                    self.ManureApp2_PP_L[loopIndex] = self.ManureApp2_DM_L[loopIndex] * lookupscalar(self.ManureLUT, 16, self.LandCoverList[loopIndex])  # Mg/ha


                    # self.ManureApp2_MetabShare_L[loopIndex] = ifthenelse(self.ManureApp2_N_Conc_L[loopIndex] == 0, 0, max(0, min(1, 0.85 - 0.018 * self.ManureApp2_Lignin_Conc_L[loopIndex] / self.ManureApp2_N_Conc_L[loopIndex])))    # []
                    # self.ManureApp2_Metab_C_L[loopIndex] = self.ManureApp2_MetabShare_L[loopIndex] * self.ManureApp2_C_L[loopIndex]
                    # self.ManureApp2_Struc_C_L[loopIndex] = self.ManureApp2_C_L[loopIndex] - self.ManureApp2_Metab_C_L[loopIndex]    # [Mg/ha]
                    # self.ManureApp2_Struc_N_L[loopIndex] = self.ManureApp2_Struc_C_L[loopIndex] / self.CN_Struc  # [Mg/ha]
                    # self.ManureApp2_Metab_N_L[loopIndex] = max(0.0001, self.ManureApp2_N_L[loopIndex] - self.ManureApp2_Struc_N_L[loopIndex])     # [Mg/ha]
                    # self.ManureApp2_Struc_P_L[loopIndex] = self.ManureApp2_Struc_C_L[loopIndex] / self.CP_Struc  # [Mg/ha]
                    # self.ManureApp2_Metab_P_L[loopIndex] = max(0, self.ManureApp2_P_L[loopIndex] - self.ManureApp2_Struc_P_L[loopIndex])    # [Mg/ha]


                if loopIndex == IC:
                    self.ManureApp2_DM_L[loopIndex] = ifthenelse(self.LC_IC_bool == 0, 0, ifthenelse(self.JulianDay == self.ManDay2_L[loopIndex], lookupscalar(self.ManureLUT, 10, self.LandCoverList[loopIndex]) / 1000., 0))  # [Mg/ha]
                    self.ManureApp2_C_L[loopIndex] = ifthenelse(self.LC_IC_bool == 0, 0, self.ManureApp2_DM_L[loopIndex] * lookupscalar(self.ManureLUT, 11, self.LandCoverList[loopIndex]))  # Mg/ha
                    self.ManureApp2_N_Conc_L[loopIndex] = ifthenelse(self.LC_IC_bool == 0, 0, lookupscalar(self.ManureLUT, 12, self.LandCoverList[loopIndex]))  # []
                    self.ManureApp2_N_L[loopIndex] = ifthenelse(self.LC_IC_bool == 0, 0, self.ManureApp2_DM_L[loopIndex] * self.ManureApp2_N_Conc_L[loopIndex])  # [Mg/ha]
                    self.ManureApp2_P_L[loopIndex] = ifthenelse(self.LC_IC_bool == 0, 0, self.ManureApp2_DM_L[loopIndex] * lookupscalar(self.ManureLUT, 13, self.LandCoverList[loopIndex]))  # Mg/ha
                    self.ManureApp2_K_L[loopIndex] = ifthenelse(self.LC_IC_bool == 0, 0, self.ManureApp2_DM_L[loopIndex] * lookupscalar(self.ManureLUT, 14, self.LandCoverList[loopIndex]))  # Mg/ha
                    self.ManureApp2_Lignin_Conc_L[loopIndex] = ifthenelse(self.LC_IC_bool == 0, 0, lookupscalar(self.ManureLUT, 15, self.LandCoverList[loopIndex]))  # []
                    self.ManureApp2_PP_L[loopIndex] = ifthenelse(self.LC_IC_bool == 0, 0, self.ManureApp2_DM_L[loopIndex] * lookupscalar(self.ManureLUT, 16, self.LandCoverList[loopIndex]))  # Mg/ha

                self.ManureApp2_MetabShare_L[loopIndex] = ifthenelse(self.ManureApp2_N_Conc_L[loopIndex] == 0, 0, max(0, min(1, 0.85 - 0.018 * self.ManureApp2_Lignin_Conc_L[loopIndex] / self.ManureApp2_N_Conc_L[loopIndex])))  # []
                self.ManureApp2_Metab_C_L[loopIndex] = self.ManureApp2_MetabShare_L[loopIndex] * self.ManureApp2_C_L[loopIndex]
                self.ManureApp2_Struc_C_L[loopIndex] = self.ManureApp2_C_L[loopIndex] - self.ManureApp2_Metab_C_L[loopIndex]  # [Mg/ha]
                self.ManureApp2_Struc_N_L[loopIndex] = self.ManureApp2_Struc_C_L[loopIndex] / self.CN_Struc  # [Mg/ha]
                self.ManureApp2_Metab_N_L[loopIndex] = max(0.0001, self.ManureApp2_N_L[loopIndex] - self.ManureApp2_Struc_N_L[loopIndex])  # [Mg/ha]
                self.ManureApp2_Struc_P_L[loopIndex] = self.ManureApp2_Struc_C_L[loopIndex] / self.CP_Struc  # [Mg/ha]
                self.ManureApp2_Metab_P_L[loopIndex] = max(0, self.ManureApp2_P_L[loopIndex] - self.ManureApp2_Struc_P_L[loopIndex])  # [Mg/ha]
            else:
                self.ManureApp2_Metab_C_L[loopIndex] = self.AreaScal * 0
                self.ManureApp2_Struc_C_L[loopIndex] = self.AreaScal * 0
                self.ManureApp2_Struc_N_L[loopIndex] = self.AreaScal * 0
                self.ManureApp2_Metab_N_L[loopIndex] = self.AreaScal * 0
                self.ManureApp2_Struc_P_L[loopIndex] = self.AreaScal * 0
                self.ManureApp2_Metab_P_L[loopIndex] = self.AreaScal * 0
                self.ManureApp2_K_L[loopIndex] = self.AreaScal * 0

            manDayThree = pcr2numpy(self.ManDay3_L[loopIndex], -9999)
            uniqueValues = np.unique(manDayThree)
            manDayThreeList = list(uniqueValues)
            if JulianNonSpat in manDayThreeList:
                if loopIndex == SC:
                    self.ManureApp3_DM_L[loopIndex] = ifthenelse(self.JulianDay == self.ManDay3_L[loopIndex], lookupscalar(self.ManureLUT, 18, self.LandCoverList[loopIndex]) / 1000., 0)  # [Mg/ha]
                    self.ManureApp3_C_L[loopIndex] = self.ManureApp3_DM_L[loopIndex] * lookupscalar(self.ManureLUT, 19, self.LandCoverList[loopIndex])  # Mg/ha
                    self.ManureApp3_N_Conc_L[loopIndex] = lookupscalar(self.ManureLUT, 20, self.LandCoverList[loopIndex])  # []
                    self.ManureApp3_N_L[loopIndex] = self.ManureApp3_DM_L[loopIndex] * self.ManureApp3_N_Conc_L[loopIndex]  # [Mg/ha]
                    self.ManureApp3_P_L[loopIndex] = self.ManureApp3_DM_L[loopIndex] * lookupscalar(self.ManureLUT, 21, self.LandCoverList[loopIndex])  # Mg/ha
                    self.ManureApp3_K_L[loopIndex] = self.ManureApp3_DM_L[loopIndex] * lookupscalar(self.ManureLUT, 22, self.LandCoverList[loopIndex])  # Mg/ha
                    self.ManureApp3_Lignin_Conc_L[loopIndex] = lookupscalar(self.ManureLUT, 23, self.LandCoverList[loopIndex])  # []
                    self.ManureApp3_PP_L[loopIndex] = self.ManureApp3_DM_L[loopIndex] * lookupscalar(self.ManureLUT, 24, self.LandCoverList[loopIndex])  # Mg/ha

                    #===========================================================
                    # self.ManureApp3_MetabShare_L[loopIndex] = ifthenelse(self.ManureApp3_N_Conc_L[loopIndex] == 0, 0, max(0, min(1, 0.85 - 0.018 * self.ManureApp3_Lignin_Conc_L[loopIndex] / self.ManureApp3_N_Conc_L[loopIndex])))    # []
                    # self.ManureApp3_Metab_C_L[loopIndex] = self.ManureApp3_MetabShare_L[loopIndex] * self.ManureApp3_C_L[loopIndex]
                    # self.ManureApp3_Struc_C_L[loopIndex] = self.ManureApp3_C_L[loopIndex] - self.ManureApp3_Metab_C_L[loopIndex]    # [Mg/ha]
                    # self.ManureApp3_Struc_N_L[loopIndex] = self.ManureApp3_Struc_C_L[loopIndex] / self.CN_Struc  # [Mg/ha]
                    # self.ManureApp3_Metab_N_L[loopIndex] = max(0.0001, self.ManureApp3_N_L[loopIndex] - self.ManureApp3_Struc_N_L[loopIndex])     # [Mg/ha]
                    # self.ManureApp3_Struc_P_L[loopIndex] = self.ManureApp3_Struc_C_L[loopIndex] / self.CP_Struc  # [Mg/ha]
                    # self.ManureApp3_Metab_P_L[loopIndex] = max(0, self.ManureApp3_P_L[loopIndex] - self.ManureApp3_Struc_P_L[loopIndex])    # [Mg/ha]
                    #===========================================================

                if loopIndex == IC:
                    self.ManureApp3_DM_L[loopIndex] = ifthenelse(self.LC_IC_bool == 0, 0, ifthenelse(self.JulianDay == self.ManDay3_L[loopIndex], lookupscalar(self.ManureLUT, 18, self.LandCoverList[loopIndex]) / 1000., 0))  # [Mg/ha]
                    self.ManureApp3_C_L[loopIndex] = ifthenelse(self.LC_IC_bool == 0, 0, self.ManureApp3_DM_L[loopIndex] * lookupscalar(self.ManureLUT, 19, self.LandCoverList[loopIndex]))  # Mg/ha
                    self.ManureApp3_N_Conc_L[loopIndex] = ifthenelse(self.LC_IC_bool == 0, 0, lookupscalar(self.ManureLUT, 20, self.LandCoverList[loopIndex]))  # []
                    self.ManureApp3_N_L[loopIndex] = ifthenelse(self.LC_IC_bool == 0, 0, self.ManureApp3_DM_L[loopIndex] * self.ManureApp3_N_Conc_L[loopIndex])  # [Mg/ha]
                    self.ManureApp3_P_L[loopIndex] = ifthenelse(self.LC_IC_bool == 0, 0, self.ManureApp3_DM_L[loopIndex] * lookupscalar(self.ManureLUT, 21, self.LandCoverList[loopIndex]))  # Mg/ha
                    self.ManureApp3_K_L[loopIndex] = ifthenelse(self.LC_IC_bool == 0, 0, self.ManureApp3_DM_L[loopIndex] * lookupscalar(self.ManureLUT, 22, self.LandCoverList[loopIndex]))  # Mg/ha
                    self.ManureApp3_Lignin_Conc_L[loopIndex] = ifthenelse(self.LC_IC_bool == 0, 0, lookupscalar(self.ManureLUT, 23, self.LandCoverList[loopIndex]))  # []
                    self.ManureApp3_PP_L[loopIndex] = ifthenelse(self.LC_IC_bool == 0, 0, self.ManureApp3_DM_L[loopIndex] * lookupscalar(self.ManureLUT, 24, self.LandCoverList[loopIndex]))  # Mg/ha

                self.ManureApp3_MetabShare_L[loopIndex] = ifthenelse(self.ManureApp3_N_Conc_L[loopIndex] == 0, 0, max(0, min(1, 0.85 - 0.018 * self.ManureApp3_Lignin_Conc_L[loopIndex] / self.ManureApp3_N_Conc_L[loopIndex])))  # []
                self.ManureApp3_Metab_C_L[loopIndex] = self.ManureApp3_MetabShare_L[loopIndex] * self.ManureApp3_C_L[loopIndex]
                self.ManureApp3_Struc_C_L[loopIndex] = self.ManureApp3_C_L[loopIndex] - self.ManureApp3_Metab_C_L[loopIndex]  # [Mg/ha]
                self.ManureApp3_Struc_N_L[loopIndex] = self.ManureApp3_Struc_C_L[loopIndex] / self.CN_Struc  # [Mg/ha]
                self.ManureApp3_Metab_N_L[loopIndex] = max(0.0001, self.ManureApp3_N_L[loopIndex] - self.ManureApp3_Struc_N_L[loopIndex])  # [Mg/ha]
                self.ManureApp3_Struc_P_L[loopIndex] = self.ManureApp3_Struc_C_L[loopIndex] / self.CP_Struc  # [Mg/ha]
                self.ManureApp3_Metab_P_L[loopIndex] = max(0, self.ManureApp3_P_L[loopIndex] - self.ManureApp3_Struc_P_L[loopIndex])  # [Mg/ha]
            else:
                self.ManureApp3_Metab_C_L[loopIndex] = self.AreaScal * 0
                self.ManureApp3_Struc_C_L[loopIndex] = self.AreaScal * 0
                self.ManureApp3_Struc_N_L[loopIndex] = self.AreaScal * 0
                self.ManureApp3_Metab_N_L[loopIndex] = self.AreaScal * 0
                self.ManureApp3_Struc_P_L[loopIndex] = self.AreaScal * 0
                self.ManureApp3_Metab_P_L[loopIndex] = self.AreaScal * 0
                self.ManureApp3_K_L[loopIndex] = self.AreaScal * 0

        if self.IntercropModuleOn == 1:
            self.N_FertiliserApplication1 = self.N_FertiliserApplication1_L[SC] + ifthenelse(self.LC_IC_bool != 0, self.N_FertiliserApplication1_L[IC], 0)
            self.N_FertiliserApplication2 = self.N_FertiliserApplication2_L[SC] + ifthenelse(self.LC_IC_bool != 0, self.N_FertiliserApplication2_L[IC], 0)
            self.N_FertiliserApplication3 = self.N_FertiliserApplication3_L[SC] + ifthenelse(self.LC_IC_bool != 0, self.N_FertiliserApplication3_L[IC], 0)
            self.N_FertiliserApplication4 = self.N_FertiliserApplication4_L[SC] + ifthenelse(self.LC_IC_bool != 0, self.N_FertiliserApplication4_L[IC], 0)
            self.N_FertiliserApplication5 = self.N_FertiliserApplication5_L[SC] + ifthenelse(self.LC_IC_bool != 0, self.N_FertiliserApplication5_L[IC], 0)
            self.N_FertiliserApplication6 = self.N_FertiliserApplication6_L[SC] + ifthenelse(self.LC_IC_bool != 0, self.N_FertiliserApplication6_L[IC], 0)

            self.P_FertiliserApplication1 = self.P_FertiliserApplication1_L[SC] + ifthenelse(self.LC_IC_bool != 0, self.P_FertiliserApplication1_L[IC], 0)
            self.P_FertiliserApplication2 = self.P_FertiliserApplication2_L[SC] + ifthenelse(self.LC_IC_bool != 0, self.P_FertiliserApplication2_L[IC], 0)
            self.P_FertiliserApplication3 = self.P_FertiliserApplication3_L[SC] + ifthenelse(self.LC_IC_bool != 0, self.P_FertiliserApplication3_L[IC], 0)
            self.P_FertiliserApplication4 = self.P_FertiliserApplication4_L[SC] + ifthenelse(self.LC_IC_bool != 0, self.P_FertiliserApplication4_L[IC], 0)
            self.P_FertiliserApplication5 = self.P_FertiliserApplication5_L[SC] + ifthenelse(self.LC_IC_bool != 0, self.P_FertiliserApplication5_L[IC], 0)
            self.P_FertiliserApplication6 = self.P_FertiliserApplication6_L[SC] + ifthenelse(self.LC_IC_bool != 0, self.P_FertiliserApplication6_L[IC], 0)

            self.K_FertiliserApplication1 = self.K_FertiliserApplication1_L[SC] + ifthenelse(self.LC_IC_bool != 0, self.K_FertiliserApplication1_L[IC], 0)
            self.K_FertiliserApplication2 = self.K_FertiliserApplication2_L[SC] + ifthenelse(self.LC_IC_bool != 0, self.K_FertiliserApplication2_L[IC], 0)
            self.K_FertiliserApplication3 = self.K_FertiliserApplication3_L[SC] + ifthenelse(self.LC_IC_bool != 0, self.K_FertiliserApplication3_L[IC], 0)
            self.K_FertiliserApplication4 = self.K_FertiliserApplication4_L[SC] + ifthenelse(self.LC_IC_bool != 0, self.K_FertiliserApplication4_L[IC], 0)
            self.K_FertiliserApplication5 = self.K_FertiliserApplication5_L[SC] + ifthenelse(self.LC_IC_bool != 0, self.K_FertiliserApplication5_L[IC], 0)
            self.K_FertiliserApplication6 = self.K_FertiliserApplication6_L[SC] + ifthenelse(self.LC_IC_bool != 0, self.K_FertiliserApplication6_L[IC], 0)

        else:
            self.N_FertiliserApplication1 = self.N_FertiliserApplication1_L[SC]
            self.N_FertiliserApplication2 = self.N_FertiliserApplication2_L[SC]
            self.N_FertiliserApplication3 = self.N_FertiliserApplication3_L[SC]
            self.N_FertiliserApplication4 = self.N_FertiliserApplication4_L[SC]
            self.N_FertiliserApplication5 = self.N_FertiliserApplication5_L[SC]
            self.N_FertiliserApplication6 = self.N_FertiliserApplication6_L[SC]

            self.P_FertiliserApplication1 = self.P_FertiliserApplication1_L[SC]
            self.P_FertiliserApplication2 = self.P_FertiliserApplication2_L[SC]
            self.P_FertiliserApplication3 = self.P_FertiliserApplication3_L[SC]
            self.P_FertiliserApplication4 = self.P_FertiliserApplication4_L[SC]
            self.P_FertiliserApplication5 = self.P_FertiliserApplication5_L[SC]
            self.P_FertiliserApplication6 = self.P_FertiliserApplication6_L[SC]

            self.K_FertiliserApplication1 = self.K_FertiliserApplication1_L[SC]
            self.K_FertiliserApplication2 = self.K_FertiliserApplication2_L[SC]
            self.K_FertiliserApplication3 = self.K_FertiliserApplication3_L[SC]
            self.K_FertiliserApplication4 = self.K_FertiliserApplication4_L[SC]
            self.K_FertiliserApplication5 = self.K_FertiliserApplication5_L[SC]
            self.K_FertiliserApplication6 = self.K_FertiliserApplication6_L[SC]
        #=======================================================================
        # self.N_Fert_Cum = self.N_Fert_Cum + self.N_FertiliserApplication1 + self.N_FertiliserApplication2 + self.N_FertiliserApplication3 + self.N_FertiliserApplication4 + self.N_FertiliserApplication5 + self.N_FertiliserApplication6
        # self.P_Fert_Cum = self.P_Fert_Cum + self.P_FertiliserApplication1 + self.P_FertiliserApplication2 + self.P_FertiliserApplication3 + self.P_FertiliserApplication4 + self.P_FertiliserApplication5 + self.P_FertiliserApplication6
        # self.K_Fert_Cum = self.K_Fert_Cum + self.K_FertiliserApplication1 + self.K_FertiliserApplication2 + self.K_FertiliserApplication3 + self.K_FertiliserApplication4 + self.K_FertiliserApplication5 + self.K_FertiliserApplication6
        #=======================================================================

        # §§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§
        # §§§§§§ LAND COVERS and PLANT GROWTH §§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§
        # §§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§

        for loopIndex in range(self.IC_rounds):
            # ------ Plant parameters  --------------------------------------------------------
            if loopIndex == SC:
                PlantDay1SC = pcr2numpy(self.PlantingDay1_L[SC], -9999)
                PlantDay2SC = pcr2numpy(self.PlantingDay2_L[SC], -9999)
                PlantDay1SCList = list(np.unique(PlantDay1SC))
                PlantDay2SCList = list(np.unique(PlantDay2SC))
                allPlantDaysList = (sorted(set(PlantDay1SCList + PlantDay2SCList))[2:])
                if self.currentTimeStep() == 1:
                    print("Planting days are on days %s" % allPlantDaysList)

            if loopIndex == IC:
                PlantDay1IC = pcr2numpy(self.PlantingDay1_L[IC], -9999)
                PlantDay2IC = pcr2numpy(self.PlantingDay1_L[IC], -9999)
                PlantDay1ICList = list(np.unique(PlantDay1IC))
                PlantDay2ICList = list(np.unique(PlantDay2IC))
                allPlantDaysList = (sorted(set(PlantDay1SCList + PlantDay2SCList + PlantDay1ICList + PlantDay2ICList))[2:])
                if self.currentTimeStep() == 1:
                    print("Planting days are on days %s" % allPlantDaysList)
        for loopIndex in range(self.IC_rounds):
            # ------ Plant parameters  --------------------------------------------------------
            # This section assigns parameters of a second crop to land uses, if a second crop is planted (this is checked on every PlantDay)
            # PlantParameters springt nur am PlantingDay 2 um und fällt am folgenden Tag gleich wieder zurück (in SC wie auch IC). Das ist aber OK, weil Parameter, die von Second crop betroffen sind nach dem  Planting day 2 so stehen bleiben bis zum nächstsen Planting day 1.
            self.PlantParameters_L[loopIndex] = ifthenelse(self.JulianDay == 1, self.LandCoverList[loopIndex],\
            ifthenelse(self.JulianDay == self.PlantingDay2_L[loopIndex], self.SecondCrop_L[loopIndex], self.PlantParameters_L[loopIndex]))

            if JulianNonSpat in allPlantDaysList:
                # print("Somewhere is planting day today")
                self.Terrestrial_L[loopIndex] = lookupscalar(self.ManagementLUT, 11, self.PlantParameters_L[loopIndex])  # []
                self.SlashingDay_L[loopIndex] = lookupscalar(self.ManagementLUT, 16, self.PlantParameters_L[loopIndex])  # [] Julian
                self.Annual_L[loopIndex] = lookupscalar(self.ManagementLUT, 1, self.PlantParameters_L[loopIndex])  # []
                self.CovEffLitter_L[loopIndex] = lookupscalar(self.PlantImpactLUT, 1, self.PlantParameters_L[loopIndex])  # Cover efficiency of litter layer
                # self.BDBDRefVeg_L[loopIndex] = lookupscalar(self.PlantImpactLUT, 2, self.PlantParameters_L[loopIndex])  # []
                self.LAIcrit_L[loopIndex] = max(0.01, lookupscalar(self.LandcoverLUT, 2, self.PlantParameters_L[loopIndex]))
                # Original: self.LAIcrit_L[loopIndex] = max(0.01, lookupscalar(self.LandcoverLUT, 2, self.LandCoverList[loopIndex]))
                self.rootSysDepthMax_L[loopIndex] = min(self.SoilDepth, lookupscalar(self.LandcoverLUT, 3, self.PlantParameters_L[loopIndex]))
                # self.report(self.rootSysDepthMax_L[loopIndex], "rootd")
# WArum kein update?
                # self.fineRWD_L[loopIndex] = lookupscalar(self.LandcoverLUT, 5, self.PlantParameters_L[loopIndex])
                # self.report(self.fineRWD_L[loopIndex], "finerwd")       # OK
                self.rootSysShape_L[loopIndex] = ifthenelse(self.rootSysDepthMax_L[loopIndex] == 0, 0.5, self.rootSysRadMax_L[loopIndex] / self.rootSysDepthMax_L[loopIndex])  # Genetic root system shape (e.g. tap root, shallow rooting) # [cm / cm]
# WArum kein update?
                # self.rootSysShape_L[loopIndex] = lookupscalar(self.LandcoverLUT, 5, self.PlantParameters_L[loopIndex]) # [] radius / depth
                # self.report(self.rootSysShape_L[loopIndex], "rootshap")
                self.NFixRatio_L[loopIndex] = lookupscalar(self.LandcoverLUT, 6, self.PlantParameters_L[loopIndex])
                # self.report(self.NFixRatio_L[loopIndex], "nfixrat")  # Aussetzer bei 200, dann wieder OK ab 201
                self.kC_L[loopIndex] = lookupscalar(self.LandcoverLUT, 7, self.PlantParameters_L[loopIndex])
                # self.report(self.kC_L[loopIndex], "kc")
                self.CropDrought_L[loopIndex] = lookupscalar(self.LandcoverLUT, 8, self.PlantParameters_L[loopIndex])
                # self.report(self.CropDrought_L[loopIndex], "cropdrou")
                self.WUE_L[loopIndex] = lookupscalar(self.LandcoverLUT, 9, self.PlantParameters_L[loopIndex])
                # self.report(self.WUE_L[loopIndex], "wue")
                self.TDbase_L[loopIndex] = lookupscalar(self.LandcoverLUT, 10, self.PlantParameters_L[loopIndex])
                # self.report(self.TDbase_L[loopIndex], "tdbase")
                self.Toptlow_L[loopIndex] = lookupscalar(self.LandcoverLUT, 11, self.PlantParameters_L[loopIndex])  # optimal lower Temperature for self.AMD_L[loopIndex]
                # self.report(self.Toptlow_L[loopIndex], "toptlow")
                self.TDmax1_L[loopIndex] = lookupscalar(self.LandcoverLUT, 12, self.PlantParameters_L[loopIndex])
                # self.report(self.TDmax1_L[loopIndex], "tdmax1")
                self.TDmax2_L[loopIndex] = lookupscalar(self.LandcoverLUT, 13, self.PlantParameters_L[loopIndex])
                # self.report(self.TDmax2_L[loopIndex], "tdmax2")
                self.DD2Flower_L[loopIndex] = lookupscalar(self.LandcoverLUT, 14, self.PlantParameters_L[loopIndex])
                # self.report(self.DD2Flower_L[loopIndex], "dd2flow")     # OK
                self.DD2Harvest_L[loopIndex] = lookupscalar(self.LandcoverLUT, 15, self.PlantParameters_L[loopIndex])
                # self.report(self.DD2Harvest_L[loopIndex], "dd2harv")
                self.Day1stFlower_L[loopIndex] = lookupscalar(self.LandcoverLUT, 16, self.PlantParameters_L[loopIndex])
                # self.report(self.Day1stFlower_L[loopIndex], "day1flow")
                self.StartFlowPer_L[loopIndex] = lookupscalar(self.LandcoverLUT, 17, self.PlantParameters_L[loopIndex])
                # self.report(self.StartFlowPer_L[loopIndex], "starflow")
                self.EndFlowPer_L[loopIndex] = lookupscalar(self.LandcoverLUT, 18, self.PlantParameters_L[loopIndex])
                # self.report(self.EndFlowPer_L[loopIndex], "endflow")
                self.AlbedoPlant_L[loopIndex] = lookupscalar(self.LandcoverLUT, 19, self.PlantParameters_L[loopIndex])  # [] Reflection of difthenelsefuse light
                # self.report(self.AlbedoPlant_L[loopIndex], "albedo")
                self.MaintRespCoeffStem_L[loopIndex] = lookupscalar(self.LandcoverLUT, 20, self.PlantParameters_L[loopIndex])  # Maintenance respiration [].
                # self.report(self.MaintRespCoeffStem_L[loopIndex], "maintst")
                self.MaintRespCoeffLeaves_L[loopIndex] = lookupscalar(self.LandcoverLUT, 21, self.PlantParameters_L[loopIndex])  # Maintenance respiration [].
                # self.report(self.MaintRespCoeffLeaves_L[loopIndex], "maintlv")

                self.LeafTurnoverTime_L[loopIndex] = lookupscalar(self.LandcoverLUT, 23, self.PlantParameters_L[loopIndex])  # [d]
                # self.report(self.LeafTurnoverTime_L[loopIndex], "leafturn")
                self.FineRootTurnoverTime_L[loopIndex] = lookupscalar(self.LandcoverLUT, 24, self.PlantParameters_L[loopIndex])  # [d]
                # self.report(self.FineRootTurnoverTime_L[loopIndex], "fineturn")
                self.wrt_fine_to_coarse_L[loopIndex] = lookupscalar(self.LandcoverLUT, 25, self.PlantParameters_L[loopIndex])
                # Original: self.wrt_fine_to_coarse_L[loopIndex] = lookupscalar(self.LandcoverLUT, 25, self.LandCoverList[loopIndex])
                self.FodderIndex_lv_L[loopIndex] = lookupscalar(self.HarvResiduesLUT, 1, self.PlantParameters_L[loopIndex])  # [] share of 1, part of leaves used as fodder
                # self.report(self.FodderIndex_lv_L[loopIndex], "foddindl")
                self.FodderIndex_st_L[loopIndex] = lookupscalar(self.HarvResiduesLUT, 2, self.PlantParameters_L[loopIndex])  # [] share of 1, part of stems used as fodder
                # self.report(self.FodderIndex_st_L[loopIndex], "foddinds")
                self.LAIini_L[loopIndex] = lookupscalar(self.LandcoverLUT, 1, self.PlantParameters_L[loopIndex])
                # self.report(self.LAIini_L[loopIndex], "LAIini_L[loopIndex]")    # non-spatial 0.001
                self.CrownRadiusMax_L[loopIndex] = lookupscalar(self.CanopyStructureLUT, 3, self.PlantParameters_L[loopIndex])  # [m] maximum radius in open space
                self.CrownRadiusini_L[loopIndex] = ifthenelse(self.PresVeg_L[loopIndex] == 1, lookupscalar(self.SuccessionLUT, 6, self.PlantParameters_L[loopIndex]), lookupscalar(self.CanopyStructureLUT, 4, self.PlantParameters_L[loopIndex]))  # [m] initial crown radius equal lenght of leave and petiole of seedling

                self.LAIcritBranching_L[loopIndex] = max(1, lookupscalar(self.CanopyStructureLUT, 5, self.PlantParameters_L[loopIndex]))  # [] LAI at which branching (crown radius expansion) starts
                # self.CrownShape_L[loopIndex] = ifthenelse(self.Plantation_Switch_L[loopIndex] == 1, lookupscalar(self.CanopyStructureLUT, 6, self.PlantParameters_L[loopIndex]), 0.000001)  # Green canopy CrownRadius_L[loopIndex]/Height ratio
                # wenn HeightTree < diff_h_Top, Crownshape * ShadeTolerance, CrownShape
                self.TrunkShape_L[loopIndex] = lookupscalar(self.CanopyStructureLUT, 7, self.PlantParameters_L[loopIndex])
                self.WoodDensity_L[loopIndex] = lookupscalar(self.CanopyStructureLUT, 8, self.PlantParameters_L[loopIndex])  # added 121214 CM
                self.RowDistance_L[loopIndex] = lookupscalar(self.PlantationLUT, 1, self.PlantParameters_L[loopIndex])  # [m] distance between rows
                self.RowDistanceWithin_L[loopIndex] = max(0.05, lookupscalar(self.PlantationLUT, 3, self.PlantParameters_L[loopIndex]))  # [m] distance of plants within a row
                # self.interplantedRows = ifthenelse(self.LC_IC_bool, lookupscalar(self.PlantationLUT, 6, self.LandCoverList[SC]), 0) # []
                if loopIndex == SC:
                    self.PlantDensity_L[loopIndex] = max(1, (100 / self.RowDistance_L[loopIndex]) * (100 / self.RowDistanceWithin_L[loopIndex]))  # [ha^ - 1]
                if loopIndex == IC:
                    self.interplantedRows = ifthenelse(self.RowDistance_L[IC] == 0, 0, max(0, (self.RowDistance_L[SC] - 2 * self.interSpeciesDist) / self.RowDistance_L[IC]))
                    # self.report(self.interplantedRows, "inRodyn")
# Hier dürfen nur LC_IC_bool Felder berücksichtigt werden
                    self.PlantDensity_L[loopIndex] = max(1, ifthenelse(self.LC_IC_bool, (100 / self.RowDistance_L[SC] - 1) * (100 / self.RowDistanceWithin_L[IC] - 1) * self.interplantedRows, 0))  # [ha^-1]

                self.rowOrientation = ifthenelse(self.LC_IC_bool, lookupscalar(self.PlantationLUT, 7, self.LandCoverList[loopIndex]), 0)  # [degrees]
                self.ShadeToleranceInput_L[loopIndex] = lookupscalar(self.PlantationLUT, 8, self.LandCoverList[loopIndex])
                self.rootMassDensityFine_L[loopIndex] = lookupscalar(self.PlantationLUT, 9, self.LandCoverList[loopIndex])  # [Mg/m^3] Density to convert root biomass into volume (or vice versa)
                self.rootMassDensityCoarse_L[loopIndex] = lookupscalar(self.PlantationLUT, 10, self.LandCoverList[loopIndex])  # [Mg/m^3]
                self.fineRootRad_L[loopIndex] = lookupscalar(self.PlantationLUT, 11, self.LandCoverList[loopIndex])  # [mm]
                self.rhizosphereRad_L[loopIndex] = lookupscalar(self.PlantationLUT, 12, self.LandCoverList[loopIndex])  # [mm] Cross-section of rhizosphere accounts for cross-section of fine root + rhizosphere minus cross-section of fine root
                self.rootSysBiomass2Vol_L[loopIndex] = lookupscalar(self.PlantationLUT, 13, self.LandCoverList[loopIndex])  # [m^3 / Mg] Volume expansion of root system depending on root biomass. Potential default 3000
                self.rootBranchFact_L[loopIndex] = lookupscalar(self.PlantationLUT, 14, self.LandCoverList[loopIndex])  # [] Morphological factor to convert root system volume into rhizosphere volume. potential default 0.01

                self.aStemAllometry_L[loopIndex] = lookupscalar(self.CanopyStructureLUT, 9, self.PlantParameters_L[loopIndex])  # a+b constants allometric equation Wstem = a*self.DBH_L[loopIndex]*exp(b)
                self.bStemAllometry_L[loopIndex] = lookupscalar(self.CanopyStructureLUT, 10, self.PlantParameters_L[loopIndex])  # a+b constants allometric equation Wstem = a*self.DBH_L[loopIndex]*exp(b)
                self.DBHstartTapping_L[loopIndex] = lookupscalar(self.RubberLUT, 6, self.PlantParameters_L[loopIndex])  # should be added to rubber tab

                # ------ Rubber tab     -----------------------------------------------
                # The following Rubber_Switch_L, Tapping_frequency_L, Tapping_season_start_L, Tapping_season_end_L changed: "ifthenelse(self.JulianDay == 1, ... Parameter_name)" omitted, so that update occurs on planting days (as for all in this if clause)
                self.Rubber_Switch_L[loopIndex] = lookupscalar(self.ManagementLUT, 8, self.LandCoverList[loopIndex])
                self.Tapping_frequency_L[loopIndex] = lookupscalar(self.RubberLUT, 1, self.LandCoverList[loopIndex])
                self.Tapping_season_start_L[loopIndex] = lookupscalar(self.RubberLUT, 2, self.LandCoverList[loopIndex])
                self.Tapping_season_end_L[loopIndex] = lookupscalar(self.RubberLUT, 3, self.LandCoverList[loopIndex])
                self.Potential_Latex_flow_L[loopIndex] = lookupscalar(self.RubberLUT, 4, self.PlantParameters_L[loopIndex])
                self.StemFractionFactor_L[loopIndex] = lookupscalar(self.RubberLUT, 5, self.PlantParameters_L[loopIndex])

                # ------- Weed tab ------------------------ #GC
                self.LAIRGRmax_L[loopIndex] = lookupscalar(self.WeedLUT, 1, self.PlantParameters_L[loopIndex])  # [ha ha-1 d-1] Maximum relative increase in weed LAI [ha ha-1 d-1] WOFOST RGRLAI = 0.0294 for maize
                # self.Weeding1st = lookupscalar(self.WeedLUT, 2, self.PlantParameters_L[loopIndex])  # [days after planting] First weeding after planting annual crop
                self.Weeding1st_L[loopIndex] = lookupscalar(self.WeedLUT, 2, self.PlantParameters_L[loopIndex])  # [days after planting] First weeding after planting annual crop
                self.Weeding2nd_L[loopIndex] = lookupscalar(self.WeedLUT, 3, self.PlantParameters_L[loopIndex])  # [days after planting] Second weeding after planting annual crop
                self.Weedingyearly1_L[loopIndex] = lookupscalar(self.WeedLUT, 4, self.PlantParameters_L[loopIndex])  # [Julian Day] First yearly weeding in perennials
                self.Weedingyearly2_L[loopIndex] = lookupscalar(self.WeedLUT, 5, self.PlantParameters_L[loopIndex])  # [Julian Day] Second yearly weeding in perennials

                # ------ Development dependent    -----------------------------------------------
                self.PRT_D1_L[loopIndex] = lookupscalar(self.AssimilatesLUT, 1, self.PlantParameters_L[loopIndex])  # [] root allocation, cardinal point 1, development
                self.PRT_P1_L[loopIndex] = lookupscalar(self.AssimilatesLUT, 2, self.PlantParameters_L[loopIndex])  # [] root allocation, cardinal point 2, development
                self.PRT_D2_L[loopIndex] = lookupscalar(self.AssimilatesLUT, 3, self.PlantParameters_L[loopIndex])  # [] root allocation, cardinal point 1, allocation
                self.PRT_P2_L[loopIndex] = lookupscalar(self.AssimilatesLUT, 4, self.PlantParameters_L[loopIndex])  # [] root allocation, cardinal point 2, allocation
                self.PLV_D1_L[loopIndex] = lookupscalar(self.AssimilatesLUT, 5, self.PlantParameters_L[loopIndex])  # [] leaf allocation, cardinal point 1, development
                self.PLV_P1_L[loopIndex] = lookupscalar(self.AssimilatesLUT, 6, self.PlantParameters_L[loopIndex])  # [] leaf allocation, cardinal point 2, development
                self.PLV_D2_L[loopIndex] = lookupscalar(self.AssimilatesLUT, 7, self.PlantParameters_L[loopIndex])  # [] leaf allocation, cardinal point 1, allocation
                self.PLV_P2_L[loopIndex] = lookupscalar(self.AssimilatesLUT, 8, self.PlantParameters_L[loopIndex])  # [] leaf allocation, cardinal point 2, allocation
                self.PSO_D1_L[loopIndex] = lookupscalar(self.AssimilatesLUT, 9, self.PlantParameters_L[loopIndex])  # [] storage organ allocation, cardinal point 1, development
                self.PSO_P1_L[loopIndex] = lookupscalar(self.AssimilatesLUT, 10, self.PlantParameters_L[loopIndex])  # [] storage organ allocation, cardinal point 2, development
                self.PSO_D2_L[loopIndex] = lookupscalar(self.AssimilatesLUT, 11, self.PlantParameters_L[loopIndex])  # [] storage organ allocation, cardinal point 1, allocation
                self.PSO_P2_L[loopIndex] = lookupscalar(self.AssimilatesLUT, 12, self.PlantParameters_L[loopIndex])  # [] storage organ allocation, cardinal point 2, allocation
                self.AMD_D1_L[loopIndex] = lookupscalar(self.AssimilatesLUT, 13, self.PlantParameters_L[loopIndex])  # [kgCO2 ha - 1 h - 1] max assimilation, cardinal point 1, development
                self.AMD_P1_L[loopIndex] = lookupscalar(self.AssimilatesLUT, 14, self.PlantParameters_L[loopIndex])  # [kgCO2 ha - 1 h - 1] max assimilation, cardinal point 2, development
                self.AMD_D2_L[loopIndex] = lookupscalar(self.AssimilatesLUT, 15, self.PlantParameters_L[loopIndex])  # [kgCO2 ha - 1 h - 1] max assimilation, cardinal point 1, rate
                self.AMD_P2_L[loopIndex] = lookupscalar(self.AssimilatesLUT, 16, self.PlantParameters_L[loopIndex])  # [kgCO2 ha - 1 h - 1] max assimilation, cardinal point 1, rate
                self.SLA_D1_L[loopIndex] = lookupscalar(self.AssimilatesLUT, 17, self.PlantParameters_L[loopIndex])  # [m^2/kg] specific leaf area, cardinal point 1, development
                self.SLA_P1_L[loopIndex] = lookupscalar(self.AssimilatesLUT, 18, self.PlantParameters_L[loopIndex])  # [m^2/kg] specific leaf area, cardinal point 2, development
                self.SLA_D2_L[loopIndex] = lookupscalar(self.AssimilatesLUT, 19, self.PlantParameters_L[loopIndex])  # [m^2/kg] specific leaf area, cardinal point 1, self.SLA_L[loopIndex]
                self.SLA_P2_L[loopIndex] = lookupscalar(self.AssimilatesLUT, 20, self.PlantParameters_L[loopIndex])  # [m^2/kg] specific leaf area, cardinal point 2, self.SLA_L[loopIndex]

                # ------ NPK target concentrations in tissues as depending on plant development stages    --------------------
                self.NTar_lvD1_L[loopIndex] = lookupscalar(self.NPKPlantLUT, 1, self.PlantParameters_L[loopIndex])  # all in [g/g]
                self.NTar_lvP1_L[loopIndex] = lookupscalar(self.NPKPlantLUT, 2, self.PlantParameters_L[loopIndex])
                self.NTar_lvD2_L[loopIndex] = lookupscalar(self.NPKPlantLUT, 3, self.PlantParameters_L[loopIndex])
                self.NTar_lvP2_L[loopIndex] = lookupscalar(self.NPKPlantLUT, 4, self.PlantParameters_L[loopIndex])

                self.NTar_rtD1_L[loopIndex] = lookupscalar(self.NPKPlantLUT, 5, self.PlantParameters_L[loopIndex])
                self.NTar_rtP1_L[loopIndex] = lookupscalar(self.NPKPlantLUT, 6, self.PlantParameters_L[loopIndex])
                self.NTar_rtD2_L[loopIndex] = lookupscalar(self.NPKPlantLUT, 7, self.PlantParameters_L[loopIndex])
                self.NTar_rtP2_L[loopIndex] = lookupscalar(self.NPKPlantLUT, 8, self.PlantParameters_L[loopIndex])

                self.NTar_stD1_L[loopIndex] = lookupscalar(self.NPKPlantLUT, 9, self.PlantParameters_L[loopIndex])
                self.NTar_stP1_L[loopIndex] = lookupscalar(self.NPKPlantLUT, 10, self.PlantParameters_L[loopIndex])
                self.NTar_stD2_L[loopIndex] = lookupscalar(self.NPKPlantLUT, 11, self.PlantParameters_L[loopIndex])
                self.NTar_stP2_L[loopIndex] = lookupscalar(self.NPKPlantLUT, 12, self.PlantParameters_L[loopIndex])

                self.NTar_soD1_L[loopIndex] = lookupscalar(self.NPKPlantLUT, 13, self.PlantParameters_L[loopIndex])
                self.NTar_soP1_L[loopIndex] = lookupscalar(self.NPKPlantLUT, 14, self.PlantParameters_L[loopIndex])
                self.NTar_soD2_L[loopIndex] = lookupscalar(self.NPKPlantLUT, 15, self.PlantParameters_L[loopIndex])
                self.NTar_soP2_L[loopIndex] = lookupscalar(self.NPKPlantLUT, 16, self.PlantParameters_L[loopIndex])

                self.PTar_lvD1_L[loopIndex] = lookupscalar(self.NPKPlantLUT, 17, self.PlantParameters_L[loopIndex])
                self.PTar_lvP1_L[loopIndex] = lookupscalar(self.NPKPlantLUT, 18, self.PlantParameters_L[loopIndex])
                self.PTar_lvD2_L[loopIndex] = lookupscalar(self.NPKPlantLUT, 19, self.PlantParameters_L[loopIndex])
                self.PTar_lvP2_L[loopIndex] = lookupscalar(self.NPKPlantLUT, 20, self.PlantParameters_L[loopIndex])

                self.PTar_rtD1_L[loopIndex] = lookupscalar(self.NPKPlantLUT, 21, self.PlantParameters_L[loopIndex])
                self.PTar_rtP1_L[loopIndex] = lookupscalar(self.NPKPlantLUT, 22, self.PlantParameters_L[loopIndex])
                self.PTar_rtD2_L[loopIndex] = lookupscalar(self.NPKPlantLUT, 23, self.PlantParameters_L[loopIndex])
                self.PTar_rtP2_L[loopIndex] = lookupscalar(self.NPKPlantLUT, 24, self.PlantParameters_L[loopIndex])

                self.PTar_stD1_L[loopIndex] = lookupscalar(self.NPKPlantLUT, 25, self.PlantParameters_L[loopIndex])
                self.PTar_stP1_L[loopIndex] = lookupscalar(self.NPKPlantLUT, 26, self.PlantParameters_L[loopIndex])
                self.PTar_stD2_L[loopIndex] = lookupscalar(self.NPKPlantLUT, 27, self.PlantParameters_L[loopIndex])
                self.PTar_stP2_L[loopIndex] = lookupscalar(self.NPKPlantLUT, 28, self.PlantParameters_L[loopIndex])

                self.PTar_soD1_L[loopIndex] = lookupscalar(self.NPKPlantLUT, 29, self.PlantParameters_L[loopIndex])
                self.PTar_soP1_L[loopIndex] = lookupscalar(self.NPKPlantLUT, 30, self.PlantParameters_L[loopIndex])
                self.PTar_soD2_L[loopIndex] = lookupscalar(self.NPKPlantLUT, 31, self.PlantParameters_L[loopIndex])
                self.PTar_soP2_L[loopIndex] = lookupscalar(self.NPKPlantLUT, 32, self.PlantParameters_L[loopIndex])

                self.KTar_lvD1_L[loopIndex] = lookupscalar(self.NPKPlantLUT, 33, self.PlantParameters_L[loopIndex])
                self.KTar_lvP1_L[loopIndex] = lookupscalar(self.NPKPlantLUT, 34, self.PlantParameters_L[loopIndex])
                self.KTar_lvD2_L[loopIndex] = lookupscalar(self.NPKPlantLUT, 35, self.PlantParameters_L[loopIndex])
                self.KTar_lvP2_L[loopIndex] = lookupscalar(self.NPKPlantLUT, 36, self.PlantParameters_L[loopIndex])

                self.KTar_rtD1_L[loopIndex] = lookupscalar(self.NPKPlantLUT, 37, self.PlantParameters_L[loopIndex])
                self.KTar_rtP1_L[loopIndex] = lookupscalar(self.NPKPlantLUT, 38, self.PlantParameters_L[loopIndex])
                self.KTar_rtD2_L[loopIndex] = lookupscalar(self.NPKPlantLUT, 39, self.PlantParameters_L[loopIndex])
                self.KTar_rtP2_L[loopIndex] = lookupscalar(self.NPKPlantLUT, 40, self.PlantParameters_L[loopIndex])

                self.KTar_stD1_L[loopIndex] = lookupscalar(self.NPKPlantLUT, 41, self.PlantParameters_L[loopIndex])
                self.KTar_stP1_L[loopIndex] = lookupscalar(self.NPKPlantLUT, 42, self.PlantParameters_L[loopIndex])
                self.KTar_stD2_L[loopIndex] = lookupscalar(self.NPKPlantLUT, 43, self.PlantParameters_L[loopIndex])
                self.KTar_stP2_L[loopIndex] = lookupscalar(self.NPKPlantLUT, 44, self.PlantParameters_L[loopIndex])

                self.KTar_soD1_L[loopIndex] = lookupscalar(self.NPKPlantLUT, 45, self.PlantParameters_L[loopIndex])
                self.KTar_soP1_L[loopIndex] = lookupscalar(self.NPKPlantLUT, 46, self.PlantParameters_L[loopIndex])
                self.KTar_soD2_L[loopIndex] = lookupscalar(self.NPKPlantLUT, 47, self.PlantParameters_L[loopIndex])
                self.KTar_soP2_L[loopIndex] = lookupscalar(self.NPKPlantLUT, 48, self.PlantParameters_L[loopIndex])
                # self.report(self.KTar_soP2_L[loopIndex], "KTarsoP") # OK

                # ------ Pruning tab  -----------------------------------------------
                self.Prune_Switch_L[loopIndex] = lookupscalar(self.PruneLUT, 1, self.LandCoverList[loopIndex])
                self.PruneDay1_L[loopIndex] = lookupscalar(self.PruneLUT, 2, self.LandCoverList[loopIndex])
                self.PruneDay2_L[loopIndex] = lookupscalar(self.PruneLUT, 3, self.LandCoverList[loopIndex])
                # This is the proportion that is taken away, not the one that remains on the plant
                self.PruningRateStem_L[loopIndex] = lookupscalar(self.PruneLUT, 4, self.LandCoverList[loopIndex])
                self.PruningRateLeaf_L[loopIndex] = lookupscalar(self.PruneLUT, 5, self.LandCoverList[loopIndex])
                self.PruningRateMulchStem_L[loopIndex] = lookupscalar(self.PruneLUT, 6, self.LandCoverList[loopIndex])
                self.PruningRateMulchLeaf_L[loopIndex] = lookupscalar(self.PruneLUT, 7, self.LandCoverList[loopIndex])

                # ------ Options for unconstrained growth  -----------------------------------------------
                self.N_Limit_L[loopIndex] = lookupscalar(self.PlantStressLUT, 1, self.PlantParameters_L[loopIndex])  # []
                self.P_Limit_L[loopIndex] = lookupscalar(self.PlantStressLUT, 2, self.PlantParameters_L[loopIndex])  # []
                self.K_Limit_L[loopIndex] = lookupscalar(self.PlantStressLUT, 3, self.PlantParameters_L[loopIndex])  # []
                self.WaterLimit_L[loopIndex] = lookupscalar(self.PlantStressLUT, 4, self.PlantParameters_L[loopIndex])  # []
                # self.report(self.WaterLimit_L[loopIndex], "WatLim") # OK

                self.CrownRadiusini_L[loopIndex] = min(sqrt(10000 / self.PlantDensity_L[loopIndex] / self.PI),
                ifthenelse(pcrand(self.RowDistanceWithin_L[loopIndex] >= self.CrownRadiusini_L[loopIndex] * 2, self.RowDistance_L[loopIndex] >= self.CrownRadiusini_L[loopIndex] * 2), self.CrownRadiusini_L[loopIndex],
                sqrt((min(self.RowDistance_L[loopIndex], self.CrownRadiusini_L[loopIndex] * 2) * min(self.RowDistanceWithin_L[loopIndex], self.CrownRadiusini_L[loopIndex] * 2)) / self.PI)))  # adjusting to high density planting where CRini is larger than RDistance or RDistandWithin
                self.CrownRadiusini_L[loopIndex] = min(sqrt(10000 / self.PlantDensity_L[loopIndex] / self.PI),
                ifthenelse(pcrand(self.RowDistanceWithin_L[loopIndex] >= self.CrownRadiusini_L[loopIndex] * 2, self.RowDistance_L[loopIndex] >= self.CrownRadiusini_L[loopIndex] * 2), self.CrownRadiusini_L[loopIndex],
                sqrt((min(self.RowDistance_L[loopIndex], self.CrownRadiusini_L[loopIndex] * 2) * min(self.RowDistanceWithin_L[loopIndex], self.CrownRadiusini_L[loopIndex] * 2)) / self.PI)))  # adjusting to high density planting where CRini is larger than RDistance or RDistandWithin

                self.CrownCoverAreaMax_L[loopIndex] = ifthenelse(pcrand(self.RowDistanceWithin_L[loopIndex] >= self.CrownRadiusMax_L[loopIndex] * 2, self.RowDistance_L[loopIndex] >= self.CrownRadiusMax_L[loopIndex] * 2), (self.CrownRadiusMax_L[loopIndex]) ** 2 * self.PI * self.PlantDensity_L[loopIndex],
                min(self.RowDistance_L[loopIndex], self.CrownRadiusMax_L[loopIndex] * 2) * min(self.RowDistanceWithin_L[loopIndex], self.CrownRadiusMax_L[loopIndex] * 2) * self.PlantDensity_L[loopIndex])
                # # Muss CrownCoverArea_L aktualisiert werden?
                # self.CrownCoverArea_L[loopIndex] = min(self.CrownCoverAreaMax_L[loopIndex], self.CrownRadiusini_L[loopIndex] ** 2 * self.PI * self.PlantDensity_L[loopIndex])     # [m2/ha] initialisation total area per ha

            self.CrownRadius_L[loopIndex] = ifthenelse(self.VegPer_L[loopIndex] == 1, max(self.CrownRadiusini_L[loopIndex], self.CrownRadius_L[loopIndex]), 0)  # [m]

            # Radius-height proportion of the canopy
            self.rhRatioCanopy_L[loopIndex] = ifthenelse(self.HeightCanopy_L[loopIndex] == 0, 0.5, self.CrownRadius_L[loopIndex] / self.HeightCanopy_L[loopIndex])  # []

            # §§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§
            # §§§§§§ LUCIA PLANT PHYSIOLOGY §§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§
            # §§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§
            # ---------------------------------------------------------------------
            # ------ Development D_L[loopIndex]     -----------------------------------------------
            # ---------------------------------------------------------------------
            # ------ Temperature sums  -----------------------------------------------
            self.dTcum_L[loopIndex] = ifthenelse(self.T < self.TDbase_L[loopIndex], 0, self.T - self.TDbase_L[loopIndex])  # [degreedays]
            self.dTcum_L[loopIndex] = ifthenelse(self.T > self.TDmax1_L[loopIndex], self.TDmax1_L[loopIndex] - self.TDbase_L[loopIndex], self.dTcum_L[loopIndex])  # [degreedays]
            self.dTcum_L[loopIndex] = ifthenelse(self.T > self.TDmax2_L[loopIndex], 0, self.dTcum_L[loopIndex])  # [degreedays]
            self.Tcum_L[loopIndex] = ifthenelse(self.VegPer_L[loopIndex] == 0, 0, self.Tcum_L[loopIndex] + self.dTcum_L[loopIndex])  # [degreedays]
            self.Tcum_L[loopIndex] = ifthenelse(pcrand(self.Annual_L[loopIndex] == 0, boolean(self.SetBack_L[loopIndex]) == 1), self.DD2Flower_L[loopIndex], self.Tcum_L[loopIndex])
            # self.report(self.Tcum_L[loopIndex], "TcumIC")

        for module in self.modules:
            if callable(getattr(module, 'readGrasslandTcumDorm', None)):
                module.readGrasslandTcumDorm(self, loopIndex)
            else:
            	self.DormancyFactor_L[loopIndex] = scalar(0)

        for loopIndex in range(self.IC_rounds):
            self.D_L[loopIndex] = ifthenelse(self.VegPer_L[loopIndex] == 0, 0, ifthenelse(self.Annual_L[loopIndex] != 0, ifthenelse(self.Tcum_L[loopIndex] <= self.DD2Flower_L[loopIndex], self.Tcum_L[loopIndex] / self.DD2Flower_L[loopIndex], 1 + (self.Tcum_L[loopIndex] - self.DD2Flower_L[loopIndex]) / (self.DD2Harvest_L[loopIndex] - self.DD2Flower_L[loopIndex])),
            ifthenelse(self.PlantAge_L[loopIndex] < self.Day1stFlower_L[loopIndex], min(1, self.Tcum_L[loopIndex] / self.DD2Flower_L[loopIndex]), ifthenelse(self.Tcum_L[loopIndex] < self.DD2Flower_L[loopIndex], self.Tcum_L[loopIndex] / self.DD2Flower_L[loopIndex], 1 + (self.Tcum_L[loopIndex] - self.DD2Flower_L[loopIndex]) / (self.DD2Harvest_L[loopIndex] - self.DD2Flower_L[loopIndex])))))  # perennials
            # Testen im Jahreslauf. Sollte das nicht unten bei Wso stehen? Nein hatte einen Sinn in Bezug auf Position von LastYield. Evtl zusätzl Parameter einführen
            self.Yield_L[loopIndex] = ifthenelse(self.D_L[loopIndex] >= 2, self.Wso_L[loopIndex], 0)  # [Mg/ha]
            # Set back on PlantingDay1 instead of (previously) JulianDay 1. This change was necessary to allow for flexible decisionDay and dataExchangeDay with coupled models
            self.YieldCum_L[loopIndex] = ifthenelse(self.JulianDay == self.PlantingDay1_L[loopIndex], 0, self.YieldCum_L[loopIndex] + self.Yield_L[loopIndex])
            # if curr_day == 1:
            self.HarvestIndex_L[loopIndex] = ifthenelse(pcror(self.W_L[loopIndex] == 0, self.YieldCum_L[loopIndex] == 0), 0, self.YieldCum_L[loopIndex] / self.W_L[loopIndex])
            
            
            if self.isMPMAS() or self.isMLL():
                self.monthly_yieldCum_L[loopIndex] = ifthenelse(curr_day == 2, \
                self.RainMap * scalar(0), self.monthly_yieldCum_L[loopIndex] + self.Yield_L[loopIndex])

                if curr_day == 1: # report only when needed
                    self.report(self.monthly_yieldCum_L[loopIndex], "monY" + loop_index_string(loopIndex))
                    self.report(self.AGB, "agbMAS")
            # self.LastYield_L[loopIndex] = self.Yield_L[loopIndex]

            # ------ Report yields of first and second crop in a yearly roation separately -------------------------------------------

            if self.SecondCrop_On == 1:
                # Detect, whether second crop is planted today ----------------------------------------------------------
                self.SecondCropDetector = ifthenelse(self.JulianDay == self.PlantingDay2_L[loopIndex], scalar(1), 0)
                # self.report(self.SecondCropDetector, "secdec")
                if mapmaximum(self.SecondCropDetector) > 0:
                    # Report yield of the first crop in the yearly rotation. PlantPlant assures that the first crop has been harvested. Planting the 2nd crop only occurs once the field has been cleared of the first.
                    # Note that perennials do not appear in first yield and second yield, but only in YieldCum
                    self.FirstYield_L[loopIndex] = ifthenelse(self.JulianDay == self.PlantingDay1_L[loopIndex], scalar(0), self.FirstYield_L[loopIndex])
                    self.FirstYield_L[loopIndex] = ifthenelse(pcrand(self.JulianDay == self.PlantingDay2_L[loopIndex], self.PlantPlant_L[loopIndex] == 1), self.YieldCum_L[loopIndex], self.FirstYield_L[loopIndex])
                # self.SecondYield_L[loopIndex] = ifthenelse(pcrand(self.PlantingDay2_L[loopIndex] > 0, self.JulianDay > self.PlantingDay2_L[loopIndex]), max(0, self.YieldCum_L[loopIndex] - self.FirstYield_L[loopIndex]), 0)
                self.SecondYield_L[loopIndex] = ifthenelse(self.PlantingDay2_L[loopIndex] > 0, max(0, self.YieldCum_L[loopIndex] - self.FirstYield_L[loopIndex]), 0)
                self.report(self.SecondYield_L[loopIndex], "secY" + loop_index_string(loopIndex))

                if self.isMPMAS() or self.isChoice() or self.isLIVSIM() or self.isMLL():
#                     self.call_back_function("HACK FOR DEBUG !!! LINE 3342 lucia.py")
                    if self.isMLL():

                        if self.JulianDay == self.dataExchangeDay:
                            self.FirstYieldMPMAS_L[loopIndex] = self.YieldCum_L[loopIndex] - self.FirstYield_L[loopIndex]
                            self.report(self.FirstYieldMPMAS_L[SC], "firYMAS")
                            self.report(self.FirstYieldMPMAS_L[loopIndex], "Y1MAS" + loop_index_string(loopIndex))
                            # On the day of data exchange with the coupled model, report the yield of the second crop in the yearly rotation
                            self.SecondYieldMPMAS_L[loopIndex] = ifthenelse(self.PlantingDay2_L[loopIndex] > 0, max(0, self.YieldCum_L[loopIndex] - self.FirstYield_L[loopIndex]), 0)
                            self.report(self.SecondYieldMPMAS_L[SC], "secYMAS")
                            self.report(self.SecondYieldMPMAS_L[loopIndex], "Y2MAS" + loop_index_string(loopIndex))

                    if self.JulianDay == self.dataExchangeDay:
                        self.FirstYieldMPMAS_L[loopIndex] = self.YieldCum_L[loopIndex] - self.FirstYield_L[loopIndex]
                        self.report(self.FirstYieldMPMAS_L[SC], "firYMAS")
                        self.report(self.FirstYieldMPMAS_L[loopIndex], "Y1MAS" + loop_index_string(loopIndex))
                        # On the day of data exchange with the coupled model, report the yield of the second crop in the yearly rotation
                        self.SecondYieldMPMAS_L[loopIndex] = ifthenelse(self.PlantingDay2_L[loopIndex] > 0, max(0, self.YieldCum_L[loopIndex] - self.FirstYield_L[loopIndex]), 0)
                        self.report(self.SecondYieldMPMAS_L[SC], "secYMAS")
                        self.report(self.SecondYieldMPMAS_L[loopIndex], "Y2MAS" + loop_index_string(loopIndex))

            # ------------------------------------------------------------------------------------------------------------------------
            self.SetBack_L[loopIndex] = ifthenelse(pcrand(self.Annual_L[loopIndex] == 0, self.D_L[loopIndex] > 2), boolean(1), 0)
            self.D_L[loopIndex] = ifthenelse(self.Annual_L[loopIndex] == 0, ifthenelse(self.SetBack_L[loopIndex] == 1, 1, self.D_L[loopIndex]), min(2, self.D_L[loopIndex]))
            self.k_dirtotal_L[loopIndex] = self.k_dirblack * sqrt(1 - self.AlbedoPlant_L[loopIndex])  # []
            # §§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§
            # §§§§§§ SOLE / INTERCROP ABOVEGROUND §§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§
            # §§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§

        if self.IntercropModuleOn == 1:  # This block has to stay outside the IC (loopIndex) loop
            # Distance from top of taller specie to canopy centre of lower specie
            self.diff_ht_top_mid = ifthenelse(self.HeightPlant_L[SC] > self.HeightPlant_L[IC], self.HeightPlant_L[SC] - (self.HeightPlant_L[IC] - scalar(0.5) * self.HeightCanopy_L[IC]),
            ifthenelse(self.HeightPlant_L[SC] < self.HeightPlant_L[IC], self.HeightPlant_L[IC] - (self.HeightPlant_L[SC] - scalar(0.5) * self.HeightCanopy_L[SC]), 0))  # [m]
            # self.report(self.diff_ht_top_mid, "difftm")  # OK fuer alle drei Fälle
            # Angle between horizontal and line from tip of taller plant to canopy centre of lower plant (or zone of interplanted species)
            # Falls Grad aus Bogenmaß konvertiert werden muss (setglobaloption("radians"), sonst ohne 180/PI
# New: Replaced interSpeciesDist with 0.5 * self.RowDistance_L[SC]. Not generic SC / IC !!!
            self.beta_triangle_rad = scalar(atan(self.diff_ht_top_mid / (0.5 * self.RowDistance_L[SC]))) * 180 / self.PI  # [degrees]
            # self.beta_triangle_rad = ifthenelse(self.interSpeciesDist == 0, 0, scalar(atan(self.diff_ht_top_mid / self.interSpeciesDist)) * 180 / self.PI)    # [degrees]
            # self.report(self.beta_triangle_rad, "betarad")

            # ---------------------- Angle betha for rounded canopies (tangent) --------------------------
            # Select taller species and assign r [Nullwert ist nicht schoen, sollte n.a. sein]
            self.r_taller_sp = ifthenelse(self.HeightPlant_L[SC] >= self.HeightPlant_L[IC], self.CrownRadius_L[SC], ifthenelse(self.HeightPlant_L[SC] < self.HeightPlant_L[IC], self.CrownRadius_L[IC], scalar(0)))  # [m]
            # self.report(self.r_taller_sp, "rtaller")
            # Average height between both species. In places without intercropping average height is sole crop height:
            self.averageHSpecies = ifthenelse(self.LC_IC_bool == 0, self.HeightPlant_L[SC], (self.HeightPlant_L[SC] + self.HeightPlant_L[IC]) / 2.)
            # self.report(self.averageHSpecies, "avHght")

            # Select r/h proportion of the taller species for further calculations
            self.rhRatioHigherSp = ifthenelse(self.HeightPlant_L[SC] > self.HeightPlant_L[IC], self.rhRatioCanopy_L[SC], ifthenelse(self.HeightPlant_L[SC] < self.HeightPlant_L[IC], self.rhRatioCanopy_L[IC], 0))  # []
            # self.report(self.rhRatioHigherSp, "rhtallr")
            # Tangent angle: Angle canopy tangent taller species to centre lower species, empirical
# New: Replaced interSpeciesDist with 0.5 * self.RowDistance_L[SC]. Not generic SC / IC !!!
            # self.beta_tangent = max(0, 18.84683 - 3.5423 * self.interSpeciesDist + 4.68216 * self.diff_ht_top_mid + 0.8765 * self.beta_triangle_rad + 2.27907 * self.rhRatioHigherSp)  # [degrees]
            self.beta_tangent = max(0, 18.84683 - 3.5423 * (0.5 * self.RowDistance_L[SC]) + 4.68216 * self.diff_ht_top_mid + 0.8765 * self.beta_triangle_rad + 2.27907 * self.rhRatioHigherSp)  # [degrees]
            # self.report(self.beta_tangent, "betatan")       # OK
            # Tangent angle improved, i.e. limited to 90°
# Nicht generisch zw SC und IC!
            self.beta_tangent_imp = max(0, min(90, ifthenelse(self.r_taller_sp >= self.RowDistance_L[SC] / 2., 90, self.beta_tangent)))  # [degrees]
            # self.beta_tangent_imp = max(0, min(90, ifthenelse(self.r_taller_sp >= self.interSpeciesDist, 90, self.beta_tangent)))  # [degrees]
            # self.report(self.beta_tangent_imp, "betatani")

            # ------------------------- Orientation of plant rows --------------------------
            # Tangent under given row direction, without intraspecific competition
            # To see the maximum shading effect, orientation should be set to 90° in the GUI
            self.beta_direction = self.beta_tangent_imp / 90. * self.mod_orientation  # [degrees]
            # self.report(self.beta_direction, "betadir")

            # ------------------------ Diurnal variations of PAR --------------------------
            # PAR is a sinusoidal function with maximumm at noon (90°) and 0 at 0° zenith (?) angle.
            # Conversion factor from beta to a normalised x value (share of 1)
            self.beta_norm = 1 / 90. * self.beta_direction
            # self.report(self.beta_norm, "betanorm")

            # Conversion of the integral into cumulative function scaled to daily PAR gives potential PAR (w/out shade) during 2 beta angles
            self.PARdir_pot_2_beta = ifthenelse(self.HeightPlant_L[SC] == self.HeightPlant_L[IC], 0,
            self.PARdirect / (1 + exp(-(self.beta_norm - 0.5244) / 0.177)))  # [W / m^2]
            # Original: self.PARdir_pot_2_beta = ifthenelse(self.HeightTree == self.HeightPlant_L[loopIndex], 0, 2 * self.PARdirect / (1 + exp(-(self.beta_norm - 0.5244) / 0.177))) # [W / m^2]
            # self.report(self.PARdir_pot_2_beta, "pardr2b")

            self.PARdiff_pot_2_beta = ifthenelse(self.HeightPlant_L[SC] == self.HeightPlant_L[IC], 0,
            self.PARdiffuse / (1 + exp(-(self.beta_norm - 0.5244) / 0.177)))  # [W / m^2]
            # self.report(self.PARdiff_pot_2_beta, "pardf2b")

            # Calculation of gamma (daily time under open skies). Test: PARdir_pot_2_beta + PARdir_2_gamma = PARdirect
            self.PARdir_2_gamma = self.PARdirect - self.PARdir_pot_2_beta  # [W / m^2]
            # self.report(self.PARdir_2_gamma, "PARdr2G")
            self.PARdiff_2_gamma = self.PARdiffuse - self.PARdiff_pot_2_beta  # [W / m^2]
            # self.report(self.PARdiff_2_gamma, "PARdf2G")
            # -------------------------- Light available for both species --------------------------
            # Light transmission as a function of extinction factor k and LAI of the taller species at given shading angle beta
            self.PARdir_underCanopy = ifthenelse(self.HeightPlant_L[SC] > self.HeightPlant_L[IC],
            self.PARdir_pot_2_beta * exp(-self.k_dirtotal_L[SC] * self.LAItot_L[SC]),
            ifthenelse(self.HeightPlant_L[SC] < self.HeightPlant_L[IC], self.PARdir_pot_2_beta * exp(-self.k_dirtotal_L[IC] * self.LAItot_L[IC]), 0))  # [W / m^2]
            # self.report(self.PARdir_underCanopy, "pardrUC")

            self.PARdiff_underCanopy = ifthenelse(self.HeightPlant_L[SC] > self.HeightPlant_L[IC],
            self.PARdiff_pot_2_beta * exp(-self.k_diff * self.LAItot_L[SC]),
            ifthenelse(self.HeightPlant_L[SC] < self.HeightPlant_L[IC], self.PARdiff_pot_2_beta * exp(-self.k_diff * self.LAItot_L[IC]), 0))  # [W / m^2]
            # self.report(self.PARdiff_underCanopy, "pardfUC")

            # PAR for the lower species as the sum of sunlight during beta and gamma angles of the day
            self.PARdir_lower = ifthenelse(self.LC_IC_bool == 0, 0, self.PARdir_2_gamma + self.PARdir_underCanopy)
            # self.report(self.PARdir_lower, "parDrL")
            self.PARdiff_lower = ifthenelse(self.LC_IC_bool == 0, 0, self.PARdiff_2_gamma + self.PARdiff_underCanopy)  # [W / m^2]
            # self.report(self.PARdiff_lower, "parDfL")
            self.PARdir_relative = ifthenelse(self.PARdirect == 0, 0, self.PARdir_lower / self.PARdirect)
            # self.report(self.PARdir_relative, "parDirR")
            self.PARdiff_relative = ifthenelse(self.PARdiffuse == 0, 0, self.PARdiff_lower / self.PARdiffuse)
            # self.report(self.PARdiff_relative, "parDifR")
            
            # This one is for the erosion module
            self.height_trunk_min = min(self.HeightTrunk_L[SC], self.HeightTrunk_L[IC])
            self.height_canopy_min = min(self.HeightCanopy_L[SC], self.HeightCanopy_L[IC])
            

        else:
            self.averageHSpecies = self.HeightPlant_L[loopIndex]
            self.PARdir_lower = self.PARdirect
            self.PARdiff_lower = self.PARdiffuse
            self.beta_triangle_rad = scalar(0)
            self.height_trunk_min = self.HeightTrunk_L[SC]
            self.height_canopy_min = self.HeightCanopy_L[SC]

        for loopIndex in range(self.IC_rounds):
            # print("read IC land cover block 2, round %d" % (loopIndex + 1))
            if loopIndex == SC:
                self.PARdirect_L[loopIndex] = ifthenelse(self.HeightPlant_L[loopIndex] < self.averageHSpecies, self.PARdir_lower, self.PARdirect)
                # self.report(self.PARdirect_L[loopIndex], "pardrSC")
                self.PARdiffuse_L[loopIndex] = ifthenelse(self.HeightPlant_L[loopIndex] < self.averageHSpecies, self.PARdiff_lower, self.PARdiffuse)
                # self.report(self.PARdiffuse_L[loopIndex], "pardfSC")

            if loopIndex == IC:
                self.PARdirect_L[loopIndex] = ifthenelse(pcror(self.LC_IC_bool == 0, self.VegPer_L[loopIndex] == 0), 0, ifthenelse(self.HeightPlant_L[loopIndex] < self.averageHSpecies, self.PARdir_lower, self.PARdirect))
                # self.report(self.PARdirect_L[loopIndex], "pardrIC")

                self.PARdiffuse_L[loopIndex] = ifthenelse(pcror(self.LC_IC_bool == 0, self.VegPer_L[loopIndex] == 0), 0, ifthenelse(self.HeightPlant_L[loopIndex] < self.averageHSpecies, self.PARdiff_lower, self.PARdiffuse))
                # self.report(self.PARdiffuse_L[loopIndex], "pardfIC")
            # Factor that adapts canopy shape to shading (sun-loving plants will stretch as r/h will be reduced)
            # High betarad (close to 90, corresponding to dense stands) will induce a strong stretching effect through reduction of self.CrownShape_L
# Why not betatanImproved instead of Beta_rad?
            self.ShadeToleranceFactor_L[loopIndex] = ifthenelse(pcror(self.beta_triangle_rad == 0, self.HeightPlant_L[loopIndex] >= self.averageHSpecies),
            scalar(1), self.beta_triangle_rad / 90. * (0.998 + self.ShadeToleranceInput_L[loopIndex] * 0.002))
            # Shade factor < 1 leads to lower shape factor, i.e. relatively taller canopy
            self.CrownShape_L[loopIndex] = ifthenelse(self.VegPer_L[loopIndex] == 0, 1, min(3, max(0.01, ifthenelse(pcrand(self.HeightPlant_L[loopIndex] < self.averageHSpecies, self.PlantPlant != 1), -0.01 * (1 - self.ShadeToleranceFactor_L[loopIndex]), 0) + lookupscalar(self.CanopyStructureLUT, 6, self.PlantParameters_L[loopIndex]))))  # Green canopy Crown Radius/Height ratio
            #  self.CrownShape_L[loopIndex] = ifthenelse(pcror(self.JulianDay == self.PlantingDay1_L[loopIndex], self.JulianDay == self.PlantingDay2_L[loopIndex]), ifthenelse(self.Plantation_Switch_L[loopIndex] == 1, lookupscalar(self.CanopyStructureLUT, 6, self.PlantParameters_L[loopIndex]), 0.000001), self.CrownShape_L[loopIndex])    # Green canopy CrownRadius_L[loopIndex]/Height ratio

            # §§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§
            # §§§§§§ Assimilation and Dry Matter Production §§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§
            # §§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§
            self.ReflHorLeaf_L[loopIndex] = ifthenelse(self.AlbedoPlant_L[loopIndex] >= 1, 0, (1 - sqrt(1 - self.AlbedoPlant_L[loopIndex])) / (1. + sqrt(1 - self.AlbedoPlant_L[loopIndex])))  # [] Reflection of a horizontal leaf
            # self.report(self.ReflHorLeaf_L[loopIndex], "refholea")

            # Supit: Reflection coefficient of a green leaf canopy (ReflSpherCan): Part of the total incoming photosynthetically active radiation flux is reflected by the canopy.
            # The reflection coefficient is defined as fraction of the downward radiation flux that is reflected by the whole canopy.
            # The first term denotes the canopy reflection of horizontal leaves and the second term is the approximate correction factor for a spherical leaf angle distribution (different sinbeta refer to different day times - integration over the day).
            # According to Goudriaan (1977), the reflection coefficient of a green leaf canopy with a random spherical leaf angle equals:
            self.ReflSpherCan1_L[loopIndex] = ifthenelse(pcror(self.VegPer_L[loopIndex] == 0, 1.6 * self.sinbeta1 == -1), 0, self.ReflHorLeaf_L[loopIndex] * 2 / (1 + 1.6 * self.sinbeta1))  # [] Reflection of a spherical canopy, sinbeta 1,2,3 refer to different elevations of the sun
            self.ReflSpherCan2_L[loopIndex] = ifthenelse(pcror(self.VegPer_L[loopIndex] == 0, 1.6 * self.sinbeta2 == -1), 0, self.ReflHorLeaf_L[loopIndex] * 2 / (1 + 1.6 * self.sinbeta2))  # self.dsinbeta_corr instead of sinbeta  -     OK?
            self.ReflSpherCan3_L[loopIndex] = ifthenelse(pcror(self.VegPer_L[loopIndex] == 0, 1.6 * self.sinbeta3 == -1), 0, self.ReflHorLeaf_L[loopIndex] * 2 / (1 + 1.6 * self.sinbeta3))
            # Integration over 3 canopy layers:
            self.ReflSpherCan_L[loopIndex] = self.ReflSpherCan1_L[loopIndex] * 0.2777778 + self.ReflSpherCan2_L[loopIndex] * 0.4444444 + self.ReflSpherCan3_L[loopIndex] * 0.2777778
            # Total direct radiation flux. k_dirblack is absorption of a "black" leaf without reflection and transmission
            self.k_dirtotal_L[loopIndex] = self.k_dirblack * sqrt(1 - self.AlbedoPlant_L[loopIndex])  # []

            # ------ Gaussian integration over three canopy depths. LAI_i = (0.5 + i * sqrt(0.15)), where i takes values -1, 0, 1 for the three layers
            self.LAI1_L[loopIndex] = self.LAItot_L[loopIndex] * 0.1127017  # []
            self.LAI2_L[loopIndex] = self.LAItot_L[loopIndex] * 0.5
            self.LAI3_L[loopIndex] = self.LAItot_L[loopIndex] * 0.8872983
            # Supit: Diffuse and direct radiation fluxes have different extinction coefficients, resulting in different light profiles within the canopy.
            # Therefore three different radiation fluxes are distinguished (see below, a), b) and c))
            # a) Diffuse flux, with extinction coefficient k_diff; integrated over 3 canopy layers
            self.DiffPARAbsorbed1_L[loopIndex] = ifthenelse(self.VegPer_L[loopIndex] == 0, 0, (1 - self.ReflSpherCan_L[loopIndex]) * self.PARdiffuse_L[loopIndex] * self.k_diff * exp(-self.k_diff * self.LAI1_L[loopIndex]))  # [J m^ - 2 s^ - 1]    =  [W m^ - 2]
            self.DiffPARAbsorbed2_L[loopIndex] = ifthenelse(self.VegPer_L[loopIndex] == 0, 0, (1 - self.ReflSpherCan_L[loopIndex]) * self.PARdiffuse_L[loopIndex] * self.k_diff * exp(-self.k_diff * self.LAI2_L[loopIndex]))
            self.DiffPARAbsorbed3_L[loopIndex] = ifthenelse(self.VegPer_L[loopIndex] == 0, 0, (1 - self.ReflSpherCan_L[loopIndex]) * self.PARdiffuse_L[loopIndex] * self.k_diff * exp(-self.k_diff * self.LAI3_L[loopIndex]))
            # b) Total direct flux, with extinction coefficient k_dirtotal_L; integrated over 3 canopy layers
            self.DirOrigAbsPAR1_L[loopIndex] = ifthenelse(self.VegPer_L[loopIndex] == 0, 0, (1 - self.ReflSpherCan_L[loopIndex]) * self.PARdirect_L[loopIndex] * self.k_dirtotal_L[loopIndex] * exp(-self.k_dirtotal_L[loopIndex] * self.LAI1_L[loopIndex]))  # [J m^ - 2 s^ - 1]  =  [W m^ - 2]
            self.DirOrigAbsPAR2_L[loopIndex] = ifthenelse(self.VegPer_L[loopIndex] == 0, 0, (1 - self.ReflSpherCan_L[loopIndex]) * self.PARdirect_L[loopIndex] * self.k_dirtotal_L[loopIndex] * exp(-self.k_dirtotal_L[loopIndex] * self.LAI2_L[loopIndex]))
            self.DirOrigAbsPAR3_L[loopIndex] = ifthenelse(self.VegPer_L[loopIndex] == 0, 0, (1 - self.ReflSpherCan_L[loopIndex]) * self.PARdirect_L[loopIndex] * self.k_dirtotal_L[loopIndex] * exp(-self.k_dirtotal_L[loopIndex] * self.LAI3_L[loopIndex]))
            # c) Direct component of direct flux, with extinction coefficient k_dirblack; integrated over 3 canopy layers
            self.DirLightAbsPAR1_L[loopIndex] = ifthenelse(self.VegPer_L[loopIndex] == 0, 0, (1 - self.AlbedoPlant_L[loopIndex]) * self.PARdirect_L[loopIndex] * self.k_dirblack * exp(-self.k_dirblack * self.LAI1_L[loopIndex]))  # [W m^ - 2]
            self.DirLightAbsPAR2_L[loopIndex] = ifthenelse(self.VegPer_L[loopIndex] == 0, 0, (1 - self.AlbedoPlant_L[loopIndex]) * self.PARdirect_L[loopIndex] * self.k_dirblack * exp(-self.k_dirblack * self.LAI2_L[loopIndex]))
            self.DirLightAbsPAR3_L[loopIndex] = ifthenelse(self.VegPer_L[loopIndex] == 0, 0, (1 - self.AlbedoPlant_L[loopIndex]) * self.PARdirect_L[loopIndex] * self.k_dirblack * exp(-self.k_dirblack * self.LAI3_L[loopIndex]))

            # Total absorbed flux for shaded leaves = absorbed diffuse radiation and absorbed diffuse radiation of indirect component of direct radiation (absorbed flux of total radiation minus the absorbed flux of the direct component of the direct radiation); integrated over 3 canopy layers
            self.TotShadedLeafAbsPAR1_L[loopIndex] = ifthenelse(self.VegPer_L[loopIndex] == 0, 0, self.DiffPARAbsorbed1_L[loopIndex] + self.DirOrigAbsPAR1_L[loopIndex] - self.DirLightAbsPAR1_L[loopIndex])  # [W m^ - 2]
            self.TotShadedLeafAbsPAR2_L[loopIndex] = ifthenelse(self.VegPer_L[loopIndex] == 0, 0, self.DiffPARAbsorbed2_L[loopIndex] + self.DirOrigAbsPAR2_L[loopIndex] - self.DirLightAbsPAR2_L[loopIndex])
            self.TotShadedLeafAbsPAR3_L[loopIndex] = ifthenelse(self.VegPer_L[loopIndex] == 0, 0, self.DiffPARAbsorbed3_L[loopIndex] + self.DirOrigAbsPAR3_L[loopIndex] - self.DirLightAbsPAR3_L[loopIndex])

            # Direct flux absorbed by sun leaves, integrated over 3 different day times (sun elevation sin beta)
            self.AbsorpSunLeaf1_L[loopIndex] = ifthenelse(pcror(self.VegPer_L[loopIndex] == 0, self.sinbeta1 == 0), 0, (1 - self.AlbedoPlant_L[loopIndex]) * self.PARdirect_L[loopIndex] / self.sinbeta1)  # [W m^ - 2]
            self.AbsorpSunLeaf2_L[loopIndex] = ifthenelse(pcror(self.VegPer_L[loopIndex] == 0, self.sinbeta2 == 0), 0, (1 - self.AlbedoPlant_L[loopIndex]) * self.PARdirect_L[loopIndex] / self.sinbeta2)
            self.AbsorpSunLeaf3_L[loopIndex] = ifthenelse(pcror(self.VegPer_L[loopIndex] == 0, self.sinbeta3 == 0), 0, (1 - self.AlbedoPlant_L[loopIndex]) * self.PARdirect_L[loopIndex] / self.sinbeta3)

            # ------ From here on everything is in [Mg/ha]    -----------------------------------------------
            self.TempAdjFactor_L[loopIndex] = ifthenelse(pcror(self.Toptlow_L[loopIndex] == 0, self.T < self.TDbase_L[loopIndex]), 0, ifthenelse(self.T < self.Toptlow_L[loopIndex], 1 / (self.Toptlow_L[loopIndex] - self.TDbase_L[loopIndex]) * (self.T - self.TDbase_L[loopIndex]), ifthenelse(self.T <= self.TDmax1_L[loopIndex], 1, (1 - 0.5 / (self.TDmax2_L[loopIndex] - self.TDmax1_L[loopIndex]) * (self.T - self.TDmax1_L[loopIndex])))))
            # self.report(self.TempAdjFactor_L[loopIndex], "tAdjFac")
            self.AMD_L[loopIndex] = ifthenelse(self.VegPer_L[loopIndex] == 0, 0,
            0.001 * self.TempAdjFactor_L[loopIndex] * 30 / 44. *
            ifthenelse(self.D_L[loopIndex] <= self.AMD_D1_L[loopIndex], self.AMD_P1_L[loopIndex],  # [MgCH2O ha - 1 h - 1]
            ifthenelse(self.D_L[loopIndex] >= self.AMD_D2_L[loopIndex], self.AMD_P2_L[loopIndex],
            (self.AMD_P2_L[loopIndex] - self.AMD_P1_L[loopIndex]) / (self.AMD_D2_L[loopIndex] - self.AMD_D1_L[loopIndex])
            * self.D_L[loopIndex] + (self.AMD_P1_L[loopIndex] - (self.AMD_P2_L[loopIndex] - self.AMD_P1_L[loopIndex])
            / (self.AMD_D2_L[loopIndex] - self.AMD_D1_L[loopIndex]) * self.AMD_D1_L[loopIndex]))))

            # Supit: "It is assumed, that the initial light use efficiency is always higher than 2.0 [kg ha-1 leaf h-1]". Das hat er wohl auf AMD bezogen (s. ASSIM.FOR), sonst stimmt auch die Einheit nicht
            # Haxeltine & Prentice (1996): Decrease of LUE with increasing PAR und temperature; shade leaves more efficient than sun leaves. For gross photosynthesis modelled around 1.8 (30°C) to 2.8 (10°C) gC per MJ PAR
            # Ebd.: Russell et al (1989), in a review of empirical studies, found measured values of LUE for crop ecosystems of 1.1 - 1.4 gC / MJ IPAR.
            # Cannell et al (1987) measured values of 1.58 and 1.13 gC / MJ IPAR for stands of short-rotation willows, growing with and without irrigation.
            # Ruimy et al (1994) 0.6 gC/MJ IPAR for tropical and subtropical forests
            # Runyon (1994) Oregon forests. 0.7 - 2.17 g biomass / MJ NPP, whereby BGB is > AGB
            # All these data refer to net biomass / C, while here gross assimilation is calculated. Respiration can be 30-70% of gross (Haxeltine), this has to be compensated in the LUE
            # EFFTB in WOFOST is given around 0.4-0.5 kg/ha/h/J*m2*s, depending on crop and temperature
            # 1 gC / MJ corresponds to 0.00072 [(Mg biomass / ha / h) / (J / m2 /s)]. http://www.onlineconversion.com/energy.htm : 1 watthour = 0.0036 megajoule
            # Medlyn (1997). Tree Physiology 18:167-176. LUE inverse function of PAR. At PAR 200µmol/sqm/s LUR is 2.7 gC/MJ, at PAR 1300 LUE is 0.8.
            # 1gC/MJ = 0.0000857 (Mg biomass/ha/h)/(W/sqm) bei 0.42gC/g biomass
            self.LUEshaded = scalar(0.003)  # [(Mg ha^ - 1 h^ - 1)/(W m^ - 2)]      # Wert 0.003
            self.LUEsun = scalar(0.001)  # [(Mg ha^ - 1 h^ - 1)/(W m^ - 2)]

            # Instantaneous gross assimilation: The absorbed amount of radiation is introduced into an assimilation-light response function to obtain the CO2 assimilation-light response for individual leaves; integrated over 3 canopy layers
            # Removed "max(2., self.AMD..." from these and AssimSunLeaf1 equations (minimum referred to LUE, not AMD, and was in kg, not Mg)
            self.AssimShaded1_L[loopIndex] = ifthenelse(self.AMD_L[loopIndex] == 0, 0, self.AMD_L[loopIndex] * (1 - exp(-self.TotShadedLeafAbsPAR1_L[loopIndex] * self.LUEshaded / max(0.002, self.AMD_L[loopIndex]))))  # [MgCH2O ha - 1 h - 1]
            self.AssimShaded2_L[loopIndex] = ifthenelse(self.AMD_L[loopIndex] == 0, 0, self.AMD_L[loopIndex] * (1 - exp(-self.TotShadedLeafAbsPAR2_L[loopIndex] * self.LUEshaded / max(0.002, self.AMD_L[loopIndex]))))
            self.AssimShaded3_L[loopIndex] = ifthenelse(self.AMD_L[loopIndex] == 0, 0, self.AMD_L[loopIndex] * (1 - exp(-self.TotShadedLeafAbsPAR3_L[loopIndex] * self.LUEshaded / max(0.002, self.AMD_L[loopIndex]))))

            # ------ Integration of canopy top over different sun angles, integrated over 3 different daytimes (AbsorpSunLeaf1_L) and canopy layers (AssimShaded1_L)?
            # Term (self.AMD_L[loopIndex] - self.AssimShaded1_L[loopIndex]) relatively increases AssimSunLeaf when AssimShadeLeaf is low (compensation), is this correct in WOFOST?
            self.AssimSunLeaf1_L[loopIndex] = ifthenelse(pcror(self.AbsorpSunLeaf1_L[loopIndex] == 0, self.AMD_L[loopIndex] == 0), 0, ifthenelse(pcror(self.AbsorpSunLeaf1_L[loopIndex] <= 0, self.LUEsun == 0), self.AssimShaded1_L[loopIndex],  # [MgCH2O ha - 1 h - 1]
            self.AMD_L[loopIndex] * (1 - (self.AMD_L[loopIndex] - self.AssimShaded1_L[loopIndex]) * (1 - exp(-self.AbsorpSunLeaf1_L[loopIndex] * self.LUEsun / max(0.002, self.AMD_L[loopIndex]))) / (self.LUEsun * self.AbsorpSunLeaf1_L[loopIndex]))))
            self.AssimSunLeaf2_L[loopIndex] = ifthenelse(pcror(self.AbsorpSunLeaf1_L[loopIndex] == 0, self.AMD_L[loopIndex] == 0), 0, ifthenelse(pcror(self.AbsorpSunLeaf2_L[loopIndex] <= 0, self.LUEsun == 0), self.AssimShaded2_L[loopIndex],
            self.AMD_L[loopIndex] * (1 - (self.AMD_L[loopIndex] - self.AssimShaded2_L[loopIndex]) * (1 - exp(-self.AbsorpSunLeaf2_L[loopIndex] * self.LUEsun / max(0.002, self.AMD_L[loopIndex]))) / (self.LUEsun * self.AbsorpSunLeaf2_L[loopIndex]))))
            self.AssimSunLeaf3_L[loopIndex] = ifthenelse(pcror(self.AbsorpSunLeaf1_L[loopIndex] == 0, self.AMD_L[loopIndex] == 0), 0, ifthenelse(pcror(self.AbsorpSunLeaf3_L[loopIndex] <= 0, self.LUEsun == 0), self.AssimShaded3_L[loopIndex],
            self.AMD_L[loopIndex] * (1 - (self.AMD_L[loopIndex] - self.AssimShaded3_L[loopIndex]) * (1 - exp(-self.AbsorpSunLeaf3_L[loopIndex] * self.LUEsun / max(0.002, self.AMD_L[loopIndex]))) / (self.LUEsun * self.AbsorpSunLeaf3_L[loopIndex]))))

            #===================================================================
            # self.AssimSunLeaf1_L[loopIndex] = ifthenelse(self.AMD_L[loopIndex] == 0, 0, ifthenelse(pcror(self.AbsorpSunLeaf1_L[loopIndex] <= 0, self.LUEsun == 0), self.AssimShaded1_L[loopIndex],  # [MgCH2O ha - 1 h - 1]
            # self.AMD_L[loopIndex] * (1 - exp(-self.AbsorpSunLeaf1_L[loopIndex] * self.LUEsun / self.AMD_L[loopIndex]))))
            # self.AssimSunLeaf2_L[loopIndex] = ifthenelse(self.AMD_L[loopIndex] == 0, 0, ifthenelse(pcror(self.AbsorpSunLeaf2_L[loopIndex] <= 0, self.LUEsun == 0), self.AssimShaded2_L[loopIndex],  # [MgCH2O ha - 1 h - 1]
            # self.AMD_L[loopIndex] * (1 - exp(-self.AbsorpSunLeaf2_L[loopIndex] * self.LUEsun / self.AMD_L[loopIndex]))))
            # self.AssimSunLeaf3_L[loopIndex] = ifthenelse(self.AMD_L[loopIndex] == 0, 0, ifthenelse(pcror(self.AbsorpSunLeaf3_L[loopIndex] <= 0, self.LUEsun == 0), self.AssimShaded3_L[loopIndex],  # [MgCH2O ha - 1 h - 1]
            # self.AMD_L[loopIndex] * (1 - exp(-self.AbsorpSunLeaf3_L[loopIndex] * self.LUEsun / self.AMD_L[loopIndex]))))
            #===================================================================


            # Fraction of sun leaves from WOFOST; integrated over 3 canopy layers
            # The fraction self.PARdirect_L[loopIndex] / self.PARdirect assigns a higher proportion of (higher LUE) shade leaves to the lower species
            self.FracSunLeaves1_L[loopIndex] = self.PARdirect_L[loopIndex] / self.PARdirect * exp(-self.k_dirblack * self.LAI1_L[loopIndex])  # []
            self.FracSunLeaves2_L[loopIndex] = self.PARdirect_L[loopIndex] / self.PARdirect * exp(-self.k_dirblack * self.LAI2_L[loopIndex])
            self.FracSunLeaves3_L[loopIndex] = self.PARdirect_L[loopIndex] / self.PARdirect * exp(-self.k_dirblack * self.LAI3_L[loopIndex])

            # Assimilation per canopy layer? Fraction of sun leaves is integrated over canopy layers, AssimSunLeaves over  day times
            self.AssimLayer1_L[loopIndex] = self.FracSunLeaves1_L[loopIndex] * self.AssimSunLeaf1_L[loopIndex] + (1 - self.FracSunLeaves1_L[loopIndex]) * self.AssimShaded1_L[loopIndex]  # [MgCH2O ha - 1 h - 1]
            self.AssimLayer2_L[loopIndex] = self.FracSunLeaves2_L[loopIndex] * self.AssimSunLeaf2_L[loopIndex] + (1 - self.FracSunLeaves2_L[loopIndex]) * self.AssimShaded2_L[loopIndex]
            self.AssimLayer3_L[loopIndex] = self.FracSunLeaves3_L[loopIndex] * self.AssimSunLeaf3_L[loopIndex] + (1 - self.FracSunLeaves3_L[loopIndex]) * self.AssimShaded3_L[loopIndex]

            self.CanopyGrossAssim_L[loopIndex] = (self.AssimLayer1_L[loopIndex] * 0.2777778 + self.AssimLayer2_L[loopIndex] * 0.4444444 + self.AssimLayer3_L[loopIndex] * 0.2777778) * self.LAItot_L[loopIndex]  # * self.canopyCover_L[loopIndex]     # [MgCH2O ha - 1 h - 1] #GC adjusted by area occupied by plant canopy
            self.DailyCanopyGrossAssim_L[loopIndex] = ifthenelse(pcrand(self.D_L[loopIndex] > 0, self.D_L[loopIndex] <= 2), self.CanopyGrossAssim_L[loopIndex] * self.DayLength, 0)  # [MgCH2O/ha/d]
            # ------ Water stress and respiration  -----------------------------------------------
            # Orig: self.WaterStress_L[loopIndex] = ifthenelse(pcror(self.VegPer_L[loopIndex] != 1, self.TranspPot_L[loopIndex] == 0), 1,
            self.WaterStress_L[loopIndex] = ifthenelse(self.WaterLimit_L[loopIndex] > 0, self.WaterLimit_L[loopIndex],
            ifthenelse(pcror(self.TranspPot_L[loopIndex] == 0, self.PlantPlant_L[loopIndex] == 1), 1,
            max(0.01, min(1, self.TranspAct_L[loopIndex] / self.TranspPot_L[loopIndex]))))  # [] 1    =  no stress or not planted
            # self.report(self.WaterStress_L[SC], "watSt" + loop_index_string(loopIndex))

            self.WatAdjAssim_L[loopIndex] = ifthenelse(pcrand(self.T >= self.TDbase_L[loopIndex], self.T <= self.TDmax2_L[loopIndex]), self.WaterStress_L[loopIndex] * self.DailyCanopyGrossAssim_L[loopIndex], 0)
            # self.report(self.WatAdjAssim_L[loopIndex], "WatAs" + loop_index_string(loopIndex))
            
            # ---------------------------------------------------------------------
            # -- Maintenance respiration, net assimilation, conversion to biomass  --
            # ---------------------------------------------------------------------
            self.RespTemp = self.Q10 ** ((self.T - 25) / 10.)  # []
# GC - gibt es eine Referenz für diese Groessen?
            # GC Version self.MaintRespirationShoot_L[loopIndex] = min(self.WatAdjAssim_L[loopIndex], self.MaintRespCoeff_L[loopIndex] * (1.25 * self.Wlv_L[loopIndex] + 0.01 * self.Wst_L[loopIndex] + 0.25 * self.Wso_L[loopIndex]) * self.RespTemp)    # [MgCH2O/day/ha]
            self.MaintRespirationShoot_L[loopIndex] = min(self.WatAdjAssim_L[loopIndex], (self.MaintRespCoeffStem_L[loopIndex] * self.Wst_L[loopIndex] + self.MaintRespCoeffLeaves_L[loopIndex] * (self.Wlv_L[loopIndex] + self.Wso_L[loopIndex])) * self.RespTemp)
            # self.MaintRespirationRoot_L[loopIndex] = min(self.WatAdjAssim_L[loopIndex], self.MaintRespCoeff_L[loopIndex] * 0.5 * self.Wrt_L[loopIndex] * self.RespTemp)  # [MgCH2O/day/ha]
# GC - should maintenance respiration not potentially exceed assimilation?
            self.MaintRespirationRoot_L[loopIndex] = min(self.WatAdjAssim_L[loopIndex], (self.MaintRespCoeffLeaves_L[loopIndex] * self.WrtFine_L[loopIndex] + self.MaintRespCoeffStem_L[loopIndex] * self.WrtCoarse_L[loopIndex]) * self.RespTemp)
            # self.report(self.MaintRespirationRoot_L[SC], "mtRspR")
            #===================================================================
# GC - gibt es eine Referenz für diese Groessen?
            # # GC Version self.MaintRespirationRoot_L[loopIndex] = min(self.WatAdjAssim_L[loopIndex], self.MaintRespCoeff_L[loopIndex] * (0.5 * self.WrtFine_L[loopIndex] + 0.01 * self.WrtCoarse_L[loopIndex]) * self.RespTemp)  # [MgCH2O/day/ha]
            # self.MaintRespirationLeaves_L[loopIndex] = min(self.WatAdjAssim_L[loopIndex], self.MaintRespCoeff_L[loopIndex] * 1.25 * self.Wlv_L[loopIndex] * self.RespTemp * 0.68)     # [MgDM/day/ha]
            # self.MaintRespirationStem_L[loopIndex] = min(self.WatAdjAssim_L[loopIndex], self.MaintRespCoeffStem_L[loopIndex] * self.Wst_L[loopIndex] * exp(-0.003 * self.Wst_L[loopIndex]) * self.RespTemp * 0.68)  # [MgDM/day/ha]
            # self.MaintRespirationStorage_L[loopIndex] = min(self.WatAdjAssim_L[loopIndex], self.MaintRespCoeff_L[loopIndex] * 0.25 * self.Wso_L[loopIndex] * self.RespTemp * 0.68)  # [MgDM/day/ha]
            # self.MaintRespirationRootfine_L[loopIndex] = min(self.WatAdjAssim_L[loopIndex], self.MaintRespCoeff_L[loopIndex] * 0.5 * self.WrtFine_L[loopIndex] * self.RespTemp * 0.68)  # [MgDM/day/ha]
            # self.MaintRespirationRootcoarse_L[loopIndex] = min(self.WatAdjAssim_L[loopIndex], self.MaintRespCoeffStem_L[loopIndex] * self.WrtCoarse_L[loopIndex] * exp(-0.003 * self.Wst_L[loopIndex]) * self.RespTemp * 0.68)  # [MgDM/day/ha] decreasing proportional maint.resp. due to dead wood with increasing stem biomass
            # self.MaintRespirationRoot_L[loopIndex] = self.MaintRespirationRootfine_L[loopIndex] + self.MaintRespirationRootcoarse_L[loopIndex]
            # self.MaintRespirationShoot_L[loopIndex] = self.MaintRespirationLeaves_L[loopIndex] + self.MaintRespirationStem_L[loopIndex] + self.MaintRespirationStorage_L[loopIndex]
            #===================================================================
            
            self.MaintRespiration_L[loopIndex] = self.MaintRespirationShoot_L[loopIndex] + self.MaintRespirationRoot_L[loopIndex]
            # self.report(self.MaintRespiration_L[loopIndex], "MR" + loop_index_string(loopIndex))

            # Can be negative
            self.NetAssim_L[loopIndex] = self.WatAdjAssim_L[loopIndex] - self.MaintRespiration_L[loopIndex]  # [MgDM/d/ha]
            # self.report(self.NetAssim_L[loopIndex], "netas" + loop_index_string(loopIndex))
            
            self.dWpot_L[loopIndex] = ifthenelse(self.VegPer_L[loopIndex] != 1, 0, max(0, 0.68 * self.NetAssim_L[loopIndex]))  # [MgDM/d/ha]
            #===================================================================
            # self.report(self.dWpot_L[loopIndex], "dwPot" + loop_index_string(loopIndex))

            # self.dWpot_L[loopIndex] = if(self.VegPer_L[loopIndex] != 1, 0, max(0, min(10 * self.TranspAct_L[loopIndex]/self.WUE_L[loopIndex], 0.68 * self.NetAssim_L[loopIndex])))   # [MgDM/d/ha], limiting factor self.TranspAct_L[loopIndex]/self.WUE_L[loopIndex] in mm/(l/kg) = (10000l/ha)/(l/0.001Mg) = 10 * Mg/ha, WUE_L[loopIndex] bezieht sich auf Biomasse nicht CH2O, daher an dieser Stelle
            # ---------------------------------------------------------------------
            # ------ Biomass partitioning and potential growth rates  -------------
            # ---------------------------------------------------------------------
            self.RootRatio_L[loopIndex] = ifthenelse(self.D_L[loopIndex] <= self.PRT_D1_L[loopIndex], self.PRT_P1_L[loopIndex],\
            ifthenelse(self.D_L[loopIndex] >= self.PRT_D2_L[loopIndex], self.PRT_P2_L[loopIndex],
            (self.PRT_P2_L[loopIndex] - self.PRT_P1_L[loopIndex]) / (self.PRT_D2_L[loopIndex] - self.PRT_D1_L[loopIndex]) * self.D_L[loopIndex]\
            + (self.PRT_P1_L[loopIndex] - (self.PRT_P2_L[loopIndex] - self.PRT_P1_L[loopIndex]) / (self.PRT_D2_L[loopIndex] - self.PRT_D1_L[loopIndex]) * self.PRT_D1_L[loopIndex])))
            
            self.ShootRatio_L[loopIndex] = 1 - self.RootRatio_L[loopIndex]
            # self.report(self.ShootRatio_L[loopIndex], "shootrat")

            self.LeafRatio_L[loopIndex] = ifthenelse(self.D_L[loopIndex] <= self.PLV_D1_L[loopIndex], self.PLV_P1_L[loopIndex],\
            ifthenelse(self.D_L[loopIndex] >= self.PLV_D2_L[loopIndex], self.PLV_P2_L[loopIndex],
            (self.PLV_P2_L[loopIndex] - self.PLV_P1_L[loopIndex]) / (self.PLV_D2_L[loopIndex] - self.PLV_D1_L[loopIndex]) * self.D_L[loopIndex]\
            + (self.PLV_P1_L[loopIndex] - (self.PLV_P2_L[loopIndex] - self.PLV_P1_L[loopIndex]) / (self.PLV_D2_L[loopIndex] - self.PLV_D1_L[loopIndex]) * self.PLV_D1_L[loopIndex])))
            
            self.HarvAllRatio_L[loopIndex] = ifthenelse(self.D_L[loopIndex] <= self.PSO_D1_L[loopIndex], self.PSO_P1_L[loopIndex], ifthenelse(self.D_L[loopIndex] >= self.PSO_D2_L[loopIndex], self.PSO_P2_L[loopIndex],
            (self.PSO_P2_L[loopIndex] - self.PSO_P1_L[loopIndex]) / (self.PSO_D2_L[loopIndex] - self.PSO_D1_L[loopIndex]) * self.D_L[loopIndex] + (self.PSO_P1_L[loopIndex] - (self.PSO_P2_L[loopIndex] - self.PSO_P1_L[loopIndex]) / (self.PSO_D2_L[loopIndex] - self.PSO_D1_L[loopIndex]) * self.PSO_D1_L[loopIndex])))
            
            # §§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§
            # §§§§§§ Reallocation of assimilates after pruning §§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§
            # §§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§
            # Case of pruning or grazing (Wlv > 0): Reallocation of assimilates that are being generated (not tapping an existing reserve pool)
            # Maximum duration of reallocation period after pruning or grazing event
            self.reall_count_max_L[loopIndex] = 50. # [days]
            # Window of reallocation between pruning day and max reallocation time, increasing with every time step
            self.reallocate_count_L[loopIndex] = ifthenelse(pcror(self.JulianDay == self.PruneDay1_L[loopIndex], self.JulianDay == self.PruneDay2_L[loopIndex]), 1,\
            ifthenelse(pcrand(self.reallocate_count_L[loopIndex] > 0, self.reallocate_count_L[loopIndex] < self.reall_count_max_L[loopIndex]),\
            self.reallocate_count_L[loopIndex] + 1, 0))
            
            # Reference leaf weight the day before pruning
            self.Wlv_ref_L[loopIndex] = ifthenelse(self.reallocate_count_L[loopIndex] == 0, 0,\
            ifthenelse(pcror(self.JulianDay == self.PruneDay1_L[loopIndex], self.JulianDay == self.PruneDay2_L[loopIndex]),\
            self.Wlv_L[loopIndex], self.Wlv_ref_L[loopIndex])) # wann wird das zurückgesetzt?
            # self.report(self.Wlv_ref_L[loopIndex], "wlvrf" + loop_index_string(loopIndex))

            # Assimilate allocation ratio to leaves is the reciprocal of the normalised difference between leaf mass before and after pruning
            self.leaf_ratio_pruned_L[loopIndex] = ifthenelse(self.Wlv_ref_L[loopIndex] == 0, 0,\
            (self.Wlv_ref_L[loopIndex] - self.Wlv_L[loopIndex]) / self.Wlv_ref_L[loopIndex])
            # self.report(self.leaf_ratio_pruned_L[loopIndex], "lratp" + loop_index_string(loopIndex))

            self.root_ratio_pruned_L[loopIndex] = (1 - self.leaf_ratio_pruned_L[loopIndex]) * self.RootRatio_L[loopIndex]
            # self.report(self.root_ratio_pruned_L[loopIndex], "rratp" + loop_index_string(loopIndex))

            self.harv_all_ratio_pruned_L[loopIndex] = (1 - self.leaf_ratio_pruned_L[loopIndex]) * self.HarvAllRatio_L[loopIndex]
            # self.report(self.harv_all_ratio_pruned_L[loopIndex], "hratp" + loop_index_string(loopIndex))

            # Switch: Reallocation rate is only read during reallocation period as long as Wlv has not recovered to 90% of the level before pruning
            self.LeafRatio_L[loopIndex] = ifthenelse(pcrand(self.reallocate_count_L[loopIndex] > 0,\
            self.Wlv_L[loopIndex] < 0.9 * self.Wlv_ref_L[loopIndex]), max(self.leaf_ratio_pruned_L[loopIndex], self.LeafRatio_L[loopIndex]), self.LeafRatio_L[loopIndex])
            # self.report(self.LeafRatio_L[loopIndex], "lrat" + loop_index_string(loopIndex))

            # Proportionale Aufteilung der restlichen Menge auf (roots), stems und harvest organs (bzw unter Stress keine Fruchtbildung?)
            self.RootRatio_L[loopIndex] = ifthenelse(pcrand(self.reallocate_count_L[loopIndex] > 0, self.Wlv_L[loopIndex] < 0.9 * self.Wlv_ref_L[loopIndex]), self.root_ratio_pruned_L[loopIndex], self.RootRatio_L[loopIndex])
            # self.report(self.RootRatio_L[loopIndex], "rrat" + loop_index_string(loopIndex))

            self.HarvAllRatio_L[loopIndex] = ifthenelse(pcrand(self.reallocate_count_L[loopIndex] > 0, self.Wlv_L[loopIndex] < 0.9 * self.Wlv_ref_L[loopIndex]), self.harv_all_ratio_pruned_L[loopIndex], self.HarvAllRatio_L[loopIndex])
            # self.report(self.HarvAllRatio_L[loopIndex], "hrat" + loop_index_string(loopIndex))
            
            self.StemRatio_L[loopIndex] = 1 - self.LeafRatio_L[loopIndex] - self.HarvAllRatio_L[loopIndex]
            # self.report(self.StemRatio_L[loopIndex], "srat" + loop_index_string(loopIndex))

#         for module in self.modules:
#             if callable(getattr(module, 'readGrasslandReservesDorm', None)):
#                 module.readGrasslandReservesDorm(self, loopIndex)

###############################################################
####### Testweiser Einbau von reservesCumDorm in Kernmodul
###############################################################
            self.Leaf_SinkRGR_max_L[loopIndex] = max(self.AMD_P1_L[loopIndex],self.AMD_P2_L[loopIndex]) \
            * 0.001 * 0.68 * self.DayLength * max(self.PLV_P1_L[loopIndex], self.PLV_P2_L[loopIndex]) 
            # --- stem sink f(LAI)
            # Explicitly calculated from difference between leaves and fruits (this should not be based on P1 and P2 but on LeafRatio and HarvAllRatio)
            self.PST_P1_L[loopIndex] = max(0, 1 - self.PLV_P1_L[loopIndex] - self.PSO_P1_L[loopIndex])
            self.PST_P2_L[loopIndex] = max(0, 1 - self.PLV_P2_L[loopIndex] - self.PSO_P2_L[loopIndex])
            self.leaf_stem_ratio_P1_L[loopIndex] = self.PLV_P1_L[loopIndex] / (self.PST_P1_L[loopIndex] + self.PLV_P1_L[loopIndex])
            self.leaf_stem_ratio_P2_L[loopIndex] = self.PLV_P2_L[loopIndex] / (self.PST_P2_L[loopIndex] + self.PLV_P2_L[loopIndex])
            
            self.leaf_stem_ratio_L[loopIndex] = ifthenelse(self.LAItot_L[loopIndex] <= self.LAIcritBranching_L[loopIndex], self.leaf_stem_ratio_P1_L[loopIndex], \
            ifthenelse(self.LAItot_L[loopIndex] >= self.LAIcrit_L[loopIndex], self.leaf_stem_ratio_P2_L[loopIndex],
            (self.leaf_stem_ratio_P2_L[loopIndex] - self.leaf_stem_ratio_P1_L[loopIndex]) \
            / (self.LAIcrit_L[loopIndex] - self.LAIcritBranching_L[loopIndex]) * \
            self.LAItot_L[loopIndex] + self.leaf_stem_ratio_P1_L[loopIndex])) #(self.leaf_stem_ratio_P1_L[loopIndex] - (self.leaf_stem_ratio_P2_L[loopIndex] - self.leaf_stem_ratio_P1_L[loopIndex]) / (self.LAIcrit_L[loopIndex] - self.LAIcritBranching_L[loopIndex]) * self.LAIcritBranching_L[loopIndex])))
            # --- stem sink f(D stage)
            #self.StemRatio_L[loopIndex] = self.ShootRatio_L[loopIndex] - self.LeafRatio_L[loopIndex] - self.HarvAllRatio_L[loopIndex]
            #self.leaf_stem_ratio_L[loopIndex] = ifthenelse(self.StemRatio_L[loopIndex] <= 0, 0, self.LeafRatio_L[loopIndex] / self.StemRatio_L[loopIndex])

            self.Root_Sink_L[loopIndex] = (1. - self.DormancyFactor_L[loopIndex]) \
            * self.AMD_L[loopIndex] * 0.68 * self.DayLength * (self.RootRatio_L[loopIndex] + self.RootRatio_L[loopIndex]\
            * (1 - (min(self.WaterStress_L[loopIndex], self.NPK_Const_L[loopIndex])) ** (0.0001 + self.Response_RootRatio_L[loopIndex])))
            
#             self.Root_Sink_L[loopIndex] = (1 - self.DormancyFactor_L[loopIndex]) \
#             * self.AMD_L[loopIndex] * 0.68 * self.DayLength * \
#             (self.RootRatio_L[loopIndex] + self.RootRatio_L[loopIndex] * \
#             (1 - (min(self.WaterStress_L[loopIndex], self.NPK_Const_L[loopIndex])) ** (0.0001 + self.Response_RootRatio_L[loopIndex])))
# Should be common naming, either seed or harvall
            self.Seed_Sink_L[loopIndex] = (1 - self.DormancyFactor_L[loopIndex]) \
            * self.AMD_L[loopIndex] * 0.68 * self.ShootRatio_L[loopIndex] * self.HarvAllRatio_L[loopIndex] * self.DayLength
            
            self.Leaf_Sink_L[loopIndex] = ifthenelse(self.D_L[loopIndex] < 1, 0, \
            ifthenelse(pcrand(self.LAItot_L[loopIndex] < self.LAIcrit_L[loopIndex], self.DormancyFactor_L[loopIndex] < 1), 
            min(self.Leaf_SinkRGR_max_L[loopIndex], 
            (1 - self.DormancyFactor_L[loopIndex]) * self.Leaf_SinkRGR_max_L[loopIndex] * exp(-self.LAItot_L[loopIndex] \
            / (self.LAIcrit_L[loopIndex] - self.LAItot_L[loopIndex] * 0.5))), 0))   # Mg/ha/d

            self.Stem_Sink_L[loopIndex] = ifthenelse(self.leaf_stem_ratio_L[loopIndex] <= 0, 0, \
            self.Leaf_Sink_L[loopIndex] / self.leaf_stem_ratio_L[loopIndex] * (1 - self.leaf_stem_ratio_L[loopIndex]))       # dormancy factor already included via leaf sink
            
            self.SinkDemand_L[loopIndex] = self.Root_Sink_L[loopIndex] + self.Seed_Sink_L[loopIndex] + self.Leaf_Sink_L[loopIndex] + self.Stem_Sink_L[loopIndex]
# Better var name needed                      
            self.dWpot_NetResp_L[loopIndex] = ifthenelse(self.VegPer_L[loopIndex] != 1, 0, 0.68 * self.NetAssim_L[loopIndex])  # [MgDM/d/ha]
            
            self.ReserveRemob_L[loopIndex] = min(self.ReserveRemobMax_L[loopIndex] * self.Wreserves_L[loopIndex], \
            max(self.SinkDemand_L[loopIndex] - self.dWpot_NetResp_L[loopIndex], 0))
                
            self.ReserveReplenish_L[loopIndex] = max(0, self.dWpot_NetResp_L[loopIndex] - self.SinkDemand_L[loopIndex])
                
            self.Wreserves_L[loopIndex] = ifthenelse(self.VegPer_L[loopIndex] == 0, scalar(0), \
            min(max(0, self.Wreserves_L[loopIndex] + self.ReserveReplenish_L[loopIndex] - self.ReserveRemob_L[loopIndex]), \
            self.ReserveFraction_max_L[loopIndex] * self.Wrt_L[loopIndex]))
                
            self.dWpot_SourceSink_L[loopIndex] = ifthenelse(self.VegPer_L[loopIndex] == 0, 0, \
            min(self.SinkDemand_L[loopIndex], max(0, self.ReserveRemob_L[loopIndex] + self.dWpot_NetResp_L[loopIndex])))
            self.dWpot_L[loopIndex] = self.dWpot_SourceSink_L[loopIndex]
            self.SinkLimited_L[loopIndex] = ifthenelse(self.SinkDemand_L[loopIndex] < self.ReserveRemob_L[loopIndex] + self.dWpot_NetResp_L[loopIndex], scalar(1), 0)

            self.RootRatio_L[loopIndex] = max(0, min(1, ifthenelse(self.SinkDemand_L[loopIndex] <= 0, 0, \
            self.Root_Sink_L[loopIndex] / self.SinkDemand_L[loopIndex])))
            self.HarvAllRatio_L[loopIndex] = max(0, min(1, ifthenelse(self.SinkDemand_L[loopIndex] <= 0, 0, \
            self.Seed_Sink_L[loopIndex] / self.SinkDemand_L[loopIndex])))
            self.LeafRatio_L[loopIndex] = max(0, min(1, ifthenelse(self.SinkDemand_L[loopIndex] <= 0, 0, \
            self.Leaf_Sink_L[loopIndex] / self.SinkDemand_L[loopIndex])))
            self.StemRatio_L[loopIndex] = max(0, min(1, ifthenelse(self.SinkDemand_L[loopIndex] <= 0, 0, \
            self.Stem_Sink_L[loopIndex] / self.SinkDemand_L[loopIndex])))

#             self.alloc_sum_check_L[loopIndex] = self.RootRatio_L[loopIndex] + self.HarvAllRatio_L[loopIndex] + self.LeafRatio_L[loopIndex] + self.StemRatio_L[loopIndex]  
###############################################################
 
        for loopIndex in range(self.IC_rounds): 
			# There was a function for coarse root growth (secondary diameter growth) which has been removed. Now user-defined part of Wrtfine is converted into Wrtcoarse
            # We keep the name dWrtFinePot to make clear that growth occurs only for fine roots
            self.dWrtFinePot_L[loopIndex] = self.dWpot_L[loopIndex] * self.RootRatio_L[loopIndex]  # [MgDM/d/ha]
            self.dWShootPot_L[loopIndex] = self.dWpot_L[loopIndex] * self.ShootRatio_L[loopIndex]
            self.dWlvPot_L[loopIndex] = self.dWShootPot_L[loopIndex] * self.LeafRatio_L[loopIndex]  # [MgDM/d/ha]
            self.dWsoPot_L[loopIndex] = self.dWShootPot_L[loopIndex] * self.HarvAllRatio_L[loopIndex]  # [MgDM/d/ha]
            self.dWstPot_L[loopIndex] = self.dWShootPot_L[loopIndex] - self.dWlvPot_L[loopIndex] - self.dWsoPot_L[loopIndex]  # [MgDM/d/ha]

            #===================================================================
            # GC version self.dWrt_L[loopIndex] = max(0, self.dWpotAssim_L[loopIndex] * self.RootRatio_L[loopIndex] - self.MaintRespirationRoot_L[loopIndex])  # [MgDM/d/ha]
            # GC version self.dWShootAssim_L[loopIndex] = self.dWpotAssim_L[loopIndex] * (1 - self.RootRatio_L[loopIndex])
            # self.dWlv_L[loopIndex] = max(0, max(self.dWShootAssim_L[loopIndex] * self.LeafRatio_L[loopIndex] - self.MaintRespirationLeaves_L[loopIndex], (self.dWShootAssim_L[loopIndex] - self.MaintRespirationShoot_L[loopIndex]) * self.LeafRatio_L[loopIndex]))  # [MgDM/d/ha] giving preference to leave over stem
            # self.dWso_L[loopIndex] = max(0, self.dWShootAssim_L[loopIndex] * self.HarvAllRatio_L[loopIndex] - self.MaintRespirationStorage_L[loopIndex])    # [MgDM/d/ha]
            # self.dWst_L[loopIndex] = max(0, self.dWShootAssim_L[loopIndex] - self.MaintRespirationShoot_L[loopIndex] - self.dWlv_L[loopIndex] - self.dWso_L[loopIndex])  # [MgDM/d/ha]
            # self.dWlvPot_L[loopIndex] = max(0, max(self.dWShootAssim_L[loopIndex] * self.LeafRatio_L[loopIndex] - self.MaintRespirationLeaves_L[loopIndex], (self.dWShootAssim_L[loopIndex] - self.MaintRespirationShoot_L[loopIndex]) * self.LeafRatio_L[loopIndex]))  # [MgDM/d/ha] giving preference to leave over stem
            # self.dWsoPot_L[loopIndex] = max(0, self.dWShootAssim_L[loopIndex] * self.HarvAllRatio_L[loopIndex] - self.MaintRespirationStorage_L[loopIndex])  # [MgDM/d/ha]
            # self.dWstPot_L[loopIndex] = max(0, self.dWShootAssim_L[loopIndex] - self.MaintRespirationShoot_L[loopIndex] - self.dWlv_L[loopIndex] - self.dWso_L[loopIndex])  # [MgDM/d/ha]
            #===================================================================

            # ---------------------------------------------------------------------
            # ------ Plant target concentrations at current development stage  ----
            # ---------------------------------------------------------------------
            self.NTar_lv_L[loopIndex] = ifthenelse(self.D_L[loopIndex] <= self.NTar_lvD1_L[loopIndex], self.NTar_lvP1_L[loopIndex], ifthenelse(self.D_L[loopIndex] >= self.NTar_lvD2_L[loopIndex], self.NTar_lvP2_L[loopIndex],
            (self.NTar_lvP2_L[loopIndex] - self.NTar_lvP1_L[loopIndex]) / (self.NTar_lvD2_L[loopIndex] - self.NTar_lvD1_L[loopIndex]) * self.D_L[loopIndex] + (self.NTar_lvP1_L[loopIndex] - (self.NTar_lvP2_L[loopIndex] - self.NTar_lvP1_L[loopIndex]) / (self.NTar_lvD2_L[loopIndex] - self.NTar_lvD1_L[loopIndex]) * self.NTar_lvD1_L[loopIndex])))
            self.NTar_rt_L[loopIndex] = ifthenelse(self.D_L[loopIndex] <= self.NTar_rtD1_L[loopIndex], self.NTar_rtP1_L[loopIndex], ifthenelse(self.D_L[loopIndex] >= self.NTar_rtD2_L[loopIndex], self.NTar_rtP2_L[loopIndex],
            (self.NTar_rtP2_L[loopIndex] - self.NTar_rtP1_L[loopIndex]) / (self.NTar_rtD2_L[loopIndex] - self.NTar_rtD1_L[loopIndex]) * self.D_L[loopIndex] + (self.NTar_rtP1_L[loopIndex] - (self.NTar_rtP2_L[loopIndex] - self.NTar_rtP1_L[loopIndex]) / (self.NTar_rtD2_L[loopIndex] - self.NTar_rtD1_L[loopIndex]) * self.NTar_rtD1_L[loopIndex])))
            self.NTar_st_L[loopIndex] = ifthenelse(self.D_L[loopIndex] <= self.NTar_stD1_L[loopIndex], self.NTar_stP1_L[loopIndex], ifthenelse(self.D_L[loopIndex] >= self.NTar_stD2_L[loopIndex], self.NTar_stP2_L[loopIndex],
            (self.NTar_stP2_L[loopIndex] - self.NTar_stP1_L[loopIndex]) / (self.NTar_stD2_L[loopIndex] - self.NTar_stD1_L[loopIndex]) * self.D_L[loopIndex] + (self.NTar_stP1_L[loopIndex] - (self.NTar_stP2_L[loopIndex] - self.NTar_stP1_L[loopIndex]) / (self.NTar_stD2_L[loopIndex] - self.NTar_stD1_L[loopIndex]) * self.NTar_stD1_L[loopIndex])))
            self.NTar_so_L[loopIndex] = ifthenelse(self.D_L[loopIndex] <= self.NTar_soD1_L[loopIndex], self.NTar_soP1_L[loopIndex], ifthenelse(self.D_L[loopIndex] >= self.NTar_soD2_L[loopIndex], self.NTar_soP2_L[loopIndex],
            (self.NTar_soP2_L[loopIndex] - self.NTar_soP1_L[loopIndex]) / (self.NTar_soD2_L[loopIndex] - self.NTar_soD1_L[loopIndex]) * self.D_L[loopIndex] + (self.NTar_soP1_L[loopIndex] - (self.NTar_soP2_L[loopIndex] - self.NTar_soP1_L[loopIndex]) / (self.NTar_soD2_L[loopIndex] - self.NTar_soD1_L[loopIndex]) * self.NTar_soD1_L[loopIndex])))

            self.PTar_lv_L[loopIndex] = ifthenelse(self.D_L[loopIndex] <= self.PTar_lvD1_L[loopIndex], self.PTar_lvP1_L[loopIndex], ifthenelse(self.D_L[loopIndex] >= self.PTar_lvD2_L[loopIndex], self.PTar_lvP2_L[loopIndex],
            (self.PTar_lvP2_L[loopIndex] - self.PTar_lvP1_L[loopIndex]) / (self.PTar_lvD2_L[loopIndex] - self.PTar_lvD1_L[loopIndex]) * self.D_L[loopIndex] + (self.PTar_lvP1_L[loopIndex] - (self.PTar_lvP2_L[loopIndex] - self.PTar_lvP1_L[loopIndex]) / (self.PTar_lvD2_L[loopIndex] - self.PTar_lvD1_L[loopIndex]) * self.PTar_lvD1_L[loopIndex])))
            # self.report(self.PTar_lv_L[loopIndex], "ptarlv")
            self.PTar_rt_L[loopIndex] = ifthenelse(self.D_L[loopIndex] <= self.PTar_rtD1_L[loopIndex], self.PTar_rtP1_L[loopIndex], ifthenelse(self.D_L[loopIndex] >= self.PTar_rtD2_L[loopIndex], self.PTar_rtP2_L[loopIndex],
            (self.PTar_rtP2_L[loopIndex] - self.PTar_rtP1_L[loopIndex]) / (self.PTar_rtD2_L[loopIndex] - self.PTar_rtD1_L[loopIndex]) * self.D_L[loopIndex] + (self.PTar_rtP1_L[loopIndex] - (self.PTar_rtP2_L[loopIndex] - self.PTar_rtP1_L[loopIndex]) / (self.PTar_rtD2_L[loopIndex] - self.PTar_rtD1_L[loopIndex]) * self.PTar_rtD1_L[loopIndex])))
            self.PTar_st_L[loopIndex] = ifthenelse(self.D_L[loopIndex] <= self.PTar_stD1_L[loopIndex], self.PTar_stP1_L[loopIndex], ifthenelse(self.D_L[loopIndex] >= self.PTar_stD2_L[loopIndex], self.PTar_stP2_L[loopIndex],
            (self.PTar_stP2_L[loopIndex] - self.PTar_stP1_L[loopIndex]) / (self.PTar_stD2_L[loopIndex] - self.PTar_stD1_L[loopIndex]) * self.D_L[loopIndex] + (self.PTar_stP1_L[loopIndex] - (self.PTar_stP2_L[loopIndex] - self.PTar_stP1_L[loopIndex]) / (self.PTar_stD2_L[loopIndex] - self.PTar_stD1_L[loopIndex]) * self.PTar_stD1_L[loopIndex])))
            self.PTar_so_L[loopIndex] = ifthenelse(self.D_L[loopIndex] <= self.PTar_soD1_L[loopIndex], self.PTar_soP1_L[loopIndex], ifthenelse(self.D_L[loopIndex] >= self.PTar_soD2_L[loopIndex], self.PTar_soP2_L[loopIndex],
            (self.PTar_soP2_L[loopIndex] - self.PTar_soP1_L[loopIndex]) / (self.PTar_soD2_L[loopIndex] - self.PTar_soD1_L[loopIndex]) * self.D_L[loopIndex] + (self.PTar_soP1_L[loopIndex] - (self.PTar_soP2_L[loopIndex] - self.PTar_soP1_L[loopIndex]) / (self.PTar_soD2_L[loopIndex] - self.PTar_soD1_L[loopIndex]) * self.PTar_soD1_L[loopIndex])))

            self.KTar_lv_L[loopIndex] = ifthenelse(self.D_L[loopIndex] <= self.KTar_lvD1_L[loopIndex], self.KTar_lvP1_L[loopIndex], ifthenelse(self.D_L[loopIndex] >= self.KTar_lvD2_L[loopIndex], self.KTar_lvP2_L[loopIndex],
            (self.KTar_lvP2_L[loopIndex] - self.KTar_lvP1_L[loopIndex]) / (self.KTar_lvD2_L[loopIndex] - self.KTar_lvD1_L[loopIndex]) * self.D_L[loopIndex] + (self.KTar_lvP1_L[loopIndex] - (self.KTar_lvP2_L[loopIndex] - self.KTar_lvP1_L[loopIndex]) / (self.KTar_lvD2_L[loopIndex] - self.KTar_lvD1_L[loopIndex]) * self.KTar_lvD1_L[loopIndex])))
            self.KTar_rt_L[loopIndex] = ifthenelse(self.D_L[loopIndex] <= self.KTar_rtD1_L[loopIndex], self.KTar_rtP1_L[loopIndex], ifthenelse(self.D_L[loopIndex] >= self.KTar_rtD2_L[loopIndex], self.KTar_rtP2_L[loopIndex],
            (self.KTar_rtP2_L[loopIndex] - self.KTar_rtP1_L[loopIndex]) / (self.KTar_rtD2_L[loopIndex] - self.KTar_rtD1_L[loopIndex]) * self.D_L[loopIndex] + (self.KTar_rtP1_L[loopIndex] - (self.KTar_rtP2_L[loopIndex] - self.KTar_rtP1_L[loopIndex]) / (self.KTar_rtD2_L[loopIndex] - self.KTar_rtD1_L[loopIndex]) * self.KTar_rtD1_L[loopIndex])))
            self.KTar_st_L[loopIndex] = ifthenelse(self.D_L[loopIndex] <= self.KTar_stD1_L[loopIndex], self.KTar_stP1_L[loopIndex], ifthenelse(self.D_L[loopIndex] >= self.KTar_stD2_L[loopIndex], self.KTar_stP2_L[loopIndex],
            (self.KTar_stP2_L[loopIndex] - self.KTar_stP1_L[loopIndex]) / (self.KTar_stD2_L[loopIndex] - self.KTar_stD1_L[loopIndex]) * self.D_L[loopIndex] + (self.KTar_stP1_L[loopIndex] - (self.KTar_stP2_L[loopIndex] - self.KTar_stP1_L[loopIndex]) / (self.KTar_stD2_L[loopIndex] - self.KTar_stD1_L[loopIndex]) * self.KTar_stD1_L[loopIndex])))
            self.KTar_so_L[loopIndex] = ifthenelse(self.D_L[loopIndex] <= self.KTar_soD1_L[loopIndex], self.KTar_soP1_L[loopIndex], ifthenelse(self.D_L[loopIndex] >= self.KTar_soD2_L[loopIndex], self.KTar_soP2_L[loopIndex],
            (self.KTar_soP2_L[loopIndex] - self.KTar_soP1_L[loopIndex]) / (self.KTar_soD2_L[loopIndex] - self.KTar_soD1_L[loopIndex]) * self.D_L[loopIndex] + (self.KTar_soP1_L[loopIndex] - (self.KTar_soP2_L[loopIndex] - self.KTar_soP1_L[loopIndex]) / (self.KTar_soD2_L[loopIndex] - self.KTar_soD1_L[loopIndex]) * self.KTar_soD1_L[loopIndex])))

            # ---------------------------------------------------------------------
            # ------ Plant growth as constrained by nutrients  --------------------
            # ---------------------------------------------------------------------
            # Updating demand after considering dWDlv, dWDrt etc is not needed, because demand takes only place at formation of new biomass, not at dying off of old biomass.
            self.N_DemandPrev_L[loopIndex] = self.N_Demand_L[loopIndex]
            self.N_Demand_L[loopIndex] = ifthenelse(self.VegPer_L[loopIndex] == 0, 0,
            max(0, self.NTar_lv_L[loopIndex] * self.dWlvPot_L[loopIndex] + self.NTar_st_L[loopIndex] * self.dWstPot_L[loopIndex] + self.NTar_so_L[loopIndex] * self.dWsoPot_L[loopIndex] + self.NTar_rt_L[loopIndex] * self.dWrtFinePot_L[loopIndex]))  # [Mg/ha/d]      #GC fine & coarse root additions

            self.P_DemandPrev_L[loopIndex] = self.P_Demand_L[loopIndex]
            self.P_Demand_L[loopIndex] = ifthenelse(self.VegPer_L[loopIndex] == 0, 0,
            max(0, self.PTar_lv_L[loopIndex] * self.dWlvPot_L[loopIndex] + self.PTar_st_L[loopIndex] * self.dWstPot_L[loopIndex] + self.PTar_so_L[loopIndex] * self.dWsoPot_L[loopIndex] + self.PTar_rt_L[loopIndex] * self.dWrtFinePot_L[loopIndex]))  # [Mg/ha/d]       #GC
            # self.report(self.P_Demand_L[loopIndex], "Pdemand")

            self.K_DemandPrev_L[loopIndex] = self.K_Demand_L[loopIndex]
            self.K_Demand_L[loopIndex] = ifthenelse(self.VegPer_L[loopIndex] == 0, 0,
            max(0, self.KTar_lv_L[loopIndex] * self.dWlvPot_L[loopIndex] + self.KTar_st_L[loopIndex] * self.dWstPot_L[loopIndex] + self.KTar_so_L[loopIndex] * self.dWsoPot_L[loopIndex] + self.KTar_rt_L[loopIndex] * self.dWrtFinePot_L[loopIndex]))  # [Mg/ha/d]      #GC
            # self.report(self.K_Demand_L[loopIndex], "Kdemand")

            # PlantPlant is used here as a constraint instead of VegPer to avoid peaks at planting day (due to position of code lines?)
            # Previous version had canopyCover as a reduction factor, but now access to nutrientss is calculated based on root system volume
            self.N_constraint_L[loopIndex] = ifthenelse(self.N_Limit_L[loopIndex] > 0, self.N_Limit_L[loopIndex],  # [ ] 1    =  no stress; 0 can mean full stress or not planted
            ifthenelse(pcrand(self.PlantAge_L[loopIndex] > 2, self.N_DemandPrev_L[loopIndex] > 0), max(0, min(1., self.N_PlantAvStocks_L[loopIndex] / self.N_DemandPrev_L[loopIndex])), 1))
            # self.report(self.N_constraint_L[SC], "nCnst" + loop_index_string(loopIndex))
            # Orig
            # ifthenelse(pcrand(self.PlantPlant_L[loopIndex] != 1, self.N_DemandPrev_L[loopIndex] > 0), max(0, min(1., self.N_PlantAvStocks_L[loopIndex] / self.N_DemandPrev_L[loopIndex])), 1))

#             # Orig: self.N_constraint_L[loopIndex] = ifthenelse(self.N_Limit_L[loopIndex] > 0, self.N_Limit_L[loopIndex],    # [ ] 1     =    no stress; 0 can mean full stress or not planted
#             # ifthenelse(pcrand(self.PlantPlant_L[loopIndex] != 1, self.N_Demand_L[loopIndex] > 0), max(0, min(1., self.N_PlantAvStocks_L[loopIndex] / self.N_Demand_L[loopIndex])), 1))

            self.P_constraint_L[loopIndex] = ifthenelse(self.P_Limit_L[loopIndex] > 0, self.P_Limit_L[loopIndex],  # [ ] 1    =  no stress; 0 can mean full stress or not planted
            ifthenelse(pcrand(self.PlantAge_L[loopIndex] > 2, self.P_DemandPrev_L[loopIndex] > 0), max(0, min(1, self.P_PlantAvStocks_L[loopIndex] / self.P_DemandPrev_L[loopIndex])), 1))
            # self.report(self.P_constraint_L[SC], "pCnst" + loop_index_string(loopIndex))

            self.K_constraint_L[loopIndex] = ifthenelse(self.K_Limit_L[loopIndex] > 0, self.K_Limit_L[loopIndex],  # [ ] 1    =  no stress; 0 can mean full stress or not planted
            ifthenelse(pcrand(self.PlantAge_L[loopIndex] > 2, self.K_DemandPrev_L[loopIndex] > 0), max(0, min(1, self.K_PlantAvStocks_L[loopIndex] / self.K_DemandPrev_L[loopIndex])), 1))
            # self.report(self.K_constraint_L[SC], "kCnst + loop_index_string(loopIndex)")

            self.NPK_MinConst_L[loopIndex] = min(self.N_constraint_L[loopIndex], self.P_constraint_L[loopIndex], self.K_constraint_L[loopIndex])
            self.NPK_Const_L[loopIndex] = max(0, min(1, self.NPK_MinConst_L[loopIndex]))
            # self.report(self.NPK_Const_L[loopIndex], "NPKCons")
            self.dWact_L[loopIndex] = self.dWpot_L[loopIndex] * ifthenelse(self.NPK_Const_L[loopIndex] >= 0.2, self.NPK_Const_L[loopIndex], 0)
        #     self.report(self.dWact_L[loopIndex], "dwact" + loop_index_string(loopIndex))

            # Update von vorher, soll bleiben
            self.dWrt_L[loopIndex] = self.dWact_L[loopIndex] * self.RootRatio_L[loopIndex]  # [MgDM/d/ha]
            self.dWlv_L[loopIndex] = self.dWact_L[loopIndex] * self.ShootRatio_L[loopIndex] * self.LeafRatio_L[loopIndex]  # [MgDM/d/ha]
            self.dWst_L[loopIndex] = self.dWact_L[loopIndex] * self.ShootRatio_L[loopIndex] * self.StemRatio_L[loopIndex]  # [MgDM/d/ha]
            self.dWso_L[loopIndex] = self.dWact_L[loopIndex] * self.ShootRatio_L[loopIndex] * self.HarvAllRatio_L[loopIndex]  # [MgDM/d/ha]

            #===============================================================================
            #              # GC version self.dWactAssim_L[loopIndex] = ((self.dWpotAssim_L[loopIndex] - self.MaintRespiration_L[loopIndex]) * ifthenelse(self.NPK_Const_L[loopIndex] >= 0.2, self.NPK_Const_L[loopIndex], 0)) + self.MaintRespiration_L[loopIndex]
            #              self.dWrt_L[loopIndex] = max(0, self.dWactAssim_L[loopIndex] * self.RootRatio_L[loopIndex] - self.MaintRespirationRoot_L[loopIndex])
            #              self.dWShootAssim_L[loopIndex] = max(0, self.dWactAssim_L[loopIndex] * (1 - self.RootRatio_L[loopIndex]))
            #              self.dWlv_L[loopIndex] = max(0, max(self.dWShootAssim_L[loopIndex] * self.LeafRatio_L[loopIndex] - self.MaintRespirationLeaves_L[loopIndex], (self.dWShootAssim_L[loopIndex] - self.MaintRespirationShoot_L[loopIndex]) * self.LeafRatio_L[loopIndex]))  # [MgDM/d/ha] giving preference to leave over stem
            #              self.dWso_L[loopIndex] = max(0, self.dWShootAssim_L[loopIndex] * self.HarvAllRatio_L[loopIndex] - self.MaintRespirationStorage_L[loopIndex]) # [MgDM/d/ha]
            #              self.dWst_L[loopIndex] = max(0, self.dWShootAssim_L[loopIndex] - self.MaintRespirationShoot_L[loopIndex] - self.dWlv_L[loopIndex] - self.dWso_L[loopIndex])  # [MgDM/d/ha]
            #===============================================================================

            self.DBH_L[loopIndex] = ifthenelse(pcror(self.Wst_L[loopIndex] <= 0, self.Wst_L[loopIndex] <= 0), 0,
#             max(0.3, exp(ln(self.Wst_L[loopIndex] * 1000 / self.PlantDensity_L[loopIndex] / self.aStemAllometry_L[loopIndex]) / self.bStemAllometry_L[loopIndex])))  # Tree diameter breast height [cm],  a + b constants allometrice equation,     W    -  stem biomass,  1000    -  conversion from Mg to kg     Wstem = a * exp(b * self.DBH_L[loopIndex]}exp(b))
            max(min(0.3, self.DBH_L[loopIndex]), # DBH cannot shrink
            exp(ln(self.Wst_L[loopIndex] * 1000 / self.PlantDensity_L[loopIndex] / self.aStemAllometry_L[loopIndex]) / self.bStemAllometry_L[loopIndex])))     # Tree diameter breast height [cm],  a + b constants allometrice equation, W - stem biomass, 1000 - conversion from Mg to kg Wstem = a * exp(b * self.DBH_L[loopIndex]}exp(b))

            # -------------------------------------------------------------------------------------------------------
            # ------ Root system morphology and belowground competition in intercropped systems ---------------------
            # -------------------------------------------------------------------------------------------------------
            # ------ Distribution of roots among soil horizons
            # ------ Weighting factors for existing root weight per horizon -------------
            # Orig self.wrtWeightingTop_L[loopIndex] = ifthenelse(self.Wrt_L[loopIndex] == 0, 1, self.WrtPropTop_L[loopIndex] / ((self.WrtPropTop_L[loopIndex] + self.WrtPropSub_L[loopIndex]) / self.numberOfHorizons))    # []
            # self.wrtWeightingSub_L[loopIndex] = ifthenelse(self.Wrt_L[loopIndex] == 0, 1, self.WrtPropSub_L[loopIndex] / ((self.WrtPropTop_L[loopIndex] + self.WrtPropSub_L[loopIndex]) / self.numberOfHorizons))       # []

            # ------ Average over all weighting factors (water, N, P, K, Wrt previous timestep).  These should add up to 1 over the horizons
            # Step 1: Standardise resources between horizons (so that they add up to one) and then weigh resources by constraints for the plant.
            # Thus, the highest resource supply under strongest demand gets the highest score. Additionally existing roots count for the weighting.
            self.wrtWeightingTop_L[loopIndex] = ifthenelse(self.Wrt_L[loopIndex] == 0, 1 / self.numberOfHorizons, self.WrtTop_L[loopIndex] / (self.Wrt_L[loopIndex]))  # []
            self.wrtWeightingSub_L[loopIndex] = ifthenelse(self.Wrt_L[loopIndex] == 0, 1 / self.numberOfHorizons, self.WrtSub_L[loopIndex] / (self.Wrt_L[loopIndex]))  # []
            # self.report(self.wrtWeightingTop_L[loopIndex], "wrtWT" + loop_index_string(loopIndex))

            # Here, concentrations, not stocks, are used, as the root system cannot necessarily reach all parts of a horizon.
            # No nutrients in the soil --> factor does not count (no resources --> only existing roots count)
            # if N is not limiting, the weighting factor is the same for all horizons
            # This has nothing to dod with actual uptake or root growth. Growing conditions for roots are determined here.
            self.rootWeightNTop_L[loopIndex] = ifthenelse(pcror(self.N_mean_conc_Profile == 0, self.N_constraint_L[loopIndex] == 1), self.N_conc_av_Top / self.numberOfHorizons, self.N_conc_av_Top / self.N_mean_conc_Profile / self.numberOfHorizons * (1 - self.N_constraint_L[loopIndex]))  # []
            self.rootWeightNSub_L[loopIndex] = ifthenelse(pcror(self.N_mean_conc_Profile == 0, self.N_constraint_L[loopIndex] == 1), self.N_conc_av_Sub / self.numberOfHorizons, self.N_conc_av_Sub / self.N_mean_conc_Profile / self.numberOfHorizons * (1 - self.N_constraint_L[loopIndex]))  # []
            # self.report(self.rootWeightNSub_L[loopIndex], "rWNS" + loop_index_string(loopIndex))

            self.rootWeightPTop_L[loopIndex] = ifthenelse(pcror(self.P_mean_conc_Profile == 0, self.P_constraint_L[loopIndex] == 1), self.P_conc_av_Top / self.numberOfHorizons, self.P_conc_av_Top / self.P_mean_conc_Profile / self.numberOfHorizons * (1 - self.P_constraint_L[loopIndex]))  # []
            self.rootWeightPSub_L[loopIndex] = ifthenelse(pcror(self.P_mean_conc_Profile == 0, self.P_constraint_L[loopIndex] == 1), self.P_conc_av_Sub / self.numberOfHorizons, self.P_conc_av_Sub / self.P_mean_conc_Profile / self.numberOfHorizons * (1 - self.P_constraint_L[loopIndex]))  # []
            self.rootWeightKTop_L[loopIndex] = ifthenelse(pcror(self.K_mean_conc_Profile == 0, self.K_constraint_L[loopIndex] == 1), self.K_conc_av_Top / self.numberOfHorizons, self.K_conc_av_Top / self.K_mean_conc_Profile / self.numberOfHorizons * (1 - self.K_constraint_L[loopIndex]))  # []
            self.rootWeightKSub_L[loopIndex] = ifthenelse(pcror(self.K_mean_conc_Profile == 0, self.K_constraint_L[loopIndex] == 1), self.K_conc_av_Sub / self.numberOfHorizons, self.K_conc_av_Sub / self.K_mean_conc_Profile / self.numberOfHorizons * (1 - self.K_constraint_L[loopIndex]))  # []
            # self.soilBDRankTop: Hier muss BD erst normalisiert werden, dh niedrigste vorkommende = 1

            # Top and subsoil should also add up to 1 - tested and found OK
            # self.report(self.PsiMean_Profile, "psimean")
            # Peaks on day 1 are soil and LU-specific
            self.rootWeightWaterTop_L[loopIndex] = ifthenelse(pcror(self.PsiMean_Profile == 0, self.WaterStress_L[loopIndex] == 1), self.PsiTop / self.numberOfHorizons, self.PsiTop / self.PsiMean_Profile * (1 - self.WaterStress_L[loopIndex]))  # []; Psi is negative, thus weighting factor top calculated from PsiSub and vice versa
            self.rootWeightWaterSub_L[loopIndex] = ifthenelse(pcror(self.PsiMean_Profile == 0, self.WaterStress_L[loopIndex] == 1), self.PsiSub / self.numberOfHorizons, self.PsiSub / self.PsiMean_Profile * (1 - self.WaterStress_L[loopIndex]))

            # Convert matric head scale 0 to -150,000 mm (PWP) to reduction factor 1 to 0. This is done using the non-linear empiric equation Reduction = MAX(0, 1 - 0.00000000001 * Psi ** 3)
            self.normRootWeightWaterTop_L[loopIndex] = max(0, 1 - 0.000000000001 * self.rootWeightWaterTop_L[loopIndex] ** 3)  # [] a dimensionless reduction factor
            # self.report(self.normRootWeightWaterTop_L[loopIndex], "nRWWT" + loop_index_string(loopIndex))

            self.normRootWeightWaterSub_L[loopIndex] = max(0, 1 - 0.000000000001 * self.rootWeightWaterSub_L[loopIndex] ** 3)  # []
            # self.report(self.normRootWeightWaterSub_L[loopIndex], "nRWWS" + loop_index_string(loopIndex))
            # Step 2: Average between weighting factors per horizon (resources plus existing root weight), horizons don't add up to 1!
            self.AverageWeightingTop_L[loopIndex] = ifthenelse(self.VegPer_L[loopIndex] == 0, 0, (self.rootWeightNTop_L[loopIndex] + self.rootWeightPTop_L[loopIndex] + self.rootWeightKTop_L[loopIndex] + self.normRootWeightWaterTop_L[loopIndex] + self.wrtWeightingTop_L[loopIndex]) / 5.)
            self.AverageWeightingSub_L[loopIndex] = ifthenelse(self.VegPer_L[loopIndex] == 0, 0, (self.rootWeightNSub_L[loopIndex] + self.rootWeightPSub_L[loopIndex] + self.rootWeightKSub_L[loopIndex] + self.normRootWeightWaterSub_L[loopIndex] + self.wrtWeightingSub_L[loopIndex]) / 5.)
            # Update to avoid zero growth in case of no existing roots and no stress
            # self.AverageWeightingTop_L[loopIndex] = ifthenelse(pcrand(self.AverageWeightingTop_L[loopIndex] == 0, self.AverageWeightingSub_L[loopIndex] == 0), 1, self.AverageWeightingTop_L[loopIndex])
            # Normalise averages over horizons - so that they add up to one
            self.normAverageWeightingTop_L[loopIndex] = ifthenelse(self.AverageWeightingSub_L[loopIndex] == 0, 1, self.AverageWeightingTop_L[loopIndex] / (self.AverageWeightingTop_L[loopIndex] + self.AverageWeightingSub_L[loopIndex]))
            #      self.report(self.normAverageWeightingTop_L[loopIndex], "navwt" + loop_index_string(loopIndex))

            self.normAverageWeightingSub_L[loopIndex] = ifthenelse(self.AverageWeightingSub_L[loopIndex] == 0, 0, self.AverageWeightingSub_L[loopIndex] / (self.AverageWeightingTop_L[loopIndex] + self.AverageWeightingSub_L[loopIndex]))
            #  self.report(self.normAverageWeightingSub_L[loopIndex], "navws" + loop_index_string(loopIndex))

            # Step 3: Multiply this final horizon-wise value with dWrt
            self.dWrtTop_L[loopIndex] = ifthenelse(self.rootSysDepthTop_L[loopIndex] < self.TopSDepth, self.dWrt_L[loopIndex], self.dWrt_L[loopIndex] * self.normAverageWeightingTop_L[loopIndex])
            # self.report(self.dWrtTop_L[loopIndex], "dwrtT" + loop_index_string(loopIndex))

            self.dWrtSub_L[loopIndex] = ifthenelse(self.rootSysDepthTop_L[loopIndex] < self.TopSDepth, 0, self.dWrt_L[loopIndex] * self.normAverageWeightingSub_L[loopIndex])
            #  self.report(self.dWrtSub_L[loopIndex], "dwrtS" + loop_index_string(loopIndex))

            # Control:
            # self.Test1_L[loopIndex] = self.dWrt_L[loopIndex] - self.dWrtTop_L[loopIndex] - self.dWrtSub_L[loopIndex]
            # self.dWrtTop_L[loopIndex] = max(0, self.dWrt_L[loopIndex] - self.dWrtSub_L[loopIndex])
            # ------ Root death due to age - only fine roots die  -----------------------------------------------
            self.dWDrtTop_L[loopIndex] = ifthenelse(self.WrtFineTop_L[loopIndex] == 0, 0,
            ifthenelse(pcror(self.PlantAge_L[loopIndex] > self.FineRootTurnoverTime_L[loopIndex], self.PresVeg_L[loopIndex] == 1),
            ifthenelse(self.Annual_L[loopIndex] != 0, self.WrtFineTop_L[loopIndex] / self.FineRootTurnoverTime_L[loopIndex], 1 / self.FineRootTurnoverTime_L[loopIndex] * self.WrtFineTop_L[loopIndex] * (1 - exp(-3. / self.WrtFineTop_L[loopIndex]))), 0))  # [MgDM/d/ha]
            # self.report(self.dWDrtTop_L[loopIndex], "dwDRT" + loop_index_string(loopIndex))

            self.dWDrtSub_L[loopIndex] = ifthenelse(self.WrtFineSub_L[loopIndex] == 0, 0,
            ifthenelse(pcror(self.PlantAge_L[loopIndex] > self.FineRootTurnoverTime_L[loopIndex], self.PresVeg_L[loopIndex] == 1),
            ifthenelse(self.Annual_L[loopIndex] != 0, self.WrtFineSub_L[loopIndex] / self.FineRootTurnoverTime_L[loopIndex], 1 / self.FineRootTurnoverTime_L[loopIndex] * self.WrtFineSub_L[loopIndex] * (1 - exp(-3. / self.WrtFineSub_L[loopIndex]))), 0))  # [MgDM/d/ha]
            # self.dWDrt_L[loopIndex] = if(self.Annual_L[loopIndex] != 0, if(self.D_L[loopIndex] > 0.5, 0.008 * self.Wrt_L[loopIndex], 0), if(self.D_L[loopIndex] > 0.5, 0.03 * self.dWrt_L[loopIndex], 0))             # [MgDM/d/ha]
            self.dWnrtTop_L[loopIndex] = (self.dWrtTop_L[loopIndex] - self.dWDrtTop_L[loopIndex])  # [MgDM/d/ha]
            #  self.report(self.dWnrtTop_L[loopIndex], "dwNRT + loop_index_string(loopIndex)")

            self.dWnrtSub_L[loopIndex] = (self.dWrtSub_L[loopIndex] - self.dWDrtSub_L[loopIndex])  # [MgDM/d/ha]
            #  self.report(self.dWnrtSub_L[loopIndex], "dwNRS" + loop_index_string(loopIndex))

            # Conversion of fine roots into coarse roots. 0.0027 = 1 / 365, i.e. all fine roots at the beginning of a year will become coarse roots
            self.wrt_fine_to_coarse_top_L[loopIndex] = ifthenelse(self.PlantAge_L[loopIndex] > 365, self.wrt_fine_to_coarse_L[loopIndex] * self.WrtFineTop_L[loopIndex], 0)  # [Mg/d/ha]
            self.wrt_fine_to_coarse_sub_L[loopIndex] = ifthenelse(self.PlantAge_L[loopIndex] > 365, self.wrt_fine_to_coarse_L[loopIndex] * self.WrtFineSub_L[loopIndex], 0)  # [Mg/d/ha]

            # ------- Convert root biomass to fine and coarse roots and calculate fine root length
            self.WrtFineTop_L[loopIndex] = ifthenelse(self.VegPer_L[loopIndex] == 0, 0,\
            max(0, self.WrtFineTop_L[loopIndex] - self.wrt_fine_to_coarse_top_L[loopIndex]))  # [Mg/d/ha]
            # self.report(self.WrtFineTop_L[loopIndex], "wRFT" + loop_index_string(loopIndex))
 
            self.WrtFineSub_L[loopIndex] = ifthenelse(self.VegPer_L[loopIndex] == 0, 0,\
            max(0, self.WrtFineSub_L[loopIndex] - self.wrt_fine_to_coarse_sub_L[loopIndex]))  # [Mg/d/ha]
            # self.report(self.WrtFineSub_L[loopIndex], "wRFS" + loop_index_string(loopIndex))

            self.WrtFine_L[loopIndex] = self.WrtFineTop_L[loopIndex] + self.WrtFineSub_L[loopIndex]  # [Mg/d/ha]

            self.WrtCoarseTop_L[loopIndex] = ifthenelse(self.VegPer_L[loopIndex] == 0, 0,\
            self.WrtCoarseTop_L[loopIndex] + self.wrt_fine_to_coarse_top_L[loopIndex])  # [Mg/d/ha]
            # self.report(self.WrtCoarseTop_L[loopIndex], "wRCT" + loop_index_string(loopIndex))

            self.WrtCoarseSub_L[loopIndex] = ifthenelse(self.VegPer_L[loopIndex] == 0, 0,\
            self.WrtCoarseSub_L[loopIndex] + self.wrt_fine_to_coarse_sub_L[loopIndex])  # [Mg/d/ha]

            self.WrtCoarse_L[loopIndex] = self.WrtCoarseTop_L[loopIndex] + self.WrtCoarseSub_L[loopIndex]  # [Mg/d/ha]

            self.WrtTop_L[loopIndex] = self.WrtCoarseTop_L[loopIndex] + self.WrtFineTop_L[loopIndex]  # [Mg/ha]
            # self.report(self.WrtTop_L[SC], "wRT" + loop_index_string(loopIndex))
            self.WrtSub_L[loopIndex] = self.WrtCoarseSub_L[loopIndex] + self.WrtFineSub_L[loopIndex]  # [Mg/ha]
            #  self.report(self.WrtSub_L[SC], "wRS" + loop_index_string(loopIndex))

            self.Wrt_L[loopIndex] = self.WrtTop_L[loopIndex] + self.WrtSub_L[loopIndex]

            self.fineRootLengthTop_L[loopIndex] = max(self.fineRootLengthTop_ini_L[loopIndex], self.WrtFineTop_L[loopIndex] / self.rootMassDensityFine_L[loopIndex] / (self.PI * self.fineRootRad_L[loopIndex] ** 2) * 1000000)  # [Mg/ha]/[Mg/m^3]/[mm^2]*1000000 = [m/ha]
                # self.report(self.fineRootLengthTop_L[SC], "fRLDT" + loop_index_string(loopIndex))
            self.fineRootLengthSub_L[loopIndex] = self.WrtFineSub_L[loopIndex] / self.rootMassDensityFine_L[loopIndex] / (self.PI * self.fineRootRad_L[loopIndex] ** 2) * 1000000  # [Mg/ha]/[Mg/m^3]/[mm^2]*1000000 = [m/ha]
            #      self.report(self.fineRootLengthSub_L[SC], "fRLDS" + loop_index_string(loopIndex))

            # ------ Root system biomass as driven by genetic factors --------------------------------------------
            # This part refers to the shape of the entire root system unaffected by soil properties. The overall root system is modelled as a series of cylinders with a given fixed radius / depth ratio.
            # This part is at individual plant level, thus Wrt needs to be divided by planting density.
            # ------- Root system morphology per horizon --------------------------------------------------------
            self.rootSysVol_L[loopIndex] = self.WrtFine_L[loopIndex] / self.PlantDensity_L[loopIndex] * self.rootSysBiomass2Vol_L[loopIndex]  # [Mg / ha] / [plants / ha] * [m^3 / Mg] = [m^3 / plant]
                # self.report(self.rootSysVol_L[SC], "rSV" + loop_index_string(loopIndex))

            self.rootSysVolTop_L[loopIndex] = ifthenelse(self.WrtFineTop_L[loopIndex] + self.WrtFineSub_L[loopIndex] == 0, 0,
            min(self.TopSDepth * 100 / self.PlantDensity_L[loopIndex],
            self.rootSysVol_L[loopIndex] * self.WrtFineTop_L[loopIndex] / (self.WrtFineTop_L[loopIndex] + self.WrtFineSub_L[loopIndex])))  # [m^3 / plant]
            # self.report(self.rootSysVolTop_L[SC], "rSVT" + loop_index_string(loopIndex))

            self.rootSysVolTopHa_L[loopIndex] = min(0.7 * self.TopSDepth * 100, self.rootSysVolTop_L[loopIndex] * self.PlantDensity_L[loopIndex])

            self.rootSysVolSub_L[loopIndex] = ifthenelse(pcror(self.rootSysVolTop_L[loopIndex] == 0, self.rootSysDepthTop_L[loopIndex] < self.TopSDepth), 0,
            min(self.SubSDepth * 100 / self.PlantDensity_L[loopIndex], max(0, self.rootSysVol_L[loopIndex] - self.rootSysVolTop_L[loopIndex])))  # [m^3 / plant]
            #  self.report(self.rootSysVolSub_L[SC], "rSVS" + loop_index_string(loopIndex))

            self.rootSysVolSubHa_L[loopIndex] = min(0.7 * self.SubSDepth * 100, self.rootSysVolSub_L[loopIndex] * self.PlantDensity_L[loopIndex])

            # ------ Root system depth    ---------------------------------
            # As long as rootSysDepthTop < TopSDepth, extension is determined by volume and shape, after that it is limited to TopSDepth.
            # Once theoretical depth by vol and shape exceeds TopSDepth, the overshoot will be allocated to rootSysDepthSub and rootSysDepthTop limited to TopSDepth.
            # Once this has happened, root growth in the subsoil will be induced (if subsoil conditions favour it) and rootSysVolSub will be > 0 in the next timestep
            # Top soil root     depth is limited to initial topsoil depth as otherwise it will increase disproportionally in sedimentation areas.
            self.rootSysDepthTopPrel_L[loopIndex] = ifthenelse(self.TopSDepth == 0, 0,
            min(self.TopSDepth_ini, ifthenelse(pcrand(self.rootSysVolSub_L[loopIndex] == 0, self.rootSysDepthTop_L[loopIndex] <= self.TopSDepth),
            (self.rootSysVolTop_L[loopIndex] / (self.PI * self.rootSysShape_L[loopIndex])) ** (1 / 3.) * 100, self.TopSDepth)))

            self.rootSysDepthTop_L[loopIndex] = max(0, min(self.rootSysDepthTopPrel_L[loopIndex], self.TopSDepth))
            # self.report(self.rootSysDepthTop_L[loopIndex], "rSDT"  + loop_index_string(loopIndex))

            # Although rootSysVolSub == 0, rooting depth can expand into the subsoil, if rootSysVolTop was sufficient. This is needed to initialise root growth in the subsoil.
            # Once roots grow in the subsoil (rootSysVolSub > =0), their depth will be determined by volume and shape until they reach the horizon boundary.
            self.rootSysDepthSub_L[loopIndex] = ifthenelse(self.rootSysVolSub_L[loopIndex] == 0,
            max(0, self.rootSysDepthTopPrel_L[loopIndex] - self.TopSDepth),
            min(self.SubSDepth, (self.rootSysVolSub_L[loopIndex] / (self.PI * self.rootSysShape_L[loopIndex])) ** (1 / 3.) * 100))

            self.rootSysDepth_L[loopIndex] = self.rootSysDepthTop_L[loopIndex] + self.rootSysDepthSub_L[loopIndex]  # [cm]
            # self.report(self.rootSysDepth_L[loopIndex], "rSD"  + loop_index_string(loopIndex))

            # ------ Root system radius ---------------------------------
            # Hier wurde eine Sicherung eingebaut, die Radius für Vol == 0 Null setzt, Minimalradius ist initial canopy radius - testen!
# SOllte vereinfacht werden!
            self.rootSysRadTop_L[loopIndex] = ifthenelse(pcror(self.rootSysVol_L[loopIndex] == 0, self.VegPer_L[loopIndex] == 0), 0,
            ifthenelse(self.TopSDepth == 0, 0, max(self.CrownRadiusini_L[loopIndex], min(self.rootSysRadMax_L[loopIndex],
            ifthenelse(self.rootSysDepthTop_L[loopIndex] < self.TopSDepth, self.rootSysShape_L[loopIndex] * self.rootSysDepthTop_L[loopIndex],
            sqrt(self.rootSysVolTop_L[loopIndex] * 1000000 / (self.PI * self.rootSysDepthTop_L[loopIndex])))))))  # sqrt([m^3/plant] * 1000000 / [cm]) = sqrt([cm^2]) = [cm]
            # self.report(self.rootSysRadTop_L[SC], "rSRdT"  + loop_index_string(loopIndex))

            self.rootSysRadSub_L[loopIndex] = ifthenelse(pcror(self.rootSysVolSub_L[loopIndex] == 0, self.VegPer_L[loopIndex] == 0), 0, \
            max(self.CrownRadiusini_L[loopIndex], min(self.rootSysRadMax_L[loopIndex],
            ifthenelse(self.rootSysDepthSub_L[loopIndex] < self.SubSDepth, self.rootSysShape_L[loopIndex] * self.rootSysDepthSub_L[loopIndex],
            sqrt(self.rootSysVolSub_L[loopIndex] * 1000000 / (self.PI * self.rootSysDepthSub_L[loopIndex]))))))  # sqrt([m^3/plant] * 1000000 / [cm]) = sqrt([cm^2]) = [cm]
            # self.report(self.rootSysRadSub_L[SC], "rSRadS"  + loop_index_string(loopIndex))

# self.rootTortuosity sollte eine pflanzenartspezifische (?) Funktion von bulk density und Steingehalt sein
            # Coarse root volume is not calculated as root system volume but as pure root volume
            self.rootCoarseVolTop_L[loopIndex] = self.WrtCoarseTop_L[loopIndex] / self.rootMassDensityCoarse_L[loopIndex] / self.PlantDensity_L[loopIndex]  # [Mg / ha] / [Mg / m^3] / [plants / ha] = [m^3 / plant]
            self.rootCoarseVolSub_L[loopIndex] = self.WrtCoarseSub_L[loopIndex] / self.rootMassDensityCoarse_L[loopIndex] / self.PlantDensity_L[loopIndex]  # [Mg / ha] / [Mg / m^3] / [plants / ha] = [m^3 / plant]

            # Original: self.rootCoarseVolTop_L[loopIndex] = ifthenelse(self.WrtTop_L[loopIndex] == 0, 0, self.WrtCoarseTop_L[loopIndex] / self.WrtTop_L[loopIndex] * self.rootSysVolTop_L[loopIndex])     # [Mg/ha] / [Mg/ha] * [m^3 / plant] = [m^3 / plant]
            # Original: self.rootCoarseVolSub_L[loopIndex] = ifthenelse(self.WrtSub_L[loopIndex] == 0, 0, self.WrtCoarseSub_L[loopIndex] / self.WrtSub_L[loopIndex] * self.rootSysVolSub_L[loopIndex])     # [Mg/ha] / [Mg/ha] * [m^3 / plant] = [m^3 / plant]
            # Orig: self.fineRootVolAvTop_L[loopIndex] = max(0, self.rootSysVolTop_L[loopIndex] - (self.WrtCoarseTop_L[loopIndex] / self.rootMassDensityCoarse_L[loopIndex]) / self.PlantDensity_L[loopIndex])     # [Mg/ha] / [Mg/m^3] / [plants/ha] = [m^3 / plant]
            # Maximum soil volume available for fine roots (root system volume minus coarse root volume) - this refers to the root system including spaces, not just pure fine roots (as for coarse roots)
            self.fineRootVolAvTop_L[loopIndex] = max(0, self.rootSysVolTop_L[loopIndex] - self.rootCoarseVolTop_L[loopIndex])  # [Mg/ha] / [Mg/m^3] / [plants/ha] = [m^3 / plant]
            #===================================================================
            #  self.report(self.fineRootVolAvTop_L[SC], "fRVAT"  + loop_index_string(loopIndex))

            self.fineRootVolAvSub_L[loopIndex] = max(0, self.rootSysVolSub_L[loopIndex] - self.rootCoarseVolSub_L[loopIndex])  # [Mg/ha] / [Mg/m^3] / [plants/ha] = [m^3 / plant]
            #  self.report(self.fineRootVolAvSub_L[SC], "fiRVAS"  + loop_index_string(loopIndex))

            self.rhizosphereCrosssect_L[loopIndex] = ifthenelse(self.VegPer_L[loopIndex] == 0, 0, (self.PI * (self.fineRootRad_L[loopIndex] + self.rhizosphereRad_L[loopIndex]) ** 2 - self.PI * self.fineRootRad_L[loopIndex] ** 2))  # ([mm] + [mm])^2 - [mm^2]  = [mm^2]
            # Sollte nicht > RLD * rhizosphereCrosssect_L sein, dh dies muss vor die Klammer.
            # Orig: self.rhizosphereVolTop_L[loopIndex] = min(self.fineRootLengthTop_L[loopIndex] * self.rhizosphereCrosssect_L[loopIndex] * 1000000 / self.PlantDensity_L[loopIndex],
            # Orig: self.fineRootVolAvTop_L[loopIndex]) * (1 - exp(- self.fineRootLengthTop_L[loopIndex] * self.rhizosphereCrosssect_L[loopIndex] * self.rootBranchFact_L[loopIndex]))     # [m/ha] * [mm^2] / [plants/ha] or [m^3 / plant] = [m^3 / plant]
            # Now limited to volume determined by max root system radius and horizon depth and stone volume
            self.rhizosphereVolTop_L[loopIndex] = min(self.PI * self.rootSysRadMax_L[loopIndex] ** 2 * self.TopSDepth * (1 - self.StonesTop),
            self.fineRootLengthTop_L[loopIndex] * (self.rhizosphereCrosssect_L[loopIndex] / 10000.) / self.PlantDensity_L[loopIndex],
            self.fineRootVolAvTop_L[loopIndex]) * (1 - exp(-self.fineRootLengthTop_L[loopIndex] * self.rhizosphereCrosssect_L[loopIndex] * self.rootBranchFact_L[loopIndex]))  # [m/ha] * [mm^2] / [plants/ha] or [m^3 / plant] = [m^3 / plant]
                # self.report(self.rhizosphereVolTop_L[SC], "rhiVT"  + loop_index_string(loopIndex))
            if loopIndex == IC:
                self.VegPerBothSp = ifthenelse(pcrand(self.VegPer_L[SC] == 1, self.VegPer_L[IC] == 1), boolean(1), 0)
                # self.report(self.VegPerBothSp, "vegboth")
                # self.VegPerBothSp = ifthenelse(self.VegPer_L[SC] == 1, self.VegPer_L[IC] == 1), boolean(1), 0)
            self.rhizosphereVolSub_L[loopIndex] = min(self.PI * self.rootSysRadMax_L[loopIndex] ** 2 * self.SubSDepth * (1 - self.StonesSub),
            self.fineRootLengthSub_L[loopIndex] * self.rhizosphereCrosssect_L[loopIndex] / 10000. / self.PlantDensity_L[loopIndex],
            self.fineRootVolAvSub_L[loopIndex]) * (1 - exp(-self.fineRootLengthSub_L[loopIndex] * self.rhizosphereCrosssect_L[loopIndex] * self.rootBranchFact_L[loopIndex]))  # [m/ha] * [mm^2] / [plants/ha] or [m^3 / plant] = [m^3 / plant]

            # Check whether there is any overlap: self.rootSysRadSpA > intercropDist. In this case h is height of the overlap segment in top view (not tree height!)
            if loopIndex == SC:
                self.hOverlapTop = scalar(0)
                self.hOverlapSub = scalar(0)
            if loopIndex == IC:
                # Orig: self.hOverlapTop = ifthenelse(pcror(self.VegPerBothSp == 0, self.LC_IC_bool == 0), 0, max(0, max(self.rootSysRadTop_L[SC], self.rootSysRadTop_L[IC]) - self.interSpeciesDist * 100))    # [cm / per plant of SpA]
                self.hOverlapTop = ifthenelse(self.LC_IC_bool == 0, 0, ifthenelse(pcror(self.rootSysRadTop_L[SC] == 0, self.rootSysRadTop_L[IC] == 0), 0, max(0, max(self.rootSysRadTop_L[SC], self.rootSysRadTop_L[IC]) - self.interSpeciesDist * 100)))  # [cm / per plant of SpA]
                # self.report(self.hOverlapTop, "overlapT")
                self.hOverlapSub = ifthenelse(self.LC_IC_bool == 0, 0, ifthenelse(pcror(self.rootSysRadSub_L[SC] == 0, self.rootSysRadSub_L[IC] == 0), 0, max(0, max(self.rootSysRadSub_L[SC], self.rootSysRadSub_L[IC]) - self.interSpeciesDist * 100)))  # [cm]
                # self.report(self.hOverlapSub, "overlapS")

        # Overlap of root systems (OO calc sheet Competition3) - Block unindented, otherwise no IC formed. Block contains only one list element, so no loop is needed
        if self.IntercropModuleOn == 1:
            # If there is no overlap or root system radius is zero, this term becomes 1 and the segment area below becomes zero:
            self.OverlapExponentTop = ifthenelse(self.rootSysRadTop_L[SC] == 0, 0, min(1, max(0, 1 - self.hOverlapTop / self.rootSysRadTop_L[SC])))
            self.alphaOverlapTop = ifthenelse(pcror(self.LC_IC_bool == 0, self.rootSysRadTop_L[SC] == 0), 1, 2 * scalar(acos(self.OverlapExponentTop)))  # [radians]
            self.OverlapExponentSub = ifthenelse(self.rootSysRadSub_L[SC] == 0, 0, min(1, max(0, 1 - self.hOverlapSub / self.rootSysRadSub_L[SC])))
            self.alphaOverlapSub = ifthenelse(pcror(self.LC_IC_bool == 0, self.rootSysRadSub_L[SC] == 0), 1, 2 * scalar(acos(self.OverlapExponentSub)))  # [radians]
            # self.report(self.alphaOverlapSub, "alpOverS")
            self.segmentAreaSpATop = ifthenelse(pcror(self.LC_IC_bool == 0, self.rootSysRadTop_L[SC] == 0), 0, self.rootSysRadTop_L[SC] ** 2 / 2. * (self.alphaOverlapTop - sin(self.alphaOverlapTop)) / 10000.)  # [m^2/plant SpA]
            # self.report(self.segmentAreaSpATop, "segAreaT") # https://rechneronline.de/pi/kreissegment.php
            self.segmentAreaSpASub = ifthenelse(pcror(self.LC_IC_bool == 0, self.rootSysRadSub_L[SC] == 0), 0, self.rootSysRadSub_L[SC] ** 2 / 2. * (self.alphaOverlapSub - sin(self.alphaOverlapSub)) / 10000.)  # [m^2/plant SpA]
            # self.report(self.segmentAreaSpASub, "segAreaS")
            # Max area required for one plant of SpB (at its planting distance i.e. full growth)
            self.areaReqSpB = ifthenelse(self.LC_IC_bool == 0, 0, self.RowDistance_L[IC] * self.RowDistanceWithin_L[IC])  # [m^2 / plant]
            # Number of SpB (at given planting distance) that fit into one root system area of SpA (= 2 segments)
            self.SpB_perSegmentSpATop = ifthenelse(self.areaReqSpB == 0, 0, (2 * self.segmentAreaSpATop) / self.areaReqSpB)  # [m^2 / m^2]
            # self.report(self.SpB_perSegmentSpATop, "SpBSegT")
            self.SpB_perSegmentSpASub = ifthenelse(self.areaReqSpB == 0, 0, (2 * self.segmentAreaSpASub) / self.areaReqSpB)  # [m^2 / m^2]
            # self.report(self.SpB_perSegmentSpASub, "SpBSegS")
            # Actual root system area of SpB under all SpA segments
            self.overlapAreaTop = min(10000, self.PlantDensity_L[SC] * self.SpB_perSegmentSpATop * min(self.areaReqSpB, self.PI * self.rootSysRadTop_L[IC] ** 2 / 10000.))  # [m^2 / ha]
            # self.report(self.overlapAreaTop, "ovArT")
            self.overlapAreaSub = min(10000, self.PlantDensity_L[SC] * self.SpB_perSegmentSpASub * min(self.areaReqSpB, self.PI * self.rootSysRadSub_L[IC] ** 2 / 10000.))  # [m^2 / ha]
            # self.report(self.overlapAreaSub, "ovArS")
            self.overlapVolumeTop = ifthenelse(self.LC_IC_bool == 0, 0, self.overlapAreaTop * min(self.rootSysDepthTop_L[SC], self.rootSysDepthTop_L[IC]) / 100.)  # [m^2 / ha] * [cm /100] = [m^3 / ha]
            # self.report(self.overlapVolumeTop, "ovVolT")
            self.overlapVolumeSub = ifthenelse(self.LC_IC_bool == 0, 0, self.overlapAreaSub * min(self.rootSysDepthSub_L[SC], self.rootSysDepthSub_L[IC]) / 100.)  # [m^3 / ha]
            # self.report(self.overlapVolumeSub, "ovVolS")
        else:
            # If the IC module is switched off, there will be no overlap in root systems accounted for
            self.overlapVolumeTop = scalar(0)
            self.overlapVolumeSub = scalar(0)
            self.rhizoShareInOverlapTop_L[SC] = scalar(0)
            self.rhizoShareInOverlapSub_L[SC] = scalar(0)

        for loopIndex in range(self.IC_rounds):
            # Rhizosphere of each species in the overlapping volume (total rhizosphere in the overlap relative to the root system volume of ALL individuals per species, not just in the overlapping lines!)
            # Explicitly (but self.PlantDensity can be cancelled out): self.rhizoInOverlapTop_L[loopIndex] = ifthenelse(self.rootSysVolTop_L[loopIndex] == 0, 0, self.rhizosphereVolTop_L[loopIndex] * self.PlantDensity_L[loopIndex] * self.overlapVolumeTop / (self.rootSysVolTop_L[loopIndex] * self.PlantDensity_L[loopIndex]))     # [m^3 / plant] * [plants/ha] * [m^3 / ha] / ([m^3 / plant] * [plants/ha]) = [m^3 / ha]
            self.rhizoInOverlapTop_L[loopIndex] = ifthenelse(self.rootSysVolTop_L[loopIndex] == 0, 0, self.rhizosphereVolTop_L[loopIndex] * self.overlapVolumeTop / self.rootSysVolTop_L[loopIndex])  # [m^3 / plant] * [m^3 / ha] / [m^3 / plant] = [m^3 / ha]
            #  self.report(self.rhizoInOverlapTop_L[loopIndex], "rhiOT"  + loop_index_string(loopIndex))

            self.rhizoInOverlapSub_L[loopIndex] = ifthenelse(self.rootSysVolSub_L[loopIndex] == 0, 0, self.rhizosphereVolSub_L[loopIndex] * self.overlapVolumeSub / self.rootSysVolSub_L[loopIndex])  # [m^3 / plant] * [m^3 / ha] / [m^3 / plant] = [m^3 / ha]
            # self.report(self.rhizoInOverlapSub_L[loopIndex], "rhiOvS"  + loop_index_string(loopIndex))
            if loopIndex == IC:
                # ------ Proportional shares per species' rhizospheres
                # Yes, this is inside the IC loop, otherwise IC parameters are not found
                self.rhizoShareInOverlapTop_L[SC] = ifthenelse(self.LC_IC_bool == 0, 0, ifthenelse(self.rhizoInOverlapTop_L[SC] + self.rhizoInOverlapTop_L[IC] == 0, 0,
                self.rhizoInOverlapTop_L[SC] / (self.rhizoInOverlapTop_L[SC] + self.rhizoInOverlapTop_L[IC])))
 
                self.rhizoShareInOverlapTop_L[IC] = ifthenelse(self.rhizoInOverlapTop_L[SC] + self.rhizoInOverlapTop_L[IC] == 0, 0,
                self.rhizoInOverlapTop_L[IC] / (self.rhizoInOverlapTop_L[SC] + self.rhizoInOverlapTop_L[IC]))
 
                self.rhizoShareInOverlapSub_L[SC] = ifthenelse(self.LC_IC_bool == 0, 0, ifthenelse(self.rhizoInOverlapSub_L[SC] + self.rhizoInOverlapSub_L[IC] == 0, 0,
                self.rhizoInOverlapSub_L[SC] / (self.rhizoInOverlapSub_L[SC] + self.rhizoInOverlapSub_L[IC])))  # []
                self.rhizoShareInOverlapSub_L[IC] = ifthenelse(self.rhizoInOverlapSub_L[SC] + self.rhizoInOverlapSub_L[IC] == 0, 0,
                self.rhizoInOverlapSub_L[IC] / (self.rhizoInOverlapSub_L[SC] + self.rhizoInOverlapSub_L[IC]))  # []

        # New loop, because the previous one needs to have iterated over both rounds first
        self.PloughEffect = max(0, ifthenelse(pcror(self.PloughDay1 == 1, self.PloughDay2 == 1), scalar(7), self.PloughEffect - 1))
        self.RecentlyPloughed = ifthenelse(self.PloughEffect > 0, boolean(1), 0)
        # self.report(self.RecentlyPloughed, "RecPlow")

        for loopIndex in range(self.IC_rounds):
            self.PlantAvWatTop_L[loopIndex] = ifthenelse(self.TopSDepth == 0, 0, max(0, self.TopWat - self.ThetaCritTop_L[loopIndex]) * max(0, min(1, (self.rhizosphereVolTop_L[loopIndex] * self.PlantDensity_L[loopIndex]
            - (1 - self.rhizoShareInOverlapTop_L[loopIndex]) * self.overlapVolumeTop) / (self.TopSDepth * 100))))  # [mm] * ([m^3/plant]*[plants/ha] - [] * [m^3/ha]) / [cm] * 100 = [mm]
            # self.report(self.PlantAvWatTop_L[loopIndex], "plAWT"  + loop_index_string(loopIndex))
# PlantAvWatTop_L IC mit Werten, die mv sein müssten (in LU 1)

            self.PlantAvWatSub_L[loopIndex] = max(0, self.SubWat - self.ThetaCritSub_L[loopIndex]) * max(0, min(1, (self.rhizosphereVolSub_L[loopIndex] * self.PlantDensity_L[loopIndex]
            - (1 - self.rhizoShareInOverlapSub_L[loopIndex]) * self.overlapVolumeSub) / (self.SubSDepth * 100)))  # [mm] * [m^3/ha]/[m^3/ha] = [mm]
            self.PlantAvWatProfile_L[loopIndex] = self.PlantAvWatTop_L[loopIndex] + self.PlantAvWatSub_L[loopIndex]
            # Potential-based water uptake could enter here: Principally, water uptake during luxury should be proportional to rhizosphere, matric and longitudinal potentials. Needed once > 2 horizons are introduced
            # Preferential uptake should be governed by matric potentials of all horizons

            # If water demand (TranspAct) cannot be met, all available water is taken up. During luxury consumption, available water from the top horizon is depleted first according to the water weighting factor for this horizon (PlantAvWatProfile_L / numberOfHorizons * rootWeightWaterTop_L).
            self.uptakeWaterTopPrel_L[loopIndex] = ifthenelse(self.TranspAct_L[loopIndex] >= self.PlantAvWatProfile_L[loopIndex], self.PlantAvWatTop_L[loopIndex],
            min(self.TranspAct_L[loopIndex], self.PlantAvWatTop_L[loopIndex], self.PlantAvWatProfile_L[loopIndex] / self.numberOfHorizons * self.rootWeightWaterTop_L[loopIndex]))  # [mm]
            self.Test1_L[loopIndex] = ifthenelse(self.TranspAct_L[loopIndex] >= self.PlantAvWatProfile_L[loopIndex], self.PlantAvWatTop_L[loopIndex],
            min(self.TranspAct_L[loopIndex], self.PlantAvWatTop_L[loopIndex], self.PlantAvWatProfile_L[loopIndex] / self.numberOfHorizons * self.normRootWeightWaterTop_L[loopIndex]))

            # Similar for subsoil: During luxury conosumption uptake limited by demand (after subtraction of what has been taken up from topsoil), supply, weighted uptake, and minimum of demand and weighted subsoil uptake
            self.uptakeWaterSubPrel_L[loopIndex] = ifthenelse(self.TranspAct_L[loopIndex] >= self.PlantAvWatProfile_L[loopIndex], self.PlantAvWatSub_L[loopIndex],
            min(self.TranspAct_L[loopIndex] - self.uptakeWaterTopPrel_L[loopIndex], self.PlantAvWatSub_L[loopIndex], self.PlantAvWatProfile_L[loopIndex] / self.numberOfHorizons * self.rootWeightWaterSub_L[loopIndex],
            max(0, self.TranspAct_L[loopIndex] - self.PlantAvWatProfile_L[loopIndex] / self.numberOfHorizons * self.rootWeightWaterSub_L[loopIndex])))
            # self.report(self.uptakeWaterSubPrel_L[loopIndex], "upWatPrS")

            # Second round topsoil: If previous round was not sufficient to meet overall demand (supply in topsoil > weighted demand AND supply in subsoil not sufficient to complete overall demand), fill up rest from topsoil
            self.uptakeWaterTopPost_L[loopIndex] = ifthenelse(self.uptakeWaterTopPrel_L[loopIndex] + self.uptakeWaterSubPrel_L[loopIndex] < self.TranspAct_L[loopIndex],
            min(self.PlantAvWatTop_L[loopIndex] - self.uptakeWaterTopPrel_L[loopIndex], self.TranspAct_L[loopIndex] - (self.uptakeWaterTopPrel_L[loopIndex] + self.uptakeWaterSubPrel_L[loopIndex])), 0)
            # self.report(self.uptakeWaterTopPost_L[loopIndex], "wUPoT"  + loop_index_string(loopIndex))

            # Fill up the rest from remaining water in subsoil until total demand is met
            self.uptakeWaterSubPost_L[loopIndex] = min(self.TranspAct_L[loopIndex] - (self.uptakeWaterTopPrel_L[loopIndex] + self.uptakeWaterSubPrel_L[loopIndex] + self.uptakeWaterTopPost_L[loopIndex]),
            self.PlantAvWatSub_L[loopIndex] - self.uptakeWaterSubPrel_L[loopIndex])

            # Overall water upake per horizon
            self.uptakeWaterTop_L[loopIndex] = max(0, self.uptakeWaterTopPrel_L[loopIndex] + self.uptakeWaterTopPost_L[loopIndex])
            # self.report(self.uptakeWaterTop_L[loopIndex], "upWaT"  + loop_index_string(loopIndex))

            self.uptakeWaterSub_L[loopIndex] = max(0, self.uptakeWaterSubPrel_L[loopIndex] + self.uptakeWaterSubPost_L[loopIndex])
            #  self.report(self.uptakeWaterSub_L[loopIndex], "upWaSSC")

            # ------------------------------------------------------
            # ---------------Covered ground by weeds ---------------
            # ------------------------------------------------------
            # if Weed_Switch != 0:
            # Weeding ist IC-abhängig (PlantAge), sollten aer nur für die Hauptfrucht definiert werden
            self.RecentlyWeeded1_L[loopIndex] = ifthenelse(self.Weed_Switch == 0, 0, ifthenelse(pcrand(self.PlantAge_L[loopIndex] >= self.Weeding1st_L[loopIndex], self.PlantAge_L[loopIndex] <= self.Weeding1st_L[loopIndex] + 7), boolean(1), 0))  # up to 7 days after weeding no regrowth
            self.RecentlyWeeded2_L[loopIndex] = ifthenelse(self.Weed_Switch == 0, 0, ifthenelse(pcrand(self.PlantAge_L[loopIndex] >= self.Weeding2nd_L[loopIndex], self.PlantAge_L[loopIndex] <= self.Weeding2nd_L[loopIndex] + 7), boolean(1), 0))
            self.RecentlyWeededyearly1_L[loopIndex] = ifthenelse(self.Weed_Switch == 0, 0, ifthenelse(pcrand(self.JulianDay >= self.Weedingyearly1_L[loopIndex], self.JulianDay <= self.Weedingyearly1_L[loopIndex] + 7), boolean(1), 0))  # for perenials
            self.RecentlyWeededyearly2_L[loopIndex] = ifthenelse(self.Weed_Switch == 0, 0, ifthenelse(pcrand(self.JulianDay >= self.Weedingyearly2_L[loopIndex], self.JulianDay <= self.Weedingyearly2_L[loopIndex] + 7), boolean(1), 0))
            # self.RecentlyWeeded_L[loopIndex] = ifthenelse(self.RecentlyWeeded1_L[loopIndex] == 1 or self.RecentlyWeeded2_L[loopIndex] == 1 or self.RecentlyWeededyearly1_L[loopIndex] == 1 or self.RecentlyWeededyearly2_L[loopIndex] == 1, 1, 0)
            self.RecentlyWeeded_L[loopIndex] = ifthenelse(self.Weed_Switch == 0, 0, ifthenelse(pcror(self.RecentlyWeeded1_L[loopIndex] == 1, self.RecentlyWeeded2_L[loopIndex] == 1), boolean(1), 0))
            self.RecentlyWeededyearly_L[loopIndex] = ifthenelse(self.Weed_Switch == 0, 0, ifthenelse(pcror(self.RecentlyWeededyearly1_L[loopIndex] == 1, self.RecentlyWeededyearly2_L[loopIndex] == 1), boolean(1), 0))

            # --- #GC weed ------------ self.LTR_L[loopIndex] sollte aus multi-cropping kommen
# Momentan nicht nur für IC-Flächen angezeigt. Bezieht sich auf Konkurrenz für angebaute Arten und sollte daher sole- intercrop-spezifisch bleiben?
            self.LTR_L[loopIndex] = 1 * exp(-0.8 * self.LAItot_L[loopIndex])  # [] light transmition ratio
            # ? Einheit? Scheint reduction factor zu sein, hohe avFC verringert reduction factor?
            # if self.Weed_Switch =! 0:
            self.WaterstressWeed = ifthenelse(pcror(self.Weed_Switch == 0,\
            self.FCTop - self.PWPTop == 0), 0, max(0, min(1, 1 / (self.FCTop - self.PWPTop) * (self.TopWat - self.PWPTop))))
            
            self.dLAIWeedun_L[loopIndex] = ifthenelse(self.Weed_Switch == 0, 0,\
            self.LAIRGRmax_L[loopIndex] * ifthenelse(self.VegPer_L[loopIndex] == 1,\
            self.LTR_L[loopIndex] * min(1, self.RespTemp) * self.WaterStress_L[loopIndex] * self.NPK_Const_L[loopIndex],\
            min(1, self.RespTemp) * self.WaterstressWeed * 0.5))  # LAI increase of understory weeds
            
            self.dLAIWeedop_L[loopIndex] = ifthenelse(self.Weed_Switch == 0, 0,\
            self.LAIRGRmax_L[loopIndex] * ifthenelse(self.VegPer_L[loopIndex] == 1,\
            min(1, self.RespTemp) * self.WaterStress_L[loopIndex] * self.NPK_Const_L[loopIndex],\
            min(1, self.RespTemp) * self.WaterstressWeed * 0.5))  # LAI of increase weeds in open space of field
            
            self.LAIWeedun_L[loopIndex] = ifthenelse(self.Weed_Switch == 0, 0,\
            max(0, ifthenelse(self.RecentlyPloughed == 0, min(5, self.LAIWeedun_L[loopIndex]\
            + self.dLAIWeedun_L[loopIndex] - self.LAIWeedop_L[loopIndex] * 0.001), 0)))  # LAI of understory weeds
            
            self.LAIWeedop_L[loopIndex] = ifthenelse(self.Weed_Switch == 0, 0,\
            max(0, ifthenelse(self.RecentlyPloughed == 0, min(5, self.LAIWeedop_L[loopIndex]\
            + self.dLAIWeedop_L[loopIndex] - self.LAIWeedop_L[loopIndex] * 0.001), 0)))  # LAI of weeds in open space of field

            # self.LAIWeed_L[loopIndex] = max(0, ifthenelse(self.RecentlyPloughed == 0 or self.RecentlyWeeded_L[loopIndex] == 0, min(5, self.LAIWeed_L[loopIndex] + self.dLAIWeedun_L[loopIndex] * self.canopyCover_L[loopIndex] + self.dLAIWeedop_L[loopIndex] * (1 - self.canopyCover_L[loopIndex]) - self.LAIWeed_L[loopIndex] * 0.001), 0))
            self.LAIWeed_L[loopIndex] = ifthenelse(self.Weed_Switch == 0, 0, max(0, ifthenelse(self.RecentlyPloughed == 0, min(5, self.LAIWeed_L[loopIndex] + self.dLAIWeedun_L[loopIndex] * self.canopyCover_L[loopIndex] + self.dLAIWeedop_L[loopIndex] * (1 - self.canopyCover_L[loopIndex]) - self.LAIWeed_L[loopIndex] * 0.001), 0)))
            self.LAIWeed_L[loopIndex] = ifthenelse(self.Weed_Switch == 0, 0, max(0, ifthenelse(self.Annual_L[loopIndex] == 1, (ifthenelse(self.RecentlyWeeded_L[loopIndex] == 0, min(5, self.LAIWeed_L[loopIndex] + self.dLAIWeedun_L[loopIndex] * self.canopyCover_L[loopIndex] + self.dLAIWeedop_L[loopIndex] * (1 - self.canopyCover_L[loopIndex]) - self.LAIWeed_L[loopIndex] * 0.001), 0)), self.LAIWeed_L[loopIndex])))
            self.LAIWeed_L[loopIndex] = ifthenelse(self.Weed_Switch == 0, 0, max(0, ifthenelse(self.Annual_L[loopIndex] == 0, ifthenelse(self.RecentlyWeededyearly_L[loopIndex] == 0, min(5, self.LAIWeed_L[loopIndex] + self.dLAIWeedun_L[loopIndex] * self.canopyCover_L[loopIndex] + self.dLAIWeedop_L[loopIndex] * (1 - self.canopyCover_L[loopIndex]) - self.LAIWeed_L[loopIndex] * 0.001), 0), self.LAIWeed_L[loopIndex])))

            # self.CoverWeedun = ifthenelse(self.Annual_L[loopIndex] == 1, 1 - exp( - 0.7 * self.LAIWeedun_L[loopIndex]), 1 - exp( - 0.4 * self.LAIWeedun_L[loopIndex]))    # [] share of 1,  weed cover of understory
            # self.CoverWeedop = ifthenelse(self.Annual_L[loopIndex] == 1, 1 - exp( - 0.7 * self.LAIWeedop_L[loopIndex]), 1 - exp( - 0.4 * self.LAIWeedop_L[loopIndex]))    # [] share of 1,  weed cover in open space of plot
            # self.CoverWeed_L[loopIndex] = self.CoverWeedun * self.canopyCover_L[loopIndex] + self.CoverWeedop * (1 - self.canopyCover_L[loopIndex])                                     # [] share of 1,  average weed cover over plot
            # self.CoverCanopyun = ifthenelse(self.Annual_L[loopIndex] == 1, 1 - exp( - 0.7 * self.LAItot_L[loopIndex]), 1 - exp( - 0.4 * self.LAItot_L[loopIndex]))      # [] cover under canopy
            self.CoverWeed_L[loopIndex] = ifthenelse(self.Weed_Switch == 0, 0, 1 - exp(-0.7 * self.LAIWeed_L[loopIndex]))  # [] share of 1,     average weed cover of understory
            self.Weed_cover_L[loopIndex] = ifthenelse(self.Weed_Switch == 0, 0, 1 - exp(-0.7 * self.LAIWeed_L[loopIndex]))
            # -------- # Covered ground, CM weed -------------
            # Ansatz: Nicht bodenbezogen, könnte daher IC-spezifisch sein. Vorteil: LTR artspezifisch, spezifische Verteilung von Weed in der Fläche. Nachher würde dann Deckung aufaddiert?
            # Diese Funktion ist für das Chieng Khoi paper gemacht, um Tuans Messungen abzubilden. Kann raus!
            # self.Weed_cover_L[loopIndex] = ifthenelse(pcror(self.Annual_L[loopIndex] != 1, self.D_L[loopIndex] == 0), 0.5, ifthenelse(self.RecentlyPloughed == 0, ifthenelse(self.LAItot_L[loopIndex] > 0.6 * self.LAIcrit_L[loopIndex], 0.65 * self.LAItot_L[loopIndex] / self.LAIcrit_L[loopIndex], (1 - self.LAItot_L[loopIndex] / self.LAIcrit_L[loopIndex]) * self.Cover_L[loopIndex]), 0))
            # self.report(self.Weed_cover_L[loopIndex], "WeedCov")

            # ---------------------------------------------------------------------
            # ------ Rubber     ------------------------------------------------------
            # ---------------------------------------------------------------------
            # if self.Rubber_Switch_L[loopIndex] == 1:
            self.TappingDay_L[loopIndex] = ifthenelse(pcror(self.Rubber_Switch_L[loopIndex] == 0, (self.W_L[loopIndex] - self.Wrt_L[loopIndex]) < (self.PlantDensity_L[loopIndex] * 0.09)), 0,
            ifthenelse(self.Tapping_season_start_L[loopIndex] <= self.Tapping_season_end_L[loopIndex],
            ifthenelse(pcrand(self.JulianDay >= self.Tapping_season_start_L[loopIndex], self.JulianDay <= self.Tapping_season_end_L[loopIndex]), scalar(1), 0),
            ifthenelse(pcror(self.JulianDay <= self.Tapping_season_end_L[loopIndex], self.JulianDay >= self.Tapping_season_start_L[loopIndex]), scalar(1), 0)))  # determines, whether current time step is a tapping day
            # GC ab hier rubber update
            self.Tapping_initial_start_L[loopIndex] = ifthenelse(self.Rubber_Switch_L[loopIndex] == 0, 0, ifthenelse(self.DBH_L[loopIndex] <= self.DBHstartTapping_L[loopIndex], scalar(0), 1))  # Start first tapping when Tree cirumference at ca. 50cm,    self.DBH_L[loopIndex]  = 16cm
            self.LatexFlow_daily_pot_L[loopIndex] = ifthenelse(self.Rubber_Switch_L[loopIndex] == 0, 0, self.dWst_L[loopIndex] * 0.7)  # [MgDM / d / ha] up to 70% of daily stem photosynthate allocation for latex production according to P.Thaler (pers. comunication)
            self.LatexTapping_L[loopIndex] = ifthenelse(self.Rubber_Switch_L[loopIndex] == 0, 0, min(self.Potential_Latex_flow_L[loopIndex], self.Tapping_initial_start_L[loopIndex] * self.TappingDay_L[loopIndex] * (2.7 * self.Tapping_frequency_L[loopIndex] - 2 * self.Tapping_frequency_L[loopIndex] * self.Tapping_frequency_L[loopIndex] + 0.07)
             * min(self.DBH_L[loopIndex] / 30. * (self.LatexFlow_daily_pot_L[loopIndex] * 0.5), self.LatexFlow_daily_pot_L[loopIndex] * 0.5)))  # [MgDM / ha / d] max. 50% (0.5) flow tappable due to half circumference panel

            # self.LatexTapping yield max at Tapping_frequency_L[loopIndex] of about 0.67 (polynomial function according to tapping exp shown in lectures),     i.e. More frequent tapping up to 0.67 will stimulate the proportion of assimilates allocated to the reserves pool at the cost of growth
            # self.LatexTapping yield depends on panel size i.e. full latex yield assumed at / above 30cm self.DBH_L[loopIndex] (large tapping line) below reduced (30 / self.DBH_L[loopIndex])

            self.LatexTapping_cum_L[loopIndex] = ifthenelse(self.Rubber_Switch_L[loopIndex] == 0, 0, self.LatexTapping_cum_L[loopIndex] + self.LatexTapping_L[loopIndex])  # [MgDM / ha] cumulative latex  harvest yield
            self.LatexTapping_yearly_L[loopIndex] = ifthenelse(self.Rubber_Switch_L[loopIndex] == 0, 0, ifthenelse(self.JulianDay == 365, 0, self.LatexTapping_yearly_L[loopIndex] + self.LatexTapping_L[loopIndex]))

            self.dWst_L[loopIndex] = ifthenelse(self.Rubber_Switch_L[loopIndex] == 0, self.dWst_L[loopIndex], self.dWst_L[loopIndex] - self.LatexTapping_L[loopIndex])  # [MgDM / d / ha]     an update of daily gain in stem biomass
            self.LatexMilkTapping_cum_L[loopIndex] = ifthenelse(self.Rubber_Switch_L[loopIndex] == 0, 0, self.LatexTapping_cum_L[loopIndex] / 0.35)  # [MgFW / ha]    35% rubber content in latex milk
            self.LatexCakeTapping_cum_L[loopIndex] = ifthenelse(self.Rubber_Switch_L[loopIndex] == 0, 0, self.LatexTapping_cum_L[loopIndex] / 0.80)  # [MgFW / ha]    20% water content in rubbercake taken from field

            # --- Pruning ------
            self.PrunedLeafMass_L[loopIndex] = ifthenelse(self.VegPer_L[loopIndex] == 0, 0, ifthenelse(pcror(self.JulianDay == self.PruneDay1_L[loopIndex], self.JulianDay == self.PruneDay2_L[loopIndex]), self.PruningRateLeaf_L[loopIndex] * self.Wlv_L[loopIndex], 0))
            self.PrunedStemMass_L[loopIndex] = ifthenelse(self.VegPer_L[loopIndex] == 0, 0, ifthenelse(pcror(self.JulianDay == self.PruneDay1_L[loopIndex], self.JulianDay == self.PruneDay2_L[loopIndex]), self.PruningRateStem_L[loopIndex] * self.Wst_L[loopIndex], 0))
            self.PrunedLeavesMulched_L[loopIndex] = self.PruningRateMulchLeaf_L[loopIndex] * self.PrunedLeafMass_L[loopIndex]
            self.PrunedStemsMulched_L[loopIndex] = self.PruningRateMulchStem_L[loopIndex] * self.PrunedStemMass_L[loopIndex]
            self.PrunedLeavesExported_L[loopIndex] = (1 - self.PruningRateMulchLeaf_L[loopIndex]) * self.PrunedLeafMass_L[loopIndex]
            self.PrunedStemsExported_L[loopIndex] = (1 - self.PruningRateMulchStem_L[loopIndex]) * self.PrunedStemMass_L[loopIndex]
            
            # ---------------------------------------------------------------------
            # ------ Death rates  -------------------------------------------------
            # ---------------------------------------------------------------------
# Wenn möglich zu Root death Abschnitt stellen
            # ------ Stem death due to age    -----------------------------------------------
            # self.dWDst_L[loopIndex] = if(self.D_L[loopIndex] > 1.5, if(self.Annual_L[loopIndex] != 0, 0.005 * self.Wst_L[loopIndex], 0.0001 * self.Wst_L[loopIndex]), 0)                         # [MgDM/d/ha]
            # muss einen Parameter LifeSpan fuer Baeume enthalten
            self.dWDst_L[loopIndex] = max(0, \
            ifthenelse(pcror(self.JulianDay == self.PruneDay1_L[loopIndex], self.JulianDay == self.PruneDay2_L[loopIndex]), self.PrunedStemsMulched_L[loopIndex],
            ifthenelse(self.Annual_L[loopIndex] != 0,
            ifthenelse(self.D_L[loopIndex] > 1.5, 0.001 * self.Wst_L[loopIndex], 0),
            ifthenelse(self.PlantAge_L[loopIndex] > self.Day1stFlower_L[loopIndex], 0.001 * self.dWst_L[loopIndex], 0))))
            # self.report(self.dWDst_L[loopIndex], "dWDstSC"  + loop_index_string(loopIndex))

        for loopIndex in range(self.IC_rounds):
            # self.WDst_L[loopIndex] = ifthenelse(self.VegPer_L[loopIndex] == 1, max(0, self.WDst_L[loopIndex] + self.dWDst_L[loopIndex]), 0)  # GC
            # ------ Leaf death due to age, water stress and shading  -----------------------------------------------
            # Orig: self.dWDAgelv_L[loopIndex] = ifthenelse(pcrand(self.PresVeg_L[loopIndex] == 1, self.currentTimeStep() < 366),\

            #===================================================================
            # self.dWDAgelv_L[loopIndex] = ifthenelse(self.PresVeg_L[loopIndex] == 1, \
            # self.Wlv_L[loopIndex] / self.LeafTurnoverTime_L[loopIndex], ifthenelse(self.VegPer_L[loopIndex] == 1,\
            # ifthenelse(self.PlantAge_L[loopIndex] > self.LeafTurnoverTime_L[loopIndex],\
            # self.Wlv_L[loopIndex] / self.LeafTurnoverTime_L[loopIndex], 0), 0))
            #===================================================================
            # new version, leaf ageing only from D > 1.2 on, rest is the same but simplified now
            self.dWDAgelv_L[loopIndex] = ifthenelse(self.D_L[loopIndex] > 1.2, # this requires jump back in D after grazing / pruning to be active
            ifthenelse(pcror(self.PresVeg_L[loopIndex] == 1, self.PlantAge_L[loopIndex] > self.LeafTurnoverTime_L[loopIndex]),
            self.Wlv_L[loopIndex] / self.LeafTurnoverTime_L[loopIndex], 0), 0)
            # self.report(self.dWDAgelv_L[loopIndex], "dwdAlv"  + loop_index_string(loopIndex))
            
            # self.dWDlv_L[loopIndex] = self.dWDAgelv_L[loopIndex] + if(self.Annual_L[loopIndex] != 0, 0.03 * self.Wlv_L[loopIndex] * (1 - self.WaterStress_L[loopIndex]) + if(self.LAItot_L[loopIndex] >= self.LAIcrit_L[loopIndex], self.Wlv_L[loopIndex] * 0.03 * (self.LAItot_L[loopIndex] - self.LAIcrit_L[loopIndex])/self.LAIcrit_L[loopIndex], 0), # annuals
            # 0.0001 * self.Wlv_L[loopIndex] * (1 - self.WaterStress_L[loopIndex]) + if(self.LAItot_L[loopIndex] >= self.LAIcrit_L[loopIndex], self.Wlv_L[loopIndex] * 0.003 * (self.LAItot_L[loopIndex] - self.LAIcrit_L[loopIndex])/self.LAIcrit_L[loopIndex], 0)) # [MgDM/d/ha]
            # Versuchsballon:
            # self.dWDlv_L[loopIndex] = ifthenelse(self.Annual_L[loopIndex] != 0, self.dWDAgelv_L[loopIndex] + 0.01 * self.Wlv_L[loopIndex] * (1 - self.WaterStress_L[loopIndex]) + ifthenelse(self.LAItot_L[loopIndex] >= self.LAIcrit_L[loopIndex], self.Wlv_L[loopIndex] * 0.03 * (self.LAItot_L[loopIndex] - self.LAIcrit_L[loopIndex])/self.LAIcrit_L[loopIndex], 0), # annuals
            # min(1, self.PlantAge_L[loopIndex]/self.Day1stFlower_L[loopIndex]) * 0.001 * self.dWlv_L[loopIndex] + 0.0001 * self.Wlv_L[loopIndex] * (1 - self.WaterStress_L[loopIndex]) + ifthenelse(self.LAItot_L[loopIndex] >= self.LAIcrit_L[loopIndex], self.Wlv_L[loopIndex] * 0.003 * (self.LAItot_L[loopIndex] - self.LAIcrit_L[loopIndex])/self.LAIcrit_L[loopIndex], 0)) # [MgDM/d/ha]
            # self.report(self.dWDlv_L[loopIndex], "self.dWDlv_L[loopIndex]")
            # Previously: self.dWDlv_L[loopIndex] = if(self.Annual_L[loopIndex] != 0, if(self.D_L[loopIndex] > 1.5, 0.003 * self.Wlv_L[loopIndex], 0)                                         # annuals
            # + 0.03 * self.Wlv_L[loopIndex] * (1 - self.WaterStress_L[loopIndex]) + if(self.LAItot_L[loopIndex] >= MaxLAI, self.Wlv_L[loopIndex] * 0.003 * (self.LAItot_L[loopIndex] - MaxLAI)/MaxLAI, 0),      # [MgDM/d/ha]
            # if(self.PlantAge_L[loopIndex] > self.Day1stFlower_L[loopIndex], 0.0001 * self.dWlv_L[loopIndex], 0)                                                           # perennials
            # + 0.0001 * self.Wlv_L[loopIndex] * (1 - self.WaterStress_L[loopIndex]) + if(self.LAItot_L[loopIndex] >= MaxLAI, self.Wlv_L[loopIndex] * 0.003 * (self.LAItot_L[loopIndex] - MaxLAI)/MaxLAI, 0)) # [MgDM/d/ha]
            # GC :
            self.dWDlv_L[loopIndex] = min(self.Wlv_L[loopIndex],
            ifthenelse(pcror(self.JulianDay == self.PruneDay1_L[loopIndex], self.JulianDay == self.PruneDay2_L[loopIndex]), self.PrunedLeavesMulched_L[loopIndex],
            ifthenelse(self.Annual_L[loopIndex] != 0, self.dWDAgelv_L[loopIndex] + 0.01 * self.Wlv_L[loopIndex] * (1 - self.WaterStress_L[loopIndex]) + ifthenelse(self.LAItot_L[loopIndex] >= self.LAIcrit_L[loopIndex], self.Wlv_L[loopIndex] * 0.03 * (self.LAItot_L[loopIndex] - self.LAIcrit_L[loopIndex]) / self.LAIcrit_L[loopIndex], 0),  # annuals
            max(self.dWDAgelv_L[loopIndex], 0.02 * self.Wlv_L[loopIndex] * (1 - self.WaterStress_L[loopIndex]) * (1 / self.CropDrought_L[loopIndex])) + ifthenelse(self.LAItot_L[loopIndex] >= self.LAIcrit_L[loopIndex], self.Wlv_L[loopIndex] * 0.02 * (self.LAItot_L[loopIndex] - self.LAIcrit_L[loopIndex]) / self.LAIcrit_L[loopIndex], 0))))  # [MgDM/d/ha] perennials
            # self.report(self.dWDlv_L[loopIndex], "dWDlv"  + loop_index_string(loopIndex))

        for module in self.modules:
            if callable(getattr(module, 'Grazing', None)):
                module.Grazing(self, loopIndex)

        for module in self.modules:
            if callable(getattr(module, 'readGrasslandGrazePlReaction', None)):
                module.readGrasslandGrazePlReaction(self, loopIndex)

        for loopIndex in range(self.IC_rounds):
            # ---------------------------------------------------------------------
            # ------ Net growth in MgDM/d/ha  -------------------------------------
            # ---------------------------------------------------------------------
            self.dWnlv_L[loopIndex] = self.dWlv_L[loopIndex] - self.dWDlv_L[loopIndex] - self.PrunedLeavesExported_L[loopIndex]#  - self.grazed_lv_mass_L[loopIndex]  # [MgDM/d/ha]
            self.dWnst_L[loopIndex] = self.dWst_L[loopIndex] - self.dWDst_L[loopIndex] - self.PrunedStemsExported_L[loopIndex]#  - self.grazed_st_mass_L[loopIndex]  # [MgDM/d/ha]
            self.dWnso_L[loopIndex] = self.dWso_L[loopIndex] - self.dWDso_L[loopIndex]  # [MgDM/d/ha]
            # ---------------------------------------------------------------------
            # ------ Cumulative biomass in Mg/ha  ---------------------------------
            # ---------------------------------------------------------------------
            # # self.Wlv_L[loopIndex] = ifthenelse(self.VegPer_L[loopIndex] == 1, max(0, self.Wlv_L[loopIndex] + self.dWnlv_L[loopIndex]), 0)                               # [Mg/ha]
            # self.report(self.Wlv_L[loopIndex], "Wlv_L[loopIndex]")
# GC - Text nach Zeilenumbruch OK? Woher kommt diese Schaetzung: max(self.LAIini_L[loopIndex] / (SLA_P1_L[loopIndex] / 10)? Was geschieht mit der gebildeten Biomasse, wenn diese von dem gesetzten Min / Max abweicht?

            self.Wlv_L[loopIndex] = ifthenelse(self.VegPer_L[loopIndex] == 0, 0, \
            max(0, max((self.LAIini_L[loopIndex] * (min(self.CrownRadius_L[loopIndex], \
            self.CrownRadiusMaxEff_L[loopIndex]) ** 2 * self.PI * self.PlantDensity_L[loopIndex]) \
            / 10000.) / (self.SLA_P1_L[loopIndex] / 10.), self.Wlv_L[loopIndex] \
            + self.dWnlv_L[loopIndex]) - self.grazed_lv_mass_L[loopIndex]))  # [Mg/ha]
            # self.report(self.Wlv_L[loopIndex], "wlv"  + loop_index_string(loopIndex))
                # self.wlvICtss.sample(self.Wlv_L[loopIndex])
                # cellvalue(map, row + 1, column + 1)
                # print(cellvalue(self.Wlv_L[loopIndex], 18, 90))

            # Previously: self.Wlv_L[loopIndex] = ifthenelse(self.VegPer_L[loopIndex] == 1, ifthenelse(self.Plantation_Switch_L[loopIndex] == 1,
            # max((self.LAIini_L[loopIndex] * (min(self.CrownRadius_L[loopIndex], self.CrownRadiusMaxEff_L[loopIndex]) ** 2 * self.PI * self.PlantDensity_L[loopIndex]) / 10000.) / (self.SLA_P1_L[loopIndex] / 10.), self.Wlv_L[loopIndex] + self.dWnlv_L[loopIndex]),
            # max(self.LAIini_L[loopIndex] / (self.SLA_P1_L[loopIndex] / 10), self.Wlv_L[loopIndex] + self.dWnlv_L[loopIndex])), 0)     # [Mg/ha]
            self.Wst_L[loopIndex] = ifthenelse(self.VegPer_L[loopIndex] == 1, \
            max(0, self.Wst_L[loopIndex] + self.dWnst_L[loopIndex] \
            - self.grazed_st_mass_L[loopIndex]), 0)  # [Mg/ha]

            self.Wso_L[loopIndex] = ifthenelse(pcror(self.VegPer_L[loopIndex] != 1, \
            self.SetBack_L[loopIndex] == 1), 0, \
            max(0, self.Wso_L[loopIndex] + self.dWnso_L[loopIndex]\
            - self.grazed_so_mass_L[loopIndex]))

            self.AGB_L[loopIndex] = self.Wlv_L[loopIndex] + self.Wst_L[loopIndex] + self.Wso_L[loopIndex]
            # self.report(self.AGB_L[loopIndex], "agb"  + loop_index_string(loopIndex))
 
            self.W_L[loopIndex] = ifthenelse(self.Annual_L[loopIndex] != 0, ifthenelse(self.D_L[loopIndex] <= 2, self.Wrt_L[loopIndex] + self.Wlv_L[loopIndex] + self.Wst_L[loopIndex] + self.Wso_L[loopIndex], 0),
            ifthenelse(self.D_L[loopIndex] < 2, self.Wrt_L[loopIndex] + self.Wlv_L[loopIndex] + self.Wst_L[loopIndex] + self.Wso_L[loopIndex], self.Wrt_L[loopIndex] + self.Wlv_L[loopIndex] + self.Wst_L[loopIndex]))  # [Mg/ha]
            # self.report(self.W_L[loopIndex], "w"  + loop_index_string(loopIndex))
                
            # WTot_L[loopIndex] = maptotal(self.W_L[loopIndex])/10000 * self.pixelsize # [Mg on total area]
            # GC plantation
            self.WPlant_L[loopIndex] = self.W_L[loopIndex] / self.PlantDensity_L[loopIndex]  # [Mg/plant]
            self.WstPlant_L[loopIndex] = self.Wst_L[loopIndex] / self.PlantDensity_L[loopIndex]  # [Mg/plant]
            # self.report(self.WstPlant_L[SC], "wstPTtSC")
            self.WbrPlant_L[loopIndex] = self.WstPlant_L[loopIndex] * 0.3 * self.CrownShape_L[loopIndex]  # [Mg/plant] tree branches in relation to canopy shape
# Scheint überrepräsentiert, sollte für Mais == 0 sein
            # self.report(self.WbrPlant_L[loopIndex], "wBr"  + loop_index_string(loopIndex))

            self.WtrPlant_L[loopIndex] = self.WstPlant_L[loopIndex] - self.WbrPlant_L[loopIndex]  # [Mg/plant] tree trunk weight
# Scheint unterrepräsentiert
            # self.report(self.WtrPlant_L[loopIndex], "wTr"  + loop_index_string(loopIndex))

            # ---------------------------------------------------------------------
            # ------ Leaf area index increase  ------------------------------------
            # ---------------------------------------------------------------------
            self.SLA_L[loopIndex] = 0.1 * ifthenelse(self.D_L[loopIndex] <= self.SLA_D1_L[loopIndex], self.SLA_P1_L[loopIndex], ifthenelse(self.D_L[loopIndex] >= self.SLA_D2_L[loopIndex], self.SLA_P2_L[loopIndex],  # [ha/Mg]
            (self.SLA_P2_L[loopIndex] - self.SLA_P1_L[loopIndex]) / (self.SLA_D2_L[loopIndex] - self.SLA_D1_L[loopIndex]) * self.D_L[loopIndex] + (self.SLA_P1_L[loopIndex] - (self.SLA_P2_L[loopIndex] - self.SLA_P1_L[loopIndex]) / (self.SLA_D2_L[loopIndex] - self.SLA_D1_L[loopIndex]) * self.SLA_D1_L[loopIndex])))
            # self.LAItot_L[loopIndex] = ifthenelse(pcrand(self.D_L[loopIndex] > 0, self.D_L[loopIndex] < 2), max(self.LAIini_L[loopIndex], min(self.LAIcrit_L[loopIndex], self.LAItot_L[loopIndex] + self.dWnlv_L[loopIndex] * self.SLA_L[loopIndex])), 0.00001)     # []
            # GC :
            self.SLAaverage_L[loopIndex] = ifthenelse(self.VegPer_L[loopIndex] == 0, 0,
            max(ifthenelse(self.Wlv_L[loopIndex] <= 0, 0, self.LAItot_L[loopIndex] * self.canopyCover_L[loopIndex] / self.Wlv_L[loopIndex]), self.SLA_P2_L[loopIndex] / 10.))  # average self.SLA_L[loopIndex] of plant before new leaves added, safety division by zero

        #=======================================================================
        # for module in self.modules:
        #     if callable(getattr(module, 'readGrasslandSLAav', None)):
        #         module.readGrasslandSLAav(self, loopIndex)
        #=======================================================================

        for loopIndex in range(self.IC_rounds):
            self.LAItotbefore_L[loopIndex] = self.LAItot_L[loopIndex]

            # Previously: self.LAItot_L[loopIndex] = ifthenelse(pcrand(self.D_L[loopIndex] > 0, self.D_L[loopIndex] < 2), max(self.LAIini_L[loopIndex],
            # ifthenelse(self.Plantation_Switch_L[loopIndex] == 1, self.LAItot_L[loopIndex] + self.dWnlv_L[loopIndex] * ifthenelse(self.dWnlv_L[loopIndex] > 0, self.SLA_L[loopIndex], self.SLAaverage_L[loopIndex]) * 10000 / (self.PlantDensity_L[loopIndex] * self.CrownRadius_L[loopIndex] ** 2 * self.PI),     # of a single plant
            # self.LAItot_L[loopIndex] + self.dWnlv_L[loopIndex] * ifthenelse(self.dWnlv_L[loopIndex] > 0, self.SLA_L[loopIndex], self.SLAaverage_L[loopIndex]))), 0.00001)
            self.LAItot_L[loopIndex] = ifthenelse(self.VegPer_L[loopIndex] == 0, 0.00001,
            max(self.LAIini_L[loopIndex], self.LAItot_L[loopIndex] + self.dWnlv_L[loopIndex] * ifthenelse(self.dWnlv_L[loopIndex] > 0,
            self.SLA_L[loopIndex], self.SLAaverage_L[loopIndex]) * 10000 / (self.PlantDensity_L[loopIndex] * self.CrownRadius_L[loopIndex] ** 2 * self.PI)))
            # self.report(self.LAItot_L[SC], "lai3Tt")
# Scheint ein update nach LAItot zu sein - sinnvoll? Sollte das nicht nach canopyCover stehen?
            self.SLAaverage_L[loopIndex] = ifthenelse(self.VegPer_L[loopIndex] == 0, 0,
            max(ifthenelse(self.Wlv_L[loopIndex] <= 0, 0, self.LAItot_L[loopIndex] * self.canopyCover_L[loopIndex] / self.Wlv_L[loopIndex]), self.SLA_P2_L[loopIndex] / 10.))  # average self.SLA_L[loopIndex] of plant before new leaves added, safety division by zero

            #-------------------------------------------------------------------------------
            # ------ Plantation Canopy Development #GC ------------------------------------------
            #-------------------------------------------------------------------------------
            self.CrownRadius_L[loopIndex] = ifthenelse(self.VegPer_L[loopIndex] == 0, 0.000001,
            max(self.CrownRadiusini_L[loopIndex], min(self.CrownRadiusMaxEff_L[loopIndex],
            ifthenelse(pcror(self.LAItot_L[loopIndex] < self.LAIcritBranching_L[loopIndex], self.dWnlv_L[loopIndex] <= 0), self.CrownRadius_L[loopIndex],
            sqrt(self.Wlv_L[loopIndex] * self.SLAaverage_L[loopIndex] * 10000 / (self.PlantDensity_L[loopIndex] * max(self.LAIcritBranching_L[loopIndex],
            self.LAItotbefore_L[loopIndex]) * self.PI))))))  # [m]

            # Update for pruning cases
            self.CrownRadius_L[loopIndex] = ifthenelse(pcror(self.JulianDay == self.PruneDay1_L[loopIndex], self.JulianDay == self.PruneDay2_L[loopIndex]),
            self.CrownRadius_L[loopIndex] * (1 - self.PruningRateStem_L[loopIndex]), self.CrownRadius_L[loopIndex])

            # Previously: self.CrownRadius_L[loopIndex] = ifthenelse(pcrand(self.D_L[loopIndex] > 0, self.D_L[loopIndex] < 2), max(min(self.CrownRadiusini_L[loopIndex], self.CrownRadiusMaxEff_L[loopIndex]), ifthenelse(self.Plantation_Switch_L[loopIndex] == 1, ifthenelse(self.LAItot_L[loopIndex] < self.LAIcritBranching_L[loopIndex],
            # self.CrownRadius_L[loopIndex], min(self.CrownRadiusMaxEff_L[loopIndex], ifthenelse(self.dWnlv_L[loopIndex] > 0, max(self.CrownRadius_L[loopIndex], sqrt(self.Wlv_L[loopIndex] * self.SLAaverage_L[loopIndex] * 10000 / (self.PlantDensity_L[loopIndex] * max(self.LAIcritBranching_L[loopIndex], self.LAItotbefore_L[loopIndex]) * self.PI))),
            # self.CrownRadius_L[loopIndex]))), 0.000001)), 0.000001)  # [m]
            # Update, not clear whether this is really needed (CrownRadius has changed though)

            self.LAItot_L[loopIndex] = ifthenelse(self.VegPer_L[loopIndex] == 0, 0.000001,
            ifthenelse(self.CrownRadius_L[loopIndex] < self.CrownRadiusMaxEff_L[loopIndex],
            self.Wlv_L[loopIndex] * self.SLAaverage_L[loopIndex] * 10000 / (self.PlantDensity_L[loopIndex] * self.CrownRadius_L[loopIndex] ** 2 * self.PI), self.LAItot_L[loopIndex]))
            # Previously: self.LAItot_L[loopIndex] = ifthenelse(pcrand(self.D_L[loopIndex] > 0, self.D_L[loopIndex] <= 2), ifthenelse(self.Plantation_Switch_L[loopIndex] == 1, ifthenelse(self.CrownRadius_L[loopIndex] < self.CrownRadiusMaxEff_L[loopIndex], self.Wlv_L[loopIndex] * self.SLAaverage_L[loopIndex] * 10000 / (self.PlantDensity_L[loopIndex] * self.CrownRadius_L[loopIndex] ** 2 * self.PI), self.LAItot_L[loopIndex]), self.LAItot_L[loopIndex]), 0.000001)
            # self.report(self.LAItot_L[loopIndex], "lai"  + loop_index_string(loopIndex))

            self.LAItotArea_L[loopIndex] = self.LAItot_L[loopIndex] * self.canopyCover_L[loopIndex]  # [] average LAI per ha considering No of plants

            # ------ Canopy cover  -----------------------------------------------
            # ------ Planting distances and ground cover  -----------------------------------------------
            # Overlap between canopies (height of circle segment)
            self.canopyOverlapRows_L[loopIndex] = max(0, self.CrownRadius_L[loopIndex] - 0.5 * self.RowDistance_L[loopIndex])  # [m]
            # self.report(self.canopyOverlapRows_L[loopIndex], "canOvA")
            self.canopyOverlapLine_L[loopIndex] = max(0, self.CrownRadius_L[loopIndex] - 0.5 * self.RowDistanceWithin_L[loopIndex])  # [m]
            # self.report(self.canopyOverlapLine_L[loopIndex], "canOvB")
            # Centre angle to calculate circle segment area
            # self.alphaA_L[loopIndex] = ifthenelse(self.CrownRadius_L[loopIndex] == 0, 0, 2 * scalar(acos(1 - self.canopyOverlapRows_L[loopIndex]/self.CrownRadius_L[loopIndex])) * self.PI/180)
            self.alphaRows_L[loopIndex] = ifthenelse(self.CrownRadius_L[loopIndex] == 0, 0, 2 * scalar(acos(1 - self.canopyOverlapRows_L[loopIndex] / self.CrownRadius_L[loopIndex])))  # [rad]
            # self.report(self.alphaRows_L[loopIndex], "alphaA")
            self.alphaLine_L[loopIndex] = ifthenelse(self.CrownRadius_L[loopIndex] == 0, 0, 2 * scalar(acos(1 - self.canopyOverlapLine_L[loopIndex] / self.CrownRadius_L[loopIndex])))  # [rad]
            # self.report(self.alphaLine_L[loopIndex], "alphaB")

            # Segment area of overlaps
            self.canOverlapSegAreaRows_L[loopIndex] = ifthenelse(pcror(self.CrownRadius_L[loopIndex] == 0, self.VegPer_L[loopIndex] == 0), 0,
            ifthenelse(self.alphaRows_L[loopIndex] - sin(self.alphaRows_L[loopIndex]) == 0, 0,
            min(self.PI * self.CrownRadius_L[loopIndex] ** 2, (self.CrownRadius_L[loopIndex] ** 2) / 2. * (self.alphaRows_L[loopIndex] - sin(self.alphaRows_L[loopIndex])))))  # [m^2]
            # self.report(self.canOverlapSegAreaRows_L[loopIndex], "canOvSgA")

            self.canOverlapSegAreaLine_L[loopIndex] = ifthenelse(pcror(self.CrownRadius_L[loopIndex] == 0, self.VegPer_L[loopIndex] == 0), 0,
            ifthenelse(self.alphaLine_L[loopIndex] - sin(self.alphaLine_L[loopIndex]) == 0, 0,
            min(self.PI * self.CrownRadius_L[loopIndex] ** 2, (self.CrownRadius_L[loopIndex] ** 2) / 2. * (self.alphaLine_L[loopIndex] - sin(self.alphaLine_L[loopIndex])))))  # [m^2]
            # self.report(self.canOverlapSegAreaLine_L[loopIndex], "canOvSgB")

            # self.Uncovered = max(0, min(1, if(self.CrownRadius_L[loopIndex] == 0, 0, ifthenelse(0.5 * sqrt(self.RowDistance_L[loopIndex] ** 2 + self.RowDistanceWithin_L[loopIndex] ** 2) > self.CrownRadius_L[loopIndex], self.RowDistance_L[loopIndex] * self.RowDistanceWithin_L[loopIndex] - self.PI * self.CrownRadius_L[loopIndex] ** 2 + 2 * self.canOverlapSegAreaRows_L[loopIndex] + 2 * self.canOverlapSegAreaLine_L[loopIndex], 0))))
            # Calculate area covered by canopies of one species [nicht ganz korrekt, cover wird unterschätzt, wenn Kreissegmente in beide Richtungen abgezogen werden]
            self.canopyCover_L[loopIndex] = min(1, ifthenelse(self.CrownRadius_L[loopIndex] == 0, 0,
            ifthenelse(0.5 * sqrt(self.RowDistance_L[loopIndex] ** 2 + self.RowDistanceWithin_L[loopIndex] ** 2) > self.CrownRadius_L[loopIndex],
            (self.PI * self.CrownRadius_L[loopIndex] ** 2 - 2 * self.canOverlapSegAreaRows_L[loopIndex]\
            - 2 * self.canOverlapSegAreaLine_L[loopIndex]) / (self.RowDistance_L[loopIndex] * self.RowDistanceWithin_L[loopIndex]), 1)))  # [sqm/sqm]
            # self.report(self.canopyCover_L[loopIndex], "CanCo"  + loop_index_string(loopIndex))

################################################################################
# Check
            if self.IntercropModuleOn == 1:
                if loopIndex == IC:

                    # Calculate width of rectangular block of SpB in between two rows of SpA (note: Block width depends on radius and is thus dynamic)
                    self.widthSpBZone = self.RowDistance_L[SC] - 2 * self.interSpeciesDist + 2 * self.CrownRadius_L[IC]  # [m]
                    # self.report(self.widthSpBZone, "widthB")
        
                    # Cover of SpB in the area not shaded by SpA
                    self.canopyCover_L[loopIndex] = min(1, ifthenelse(self.CrownRadius_L[loopIndex] == 0, 0,
                    ifthenelse(0.5 * sqrt(self.RowDistance_L[loopIndex] ** 2 + self.RowDistanceWithin_L[loopIndex] ** 2) > self.CrownRadius_L[loopIndex],
                    (self.PI * self.CrownRadius_L[loopIndex] ** 2 - 2 * self.canOverlapSegAreaRows_L[loopIndex]\
                    - 2 * self.canOverlapSegAreaLine_L[loopIndex]) / (self.RowDistance_L[loopIndex] * 100 / self.widthSpBZone * self.RowDistanceWithin_L[loopIndex]), 1)))  # [sqm/sqm]
                    # self.report(self.canopyCover_L[IC], "CanCovB")
##############################################################################
            
            # Canopy height can decrease, but trunk height cannot
            self.HeightCanopy_L[loopIndex] = ifthenelse(pcror(self.CrownShape_L[loopIndex] == 0, self.VegPer_L[loopIndex] == 0), 0,
            ifthenelse(pcrand(self.D_L[loopIndex] > 0, self.D_L[loopIndex] < 2), self.CrownRadius_L[loopIndex] / self.CrownShape_L[loopIndex], 0.000001))  # [m]

            # Begrenzung einbauen die Schrumpfung verhindert: max(self.HeightTrunk_L[loopIndex], ... Kann aber zu mv führen
            self.HeightTrunk_L[loopIndex] = ifthenelse(self.DBH_L[loopIndex] == 0, 0, 
            self.WtrPlant_L[loopIndex] * 10000 / (((self.DBH_L[loopIndex] / 2.) ** 2 * self.PI + (self.DBH_L[loopIndex] \
            / 2. * self.TrunkShape_L[loopIndex]) ** 2 * self.PI) / 2. * self.WoodDensity_L[loopIndex]))  # [m]
            
            self.HeightPlant_L[loopIndex] = ifthenelse(self.VegPer_L[loopIndex], self.HeightCanopy_L[loopIndex] + self.HeightTrunk_L[loopIndex], 0)  # [m] max. tree height to top of crown
            # self.report(self.HeightPlant_L[loopIndex], "hPlnt"  + loop_index_string(loopIndex))

            # ---------------------------------------------------------------------
            # ------ Plant available nutrient stocks  -----------------------------
            # ---------------------------------------------------------------------
            # Calculated as soil available nutrient * (rhizosphere volume - rhizosphere volume of competitor) / soil volume
            # self.N_PlantAvTop_L[loopIndex] = max(0, ifthenelse(pcror(self.TopSDepth == 0, self.VegPer_L[loopIndex] == 0), 0,
            # self.N_Soil_Av_Top * min(1, (self.rhizosphereVolTop_L[loopIndex] * self.PlantDensity_L[loopIndex]
            # - (1 - self.rhizoShareInOverlapTop_L[loopIndex]) * self.overlapVolumeTop) / (self.TopSDepth * 100))))
# test version: BNF-N is now fed directly into the plant that fixes it, not into the general soil pool
            self.N_PlantAvTop_L[loopIndex] = max(0, ifthenelse(pcror(self.TopSDepth == 0, self.VegPer_L[loopIndex] == 0), 0,
            self.NFix_L[loopIndex] + self.N_Soil_Av_Top * min(1, (self.rhizosphereVolTop_L[loopIndex] * self.PlantDensity_L[loopIndex]
            - (1 - self.rhizoShareInOverlapTop_L[loopIndex]) * self.overlapVolumeTop) / (self.TopSDepth * 100))))

            self.N_PlantAvSub_L[loopIndex] = max(0, ifthenelse(self.VegPer_L[loopIndex] == 0, 0,
            self.N_Soil_Av_Sub * min(1, (self.rhizosphereVolSub_L[loopIndex] * self.PlantDensity_L[loopIndex]
            - (1 - self.rhizoShareInOverlapSub_L[loopIndex]) * self.overlapVolumeSub) / (self.SubSDepth * 100))))

            self.N_PlantAvStocks_L[loopIndex] = self.N_PlantAvTop_L[loopIndex] + self.N_PlantAvSub_L[loopIndex]  # [Mg/ha]
            # self.report(self.N_PlantAvStocks_L[loopIndex], "NPlAv"  + loop_index_string(loopIndex))
            self.P_PlantAvTop_L[loopIndex] = max(0, ifthenelse(pcror(self.TopSDepth == 0, self.VegPer_L[loopIndex] == 0), 0,
            self.P_Soil_Av_Top * min(1, (self.rhizosphereVolTop_L[loopIndex] * self.PlantDensity_L[loopIndex]
             - (1 - self.rhizoShareInOverlapTop_L[loopIndex]) * self.overlapVolumeTop) / (self.TopSDepth * 100))))
            self.P_PlantAvSub_L[loopIndex] = max(0, ifthenelse(self.VegPer_L[loopIndex] == 0, 0,
            self.P_Soil_Av_Sub * min(1, (self.rhizosphereVolSub_L[loopIndex] * self.PlantDensity_L[loopIndex]
            - (1 - self.rhizoShareInOverlapSub_L[loopIndex]) * self.overlapVolumeSub) / (self.SubSDepth * 100))))
            # self.report(self.P_PlantAvSub_L[loopIndex], "PPlAS"  + loop_index_string(loopIndex))

            self.P_PlantAvStocks_L[loopIndex] = self.P_PlantAvTop_L[loopIndex] + self.P_PlantAvSub_L[loopIndex]  # [Mg/ha]
            # --------------------------------------------------------------------
            self.K_PlantAvTop_L[loopIndex] = max(0, ifthenelse(pcror(self.TopSDepth == 0, self.VegPer_L[loopIndex] == 0), 0,
            self.K_Soil_Av_Top * min(1, (self.rhizosphereVolTop_L[loopIndex] * self.PlantDensity_L[loopIndex]
            - (1 - self.rhizoShareInOverlapTop_L[loopIndex]) * self.overlapVolumeTop) / (self.TopSDepth * 100))))
            # self.report(self.K_PlantAvTop_L[loopIndex], "KPlAT"  + loop_index_string(loopIndex))

            self.K_PlantAvSub_L[loopIndex] = max(0, ifthenelse(self.VegPer_L[loopIndex] == 0, 0,
            self.K_Soil_Av_Sub * min(1, (self.rhizosphereVolSub_L[loopIndex] * self.PlantDensity_L[loopIndex]
            - (1 - self.rhizoShareInOverlapSub_L[loopIndex]) * self.overlapVolumeSub) / (self.SubSDepth * 100))))
            # self.report(self.K_PlantAvSub_L[loopIndex], "KPlAS"  + loop_index_string(loopIndex))

            self.K_PlantAvStocks_L[loopIndex] = self.K_PlantAvTop_L[loopIndex] + self.K_PlantAvSub_L[loopIndex]

            # ------ Nutrient uptake into plants    -------------------------------------
            # In analogy to water uptake (this should be governed by water as transport medium)
            self.N_PlantUptakeTopPrel_L[loopIndex] = ifthenelse(self.N_Demand_L[loopIndex] >= self.N_PlantAvStocks_L[loopIndex], self.N_PlantAvTop_L[loopIndex],
            min(self.N_Demand_L[loopIndex], self.N_PlantAvTop_L[loopIndex], self.N_PlantAvStocks_L[loopIndex] / 2. * self.rootWeightNTop_L[loopIndex]))
            # self.report(self.N_PlantUptakeTopPrel_L[loopIndex], "t_NUpPrT")
            self.N_PlantUptakeSubPrel_L[loopIndex] = ifthenelse(self.rootSysDepthSub_L[loopIndex] == 0, 0,
            ifthenelse(self.N_Demand_L[loopIndex] >= self.N_PlantAvStocks_L[loopIndex], self.N_PlantAvSub_L[loopIndex],
            min(self.N_Demand_L[loopIndex] - self.N_PlantUptakeTopPrel_L[loopIndex], self.N_PlantAvSub_L[loopIndex], self.N_PlantAvStocks_L[loopIndex] / 2. * self.rootWeightNSub_L[loopIndex], max(0, self.N_Demand_L[loopIndex] - self.N_PlantAvStocks_L[loopIndex] / 2. * self.rootWeightNSub_L[loopIndex]))))
            # self.report(self.N_PlantUptakeSubPrel_L[loopIndex], "t_NUpPrS")
            self.N_PlantUptakeTopPost_L[loopIndex] = ifthenelse(self.N_PlantUptakeTopPrel_L[loopIndex] + self.N_PlantUptakeSubPrel_L[loopIndex] < self.N_Demand_L[loopIndex],
            min(self.N_PlantAvTop_L[loopIndex] - self.N_PlantUptakeTopPrel_L[loopIndex], self.N_Demand_L[loopIndex] - (self.N_PlantUptakeTopPrel_L[loopIndex] + self.N_PlantUptakeSubPrel_L[loopIndex])), 0)
            # self.report(self.N_PlantUptakeTopPost_L[loopIndex], "t_NUpPoT")
            self.N_PlantUptakeSubPost_L[loopIndex] = min(self.N_Demand_L[loopIndex] - (self.N_PlantUptakeTopPrel_L[loopIndex] + self.N_PlantUptakeSubPrel_L[loopIndex] + self.N_PlantUptakeTopPost_L[loopIndex]), self.N_PlantAvSub_L[loopIndex] - self.N_PlantUptakeSubPrel_L[loopIndex])
            # self.report(self.N_PlantUptakeSubPost_L[loopIndex], "t_NUpPoS")
            self.N_PlantUptakeTop_L[loopIndex] = max(0, self.N_PlantUptakeTopPrel_L[loopIndex] + self.N_PlantUptakeTopPost_L[loopIndex])
            self.N_PlantUptakeSub_L[loopIndex] = max(0, ifthenelse(self.rootSysDepthSub_L[loopIndex] == 0, 0, self.N_PlantUptakeSubPrel_L[loopIndex] + self.N_PlantUptakeSubPost_L[loopIndex]))
            # self.report(self.N_PlantUptakeSub_L[loopIndex], "t_NUpS"  + loop_index_string(loopIndex))

            self.N_PlantUptake_L[loopIndex] = max(0, self.dWnlv_L[loopIndex] * self.NTar_lv_L[loopIndex] + (self.dWnrtTop_L[loopIndex] + self.dWnrtSub_L[loopIndex]) * self.NTar_rt_L[loopIndex] + self.dWnst_L[loopIndex] * self.NTar_st_L[loopIndex] + self.dWnso_L[loopIndex] * self.NTar_so_L[loopIndex])  # [Mg/ha]
            self.N_PlantUpCum_L[loopIndex] = self.N_PlantUpCum_L[loopIndex] + self.N_PlantUptake_L[loopIndex]
            # self.N_PlantUpCumTot_L[loopIndex] = maptotal(self.N_PlantUpCum_L[loopIndex])/10000 * self.pixelsize # [Mg]

            self.P_PlantUptakeTopPrel_L[loopIndex] = ifthenelse(self.P_Demand_L[loopIndex] >= self.P_PlantAvStocks_L[loopIndex], self.P_PlantAvTop_L[loopIndex], min(self.P_Demand_L[loopIndex], self.P_PlantAvTop_L[loopIndex], self.P_PlantAvStocks_L[loopIndex] / 2. * self.rootWeightPTop_L[loopIndex]))
            # self.report(self.P_PlantUptakeTopPrel_L[loopIndex], "t_PUpPrT")
            self.P_PlantUptakeSubPrel_L[loopIndex] = ifthenelse(self.rootSysDepthSub_L[loopIndex] == 0, 0,
            ifthenelse(self.P_Demand_L[loopIndex] >= self.P_PlantAvStocks_L[loopIndex], self.P_PlantAvSub_L[loopIndex], min(self.P_Demand_L[loopIndex] - self.P_PlantUptakeTopPrel_L[loopIndex], self.P_PlantAvSub_L[loopIndex], self.P_PlantAvStocks_L[loopIndex] / 2. * self.rootWeightPSub_L[loopIndex], max(0, self.P_Demand_L[loopIndex] - self.P_PlantAvStocks_L[loopIndex] / 2. * self.rootWeightPSub_L[loopIndex]))))
            # self.report(self.P_PlantUptakeSubPrel_L[loopIndex], "t_PUpPrS")
            self.P_PlantUptakeTopPost_L[loopIndex] = ifthenelse(self.P_PlantUptakeTopPrel_L[loopIndex] + self.P_PlantUptakeSubPrel_L[loopIndex] < self.P_Demand_L[loopIndex], min(self.P_PlantAvTop_L[loopIndex] - self.P_PlantUptakeTopPrel_L[loopIndex], self.P_Demand_L[loopIndex] - (self.P_PlantUptakeTopPrel_L[loopIndex] + self.P_PlantUptakeSubPrel_L[loopIndex])), 0)
            
            self.P_PlantUptakeSubPost_L[loopIndex] = ifthenelse(self.rootSysDepthSub_L[loopIndex] == 0, 0,
            min(self.P_Demand_L[loopIndex] - (self.P_PlantUptakeTopPrel_L[loopIndex] + self.P_PlantUptakeSubPrel_L[loopIndex] + self.P_PlantUptakeTopPost_L[loopIndex]), self.P_PlantAvSub_L[loopIndex] - self.P_PlantUptakeSubPrel_L[loopIndex]))
            
            self.P_PlantUptakeTop_L[loopIndex] = self.P_PlantUptakeTopPrel_L[loopIndex] + self.P_PlantUptakeTopPost_L[loopIndex]
            # self.report(self.P_PlantUptakeTop_L[loopIndex], "pplut" + loopIndex)
            self.P_PlantUptakeSub_L[loopIndex] = self.P_PlantUptakeSubPrel_L[loopIndex] + self.P_PlantUptakeSubPost_L[loopIndex]
            # self.report(self.P_PlantUptakeSub_L[loopIndex], "pplus" + loopIndex)

            self.P_PlantUptake_L[loopIndex] = max(0, self.dWnlv_L[loopIndex] * self.PTar_lv_L[loopIndex] + (self.dWnrtTop_L[loopIndex] + self.dWnrtSub_L[loopIndex]) * self.PTar_rt_L[loopIndex] + self.dWnst_L[loopIndex] * self.PTar_st_L[loopIndex] + self.dWnso_L[loopIndex] * self.PTar_so_L[loopIndex])  # [Mg/ha]
            # self.P_PlantUpCum_L[loopIndex] = self.P_PlantUpCum_L[loopIndex] + self.P_PlantUptake_L[loopIndex]
            # self.P_PlantUpCumTot_L[loopIndex] = maptotal(self.P_PlantUpCum_L[loopIndex])/10000 * self.pixelsize # [Mg]

            self.K_PlantUptakeTopPrel_L[loopIndex] = ifthenelse(self.K_Demand_L[loopIndex] >= self.K_PlantAvStocks_L[loopIndex], self.K_PlantAvTop_L[loopIndex], min(self.K_Demand_L[loopIndex], self.K_PlantAvTop_L[loopIndex], self.K_PlantAvStocks_L[loopIndex] / 2. * self.rootWeightKTop_L[loopIndex]))
            # self.report(self.K_PlantUptakeTopPrel_L[loopIndex], "t_KUpPrT")
            self.K_PlantUptakeSubPrel_L[loopIndex] = ifthenelse(self.rootSysDepthSub_L[loopIndex] == 0, 0,
            ifthenelse(self.K_Demand_L[loopIndex] >= self.K_PlantAvStocks_L[loopIndex], self.K_PlantAvSub_L[loopIndex], min(self.K_Demand_L[loopIndex] - self.K_PlantUptakeTopPrel_L[loopIndex], self.K_PlantAvSub_L[loopIndex], self.K_PlantAvStocks_L[loopIndex] / 2. * self.rootWeightKSub_L[loopIndex], max(0, self.K_Demand_L[loopIndex] - self.K_PlantAvStocks_L[loopIndex] / 2. * self.rootWeightKSub_L[loopIndex]))))

            self.K_PlantUptakeTopPost_L[loopIndex] = ifthenelse(self.K_PlantUptakeTopPrel_L[loopIndex] + self.K_PlantUptakeSubPrel_L[loopIndex] < self.K_Demand_L[loopIndex], min(self.K_PlantAvTop_L[loopIndex] - self.K_PlantUptakeTopPrel_L[loopIndex], self.K_Demand_L[loopIndex] - (self.K_PlantUptakeTopPrel_L[loopIndex] + self.K_PlantUptakeSubPrel_L[loopIndex])), 0)

            self.K_PlantUptakeSubPost_L[loopIndex] = ifthenelse(self.rootSysDepthSub_L[loopIndex] == 0, 0,
            min(self.K_Demand_L[loopIndex] - (self.K_PlantUptakeTopPrel_L[loopIndex] + self.K_PlantUptakeSubPrel_L[loopIndex] + self.K_PlantUptakeTopPost_L[loopIndex]), self.K_PlantAvSub_L[loopIndex] - self.K_PlantUptakeSubPrel_L[loopIndex]))

            self.K_PlantUptakeTop_L[loopIndex] = self.K_PlantUptakeTopPrel_L[loopIndex] + self.K_PlantUptakeTopPost_L[loopIndex]
            self.K_PlantUptakeSub_L[loopIndex] = self.K_PlantUptakeSubPrel_L[loopIndex] + self.K_PlantUptakeSubPost_L[loopIndex]
            # self.report(self.K_PlantUptakeSub_L[loopIndex], "KUpS" + loop_index_string(loopIndex))

            self.K_PlantUptake_L[loopIndex] = max(0, self.dWnlv_L[loopIndex] * self.KTar_lv_L[loopIndex] + (self.dWnrtTop_L[loopIndex] + self.dWnrtSub_L[loopIndex]) * self.KTar_rt_L[loopIndex] + self.dWnst_L[loopIndex] * self.KTar_st_L[loopIndex] + self.dWnso_L[loopIndex] * self.KTar_so_L[loopIndex])  # [Mg/ha]
            # self.K_PlantUpCum_L[loopIndex] = self.K_PlantUpCum_L[loopIndex] + self.K_PlantUptake_L[loopIndex]
            # self.K_PlantUpCumTot_L[loopIndex] = maptotal(self.K_PlantUpCum_L[loopIndex])/10000 * self.pixelsize # [Mg]

            # ---------------------------------------------------------------------
            # ------ Agronomic yield  ---------------------------------------------
            # ---------------------------------------------------------------------
            self.Forage_L[loopIndex] = ifthenelse(pcror(self.JulianDay == self.PruneDay1_L[loopIndex], self.JulianDay == self.PruneDay2_L[loopIndex]), self.PrunedLeavesExported_L[loopIndex] + self.PrunedStemsExported_L[loopIndex],
            ifthenelse(pcrand(self.Annual_L[loopIndex] != 0, self.D_L[loopIndex] < 2), 0, self.Wst_L[loopIndex] * self.FodderIndex_st_L[loopIndex] + self.Wlv_L[loopIndex] * self.FodderIndex_lv_L[loopIndex]))  # [Mg/ha]
            # self.report(self.Forage_L[loopIndex], "fodd" + loop_index_string(loopIndex))

            # §§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§
            # §§§§§§ BURNING §§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§
            # §§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§
            # ------ C burned -------------------------------------------------------------------------------
            # Dieser Teil muss noch geloopt bleiben, weil sonst die NPK-Gehalte nach Menge UND CN-Verhältnis gewichtet werden müssen
            self.Recollect_SurfMetabC_L[loopIndex] = ifthenelse(pcrand(self.VegPer_L[loopIndex] == 0, pcrand(self.Collect_L[loopIndex] == 1, self.JulianDay == self.CollectDay_L[loopIndex])), self.SurfLitterMetab_C_L[loopIndex] * self.RatioCollected_L[loopIndex], 0)
            # self.report(self.Recollect_SurfMetabC_L[loopIndex] , "relcm" + loop_index_string(loopIndex))

            self.Recollect_SurfStrucC_L[loopIndex] = ifthenelse(pcrand(self.VegPer_L[loopIndex] == 0, pcrand(self.Collect_L[loopIndex] == 1, self.JulianDay == self.CollectDay_L[loopIndex])), self.SurfLitterStruc_C_L[loopIndex] * self.RatioCollected_L[loopIndex], 0)
            # self.report(self.Recollect_SurfStrucC_L, "recls" + loop_index_string(loopIndex))
            # self.Recollect_SurfMetabC = ifthenelse(pcrand(self.VegPerSum == 0, pcrand(self.Collect_L[loopIndex] == 1, self.JulianDay == self.CollectDay_L[loopIndex])), max(0, min(self.SurfLitterMetab_C_L[loopIndex], self.RatioCollected_L[loopIndex] * (1 - self.RatioStrucInCollected) * (self.SurfLitterMetab_C_L[loopIndex] + self.SurfLitterStruc_C_L[loopIndex]))), 0)
            # self.Recollect_SurfStrucC = ifthenelse(pcrand(self.VegPerSum == 0, pcrand(self.Collect_L[loopIndex] == 1, self.JulianDay == self.CollectDay_L[loopIndex])), max(0, min(self.SurfLitterStruc_C_L[loopIndex], self.RatioCollected_L[loopIndex] * self.RatioStrucInCollected * (self.SurfLitterMetab_C_L[loopIndex] + self.SurfLitterStruc_C_L[loopIndex]))), 0)
            self.Burn_SurfMetabC_L[loopIndex] = ifthenelse(pcrand(self.VegPer_L[loopIndex] == 0, self.JulianDay == self.BurnDay_L[loopIndex]), max(0, self.SurfLitterMetab_C_L[loopIndex] * self.BurnEfficacy_L[loopIndex]), 0)
            # self.report(self.Burn_SurfMetabC, "burnSMC")
            self.Burn_SurfStrucC_L[loopIndex] = ifthenelse(pcrand(self.VegPer_L[loopIndex], self.JulianDay == self.BurnDay_L[loopIndex]), max(0, self.SurfLitterStruc_C_L[loopIndex] * self.BurnEfficacy_L[loopIndex]), 0)
            # self.report(self.Burn_SurfStrucC, "burnSSC")
            # self.Burn_SurfMetabC = ifthenelse(pcrand(self.VegPerSum == 0, self.JulianDay == self.BurnDay_L[loopIndex]), max(0, min(self.SurfLitterMetab_C_L[loopIndex], (self.SurfLitterMetab_C_L[loopIndex] + self.SurfLitterStruc_C_L[loopIndex] - self.Recollect_SurfMetabC - self.Recollect_SurfStrucC) * self.BurnEfficacy_L[loopIndex])), 0)
            # self.Burn_SurfStrucC = ifthenelse(pcrand(self.VegPerSum == 0, self.JulianDay == self.BurnDay_L[loopIndex]), max(0, min(self.SurfLitterMetab_C_L[loopIndex], (self.SurfLitterMetab_C_L[loopIndex] + self.SurfLitterStruc_C_L[loopIndex] - self.Recollect_SurfMetabC - self.Recollect_SurfStrucC) * self.BurnEfficacy_L[loopIndex] - self.Burn_SurfMetabC)), 0)

            # Hier muss bei unterschiedlichen CN-Verhältnissen mit Gewichtung der litter-Mengen aufaddiert werden
            self.Recollect_SurfMetabN_L[loopIndex] = self.Recollect_SurfMetabC_L[loopIndex] / self.CN_SurfLitterMetab_L[loopIndex]
            self.Recollect_SurfStrucN_L[loopIndex] = self.Recollect_SurfStrucC_L[loopIndex] / self.CN_Struc
            self.Burn_SurfMetabN_L[loopIndex] = self.Burn_SurfMetabC_L[loopIndex] / self.CN_SurfLitterMetab_L[loopIndex]
            self.Burn_SurfStrucN_L[loopIndex] = self.Burn_SurfStrucC_L[loopIndex] / self.CN_Struc

            # ------ P balance
            self.Recollect_SurfMetabP_L[loopIndex] = self.Recollect_SurfMetabC_L[loopIndex] / self.CP_SurfLitterMetab_L[loopIndex]
            self.Recollect_SurfStrucP_L[loopIndex] = self.Recollect_SurfStrucC_L[loopIndex] / self.CP_Struc
            self.Burn_SurfMetabP_L[loopIndex] = self.Burn_SurfMetabC_L[loopIndex] / self.CP_SurfLitterMetab_L[loopIndex]
            self.Burn_SurfStrucP_L[loopIndex] = self.Burn_SurfStrucC_L[loopIndex] / self.CP_Struc
            # ------ K balance
            self.Recollect_SurfStrucK_L[loopIndex] = self.Recollect_SurfStrucC_L[loopIndex] / 0.42 * self.KTar_st_L[loopIndex]
            self.Burn_SurfStrucK_L[loopIndex] = self.Burn_SurfStrucC_L[loopIndex] / 0.42 * self.KTar_st_L[loopIndex]

            # ------ Looped components for following CNPK exports section -----------------------------
            self.N_in_Harvest_L[loopIndex] = self.Yield_L[loopIndex] * self.NTar_so_L[loopIndex]
            self.N_in_Forage_L[loopIndex] = (self.PrunedStemsExported_L[loopIndex] + self.Wst_L[loopIndex] * self.FodderIndex_st_L[loopIndex]) * self.NTar_st_L[loopIndex] + (self.PrunedLeavesExported_L[loopIndex] + self.Wlv_L[loopIndex] * self.FodderIndex_lv_L[loopIndex]) * self.NTar_lv_L[loopIndex]  # [Mg/ha]
            self.P_in_Harvest_L[loopIndex] = self.Yield_L[loopIndex] * self.PTar_so_L[loopIndex]
            self.P_in_Forage_L[loopIndex] = (self.PrunedStemsExported_L[loopIndex] + self.Wst_L[loopIndex] * self.FodderIndex_st_L[loopIndex]) * self.PTar_st_L[loopIndex] + (self.PrunedLeavesExported_L[loopIndex] + self.Wlv_L[loopIndex] * self.FodderIndex_lv_L[loopIndex]) * self.PTar_lv_L[loopIndex]  # [Mg/ha]
            self.K_in_Harvest_L[loopIndex] = self.Yield_L[loopIndex] * self.KTar_so_L[loopIndex]
            self.K_in_Forage_L[loopIndex] = (self.PrunedStemsExported_L[loopIndex] + self.Wst_L[loopIndex] * self.FodderIndex_st_L[loopIndex]) * self.KTar_st_L[loopIndex] + (self.PrunedLeavesExported_L[loopIndex] + self.Wlv_L[loopIndex] * self.FodderIndex_lv_L[loopIndex]) * self.KTar_lv_L[loopIndex]  # [Mg/ha]

        # Add up list values of some parameters that need to be merged here
        if self.IntercropModuleOn == 1:

            # Calculate width of rectangular block of SpB in between two rows of SpA (note: Block width depends on radius and is thus dynamic)
            self.widthSpBZone = self.RowDistance_L[SC] - 2 * self.interSpeciesDist + 2 * self.CrownRadius_L[IC]  # [m]
            # self.report(self.widthSpBZone, "widthB")

            # Calculate area in block B that is not under canopies of SpA: Area of block B - canopy segment SpA covering block B * number of SpA in a row * number of SpA rows per ha
            self.unshadedAreaBySpA = max(0, (self.widthSpBZone * 100.\
            - 2. * self.canOverlapSegAreaRows_L[SC] * (100. / self.RowDistanceWithin_L[SC])) * (100. / self.RowDistance_L[SC]) / 10000.)  # []
            # self.report(self.unshadedAreaBySpA, "unshadA")

            # Cover of SpB in the area not shaded by SpA
            self.Canopy_coverSpB_unshaded = min(1, self.canopyCover_L[IC] * self.unshadedAreaBySpA)  # []
            # self.report(self.Canopy_coverSpB_unshaded, "CanCovB")

            # Add up cover of SpA and - in the block not shaded by SpA - of SpB
            self.canopyCover = min(1, ifthenelse(self.LC_IC_bool == 0, self.canopyCover_L[SC], self.canopyCover_L[SC] + self.Canopy_coverSpB_unshaded))  # []
            # self.report(self.canopyCover, "CanCovT")

            self.Recollect_SurfMetabC = self.Recollect_SurfMetabC_L[SC] + ifthenelse(self.LC_IC_bool != 0, self.Recollect_SurfMetabC_L[IC], 0)
            self.Burn_SurfStrucC = self.Burn_SurfStrucC_L[SC] + ifthenelse(self.LC_IC_bool != 0, self.Burn_SurfStrucC_L[IC], 0)
            self.Recollect_SurfStrucC = self.Recollect_SurfStrucC_L[SC] + ifthenelse(self.LC_IC_bool != 0, self.Recollect_SurfStrucC_L[IC], 0)
            self.Burn_SurfMetabC = self.Burn_SurfMetabC_L[SC] + ifthenelse(self.LC_IC_bool != 0, self.Burn_SurfMetabC_L[IC], 0)
            self.Burn_SurfMetabN = self.Burn_SurfMetabN_L[SC] + ifthenelse(self.LC_IC_bool != 0, self.Burn_SurfMetabN_L[IC], 0)
            self.Burn_SurfStrucN = self.Burn_SurfStrucN_L[SC] + ifthenelse(self.LC_IC_bool != 0, self.Burn_SurfStrucN_L[IC], 0)
            self.Burn_SurfMetabP = self.Burn_SurfMetabP_L[SC] + ifthenelse(self.LC_IC_bool != 0, self.Burn_SurfMetabP_L[IC], 0)
            self.Burn_SurfStrucP = self.Burn_SurfStrucP_L[SC] + ifthenelse(self.LC_IC_bool != 0, self.Burn_SurfStrucP_L[IC], 0)
            self.Burn_SurfStrucK = self.Burn_SurfStrucK_L[SC] + ifthenelse(self.LC_IC_bool != 0, self.Burn_SurfStrucK_L[IC], 0)
            # §§§§§§ Exports of harvested and fodder biomass C, N, P, K §§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§
            self.C_in_Harvest = self.Yield_L[SC] + ifthenelse(self.LC_IC_bool != 0, self.Yield_L[IC] * 0.42, 0)  # [Mg/ha]
            self.C_in_Forage = self.Forage_L[SC] + ifthenelse(self.LC_IC_bool != 0, self.Forage_L[IC] * 0.42, 0)  # [Mg/ha]
            self.N_in_Harvest = self.N_in_Harvest_L[SC] + ifthenelse(self.LC_IC_bool != 0, self.N_in_Harvest_L[IC], 0)  # [Mg/ha]
            self.N_in_Forage = self.N_in_Forage_L[SC] + ifthenelse(self.LC_IC_bool != 0, self.N_in_Forage_L[IC], 0)
            # self.N_in_Forage_L[loopIndex] = self.Wst_L[loopIndex] * self.FodderIndex_st_L[loopIndex] * self.NTar_st_L[loopIndex] + self.Wlv_L[loopIndex] * self.FodderIndex_lv_L[loopIndex] * self.NTar_lv_L[loopIndex]      # [Mg/ha]
            self.Recollect_SurfMetabN = self.Recollect_SurfMetabN_L[SC] + ifthenelse(self.LC_IC_bool != 0, self.Recollect_SurfMetabN_L[IC], 0)
            self.Recollect_SurfStrucN = self.Recollect_SurfStrucN_L[SC] + ifthenelse(self.LC_IC_bool != 0, self.Recollect_SurfStrucN_L[IC], 0)

            self.P_in_Harvest = self.P_in_Harvest_L[SC] + ifthenelse(self.LC_IC_bool != 0, self.P_in_Harvest_L[IC], 0)  # [Mg/ha]
            self.Recollect_SurfMetabP = self.Recollect_SurfMetabP_L[SC] + ifthenelse(self.LC_IC_bool != 0, self.Recollect_SurfMetabP_L[IC], 0)
            self.Recollect_SurfStrucP = self.Recollect_SurfStrucP_L[SC] + ifthenelse(self.LC_IC_bool != 0, self.Recollect_SurfStrucP_L[IC], 0)
            self.P_in_Forage = self.P_in_Forage_L[SC] + ifthenelse(self.LC_IC_bool != 0, self.P_in_Forage_L[IC], 0)  # [Mg/ha]

            self.K_in_Harvest = self.K_in_Harvest_L[SC] + ifthenelse(self.LC_IC_bool != 0, self.K_in_Harvest_L[IC], 0)  # [Mg/ha]
            self.K_in_Forage = self.K_in_Forage_L[SC] + ifthenelse(self.LC_IC_bool != 0, self.K_in_Forage_L[IC], 0)  # [Mg/ha]
            self.Recollect_SurfStrucK = self.Recollect_SurfStrucK_L[SC] + ifthenelse(self.LC_IC_bool != 0, self.Recollect_SurfStrucK_L[IC], 0)
            # self.report(self.Recollect_SurfStrucK, "recSK")
            self.AGB = self.AGB_L[SC] + ifthenelse(self.LC_IC_bool != 0, self.AGB_L[IC], 0)
 
        else:
            self.canopyCover = min(1, self.canopyCover_L[SC])
            # self.report(self.canopyCover, "CanCov")

            self.Recollect_SurfMetabC = self.Recollect_SurfMetabC_L[loopIndex]
            self.Burn_SurfStrucC = self.Burn_SurfStrucC_L[loopIndex]
            self.Recollect_SurfStrucC = self.Recollect_SurfStrucC_L[loopIndex]
            self.Burn_SurfMetabC = self.Burn_SurfMetabC_L[loopIndex]
            self.Burn_SurfMetabN = self.Burn_SurfMetabN_L[loopIndex]
            self.Burn_SurfStrucN = self.Burn_SurfStrucN_L[loopIndex]
            self.Burn_SurfMetabP = self.Burn_SurfMetabP_L[loopIndex]
            self.Burn_SurfStrucP = self.Burn_SurfStrucP_L[loopIndex]
            self.Burn_SurfStrucK = self.Burn_SurfStrucK_L[loopIndex]
            # §§§§§§ Exports of harvested and fodder biomass C, N, P, K §§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§
            self.C_in_Harvest = self.Yield_L[loopIndex] * 0.42  # [Mg/ha]
            self.C_in_Forage = self.Forage_L[loopIndex] * 0.42  # [Mg/ha]
            self.N_in_Harvest = self.N_in_Harvest_L[loopIndex]  # [Mg/ha]
            self.N_in_Forage = self.N_in_Forage_L[loopIndex]
            self.Recollect_SurfMetabN = self.Recollect_SurfMetabN_L[loopIndex]
            self.Recollect_SurfStrucN = self.Recollect_SurfStrucN_L[loopIndex]

            self.P_in_Harvest = self.P_in_Harvest_L[loopIndex]  # [Mg/ha]
            self.Recollect_SurfMetabP = self.Recollect_SurfMetabP_L[loopIndex]
            self.Recollect_SurfStrucP = self.Recollect_SurfStrucP_L[loopIndex]
            self.P_in_Forage = self.P_in_Forage_L[loopIndex]  # [Mg/ha]

            self.K_in_Harvest = self.K_in_Harvest_L[loopIndex]  # [Mg/ha]
            self.K_in_Forage = self.K_in_Forage_L[loopIndex]  # [Mg/ha]
            self.Recollect_SurfStrucK = self.Recollect_SurfStrucK_L[loopIndex]
            self.AGB = self.AGB_L[loopIndex]
        # self.report(self.AGB, "agb")    
        # §§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§
        # §§§§§§ Exports of harvested and fodder biomass C, N, P, K §§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§
        # §§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§
        self.C_Exported = self.C_in_Harvest + self.C_in_Forage + self.Recollect_SurfMetabC + self.Recollect_SurfStrucC  # [Mg/ha]
        self.N_Exported = self.N_in_Harvest + self.N_in_Forage + self.Recollect_SurfMetabN + self.Recollect_SurfStrucN  # [Mg/ha]
        self.N_ExportedTot = maptotal(self.N_Exported) / 10000. * self.pixelsize  # [Mg]
        self.N_Exported_Cum = self.N_Exported_Cum + self.N_Exported
        # self.report(self.N_Exported_Cum, "NExpC")
        self.P_Exported = self.P_in_Harvest + self.P_in_Forage + self.Recollect_SurfMetabP + self.Recollect_SurfStrucP  # [Mg/ha]
        self.P_ExportedTot = maptotal(self.P_Exported) / 10000. * self.pixelsize  # [Mg]
        self.P_Exported_Cum = self.P_Exported_Cum + self.P_Exported
        # self.report(self.P_Exported_Cum, "PExpC")
        self.K_Exported = self.K_in_Harvest + self.K_in_Forage + self.Recollect_SurfStrucK  # [Mg/ha]
        self.K_ExportedTot = maptotal(self.K_Exported) / 10000. * self.pixelsize  # [Mg]
        self.K_Exported_Cum = self.K_Exported_Cum + self.K_Exported
        # self.report(self.K_Exported_Cum, "KExpC")

        # Some calculations following the previous sections, where [SC] and [IC] were added up
        self.C2Air = self.Burn_SurfMetabC + self.Burn_SurfStrucC
            # self.report(self.C2Air, "c2air")
        self.N_Ash = (self.Burn_SurfMetabN + self.Burn_SurfStrucN) * self.N_Burn2Ash  # [Mg/ha]
        self.N_Ash_Cum = self.N_Ash_Cum + self.N_Ash
        self.N2Air = (self.Burn_SurfMetabN + self.Burn_SurfStrucN) * (1 - self.N_Burn2Ash)  # [Mg/ha]
        self.N2Air_Cum = self.N2Air_Cum + self.N2Air
        self.P_Ash = (self.Burn_SurfMetabP + self.Burn_SurfStrucP) * self.P_Burn2Ash  # [Mg/ha]
        self.P2Air = (self.Burn_SurfMetabP + self.Burn_SurfStrucP) * (1 - self.P_Burn2Ash)  # [Mg/ha]
        self.P2Air_Cum = self.P2Air_Cum + self.P2Air
        self.K_Ash = self.Burn_SurfStrucK * self.K_Burn2Ash  # [Mg/ha]
        self.K2Air = self.Burn_SurfStrucK * (1 - self.K_Burn2Ash)  # [Mg/ha]
        self.K2Air_Cum = self.K2Air_Cum + self.K2Air

        # §§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§
        # §§§§§§ PLANT LITTER §§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§
        # §§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§
        # ------ Temperature and water regime curves for decomposition    ---------------------------

        self.TempLimTop = ifthenelse(self.TopSDepth == 0, self.TempLimSub, 1.026 * exp(-0.5 * ((self.SoilTTop - 31.5) / 8.871) ** 2.))  # []
        # self.report(self.TempLimTop, "TempLmT")
        # self.report(self.TopWat, "TPW")
        self.WatLimTop = ifthenelse(pcror(self.TopSDepth == 0, self.FCTop == 0), self.WatLimSub, ifthenelse(exp(-6 * self.TopWat / self.FCTop) == -0.25, 0, 1 / (1. + 4 * exp(-6 * self.TopWat / self.FCTop))))  # []
        # self.report(self.WatLimTop, "WatLimT")
        # ------------------------------------------------------------------------------
        self.PlantDeath_L[loopIndex] = ifthenelse(pcrand(self.Wreserves_L[loopIndex] < self.ReserveCrit_L[loopIndex], self.LAItot_L[loopIndex] <= 0.001), scalar(1), 0)
        self.VegPer_L[loopIndex] = ifthenelse(self.PlantDeath_L[loopIndex] == 1, 0, self.VegPer_L[loopIndex])

        # ------ Surface litter inputs (flows), structural and metabolic  --------------
        for loopIndex in range(self.IC_rounds):
            # print("read IC litter block, round %d" % (loopIndex + 1))

            self.LeafLitterIn_DM_L[loopIndex] = max(0, self.dWDlv_L[loopIndex] \
            + ifthenelse(pcror(self.PlantDeath_L[loopIndex] == 1, \
            pcrand(self.Annual_L[loopIndex] != 0, self.D_L[loopIndex] >= 2)), \
            self.Wlv_L[loopIndex] * (1 - self.FodderIndex_lv_L[loopIndex]), 0))  # [Mg/ha]

            self.LeafLitterIn_C_L[loopIndex] = self.LeafLitterIn_DM_L[loopIndex] * 0.42  # [Mg/ha]
            self.LeafLitterIn_N_L[loopIndex] = self.LeafLitterIn_DM_L[loopIndex] * self.NTar_lv_L[loopIndex]  # [Mg/ha]#2
            self.LeafLitterMetab_Share_L[loopIndex] = max(0, min(1, 0.85 - 0.018 * self.Leaf_Lignin_L[loopIndex] / self.NTar_lv_L[loopIndex]))  # []
            self.LeafLitterMetabIn_C_L[loopIndex] = self.LeafLitterIn_C_L[loopIndex] * self.LeafLitterMetab_Share_L[loopIndex]  # [Mg/ha]
            self.LeafLitterStrucIn_C_L[loopIndex] = max(0, self.LeafLitterIn_C_L[loopIndex] - self.LeafLitterMetabIn_C_L[loopIndex])  # [Mg/ha]
            self.LeafLitterStrucIn_N_L[loopIndex] = self.LeafLitterStrucIn_C_L[loopIndex] / self.CN_Struc  # [Mg/ha]
            self.LeafLitterMetabIn_N_L[loopIndex] = max(0, self.LeafLitterIn_N_L[loopIndex] - self.LeafLitterStrucIn_N_L[loopIndex])  # [Mg/ha]
            self.CN_LeafLitterMetab_L[loopIndex] = ifthenelse(self.LeafLitterMetabIn_N_L[loopIndex] == 0, 80, self.LeafLitterMetabIn_C_L[loopIndex] / self.LeafLitterMetabIn_N_L[loopIndex])
            # self.report(self.CN_LeafLitterMetab_L[loopIndex], "CNLLiMt")
            self.LeafLitterIn_P_L[loopIndex] = self.LeafLitterIn_DM_L[loopIndex] * self.PTar_lv_L[loopIndex]  # [Mg/ha]
            self.LeafLitterStrucIn_P_L[loopIndex] = self.LeafLitterIn_C_L[loopIndex] / self.CP_Struc
            self.LeafLitterMetabIn_P_L[loopIndex] = max(0, self.LeafLitterIn_P_L[loopIndex] - self.LeafLitterStrucIn_P_L[loopIndex])
            self.LeafLitterMetabIn_K_L[loopIndex] = self.LeafLitterIn_DM_L[loopIndex] * self.KTar_lv_L[loopIndex]  # [Mg/ha] all K is metabolic


            self.StemLitterIn_DM_L[loopIndex] = max(0, self.dWDst_L[loopIndex] \
            + ifthenelse(pcror(self.PlantDeath_L[loopIndex] == 1, \
            pcrand(self.Annual_L[loopIndex] != 0, self.D_L[loopIndex] >= 2)),\
            self.Wst_L[loopIndex] * (1 - self.FodderIndex_st_L[loopIndex]), 0))  # [Mg/ha]
            
            self.StemLitterIn_C_L[loopIndex] = self.StemLitterIn_DM_L[loopIndex] * 0.42  # [Mg/ha]
            self.StemLitterIn_N_L[loopIndex] = self.StemLitterIn_DM_L[loopIndex] * self.NTar_st_L[loopIndex]  # [Mg/ha]
            self.StemLitterMetab_Share_L[loopIndex] = max(0, min(1, 0.85 - 0.018 * self.Stem_Lignin_L[loopIndex] / self.NTar_st_L[loopIndex]))  # []
            self.StemLitterMetabIn_C_L[loopIndex] = self.StemLitterIn_C_L[loopIndex] * self.StemLitterMetab_Share_L[loopIndex]  # [Mg/ha]
            self.StemLitterStrucIn_C_L[loopIndex] = max(0, self.StemLitterIn_C_L[loopIndex] - self.StemLitterMetabIn_C_L[loopIndex])  # [Mg/ha]
            self.StemLitterStrucIn_N_L[loopIndex] = self.StemLitterStrucIn_C_L[loopIndex] / self.CN_Struc  # [Mg/ha]
            self.StemLitterMetabIn_N_L[loopIndex] = max(0, self.StemLitterIn_N_L[loopIndex] - self.StemLitterStrucIn_N_L[loopIndex])  # [Mg/ha]
            self.CN_StemLitterMetab_L[loopIndex] = ifthenelse(self.StemLitterMetabIn_N_L[loopIndex] == 0, 80, self.StemLitterMetabIn_C_L[loopIndex] / self.StemLitterMetabIn_N_L[loopIndex])  # [], 80 is an estimate
            self.StemLitterIn_P_L[loopIndex] = self.StemLitterIn_DM_L[loopIndex] * self.PTar_st_L[loopIndex]  # [Mg/ha]
            self.StemLitterStrucIn_P_L[loopIndex] = self.StemLitterStrucIn_C_L[loopIndex] / self.CP_Struc  # [Mg/ha]
            self.StemLitterMetabIn_P_L[loopIndex] = max(0, self.StemLitterIn_P_L[loopIndex] - self.StemLitterStrucIn_P_L[loopIndex])  # [Mg/ha]
            # self.report(self.StemLitterMetabIn_P_L[loopIndex], "stlmp")
            self.StemLitterMetabIn_K_L[loopIndex] = self.StemLitterIn_DM_L[loopIndex] * self.KTar_st_L[loopIndex]  # [Mg/ha]

            # ------ Storage litter --------------------
            self.StorageLitterIn_DM_L[loopIndex] = max(0, self.dWDso_L[loopIndex] \
            + ifthenelse(pcror(self.PlantDeath_L[loopIndex] == 1, \
            pcrand(self.Annual_L[loopIndex] != 0, self.D_L[loopIndex] >= 2)),\
            self.Wso_L[loopIndex] * (1 - self.FodderIndex_so_L[loopIndex]), 0))  # [Mg/ha]

            self.StorageLitterIn_C_L[loopIndex] = self.StorageLitterIn_DM_L[loopIndex] * 0.42  # [Mg/ha]
            self.StorageLitterIn_N_L[loopIndex] = self.StorageLitterIn_DM_L[loopIndex] * self.NTar_so_L[loopIndex]  # [Mg/ha]
            self.StorageLitterMetab_Share_L[loopIndex] = max(0, min(1, 0.85 - 0.018 * self.Storage_Lignin_L[loopIndex] / self.NTar_so_L[loopIndex]))  # []
            self.StorageLitterMetabIn_C_L[loopIndex] = self.StorageLitterIn_C_L[loopIndex] * self.StorageLitterMetab_Share_L[loopIndex]  # [Mg/ha]
            self.StorageLitterStrucIn_C_L[loopIndex] = max(0, self.StorageLitterIn_C_L[loopIndex] - self.StorageLitterMetabIn_C_L[loopIndex])  # [Mg/ha]
            self.StorageLitterStrucIn_N_L[loopIndex] = self.StorageLitterStrucIn_C_L[loopIndex] / self.CN_Struc  # [Mg/ha]
            self.StorageLitterMetabIn_N_L[loopIndex] = max(0, self.StorageLitterIn_N_L[loopIndex] - self.StorageLitterStrucIn_N_L[loopIndex])  # [Mg/ha]
            self.CN_StorageLitterMetab_L[loopIndex] = ifthenelse(self.StorageLitterMetabIn_N_L[loopIndex] == 0, 80, self.StorageLitterMetabIn_C_L[loopIndex] / self.StorageLitterMetabIn_N_L[loopIndex])  # [], 80 is an estimate
            self.StorageLitterIn_P_L[loopIndex] = self.StorageLitterIn_DM_L[loopIndex] * self.PTar_so_L[loopIndex]  # [Mg/ha]
            self.StorageLitterStrucIn_P_L[loopIndex] = self.StorageLitterStrucIn_C_L[loopIndex] / self.CP_Struc  # [Mg/ha]
            self.StorageLitterMetabIn_P_L[loopIndex] = max(0, self.StorageLitterIn_P_L[loopIndex] - self.StorageLitterStrucIn_P_L[loopIndex])  # [Mg/ha]
            self.StorageLitterMetabIn_K_L[loopIndex] = self.StorageLitterIn_DM_L[loopIndex] * self.KTar_so_L[loopIndex]  # [Mg/ha]

            self.AbovegroundLitterIn_C_L[loopIndex] = self.StemLitterIn_C_L[loopIndex] + self.LeafLitterIn_C_L[loopIndex] + self.StorageLitterIn_C_L[loopIndex]  # [Mg/ha]
            
            # ------ Surface litter transformations (flows), metabolic    ------------------------
            self.SurfLitterMetabResp_C_L[loopIndex] = ifthenelse(self.CN_SurfLitterMetab_L[loopIndex] > 1.75 * self.CNtarget_Metab, 0,
            self.SurfLitterMetab_C_L[loopIndex] * self.k_SurfLitterMetab * self.TempLimTop * self.WatLimTop * self.RespFracGeneral)  # [Mg/ha]
            self.SurfLitterMetab2Active_C_L[loopIndex] = ifthenelse(self.CN_SurfLitterMetab_L[loopIndex] > 1.75 * self.CNtarget_Metab, 0,
            self.SurfLitterMetab_C_L[loopIndex] * self.k_SurfLitterMetab * self.TempLimTop * self.WatLimTop * (1 - self.RespFracGeneral))  # [Mg/ha]
            self.SurfLitterMetab2Active_Nrel_L[loopIndex] = (self.SurfLitterMetab2Active_C_L[loopIndex] + self.SurfLitterMetabResp_C_L[loopIndex]) / self.CN_SurfLitterMetab_L[loopIndex]  # [Mg/ha]
            self.SurfLitterMetab2Active_Nreq_L[loopIndex] = self.SurfLitterMetab2Active_C_L[loopIndex] / self.CN_Active  # [Mg/ha]
            self.N_MI_1_L[loopIndex] = self.SurfLitterMetab2Active_Nrel_L[loopIndex] - self.SurfLitterMetab2Active_Nreq_L[loopIndex]  # [Mg/ha]
            self.SurfLitterMetab2Active_Prel_L[loopIndex] = (self.SurfLitterMetab2Active_C_L[loopIndex] + self.SurfLitterMetabResp_C_L[loopIndex]) / self.CP_SurfLitterMetab_L[loopIndex]  # [Mg/ha]
            self.SurfLitterMetab2Active_Preq_L[loopIndex] = self.SurfLitterMetab2Active_C_L[loopIndex] / self.CP_Active  # [Mg/ha]
            self.P_MI_1_L[loopIndex] = self.SurfLitterMetab2Active_Prel_L[loopIndex] - self.SurfLitterMetab2Active_Preq_L[loopIndex]  # [Mg/ha]
            self.K_M_1_L[loopIndex] = self.SurfLitterMetab_K_L[loopIndex] * self.K_relrate  # [Mg/ha]

            # ------ Surface litter transformations, structural     -----------------------------------------------
            self.SurfLitterStrucResp2Active_C_L[loopIndex] = self.SurfLitterStruc_C_L[loopIndex] * self.k_SurfLitterStruc * self.TempLimTop * self.WatLimTop * self.RespFracSurfLitterStruc2Active  # [Mg/ha]
            self.SurfLitterStruc2Active_C_L[loopIndex] = self.SurfLitterStruc_C_L[loopIndex] * self.k_SurfLitterStruc * self.TempLimTop * self.WatLimTop * (1 - self.RespFracSurfLitterStruc2Active)  # [Mg/ha]
            self.SurfLitterStruc2Active_Nrel_L[loopIndex] = (self.SurfLitterStruc2Active_C_L[loopIndex] + self.SurfLitterStrucResp2Active_C_L[loopIndex]) / self.CN_Struc  # [Mg/ha]
            self.SurfLitterStruc2Active_Nreq_L[loopIndex] = self.SurfLitterStruc2Active_C_L[loopIndex] / self.CN_Active  # [Mg/ha]
            self.N_MI_2_L[loopIndex] = self.SurfLitterStruc2Active_Nrel_L[loopIndex] - self.SurfLitterStruc2Active_Nreq_L[loopIndex]  # [Mg/ha]
            self.SurfLitterStruc2Active_Prel_L[loopIndex] = (self.SurfLitterStruc2Active_C_L[loopIndex] + self.SurfLitterStrucResp2Active_C_L[loopIndex]) / self.CP_Struc  # [Mg/ha]
            self.SurfLitterStruc2Active_Preq_L[loopIndex] = self.SurfLitterStruc2Active_C_L[loopIndex] / self.CP_Active  # [Mg/ha]
            self.P_MI_2_L[loopIndex] = self.SurfLitterStruc2Active_Prel_L[loopIndex] - self.SurfLitterStruc2Active_Preq_L[loopIndex]  # [Mg/ha]
            self.SurfLitterStrucResp2Slow_C_L[loopIndex] = self.SurfLitterStruc_C_L[loopIndex] * self.k_SurfLitterStruc * self.TempLimTop * self.WatLimTop * self.RespFracLitterStruc2Slow  # [Mg/ha]
            self.SurfLitterStruc2Slow_C_L[loopIndex] = self.SurfLitterStruc_C_L[loopIndex] * self.k_SurfLitterStruc * self.TempLimTop * self.WatLimTop * (1 - self.RespFracLitterStruc2Slow)  # [Mg/ha]
            self.SurfLitterStruc2Slow_Nrel_L[loopIndex] = (self.SurfLitterStruc2Slow_C_L[loopIndex] + self.SurfLitterStrucResp2Slow_C_L[loopIndex]) / self.CN_Struc  # [Mg/ha]
            self.SurfLitterStruc2Slow_Nreq_L[loopIndex] = self.SurfLitterStruc2Slow_C_L[loopIndex] / self.CN_Slow  # [Mg/ha]
            self.N_MI_3_L[loopIndex] = self.SurfLitterStruc2Slow_Nrel_L[loopIndex] - self.SurfLitterStruc2Slow_Nreq_L[loopIndex]  # [Mg/ha]
            self.SurfLitterStruc2Slow_Prel_L[loopIndex] = (self.SurfLitterStruc2Slow_C_L[loopIndex] + self.SurfLitterStrucResp2Slow_C_L[loopIndex]) / self.CP_Struc
            self.SurfLitterStruc2Slow_Preq_L[loopIndex] = self.SurfLitterStruc2Slow_C_L[loopIndex] / self.CP_Slow
            self.P_MI_3_L[loopIndex] = self.SurfLitterStruc2Slow_Prel_L[loopIndex] - self.SurfLitterStruc2Slow_Preq_L[loopIndex]  # [Mg/ha]

            # ------ Surface litter balance (stocks), metabolic     ----------------------------------------
            # Ploughing always affects both intercropped plants in terms of litter input and bulk density. But litter inputs per SC and IC are accounted for separately in this statement  and added up later on
            # Sind self.SoilLitterMetab_C_Top_L[loopIndex] und Test1_L[loopIndex] gleich? Dann kann man if Plough != 0 bei allen weiteren rauslassen. Kann man nicht. Warum nicht?

            self.SoilLitterMetab_C_Top_L[loopIndex] = max(0, self.SoilLitterMetab_C_Top_L[loopIndex] + ifthenelse(pcrand(self.Plough_L[loopIndex] != 0,\
            pcror(self.JulianDay == self.PloughDay1_L[loopIndex], self.JulianDay == self.PloughDay2_L[loopIndex])), self.SurfLitterMetab_C_L[loopIndex], 0))
            # self.report(self.SoilLitterMetab_C_Top_L[loopIndex], "slmct" + loop_index_string(loopIndex))
            
            self.SurfLitterMetab_C_L[loopIndex] = ifthenelse(pcrand(self.Plough_L[loopIndex] != 0, pcror(self.JulianDay == self.PloughDay1_L[loopIndex], self.JulianDay == self.PloughDay2_L[loopIndex])), 0,
            max(0, self.ManureApp1_Metab_C_L[loopIndex] + self.ManureApp2_Metab_C_L[loopIndex] + self.ManureApp3_Metab_C_L[loopIndex]
            + self.SurfLitterMetab_C_L[loopIndex] + self.LeafLitterMetabIn_C_L[loopIndex] + self.StemLitterMetabIn_C_L[loopIndex] + self.StorageLitterMetabIn_C_L[loopIndex]
            - self.SurfLitterMetabResp_C_L[loopIndex] - self.SurfLitterMetab2Active_C_L[loopIndex] - self.Recollect_SurfMetabC_L[loopIndex] - self.Burn_SurfMetabC_L[loopIndex]))  # [Mg/ha]
            # self.report(self.SurfLitterMetab_C_L[loopIndex], "ulmc" + loop_index_string(loopIndex))

            self.SoilLitterMetab_N_Top_L[loopIndex] = max(0, self.SoilLitterMetab_N_Top_L[loopIndex] + ifthenelse(pcrand(self.Plough_L[loopIndex] != 0,\
            pcror(self.JulianDay == self.PloughDay1_L[loopIndex], self.JulianDay == self.PloughDay2_L[loopIndex])), self.SurfLitterMetab_N_L[loopIndex], 0))
            # self.report(self.SoilLitterMetab_N_Top_L[loopIndex], "slmnt" + loop_index_string(loopIndex))

            self.SurfLitterMetab_N_L[loopIndex] = ifthenelse(pcrand(self.Plough_L[loopIndex] != 0, pcror(self.JulianDay == self.PloughDay1_L[loopIndex], self.JulianDay == self.PloughDay2_L[loopIndex])), 0,
            max(0, self.ManureApp1_Metab_N_L[loopIndex] + self.ManureApp2_Metab_N_L[loopIndex] + self.ManureApp3_Metab_N_L[loopIndex]\
            + self.SurfLitterMetab_N_L[loopIndex] + self.LeafLitterMetabIn_N_L[loopIndex] + self.StemLitterMetabIn_N_L[loopIndex] - self.SurfLitterMetab2Active_Nrel_L[loopIndex]))  # [Mg/ha]
            # self.report(self.SurfLitterMetab_C_L[loopIndex], "ulmn" + loop_index_string(loopIndex))

            self.SoilLitterMetab_P_Top_L[loopIndex] = max(0, self.SoilLitterMetab_P_Top_L[loopIndex] + ifthenelse(pcrand(self.Plough_L[loopIndex] != 0,\
            pcror(self.JulianDay == self.PloughDay1_L[loopIndex], self.JulianDay == self.PloughDay2_L[loopIndex])), self.SurfLitterMetab_P_L[loopIndex], 0))

            self.SurfLitterMetab_P_L[loopIndex] = ifthenelse(pcrand(self.Plough_L[loopIndex] != 0, pcror(self.JulianDay == self.PloughDay1_L[loopIndex], self.JulianDay == self.PloughDay2_L[loopIndex])), 0,
            max(0, self.ManureApp1_Metab_P_L[loopIndex] + self.ManureApp2_Metab_P_L[loopIndex] + self.ManureApp3_Metab_P_L[loopIndex]\
            + self.SurfLitterMetab_P_L[loopIndex] + self.LeafLitterMetabIn_P_L[loopIndex] + self.StemLitterMetabIn_P_L[loopIndex] - self.SurfLitterMetab2Active_Prel_L[loopIndex]))  # [Mg/ha]

            self.SoilLitterMetab_K_Top_L[loopIndex] = max(0, self.SoilLitterMetab_K_Top_L[loopIndex] + ifthenelse(pcrand(self.Plough_L[loopIndex] != 0,\
            pcror(self.JulianDay == self.PloughDay1_L[loopIndex], self.JulianDay == self.PloughDay2_L[loopIndex])), self.SurfLitterMetab_K_L[loopIndex], 0))
            
            self.SurfLitterMetab_K_L[loopIndex] = ifthenelse(pcrand(self.Plough_L[loopIndex] != 0, pcror(self.JulianDay == self.PloughDay1_L[loopIndex], self.JulianDay == self.PloughDay2_L[loopIndex])), 0,
            max(0, self.ManureApp1_K_L[loopIndex] + self.ManureApp2_K_L[loopIndex] + self.ManureApp3_K_L[loopIndex]\
            + self.SurfLitterMetab_K_L[loopIndex] + self.LeafLitterMetabIn_K_L[loopIndex] + self.StemLitterMetabIn_K_L[loopIndex] - self.K_M_1_L[loopIndex]))  # [Mg/ha]

            # ------ Surface litter balance, structural     -----------------------------------------------
            self.SoilLitterStruc_C_Top_L[loopIndex] = max(0, self.SoilLitterStruc_C_Top_L[loopIndex] + ifthenelse(pcrand(self.Plough_L[loopIndex] != 0,\
            pcror(self.JulianDay == self.PloughDay1_L[loopIndex], self.JulianDay == self.PloughDay2_L[loopIndex])), self.SurfLitterStruc_C_L[loopIndex], 0))
            # self.report(self.SoilLitterStruc_C_Top_L[loopIndex], "slsct" + loop_index_string(loopIndex))

            self.SurfLitterStruc_C_L[loopIndex] = ifthenelse(pcrand(self.Plough_L[loopIndex] != 0, pcror(self.JulianDay == self.PloughDay1_L[loopIndex], self.JulianDay == self.PloughDay2_L[loopIndex])), 0,
            max(0, self.ManureApp1_Struc_C_L[loopIndex] + self.ManureApp2_Struc_C_L[loopIndex] + self.ManureApp3_Struc_C_L[loopIndex]\
            + self.SurfLitterStruc_C_L[loopIndex] + self.LeafLitterStrucIn_C_L[loopIndex] + self.StemLitterStrucIn_C_L[loopIndex] + self.StorageLitterStrucIn_C_L[loopIndex]
            - self.SurfLitterStruc2Active_C_L[loopIndex] - self.SurfLitterStrucResp2Active_C_L[loopIndex] - self.SurfLitterStruc2Slow_C_L[loopIndex] - self.SurfLitterStrucResp2Slow_C_L[loopIndex]
            - self.Recollect_SurfStrucC_L[loopIndex] - self.Burn_SurfStrucC_L[loopIndex]))  # [Mg/ha] Update
            # self.report(self.SurfLitterStruc_C_L[loopIndex], "ulsc" + loop_index_string(loopIndex))

            self.SurfLitterStruc_CTot_L[loopIndex] = maptotal(self.SurfLitterStruc_C_L[loopIndex]) / 10000. * self.pixelsize  # [Mg]
            
            self.SoilLitterStruc_N_Top_L[loopIndex] = max(0, self.SoilLitterStruc_N_Top_L[loopIndex] + 
            ifthenelse(pcrand(self.Plough_L[loopIndex] != 0, pcror(self.JulianDay == self.PloughDay1_L[loopIndex], self.JulianDay == self.PloughDay2_L[loopIndex])),\
            self.SurfLitterStruc_N_L[loopIndex], 0))
            # self.report(self.SurfLitterStruc_N_L[loopIndex], "slsnt" + loop_index_string(loopIndex))
            
            self.SurfLitterStruc_N_L[loopIndex] = ifthenelse(pcrand(self.Plough_L[loopIndex] != 0,\
            pcror(self.JulianDay == self.PloughDay1_L[loopIndex], self.JulianDay == self.PloughDay2_L[loopIndex])), 0,
            max(0, self.ManureApp1_Struc_N_L[loopIndex] + self.ManureApp2_Struc_N_L[loopIndex] + self.ManureApp3_Struc_N_L[loopIndex]\
            + self.SurfLitterStruc_N_L[loopIndex] + self.LeafLitterStrucIn_N_L[loopIndex] + self.StemLitterStrucIn_N_L[loopIndex]\
            - self.SurfLitterStruc2Active_Nrel_L[loopIndex] - self.SurfLitterStruc2Slow_Nrel_L[loopIndex]))  # [Mg/ha] Balance
            # self.report(self.SurfLitterStruc_N_L[loopIndex], "ulsn" + loop_index_string(loopIndex))

            self.SoilLitterStruc_P_Top_L[loopIndex] = max(0, self.SoilLitterStruc_P_Top_L[loopIndex] + ifthenelse(pcrand(self.Plough_L[loopIndex] != 0,\
            pcror(self.JulianDay == self.PloughDay1_L[loopIndex], self.JulianDay == self.PloughDay2_L[loopIndex])),\
            self.SurfLitterStruc_P_L[loopIndex], 0))

            self.SurfLitterStruc_P_L[loopIndex] = ifthenelse(pcrand(self.Plough_L[loopIndex] != 0,\
            pcror(self.JulianDay == self.PloughDay1_L[loopIndex], self.JulianDay == self.PloughDay2_L[loopIndex])), 0,
            max(0, self.ManureApp1_Struc_P_L[loopIndex] + self.ManureApp2_Struc_P_L[loopIndex] + self.ManureApp3_Struc_P_L[loopIndex]\
            + self.SurfLitterStruc_P_L[loopIndex] + self.LeafLitterStrucIn_P_L[loopIndex] + self.StemLitterStrucIn_P_L[loopIndex]\
            - self.SurfLitterStruc2Active_Prel_L[loopIndex] - self.SurfLitterStruc2Slow_Prel_L[loopIndex]))  # [Mg/ha] Balance

            # Variables in this block are not used anywhere
            self.ResiduePotInput_C_top_L[loopIndex] = self.SurfLitterStruc_C_L[loopIndex] + self.SurfLitterMetab_C_L[loopIndex]  # [Mg/ha]
            self.ResiduePotInput_C_top_CumAnn_L[loopIndex] = ifthenelse(self.JulianDay == 1, 0, self.ResiduePotInput_C_top_CumAnn_L[loopIndex] + self.ResiduePotInput_C_top_L[loopIndex])
            self.ResiduePotInput_N_top_L[loopIndex] = self.SurfLitterStruc_N_L[loopIndex] + self.SurfLitterMetab_N_L[loopIndex]  # [Mg/ha]
            self.ResiduePotInput_P_top_L[loopIndex] = self.SurfLitterStruc_P_L[loopIndex] + self.SurfLitterMetab_P_L[loopIndex]  # [Mg/ha]

            # --------------------------------------------------------------------------------------------------
            # ------ Root litter topsoil inputs, structural and metabolic  ---------------------------------------------
            self.RootLitterMetab_Share_L[loopIndex] = max(0, min(1, 0.85 - 0.018 * self.Root_Lignin_L[loopIndex] / self.NTar_rt_L[loopIndex]))  # []
# self.report(self.dWDrtTop_L[loopIndex], "T2dWDRT") # nicht OKW?

            self.RootLitterIn_DM_Top_L[loopIndex] = ifthenelse(self.WrtFineTop_L[loopIndex] == 0, 0,\
            (self.dWDrtTop_L[loopIndex] + ifthenelse(pcror(self.PlantDeath_L[loopIndex] == 1, \
            pcrand(self.Annual_L[loopIndex] != 0, self.D_L[loopIndex] >= 2)), self.WrtTop_L[loopIndex], 0)))  # [Mg/ha]

            self.RootLitterIn_C_Top_L[loopIndex] = self.RootLitterIn_DM_Top_L[loopIndex] * 0.42  # [Mg/ha]
            self.RootLitterMetabIn_C_Top_L[loopIndex] = self.RootLitterIn_C_Top_L[loopIndex] * self.RootLitterMetab_Share_L[loopIndex]  # [Mg/ha]
            self.RootLitterStrucIn_C_Top_L[loopIndex] = self.RootLitterIn_C_Top_L[loopIndex] - self.RootLitterMetabIn_C_Top_L[loopIndex]  # [Mg/ha]
            self.RootLitterStrucIn_N_Top_L[loopIndex] = self.RootLitterStrucIn_C_Top_L[loopIndex] / self.CN_Struc  # [Mg/ha]
            self.RootLitterMetabIn_N_Top_L[loopIndex] = self.RootLitterIn_DM_Top_L[loopIndex] * self.NTar_rt_L[loopIndex] - self.RootLitterStrucIn_N_Top_L[loopIndex]  # [Mg/ha]
            self.RootLitterStrucIn_P_Top_L[loopIndex] = self.RootLitterStrucIn_C_Top_L[loopIndex] / self.CP_Struc  # [Mg/ha]
            self.RootLitterMetabIn_P_Top_L[loopIndex] = max(0, self.RootLitterIn_DM_Top_L[loopIndex] * self.PTar_rt_L[loopIndex] - self.RootLitterStrucIn_P_Top_L[loopIndex])  # [Mg/ha]
            self.RootLitterMetabIn_K_Top_L[loopIndex] = self.RootLitterIn_DM_Top_L[loopIndex] * self.KTar_rt_L[loopIndex]  # [Mg/ha]
            self.TotalLitterIn_C_Top_L[loopIndex] = self.RootLitterIn_C_Top_L[loopIndex] + self.AbovegroundLitterIn_C_L[loopIndex]  # [Mg/ha]

            # ------ Root litter subsoil inputs, structural and metabolic  ------------------------------
            self.RootLitterIn_DM_Sub_L[loopIndex] = ifthenelse(self.WrtFineSub_L[loopIndex] == 0, 0,
            (self.dWDrtSub_L[loopIndex] + ifthenelse(pcror(self.PlantDeath_L[loopIndex] == 1, \
            pcrand(self.Annual_L[loopIndex] != 0, self.D_L[loopIndex] >= 2)), self.WrtSub_L[loopIndex], 0)))  # [Mg/ha]
                        
            self.RootLitterIn_C_Sub_L[loopIndex] = self.RootLitterIn_DM_Sub_L[loopIndex] * 0.42  # [Mg/ha]
            self.RootLitterMetabIn_C_Sub_L[loopIndex] = self.RootLitterIn_C_Sub_L[loopIndex] * self.RootLitterMetab_Share_L[loopIndex]  # [Mg/ha]
            self.RootLitterStrucIn_C_Sub_L[loopIndex] = self.RootLitterIn_C_Sub_L[loopIndex] - self.RootLitterMetabIn_C_Sub_L[loopIndex]  # [Mg/ha]

            self.RootLitterStrucIn_N_Sub_L[loopIndex] = self.RootLitterStrucIn_C_Sub_L[loopIndex] / self.CN_Struc  # [Mg/ha]
            self.RootLitterMetabIn_N_Sub_L[loopIndex] = max(0, self.RootLitterIn_DM_Sub_L[loopIndex] * self.NTar_rt_L[loopIndex] - self.RootLitterStrucIn_N_Sub_L[loopIndex])  # [Mg/ha]
            self.RootLitterStrucIn_P_Sub_L[loopIndex] = self.RootLitterStrucIn_C_Sub_L[loopIndex] / self.CP_Struc  # [Mg/ha]
            self.RootLitterMetabIn_P_Sub_L[loopIndex] = max(0, self.RootLitterIn_DM_Sub_L[loopIndex] * self.PTar_rt_L[loopIndex] - self.RootLitterStrucIn_P_Sub_L[loopIndex])  # [Mg/ha]
            self.RootLitterMetabIn_K_Sub_L[loopIndex] = self.RootLitterIn_DM_Sub_L[loopIndex] * self.KTar_rt_L[loopIndex]  # [Mg/ha]


            # ------ Soil litter transformations, metabolic     -----------------------------------------------
            self.CN_SoilLitterMetab_Top_L[loopIndex] = ifthenelse(self.SoilLitterMetab_N_Top_L[loopIndex] == 0, 25, max(10, self.SoilLitterMetab_C_Top_L[loopIndex] / self.SoilLitterMetab_N_Top_L[loopIndex]))  # []
            self.SoilLitterMetabResp_C_Top_L[loopIndex] = ifthenelse(self.CN_SoilLitterMetab_Top_L[loopIndex] > 1.75 * self.CNtarget_Metab, 0,
            self.SoilLitterMetab_C_Top_L[loopIndex] * self.k_SoilLitterMetabTop * self.TempLimTop * self.WatLimTop * self.RespFracGeneral)  # [Mg/ha]
            self.SoilLitterMetab2Active_C_Top_L[loopIndex] = ifthenelse(self.CN_SoilLitterMetab_Top_L[loopIndex] > 1.75 * self.CNtarget_Metab, 0,
            self.SoilLitterMetab_C_Top_L[loopIndex] * self.k_SoilLitterMetabTop * self.TempLimTop * self.WatLimTop * (1 - self.RespFracGeneral))  # [Mg/ha]
            self.SoilLitterMetab2Active_Nrel_Top_L[loopIndex] = ifthenelse(self.CN_SoilLitterMetab_Top_L[loopIndex] == 0, 0, (self.SoilLitterMetab2Active_C_Top_L[loopIndex] + self.SoilLitterMetabResp_C_Top_L[loopIndex]) / self.CN_SoilLitterMetab_Top_L[loopIndex])  # [Mg/ha]
            self.SoilLitterMetab2Active_Nreq_Top_L[loopIndex] = self.SoilLitterMetab2Active_C_Top_L[loopIndex] / self.CN_Active  # [Mg/ha]
            self.N_MI_4_Top_L[loopIndex] = self.SoilLitterMetab2Active_Nrel_Top_L[loopIndex] - self.SoilLitterMetab2Active_Nreq_Top_L[loopIndex]  # [Mg/ha]
            self.SoilLitterMetab2Active_Prel_Top_L[loopIndex] = ifthenelse(self.CP_SoilLitterMetab_Top_L[loopIndex] == 0, 0,
            (self.SoilLitterMetab2Active_C_Top_L[loopIndex] + self.SoilLitterMetabResp_C_Top_L[loopIndex]) / self.CP_SoilLitterMetab_Top_L[loopIndex])  # [Mg/ha]
            self.SoilLitterMetab2Active_Preq_Top_L[loopIndex] = self.SoilLitterMetab2Active_C_Top_L[loopIndex] / self.CP_Active  # [Mg/ha]
            self.P_MI_4_Top_L[loopIndex] = self.SoilLitterMetab2Active_Prel_Top_L[loopIndex] - self.SoilLitterMetab2Active_Preq_Top_L[loopIndex]  # [Mg/ha]
            self.K_M_4_Top_L[loopIndex] = self.SoilLitterMetab_K_Top_L[loopIndex] * self.K_relrate  # [Mg/ha]

            # ------ Soil litter balance, metabolic     -----------------------------------------------
            self.SoilLitterMetab_C_Top_L[loopIndex] = max(0, self.SoilLitterMetab_C_Top_L[loopIndex] + self.RootLitterMetabIn_C_Top_L[loopIndex]
            - self.SoilLitterMetabResp_C_Top_L[loopIndex] - self.SoilLitterMetab2Active_C_Top_L[loopIndex])  # [Mg/ha]
            self.SoilLitterMetab_C_TopTot_L[loopIndex] = maptotal(self.SoilLitterMetab_C_Top_L[loopIndex]) / 10000. * self.pixelsize  # [Mg]
            self.SoilLitterMetab_N_Top_L[loopIndex] = max(0, self.SoilLitterMetab_N_Top_L[loopIndex] + self.RootLitterMetabIn_N_Top_L[loopIndex]
            - self.SoilLitterMetab2Active_Nrel_Top_L[loopIndex])  # [Mg/ha]
            self.CN_SurfLitterMetab_L[loopIndex] = ifthenelse(self.SurfLitterMetab_N_L[loopIndex] == 0, 25, min(25, max(10, self.SurfLitterMetab_C_L[loopIndex] / self.SurfLitterMetab_N_L[loopIndex])))  # []
            self.SoilLitterMetab_P_Top_L[loopIndex] = max(0, self.SoilLitterMetab_P_Top_L[loopIndex] + self.RootLitterMetabIn_P_Top_L[loopIndex] - self.SoilLitterMetab2Active_Prel_Top_L[loopIndex])  # [Mg/ha]
            self.CP_SurfLitterMetab_L[loopIndex] = ifthenelse(self.SurfLitterMetab_P_L[loopIndex] == 0, 500, min(500, max(90, self.SurfLitterMetab_C_L[loopIndex] / self.SurfLitterMetab_P_L[loopIndex])))  # []
            self.SoilLitterMetab_K_Top_L[loopIndex] = max(0, self.SoilLitterMetab_K_Top_L[loopIndex] + self.RootLitterMetabIn_K_Top_L[loopIndex] - self.K_M_4_Top_L[loopIndex])  # [Mg/ha]

        # ------ Add up loop rounds -------------------------------------------------------------------------------------------
        # if self.IntercropModuleOn == 0, no adding up needed
        if self.IntercropModuleOn == 1:
            self.plough_event = scalar(self.plough_event_L[SC]) + ifthenelse(self.LC_IC_bool != 0,  scalar(self.plough_event_L[IC]), 0)
            self.SoilLitterStruc_C_Top = self.SoilLitterStruc_C_Top_L[SC] + ifthenelse(self.LC_IC_bool != 0, self.SoilLitterStruc_C_Top_L[IC], 0)
            self.RootLitterStrucIn_C_Top = self.RootLitterStrucIn_C_Top_L[SC] + ifthenelse(self.LC_IC_bool != 0, self.RootLitterStrucIn_C_Top_L[IC], 0)
            self.SoilLitterStruc_N_Top = self.SoilLitterStruc_N_Top_L[SC] + ifthenelse(self.LC_IC_bool != 0, self.SoilLitterStruc_N_Top_L[IC], 0)
            self.RootLitterStrucIn_N_Top = self.RootLitterStrucIn_N_Top_L[SC] + ifthenelse(self.LC_IC_bool != 0, self.RootLitterStrucIn_N_Top_L[IC], 0)
            self.SoilLitterStruc_P_Top = self.SoilLitterStruc_P_Top_L[SC] + ifthenelse(self.LC_IC_bool != 0, self.SoilLitterStruc_P_Top_L[IC], 0)
            self.RootLitterStrucIn_P_Top = self.RootLitterStrucIn_P_Top_L[SC] + ifthenelse(self.LC_IC_bool != 0, self.RootLitterStrucIn_P_Top_L[IC], 0)
            self.SurfLitterMetab2Active_C = self.SurfLitterMetab2Active_C_L[SC] + ifthenelse(self.LC_IC_bool != 0, self.SurfLitterMetab2Active_C_L[IC], 0)
            self.SurfLitterStruc2Active_C = self.SurfLitterStruc2Active_C_L[SC] + ifthenelse(self.LC_IC_bool != 0, self.SurfLitterStruc2Active_C_L[IC], 0)
            self.SoilLitterMetab2Active_C_Top = self.SoilLitterMetab2Active_C_Top_L[SC] + ifthenelse(self.LC_IC_bool != 0, self.SoilLitterMetab2Active_C_Top_L[IC], 0)
            self.SurfLitterMetab2Active_Nreq = self.SurfLitterMetab2Active_Nreq_L[SC] + ifthenelse(self.LC_IC_bool != 0, self.SurfLitterMetab2Active_Nreq_L[IC], 0)
            self.SurfLitterStruc2Active_Nreq = self.SurfLitterStruc2Active_Nreq_L[SC] + ifthenelse(self.LC_IC_bool != 0, self.SurfLitterStruc2Active_Nreq_L[IC], 0)
            self.SoilLitterMetab2Active_Nreq_Top = self.SoilLitterMetab2Active_Nreq_Top_L[SC] + ifthenelse(self.LC_IC_bool != 0, self.SoilLitterMetab2Active_Nreq_Top_L[IC], 0)
            self.SurfLitterMetab2Active_Preq = self.SurfLitterMetab2Active_Preq_L[SC] + ifthenelse(self.LC_IC_bool != 0, self.SurfLitterMetab2Active_Preq_L[IC], 0)
            self.SurfLitterStruc2Active_Preq = self.SurfLitterStruc2Active_Preq_L[SC] + ifthenelse(self.LC_IC_bool != 0, self.SurfLitterStruc2Active_Preq_L[IC], 0)
            self.SoilLitterMetab2Active_Preq_Top = self.SoilLitterMetab2Active_Preq_Top_L[SC] + ifthenelse(self.LC_IC_bool != 0, self.SoilLitterMetab2Active_Preq_Top_L[IC], 0)
            self.SurfLitterStruc2Slow_C = self.SurfLitterStruc2Slow_C_L[SC] + ifthenelse(self.LC_IC_bool != 0, self.SurfLitterStruc2Slow_C_L[IC], 0)
            self.SurfLitterStruc2Slow_Nreq = self.SurfLitterStruc2Slow_Nreq_L[SC] + ifthenelse(self.LC_IC_bool != 0, self.SurfLitterStruc2Slow_Nreq_L[IC], 0)
            self.SurfLitterStruc2Slow_Preq = self.SurfLitterStruc2Slow_Preq_L[SC] + ifthenelse(self.LC_IC_bool != 0, self.SurfLitterStruc2Slow_Preq_L[IC], 0)
            self.SurfLitterMetab_C = self.SurfLitterMetab_C_L[SC] + self.total_faeces_metab_c + ifthenelse(self.LC_IC_bool != 0, self.SurfLitterMetab_C_L[IC], 0)
            self.SurfLitterStruc_C = self.SurfLitterStruc_C_L[SC] + self.total_faeces_struc_c + ifthenelse(self.LC_IC_bool != 0, self.SurfLitterStruc_C_L[IC], 0)
            self.SurfLitterMetab_N = self.SurfLitterMetab_N_L[SC] + self.total_faeces_metab_n + ifthenelse(self.LC_IC_bool != 0, self.SurfLitterMetab_N_L[IC], 0)
            self.SurfLitterStruc_N = self.SurfLitterStruc_N_L[SC] + self.total_faeces_struc_n + ifthenelse(self.LC_IC_bool != 0, self.SurfLitterStruc_N_L[IC], 0)
            self.SurfLitterMetab_P = self.SurfLitterMetab_P_L[SC] + self.total_faeces_metab_p + ifthenelse(self.LC_IC_bool != 0, self.SurfLitterMetab_P_L[IC], 0)
            self.SurfLitterStruc_P = self.SurfLitterStruc_N_L[SC] + self.total_faeces_struc_p + ifthenelse(self.LC_IC_bool != 0, self.SurfLitterStruc_P_L[IC], 0)
            # CN_SurfLitterMetab and CP_SurfLitterMetab are needed for the erodep module, simplest way is to merge them here
            self.CN_SurfLitterMetab = ifthenelse(self.SurfLitterMetab_N == 0, 25, self.SurfLitterMetab_C / self.SurfLitterMetab_N)
            self.CP_SurfLitterMetab = ifthenelse(self.SurfLitterMetab_P == 0, 500, min(500, max(90, self.SurfLitterMetab_C / self.SurfLitterMetab_P)))  # []

            self.SurfLitterMetabResp_C = self.SurfLitterMetabResp_C_L[SC] + ifthenelse(self.LC_IC_bool != 0, self.SurfLitterMetabResp_C_L[IC], 0)
            self.SurfLitterStrucResp2Active_C = self.SurfLitterStrucResp2Active_C_L[SC] + ifthenelse(self.LC_IC_bool != 0, self.SurfLitterStrucResp2Active_C_L[IC], 0)
            self.SurfLitterStrucResp2Slow_C = self.SurfLitterStrucResp2Slow_C_L[SC] + ifthenelse(self.LC_IC_bool != 0, self.SurfLitterStrucResp2Slow_C_L[IC], 0)

            self.SoilLitterMetab_C_Top = self.SoilLitterMetab_C_Top_L[SC] + ifthenelse(self.LC_IC_bool != 0, self.SoilLitterMetab_C_Top_L[IC], 0)
            self.SoilLitterMetab_N_Top = self.SoilLitterMetab_N_Top_L[SC] + ifthenelse(self.LC_IC_bool != 0, self.SoilLitterMetab_N_Top_L[IC], 0)
            self.SoilLitterMetab_P_Top = self.SoilLitterMetab_P_Top_L[SC] + ifthenelse(self.LC_IC_bool != 0, self.SoilLitterMetab_P_Top_L[IC], 0)
            self.SoilLitterMetabResp_C_Top = self.SoilLitterMetabResp_C_Top_L[SC] + ifthenelse(self.LC_IC_bool != 0, self.SoilLitterMetabResp_C_Top_L[IC], 0)
            self.N_MI_1 = self.N_MI_1_L[SC] + self.total_faeces_metab_n + ifthenelse(self.LC_IC_bool != 0, self.N_MI_1_L[IC], 0)
            self.N_MI_2 = self.N_MI_2_L[SC] + self.total_faeces_struc_n * 0.5 + ifthenelse(self.LC_IC_bool != 0, self.N_MI_2_L[IC], 0)
            self.N_MI_3 = self.N_MI_3_L[SC] + self.total_faeces_struc_n * 0.5 + ifthenelse(self.LC_IC_bool != 0, self.N_MI_3_L[IC], 0)
            self.N_MI_4_Top = self.N_MI_4_Top_L[SC] + ifthenelse(self.LC_IC_bool != 0, self.N_MI_4_Top_L[IC], 0)
            self.P_MI_1 = self.P_MI_1_L[SC] + self.total_faeces_metab_p + ifthenelse(self.LC_IC_bool != 0, self.P_MI_1_L[IC], 0)
            self.P_MI_2 = self.P_MI_2_L[SC] + self.total_faeces_struc_p * 0.5 + ifthenelse(self.LC_IC_bool != 0, self.P_MI_2_L[IC], 0)
            self.P_MI_3 = self.P_MI_3_L[SC] + self.total_faeces_struc_p * 0.5 + ifthenelse(self.LC_IC_bool != 0, self.P_MI_3_L[IC], 0)
            self.P_MI_4_Top = self.P_MI_4_Top_L[SC] + ifthenelse(self.LC_IC_bool != 0, self.P_MI_4_Top_L[IC], 0)
            self.K_M_1 = self.K_M_1_L[SC] + self.total_faeces_k + ifthenelse(self.LC_IC_bool != 0, self.K_M_1_L[IC], 0)
            self.K_M_4_Top = self.K_M_4_Top_L[SC] + ifthenelse(self.LC_IC_bool != 0, self.K_M_4_Top_L[IC], 0)
            self.SoilLitterMetab_N_Sub = self.SoilLitterMetab_N_Sub_L[SC] + ifthenelse(self.LC_IC_bool != 0, self.SoilLitterMetab_N_Sub_L[IC], 0)
            self.SoilLitterMetab_C_Sub = self.SoilLitterMetab_C_Sub_L[SC] + ifthenelse(self.LC_IC_bool != 0, self.SoilLitterMetab_C_Sub_L[IC], 0)
            self.CP_SoilLitterMetab_Sub = self.CP_SoilLitterMetab_Sub_L[SC] + ifthenelse(self.LC_IC_bool != 0, self.CP_SoilLitterMetab_Sub_L[IC], 0)
            self.SoilLitterMetab_K_Sub = self.SoilLitterMetab_K_Sub_L[SC] + ifthenelse(self.LC_IC_bool != 0, self.SoilLitterMetab_K_Sub_L[IC], 0)
            self.RootLitterMetabIn_C_Sub = self.RootLitterMetabIn_C_Sub_L[SC] + ifthenelse(self.LC_IC_bool != 0, self.RootLitterMetabIn_C_Sub_L[IC], 0)
            self.RootLitterMetabIn_N_Sub = self.RootLitterMetabIn_N_Sub_L[SC] + ifthenelse(self.LC_IC_bool != 0, self.RootLitterMetabIn_N_Sub_L[IC], 0)
            self.SoilLitterMetab_P_Sub = self.SoilLitterMetab_P_Sub_L[SC] + ifthenelse(self.LC_IC_bool != 0, self.SoilLitterMetab_P_Sub_L[IC], 0)
            self.RootLitterMetabIn_P_Sub = self.RootLitterMetabIn_P_Sub_L[SC] + ifthenelse(self.LC_IC_bool != 0, self.RootLitterMetabIn_P_Sub_L[IC], 0)
            self.RootLitterMetabIn_K_Sub = self.RootLitterMetabIn_K_Sub_L[SC] + ifthenelse(self.LC_IC_bool != 0, self.RootLitterMetabIn_K_Sub_L[IC], 0)
            self.SoilLitterStruc_C_Sub = self.SoilLitterStruc_C_Sub_L[SC] + ifthenelse(self.LC_IC_bool != 0, self.SoilLitterStruc_C_Sub_L[IC], 0)
            self.RootLitterStrucIn_C_Sub = self.RootLitterStrucIn_C_Sub_L[SC] + ifthenelse(self.LC_IC_bool != 0, self.RootLitterStrucIn_C_Sub_L[IC], 0)
            self.SoilLitterStruc_N_Sub = self.SoilLitterStruc_N_Sub_L[SC] + ifthenelse(self.LC_IC_bool != 0, self.SoilLitterStruc_N_Sub_L[IC], 0)
            self.RootLitterStrucIn_N_Sub = self.RootLitterStrucIn_N_Sub_L[SC] + ifthenelse(self.LC_IC_bool != 0, self.RootLitterStrucIn_N_Sub_L[IC], 0)
            self.SoilLitterStruc_P_Sub = self.SoilLitterStruc_P_Sub_L[SC] + ifthenelse(self.LC_IC_bool != 0, self.SoilLitterStruc_P_Sub_L[IC], 0)
            self.RootLitterStrucIn_P_Sub = self.RootLitterStrucIn_P_Sub_L[SC] + ifthenelse(self.LC_IC_bool != 0, self.RootLitterStrucIn_P_Sub_L[IC], 0)
            self.MaintRespirationRoot = self.MaintRespirationRoot_L[SC] + ifthenelse(self.LC_IC_bool != 0, self.MaintRespirationRoot_L[IC], 0)
            # self.canopyCover = self.canopyCover_L[SC] + ifthenelse(self.LC_IC_bool != 0, self.canopyCover_L[IC], 0)
            self.Weed_cover = self.Weed_cover_L[SC] + ifthenelse(self.LC_IC_bool != 0, self.Weed_cover_L[IC], 0)
            self.CovEffLitter = self.CovEffLitter_L[SC] + ifthenelse(self.LC_IC_bool != 0, self.CovEffLitter_L[IC], 0)
            self.Terrestrial = ifthenelse(self.LC_IC_bool == 0, self.Terrestrial_L[SC], ifthenelse(pcror(self.Terrestrial_L[SC] == 1, self.Terrestrial_L[IC] == 1), scalar(1), 0))
            self.dWDrtTop = self.dWDrtTop_L[SC] + ifthenelse(self.LC_IC_bool != 0, self.dWDrtTop_L[IC], 0)
            self.dWDrtSub = self.dWDrtSub_L[SC] + ifthenelse(self.LC_IC_bool != 0, self.dWDrtSub_L[IC], 0)
            self.dWDrt = self.dWDrtTop + self.dWDrtSub
            # # # self.Cover = min(1, self.Cover_L[SC] + ifthenelse(self.LC_IC_bool != 0, self.Cover_L[IC], 0))

            self.uptakeWaterTop = self.uptakeWaterTop_L[SC] + ifthenelse(self.LC_IC_bool != 0, self.uptakeWaterTop_L[IC], 0)
            # self.report(self.uptakeWaterTop, "upwat1st")
            self.uptakeWaterSub = self.uptakeWaterSub_L[SC] + ifthenelse(self.LC_IC_bool != 0, self.uptakeWaterSub_L[IC], 0)
            self.N_PlantUptake_Top4SoilAvN = self.N_PlantUptakeTop_L[SC] + ifthenelse(self.LC_IC_bool != 0, self.N_PlantUptakeTop_L[IC], 0)
            self.N_PlantUptake_Sub4SoilAvN = self.N_PlantUptakeSub_L[SC] + ifthenelse(self.LC_IC_bool != 0, self.N_PlantUptakeSub_L[IC], 0)
            self.P_PlantUptake_Top4SoilAvP = self.P_PlantUptakeTop_L[SC] + ifthenelse(self.LC_IC_bool != 0, self.P_PlantUptakeTop_L[IC], 0)
            self.P_PlantUptake_Sub4SoilAvP = self.P_PlantUptakeSub_L[SC] + ifthenelse(self.LC_IC_bool != 0, self.P_PlantUptakeSub_L[IC], 0)
            self.K_PlantUptake_Top4SoilAvK = self.K_PlantUptakeTop_L[SC] + ifthenelse(self.LC_IC_bool != 0, self.K_PlantUptakeTop_L[IC], 0)
            self.K_PlantUptake_Sub4SoilAvK = self.K_PlantUptakeSub_L[SC] + ifthenelse(self.LC_IC_bool != 0, self.K_PlantUptakeSub_L[IC], 0)
            self.NFix4NAvTop = self.NFix_L[SC] + ifthenelse(self.LC_IC_bool != 0, self.NFix_L[IC], 0)

            # LAI of single plant canopies added up
            self.LAItot4StorEvap = self.LAItot_L[SC] + ifthenelse(self.LC_IC_bool != 0, self.LAItot_L[IC], 0)
            # ------ Some parameters cannot be simply added up, e.g. because the refer to the entire plot, so that an average or maximum is appropriate, not a sum.
            self.LAItotArea = self.LAItotArea_L[SC] + ifthenelse(self.LC_IC_bool != 0, self.LAItotArea_L[IC], 0)
            # self.report(self.LAItot, "laiSum")

        else:
            self.plough_event = self.plough_event_L[loopIndex]
            self.SoilLitterStruc_C_Top = self.SoilLitterStruc_C_Top_L[loopIndex]
            # self.report(self.SoilLitterStruc_C_Top, "S2LSCT") OK
            self.RootLitterStrucIn_C_Top = self.RootLitterStrucIn_C_Top_L[loopIndex]
            self.SoilLitterStruc_N_Top = self.SoilLitterStruc_N_Top_L[loopIndex]
            self.RootLitterStrucIn_N_Top = self.RootLitterStrucIn_N_Top_L[loopIndex]
            self.SoilLitterStruc_P_Top = self.SoilLitterStruc_P_Top_L[loopIndex]
            self.RootLitterStrucIn_P_Top = self.RootLitterStrucIn_P_Top_L[loopIndex]
            self.SurfLitterMetab2Active_C = self.SurfLitterMetab2Active_C_L[loopIndex]
            self.SurfLitterStruc2Active_C = self.SurfLitterStruc2Active_C_L[loopIndex]
            self.SoilLitterMetab2Active_C_Top = self.SoilLitterMetab2Active_C_Top_L[loopIndex]
            self.SurfLitterMetab2Active_Nreq = self.SurfLitterMetab2Active_Nreq_L[loopIndex]
            self.SurfLitterStruc2Active_Nreq = self.SurfLitterStruc2Active_Nreq_L[loopIndex]
            self.SoilLitterMetab2Active_Nreq_Top = self.SoilLitterMetab2Active_Nreq_Top_L[loopIndex]
            self.SurfLitterMetab2Active_Preq = self.SurfLitterMetab2Active_Preq_L[loopIndex]
            self.SurfLitterStruc2Active_Preq = self.SurfLitterStruc2Active_Preq_L[loopIndex]
            self.SoilLitterMetab2Active_Preq_Top = self.SoilLitterMetab2Active_Preq_Top_L[loopIndex]
            self.SurfLitterStruc2Slow_C = self.SurfLitterStruc2Slow_C_L[loopIndex]
            self.SurfLitterStruc2Slow_Nreq = self.SurfLitterStruc2Slow_Nreq_L[loopIndex]
            self.SurfLitterStruc2Slow_Preq = self.SurfLitterStruc2Slow_Preq_L[loopIndex]
            self.SurfLitterMetab_C = self.SurfLitterMetab_C_L[loopIndex] + self.total_faeces_metab_c
            self.SurfLitterStruc_C = self.SurfLitterStruc_C_L[loopIndex] + self.total_faeces_struc_c
            self.SurfLitterMetab_N =self.SurfLitterMetab_N_L[loopIndex] + self.total_faeces_metab_n
            self.SurfLitterStruc_N =self.SurfLitterStruc_N_L[loopIndex] + self.total_faeces_struc_n
            self.SurfLitterMetab_P =self.SurfLitterMetab_P_L[loopIndex] + self.total_faeces_metab_p
            self.SurfLitterStruc_P =self.SurfLitterStruc_P_L[loopIndex] + self.total_faeces_struc_p
            self.CN_SurfLitterMetab = self.CN_SurfLitterMetab_L[loopIndex]
            self.CP_SurfLitterMetab = self.CP_SurfLitterMetab_L[loopIndex]
            self.SoilLitterMetab_C_Top = self.SoilLitterMetab_C_Top_L[loopIndex]
            self.SoilLitterMetab_N_Top = self.SoilLitterMetab_N_Top_L[loopIndex]
            self.SoilLitterMetab_P_Top = self.SoilLitterMetab_P_Top_L[loopIndex]
            self.SurfLitterMetabResp_C = self.SurfLitterMetabResp_C_L[loopIndex]
            self.SurfLitterStrucResp2Active_C = self.SurfLitterStrucResp2Active_C_L[loopIndex]
            self.SurfLitterStrucResp2Slow_C = self.SurfLitterStrucResp2Slow_C_L[loopIndex]
            self.SoilLitterMetabResp_C_Top = self.SoilLitterMetabResp_C_Top_L[loopIndex]
            self.N_MI_1 = self.N_MI_1_L[loopIndex] + self.total_faeces_metab_n
            self.N_MI_2 = self.N_MI_2_L[loopIndex] + self.total_faeces_struc_n * 0.5 
            self.N_MI_3 = self.N_MI_3_L[loopIndex] + self.total_faeces_struc_n * 0.5
            self.N_MI_4_Top = self.N_MI_4_Top_L[loopIndex]
            self.P_MI_1 = self.P_MI_1_L[loopIndex] + self.total_faeces_metab_p
            self.P_MI_2 = self.P_MI_2_L[loopIndex] + self.total_faeces_struc_p * 0.5
            self.P_MI_3 = self.P_MI_3_L[loopIndex] + self.total_faeces_struc_p * 0.5
            self.P_MI_4_Top = self.P_MI_4_Top_L[loopIndex]
            self.K_M_1 = self.K_M_1_L[loopIndex] + self.total_faeces_k
            self.K_M_4_Top = self.K_M_4_Top_L[loopIndex]
            self.SoilLitterMetab_N_Sub = self.SoilLitterMetab_N_Sub_L[loopIndex]
            self.SoilLitterMetab_C_Sub = self.SoilLitterMetab_C_Sub_L[loopIndex]
            self.CP_SoilLitterMetab_Sub = self.CP_SoilLitterMetab_Sub_L[loopIndex]
            self.SoilLitterMetab_K_Sub = self.SoilLitterMetab_K_Sub_L[loopIndex]
            self.RootLitterMetabIn_C_Sub = self.RootLitterMetabIn_C_Sub_L[loopIndex]
            self.RootLitterMetabIn_N_Sub = self.RootLitterMetabIn_N_Sub_L[loopIndex]
            self.SoilLitterMetab_P_Sub = self.SoilLitterMetab_P_Sub_L[loopIndex]
            self.RootLitterMetabIn_P_Sub = self.RootLitterMetabIn_P_Sub_L[loopIndex]
            self.RootLitterMetabIn_K_Sub = self.RootLitterMetabIn_K_Sub_L[loopIndex]
            self.SoilLitterStruc_C_Sub = self.SoilLitterStruc_C_Sub_L[loopIndex]
            self.RootLitterStrucIn_C_Sub = self.RootLitterStrucIn_C_Sub_L[loopIndex]
            self.SoilLitterStruc_N_Sub = self.SoilLitterStruc_N_Sub_L[loopIndex]
            self.RootLitterStrucIn_N_Sub = self.RootLitterStrucIn_N_Sub_L[loopIndex]
            self.SoilLitterStruc_P_Sub = self.SoilLitterStruc_P_Sub_L[loopIndex]
            self.RootLitterStrucIn_P_Sub = self.RootLitterStrucIn_P_Sub_L[loopIndex]
            self.MaintRespirationRoot = self.MaintRespirationRoot_L[loopIndex]
            # self.canopyCover = self.canopyCover_L[loopIndex]
            self.Weed_cover = self.Weed_cover_L[loopIndex]

            self.CovEffLitter = self.CovEffLitter_L[loopIndex]
            self.Terrestrial = self.Terrestrial_L[loopIndex]
            self.dWDrtTop = self.dWDrtTop_L[loopIndex]
            self.dWDrtSub = self.dWDrtSub_L[loopIndex]
            self.dWDrt = self.dWDrtTop + self.dWDrtSub
            # # # self.Cover = min(1, self.Cover_L[loopIndex])

            self.uptakeWaterTop = self.uptakeWaterTop_L[loopIndex]
            self.uptakeWaterSub = self.uptakeWaterSub_L[loopIndex]
            self.N_PlantUptake_Top4SoilAvN = self.N_PlantUptakeTop_L[loopIndex]
            self.N_PlantUptake_Sub4SoilAvN = self.N_PlantUptakeSub_L[loopIndex]
            self.P_PlantUptake_Top4SoilAvP = self.P_PlantUptakeTop_L[loopIndex]
            self.P_PlantUptake_Sub4SoilAvP = self.P_PlantUptakeSub_L[loopIndex]
            self.K_PlantUptake_Top4SoilAvK = self.K_PlantUptakeTop_L[loopIndex]
            self.K_PlantUptake_Sub4SoilAvK = self.K_PlantUptakeSub_L[loopIndex]
            self.NFix4NAvTop = self.NFix_L[loopIndex]

            # LAI of single plant canopies added up
            self.LAItot4StorEvap = self.LAItot_L[loopIndex]
            # ------ Some parameters cannot be simply added up, e.g. because they refer to the entire plot, so that an average or maximum is appropriate, not a sum.
            self.LAItotArea = self.LAItot_L[loopIndex]
            # self.report(self.LAItot, "laiSum")

        # §§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§
        # §§§§§§ SOIL ORGANIC MATTER §§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§
        # §§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§

        self.SoilLitterStruc2ActiveResp_C_Top = self.SoilLitterStruc_C_Top * self.k_SoilLitterStrucTop * self.TempLimTop * self.WatLimTop * self.RespFracGeneral  # [Mg/ha]
        # self.report(self.SoilLitterStruc2ActiveResp_C_Top, "SLS2ARCT") OKW
        self.SoilLitterStruc2Active_C_Top = self.SoilLitterStruc_C_Top * self.k_SoilLitterStrucTop * self.TempLimTop * self.WatLimTop * (1 - self.RespFracGeneral)  # [Mg/ha]
        # self.report(self.SoilLitterStruc2Active_C_Top, "SLS2ACT") OKW
        self.SoilLitterStruc2Active_Nrel_Top = (self.SoilLitterStruc2Active_C_Top + self.SoilLitterStruc2ActiveResp_C_Top) / self.CN_Struc  # [Mg/ha]
        self.SoilLitterStruc2Active_Nreq_Top = self.SoilLitterStruc2Active_C_Top / self.CN_Active  # [Mg/ha]
        self.N_MI_5_Top = self.SoilLitterStruc2Active_Nrel_Top - self.SoilLitterStruc2Active_Nreq_Top  # [Mg/ha]
        self.SoilLitterStruc2Active_Prel_Top = (self.SoilLitterStruc2Active_C_Top + self.SoilLitterStruc2ActiveResp_C_Top) / self.CP_Struc  # [Mg/ha]
        self.SoilLitterStruc2Active_Preq_Top = self.SoilLitterStruc2Active_C_Top / self.CP_Active  # [Mg/ha]
        self.P_MI_5_Top = self.SoilLitterStruc2Active_Prel_Top - self.SoilLitterStruc2Active_Preq_Top  # [Mg/ha]

        self.SoilLitterStruc2SlowResp_C_Top = self.SoilLitterStruc_C_Top * self.k_SoilLitterStrucTop * self.TempLimTop * self.WatLimTop * self.RespFracLitterStruc2Slow  # [Mg/ha]
        # self.report(self.SoilLitterStruc2SlowResp_C_Top, "SLS2SRCT") OKW
        self.SoilLitterStruc2Slow_C_Top = self.SoilLitterStruc_C_Top * self.k_SoilLitterStrucTop * self.TempLimTop * self.WatLimTop * (1 - self.RespFracLitterStruc2Slow)  # [Mg/ha]
        # self.report(self.SoilLitterStruc2Slow_C_Top, "SLS2SCT") OKW
        self.SoilLitterStruc2Slow_Nrel_Top = (self.SoilLitterStruc2Slow_C_Top + self.SoilLitterStruc2SlowResp_C_Top) / self.CN_Struc  # [Mg/ha]
        self.SoilLitterStruc2Slow_Nreq_Top = self.SoilLitterStruc2Slow_C_Top / self.CN_Slow  # [Mg/ha]
        self.N_MI_6_Top = self.SoilLitterStruc2Slow_Nrel_Top - self.SoilLitterStruc2Slow_Nreq_Top  # [Mg/ha]
        self.SoilLitterStruc2Slow_Prel_Top = (self.SoilLitterStruc2Slow_C_Top + self.SoilLitterStruc2SlowResp_C_Top) / self.CP_Struc
        self.SoilLitterStruc2Slow_Preq_Top = self.SoilLitterStruc2Slow_C_Top / self.CP_Slow
        self.P_MI_6_Top = self.SoilLitterStruc2Slow_Prel_Top - self.SoilLitterStruc2Slow_Preq_Top  # [Mg/ha]

        # ------ Soil litter balance, structural  -----------------------------------------------
        self.SoilLitterStruc_C_Top = max(0, self.SoilLitterStruc_C_Top + self.RootLitterStrucIn_C_Top
        - self.SoilLitterStruc2Active_C_Top - self.SoilLitterStruc2ActiveResp_C_Top - self.SoilLitterStruc2Slow_C_Top - self.SoilLitterStruc2SlowResp_C_Top)  # [Mg/ha]
        # self.report(self.SoilLitterStruc_C_Top, "S3LSCT")
        self.SoilLitterStruc_C_TopTot = maptotal(self.SoilLitterStruc_C_Top) / 10000. * self.pixelsize  # [Mg]
        self.SoilLitterStruc_N_Top = max(0, self.SoilLitterStruc_N_Top + self.RootLitterStrucIn_N_Top
        - self.SoilLitterStruc2Active_Nrel_Top - self.SoilLitterStruc2Slow_Nrel_Top)  # [Mg/ha]
        self.SoilLitterStruc_P_Top = max(0, self.SoilLitterStruc_P_Top + self.RootLitterStrucIn_P_Top
        - self.SoilLitterStruc2Active_Prel_Top - self.SoilLitterStruc2Slow_Prel_Top)  # [Mg/ha]

        # ---------------------------------------------------------------------------
        # ------ SOM transformations  -----------------------------------------------
        self.ActiveResp_C_Top = self.Active_C_Top * self.k_ActiveTop * self.WatLimTop * self.TempLimTop * (0.85 - 0.68 * (1 - self.SandTop))  # [Mg/ha]
        self.Active2Slow_C_Top = self.Active_C_Top * self.k_ActiveTop * self.WatLimTop * self.TempLimTop * (1 - (0.85 - 0.68 * (1 - self.SandTop)) - 0.004)  # [Mg/ha]
        self.Active2Passive_C_Top = self.Active_C_Top * self.k_ActiveTop * self.WatLimTop * self.TempLimTop * 0.004  # [Mg/ha]
        self.Active_Nrel_Top = (self.Active2Slow_C_Top + self.Active2Passive_C_Top + self.ActiveResp_C_Top) / self.CN_Active
        self.Active2Slow_Nreq_Top = self.Active2Slow_C_Top / self.CN_Slow  # [Mg/ha]
        self.Active2Passive_Nreq_Top = self.Active2Passive_C_Top / self.CN_Passive  # [Mg/ha]
        self.N_MI_Active_Top = self.Active_Nrel_Top - self.Active2Slow_Nreq_Top - self.Active2Passive_Nreq_Top  # [Mg/ha]
        self.Active_Prel_Top = (self.Active2Slow_C_Top + self.Active2Passive_C_Top + self.ActiveResp_C_Top) / self.CP_Active  # [Mg/ha]
        self.Active2Slow_Preq_Top = self.Active2Slow_C_Top / self.CP_Slow  # [Mg/ha]
        self.Active2Passive_Preq_Top = self.Active2Passive_C_Top / self.CP_Passive  # [Mg/ha]
        self.P_MI_Active_Top = self.Active_Prel_Top - self.Active2Slow_Preq_Top - self.Active2Passive_Preq_Top  # [Mg/ha]

        self.SlowResp_C_Top = self.Slow_C_Top * self.k_SlowTop * self.WatLimTop * self.TempLimTop * self.RespFracGeneral  # [Mg/ha]
        self.Slow2Active_C_Top = self.Slow_C_Top * self.k_SlowTop * self.WatLimTop * self.TempLimTop * 0.42  # [Mg/ha]
        self.Slow2Passive_C_Top = self.Slow_C_Top * self.k_SlowTop * self.WatLimTop * self.TempLimTop * 0.03  # [Mg/ha]
        self.Slow_Nrel_Top = (self.Slow2Active_C_Top + self.Slow2Passive_C_Top + self.SlowResp_C_Top) / self.CN_Slow  # [Mg/ha]
        self.Slow2Active_Nreq_Top = self.Slow2Active_C_Top / self.CN_Active  # [Mg/ha]
        self.Slow2Passive_Nreq_Top = self.Slow2Passive_C_Top / self.CN_Passive  # [Mg/ha]
        self.N_MI_Slow_Top = self.Slow_Nrel_Top - self.Slow2Active_Nreq_Top - self.Slow2Passive_Nreq_Top  # [Mg/ha]
        self.Slow_Prel_Top = (self.Slow2Active_C_Top + self.Slow2Passive_C_Top + self.SlowResp_C_Top) / self.CP_Slow  # [Mg/ha]
        self.Slow2Active_Preq_Top = self.Slow2Active_C_Top / self.CP_Active  # [Mg/ha]
        self.Slow2Passive_Preq_Top = self.Slow2Passive_C_Top / self.CP_Passive  # [Mg/ha]
        self.P_MI_Slow_Top = self.Slow_Prel_Top - self.Slow2Active_Preq_Top - self.Slow2Passive_Preq_Top  # [Mg/ha]

        self.PassiveResp_C_Top = self.Passive_C_Top * self.k_PassiveTop * self.WatLimTop * self.TempLimTop * self.RespFracGeneral  # [Mg/ha]
        self.Passive2Active_C_Top = self.Passive_C_Top * self.k_PassiveTop * self.WatLimTop * self.TempLimTop * (1 - self.RespFracGeneral)  # [Mg/ha]
        self.Passive2Active_Nrel_Top = (self.Passive2Active_C_Top + self.PassiveResp_C_Top) / self.CN_Passive  # [Mg/ha]
        self.Passive2Active_Nreq_Top = self.Passive2Active_C_Top / self.CN_Active  # [Mg/ha]
        self.N_MI_Passive_Top = self.Passive2Active_Nrel_Top - self.Passive2Active_Nreq_Top  # [Mg/ha]
        self.Passive2Active_Prel_Top = (self.Passive2Active_C_Top + self.PassiveResp_C_Top) / self.CP_Passive  # [Mg/ha]
        self.Passive2Active_Preq_Top = self.Passive2Active_C_Top / self.CP_Active  # [Mg/ha]
        self.P_MI_Passive_Top = self.Passive2Active_Prel_Top - self.Passive2Active_Preq_Top  # [Mg/ha]
        # self.report(self.P_MI_Passive_Top, "PMIPasT") ->write tss
        
        # ------ SOM balances topsoil  -----------------------------------------------
        self.Active_C_Top = max(0, self.Active_C_Top + self.SurfLitterMetab2Active_C\
        + self.SurfLitterStruc2Active_C + self.SoilLitterMetab2Active_C_Top
        + self.SoilLitterStruc2Active_C_Top + self.Slow2Active_C_Top + self.Passive2Active_C_Top
        - self.Active2Slow_C_Top - self.Active2Passive_C_Top - self.ActiveResp_C_Top\
        - self.Active_C_Erod_PixTop + self.Act_C_Dep)  # [Mg/ha]
        # self.report(self.Active_C_Top, "actct")
        self.Active_C_TopTot = maptotal(self.Active_C_Top) / 10000. * self.pixelsize  # [Mg]
        self.Active_N_Top = max(0, self.Active_N_Top + self.SurfLitterMetab2Active_Nreq\
        + self.SurfLitterStruc2Active_Nreq + self.SoilLitterMetab2Active_Nreq_Top + 
        self.SoilLitterStruc2Active_Nreq_Top + self.Slow2Active_Nreq_Top + self.Passive2Active_Nreq_Top - self.Active_Nrel_Top)  # [Mg/ha]
        # self.report(self.Active_N_Top, "actnt")
        self.Active_P_Top = max(0, self.Active_P_Top + self.SurfLitterMetab2Active_Preq\
        + self.SurfLitterStruc2Active_Preq + self.SoilLitterMetab2Active_Preq_Top + 
        self.SoilLitterStruc2Active_Preq_Top + self.Slow2Active_Preq_Top + self.Passive2Active_Preq_Top - self.Active_Prel_Top)  # [Mg/ha]
        # self.report(self.Active_P_Top, "actpt")

        self.Slow_C_Top = max(0, self.Slow_C_Top + self.SurfLitterStruc2Slow_C\
        + self.SoilLitterStruc2Slow_C_Top + self.Active2Slow_C_Top - self.Slow2Active_C_Top\
        - self.Slow2Passive_C_Top - self.SlowResp_C_Top - self.Slow_C_Erod_PixTop + self.Slow_C_Dep)  # [Mg/ha]
        # self.report(self.Slow_C_Top, "sloct")
        self.Slow_C_TopTot = maptotal(self.Slow_C_Top) / 10000. * self.pixelsize  # [Mg]
        self.Slow_N_Top = max(0, self.Slow_N_Top + self.SurfLitterStruc2Slow_Nreq\
        + self.SoilLitterStruc2Slow_Nreq_Top + self.Active2Slow_Nreq_Top - self.Slow_Nrel_Top)  # [Mg/ha]
        # self.report(self.Slow_N_Top, "slont")
        self.Slow_P_Top = max(0, self.Slow_P_Top + self.SurfLitterStruc2Slow_Preq\
        + self.SoilLitterStruc2Slow_Preq_Top + self.Active2Slow_Preq_Top - self.Slow_Prel_Top)  # [Mg/ha]
        # self.report(self.Slow_P_Top, "slopt")

        self.Passive_C_Top = max(0, self.Passive_C_Top + self.Active2Passive_C_Top\
        + self.Slow2Passive_C_Top - self.Passive2Active_C_Top - self.PassiveResp_C_Top\
        - self.Passive_C_Erod_PixTop + self.Pass_C_Dep)  # [Mg/ha]
        # self.report(self.Passive_C_Top, "pasct")
        self.Passive_N_Top = max(0, self.Passive_N_Top + self.Active2Passive_Nreq_Top\
        + self.Slow2Passive_Nreq_Top - self.Passive2Active_Nrel_Top)  # [Mg/ha]
        # self.report(self.Passive_N_Top, "pasnt")
        self.Passive_P_Top = max(0, self.Passive_P_Top + self.Active2Passive_Preq_Top\
        + self.Slow2Passive_Preq_Top - self.Passive2Active_Prel_Top)  # [Mg/ha]
        # self.report(self.Passive_P_Top, "paspt")

        self.C_Total_Top = max(0, self.SurfLitterMetab_C + self.SurfLitterStruc_C\
        + self.SoilLitterMetab_C_Top + self.SoilLitterStruc_C_Top\
        + self.Active_C_Top + self.Slow_C_Top + self.Passive_C_Top)  # [Mg/ha]
        # self.report(self.C_Total_Top, "CTotTop") # anderes Format in txt
        
        self.CO2_C_Total_Top = (self.SurfLitterMetabResp_C + self.SurfLitterStrucResp2Active_C\
        + self.SurfLitterStrucResp2Slow_C + self.SoilLitterMetabResp_C_Top + 
        self.SoilLitterStruc2ActiveResp_C_Top + self.SoilLitterStruc2SlowResp_C_Top\
        + self.ActiveResp_C_Top + self.SlowResp_C_Top + self.PassiveResp_C_Top + 
        self.Burn_SurfMetabC + self.Burn_SurfStrucC)  # [Mg/ha]

        # ------ N mineralisation / immobilisation, total  -----------------------------------------
        self.N_MinImm_Top = self.N_MI_1 + self.N_MI_2 + self.N_MI_3 + self.N_MI_4_Top\
        + self.N_MI_5_Top + self.N_MI_6_Top + self.N_MI_Active_Top + self.N_MI_Slow_Top + self.N_MI_Passive_Top  # [Mg/ha]
        self.N_MinImm_Top_Cum = self.N_MinImm_Top_Cum + self.N_MinImm_Top
        # self.report(self.N_MinImm_Top_Cum, "nminimC")
        # ------ P mineralisation / immobilisation, total  ---------------------------------
        self.P_MinImm_Top = self.P_MI_1 + self.P_MI_2 + self.P_MI_3 + self.P_MI_4_Top\
        + self.P_MI_5_Top + self.P_MI_6_Top + self.P_MI_Active_Top + self.P_MI_Slow_Top + self.P_MI_Passive_Top  # [Mg/ha]
        # self.P_MinImm_Top = ifthenelse(self.P_MinImm_Top > 0, self.P_MinImm_Top * (1 - self.P_SorpCoeff), self.P_MinImm_Top)

        # ------ K mineralisation, total  -----------------------------------------------
        self.K_min_Top = self.K_M_1 + self.K_M_4_Top  # [Mg/ha]
        # self.report(self.K_min_Top, "kmint")
        # ---------------------------------------------------------------------
        # ------ Subsoil  -----------------------------------------------------
        # ---------------------------------------------------------------------
        self.TempLimSub = 1.026 * exp(-0.5 * ((self.SoilTSub - 31.5) / 8.871) ** 2.)  # []
        # self.report(self.TempLimSub, "tlims")
        self.WatLimSub = ifthenelse(pcror(self.FCSub == 0, exp(-6. * self.SubWat / self.FCSub) == -0.25), 0,\
        1 / (1. + 4 * exp(-6. * self.SubWat / self.FCSub)))  # []
        # self.report(self.WatLimSub, "wlims")

        # ------ Soil litter flows, metabolic  -----------------------------------------------
        self.CN_SoilLitterMetab_Sub = ifthenelse(self.SoilLitterMetab_N_Sub == 0, 25, max(10, self.SoilLitterMetab_C_Sub / self.SoilLitterMetab_N_Sub))  # []
        self.SoilLitterMetabResp_C_Sub = ifthenelse(self.CN_SoilLitterMetab_Sub > 1.75 * self.CNtarget_Metab, 0,
        self.SoilLitterMetab_C_Sub * self.k_SoilLitterMetabSub * self.TempLimSub * self.WatLimSub * self.RespFracGeneral)  # [Mg/ha]
        self.SoilLitterMetab2Active_C_Sub = ifthenelse(self.CN_SoilLitterMetab_Sub > 1.75 * self.CNtarget_Metab, 0,
        self.SoilLitterMetab_C_Sub * self.k_SoilLitterMetabSub * self.TempLimSub * self.WatLimSub * (1 - self.RespFracGeneral))  # [Mg/ha]
        self.SoilLitterMetab2Active_Nrel_Sub = ifthenelse(self.CN_SoilLitterMetab_Sub == 0, 0, (self.SoilLitterMetab2Active_C_Sub + self.SoilLitterMetabResp_C_Sub) / self.CN_SoilLitterMetab_Sub)  # [Mg/ha]
        self.SoilLitterMetab2Active_Nreq_Sub = self.SoilLitterMetab2Active_C_Sub / self.CN_Active  # [Mg/ha]
        self.N_MI_4_Sub = self.SoilLitterMetab2Active_Nrel_Sub - self.SoilLitterMetab2Active_Nreq_Sub  # [Mg/ha]
        self.SoilLitterMetab2Active_Prel_Sub = ifthenelse(self.CP_SoilLitterMetab_Sub == 0, 0,
        (self.SoilLitterMetab2Active_C_Sub + self.SoilLitterMetabResp_C_Sub) / self.CP_SoilLitterMetab_Sub)
        self.SoilLitterMetab2Active_Preq_Sub = self.SoilLitterMetab2Active_C_Sub / self.CP_Active
        self.P_MI_4_Sub = self.SoilLitterMetab2Active_Prel_Sub - self.SoilLitterMetab2Active_Preq_Sub  # [Mg/ha]
        self.K_M_4_Sub = self.SoilLitterMetab_K_Sub * self.K_relrate

        # ------ Soil litter stocks, metabolic    -----------------------------------------------
        self.SoilLitterMetab_C_Sub = max(0, self.SoilLitterMetab_C_Sub + self.RootLitterMetabIn_C_Sub - self.SoilLitterMetabResp_C_Sub - self.SoilLitterMetab2Active_C_Sub)  # [Mg/ha]
        self.SoilLitterMetab_C_SubTot = maptotal(self.SoilLitterMetab_C_Sub) / 10000. * self.pixelsize  # [Mg]
        self.SoilLitterMetab_N_Sub = max(0, self.SoilLitterMetab_N_Sub + self.RootLitterMetabIn_N_Sub - self.SoilLitterMetab2Active_Nrel_Sub)  # [Mg/ha]
        self.SoilLitterMetab_P_Sub = max(0, self.SoilLitterMetab_P_Sub + self.RootLitterMetabIn_P_Sub - self.SoilLitterMetab2Active_Prel_Sub)  # [Mg/ha]
        self.SoilLitterMetab_K_Sub = max(0, self.SoilLitterMetab_K_Sub + self.RootLitterMetabIn_K_Sub - self.K_M_4_Sub)  # [Mg/ha]
        # -------------------------------------------------------------------------------------
        # ------ Soil litter flows, structural    -----------------------------------------------
        self.SoilLitterStruc2ActiveResp_C_Sub = self.SoilLitterStruc_C_Sub * self.k_SoilLitterStrucSub * self.TempLimSub * self.WatLimSub * self.RespFracGeneral  # [Mg/ha]
        self.SoilLitterStruc2Active_C_Sub = self.SoilLitterStruc_C_Sub * self.k_SoilLitterStrucSub * self.TempLimSub * self.WatLimSub * (1 - self.RespFracGeneral)  # [Mg/ha]
        self.SoilLitterStruc2Active_Nrel_Sub = (self.SoilLitterStruc2Active_C_Sub + self.SoilLitterStruc2ActiveResp_C_Sub) / self.CN_Struc  # [Mg/ha]
        self.SoilLitterStruc2Active_Nreq_Sub = self.SoilLitterStruc2Active_C_Sub / self.CN_Active  # [Mg/ha]
        self.N_MI_5_Sub = self.SoilLitterStruc2Active_Nrel_Sub - self.SoilLitterStruc2Active_Nreq_Sub  # [Mg/ha]
        self.SoilLitterStruc2Active_Prel_Sub = (self.SoilLitterStruc2Active_C_Sub + self.SoilLitterStruc2ActiveResp_C_Sub) / self.CP_Struc
        self.SoilLitterStruc2Active_Preq_Sub = self.SoilLitterStruc2Active_C_Sub / self.CP_Active
        self.P_MI_5_Sub = self.SoilLitterStruc2Active_Prel_Sub - self.SoilLitterStruc2Active_Preq_Sub  # [Mg/ha]

        self.SoilLitterStruc2SlowResp_C_Sub = self.SoilLitterStruc_C_Sub * self.k_SoilLitterStrucSub * self.TempLimSub * self.WatLimSub * self.RespFracLitterStruc2Slow  # [Mg/ha]
        self.SoilLitterStruc2Slow_C_Sub = self.SoilLitterStruc_C_Sub * self.k_SoilLitterStrucSub * self.TempLimSub * self.WatLimSub * (1 - self.RespFracLitterStruc2Slow)  # [Mg/ha]
        self.SoilLitterStruc2Slow_Nrel_Sub = (self.SoilLitterStruc2Slow_C_Sub + self.SoilLitterStruc2SlowResp_C_Sub) / self.CN_Struc  # [Mg/ha]
        self.SoilLitterStruc2Slow_Nreq_Sub = self.SoilLitterStruc2Slow_C_Sub / self.CN_Slow  # [Mg/ha]
        self.N_MI_6_Sub = self.SoilLitterStruc2Slow_Nrel_Sub - self.SoilLitterStruc2Slow_Nreq_Sub  # [Mg/ha]
        self.SoilLitterStruc2Slow_Prel_Sub = (self.SoilLitterStruc2Slow_C_Sub + self.SoilLitterStruc2SlowResp_C_Sub) / self.CP_Struc  # [Mg/ha]
        self.SoilLitterStruc2Slow_Preq_Sub = self.SoilLitterStruc2Slow_C_Sub / self.CP_Slow  # [Mg/ha]
        self.P_MI_6_Sub = self.SoilLitterStruc2Slow_Prel_Sub - self.SoilLitterStruc2Slow_Preq_Sub  # [Mg/ha]

        # ------ Soil litter stocks, structural     -----------------------------------------------
        self.SoilLitterStruc_C_Sub = max(0, self.SoilLitterStruc_C_Sub + self.RootLitterStrucIn_C_Sub - self.SoilLitterStruc2Active_C_Sub - self.SoilLitterStruc2ActiveResp_C_Sub - self.SoilLitterStruc2Slow_C_Sub - self.SoilLitterStruc2SlowResp_C_Sub)  # [Mg/ha]
        self.SoilLitterStruc_C_SubTot = maptotal(self.SoilLitterStruc_C_Sub) / 10000. * self.pixelsize  # [Mg]
        self.SoilLitterStruc_N_Sub = max(0, self.SoilLitterStruc_N_Sub + self.RootLitterStrucIn_N_Sub - self.SoilLitterStruc2Active_Nrel_Sub - self.SoilLitterStruc2Slow_Nrel_Sub)  # [Mg/ha]
        self.SoilLitterStruc_P_Sub = max(0, self.SoilLitterStruc_P_Sub + self.RootLitterStrucIn_P_Sub - self.SoilLitterStruc2Active_Prel_Sub - self.SoilLitterStruc2Slow_Prel_Sub)  # [Mg/ha]

        # -----------------------------------------------------------------
        # ------ SOM flows    -----------------------------------------------
        self.ActiveResp_C_Sub = self.Active_C_Sub * self.k_ActiveSub * self.WatLimSub * self.TempLimSub * (0.85 - 0.68 * (1 - self.SandSub))  # [Mg/ha]
        self.Active2Slow_C_Sub = self.Active_C_Sub * self.k_ActiveSub * self.WatLimSub * self.TempLimSub * (1 - (0.85 - 0.68 * (1 - self.SandSub)) - 0.004)  # [Mg/ha]
        self.Active2Passive_C_Sub = self.Active_C_Sub * self.k_ActiveSub * self.WatLimSub * self.TempLimSub * 0.004  # [Mg/ha]
        self.Active_Nrel_Sub = (self.Active2Slow_C_Sub + self.Active2Passive_C_Sub + self.ActiveResp_C_Sub) / self.CN_Active
        self.Active2Slow_Nreq_Sub = self.Active2Slow_C_Sub / self.CN_Slow  # [Mg/ha]
        self.Active2Passive_Nreq_Sub = self.Active2Passive_C_Sub / self.CN_Passive  # [Mg/ha]
        self.N_MI_Active_Sub = self.Active_Nrel_Sub - self.Active2Slow_Nreq_Sub - self.Active2Passive_Nreq_Sub  # [Mg/ha]
        self.Active_Prel_Sub = (self.Active2Slow_C_Sub + self.Active2Passive_C_Sub + self.ActiveResp_C_Sub) / self.CP_Active
        self.Active2Slow_Preq_Sub = self.Active2Slow_C_Sub / self.CP_Slow
        self.Active2Passive_Preq_Sub = self.Active2Passive_C_Sub / self.CP_Passive
        self.P_MI_Active_Sub = self.Active_Prel_Sub - self.Active2Slow_Preq_Sub - self.Active2Passive_Preq_Sub  # [Mg/ha]

        self.SlowResp_C_Sub = self.Slow_C_Sub * self.k_SlowSub * self.WatLimSub * self.TempLimSub * self.RespFracGeneral  # [Mg/ha]
        self.Slow2Active_C_Sub = self.Slow_C_Sub * self.k_SlowSub * self.WatLimSub * self.TempLimSub * 0.42  # [Mg/ha]
        self.Slow2Passive_C_Sub = self.Slow_C_Sub * self.k_SlowSub * self.WatLimSub * self.TempLimSub * 0.03  # [Mg/ha]
        self.Slow_Nrel_Sub = (self.Slow2Active_C_Sub + self.Slow2Passive_C_Sub + self.SlowResp_C_Sub) / self.CN_Slow  # [Mg/ha]
        self.Slow2Active_Nreq_Sub = self.Slow2Active_C_Sub / self.CN_Active  # [Mg/ha]
        self.Slow2Passive_Nreq_Sub = self.Slow2Passive_C_Sub / self.CN_Passive  # [Mg/ha]
        self.N_MI_Slow_Sub = self.Slow_Nrel_Sub - self.Slow2Active_Nreq_Sub - self.Slow2Passive_Nreq_Sub  # [Mg/ha]
        self.Slow_Prel_Sub = (self.Slow2Active_C_Sub + self.Slow2Passive_C_Sub + self.SlowResp_C_Sub) / self.CP_Slow
        self.Slow2Active_Preq_Sub = self.Slow2Active_C_Sub / self.CP_Active
        self.Slow2Passive_Preq_Sub = self.Slow2Passive_C_Sub / self.CP_Passive
        self.P_MI_Slow_Sub = self.Slow_Prel_Sub - self.Slow2Active_Preq_Sub - self.Slow2Passive_Preq_Sub  # [Mg/ha]

        self.PassiveResp_C_Sub = self.Passive_C_Sub * self.k_PassiveSub * self.WatLimSub * self.TempLimSub * self.RespFracGeneral  # [Mg/ha]
        self.Passive2Active_C_Sub = self.Passive_C_Sub * self.k_PassiveSub * self.WatLimSub * self.TempLimSub * (1 - self.RespFracGeneral)  # [Mg/ha]
        self.Passive2Active_Nrel_Sub = (self.Passive2Active_C_Sub + self.PassiveResp_C_Sub) / self.CN_Passive  # [Mg/ha]
        self.Passive2Active_Nreq_Sub = self.Passive2Active_C_Sub / self.CN_Active  # [Mg/ha]
        self.N_MI_Passive_Sub = self.Passive2Active_Nrel_Sub - self.Passive2Active_Nreq_Sub  # [Mg/ha]
        self.Passive2Active_Prel_Sub = (self.Passive2Active_C_Sub + self.PassiveResp_C_Sub) / self.CP_Passive  # [Mg/ha]
        self.Passive2Active_Preq_Sub = self.Passive2Active_C_Sub / self.CP_Active  # [Mg/ha]
        self.P_MI_Passive_Sub = self.Passive2Active_Prel_Sub - self.Passive2Active_Preq_Sub  # [Mg/ha]
        # self.report(self.P_MI_Passive_Sub, "PMIPasS")

        # ------ SOM stocks subsoil     -----------------------------------------------
        self.Active_C_Sub = max(0, self.Active_C_Sub + self.SoilLitterMetab2Active_C_Sub + self.SoilLitterStruc2Active_C_Sub + self.Slow2Active_C_Sub + self.Passive2Active_C_Sub
        - self.Active2Slow_C_Sub - self.Active2Passive_C_Sub - self.ActiveResp_C_Sub - self.Active_C_Erod_PixSub)  # [Mg/ha]
        # self.report(self.Active_C_Sub, "actcs")
        self.Active_C_SubTot = maptotal(self.Active_C_Sub) / 10000. * self.pixelsize  # [Mg]
        self.Active_N_Sub = max(0, self.Active_N_Sub + self.SoilLitterMetab2Active_Nreq_Sub + self.SoilLitterStruc2Active_Nreq_Sub + self.Slow2Active_Nreq_Sub + self.Passive2Active_Nreq_Sub - self.Active_Nrel_Sub)  # [Mg/ha]
        # self.report(self.Active_N_Sub, "actns")
        self.Active_P_Sub = max(0, self.Active_P_Sub + self.SoilLitterMetab2Active_Preq_Sub + self.SoilLitterStruc2Active_Preq_Sub + self.Slow2Active_Preq_Sub + self.Passive2Active_Preq_Sub - self.Active_Prel_Sub)  # [Mg/ha]
        # self.report(self.Active_P_Sub, "actps")

        self.Slow_C_Sub = max(0, self.Slow_C_Sub + self.SoilLitterStruc2Slow_C_Sub + self.Active2Slow_C_Sub - self.Slow2Active_C_Sub - self.Slow2Passive_C_Sub - self.SlowResp_C_Sub - self.Slow_C_Erod_PixSub)  # [Mg/ha]
        # self.report(self.Slow_C_Sub, "slocs")
        self.Slow_C_SubTot = maptotal(self.Slow_C_Sub) / 10000. * self.pixelsize  # [Mg]
        self.Slow_N_Sub = max(0, self.Slow_N_Sub + self.SoilLitterStruc2Slow_Nreq_Sub + self.Active2Slow_Nreq_Sub - self.Slow_Nrel_Sub)  # [Mg/ha]
        # self.report(self.Slow_N_Sub, "slons")
        self.Slow_P_Sub = max(0, self.Slow_P_Sub + self.SoilLitterStruc2Slow_Preq_Sub + self.Active2Slow_Preq_Sub - self.Slow_Prel_Sub)  # [Mg/ha]
        # self.report(self.Slow_P_Sub, "slops")

        self.Passive_C_Sub = max(0, self.Passive_C_Sub + self.Active2Passive_C_Sub + self.Slow2Passive_C_Sub - self.Passive2Active_C_Sub - self.PassiveResp_C_Sub - self.Passive_C_Erod_PixSub)  # [Mg/ha]
        # self.report(self.Passive_C_Sub, "pascs")
        self.Passive_N_Sub = max(0, self.Passive_N_Sub + self.Active2Passive_Nreq_Sub + self.Slow2Passive_Nreq_Sub - self.Passive2Active_Nrel_Sub)  # [Mg/ha]
        # self.report(self.Passive_N_Sub, "pasns")
        self.Passive_P_Sub = max(0, self.Passive_P_Sub + self.Active2Passive_Preq_Sub + self.Slow2Passive_Preq_Sub - self.Passive2Active_Prel_Sub)
        # self.report(self.Passive_P_Sub, "pasps")


        self.C_Total_Sub = self.SoilLitterMetab_C_Sub + self.SoilLitterStruc_C_Sub\
        + self.Active_C_Sub + self.Slow_C_Sub + self.Passive_C_Sub  # [Mg/ha]
        # self.report(self.C_Total_Sub, "CTotSub")
        self.CO2_C_Total_Sub = (self.SoilLitterMetabResp_C_Sub + self.SoilLitterStruc2ActiveResp_C_Sub + self.SoilLitterStruc2SlowResp_C_Sub + self.ActiveResp_C_Sub + self.SlowResp_C_Sub + self.PassiveResp_C_Sub)  # [Mg/ha]

        # ------ N mineralisation / immobilisation, total  -----------------------------------------------
        self.N_MinImm_Sub = self.N_MI_4_Sub + self.N_MI_5_Sub + self.N_MI_6_Sub + self.N_MI_Active_Sub + self.N_MI_Slow_Sub + self.N_MI_Passive_Sub  # [Mg/ha]
        self.N_MinImm_Sub_Cum = self.N_MinImm_Sub_Cum + self.N_MinImm_Sub
        # self.report(self.N_MinImm_Sub_Cum, "NMnImSC")
        # ------ P mineralisation / immobilisation, total  -----------------------------------------------
        self.P_MinImm_Sub = self.P_MI_4_Sub + self.P_MI_5_Sub + self.P_MI_6_Sub + self.P_MI_Active_Sub + self.P_MI_Slow_Sub + self.P_MI_Passive_Sub  # [Mg/ha]
        # self.report(self.P_MinImm_Sub, "PMnImS")
        # ------ K mineralisation, total  -----------------------------------------------
        self.K_min_Sub = self.K_M_4_Sub
        # self.report(self.K_min_Sub, "kmins")

        # ------ Sum up over profile  -----------------------------------------------
        self.C_Total_Profile = max(0, self.C_Total_Top + self.C_Total_Sub)  # [Mg/ha]
        self.C_Total_Profile_Tot = maptotal(self.C_Total_Profile) / 10000. * self.pixelsize  # [Mg]
        self.C_RootRespiration = self.MaintRespirationRoot / 30. * 12  # [MgC/ha/d] 12/30 = Conversion from [MgCH2O/ha/d]
        # self.report(self.C_RootRespiration, "crootres")
        self.CO2_C_Profile = max(0, self.CO2_C_Total_Top + self.CO2_C_Total_Sub + self.C_RootRespiration)  # [Mg/ha]
        self.CO2_C_ProfileTot = maptotal(self.CO2_C_Profile) / 10000. * self.pixelsize  # [Mg]
        self.CO2_C_Profile_Cum = self.CO2_C_Profile_Cum + self.CO2_C_Profile  # [Mg/ha]
        # self.report(self.CO2_C_Profile_Cum, "CO2ProfC")
        self.CO2_C_Profile_CumTot = maptotal(self.CO2_C_Profile_Cum) / 10000. * self.pixelsize  # [Mg]
        # self.report(self.CO2_C_Profile_CumTot, "CO2PrfC") anderes Format
        # ------ Overall C in vegetation and soil  -----------------------------------------------
        # self.C_Veg_Soil_Tot = self.C_Veg_Tot + self.C_Total_Profile_Tot
        # # report cvstot.out = timeoutput(TestPoints, self.C_Veg_Soil_Tot)

# Einfaedeln erodep nicht vergessen!!!!!!!!!!!!    
        # §§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§
        # §§§§§§ EROSION §§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§
        # §§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§

        self.EntrainmentCoeffBarePlot = ifthenelse(self.TopSDepth > 0, self.EntrainmentCoeffBarePlotTop, self.EntrainmentCoeffBarePlotSub)  # beinhaltet Kohaesion
        # CM version:
        self.CoverFactor = max(0, min(1, self.canopyCover + self.Weed_cover + self.CovEffLitter * (self.SurfLitterStruc_C + self.SurfLitterMetab_C)))  # [] range 0 - 1.
        # self.report(self.CoverFactor, "covfac")

        # # Reduzierte Wirksamkeit hoher Wassermengen:
        self.ContactCoeff = ifthenelse(self.LandscapeRunoff_mm == 0, 0, 1 / (0.05 * self.LandscapeRunoff_mm + 1))  # [1/mm] Je staerker der Strom desto geringer sein wirksamer Anteil (absolute wirksame Menge steigt aber dennoch an)

        # GC version :
        # self.CoverFactor = max(0, min(1, self.CoverCanopy + self.CoverWeed + self.CovEffLitter * (self.SurfLitterStruc_C + self.SurfLitterMetab_C)))    # [] range 0-1.
        self.plough_span_max = 30    # [days]
        self.plough_span = ifthenelse(self.plough_event == 1, self.plough_span_max, max(scalar(0), self.plough_span - 1))
        self.plough_erodibility = ifthenelse(self.plough_event == 1, 0.25,\
        ifthenelse(self.plough_span > 0, max(self.plough_erodibility - 0.006, 0), 0)) # [] dynamic plouhging effect on erodibility

        erodep_erosion_called = False
        for module in self.modules:
# insert and self.daily_rain_nonspat > 10, but this may lead to hick-up on day 1 if there is no rain (missing initialisation)
            if callable(getattr(module, 'erodepErosion', None)):# and self.daily_rain_nonspat > 10:
                module.erodepErosion(self)
                erodep_erosion_called = True

        if erodep_erosion_called:
            self.SurfLitterMetab_C = self.get_module('erosionModule').surf_lm_C  # [Mg/ha]
            self.report(self.SurfLitterMetab_C, "luc_t")
            self.TopSDepth = self.get_module('erosionModule').tops_depth
            self.SubSDepth = self.get_module('erosionModule').subs_depth        
            # Why not E_soil_av_top?
            # self.TopSoilMass = self.get_module('erosionModule').E_soil_av_top
            self.SubSoilMass = self.get_module('erosionModule').E_soil_av_sub
    
            # Right now sand_sl1 and 2 and clay_sl1 and 2 are not updated (equations commented), so we don't need to export them to lucia        
            # lupy.SandTop = self.sand_sl1
            # lupy.ClayTop = self.clay_sl1            
            # self.sand_sl2 = lupy.SandSub
            # self.clay_sl2 = lupy.ClaySub
            self.N_depos_runon = self.get_module('erosionModule').N_inf_runon
            self.P_depos_runon = self.get_module('erosionModule').P_inf_runon
            self.K_depos_runon = self.get_module('erosionModule').K_inf_runon
            self.report(self.K_depos_runon, "kdep_e")

        else:

            # Hoher Exponent in der self.Erodibility - Gleichung erhoeht Einfluss des covers auf self.Erodibility (dh diese nimmt mit steigendem Cover exponentiell ab, bei     - 0.05 fast linear)
            self.Erodibility = 0.1 * ifthenelse(self.Terrestrial == 1,\
            max(0, 2.7 * sin(atan(self.Slope)) * (1 - self.CoverFactor) * self.EntrainmentCoeffBarePlot\
            * exp(-0.05 * self.CoverFactor)) * (1 + self.plough_erodibility), 0)  # [Mg/ha/mm runoff]
            
            self.TransCap = ifthenelse(self.Pits == 1, scalar(0), self.SedConc_thresh * self.LandscapeRunoff_mm * 10)  # [Mg/m^3] * [L/m^2] * 10  =     [Mg/ha]. Pits ... in abflusslosen Senken faellt alles geloeste Sediment aus
            # self.report(self.TransCap, "transcap")
            # # Hier entsteht keine self.Deposition ueber self.TransCap
            # # Boden wird entsprechend erosive force bzw Wassermenge mitgerissen, also self.LandscapeRunoff_mm
            # # Begrenzung auf self.TransCap ist wichtig fuer NPK - Transport weiter unten
            self.SedLoadPix = min(self.TransCap, (self.TopSDepth * self.BDTop + 0.9 * self.SubSDepth * self.BDSub) * 100, self.ContactCoeff * self.LandscapeRunoff_mm * self.Erodibility)  # [Mg/ha/mm] * [mm]    =  [Mg/ha]
            # self.report(self.SedLoadPix, "sedpix")
            sedl_pix_cov = max(0, cover(self.SedLoadPix, areaaverage(self.SedLoadPix, self.AreaMap)))
            # self.report(sedl_pix_cov, "sedpxcv")
            self.SedLoadPixTop = min(self.TopSDepth * self.BDTop * 100, self.SedLoadPix)  # [Mg/ha]
            # self.report(self.SedLoadPixTop, "sedpixT")
            self.SedLoadPixSub = max(0, self.SedLoadPix - self.SedLoadPixTop)  # [Mg/ha]
            # self.SedLoadPixCum = self.SedLoadPix + self.SedLoadPixCum # [Mg/ha]
            # self.report(self.SedLoadPixCum, "SdLdPxC")
            # self.SedLoadPixTot = maptotal(self.SedLoadPix) # [Mg/ha]
    
            # # Max die Haelfte des Unterbodens (0.5 * self.SubSDepth) kann je Zeitschritt abgetragen werden
            soil_mass = (self.TopSDepth * self.BDTop + self.SubSDepth * self.BDSub) * 100
            soil_mass_cov = max(0, min(self.TransCap, cover(soil_mass, areaaverage(soil_mass, self.AreaMap))))
            self.SedLoadLand = accucapacityflux(self.LDD, sedl_pix_cov, soil_mass_cov)  # [Mg/ha]
            # self.SedLoadLand = accucapacityflux(self.LDD, self.SedLoadPix, soil_mass_cov)  # [Mg/ha]
            # self.report(self.SedLoadLand, "sedldln")
            self.DepLandTransCap = accucapacitystate(self.LDD, sedl_pix_cov, soil_mass_cov)  # [Mg/ha]
            # This report gives a true upper left corner pixel, which should be mv!
            # self.report(self.DepLandTransCap, "depland")
            # Jetzt im accucapacity term enthalten: self.SedLoadLand = min((self.TopSDepth * self.BDTop + 0.5 * self.SubSDepth * self.BDSub) * 100, self.SedLoadLand)
            self.SedLoadLand_Cum = self.SedLoadLand_Cum + self.SedLoadLand  # [Mg/ha]
    
            # ------ Deposition     -----------------------------------------------
            self.SedConc = ifthenelse(self.LandscapeRunoff_mm == 0, 0, min(self.SedConc_thresh, 0.1 * self.SedLoadLand / self.LandscapeRunoff_mm))  # [Mg/ha]/[L/m^2] = [Mg/m^3]
            self.DepLandRunOn = self.LandscapeRunon_mm * self.SedConc * 10  # [L/m^2] * [Mg/m^3] * 10  =  [Mg/ha]
            
            # All IC list elements of Deposition have been added up before
            self.Deposition = ifthenelse(self.Lakes == 1, areaaverage(self.DepLandTransCap + self.DepLandRunOn, self.LandCover), self.DepLandTransCap + self.DepLandRunOn)  # [Mg/ha]
            self.Deposition_Cum = self.Deposition + self.Deposition_Cum
            self.DepositionTot = maptotal(self.Deposition)
    
            # ------ Mass balance  -----------------------------------------------
            self.TopSDepth = self.TopSDepthOnceEroded  # [cm]
            # self.report(self.TopSDepth, "topsd")
            self.TopSDepthOnceEroded = ifthenelse(pcror(self.BDTop == 0, self.TopSDepth == 0), 0, max(0, self.TopSDepth + (self.Deposition - self.SedLoadPixTop) / (self.BDTop * 100.)))  # [cm] Meaning: Remaining topsoil depth once erosion has been considered
            # self.report(self.TopSDepthOnceEroded, "topsder")
            self.SubSDepth = self.SubSDepthEroded  # SubSDepth of the previous time step after erosion
            # self.SubSDepthEroded = if(self.TopSDepth > 0, self.SubSDepth, max(0.001, self.SubSDepth + (self.Deposition - self.SedLoadPixSub) / (self.BDSub * 100.))) # [cm]
            # self.SubSDepthEroded = max(0.001, self.SubSDepth + (self.Deposition - self.SedLoadPixSub) / (self.BDSub * 100.)) # [cm]
            self.SubSDepthEroded = max(0.001, self.SubSDepth - self.SedLoadPixSub / (self.BDSub * 100.))  # [cm]
            # self.report(self.SubSDepthEroded, "subsder")
            self.TopSoilLoss = self.TopSDepth - self.TopSDepthOnceEroded  # [cm]
            # self.report(self.TopSoilLoss, "soilosT")
            self.SubSoilLoss = self.SubSDepth - self.SubSDepthEroded  # [cm]
            # self.report(self.SubSoilLoss, "soilosS")
            self.SoilLoss = self.TopSoilLoss + self.SubSoilLoss  # [cm]
            self.SoilLossCum = self.SoilLossCum + self.SoilLoss
            # self.report(self.SoilLossCum, "SoiLosC")
            self.LossBal = maptotal(self.SoilLoss)
            self.LossBalTop = maptotal(self.TopSoilLoss)
            self.LossBalSub = maptotal(self.SubSoilLoss)
            # self.C_Eroded = if(self.BDTop * self.TopSDepth == 0, 0, self.SedLoadLand * self.C_Total_Top / (self.BDTop * self.TopSDepth)) # [Mg/ha]
    
            # ------ N translocation  -----------------------------------------------
            # # Im folgenden steht TopSDepth, nicht TopSDepthOnceEroded, weil sich auch N_Soil_Av_Top auf den vorigen time step bezieht
            self.N_Soil_Av_Top_Conc = ifthenelse(pcrand(self.TopSDepth > 0, self.BDTop > 0),\
            self.N_Soil_Av_Top / self.TopSDepth / self.BDTop * 0.01, 0)  # [Mg/ha]/[cm]/[Mg/m^3] * 0.01  =     [Mg/Mg] N concentration in Topsoil
            self.N_Soil_Av_Sub_Conc = self.N_Soil_Av_Sub / self.SubSDepth / self.BDSub * 0.01  # [Mg/ha]/[cm]/[Mg/m^3] * 100  =     [Mg/Mg]
            # Hier muss ein Mischfaktor rein, wenn der restliche Oberboden abgetragen wird:
            self.Sed_N_av_PixTop = self.SedLoadPixTop * self.N_Soil_Av_Top_Conc  #    [Mg/ha] [Mg/Mg]     =    [Mg/ha] N loss through erosion per pixel
            self.Sed_N_av_PixTop_cov = max(0, cover(self.Sed_N_av_PixTop, areaaverage(self.Sed_N_av_PixTop, self.AreaMap)))
            self.Sed_N_av_PixSub = self.SedLoadPixSub * self.N_Soil_Av_Sub_Conc  #    [Mg/ha] [Mg/Mg]     =    [Mg/ha] N loss through erosion per pixel
            self.Sed_N_av_PixSub_cov = max(0, cover(self.Sed_N_av_PixSub, areaaverage(self.Sed_N_av_PixSub, self.AreaMap)))
            self.Sed_N_av_Land = accuflux(self.LDD, self.Sed_N_av_PixTop_cov + self.Sed_N_av_PixSub_cov)  # [Mg/ha] N in Runoff_Land
            self.Runoff_N_conc = ifthenelse(self.LandscapeRunoff_mm == 0, 0, 0.1 * self.Sed_N_av_Land / self.LandscapeRunoff_mm)  # [Mg/ha] / [mm] * 0.1  =     [Mg/m^3] N Konz in run - off
            self.N_depos_runon = self.LandscapeRunon_mm * self.Runoff_N_conc * 10  # [mm] * [Mg/m^3] * 10  =  [Mg/ha] Deponiertes N aus run - on
    
            # ------ P translocation  -----------------------------------------------
            self.P_Soil_Av_Top_Conc = ifthenelse(pcrand(self.TopSDepth > 0, self.BDTop > 0), self.P_Soil_Av_Top / self.TopSDepth / self.BDTop * 0.01, 0)  # [Mg/ha]/[cm]/[Mg/m^3] * 0.01  =     [Mg/Mg] P concentration in Topsoil
            self.P_Soil_Av_Sub_Conc = self.P_Soil_Av_Sub / self.SubSDepth / self.BDSub * 0.01  # [Mg/ha]/[cm]/[Mg/m^3] * 100  =     [Mg/Mg]
            self.Sed_P_av_PixTop = self.SedLoadPixTop * self.P_Soil_Av_Top_Conc  #    [Mg/ha] [Mg/Mg]     =    [Mg/ha] P loss through erosion per pixel
            self.Sed_P_av_PixTop_cov = max(0, cover(self.Sed_P_av_PixTop, areaaverage(self.Sed_P_av_PixTop, self.AreaMap)))
            self.Sed_P_av_PixSub = self.SedLoadPixSub * self.P_Soil_Av_Sub_Conc  #    [Mg/ha] [Mg/Mg]     =    [Mg/ha] P loss through erosion per pixel
            self.Sed_P_av_PixSub_cov = max(0, cover(self.Sed_P_av_PixSub, areaaverage(self.Sed_P_av_PixSub, self.AreaMap)))
            self.Sed_P_av_Land = accuflux(self.LDD, self.Sed_P_av_PixTop_cov + self.Sed_P_av_PixSub_cov)  # [Mg/ha] P in Runoff_Land
            self.Runoff_P_conc = ifthenelse(self.LandscapeRunoff_mm == 0, 0, 0.1 * self.Sed_P_av_Land / self.LandscapeRunoff_mm)  # [Mg/ha] / [mm] * 0.1  =     [Mg/m^3] P Konz in run - off
            self.P_depos_runon = self.LandscapeRunon_mm * self.Runoff_P_conc * 10  # [mm] * [Mg/m^3] * 10  =  [Mg/ha] Deponiertes P aus run - on
            # self.report(self.P_depos_runon, "PDepROn")
    
            # ------ K translocation  -----------------------------------------------
            self.K_Soil_Av_Top_Conc = ifthenelse(pcrand(self.TopSDepth > 0, self.BDTop > 0), self.K_Soil_Av_Top / self.TopSDepth / self.BDTop * 0.01, 0)  # [Mg/ha]/[cm]/[Mg/m^3] * 100     =    [Mg/Mg] K concentration in Topsoil
            self.K_Soil_Av_Sub_Conc = self.K_Soil_Av_Sub / self.SubSDepth / self.BDSub * 0.01  # [Mg/ha]/[cm]/[Mg/m^3] * 100  =     [Mg/Mg]
            self.Sed_K_av_PixTop = self.SedLoadPixTop * self.K_Soil_Av_Top_Conc  #    [Mg/ha] [Mg/Mg]     =    [Mg/ha] K  loss through erosion per pixel
            self.Sed_K_av_PixTop_cov = max(0, cover(self.Sed_K_av_PixTop, areaaverage(self.Sed_K_av_PixTop, self.AreaMap)))
            self.Sed_K_av_PixSub = self.SedLoadPixSub * self.K_Soil_Av_Sub_Conc  #    [Mg/ha] [Mg/Mg]     =    [Mg/ha] K  loss through erosion per pixel
            self.Sed_K_av_PixSub_cov = max(0, cover(self.Sed_K_av_PixSub, areaaverage(self.Sed_K_av_PixSub, self.AreaMap)))
            self.Sed_K_av_Land = accuflux(self.LDD, self.Sed_K_av_PixTop_cov + self.Sed_K_av_PixSub_cov)  # [Mg/ha] K in Runoff_Land
            self.Runoff_K_conc = ifthenelse(self.LandscapeRunoff_mm == 0, 0, 0.1 * self.Sed_K_av_Land / self.LandscapeRunoff_mm)  # [Mg/ha] / [mm] * 0.1  =     [Mg/m^3] K Konz in run - off
            self.K_depos_runon = self.LandscapeRunon_mm * self.Runoff_K_conc * 10  # [mm] * [Mg/m^3] * 10  =  [Mg/ha] Deponiertes K aus run - on
            self.report(self.K_depos_runon, "kdep_l")

        if erodep_erosion_called:
            self.SurfLitterMetab_C = self.get_module('erosionModule').surf_lm_C  # [Mg/ha]
            self.report(self.SurfLitterMetab_C, "luc_t")
            self.SurfLitterMetab_N = self.get_module('erosionModule').surf_lm_N
            self.SurfLitterMetab_P = self.get_module('erosionModule').surf_lm_P
            
            self.SurfLitterStruc_C = self.get_module('erosionModule').surf_ls_C
            self.SurfLitterStruc_N = self.get_module('erosionModule').surf_ls_N
            self.SurfLitterStruc_P = self.get_module('erosionModule').surf_ls_P
            
            self.SoilLitterMetab_C_Top = self.get_module('erosionModule').soil_lm_C_top
            self.SoilLitterMetab_N_Top = self.get_module('erosionModule').soil_lm_N_top  # [Mg/ha]
            self.SoilLitterMetab_P_Top = self.get_module('erosionModule').soil_lm_P_top  # [Mg/ha]
    
            self.SoilLitterStruc_C_Top = self.get_module('erosionModule').soil_ls_C_top     # [Mg/ha]
            self.SoilLitterStruc_N_Top = self.get_module('erosionModule').soil_ls_N_top   # [Mg/ha]
            self.SoilLitterStruc_P_Top = self.get_module('erosionModule').soil_ls_P_top   # [Mg/ha]
           
            self.SoilLitterMetab_C_Sub = self.get_module('erosionModule').soil_lm_C_sub   # [Mg/ha]
            self.SoilLitterMetab_N_Sub = self.get_module('erosionModule').soil_lm_N_sub  # [Mg/ha]
            self.SoilLitterMetab_P_Sub = self.get_module('erosionModule').soil_lm_P_sub  # [Mg/ha]
    
            self.SoilLitterStruc_C_Sub = self.get_module('erosionModule').soil_ls_C_sub     # [Mg/ha]
            self.SoilLitterStruc_N_Sub = self.get_module('erosionModule').soil_ls_N_sub   # [Mg/ha]
            self.SoilLitterStruc_P_Sub = self.get_module('erosionModule').soil_ls_P_sub   # [Mg/ha]
     
            self.Active_C_Top = self.get_module('erosionModule').act_C_top  # [Mg/ha]
            self.Slow_C_Top = self.get_module('erosionModule').slow_C_top # [Mg/ha]
            self.Passive_C_Top = self.get_module('erosionModule').pass_C_top
            
            self.Active_N_Top = self.get_module('erosionModule').act_N_top # [Mg/ha]
            self.Slow_N_Top = self.get_module('erosionModule').slow_N_top # [Mg/ha]
            self.Passive_N_Top = self.get_module('erosionModule').pass_N_top # [Mg/ha]
    
            self.Active_P_Top = self.get_module('erosionModule').act_P_top # [Mg/ha]
            self.Slow_P_Top = self.get_module('erosionModule').slow_P_top # [Mg/ha]
            self.Passive_P_Top = self.get_module('erosionModule').pass_P_top # [Mg/ha]
    
            self.Active_C_Sub = self.get_module('erosionModule').act_C_sub  # [Mg/ha]
            self.Slow_C_Sub = self.get_module('erosionModule').slow_C_sub # [Mg/ha]
            self.Passive_C_Sub = self.get_module('erosionModule').pass_C_sub  # [Mg/ha]
    
            self.Active_N_Sub = self.get_module('erosionModule').act_N_sub # [Mg/ha]
            self.Slow_N_Sub = self.get_module('erosionModule').slow_N_sub # [Mg/ha]
            self.Passive_N_Sub = self.get_module('erosionModule').pass_N_sub # [Mg/ha]
    
            self.Active_P_Sub = self.get_module('erosionModule').act_P_sub # [Mg/ha]
            self.Slow_P_Sub = self.get_module('erosionModule').slow_P_sub # [Mg/ha]
            self.Passive_P_Sub = self.get_module('erosionModule').pass_P_sub

        else:
            # ------ Active C  -----------------------------------------------
            self.Active_C_Top_Conc = ifthenelse(self.TopSoilMass == 0, 0, self.Active_C_Top / self.TopSoilMass)  # [Mg/Mg soil]
            self.Active_C_Sub_Conc = ifthenelse(self.SubSoilMass == 0, 0, self.Active_C_Sub / self.SubSoilMass)  # [Mg/Mg soil]
            self.Active_C_Erod_PixTop = self.SedLoadPixTop * self.Active_C_Top_Conc  # [Mg/ha] * [Mg/Mg]  =     [Mg/ha]
            self.Active_C_Erod_PixSub = self.SedLoadPixSub * self.Active_C_Sub_Conc  # [Mg/ha] * [Mg/Mg]  =     [Mg/ha]
            act_cerod_pix = self.Active_C_Erod_PixTop + self.Active_C_Erod_PixSub
            act_cerod_pix_cov = max(0, cover(act_cerod_pix, areaaverage(act_cerod_pix, self.AreaMap)))
            self.Active_C_Sed_Land = accuflux(self.LDD, act_cerod_pix_cov)  # [Mg/ha]
            self.Active_C_Sed_Land_Conc = ifthenelse(self.SedLoadLand == 0, 0, self.Active_C_Sed_Land / self.SedLoadLand)  # [Mg/Mg]
            self.Act_C_Dep = self.Deposition * self.Active_C_Sed_Land_Conc  # [Mg/ha]
            # self.report(self.Act_C_Dep, "ActCDep")
    
            # ------ Slow C     -----------------------------------------------
            self.Slow_C_Top_Conc = ifthenelse(self.TopSoilMass == 0, 0, self.Slow_C_Top / self.TopSoilMass)  # [Mg/Mg soil]
            self.Slow_C_Sub_Conc = ifthenelse(self.SubSoilMass == 0, 0, self.Slow_C_Sub / self.SubSoilMass)  # [Mg/Mg soil]
            self.Slow_C_Erod_PixTop = self.SedLoadPixTop * self.Slow_C_Top_Conc  # [Mg/ha] * [Mg/Mg]  =     [Mg/ha]
            self.Slow_C_Erod_PixSub = self.SedLoadPixSub * self.Slow_C_Sub_Conc  # [Mg/ha] * [Mg/Mg]  =     [Mg/ha]
            slow_cerod_pix = self.Slow_C_Erod_PixTop + self.Slow_C_Erod_PixSub
            slow_cerod_pix_cov = max(0, cover(slow_cerod_pix, areaaverage(slow_cerod_pix, self.AreaMap)))
            self.Slow_C_Sed_Land = accuflux(self.LDD, slow_cerod_pix_cov)  # [Mg/ha]
            self.Slow_C_Sed_Land_Conc = ifthenelse(self.SedLoadLand == 0, 0, self.Slow_C_Sed_Land / self.SedLoadLand)  # [Mg/Mg]
            self.Slow_C_Dep = self.Deposition * self.Slow_C_Sed_Land_Conc  # [Mg/ha]
            # self.report(self.Slow_C_Dep, "SlowCDep")
    
            # ------ Passive C    -----------------------------------------------
            self.Passive_C_Top_Conc = ifthenelse(self.TopSoilMass == 0, 0, self.Passive_C_Top / self.TopSoilMass)  # [Mg/Mg soil]
            self.Passive_C_Sub_Conc = ifthenelse(self.SubSoilMass == 0, 0, self.Passive_C_Sub / self.SubSoilMass)  # [Mg/Mg soil]
            self.Passive_C_Erod_PixTop = self.SedLoadPixTop * self.Passive_C_Top_Conc  # [Mg/Mg] * [Mg/ha]    =  [Mg/ha]
            self.Passive_C_Erod_PixSub = self.SedLoadPixSub * self.Passive_C_Sub_Conc  # [Mg/Mg] * [Mg/ha]    =  [Mg/ha]
            pass_cerod_pix = self.Passive_C_Erod_PixTop + self.Passive_C_Erod_PixSub
            pass_cerod_pix_cov = max(0, cover(pass_cerod_pix, areaaverage(pass_cerod_pix, self.AreaMap)))
            self.Passive_C_Sed_Land = accuflux(self.LDD, pass_cerod_pix_cov)  # [Mg/ha]
            self.Passive_C_Sed_Land_Conc = ifthenelse(self.SedLoadLand == 0, 0, self.Passive_C_Sed_Land / self.SedLoadLand)  # [Mg/Mg]
            self.Pass_C_Dep = self.Deposition * self.Passive_C_Sed_Land_Conc  # [Mg/ha]
    
            self.C_Eroded = self.Active_C_Erod_PixTop + self.Slow_C_Erod_PixTop + self.Passive_C_Erod_PixTop  # [Mg/ha]
    
        # ------ Reports from the GUI  -----------------------------------------------
        if self.init_output_flag:
            self.init_outputs(locals())
            self.init_output_flag = False

        self.generate_timesseries_output(self.testpoint_output_list, locals())
        self.generate_timesseries_output(self.total_output_list, locals())

        self.generate_map_outputs(self.daily_output_list, locals())


        if self.currentTimeStep() % 365 == 0:
            self.generate_map_outputs(self.yearly_output_list, locals())


        if self.isErosionToday():
            self.generate_map_outputs(self.erosion_output_list, locals())


        try:
            _dataExchangeDay = int(self.dataExchangeDay)
        except ValueError:
            self.call_back_function("exchangeDay fallback to current day")
            _dataExchangeDay = self.currentTimeStep() - 1
        self.call_back_time_steps(self.currentTimeStep(), self.nrTimeSteps(), self.SecondCrop_On, _dataExchangeDay, self)
        # self.call_back_time_steps(timeStep=self.currentTimeStep(), nrTimeSteps=self.nrTimeSteps(), SecondCrop=self.SecondCrop_On, dataExchangeDay=_dataExchangeDay, luciaModel=self)

        if self.debug_mode:

            self.debug_maps(locals())

        if self._cancel_this_run:
            self.call_back_function("Run was aborted ...")
            self.markAsRunning(False)
            return

        (current_time_step, time_string) = self.time_calculation()

        if self.dict_args.has_key('SensitivityRun'):
            if self.dict_args['SensitivityRun'] == True:
                self.call_back_function(str("Variation: " + str(self.currentSampleNumber()) + " of " + str(self.nrSamples()) + " step: " + str(self.currentTimeStep()) + " of " + str(self.nrTimeSteps()) + current_time_step))
                self.call_back_function(time_string)
            else:
                # self.call_back_function(str("End of step: " + str(self.currentTimeStep()) + " of " + str(self.nrTimeSteps()) + current_time_step))
                self.call_back_function(time_string)
        for module in self.modules:
            if callable(getattr(module, 'PaddockSelection', None)):
                module.PaddockSelection(self, loopIndex)
            if callable(getattr(module, 'SumUpFaecesUrine', None)):
                module.SumUpFaecesUrine(self)

    def debug_maps(self, _locals):
        a_dict = {}
        a_global_dict = {}
        a_local_dict = {}
        for key, value in self.__dict__.iteritems():
            if isinstance(value, pcraster._pcraster.Field):
                a_global_dict[key] = value

        for key, value in _locals.iteritems():
            if isinstance(value, pcraster._pcraster.Field):
                a_local_dict[key] = value

        counter = 0
        te = []
        a_dict.update(a_global_dict)
        a_dict.update(a_local_dict)
        for key, value in _locals.iteritems():
            if isinstance(value, pcraster._pcraster.Field):
                te.append(key)
                counter += 1
                print("{0}, {1}".format(key, counter))

        if len(te) != 0:
            print(te)
        if self.currentTimeStep() == 1 or  self.currentTimeStep() == 10 :
            if self.currentTimeStep() == 1:
                if not os.path.exists("./_Debug"):
                    os.mkdir("./_Debug")
                file_name = "./_Debug/1-AreaMap_NaN_Bool.map"
                self.area_num_as_nan = np.isnan(pcr2numpy(self.AreaScal, np.nan))
                report(numpy2pcr(Scalar, self.area_num_as_nan, 0), file_name)

            n = np.isnan(pcr2numpy(self.AreaScal, np.nan))
            n[0, 0] = n[0, 1] = n[1, 0]
            n[int(n.shape[0] / 2), int(n.shape[1] / 2)] = not n[int(n.shape[0] / 2), int(n.shape[1] / 2)]  # = not n[int(n.shape[0] / 2), int(n.shape[1] / 2)]
            self.TEST_VARIABLE = numpy2pcr(Scalar, n, 1)
        else:
            self.TEST_VARIABLE = None

#          pcr_as_numpy()
        s = time.time()
        counter = 0
#          for i, j in zip(self._Field_members.items(), a_dict.items()):
#              if i == j:
#                  counter+=1

        area_map_has_error, false_map_file_name = self.checkForMissingValues(self.area_num_as_nan, a_dict)

        if self.IntercropModuleOn == 1 and area_map_has_error:
            LC_IC_bool_as_nan = np.isnan(pcr2numpy(self.LC_IC_bool_mv, np.nan))
            lc_ic_map_has_error, false_map_file_name = self.checkForMissingValues(LC_IC_bool_as_nan, a_dict)
            if lc_ic_map_has_error:
                self.handleDebuggerFoundError(false_map_file_name)

        elif area_map_has_error:
                self.handleDebuggerFoundError(false_map_file_name)

        self._Field_members.clear()
        a_dict.clear()
        self.call_back_function("time validate: {0}".format(time.time() - s))


    def handleDebuggerFoundError(self, file_name):
        self.call_back_function("Debugmode: discovered a missing value in map:")
        self.call_back_function(file_name)
        self.call_back_function("Debugmode: please look in folder \"maps\_Debug\" for further information.")
        self.call_back_function("Debugmode: The model run will stop now ....")
        self.call_back_function("Debugmode: Please wait ...")
        self.stopModel()

    def checkForMissingValues(self, area_num_as_nan, a_dict):
        counter = 0
        file_name = ""
        validate_false_map = False
        for name in self._Field_members.keys():
            if name in a_dict:
                a_map = a_dict[name]
                myarray = pcr2numpy(a_map, np.nan)
                myarray[0, 0] = myarray[0, 1] = myarray[1, 0]
                new_map = np.isnan(myarray)
                if not np.any(new_map):
                    continue
                new_map[0, 0] = new_map[0, 1] = new_map[1, 0]
                if not np.all(area_num_as_nan == new_map):
                    if not a_map.isSpatial():
                        continue
                    counter += 1
                    file_name = "./_Debug/TS_{0}_chronological_sequence_{1}_{2}.map".format(self.currentTimeStep(), counter, name)
                    file_name_test = "./_Debug/TS_{0}_chronological_sequence_{1}_{2}_original.map".format(self.currentTimeStep(), counter, name)
    #                  report(numpy2pcr(Scalar, new_map, 0), file_name)
                    report(a_map, file_name_test)
                    if "TEST_VARIABLE" in name:
                        continue

                    validate_false_map = True
            else:
                print("Oops Map not in locals but in self._Field_members")

        return (validate_false_map, file_name)

    def time_calculation(self):
        self.endTime = time.time()
        # <>
        if len(self.elapsedTimeStepTime) > 35:
            self.elapsedTimeStepTime.pop()

        self.elapsedTimeStepTime.appendleft(self.endTime - self.startTimeTimeStep)

#          self.elapsedTimeStepTime = self.endTime -     self.startTimeTimeStep
        self.elapsedTime = self.endTime - self.startTime

        last_35_sum = sum(self.elapsedTimeStepTime)
        wholetimeToGo = (last_35_sum / len(self.elapsedTimeStepTime)) * self.nrTimeSteps() * self.nrSamples()
        self.timeToGo = wholetimeToGo - self.elapsedTime
        current_time_step = " | Time: {0}".format(datetime.timedelta(seconds=int(self.elapsedTimeStepTime[0])))
        time_string = "status_bar: Time:  total duration: {0} time to go ~{1} : estimated total time: {2}".format(datetime.timedelta(seconds=int(self.elapsedTime)),
                                                                                                                     datetime.timedelta(seconds=int(self.timeToGo)),
                                                                                                                     datetime.timedelta(seconds=int(wholetimeToGo)))
        return (current_time_step, time_string)

    def pauseModel(self, flag):
        self.pause = flag

    def stopModel(self):
        self._cancel_this_run = True

    def markAsRunning(self, start_run):
        if start_run:
            with open("./.scenario_is_running", 'w') as f:
                f.write("")
        else:
            if os.path.exists("./.scenario_is_running"):
                os.remove("./.scenario_is_running")


    def premcloop(self):
        pass


    def postmcloop(self):
        if len(self.sampleNumbers()) > 1:

            mcaveragevariance(self.stat_names, self.sampleNumbers(), self.timeSteps())
            mcpercentiles(self.stat_names, self.percentiles, self.sampleNumbers(), self.timeSteps())

        self.call_back_function("copy outputs start")
        sensitivityRun = False
        if self.dict_args.has_key('SensitivityRun'):
            sensitivityRun = self.dict_args['SensitivityRun']

        folder = ""
        if sensitivityRun:
            if self.dict_args.has_key("analyse_name"):
                folder = self.dict_args["analyse_name"]

                # directory to hold the statistics generated by pcraster
                    # all the files with the term self.yld_pref in it will
                    # be moved into this directory
                stats_dir = str("./" + folder + "/stats")
                try:
                    os.mkdir(stats_dir)
                except:
                    print('output stats dir exists already?')
                # if a file has the self.yld_pref infront of it then move it
                    # to stats_dir
                for stat_pref in self.stat_names:
                    for stat_file in os.listdir('.'):
                        if fnmatch(stat_file, str(stat_pref[:-1] + '*')):  # -1 for the D or Y added at the end in __init__
                            # print(stat_file)
                            shutil.move(stat_file, stats_dir)

        for i in range(self.nrSamples()):

            # src ist der Ordner in maps
            src = "./{0}".format(i + 1)
            # ziel ist der Ordner in der Analyse, Outputs

            # tmp_dest ist der umbenannte alte Ordner falls es ohn schon gibt Umbennen und dann lÃ¶schen ist oft besser fals das lÃ¶schen fehlschlÃ¤gt. Umbennnen geht meistens
            if sensitivityRun:
                s = "{0}".format(i + 1)
                s = s.rjust(3, "0")
                dest = str("./" + folder + "/Outputs/{0}").format(s)
                tmp_dest_folder = str("./" + folder + "/Outputs/_{0}").format(i + 1)

            else:
                dest = str("./Outputs")
                tmp_dest_folder = str("./_Outputs")

            if os.path.exists(dest):
                try:
                    shutil.move(dest, tmp_dest_folder)
                    shutil.rmtree(tmp_dest_folder)
                except IOError, why:
                    self.call_back_function(str(why))

            self.call_back_function("Move folder: Index: {0} - from: {1} to: {2}".format(i + 1, src, dest))
            if os.path.exists(src) and not os.path.exists(dest):
                try:
                    shutil.move(src, dest)
                except(IOError, WindowsError), why:
                    self.call_back_function("Error occurred: {0} -- {1}".format(src, dest))
                    self.call_back_function(str(why))

        src = "./../settings.xml"
        dest = "./Outputs/settings_backup.xml"
        if os.path.exists(src) and os.path.exists("./Outputs"):
            try:
                self.call_back_function("copy Settings.xml in output as settings_backup.xml")
                shutil.copyfile(src, dest)
            except (IOError, WindowsError), why:
                self.call_back_function("Error occurred copy {0} -->> {1}".format(src, dest))
                self.call_back_function(str(why))


        self.markAsRunning(False)

        self.call_back_function("End")



def stand_alone_callback(print_message):
    print(print_message)


def stand_alone_callback_time_steps(timeStep, nrTimeSteps, luciaModel, SecondCrop, dataExchangeDay):
    print("")
    # print(timeStep)
    # print(nrTimeSteps)
    # print(luciaModel)
    # print(SecondCrop)
    # print(dataExchangeDay)

def get_stand_alone_parameter(scenarioPath):
    fileName = os.path.join(str(scenarioPath), 'lupy_parameter.pkl')
    pkl_file = open(fileName, 'rb')

    mapPath = pickle.load(pkl_file)
    pprint.pprint(mapPath)

    scenarioName = pickle.load(pkl_file)
    pprint.pprint(scenarioName)

    the_para_dict = pickle.load(pkl_file)
    pprint.pprint(the_para_dict)

    pkl_file.close()
    return the_para_dict

def start_all():
    # mapPath = "F:\Savanna friends\Modelling\Case studies\Savanna_CaseStudy_BanTat -Large_pixels\Baseline\maps"
    mapPath = "/home/user/Desktop/La_Danta_Calibration/AMDSensi/maps"
    path_to_sceanrio = os.path.normpath(mapPath)
    if os.path.exists(path_to_sceanrio):
        os.chdir(path_to_sceanrio)

    d = get_stand_alone_parameter(path_to_sceanrio)
#      d["End="] = 1
    # test = "DYN"
    # d["End="] = 2*365
    if not d['SensitivityRun']:

        # d["End="] = 2*365
        myModel = LuPy(str(d["AreaMap="]), stand_alone_callback, stand_alone_callback_time_steps, **d)
        dynModelFw = DynamicFramework(myModel, lastTimeStep=int(d["End="]), firstTimestep=1)
        mcModel = MonteCarloFramework(dynModelFw, nrSamples=1)
        mcModel.run()
        print("not a SensitivityRun")

    else:
        d['variation_nr'] = 1
        myModel = LuPy(str(d["AreaMap="]), stand_alone_callback, stand_alone_callback_time_steps, **d)
        dynModelFw = DynamicFramework(myModel, lastTimeStep=int(d["End="]), firstTimestep=1)
        mcModel = MonteCarloFramework(dynModelFw, nrSamples=int(d['variation_nr']))
        mcModel.run()
        print("SensitivityRun")



#      dynModelFw.run()
    stand_alone_callback("Ende")

if __name__ == "__main__":
    # Falls nicht aus dem Map-Ordner gestartet wird
    # muss der Pfad zu einem Szeanrio Map Ordner angegeben werden
    if False:
        cProfile.run("start_all()", "profile_run_lucia_master")
        import pstats
        p = pstats.Stats('profile_run_lucia_master')
        p.sort_stats('time').print_stats(40)
    else:
        start_all()
    print("")

