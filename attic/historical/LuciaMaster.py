#!/usr/bin/python2.7
# -*- coding: utf-8 -*-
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

import numpy as np
from pcraster import pcraster, Scalar, scalar, slope, report, \
                     ifthenelse, atan, boolean, lookupscalar, \
                     cellarea, celllength, upstream, pcrand, ldd, \
                     windowtotal, subcatchment, lddmask, areaarea, \
                     sqrt, pcror, nominal, timeinputscalar, exp, \
                     pcr2numpy, mapmaximum, maptotal, cover, \
                     areaaverage, accuthresholdflux, ln, sin, acos,\
                     accuthresholdstate, tan, cos, accucapacityflux, \
                     accucapacitystate, accuflux, slopelength, numpy2pcr, \
                     setglobaloption, min, max, abs
from pcraster.framework import DynamicModel, MonteCarloModel, \
                               TimeoutputTimeseries, mcaveragevariance, \
                               mcpercentiles, MonteCarloFramework, \
                               DynamicFramework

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

def getLuciaVersionNumber():
    return "11.11.2015"

class LuPy(DynamicModel, MonteCarloModel):        # Uebersetzung von luciaMaster_nc_GUEST.txt vom 29/09/2011 in Python
#     def __init__(self, cloneMap):
    def __init__(self, cloneMap, call_back_function, call_back_time_steps, **my_args_Lupy):
        DynamicModel.__init__(self)
        MonteCarloModel.__init__(self)
        #################################################################
        # Schalter zum an und ausmachen der Karten Validierung
        # muss diekt nach dem MonteCarloModel Aufruf initialisiert werden
        self.debug_mode = False
        if self.debug_mode:
            self._Field_members = OrderedDict()
        #################################################################

        self.pause = False
        self.dict_args = my_args_Lupy
        self.myCloneMap = cloneMap
        pcraster.setclone(self.myCloneMap.encode("utf-8"))
        self._cancle_this_run = False
        self.call_back_function =  call_back_function
        self.call_back_time_steps = call_back_time_steps

        # das initialisieren der outputs muss am Ende des Dynmaischen Teils gemacht werden da erst dann alle Variablen bekannt sind
        #in der initialisierung wird dann das Flag auf False gesetzt um nicht jedesmal die initialaisierung zu machen
        self.init_output_flag = True
        self.lastPrintedYear = -1

        # prefix of the yield maps.
        # should be unique because I use these to match strings
            # and later on move them to new directory in the postmcloop
            # Also, no underscores allowed
        self.yld_pref = "YldC"

        # list of names for the statistical variables.
            # we just have yield at this point
        self.stat_names = [self.yld_pref, ]

        # list with the confidence intervals of yield for postmcloop
        self.percentiles = list(np.arange(0.1, 0.91, 0.1))

        self.isMPMAS(True)

    def __setattr__(self, name, value):
        object.__setattr__(self, name, value)
        if isinstance(value, pcraster._pcraster.Field):
            if self.debug_mode:
                self._Field_members[name] = value



######################## GUIReport  Anfang ##################
    def getCurrentOutputPath(self):
        cd = "."
        if not os.path.exists(cd):
            os.mkdir(cd)
        return cd
    def handle_report(self, gui_report, locals_from_caller):
#         print gui_report.getAttribute("outfile_name")
#         print gui_report.getAttribute("parameter_name")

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
                self.call_back_function("Error in add total ouputs")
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
        y = os.path.join(self.getCurrentOutputPath(),  str(gui_report.getAttribute("outfile_name") + identifier))
        if x is not None and y is not None:
            var.append(x)
            var.append(y)
            output_list.append(var)
        else:
            self.call_back_function("Error add_map_output")


    def get_evaluated_var(self,para_name,  locals_from_caller):
        try:
            x = eval(para_name, globals(), locals_from_caller)
        except NameError:
            try:
                x = getattr(self,para_name )
            except  AttributeError:
                x = None
                self.call_back_function("Error unpack Output-Var-Name {0}".format(para_name))
        return x
############# GENERATE Functions ###################################
    def generate_map_outputs(self, ouput_list, locals_from_caller):
#         if not os.path.exists("./1"):
#             os.mkdir("./1")
        for i in ouput_list:
            if len(i) == 2:
                var = self.get_evaluated_var(i[0], locals_from_caller)
                if var is not None:
                    file_name = str(i[1])
                    self.report(var, file_name)
                else:
                    self.call_back_function("Error generate_map_outputs {0}".format(i[0]))
            else:
                self.call_back_function("Error generate_map_outputs {0}".format(i[0]))


    def generate_timesseries_output(self, output_list, locals_from_caller):
#         if not os.path.exists("./1"):
#             os.mkdir("./1")
        for t in output_list:
            if len(t) == 2:
                var1 = t[0] #TimeSeries
                var2 = self.get_evaluated_var(t[1], locals_from_caller) # Parameter
                if var2 is not None:
                    var1.sample(scalar(var2))
                else:
                    self.call_back_function("Error in generate_times_and_total_series_output {0}".format(t[1]))
            else:
                self.call_back_function("Error in generate_times_and_total_series_output {0}".format(t[1]))


###############################################
    def isMPMAS(self, print_it=False):
        ret = False
        model_name = ""
        if self.dict_args.has_key('ModelName'):
            model_name = self.dict_args['ModelName']
            if self.dict_args['ModelName'] == 'MPMAS' or self.dict_args['ModelName'] == 'Choice':
                ret = True
        if print_it:
            self.call_back_function("Coupled Model {}  {}".format(ret, model_name))
        return ret
###############################################
    def init_outputs(self, locals_from_caller):
        self.yearly_output_list = []
        self.daily_output_list = []
        self.erosion_output_list = []
        self.testpoint_output_list = []
        self.total_output_list = []

        xml_file = os.path.join(os.getcwd(), "GUIReport.xml")
        try:
            if os.path.exists(xml_file):
                with open(xml_file, "r") as f:
                    dom = xml_dom.parse(f)
                    report_lines = dom.getElementsByTagName("report")

                for report_line in report_lines:
                    self.handle_report(report_line, locals_from_caller)
            else:
                self.call_back_function("No GUIReport found")
        except Exception as msg:
            self.call_back_function("Error in init_outputs of LuciaMaster: %s" % msg)

######################## GUIReport  ENDE ##################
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
            list_string =  str(self.dict_args[key_string]).encode("utf-8")
            list_string =  list_string.replace('[', '')
            list_string =  list_string.replace(']', '')
            list_string =  list_string.replace('\'', '')
            list_string =  list_string.split(",")
            return list_string
        else:
            self.call_back_function("{0} is not in export dict".format(key_string))
            return []

    def my_stringlist_to_int(self, key_string):
        return [int(i) for i in self.my_string_to_list(key_string)]

    def getLandcoverMapForYear(self, year):
        landcoverList = self.my_string_to_list("LandoCoverMapList=")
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
        print "WAS SAGT SOIL TEMP ?  {0}".format(self.soilTmpAutoFlag)
        self.erosion_days = self.my_stringlist_to_int("erosion=")
        # ------ Maps ------------------------------------------------------------------

        self.AreaMap = self.my_to_string("AreaMap=")
        self.AreaScal = scalar(self.my_to_string("AreaMap="))

        self.SoilUnit =     (self.my_to_string("SoilUnit="))   #("soil.map")                    ## in dynamic nicht ben?tigt, daher kann self. wegbleiben
        self.LandCover =    (self.my_to_string("LandCover="))   # ("landcover1.map") ##7.3.14
        self.TestPoints =   (self.my_to_string("TestPoints="))   #("testpoints.map")    # one point per land use, identical indexing
        self.DEM =          (self.my_to_string("DEM="))   #("dem.map")                    # elevation model
        self.LDD =          (self.my_to_string("LDD="))   #("ldd.map")                    # local drain direction map
        # self.Outflow =      (self.my_to_string("OUTFLOW="))   #("outflow.map")            ### ?ndern
        self.Lakes =        (self.my_to_string("Lakes="))   #("lakes.map")                # lakes (boolean)

        # ------ Initialise daily timeoutputs of  -----------------------------------
        ##self.report(self.LDD, "ldd2")            ##11.3.14

                # ------ CN and CP ratios  -------------------------------
        self.CNtarget_Metab =   self.my_to_int("CNtarget_Metab=")     # [] CENTURY 11 - 25. Wanulcas 8
        self.CN_Struc =         self.my_to_int("CN_Struc=")            # [] CENTURY fixed ratio, same for soil and surface litter
        self.CN_Active =        self.my_to_int("CN_Active=")           # [] CENTURY same for top -  and subsoil
        self.CN_Slow =          self.my_to_int("CN_Slow=")            # [] CENTURY same for top -  and subsoil
        self.CN_Passive =       self.my_to_int("CN_Passive=")          # [] CENTURY same for top -  and subsoil
        self.CP_Struc =         self.my_to_int("CP_Struc=")         # [] same for top -  and subsoil
        self.CP_Active =        self.my_to_int("CP_Active=")          # [] same for top -  and subsoil   http://www.ctahr.hawaii.edu/mauisoil/c_nutrients02.aspx
        self.CP_Slow =          self.my_to_int("CP_Slow=")            # [] same for top -  and subsoil
        self.CP_Passive =       self.my_to_int("CP_Passive=")         # [] same for top -  and subsoil

        # ---------------------------------------------------------------------
        # ------ Decomposition  -----------------------------------------------
        # ---------------------------------------------------------------------
        #  ------  Decomposition constants same for top- and subsoil
        self.k_SurfLitterMetab      = self.my_to_float("k_SurfLitterMetab=")    # [] def 0.025
        self.k_SurfLitterStruc      = self.my_to_float("k_SurfLitterStruc=")           # [] def 0.0042
        self.k_SoilLitterMetabTop   = self.my_to_float("k_SoilLitterMetabTop=")            # []  def 0.05
        self.k_SoilLitterStrucTop   = self.my_to_float("k_SoilLitterStrucTop=")       # [] def 0.013429
        self.k_SoilLitterMetabSub   = self.my_to_float("k_SoilLitterMetabSub=")        # [] def 0.005
        self.k_SoilLitterStrucSub   = self.my_to_float("k_SoilLitterStrucSub=")       # [] def 0.0013429
        self.k_ActiveTop            = self.my_to_float("k_ActiveTop=")                  # [] def 0.02
        self.k_SlowTop              = self.my_to_float("k_SlowTop=")                  # [] def 0.000443
        self.k_PassiveTop           = self.my_to_float("k_PassiveTop=")              # [] def 0.0000186
        self.k_ActiveSub            = self.my_to_float("k_ActiveSub=")                  # [] def 0.002
        self.k_SlowSub              = self.my_to_float("k_SlowSub=")                  # [] def 0.0000443
        self.k_PassiveSub           = self.my_to_float("k_PassiveSub=")              # [] def 0.00000186

        self.K_relrate = 0.8 # [] K release on the day of litterfall
        # ------ Respiration fractions  -------------------------------
        self.RespFracGeneral = 0.55  # [] Share of available C respired. If this is changed, then other respiration fractions may need to be changed too (add up to 1).
        self.RespFracSurfLitterStruc2Active = 0.45  # []
        self.RespFracLitterStruc2Slow = 0.30    # []

        self.PI = scalar(3.141592653) #5897932384626433832795
        #self.report(self.PI, "PI")        #in repor nach 3.14159 Ende
        # ------ Catchment  -----------------------------------------------
        self.lat = self.my_to_float("lat=")        # radians latitude    ##ben?tigt?
        self.ElevationWeatherStation = scalar(self.my_to_int("ElevationWeatherStation="))    ##scalar muss angebeben sein, sonst kanns nicht mit DEM verrechnet werden

    def initLookupTables(self):

        self.ManagementLUT =    ("management.lut")
        self.FertiliserLUT =    ("fertiliser.lut")
        self.ManureLUT =        ("manure.lut")
        self.IrrigationLUT =    ("irrigation.lut")
        self.PlantStressLUT =   ("plantstress.lut")
        self.BurnLUT =          ("burn.lut")
        self.LandcoverLUT =     ("landcover.lut")
        self.AssimilatesLUT =   ("assimilates.lut")
        self.NPKPlantLUT =      ("npkplant.lut")
        self.PlantQualityLUT =  ("plantquality.lut")
        self.SuccessionLUT =    ("succession.lut")
        self.LU_SOMInitLUT =    ("lusomInit.lut")        ##in dynamic nicht ben?tigt,
        self.PlantImpactLUT =   ("plantimpact.lut")
        self.LitterInitLUT =    ("litterinit.lut")        ##in dynamic nicht ben?tigt,
        self.SoilLUT =          ("soil.lut")                    ##in dynamic nicht ben?tigt, daher kann self. wegbleiben
        self.RubberLUT =        ("rubber.lut")
        # self.CanopyLUT =        ("singleplant.lut")
        self.CanopyStructureLUT = ("canopystructure.lut") # currently contains all input parameters for canopy, planting, plantation, other updates #GC
        self.HarvResiduesLUT = ("harvestresidues.lut")
        self.PlantationLUT = ("plantation.lut") #GC
        self.WeedLUT = ("weeds.lut") #GC

        if self.dict_args.has_key('SensitivityRun'):
            if self.dict_args['SensitivityRun']:
                if self.dict_args.has_key("destination_folder"):
                    folder = self.dict_args['destination_folder']
                    s = str(self.dict_args['lut']).replace(".lut","{0}.lut".format(self.currentSampleNumber() - 1))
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

                    self.call_back_function("Current SensitivityRun variation LUT File name{0}".format((p)))


    def initial(self):

        self.initial_values_from_gui()

        if self.dict_args.has_key('coupling_sequenz'):
            try:
                dday = int(self.dict_args['coupling_sequenz'])
            except ValueError:
                dday = 305

            self.DecisionDay = scalar(dday)#(305)  # Julian day when decisions on land use are taken
        else:
            self.DecisionDay = scalar(305)  # Julian day when decisions on land use are taken

        # ------ Time series (Weather data) ---------------------------------------------
        self.Rainfall = ("rain1.tss")                    # [mm/d] Measured rainfall
        self.I_ET0 = ("eto1.tss")                        # [mm/d] Measured reference ETP
        self.Radiation = ("solarradiation1.tss")        # [W/m^2] Measured radiation (daily)
        self.Temp = ("airtemperature1.tss")                # [Â°C]  Measured daily air temperature
        self.SoilTemp = ("soiltemperature1.tss")        # [Â°C] Measured daily soil temperature at ~5cm depth

        self.initLookupTables()

        self.Slope = slope(self.DEM)               # [dec %] must be range 0 - 1 (else check DEM resolution)
        self.SlopeDegrees = scalar(atan(self.Slope)) * 180./self.PI
        self.RainMap = scalar(self.AreaMap)           # defining area for rainfall (scalar)
        # Pixelnumber = maptotal(self.RainMap)
        # Area = areaarea(self.AreaMap)/10000. # [ha]
        self.Pits = ifthenelse(scalar(self.LDD) == 5, boolean(1), 0)
        self.LDD_Endpoints = ifthenelse(upstream(self.LDD, self.RainMap) == 0, boolean(1), 0)
        self.PixelLength =  celllength()
        self.pixelsize = cellarea()
        self.Pits_scal = ifthenelse(self.LDD == ldd(5), scalar(0), 1)            # Pits sind 0,  alles andere 1,  scalar fÃ¼r windowtotal
        self.CentrePit = ifthenelse(pcrand(self.Pits_scal == 0, windowtotal(self.Pits_scal, 3 * self.PixelLength) == 8), boolean(1),0)    #wenn Pits_scal/Out und ganz umringt von anderen Pixeln (8),  1,  0
        self.Outflows =  ifthenelse(pcrand(self.Pits_scal == 0, windowtotal(self.Pits_scal, 3 * self.PixelLength) != 8), boolean(1),0)
        # self.report (self.CentrePit, "centrepit")
        # self.report (self.Outflows, "outflows")

        # ------ Soil physical  -----------------------------------------------
        self.SoilTTop = 20
        self.SoilTSub = 15
        self.TopSDepth = lookupscalar(self.SoilLUT, 1, self.SoilUnit)   # [cm]
        self.SubSDepth = lookupscalar(self.SoilLUT, 2, self.SoilUnit)   # [cm]
        self.SoilDepth = self.TopSDepth + self.SubSDepth      # [cm]
        self.StonesTop = lookupscalar(self.SoilLUT, 3, self.SoilUnit)   # [dec % vol] Stone contents
        self.StonesSub = lookupscalar(self.SoilLUT, 4, self.SoilUnit)   # [dec % vol]
        # Column 5 and 6 used internally in GUI, not read by script
        self.BDTop = lookupscalar(self.SoilLUT, 29, self.SoilUnit)      # Bulk density [g cm^ - 3] = [Mg m^ - 3]
        self.BDSub = lookupscalar(self.SoilLUT, 30, self.SoilUnit)      # [g cm^ - 3]
        self.SandTop = lookupscalar(self.SoilLUT, 7, self.SoilUnit)     # [dec % vol] Sand contents
        self.SandSub = lookupscalar(self.SoilLUT, 8, self.SoilUnit)     # [dec % vol]
        self.ClayTop = lookupscalar(self.SoilLUT, 9, self.SoilUnit)     # [dec % vol] Clay contents
        self.ClaySub = lookupscalar(self.SoilLUT, 10, self.SoilUnit)    # [dec % vol] Clay contents
        self.P_Sorp_Clay_Top = self.ClayTop # []  hier kann ein Koeffizient fuer Tongehalt eingebaut werden
        self.P_Sorp_Clay_Sub = self.ClaySub # []  hier kann ein Koeffizient fuer Tongehalt eingebaut werden
        self.Corg_Top = lookupscalar(self.SoilLUT, 11, self.SoilUnit)     # Soil organic carbon:  [% weight]
        self.Corg_Sub = lookupscalar(self.SoilLUT, 12, self.SoilUnit) # [% weight]
        C_SOMTop = self.Corg_Top * self.TopSDepth * self.BDTop #     # [Mg/ha] =  [%] * [cm] * [Mg/m^3]
        C_SOMSub = self.Corg_Sub * self.SubSDepth * self.BDSub      # [Mg/ha]
        self.NT_Top = lookupscalar(self.SoilLUT, 13, self.SoilUnit) * self.BDTop * self.TopSDepth/10.    # [Mg/ha]
        self.NT_Sub = lookupscalar(self.SoilLUT, 14, self.SoilUnit) * self.BDSub * self.SubSDepth/10.    # [Mg/ha]
        self.CN_Soil_Top = ifthenelse(self.NT_Top == 0, 25, min(100, max(3, C_SOMTop/self.NT_Top)))
        # self.report(self.CN_Soil_Top,"cn_sot")
        self.CN_Soil_Sub = ifthenelse(self.NT_Sub == 0, 25, C_SOMSub/self.NT_Sub)
        self.N_Soil_Av_Top = lookupscalar(self.SoilLUT, 15, self.SoilUnit) * self.BDTop * self.TopSDepth/10.  # [Mg/ha]
        self.N_MinImm_Top = scalar(0)
        self.N_MinImm_Top_Cum = scalar(0)
        self.N_Soil_Av_Sub = lookupscalar(self.SoilLUT, 16, self.SoilUnit) * self.BDSub * self.SubSDepth/10.    # [Mg/ha]
        self.N_MinImm_Sub = scalar(0)
        self.N_MinImm_Sub_Cum = scalar(0)
        self.RootingDepth = scalar(0.5)                       # [cm]     # Input needed for self.N_PlantAvTop

        self.P_Soil_Av_Top = lookupscalar(self.SoilLUT, 17, self.SoilUnit) * self.BDTop * self.TopSDepth/10000.  # Conversion [mg/kg] to [Mg/ha]
        self.P_Soil_Stable_Top = scalar(0.5)                 # [Mg/ha]
        self.P_Soil_Av_Sub = lookupscalar(self.SoilLUT, 18, self.SoilUnit) * self.BDSub * self.SubSDepth/10000.  # [Mg/ha]
        self.P_Soil_Stable_Sub = scalar(1)                     # 4 * self.P_Soil_Av_Sub # [Mg/ha]
        self.K_Soil_Av_Top = lookupscalar(self.SoilLUT, 19, self.SoilUnit) * self.BDTop * self.TopSDepth/10.
        self.K_Soil_Av_Sub = lookupscalar(self.SoilLUT, 20, self.SoilUnit) * self.BDTop * self.TopSDepth/10.  # [Mg/ha]
        self.Al_ox_Top = scalar(0.01)                         # [] oxalate extractable Al in kg/kg soil
        # Al_ox_Top = lookupscalar(self.SoilLUT, 38, self.SoilUnit) # [] oxalate extractable Al in kg/kg soil
        self.P_Sorp_Alox_Top = 1 * self.Al_ox_Top     # [] hier kann ein Koeffizient fuer den Sorptionsfaktor eingebaut werden
        self.Al_ox_Sub = scalar(0.05)                         # [] oxalate extractable Al in kg/kg soil
        # Al_ox_Sub = lookupscalar(self.SoilLUT, 39, self.SoilUnit) # [] oxalate extractable Al in kg/kg soil
        self.P_Sorp_Alox_Sub = 1 * self.Al_ox_Sub         # [] hier kann ein Koeffizient fuer den Sorptionsfaktor eingebaut werden
        self.pH_Top = lookupscalar(self.SoilLUT, 21, self.SoilUnit)
        self.pH_Sub = lookupscalar(self.SoilLUT, 22, self.SoilUnit)
        self.KsatParent = lookupscalar(self.SoilLUT, 23, self.SoilUnit)         # [mm/d]
        self.P_Desorp_Scaling = scalar(0.00015)                             # 0.00005 # []
        self.P_conc_in_leachate = scalar(0.01)                                 # [mg/L]
        self.P_SorpCoeff = lookupscalar(self.SoilLUT, 26, self.SoilUnit)          # [] share of 1
        self.P_Release_Parent = lookupscalar(self.SoilLUT, 27, self.SoilUnit)        # [mg/kg/d]
        self.K_Release_Parent = lookupscalar(self.SoilLUT, 28, self.SoilUnit)        # [mg/kg/d]
        self.TPVTop_rel = lookupscalar(self.SoilLUT, 31, self.SoilUnit)         # [dec % vol]
        self.TPVTop = self.TPVTop_rel * self.TopSDepth * 10          # [] * 10 * Depth[cm] = [mm] Water contents at total pore volume
        self.TPVSub_rel = lookupscalar(self.SoilLUT, 32, self.SoilUnit)         # [dec % vol]
        self.TPVSub = self.TPVSub_rel * self.SubSDepth * 10          # [mm]
        self.FCTop = lookupscalar(self.SoilLUT, 33, self.SoilUnit) * self.TopSDepth * 10      # [mm] Water contents at field capacity
        self.FCSub = lookupscalar(self.SoilLUT, 34, self.SoilUnit) * self.SubSDepth * 10      # [mm]
        self.PWPTop = lookupscalar(self.SoilLUT, 35, self.SoilUnit) * self.TopSDepth * 10     # [mm] Water contents at permanent wilting point
        self.PWPSub = lookupscalar(self.SoilLUT, 36, self.SoilUnit) * self.SubSDepth * 10     # [mm]
        self.lambdaTop = lookupscalar(self.SoilLUT, 37, self.SoilUnit)          # [] Poresize distribution index
        self.lambdaSub = lookupscalar(self.SoilLUT, 38, self.SoilUnit)          # []
        self.KsatTop = lookupscalar(self.SoilLUT, 39, self.SoilUnit)            # [mm/d] Saturated hydraulic conductivity
        self.KsatSub = lookupscalar(self.SoilLUT, 40, self.SoilUnit)            # [mm/d]
        self.PsiETop = lookupscalar(self.SoilLUT, 41, self.SoilUnit)            # [kPa] Matric potential at air entry or [m] water column above groundwater
        self.TopWat = lookupscalar(self.SoilLUT, 24, self.SoilUnit) * self.TPVTop                  # [mm]
        self.SubWat = lookupscalar(self.SoilLUT, 25, self.SoilUnit) * self.TPVSub                  # [mm]

        self.PondMax = 2                     # Maximum ponding volume [mm]
        self.SurfaceStorage = 1.5           # [mm] # Actual ponding volume
        self.NetCapillTop = ifthenelse(1 + 3 * self.lambdaTop == 0, 0, 101.2 * self.PsiETop * (2 + 3. * self.lambdaTop)/(1 + 3. * self.lambdaTop))##passt 14.3.14   # [mm] Net capillary drive 101.2 is conversion from [kPa] to [mm] head
        # self.report(self.NetCapillTop,"netcapt")
        self.NetCapillSub = ifthenelse(1 + 3 * self.lambdaSub == 0, 0, 101.2 * self.PsiETop * (2 + 3. * self.lambdaSub)/(1 + 3. * self.lambdaSub))##passt 14.3.14   # [mm] Net capillary drive 101.2 is conversion from [kPa] to [mm] head
        # self.report(self.NetCapillSub,"netcaps")
        self.Capillary = scalar(0)             # [mm]
        self.Overflow = scalar(0)            # [mm] # Saturation overflow
        self.alpha = 0.85                    # [] Constant referring to texture
        self.RainDuration = scalar(2)                # [h] Average duration of heavy erosive events

        self.DailyRain_Cum = 0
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

        # ------ Leaching  -----------------------------------------------
        NO3_in_N_Conc_Top = 0.1 + 0.1 * self.pH_Top     ##nur in initial
        NO3_in_N_Conc_Sub = 0.1 + 0.1 * self.pH_Sub     ##nur in initial
        AdsCoeffNO3_Top = (max(0, 0.7 - 0.14 * self.pH_Top) + (0.002 * self.ClayTop * 100))   # adopted from Suprayogo et al 2002, changed min to max, otherwise negative values
        AdsCoeffNO3_Sub = (max(0, 0.7 - 0.14 * self.pH_Sub) + (0.002 * self.ClaySub * 100))   # adopted from Suprayogo et al 2002, changed min to max, otherwise negative values
        AdsCoeffNH4_Top = 0.18 * self.pH_Top + 0.02 * (1 - self.SandTop) * 100 + 0.16 * C_SOMTop   # adopted from Suprayogo et al 2002
        AdsCoeffNH4_Sub = 0.18 * self.pH_Sub + 0.02 * (1 - self.SandSub) * 100 + 0.16 * C_SOMSub
        self.Adsorption_Coeff_N_Top = max(0, ((AdsCoeffNO3_Top + self.TPVTop_rel) * (AdsCoeffNH4_Top + self.TPVTop_rel))/(AdsCoeffNO3_Top + NO3_in_N_Conc_Top * (AdsCoeffNH4_Top - AdsCoeffNO3_Top) + self.TPVTop_rel))##passt 14.3.14
        self.Adsorption_Coeff_N_Sub = max(0, ((AdsCoeffNO3_Sub + self.TPVSub_rel) * (AdsCoeffNH4_Sub + self.TPVSub_rel))/(AdsCoeffNO3_Sub + NO3_in_N_Conc_Sub * (AdsCoeffNH4_Sub - AdsCoeffNO3_Sub) + self.TPVSub_rel))##passt 14.3.14
        self.N_LeachVertOutSub_Cum = scalar(0)
        self.P_LeachVertOutSub_Cum = scalar(0)
        self.P_LeachLatOutTop_Cum = scalar(0)
        self.N_LeachLatInTop_Cum = scalar(0)
        self.N_LeachLatOutSub_Cum = scalar(0)
        self.N_LeachLatInSub_Cum = scalar(0)

        # ------ Erosion  -----------------------------------------------
        self.SedConc_thresh = 0.25              # [Mg/m^3] Yu, Soil Sci. Soc. Am. J. 67:251 to 257 (2003) gives 100kg/m^3 for 10% slope.
        self.EntrainmentCoeffBarePlotTop = scalar(26)      # [Mg soil / mm rain / ha] Entrainment coefficient, erosive force of flow in Wanulcas 0.002 [Mg soil mm - 1 m - 2]
        self.EntrainmentCoeffBarePlotSub = scalar(8)      # [Mg soil / mm rain / ha] Entrainment coefficient, erosive force of flow in Wanulcas 0.002 [Mg soil mm - 1 m - 2]
        self.SedLoadLand_Cum = scalar(0)
        self.Deposition_Cum = scalar(0)
        self.C_Eroded = scalar(0)        #needed?
        self.EnrichmentFactor_N = 1.9
        self.EnrichmentFactor_P = 1
        self.EnrichmentFactor_K = 1
        self.TopSDepthEroded = self.TopSDepth
        self.SubSDepthEroded = self.SubSDepth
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

        # ---------------------------------------------------------------------
        # ------ Soil chemical  -----------------------------------------------
        # ---------------------------------------------------------------------
        self.P_MinImm_Top = scalar(0)               # [Mg/ha]
        self.P_MinImm_Sub = scalar(0)               # [Mg/ha]
        self.K_min_Top = scalar(0)
        self.K_min_Sub = scalar(0)

        self.N_PlantUptake = scalar(0)                 # [Mg/ha]
        self.P_PlantUptake = scalar(0)              # [Mg/ha]
        self.K_PlantUptake = scalar(0)                # [Mg/ha]
        self.N_PlantUptake_Top = scalar(0)
        self.P_PlantUptake_Top = scalar(0)
        self.K_PlantUptake_Top = scalar(0)
        self.N_PlantUptake_Sub = scalar(0)
        self.P_PlantUptake_Sub = scalar(0)
        self.K_PlantUptake_Sub = scalar(0)
        self.K_LeachTopSub = scalar(self.AreaMap) * 0                 # [Mg/ha]
        self.N_LeachTopSub_Cum = scalar(0)
        self.P_LeachTopSub_Cum = scalar(0)
        self.N_LeachLatOutTop_Cum = scalar(0)
        self.P_min_Top = 0.01/self.BDTop * (self.TopSDepth/100)
        self.P_min_Sub = 0.01/self.BDSub * (self.SubSDepth/100)

        # ------ Nutrient uptake into plant  -----------------------------------------------
        self.NFix_Cum = scalar(0)
        self.N_PlantUpCum = scalar(0)                     # [Mg/ha]
        self.P_PlantUpCum = scalar(0)                     # [Mg/ha]
        self.K_PlantUpCum = scalar(0)                     # [Mg/ha]
        self.N_Exported_Cum = scalar(0)
        self.P_Exported_Cum = scalar(0)
        self.K_Exported_Cum = scalar(0)

        # ------ Lake-related  -----------------------------------------------
        self.LakeCatchment = subcatchment(self.LDD, self.Lakes)     # Catchment area feeding into lake
        self.LakeLDD = lddmask(self.LDD, self.LakeCatchment)      # - nichts                                        # Local drain direction map for area feeding into the lake
        self.NoLakeCatch = scalar(self.AreaMap) - scalar(self.LakeCatchment)   # Rest of catchment, not feeding into lake
        self.LakeArea = areaarea(self.Lakes)                                   # [m^2]  aber wirklich area von nicht-Lake gewÃ¼nscht?
        self.rLake = ifthenelse(self.LakeArea == 0, 0, sqrt(self.LakeArea/self.PI))                            # [m]
        self.WatLake = scalar(0)                                               # [m^3]
        self.MaxResrDepth = scalar(5)                                       # [m]     # Maximum depth at centre of a (circular) pond
        self.ActWatLake = scalar(0)
        self.LakeLeak = scalar(0)                                              # [mm]
        self.LakeLeakFraction = scalar(0.005)                               # [] share of 1
        self.LakeOverFlow = scalar(0)
        self.LakeOverTot = scalar(0)                                           # m^3/pixel

        # ------ Stream-related  -----------------------------------------------
        self.I_SurfLossFrac = scalar(0.05)                                     # []

        # ---------------------------------------------------------------------
        # ------ LandCover  ---------------------------------------------------
        # ---------------------------------------------------------------------
        self.SecondCrop_YesNoList = np.genfromtxt(r'management.lut', dtype=int, skip_header=True, usecols=12)
        self.sum_SecondCrop_YesNoList = sum(self.SecondCrop_YesNoList)  # OK
        if self.sum_SecondCrop_YesNoList > 0:
            self.SecondCrop_On = 1
            print "Second crop found in one or more land uses, total is %d" % self.sum_SecondCrop_YesNoList
        else:
            self.SecondCrop_On = 0
            print "No second crop found in any land use"

        self.VegPer_Last = 0
        self.CutTreeThisYear = 0
        self.CutAnnual = 0
        self.CutTree = 0
        self.PlantPlant = 0
        self.LAIcrit = max(0.01, lookupscalar(self.LandcoverLUT, 1, self.LandCover))            # [] #GC
        self.MaxRootDept = lookupscalar(self.LandcoverLUT, 2, self.LandCover)       # [cm] Maximum rooting depth determined by species
        self.fineRWD = lookupscalar(self.LandcoverLUT, 3, self.LandCover)            # [Mg/m^3]
        self.RootShape = lookupscalar(self.LandcoverLUT, 4, self.LandCover)
        self.NFixRatio = lookupscalar(self.LandcoverLUT, 5, self.LandCover)           # []
        self.kC = lookupscalar(self.LandcoverLUT, 6, self.LandCover)                # Empirical single crop coefficient for evapotranspiration []
        self.CropDrought = lookupscalar(self.LandcoverLUT, 7, self.LandCover)           # []
        self.WUE = lookupscalar(self.LandcoverLUT, 8, self.LandCover)                  # [l/kg biomass] Water use efficiency
        self.TDbase = lookupscalar(self.LandcoverLUT, 9, self.LandCover)               # [Â°C] Base temperature for plant development
        self.Toptlow = lookupscalar(self.LandcoverLUT, 10, self.LandCover)              # optimal lower Temperature for self.AMD upper T  =  TDmax1, GC suggests 25 maize, 23 cassava
        # self.Topthigh = lookupscalar(self.LandcoverLUT, 11, self.LandCover)              # optimal lower Temperature for self.AMD upper T  =  TDmax1, GC suggests 25 maize, 23 cassava
        self.TDmax1 = lookupscalar(self.LandcoverLUT, 11, self.LandCover)              # [Â°C] Above this temperature growth is linear
        self.TDmax2 = lookupscalar(self.LandcoverLUT, 12, self.LandCover)              # [Â°C] Above this temperature growth stagnates
        self.DD2Flower = lookupscalar(self.LandcoverLUT, 13, self.LandCover)           # [Â°d]
        self.DD2Harvest = lookupscalar(self.LandcoverLUT, 14, self.LandCover)          # [Â°d]
        self.Day1stFlower = lookupscalar(self.LandcoverLUT, 15, self.LandCover)       # [] Julian day
        self.StartFlowPer = lookupscalar(self.LandcoverLUT, 16, self.LandCover)       # [] Julian day
        self.EndFlowPer = lookupscalar(self.LandcoverLUT, 17, self.LandCover)         # [] Julian day
        self.AlbedoPlant = lookupscalar(self.LandcoverLUT, 18, self.LandCover)         # [] Reflection of diffuse light
        self.MaintRespCoeffStem = lookupscalar(self.LandcoverLUT, 19, self.LandCover)# [] maintenance respiration of stem, daily proportion of stem weight
        self.MaintRespLeaves = lookupscalar(self.LandcoverLUT, 20, self.LandCover)
        self.MaintRespCoeff = (self.MaintRespCoeffStem + self.MaintRespLeaves)/2       # Maintenance respiration [kgCO2/day/ha].
        #? HÃ¤ngt jetzt von plantation switch ab, s.u. Unschoen, sollte nur aus einem tab aufgerufen werden
        # self.PlantDensity = lookupscalar(self.LandcoverLUT, 21, self.LandCover)        # [ha^ - 1]
        self.LeafTurnoverTime = lookupscalar(self.LandcoverLUT, 22, self.LandCover)  # turnover time [d] of leaves
        self.FineRootTurnoverTime = lookupscalar(self.LandcoverLUT, 23, self.LandCover)  # turnover time [d] of fine roots
        self.RootcoarseProp = lookupscalar(self.LandcoverLUT, 24, self.LandCover)        # [] proportion of self.dWrt that becomes structural (coarse)
        self.FodderIndex_lv = lookupscalar(self.HarvResiduesLUT, 1, self.LandCover)       # [] share of 1, part of leaves used as fodder
        self.FodderIndex_st = lookupscalar(self.HarvResiduesLUT, 2, self.LandCover)       # [] share of 1, part of stems used as fodder
        self.LAIini = scalar(0.001) #lookupscalar(self.LandcoverLUT, 26, self.LandCover)
        self.CovEffLitter = lookupscalar(self.PlantImpactLUT, 1, self.LandCover)      # []
        self.BDBDRefVeg = lookupscalar(self.PlantImpactLUT, 2, self.LandCover)          # []

        self.Annual = lookupscalar(self.ManagementLUT, 1, self.LandCover)            # []
        self.PresVeg = lookupscalar(self.ManagementLUT, 2, self.LandCover) #GC
        self.Burn = lookupscalar(self.ManagementLUT, 3, self.LandCover)
        self.Plough = lookupscalar(self.ManagementLUT, 4, self.LandCover)              # [] switch, ploughing yes/no
        # self.Fertiliser_switch = lookupscalar(self.ManagementLUT, 5, self.LandCover)    # [] internal switch for GUI, not used in script
        # self.Manure_switch = lookupscalar(self.ManagementLUT, 6, self.LandCover)    # [] internal switch for GUI, not used in script
        # self.Irrigation_switch = lookupscalar(self.ManagementLUT, 7, self.LandCover)    # [] internal switch for GUI, not used in script
        self.Rubber_Switch = lookupscalar(self.ManagementLUT, 8, self.LandCover)    # [] Rubber_Switch  =  1 for rubber Rubber_Switch  =  0 for plants other than rubber
        self.Weed_Switch=lookupscalar(self.ManagementLUT, 9, self.LandCover)  # at the moment only weeds in rubber
        self.Plantation_Switch = lookupscalar(self.ManagementLUT, 10, self.LandCover)                                      # [] determines if vegetation is treated as plantation=1 or not =0
        # self.PlantDensity = ifthenelse(self.Plantation_Switch == 1, lookupscalar(self.PlantationLUT, 2, self.LandCover), lookupscalar(self.LandcoverLUT, 21, self.LandCover))        # [ha^ - 1]
        self.Terrestrial = lookupscalar(self.ManagementLUT, 11, self.LandCover)       # []
        self.PlantingDay1 = lookupscalar(self.ManagementLUT, 12, self.LandCover)        # [] Julian day
        self.PlantingDay2 = lookupscalar(self.ManagementLUT, 13, self.LandCover)        # [] Julian day
        self.SecondCropID = lookupscalar(self.ManagementLUT, 14, self.LandCover)
        self.SlashingDay = lookupscalar(self.ManagementLUT, 15, self.LandCover)      # [] Julian
        # Warum wird dieser Schalter zum JuliDay 1 abgefragt?:

        # ------ Options for unconstrained growth  -----------------------------------------------
        self.N_Limit = lookupscalar(self.PlantStressLUT, 1, self.LandCover)         # []
        self.P_Limit = lookupscalar(self.PlantStressLUT, 2, self.LandCover)         # []
        self.K_Limit = lookupscalar(self.PlantStressLUT, 3, self.LandCover)         # []
        self.WaterLimit = lookupscalar(self.PlantStressLUT, 4, self.LandCover)      # []

        # ------ Succession tab  -------------------------------------------------------------------
        self.W = lookupscalar(self.SuccessionLUT, 1, self.LandCover)                # [Mg/ha]
        self.Wrt = lookupscalar(self.SuccessionLUT, 2, self.LandCover)              # [Mg/ha]
        self.Wrtcoarse = self.Wrt * 0.7
        self.Wrtfine = self.Wrt - self.Wrtcoarse
        self.Wlv = lookupscalar(self.SuccessionLUT, 3, self.LandCover)              # [Mg/ha]
        self.Wso = 0 # [Mg/ha] at beginning of the year
        self.Wst = max(0, self.W - self.Wrt - self.Wlv - self.Wso)                  # [Mg/ha]
        self.WDst = 0 # [Mg/ha] death stems at beginning of the year #GC
        self.WDlv = 0 # [Mg/ha] death leaves at beginning of the year #GC
        # self.LAItot = lookupscalar(self.SuccessionLUT, 5, self.LandCover)              # [m^2/m^2]
        # self.LAItot=lookupscalar(SuccessionLUT,5,self.LandCover);      # [m^2/m^2] this should be eliminated from GUI as LAI is given by Wlv and self.SLA

        # -------------Parameters - single plant plantation canopy approach ------------ #GC
        self.CrownRadiusMax = ifthenelse(self.Plantation_Switch == 1, lookupscalar(self.CanopyStructureLUT, 1, self.LandCover), 0.000001)     # [m] maximum radius in open space

        self.CrownRadiusini = ifthenelse(self.PresVeg == 1, lookupscalar(self.SuccessionLUT, 5, self.LandCover), ifthenelse(self.Plantation_Switch == 1, lookupscalar(self.CanopyStructureLUT, 2, self.LandCover), 0.001))     # [m] initial crown radius equal lenght of leave and petiole of seedling if planted new, otherwise actual radius
        self.LAIcritBranching = ifthenelse(self.Plantation_Switch == 1, max(0.5, lookupscalar(self.CanopyStructureLUT, 3, self.LandCover)), 0.000001) # [] LAI at which branching (crown radius expansion) starts
        self.CrownShape = ifthenelse(self.Plantation_Switch == 1, lookupscalar(self.CanopyStructureLUT, 4, self.LandCover), 0.000001)         # Green canopy CrownRadius/Height ratio
        self.TrunkShape = lookupscalar(self.CanopyStructureLUT, 5, self.LandCover)              # [] assuming conical trunk shape, factor estimating top trunk diam. = self.DBH * Trunkshape or Trunkshape = TopDiam/self.DBH
        self.WoodDensity = lookupscalar(self.CanopyStructureLUT, 6, self.LandCover)             # [] wood density g/cm3
        self.aStemAllometry = lookupscalar(self.CanopyStructureLUT, 7, self.LandCover)           # [] a constant of allometric equation Wstem=a*DBH*exp(b)
        self.bStemAllometry = lookupscalar(self.CanopyStructureLUT, 8, self.LandCover)           # [] b constant of allometric equation Wstem=a*DBH*exp(b)
        # -------------Parameters plantation lut ------------ #GC
        self.RowDistance = ifthenelse(self.Plantation_Switch == 1, lookupscalar(self.PlantationLUT, 1, self.LandCover), 0.000001)        # [m] distance between rows
        # Conflict, because initialised for Annuals from Landcover:
        self.PlantDensity = max(1, ifthenelse(self.Plantation_Switch == 1, lookupscalar(self.PlantationLUT, 2, self.LandCover), lookupscalar(self.LandcoverLUT, 21, self.LandCover)))        # [ha^ - 1]
        self.RowDistanceWithin = ifthenelse(self.Plantation_Switch == 1, 10000. / (self.RowDistance * self.PlantDensity), 0.000001)              # [m] distance of plants within a row
        self.CrownRadiusini = min(sqrt(10000 / self.PlantDensity / self.PI),
        ifthenelse(pcrand(self.RowDistanceWithin > self.CrownRadiusini * 2, self.RowDistance >= self.CrownRadiusini * 2), self.CrownRadiusini,
        sqrt((ifthenelse(self.RowDistance > self.CrownRadiusini * 2, self.CrownRadiusini * 2, self.RowDistance) * ifthenelse(self.RowDistanceWithin > self.CrownRadiusini * 2, self.CrownRadiusini * 2, self.RowDistanceWithin)) / self.PI)))  # adjusting to high density planting where CRini is larger than RDistance or RDistandWithin
        # Einfacher, vergleichen mit obigem code:
        # self.CrownRadiusini=min(sqrt(10000/self.PlantDensity/3.14),
        # ifthenelse(pcrand(self.RowDistanceWithin >= self.CrownRadiusini*2, self.RowDistance >= self.CrownRadiusini*2),self.CrownRadiusini,
        # sqrt(min(self.RowDistance,self.CrownRadiusini*2)*min(self.RowDistanceWithin,self.CrownRadiusini*2)/3.14)))  # adjusting to high density planting where CRini is larger than RDistance or RDistandWithin

        self.CrownCoverAreaMax = ifthenelse(pcrand(self.RowDistanceWithin >= self.CrownRadiusMax * 2, self.RowDistance >= self.CrownRadiusMax * 2), (self.CrownRadiusMax)**2 * self.PI * self.PlantDensity,
        ifthenelse(self.RowDistance > (self.CrownRadiusMax * 2), self.CrownRadiusMax * 2, self.RowDistance) * ifthenelse(self.RowDistanceWithin > (self.CrownRadiusMax * 2), self.CrownRadiusMax * 2, self.RowDistanceWithin) * self.PlantDensity)
        # Einfacher:
        # self.CrownCoverAreaMax = ifthenelse(pcrand(self.RowDistanceWithin >= self.CrownRadiusMax * 2, self.RowDistance >= self.CrownRadiusMax * 2), sqrt(self.CrownRadiusMax) * self.PI * self.PlantDensity,
        # min(self.RowDistance, self.CrownRadiusMax * 2) * min(self.RowDistanceWithin, self.CrownRadiusMax * 2) * self.PlantDensity)

        self.CrownCoverArea = min(self.CrownCoverAreaMax, (self.CrownRadiusini)**2 * self.PI * self.PlantDensity)    # [m2/ha] initialisation total area per ha
        self.CrownRadiusMaxEff = sqrt(self.CrownCoverAreaMax / (self.PlantDensity * self.PI))   # [m] average maximum radius (effective) given the individual area available
        self.CrownCoverAreaFraction = ifthenelse(self.Plantation_Switch == 1, self.CrownCoverArea / 10000., 1)  # Relative crown area per ha which can intercept light


        # ------ Rubber module  -----------------------------------------------
        self.Tapping_frequency = lookupscalar(self.RubberLUT, 1, self.LandCover)    # [1/day] e.g. 0.5 is tapping every other day, 1 tapping every day etc
        self.Tapping_season_start = lookupscalar(self.RubberLUT, 2, self.LandCover) # Julian day when tapping season starts (range 1 - 365). This value can be > Tapping_season_end.
        # 150 refers to an example from North Thailand, where tapping starts beginning of May (Chantuma et al. 2009).
        self.Tapping_season_end = lookupscalar(self.RubberLUT, 3, self.LandCover)   # Julian day when tapping season ends (range 1 - 365). This value can be < Tapping_season_start.
        # 120 is for an example from North Thailand, where tapping stops by end of April for a month (Chantuma et al. 2009).
        self.Potential_Latex_flow = lookupscalar(self.RubberLUT, 4, self.LandCover) # An estimated maximum latex flow per day (default 10 g per tree at 500 trees per hectare)
        self.StemFractionFactor = lookupscalar(self.RubberLUT, 5, self.LandCover)   # Default 1% of the stem biomass (feel free to modify)
        self.DBHstartTapping = lookupscalar(self.RubberLUT, 6, self.LandCover)          # [cm] diamter stem at breast height when rubber tapping will start,  should be added to rubber tab

        self.LatexTapping_cum = 0   #GC
        self.LatexTapping_yearly = 0   #GC

        # ----Weed canopy development (LAI) ---
        #GC - zu einer Funktion mit gemeinsamem Schalter Weed_Switch zusammenfassen
        self.LAIRGRmax = ifthenelse(self.Weed_Switch == 1, lookupscalar(self.WeedLUT, 1, self.LandCover), 0.000001)       # [ha ha-1 d-1] Maximum relative increase in weed LAI [ha ha-1 d-1] WOFOST RGRLAI = 0.0294 for maize
        self.Weeding1st = ifthenelse(self.Weed_Switch == 1, lookupscalar(self.WeedLUT, 2, self.LandCover), 0.000001)      # [days after planting] First weeding after planting annual crop
        self.Weeding2nd = ifthenelse(self.Weed_Switch == 1, lookupscalar(self.WeedLUT, 3, self.LandCover), 0.000001)      # [days after planting] Second weeding after planting annual crop
        self.Weedingyearly1 = ifthenelse(self.Weed_Switch == 1, lookupscalar(self.WeedLUT, 4, self.LandCover), 0.000001)  # [Julian Day] First yearly weeding in perenials
        self.Weedingyearly2 = ifthenelse(self.Weed_Switch == 1, lookupscalar(self.WeedLUT, 5, self.LandCover), 0.000001)  # [Julian Day] First yearly weeding in perenials
        self.LAIWeedun = 0
        self.LAIWeedop = 0
        self.LAIWeed = 0

        # ------ Canopy diameter  -----------------------------------------------
        #? muss ersetzt und aus multicrop oder canopystructure initialisiert werden
        self.CanopyDiam = ifthenelse(self.CrownRadiusini > 0, self.CrownRadiusini, 0.1)   # [m] initial tree diameter
        # self.report(self.CanopyDiam, "candia")
        # self.CrownRadiusMax = lookupscalar(self.CanopyLUT, 2, self.LandCover)    #  [m] this shall be in LandCoverLUT
        # self.CanopyExpansionRateMax = lookupscalar(self.CanopyLUT, 3, self.LandCover)   # [cm/day]  this shall be in LandCoverLUT
        # ------ Planting distances and ground cover  ------------------------------
        # self.RowDistance = max(0.01, lookupscalar(self.CanopyLUT, 4, self.LandCover))   #  [m]
        # self.RowDistanceWithin = max(0.01, lookupscalar(self.CanopyLUT, 5, self.LandCover))   #  [m]

        # --------------------------------------------------------------------------
        self.Tcum = scalar(0)                                         # [degreeday]     # Cumulative temperature sum
        self.D = scalar(0)                                            # []              # Plant development stage
        self.Q10 = 1.8                                                # []
        self.VRootstock = self.Wrt/self.fineRWD/self.PlantDensity       # [m^3]             # Volume of individual rootstock at start of simulation
        # self.report(self.VRootstock,"rootvol")
        self.RootingDepth = max(0.5, ifthenelse(self.VRootstock == 0, 0, min(1.5 * (self.VRootstock/self.PI)**(1/3.) * 100, self.MaxRootDept, self.SoilDepth)))
        # self.report(self.RootingDepth,"root0d")
        #MVs wenn man "self.VRootstock ==0 , 0" weglÃ¤sst; 0**x geht in Python nicht!?!k
        #RootingDepth=max(0.5,min(1.5*(self.VRootstock/PI)**(1/3.)*100,self.MaxRootDept,self.SoilDepth))
        self.PlantAvWat = ifthenelse(pcror(self.TopSDepth == 0, self.SubSDepth == 0), 0, self.TopWat * (min(self.TopSDepth, self.RootingDepth)/self.TopSDepth) + self.SubWat * (max(0, self.RootingDepth - self.TopSDepth)/self.SubSDepth)) * self.CrownCoverAreaFraction  # [mm] #GC
        # self.report(self.PlantAvWat,"plavw")
        # ------ Vegetation period  -----------------------------------------------
        self.VegPer = ifthenelse(self.W > 0, boolean(1), boolean(0))
        self.SetBack = nominal(0)                                     # []
        self.PlantAge = scalar(0)
        self.LastYield = scalar(0)                                      # [Mg/ha]

        # ------ Management options  -----------------------------------------------
        self.ManDay1 = lookupscalar(self.ManureLUT, 1, self.LandCover)  # [] Julian day
        self.ManDay2 = lookupscalar(self.ManureLUT, 9, self.LandCover)  # [] Julian day
        self.ManDay3 = lookupscalar(self.ManureLUT, 17, self.LandCover) # [] Julian day
        self.FertDay1 = lookupscalar(self.FertiliserLUT, 1, self.LandCover) # [] Julian day
        self.FertDay2 = lookupscalar(self.FertiliserLUT, 5, self.LandCover) # [] Julian day
        self.FertDay3 = lookupscalar(self.FertiliserLUT, 9, self.LandCover) # [] Julian day
        self.FertDay4 = lookupscalar(self.FertiliserLUT, 13, self.LandCover)    # [] Julian day
        self.FertDay5 = lookupscalar(self.FertiliserLUT, 17, self.LandCover)    # [] Julian day
        self.FertDay6 = lookupscalar(self.FertiliserLUT, 21, self.LandCover)    # [] Julian day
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
        self.PloughDay1 = ifthenelse(self.Plough != 0, (self.PlantingDay1 + 358) % 365, 0)# [] Julian day of ploughing
        # self.report(self.PloughDay1,"ploone")
        self.PloughDay2 = ifthenelse(pcrand(self.Plough != 0, self.PlantingDay2 != 0), (self.PlantingDay2 +358) % 365, 0)  # [] Julian day of ploughing
        self.N_Fert_Cum = scalar(0)
        self.P_Fert_Cum = scalar(0)
        self.K_Fert_Cum = scalar(0)

        # ---------------------------------------------------------------------
        # ------ Development-dependent plant parameters  ----------------------
        # ---------------------------------------------------------------------
        # Partitioning as depending on plant development stages
        self.PRT_D1 = lookupscalar(self.AssimilatesLUT, 1, self.LandCover)         # [] root allocation, cardinal point 1, development
        self.PRT_P1 = lookupscalar(self.AssimilatesLUT, 2, self.LandCover)         # [] root allocation, cardinal point 2, development
        self.PRT_D2 = lookupscalar(self.AssimilatesLUT, 3, self.LandCover)         # [] root allocation, cardinal point 1, allocation
        self.PRT_P2 = lookupscalar(self.AssimilatesLUT, 4, self.LandCover)         # [] root allocation, cardinal point 2, allocation
        self.PLV_D1 = lookupscalar(self.AssimilatesLUT, 5, self.LandCover)         # [] leaf allocation, cardinal point 1, development
        self.PLV_P1 = lookupscalar(self.AssimilatesLUT, 6, self.LandCover)        # [] leaf allocation, cardinal point 2, development
        self.PLV_D2 = lookupscalar(self.AssimilatesLUT, 7, self.LandCover)        # [] leaf allocation, cardinal point 1, allocation
        self.PLV_P2 = lookupscalar(self.AssimilatesLUT, 8, self.LandCover)        # [] leaf allocation, cardinal point 2, allocation
        self.PSO_D1 = lookupscalar(self.AssimilatesLUT, 9, self.LandCover)        # [] storage organ allocation, cardinal point 1, development
        self.PSO_P1 = lookupscalar(self.AssimilatesLUT, 10, self.LandCover)        # [] storage organ allocation, cardinal point 2, development
        self.PSO_D2 = lookupscalar(self.AssimilatesLUT, 11, self.LandCover)        # [] storage organ allocation, cardinal point 1, allocation
        self.PSO_P2 = lookupscalar(self.AssimilatesLUT, 12, self.LandCover)        # [] storage organ allocation, cardinal point 2, allocation
        self.AMD_D1 = lookupscalar(self.AssimilatesLUT, 13, self.LandCover)         # [kgCO2 ha - 1 h - 1] max assimilation, cardinal point 1, development
        self.AMD_P1 = lookupscalar(self.AssimilatesLUT, 14, self.LandCover)         # [kgCO2 ha - 1 h - 1] max assimilation, cardinal point 2, development
        self.AMD_D2 = lookupscalar(self.AssimilatesLUT, 15, self.LandCover)         # [kgCO2 ha - 1 h - 1] max assimilation, cardinal point 1, rate
        self.AMD_P2 = lookupscalar(self.AssimilatesLUT, 16, self.LandCover)         # [kgCO2 ha - 1 h - 1] max assimilation, cardinal point 1, rate
        self.SLA_D1 = lookupscalar(self.AssimilatesLUT, 17, self.LandCover)       # [m^2/kg] specific leaf area, cardinal point 1, development
        self.SLA_P1 = lookupscalar(self.AssimilatesLUT, 18, self.LandCover)        # [m^2/kg] specific leaf area, cardinal point 2, development
        self.SLA_D2 = lookupscalar(self.AssimilatesLUT, 19, self.LandCover)        # [m^2/kg] specific leaf area, cardinal point 1, self.SLA
        self.SLA_P2 = lookupscalar(self.AssimilatesLUT, 20, self.LandCover)        # [m^2/kg] specific leaf area, cardinal point 2, self.SLA

        #GC: Warum bei plantations /100000 und bei anderen nicht? Unterschied Annuelle / Perenne?
        # Ganzen Plantation Block mit Plantation switch mÃ¶glichst weit hinten
        self.LAItot = ifthenelse(self.PresVeg == 0, 0, ifthenelse(self.Plantation_Switch == 1, self.Wlv * ((self.SLA_P1 / 10. + self.SLA_P2 / 10.) / 2.) * 10000 / self.CrownCoverArea, self.Wlv * ((self.SLA_P1 / 10. + self.SLA_P2 / 10.) / 2.)))  # assuming self.SLA is avg of given input values
        self.CrownRadius = ifthenelse(self.Plantation_Switch == 1, ifthenelse(self.PresVeg == 0, self.CrownRadiusini, min(self.CrownRadiusMaxEff, self.CrownRadiusini)), 0.000001)   # [m] initial plant crown diameter with given diam for existing vegetation - see canopystructureLUT

        # ------ NPK target concentrations in tissues as depending on plant development stages--------------------
        self.NTar_lvD1 = lookupscalar(self.NPKPlantLUT, 1, self.LandCover)            # all in [g/g]
        self.NTar_lvP1 = lookupscalar(self.NPKPlantLUT, 2, self.LandCover)
        self.NTar_lvD2 = lookupscalar(self.NPKPlantLUT, 3, self.LandCover)
        self.NTar_lvP2 = lookupscalar(self.NPKPlantLUT, 4, self.LandCover)

        self.NTar_rtD1 = lookupscalar(self.NPKPlantLUT, 5, self.LandCover)
        self.NTar_rtP1 = lookupscalar(self.NPKPlantLUT, 6, self.LandCover)
        self.NTar_rtD2 = lookupscalar(self.NPKPlantLUT, 7, self.LandCover)
        self.NTar_rtP2 = lookupscalar(self.NPKPlantLUT, 8, self.LandCover)

        self.NTar_stD1 = lookupscalar(self.NPKPlantLUT, 9, self.LandCover)
        self.NTar_stP1 = lookupscalar(self.NPKPlantLUT, 10, self.LandCover)
        self.NTar_stD2 = lookupscalar(self.NPKPlantLUT, 11, self.LandCover)
        self.NTar_stP2 = lookupscalar(self.NPKPlantLUT, 12, self.LandCover)

        self.NTar_soD1 = lookupscalar(self.NPKPlantLUT, 13, self.LandCover)
        self.NTar_soP1 = lookupscalar(self.NPKPlantLUT, 14, self.LandCover)
        self.NTar_soD2 = lookupscalar(self.NPKPlantLUT, 15, self.LandCover)
        self.NTar_soP2 = lookupscalar(self.NPKPlantLUT, 16, self.LandCover)

        self.PTar_lvD1 = lookupscalar(self.NPKPlantLUT, 17, self.LandCover)
        self.PTar_lvP1 = lookupscalar(self.NPKPlantLUT, 18, self.LandCover)
        self.PTar_lvD2 = lookupscalar(self.NPKPlantLUT, 19, self.LandCover)
        self.PTar_lvP2 = lookupscalar(self.NPKPlantLUT, 20, self.LandCover)

        self.PTar_rtD1 = lookupscalar(self.NPKPlantLUT, 21, self.LandCover)
        self.PTar_rtP1 = lookupscalar(self.NPKPlantLUT, 22, self.LandCover)
        self.PTar_rtD2 = lookupscalar(self.NPKPlantLUT, 23, self.LandCover)
        self.PTar_rtP2 = lookupscalar(self.NPKPlantLUT, 24, self.LandCover)

        self.PTar_stD1 = lookupscalar(self.NPKPlantLUT, 25, self.LandCover)
        self.PTar_stP1 = lookupscalar(self.NPKPlantLUT, 26, self.LandCover)
        self.PTar_stD2 = lookupscalar(self.NPKPlantLUT, 27, self.LandCover)
        self.PTar_stP2 = lookupscalar(self.NPKPlantLUT, 28, self.LandCover)

        self.PTar_soD1 = lookupscalar(self.NPKPlantLUT, 29, self.LandCover)
        self.PTar_soP1 = lookupscalar(self.NPKPlantLUT, 30, self.LandCover)
        self.PTar_soD2 = lookupscalar(self.NPKPlantLUT, 31, self.LandCover)
        self.PTar_soP2 = lookupscalar(self.NPKPlantLUT, 32, self.LandCover)

        self.KTar_lvD1 = lookupscalar(self.NPKPlantLUT, 33, self.LandCover)
        self.KTar_lvP1 = lookupscalar(self.NPKPlantLUT, 34, self.LandCover)
        self.KTar_lvD2 = lookupscalar(self.NPKPlantLUT, 35, self.LandCover)
        self.KTar_lvP2 = lookupscalar(self.NPKPlantLUT, 36, self.LandCover)

        self.KTar_rtD1 = lookupscalar(self.NPKPlantLUT, 37, self.LandCover)
        self.KTar_rtP1 = lookupscalar(self.NPKPlantLUT, 38, self.LandCover)
        self.KTar_rtD2 = lookupscalar(self.NPKPlantLUT, 39, self.LandCover)
        self.KTar_rtP2 = lookupscalar(self.NPKPlantLUT, 40, self.LandCover)

        self.KTar_stD1 = lookupscalar(self.NPKPlantLUT, 41, self.LandCover)
        self.KTar_stP1 = lookupscalar(self.NPKPlantLUT, 42, self.LandCover)
        self.KTar_stD2 = lookupscalar(self.NPKPlantLUT, 43, self.LandCover)
        self.KTar_stP2 = lookupscalar(self.NPKPlantLUT, 44, self.LandCover)

        self.KTar_soD1 = lookupscalar(self.NPKPlantLUT, 45, self.LandCover)
        self.KTar_soP1 = lookupscalar(self.NPKPlantLUT, 46, self.LandCover)
        self.KTar_soD2 = lookupscalar(self.NPKPlantLUT, 47, self.LandCover)
        self.KTar_soP2 = lookupscalar(self.NPKPlantLUT, 48, self.LandCover)

        # ------ self.Yield  -----------------------------------------------
        self.YieldCum = scalar(0)
        self.FirstYield = scalar(0)
        self.dataExchangeDay = ifthenelse(self.DecisionDay == 1, 365, self.DecisionDay - 1)   # Julian day of data transfer to decision-making model
        # ---------------------------------------------------------------------
        # ------ Fire  --------------------------------------------------------
        # ---------------------------------------------------------------------
        self.BurnDay = lookupscalar(self.BurnLUT, 1, self.LandCover)          # [d]
        self.BurnEfficacy = lookupscalar(self.BurnLUT, 2, self.LandCover)      # []
        self.Collect = lookupscalar(self.BurnLUT, 3, self.LandCover)          # switch
        self.CollectDay = lookupscalar(self.BurnLUT, 4, self.LandCover)      # [d]
        self.RatioCollected = lookupscalar(self.BurnLUT, 5, self.LandCover)  # []
        # self.RatioStrucInCollected = 0.85     # []
        self.N_Burn2Ash = 0.025             # []
        self.P_Burn2Ash = 0.222             # []
        self.K_Burn2Ash = 0.497             # []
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

        # ---------------------------------------------------------------------
        # ------ Decomposition  -----------------------------------------------
        # ---------------------------------------------------------------------
        #  ------  Decomposition constants same for top- and subsoil
        self.k_SurfLitterMetab = 0.025           # [] def 0.025
        self.k_SurfLitterStruc = 0.0042          # [] def 0.0042
        self.k_SoilLitterMetabTop = 0.05           # []  def 0.05
        self.k_SoilLitterStrucTop = 0.013429      # [] def 0.013429
        self.k_SoilLitterMetabSub = 0.005       # [] def 0.005
        self.k_SoilLitterStrucSub = 0.0013429      # [] def 0.0013429
        self.k_ActiveTop = 0.02                 # [] def 0.02
        self.k_SlowTop = 0.000443                 # [] def 0.000443
        self.k_PassiveTop = 0.0000186             # [] def 0.0000186
        self.k_ActiveSub = 0.002                 # [] def 0.002
        self.k_SlowSub = 0.0000443                 # [] def 0.0000443
        self.k_PassiveSub = 0.00000186             # [] def 0.00000186

        self.K_relrate = 0.8 # [] K release on the day of litterfall
        # ------ Respiration fractions  -------------------------------
        self.RespFracGeneral = 0.55  # [] Share of available C respired. If this is changed, then other respiration fractions may need to be changed too (add up to 1).
        self.RespFracSurfLitterStruc2Active = 0.45  # []
        self.RespFracLitterStruc2Slow = 0.30    # []

        # ------ CN and CP ratios  -------------------------------
        self.CNtarget_Metab = 25    # [] CENTURY 11 - 25. Wanulcas 8
        self.CN_Struc = 150           # [] CENTURY fixed ratio, same for soil and surface litter
        self.CN_Active = 8            # [] CENTURY same for top -  and subsoil
        self.CN_Slow = 11             # [] CENTURY same for top -  and subsoil
        self.CN_Passive = 11          # [] CENTURY same for top -  and subsoil
        self.CP_Struc = 1000          # [] same for top -  and subsoil
        self.CP_Active = 250          # [] same for top -  and subsoil   http://www.ctahr.hawaii.edu/mauisoil/c_nutrients02.aspx
        self.CP_Slow = 300            # [] same for top -  and subsoil
        self.CP_Passive = 400         # [] same for top -  and subsoil

        # ------ Plant Quality and remobilisation of NPK before abscission  ---------------
        self.Leaf_Lignin = lookupscalar(self.PlantQualityLUT, 1, self.LandCover)  # []
        self.Stem_Lignin = lookupscalar(self.PlantQualityLUT, 2, self.LandCover)  # []
        self.Root_Lignin = lookupscalar(self.PlantQualityLUT, 3, self.LandCover)  # []
        # self.Leaf_PP = lookupscalar(self.PlantQualityLUT, 4, self.LandCover)  # []    # to be implemented
        # self.Stem_PP = lookupscalar(self.PlantQualityLUT, 5, self.LandCover)  # []    # to be implemented
        # self.Root_PP = lookupscalar(self.PlantQualityLUT, 6, self.LandCover)  # []    # to be implemented
        self.RemobilisationEfficiency_N = lookupscalar(self.PlantQualityLUT, 7, self.LandCover)     # [] # share that goes back into the plant before abscission
        self.RemobilisationEfficiency_P = lookupscalar(self.PlantQualityLUT, 8, self.LandCover)     # []
        self.RemobilisationEfficiency_K = lookupscalar(self.PlantQualityLUT, 9, self.LandCover)     # []

        # ------ Initialisation of some plant growth flows  ------------------------
        self.dWrt_Top = scalar(0)
        self.dRootVol_Top = scalar(0)
        self.dWrt_Sub = scalar(0)
        self.dRootVol_Sub = scalar(0)
        self.dWDrt = scalar(0)

        # ------ Surface litter  ------------------------------------------------------
        self.ResiduePotInput_C_top_CumAnn = scalar(0)
        SurfLitter_DM = lookupscalar(self.LitterInitLUT, 1, self.LandCover)          # [Mg/ha], LU - specific
        SurfLitter_Lignin = lookupscalar(self.LitterInitLUT, 2, self.LandCover)      # []
        SurfLitter_N = lookupscalar(self.LitterInitLUT, 3, self.LandCover)          # []
        SurfLitter_C = SurfLitter_DM * 0.42                                  # [Mg/ha]
        SurfLitterMetab_Share = ifthenelse(SurfLitter_N == 0, 0, max(0, min(1, 0.85 - 0.018 * SurfLitter_Lignin/SurfLitter_N)))  # []
        # self.report(SurfLitterMetab_Share, "slms")
        self.SurfLitterMetab_C = SurfLitterMetab_Share * SurfLitter_C          # [Mg/ha]
        self.SurfLitterStruc_C = SurfLitter_C - self.SurfLitterMetab_C       # [Mg/ha]
        self.SurfLitterStruc_N = self.SurfLitterStruc_C/self.CN_Struc          # [Mg/ha]
        self.SurfLitterMetab_N = max(0.0001, SurfLitter_N * SurfLitter_DM - self.SurfLitterStruc_N)              # [Mg/ha]
        self.CN_SurfLitterMetab = ifthenelse(self.SurfLitterMetab_N == 0, 25, self.SurfLitterMetab_C/self.SurfLitterMetab_N)  # []
        # self.report(self.CN_SurfLitterMetab, "cnslm")
        SurfLitter_P = lookupscalar(self.LitterInitLUT, 4, self.LandCover) * SurfLitter_DM                              # [Mg/ha]
        self.SurfLitterStruc_P = self.SurfLitterStruc_C/self.CP_Struc              # [Mg/ha]
        #?# Kann negativ werden, wenn die vorigen schlecht parametrisiert sind:
        self.SurfLitterMetab_P = max(0, SurfLitter_P - self.SurfLitterStruc_P)  # [Mg/ha]
        self.SurfLitterMetab_K = lookupscalar(self.LitterInitLUT, 5, self.LandCover) * SurfLitter_DM                      # [Mg/ha] all K is metabolic
        self.CP_SurfLitterMetab = ifthenelse(self.SurfLitterMetab_P == 0, 500, min(500, max(90, self.SurfLitterMetab_C/self.SurfLitterMetab_P)))  # []
        # self.report(self.CP_SurfLitterMetab, "cpslm")

        # ------ Topsoil litter  ------------------------------------------------------
        SoilLitter_DM_Top = lookupscalar(self.LitterInitLUT, 6, self.LandCover)  # [Mg/ha], LU - specific
        SoilLitter_C_Top = SoilLitter_DM_Top * 0.42                                  # [Mg/ha]
        SoilLitter_Lignin_Top = lookupscalar(self.LitterInitLUT, 7, self.LandCover)      # [] dimensionless concentration
        self.SoilLitter_N_Conc_Top = lookupscalar(self.LitterInitLUT, 8, self.LandCover)  # [] dimensionless concentration
        SoilLitterMetab_Share_Top = ifthenelse(self.SoilLitter_N_Conc_Top == 0, 0, max(0, min(1, 0.85 - 0.018 * SoilLitter_Lignin_Top/self.SoilLitter_N_Conc_Top)))  # []
        SoilLitter_N_Top = ifthenelse(self.SoilLitter_N_Conc_Top == 0, 0, SoilLitter_C_Top/0.42 * self.SoilLitter_N_Conc_Top)          # [Mg/ha]
        #CN_SoilLitter_Top = ifthenelse(SoilLitter_N_Top == 0, 80, SoilLitter_C_Top/SoilLitter_N_Top)
        # self.report(CN_SoilLitter_Top, "cnslt")
        self.SoilLitterMetab_C_Top = SoilLitter_C_Top * SoilLitterMetab_Share_Top          # [Mg/ha]
        self.SoilLitterStruc_C_Top = SoilLitter_C_Top - self.SoilLitterMetab_C_Top              # [Mg/ha]
        self.SoilLitterStruc_N_Top = self.SoilLitterStruc_C_Top/self.CN_Struc                          # [Mg/ha]
        self.SoilLitterMetab_N_Top = max(0, SoilLitter_N_Top - self.SoilLitterStruc_N_Top)      # [Mg/ha]

        SoilLitter_P_Top = (lookupscalar(self.LitterInitLUT, 9, self.LandCover)/1000000) * SoilLitter_C_Top/0.42           # [Mg/ha]
        self.SoilLitterStruc_P_Top = self.SoilLitterStruc_C_Top/self.CP_Struc                          # [Mg/ha]
        self.SoilLitterMetab_P_Top = max(0, SoilLitter_P_Top - self.SoilLitterStruc_P_Top)    #?#negativ?            # [Mg/ha]
        #?# Diese Limitierung auf 500 ist ein Artefakt
        self.CP_SoilLitterMetab_Top = ifthenelse(self.SoilLitterMetab_P_Top == 0, 500, self.SoilLitterMetab_C_Top/self.SoilLitterMetab_P_Top)     #?#negativ?     # []
        # self.report(self.CP_SoilLitterMetab_Top, "cpslt")
        self.SoilLitterMetab_K_Top = lookupscalar(self.LitterInitLUT, 10, self.LandCover) * SoilLitter_C_Top/0.42                  # [] * [Mg/ha]/0.42 = [Mg/ha] all K is metabolic

        # ------ Subsoil litter  ------------------------------------------------------
        SoilLitter_DMSub = lookupscalar(self.LitterInitLUT, 11, self.LandCover)                       # [Mg/ha], LU - specific
        SoilLitter_C_Sub = SoilLitter_DMSub * 0.42                                             # [Mg/ha]
        SoilLitter_Lignin_Sub = lookupscalar(self.LitterInitLUT, 12, self.LandCover)             # [] dimensionless concentration
        SoilLitter_N_Conc_Sub = lookupscalar(self.LitterInitLUT, 13, self.LandCover)        # [] dimensionless concentration
        SoilLitterMetab_Share_Sub = ifthenelse(SoilLitter_N_Conc_Sub == 0, 0, max(0, min(1, 0.85 - 0.018 * SoilLitter_Lignin_Sub/SoilLitter_N_Conc_Sub)))##passt 20.3.14 # []
        SoilLitter_N_Sub = ifthenelse(SoilLitter_N_Conc_Sub == 0, 0, SoilLitter_C_Sub/0.42 * SoilLitter_N_Conc_Sub)  # [Mg/ha]
        #CN_SoilLitter_Sub = SoilLitter_C_Sub/SoilLitter_N_Sub
        # self.report(CN_SoilLitter_Sub, "cnsls")
        self.SoilLitterMetab_C_Sub = SoilLitter_C_Sub * SoilLitterMetab_Share_Sub               # [Mg/ha]
        self.SoilLitterStruc_C_Sub = SoilLitter_C_Sub - self.SoilLitterMetab_C_Sub               # [Mg/ha]
        self.SoilLitterStruc_N_Sub = self.SoilLitterStruc_C_Sub/self.CN_Struc                    # [Mg/ha]
        self.SoilLitterMetab_N_Sub = max(0, SoilLitter_N_Sub - self.SoilLitterStruc_N_Sub)##passt 20.3.14     # [Mg/ha]

        SoilLitter_P_Sub = (lookupscalar(self.LitterInitLUT, 14, self.LandCover)/1000000) * SoilLitter_C_Sub/0.42     # [Mg/ha]
        self.SoilLitterStruc_P_Sub = self.SoilLitterStruc_C_Sub/self.CP_Struc                     # [Mg/ha]
        self.SoilLitterMetab_P_Sub = max(0, SoilLitter_P_Sub - self.SoilLitterStruc_P_Sub)               # [Mg/ha]
        # Diese Limitierung auf 500 ist ein Artefakt
        self.CP_SoilLitterMetab_Sub = ifthenelse(self.SoilLitterMetab_P_Sub == 0, 500, self.SoilLitterMetab_C_Sub/self.SoilLitterMetab_P_Sub)    # []
        # self.report(self.CP_SoilLitterMetab_Sub, "cpsls")
        self.SoilLitterMetab_K_Sub = lookupscalar(self.LitterInitLUT, 15, self.LandCover)             # [] * [Mg/ha]/0.42 = [Mg/ha]

        # ------ Initialisation of flows  -------------------------------------
        self.CO2_C_Profile_Cum = scalar(0)

        # ---------------------------------------------------------------------
        # ------ SOM section  -------------------------------------------------
        # ---------------------------------------------------------------------
        ActiveFracSOMTop = lookupscalar(self.LU_SOMInitLUT, 1, self.LandCover)     # [] LandCover - specific share of active fraction in SOM
        SlowFracSOMTop = lookupscalar(self.LU_SOMInitLUT, 2, self.LandCover)     # [] LandCover - specific share of slow fraction in SOM
        ActiveFracSOMSub = lookupscalar(self.LU_SOMInitLUT, 3, self.LandCover)     # [] LandCover - specific share of active fraction in SOM
        SlowFracSOMSub = lookupscalar(self.LU_SOMInitLUT, 4, self.LandCover)     # [] LandCover - specific share of slow fraction in SOM
        # LUSOM_modifier = lookupscalar(self.LU_SOMInitLUT, 5, self.LandCover)
        PassiveFracSOMTop = 1 - ActiveFracSOMTop - SlowFracSOMTop
        PassiveFracSOMSub = 1 - ActiveFracSOMSub - SlowFracSOMSub

        self.Active_C_Top = C_SOMTop * ActiveFracSOMTop        # [Mg/ha] * [] = [Mg/ha]
        self.Active_C_Sub = C_SOMSub * ActiveFracSOMSub        # [Mg/ha]
        self.Active_N_Top = self.Active_C_Top/self.CN_Active   # [Mg/ha]/[] = [Mg/ha]
        self.Active_N_Sub = self.Active_C_Sub/self.CN_Active   # [Mg/ha]
        self.Active_P_Top = self.Active_C_Top/self.CP_Active   # [Mg/ha]
        self.Active_P_Sub = self.Active_C_Sub/self.CP_Active   # [Mg/ha]

        self.Act_C_Dep = scalar(0)
        self.Slow_C_Dep = scalar(0)
        self.Pass_C_Dep = scalar(0)

        self.Active_C_Erod_PixTop = scalar(0)
        self.Active_C_Erod_PixSub = scalar(0)
        self.Slow_C_Erod_PixTop = scalar(0)
        self.Slow_C_Erod_PixSub = scalar(0)
        self.Passive_C_Erod_PixTop = scalar(0)
        self.Passive_C_Erod_PixSub = scalar(0)

        self.Slow_C_Top = C_SOMTop * SlowFracSOMTop                # [Mg/ha] * [] = [Mg/ha]
        self.Slow_C_Sub = C_SOMSub * SlowFracSOMSub                # [Mg/ha]
        self.Slow_N_Top = self.Slow_C_Top/self.CN_Slow                     # [Mg/ha]/[] = [Mg/ha]
        self.Slow_N_Sub = self.Slow_C_Sub/self.CN_Slow                     # [Mg/ha]
        self.Slow_P_Top = self.Slow_C_Top/self.CP_Slow                     # [Mg/ha]
        self.Slow_P_Sub = self.Slow_C_Sub/self.CP_Slow                     # [Mg/ha]

        self.Passive_C_Top = C_SOMTop * PassiveFracSOMTop       # [Mg/ha] * [] = [Mg/ha]
        self.Passive_C_Sub = C_SOMSub * PassiveFracSOMSub       # [Mg/ha]
        self.Passive_N_Top = self.Passive_C_Top/self.CN_Passive             # [Mg/ha]/[] = [Mg/ha]
        self.Passive_N_Sub = self.Passive_C_Sub/self.CN_Passive             # [Mg/ha]
        self.Passive_P_Top = self.Passive_C_Top/self.CP_Passive             # [Mg/ha]
        self.Passive_P_Sub = self.Passive_C_Sub/self.CP_Passive             # [Mg/ha]
        self.TempLimSub = scalar(1)
        self.WatLimSub = scalar(1)
        return


    def dynamic(self):
        self.print_pause = True
        while self.pause and not self._cancle_this_run:
            if self.print_pause:
                self.call_back_function("Pause ...")
            self.print_pause = False
            print "pause"
            time.sleep(5)

        if self._cancle_this_run:
            self.markAsRunning(False)
            return

        if self.currentTimeStep() == 1:
            self.startTime = time.time()
            self.elapsedTimeStepTime = deque()
            self.elapsedTime = 0
            print "dynamic start"

        self.startTimeTimeStep = time.time()

        self.JulianDay =  scalar(self.currentTimeStep()) % 365            # korrekt 28082012
        self.JulianDay = ifthenelse(self.JulianDay > 0, self.JulianDay, 365)        # korrekt 28082012
        JulianNonSpat = self.currentTimeStep() % 365
        self.Year = (self.currentTimeStep() - 1 )// 365 + 1            # korrekt 28082012

        # ------ Meteorological data  -----------------------------------------------
        self.DailyRain = timeinputscalar(self.Rainfall, self.AreaMap)            # [mm]
        self.DailyRain_Cum = self.DailyRain_Cum + self.DailyRain   # [mm]
        self.GlobalRad = timeinputscalar(self.Radiation, self.AreaMap)           # [W/m^2]
        self.T = timeinputscalar(self.Temp, self.AreaMap) + 0.005 * (self.ElevationWeatherStation - self.DEM)      # [degrees C] #!#self eigentlich net nÃ¶tig
        self.ET0 = timeinputscalar(self.I_ET0, self.AreaMap)                     # [mm]                # Measured daily self.ET0
        # AverageSoilT = 25
        self.MiddleSubsoil = self.TopSDepth + (self.SubSDepth - self.TopSDepth) / 2.0 # [cm]
        #----------------Hybrid model, Kang et al (2000)---------
        self.SoilTTopold = ifthenelse(self.currentTimeStep() == 1, self.T, self.SoilTTop)
        # Dampening ratio at given soil depth, 0.005 = ksj, mean thermal diffusivity [cm^2*s], 31536000 s per year:
        self.DampRTop = exp(-self.TopSDepth / 2.0 * (self.PI / (0.005 * 31536000))** 0.5)

        self.SoilTTop = ifthenelse (self.currentTimeStep() ==  1, self.T, ifthenelse(self.T > self.SoilTTopold, self.SoilTTopold + (self.T - self.SoilTTopold) * self.DampRTop * exp(-0.45 * (self.LAItot + (self.SurfLitterStruc_C + self.SurfLitterMetab_C))),
        self.SoilTTopold + (self.T - self.SoilTTopold) * self.DampRTop * exp(-0.45 * (self.SurfLitterStruc_C + self.SurfLitterMetab_C)))) # [Â°C], 0.45 = Extinction coefficient
        # self.report(self.SoilTTop, "soiltt")
        # self.SoilTTop = timeinputscalar(self.SoilTemp, self.AreaMap)                # [Â°C]

        self.SoilTSubold = ifthenelse(self.currentTimeStep() == 1, self.T, self.SoilTSub)
        self.DampRSub = exp(-self.MiddleSubsoil * (self.PI / (0.005 * 31536000))** 0.5)
        self.SoilTSub = ifthenelse(self.MiddleSubsoil == 0, self.SoilTTop, ifthenelse(self.currentTimeStep() == 1, self.T, ifthenelse(self.T > self.SoilTSubold, self.SoilTSubold + (self.T - self.SoilTSubold) * self.DampRSub * exp(-0.45 * (self.LAItot + (self.SurfLitterStruc_C + self.SurfLitterMetab_C))), self.SoilTSubold + (self.T - self.SoilTSubold) * self.DampRSub * exp(-0.45 * (self.SurfLitterStruc_C + self.SurfLitterMetab_C)))))
        # self.report(self.SoilTSub, "soilts")

        # ------ LUC block  -----------------------------------------------
        self.PastLandCover = self.LandCover
        self.PlantParameters = self.LandCover
        #self.report(self.PlantParameters, "PlantPa")
        self.SecondCrop = ifthenelse(self.SecondCropID == 0, self.LandCover, nominal(self.SecondCropID))
        # self.report(self.SecondCrop, "SecCrop")

        if self.JulianDay == 1:
            self.SlashingDay = ifthenelse(self.JulianDay == 1, lookupscalar(self.ManagementLUT, 15, self.LandCover), self.SlashingDay)          # [] Julian
            # self.report(self.SlashingDay,"SlasDay")
            # self.LandCover = ifthenelse(self.JulianDay != 1, self.LandCover, "LC420_%d.map" % self.Year)
            self.LandCover = ifthenelse(self.JulianDay == 1, self.getLandcoverMapForYear(self.Year - 1), self.LandCover)
            self.CutTreeThisYear = ifthenelse(self.JulianDay == 1, ifthenelse(pcrand(self.Annual == 0, self.LandCover != self.PastLandCover), boolean(1), 0), self.CutTreeThisYear)
            # self.report(self.CutTreeThisYear, "CutTreY")

            # ------ Management tab  -----------------------------------------------
            self.Annual = ifthenelse(self.JulianDay == 1, lookupscalar(self.ManagementLUT, 1, self.LandCover), self.Annual)            # []
            # self.report(self.Annual, "Annual")        #stimmt
            self.Plough = ifthenelse(self.JulianDay == 1, lookupscalar(self.ManagementLUT, 4, self.LandCover), self.Plough)     # [] switch, ploughing yes/no
            # self.report(self.Plough, "Plough") #stimmt
            self.PlantingDay1 = ifthenelse(self.JulianDay == 1, lookupscalar(self.ManagementLUT, 12, self.LandCover), self.PlantingDay1)
            # self.report(self.PlantingDay1, "PlantOn") #stimmt
            self.PlantingDay2 = ifthenelse(self.JulianDay == 1, lookupscalar(self.ManagementLUT, 13, self.LandCover), self.PlantingDay2)
            # self.report(self.PlantingDay2, "PlantTw")    #stimmt
            self.Plantation_Switch = ifthenelse(self.JulianDay == 1, lookupscalar(self.ManagementLUT, 10, self.LandCover), self.Plantation_Switch)
            # self.report(self.Plantation_Switch, "plaswit")
        else:
            pass
        # ------ Planting and slashing times  -----------------------------------------------
        self.VegPer_Last = self.VegPer
        #self.report(self.VegPer_Last, "VegPerL") stimmt
        # ------ Slashing  -----------------------------------------------
        self.CutTree = ifthenelse(pcrand(self.CutTreeThisYear == 1, self.JulianDay == self.SlashingDay), boolean(1), 0)
        # self.report(self.CutTree, "CutTree")    #stimmt
        self.CutAnnual = ifthenelse(pcrand(self.Annual != 0, self.D >= 2), boolean(1), 0)
        #self.report(self.CutAnnual, "CutAnn") stimmt
        self.VegPer = ifthenelse(pcror(self.CutAnnual == 1, self.CutTree == 1), boolean(0), self.VegPer)                     # [] switch
        #self.report(self.VegPer, "VegPer") #muss stimmen, wenn VegPerL stimmt

        # ------ Planting and vegetation period  -----------------------------------------------
        self.Tcum = ifthenelse(self.VegPer == 0, scalar(0), self.Tcum)
        #self.report(self.Tcum, "TcumOne") stimmt
        self.Wrt = ifthenelse(self.VegPer == 0, scalar(0), self.Wrt)                              # [Mg/ha]
        # self.report(self.Wrt, "Wr1t")
        self.Wlv = ifthenelse(self.VegPer == 0, scalar(0), self.Wlv)                              # [Mg/ha]
        #self.report(self.Wlv, "Wlv")-> write tss
        self.Wst = ifthenelse(self.VegPer == 0, scalar(0), self.Wst)                              # [Mg/ha]
        #self.report(self.Wst, "Wst")-> write tss
        self.Wso = ifthenelse(self.VegPer == 0, scalar(0), self.Wso)
        #self.report(self.Wso, "Wso")-> write tss
        self.PlantAge  =  ifthenelse(pcror(self.CutTree == 1, self.CutAnnual == 1), scalar(0), self.PlantAge)
        #self.report(self.PlantAge, "PlantAge")
        self.PlantPlant = ifthenelse(self.VegPer == 0, ifthenelse(pcror(self.JulianDay == self.PlantingDay1, self.JulianDay == self.PlantingDay2), boolean(1), 0), 0)
        # self.report(self.PlantPlant, "PlaPla")
        self.PlantAge = ifthenelse(self.PlantPlant == 1, scalar(1), self.PlantAge)
        #self.report(self.PlantAge, "PlaAge")
        self.PlantAge = ifthenelse(self.VegPer == 1, self.PlantAge + 1, self.PlantAge)
        #self.report(self.PlantAge, "PlanAge")
        # Orig self.VegPer = ifthenelse(self.PlantPlant == 1, 1, self.VegPer)                   # [] switch
        self.VegPer = ifthenelse(pcror(self.PresVeg == 1, self.PlantPlant == 1), 1, self.VegPer)                   # [] switch

        # self.report(self.VegPer, "VegPerT")

        # ------ Nutrient inputs  -----------------------------------------------
        self.N_atmo = 0.14 * sqrt(self.DailyRain)/1000                           # [Mg/ha/d]
        # self.report(scalar(self.AreaMap) * self.N_atmo, "natm")
        self.NFix = self.NFixRatio * self.N_PlantUptake # [Mg/ha/d]
        #?# self.report(self.NFix, "NFix")   # differiert ab timestep 5
        self.NFix_Cum = self.NFix_Cum + self.NFix
        #?# self.report(self.NFix_Cum, "NFixC")   # differiert ab timestep 5

        # ------ Fertiliser and manure application and ploughing dates  -----------------------------------------------
        if self.JulianDay == 1:
            self.ManDay1 = ifthenelse(self.JulianDay == 1, lookupscalar(self.ManureLUT, 1, self.LandCover), self.ManDay1)                            # [] Julian day
            #self.report(self.ManDay1, "ManDOne") # stimmt
            self.ManDay2 = ifthenelse(self.JulianDay == 1, lookupscalar(self.ManureLUT, 9, self.LandCover), self.ManDay2)                            # [] Julian day
            #self.report(self.ManDay2, "ManDTwo")
            self.ManDay3 = ifthenelse(self.JulianDay == 1, lookupscalar(self.ManureLUT, 17, self.LandCover), self.ManDay3)                           # [] Julian day
            #self.report(self.ManDay3, "ManDThr") # stimmt
            self.FertDay1 = ifthenelse(self.JulianDay == 1, lookupscalar(self.FertiliserLUT, 1, self.LandCover), self.FertDay1)                          # [] Julian day
            # self.report(self.FertDay1, "FertDOn") # stimmt
            self.FertDay2 = ifthenelse(self.JulianDay == 1, lookupscalar(self.FertiliserLUT, 5, self.LandCover), self.FertDay2)                          # [] Julian day
            # self.report(self.FertDay2, "FertDTw") # stimmt
            self.FertDay3 = ifthenelse(self.JulianDay == 1, lookupscalar(self.FertiliserLUT, 9, self.LandCover), self.FertDay3)                          # [] Julian day
            # self.report(self.FertDay3, "FertDTh")
            self.FertDay4 = ifthenelse(self.JulianDay == 1, lookupscalar(self.FertiliserLUT, 13, self.LandCover), self.FertDay4)                          # [] Julian day
            # self.report(self.FertDay4, "FertDFo")
            self.FertDay5 = ifthenelse(self.JulianDay == 1, lookupscalar(self.FertiliserLUT, 17, self.LandCover), self.FertDay5)                          # [] Julian day
            # self.report(self.FertDay5, "FertDFi")
            self.FertDay6 = ifthenelse(self.JulianDay == 1, lookupscalar(self.FertiliserLUT, 21, self.LandCover), self.FertDay6)                          # [] Julian day
            # self.report(self.FertDay6, "FertDSi") # stimmt

            self.PlantParameters = ifthenelse(self.JulianDay == 1, self.LandCover, ifthenelse(self.JulianDay == self.PlantingDay2, self.SecondCrop, self.PlantParameters))
        else:
            pass

        self.PloughDay1 = ifthenelse(pcrand(self.Plough != 0, self.PlantingDay1 != 0), (self.PlantingDay1 + 358) % 365, 0)  # [] Julian day of ploughing
        # self.report(self.PloughDay1, "PlowDOn") # stimmt
        self.PloughDay2 = ifthenelse(pcrand(self.Plough != 0, self.PlantingDay2 != 0), (self.PlantingDay2 + 358) % 365, 0)  # [] Julian day of ploughing
        #self.report(self.PloughDay2, "PlowDTw") stimmt

        # ------ Fertiliser inputs  -----------------------------------------------
        fertDayOneArray = pcr2numpy(self.FertDay1,-9999)
        uniqueValues = np.unique(fertDayOneArray)
        fertDayOneList = list(uniqueValues)

        if JulianNonSpat in fertDayOneList:
            self.N_FertiliserApplication1 = ifthenelse(self.JulianDay == self.FertDay1, lookupscalar(self.FertiliserLUT, 2, self.LandCover)/1000, 0)    # [Mg/ha]
            self.P_FertiliserApplication1 = ifthenelse(self.JulianDay == self.FertDay1, lookupscalar(self.FertiliserLUT, 3, self.LandCover)*(1-self.P_SorpCoeff)/1000, 0)    # [Mg/ha]
            self.K_FertiliserApplication1 = ifthenelse(self.JulianDay == self.FertDay1, lookupscalar(self.FertiliserLUT, 4, self.LandCover)/1000, 0)    # [Mg/ha]
        else:
            self.N_FertiliserApplication1 = self.AreaScal * 0
            self.P_FertiliserApplication1 = self.AreaScal * 0
            self.K_FertiliserApplication1 = self.AreaScal * 0
        # self.report(self.N_FertiliserApplication1, "NFertOn")
        # self.report(self.P_FertiliserApplication1, "PFertOn")
        # self.report(self.K_FertiliserApplication1, "KFertOn")

        fertDayTwoArray = pcr2numpy(self.FertDay2,-9999)
        uniqueValues = np.unique(fertDayTwoArray)
        fertDayTwoList = list(uniqueValues)

        if JulianNonSpat in fertDayTwoList:
            self.N_FertiliserApplication2 = ifthenelse(self.JulianDay == self.FertDay2, lookupscalar(self.FertiliserLUT, 6, self.LandCover)/1000, 0)    # [Mg/ha]
            self.P_FertiliserApplication2 = ifthenelse(self.JulianDay == self.FertDay2, lookupscalar(self.FertiliserLUT, 7, self.LandCover)*(1-self.P_SorpCoeff)/1000, 0)    # [Mg/ha]
            self.K_FertiliserApplication2 = ifthenelse(self.JulianDay == self.FertDay2, lookupscalar(self.FertiliserLUT, 8, self.LandCover)/1000, 0)    # [Mg/ha]
        else:
            self.N_FertiliserApplication2 = self.AreaScal * 0
            self.P_FertiliserApplication2 = self.AreaScal * 0
            self.K_FertiliserApplication2 = self.AreaScal * 0
        # self.report(self.N_FertiliserApplication2, "NFertTw")
        # self.report(self.P_FertiliserApplication2, "PFertTw")
        # self.report(self.K_FertiliserApplication2, "KFertTw")

        fertDayThreeArray = pcr2numpy(self.FertDay3,-9999)
        uniqueValues = np.unique(fertDayThreeArray)
        fertDayThreeList = list(uniqueValues)

        if JulianNonSpat in fertDayThreeList:
            self.N_FertiliserApplication3 = ifthenelse(self.JulianDay == self.FertDay3, lookupscalar(self.FertiliserLUT, 10, self.LandCover)/1000, 0)    # [Mg/ha]
            self.P_FertiliserApplication3 = ifthenelse(self.JulianDay == self.FertDay3, lookupscalar(self.FertiliserLUT, 11, self.LandCover)*(1-self.P_SorpCoeff)/1000, 0)    # [Mg/ha]
            self.K_FertiliserApplication3 = ifthenelse(self.JulianDay == self.FertDay3, lookupscalar(self.FertiliserLUT, 12, self.LandCover)/1000, 0)    # [Mg/ha]
        else:
            self.N_FertiliserApplication3 = self.AreaScal * 0
            self.P_FertiliserApplication3 = self.AreaScal * 0
            self.K_FertiliserApplication3 = self.AreaScal * 0

        # self.report(self.N_FertiliserApplication3, "NFertTh")
        # self.report(self.P_FertiliserApplication3, "PFertTh")
        # self.report(self.K_FertiliserApplication3, "KFertTh")

        fertDayFourArray = pcr2numpy(self.FertDay4,-9999)
        uniqueValues = np.unique(fertDayFourArray)
        fertDayFourList = list(uniqueValues)

        if JulianNonSpat in fertDayFourList:
            self.N_FertiliserApplication4 = ifthenelse(self.JulianDay == self.FertDay4, lookupscalar(self.FertiliserLUT, 14, self.LandCover)/1000, 0)    # [Mg/ha]
            self.P_FertiliserApplication4 = ifthenelse(self.JulianDay == self.FertDay4, lookupscalar(self.FertiliserLUT, 15, self.LandCover)*(1-self.P_SorpCoeff)/1000, 0)    # [Mg/ha]
            self.K_FertiliserApplication4 = ifthenelse(self.JulianDay == self.FertDay4, lookupscalar(self.FertiliserLUT, 16, self.LandCover)/1000, 0)    # [Mg/ha]
        else:
            self.N_FertiliserApplication4 = self.AreaScal * 0
            self.P_FertiliserApplication4 = self.AreaScal * 0
            self.K_FertiliserApplication4 = self.AreaScal * 0

        # self.report(self.N_FertiliserApplication4, "NFertFo")
        # self.report(self.P_FertiliserApplication4, "PFertFo")
        # self.report(self.K_FertiliserApplication4, "KFertFo")

        fertDayFiveArray = pcr2numpy(self.FertDay5,-9999)
        uniqueValues = np.unique(fertDayFiveArray)
        fertDayFiveList = list(uniqueValues)

        if JulianNonSpat in fertDayFiveList:
            self.N_FertiliserApplication5 = ifthenelse(self.JulianDay == self.FertDay5, lookupscalar(self.FertiliserLUT, 18, self.LandCover)/1000, 0)    # [Mg/ha]
            self.P_FertiliserApplication5 = ifthenelse(self.JulianDay == self.FertDay5, lookupscalar(self.FertiliserLUT, 19, self.LandCover)*(1-self.P_SorpCoeff)/1000, 0)    # [Mg/ha]
            self.K_FertiliserApplication5 = ifthenelse(self.JulianDay == self.FertDay5, lookupscalar(self.FertiliserLUT, 20, self.LandCover)/1000, 0)    # [Mg/ha]
        else:
            self.N_FertiliserApplication5 = self.AreaScal * 0
            self.P_FertiliserApplication5 = self.AreaScal * 0
            self.K_FertiliserApplication5 = self.AreaScal * 0

        # self.report(self.N_FertiliserApplication5, "NFertFi")
        # self.report(self.P_FertiliserApplication5, "PFertFi")
        # self.report(self.K_FertiliserApplication5, "KFertFi")

        fertDaySixArray = pcr2numpy(self.FertDay6,-9999)
        uniqueValues = np.unique(fertDaySixArray)
        fertDaySixList = list(uniqueValues)

        if JulianNonSpat in fertDaySixList:
            self.N_FertiliserApplication6 = ifthenelse(self.JulianDay == self.FertDay6, lookupscalar(self.FertiliserLUT, 22, self.LandCover)/1000, 0)    # [Mg/ha]
            self.P_FertiliserApplication6 = ifthenelse(self.JulianDay == self.FertDay6, lookupscalar(self.FertiliserLUT, 23, self.LandCover)*(1-self.P_SorpCoeff)/1000, 0)    # [Mg/ha]
            self.K_FertiliserApplication6 = ifthenelse(self.JulianDay == self.FertDay6, lookupscalar(self.FertiliserLUT, 24, self.LandCover)/1000, 0)    # [Mg/ha]
        else:
            self.N_FertiliserApplication6 = self.AreaScal * 0
            self.P_FertiliserApplication6 = self.AreaScal * 0
            self.K_FertiliserApplication6 = self.AreaScal * 0

        # self.report(self.N_FertiliserApplication6, "NFertSi")
        # self.report(self.P_FertiliserApplication6, "PFertSi")
        # self.report(self.K_FertiliserApplication6, "KFertSi")

        self.N_Fert_Cum = self.N_Fert_Cum + self.N_FertiliserApplication1 + self.N_FertiliserApplication2 + self.N_FertiliserApplication3 + self.N_FertiliserApplication4 + self.N_FertiliserApplication5 + self.N_FertiliserApplication6
        self.P_Fert_Cum = self.P_Fert_Cum + self.P_FertiliserApplication1 + self.P_FertiliserApplication2 + self.P_FertiliserApplication3 + self.P_FertiliserApplication4 + self.P_FertiliserApplication5 + self.P_FertiliserApplication6
        self.K_Fert_Cum = self.K_Fert_Cum + self.K_FertiliserApplication1 + self.K_FertiliserApplication2 + self.K_FertiliserApplication3 + self.K_FertiliserApplication4 + self.K_FertiliserApplication5 + self.K_FertiliserApplication6
        # self.report(self.N_Fert_Cum, "NFertC")
        # self.report(self.N_Fert_Cum, "NFertC")
        # self.report(self.N_Fert_Cum, "NFertC")
        # ------ Manure inputs, metabolic and structural----------------------------------------------
        self.ManureApp1_DM = ifthenelse(self.JulianDay == self.ManDay1, lookupscalar(self.ManureLUT, 2, self.LandCover)/1000, 0) # [Mg/ha]
        #self.report(, "")
        self.ManureApp2_DM = ifthenelse(self.JulianDay == self.ManDay2, lookupscalar(self.ManureLUT, 10, self.LandCover)/1000, 0) # [Mg/ha]
        #self.report(, "")
        self.ManureApp3_DM = ifthenelse(self.JulianDay == self.ManDay3, lookupscalar(self.ManureLUT, 18, self.LandCover)/1000, 0) # [Mg/ha]
        #self.report(, "")
        self.ManureApp1_C = self.ManureApp1_DM * lookupscalar(self.ManureLUT, 3, self.LandCover) # Mg/ha
        #self.report(, "")
        self.ManureApp2_C = self.ManureApp2_DM * lookupscalar(self.ManureLUT, 11, self.LandCover) # Mg/ha
        #self.report(, "")
        self.ManureApp3_C = self.ManureApp3_DM * lookupscalar(self.ManureLUT, 19, self.LandCover) # Mg/ha
        #self.report(, "")
        self.ManureApp1_N_Conc = lookupscalar(self.ManureLUT, 4, self.LandCover) # []
        #self.report(, "")
        self.ManureApp2_N_Conc = lookupscalar(self.ManureLUT, 12, self.LandCover) # []
        #self.report(, "")
        self.ManureApp3_N_Conc = lookupscalar(self.ManureLUT, 20, self.LandCover) # []
        #self.report(, "")
        self.ManureApp1_N = self.ManureApp1_DM * self.ManureApp1_N_Conc # [Mg/ha]
        #self.report(self.ManureApp1_N, "ManA1N") stimmt
        self.ManureApp2_N = self.ManureApp2_DM * self.ManureApp2_N_Conc # [Mg/ha]
        #self.report(self.ManureApp2_N, "ManA2N")
        self.ManureApp3_N = self.ManureApp3_DM * self.ManureApp3_N_Conc # [Mg/ha]
        #self.report(self.ManureApp3_N, "ManA3N")
        self.ManureApp1_P = self.ManureApp1_DM * lookupscalar(self.ManureLUT, 5, self.LandCover) # Mg/ha
        #self.report(, "")
        self.ManureApp2_P = self.ManureApp2_DM * lookupscalar(self.ManureLUT, 13, self.LandCover) # Mg/ha
        #self.report(, "")
        self.ManureApp3_P = self.ManureApp3_DM * lookupscalar(self.ManureLUT, 21, self.LandCover) # Mg/ha
        #self.report(, "")
        self.ManureApp1_K = self.ManureApp1_DM * lookupscalar(self.ManureLUT, 6, self.LandCover) # Mg/ha
        #self.report(self.ManureApp1_K, "ManA1K") stimmt
        self.ManureApp2_K = self.ManureApp2_DM * lookupscalar(self.ManureLUT, 14, self.LandCover) # Mg/ha
        #self.report(self.ManureApp2_K, "ManA2K")
        self.ManureApp3_K = self.ManureApp3_DM * lookupscalar(self.ManureLUT, 22, self.LandCover) # Mg/ha
        #self.report(self.ManureApp3_K, "ManA3K")
        self.ManureApp1_Lignin_Conc = lookupscalar(self.ManureLUT, 7, self.LandCover) # []
        #self.report(, "")
        self.ManureApp2_Lignin_Conc = lookupscalar(self.ManureLUT, 15, self.LandCover) # []
        #self.report(, "")
        self.ManureApp3_Lignin_Conc = lookupscalar(self.ManureLUT, 23, self.LandCover) # []
        #self.report(, "")

        #?#kommt nicht mehr vor
        self.ManureApp1_PP = self.ManureApp1_DM * lookupscalar(self.ManureLUT, 8, self.LandCover) # Mg/ha
        #self.report(self.ManureApp1_PP, "ManA1PP") stimmt
        #?#kommt nicht mehr vor
        self.ManureApp2_PP = self.ManureApp2_DM * lookupscalar(self.ManureLUT, 16, self.LandCover) # Mg/ha
        #self.report(self.ManureApp2_PP, "ManA2PP")
        #?#kommt nicht mehr vor
        self.ManureApp3_PP = self.ManureApp3_DM * lookupscalar(self.ManureLUT, 24, self.LandCover) # Mg/ha
        #self.report(self.ManureApp3_PP, "ManA3PP") stimmt

        self.ManureApp1_MetabShare = ifthenelse(self.ManureApp1_N_Conc == 0, 0, max(0, min(1, 0.85 - 0.018 * self.ManureApp1_Lignin_Conc/self.ManureApp1_N_Conc))) # []
        #self.report(self.ManureApp1_MetabShare, "ManA1MS")
        self.ManureApp1_Metab_C =  self.ManureApp1_MetabShare * self.ManureApp1_C
        self.ManureApp1_Struc_C = self.ManureApp1_C - self.ManureApp1_Metab_C # [Mg/ha]
        self.ManureApp1_Struc_N = self.ManureApp1_Struc_C/self.CN_Struc # [Mg/ha]
        self.ManureApp1_Metab_N = max(0.0001, self.ManureApp1_N - self.ManureApp1_Struc_N) # [Mg/ha]
        self.ManureApp1_Struc_P = self.ManureApp1_Struc_C/self.CP_Struc # [Mg/ha]
        #self.report(self.ManureApp1_Struc_P, "MA1StrP")
        self.ManureApp1_Metab_P = self.ManureApp1_P - self.ManureApp1_Struc_P # [Mg/ha]
        #self.report(self.ManureApp1_Metab_P, "MA1MetP") stimmt

        self.ManureApp2_MetabShare = ifthenelse(self.ManureApp2_N_Conc == 0, 0, max(0, min(1, 0.85 - 0.018 * self.ManureApp2_Lignin_Conc/self.ManureApp2_N_Conc))) # []
        # self.report(self.ManureApp2_MetabShare, "man2ms")
        self.ManureApp2_Metab_C = self.ManureApp2_MetabShare * self.ManureApp2_C
        self.ManureApp2_Struc_C = self.ManureApp2_C - self.ManureApp2_Metab_C # [Mg/ha]
        self.ManureApp2_Struc_N = self.ManureApp2_Struc_C/self.CN_Struc # [Mg/ha]
        self.ManureApp2_Metab_N = max(0.0001, self.ManureApp2_N - self.ManureApp2_Struc_N) # [Mg/ha]
        self.ManureApp2_Struc_P = self.ManureApp2_Struc_C/self.CP_Struc # [Mg/ha]
        self.ManureApp2_Metab_P = self.ManureApp2_P - self.ManureApp2_Struc_P # [Mg/ha]
        #self.report(self.ManureApp2_Metab_P, "MA2MetP")

        self.ManureApp3_MetabShare = ifthenelse(self.ManureApp3_N_Conc == 0, 0, max(0, min(1, 0.85 - 0.018 * self.ManureApp3_Lignin_Conc/self.ManureApp3_N_Conc))) # []
        self.ManureApp3_Metab_C =  self.ManureApp3_MetabShare * self.ManureApp3_C
        self.ManureApp3_Struc_C = self.ManureApp3_C - self.ManureApp3_Metab_C # [Mg/ha]
        self.ManureApp3_Struc_N = self.ManureApp3_Struc_C/self.CN_Struc # [Mg/ha]
        self.ManureApp3_Metab_N = max(0.0001, self.ManureApp3_N - self.ManureApp3_Struc_N) # [Mg/ha]
        self.ManureApp3_Struc_P = self.ManureApp3_Struc_C/self.CP_Struc # [Mg/ha]
        self.ManureApp3_Metab_P = self.ManureApp3_P - self.ManureApp3_Struc_P # [Mg/ha]
        #self.report(self.ManureApp3_Metab_P, "MA3MetP") stimmt

        # ------ Plant parameters  --------------------------------------------------------
        self.PlantParameters  =  ifthenelse(self.JulianDay == 1, self.LandCover, ifthenelse(self.JulianDay == self.PlantingDay2, self.SecondCrop, self.PlantParameters))
        # self.report(self.PlantParameters, "PlantP") #
        self.PlantDayDetector = ifthenelse(pcror(self.JulianDay == self.PlantingDay1, self.JulianDay == self.PlantingDay2), scalar(1), 0)
        if mapmaximum(self.PlantDayDetector) > 0:
            self.Terrestrial = ifthenelse(pcror(self.JulianDay == self.PlantingDay1, self.JulianDay == self.PlantingDay2), lookupscalar(self.ManagementLUT, 11, self.PlantParameters), self.Terrestrial)  # []
            self.SlashingDay = ifthenelse(pcror(self.JulianDay == self.PlantingDay1, self.JulianDay == self.PlantingDay2), lookupscalar(self.ManagementLUT, 15, self.PlantParameters), self.SlashingDay)          # [] Julian
            self.Annual = ifthenelse(pcror(self.JulianDay == self.PlantingDay1, self.JulianDay == self.PlantingDay2), lookupscalar(self.ManagementLUT, 1, self.PlantParameters), self.Annual)            # []
            self.CovEffLitter = ifthenelse(pcror(self.JulianDay == self.PlantingDay1, self.JulianDay == self.PlantingDay2), lookupscalar(self.PlantImpactLUT, 1, self.PlantParameters), self.CovEffLitter) # self.Cover efficiency of litter layer
            self.BDBDRefVeg = ifthenelse(pcror(self.JulianDay == self.PlantingDay1, self.JulianDay == self.PlantingDay2), lookupscalar(self.PlantImpactLUT, 2, self.PlantParameters), self.BDBDRefVeg) # []
            self.MaxRootDept = ifthenelse(pcror(self.JulianDay == self.PlantingDay1, self.JulianDay == self.PlantingDay2), lookupscalar(self.LandcoverLUT, 2, self.PlantParameters), self.MaxRootDept)
            # self.report(self.MaxRootDept, "rootd")
            self.fineRWD = ifthenelse(pcror(self.JulianDay == self.PlantingDay1, self.JulianDay == self.PlantingDay2), lookupscalar(self.LandcoverLUT, 3, self.PlantParameters), self.fineRWD)
            # self.report(self.fineRWD, "finerwd")
            self.RootShape = ifthenelse(pcror(self.JulianDay == self.PlantingDay1, self.JulianDay == self.PlantingDay2), lookupscalar(self.LandcoverLUT, 4, self.PlantParameters), self.RootShape)
            # self.report(self.RootShape, "rootshap")
            self.NFixRatio = ifthenelse(pcror(self.JulianDay == self.PlantingDay1, self.JulianDay == self.PlantingDay2), lookupscalar(self.LandcoverLUT, 5, self.PlantParameters), self.NFixRatio)
            # self.report(self.NFixRatio, "nfixrat")  # Aussetzer bei 200, dann wieder OK ab 201
            self.kC = ifthenelse(pcror(self.JulianDay == self.PlantingDay1, self.JulianDay == self.PlantingDay2), lookupscalar(self.LandcoverLUT, 6, self.PlantParameters), self.kC)
            # self.report(self.kC, "kc")
            self.CropDrought = ifthenelse(pcror(self.JulianDay == self.PlantingDay1, self.JulianDay == self.PlantingDay2), lookupscalar(self.LandcoverLUT, 7, self.PlantParameters), self.CropDrought)
            # self.report(self.CropDrought, "cropdrou")
            self.WUE = ifthenelse(pcror(self.JulianDay == self.PlantingDay1, self.JulianDay == self.PlantingDay2), lookupscalar(self.LandcoverLUT, 8, self.PlantParameters), self.WUE)
            # self.report(self.WUE, "wue")
            self.TDbase = ifthenelse(pcror(self.JulianDay == self.PlantingDay1, self.JulianDay == self.PlantingDay2), lookupscalar(self.LandcoverLUT, 9, self.PlantParameters), self.TDbase)
            # self.report(self.TDbase, "tdbase")
            self.Toptlow = ifthenelse(pcror(self.JulianDay == self.PlantingDay1, self.JulianDay == self.PlantingDay2), lookupscalar(self.LandcoverLUT, 10, self.PlantParameters), self.Toptlow) # optimal lower Temperature for self.AMD
            # self.report(self.Toptlow, "toptlow")
            self.TDmax1 = ifthenelse(pcror(self.JulianDay == self.PlantingDay1, self.JulianDay == self.PlantingDay2), lookupscalar(self.LandcoverLUT, 11, self.PlantParameters), self.TDmax1)
            # self.report(self.TDmax1, "tdmax1")
            self.TDmax2 = ifthenelse(pcror(self.JulianDay == self.PlantingDay1, self.JulianDay == self.PlantingDay2), lookupscalar(self.LandcoverLUT, 12, self.PlantParameters), self.TDmax2)
            # self.report(self.TDmax2, "tdmax2")
            self.DD2Flower = ifthenelse(pcror(self.JulianDay == self.PlantingDay1, self.JulianDay == self.PlantingDay2), lookupscalar(self.LandcoverLUT, 13, self.PlantParameters), self.DD2Flower)
            # self.report(self.DD2Flower, "dd2flow")
            self.DD2Harvest = ifthenelse(pcror(self.JulianDay == self.PlantingDay1, self.JulianDay == self.PlantingDay2), lookupscalar(self.LandcoverLUT, 14, self.PlantParameters), self.DD2Harvest)
            # self.report(self.DD2Harvest, "dd2harv")
            self.Day1stFlower = ifthenelse(pcror(self.JulianDay == self.PlantingDay1, self.JulianDay == self.PlantingDay2), lookupscalar(self.LandcoverLUT, 15, self.PlantParameters), self.Day1stFlower)
            # self.report(self.Day1stFlower, "day1flow")
            self.StartFlowPer = ifthenelse(pcror(self.JulianDay == self.PlantingDay1, self.JulianDay == self.PlantingDay2), lookupscalar(self.LandcoverLUT, 16, self.PlantParameters), self.StartFlowPer)
            # self.report(self.StartFlowPer, "starflow")
            self.EndFlowPer = ifthenelse(pcror(self.JulianDay == self.PlantingDay1, self.JulianDay == self.PlantingDay2), lookupscalar(self.LandcoverLUT, 17, self.PlantParameters), self.EndFlowPer)
            # self.report(self.EndFlowPer, "endflow")
            self.AlbedoPlant = ifthenelse(pcror(self.JulianDay == self.PlantingDay1, self.JulianDay == self.PlantingDay2), lookupscalar(self.LandcoverLUT, 18, self.PlantParameters), self.AlbedoPlant)    # [] Reflection of difthenelsefuse light
            # self.report(self.AlbedoPlant, "albedo")
            self.MaintRespCoeffStem = ifthenelse(pcror(self.JulianDay == self.PlantingDay1, self.JulianDay == self.PlantingDay2), lookupscalar(self.LandcoverLUT, 19, self.PlantParameters), self.MaintRespCoeffStem)  # Maintenance respiration [].
            # self.report(self.MaintRespCoeffStem, "maintst")
            self.MaintRespLeaves = ifthenelse(pcror(self.JulianDay == self.PlantingDay1, self.JulianDay == self.PlantingDay2), lookupscalar(self.LandcoverLUT, 20, self.PlantParameters), self.MaintRespLeaves)  # Maintenance respiration [].
            # self.report(self.MaintRespLeaves, "maintlv")
            self.PlantDensity = max(1, ifthenelse(pcror(self.JulianDay == self.PlantingDay1, self.JulianDay == self.PlantingDay2),
            ifthenelse(self.Plantation_Switch == 1, lookupscalar(self.PlantationLUT, 2, self.PlantParameters), lookupscalar(self.LandcoverLUT, 21, self.PlantParameters)), self.PlantDensity))   # [ha^ - 1]
            # self.report(self.PlantDensity, "pldens")
            self.LeafTurnoverTime = ifthenelse(pcror(self.JulianDay == self.PlantingDay1, self.JulianDay == self.PlantingDay2), lookupscalar(self.LandcoverLUT, 22, self.PlantParameters), self.LeafTurnoverTime) # [d]
            # self.report(self.LeafTurnoverTime, "leafturn")
            self.FineRootTurnoverTime = ifthenelse(pcror(self.JulianDay == self.PlantingDay1, self.JulianDay == self.PlantingDay2), lookupscalar(self.LandcoverLUT, 23, self.PlantParameters), self.FineRootTurnoverTime) # [d]
            # self.report(self.FineRootTurnoverTime, "fineturn")
            self.RootcoarseProp = ifthenelse(pcror(self.JulianDay == self.PlantingDay1, self.JulianDay == self.PlantingDay2), lookupscalar(self.LandcoverLUT, 24, self.PlantParameters), self.RootcoarseProp)       # [] proportion of self.dWrt that becomes structural (coarse)
            # self.report(self.RootcoarseProp, "coarturn")

            self.FodderIndex_lv = ifthenelse(pcror(self.JulianDay == self.PlantingDay1, self.JulianDay == self.PlantingDay2), lookupscalar(self.HarvResiduesLUT, 1, self.PlantParameters), self.FodderIndex_lv)  # [] share of 1, part of leaves used as fodder
            # self.report(self.FodderIndex_lv, "foddindl")
            self.FodderIndex_st = ifthenelse(pcror(self.JulianDay == self.PlantingDay1, self.JulianDay == self.PlantingDay2), lookupscalar(self.HarvResiduesLUT, 2, self.PlantParameters), self.FodderIndex_st)  # [] share of 1, part of stems used as fodder
            # self.report(self.FodderIndex_st, "foddinds")
            # self.LAIini = ifthenelse(pcror(self.JulianDay == self.PlantingDay1, self.JulianDay == self.PlantingDay2), lookupscalar(self.LandcoverLUT, 26, self.PlantParameters), self.LAIini)
            # self.report(self.LAIini, "LAIini")  # non-spatial 0.001
            self.CrownRadiusMax = ifthenelse(pcror(self.JulianDay == self.PlantingDay1, self.JulianDay == self.PlantingDay2), ifthenelse(self.Plantation_Switch == 1, lookupscalar(self.CanopyStructureLUT, 1, self.PlantParameters), 0.000001), self.CrownRadiusMax)     # [m] maximum radius in open space
            self.CrownRadiusini = ifthenelse(pcror(self.JulianDay == self.PlantingDay1, self.JulianDay == self.PlantingDay2), ifthenelse(self.PresVeg == 1, lookupscalar(self.SuccessionLUT, 5, self.PlantParameters), ifthenelse(self.Plantation_Switch == 1, lookupscalar(self.CanopyStructureLUT, 2, self.PlantParameters), 0.001)), self.CrownRadiusini)  # [m] initial crown radius equal lenght of leave and petiole of seedling
            self.LAIcritBranching = ifthenelse(pcror(self.JulianDay == self.PlantingDay1, self.JulianDay == self.PlantingDay2), ifthenelse(self.Plantation_Switch == 1, max(1, lookupscalar(self.CanopyStructureLUT, 3, self.PlantParameters)), 0.000001), self.LAIcritBranching) # [] LAI at which branching (crown radius expansion) starts
            self.CrownShape = ifthenelse(pcror(self.JulianDay == self.PlantingDay1, self.JulianDay == self.PlantingDay2), ifthenelse(self.Plantation_Switch == 1, lookupscalar(self.CanopyStructureLUT, 4, self.PlantParameters), 0.000001), self.CrownShape)  # Green canopy CrownRadius/Height ratio
            self.TrunkShape = ifthenelse(pcror(self.JulianDay == self.PlantingDay1, self.JulianDay == self.PlantingDay2), ifthenelse(self.Plantation_Switch == 1, lookupscalar(self.CanopyStructureLUT, 5, self.PlantParameters), 0.000001), self.TrunkShape)
            self.WoodDensity = ifthenelse(pcror(self.JulianDay == self.PlantingDay1, self.JulianDay == self.PlantingDay2), ifthenelse(self.Plantation_Switch == 1, lookupscalar(self.CanopyStructureLUT, 6, self.PlantParameters), 0.000001), self.WoodDensity)    # added 121214 CM
            self.RowDistance = ifthenelse(pcror(self.JulianDay == self.PlantingDay1, self.JulianDay == self.PlantingDay2), ifthenelse(self.Plantation_Switch == 1, lookupscalar(self.PlantationLUT, 1, self.PlantParameters), 0.000001), self.RowDistance)        # [m] distance between rows
            self.aStemAllometry = ifthenelse(pcror(self.JulianDay == self.PlantingDay1, self.JulianDay == self.PlantingDay2), lookupscalar(self.CanopyStructureLUT, 7, self.PlantParameters), self.aStemAllometry)           # a+b constants allometric equation Wstem = a*DBH*exp(b)
            self.bStemAllometry = ifthenelse(pcror(self.JulianDay == self.PlantingDay1, self.JulianDay == self.PlantingDay2), lookupscalar(self.CanopyStructureLUT, 8, self.PlantParameters), self.bStemAllometry)           # a+b constants allometric equation Wstem = a*DBH*exp(b)
            self.DBHstartTapping = ifthenelse(pcror(self.JulianDay == self.PlantingDay1, self.JulianDay == self.PlantingDay2), lookupscalar(self.RubberLUT, 6, self.PlantParameters), self.DBHstartTapping)         # should be added to rubber tab

            # ------ Succession tab  -----------------------------------------------
            # self.W = ifthenelse(pcror(self.JulianDay == self.PlantingDay1, self.JulianDay == self.PlantingDay2), ifthenelse(self.Annual != 0, 0, 0.0003 * self.PlantDensity), self.W)  # [Mg/ha]
            # self.Wrt = ifthenelse(pcror(self.JulianDay == self.PlantingDay1, self.JulianDay == self.PlantingDay2), ifthenelse(self.Annual != 0, 0, self.W * 0.4), self.Wrt) # [Mg/ha]
            # self.Wlv = ifthenelse(pcror(self.JulianDay == self.PlantingDay1, self.JulianDay == self.PlantingDay2), ifthenelse(self.Annual != 0, 0, (self.W - self.Wrt) * 0.7), self.Wlv) # [Mg/ha]
            # self.LAIini = ifthenelse(pcror(self.JulianDay == self.PlantingDay1, self.JulianDay == self.PlantingDay2), lookupscalar(self.SuccessionLUT, 5, self.PlantParameters), self.LAIini)
            # self.LAItot = ifthenelse(pcror(self.JulianDay == self.PlantingDay1, self.JulianDay == self.PlantingDay2), ifthenelse(self.Annual != 0, self.LAIini, self.PlantDensity/10000), self.LAItot) # [m^2/m^2]
            #GC
            # self.LAItot = ifthenelse(pcror(self.JulianDay == self.PlantingDay1, self.JulianDay == self.PlantingDay2), self.LAIini, self.LAItot) # [m^2/m^2]
            # self.report(self.LAItot, "LAItot")
            # ------ Rubber tab  -----------------------------------------------
            self.Rubber_Switch = ifthenelse(self.JulianDay == 1, lookupscalar(self.ManagementLUT, 8, self.LandCover), self.Rubber_Switch)
            self.Tapping_frequency = ifthenelse(self.JulianDay == 1, lookupscalar(self.RubberLUT, 1, self.LandCover), self.Tapping_frequency)
            self.Tapping_season_start = ifthenelse(self.JulianDay == 1, lookupscalar(self.RubberLUT, 2, self.LandCover), self.Tapping_season_start)
            self.Tapping_season_end = ifthenelse(self.JulianDay == 1, lookupscalar(self.RubberLUT, 3, self.LandCover), self.Tapping_season_end)
            self.Potential_Latex_flow = ifthenelse(pcror(self.JulianDay == self.PlantingDay1, self.JulianDay == self.PlantingDay2), lookupscalar(self.RubberLUT, 4, self.PlantParameters), self.Potential_Latex_flow)
            self.StemFractionFactor = ifthenelse(pcror(self.JulianDay == self.PlantingDay1, self.JulianDay == self.PlantingDay2), lookupscalar(self.RubberLUT, 5, self.PlantParameters), self.StemFractionFactor)
            #self.report(self.StemFractionFactor, "StemFrF")

            # ------- Weed tab ------------------------ #GC
            self.LAIRGRmax = ifthenelse(pcror(self.JulianDay == self.PlantingDay1, self.JulianDay == self.PlantingDay2), lookupscalar(self.WeedLUT, 1, self.PlantParameters), self.LAIRGRmax)  # [ha ha-1 d-1] Maximum relative increase in weed LAI [ha ha-1 d-1] WOFOST RGRLAI = 0.0294 for maize
            self.Weeding1st = ifthenelse(pcror(self.JulianDay == self.PlantingDay1, self.JulianDay == self.PlantingDay2), lookupscalar(self.WeedLUT, 2, self.PlantParameters), self.Weeding1st) # [days after planting] First weeding after planting annual crop
            self.Weeding2nd = ifthenelse(pcror(self.JulianDay == self.PlantingDay1, self.JulianDay == self.PlantingDay2), lookupscalar(self.WeedLUT, 3, self.PlantParameters), self.Weeding2nd) # [days after planting] Second weeding after planting annual crop
            self.Weedingyearly1 = ifthenelse(pcror(self.JulianDay == self.PlantingDay1, self.JulianDay == self.PlantingDay2), lookupscalar(self.WeedLUT, 4, self.PlantParameters), self.Weedingyearly1) # [Julian Day] First yearly weeding in perennials
            self.Weedingyearly2 = ifthenelse(pcror(self.JulianDay == self.PlantingDay1, self.JulianDay == self.PlantingDay2), lookupscalar(self.WeedLUT, 5, self.PlantParameters), self.Weedingyearly2) # [Julian Day] Second yearly weeding in perennials


            # ------ Development dependent  -----------------------------------------------
            self.PRT_D1 = ifthenelse(pcror(self.JulianDay == self.PlantingDay1, self.JulianDay == self.PlantingDay2), lookupscalar(self.AssimilatesLUT, 1, self.PlantParameters), self.PRT_D1)    # [] root allocation, cardinal point 1, development
            self.PRT_P1 = ifthenelse(pcror(self.JulianDay == self.PlantingDay1, self.JulianDay == self.PlantingDay2), lookupscalar(self.AssimilatesLUT, 2, self.PlantParameters), self.PRT_P1)    # [] root allocation, cardinal point 2, development
            self.PRT_D2 = ifthenelse(pcror(self.JulianDay == self.PlantingDay1, self.JulianDay == self.PlantingDay2), lookupscalar(self.AssimilatesLUT, 3, self.PlantParameters), self.PRT_D2)    # [] root allocation, cardinal point 1, allocation
            self.PRT_P2 = ifthenelse(pcror(self.JulianDay == self.PlantingDay1, self.JulianDay == self.PlantingDay2), lookupscalar(self.AssimilatesLUT, 4, self.PlantParameters), self.PRT_P2)    # [] root allocation, cardinal point 2, allocation
            self.PLV_D1 = ifthenelse(pcror(self.JulianDay == self.PlantingDay1, self.JulianDay == self.PlantingDay2), lookupscalar(self.AssimilatesLUT, 5, self.PlantParameters), self.PLV_D1)    # [] leaf allocation, cardinal point 1, development
            self.PLV_P1 = ifthenelse(pcror(self.JulianDay == self.PlantingDay1, self.JulianDay == self.PlantingDay2), lookupscalar(self.AssimilatesLUT, 6, self.PlantParameters), self.PLV_P1)   # [] leaf allocation, cardinal point 2, development
            self.PLV_D2 = ifthenelse(pcror(self.JulianDay == self.PlantingDay1, self.JulianDay == self.PlantingDay2), lookupscalar(self.AssimilatesLUT, 7, self.PlantParameters), self.PLV_D2)   # [] leaf allocation, cardinal point 1, allocation
            self.PLV_P2 = ifthenelse(pcror(self.JulianDay == self.PlantingDay1, self.JulianDay == self.PlantingDay2), lookupscalar(self.AssimilatesLUT, 8, self.PlantParameters), self.PLV_P2)   # [] leaf allocation, cardinal point 2, allocation
            self.PSO_D1 = ifthenelse(pcror(self.JulianDay == self.PlantingDay1, self.JulianDay == self.PlantingDay2), lookupscalar(self.AssimilatesLUT, 9, self.PlantParameters), self.PSO_D1)   # [] storage organ allocation, cardinal point 1, development
            self.PSO_P1 = ifthenelse(pcror(self.JulianDay == self.PlantingDay1, self.JulianDay == self.PlantingDay2), lookupscalar(self.AssimilatesLUT, 10, self.PlantParameters), self.PSO_P1)   # [] storage organ allocation, cardinal point 2, development
            self.PSO_D2 = ifthenelse(pcror(self.JulianDay == self.PlantingDay1, self.JulianDay == self.PlantingDay2), lookupscalar(self.AssimilatesLUT, 11, self.PlantParameters), self.PSO_D2)   # [] storage organ allocation, cardinal point 1, allocation
            self.PSO_P2 = ifthenelse(pcror(self.JulianDay == self.PlantingDay1, self.JulianDay == self.PlantingDay2), lookupscalar(self.AssimilatesLUT, 12, self.PlantParameters), self.PSO_P2)   # [] storage organ allocation, cardinal point 2, allocation
            self.AMD_D1 = ifthenelse(pcror(self.JulianDay == self.PlantingDay1, self.JulianDay == self.PlantingDay2), lookupscalar(self.AssimilatesLUT, 13, self.PlantParameters), self.AMD_D1)    # [kgCO2 ha - 1 h - 1] max assimilation, cardinal point 1, development
            self.AMD_P1 = ifthenelse(pcror(self.JulianDay == self.PlantingDay1, self.JulianDay == self.PlantingDay2), lookupscalar(self.AssimilatesLUT, 14, self.PlantParameters), self.AMD_P1)    # [kgCO2 ha - 1 h - 1] max assimilation, cardinal point 2, development
            self.AMD_D2 = ifthenelse(pcror(self.JulianDay == self.PlantingDay1, self.JulianDay == self.PlantingDay2), lookupscalar(self.AssimilatesLUT, 15, self.PlantParameters), self.AMD_D2)    # [kgCO2 ha - 1 h - 1] max assimilation, cardinal point 1, rate
            self.AMD_P2 = ifthenelse(pcror(self.JulianDay == self.PlantingDay1, self.JulianDay == self.PlantingDay2), lookupscalar(self.AssimilatesLUT, 16, self.PlantParameters), self.AMD_P2)    # [kgCO2 ha - 1 h - 1] max assimilation, cardinal point 1, rate
            self.SLA_D1 = ifthenelse(pcror(self.JulianDay == self.PlantingDay1, self.JulianDay == self.PlantingDay2), lookupscalar(self.AssimilatesLUT, 17, self.PlantParameters), self.SLA_D1)   # [m^2/kg] specific leaf area, cardinal point 1, development
            self.SLA_P1 = ifthenelse(pcror(self.JulianDay == self.PlantingDay1, self.JulianDay == self.PlantingDay2), lookupscalar(self.AssimilatesLUT, 18, self.PlantParameters), self.SLA_P1)   # [m^2/kg] specific leaf area, cardinal point 2, development
            self.SLA_D2 = ifthenelse(pcror(self.JulianDay == self.PlantingDay1, self.JulianDay == self.PlantingDay2), lookupscalar(self.AssimilatesLUT, 19, self.PlantParameters), self.SLA_D2)   # [m^2/kg] specific leaf area, cardinal point 1, self.SLA
            self.SLA_P2 = ifthenelse(pcror(self.JulianDay == self.PlantingDay1, self.JulianDay == self.PlantingDay2), lookupscalar(self.AssimilatesLUT, 20, self.PlantParameters), self.SLA_P2)   # [m^2/kg] specific leaf area, cardinal point 2, self.SLA
            #self.report(self.SLA_P2, "SLAP2") stimmt

            # ------ NPK target concentrations in tissues as depending on plant development stages  --------------------
            self.NTar_lvD1 = ifthenelse(pcror(self.JulianDay == self.PlantingDay1, self.JulianDay == self.PlantingDay2), lookupscalar(self.NPKPlantLUT, 1, self.PlantParameters), self.NTar_lvD1)           # all in [g/g]
            self.NTar_lvP1 = ifthenelse(pcror(self.JulianDay == self.PlantingDay1, self.JulianDay == self.PlantingDay2), lookupscalar(self.NPKPlantLUT, 2, self.PlantParameters), self.NTar_lvP1)
            self.NTar_lvD2 = ifthenelse(pcror(self.JulianDay == self.PlantingDay1, self.JulianDay == self.PlantingDay2), lookupscalar(self.NPKPlantLUT, 3, self.PlantParameters), self.NTar_lvD2)
            self.NTar_lvP2 = ifthenelse(pcror(self.JulianDay == self.PlantingDay1, self.JulianDay == self.PlantingDay2), lookupscalar(self.NPKPlantLUT, 4, self.PlantParameters), self.NTar_lvP2)

            self.NTar_rtD1 = ifthenelse(pcror(self.JulianDay == self.PlantingDay1, self.JulianDay == self.PlantingDay2), lookupscalar(self.NPKPlantLUT, 5, self.PlantParameters), self.NTar_rtD1)
            self.NTar_rtP1 = ifthenelse(pcror(self.JulianDay == self.PlantingDay1, self.JulianDay == self.PlantingDay2), lookupscalar(self.NPKPlantLUT, 6, self.PlantParameters), self.NTar_rtP1)
            self.NTar_rtD2 = ifthenelse(pcror(self.JulianDay == self.PlantingDay1, self.JulianDay == self.PlantingDay2), lookupscalar(self.NPKPlantLUT, 7, self.PlantParameters), self.NTar_rtD2)
            self.NTar_rtP2 = ifthenelse(pcror(self.JulianDay == self.PlantingDay1, self.JulianDay == self.PlantingDay2), lookupscalar(self.NPKPlantLUT, 8, self.PlantParameters), self.NTar_rtP2)

            self.NTar_stD1 = ifthenelse(pcror(self.JulianDay == self.PlantingDay1, self.JulianDay == self.PlantingDay2), lookupscalar(self.NPKPlantLUT, 9, self.PlantParameters), self.NTar_stD1)
            self.NTar_stP1 = ifthenelse(pcror(self.JulianDay == self.PlantingDay1, self.JulianDay == self.PlantingDay2), lookupscalar(self.NPKPlantLUT, 10, self.PlantParameters), self.NTar_stP1)
            self.NTar_stD2 = ifthenelse(pcror(self.JulianDay == self.PlantingDay1, self.JulianDay == self.PlantingDay2), lookupscalar(self.NPKPlantLUT, 11, self.PlantParameters), self.NTar_stD2)
            self.NTar_stP2 = ifthenelse(pcror(self.JulianDay == self.PlantingDay1, self.JulianDay == self.PlantingDay2), lookupscalar(self.NPKPlantLUT, 12, self.PlantParameters), self.NTar_stP2)

            self.NTar_soD1 = ifthenelse(pcror(self.JulianDay == self.PlantingDay1, self.JulianDay == self.PlantingDay2), lookupscalar(self.NPKPlantLUT, 13, self.PlantParameters), self.NTar_soD1)
            self.NTar_soP1 = ifthenelse(pcror(self.JulianDay == self.PlantingDay1, self.JulianDay == self.PlantingDay2), lookupscalar(self.NPKPlantLUT, 14, self.PlantParameters), self.NTar_soP1)
            self.NTar_soD2 = ifthenelse(pcror(self.JulianDay == self.PlantingDay1, self.JulianDay == self.PlantingDay2), lookupscalar(self.NPKPlantLUT, 15, self.PlantParameters), self.NTar_soD2)
            self.NTar_soP2 = ifthenelse(pcror(self.JulianDay == self.PlantingDay1, self.JulianDay == self.PlantingDay2), lookupscalar(self.NPKPlantLUT, 16, self.PlantParameters), self.NTar_soP2)

            self.PTar_lvD1 = ifthenelse(pcror(self.JulianDay == self.PlantingDay1, self.JulianDay == self.PlantingDay2), lookupscalar(self.NPKPlantLUT, 17, self.PlantParameters), self.PTar_lvD1)
            self.PTar_lvP1 = ifthenelse(pcror(self.JulianDay == self.PlantingDay1, self.JulianDay == self.PlantingDay2), lookupscalar(self.NPKPlantLUT, 18, self.PlantParameters), self.PTar_lvP1)
            self.PTar_lvD2 = ifthenelse(pcror(self.JulianDay == self.PlantingDay1, self.JulianDay == self.PlantingDay2), lookupscalar(self.NPKPlantLUT, 19, self.PlantParameters), self.PTar_lvD2)
            self.PTar_lvP2 = ifthenelse(pcror(self.JulianDay == self.PlantingDay1, self.JulianDay == self.PlantingDay2), lookupscalar(self.NPKPlantLUT, 20, self.PlantParameters), self.PTar_lvP2)

            self.PTar_rtD1 = ifthenelse(pcror(self.JulianDay == self.PlantingDay1, self.JulianDay == self.PlantingDay2), lookupscalar(self.NPKPlantLUT, 21, self.PlantParameters), self.PTar_rtD1)
            self.PTar_rtP1 = ifthenelse(pcror(self.JulianDay == self.PlantingDay1, self.JulianDay == self.PlantingDay2), lookupscalar(self.NPKPlantLUT, 22, self.PlantParameters), self.PTar_rtP1)
            self.PTar_rtD2 = ifthenelse(pcror(self.JulianDay == self.PlantingDay1, self.JulianDay == self.PlantingDay2), lookupscalar(self.NPKPlantLUT, 23, self.PlantParameters), self.PTar_rtD2)
            self.PTar_rtP2 = ifthenelse(pcror(self.JulianDay == self.PlantingDay1, self.JulianDay == self.PlantingDay2), lookupscalar(self.NPKPlantLUT, 24, self.PlantParameters), self.PTar_rtP2)

            self.PTar_stD1 = ifthenelse(pcror(self.JulianDay == self.PlantingDay1, self.JulianDay == self.PlantingDay2), lookupscalar(self.NPKPlantLUT, 25, self.PlantParameters), self.PTar_stD1)
            self.PTar_stP1 = ifthenelse(pcror(self.JulianDay == self.PlantingDay1, self.JulianDay == self.PlantingDay2), lookupscalar(self.NPKPlantLUT, 26, self.PlantParameters), self.PTar_stP1)
            self.PTar_stD2 = ifthenelse(pcror(self.JulianDay == self.PlantingDay1, self.JulianDay == self.PlantingDay2), lookupscalar(self.NPKPlantLUT, 27, self.PlantParameters), self.PTar_stD2)
            self.PTar_stP2 = ifthenelse(pcror(self.JulianDay == self.PlantingDay1, self.JulianDay == self.PlantingDay2), lookupscalar(self.NPKPlantLUT, 28, self.PlantParameters), self.PTar_stP2)

            self.PTar_soD1 = ifthenelse(pcror(self.JulianDay == self.PlantingDay1, self.JulianDay == self.PlantingDay2), lookupscalar(self.NPKPlantLUT, 29, self.PlantParameters), self.PTar_soD1)
            self.PTar_soP1 = ifthenelse(pcror(self.JulianDay == self.PlantingDay1, self.JulianDay == self.PlantingDay2), lookupscalar(self.NPKPlantLUT, 30, self.PlantParameters), self.PTar_soP1)
            self.PTar_soD2 = ifthenelse(pcror(self.JulianDay == self.PlantingDay1, self.JulianDay == self.PlantingDay2), lookupscalar(self.NPKPlantLUT, 31, self.PlantParameters), self.PTar_soD2)
            self.PTar_soP2 = ifthenelse(pcror(self.JulianDay == self.PlantingDay1, self.JulianDay == self.PlantingDay2), lookupscalar(self.NPKPlantLUT, 32, self.PlantParameters), self.PTar_soP2)

            self.KTar_lvD1 = ifthenelse(pcror(self.JulianDay == self.PlantingDay1, self.JulianDay == self.PlantingDay2), lookupscalar(self.NPKPlantLUT, 33, self.PlantParameters), self.KTar_lvD1)
            self.KTar_lvP1 = ifthenelse(pcror(self.JulianDay == self.PlantingDay1, self.JulianDay == self.PlantingDay2), lookupscalar(self.NPKPlantLUT, 34, self.PlantParameters), self.KTar_lvP1)
            self.KTar_lvD2 = ifthenelse(pcror(self.JulianDay == self.PlantingDay1, self.JulianDay == self.PlantingDay2), lookupscalar(self.NPKPlantLUT, 35, self.PlantParameters), self.KTar_lvD2)
            self.KTar_lvP2 = ifthenelse(pcror(self.JulianDay == self.PlantingDay1, self.JulianDay == self.PlantingDay2), lookupscalar(self.NPKPlantLUT, 36, self.PlantParameters), self.KTar_lvP2)

            self.KTar_rtD1 = ifthenelse(pcror(self.JulianDay == self.PlantingDay1, self.JulianDay == self.PlantingDay2), lookupscalar(self.NPKPlantLUT, 37, self.PlantParameters), self.KTar_rtD1)
            self.KTar_rtP1 = ifthenelse(pcror(self.JulianDay == self.PlantingDay1, self.JulianDay == self.PlantingDay2), lookupscalar(self.NPKPlantLUT, 38, self.PlantParameters), self.KTar_rtP1)
            self.KTar_rtD2 = ifthenelse(pcror(self.JulianDay == self.PlantingDay1, self.JulianDay == self.PlantingDay2), lookupscalar(self.NPKPlantLUT, 39, self.PlantParameters), self.KTar_rtD2)
            self.KTar_rtP2 = ifthenelse(pcror(self.JulianDay == self.PlantingDay1, self.JulianDay == self.PlantingDay2), lookupscalar(self.NPKPlantLUT, 40, self.PlantParameters), self.KTar_rtP2)

            self.KTar_stD1 = ifthenelse(pcror(self.JulianDay == self.PlantingDay1, self.JulianDay == self.PlantingDay2), lookupscalar(self.NPKPlantLUT, 41, self.PlantParameters), self.KTar_stD1)
            self.KTar_stP1 = ifthenelse(pcror(self.JulianDay == self.PlantingDay1, self.JulianDay == self.PlantingDay2), lookupscalar(self.NPKPlantLUT, 42, self.PlantParameters), self.KTar_stP1)
            self.KTar_stD2 = ifthenelse(pcror(self.JulianDay == self.PlantingDay1, self.JulianDay == self.PlantingDay2), lookupscalar(self.NPKPlantLUT, 43, self.PlantParameters), self.KTar_stD2)
            self.KTar_stP2 = ifthenelse(pcror(self.JulianDay == self.PlantingDay1, self.JulianDay == self.PlantingDay2), lookupscalar(self.NPKPlantLUT, 44, self.PlantParameters), self.KTar_stP2)

            self.KTar_soD1 = ifthenelse(pcror(self.JulianDay == self.PlantingDay1, self.JulianDay == self.PlantingDay2), lookupscalar(self.NPKPlantLUT, 45, self.PlantParameters), self.KTar_soD1)
            self.KTar_soP1 = ifthenelse(pcror(self.JulianDay == self.PlantingDay1, self.JulianDay == self.PlantingDay2), lookupscalar(self.NPKPlantLUT, 46, self.PlantParameters), self.KTar_soP1)
            self.KTar_soD2 = ifthenelse(pcror(self.JulianDay == self.PlantingDay1, self.JulianDay == self.PlantingDay2), lookupscalar(self.NPKPlantLUT, 47, self.PlantParameters), self.KTar_soD2)
            self.KTar_soP2 = ifthenelse(pcror(self.JulianDay == self.PlantingDay1, self.JulianDay == self.PlantingDay2), lookupscalar(self.NPKPlantLUT, 48, self.PlantParameters), self.KTar_soP2)
            #self.report(self.KTar_soP2, "KTarsoP")

            # ------ Options for unconstrained growth  -----------------------------------------------
            self.N_Limit = ifthenelse(pcror(self.JulianDay == self.PlantingDay1, self.JulianDay == self.PlantingDay2), lookupscalar(self.PlantStressLUT, 1, self.PlantParameters), self.N_Limit)         # []
            self.P_Limit = ifthenelse(pcror(self.JulianDay == self.PlantingDay1, self.JulianDay == self.PlantingDay2), lookupscalar(self.PlantStressLUT, 2, self.PlantParameters), self.P_Limit)         # []
            self.K_Limit = ifthenelse(pcror(self.JulianDay == self.PlantingDay1, self.JulianDay == self.PlantingDay2), lookupscalar(self.PlantStressLUT, 3, self.PlantParameters), self.K_Limit)         # []
            self.WaterLimit = ifthenelse(pcror(self.JulianDay == self.PlantingDay1, self.JulianDay == self.PlantingDay2), lookupscalar(self.PlantStressLUT, 4, self.PlantParameters), self.WaterLimit)      # []
            #self.report(self.WaterLimit, "WatLim") stimmt


        else:
            pass

#===============================================================================
#         #GC
#        self.CrownRadiusMax = ifthenelse(pcror(self.JulianDay == self.PlantingDay1, self.JulianDay == self.PlantingDay2), ifthenelse(self.Plantation_Switch == 1, lookupscalar(self.CanopyStructureLUT, 1, self.PlantParameters), 0.000001), self.CrownRadiusMax)     # [m] maximum radius in open space
#        self.CrownRadiusini = ifthenelse(pcror(self.JulianDay == self.PlantingDay1, self.JulianDay == self.PlantingDay2), ifthenelse(self.PresVeg == 1, lookupscalar(self.SuccessionLUT, 5, self.PlantParameters), ifthenelse(self.Plantation_Switch == 1, lookupscalar(self.CanopyStructureLUT, 2, self.PlantParameters), 0.001)), self.CrownRadiusini)  # [m] initial crown radius equal lenght of leave and petiole of seedling
        # self.report(self.CrownRadiusini, "cr1ini")
#        self.LAIcritBranching = ifthenelse(pcror(self.JulianDay == self.PlantingDay1, self.JulianDay == self.PlantingDay2), ifthenelse(self.Plantation_Switch == 1, max(1, lookupscalar(self.CanopyStructureLUT, 3, self.PlantParameters)), 0.000001), self.LAIcritBranching) # [] LAI at which branching (crown radius expansion) starts
#        self.CrownShape = ifthenelse(pcror(self.JulianDay == self.PlantingDay1, self.JulianDay == self.PlantingDay2), ifthenelse(self.Plantation_Switch == 1, lookupscalar(self.CanopyStructureLUT, 4, self.PlantParameters), 0.000001), self.CrownShape)  # Green canopy CrownRadius/Height ratio
#        self.TrunkShape = ifthenelse(pcror(self.JulianDay == self.PlantingDay1, self.JulianDay == self.PlantingDay2), ifthenelse(self.Plantation_Switch == 1, lookupscalar(self.CanopyStructureLUT, 5, self.PlantParameters), 0.000001), self.TrunkShape)
#        self.WoodDensity = ifthenelse(pcror(self.JulianDay == self.PlantingDay1, self.JulianDay == self.PlantingDay2), ifthenelse(self.Plantation_Switch == 1, lookupscalar(self.CanopyStructureLUT, 6, self.PlantParameters), 0.000001), self.WoodDensity)    # added 121214 CM
#        self.RowDistance = ifthenelse(pcror(self.JulianDay == self.PlantingDay1, self.JulianDay == self.PlantingDay2), ifthenelse(self.Plantation_Switch == 1, lookupscalar(self.PlantationLUT, 1, self.PlantParameters), 0.000001), self.RowDistance)        # [m] distance between rows
        self.RowDistanceWithin = ifthenelse(pcror(self.JulianDay == self.PlantingDay1, self.JulianDay == self.PlantingDay2), ifthenelse(self.Plantation_Switch == 1, 10000/(self.RowDistance * self.PlantDensity), 0.000001), self.RowDistanceWithin)              # [m] distance of plants within a row
#        self.aStemAllometry = ifthenelse(pcror(self.JulianDay == self.PlantingDay1, self.JulianDay == self.PlantingDay2), lookupscalar(self.CanopyStructureLUT, 7, self.PlantParameters), self.aStemAllometry)           # a+b constants allometric equation Wstem = a*DBH*exp(b)
#        self.bStemAllometry = ifthenelse(pcror(self.JulianDay == self.PlantingDay1, self.JulianDay == self.PlantingDay2), lookupscalar(self.CanopyStructureLUT, 8, self.PlantParameters), self.bStemAllometry)           # a+b constants allometric equation Wstem = a*DBH*exp(b)
#        self.DBHstartTapping = ifthenelse(pcror(self.JulianDay == self.PlantingDay1, self.JulianDay == self.PlantingDay2), lookupscalar(self.RubberLUT, 6, self.PlantParameters), self.DBHstartTapping)         # should be added to rubber tab
        # self.MaintRespCoeffStem = ifthenelse(pcror(self.JulianDay == self.PlantingDay1, self.JulianDay == self.PlantingDay2), lookupscalar(self.LandcoverLUT, 19, self.PlantParameters), self.MaintRespCoeffStem)  # [] daily proportion of stem weight should be added to LandCover tab

        self.CrownRadiusini = ifthenelse(pcror(self.JulianDay == self.PlantingDay1, self.JulianDay == self.PlantingDay2), min(sqrt(10000 / self.PlantDensity / self.PI),
        ifthenelse(pcrand(self.RowDistanceWithin >= self.CrownRadiusini * 2, self.RowDistance >= self.CrownRadiusini * 2), self.CrownRadiusini,
        sqrt((min(self.RowDistance, self.CrownRadiusini * 2) * min(self.RowDistanceWithin, self.CrownRadiusini * 2))/self.PI))), self.CrownRadiusini)  # adjusting to high density planting where CRini is larger than RDistance or RDistandWithin
        # self.report(self.CrownRadiusini, "crini")
        self.CrownRadiusini = min(sqrt(10000 / self.PlantDensity / self.PI),
        ifthenelse(pcrand(self.RowDistanceWithin >= self.CrownRadiusini * 2, self.RowDistance >= self.CrownRadiusini * 2), self.CrownRadiusini,
        sqrt((min(self.RowDistance, self.CrownRadiusini * 2) * min(self.RowDistanceWithin, self.CrownRadiusini * 2))/self.PI)))  # adjusting to high density planting where CRini is larger than RDistance or RDistandWithin

        self.CrownCoverAreaMax = ifthenelse(pcrand(self.RowDistanceWithin >= self.CrownRadiusMax * 2, self.RowDistance >= self.CrownRadiusMax * 2), (self.CrownRadiusMax)**2 * self.PI * self.PlantDensity,
        min(self.RowDistance, self.CrownRadiusMax * 2) * min(self.RowDistanceWithin, self.CrownRadiusMax * 2) * self.PlantDensity)

#        self.CrownCoverAreaMax = ifthenelse(pcror(self.JulianDay == self.PlantingDay1, self.JulianDay == self.PlantingDay2),
#        ifthenelse(pcrand(self.RowDistanceWithin >= self.CrownRadiusMax * 2, self.RowDistance >= self.CrownRadiusMax * 2), (self.CrownRadiusMax)**2 * self.PI * self.PlantDensity,
#        min(self.RowDistance, self.CrownRadiusMax * 2) * min(self.RowDistanceWithin, self.CrownRadiusMax * 2) * self.PlantDensity), self.CrownCoverAreaMax)
        # self.report(self.CrownCoverAreaMax, "crcomax")
        self.CrownCoverArea = ifthenelse(self.VegPer == 1, min(self.CrownCoverAreaMax, (self.CrownRadiusini) ** 2 * self.PI * self.PlantDensity), 0)    # [m2/ha] initialisation total area per ha
#        self.CrownCoverArea = ifthenelse(pcror(self.JulianDay == self.PlantingDay1, self.JulianDay == self.PlantingDay2), min(self.CrownCoverAreaMax, (self.CrownRadiusini)**2 * self.PI * self.PlantDensity), self.CrownCoverArea)    # [m2/ha] initialisation total area per ha
        # self.report(self.CrownCoverArea, "crcoar")
        self.CrownRadiusMaxEff = sqrt(self.CrownCoverAreaMax/(self.PlantDensity * self.PI))   # [m] average maximum radius (effective) given the individual area available
#        self.CrownRadiusMaxEff = ifthenelse(pcror(self.JulianDay == self.PlantingDay1, self.JulianDay == self.PlantingDay2), sqrt(self.CrownCoverAreaMax/(self.PlantDensity * self.PI)), self.CrownRadiusMaxEff)   # [m] average maximum radius (effective) given the individual area available
        # self.report(self.CrownRadiusMaxEff, "crradme")
        # self.CrownCoverAreaFraction = ifthenelse(pcror(self.JulianDay == self.PlantingDay1, self.JulianDay == self.PlantingDay2), ifthenelse(self.Plantation_Switch == 1, self.CrownCoverArea / 10000., 1), self.CrownCoverAreaFraction)  # Relative crown area per ha which can intercept light
        self.CrownCoverAreaFraction = ifthenelse(self.VegPer == 1,ifthenelse(self.Plantation_Switch == 1, max(self.CrownCoverArea / 10000., self.CrownCoverAreaFraction), 1),0)
        # self.report(self.CrownCoverAreaFraction, "crcarfr")
        self.CrownRadius = ifthenelse(self.VegPer == 1, max(self.CrownRadiusini, self.CrownRadius), 0)  # [m]
        # self.report(self.CrownRadius, "crowrad")


#         #GC
#         # self.LAItot = ifthenelse(pcror(self.JulianDay == self.PlantingDay1, self.JulianDay == self.PlantingDay2), self.LAIini, self.LAItot) # [m^2/m^2]
#         # self.report(self.LAItot, "LAItot")
#         # ------ Rubber tab  -----------------------------------------------
#         self.Rubber_Switch = ifthenelse(self.JulianDay == 1, lookupscalar(self.ManagementLUT, 8, self.LandCover), self.Rubber_Switch)
#         self.Tapping_frequency = ifthenelse(self.JulianDay == 1, lookupscalar(self.RubberLUT, 1, self.LandCover), self.Tapping_frequency)
#         self.Tapping_season_start = ifthenelse(self.JulianDay == 1, lookupscalar(self.RubberLUT, 2, self.LandCover), self.Tapping_season_start)
#         self.Tapping_season_end = ifthenelse(self.JulianDay == 1, lookupscalar(self.RubberLUT, 3, self.LandCover), self.Tapping_season_end)
#         self.Potential_Latex_flow = ifthenelse(pcror(self.JulianDay == self.PlantingDay1, self.JulianDay == self.PlantingDay2), lookupscalar(self.RubberLUT, 4, self.PlantParameters), self.Potential_Latex_flow)
#         self.StemFractionFactor = ifthenelse(pcror(self.JulianDay == self.PlantingDay1, self.JulianDay == self.PlantingDay2), lookupscalar(self.RubberLUT, 5, self.PlantParameters), self.StemFractionFactor)
#         #self.report(self.StemFractionFactor, "StemFrF")
#
#         # ------- Weed tab ------------------------ #GC
#         self.LAIRGRmax = ifthenelse(pcror(self.JulianDay == self.PlantingDay1, self.JulianDay == self.PlantingDay2), lookupscalar(self.WeedLUT, 1, self.PlantParameters), self.LAIRGRmax)  # [ha ha-1 d-1] Maximum relative increase in weed LAI [ha ha-1 d-1] WOFOST RGRLAI = 0.0294 for maize
#         self.Weeding1st = ifthenelse(pcror(self.JulianDay == self.PlantingDay1, self.JulianDay == self.PlantingDay2), lookupscalar(self.WeedLUT, 2, self.PlantParameters), self.Weeding1st) # [days after planting] First weeding after planting annual crop
#         self.Weeding2nd = ifthenelse(pcror(self.JulianDay == self.PlantingDay1, self.JulianDay == self.PlantingDay2), lookupscalar(self.WeedLUT, 3, self.PlantParameters), self.Weeding2nd) # [days after planting] Second weeding after planting annual crop
#         self.Weedingyearly1 = ifthenelse(pcror(self.JulianDay == self.PlantingDay1, self.JulianDay == self.PlantingDay2), lookupscalar(self.WeedLUT, 4, self.PlantParameters), self.Weedingyearly1) # [Julian Day] First yearly weeding in perennials
#         self.Weedingyearly2 = ifthenelse(pcror(self.JulianDay == self.PlantingDay1, self.JulianDay == self.PlantingDay2), lookupscalar(self.WeedLUT, 5, self.PlantParameters), self.Weedingyearly2) # [Julian Day] Second yearly weeding in perennials
#===============================================================================

        # ---------------------------------------------------------------------
        # ------ Pore update w/ BDBDRefVeg  -----------------------------------
        # ---------------------------------------------------------------------
        self.BDTop_prev = self.BDTop
        # self.BDTop = ifthenelse(self.TopSDepth > 0, min(1.8, max(0.8, (self.BDTop + self.dWrt_Top/10000)/(1. + abs(self.dRootVol_Top/10000))
        #  - (1.8 - self.BDTop) * (1 - exp(0.0001))         # term per se is negative
        #  - ifthenelse(pcror(pcror(self.JulianDay == self.PloughDay1, self.JulianDay == self.PloughDay2), self.JulianDay == self.PloughDay3), 0.05 * abs(0.8 - self.BDTop), 0))), 0)
        # self.BDTop = min(2.1, max(0.8, ifthenelse(self.TopSDepth > 0, (self.BDTop + self.dWrt_Top/10000)/(1. + abs(self.dRootVol_Top/10000))
        # - (2.1 - self.BDTop) * (1 - exp(0.0001))         # term per se is negative
        # - ifthenelse(pcror(self.JulianDay == self.PloughDay1, self.JulianDay == self.PloughDay2), 0.05 * abs(0.8 - self.BDTop), 0), 0)))
        # self.report(self.BDTop, "bdtop")    # gleich bis timestep 9
        self.BDTop = ifthenelse(self.TopSDepth <= 0, self.BDTop, min(2.0, max(0.7, self.BDTop - self.dWDrt * self.k_SoilLitterMetabTop * 0.01 * min(self.TopSDepth, self.RootingDepth)/(self.TopSDepth) - ifthenelse(pcror(self.JulianDay == self.PloughDay1, self.JulianDay == self.PloughDay2), 0.05 * abs(0.8 - self.BDTop), 0))))

        self.TPVTop = ifthenelse(pcrand(self.TopSDepth > 0, self.BDTop > 0), self.TPVTop * (self.BDTop_prev/self.BDTop) * (self.TopSDepthEroded/self.TopSDepth), 0) # [mm]
        # self.report(self.TPVTop, "tpvtop")  # gleich bis timestep 7
        self.FCTop = ifthenelse(pcrand(self.TopSDepth > 0, self.BDTop > 0), self.FCTop * (self.BDTop_prev/self.BDTop) * (self.TopSDepthEroded/self.TopSDepth), 0) # [mm]
        # self.report(self.FCTop, "fctop")    # gleich bis timestep 7
        self.PWPTop = ifthenelse(pcrand(self.TopSDepth > 0, self.BDTop > 0), self.PWPTop * (self.BDTop_prev/self.BDTop) * (self.TopSDepthEroded/self.TopSDepth), 0) # [mm]
        # self.report(self.PWPTop, "pwptop")  # gleich bis timestep 7
        self.BDSub_prev = self.BDSub

        self.BDSub = min(2.0, max(0.7, self.BDSub - self.dWDrt * self.k_SoilLitterMetabSub * 0.01 * max(0, (self.RootingDepth - self.TopSDepth)/(self.SubSDepth))))
        # self.BDSub = min(2.1, max(0.8, (self.BDSub + self.dWrt_Sub/10000)/(1. + abs(self.dRootVol_Sub/10000))- (2.1 - self.BDSub) * (1 - exp(0.0001))))
        # self.report(self.BDSub, "bdsub")    # gleich
        self.TPVSub = ifthenelse(self.BDSub > 0, self.TPVSub * self.BDSub_prev/self.BDSub, 0) # [mm]
        # self.report(self.TPVSub, "tpvsub")  # gleich bis timestep 9
        self.FCSub = ifthenelse(self.BDSub > 0, self.FCSub * self.BDSub_prev/self.BDSub, 0) # [mm]
        # self.report(self.FCSub, "fcsub")    # gleich
        self.PWPSub = ifthenelse(pcrand(self.BDSub > 0, self.SubSDepth > 0), self.PWPSub * (self.BDSub_prev/self.BDSub) * (self.SubSDepthEroded/self.SubSDepth), 0) # [mm]
        # self.report(self.PWPSub, "pwpsub")  # gleich
        # ------ Sum up for entire profile depth  ---------------------------------
        self.TPVProfile = self.TPVTop + self.TPVSub                               # [mm]           # Water holding capacity of the profile at saturation
        self.FCProfile = self.FCTop + self.FCSub                                  # [mm]           # Field capacity over whole profile
        self.PWPProfile = self.PWPTop + self.PWPSub                               # [mm]           # PWP over the whole profile
        #self.report(self.TPVProfile, "TPVProf")
        #self.report(self.FCProfile, "FCProf")
        #self.report(self.PWPProfile, "PWPProf")
        # ------ Soil mass needed for concentrations of sediment contents  --------------------------------
        self.TopSoilMass = self.TopSDepth * self.BDTop * 100    # [cm] * [Mg/m3]  =  [Mg/ha] factors 0.01 cm  -  - > m 10000 m2  -  - > ha
        # self.report(self.TopSoilMass, "masstop") # gleich bis timestep 9
        self.SubSoilMass = self.SubSDepth * self.BDSub * 100    # [cm] * [Mg/m3]  =  [Mg/ha] factors 0.01 cm  -  - > m 10000 m2  -  - > ha
        # self.report(self.SubSoilMass, "masssub") # gleich

        # ---------------------------------------------------------------------
        # ------ self.Cover, Albedo, Intercepted Evaporation  ----------------------
        # ---------------------------------------------------------------------
        # RainDuration = ifthenelse(pcror(self.JulianDay < 135, self.JulianDay > 212), scalar(8), 2)
        self.Cover = ifthenelse(self.Annual == 1, (1 - exp(-0.7 * self.LAItot)) * self.CrownCoverAreaFraction, (1 - exp(-0.4 * self.LAItot)) * self.CrownCoverAreaFraction)   #GC
        # self.Cover = ifthenelse(self.Annual == 1, 1 - exp( - 0.7 * self.LAItot), 1 - exp( - 0.4 * self.LAItot))                               # [] share of 1
        # self.report(self.Cover, "cover")
        self.Storage = self.LAItot * self.Cover * 0.8    # [mm] # this is not self.Canopy_cover, because water trickles from leaf to lower leaf
        self.InterceptEvap = ifthenelse(self.Storage == 0, 0, min(self.DailyRain, max(self.Storage * (1 - exp( - 0.7 * self.DailyRain/self.Storage)), 0)))    # [mm] Evaporation of intercepted water hoeher bei viel ( = langanhaltendem) Regen, weil Wasser an einem Tag mehrfach verdunsten kann)
        # self.report(self.InterceptEvap, "intevap")   # gleich bis timestep 4
        self.EffRain = self.DailyRain - self.InterceptEvap # [mm]
        # self.report(self.EffRain, "EffRain")
        # ---------------------------------------------------------------------
        # ------ self.Infiltration, Deep self.Infiltration  -----------------------------
        # ---------------------------------------------------------------------
        self.K_thetaTop = ifthenelse(pcror(self.TPVTop == 0, self.lambdaTop == 0), 0, max(self.SurfaceStorage, min(self.KsatTop, self.KsatTop * ((self.TopWat/self.TPVTop) ** (3 + 2./self.lambdaTop)))))   # [mm/d]
        self.K_thetaSub = ifthenelse(pcror(self.TPVSub == 0, self.lambdaSub == 0), 0, min(self.KsatSub, self.KsatSub * ((self.SubWat/self.TPVSub) ** (3 + 2./self.lambdaSub))))   # [mm/d]
        # self.report(self.K_thetaTop, "KthetT")
        # self.report(self.K_thetaSub, "KthetS")
        # self.SatDeficit = max(0.00001, ifthenelse(self.TopSDepth > 0, self.NetCapillTop * (self.TPVTop - self.TopWat), self.NetCapillSub * (self.TPVSub - self.SubWat)))  # [mm]
        # new version using scaled SatDef as in KINEROS2:
        self.SatDeficit = max(0.00001, ifthenelse(self.TopSDepth > 0, self.NetCapillTop * (self.TPVTop - self.TopWat) / self.TPVTop, self.NetCapillSub * (self.TPVSub - self.SubWat) / self.TPVSub))  # [mm]
        # self.report(self.SatDeficit, "satdef")
        self.InfCumPrev = ifthenelse(self.TopSDepth > 0, self.TopWat, self.SubWat)
        self.Infiltrability_K_two = ifthenelse(pcror(self.SatDeficit == 0, self.InfCumPrev == 0), scalar(0),                    # [mm]
        ifthenelse(self.TopSDepth > 0, self.KsatTop/24, self.KsatSub/24) * self.RainDuration * (1 + self.alpha/(exp(self.alpha * self.InfCumPrev/self.SatDeficit) - 1)))
        # self.report(self.Infiltrability_K_two, "infktwo")
        self.Infiltration = max(0, min(self.DailyRain - self.InterceptEvap,       # [mm]
        ifthenelse(self.TopSDepth > 0, self.TPVTop - self.TopWat, self.TPVSub - self.SubWat),
        self.Infiltrability_K_two))
        # self.report(self.Infiltration, "Infiltr")
        self.Infiltration_K_twoTot = maptotal(self.Infiltration)/1000 * self.pixelsize # [cbm]
        self.Infiltration_Cum = self.Infiltration_Cum + self.Infiltration
        self.SurfaceStorage = max(0, (min(self.DailyRain - self.InterceptEvap - self.Infiltration, self.PondMax)))  # [mm]
        # self.report(self.SurfaceStorage, "SurSto")
        # ---------------------------------------------------------------------
        # ------ Deep infiltration  -------------------------------------------
        # ---------------------------------------------------------------------
        self.DeepInfiltration = ifthenelse(pcror(self.SatDeficit == 0, self.InfCumPrev == 0), 0, max(0, min(self.TPVSub - self.SubWat,       # [mm]
        self.KsatSub/24. * self.RainDuration, self.TopWat - self.TPVTop + self.KsatTop * (1 + self.alpha/(exp(self.alpha * self.InfCumPrev/self.SatDeficit) - 1)),
        self.DailyRain - self.InterceptEvap - self.Infiltration)))
        self.DeepInfiltration_Cum = self.DeepInfiltration_Cum + self.DeepInfiltration
        # self.report(self.DeepInfiltration_Cum, "DepInfC")
        # report checkinf = self.DailyRain - self.Infiltration - self.DeepInfiltration

        # ---------------------------------------------------------------------
        # ------ Surface flow  ------------------------------------------------
        # ---------------------------------------------------------------------
        self.Hortonian = max(0, self.EffRain - self.Infiltration - self.DeepInfiltration - self.SurfaceStorage)  # [mm]
        self.Hortonian_Cum = self.Hortonian_Cum + self.Hortonian
        # self.report(self.Hortonian_Cum, "HortC")
        # ---------------------------------------------------------------------
        # ------ Soil Evaporation  --------------------------------------------
        # ---------------------------------------------------------------------
        k_global = 0.54   # []
        self.kR = ifthenelse(self.TopSDepth > 0, ifthenelse(self.TopWat >= 0.9 * self.FCTop, 1, self.TopWat / self.FCTop),
        ifthenelse(self.SubWat >= 0.9 * self.FCSub, 1, self.SubWat / self.FCSub))  # [] reduction factor for low water contents
        self.BareSoilEvap = min(1.2 * self.ET0 * self.kR, self.TopWat - self.PWPTop)  # [mm] Evaporation from bare soil.
        self.ShadedSoilEvap = self.BareSoilEvap * exp( - k_global * self.LAItot) # [mm] Evaporation from shaded soil
        self.EvapSoil = min(self.TopWat, (1 - self.Cover) * self.BareSoilEvap + self.Cover * self.ShadedSoilEvap)  # [mm]
        self.EvapSoilTot = maptotal(self.EvapSoil) * self.pixelsize / 1000 # [cbm]
        # self.EvapSoil_Cum = self.EvapSoil_Cum + self.EvapSoil
        # self.report(self.EvapSoil_Cum, "EvapSC")
        # ---------------------------------------------------------------------
        # ------ Potential and actual transpiration  --------------------------
        # ---------------------------------------------------------------------
        self.ETc = self.ET0 * self.kC # [mm]
        #GC : Hier wurde CrownCoverAreaFraction aufgenommen, dafÃ¼r aber im Original min(PlantAvWat rausgeschmissen - warum?
        self.TranspPot = max(0, min(self.PlantAvWat, self.ETc * (1 - exp( - k_global * self.LAItot)) * self.CrownCoverAreaFraction))    # [mm]
        self.DeplFract = max(0, min(0.99, 1. / (0.76 + 0.15 * self.ET0) - 0.1 * (5 - self.CropDrought))) # []
        self.DeplFract = max(0, min(0.99, ifthenelse(self.CropDrought < 3, self.DeplFract + (self.ET0 - 0.6) / (self.CropDrought * (self.CropDrought + 3.)), self.DeplFract))) # [] update
        self.ThetaCritTop = ifthenelse(self.TopSDepth > 0, (1 - self.DeplFract) * (self.FCTop - self.PWPTop) + self.PWPTop,
        (1 - self.DeplFract) * (self.FCSub - self.PWPSub) + self.PWPSub) # [mm]
        # self.report(self.ThetaCritTop, "ThCritT")
        self.ThetaCritSub = (1 - self.DeplFract) * (self.FCSub - self.PWPSub) + self.PWPSub  # [mm]

        self.PlantAvWat = (ifthenelse(self.TopSDepth == 0, 0, max(0, self.TopWat - self.ThetaCritTop) * min(self.RootingDepth, self.TopSDepth) / self.TopSDepth) + ifthenelse(pcrand(self.RootingDepth > self.TopSDepth, self.SubSDepth != 0), max(0, self.SubWat - self.ThetaCritSub) * (self.RootingDepth - self.TopSDepth) / self.SubSDepth, 0)) * self.CrownCoverAreaFraction
        # self.report(self.PlantAvWat, "PlAvWat")
        # PlavWat_asc = pcr2numpy(self.PlantAvWat, 1e31)
        # "plav_as%d.map"=PlavWat_asc   %self.currentTimeStep()

        self.TranspRedDrought = ifthenelse(self.ThetaCritTop == self.PWPTop, 0, max(0.001, min(1, (self.TopWat - self.PWPTop) / (self.ThetaCritTop - self.PWPTop)) +
        ifthenelse(pcror(self.RootingDepth <= self.TopSDepth, self.ThetaCritSub == self.PWPSub), 0, (self.SubWat - self.PWPSub) / (self.ThetaCritSub - self.PWPSub))))
        self.TranspRedStagnic = ifthenelse(self.TPVProfile == self.FCProfile, 0, max(0, min(1, (self.TPVProfile - self.TopWat - self.SubWat) / (self.TPVProfile - self.FCProfile))))  # []
        self.TranspAct = min(self.TranspRedDrought, self.TranspRedStagnic) * self.TranspPot # [mm/d]
        # self.report(self.TranspAct, "TrAct") # stark unterschiedlich
        self.TranspActTot = maptotal(self.TranspAct) * self.pixelsize / 1000 # [cbm]
        # self.TrActT.sample(scalar(self.TranspActTot))
        self.TranspAct_Cum = self.TranspAct_Cum + self.TranspAct
        self.EvapTransp = max(0, min(self.FCProfile - self.PWPProfile, self.EvapSoil + self.TranspAct + self.InterceptEvap))         # [mm/d]                  # Evapotranspiration
        self.EvapTranspTot = maptotal(self.EvapTransp) * self.pixelsize / 1000 # [cbm]
        self.EvapTransp_Cum = self.EvapTransp_Cum + self.EvapTransp
        # self.report(self.EvapTransp_Cum, "ETC")
        # ---------------------------------------------------------------------
        # ------ Preliminary Topsoil Water Stocks  ----------------------------
        # ---------------------------------------------------------------------
        self.TopWatPrel = ifthenelse(self.TopSDepth <= 0, 0, max(0, min(self.TPVTop, self.TopWat * (self.TopSDepthEroded / self.TopSDepth) + self.Infiltration + self.Capillary - self.EvapSoil - self.TranspAct)))   # [mm]
        # self.report(self.TopWatPrel, "TopWPr")
        # ---------------------------------------------------------------------
        # ------ self.Percolation into Subsoil  ------------------------------------
        # ---------------------------------------------------------------------
        self.PercoLat = min(max(0, self.TopWatPrel - self.FCTop), self.KsatTop, self.KsatSub, max(0, self.TPVSub - self.SubWat)) # [mm/d]
        # self.report(self.PercoLat, "percolat")
        self.Percolation = ifthenelse((self.K_thetaTop + self.K_thetaSub) == 0, 0, min(max(0, self.TPVSub - self.SubWat),                    # [mm]
        self.PercoLat * (self.K_thetaSub / (self.K_thetaTop + self.K_thetaSub)) * (1 - self.SlopeDegrees / 90.), self.K_thetaSub))
        self.Percolation_Cum = self.Percolation_Cum + self.Percolation
        # self.report(self.Percolation_Cum, "PercC")
        # ---------------------------------------------------------------------
        # ------ Lateral Flow  ------------------------------------------------
        # ---------------------------------------------------------------------
        self.PixelLateral = min(self.K_thetaTop, self.PercoLat - self.Percolation) # [mm]
        self.LatFlow = max(0, cover(self.PixelLateral, areaaverage(self.PixelLateral, self.AreaMap)))  # [mm]
        # self.report(self.LatFlow, "LatFlow")
        self.LandscapeLateral = accuthresholdflux(self.LDD, self.LatFlow, max(0, self.FCTop - self.TopWat)) * 0.001 * self.pixelsize / 86400. # [m^3/s]
        self.LandscapeLateral_Cum = self.LandscapeLateral_Cum + self.LandscapeLateral
        # self.report(self.LandscapeLateral_Cum, "LLatC") # stimmt
        self.LateralOutflow = accuthresholdflux(self.LDD, self.LatFlow, max(0, self.FCTop - self.TopWat))   # [mm]
        # self.report(self.LateralOutflow, "LatOut")
        self.LateralInflow = ifthenelse(self.LDD_Endpoints == 1, 0, accuthresholdstate(self.LDD, self.LatFlow, max(0, self.FCTop - self.TopWat)))   # [mm]
        # self.report(self.LateralInflow, "LatIn")
        # ---------------------------------------------------------------------
        # ------ Topsoil Water Stocks  ----------------------------------------
        # ---------------------------------------------------------------------
        self.TopWat = max(self.PWPTop, min(self.TPVTop, self.TopWatPrel + self.LateralInflow - self.Percolation - self.PixelLateral)) #                        # [mm]
        # self.report(self.TopWat, "TopWatP")
        # ---------------------------------------------------------------------
        # ------ Leaching from topsoil  ---------------------------------------
        # ---------------------------------------------------------------------
        self.N_SoluteCon_Leach_Top = ifthenelse(self.TopWat == 0, 0, (self.N_Soil_Av_Top / (self.Adsorption_Coeff_N_Top * self.TopSDepth * self.BDTop * 10 + self.TopWat))) # [Mg/ha]/[mm] Solute N conc. in leachate
        self.N_LeachTopSub = (self.DeepInfiltration * self.N_SoluteCon_Leach_Top) + (self.Percolation * self.N_SoluteCon_Leach_Top)    # [Mg/ha]
        self.N_LeachTopSub_Cum = self.N_LeachTopSub_Cum + self.N_LeachTopSub
        # self.report(self.N_LeachTopSub_Cum, "NLTopSC")
        self.PixelN_LeachLatOutTop = ifthenelse(self.TopSDepth == 0, 0, self.LateralOutflow * self.N_SoluteCon_Leach_Top)    # [Mg/ha]

        self.N_LeachLatOutTopPot = max(0, cover(self.PixelN_LeachLatOutTop, areaaverage(self.PixelN_LeachLatOutTop, self.AreaMap)))  # [mm]
        self.N_LeachLatOutTop = accuthresholdflux(self.LDD, self.N_LeachLatOutTopPot, max(0, self.FCTop - self.TopWat))   # [mm]
        self.N_LeachLatInTop = accuthresholdstate(self.LDD, self.N_LeachLatOutTopPot, max(0, self.FCTop - self.TopWat))   # [mm]
        self.N_LeachLatOutTop_Cum = self.N_LeachLatOutTop_Cum + self.N_LeachLatOutTop
        # self.report(self.N_LeachLatOutTop_Cum, "NLLtOTC")
        self.N_LeachLatInTop_Cum = self.N_LeachLatInTop_Cum + self.N_LeachLatInTop
        # self.report(self.N_LeachLatInTop_Cum, "NLLInTC")
        self.P_LeachTopSub = ifthenelse(pcror(self.TopSDepth == 0, self.P_Soil_Av_Top <= self.P_min_Top), 0, 0.00001 * self.Percolation * self.P_conc_in_leachate) # [Mg/ha] 0.00001 converts mg/L * L/m^2, i.e. mg/m^2, into Mg/ha
        # self.report(self.P_LeachTopSub, "PLTopSC")
        self.P_LeachTopSub_Cum = self.P_LeachTopSub_Cum + self.P_LeachTopSub
        self.P_LeachLatIn = ifthenelse(self.TopSDepth == 0, 0, 0.00001 * self.LateralInflow * self.P_conc_in_leachate) # [Mg/ha] 0.00001 converts mg/L * L/m^2, i.e. mg/m^2, into Mg/ha
        # self.report(self.P_LeachLatIn, "PLLatIn")
        self.P_LeachLatOut = ifthenelse(pcror(self.TopSDepth == 0, self.P_Soil_Av_Top <= self.P_min_Top), 0, 0.00001 * self.LateralOutflow * self.P_conc_in_leachate) # [Mg/ha] 0.00001 converts mg/L * L/m^2, i.e. mg/m^2, into Mg/ha
        # self.report(self.P_LeachLatOut, "PLLtOut")
        # ---------------------------------------------------------------------
        # ------ Preliminary Subsoil Water  -----------------------------------
        # ---------------------------------------------------------------------
        self.SubWatPrel = self.SubWat + self.Percolation + self.DeepInfiltration
        # self.report(self.SubWatPrel, "SubWatP")
        # ---------------------------------------------------------------------
        # ------ Capillary Rise, Loss and Discharge  --------------------------
        # ---------------------------------------------------------------------
        self.GWdepth = ifthenelse(pcror(self.TPVTop == 0, self.TPVSub == 0), self.SubSDepth, ifthenelse(self.SubWat >= self.TPVSub, self.TopSDepth - (self.TopWat / self.TPVTop) * self.TopSDepth, self.TopSDepth + self.SubSDepth - (self.SubWat / self.TPVSub) * self.SubSDepth))    # [cm]
        # self.report(self.GWdepth, "GWdepth")
        # self.GWdepth.sample(scalar(self.GWdepth))
        self.ATop = ifthenelse(pcror(self.TopSDepth == 0, self.FCTop == 0),
        exp(ln(33) + (1. / self.lambdaSub) * ln(0.1 * self.FCSub / self.SubSDepth)),
        exp(ln(33) + (1. / self.lambdaTop) * ln(0.1 * self.FCTop / self.TopSDepth)))
        # self.report(self.ATop, "ATop")

        self.PsiTop = ifthenelse(pcror(self.lambdaTop == 0, self.TPVTop == self.FCTop), 0,
        ifthenelse(self.TopSDepth > 0,
        101.971621 *
        ifthenelse(self.TopWat < self.FCTop,
        self.ATop * (0.1 * self.TopWat / self.TopSDepth) ** ( - 1. / self.lambdaTop),
        33 - (0.1 * (self.TopWat - self.FCTop) / self.TopSDepth) * (33 - self.PsiETop) / (0.1 * (self.TPVTop - self.FCTop) / self.TopSDepth)),
        101.971621 *
        ifthenelse(self.SubWat < self.FCSub,
        self.ATop * (0.1 * self.SubWat / self.SubSDepth) ** ( - 1. / self.lambdaSub),
        33 - (0.1 * (self.SubWat - self.FCSub) / self.SubSDepth) * (33 - self.PsiETop) / (0.1 * (self.TPVSub - self.FCSub) / self.SubSDepth)))) # [mm]
        # self.report(self.PsiTop, "PsiTop")
        self.Capillary = ifthenelse(pcror(self.GWdepth == 0, self.TopSDepth == 0), 0, max(0, min(self.SubWatPrel - self.PWPSub,   # [mm]
        self.TPVTop - self.TopWat,          # [mm]
        self.K_thetaTop * (0.1 * self.PsiTop / self.GWdepth - 1.),
        self.K_thetaTop)))  # [mm/d]

        self.Capillary_Cum = self.Capillary_Cum + self.Capillary
        # self.report(self.Capillary_Cum, "CapillC")
        self.LossDischarge = min(max(0, self.SubWatPrel - self.FCSub - self.Capillary), self.K_thetaSub)   # [mm]
        self.SubsoilWaterLoss = ifthenelse(pcror((self.SubWatPrel - self.Capillary) <= self.FCSub, (self.K_thetaSub + self.KsatParent) == 0), 0,
        min(self.LossDischarge * (self.KsatParent / (self.K_thetaSub + self.KsatParent)) * (1 - 0.5 / 45. * self.SlopeDegrees),
        self.KsatParent))   # [mm/d]

        self.SubsoilWaterLoss_Cum = self.SubsoilWaterLoss_Cum + self.SubsoilWaterLoss
        # self.report(self.SubsoilWaterLoss_Cum, "SSWatLC")
        self.PixelDischarge = min(self.K_thetaSub, self.LossDischarge - self.SubsoilWaterLoss)  # [mm]
        self.DischargePatch = max(0, cover(self.PixelDischarge, areaaverage(self.PixelDischarge, self.AreaMap))) # [mm]
        self.LandscapeDischarge = accuthresholdflux(self.LDD, self.DischargePatch, max(0, self.FCSub - self.SubWat)) * 0.001 * self.pixelsize / 86400. # [m^3/s]
        # self.report(self.LandscapeDischarge, "LDisch")
        self.DischargeOut = accuthresholdflux(self.LDD, self.DischargePatch, max(0, self.FCSub - self.SubWat)) # [mm]
        self.DischargeOut_Cum = self.DischargeOut_Cum + self.DischargeOut
        self.DischargeIn = ifthenelse(self.LDD_Endpoints == 1, 0, accuthresholdstate(self.LDD, self.DischargePatch, max(0, self.FCSub - self.SubWat))) # [mm]
        # ---------------------------------------------------------------------
        # ------ Subsoil Water Stocks  ----------------------------------------
        # ---------------------------------------------------------------------
        self.SubWat = max(self.PWPSub, self.SubWatPrel + self.DischargeIn - self.Capillary - self.SubsoilWaterLoss - self.PixelDischarge - self.Overflow) # [mm]
        # self.report(self.SubWat, "SubWat")
        # ------ Leaching from subsoil  -----------------------------------------------
        self.N_Soil_Av_Sub = self.N_Soil_Av_Sub + self.N_LeachTopSub  # updating incoming leachate from topsoil
        self.N_SoluteCon_Leach_Sub = ifthenelse(self.SubWat == 0, 0, (self.N_Soil_Av_Sub / (self.Adsorption_Coeff_N_Sub * self.SubSDepth * self.BDSub * 10. + self.SubWat))) # [Mg/ha]/[mm]
        self.N_LeachVertOutSub = self.SubsoilWaterLoss * self.N_SoluteCon_Leach_Sub        # [Mg/ha]
        self.N_LeachVertOutSub_Cum = self.N_LeachVertOutSub_Cum + self.N_LeachVertOutSub
        # self.report(self.N_LeachVertOutSub_Cum, "NLVOutC")
        self.PixelN_LeachLatOutSub = ifthenelse(self.SubSDepth == 0, 0, self.DischargeOut * self.N_SoluteCon_Leach_Sub)    # [Mg/ha]
        self.N_LeachLatOutSubPot = max(0, cover(self.PixelN_LeachLatOutSub, areaaverage(self.PixelN_LeachLatOutSub, self.AreaMap)))  # [mm]
        self.N_LeachLatOutSub = accuthresholdflux(self.LDD, self.N_LeachLatOutSubPot, max(0, self.FCTop - self.TopWat))   # [mm]
        self.N_LeachLatInSub = accuthresholdstate(self.LDD, self.N_LeachLatOutSubPot, max(0, self.FCTop - self.TopWat))   # [mm]
        self.N_LeachLatOutSub_Cum = self.N_LeachLatOutSub_Cum + self.N_LeachLatOutSub
        # self.report(self.N_LeachLatOutSub_Cum, "NLLtOSC")
        self.N_LeachLatInSub_Cum = self.N_LeachLatInSub_Cum + self.N_LeachLatInSub
        # self.report(self.N_LeachLatInSub_Cum, "NLLInSC")   # outputdefekt
        self.P_LeachSubOut = ifthenelse(self.P_Soil_Av_Sub <= self.P_min_Sub, 0, 0.00001 * self.SubsoilWaterLoss * self.P_conc_in_leachate) # [Mg/ha] 0.00001 converts mg/L * L/m^2, i.e. mg/m^2, into Mg/ha
        self.P_LeachBaseIn = 0.00001 * self.DischargeIn * self.P_conc_in_leachate # [Mg/ha] 0.00001 converts mg/L * L/m^2, i.e. mg/m^2, into Mg/ha
        self.P_LeachBaseOut = ifthenelse(self.P_Soil_Av_Sub <= self.P_min_Sub, 0, 0.00001 * self.DischargeOut * self.P_conc_in_leachate) # [Mg/ha] 0.00001 converts mg/L * L/m^2, i.e. mg/m^2, into Mg/ha
        # self.report(self.P_LeachBaseOut, "PLBaOut")
        # ---------------------------------------------------------------------
        # ------ Overflow and Surface Runoff  ---------------------------------
        # ---------------------------------------------------------------------
        self.Overflow = max(0, (self.TopWat + self.SubWat) - (self.TPVTop  + self.TPVSub) + self.PercoLat - self.Percolation - self.PixelLateral + self.LossDischarge - self.SubsoilWaterLoss - self.PixelDischarge) # [mm]
        self.Overflow_Cum = self.Overflow_Cum + self.Overflow
        # self.report(self.Overflow_Cum, "OverC")
        self.PixelRunoff = max(0, self.Hortonian + self.Overflow - self.SurfaceStorage)
        # self.report(self.PixelRunoff, "pixRO")
        self.PixelRunoff_Cum = self.PixelRunoff_Cum + self.PixelRunoff
        # self.report(self.PixelRunoff_Cum, "PixRO_C")
        self.RunoffPatch = max(0, cover(self.PixelRunoff, areaaverage(self.PixelRunoff, self.AreaMap))) # [mm/d]
        self.PotInf = ifthenelse(pcror(self.SatDeficit == 0, self.InfCumPrev == 0), scalar(0),
        ifthenelse(self.TopSDepth > 0,
        max(0, min(self.TPVTop - self.TopWat, self.KsatTop * (1 + self.alpha/(exp(self.alpha * self.InfCumPrev/self.SatDeficit) - 1)))),
        max(0, min(self.TPVSub - self.SubWat, self.KsatSub * (1 + self.alpha/(exp(self.alpha * self.InfCumPrev/self.SatDeficit) - 1))))))
        # self.report(self.PotInf, "PotInf")
        self.PotDeep = ifthenelse(pcror(self.SatDeficit == 0, self.InfCumPrev == 0), scalar(0),
        max(0.01, min(self.KsatSub, self.TopWat - self.TPVTop + self.KsatTop * (1 + self.alpha/(exp(self.alpha * self.InfCumPrev/self.SatDeficit) - 1)), self.TPVSub - self.SubWat)))                            # [mm]
        # self.report(self.PotDeep, "PotDeep")
        self.Space = max(0, min(self.KsatTop, self.PotInf + self.PotDeep + self.SurfaceStorage - self.Infiltration - self.DeepInfiltration))          # [mm]
        # self.report(self.Space, "space")
        self.LandscapeRunoff_m3 = accuthresholdflux(self.LDD, self.RunoffPatch, max(0, self.Space)) * 0.001 * self.pixelsize/86400. # [m^3/s/pixel]
        self.LandscapeRunoff_mm = accuthresholdflux(self.LDD, self.RunoffPatch, max(0, self.Space)) # [mm]
        self.LandscapeRunoff_mm_Cum = self.LandscapeRunoff_mm_Cum + self.LandscapeRunoff_mm
        # self.report(self.LandscapeRunoff_mm_Cum, "LroffCum")
        self.LandscapeRunon_mm = ifthenelse(self.LDD_Endpoints == 1, 0, accuthresholdstate(self.LDD, self.RunoffPatch, max(0, self.Space)))   # [mm]
        self.LandscapeRunon_mm_Cum = self.LandscapeRunon_mm_Cum + self.LandscapeRunon_mm
        # self.report(self.LandscapeRunon_mm_Cum, "LronCum")
        self.TopWat = ifthenelse(self.TopSDepth <= 0, 0, ifthenelse((self.PotInf + self.PotDeep) <= 0, self.TopWat, self.TopWat + self.LandscapeRunon_mm * (self.PotInf/(self.PotInf + self.PotDeep)))) # [mm]
        # self.report(self.TopWat, "TopWat")
        self.TopWatT = self.TopWat
        # self.TopWatT.sample(scalar(self.TopWatT))
        self.SubWat = ifthenelse((self.PotInf + self.PotDeep) <= 0, self.SubWat, self.SubWat + self.LandscapeRunon_mm * (self.PotDeep/(self.PotInf + self.PotDeep))) # [mm]
        self.SubWatT = self.SubWat
        # self.report(self.SubWatT, "SubWat")
        # CheckWB = self.EffRain - self.Infiltration - self.DeepInfiltration - self.PixelRunoff
        # self.report(CheckWB, "checkwb")
        # ---------------------------------------------------------------------
        # ------ Catchment water balance  -------------------------------------
        # ---------------------------------------------------------------------
        # ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
        # ------ Lakes  -------------------------------------------------------
        # ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
        # ------ LUCIA PLANT  --------------------------------------------------
        # ---------------------------------------------------------------------
        # ------ Mineral and plant available nutrient stocks  -----------------
        # ---------------------------------------------------------------------
        self.N_Soil_Av_Top = ifthenelse(self.TopSDepth == 0, 0, (max(0, self.TopSDepth - self.SoilLoss))/self.TopSDepth * (max(0, self.N_Soil_Av_Top + self.N_MinImm_Top + self.NFix + self.N_atmo + self.N_Ash +
        self.N_FertiliserApplication1 + self.N_FertiliserApplication2 + self.N_FertiliserApplication3 + self.N_FertiliserApplication4 + self.N_FertiliserApplication5 + self.N_FertiliserApplication6
        - self.N_LeachTopSub + self.N_LeachLatInTop - self.N_LeachLatOutTop - self.N2Air - self.N_PlantUptake_Top - self.Sed_N_av_PixTop + self.N_depos_runon))) # [Mg/ha]
        # self.report(self.N_Soil_Av_Top, "NSoilAvT")
        self.N_PlantAvTop = ifthenelse(pcror(self.TopSDepth == 0, self.VegPer == 0), 0, self.N_Soil_Av_Top * min(self.TopSDepth, self.RootingDepth)/(self.TopSDepth))
        # self.report(self.N_PlantAvTop, "NPlavT")
        self.N_Soil_Av_Sub = max(0, self.N_Soil_Av_Sub + self.N_MinImm_Sub + self.N_LeachTopSub + self.N_LeachLatInSub - self.N_LeachVertOutSub - self.N_LeachLatOutSub - self.N_PlantUptake_Sub - self.Sed_N_av_PixSub) # [Mg/ha]
        # self.report(self.N_Soil_Av_Sub, "NSoilAvS")

        self.N_PlantAvSub = ifthenelse(self.VegPer == 0, 0, self.N_Soil_Av_Sub * max(0, (self.RootingDepth - self.TopSDepth)/(self.SubSDepth))) # [Mg/ha]
        # self.report(self.N_PlantAvSub, "NPlavS")

        self.N_Soil_Av = self.N_Soil_Av_Top + self.N_Soil_Av_Sub # [Mg/ha]
        # self.report(self.N_Soil_Av, "NSoilAv")
        self.N_PlantAvStocks = self.N_PlantAvTop + self.N_PlantAvSub # [Mg/ha]
        # self.report(self.N_PlantAvStocks, "NPlaAv")

        self.P_Soil_Av_Top = ifthenelse(self.TopSDepth == 0, 0, (max(0, self.TopSDepth - self.SoilLoss))/self.TopSDepth * max(self.P_min_Top, self.P_Soil_Av_Top + self.P_MinImm_Top + self.P_Ash +  self.P_FertiliserApplication1 + self.P_FertiliserApplication2 + self.P_FertiliserApplication3 + self.P_FertiliserApplication4 + self.P_FertiliserApplication5 + self.P_FertiliserApplication6
        - self.P2Air -  self.P_PlantUptake_Top - self.P_LeachTopSub + self.P_LeachLatIn - self.P_LeachLatOut - self.Sed_P_av_PixTop + self.P_depos_runon))
        # self.report(self.P_Soil_Av_Top, "psoilavt")

        self.P_Soil_Av_Sub = max(self.P_min_Sub, self.P_Soil_Av_Sub + self.P_MinImm_Sub - self.P_PlantUptake_Sub - self.P_LeachSubOut + self.P_LeachTopSub + self.P_LeachBaseIn - self.P_LeachBaseOut + self.P_Release_Parent - self.Sed_P_av_PixSub) # [Mg/ha]
        # self.report(self.P_Soil_Av_Sub, "psoilavs")

        self.P_Soil_Av = self.P_Soil_Av_Top + self.P_Soil_Av_Sub # [Mg/ha]
        # self.report(self.P_Soil_Av, "PSoilAv")
        # ------ P sorption and desorption  -----------------------------------------------
        self.P_Desorp_TopWat = ifthenelse(self.TPVTop > 0, min(1, 1.03 - exp( - 4 * self.TopWat/self.TPVTop)), 0) # []
        self.P_Desorp_pH_Top = min(1, max(0, 1 - ifthenelse(self.pH_Top < 5.5, 0.6 + 0.27 * (self.pH_Top - 4), ifthenelse(self.pH_Top > 6.5, 1 - 0.4 * (self.pH_Top - 6.5), 1)))) # []
        self.P_Desorption_Top = 0.1 * (ifthenelse(self.P_Soil_Av_Top <= self.P_min_Top, self.P_Desorp_pH_Top * self.P_Desorp_Scaling ** self.P_Desorp_TopWat, self.P_Desorp_Scaling * self.P_Desorp_pH_Top * (1/self.P_Soil_Av_Top) ** self.P_Desorp_TopWat)) # S14 [Mg/ha/timestep]
        # self.report(self.P_Desorption_Top, "PDesT")
        self.P_Sorption_Top = 0.1 * self.P_Sorp_Alox_Top * self.P_Soil_Av_Top ** self.P_Sorp_Clay_Top # [Mg/ha/timestep]
        # self.report(self.P_Sorption_Top, "PSorpT")

        self.P_Desorp_SubWat = 1.03 - exp( - 4 * self.SubWat/self.TPVSub) # []

        self.P_Desorp_pH_Sub = ifthenelse(self.pH_Sub < 5.5, 0.6 + 0.27 * (self.pH_Sub - 4), ifthenelse(self.pH_Sub > 6.5, 1 - 0.4 * (self.pH_Sub - 6.5), 1)) # []
        self.P_Desorption_Sub = 0.1 * (ifthenelse(self.P_Soil_Av_Sub <= self.P_min_Sub, self.P_Desorp_pH_Sub * self.P_Desorp_Scaling ** self.P_Desorp_SubWat, self.P_Desorp_Scaling * self.P_Desorp_pH_Sub * (1/self.P_Soil_Av_Sub) ** self.P_Desorp_SubWat)) # [Mg/ha/timestep]
        # self.report(self.P_Desorption_Sub, "PDesS")
        self.P_Sorption_Sub = 0.1 * self.P_Sorp_Alox_Sub * self.P_Soil_Av_Sub ** self.P_Sorp_Clay_Sub # [Mg/ha/timestep]
        # self.report(self.P_Sorption_Sub, "PSorpS")

        # ------ P update  -----------------------------------------------

        self.P_Soil_Av_Top = max(self.P_min_Top, self.P_Soil_Av_Top - self.P_Sorption_Top + self.P_Desorption_Top) # [Mg/ha]
        self.P_Soil_Stable_Top = self.P_Soil_Stable_Top + self.P_Sorption_Top - self.P_Desorption_Top # [Mg/ha]
        # self.report(self.P_Soil_Stable_Top, "PStabT")
        self.P_Soil_Av_Sub = max(self.P_min_Sub, self.P_Soil_Av_Sub - self.P_Sorption_Sub + self.P_Desorption_Sub) # [Mg/ha]
        self.P_Soil_Stable_Sub = self.P_Soil_Stable_Sub + self.P_Sorption_Sub - self.P_Desorption_Sub # [Mg/ha]
        # self.report(self.P_Soil_Stable_Sub, "PStabS")
        self.P_PlantAvTop = ifthenelse(pcror(self.TopSDepth == 0, self.VegPer == 0), 0, self.P_Soil_Av_Top * min(self.TopSDepth, self.RootingDepth)/(self.TopSDepth)) # [Mg/ha]
        self.P_PlantAvSub = ifthenelse(self.VegPer == 0, 0, self.P_Soil_Av_Sub * max(0, (self.RootingDepth - self.TopSDepth)/(self.SubSDepth))) # [Mg/ha]
        self.P_PlantAvStocks = self.P_PlantAvTop + self.P_PlantAvSub # [Mg/ha]
        # self.report(self.P_PlantAvStocks, "PPlAvSt")
        # --------------------------------------------------------------------
        self.K_Soil_Av_Top = ifthenelse(self.TopSDepth == 0, 0, (max(0, self.TopSDepth - self.SoilLoss))/self.TopSDepth * max(0, self.K_Soil_Av_Top + self.K_min_Top + self.K_Ash +
        self.K_FertiliserApplication1 + self.K_FertiliserApplication2 + self.K_FertiliserApplication3 + self.K_FertiliserApplication4 + self.K_FertiliserApplication5 + self.K_FertiliserApplication6
        - self.K2Air - self.K_PlantUptake_Top - self.Sed_K_av_PixTop + self.K_depos_runon))
        # self.report(self.K_Soil_Av_Top, "ksoilavt")
        self.K_PlantAvTop = ifthenelse(pcror(self.TopSDepth == 0, self.VegPer == 0), 0, self.K_Soil_Av_Top * min(self.TopSDepth, self.RootingDepth)/(self.TopSDepth)) # [Mg/ha]

        self.K_Soil_Av_Sub = max(0, self.K_Soil_Av_Sub + self.K_min_Sub - self.K_PlantUptake_Sub + self.K_Release_Parent - self.Sed_K_av_PixSub) # [Mg/ha]
        # self.report(self.K_Soil_Av_Sub, "ksoilavs")
        self.K_PlantAvSub = ifthenelse(self.VegPer == 0, 0, self.K_Soil_Av_Sub * max(0, (self.RootingDepth - self.TopSDepth)/(self.SubSDepth)))

        self.K_Soil_Av = self.K_Soil_Av_Top + self.K_Soil_Av_Sub
        self.K_PlantAvStocks = self.K_PlantAvTop + self.K_PlantAvSub
        # self.report(self.K_PlantAvStocks, "KPlavSt")
        # ---------------------------------------------------------------------
        # ------ Development D  -----------------------------------------------
        # ---------------------------------------------------------------------
        # ------ Temperature sums  -----------------------------------------------
        self.dTcum = ifthenelse(self.T < self.TDbase, 0, self.T - self.TDbase)                      # [degreedays]
        self.dTcum = ifthenelse(self.T > self.TDmax1, self.TDmax1 - self.TDbase, self.dTcum)            # [degreedays]
        self.dTcum = ifthenelse(self.T > self.TDmax2, 0, self.dTcum)                         # [degreedays]
        self.Tcum = ifthenelse(self.VegPer == 0, 0, self.Tcum + self.dTcum)                     # [degreedays]
        self.Tcum = ifthenelse(pcrand(self.Annual == 0, boolean(self.SetBack) == 1), self.DD2Flower, self.Tcum)
        # self.report(self.Tcum, "TcumThr")
        self.D = ifthenelse(self.VegPer == 0, 0, ifthenelse(self.Annual != 0, ifthenelse(self.Tcum <= self.DD2Flower, self.Tcum/self.DD2Flower, 1 + (self.Tcum - self.DD2Flower)/(self.DD2Harvest - self.DD2Flower)),
        ifthenelse(self.PlantAge < self.Day1stFlower, min(1, self.Tcum/self.DD2Flower), ifthenelse(self.Tcum < self.DD2Flower, self.Tcum/self.DD2Flower, 1 + (self.Tcum - self.DD2Flower)/(self.DD2Harvest - self.DD2Flower)))))                                                                                        # perennials
        self.Yield = ifthenelse(self.D >= 2, self.Wso, 0)               # [Mg/ha]
        # Set back on PlantingDay1 instead of (previously) JulianDay 1. This change was necessary to allow for flexible decisionDay and dataExchangeDay with coupled models
        self.YieldCum = ifthenelse(self.JulianDay == self.PlantingDay1, 0, self.YieldCum + self.Yield)

        self.report(self.YieldCum, self.yld_pref)
        self.LastYield = self.Yield

        # report yields of first and second crop for coupling with MP-MAS
        if self.SecondCrop_On == 1:
            # Detect, whether second crop is planted today ----------------------------------------------------------
            self.SecondCropDetector = ifthenelse(self.JulianDay == self.PlantingDay2, scalar(1), 0)
            # self.report(self.SecondCropDetector, "secdec")
            if mapmaximum(self.SecondCropDetector) > 0:
                # Report yield of the first crop in the yearly rotation. PlantPlant assures that the first crop has been harvested. Planting the 2nd crop only occurs once the field has been cleared of the first.
                # Note that perennials do not appear in first yield and second yield, but only in YieldCum
                self.FirstYield = ifthenelse(self.JulianDay == self.PlantingDay1, scalar(0), self.FirstYield)
                self.FirstYield = ifthenelse(pcrand(self.JulianDay == self.PlantingDay2, self.PlantPlant == 1), self.YieldCum, self.FirstYield)
                # self.report(self.FirstYield, "firYld")
                self.SecondYield = ifthenelse(self.PlantingDay2 > 0, max(0, self.YieldCum - self.FirstYield), 0)
                # self.report(self.SecondYield, "secYld")
            if self.isMPMAS():
                if self.JulianDay == self.dataExchangeDay:
                    self.FirstYieldMPMAS = self.YieldCum - self.FirstYield
                    self.report(self.FirstYieldMPMAS, "firYMAS")
                    # On the day of data exchange with the coupled model, report the yield of the second crop in the yearly rotation
                    self.SecondYieldMPMAS = ifthenelse(self.PlantingDay2 > 0, max(0, self.YieldCum - self.FirstYield), 0)
                    self.report(self.SecondYieldMPMAS, "secYMAS")

        self.SetBack = ifthenelse(pcrand(self.Annual == 0, self.D > 2), boolean(1), 0)
        self.D = ifthenelse(self.Annual == 0, ifthenelse(self.SetBack == 1, 1, self.D), min(2, self.D))
        # self.report(self.D, "D")    #
        # ---------------------------------------------------------------------
        # ------ Assimilation and Dry Matter Production  ----------------------
        # ---------------------------------------------------------------------
        # ------ Meteorology  -----------------------------------------------
        self.declin = 0.409 * sin(2 * self.PI * self.JulianDay/365. - 1.39)          # [rad] solar self.declination
        self.omega = scalar(acos( - tan(self.lat) * tan(self.declin)))         # [rad] self.omega  =  sunset hour angle
        self.DayLength = (24/self.PI) * self.omega  # [h]
        self.SolarConstant = 1370 * (1 + 0.033 * cos(2 * self.PI * self.JulianDay/365))   # [W m^ - 2]
        self.sinld = sin(self.lat) * sin(self.declin) # []
        self.cosld = cos(self.lat) * cos(self.declin) # []
        self.AOB = ifthenelse(self.cosld == 0, 0, self.sinld/self.cosld) # []
        self.dsinbeta = 3600 * (self.DayLength * self.sinld + 24 * self.cosld * sqrt(1 - self.AOB ** 2)/self.PI)  # [s]
        self.dsinbeta_corr = 3600 * (self.DayLength * (self.sinld + 0.4 * (self.sinld ** 2 + self.cosld ** 2 * 0.5)) +       # [s]
        12 * self.cosld * (2 + 3 * 0.4 * self.sinld) * sqrt(1 - self.AOB ** 2)/self.PI)
        self.ExtraterrRad = self.SolarConstant * self.dsinbeta # [J m^ - 2 d^ - 1] Daily extra - terrestrial radiation (Angot)
        self.AtmosTransmission = ifthenelse(self.ExtraterrRad == 0, 0, self.GlobalRad * 86400/self.ExtraterrRad)   # self.GlobalRad in []
        self.DiffFrac = ifthenelse(self.AtmosTransmission > 0.75, 0.23,   # [] Fraction of diffuse irradiation in global radiation
        ifthenelse(pcrand(self.AtmosTransmission <= 0.75, self.AtmosTransmission > 0.35), 1.33 - 1.46 * self.AtmosTransmission,
        ifthenelse(pcrand(self.AtmosTransmission <= 0.35, self.AtmosTransmission > 0.07), 1 - 2.3 * (self.AtmosTransmission - 0.07) ** 2, 1)))  # []
        self.DiffPerpend = self.DiffFrac * self.AtmosTransmission * 0.5 * self.SolarConstant # [W m^ - 2] WOFOST: DiffPP. Diffuse irradiation perpendicular to direction of light
        # ------ Gaussian integration over different day times (sun angles)
        self.Hour1 = 12 + 0.5 * self.DayLength * 0.1127017
        self.Hour2 = 12 + 0.5 * self.DayLength * 0.5
        self.Hour3 = 12 + 0.5 * self.DayLength * 0.8872983

        self.sinbeta1 = max(0, self.sinld + self.cosld * cos(2 * self.PI * (self.Hour1 + 12)/24.)) # [] sine of solar elevation during certain daytime
        self.sinbeta2 = max(0, self.sinld + self.cosld * cos(2 * self.PI * (self.Hour2 + 12)/24.))
        self.sinbeta3 = max(0, self.sinld + self.cosld * cos(2 * self.PI * (self.Hour3 + 12)/24.))
        self.PAR1 = ifthenelse(self.dsinbeta_corr == 0, 0, 0.5 * self.GlobalRad * 86400 * self.sinbeta1 * (1 + 0.4 * self.sinbeta1)/self.dsinbeta_corr)  # [W m^ - 2]
        self.PAR2 = ifthenelse(self.dsinbeta_corr == 0, 0, 0.5 * self.GlobalRad * 86400 * self.sinbeta2 * (1 + 0.4 * self.sinbeta2)/self.dsinbeta_corr)
        self.PAR3 = ifthenelse(self.dsinbeta_corr == 0, 0, 0.5 * self.GlobalRad * 86400 * self.sinbeta3 * (1 + 0.4 * self.sinbeta3)/self.dsinbeta_corr)
        # ------ Splitting into diffuse and direct for later canopy differentiation
        # ------ Diffuse sky light, with incidence under various angles
        self.PARdiffuse1 = min(self.PAR1, self.sinbeta1 * self.DiffPerpend)   # [W m^ - 2] Empirical function
        self.PARdiffuse2 = min(self.PAR2, self.sinbeta2 * self.DiffPerpend)
        self.PARdiffuse3 = min(self.PAR3, self.sinbeta3 * self.DiffPerpend)

        # ------ Direct sunlight, with an angle of incidence equal to the solar self.declination

        self.PARdirect1 = self.PAR1 - self.PARdiffuse1                                 # [W m^ - 2]
        self.PARdirect2 = self.PAR2 - self.PARdiffuse2
        self.PARdirect3 = self.PAR3 - self.PARdiffuse3

        self.PARdiffuse = self.PARdiffuse1 * 0.2777778 + self.PARdiffuse2 * 0.4444444 + self.PARdiffuse3 * 0.2777778  # [W m^ - 2]
        # Tag 5 extrem niedrig (0.8, sonst ca 40)
        self.PARdirect = self.PARdirect1 * 0.2777778 + self.PARdirect2 * 0.4444444 + self.PARdirect3 * 0.2777778     # [W m^ - 2]
        # self.report(self.PARdirect, "PARdir")
        self.ReflHorLeaf = ifthenelse(self.AlbedoPlant >= 1, 0, (1 - sqrt(1 - self.AlbedoPlant))/(1. + sqrt(1 - self.AlbedoPlant)))  # [] Reflection of a horizontal leaf
        # self.report(self.ReflHorLeaf, "refholea")
        self.ReflSpherCan1 = ifthenelse(1.6 * self.sinbeta1 ==  - 1, 0, self.ReflHorLeaf * 2/(1 + 1.6 * self.sinbeta1))    # [] Reflection of a spherical canopy
        self.ReflSpherCan2 = ifthenelse(1.6 * self.sinbeta1 ==  - 1, 0, self.ReflHorLeaf * 2/(1 + 1.6 * self.sinbeta2))    # self.dsinbeta_corr instead of sinbeta  -  OK?
        self.ReflSpherCan3 = ifthenelse(1.6 * self.sinbeta1 ==  - 1, 0, self.ReflHorLeaf * 2/(1 + 1.6 * self.sinbeta3))

        self.ReflSpherCan = self.ReflSpherCan1 * 0.2777778 + self.ReflSpherCan2 * 0.4444444 + self.ReflSpherCan3 * 0.2777778
        # self.report(self.ReflSpherCan, "ReflSph")
        k_diff = 0.72                       # []
        k_dirblack = 0.6
        self.k_dirtotal = k_dirblack * sqrt(1 - self.AlbedoPlant)                   # []
        # self.report(self.k_dirtotal, "kDirtot") # stimmt
        # ------ Gaussian integration over canopy
        self.LAI1 = self.LAItot * 0.1127017                       # []
        self.LAI2 = self.LAItot * 0.5
        # self.report(self.LAI2, "lai2")
        self.LAI3 = self.LAItot * 0.8872983

        self.DiffPARAbsorbed1 = (1 - self.ReflSpherCan) * self.PARdiffuse * k_diff * exp( - k_diff * self.LAI1)    # [J m^ - 2 s^ - 1]  =  [W m^ - 2]
        self.DiffPARAbsorbed2 = (1 - self.ReflSpherCan) * self.PARdiffuse * k_diff * exp( - k_diff * self.LAI2)
        self.DiffPARAbsorbed3 = (1 - self.ReflSpherCan) * self.PARdiffuse * k_diff * exp( - k_diff * self.LAI3)
        # self.report(self.DiffPARAbsorbed2, "diff2par")

        self.DirOrigAbsPAR1 = (1 - self.ReflSpherCan) * self.PARdirect * self.k_dirtotal * exp( - self.k_dirtotal * self.LAI1)   # [J m^ - 2 s^ - 1]  =  [W m^ - 2]
        self.DirOrigAbsPAR2 = (1 - self.ReflSpherCan) * self.PARdirect * self.k_dirtotal * exp( - self.k_dirtotal * self.LAI2)
        self.DirOrigAbsPAR3 = (1 - self.ReflSpherCan) * self.PARdirect * self.k_dirtotal * exp( - self.k_dirtotal * self.LAI3)
        # self.report(self.DirOrigAbsPAR2, "dirorg")

        self.DirLightAbsPAR1 = (1 - self.AlbedoPlant) * self.PARdirect * k_dirblack * exp( - k_dirblack * self.LAI1)   # [W m^ - 2]
        self.DirLightAbsPAR2 = (1 - self.AlbedoPlant) * self.PARdirect * k_dirblack * exp( - k_dirblack * self.LAI2)
        self.DirLightAbsPAR3 = (1 - self.AlbedoPlant) * self.PARdirect * k_dirblack * exp( - k_dirblack * self.LAI3)
        # self.report(self.DirLightAbsPAR2, "dirlight")

        self.TotShadedLeafAbsPAR1 = self.DiffPARAbsorbed1 + self.DirOrigAbsPAR1 - self.DirLightAbsPAR1          # [W m^ - 2]
        self.TotShadedLeafAbsPAR2 = self.DiffPARAbsorbed2 + self.DirOrigAbsPAR2 - self.DirLightAbsPAR2
        self.TotShadedLeafAbsPAR3 = self.DiffPARAbsorbed3 + self.DirOrigAbsPAR3 - self.DirLightAbsPAR3
        # self.report(self.TotShadedLeafAbsPAR3, "absShad")
        # ------ From here on everything is in [Mg/ha]  -----------------------------------------------
        self.TempAdjFactor = ifthenelse(self.T < self.TDbase, 0, ifthenelse(self.T < self.Toptlow, 1/(self.Toptlow - self.TDbase) * (self.T - self.TDbase), ifthenelse(self.T <= self.TDmax1, 1, (1 - 0.5/(self.TDmax2 - self.TDmax1) * (self.T - self.TDmax1)))))

        self.AMD = 0.001 * self.TempAdjFactor * 30/44. * ifthenelse(self.D <= self.AMD_D1, self.AMD_P1,                             # [MgCH2O ha - 1 h - 1]
        ifthenelse(self.D >= self.AMD_D2, self.AMD_P2,
        (self.AMD_P2 - self.AMD_P1)/(self.AMD_D2 - self.AMD_D1) * self.D + (self.AMD_P1 - (self.AMD_P2 - self.AMD_P1)/(self.AMD_D2 - self.AMD_D1) * self.AMD_D1)))
        # self.report(self.AMD, "amd")

        #!# Sollte artspezuifisch und user-definiert sein
        LUEshaded = 0.0005 # [(Mg ha^ - 1 h^ - 1)/(W m^ - 2)]
        LUEsun = 0.0004 # [(Mg ha^ - 1 h^ - 1)/(W m^ - 2)]

        self.AssimShaded1 = self.AMD * (1 - exp( - self.TotShadedLeafAbsPAR1 * LUEshaded/max(0.002, self.AMD)))  # [MgCH2O ha - 1 h - 1]
        self.AssimShaded2 = self.AMD * (1 - exp( - self.TotShadedLeafAbsPAR2 * LUEshaded/max(0.002, self.AMD)))
        self.AssimShaded3 = self.AMD * (1 - exp( - self.TotShadedLeafAbsPAR3 * LUEshaded/max(0.002, self.AMD)))
        # self.report(self.AssimShaded3, "assShad")
        self.AbsorpSunLeaf1 = ifthenelse(self.sinbeta1 == 0, 0, (1 - self.AlbedoPlant) * self.PARdirect/self.sinbeta1)  # [W m^ - 2]
        self.AbsorpSunLeaf2 = ifthenelse(self.sinbeta2 == 0, 0, (1 - self.AlbedoPlant) * self.PARdirect/self.sinbeta2)
        self.AbsorpSunLeaf3 = ifthenelse(self.sinbeta3 == 0, 0, (1 - self.AlbedoPlant) * self.PARdirect/self.sinbeta3)
        # self.report(self.AbsorpSunLeaf3, "absSun")
        # ------ Integration of canopy top over different sun angles
        self.AssimSunLeaf1 = ifthenelse(pcror(self.AbsorpSunLeaf1 <= 0, LUEsun == 0), self.AssimShaded1,          # [MgCH2O ha - 1 h - 1]
        self.AMD * (1 - (self.AMD - self.AssimShaded1) * (1 - exp( - self.AbsorpSunLeaf1 * LUEsun/max(0.002, self.AMD)))/(LUEsun * self.AbsorpSunLeaf1)))
        self.AssimSunLeaf2 = ifthenelse(pcror(self.AbsorpSunLeaf2 <= 0, LUEsun == 0), self.AssimShaded2,
        self.AMD * (1 - (self.AMD - self.AssimShaded2) * (1 - exp( - self.AbsorpSunLeaf2 * LUEsun/max(0.002, self.AMD)))/(LUEsun * self.AbsorpSunLeaf2)))
        self.AssimSunLeaf3 = ifthenelse(pcror(self.AbsorpSunLeaf3 <= 0, LUEsun == 0), self.AssimShaded3,
        self.AMD * (1 - (self.AMD - self.AssimShaded3) * (1 - exp( - self.AbsorpSunLeaf3 * LUEsun/max(0.002, self.AMD)))/(LUEsun * self.AbsorpSunLeaf3)))
        # self.report(self.AssimSunLeaf3, "assSun")
        self.FracSunLeaves1 = exp( - k_dirblack * self.LAI1)     # []
        self.FracSunLeaves2 = exp( - k_dirblack * self.LAI2)
        self.FracSunLeaves3 = exp( - k_dirblack * self.LAI3)

        self.AssimLayer1 = self.FracSunLeaves1 * self.AssimSunLeaf1 + (1 - self.FracSunLeaves1) * self.AssimShaded1    # [MgCH2O ha - 1 h - 1]
        # self.report(self.AssimLayer1, "ass1lay")
        self.AssimLayer2 = self.FracSunLeaves2 * self.AssimSunLeaf2 + (1 - self.FracSunLeaves2) * self.AssimShaded2
        # self.report(self.AssimLayer2, "ass2lay")
        self.AssimLayer3 = self.FracSunLeaves3 * self.AssimSunLeaf3 + (1 - self.FracSunLeaves3) * self.AssimShaded3
        # self.report(self.AssimLayer3, "ass3lay")
        self.CanopyGrossAssim = (self.AssimLayer1 * 0.2777778 + self.AssimLayer2 * 0.4444444 + self.AssimLayer3 * 0.2777778) * self.LAItot * self.CrownCoverAreaFraction  # [MgCH2O ha - 1 h - 1] #GC adjusted by area occupied by plant canopy
        # self.report(self.CanopyGrossAssim, "CanGrAs")
        self.DailyCanopyGrossAssim = ifthenelse(pcrand(self.D > 0, self.D <= 2), self.CanopyGrossAssim * self.DayLength, 0)   # [MgCH2O/ha/d]
        # ------ Water stress and respiration  -----------------------------------------------
        self.WaterStress = ifthenelse(self.VegPer != 1, 1, ifthenelse(self.WaterLimit > 0, self.WaterLimit, ifthenelse(self.TranspPot == 0, 1, max(0.01, min(1, self.TranspAct/self.TranspPot)))))  # [] 1  =  no stress
        self.WatAdjAssim = ifthenelse(pcrand(self.T >= self.TDbase, self.T <= self.TDmax2), self.WaterStress * self.DailyCanopyGrossAssim, 0)
        # self.report(self.WatAdjAssim, "WatAdj")
        # ---------------------------------------------------------------------
        # -- Maintenance respiration, net assimilation, conversion to biomass  --
        # ---------------------------------------------------------------------
        self.RespTemp = self.Q10 ** ((self.T - 25)/10.)    # []
        self.MaintRespirationShoot = min(self.WatAdjAssim, self.MaintRespCoeff * (1.25 * self.Wlv + 0.01 * self.Wst + 0.25 * self.Wso) * self.RespTemp)  # [MgCH2O/day/ha]
        # self.MaintRespirationRoot = min(self.WatAdjAssim, self.MaintRespCoeff * 0.5 * self.Wrt * self.RespTemp)  # [MgCH2O/day/ha]
        #GC - kann durch Aufaddieren der min(self.WatAdjAssim die Atmung nicht insgesamt hÃ¶her als Assimilation werden? Sollte das nicht geschehen kÃ¶nnen?
        self.MaintRespirationRoot = min(self.WatAdjAssim, self.MaintRespCoeff * (0.5 * self.Wrtfine + 0.01 * self.Wrtcoarse) * self.RespTemp)  # [MgCH2O/day/ha] #GC - gibt es eine Referenz fÃ¼r diese GrÃ¶ÃŸen?
        self.MaintRespiration = self.MaintRespirationShoot + self.MaintRespirationRoot
        self.MaintRespirationLeaves = min(self.WatAdjAssim, self.MaintRespCoeff * 1.25 * self.Wlv * self.RespTemp * 0.68)                # [MgDM/day/ha]
        self.MaintRespirationStem = min(self.WatAdjAssim, self.MaintRespCoeffStem * self.Wst * exp(-0.003 * self.Wst) * self.RespTemp * 0.68)   # [MgDM/day/ha]
        self.MaintRespirationStorage = min(self.WatAdjAssim, self.MaintRespCoeff * 0.25 * self.Wso * self.RespTemp * 0.68)               # [MgDM/day/ha]
        self.MaintRespirationRootfine = min(self.WatAdjAssim, self.MaintRespCoeff * 0.5 * self.Wrtfine * self.RespTemp * 0.68)           # [MgDM/day/ha]
        #?! Derived from Wst, not Wrt?
        self.MaintRespirationRootcoarse = min(self.WatAdjAssim, self.MaintRespCoeffStem * self.Wrtcoarse * exp(-0.003 * self.Wst) * self.RespTemp * 0.68)  # [MgDM/day/ha] decreasing proportional maint.resp. due to dead wood with increasing stem biomass
        self.MaintRespirationRoot = ifthenelse(self.Plantation_Switch == 1, self.MaintRespirationRootfine + self.MaintRespirationRootcoarse, self.MaintRespirationRoot)
        self.MaintRespirationShoot = ifthenelse(self.Plantation_Switch == 1, self.MaintRespirationLeaves + self.MaintRespirationStem + self.MaintRespirationStorage, self.MaintRespirationShoot)
        #?! Redundant, because same for all, not only plantation?
        self.MaintRespiration = ifthenelse(self.Plantation_Switch == 1, self.MaintRespirationShoot + self.MaintRespirationRoot, self.MaintRespiration)
        self.NetAssim = self.WatAdjAssim - self.MaintRespiration          # [MgDM/d/ha]
        self.dWpot = ifthenelse(self.VegPer != 1, 0, max(0, 0.68 * self.NetAssim))   # [MgDM/d/ha]
        self.dWpotAssim = ifthenelse(self.VegPer != 1, 0, max(0, 0.68 * self.WatAdjAssim))   # [MgDM/day/ha] 0.68 conversion to DM e.g. 32% assimilation respiration loss
        # self.report(self.dWpot, "dWpot")
        # self.dWpot = if(self.VegPer != 1, 0, max(0, min(10 * self.TranspAct/self.WUE, 0.68 * self.NetAssim)))   # [MgDM/d/ha], limiting factor self.TranspAct/self.WUE in mm/(l/kg) = (10000l/ha)/(l/0.001Mg) = 10 * Mg/ha, WUE bezieht sich auf Biomasse nicht CH2O, daher an dieser Stelle
        # ---------------------------------------------------------------------
        # ------ Biomass partitioning and potential growth rates  -------------
        # ---------------------------------------------------------------------
        self.RootRatio = ifthenelse(self.D <= self.PRT_D1, self.PRT_P1, ifthenelse(self.D >= self.PRT_D2, self.PRT_P2,
        (self.PRT_P2 - self.PRT_P1)/(self.PRT_D2 - self.PRT_D1) * self.D + (self.PRT_P1 - (self.PRT_P2 - self.PRT_P1)/(self.PRT_D2 - self.PRT_D1) * self.PRT_D1)))
        # self.report(self.RootRatio, "rootrat")
        self.ShootRatio = 1 - self.RootRatio
        # self.report(self.ShootRatio, "shootrat")

        self.LeafRatio = ifthenelse(self.D <= self.PLV_D1, self.PLV_P1, ifthenelse(self.D >= self.PLV_D2, self.PLV_P2,
        (self.PLV_P2 - self.PLV_P1)/(self.PLV_D2 - self.PLV_D1) * self.D + (self.PLV_P1 - (self.PLV_P2 - self.PLV_P1)/(self.PLV_D2 - self.PLV_D1) * self.PLV_D1)))
        # self.report(self.LeafRatio, "leafrat")
        self.HarvAllRatio = ifthenelse(self.D <= self.PSO_D1, self.PSO_P1, ifthenelse(self.D >= self.PSO_D2, self.PSO_P2,
        (self.PSO_P2 - self.PSO_P1)/(self.PSO_D2 - self.PSO_D1) * self.D + (self.PSO_P1 - (self.PSO_P2 - self.PSO_P1)/(self.PSO_D2 - self.PSO_D1) * self.PSO_D1)))
        # self.report(self.HarvAllRatio, "harvrat")
        self.StemRatio = 1 - self.LeafRatio - self.HarvAllRatio
        # self.report(self.StemRatio, "stemrat")
        self.dWrt = self.dWpot * self.RootRatio                                         # [MgDM/d/ha]
        self.dWrtcoarse = self.dWrt * self.RootcoarseProp  #GC
        self.dWrtfine = self.dWrt - self.dWrtcoarse   #GC
        self.dWShoot = self.dWpot * (1 - self.RootRatio)
        self.dWlv = self.dWShoot * self.LeafRatio                                       # [MgDM/d/ha]
        self.dWst = self.dWShoot * self.StemRatio                                       # [MgDM/d/ha]
        self.dWso = self.dWShoot * self.HarvAllRatio                                    # [MgDM/d/ha]
        #self.report(self.dWso, "dWso")

        # --- Growth for plantations only (to be unified for all plants) ---
        self.dWrt = ifthenelse(self.Plantation_Switch == 1, max(0, self.dWpotAssim * self.RootRatio - self.MaintRespirationRoot), self.dWrt)     # [MgDM/d/ha]
        self.dWrtfine = ifthenelse(self.Plantation_Switch == 1, max(0, self.dWpotAssim * self.RootRatio * (1 - self.RootcoarseProp) - self.MaintRespirationRootfine, (self.dWrt * (1 - self.RootcoarseProp))), self.dWrtfine)  # [MgDM/d/ha] giving preference to fine over coarse roots
        self.dWrtcoarse = ifthenelse(self.Plantation_Switch == 1, max(0, self.dWrt - self.dWrtfine), self.dWrtcoarse)
        self.dWShootAssim = ifthenelse(self.Plantation_Switch == 1, self.dWpotAssim * (1 - self.RootRatio), self.dWShoot)
        self.dWlv = ifthenelse(self.Plantation_Switch == 1, max(0, max(self.dWShootAssim * self.LeafRatio - self.MaintRespirationLeaves, (self.dWShootAssim - self.MaintRespirationShoot) * self.LeafRatio)), self.dWlv)  # [MgDM/d/ha] giving preference to leave over stem
        self.dWso = ifthenelse(self.Plantation_Switch == 1, max(0, self.dWShootAssim * self.HarvAllRatio - self.MaintRespirationStorage), self.dWso)             # [MgDM/d/ha]
        self.dWst = ifthenelse(self.Plantation_Switch == 1, max(0, self.dWShootAssim - self.MaintRespirationShoot - self.dWlv - self.dWso), self.dWst)                  # [MgDM/d/ha]

        # ------ Assigning root growth to horizons for later BD updates  ------------------------------
        self.dWrt_Top = ifthenelse(pcror(self.RootingDepth == 0, self.TopSDepth == 0), 0, self.dWrt * (self.TopSDepth/self.RootingDepth) ** 0.25) # [MgDM/d/ha] an empiric depth exponent
        self.dWrt_Sub = max(0, min(self.dWrt, self.dWrt - self.dWrt_Top)) # [MgDM/d/ha]
        self.dRootVol_Top = self.dWrt_Top/0.35 # [m^3/d/ha]
        self.dRootVol_Sub = self.dWrt_Sub/0.35 # [m^3/d/ha]
        #self.report(self.dRootVol_Sub, "dRVolS")
        # ---------------------------------------------------------------------
        # ------ Plant target concentrations at current development stage  ----
        # ---------------------------------------------------------------------
        self.NTar_lv = ifthenelse(self.D <= self.NTar_lvD1, self.NTar_lvP1, ifthenelse(self.D >= self.NTar_lvD2, self.NTar_lvP2,
        (self.NTar_lvP2 - self.NTar_lvP1)/(self.NTar_lvD2 - self.NTar_lvD1) * self.D + (self.NTar_lvP1 - (self.NTar_lvP2 - self.NTar_lvP1)/(self.NTar_lvD2 - self.NTar_lvD1) * self.NTar_lvD1)))
        # self.report(self.NTar_lv, "ntarlv")
        self.NTar_rt = ifthenelse(self.D <= self.NTar_rtD1, self.NTar_rtP1, ifthenelse(self.D >= self.NTar_rtD2, self.NTar_rtP2,
        (self.NTar_rtP2 - self.NTar_rtP1)/(self.NTar_rtD2 - self.NTar_rtD1) * self.D + (self.NTar_rtP1 - (self.NTar_rtP2 - self.NTar_rtP1)/(self.NTar_rtD2 - self.NTar_rtD1) * self.NTar_rtD1)))
        # self.report(self.NTar_rt, "ntarrt")
        self.NTar_st = ifthenelse(self.D <= self.NTar_stD1, self.NTar_stP1, ifthenelse(self.D >= self.NTar_stD2, self.NTar_stP2,
        (self.NTar_stP2 - self.NTar_stP1)/(self.NTar_stD2 - self.NTar_stD1) * self.D + (self.NTar_stP1 - (self.NTar_stP2 - self.NTar_stP1)/(self.NTar_stD2 - self.NTar_stD1) * self.NTar_stD1)))
        # self.report(self.NTar_st, "ntarst")
        self.NTar_so = ifthenelse(self.D <= self.NTar_soD1, self.NTar_soP1, ifthenelse(self.D >= self.NTar_soD2, self.NTar_soP2,
        (self.NTar_soP2 - self.NTar_soP1)/(self.NTar_soD2 - self.NTar_soD1) * self.D + (self.NTar_soP1 - (self.NTar_soP2 - self.NTar_soP1)/(self.NTar_soD2 - self.NTar_soD1) * self.NTar_soD1)))
        # self.report(self.NTar_so, "ntarso")

        self.PTar_lv = ifthenelse(self.D <= self.PTar_lvD1, self.PTar_lvP1, ifthenelse(self.D >= self.PTar_lvD2, self.PTar_lvP2,
        (self.PTar_lvP2 - self.PTar_lvP1)/(self.PTar_lvD2 - self.PTar_lvD1) * self.D + (self.PTar_lvP1 - (self.PTar_lvP2 - self.PTar_lvP1)/(self.PTar_lvD2 - self.PTar_lvD1) * self.PTar_lvD1)))
        # self.report(self.PTar_lv, "ptarlv")
        self.PTar_rt = ifthenelse(self.D <= self.PTar_rtD1, self.PTar_rtP1, ifthenelse(self.D >= self.PTar_rtD2, self.PTar_rtP2,
        (self.PTar_rtP2 - self.PTar_rtP1)/(self.PTar_rtD2 - self.PTar_rtD1) * self.D + (self.PTar_rtP1 - (self.PTar_rtP2 - self.PTar_rtP1)/(self.PTar_rtD2 - self.PTar_rtD1) * self.PTar_rtD1)))
        self.PTar_st = ifthenelse(self.D <= self.PTar_stD1, self.PTar_stP1, ifthenelse(self.D >= self.PTar_stD2, self.PTar_stP2,
        (self.PTar_stP2 - self.PTar_stP1)/(self.PTar_stD2 - self.PTar_stD1) * self.D + (self.PTar_stP1 - (self.PTar_stP2 - self.PTar_stP1)/(self.PTar_stD2 - self.PTar_stD1) * self.PTar_stD1)))
        self.PTar_so = ifthenelse(self.D <= self.PTar_soD1, self.PTar_soP1, ifthenelse(self.D >= self.PTar_soD2, self.PTar_soP2,
        (self.PTar_soP2 - self.PTar_soP1)/(self.PTar_soD2 - self.PTar_soD1) * self.D + (self.PTar_soP1 - (self.PTar_soP2 - self.PTar_soP1)/(self.PTar_soD2 - self.PTar_soD1) * self.PTar_soD1)))

        self.KTar_lv = ifthenelse(self.D <= self.KTar_lvD1, self.KTar_lvP1, ifthenelse(self.D >= self.KTar_lvD2, self.KTar_lvP2,
        (self.KTar_lvP2 - self.KTar_lvP1)/(self.KTar_lvD2 - self.KTar_lvD1) * self.D + (self.KTar_lvP1 - (self.KTar_lvP2 - self.KTar_lvP1)/(self.KTar_lvD2 - self.KTar_lvD1) * self.KTar_lvD1)))
        self.KTar_rt = ifthenelse(self.D <= self.KTar_rtD1, self.KTar_rtP1, ifthenelse(self.D >= self.KTar_rtD2, self.KTar_rtP2,
        (self.KTar_rtP2 - self.KTar_rtP1)/(self.KTar_rtD2 - self.KTar_rtD1) * self.D + (self.KTar_rtP1 - (self.KTar_rtP2 - self.KTar_rtP1)/(self.KTar_rtD2 - self.KTar_rtD1) * self.KTar_rtD1)))
        self.KTar_st = ifthenelse(self.D <= self.KTar_stD1, self.KTar_stP1, ifthenelse(self.D >= self.KTar_stD2, self.KTar_stP2,
        (self.KTar_stP2 - self.KTar_stP1)/(self.KTar_stD2 - self.KTar_stD1) * self.D + (self.KTar_stP1 - (self.KTar_stP2 - self.KTar_stP1)/(self.KTar_stD2 - self.KTar_stD1) * self.KTar_stD1)))
        self.KTar_so = ifthenelse(self.D <= self.KTar_soD1, self.KTar_soP1, ifthenelse(self.D >= self.KTar_soD2, self.KTar_soP2,
        (self.KTar_soP2 - self.KTar_soP1)/(self.KTar_soD2 - self.KTar_soD1) * self.D + (self.KTar_soP1 - (self.KTar_soP2 - self.KTar_soP1)/(self.KTar_soD2 - self.KTar_soD1) * self.KTar_soD1)))
        #self.report(self.KTar_so, "KTarSo") stimmt
        # ---------------------------------------------------------------------
        # ------ Plant growth as constrained by nutrients  --------------------
        # ---------------------------------------------------------------------
        self.N_Demand = max(0, self.NTar_lv * self.dWlv + self.NTar_st * self.dWst + self.NTar_so * self.dWso + self.NTar_rt * self.dWrtfine + self.NTar_st * self.dWrtcoarse)  # [Mg/ha/d]    #GC
        # self.report(self.N_Demand, "Ndemand")
        self.P_Demand = max(0, self.PTar_lv * self.dWlv + self.PTar_st * self.dWst + self.PTar_so * self.dWso + self.PTar_rt * self.dWrtfine + self.PTar_st * self.dWrtcoarse)  # [Mg/ha/d]    #GC
        # self.report(self.P_Demand, "Pdemand")
        self.K_Demand = max(0, self.KTar_lv * self.dWlv + self.KTar_st * self.dWst + self.KTar_so * self.dWso + self.KTar_rt * self.dWrtfine + self.KTar_st * self.dWrtcoarse)  # [Mg/ha/d]    #GC
        # self.report(self.K_Demand, "Kdemand")

        self.N_constraint = ifthenelse(self.N_Limit > 0, self.N_Limit,                  # [ ] 1  =  no stress
        ifthenelse(pcrand(self.PlantPlant != 1, self.N_Demand > 0), max(0, min(1., self.N_PlantAvStocks * self.CrownCoverAreaFraction/self.N_Demand)), 1))
        # self.report(self.N_constraint, "nconstr")
        self.P_constraint = ifthenelse(self.P_Limit > 0, self.P_Limit,                  # [ ] 1  =  no stress
        ifthenelse(pcrand(self.PlantPlant != 1, self.P_Demand > 0), max(0, min(1, self.P_PlantAvStocks * self.CrownCoverAreaFraction/self.P_Demand)), 1))
        # self.report(self.P_constraint, "pconstr")
        self.K_constraint = ifthenelse(self.K_Limit > 0, self.K_Limit,                  # [ ] 1  =  no stress
        ifthenelse(pcrand(self.PlantPlant != 1, self.K_Demand > 0), max(0, min(1, self.K_PlantAvStocks * self.CrownCoverAreaFraction/self.K_Demand)), 1))
        # self.report(self.K_constraint, "kconstr")
        self.NPK_MinConst = min(self.N_constraint, self.P_constraint, self.K_constraint)
        self.NPK_Const = max(0, min(1, self.NPK_MinConst))
        # self.report(self.NPK_MinConst, "NPKCons")
        self.dWact = self.dWpot * ifthenelse(self.NPK_Const >= 0.2, self.NPK_Const, 0)
        # self.report(self.dWact, "dwact")
        self.dWrt = self.dWact * self.RootRatio                                   # [MgDM/d/ha]
        self.dWrtcoarse = self.dWrt * self.RootcoarseProp  #GC
        self.dWrtfine = self.dWrt - self.dWrtcoarse     #GC
        self.dWlv = self.ShootRatio * self.dWact * self.LeafRatio                                   # [MgDM/d/ha]
        # self.report(self.dWlv, "dwlv")
        self.dWst = self.ShootRatio * self.dWact * self.StemRatio                                   # [MgDM/d/ha]
        self.dWso = self.ShootRatio * self.dWact * self.HarvAllRatio                           # [MgDM/d/ha]

        # Ab hier und Weed block #GC
        self.dWactAssim = ((self.dWpotAssim - self.MaintRespiration) * ifthenelse(self.NPK_Const >= 0.2, self.NPK_Const, 0)) + self.MaintRespiration
        self.dWrt = ifthenelse(self.Plantation_Switch == 1, max(0, self.dWactAssim * self.RootRatio - self.MaintRespirationRoot), self.dWrt)
        self.dWrtfine = ifthenelse(self.Plantation_Switch == 1, max(0, self.dWactAssim * self.RootRatio * (1 - self.RootcoarseProp) - self.MaintRespirationRootfine, self.dWrt * (1 - self.RootcoarseProp)), self.dWrtfine)
        self.dWrtcoarse = ifthenelse(self.Plantation_Switch == 1, max(0, self.dWrt - self.dWrtfine), self.dWrtcoarse)
        self.dWShootAssim = ifthenelse(self.Plantation_Switch == 1, max(0, self.dWactAssim * (1 - self.RootRatio)), self.dWShoot)
        self.dWlv = ifthenelse(self.Plantation_Switch == 1, max(0, max(self.dWShootAssim * self.LeafRatio - self.MaintRespirationLeaves, (self.dWShootAssim - self.MaintRespirationShoot) * self.LeafRatio)), self.dWlv)  # [MgDM/d/ha] giving preference to leave over stem
        self.dWso = ifthenelse(self.Plantation_Switch == 1, max(0, self.dWShootAssim * self.HarvAllRatio - self.MaintRespirationStorage), self.dWso)             # [MgDM/d/ha]
        self.dWst = ifthenelse(self.Plantation_Switch == 1, max(0, self.dWShootAssim - self.MaintRespirationShoot - self.dWlv - self.dWso), self.dWst)                   # [MgDM/d/ha]

        self.DBH = ifthenelse(self.Plantation_Switch == 1, ifthenelse(self.Wst <= 0, 0, max(0.003, exp(ln(self.Wst * 1000/self.PlantDensity/self.aStemAllometry)/self.bStemAllometry))), 0.000001)       # Tree diameter breast height [cm],  a + b constants allometrice equation,  W  -  stem biomass,  1000  -  conversion from Mg to kg  Wstem = a * exp(b * self.DBH}exp(b))

        # ------------------------------------------------------
        # ---------------Covered ground by weeds ---------------
        # ------------------------------------------------------
        # if Weed_Switch != 0:
        self.RecentlyWeeded1 = ifthenelse(self.Weed_Switch == 0, 0, ifthenelse(pcrand(self.PlantAge >= self.Weeding1st, self.PlantAge <= self.Weeding1st + 7), boolean(1), 0))   # up to 7 days after weeding no regrowth
        self.RecentlyWeeded2 = ifthenelse(self.Weed_Switch == 0, 0, ifthenelse(pcrand(self.PlantAge >= self.Weeding2nd, self.PlantAge <= self.Weeding2nd + 7), boolean(1), 0))
        self.RecentlyWeededyearly1 = ifthenelse(self.Weed_Switch == 0, 0, ifthenelse(pcrand(self.JulianDay >= self.Weedingyearly1, self.JulianDay <= self.Weedingyearly1 + 7), boolean(1), 0))  # for perenials
        self.RecentlyWeededyearly2 = ifthenelse(self.Weed_Switch == 0, 0, ifthenelse(pcrand(self.JulianDay >= self.Weedingyearly2, self.JulianDay <= self.Weedingyearly2 + 7), boolean(1), 0))
        #RecentlyWeeded = ifthenelse(self.RecentlyWeeded1 == 1 or self.RecentlyWeeded2 == 1 or self.RecentlyWeededyearly1 == 1 or self.RecentlyWeededyearly2 == 1, 1, 0)
        self.RecentlyWeeded = ifthenelse(self.Weed_Switch == 0, 0, ifthenelse(pcror(self.RecentlyWeeded1 == 1, self.RecentlyWeeded2 == 1), boolean(1), 0))
        self.RecentlyWeededyearly = ifthenelse(self.Weed_Switch == 0, 0, ifthenelse(pcror(self.RecentlyWeededyearly1 == 1, self.RecentlyWeededyearly2 == 1), boolean(1), 0))

        # ---------------------------------------------------------------------
        # ------ Inter -  and Multicropping  ----------------------------------
        # ---------------------------------------------------------------------
        # ------ Canopy diameter  -----------------------------------------------
        # self.CanopyDiam = ifthenelse(self.WaterStress * self.NPK_Const * self.TempAdjFactor == 0, self.CanopyDiam, ifthenelse(pcrand(self.D > 0, self.D <= 2), min(self.CrownRadiusMax, self.CanopyDiam + (self.CanopyExpansionRateMax/100 * self.WaterStress * self.NPK_Const * self.TempAdjFactor)), 0))  # [m] Individual tree crown width diameter actual
        #self.report(self.CanopyDiam, "CanDiam") ->write tss
        # ------ Planting distances and ground cover  -----------------------------------------------
        # Overlap between canopies (height of circle segment)
        self.CanopyRadius = self.CrownRadius    # [m]
        self.Canopy_Overlap_a = max(0, self.CanopyRadius - 0.5 * self.RowDistance)   # [m]
        self.Canopy_Overlap_b = max(0, self.CanopyRadius - 0.5 * self.RowDistanceWithin)   # [m]
        # Centre angle to calculate circle segment area
        # self.alpha_a = ifthenelse(self.CanopyRadius == 0, 0, 2 * scalar(acos(1 - self.Canopy_Overlap_a/self.CanopyRadius)) * self.PI/180)
        self.alpha_a = ifthenelse(self.CanopyRadius == 0, 0, 2 * scalar(acos(1 - self.Canopy_Overlap_a/self.CanopyRadius)))
        self.alpha_b = ifthenelse(self.CanopyRadius == 0, 0, 2 * scalar(acos(1 - self.Canopy_Overlap_b/self.CanopyRadius)))
        # Segment area of overlaps
        self.Segment_area_a = ifthenelse(pcror(self.CanopyRadius == 0, self.VegPer == 0), 0, ifthenelse(self.alpha_a - sin(self.alpha_a) == 0, 0, min((self.PI * self.CanopyRadius ** 2), (self.CanopyRadius ** 2)/2. * (self.alpha_a - sin(self.alpha_a))))) # [sqm]
        self.Segment_area_b = ifthenelse(pcror(self.CanopyRadius == 0, self.VegPer == 0), 0, ifthenelse(self.alpha_b - sin(self.alpha_b) == 0, 0, min((self.PI * self.CanopyRadius ** 2), (self.CanopyRadius ** 2)/2. * (self.alpha_b - sin(self.alpha_b)))))
        # Uncovered = max(0, min(1, if(self.CanopyRadius == 0, 0, ifthenelse(0.5 * sqrt(self.RowDistance ** 2 + self.RowDistanceWithin ** 2) > self.CanopyRadius, self.RowDistance * self.RowDistanceWithin - self.PI * self.CanopyRadius ** 2 + 2 * self.Segment_area_a + 2 * self.Segment_area_b, 0))))

        # -------- # self.Covered ground, CM weed -------------
        self.RecentlyPloughed1 = ifthenelse(pcrand(self.JulianDay >= self.PloughDay1, self.JulianDay <= self.PloughDay1 + 7), ifthenelse(self.Plough == 1, boolean(1), 0), 0)
        self.RecentlyPloughed2 = ifthenelse(pcrand(self.JulianDay >= self.PloughDay2, self.JulianDay <= self.PloughDay2 + 7), ifthenelse(pcrand(self.Plough == 1, self.PloughDay2 > 0), boolean(1), 0), 0)
        self.RecentlyPloughed = ifthenelse(pcror(self.RecentlyPloughed1 == 1, self.RecentlyPloughed2 == 1), boolean(1), 0)
        # self.report(self.RecentlyPloughed, "RecPlow")
        self.Weed_cover = ifthenelse(pcror(self.Annual != 1, self.D == 0), 0.5, ifthenelse(self.RecentlyPloughed == 0, ifthenelse(self.LAItot > 0.6 * self.LAIcrit, 0.65 * self.LAItot/self.LAIcrit, (1 - self.LAItot/self.LAIcrit) * self.Cover), 0))
        # self.report(self.Weed_cover, "WeedCov")
        self.Canopy_cover = ifthenelse(self.CanopyRadius == 0, 0, ifthenelse(0.5 * sqrt(self.RowDistance ** 2 + self.RowDistanceWithin ** 2) > self.CanopyRadius,
        (self.PI * self.CanopyRadius ** 2 - 2 * self.Segment_area_a - 2 * self.Segment_area_b)/(self.RowDistance * self.RowDistanceWithin), 1))   # [sqm/sqm]
        # self.report(self.Canopy_cover, "CanCov")
        # --- #GC weed ------------ self.LTR sollte aus multi-cropping kommen
        self.LTR = 1 * exp( - 0.8 * self.LAItot)                                        # [] light transmition ratio
        #? Einheit? Scheint reduction factor zu sein, hohe avFC verringert reduction factor?
        # if self.Weed_Switch =! 0:
        self.WaterstressWeed = ifthenelse(self.Weed_Switch == 0, 0, max(0, min(1, 1/(self.FCTop - self.PWPTop) * (self.TopWat - self.PWPTop))))
        self.dLAIWeedun = ifthenelse(self.Weed_Switch == 0, 0, self.LAIRGRmax * ifthenelse(self.VegPer == 1, self.LTR * min(1, self.RespTemp) * self.WaterStress * self.NPK_Const, min(1, self.RespTemp) * self.WaterstressWeed * 0.5))  # LAI increase of understory weeds
        self.dLAIWeedop = ifthenelse(self.Weed_Switch == 0, 0, self.LAIRGRmax * ifthenelse(self.VegPer == 1, min(1, self.RespTemp) * self.WaterStress * self.NPK_Const, min(1, self.RespTemp) * self.WaterstressWeed * 0.5))    # LAI of increase weeds in open space of field
        self.LAIWeedun = ifthenelse(self.Weed_Switch == 0, 0, max(0, ifthenelse(self.RecentlyPloughed == 0, min(5, self.LAIWeedun + self.dLAIWeedun - self.LAIWeedop * 0.001), 0)))  # LAI of understory weeds
        self.LAIWeedop = ifthenelse(self.Weed_Switch == 0, 0, max(0, ifthenelse(self.RecentlyPloughed == 0, min(5, self.LAIWeedop + self.dLAIWeedop - self.LAIWeedop * 0.001), 0)))  # LAI of weeds in open space of field

        #self.LAIWeed = max(0, ifthenelse(self.RecentlyPloughed == 0 or self.RecentlyWeeded == 0, min(5, self.LAIWeed + self.dLAIWeedun * self.CrownCoverAreaFraction + self.dLAIWeedop * (1 - self.CrownCoverAreaFraction) - self.LAIWeed * 0.001), 0))
        self.LAIWeed = ifthenelse(self.Weed_Switch == 0, 0, max(0, ifthenelse(self.RecentlyPloughed == 0, min(5, self.LAIWeed + self.dLAIWeedun * self.CrownCoverAreaFraction + self.dLAIWeedop * (1 - self.CrownCoverAreaFraction) - self.LAIWeed * 0.001), 0)))
        self.LAIWeed = ifthenelse(self.Weed_Switch == 0, 0, max(0, ifthenelse(self.Annual == 1, (ifthenelse(self.RecentlyWeeded == 0, min(5, self.LAIWeed + self.dLAIWeedun * self.CrownCoverAreaFraction + self.dLAIWeedop * (1 - self.CrownCoverAreaFraction) - self.LAIWeed * 0.001), 0)), self.LAIWeed)))
        self.LAIWeed = ifthenelse(self.Weed_Switch == 0, 0, max(0, ifthenelse(self.Annual == 0, ifthenelse(self.RecentlyWeededyearly == 0, min(5, self.LAIWeed + self.dLAIWeedun * self.CrownCoverAreaFraction + self.dLAIWeedop * (1 - self.CrownCoverAreaFraction) - self.LAIWeed * 0.001), 0), self.LAIWeed)))

        #CoverWeedun = ifthenelse(self.Annual == 1, 1 - exp( - 0.7 * self.LAIWeedun), 1 - exp( - 0.4 * self.LAIWeedun))    # [] share of 1,  weed cover of understory
        #CoverWeedop = ifthenelse(self.Annual == 1, 1 - exp( - 0.7 * self.LAIWeedop), 1 - exp( - 0.4 * self.LAIWeedop))    # [] share of 1,  weed cover in open space of plot
        #CoverWeed = self.CoverWeedun * self.CrownCoverAreaFraction + self.CoverWeedop * (1 - self.CrownCoverAreaFraction)                                    # [] share of 1,  average weed cover over plot
        # self.CoverCanopyun = ifthenelse(self.Annual == 1, 1 - exp( - 0.7 * self.LAItot), 1 - exp( - 0.4 * self.LAItot))      # [] cover under canopy
        self.CoverWeed = ifthenelse(self.Weed_Switch == 0, 0, 1 - exp( - 0.7 * self.LAIWeed))        # [] share of 1,  average weed cover of understory
        #? Diese Gleichung steht oben schon
        self.CoverCanopy = ifthenelse(self.Annual == 1, (1 - exp( - 0.7 * self.LAItot)) * self.CrownCoverAreaFraction, (1 - exp( - 0.4 * self.LAItot)) * self.CrownCoverAreaFraction)    # [] share of 1,  avg crop/tree canopy cover over plot see also cover above

        # ---------------------------------------------------------------------
        # ------ Rubber  ------------------------------------------------------
        # ---------------------------------------------------------------------
        # if self.Rubber_Switch == 1:
        self.TappingDay = ifthenelse(pcror(self.Rubber_Switch == 0, (self.W  -  self.Wrt) < (self.PlantDensity * 0.09)), 0,
        ifthenelse(self.Tapping_season_start <= self.Tapping_season_end,
        ifthenelse(pcrand(self.JulianDay >= self.Tapping_season_start, self.JulianDay <= self.Tapping_season_end), scalar(1), 0),
        ifthenelse(pcror(self.JulianDay <= self.Tapping_season_end, self.JulianDay >= self.Tapping_season_start), scalar(1), 0)))    # determines, whether current time step is a tapping day
        #GC ab hier rubber update
        self.Tapping_initial_start = ifthenelse(self.Rubber_Switch == 0, 0, ifthenelse(self.DBH <= self.DBHstartTapping, scalar(0), 1))  # Start first tapping when Tree cirumference at ca. 50cm,  self.DBH  = 16cm
        self.LatexFlow_daily_pot = ifthenelse(self.Rubber_Switch == 0, 0, self.dWst * 0.7)    # [MgDM / d / ha] up to 70% of daily stem photosynthate allocation for latex production according to P.Thaler (pers. comunication)
        #? Testen, ob Text nach dem Zeilenumbruch korrekt ausgefÃ¼hrt wird
        self.LatexTapping = ifthenelse(self.Rubber_Switch == 0, 0, min(self.Potential_Latex_flow, self.Tapping_initial_start * self.TappingDay * (2.7 * self.Tapping_frequency - 2 * self.Tapping_frequency * self.Tapping_frequency + 0.07)
         * min(self.DBH / 30 * (self.LatexFlow_daily_pot * 0.5), self.LatexFlow_daily_pot * 0.5)))    # [MgDM / ha / d] max. 50% (0.5) flow tappable due to half circumference panel

        # self.LatexTapping yield max at Tapping_frequency of about 0.67 (polynomial function according to tapping exp shown in lectures),  i.e. More frequent tapping up to 0.67 will stimulate the proportion of assimilates allocated to the reserves pool at the cost of growth
        # self.LatexTapping yield depends on panel size i.e. full latex yield assumed at / above 30cm self.DBH (large tapping line) below reduced (30 / self.DBH)

        self.LatexTapping_cum = ifthenelse(self.Rubber_Switch == 0, 0, self.LatexTapping_cum + self.LatexTapping)                   # [MgDM / ha] cumulative latex  harvest yield
        self.LatexTapping_yearly = ifthenelse(self.Rubber_Switch == 0, 0, ifthenelse(self.JulianDay == 365, 0, self.LatexTapping_yearly + self.LatexTapping))

        self.dWst = ifthenelse(self.Rubber_Switch == 0,  self.dWst,  self.dWst - self.LatexTapping)              # [MgDM / d / ha]    an update of daily gain in stem biomass
        self.LatexMilkTapping_cum = ifthenelse(self.Rubber_Switch == 0, 0, self.LatexTapping_cum / 0.35)                      # [MgFW / ha]  35% rubber content in latex milk
        self.LatexCakeTapping_cum = ifthenelse(self.Rubber_Switch == 0, 0, self.LatexTapping_cum / 0.80)                      # [MgFW / ha]  20% water content in rubbercake taken from field

        # ---------------------------------------------------------------------
        # ------ Death rates  -------------------------------------------------
        # ---------------------------------------------------------------------
        # ------ Root death due to age  -----------------------------------------------
        #GC zwei Zeilen rausgenommen, stehen oben schon
        # self.dWrtcoarse = self.dWrt * self.RootcoarseProp
        # self.dWrtfine = self.dWrt - self.dWrtcoarse
        self.dWDrt = ifthenelse(self.Wrt == 0, 0, ifthenelse(self.PlantAge > self.FineRootTurnoverTime,
        ifthenelse(self.Annual != 0, self.Wrtfine/self.FineRootTurnoverTime, 1/self.FineRootTurnoverTime * self.Wrtfine * (1 - exp( - 3/self.Wrtfine))), 0))          # [MgDM/d/ha]
        # self.dWDrt = if(self.Annual != 0, if(self.D > 0.5, 0.008 * self.Wrt, 0), if(self.D > 0.5, 0.03 * self.dWrt, 0))          # [MgDM/d/ha]
        self.Wrtfine = ifthenelse(self.VegPer == 1, self.Wrtfine + self.dWrtfine - self.dWDrt, 0)
        # self.report(self.Wrtfine, "Wrtfine")
        self.Wrtcoarse = ifthenelse(self.VegPer == 1, self.Wrtcoarse + self.dWrtcoarse, 0)

        # ------ Stem death due to age  -----------------------------------------------
        # self.dWDst = if(self.D > 1.5, if(self.Annual != 0, 0.005 * self.Wst, 0.0001 * self.Wst), 0)                       # [MgDM/d/ha]
        # self.dWDst neu
        # muss einen Parameter LifeSpan fuer Baeume enthalten
        self.dWDst = max(0, ifthenelse(self.Annual != 0, ifthenelse(self.D > 1.5, 0.001 * self.Wst, 0), ifthenelse(self.PlantAge > self.Day1stFlower, 0.001 * self.dWst, 0)))
        # self.report(self.dWDst, "dWDst")
        self.WDst = ifthenelse(self.VegPer == 1, max(0, self.WDst + self.dWDst),0)   #GC
        # ------ Leaf death due to age, water stress and shading  -----------------------------------------------
        self.dWDAgelv = ifthenelse(pcrand(self.PresVeg == 1, self.currentTimeStep() < 366), self.Wlv / self.LeafTurnoverTime, ifthenelse(self.VegPer == 1, ifthenelse(self.PlantAge > self.LeafTurnoverTime, self.Wlv/self.LeafTurnoverTime, 0), 0))
        # self.dWDlv = self.dWDAgelv + if(self.Annual != 0, 0.03 * self.Wlv * (1 - self.WaterStress) + if(self.LAItot >= self.LAIcrit, self.Wlv * 0.03 * (self.LAItot - self.LAIcrit)/self.LAIcrit, 0), # annuals
        # 0.0001 * self.Wlv * (1 - self.WaterStress) + if(self.LAItot >= self.LAIcrit, self.Wlv * 0.003 * (self.LAItot - self.LAIcrit)/self.LAIcrit, 0)) # [MgDM/d/ha]
        # Versuchsballon:
        # self.dWDlv = ifthenelse(self.Annual != 0, self.dWDAgelv + 0.01 * self.Wlv * (1 - self.WaterStress) + ifthenelse(self.LAItot >= self.LAIcrit, self.Wlv * 0.03 * (self.LAItot - self.LAIcrit)/self.LAIcrit, 0), # annuals
        # min(1, self.PlantAge/self.Day1stFlower) * 0.001 * self.dWlv + 0.0001 * self.Wlv * (1 - self.WaterStress) + ifthenelse(self.LAItot >= self.LAIcrit, self.Wlv * 0.003 * (self.LAItot - self.LAIcrit)/self.LAIcrit, 0)) # [MgDM/d/ha]
        # self.report(self.dWDlv, "dWDlv")
        #Previously: self.dWDlv = if(self.Annual != 0, if(self.D > 1.5, 0.003 * self.Wlv, 0)                                        # annuals
        # + 0.03 * self.Wlv * (1 - self.WaterStress) + if(self.LAItot >= MaxLAI, self.Wlv * 0.003 * (self.LAItot - MaxLAI)/MaxLAI, 0),   # [MgDM/d/ha]
        #if(self.PlantAge > self.Day1stFlower, 0.0001 * self.dWlv, 0)                                                          # perennials
        # + 0.0001 * self.Wlv * (1 - self.WaterStress) + if(self.LAItot >= MaxLAI, self.Wlv * 0.003 * (self.LAItot - MaxLAI)/MaxLAI, 0)) # [MgDM/d/ha]
        #GC :
        self.dWDlv = min(self.Wlv, ifthenelse(self.Annual != 0, self.dWDAgelv + 0.01 * self.Wlv * (1 - self.WaterStress) + ifthenelse(self.LAItot >= self.LAIcrit, self.Wlv * 0.03 * (self.LAItot - self.LAIcrit)/self.LAIcrit, 0), # annuals
        max(self.dWDAgelv, 0.02 * self.Wlv * (1 - self.WaterStress) * (1 / self.CropDrought)) + ifthenelse(self.LAItot >= self.LAIcrit, self.Wlv * 0.02 * (self.LAItot - self.LAIcrit) / self.LAIcrit, 0))) # [MgDM/d/ha] perenials

        dWDso = 0                                              # [MgDM/d/ha]

        # ---------------------------------------------------------------------
        # ------ Net growth in MgDM/d/ha  -------------------------------------
        # ---------------------------------------------------------------------
        self.dWnrt = (self.dWrt - self.dWDrt)                                     # [MgDM/d/ha]
        # self.report(self.dWnrt, "dwnrt")
        self.dWnlv = (self.dWlv - self.dWDlv)                                     # [MgDM/d/ha]
        self.dWnst = (self.dWst - self.dWDst)                                     # [MgDM/d/ha]
        self.dWnso = (self.dWso - dWDso)                                     # [MgDM/d/ha]
        # ---------------------------------------------------------------------
        # ------ Cumulative biomass in Mg/ha  ---------------------------------
        # ---------------------------------------------------------------------
        self.Wrt = ifthenelse(self.VegPer == 1, max(0, self.Wrt + self.dWnrt), 0)                              # [Mg/ha]
        # self.report(self.Wrt, "Wrt")
        # self.Wlv = ifthenelse(self.VegPer == 1, max(0, self.Wlv + self.dWnlv), 0)                              # [Mg/ha]
        # self.report(self.Wlv, "Wlv")
        #GC - Text nach Zeilenumbruch OK? Woher kommt diese SchÃ¤tzung: max(self.LAIini / (self.SLA_P1 / 10)?
        self.Wlv = ifthenelse(self.VegPer == 1, ifthenelse(self.Plantation_Switch == 1,
        max((self.LAIini * (min(self.CrownRadius, self.CrownRadiusMaxEff)**2 * self.PI * self.PlantDensity)/10000) / (self.SLA_P1/10), self.Wlv + self.dWnlv),
        max(self.LAIini / (self.SLA_P1 / 10), self.Wlv + self.dWnlv)), 0)  # [Mg/ha]


        self.Wst = ifthenelse(self.VegPer == 1, max(0, self.Wst + self.dWnst), 0)                              # [Mg/ha]
        # self.report(self.Wst, "Wst")
        self.Wso = ifthenelse(pcror(self.VegPer != 1, self.SetBack == 1), 0, max(0, self.Wso + self.dWnso))
        # self.report(self.Wso, "Wso")
        self.AGB = self.Wlv + self.Wst + self.Wso
        # self.report(self.AGB, "agb")

        self.W = ifthenelse(self.Annual != 0, ifthenelse(self.D <= 2, self.Wrt + self.Wlv + self.Wst + self.Wso, 0),
        ifthenelse(self.D < 2, self.Wrt + self.Wlv + self.Wst + self.Wso, self.Wrt + self.Wlv + self.Wst))     # [Mg/ha]
        # self.report(self.W, "w")
        self.WTot = maptotal(self.W)/10000 * self.pixelsize # [Mg on total area]
        #self.report(self.WTot, "WTot")
        #GC plantation
        self.WPlant = ifthenelse(self.Plantation_Switch == 1, self.W / self.PlantDensity, 0)            # [Mg/plant]
        self.WstPlant = ifthenelse(self.Plantation_Switch == 1, self.Wst / self.PlantDensity, 0)        # [Mg/plant]
        self.WbrPlant = self.WstPlant * 0.3 * self.CrownShape                              # [Mg/plant] tree branches in relation to canopy shape
        self.WtrPlant = self.WstPlant - self.WbrPlant                                    # [Mg/plant] tree trunk weight

        # ------ Nutrient uptake in plants  -------------------------------------
        self.N_PlantUptake = max(0, self.dWnlv * self.NTar_lv + self.dWnrt * self.NTar_rt + self.dWnst * self.NTar_st + self.dWnso * self.NTar_so)    # [Mg/ha]
        self.N_PlantUpCum = self.N_PlantUpCum + self.N_PlantUptake
        # self.report(self.N_PlantUpCum, "NPlaUpC")
        self.N_PlantUpCumTot = maptotal(self.N_PlantUpCum)/10000 * self.pixelsize # [Mg]
        self.N_PlantUptake_Top = ifthenelse(pcror(self.TopSDepth == 0, self.VegPer == 0), 0, self.N_PlantUptake * min(self.TopSDepth, self.RootingDepth)/self.RootingDepth)
        # self.report(self.N_PlantUptake_Top, "NPlaUpT")
        self.N_PlantUptake_Sub = max(0, ifthenelse(self.VegPer == 0, 0, self.N_PlantUptake - self.N_PlantUptake_Top))
        # self.report(self.N_PlantUptake_Sub, "NPlaUpS")
        self.P_PlantUptake = max(0, self.dWnlv * self.PTar_lv + self.dWnrt * self.PTar_rt + self.dWnst * self.PTar_st + self.dWnso * self.PTar_so)     # [Mg/ha]
        self.P_PlantUpCum = self.P_PlantUpCum + self.P_PlantUptake
        self.P_PlantUpCumTot = maptotal(self.P_PlantUpCum)/10000 * self.pixelsize # [Mg]
        self.P_PlantUptake_Top = ifthenelse(pcror(pcror(self.TopSDepth == 0, self.VegPer == 0), self.P_Soil_Av_Top <= self.P_min_Top), 0, self.P_PlantUptake * min(self.TopSDepth, self.RootingDepth)/self.RootingDepth)
        # self.report(self.P_PlantUptake_Top, "PPlaUpT")
        self.P_PlantUptake_Sub = max(0, ifthenelse(pcror(self.VegPer == 0, self.P_Soil_Av_Sub <= self.P_min_Sub), 0, self.P_PlantUptake - self.P_PlantUptake_Top))
        # self.report(self.P_PlantUptake_Sub, "PPlaUpS")

        self.K_PlantUptake = max(0, self.dWnlv * self.KTar_lv + self.dWnrt * self.KTar_rt + self.dWnst * self.KTar_st + self.dWnso * self.KTar_so)     # [Mg/ha]
        self.K_PlantUpCum = self.K_PlantUpCum + self.K_PlantUptake
        self.K_PlantUpCumTot = maptotal(self.K_PlantUpCum)/10000 * self.pixelsize # [Mg]
        # self.report(self.K_PlantUpCumTot, "KPlUpS")
        self.K_PlantUptake_Top = ifthenelse(pcror(self.TopSDepth == 0, self.VegPer == 0), 0, self.K_PlantUptake * min(self.TopSDepth, self.RootingDepth)/self.RootingDepth)
        # self.report(self.K_PlantUptake_Top, "KPlaUpT")
        self.K_PlantUptake_Sub = max(0, ifthenelse(self.VegPer == 0, 0, self.K_PlantUptake - self.K_PlantUptake_Top))
        # self.report(self.K_PlantUptake_Sub, "KPlaUpS")
        # ---------------------------------------------------------------------
        # ------ Leaf area index increase  ------------------------------------
        # ---------------------------------------------------------------------
        self.SLA = 0.1 * ifthenelse(self.D <= self.SLA_D1, self.SLA_P1, ifthenelse(self.D >= self.SLA_D2, self.SLA_P2,                    # [ha/Mg]
        (self.SLA_P2 - self.SLA_P1)/(self.SLA_D2 - self.SLA_D1) * self.D + (self.SLA_P1 - (self.SLA_P2 - self.SLA_P1)/(self.SLA_D2 - self.SLA_D1) * self.SLA_D1)))
        # self.LAItot = ifthenelse(pcrand(self.D > 0, self.D < 2), max(self.LAIini, min(self.LAIcrit, self.LAItot + self.dWnlv * self.SLA)), 0.00001)    # []
        #GC :
        self.SLAaverage = ifthenelse(pcrand(self.D > 0, self.D < 2), max(ifthenelse(self.Wlv <= 0, 0, self.LAItot * self.CrownCoverAreaFraction / self.Wlv), self.SLA_P2/10), 0)   # average self.SLA of plant before new leaves added, safety division by zero
        self.LAItotbefore = self.LAItot
        self.LAItot = ifthenelse(pcrand(self.D > 0, self.D < 2), max(self.LAIini,
        ifthenelse(self.Plantation_Switch == 1, self.LAItot + self.dWnlv * ifthenelse(self.dWnlv > 0, self.SLA, self.SLAaverage)*10000/(self.PlantDensity * self.CrownRadius**2 * self.PI),    # of a single plant
        self.LAItot + self.dWnlv * ifthenelse(self.dWnlv > 0, self.SLA, self.SLAaverage))), 0.00001)
        self.SLAaverage = ifthenelse(pcrand(self.D > 0, self.D < 2), max(ifthenelse(self.Wlv <= 0, 0, self.LAItot * self.CrownCoverAreaFraction / self.Wlv), self.SLA_P2/10), 0)   # average self.SLA of plant before new leaves added, safety division by zero
        #-------------------------------------------------------------------------------
        # ------ Plantation Canopy Development #GC ------------------------------------------
        #?! harmonise this section with multi-cropping
        #-------------------------------------------------------------------------------
        self.CrownRadius = ifthenelse(pcrand(self.D > 0, self.D < 2), max(min(self.CrownRadiusini, self.CrownRadiusMaxEff), ifthenelse(self.Plantation_Switch == 1, ifthenelse(self.LAItot < self.LAIcritBranching,
        self.CrownRadius, min(self.CrownRadiusMaxEff, ifthenelse(self.dWnlv > 0, max(self.CrownRadius, sqrt(self.Wlv * self.SLAaverage * 10000/(self.PlantDensity * max(self.LAIcritBranching, self.LAItotbefore)* self.PI))),
        self.CrownRadius))), 0.000001)), 0.000001)  # [m]

        self.CrownCoverArea = ifthenelse(self.Plantation_Switch == 1, ifthenelse(self.D > 0, ifthenelse(self.CrownCoverArea < self.CrownCoverAreaMax, self.CrownRadius**2 * self.PI * self.PlantDensity, self.CrownCoverAreaMax), 0), 0.000001)  #[m2 / ha]
        self.CrownCoverAreaFraction = ifthenelse(self.Plantation_Switch == 1, self.CrownCoverArea / 10000, 1)  # Relative crown area per ha which can intercept light
        self.HeightCanopy = ifthenelse(pcrand(self.D > 0, self.D < 2), ifthenelse(self.Plantation_Switch == 1, self.CrownRadius / self.CrownShape, 0.000001), 0.000001)  #[m]
        self.report(self.TrunkShape, "trunksh")
        self.report(self.DBH, "dbh")
        self.report(self.WtrPlant, "wtrpla")
        self.HeightTrunk = min(50, ifthenelse(pcror(self.DBH == 0, self.TrunkShape == 0), 0, self.WtrPlant * 1000 * 1000 / 100./(((self.DBH / 2.)**2 * self.PI + (self.DBH / 2. * self.TrunkShape)**2. * self.PI)/2. * self.WoodDensity)))  #[m]
        self.report(self.HeightTrunk, "htrunk")
        self.HeightTree = self.HeightCanopy + self.HeightTrunk #[m] max. tree height to top of crown
        #report self.HeightTrunk.out = timeoutput(TestPoints, self.HeightTrunk)

        self.LAItot = ifthenelse(pcrand(self.D > 0, self.D <= 2), ifthenelse(self.Plantation_Switch == 1, ifthenelse(self.CrownRadius < self.CrownRadiusMaxEff, self.Wlv * self.SLAaverage * 10000/(self.PlantDensity * self.CrownRadius ** 2 * self.PI), self.LAItot), self.LAItot), 0.000001)

        # self.report(self.LAItot, "LAItot")
        self.LAItotArea = self.LAItot * self.CrownCoverAreaFraction   # [] average LAI per ha considering No of plants
        # ---------------------------------------------------------------------
        # ------ Root growth  -------------------------------------------------
        # ---------------------------------------------------------------------
        self.VRootstock = self.Wrt * (1./self.fineRWD) * (1./self.PlantDensity)                    # [m^3] # Volume of individual rootstock.
        # self.report(self.VRootstock, "vroot")
        self.RootingDepth = ifthenelse(self.Wrt == 0, 0.5, ifthenelse(pcrand(self.dWnrt > 0, self.PlantAvWat > 0), min(self.MaxRootDept, self.SoilDepth, 1.5 * (self.VRootstock/self.PI) ** (1/3.) * 100), self.RootingDepth))  # [cm]
        # self.RootingDepth = min(self.MaxRootDept, self.SoilDepth, 1.5 * (self.VRootstock/self.PI) ** (1/3.) * 100)  # [cm]
        # self.report(self.RootingDepth, "RootDep") # gleich bis timestep 6
        # ---------------------------------------------------------------------
        # ------ Agronomic yield  ---------------------------------------------
        # ---------------------------------------------------------------------
        self.Fodder = ifthenelse(pcrand(self.Annual != 0, self.D < 2), 0, self.Wst * self.FodderIndex_st + self.Wlv * self.FodderIndex_lv)    # [Mg/ha]
        #self.report(self.Fodder, "Fodder")
        # ---------------------------------------------------------------------
        # ------ Fire  --------------------------------------------------------
        # ---------------------------------------------------------------------
        # ------ C burned
        self.Recollect_SurfMetabC = ifthenelse(pcrand(self.VegPer == 0, pcrand(self.Collect == 1, self.JulianDay == self.CollectDay)), self.SurfLitterMetab_C * self.RatioCollected, 0)
        self.Recollect_SurfStrucC = ifthenelse(pcrand(self.VegPer == 0, pcrand(self.Collect == 1, self.JulianDay == self.CollectDay)), self.SurfLitterStruc_C * self.RatioCollected, 0)
        # self.Recollect_SurfMetabC = ifthenelse(pcrand(self.VegPer == 0, pcrand(self.Collect == 1, self.JulianDay == self.CollectDay)), max(0, min(self.SurfLitterMetab_C, self.RatioCollected * (1 - self.RatioStrucInCollected) * (self.SurfLitterMetab_C + self.SurfLitterStruc_C))), 0)
        # self.Recollect_SurfStrucC = ifthenelse(pcrand(self.VegPer == 0, pcrand(self.Collect == 1, self.JulianDay == self.CollectDay)), max(0, min(self.SurfLitterStruc_C, self.RatioCollected * self.RatioStrucInCollected * (self.SurfLitterMetab_C + self.SurfLitterStruc_C))), 0)
        self.Burn_SurfMetabC = ifthenelse(pcrand(self.VegPer == 0, self.JulianDay == self.BurnDay), max(0, self.SurfLitterMetab_C * self.BurnEfficacy), 0)
        self.Burn_SurfStrucC = ifthenelse(pcrand(self.VegPer == 0, self.JulianDay == self.BurnDay), max(0, self.SurfLitterStruc_C * self.BurnEfficacy), 0)
        # self.Burn_SurfMetabC = ifthenelse(pcrand(self.VegPer == 0, self.JulianDay == self.BurnDay), max(0, min(self.SurfLitterMetab_C, (self.SurfLitterMetab_C + self.SurfLitterStruc_C - self.Recollect_SurfMetabC - self.Recollect_SurfStrucC) * self.BurnEfficacy)), 0)
        # self.Burn_SurfStrucC = ifthenelse(pcrand(self.VegPer == 0, self.JulianDay == self.BurnDay), max(0, min(self.SurfLitterMetab_C, (self.SurfLitterMetab_C + self.SurfLitterStruc_C - self.Recollect_SurfMetabC - self.Recollect_SurfStrucC) * self.BurnEfficacy - self.Burn_SurfMetabC)), 0)
        self.C2Air = self.Burn_SurfMetabC + self.Burn_SurfStrucC
        # self.report(self.C2Air, "CtoAir")
        # ------ N balance
        self.Recollect_SurfMetabN = self.Recollect_SurfMetabC/self.CN_SurfLitterMetab
        self.Recollect_SurfStrucN = self.Recollect_SurfStrucC/self.CN_Struc
        self.Burn_SurfMetabN = self.Burn_SurfMetabC/self.CN_SurfLitterMetab
        self.Burn_SurfStrucN = self.Burn_SurfStrucC/self.CN_Struc
        self.N_Ash = (self.Burn_SurfMetabN + self.Burn_SurfStrucN) * self.N_Burn2Ash # [Mg/ha]
        self.N_Ash_Cum = self.N_Ash_Cum + self.N_Ash
        self.N2Air = (self.Burn_SurfMetabN + self.Burn_SurfStrucN) * (1 - self.N_Burn2Ash) # [Mg/ha]
        self.N2Air_Cum = self.N2Air_Cum + self.N2Air
        # self.report(self.N2Air_Cum, "N2AirC")
        # ------ P balance
        self.Recollect_SurfMetabP = self.Recollect_SurfMetabC/self.CP_SurfLitterMetab
        self.Recollect_SurfStrucP = self.Recollect_SurfStrucC/self.CP_Struc
        self.Burn_SurfMetabP = self.Burn_SurfMetabC/self.CP_SurfLitterMetab
        self.Burn_SurfStrucP = self.Burn_SurfStrucC/self.CP_Struc
        self.P_Ash = (self.Burn_SurfMetabP + self.Burn_SurfStrucP) * self.P_Burn2Ash # [Mg/ha]
        self.P2Air = (self.Burn_SurfMetabP + self.Burn_SurfStrucP) * (1 - self.P_Burn2Ash) # [Mg/ha]
        self.P2Air_Cum = self.P2Air_Cum + self.P2Air
        # self.report(self.P2Air_Cum, "P2AirC")
        # ------ K balance
        self.Recollect_SurfStrucK = self.Recollect_SurfStrucC/0.42 * self.KTar_st
        self.Burn_SurfStrucK = self.Burn_SurfStrucC/0.42 * self.KTar_st
        self.K_Ash = self.Burn_SurfStrucK * self.K_Burn2Ash # [Mg/ha]
        self.K2Air = self.Burn_SurfStrucK * (1 - self.K_Burn2Ash) # [Mg/ha]
        self.K2Air_Cum = self.K2Air_Cum + self.K2Air
        # self.report(self.K2Air_Cum, "K2AirC")
        # ---------------------------------------------------------------------
        # ------ Exports of harvested and fodder biomass C, N, P, K  ----------
        # ---------------------------------------------------------------------

        self.C_in_Harvest = self.Yield * 0.42                                 # [Mg/ha]
        self.C_in_Fodder = self.Fodder * 0.42                                 # [Mg/ha]
        self.C_Exported = self.C_in_Harvest + self.C_in_Fodder + self.Recollect_SurfMetabC + self.Recollect_SurfStrucC                     # [Mg/ha]

        self.N_in_Harvest = self.Yield * self.NTar_so                         # [Mg/ha]
        self.N_in_Fodder = self.Wst * self.FodderIndex_st * self.NTar_st + self.Wlv * self.FodderIndex_lv * self.NTar_lv     # [Mg/ha]
        self.N_Exported = self.N_in_Harvest + self.N_in_Fodder + self.Recollect_SurfMetabN + self.Recollect_SurfStrucN                    # [Mg/ha]
        self.N_ExportedTot = maptotal(self.N_Exported)/10000 * self.pixelsize # [Mg]
        self.N_Exported_Cum = self.N_Exported_Cum + self.N_Exported
        # self.report(self.N_Exported_Cum, "NExpC")
        self.P_in_Harvest = self.Yield * self.PTar_so                         # [Mg/ha]
        self.P_in_Fodder = self.Wst * self.FodderIndex_st * self.PTar_st + self.Wlv * self.FodderIndex_lv * self.PTar_lv   # [Mg/ha]
        self.P_Exported = self.P_in_Harvest + self.P_in_Fodder + self.Recollect_SurfMetabP + self.Recollect_SurfStrucP                    # [Mg/ha]
        self.P_ExportedTot = maptotal(self.P_Exported)/10000 * self.pixelsize # [Mg]
        self.P_Exported_Cum = self.P_Exported_Cum + self.P_Exported
        # self.report(self.P_Exported_Cum, "PExpC")

        self.K_in_Harvest = self.Yield * self.KTar_so                         # [Mg/ha]
        self.K_in_Fodder = self.Wst * self.FodderIndex_st * self.KTar_st + self.Wlv * self.FodderIndex_lv * self.KTar_lv     # [Mg/ha]
        self.K_Exported = self.K_in_Harvest + self.K_in_Fodder + self.Recollect_SurfStrucK                    # [Mg/ha]
        self.K_ExportedTot = maptotal(self.K_Exported)/10000 * self.pixelsize # [Mg]
        self.K_Exported_Cum = self.K_Exported_Cum + self.K_Exported
        # self.report(self.K_Exported_Cum, "KExpC")
        # ---------------------------------------------------------------------
        # ------ Decomposition  -----------------------------------------------
        # ---------------------------------------------------------------------
        # ------ Temperature and water regime curves for decomposition  ---------------------------

        self.TempLimTop = ifthenelse(self.TopSDepth == 0, self.TempLimSub, 1.026 * exp( - 0.5 * ((self.SoilTTop - 31.5)/8.871) ** 2.))  # []
        #self.report(self.TempLimTop, "TempLmT") ->write tss
        self.WatLimTop = ifthenelse(pcror(self.TopSDepth == 0, self.FCTop == 0), self.WatLimSub, ifthenelse(exp( - 6 * self.TopWat/self.FCTop) ==  - 0.25, 0, 1/(1. + 4 * exp( - 6 * self.TopWat/self.FCTop))))  # []
        #self.report(self.WatLimTop, "WatLimT") ->write tss
        # ------------------------------------------------------------------------------
        # ------ Surface litter inputs (flows), structural and metabolic  --------------
        self.LeafLitterIn_DM = max(0, self.dWDlv + ifthenelse(pcrand(self.Annual != 0, self.D >= 2), self.Wlv * (1 - self.FodderIndex_lv), 0)) # [Mg/ha]
        self.LeafLitterIn_C = self.LeafLitterIn_DM * 0.42 # [Mg/ha]
        self.LeafLitterIn_N = self.LeafLitterIn_DM * self.NTar_lv # [Mg/ha]#2
        self.LeafLitterMetab_Share = max(0, min(1, 0.85 - 0.018 * self.Leaf_Lignin/self.NTar_lv)) # []
        self.LeafLitterMetabIn_C = self.LeafLitterIn_C * self.LeafLitterMetab_Share # [Mg/ha]
        self.LeafLitterStrucIn_C = max(0, self.LeafLitterIn_C - self.LeafLitterMetabIn_C) # [Mg/ha]
        self.LeafLitterStrucIn_N = self.LeafLitterStrucIn_C/self.CN_Struc # [Mg/ha]
        self.LeafLitterMetabIn_N = max(0, self.LeafLitterIn_N - self.LeafLitterStrucIn_N) # [Mg/ha]
        self.CN_LeafLitterMetab = ifthenelse(self.LeafLitterMetabIn_N == 0, 80, self.LeafLitterMetabIn_C/self.LeafLitterMetabIn_N)
        # self.report(self.CN_LeafLitterMetab, "CNLLiMt")
        self.LeafLitterIn_P = self.LeafLitterIn_DM * self.PTar_lv # [Mg/ha]
        self.LeafLitterStrucIn_P = self.LeafLitterIn_C/self.CP_Struc
        self.LeafLitterMetabIn_P = max(0, self.LeafLitterIn_P - self.LeafLitterStrucIn_P)
        self.LeafLitterMetabIn_K = self.LeafLitterIn_DM * self.KTar_lv # [Mg/ha] all K is metabolic


        self.StemLitterIn_DM = max(0, self.dWDst + ifthenelse(pcrand(self.Annual != 0, self.D >= 2), self.Wst * (1 - self.FodderIndex_st), 0)) # [Mg/ha]
        self.StemLitterIn_C = self.StemLitterIn_DM * 0.42 # [Mg/ha]
        self.StemLitterIn_N = self.StemLitterIn_DM * self.NTar_st # [Mg/ha]
        self.StemLitterMetab_Share = max(0, min(1, 0.85 - 0.018 * self.Stem_Lignin/self.NTar_st)) # []
        self.StemLitterMetabIn_C = self.StemLitterIn_C * self.StemLitterMetab_Share # [Mg/ha]
        self.StemLitterStrucIn_C = max(0, self.StemLitterIn_C - self.StemLitterMetabIn_C) # [Mg/ha]
        self.StemLitterStrucIn_N = self.StemLitterStrucIn_C/self.CN_Struc # [Mg/ha]
        self.StemLitterMetabIn_N = max(0, self.StemLitterIn_N - self.StemLitterStrucIn_N) # [Mg/ha]
        self.CN_StemLitterMetab = ifthenelse(self.StemLitterMetabIn_N == 0, 80, self.StemLitterMetabIn_C/self.StemLitterMetabIn_N)  # [], 80 is an estimate
        self.StemLitterIn_P = self.StemLitterIn_DM * self.PTar_st # [Mg/ha]
        self.StemLitterStrucIn_P = self.StemLitterStrucIn_C/self.CP_Struc # [Mg/ha]
        self.StemLitterMetabIn_P = max(0, self.StemLitterIn_P - self.StemLitterStrucIn_P) # [Mg/ha]
        # self.report(self.StemLitterMetabIn_P, "stlmp")
        self.StemLitterMetabIn_K = self.StemLitterIn_DM * self.KTar_st # [Mg/ha]

        self.AbovegroundLitterIn_C = self.StemLitterIn_C + self.LeafLitterIn_C # [Mg/ha]
        # ------ Surface litter transformations (flows), metabolic  ------------------------
        self.SurfLitterMetabResp_C = ifthenelse(self.CN_SurfLitterMetab > 1.75 * self.CNtarget_Metab, 0,
        self.SurfLitterMetab_C * self.k_SurfLitterMetab * self.TempLimTop * self.WatLimTop * self.RespFracGeneral) # [Mg/ha]
        self.SurfLitterMetab2Active_C = ifthenelse(self.CN_SurfLitterMetab > 1.75 * self.CNtarget_Metab, 0,
        self.SurfLitterMetab_C * self.k_SurfLitterMetab * self.TempLimTop * self.WatLimTop * (1 - self.RespFracGeneral))   # [Mg/ha]
        self.SurfLitterMetab2Active_Nrel = (self.SurfLitterMetab2Active_C + self.SurfLitterMetabResp_C)/self.CN_SurfLitterMetab # [Mg/ha]
        self.SurfLitterMetab2Active_Nreq = self.SurfLitterMetab2Active_C/self.CN_Active  # [Mg/ha]
        self.N_MI_1 = self.SurfLitterMetab2Active_Nrel - self.SurfLitterMetab2Active_Nreq # [Mg/ha]
        self.SurfLitterMetab2Active_Prel = (self.SurfLitterMetab2Active_C + self.SurfLitterMetabResp_C)/self.CP_SurfLitterMetab # [Mg/ha]
        self.SurfLitterMetab2Active_Preq = self.SurfLitterMetab2Active_C/self.CP_Active  # [Mg/ha]
        self.P_MI_1 = self.SurfLitterMetab2Active_Prel - self.SurfLitterMetab2Active_Preq # [Mg/ha]
        # self.report(self.P_MI_1, "PMIOne")
        self.K_M_1 = self.SurfLitterMetab_K * self.K_relrate # [Mg/ha]

        # ------ Surface litter balance (stocks), metabolic  ----------------------------------------
        self.SoilLitterMetab_C_Top = max(0, self.SoilLitterMetab_C_Top + ifthenelse(pcrand(self.Plough != 0, pcror(self.JulianDay == self.PloughDay1, self.JulianDay == self.PloughDay2)), self.SurfLitterMetab_C, 0))
        self.SurfLitterMetab_C = ifthenelse(pcror(pcrand(self.Plough != 0, self.JulianDay == self.PloughDay1), self.JulianDay == self.PloughDay2), 0,
        max(0, self.ManureApp1_Metab_C + self.ManureApp2_Metab_C + self.ManureApp3_Metab_C + self.SurfLitterMetab_C + self.LeafLitterMetabIn_C + self.StemLitterMetabIn_C -
        self.SurfLitterMetabResp_C - self.SurfLitterMetab2Active_C - self.Recollect_SurfMetabC - self.Burn_SurfMetabC)) # [Mg/ha]
        # self.report(self.SurfLitterMetab_C, "SrfLMtC")

        self.SurfLitterMetab_CTot = maptotal(self.SurfLitterMetab_C)/10000 * self.pixelsize # [Mg]
        self.SoilLitterMetab_N_Top = max(0, self.SoilLitterMetab_N_Top + ifthenelse(pcrand(self.Plough != 0, pcror(self.JulianDay == self.PloughDay1, self.JulianDay == self.PloughDay2)), self.SurfLitterMetab_N, 0))
        self.SurfLitterMetab_N = ifthenelse(pcrand(self.Plough != 0, pcror(self.JulianDay == self.PloughDay1, self.JulianDay == self.PloughDay2)), 0,
        max(0, self.ManureApp1_Metab_N + self.ManureApp2_Metab_N + self.ManureApp3_Metab_N + self.SurfLitterMetab_N + self.LeafLitterMetabIn_N + self.StemLitterMetabIn_N - self.SurfLitterMetab2Active_Nrel)) # [Mg/ha]
        # self.report(self.SurfLitterMetab_N, "SrfLMtN")
        self.SoilLitterMetab_P_Top = max(0, self.SoilLitterMetab_P_Top + ifthenelse(pcrand(self.Plough != 0, pcror(self.JulianDay == self.PloughDay1, self.JulianDay == self.PloughDay2)), self.SurfLitterMetab_P, 0))
        self.SurfLitterMetab_P = ifthenelse(pcrand(self.Plough != 0, pcror(self.JulianDay == self.PloughDay1, self.JulianDay == self.PloughDay2)), 0,
        max(0, self.ManureApp1_Metab_P + self.ManureApp2_Metab_P + self.ManureApp3_Metab_P + self.SurfLitterMetab_P + self.LeafLitterMetabIn_P + self.StemLitterMetabIn_P - self.SurfLitterMetab2Active_Prel)) # [Mg/ha]
        # self.report(self.SurfLitterMetab_P, "SrfLMtP")

        self.SoilLitterMetab_K_Top = max(0, self.SoilLitterMetab_K_Top + ifthenelse(pcrand(self.Plough != 0, pcror(self.JulianDay == self.PloughDay1, self.JulianDay == self.PloughDay2)), self.SurfLitterMetab_K, 0))
        self.SurfLitterMetab_K = ifthenelse(pcrand(self.Plough != 0, pcror(self.JulianDay == self.PloughDay1, self.JulianDay == self.PloughDay2)), 0,
        max(0, self.ManureApp1_K + self.ManureApp2_K + self.ManureApp3_K + self.SurfLitterMetab_K + self.LeafLitterMetabIn_K + self.StemLitterMetabIn_K - self.K_M_1)) # [Mg/ha]
        # self.report(self.SurfLitterMetab_K, "SrfLMtK")
        # ------ Surface litter transformations, structural  -----------------------------------------------
        self.SurfLitterStrucResp2Active_C = self.SurfLitterStruc_C * self.k_SurfLitterStruc * self.TempLimTop * self.WatLimTop * self.RespFracSurfLitterStruc2Active  # [Mg/ha]
        self.SurfLitterStruc2Active_C = self.SurfLitterStruc_C * self.k_SurfLitterStruc * self.TempLimTop * self.WatLimTop * (1 - self.RespFracSurfLitterStruc2Active)  # [Mg/ha]
        self.SurfLitterStruc2Active_Nrel = (self.SurfLitterStruc2Active_C + self.SurfLitterStrucResp2Active_C)/self.CN_Struc                               # [Mg/ha]
        self.SurfLitterStruc2Active_Nreq = self.SurfLitterStruc2Active_C/self.CN_Active                                                             # [Mg/ha]
        self.N_MI_2 = self.SurfLitterStruc2Active_Nrel - self.SurfLitterStruc2Active_Nreq                                                      # [Mg/ha]
        self.SurfLitterStruc2Active_Prel = (self.SurfLitterStruc2Active_C + self.SurfLitterStrucResp2Active_C)/self.CP_Struc # [Mg/ha]
        self.SurfLitterStruc2Active_Preq = self.SurfLitterStruc2Active_C/self.CP_Active # [Mg/ha]
        self.P_MI_2 = self.SurfLitterStruc2Active_Prel - self.SurfLitterStruc2Active_Preq          # [Mg/ha]

        self.SurfLitterStrucResp2Slow_C = self.SurfLitterStruc_C * self.k_SurfLitterStruc * self.TempLimTop * self.WatLimTop * self.RespFracLitterStruc2Slow   # [Mg/ha]
        self.SurfLitterStruc2Slow_C = self.SurfLitterStruc_C * self.k_SurfLitterStruc * self.TempLimTop * self.WatLimTop * (1 - self.RespFracLitterStruc2Slow)   # [Mg/ha]
        self.SurfLitterStruc2Slow_Nrel = (self.SurfLitterStruc2Slow_C + self.SurfLitterStrucResp2Slow_C)/self.CN_Struc                                         # [Mg/ha]
        self.SurfLitterStruc2Slow_Nreq = self.SurfLitterStruc2Slow_C/self.CN_Slow                                                                       # [Mg/ha]
        self.N_MI_3 = self.SurfLitterStruc2Slow_Nrel - self.SurfLitterStruc2Slow_Nreq                                                              # [Mg/ha]
        self.SurfLitterStruc2Slow_Prel = (self.SurfLitterStruc2Slow_C + self.SurfLitterStrucResp2Slow_C)/self.CP_Struc
        self.SurfLitterStruc2Slow_Preq = self.SurfLitterStruc2Slow_C/self.CP_Slow
        self.P_MI_3 = self.SurfLitterStruc2Slow_Prel - self.SurfLitterStruc2Slow_Preq                      # [Mg/ha]
        #self.report(self.P_MI_3, "PMIThre") ->write tss
        # ------ Surface litter balance, structural  -----------------------------------------------
        self.SoilLitterStruc_C_Top = max(0, self.SoilLitterStruc_C_Top +
        ifthenelse(pcror(pcrand(self.Plough != 0, self.JulianDay == self.PloughDay1), self.JulianDay == self.PloughDay2), self.SurfLitterStruc_C, 0))
        self.SurfLitterStruc_C = ifthenelse(pcror(pcrand(self.Plough != 0, self.JulianDay == self.PloughDay1), self.JulianDay == self.PloughDay2), 0,
        max(0, self.ManureApp1_Struc_C + self.ManureApp2_Struc_C + self.ManureApp3_Struc_C + self.SurfLitterStruc_C + self.LeafLitterStrucIn_C + self.StemLitterStrucIn_C
        - self.SurfLitterStruc2Active_C - self.SurfLitterStrucResp2Active_C - self.SurfLitterStruc2Slow_C - self.SurfLitterStrucResp2Slow_C
        - self.Recollect_SurfStrucC - self.Burn_SurfStrucC)) # [Mg/ha] Update
        # self.report(self.SurfLitterStruc_C, "SrfLStC")
        self.SurfLitterStruc_CTot = maptotal(self.SurfLitterStruc_C)/10000 * self.pixelsize # [Mg]
        self.SoilLitterStruc_N_Top = max(0, self.SoilLitterStruc_N_Top +
        ifthenelse(pcror(pcrand(self.Plough != 0, self.JulianDay == self.PloughDay1), self.JulianDay == self.PloughDay2), self.SurfLitterStruc_N, 0))
        self.SurfLitterStruc_N = ifthenelse(pcror(pcrand(self.Plough != 0, self.JulianDay == self.PloughDay1), self.JulianDay == self.PloughDay2), 0,
        max(0, self.ManureApp1_Struc_N + self.ManureApp2_Struc_N + self.ManureApp3_Struc_N + self.SurfLitterStruc_N + self.LeafLitterStrucIn_N + self.StemLitterStrucIn_N - self.SurfLitterStruc2Active_Nrel - self.SurfLitterStruc2Slow_Nrel)) # [Mg/ha] Balance
        # self.report(self.SurfLitterStruc_N, "SrfLStN")
        self.SoilLitterStruc_P_Top = max(0, self.SoilLitterStruc_P_Top +
        ifthenelse(pcror(pcrand(self.Plough != 0, self.JulianDay == self.PloughDay1), self.JulianDay == self.PloughDay2), self.SurfLitterStruc_P, 0))
        self.SurfLitterStruc_P = ifthenelse(pcror(pcrand(self.Plough != 0, self.JulianDay == self.PloughDay1), self.JulianDay == self.PloughDay2), 0,
        max(0, self.ManureApp1_Struc_P + self.ManureApp2_Struc_P + self.ManureApp3_Struc_P + self.SurfLitterStruc_P + self.LeafLitterStrucIn_P + self.StemLitterStrucIn_P - self.SurfLitterStruc2Active_Prel - self.SurfLitterStruc2Slow_Prel)) # [Mg/ha] Balance
        # self.report(self.SurfLitterStruc_P, "SrfLStP")

        self.ResiduePotInput_C_top = self.SurfLitterStruc_C + self.SurfLitterMetab_C # [Mg/ha]
        self.ResiduePotInput_C_top_CumAnn = ifthenelse(self.JulianDay == 1, 0, self.ResiduePotInput_C_top_CumAnn + self.ResiduePotInput_C_top)
        self.ResiduePotInput_N_top = self.SurfLitterStruc_N + self.SurfLitterMetab_N # [Mg/ha]
        self.ResiduePotInput_P_top = self.SurfLitterStruc_P + self.SurfLitterMetab_P # [Mg/ha]

        # --------------------------------------------------------------------------------------------------
        # ------ Root litter inputs, structural and metabolic  ---------------------------------------------
        self.RootLitterMetab_Share = max(0, min(1, 0.85 - 0.018 * self.Root_Lignin/self.NTar_rt)) # []
        self.RootLitterIn_DM_Top = ifthenelse(self.RootingDepth == 0, 0,
        (self.dWDrt + ifthenelse(pcrand(self.Annual != 0, self.D >= 2), self.Wrt, 0)) * min(self.TopSDepth, self.RootingDepth)/self.RootingDepth) # [Mg/ha]
        self.RootLitterIn_C_Top = self.RootLitterIn_DM_Top * 0.42 # [Mg/ha]
        self.RootLitterMetabIn_C_Top = self.RootLitterIn_C_Top * self.RootLitterMetab_Share# [Mg/ha]
        self.RootLitterStrucIn_C_Top = self.RootLitterIn_C_Top - self.RootLitterMetabIn_C_Top # [Mg/ha]
        self.RootLitterStrucIn_N_Top = self.RootLitterStrucIn_C_Top/self.CN_Struc # [Mg/ha]
        self.RootLitterMetabIn_N_Top = self.RootLitterIn_DM_Top * self.NTar_rt - self.RootLitterStrucIn_N_Top # [Mg/ha]
        self.RootLitterStrucIn_P_Top = self.RootLitterStrucIn_C_Top/self.CP_Struc # [Mg/ha]
        self.RootLitterMetabIn_P_Top = max(0, self.RootLitterIn_DM_Top * self.PTar_rt - self.RootLitterStrucIn_P_Top) # [Mg/ha]
        self.RootLitterMetabIn_K_Top = self.RootLitterIn_DM_Top * self.KTar_rt # [Mg/ha]

        self.TotalLitterIn_C_Top = self.RootLitterIn_C_Top + self.AbovegroundLitterIn_C# [Mg/ha]

        # ------ Soil litter transformations, metabolic  -----------------------------------------------
        self.CN_SoilLitterMetab_Top = ifthenelse(self.SoilLitterMetab_N_Top == 0, 25, max(10, self.SoilLitterMetab_C_Top/self.SoilLitterMetab_N_Top)) # []
        self.SoilLitterMetabResp_C_Top = ifthenelse(self.CN_SoilLitterMetab_Top > 1.75 * self.CNtarget_Metab, 0,
        self.SoilLitterMetab_C_Top * self.k_SoilLitterMetabTop * self.TempLimTop * self.WatLimTop * self.RespFracGeneral)     # [Mg/ha]
        self.SoilLitterMetab2Active_C_Top = ifthenelse(self.CN_SoilLitterMetab_Top > 1.75 * self.CNtarget_Metab, 0,
        self.SoilLitterMetab_C_Top * self.k_SoilLitterMetabTop * self.TempLimTop * self.WatLimTop * (1 - self.RespFracGeneral))    # [Mg/ha]
        self.SoilLitterMetab2Active_Nrel_Top = ifthenelse(self.CN_SoilLitterMetab_Top == 0, 0, (self.SoilLitterMetab2Active_C_Top + self.SoilLitterMetabResp_C_Top)/self.CN_SoilLitterMetab_Top)   # [Mg/ha]
        self.SoilLitterMetab2Active_Nreq_Top = self.SoilLitterMetab2Active_C_Top/self.CN_Active    # [Mg/ha]
        self.N_MI_4_Top = self.SoilLitterMetab2Active_Nrel_Top - self.SoilLitterMetab2Active_Nreq_Top    # [Mg/ha]
        self.SoilLitterMetab2Active_Prel_Top = ifthenelse(self.CP_SoilLitterMetab_Top == 0, 0,
        (self.SoilLitterMetab2Active_C_Top + self.SoilLitterMetabResp_C_Top)/self.CP_SoilLitterMetab_Top) # [Mg/ha]
        self.SoilLitterMetab2Active_Preq_Top = self.SoilLitterMetab2Active_C_Top/self.CP_Active # [Mg/ha]
        self.P_MI_4_Top = self.SoilLitterMetab2Active_Prel_Top - self.SoilLitterMetab2Active_Preq_Top # [Mg/ha]
        self.K_M_4_Top = self.SoilLitterMetab_K_Top * self.K_relrate # [Mg/ha]

        # ------ Soil litter balance, metabolic  -----------------------------------------------
        self.SoilLitterMetab_C_Top = max(0, self.SoilLitterMetab_C_Top + self.RootLitterMetabIn_C_Top
        - self.SoilLitterMetabResp_C_Top - self.SoilLitterMetab2Active_C_Top)   # [Mg/ha]
        self.SoilLitterMetab_C_TopTot = maptotal(self.SoilLitterMetab_C_Top)/10000 * self.pixelsize # [Mg]
        self.SoilLitterMetab_N_Top = max(0, self.SoilLitterMetab_N_Top + self.RootLitterMetabIn_N_Top
        - self.SoilLitterMetab2Active_Nrel_Top)  # [Mg/ha]
        self.CN_SurfLitterMetab = ifthenelse(self.SurfLitterMetab_N == 0, 25, min(25, max(10, self.SurfLitterMetab_C/self.SurfLitterMetab_N)))  # []
        self.SoilLitterMetab_P_Top = max(0, self.SoilLitterMetab_P_Top + self.RootLitterMetabIn_P_Top - self.SoilLitterMetab2Active_Prel_Top)  # [Mg/ha]
        self.CP_SurfLitterMetab = ifthenelse(self.SurfLitterMetab_P == 0, 500, min(500, max(90, self.SurfLitterMetab_C/self.SurfLitterMetab_P)))  # []
        self.SoilLitterMetab_K_Top = max(0, self.SoilLitterMetab_K_Top + self.RootLitterMetabIn_K_Top - self.K_M_4_Top)  # [Mg/ha]
        # self.report(self.SoilLitterMetab_K_Top, "SLMetKT") ->write tss
        # -----------------------------------------------------------------------------------------------
        # ------ Soil litter transformations, structural  -----------------------------------------------
        self.SoilLitterStruc2ActiveResp_C_Top = self.SoilLitterStruc_C_Top * self.k_SoilLitterStrucTop * self.TempLimTop * self.WatLimTop * self.RespFracGeneral    # [Mg/ha]
        self.SoilLitterStruc2Active_C_Top = self.SoilLitterStruc_C_Top * self.k_SoilLitterStrucTop * self.TempLimTop * self.WatLimTop * (1 - self.RespFracGeneral)    # [Mg/ha]
        self.SoilLitterStruc2Active_Nrel_Top = (self.SoilLitterStruc2Active_C_Top + self.SoilLitterStruc2ActiveResp_C_Top)/self.CN_Struc # [Mg/ha]
        self.SoilLitterStruc2Active_Nreq_Top = self.SoilLitterStruc2Active_C_Top/self.CN_Active   # [Mg/ha]
        self.N_MI_5_Top = self.SoilLitterStruc2Active_Nrel_Top - self.SoilLitterStruc2Active_Nreq_Top    # [Mg/ha]
        self.SoilLitterStruc2Active_Prel_Top = (self.SoilLitterStruc2Active_C_Top + self.SoilLitterStruc2ActiveResp_C_Top)/self.CP_Struc  # [Mg/ha]
        self.SoilLitterStruc2Active_Preq_Top = self.SoilLitterStruc2Active_C_Top/self.CP_Active  # [Mg/ha]
        self.P_MI_5_Top = self.SoilLitterStruc2Active_Prel_Top - self.SoilLitterStruc2Active_Preq_Top    # [Mg/ha]

        self.SoilLitterStruc2SlowResp_C_Top = self.SoilLitterStruc_C_Top * self.k_SoilLitterStrucTop * self.TempLimTop * self.WatLimTop * self.RespFracLitterStruc2Slow # [Mg/ha]
        self.SoilLitterStruc2Slow_C_Top = self.SoilLitterStruc_C_Top * self.k_SoilLitterStrucTop * self.TempLimTop * self.WatLimTop * (1 - self.RespFracLitterStruc2Slow) # [Mg/ha]
        self.SoilLitterStruc2Slow_Nrel_Top = (self.SoilLitterStruc2Slow_C_Top + self.SoilLitterStruc2SlowResp_C_Top)/self.CN_Struc  # [Mg/ha]
        self.SoilLitterStruc2Slow_Nreq_Top = self.SoilLitterStruc2Slow_C_Top/self.CN_Slow # [Mg/ha]
        self.N_MI_6_Top = self.SoilLitterStruc2Slow_Nrel_Top - self.SoilLitterStruc2Slow_Nreq_Top # [Mg/ha]
        self.SoilLitterStruc2Slow_Prel_Top = (self.SoilLitterStruc2Slow_C_Top + self.SoilLitterStruc2SlowResp_C_Top)/self.CP_Struc
        self.SoilLitterStruc2Slow_Preq_Top = self.SoilLitterStruc2Slow_C_Top/self.CP_Slow
        self.P_MI_6_Top = self.SoilLitterStruc2Slow_Prel_Top - self.SoilLitterStruc2Slow_Preq_Top            # [Mg/ha]

        # ------ Soil litter balance, structural  -----------------------------------------------
        self.SoilLitterStruc_C_Top = max(0, self.SoilLitterStruc_C_Top + self.RootLitterStrucIn_C_Top
        - self.SoilLitterStruc2Active_C_Top - self.SoilLitterStruc2ActiveResp_C_Top - self.SoilLitterStruc2Slow_C_Top - self.SoilLitterStruc2SlowResp_C_Top)     # [Mg/ha]
        self.SoilLitterStruc_C_TopTot = maptotal(self.SoilLitterStruc_C_Top)/10000 * self.pixelsize # [Mg]
        self.SoilLitterStruc_N_Top = max(0, self.SoilLitterStruc_N_Top + self.RootLitterStrucIn_N_Top
        - self.SoilLitterStruc2Active_Nrel_Top - self.SoilLitterStruc2Slow_Nrel_Top)   # [Mg/ha]
        self.SoilLitterStruc_P_Top = max(0, self.SoilLitterStruc_P_Top + self.RootLitterStrucIn_P_Top
        - self.SoilLitterStruc2Active_Prel_Top - self.SoilLitterStruc2Slow_Prel_Top)   # [Mg/ha]

        # ---------------------------------------------------------------------------
        # ------ SOM transformations  -----------------------------------------------
        self.ActiveResp_C_Top = self.Active_C_Top * self.k_ActiveTop * self.WatLimTop * self.TempLimTop * (0.85 - 0.68 * (1 - self.SandTop)) # [Mg/ha]
        self.Active2Slow_C_Top = self.Active_C_Top * self.k_ActiveTop * self.WatLimTop * self.TempLimTop * (1 - (0.85 - 0.68 * (1 - self.SandTop)) - 0.004) # [Mg/ha]
        self.Active2Passive_C_Top = self.Active_C_Top * self.k_ActiveTop * self.WatLimTop * self.TempLimTop * 0.004                # [Mg/ha]
        self.Active_Nrel_Top = (self.Active2Slow_C_Top + self.Active2Passive_C_Top + self.ActiveResp_C_Top)/self.CN_Active
        self.Active2Slow_Nreq_Top = self.Active2Slow_C_Top/self.CN_Slow                 # [Mg/ha]
        self.Active2Passive_Nreq_Top = self.Active2Passive_C_Top/self.CN_Passive        # [Mg/ha]
        self.N_MI_Active_Top = self.Active_Nrel_Top - self.Active2Slow_Nreq_Top - self.Active2Passive_Nreq_Top # [Mg/ha]
        self.Active_Prel_Top = (self.Active2Slow_C_Top + self.Active2Passive_C_Top + self.ActiveResp_C_Top)/self.CP_Active # [Mg/ha]
        self.Active2Slow_Preq_Top = self.Active2Slow_C_Top/self.CP_Slow # [Mg/ha]
        self.Active2Passive_Preq_Top = self.Active2Passive_C_Top/self.CP_Passive # [Mg/ha]
        self.P_MI_Active_Top = self.Active_Prel_Top - self.Active2Slow_Preq_Top - self.Active2Passive_Preq_Top # [Mg/ha]

        self.SlowResp_C_Top = self.Slow_C_Top * self.k_SlowTop * self.WatLimTop * self.TempLimTop * self.RespFracGeneral  # [Mg/ha]
        self.Slow2Active_C_Top = self.Slow_C_Top * self.k_SlowTop * self.WatLimTop * self.TempLimTop * 0.42          # [Mg/ha]
        self.Slow2Passive_C_Top = self.Slow_C_Top * self.k_SlowTop * self.WatLimTop * self.TempLimTop * 0.03         # [Mg/ha]
        self.Slow_Nrel_Top = (self.Slow2Active_C_Top + self.Slow2Passive_C_Top + self.SlowResp_C_Top)/self.CN_Slow # [Mg/ha]
        self.Slow2Active_Nreq_Top = self.Slow2Active_C_Top/self.CN_Active                    # [Mg/ha]
        self.Slow2Passive_Nreq_Top = self.Slow2Passive_C_Top/self.CN_Passive                 # [Mg/ha]
        self.N_MI_Slow_Top = self.Slow_Nrel_Top - self.Slow2Active_Nreq_Top - self.Slow2Passive_Nreq_Top  # [Mg/ha]
        self.Slow_Prel_Top = (self.Slow2Active_C_Top + self.Slow2Passive_C_Top + self.SlowResp_C_Top)/self.CP_Slow # [Mg/ha]
        self.Slow2Active_Preq_Top = self.Slow2Active_C_Top/self.CP_Active # [Mg/ha]
        self.Slow2Passive_Preq_Top = self.Slow2Passive_C_Top/self.CP_Passive # [Mg/ha]
        self.P_MI_Slow_Top = self.Slow_Prel_Top - self.Slow2Active_Preq_Top - self.Slow2Passive_Preq_Top # [Mg/ha]

        self.PassiveResp_C_Top = self.Passive_C_Top * self.k_PassiveTop * self.WatLimTop * self.TempLimTop * self.RespFracGeneral    # [Mg/ha]
        self.Passive2Active_C_Top = self.Passive_C_Top * self.k_PassiveTop * self.WatLimTop * self.TempLimTop * (1 - self.RespFracGeneral) # [Mg/ha]
        self.Passive2Active_Nrel_Top = (self.Passive2Active_C_Top + self.PassiveResp_C_Top)/self.CN_Passive    # [Mg/ha]
        self.Passive2Active_Nreq_Top = self.Passive2Active_C_Top/self.CN_Active                         # [Mg/ha]
        self.N_MI_Passive_Top = self.Passive2Active_Nrel_Top - self.Passive2Active_Nreq_Top               # [Mg/ha]
        self.Passive2Active_Prel_Top = (self.Passive2Active_C_Top + self.PassiveResp_C_Top)/self.CP_Passive # [Mg/ha]
        self.Passive2Active_Preq_Top = self.Passive2Active_C_Top/self.CP_Active # [Mg/ha]
        self.P_MI_Passive_Top = self.Passive2Active_Prel_Top - self.Passive2Active_Preq_Top  # [Mg/ha]
        #self.report(self.P_MI_Passive_Top, "PMIPasT") ->write tss
        # ------ SOM balances topsoil  -----------------------------------------------
        self.Active_C_Top = max(0, self.Active_C_Top + self.SurfLitterMetab2Active_C + self.SurfLitterStruc2Active_C + self.SoilLitterMetab2Active_C_Top
        + self.SoilLitterStruc2Active_C_Top + self.Slow2Active_C_Top + self.Passive2Active_C_Top
        - self.Active2Slow_C_Top - self.Active2Passive_C_Top - self.ActiveResp_C_Top - self.Active_C_Erod_PixTop + self.Act_C_Dep)  # [Mg/ha]
        # self.report(self.Active_C_Top, "actct")
        self.Active_C_TopTot = maptotal(self.Active_C_Top)/10000 * self.pixelsize  # [Mg]
        self.Active_N_Top = max(0, self.Active_N_Top + self.SurfLitterMetab2Active_Nreq + self.SurfLitterStruc2Active_Nreq + self.SoilLitterMetab2Active_Nreq_Top +
        self.SoilLitterStruc2Active_Nreq_Top + self.Slow2Active_Nreq_Top + self.Passive2Active_Nreq_Top - self.Active_Nrel_Top) # [Mg/ha]
        # self.report(self.Active_N_Top, "actnt")
        self.Active_P_Top = max(0, self.Active_P_Top + self.SurfLitterMetab2Active_Preq + self.SurfLitterStruc2Active_Preq + self.SoilLitterMetab2Active_Preq_Top +
        self.SoilLitterStruc2Active_Preq_Top + self.Slow2Active_Preq_Top + self.Passive2Active_Preq_Top - self.Active_Prel_Top) # [Mg/ha]
        # self.report(self.Active_P_Top, "actpt")

        self.Slow_C_Top = max(0, self.Slow_C_Top + self.SurfLitterStruc2Slow_C + self.SoilLitterStruc2Slow_C_Top + self.Active2Slow_C_Top - self.Slow2Active_C_Top - self.Slow2Passive_C_Top - self.SlowResp_C_Top - self.Slow_C_Erod_PixTop + self.Slow_C_Dep) # [Mg/ha]
        # self.report(self.Slow_C_Top, "sloct")
        self.Slow_C_TopTot = maptotal(self.Slow_C_Top)/10000 * self.pixelsize # [Mg]
        self.Slow_N_Top = max(0, self.Slow_N_Top + self.SurfLitterStruc2Slow_Nreq + self.SoilLitterStruc2Slow_Nreq_Top + self.Active2Slow_Nreq_Top - self.Slow_Nrel_Top) # [Mg/ha]
        # self.report(self.Slow_N_Top, "slont")
        self.Slow_P_Top = max(0, self.Slow_P_Top + self.SurfLitterStruc2Slow_Preq + self.SoilLitterStruc2Slow_Preq_Top + self.Active2Slow_Preq_Top - self.Slow_Prel_Top) # [Mg/ha]
        # self.report(self.Slow_P_Top, "slopt")

        self.Passive_C_Top = max(0, self.Passive_C_Top + self.Active2Passive_C_Top + self.Slow2Passive_C_Top - self.Passive2Active_C_Top - self.PassiveResp_C_Top - self.Passive_C_Erod_PixTop + self.Pass_C_Dep)  # [Mg/ha]
        # self.report(self.Passive_C_Top, "pasct")
        self.Passive_N_Top = max(0, self.Passive_N_Top + self.Active2Passive_Nreq_Top + self.Slow2Passive_Nreq_Top - self.Passive2Active_Nrel_Top) # [Mg/ha]
        # self.report(self.Passive_N_Top, "pasnt")
        self.Passive_P_Top = max(0, self.Passive_P_Top + self.Active2Passive_Preq_Top + self.Slow2Passive_Preq_Top - self.Passive2Active_Prel_Top) # [Mg/ha]
        # self.report(self.Passive_P_Top, "paspt")

        self.C_Total_Top = max(0, self.SurfLitterMetab_C + self.SurfLitterStruc_C + self.SoilLitterMetab_C_Top + self.SoilLitterStruc_C_Top + self.Active_C_Top + self.Slow_C_Top + self.Passive_C_Top)   # [Mg/ha]
        #self.report(self.C_Total_Top, "CTotTop") anderes Format in txt
        self.CO2_C_Total_Top = (self.SurfLitterMetabResp_C + self.SurfLitterStrucResp2Active_C + self.SurfLitterStrucResp2Slow_C + self.SoilLitterMetabResp_C_Top +
        self.SoilLitterStruc2ActiveResp_C_Top + self.SoilLitterStruc2SlowResp_C_Top + self.ActiveResp_C_Top + self.SlowResp_C_Top + self.PassiveResp_C_Top +
        self.Burn_SurfMetabC + self.Burn_SurfStrucC)  # [Mg/ha]

        # ------ N mineralisation / immobilisation, total  -----------------------------------------
        self.N_MinImm_Top = self.N_MI_1 + self.N_MI_2 + self.N_MI_3 + self.N_MI_4_Top + self.N_MI_5_Top + self.N_MI_6_Top + self.N_MI_Active_Top + self.N_MI_Slow_Top + self.N_MI_Passive_Top # [Mg/ha]
        self.N_MinImm_Top_Cum = self.N_MinImm_Top_Cum + self.N_MinImm_Top
        # self.report(self.N_MinImm_Top_Cum, "nminimC")
        # ------ P mineralisation / immobilisation, total  ---------------------------------
        self.P_MinImm_Top = self.P_MI_1 + self.P_MI_2 + self.P_MI_3 + self.P_MI_4_Top + self.P_MI_5_Top + self.P_MI_6_Top + self.P_MI_Active_Top + self.P_MI_Slow_Top + self.P_MI_Passive_Top # [Mg/ha]
        # self.report(self.P_MinImm_Top, "pminimt")

        # self.P_MinImm_Top = ifthenelse(self.P_MinImm_Top > 0, self.P_MinImm_Top * (1 - self.P_SorpCoeff), self.P_MinImm_Top)

        # ------ K mineralisation, total  -----------------------------------------------
        self.K_min_Top = self.K_M_1 + self.K_M_4_Top # [Mg/ha]
        # self.report(self.K_min_Top, "kmint")
        # ---------------------------------------------------------------------
        # ------ Subsoil  -----------------------------------------------------
        # ---------------------------------------------------------------------
        self.TempLimSub = 1.026 * exp( - 0.5 * ((self.SoilTSub - 31.5)/8.871) ** 2.)  # []
        # self.report(self.TempLimSub, "tlims")
        self.WatLimSub = ifthenelse(pcror(self.FCSub == 0, exp( - 6. * self.SubWat/self.FCSub) ==  - 0.25), 0, 1/(1. + 4 * exp( - 6. * self.SubWat/self.FCSub))) # []
        # self.report(self.WatLimSub, "wlims")
        # -----------------------------------------------------------------------------------
        # ------ Root litter inputs, structural and metabolic  ------------------------------
        self.RootLitterIn_DM_Sub = ifthenelse(self.RootingDepth == 0, 0,
        (self.dWDrt + ifthenelse(pcrand(self.Annual != 0, self.D >= 2), self.Wrt, 0)) * max(0, self.RootingDepth - self.TopSDepth)/self.RootingDepth) # [Mg/ha]
        self.RootLitterIn_C_Sub = self.RootLitterIn_DM_Sub * 0.42 # [Mg/ha]
        self.RootLitterMetabIn_C_Sub = self.RootLitterIn_C_Sub * self.RootLitterMetab_Share# [Mg/ha]
        self.RootLitterStrucIn_C_Sub = self.RootLitterIn_C_Sub - self.RootLitterMetabIn_C_Sub # [Mg/ha]

        self.RootLitterStrucIn_N_Sub = self.RootLitterStrucIn_C_Sub/self.CN_Struc # [Mg/ha]
        self.RootLitterMetabIn_N_Sub = max(0, self.RootLitterIn_DM_Sub * self.NTar_rt - self.RootLitterStrucIn_N_Sub) # [Mg/ha]
        self.RootLitterStrucIn_P_Sub = self.RootLitterStrucIn_C_Sub/self.CP_Struc # [Mg/ha]
        self.RootLitterMetabIn_P_Sub = max(0, self.RootLitterIn_DM_Sub * self.PTar_rt - self.RootLitterStrucIn_P_Sub) # [Mg/ha]
        self.RootLitterMetabIn_K_Sub = self.RootLitterIn_DM_Sub * self.KTar_rt # [Mg/ha]

        # ------ Soil litter flows, metabolic  -----------------------------------------------
        self.CN_SoilLitterMetab_Sub = ifthenelse(self.SoilLitterMetab_N_Sub == 0, 25, max(10, self.SoilLitterMetab_C_Sub/self.SoilLitterMetab_N_Sub))  # []
        self.SoilLitterMetabResp_C_Sub = ifthenelse(self.CN_SoilLitterMetab_Sub > 1.75 * self.CNtarget_Metab, 0,
        self.SoilLitterMetab_C_Sub * self.k_SoilLitterMetabSub * self.TempLimSub * self.WatLimSub * self.RespFracGeneral)     # [Mg/ha]
        self.SoilLitterMetab2Active_C_Sub = ifthenelse(self.CN_SoilLitterMetab_Sub > 1.75 * self.CNtarget_Metab, 0,
        self.SoilLitterMetab_C_Sub * self.k_SoilLitterMetabSub * self.TempLimSub * self.WatLimSub * (1 - self.RespFracGeneral))    # [Mg/ha]
        self.SoilLitterMetab2Active_Nrel_Sub = ifthenelse(self.CN_SoilLitterMetab_Sub == 0, 0, (self.SoilLitterMetab2Active_C_Sub + self.SoilLitterMetabResp_C_Sub)/self.CN_SoilLitterMetab_Sub)   # [Mg/ha]
        self.SoilLitterMetab2Active_Nreq_Sub = self.SoilLitterMetab2Active_C_Sub/self.CN_Active    # [Mg/ha]
        self.N_MI_4_Sub = self.SoilLitterMetab2Active_Nrel_Sub - self.SoilLitterMetab2Active_Nreq_Sub    # [Mg/ha]
        self.SoilLitterMetab2Active_Prel_Sub = ifthenelse(self.CP_SoilLitterMetab_Sub == 0, 0,
        (self.SoilLitterMetab2Active_C_Sub + self.SoilLitterMetabResp_C_Sub)/self.CP_SoilLitterMetab_Sub)
        self.SoilLitterMetab2Active_Preq_Sub = self.SoilLitterMetab2Active_C_Sub/self.CP_Active
        self.P_MI_4_Sub = self.SoilLitterMetab2Active_Prel_Sub - self.SoilLitterMetab2Active_Preq_Sub # [Mg/ha]
        self.K_M_4_Sub = self.SoilLitterMetab_K_Sub * self.K_relrate

        # ------ Soil litter stocks, metabolic  -----------------------------------------------
        self.SoilLitterMetab_C_Sub = max(0, self.SoilLitterMetab_C_Sub + self.RootLitterMetabIn_C_Sub - self.SoilLitterMetabResp_C_Sub - self.SoilLitterMetab2Active_C_Sub)   # [Mg/ha]
        self.SoilLitterMetab_C_SubTot = maptotal(self.SoilLitterMetab_C_Sub)/10000 * self.pixelsize # [Mg]
        self.SoilLitterMetab_N_Sub = max(0, self.SoilLitterMetab_N_Sub + self.RootLitterMetabIn_N_Sub - self.SoilLitterMetab2Active_Nrel_Sub)  # [Mg/ha]
        self.SoilLitterMetab_P_Sub = max(0, self.SoilLitterMetab_P_Sub + self.RootLitterMetabIn_P_Sub - self.SoilLitterMetab2Active_Prel_Sub)  # [Mg/ha]
        self.SoilLitterMetab_K_Sub = max(0, self.SoilLitterMetab_K_Sub + self.RootLitterMetabIn_K_Sub - self.K_M_4_Sub)  # [Mg/ha]
        # -------------------------------------------------------------------------------------
        # ------ Soil litter flows, structural  -----------------------------------------------
        self.SoilLitterStruc2ActiveResp_C_Sub = self.SoilLitterStruc_C_Sub * self.k_SoilLitterStrucSub * self.TempLimSub * self.WatLimSub * self.RespFracGeneral    # [Mg/ha]
        self.SoilLitterStruc2Active_C_Sub = self.SoilLitterStruc_C_Sub * self.k_SoilLitterStrucSub * self.TempLimSub * self.WatLimSub * (1 - self.RespFracGeneral)    # [Mg/ha]
        self.SoilLitterStruc2Active_Nrel_Sub = (self.SoilLitterStruc2Active_C_Sub + self.SoilLitterStruc2ActiveResp_C_Sub)/self.CN_Struc                             # [Mg/ha]
        self.SoilLitterStruc2Active_Nreq_Sub = self.SoilLitterStruc2Active_C_Sub/self.CN_Active                                                               # [Mg/ha]
        self.N_MI_5_Sub = self.SoilLitterStruc2Active_Nrel_Sub - self.SoilLitterStruc2Active_Nreq_Sub                                                    # [Mg/ha]
        self.SoilLitterStruc2Active_Prel_Sub = (self.SoilLitterStruc2Active_C_Sub + self.SoilLitterStruc2ActiveResp_C_Sub)/self.CP_Struc
        self.SoilLitterStruc2Active_Preq_Sub = self.SoilLitterStruc2Active_C_Sub/self.CP_Active
        self.P_MI_5_Sub = self.SoilLitterStruc2Active_Prel_Sub - self.SoilLitterStruc2Active_Preq_Sub    # [Mg/ha]

        self.SoilLitterStruc2SlowResp_C_Sub = self.SoilLitterStruc_C_Sub * self.k_SoilLitterStrucSub * self.TempLimSub * self.WatLimSub * self.RespFracLitterStruc2Slow # [Mg/ha]
        self.SoilLitterStruc2Slow_C_Sub = self.SoilLitterStruc_C_Sub * self.k_SoilLitterStrucSub * self.TempLimSub * self.WatLimSub * (1 - self.RespFracLitterStruc2Slow) # [Mg/ha]
        self.SoilLitterStruc2Slow_Nrel_Sub = (self.SoilLitterStruc2Slow_C_Sub + self.SoilLitterStruc2SlowResp_C_Sub)/self.CN_Struc # [Mg/ha]
        self.SoilLitterStruc2Slow_Nreq_Sub = self.SoilLitterStruc2Slow_C_Sub/self.CN_Slow # [Mg/ha]
        self.N_MI_6_Sub = self.SoilLitterStruc2Slow_Nrel_Sub - self.SoilLitterStruc2Slow_Nreq_Sub  # [Mg/ha]
        self.SoilLitterStruc2Slow_Prel_Sub = (self.SoilLitterStruc2Slow_C_Sub + self.SoilLitterStruc2SlowResp_C_Sub)/self.CP_Struc # [Mg/ha]
        self.SoilLitterStruc2Slow_Preq_Sub = self.SoilLitterStruc2Slow_C_Sub/self.CP_Slow # [Mg/ha]
        self.P_MI_6_Sub = self.SoilLitterStruc2Slow_Prel_Sub - self.SoilLitterStruc2Slow_Preq_Sub  # [Mg/ha]

        # ------ Soil litter stocks, structural  -----------------------------------------------
        self.SoilLitterStruc_C_Sub = max(0, self.SoilLitterStruc_C_Sub + self.RootLitterStrucIn_C_Sub - self.SoilLitterStruc2Active_C_Sub - self.SoilLitterStruc2ActiveResp_C_Sub - self.SoilLitterStruc2Slow_C_Sub - self.SoilLitterStruc2SlowResp_C_Sub)     # [Mg/ha]
        self.SoilLitterStruc_C_SubTot = maptotal(self.SoilLitterStruc_C_Sub)/10000 * self.pixelsize # [Mg]
        self.SoilLitterStruc_N_Sub = max(0, self.SoilLitterStruc_N_Sub + self.RootLitterStrucIn_N_Sub - self.SoilLitterStruc2Active_Nrel_Sub - self.SoilLitterStruc2Slow_Nrel_Sub)   # [Mg/ha]
        self.SoilLitterStruc_P_Sub = max(0, self.SoilLitterStruc_P_Sub + self.RootLitterStrucIn_P_Sub - self.SoilLitterStruc2Active_Nrel_Sub - self.SoilLitterStruc2Slow_Nrel_Sub)   # [Mg/ha]

        # -----------------------------------------------------------------
        # ------ SOM flows  -----------------------------------------------
        self.ActiveResp_C_Sub = self.Active_C_Sub * self.k_ActiveSub * self.WatLimSub * self.TempLimSub * (0.85 - 0.68 * (1 - self.SandSub)) # [Mg/ha]
        self.Active2Slow_C_Sub = self.Active_C_Sub * self.k_ActiveSub * self.WatLimSub * self.TempLimSub * (1 - (0.85 - 0.68 * (1 - self.SandSub)) - 0.004) # [Mg/ha]
        self.Active2Passive_C_Sub = self.Active_C_Sub * self.k_ActiveSub * self.WatLimSub * self.TempLimSub * 0.004                # [Mg/ha]
        self.Active_Nrel_Sub = (self.Active2Slow_C_Sub + self.Active2Passive_C_Sub + self.ActiveResp_C_Sub)/self.CN_Active
        self.Active2Slow_Nreq_Sub = self.Active2Slow_C_Sub/self.CN_Slow                 # [Mg/ha]
        self.Active2Passive_Nreq_Sub = self.Active2Passive_C_Sub/self.CN_Passive        # [Mg/ha]
        self.N_MI_Active_Sub = self.Active_Nrel_Sub - self.Active2Slow_Nreq_Sub - self.Active2Passive_Nreq_Sub # [Mg/ha]
        self.Active_Prel_Sub = (self.Active2Slow_C_Sub + self.Active2Passive_C_Sub + self.ActiveResp_C_Sub)/self.CP_Active
        self.Active2Slow_Preq_Sub = self.Active2Slow_C_Sub/self.CP_Slow
        self.Active2Passive_Preq_Sub = self.Active2Passive_C_Sub/self.CP_Passive
        self.P_MI_Active_Sub = self.Active_Prel_Sub - self.Active2Slow_Preq_Sub - self.Active2Passive_Preq_Sub # [Mg/ha]

        self.SlowResp_C_Sub = self.Slow_C_Sub * self.k_SlowSub * self.WatLimSub * self.TempLimSub * self.RespFracGeneral  # [Mg/ha]
        self.Slow2Active_C_Sub = self.Slow_C_Sub * self.k_SlowSub * self.WatLimSub * self.TempLimSub * 0.42          # [Mg/ha]
        self.Slow2Passive_C_Sub = self.Slow_C_Sub * self.k_SlowSub * self.WatLimSub * self.TempLimSub * 0.03         # [Mg/ha]
        self.Slow_Nrel_Sub = (self.Slow2Active_C_Sub + self.Slow2Passive_C_Sub + self.SlowResp_C_Sub)/self.CN_Slow # [Mg/ha]
        self.Slow2Active_Nreq_Sub = self.Slow2Active_C_Sub/self.CN_Active                    # [Mg/ha]
        self.Slow2Passive_Nreq_Sub = self.Slow2Passive_C_Sub/self.CN_Passive                 # [Mg/ha]
        self.N_MI_Slow_Sub = self.Slow_Nrel_Sub - self.Slow2Active_Nreq_Sub - self.Slow2Passive_Nreq_Sub  # [Mg/ha]
        self.Slow_Prel_Sub = (self.Slow2Active_C_Sub + self.Slow2Passive_C_Sub + self.SlowResp_C_Sub)/self.CP_Slow
        self.Slow2Active_Preq_Sub = self.Slow2Active_C_Sub/self.CP_Active
        self.Slow2Passive_Preq_Sub = self.Slow2Passive_C_Sub/self.CP_Passive
        self.P_MI_Slow_Sub = self.Slow_Prel_Sub - self.Slow2Active_Preq_Sub - self.Slow2Passive_Preq_Sub # [Mg/ha]

        self.PassiveResp_C_Sub = self.Passive_C_Sub * self.k_PassiveSub * self.WatLimSub * self.TempLimSub * self.RespFracGeneral    # [Mg/ha]
        self.Passive2Active_C_Sub = self.Passive_C_Sub * self.k_PassiveSub * self.WatLimSub * self.TempLimSub * (1 - self.RespFracGeneral) # [Mg/ha]
        self.Passive2Active_Nrel_Sub = (self.Passive2Active_C_Sub + self.PassiveResp_C_Sub)/self.CN_Passive    # [Mg/ha]
        self.Passive2Active_Nreq_Sub = self.Passive2Active_C_Sub/self.CN_Active                         # [Mg/ha]
        self.N_MI_Passive_Sub = self.Passive2Active_Nrel_Sub - self.Passive2Active_Nreq_Sub               # [Mg/ha]
        self.Passive2Active_Prel_Sub = (self.Passive2Active_C_Sub + self.PassiveResp_C_Sub)/self.CP_Passive # [Mg/ha]
        self.Passive2Active_Preq_Sub = self.Passive2Active_C_Sub/self.CP_Active # [Mg/ha]
        self.P_MI_Passive_Sub = self.Passive2Active_Prel_Sub - self.Passive2Active_Preq_Sub  # [Mg/ha]
        #self.report(self.P_MI_Passive_Sub, "PMIPasS")
        # ------ SOM stocks subsoil  -----------------------------------------------
        self.Active_C_Sub = max(0, self.Active_C_Sub + self.SoilLitterMetab2Active_C_Sub + self.SoilLitterStruc2Active_C_Sub + self.Slow2Active_C_Sub + self.Passive2Active_C_Sub
        - self.Active2Slow_C_Sub - self.Active2Passive_C_Sub - self.ActiveResp_C_Sub - self.Active_C_Erod_PixSub)  # [Mg/ha]
        # self.report(self.Active_C_Sub, "actcs")
        self.Active_C_SubTot = maptotal(self.Active_C_Sub)/10000 * self.pixelsize  # [Mg]
        self.Active_N_Sub = max(0, self.Active_N_Sub + self.SoilLitterMetab2Active_Nreq_Sub + self.SoilLitterStruc2Active_Nreq_Sub + self.Slow2Active_Nreq_Sub + self.Passive2Active_Nreq_Sub - self.Active_Nrel_Sub) # [Mg/ha]
        # self.report(self.Active_N_Sub, "actns")
        self.Active_P_Sub = max(0, self.Active_P_Sub + self.SoilLitterMetab2Active_Preq_Sub + self.SoilLitterStruc2Active_Preq_Sub + self.Slow2Active_Preq_Sub + self.Passive2Active_Preq_Sub - self.Active_Prel_Sub) # [Mg/ha]
        # self.report(self.Active_P_Sub, "actps")

        self.Slow_C_Sub = max(0, self.Slow_C_Sub + self.SoilLitterStruc2Slow_C_Sub + self.Active2Slow_C_Sub - self.Slow2Active_C_Sub - self.Slow2Passive_C_Sub - self.SlowResp_C_Sub - self.Slow_C_Erod_PixSub) # [Mg/ha]
        # self.report(self.Slow_C_Sub, "slocs")
        self.Slow_C_SubTot = maptotal(self.Slow_C_Sub)/10000 * self.pixelsize # [Mg]
        self.Slow_N_Sub = max(0, self.Slow_N_Sub + self.SoilLitterStruc2Slow_Nreq_Sub + self.Active2Slow_Nreq_Sub - self.Slow_Nrel_Sub) # [Mg/ha]
        # self.report(self.Slow_N_Sub, "slons")
        self.Slow_P_Sub = max(0, self.Slow_P_Sub + self.SoilLitterStruc2Slow_Preq_Sub + self.Active2Slow_Preq_Sub - self.Slow_Prel_Sub) # [Mg/ha]
        # self.report(self.Slow_P_Sub, "slops")

        self.Passive_C_Sub = max(0, self.Passive_C_Sub + self.Active2Passive_C_Sub + self.Slow2Passive_C_Sub - self.Passive2Active_C_Sub - self.PassiveResp_C_Sub - self.Passive_C_Erod_PixSub)  # [Mg/ha]
        # self.report(self.Passive_C_Sub, "pascs")
        self.Passive_N_Sub = max(0, self.Passive_N_Sub + self.Active2Passive_Nreq_Sub + self.Slow2Passive_Nreq_Sub - self.Passive2Active_Nrel_Sub) # [Mg/ha]
        # self.report(self.Passive_N_Sub, "pasns")
        self.Passive_P_Sub = max(0, self.Passive_P_Sub + self.Active2Passive_Preq_Sub + self.Slow2Passive_Preq_Sub - self.Passive2Active_Prel_Sub)
        # self.report(self.Passive_P_Sub, "pasps")

        self.C_Total_Sub = self.SoilLitterMetab_C_Sub + self.SoilLitterStruc_C_Sub + self.Active_C_Sub + self.Slow_C_Sub + self.Passive_C_Sub # [Mg/ha]
        # self.report(self.C_Total_Sub, "CTotSub")
        self.CO2_C_Total_Sub = (self.SoilLitterMetabResp_C_Sub + self.SoilLitterStruc2ActiveResp_C_Sub + self.SoilLitterStruc2SlowResp_C_Sub + self.ActiveResp_C_Sub + self.SlowResp_C_Sub + self.PassiveResp_C_Sub)  # [Mg/ha]

        # ------ N mineralisation / immobilisation, total  -----------------------------------------------
        self.N_MinImm_Sub = self.N_MI_4_Sub + self.N_MI_5_Sub + self.N_MI_6_Sub + self.N_MI_Active_Sub + self.N_MI_Slow_Sub + self.N_MI_Passive_Sub    # [Mg/ha]
        self.N_MinImm_Sub_Cum = self.N_MinImm_Sub_Cum + self.N_MinImm_Sub
        # self.report(self.N_MinImm_Sub_Cum, "NMnImSC")
        # ------ P mineralisation / immobilisation, total  -----------------------------------------------
        self.P_MinImm_Sub = self.P_MI_4_Sub + self.P_MI_5_Sub + self.P_MI_6_Sub + self.P_MI_Active_Sub + self.P_MI_Slow_Sub + self.P_MI_Passive_Sub # [Mg/ha]
        # self.report(self.P_MinImm_Sub, "PMnImS")
        # ------ K mineralisation, total  -----------------------------------------------
        self.K_min_Sub = self.K_M_4_Sub
        # self.report(self.K_min_Sub, "kmins")

        # ------ Sum up over profile  -----------------------------------------------
        self.C_Total_Profile = max(0, self.C_Total_Top + self.C_Total_Sub) # [Mg/ha]
        self.C_Total_Profile_Tot = maptotal(self.C_Total_Profile)/10000 * self.pixelsize # [Mg]
        self.C_RootRespiration = self.MaintRespirationRoot/30. * 12 # [MgC/ha/d] 12/30 = Conversion from [MgCH2O/ha/d]
        # self.report(self.C_RootRespiration, "crootres")
        self.CO2_C_Profile = max(0, self.CO2_C_Total_Top + self.CO2_C_Total_Sub + self.C_RootRespiration)                       # [Mg/ha]
        self.CO2_C_ProfileTot = maptotal(self.CO2_C_Profile)/10000 * self.pixelsize # [Mg]
        self.CO2_C_Profile_Cum = self.CO2_C_Profile_Cum + self.CO2_C_Profile # [Mg/ha]
        # self.report(self.CO2_C_Profile_Cum, "CO2ProfC")
        self.CO2_C_Profile_CumTot = maptotal(self.CO2_C_Profile_Cum)/10000 * self.pixelsize # [Mg]
        #self.report(self.CO2_C_Profile_CumTot, "CO2PrfC") anderes Format
        # ------ Overall C in vegetation and soil  -----------------------------------------------
        # C_Veg_Soil_Tot = C_Veg_Tot + self.C_Total_Profile_Tot
        # # report cvstot.out = timeoutput(TestPoints, C_Veg_Soil_Tot)
        # ------------- USER INPUT ----------------------------------------------------------
        # Give threshold slope in decimal % for stream initialisation #################
        # Give threshold slope length in metres for stream initialisation ############
        # -----------------------------------------------------------------------------------
        self.SlopeLengthMin = scalar(100.)
        self.SlopeLength = scalar(slopelength(self.LDD,1))
        self.SlopeAngle = scalar(cos(self.Slope))
        self.SlopeLenghtEffective = scalar(self.SlopeLength / self.SlopeAngle)

        # ---------------------------------------------------------------------
        # ------ Erosion  -----------------------------------------------------
        # ---------------------------------------------------------------------
        self.EntrainmentCoeffBarePlot = ifthenelse(self.TopSDepth > 0, self.EntrainmentCoeffBarePlotTop, self.EntrainmentCoeffBarePlotSub) # beinhaltet Kohaesion
        # self.report(self.EntrainmentCoeffBarePlot, "entraint")
        #CM version:
        self.CoverFactor = max(0, min(1, self.Canopy_cover + self.Weed_cover + self.CovEffLitter * (self.SurfLitterStruc_C + self.SurfLitterMetab_C)))  # [] range 0 - 1.
        #GC version :
        # self.CoverFactor=max(0,min(1,CoverCanopy+CoverWeed+self.CovEffLitter*(self.SurfLitterStruc_C+self.SurfLitterMetab_C)));  # [] range 0-1.

        ## Hoher Exponent in der self.Erodibility - Gleichung erhoeht Einfluss des covers auf self.Erodibility (dh diese nimmt mit steigendem self.Cover exponentiell ab, bei  - 0.05 fast linear)
        self.Erodibility = 0.1 * ifthenelse(self.Terrestrial == 1, max(0, 2.7 * sin(atan(self.Slope)) * (1 - self.CoverFactor) * self.EntrainmentCoeffBarePlot * exp( - 0.05 * self.CoverFactor)) * ifthenelse(self.Plough != 0, 1.1, scalar(1)), 0) # [Mg/ha/mm runoff]
        self.TransCap = ifthenelse(self.Pits == 1, scalar(0), self.SedConc_thresh * self.LandscapeRunoff_mm * 10)   # [Mg/m^3] * [L/m^2] * 10  =  [Mg/ha]. Pits ... in abflusslosen Senken faellt alles geloeste Sediment aus
        # self.report(self.TransCap, "transcap")
        ## Reduzierte Wirksamkeit hoher Wassermengen:
        self.ContactCoeff = ifthenelse(self.LandscapeRunoff_mm == 0, 0, 1/(0.0005 * self.LandscapeRunoff_mm + 1)) # [1/mm] Je staerker der Strom desto geringer sein wirksamer Anteil (absolute wirksame Menge steigt aber dennoch an)
        ## Hier entsteht keine self.Deposition ueber self.TransCap
        ## Boden wird entsprechend erosive force bzw Wassermenge mitgerissen, also self.LandscapeRunoff_mm
        ## Begrenzung auf self.TransCap ist wichtig fuer NPK - Transport weiter unten
        self.SedLoadPix = min(self.TransCap, (self.TopSDepth * self.BDTop + 0.9 * self.SubSDepth * self.BDSub) * 100, self.ContactCoeff * self.LandscapeRunoff_mm * self.Erodibility) # [Mg/ha/mm] * [mm]  =  [Mg/ha]
        self.SedLoadPixTop = min(self.TopSDepth * self.BDTop * 100, self.SedLoadPix) # [Mg/ha]
        self.SedLoadPixSub = max(0, self.SedLoadPix - self.SedLoadPixTop) # [Mg/ha]
        self.SedLoadPixCum = self.SedLoadPix + self.SedLoadPixCum # [Mg/ha]
        # self.report(self.SedLoadPixCum, "SdLdPxC")
        # self.SedLoadPixTot = maptotal(self.SedLoadPix) # [Mg/ha]

        ## Max die Haelfte des Unterbodens (0.5 * self.SubSDepth) kann je Zeitschritt abgetragen werden
        self.SedLoadLand = accucapacityflux (self.LDD, self.SedLoadPix, min(self.TransCap, (self.TopSDepth * self.BDTop + self.SubSDepth * self.BDSub) * 100))  # [Mg/ha]
        # self.report(self.SedLoadLand, "sedldlan")
        self.DepLandTransCap = accucapacitystate (self.LDD, self.SedLoadPix, min(self.TransCap, (self.TopSDepth * self.BDTop + self.SubSDepth * self.BDSub) * 100))  # [Mg/ha]
        # self.report(self.DepLandTransCap, "depland")
        # Jetzt im accucapacity term enthalten: self.SedLoadLand = min((self.TopSDepth * self.BDTop + 0.5 * self.SubSDepth * self.BDSub) * 100, self.SedLoadLand)
        self.SedLoadLand_Cum = self.SedLoadLand_Cum + self.SedLoadLand # [Mg/ha]
        # self.report(self.SedLoadLand_Cum, "SdLdLC")
        # ------ self.Deposition  -----------------------------------------------
        self.SedConc = ifthenelse(self.LandscapeRunoff_mm == 0, 0, min(self.SedConc_thresh, 0.1 * self.SedLoadLand/self.LandscapeRunoff_mm)) # [Mg/ha]/[L/m^2] = [Mg/m^3]
        self.DepLandRunOn = self.LandscapeRunon_mm * self.SedConc * 10  # [L/m^2] * [Mg/m^3] * 10  =  [Mg/ha]
        self.Deposition = ifthenelse(self.Lakes == 1, areaaverage(self.DepLandTransCap + self.DepLandRunOn, self.LandCover), self.DepLandTransCap + self.DepLandRunOn)        # [Mg/ha]
        self.Deposition_Cum = self.Deposition + self.Deposition_Cum
        # self.report(self.Deposition_Cum, "DeposC")
        self.DepositionTot = maptotal(self.Deposition)
        # ------ Mass balance  -----------------------------------------------
        self.TopSDepth = self.TopSDepthEroded
        # self.report(self.TopSDepth, "topsd")  # gleich bis timestep 10
        self.TopSDepthEroded = ifthenelse(self.BDTop == 0, 0, max(0, self.TopSDepth + (self.Deposition - self.SedLoadPixTop)/(self.BDTop * 100.))) # [cm] Meaning: Remaining topsoil depth once erosion has been considered
        # self.report(self.TopSDepthEroded, "topsder")
        self.SubSDepth = self.SubSDepthEroded    # SubSDepth of the previous time step after erosion
        # self.report(self.SubSDepth, "subsd")  # gleich bis timestep 10
        # self.SubSDepthEroded = if(self.TopSDepth > 0, self.SubSDepth, max(0.001, self.SubSDepth + (self.Deposition - self.SedLoadPixSub)/(self.BDSub * 100.))) # [cm]
        # self.SubSDepthEroded = max(0.001, self.SubSDepth + (self.Deposition - self.SedLoadPixSub)/(self.BDSub * 100.)) # [cm]
        self.SubSDepthEroded = max(0.001, self.SubSDepth - self.SedLoadPixSub/(self.BDSub * 100.)) # [cm]
        # self.report(self.SubSDepthEroded, "subder")
        self.TopSoilLoss = self.TopSDepth - self.TopSDepthEroded # [cm]
        # self.report(self.TopSoilLoss, "soillost")
        self.SubSoilLoss = self.SubSDepth - self.SubSDepthEroded # [cm]
        self.SoilLoss = self.TopSoilLoss + self.SubSoilLoss # [cm]
        self.SoilLossCum = self.SoilLossCum + self.SoilLoss
        # self.report(self.SoilLossCum, "SoiLosC")
        self.LossBal = maptotal(self.SoilLoss)
        self.LossBalTop = maptotal(self.TopSoilLoss)
        self.LossBalSub = maptotal(self.SubSoilLoss)
        # self.C_Eroded = if(self.BDTop * self.TopSDepth == 0, 0, self.SedLoadLand * self.C_Total_Top/(self.BDTop * self.TopSDepth)) # [Mg/ha]
        self.C_Eroded = self.Active_C_Erod_PixTop + self.Slow_C_Erod_PixTop + self.Passive_C_Erod_PixTop # [Mg/ha]
        # self.report(self.C_Eroded, "c_eroded")
        # ------ N translocation  -----------------------------------------------
        ## Im folgenden steht TopSDepth, nicht TopSDepthEroded, weil sich auch self.N_Soil_Av_Top auf den vorigen time step bezieht
        self.N_Soil_Av_Top_Conc = ifthenelse(pcrand(self.TopSDepth > 0, self.BDTop != 0), self.N_Soil_Av_Top/self.TopSDepth/self.BDTop * 0.01, 0)           # [Mg/ha]/[cm]/[Mg/m^3] * 0.01  =  [Mg/Mg] N concentration in Topsoil
        self.N_Soil_Av_Sub_Conc = self.N_Soil_Av_Sub/self.SubSDepth/self.BDSub * 0.01 # [Mg/ha]/[cm]/[Mg/m^3] * 100  =  [Mg/Mg]
        # Hier muss ein Mischfaktor rein, wenn der restliche Oberboden abgetragen wird:
        self.Sed_N_av_PixTop = self.SedLoadPixTop * self.N_Soil_Av_Top_Conc     #  [Mg/ha] [Mg/Mg]  =  [Mg/ha] N loss through erosion per pixel
        self.Sed_N_av_PixSub = self.SedLoadPixSub * self.N_Soil_Av_Sub_Conc     #  [Mg/ha] [Mg/Mg]  =  [Mg/ha] N loss through erosion per pixel
        self.Sed_N_av_Land = accuflux(self.LDD, self.Sed_N_av_PixTop + self.Sed_N_av_PixSub)  # [Mg/ha] N in Runoff_Land
        self.Runoff_N_conc = ifthenelse(self.LandscapeRunoff_mm == 0, 0, 0.1 * self.Sed_N_av_Land/self.LandscapeRunoff_mm)   # [Mg/ha] / [mm] * 0.1  =  [Mg/m^3] N Konz in run - off
        self.N_depos_runon = self.LandscapeRunon_mm * self.Runoff_N_conc * 10     # [mm] * [Mg/m^3] * 10  =  [Mg/ha] Deponiertes N aus run - on
        # self.report(self.N_depos_runon, "NDepROn")
        # ------ P translocation  -----------------------------------------------
        self.P_Soil_Av_Top_Conc = ifthenelse(pcrand(self.TopSDepth > 0, self.BDTop != 0), self.P_Soil_Av_Top/self.TopSDepth/self.BDTop * 0.01, 0)           # [Mg/ha]/[cm]/[Mg/m^3] * 0.01  =  [Mg/Mg] P concentration in Topsoil
        self.P_Soil_Av_Sub_Conc = self.P_Soil_Av_Sub/self.SubSDepth/self.BDSub * 0.01 # [Mg/ha]/[cm]/[Mg/m^3] * 100  =  [Mg/Mg]
        self.Sed_P_av_PixTop = self.SedLoadPixTop * self.P_Soil_Av_Top_Conc     #  [Mg/ha] [Mg/Mg]  =  [Mg/ha] P loss through erosion per pixel
        self.Sed_P_av_PixSub = self.SedLoadPixSub * self.P_Soil_Av_Sub_Conc     #  [Mg/ha] [Mg/Mg]  =  [Mg/ha] P loss through erosion per pixel
        self.Sed_P_av_Land = accuflux(self.LDD, self.Sed_P_av_PixTop + self.Sed_P_av_PixSub)  # [Mg/ha] P in Runoff_Land
        self.Runoff_P_conc = ifthenelse(self.LandscapeRunoff_mm == 0, 0, 0.1 * self.Sed_P_av_Land/self.LandscapeRunoff_mm)   # [Mg/ha] / [mm] * 0.1  =  [Mg/m^3] P Konz in run - off
        self.P_depos_runon = self.LandscapeRunon_mm * self.Runoff_P_conc * 10     # [mm] * [Mg/m^3] * 10  =  [Mg/ha] Deponiertes P aus run - on
        # self.report(self.P_depos_runon, "PDepROn")
        # ------ K translocation  -----------------------------------------------
        self.K_Soil_Av_Top_Conc = ifthenelse(pcrand(self.TopSDepth > 0, self.BDTop != 0), self.K_Soil_Av_Top/self.TopSDepth/self.BDTop * 0.01, 0)           # [Mg/ha]/[cm]/[Mg/m^3] * 100  =  [Mg/Mg] K concentration in Topsoil
        self.K_Soil_Av_Sub_Conc = self.K_Soil_Av_Sub/self.SubSDepth/self.BDSub * 0.01 # [Mg/ha]/[cm]/[Mg/m^3] * 100  =  [Mg/Mg]
        self.Sed_K_av_PixTop = self.SedLoadPixTop * self.K_Soil_Av_Top_Conc     #  [Mg/ha] [Mg/Mg]  =  [Mg/ha] K  loss through erosion per pixel
        self.Sed_K_av_PixSub = self.SedLoadPixSub * self.K_Soil_Av_Sub_Conc     #  [Mg/ha] [Mg/Mg]  =  [Mg/ha] K  loss through erosion per pixel
        self.Sed_K_av_Land = accuflux(self.LDD, self.Sed_K_av_PixTop + self.Sed_K_av_PixSub)  # [Mg/ha] K in Runoff_Land
        self.Runoff_K_conc = ifthenelse(self.LandscapeRunoff_mm == 0, 0, 0.1 * self.Sed_K_av_Land/self.LandscapeRunoff_mm)   # [Mg/ha] / [mm] * 0.1  =  [Mg/m^3] K Konz in run - off
        self.K_depos_runon = self.LandscapeRunon_mm * self.Runoff_K_conc * 10     # [mm] * [Mg/m^3] * 10  =  [Mg/ha] Deponiertes K aus run - on
        # self.report(self.K_depos_runon, "KDepROn")
        # ------ Active C  -----------------------------------------------
        self.Active_C_Top_Conc = ifthenelse(self.TopSoilMass == 0, 0, self.Active_C_Top/self.TopSoilMass)        # [Mg/Mg soil]
        self.Active_C_Sub_Conc = ifthenelse(self.SubSoilMass == 0, 0, self.Active_C_Sub/self.SubSoilMass)        # [Mg/Mg soil]
        self.Active_C_Erod_PixTop = self.SedLoadPixTop * self.Active_C_Top_Conc     # [Mg/ha] * [Mg/Mg]  =  [Mg/ha]
        self.Active_C_Erod_PixSub = self.SedLoadPixSub * self.Active_C_Sub_Conc     # [Mg/ha] * [Mg/Mg]  =  [Mg/ha]
        self.Active_C_Sed_Land = accuflux(self.LDD, self.Active_C_Erod_PixTop + self.Active_C_Erod_PixSub)  # [Mg/ha]
        self.Active_C_Sed_Land_Conc = ifthenelse(self.SedLoadLand == 0, 0, self.Active_C_Sed_Land/self.SedLoadLand)    # [Mg/Mg]
        self.Act_C_Dep = self.Deposition * self.Active_C_Sed_Land_Conc         # [Mg/ha]
        # self.report(self.Act_C_Dep, "ActCDep")
        # ------ Slow C  -----------------------------------------------
        self.Slow_C_Top_Conc = ifthenelse(self.TopSoilMass == 0, 0, self.Slow_C_Top/self.TopSoilMass)        # [Mg/Mg soil]
        self.Slow_C_Sub_Conc = ifthenelse(self.SubSoilMass == 0, 0, self.Slow_C_Sub/self.SubSoilMass)        # [Mg/Mg soil]
        self.Slow_C_Erod_PixTop = self.SedLoadPixTop * self.Slow_C_Top_Conc     # [Mg/ha] * [Mg/Mg]  =  [Mg/ha]
        self.Slow_C_Erod_PixSub = self.SedLoadPixSub * self.Slow_C_Sub_Conc     # [Mg/ha] * [Mg/Mg]  =  [Mg/ha]
        self.Slow_C_Sed_Land = accuflux(self.LDD, self.Slow_C_Erod_PixTop + self.Slow_C_Erod_PixSub)  # [Mg/ha]
        self.Slow_C_Sed_Land_Conc = ifthenelse(self.SedLoadLand == 0, 0, self.Slow_C_Sed_Land/self.SedLoadLand)    # [Mg/Mg]
        self.Slow_C_Dep = self.Deposition * self.Slow_C_Sed_Land_Conc         # [Mg/ha]
        # self.report(self.Slow_C_Dep, "SlowCDep")
        # ------ Passive C  -----------------------------------------------
        self.Passive_C_Top_Conc = ifthenelse(self.TopSoilMass == 0, 0, self.Passive_C_Top/self.TopSoilMass)        # [Mg/Mg soil]
        self.Passive_C_Sub_Conc = ifthenelse(self.SubSoilMass == 0, 0, self.Passive_C_Sub/self.SubSoilMass)        # [Mg/Mg soil]
        self.Passive_C_Erod_PixTop = self.SedLoadPixTop * self.Passive_C_Top_Conc     # [Mg/Mg] * [Mg/ha]  =  [Mg/ha]
        self.Passive_C_Erod_PixSub = self.SedLoadPixSub * self.Passive_C_Sub_Conc     # [Mg/Mg] * [Mg/ha]  =  [Mg/ha]
        self.Passive_C_Sed_Land = accuflux(self.LDD, self.Passive_C_Erod_PixTop + self.Passive_C_Erod_PixSub)  # [Mg/ha]
        self.Passive_C_Sed_Land_Conc = ifthenelse(self.SedLoadLand == 0, 0, self.Passive_C_Sed_Land/self.SedLoadLand)    # [Mg/Mg]
        self.Pass_C_Dep = self.Deposition * self.Passive_C_Sed_Land_Conc         # [Mg/ha]
        # self.report(self.Pass_C_Dep, "PassCDep")

        # ------ Reports from the GUI  -----------------------------------------------


        if self.init_output_flag:
            self.init_outputs(locals())
            self.init_output_flag = False

        self.generate_timesseries_output(self.testpoint_output_list,    locals())
        self.generate_timesseries_output(self.total_output_list,        locals())

        self.generate_map_outputs(self.daily_output_list,               locals())


        if self.currentTimeStep() % 365 == 0:
            self.generate_map_outputs(self.yearly_output_list,          locals())


        if self.isErosionToday():
            self.generate_map_outputs(self.erosion_output_list,         locals())
        try:
            _dataExchangeDay = int(self.dataExchangeDay)
        except ValueError:
            _dataExchangeDay = self.currentTimeStep() - 1
        self.call_back_time_steps(self.currentTimeStep(), self.nrTimeSteps(), self.SecondCrop_On, _dataExchangeDay, self)


        if self.debug_mode:
            self.debug_maps(locals())

        if self._cancle_this_run:
            self.call_back_function("Run was aborted ...")
            self.markAsRunning(False)
            return

        (current_time_step, time_string) = self.time_calculation()

        if self.dict_args.has_key('SensitivityRun'):
            if self.dict_args['SensitivityRun'] == True:
                self.call_back_function(str("Variation: " + str(self.currentSampleNumber()) + " of " + str(self.nrSamples()) + " step: " + str(self.currentTimeStep()) + " of " + str(self.nrTimeSteps())  + current_time_step))
                #self.call_back_function(time_string)
            else:
                self.call_back_function(str("step: " + str(self.currentTimeStep()) + " of " + str(self.nrTimeSteps()) + current_time_step))
                self.call_back_function(time_string)

#     def add_all_pcraster_fileds(self):
#         for key, value in self.__dict__.iteritems():
#             if isinstance(value, pcraster._pcraster.Field):
#                 self._Field_members[key] = value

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
                counter +=1
                print "{0}, {1}".format(key, counter)

        if len(te) != 0:
            print te
        if self.currentTimeStep() == 1 or  self.currentTimeStep() == 10 :
            if self.currentTimeStep() == 1:
                if not os.path.exists("./_Debug"):
                    os.mkdir("./_Debug")
                file_name = "./_Debug/1-AreaMap_NaN_Bool.map"
                self.area_num_as_nan = np.isnan(pcr2numpy(self.AreaScal, np.nan))
                report(numpy2pcr(Scalar, self.area_num_as_nan, 0), file_name)

            n = np.isnan(pcr2numpy(self.AreaScal, np.nan))
            n[0,0] = n[0,1] = n[1,0]
            n[int(n.shape[0] / 2), int(n.shape[1] / 2)] = not n[int(n.shape[0] / 2), int(n.shape[1] / 2)]# = not n[int(n.shape[0] / 2), int(n.shape[1] / 2)]
            self.TEST_VARIABLE = numpy2pcr(Scalar, n, 1)
        else:
            self.TEST_VARIABLE = None

#         pcr_as_numpy()
        s = time.time()
        counter = 0
#         for i, j in zip(self._Field_members.items(), a_dict.items()):
#             if i == j:
#                 counter+=1

        self.checkForMissingValues(self.area_num_as_nan, a_dict)
        self._Field_members.clear()
        a_dict.clear()
        self.call_back_function("time validate: {0}".format(time.time() - s))

    def checkForMissingValues(self, area_num_as_nan,  a_dict):
        counter = 0
        validate_false_map = False
        for name in self._Field_members.keys():
            if name in a_dict:
                a_map = a_dict[name]
                myarray = pcr2numpy(a_map, np.nan)
                myarray[0,0] = myarray[0,1] = myarray[1,0]
                new_map = np.isnan(myarray)
                if not np.any(new_map):
                    continue
                new_map[0,0] = new_map[0,1] = new_map[1,0]
                if not np.all(area_num_as_nan == new_map):
                    if not a_map.isSpatial():
                        continue
                    counter +=1
                    file_name = "./_Debug/TS_{0}_chronological_sequence_{1}_{2}.map".format(self.currentTimeStep(), counter, name)
                    file_name_test = "./_Debug/TS_{0}_chronological_sequence_{1}_{2}_original.map".format(self.currentTimeStep(), counter, name)
    #                 report(numpy2pcr(Scalar, new_map, 0), file_name)
                    report(a_map, file_name_test)
                    if "TEST_VARIABLE" in name:
                        continue

                    validate_false_map = True
            else:
                print "Ups Map not in locals but in self._Field_members"

        if validate_false_map:
            self.call_back_function("Debugmode: discovered a missing value in map:")
            self.call_back_function(file_name)
            self.call_back_function("Debugmode: please look in folder \"maps\_Debug\" for further information.")
            self.call_back_function("Debugmode: The model run will stop now ....")
            self.call_back_function("Debugmode: Please wait ...")
            self.stopModel()

    def time_calculation(self):
        self.endTime = time.time()
        #<>
        if len(self.elapsedTimeStepTime)  > 35:
            self.elapsedTimeStepTime.pop()

        self.elapsedTimeStepTime.appendleft(self.endTime -  self.startTimeTimeStep)

#         self.elapsedTimeStepTime = self.endTime -  self.startTimeTimeStep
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
        self._cancle_this_run = True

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
                    print 'output stats dir exists already?'
                # if a file has the self.yld_pref infront of it then move it
                    # to stats_dir
                for stat_file in os.listdir('.'):
                    if fnmatch(stat_file, str(self.yld_pref + '*')):
                        #print stat_file
                        shutil.move(stat_file, stats_dir)

        for i in range(self.nrSamples()):

            # src ist der Ordner in maps
            src = "./{0}".format(i + 1)
            # ziel ist der Ordner in der Analyse, Outputs

            #tmp_dest ist der umbenannte alte Ordner falls es ohn schon gibt Umbennen und dann lÃ¶schen ist oft besser fals das lÃ¶schen fehlschlÃ¤gt. Umbennnen geht meistens
            if sensitivityRun:
                s = "{0}".format(i+1)
                s = s.rjust(3, "0")
                dest = str("./" + folder + "/Outputs/{0}").format(s)
                tmp_dest_folder = str("./" + folder + "/Outputs/_{0}").format(i+1)

            else:
                dest = str("./Outputs")
                tmp_dest_folder = str("./_Outputs")

            if os.path.exists(dest):
                try:
                    shutil.move(dest, tmp_dest_folder)
                    shutil.rmtree(tmp_dest_folder)
                except IOError as why:
                    self.call_back_function(str(why))

            self.call_back_function("Move folder: Index: {0} - from: {1} to: {2}".format(i + 1, src, dest))
            if os.path.exists(src) and not os.path.exists(dest):
                try:
                    shutil.move(src, dest)
                except(IOError, WindowsError) as why:
                    self.call_back_function("Error occurred: {0} -- {1}".format(src, dest))
                    self.call_back_function(str(why))

        src = "./../settings.xml"
        dest = "./Outputs/settings_backup.xml"
        if os.path.exists(src) and os.path.exists("./Outputs"):
            try:
                self.call_back_function("copy Settings.xml in output as settings_backup.xml")
                shutil.copyfile(src, dest)
            except (IOError, WindowsError) as why:
                self.call_back_function("Error occurred copy {0} -->> {1}".format(src, dest))
                self.call_back_function(str(why))


        self.markAsRunning(False)

        self.call_back_function("End")



def stand_alone_callback(print_message):
    print print_message


def stand_alone_callback_time_steps(current, all, cropFlag, dataExchangeDay, model):
    print ""
    print current
    print all
    print cropFlag
    print dataExchangeDay
    print model

def get_stand_alone_parameter(scenarioPath):
    fileName = os.path.join(str(scenarioPath),'lupy_parameter.pkl' )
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
    # mapPath = r"C:\Users\user\Desktop\CaseStuty1_2014\Baseline\maps"
    # mapPath = "E:\LUCIA\concepts\intercropping\CaseStuty1_2014 for LUCIA 3 3 7\Baseline\maps"
    mapPath = "E:\LUCIA\concepts\intercropping\CaseStuty1_2014 for LUCIA 3 3 7\Baseline\maps"
    # mapPath = "E:\LUCIA\concepts\intercropping\LaDanta_IC_tests\lucia_indent\maps"
    path_to_sceanrio = os.path.normpath(mapPath)
    if os.path.exists(path_to_sceanrio):
        os.chdir(path_to_sceanrio)

    d = get_stand_alone_parameter(path_to_sceanrio)
#     d["End="] = 1
    #test = "DYN"
    # d["End="] = 2*365
    if not d['SensitivityRun']:

        # d["End="] = 2*365
        myModel = LuPy(str(d["AreaMap="]), stand_alone_callback, stand_alone_callback_time_steps, **d)
        dynModelFw = DynamicFramework(myModel, lastTimeStep = int(d["End="]), firstTimestep=1)
        mcModel = MonteCarloFramework(dynModelFw, nrSamples=1)
        mcModel.run()
        print "not a SensitivityRun"

    else:
        d['variation_nr'] = 1
        myModel = LuPy(str(d["AreaMap="]), stand_alone_callback, stand_alone_callback_time_steps, **d)
        dynModelFw = DynamicFramework(myModel, lastTimeStep = int(d["End="]), firstTimestep=1)
        mcModel = MonteCarloFramework(dynModelFw, nrSamples=int(d['variation_nr']))
        mcModel.run()
        print "SensitivityRun"



#     dynModelFw.run()
    stand_alone_callback("Ende")

if __name__ == "__main__":
    # Falls nicht aus dem Map-Ordner gestartet wird
    # muss der Pfad zu einem Szeanrio Map Ordner angegeben werden
    if True:
        cProfile.run("start_all()", "profile_run_lucia_master")
        import pstats
        p = pstats.Stats('profile_run_lucia_master')
        p.sort_stats('time').print_stats(40)
    else:
        start_all()
    print ""


