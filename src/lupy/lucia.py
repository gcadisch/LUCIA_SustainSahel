#!/usr/bin/python3
# -*- coding: utf-8 -*-

# preamble to allow importing of modules relative to base folder
import os, sys, inspect
currentdir = os.path.dirname(os.path.abspath(inspect.getfile(inspect.currentframe())))
basedir = os.path.dirname(os.path.dirname(currentdir))
sys.path.insert(0,basedir)

g_lucia_current_directory = os.getcwd()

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
import csv
import numpy as np
from pcraster import pcraster, Scalar, scalar, slope, report, \
					 ifthenelse, ifthen, atan, boolean, lookupscalar, \
					 cellarea, celllength, upstream, pcrand, ldd, \
					 windowtotal, subcatchment, lddmask, areaarea, \
					 sqrt, pcror, nominal, timeinputscalar, exp, \
					 pcr2numpy, mapmaximum, maptotal, cover, roundoff, \
					 areaaverage, accuthresholdflux, ln, sin, acos, \
					 accuthresholdstate, tan, cos, accucapacityflux, spread, spreadmax,\
					 accucapacitystate, accuflux, slopelength, numpy2pcr, \
					 setglobaloption, min, max, abs, readmap, downstream
from pcraster.framework import DynamicModel, MonteCarloModel, \
							   TimeoutputTimeseries, mcaveragevariance, \
							   mcpercentiles, MonteCarloFramework, \
							   DynamicFramework
print("#####################################")
print(os.getcwd())
print("#####################################")

unicode = unicode if sys.version_info < (3, 0) else __import__("builtins").str

try:
	from src.lupy import initial_ic_part as IC_Initial
except ImportError:
	import initial_ic_part as IC_Initial

try:
	from src.lupy import ini_soils as Soils_Initial
except ImportError:
	import ini_soils as Soils_Initial
 
CONST_YEAR = 365

setglobaloption("unittrue")
setglobaloption("matrixtable")
setglobaloption("diagonal")
setglobaloption("radians")

def getLuciaVersionNumber():
	return "11.11.2015"

def lc_string(LC):
	if LC == 0:
		return 'SC'
	elif LC == 1:
		return 'IC'
	else:
		return 'XX' # unknown
class LuPy(DynamicModel, MonteCarloModel):	

	def __init__(self, cloneMap, call_back_function, call_back_time_steps, **my_args_Lupy):

		DynamicModel.__init__(self)
		MonteCarloModel.__init__(self)
		#################################################################
		# Switch for debug mode; must be initialised right after MonteCarloModel call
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
		tmp_cwd = os.getcwd()
		os.chdir(g_lucia_current_directory)
		if 'modules' in self.dict_args:
			self.active_modules = set(self.dict_args['modules'])
		else:
			self.active_modules = set()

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
		os.chdir(tmp_cwd)

		# initialisation of outputs at the end of dynamic(), when (values for) all vars are known
		self.init_output_flag = True
		self.lastPrintedYear = -1

		# prefix of yield maps for sensitivity module
		# should be unique because I use these to match strings
			# and later on move them to new directory in the postmcloop
			# Also, no underscores allowed
		self.yld_pref = "YldC"

		# list of names for the statistical variables from sensitivity runs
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
		
		Soils_Initial.readSoilInitialisation(self)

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
			self.call_back_function("Map not found!	   {}".format(_map_name))
			_map_name = map_if_it_fails
			self.call_back_function("I will fall back to this map:	  {}".format(_map_name))
		
		return _map_name
	
	def setCouplingMapNameFromMPMAS(self, map_name):
		self.LandCover = nominal(map_name)
		self.LandCoverNameString = map_name
		self.call_back_function("LandCover MapName: {}".format(self.LandCoverNameString))
		
		return
		 
	def generateCouplingMapNameFromChoice(self, map_name):
		# a pcraster map is in 8.3 format.
		# 8 char for the file name and 3 for the suffix
		# extra chars of the file name can be time steps values as well. So I need to calculate the suffix length
		if len(map_name) < 1 or len(map_name) > 8:
			return "MAP_NAME_ERROR"

		if self.currentTimeStep() <= int(self.dataExchangeDay):
			# suffix = 1
			_map_name = self.my_to_string("LandCover=")
		else:
			_map_name = self.make_a_map_name(map_name)
			
		return _map_name

######################## GUIReport	start ##################

	def handle_report(self, gui_report, locals_from_caller):
#		   print(gui_report.getAttribute("outfile_name"))
#		   print(gui_report.getAttribute("parameter_name"))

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
			# output_file = os.path.join(self.getCurrentOutputPath() , str(gui_report.getAttribute("outfile_name") + "_t.out"))
			output_file = os.path.join(self.getCurrentOutputPath() , str(gui_report.getAttribute("outfile_name") + "_t.tss"))
			x = TimeoutputTimeseries(output_file, self, self.my_to_string("TestPoints="), noHeader=False)
			y = gui_report.getAttribute("parameter_name")
			if x is not None and y is not None:
				var.append(x)
				var.append(y)
				self.total_output_list.append(var)
			else:
				self.call_back_function("Error in add total outputs")
		else:
			self.call_back_function("There is no outflow map ......")

	def add_test_point_output(self, gui_report, locals_from_caller):
		var = []
		# output_file = os.path.join(self.getCurrentOutputPath(), str(gui_report.getAttribute("outfile_name") + "_p.out"))
		output_file = os.path.join(self.getCurrentOutputPath(), str(gui_report.getAttribute("outfile_name") + "_p.tss"))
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
			except	  AttributeError:
				x = None
				self.call_back_function("Error unpack Output-Var-Name {0}".format(para_name))
		return x

############# GENERATE Functions ###################################
	def generate_map_outputs(self, output_list, locals_from_caller):
#		   if not os.path.exists("./1"):
#			   os.mkdir("./1")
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
#		   if not os.path.exists("./1"):
#			   os.mkdir("./1")
		for t in output_list:
			if len(t) == 2:
				var1 = t[0]	 # TimeSeries
				var2 = self.get_evaluated_var(t[1], locals_from_caller)	 # Parameter
				if var2 is not None:
					var1.sample(scalar(var2))
				else:
					self.call_back_function("Error in generate_times_and_total_series_output {0}".format(t[1]))
			else:
				self.call_back_function("Error in generate_times_and_total_series_output {0}".format(t[1]))

	def rename_minute_rain_outputs(self):
	# This function renames multiple PCRaster output files for minute-rain,
	# so that for each rain day the sub-daily intervals can be viewed in aguila
	# Example: VVhmmmmd.ddd file name with V = variable name, h = horizon, m = minute interval, d = daily timestep
	# Shall become: VVhddddm.mmm
	# We need 4 placeholders for I, because up to 1440 minute intervals are possible per day
		maps_folder = os.getcwd()
		outputs_folder = os.path.join(maps_folder, "1/")
		minute_rain_folder = os.path.join(outputs_folder, "Rain_events/")
		minute_rain_folder_renamed = os.path.join(minute_rain_folder, "Rain_events_renamed/")
		for filename in os.listdir(minute_rain_folder):
# GUI sollte outputs automatisch an Intervall - daily oder minute - anpassen
			if fnmatch(filename, '*.*'):
				new_name = filename[0:3] + filename[7] + filename[9:] + filename[3] + "." + filename[4:7]
				source = os.path.join(minute_rain_folder, filename)
				destination = os.path.join(minute_rain_folder_renamed, new_name)
				os.rename(source, destination)
	def isMPMAS(self):
		ret = False
		model_name = ""
		if 'ModelName' in self.dict_args:
			model_name = self.dict_args['ModelName']
			if model_name == 'MPMAS': 
				ret = True
		return ret
	
	def isChoice(self):
		ret = False
		model_name = ""
		if 'ModelName' in self.dict_args:
			model_name = self.dict_args['ModelName']
			if model_name == 'Choice':
				ret = True
		return ret
	
	def isMLL(self):
		ret = False
		model_name = ""
		if 'ModelName' in self.dict_args:
			model_name = self.dict_args['ModelName']
			if model_name == 'MLL': 
				ret = True
		return ret
	
	def isLIVSIM(self):
		ret = False
		model_name = ""
		if 'ModelName' in self.dict_args:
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

######################## GUIReport END ##################

	def isErosionToday(self):
		if self.currentTimeStep() in self.erosion_days:
			return True
		else: False

	def my_to_float(self, key_string):
		if key_string in self.dict_args:
			return float(str(self.dict_args[key_string]).replace(",", "."))
		else:
			self.call_back_function("{0} is not in export dict".format(key_string))
			return -1.1

	def my_to_int(self, key_string):
		if key_string in self.dict_args:
			return int(self.dict_args[key_string])
		else:
			self.call_back_function("{0} is not in export dict".format(key_string))
			return -1

	def my_to_string(self, key_string):
		if key_string in self.dict_args:
			return str(self.dict_args[key_string])
		else:
			self.call_back_function("{0} is not in export dict".format(key_string))
			return "NO"

	def my_string_to_list(self, key_string):
		if key_string in self.dict_args:
			list_string = str(self.dict_args[key_string])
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
		if key_string in self.dict_args:
			if self.dict_args[key_string] == "True":
				return True
			else:
				return False

	def initial_values_from_gui(self):
		self.soilTmpAutoFlag = self.my_to_bool(u"SoilTmpAuto=")
		self.nitrogenOnFlag = self.my_to_bool(u"UseNitrogen=")
		self.phosphorusOnFlag = self.my_to_bool(u"UsePhosphorus=")
		self.potassiumOnFlag = self.my_to_bool(u"UsePotassium=")
		self.erosion_days = self.my_stringlist_to_int("erosion=")

		# ------ Maps ------------------------------------------------------------------------------------------------------------------------
		self.AreaMap = self.my_to_string("AreaMap=")
		self.bool_map = self.my_to_string("AreaMap=")
		self.RainMap = scalar(self.my_to_string("AreaMap="))
		self.scalar_map = scalar(self.my_to_string("AreaMap="))
		self.SoilUnit = (self.my_to_string("SoilUnit="))
		self.LandCover = (self.my_to_string("LandCover="))
		
		if self.isMLL():
			self.LandCover = (self.my_to_string("LandCoverMPMAS=")) 
			
		self.LandCoverNameString = self.LandCover
		self.TestPoints = (self.my_to_string("TestPoints="))  # ("testpoints.map")	  # one point per land use, identical indexing
		self.report(self.TestPoints, "TestPoints")
		self.DEM = (self.my_to_string("DEM="))	# elevation model
		self.LDD = (self.my_to_string("LDD="))	# local drain direction map
		self.Lakes = (self.my_to_string("Lakes="))	# lakes (boolean)

		# ----------------------------------------------------------------------------------------------------------------------------------------
		# ------ SOM section	  --------------------------------------------------------------------------------------------------------
		# ----------------------------------------------------------------------------------------------------------------------------------------
		self.cn_target_met = self.my_to_int("CNtarget_Metab=")	 # [] CENTURY 11 - 25. Wanulcas 8
		self.lit_struc_cn = self.my_to_int("CN_Struc=")		 # [] CENTURY fixed ratio, same for soil and surface litter
		self.cn_act = self.my_to_int("CN_Active=")	# [] CENTURY same for top - and subsoil
		self.cn_slow = self.my_to_int("CN_Slow=")  # [] CENTURY same for top - and subsoil
		self.cn_pass = self.my_to_int("CN_Passive=")	 # [] CENTURY same for top - and subsoil
		self.lit_struc_cp = self.my_to_int("CP_Struc=")	 # [] same for top - and subsoil
		self.cp_act = self.my_to_int("CP_Active=")	# [] same for top - and subsoil	   http://www.ctahr.hawaii.edu/mauisoil/c_nutrients02.aspx
		self.cp_slow = self.my_to_int("CP_Slow=")  # [] same for top - and subsoil
		self.cp_pass = self.my_to_int("CP_Passive=")	 # [] same for top - and subsoil
		#	------	Decomposition constants --------------------------------------------------------------------------------------------
		# Soil k-rates kommen jetzt aus k_rates_lut, nicht mehr aus dem SOM-Tab der GUI
		self.kr_surf_lit_met = self.my_to_float("k_SurfLitterMetab=")	 # [] default 0.025
		self.kr_surf_lit_struc = self.my_to_float("k_SurfLitterStruc=")	 # [] default 0.0042
		self.K_relrate = 0.8  # [] K release on the day of litterfall
		# ------ Respiration fractions	  ---------------------------------------------------------------------------------------------
		self.resp_frac = 0.55	 # [] Share of available C respired.
		# If this is changed, other respiration fractions need to be changed, too (add up to 1).
		self.resp_frac_surf_lit_struc_to_act = 0.45	# []
		self.resp_frac_surf_lit_struc_to_slow = 0.30  # []
																		 
		# ------ Catchment	  -------------------------------------------------------------------------------------------------------------
		self.lat = self.my_to_float("lat=")	 # radians latitude
		self.ElevationWeatherStation = scalar(self.my_to_int("ElevationWeatherStation="))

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
		self.LU_SOMInitLUT = ("lusomInit.lut") 
		self.PlantImpactLUT = ("plantimpact.lut")
		self.GrasslandLUT = ("grassland.lut")
		self.LitterInitLUT = ("litterinit.lut")
		self.SoilLUT = ("soil.lut")
		self.RubberLUT = ("rubber.lut")
		self.CanopyStructureLUT = ("canopystructure.lut")
		self.HarvResiduesLUT = ("harvestresidues.lut")
		self.PlantationLUT = ("plantation.lut")
		self.WeedLUT = ("weeds.lut")
		self.PruneLUT = ("prune.lut")

		if 'SensitivityRun' in self.dict_args:
			if self.dict_args['SensitivityRun']:
				if "destination_folder" in self.dict_args:
					folder = self.dict_args['destination_folder']
					s = str(self.dict_args['lut']).replace(".lut", "{0}.lut".format(self.currentSampleNumber() - 1))
					p = os.path.normpath(os.path.join(folder, s))
					p = str("./" + os.path.relpath(p, os.getcwd())).replace("\\", "/")

					if self.dict_args['lut'] == "management.lut":
						self.ManagementLUT = (p)
					elif self.dict_args['lut'] == "burn.lut":
						self.BurnLUT = (p)
					elif self.dict_args['lut'] == "fertiliser.lut":
						self.FertiliserLUT = (p)
					elif self.dict_args['lut'] == "manure.lut":
						self.ManureLUT = (p)
					elif self.dict_args['lut'] == "plantation.lut":
						self.PlantationLUT = (p)
					elif self.dict_args['lut'] == "prune.lut":
						self.PruneLUT = (p)
					elif self.dict_args['lut'] == "plantstress.lut":
						self.PlantStressLUT = (p)
					elif self.dict_args['lut'] == "harvestresidues.lut":
						self.HarvResiduesLUT = (p)
					elif self.dict_args['lut'] == "landcover.lut":
						self.LandcoverLUT = (p)
					elif self.dict_args['lut'] == "assimilates.lut":
						self.AssimilatesLUT = (p)
					elif self.dict_args['lut'] == "npkplant.lut":
						self.NPKPlantLUT = (p)
					elif self.dict_args['lut'] == "plantquality.lut":
						self.PlantQualityLUT = (p)
					elif self.dict_args['lut'] == "canopystructure.lut":
						self.CanopyStructureLUT = (p)
					elif self.dict_args['lut'] == "succession.lut":
						self.SuccessionLUT = (p)
					elif self.dict_args['lut'] == "lusomInit.lut":
						self.LU_SOMInitLUT = (p)
					elif self.dict_args['lut'] == "plantimpact.lut":
						self.PlantImpactLUT = (p)
					elif self.dict_args['lut'] == "litterinit.lut":
						self.LitterInitLUT = (p)
					elif self.dict_args['lut'] == "grassland.lut":
						self.GrasslandLUT = (p)
					elif self.dict_args['lut'] == "soil.lut":
						self.SoilLUT = (p)
								

					else:
						raise ValueError('Sensitivity LUT (%s) not updated!' % 
										 self.dict_args['lut'])


					self.call_back_function("Current SensitivityRun variation LUT File name{0}".format((p)))

	def read_in_lc_lut(self, LC):
		# Parameters read in the initial section and on each planting day
		## We distinguish between parameters that depend on management over all LC like planting and ploughing days (LandCoverList)\  # old definition
		## and parameters that are LC-specific and change on planting days (RotationMember, these are two subsequent crops in one LC)
 		# Revision 122: Definition LandCover/RotationMember/Crops
		# We distinguish between parameters that depend on land cover like planting and ploughing days (LandCoverList)\
		# and parameters that are crop-specific and change on planting days (Crop, these are one or two subsequent crops in one LC)
		# This function needs to be called inside LC loop
		# First round is SC, second round IC
		SC = 0
		IC = 1
		self.intercropped_plot = boolean(lookupscalar(self.PlantationLUT, 5, self.LandCover))
		#self.report(self.intercropped_plot,"icplo")
		# Determine the index number(s) of the intercropped species
		self.LC_Intercropped = ifthenelse(self.intercropped_plot == False, 0, nominal(lookupscalar(self.PlantationLUT, 6, self.LandCover)))
		#self.report(self.LC_Intercropped,"iclc")
		self.LandCoverList[IC] = ifthenelse(self.intercropped_plot, self.LC_Intercropped, 0)
		self.Crop[IC] = self.LandCoverList[IC]

		self.Weed_Switch = boolean(lookupscalar(self.ManagementLUT, 9, self.LandCover))

		# These parameters change with the yearly LandCover maps
		# ------ Management tab --------------------------------------------------------------------------------------------------------
		## Plough and planting days do not change, when the second crop is planted, so they go with LandCoverList, not with RotationMember # old version
		# Plough and planting days do not change, when the second crop is planted, so they go with LandCoverList, not with Crop
		self.Plough[LC] = boolean(lookupscalar(self.ManagementLUT, 4, self.LandCoverList[LC]))	# [] switch, ploughing yes/no
		# Two common PloughDays for both intercropped species (entered with Main crop)
		self.PloughDay1[LC] = ifthenelse(pcrand(self.Plough[LC], self.PlantingDay1[LC] != 0),
		(self.PlantingDay1[LC] + 358) % 365, 0)	# [] Julian day of ploughing
		self.PloughDay2[LC] = ifthenelse(pcrand(self.Plough[LC], self.PlantingDay2[LC] != 0),
		(self.PlantingDay2[LC] + 358) % 365, 0)	# [] Julian day of ploughing

		self.germination_switch[LC] = boolean(lookupscalar(self.PlantImpactLUT, 4, self.Crop[LC]))
		self.grassland_sink_switch[LC] = boolean(lookupscalar(self.ManagementLUT, 10, self.Crop[LC]))
		self.terrestrial[LC] = boolean(lookupscalar(self.ManagementLUT, 11, self.Crop[LC]))	 # []
		self.SecondCropID[LC] = lookupscalar(self.ManagementLUT, 15, self.LandCoverList[LC])

		# These parameters are plant-specific and may change with the 2nd crop on a LC: Crop, not with LandCoverList
		self.SlashingDay[LC] = lookupscalar(self.ManagementLUT, 16, self.Crop[LC])	 # [] Julian
		# annual is a plant-specific property and may change with the 2nd crop on a LC, so it goes with RotationMember, not with LandCoverList
		self.annual[LC] = boolean(lookupscalar(self.ManagementLUT, 1, self.Crop[LC]))	# []
		
		# ------ Burning  tab ----------------------------------------------------------------------------------------------------------
		self.Burn[LC] = lookupscalar(self.ManagementLUT, 3, self.LandCoverList[LC]) # yes/no switch
		self.BurnDay[LC] = ifthenelse(self.Burn[LC] == 0, 0, lookupscalar(self.BurnLUT, 1, self.LandCoverList[LC]))	 # [d]
		self.BurnEfficacy[LC] = lookupscalar(self.BurnLUT, 2, self.LandCoverList[LC])  # []
		self.Collect[LC] = boolean(lookupscalar(self.BurnLUT, 3, self.LandCoverList[LC]))  # switch
		self.CollectDay[LC] = lookupscalar(self.BurnLUT, 4, self.LandCoverList[LC])	 # [d]
		self.RatioCollected[LC] = lookupscalar(self.BurnLUT, 5, self.LandCoverList[LC])	 # []
		
		# ------ Fertiliser and Manure tab ---------------------------------------------------------------------------------------------
		self.ManDay1[LC] = lookupscalar(self.ManureLUT, 1, self.Crop[LC])	# [] Julian day
		self.ManDay2[LC] = lookupscalar(self.ManureLUT, 9, self.Crop[LC])	# [] Julian day
		self.ManDay3[LC] = lookupscalar(self.ManureLUT, 17, self.Crop[LC])	 # [] Julian day
		self.FertDay1[LC] = lookupscalar(self.FertiliserLUT, 1, self.Crop[LC])	 # [] Julian day
		self.FertDay2[LC] = lookupscalar(self.FertiliserLUT, 6, self.Crop[LC])	 # [] Julian day
		self.FertDay3[LC] = lookupscalar(self.FertiliserLUT, 11, self.Crop[LC])  # [] Julian day
		self.FertDay4[LC] = lookupscalar(self.FertiliserLUT, 16, self.Crop[LC])  # [] Julian day
		self.FertDay5[LC] = lookupscalar(self.FertiliserLUT, 21, self.Crop[LC])  # [] Julian day
		self.FertDay6[LC] = lookupscalar(self.FertiliserLUT, 26, self.Crop[LC])  # [] Julian day

		# ------ Rubber tapping module -------------------------------------------------------------------------------------------------
		self.Rubber_Switch[LC] = lookupscalar(self.ManagementLUT, 8, self.Crop[LC])
		self.Tapping_frequency[LC] = lookupscalar(self.RubberLUT, 1, self.Crop[LC])  # [1/day] e.g. 0.5 is tapping every other day, 1 tapping every day etc
		self.Tapping_season_start[LC] = lookupscalar(self.RubberLUT, 2, self.Crop[LC])	 # [Julian day]. Can be > Tapping_season_end. 150 refers to an example from North Thailand, where tapping starts beginning of May (Chantuma et al. 2009).
		self.Tapping_season_end[LC] = lookupscalar(self.RubberLUT, 3, self.Crop[LC])	# [Julian day] . Can be < Tapping_season_start[LC]. 120 is for an example from North Thailand, where tapping stops by end of April for a month (Chantuma et al. 2009).
		# Estimated maximum latex flow per day
		self.Potential_Latex_flow[LC] = lookupscalar(self.RubberLUT, 4, self.Crop[LC])	 #	[Mg ha-1 day-1] (default 10 g per tree at 500 trees per hectare)
		# Proportion of daily stem allocation diverted to latex production
		self.StemFractionFactor[LC] = lookupscalar(self.RubberLUT, 5, self.Crop[LC])
		# DBH when tapping starts (as a rule of thumb 50 cm circumference)
		self.DBHstartTapping[LC] = lookupscalar(self.RubberLUT, 6, self.Crop[LC])	# [cm] 

		# ------- Weed tab ------------------------------------------------------------------------------------------------------------- 
		# Maximum relative increase in weed LAI (WOFOST RGRLAI = 0.0294 for maize)
		self.LAIRGRmax[LC] = lookupscalar(self.WeedLUT, 1, self.Crop[LC])	# [ha ha-1 d-1] 
		# First, second weeding after planting annual crop
		self.Weeding1st[LC] = lookupscalar(self.WeedLUT, 2, self.Crop[LC])	 # [days after planting]
		self.Weeding2nd[LC] = lookupscalar(self.WeedLUT, 3, self.Crop[LC])	 # [days after planting]
		self.Weedingyearly1[LC] = lookupscalar(self.WeedLUT, 4, self.Crop[LC])	 # [Julian Day] First yearly weeding in perennials
		self.Weedingyearly2[LC] = lookupscalar(self.WeedLUT, 5, self.Crop[LC])	 # [Julian Day] Second yearly weeding in perennials

		# ------ Irrigation -------------------------------------------------------------------------------------------------
		self.irrigation_switch[LC] = boolean(lookupscalar(self.ManagementLUT, 7, self.Crop[LC])) # on/off
		self.irrigation_loss[LC] = lookupscalar(self.IrrigationLUT, 3, self.Crop[LC]) # [] proportion irrigation water lost
		self.irrigation_day1[LC] = lookupscalar(self.IrrigationLUT, 4, self.Crop[LC]) # [Julian day] of first irrigation
		self.irrigation_amount1[LC] = lookupscalar(self.IrrigationLUT, 5, self.Crop[LC]) # [mm] irrigated at first irrigation day
		self.irrigation_day2[LC] = lookupscalar(self.IrrigationLUT, 6, self.Crop[LC]) # [Julian day]
		self.irrigation_amount2[LC] = lookupscalar(self.IrrigationLUT, 7, self.Crop[LC]) # [mm] 
		self.irrigation_day3[LC] = lookupscalar(self.IrrigationLUT, 8, self.Crop[LC]) # [Julian day]
		self.irrigation_amount3[LC] = lookupscalar(self.IrrigationLUT, 9, self.Crop[LC]) # [mm] 
		self.irrigation_day4[LC] = lookupscalar(self.IrrigationLUT, 10, self.Crop[LC]) # [Julian day]
		self.irrigation_amount4[LC] = lookupscalar(self.IrrigationLUT, 11, self.Crop[LC]) # [mm] 
		self.irrigation_day5[LC] = lookupscalar(self.IrrigationLUT, 12, self.Crop[LC]) # [Julian day]
		self.irrigation_amount5[LC] = lookupscalar(self.IrrigationLUT, 13, self.Crop[LC]) # [mm] 
		self.irrigation_day6[LC] = lookupscalar(self.IrrigationLUT, 14, self.Crop[LC]) # [Julian day]
		self.irrigation_amount6[LC] = lookupscalar(self.IrrigationLUT, 15, self.Crop[LC]) # [mm] 
		self.irrigation_day7[LC] = lookupscalar(self.IrrigationLUT, 16, self.Crop[LC]) # [Julian day]
		self.irrigation_amount7[LC] = lookupscalar(self.IrrigationLUT, 17, self.Crop[LC]) # [mm] 
		self.irrigation_day8[LC] = lookupscalar(self.IrrigationLUT, 18, self.Crop[LC]) # [Julian day]
		self.irrigation_amount8[LC] = lookupscalar(self.IrrigationLUT, 19, self.Crop[LC]) # [mm] 
		self.irrigation_day9[LC] = lookupscalar(self.IrrigationLUT, 20, self.Crop[LC]) # [Julian day]
		self.irrigation_amount9[LC] = lookupscalar(self.IrrigationLUT, 21, self.Crop[LC]) # [mm] 
		self.irrigation_day10[LC] = lookupscalar(self.IrrigationLUT, 22, self.Crop[LC]) # [Julian day]
		self.irrigation_amount10[LC] = lookupscalar(self.IrrigationLUT, 23, self.Crop[LC]) # [mm] 
		#self.report(self.irrigation_day1[LC],"irid1" + lc_string(LC))
		#self.report(self.irrigation_amount1[LC],"iria1" + lc_string(LC))
		
		# -------------Planting design tab ---------------------------------------------------------------------------------------------
		self.RowDistance[LC] = lookupscalar(self.PlantationLUT, 1, self.Crop[LC])	# [m] distance between rows
		# Revision 132: Add fine root respiration option
		# self.RowDistanceWithin[LC] = max(0.05, lookupscalar(self.PlantationLUT, 3, self.Crop[LC]))	 # [m] distance of plants within a row
		self.RowDistanceWithin[LC] = max(0.05, lookupscalar(self.PlantationLUT, 2, self.Crop[LC]))	 # [m] distance of plants within a row

		if LC == SC:
			self.plant_dens[LC] = max(1, (100 / self.RowDistance[LC])\
			* (100 / self.RowDistanceWithin[LC]))	# [ha^-1]
		if LC == IC:

			# Distance between rows of both intercropped species
			self.interSpeciesDist = ifthenelse(self.intercropped_plot,\
			# lookupscalar(self.PlantationLUT, 7, self.RotationMember[SC]), 0)	 # [m]
			lookupscalar(self.PlantationLUT, 7, self.Crop[SC]), 0)	 # [m]
			
			# interplantedRows correctly contains self.RowDistance[SC], although we are in loop index IC. In the GUI the value must be entered in the correct row [SC]!
			self.interplantedRows = ifthenelse(self.RowDistance[IC] == 0, 0,\
			# Revision 159: Intercropped row calculation corrected
			# max(0, (self.RowDistance[SC] - 2 * self.interSpeciesDist) / self.RowDistance[IC]))
			max(0, (self.RowDistance[SC] - 2 * self.interSpeciesDist) / self.RowDistance[IC])) + 1   # [] number of intercropped rows
			
			# Equation for IC contains number of interplanted rows; number of IC blocks is calculated as spaces between SC rows.
			self.plant_dens[LC] = max(1, ifthenelse(self.intercropped_plot,
			# (100 / self.RowDistance[SC] - 1) * (100 / self.RowDistanceWithin[IC] - 1) * self.interplantedRows, 0))	# [ha^-1]
			# Rev 94: Alternate calculation
			(100 / self.RowDistance[SC] * self.interplantedRows) * (100 / self.RowDistanceWithin[IC]), 0))	# [ha^-1]
		# self.report(self.plant_dens[LC],"pld" + lc_string(LC))

		# Not the same for SC and IC
		if LC == SC:
			# Calculate row orientation of SC species
			# User input: Range 0 - 90 degrees, 0 degrees E-W orientation 90 = N-S, shading only by individuals of the same species
			self.rowOrientation = ifthenelse(self.intercropped_plot, lookupscalar(self.PlantationLUT, 4, self.Crop[LC]), 0)	# [degrees]
			# Modulo angle (for values > 180 not entered via GUI)
			self.mod_angle = self.rowOrientation % 180	# [degrees]
			# Mirrored angle
			self.mod_orientation = ifthenelse(self.mod_angle > scalar(90), scalar(180) - self.mod_angle, self.mod_angle)  # [degrees]
		# Adapt canopy shape to light conditions. Input value 1 for shade tolerant species, which will not adapt their canopy shape to light conditions, 0.5 half-shade tolerant species and 0 for full-sun species
		self.ShadeToleranceInput[LC] = lookupscalar(self.PlantationLUT, 8, self.Crop[LC])

		# ------ Belowground -----------------------------------------------------------------------------------------------------------
		# Density to convert root biomass into volume (or vice versa)
		self.dens_rtf[LC] = lookupscalar(self.PlantationLUT, 9, self.Crop[LC])	# [Mg/m^3]
		self.rtmdc[LC] = lookupscalar(self.PlantationLUT, 10, self.Crop[LC])	# [Mg/m^3]
		# Fine root radius
		self.rad_rtf[LC] = lookupscalar(self.PlantationLUT, 11, self.Crop[LC])	 # [mm] Fine root radius
		# Rhizosphere radius: Cross-section of (fine root + rhizosphere - fine root)
		self.rhizo_rad[LC] = lookupscalar(self.PlantationLUT, 12, self.Crop[LC])	# [mm] Rhizosphere radius
		# Volume extension of root system depending on root biomass (the inverse of root weight density)
		self.rt_sys_mass_to_vol[LC] = lookupscalar(self.PlantationLUT, 13, self.Crop[LC])	# [m^3 / Mg]
		# Morphological factor to convert root system volume into rhizosphere volume (overlap at branching points). Potential default 0.01
		self.rt_branch_fact[LC] = lookupscalar(self.PlantationLUT, 14, self.Crop[LC])	# [] 
		
		# ------ Pruning tab -----------------------------------------------------------------------------------------------------------
		self.Prune_Switch[LC] = lookupscalar(self.PruneLUT, 1, self.Crop[LC])
		self.PruneDay1[LC] = ifthenelse(self.Prune_Switch[LC] == 0, 0, lookupscalar(self.PruneLUT, 2, self.Crop[LC]))
		self.PruneDay2[LC] = ifthenelse(self.Prune_Switch[LC] == 0, 0, lookupscalar(self.PruneLUT, 3, self.Crop[LC]))
		# This is the proportion that is taken away, not the one that remains on the plant; branches exclude trunk
		self.PruningRateBranches[LC] = lookupscalar(self.PruneLUT, 4, self.Crop[LC])
		self.PruningRateLeaf[LC] = lookupscalar(self.PruneLUT, 5, self.Crop[LC])
		self.PruningRateMulchStem[LC] = lookupscalar(self.PruneLUT, 6, self.Crop[LC])
		self.PruningRateMulchLeaf[LC] = lookupscalar(self.PruneLUT, 7, self.Crop[LC])

		# ------ Physioloogical stress tab	--------------------------------------------------------------------------------------------
		self.N_Limit[LC] = lookupscalar(self.PlantStressLUT, 1, self.Crop[LC])	 # []
		self.P_Limit[LC] = lookupscalar(self.PlantStressLUT, 2, self.Crop[LC])	 # []
		self.K_Limit[LC] = lookupscalar(self.PlantStressLUT, 3, self.Crop[LC])	 # []
		self.WaterLimit[LC] = lookupscalar(self.PlantStressLUT, 4, self.Crop[LC])	# []

		# ------ Harvest Residues tab --------------------------------------------------------------------------------------------------
		self.FodderIndex_lv[LC] = lookupscalar(self.HarvResiduesLUT, 1, self.Crop[LC])	 # [] part of leaves used as fodder
		self.FodderIndex_st[LC] = lookupscalar(self.HarvResiduesLUT, 2, self.Crop[LC])	 # [] part of stems used as fodder
		self.FodderIndex_so[LC] = lookupscalar(self.HarvResiduesLUT, 3, self.Crop[LC])	 # [] part of stems used as fodder
		
		# ------------- Plant morphology tab ------------------------------------------------------------------------------------------
		self.IsTree[LC] = boolean(lookupscalar(self.CanopyStructureLUT, 1, self.Crop[LC]))
		self.Herbaceous[LC] = ifthenelse(pcror(self.IsTree[LC], self.annual[LC]), boolean(0), boolean(1))
		self.CanopyHeightMax[LC] = lookupscalar(self.CanopyStructureLUT, 2, self.Crop[LC])	# [m] maximum radius in open space
		self.CrownRadiusMax[LC] = lookupscalar(self.CanopyStructureLUT, 4, self.Crop[LC])	# [m] maximum radius in open space
		self.crown_rad_ini[LC] = lookupscalar(self.CanopyStructureLUT, 5, self.Crop[LC]) # [m] initial crown radius upon germination
		self.LAIcritBranching[LC] = max(0.15, lookupscalar(self.CanopyStructureLUT, 6, self.Crop[LC]))	 # [] LAI at which branching (crown radius expansion) starts
		self.CrownShape[LC] = lookupscalar(self.CanopyStructureLUT, 7, self.Crop[LC])	# [] Green canopy CrownRadius/Height ratio
		self.TrunkShape[LC] = lookupscalar(self.CanopyStructureLUT, 8, self.Crop[LC])	# [] assuming conical trunk shape, factor estimating top trunk diam. = self.DBH * Trunkshape or Trunkshape = TopDiam/self.DBH
		self.WoodDensity[LC] = lookupscalar(self.CanopyStructureLUT, 9, self.Crop[LC])	 # [g/cm3] wood density
		self.aStemAllometry[LC] = lookupscalar(self.CanopyStructureLUT, 10, self.Crop[LC])	# [] a constant of allometric equation Wstem=a*self.DBH*exp(b)
		self.bStemAllometry[LC] = lookupscalar(self.CanopyStructureLUT, 11, self.Crop[LC])	 # [] b constant of allometric equation Wstem=a*self.DBH*exp(b)
		self.rt_sys_rad_max[LC] = lookupscalar(self.CanopyStructureLUT, 12, self.Crop[LC]) * 100	# [m]
		
		# ------ Land cover tab --------------------------------------------------------------------------------------------------------
		self.thousand_seed_weight[LC] = lookupscalar(self.LandcoverLUT, 1, self.Crop[LC])		   # [kg]
		self.LAIcrit[LC] = max(0.01, lookupscalar(self.LandcoverLUT, 2, self.Crop[LC]))	# [m2/m2]
		self.rootSysDepthMax[LC] = min(self.thickness_pr, lookupscalar(self.LandcoverLUT, 3, self.Crop[LC]))	# [cm] Maximum species-specific rooting depth
		self.lai_plant_exprate_max[LC] = min(1.0, lookupscalar(self.LandcoverLUT, 4, self.Crop[LC]))	 # [] maximum LAI expansion rate
		self.evergreen[LC] = min(1, lookupscalar(self.LandcoverLUT, 5, self.Crop[LC]))	 # [] evergreen=0, fully decidious=1
		self.NFixRatio[LC] = lookupscalar(self.LandcoverLUT, 6, self.Crop[LC])	 # []
		# http://www.fao.org/docrep/X0490E/x0490e0b.htm#tabulated%20kc%20values
		self.kC[LC] = lookupscalar(self.LandcoverLUT, 7, self.Crop[LC]) # Empirical single crop coefficient for evapotranspiration []
		self.crop_drought_fac[LC] = lookupscalar(self.LandcoverLUT, 8, self.Crop[LC])	 # []
		self.WUE[LC] = lookupscalar(self.LandcoverLUT, 9, self.Crop[LC])	# [l/kg biomass] Water use efficiency
		self.TDbase[LC] = lookupscalar(self.LandcoverLUT, 10, self.Crop[LC])	# [°C] Base temperature for plant development
		self.Toptlow[LC] = lookupscalar(self.LandcoverLUT, 11, self.Crop[LC])	# optimal lower temperature for AMD; T_opt_high = TDmax1; in the GUI we use T_opt_high
		self.TDmax1[LC] = lookupscalar(self.LandcoverLUT, 12, self.Crop[LC])	# [°C] Above this temperature growth is linear
		self.TDmax2[LC] = lookupscalar(self.LandcoverLUT, 13, self.Crop[LC])	# [°C] Above this temperature growth stagnates
		self.DD2Flower[LC] = lookupscalar(self.LandcoverLUT, 14, self.Crop[LC])	 # [degreedays]
		self.DD2Harvest[LC] = lookupscalar(self.LandcoverLUT, 15, self.Crop[LC])	# [degreedays]
		self.Day1stFlower[LC] = lookupscalar(self.LandcoverLUT, 16, self.Crop[LC])	 # [] Julian day
		self.StartFlowPer[LC] = lookupscalar(self.LandcoverLUT, 17, self.Crop[LC])	 # [] Julian day
		self.EndFlowPer[LC] = lookupscalar(self.LandcoverLUT, 18, self.Crop[LC])	# [] Julian day
		self.AlbedoPlant[LC] = lookupscalar(self.LandcoverLUT, 19, self.Crop[LC])	# [] Reflection of diffuse light
		self.MaintRespCoeffStem[LC] = lookupscalar(self.LandcoverLUT, 20, self.Crop[LC])	# Maintenance respiration [].
		self.MaintRespCoeffLeaves[LC] = lookupscalar(self.LandcoverLUT, 21, self.Crop[LC])	 # Maintenance respiration [].
		self.MaintRespCoeff_rtf[LC] = lookupscalar(self.LandcoverLUT, 22, self.Crop[LC])	 # Maintenance respiration fine roots [].
		self.LeafTurnoverTime[LC] = lookupscalar(self.LandcoverLUT, 23, self.Crop[LC])	 # turnover time [d] of leaves
		self.BranchTurnoverTime[LC] = max(1, lookupscalar(self.LandcoverLUT, 24, self.Crop[LC]))	# days
		self.FineRootTurnoverTime[LC] = lookupscalar(self.LandcoverLUT, 25, self.Crop[LC])	 # turnover time [d] of fine roots
		self.rtcrs_prop[LC] = ifthenelse(pcror(self.annual[LC], self.Herbaceous[LC]), 0,
		scalar(lookupscalar(self.LandcoverLUT, 26, self.Crop[LC])))	# [] fraction of root growth going to coase roots (only for woody plants)
		
		# ------ Grassland tab ---------------------------------------------------------------------------------------------------------
		self.Response_RootRatio[LC] = lookupscalar(self.GrasslandLUT, 1, self.Crop[LC])  # []
		self.ReserveFraction_max[LC] = lookupscalar(self.GrasslandLUT, 2, self.Crop[LC])	  # max fraction of growth reserves, related to root mass [Mg/Mg]
		self.ReserveRemobMax[LC] = lookupscalar(self.GrasslandLUT, 3, self.Crop[LC])	  # [] max fraction of reserve pool that can be mobilised per time step
		self.DormancyCount_ini[LC] = lookupscalar(self.GrasslandLUT, 4, self.Crop[LC])	 # days
		self.DormancyCountMax[LC] = ifthenelse(self.annual[LC], 1, lookupscalar(self.GrasslandLUT, 5, self.Crop[LC]))	#
		self.ThetaCrit_Dorm[LC] = lookupscalar(self.GrasslandLUT, 6, self.Crop[LC])  #
		self.DormancyStart[LC] = lookupscalar(self.GrasslandLUT, 7, self.Crop[LC])	 # day of year
		self.DormancyEnd[LC] = lookupscalar(self.GrasslandLUT, 8, self.Crop[LC])	 # day of year
		#self.report(self.ThetaCrit_Dorm[SC],"dorcri")
		self.seed_sink_stress[LC] = scalar(0)		
		self.seed_sink_stress_sum[LC] = scalar(0)		
		self.seed_sink_stress_days[LC] = scalar(0)		

		# ------ Assimilates tab -------------------------------------------------------------------------------------------------------
		# Partitioning as depending on plant development stages
		self.PRT_D1[LC] = lookupscalar(self.AssimilatesLUT, 1, self.Crop[LC])	# [] root alloc, cardinal point 1, development
		self.PRT_P1[LC] = lookupscalar(self.AssimilatesLUT, 2, self.Crop[LC])	# [] root alloc, cardinal point 2, alloc
		self.PRT_D2[LC] = lookupscalar(self.AssimilatesLUT, 3, self.Crop[LC])	# [] root alloc, cardinal point 1, development
		self.PRT_P2[LC] = lookupscalar(self.AssimilatesLUT, 4, self.Crop[LC])	# [] root alloc, cardinal point 2, alloc
		self.PLV_D1[LC] = lookupscalar(self.AssimilatesLUT, 5, self.Crop[LC])	# [] leaf alloc, cardinal point 1, development
		self.PLV_P1[LC] = lookupscalar(self.AssimilatesLUT, 6, self.Crop[LC])	# [] leaf alloc, cardinal point 2, alloc
		self.PLV_D2[LC] = lookupscalar(self.AssimilatesLUT, 7, self.Crop[LC])	# [] leaf alloc, cardinal point 1, development
		self.PLV_P2[LC] = lookupscalar(self.AssimilatesLUT, 8, self.Crop[LC])	# [] leaf alloc, cardinal point 2, alloc
		self.PSO_D1[LC] = lookupscalar(self.AssimilatesLUT, 9, self.Crop[LC])	# [] storage organ alloc, cardinal point 1, development
		self.PSO_P1[LC] = lookupscalar(self.AssimilatesLUT, 10, self.Crop[LC])	 # [] storage organ alloc, cardinal point 2, alloc
		self.PSO_D2[LC] = lookupscalar(self.AssimilatesLUT, 11, self.Crop[LC])	 # [] storage organ alloc, cardinal point 1, development
		self.PSO_P2[LC] = lookupscalar(self.AssimilatesLUT, 12, self.Crop[LC])	 # [] storage organ alloc, cardinal point 2, alloc
		self.AMD_D1[LC] = lookupscalar(self.AssimilatesLUT, 13, self.Crop[LC])	 # [kgCO2 ha - 1 h - 1] max assimilation, cardinal point 1, development
		self.AMD_P1[LC] = lookupscalar(self.AssimilatesLUT, 14, self.Crop[LC])	 # [kgCO2 ha - 1 h - 1] max assimilation, cardinal point 2, rate
		self.AMD_D2[LC] = lookupscalar(self.AssimilatesLUT, 15, self.Crop[LC])	 # [kgCO2 ha - 1 h - 1] max assimilation, cardinal point 1, development
		self.AMD_P2[LC] = lookupscalar(self.AssimilatesLUT, 16, self.Crop[LC])	 # [kgCO2 ha - 1 h - 1] max assimilation, cardinal point 1, rate
		self.SLA_D1[LC] = lookupscalar(self.AssimilatesLUT, 17, self.Crop[LC])	 # [m^2/kg] specific leaf area, cardinal point 1, development
		self.SLA_P1[LC] = lookupscalar(self.AssimilatesLUT, 18, self.Crop[LC])	 # [m^2/kg] specific leaf area, cardinal point 2, SLA
		self.SLA_D2[LC] = lookupscalar(self.AssimilatesLUT, 19, self.Crop[LC])	 # [m^2/kg] specific leaf area, cardinal point 1, development
		self.SLA_P2[LC] = lookupscalar(self.AssimilatesLUT, 20, self.Crop[LC])	 # [m^2/kg] specific leaf area, cardinal point 2, SLA

		# ------ Plant NPK tab ---------------------------------------------------------------------------------------------------------
		self.NTar_lvD1[LC] = lookupscalar(self.NPKPlantLUT, 1, self.Crop[LC])	# all in [g/g]
		self.NTar_lvP1[LC] = lookupscalar(self.NPKPlantLUT, 2, self.Crop[LC])
		self.NTar_lvD2[LC] = lookupscalar(self.NPKPlantLUT, 3, self.Crop[LC])
		self.NTar_lvP2[LC] = lookupscalar(self.NPKPlantLUT, 4, self.Crop[LC])

		self.NTar_rtD1[LC] = lookupscalar(self.NPKPlantLUT, 5, self.Crop[LC])
		self.NTar_rtP1[LC] = lookupscalar(self.NPKPlantLUT, 6, self.Crop[LC])
		self.NTar_rtD2[LC] = lookupscalar(self.NPKPlantLUT, 7, self.Crop[LC])
		self.NTar_rtP2[LC] = lookupscalar(self.NPKPlantLUT, 8, self.Crop[LC])

		self.NTar_stD1[LC] = lookupscalar(self.NPKPlantLUT, 9, self.Crop[LC])
		self.NTar_stP1[LC] = lookupscalar(self.NPKPlantLUT, 10, self.Crop[LC])
		self.NTar_stD2[LC] = lookupscalar(self.NPKPlantLUT, 11, self.Crop[LC])
		self.NTar_stP2[LC] = lookupscalar(self.NPKPlantLUT, 12, self.Crop[LC])

		self.NTar_soD1[LC] = lookupscalar(self.NPKPlantLUT, 13, self.Crop[LC])
		self.NTar_soP1[LC] = lookupscalar(self.NPKPlantLUT, 14, self.Crop[LC])
		self.NTar_soD2[LC] = lookupscalar(self.NPKPlantLUT, 15, self.Crop[LC])
		self.NTar_soP2[LC] = lookupscalar(self.NPKPlantLUT, 16, self.Crop[LC])

		self.PTar_lvD1[LC] = lookupscalar(self.NPKPlantLUT, 17, self.Crop[LC])
		self.PTar_lvP1[LC] = lookupscalar(self.NPKPlantLUT, 18, self.Crop[LC])
		self.PTar_lvD2[LC] = lookupscalar(self.NPKPlantLUT, 19, self.Crop[LC])
		self.PTar_lvP2[LC] = lookupscalar(self.NPKPlantLUT, 20, self.Crop[LC])

		self.PTar_rtD1[LC] = lookupscalar(self.NPKPlantLUT, 21, self.Crop[LC])
		self.PTar_rtP1[LC] = lookupscalar(self.NPKPlantLUT, 22, self.Crop[LC])
		self.PTar_rtD2[LC] = lookupscalar(self.NPKPlantLUT, 23, self.Crop[LC])
		self.PTar_rtP2[LC] = lookupscalar(self.NPKPlantLUT, 24, self.Crop[LC])

		self.PTar_stD1[LC] = lookupscalar(self.NPKPlantLUT, 25, self.Crop[LC])
		self.PTar_stP1[LC] = lookupscalar(self.NPKPlantLUT, 26, self.Crop[LC])
		self.PTar_stD2[LC] = lookupscalar(self.NPKPlantLUT, 27, self.Crop[LC])
		self.PTar_stP2[LC] = lookupscalar(self.NPKPlantLUT, 28, self.Crop[LC])

		self.PTar_soD1[LC] = lookupscalar(self.NPKPlantLUT, 29, self.Crop[LC])
		self.PTar_soP1[LC] = lookupscalar(self.NPKPlantLUT, 30, self.Crop[LC])
		self.PTar_soD2[LC] = lookupscalar(self.NPKPlantLUT, 31, self.Crop[LC])
		self.PTar_soP2[LC] = lookupscalar(self.NPKPlantLUT, 32, self.Crop[LC])

		self.KTar_lvD1[LC] = lookupscalar(self.NPKPlantLUT, 33, self.Crop[LC])
		self.KTar_lvP1[LC] = lookupscalar(self.NPKPlantLUT, 34, self.Crop[LC])
		self.KTar_lvD2[LC] = lookupscalar(self.NPKPlantLUT, 35, self.Crop[LC])
		self.KTar_lvP2[LC] = lookupscalar(self.NPKPlantLUT, 36, self.Crop[LC])

		self.KTar_rtD1[LC] = lookupscalar(self.NPKPlantLUT, 37, self.Crop[LC])
		self.KTar_rtP1[LC] = lookupscalar(self.NPKPlantLUT, 38, self.Crop[LC])
		self.KTar_rtD2[LC] = lookupscalar(self.NPKPlantLUT, 39, self.Crop[LC])
		self.KTar_rtP2[LC] = lookupscalar(self.NPKPlantLUT, 40, self.Crop[LC])

		self.KTar_stD1[LC] = lookupscalar(self.NPKPlantLUT, 41, self.Crop[LC])
		self.KTar_stP1[LC] = lookupscalar(self.NPKPlantLUT, 42, self.Crop[LC])
		self.KTar_stD2[LC] = lookupscalar(self.NPKPlantLUT, 43, self.Crop[LC])
		self.KTar_stP2[LC] = lookupscalar(self.NPKPlantLUT, 44, self.Crop[LC])

		self.KTar_soD1[LC] = lookupscalar(self.NPKPlantLUT, 45, self.Crop[LC])
		self.KTar_soP1[LC] = lookupscalar(self.NPKPlantLUT, 46, self.Crop[LC])
		self.KTar_soD2[LC] = lookupscalar(self.NPKPlantLUT, 47, self.Crop[LC])
		self.KTar_soP2[LC] = lookupscalar(self.NPKPlantLUT, 48, self.Crop[LC])

		# ------ Plant Quality tab	  --------------------------------------------------------------------------------------------------
		# Use Conc to avoid confusion with Leaf_Lignin in grazing-----------------------------------------------------------------------
		self.Leaf_Lignin_Conc[LC] = lookupscalar(self.PlantQualityLUT, 1, self.Crop[LC])  # []
		self.Stem_Lignin_Conc[LC] = lookupscalar(self.PlantQualityLUT, 2, self.Crop[LC])  # []
		self.Root_Lignin_Conc[LC] = lookupscalar(self.PlantQualityLUT, 3, self.Crop[LC])  # []
		self.Storage_Lignin_Conc[LC] = self.Root_Lignin_Conc[LC]
		# Root Lignin is used for both leaves and fruits / seeds - temporary
		self.Leaf_PP_Conc[LC] = lookupscalar(self.PlantQualityLUT, 4, self.Crop[LC])	  # []	  
		self.Stem_PP_Conc[LC] = lookupscalar(self.PlantQualityLUT, 5, self.Crop[LC])	  # []	 
		self.Root_PP_Conc[LC] = lookupscalar(self.PlantQualityLUT, 6, self.Crop[LC])	  # []	
		self.Storage_PP_Conc[LC] = lookupscalar(self.PlantQualityLUT, 6, self.Crop[LC]) # []

		# ----- Remobilisation is the share that goes back into the plant before abscission --------------------------------------------
		self.remob_efficacy_n[LC] = lookupscalar(self.PlantQualityLUT, 7, self.Crop[LC]) # []
		self.remob_efficacy_p[LC] = lookupscalar(self.PlantQualityLUT, 8, self.Crop[LC]) # []
		self.remob_efficacy_k[LC] = lookupscalar(self.PlantQualityLUT, 9, self.Crop[LC]) # []
		
		# ------ Plant impact tab ------------------------------------------------------------------------------------------------------
		self.CovEffLitter[LC] = lookupscalar(self.PlantImpactLUT, 1, self.Crop[LC])	 # Cover efficiency of litter layer
		self.BDBDRefVeg[LC] = lookupscalar(self.PlantImpactLUT, 2, self.Crop[LC])	# []
		self.nutrient_sorbed_access[LC] = lookupscalar(self.PlantImpactLUT, 3, self.Crop[LC]) # [] Efficiency of roots to access sorbed nutrients (fraction of sorbed nutrients)
		# self.nitrification_modifier = scalar(lookupscalar(self.PlantImpactLUT, 5, self.Crop[LC]))	# [] Impact of plants on nitrification (multiplier for NO3 in mineral N), e.g. BNI biological nitrification inhibition - not yet implementedd
		#self.report(self.nitrification_modifier,"NO3mod")
		
	def read_in_soil_lut(self, h):
		print("Running read_in_soil_lut")
		# ------ Generate overall soil lut --------------------------------------------------------------------------------------------------------
		# Extract number of soil units
		self.pcr_soil_map = nominal(self.SoilUnit)#readmap('soil.map')
		np_soil_map = pcr2numpy(self.pcr_soil_map, -9999)
		# Extract number of soil units (if the map contains mv ,we need to subtract 1, because else -9999 is considered a soil number)
		if -9999 in np_soil_map:
			n_soils = len(np.unique(np_soil_map)) - 1
		else:
			n_soils = len(np.unique(np_soil_map))

		# Define a list of soils and fill it with soil identifiers
		Soils = []
		for s in range(1, n_soils + 1):
			# !!! To do: All lut must have the same number of horizons !!!
			# For soil with less horizons, the lowest ones should be parameterised as thickness == 0
			soil_luts = "soil{}.lut".format(s)
			# soil_luts = f"soil{s}.lut"	# Python3
			soil_index = "S{}".format(s)
			# soil_index = f"S{s}"	# Python3
			# Soils.append(soil_luts)
			# print(Soils)

			# Read in data from soil-specific luts omitting headers (because these start from 1 for every lut)
			# # Mit genfromtxt kann definiert werden wie nans behandelt werden sollen, mit loadtxt nicht
			# # soil_data = np.genfromtxt(soil_luts, skip_header = 1)
			soil_data_nohead = np.loadtxt(soil_luts, skiprows = 1)
			
			# Delete first col of each lut
			soil_data_skip_col = np.delete(soil_data_nohead, 0, 1)
			
			# Transpose luts
			soil_data_transposed = soil_data_skip_col.T
			
			# Reshape all lut into one line per horizon
			a = np.size(soil_data_transposed)
			soil_data_reshaped = np.reshape(soil_data_transposed, a)

			if s == 1:
				# Add new header row
				headers = [np.arange(a) + 1]
				soil_data_all = np.append(headers, [soil_data_reshaped], axis = 0)

			else:
				soil_data_all = np.append(soil_data_all, [soil_data_reshaped], axis = 0)

		# Add first column and upper left
		first_col = np.arange(n_soils + 1)
		all_soils_lut = np.insert(soil_data_all, 0, first_col, axis = 1)
		all_soils_lut[0,0] = int(-9)
		
		# !!! To do: File should allow "generate lut with headers" from GUI !!!
		np.savetxt("soil_lut_all.csv", all_soils_lut, fmt = '%.5f')	# for numerical data, float showing 5 decimals

		# Determine number of horizons from the last lut (all are of equal dimensions)
		self.all_soil_lut = ("soil_lut_all.csv")
		self.n_hor = soil_data_nohead.shape[0]
		print("number of soil horizons: " + str(self.n_hor))
		# n_cols = all_soils_lut.shape[1]
		# lut for SOM decomposition rates
		self.k_rates_lut = ("k_rates.lut")
		
		self.thickness_pr = scalar(0)
		self.lower_bound_pr = scalar(0)
		hor = 0	# column navigator, could be expressed as h+1
		for h in range(self.n_hor):
			hor += 1
			self.thickness[h] = lookupscalar(self.all_soil_lut, hor, self.SoilUnit)	 # [cm]
			self.thickness_prev[h] = self.thickness[h]
			self.thickness_pr = self.thickness_pr + self.thickness[h]	 # [cm]
		
			# lower bounds are added up over horizons
			self.lower_bound_pr = self.lower_bound_pr + self.thickness[h]
			self.lower_bound[h] = self.lower_bound_pr
			
			# Hook for future spatially explicit parameterisation data (e.g. soil data from iSDA)
			# Requires one map per soil horizon
			# self.stones[h] = readmap("stones_{}.map".format(hor)) # [% vol]
			# self.stones[h] = readmap(f"stones_{hor}.map") # [% vol] # Python3

			# This is needed for surface litter, erosion and deposition, which apply only to the current top soil
			self.top_soil[h] = boolean(ifthenelse(self.thickness[h] >= self.lower_bound[h], scalar(1), 0))
			self.stones[h] = lookupscalar(self.all_soil_lut, self.n_hor + hor, self.SoilUnit)  # [% vol]
			self.bd_adj[h] = lookupscalar(self.all_soil_lut, 2 * self.n_hor + hor, self.SoilUnit)  # [] compaction factor for BD adjustment
			self.sand[h] = lookupscalar(self.all_soil_lut, 3 * self.n_hor + hor, self.SoilUnit)	 # []
			self.clay[h] = lookupscalar(self.all_soil_lut, 4 * self.n_hor + hor, self.SoilUnit)	 # []
			self.soc[h] = lookupscalar(self.all_soil_lut, 5 * self.n_hor + hor, self.SoilUnit)	# [%]
			self.nt[h] = lookupscalar(self.all_soil_lut, 6 * self.n_hor + hor, self.SoilUnit)  # [g/kg]
			self.cn_soil[h] = ifthenelse(self.nt[h] == 0, 25, min(100, max(3, self.soc[h] * 10 / self.nt[h])))
			self.nmin[h] = lookupscalar(self.all_soil_lut, 7 * self.n_hor + hor, self.SoilUnit)	 # [g/kg]
			self.pbray[h] = lookupscalar(self.all_soil_lut, 8 * self.n_hor + hor, self.SoilUnit)  # [mg/kg]
			self.kav[h] = lookupscalar(self.all_soil_lut, 9 * self.n_hor + hor, self.SoilUnit)	# [g/kg]
			self.ph[h] = lookupscalar(self.all_soil_lut, 10 * self.n_hor + hor, self.SoilUnit)	# []
			self.theta_rel[h] = lookupscalar(self.all_soil_lut, 11 * self.n_hor + hor, self.pcr_soil_map)  # []
			self.p_sorp[h] = lookupscalar(self.all_soil_lut, 12 * self.n_hor + hor, self.pcr_soil_map)	# []
			self.p_rel_parmat[h] = lookupscalar(self.all_soil_lut, 13 * self.n_hor + hor, self.pcr_soil_map)# [mg / kg / d] P released from parent material
			self.k_rel_parmat[h] = lookupscalar(self.all_soil_lut, 14 * self.n_hor + hor, self.pcr_soil_map)# [mg / kg / d] K released from parent material
			self.NO3_in_N_conc[h] = lookupscalar(self.all_soil_lut, 15 * self.n_hor + hor, self.pcr_soil_map) # [] NO3 proportion in mineral N (used for calculation of N adsorption coefficient)
			#self.NO3_in_N_conc[h] = ifthenelse(self.NO3_in_N_conc[h] == -9999, scalar(0), self.NO3_in_N_conc[h]) # [] NO3 proportion in mineral N (used for calculation of N adsorption coefficient)
			self.ads_coeff_NO3[h] = lookupscalar(self.all_soil_lut, 16 * self.n_hor + hor, self.pcr_soil_map) # [L/Kg] NO3 adsorption coefficient
			self.ads_coeff_NH4[h] = lookupscalar(self.all_soil_lut, 17 * self.n_hor + hor, self.pcr_soil_map) # [L/Kg] NH4 adsorption coefficient
			self.ads_coeff_K[h] = lookupscalar(self.all_soil_lut, 18 * self.n_hor + hor, self.pcr_soil_map) # [L/Kg] K+ adsorption coefficient
			# self.report(self.NO3_in_N_conc[h], "NO3pri{}_".format(h+1))
			# self.report(self.ads_coeff_NO3[h], "KNO3i{}_".format(h+1))
			# self.report(self.ads_coeff_NH4[h], "KNH4i{}_".format(h+1))

			self.ksat_parent = 30 # [mm / d] entry only for lowest horizon
			self.P_sorp_clay[h] = self.clay[h]	 # []  Placeholder for coefficient for clay contents
			
			# Read in lut for SOM decomposition rates
			self.k_lit_met[h] = lookupscalar(self.k_rates_lut, 1, h+1)
			self.k_lit_struc[h] = lookupscalar(self.k_rates_lut, 2, h+1)
			self.k_act[h] = lookupscalar(self.k_rates_lut, 3, h+1)
			self.k_slow[h] = lookupscalar(self.k_rates_lut, 4, h+1)
			self.k_pass[h] = lookupscalar(self.k_rates_lut, 5, h+1)
			# self.report(self.k_lit_struc[h], "klstr{}_".format(h+1))
			
	def read_in_lusom_litterini_lut(self, h, LC):
		print("Running read_in_lusom_litterini_lut")
		## This function goes with LandCoverList, not RotationMember, because we apply it only once on day 1
		# This function goes with LandCoverList, not Crop, because we apply it only once on day 1
		# Extract number of land uses (don't use LC map, because not all LC may appear; only lut is complete)
		# Subtract 1 for header row
		with open(self.LandcoverLUT) as f:
			n_lu = sum(1 for _ in f) - 1
			print("number of LU: " + str(n_lu))
			
		# Define a list of land uses and fill it with LU identifiers (each of which calls one existing lut)
		for lu in range(n_lu):
			lu +=  1
			lu_luts = "lusom{}.lut".format(lu)
			litter_luts = "litter_ini{}.lut".format(lu)
			# lu_luts = f"soil{lu}.lut"	# Python3

			# Read in data from LU-specific luts omitting headers (because these start from 1 for every lut)
			lu_data_nohead = np.loadtxt(lu_luts, skiprows = 1)
			litter_data_nohead = np.loadtxt(litter_luts, skiprows = 1)
			
			# Delete first col of each lut
			lu_data_skip_col = np.delete(lu_data_nohead, 0, 1)
			litter_data_skip_col = np.delete(litter_data_nohead, 0, 1)
			
			# Transpose luts
			lu_data_transposed = lu_data_skip_col.T
			litter_data_transposed = litter_data_skip_col.T
			
			# Reshape all lut into one line per horizon
			b = np.size(lu_data_transposed)
			lu_data_reshaped = np.reshape(lu_data_transposed, b)
			c = np.size(litter_data_transposed)
			litter_data_reshaped = np.reshape(litter_data_transposed, c)

			if lu == 1:
				# Add new header row
				lu_headers = [np.arange(b) + 1]
				lu_data_all = np.append(lu_headers, [lu_data_reshaped], axis = 0)
				litter_headers = [np.arange(c) + 1]
				litter_data_all = np.append(litter_headers, [litter_data_reshaped], axis = 0)

			else:
				lu_data_all = np.append(lu_data_all, [lu_data_reshaped], axis = 0)
				litter_data_all = np.append(litter_data_all, [litter_data_reshaped], axis = 0)

		# Add first column and upper left
		lu_first_col = np.arange(n_lu + 1)
		all_lu_lut = np.insert(lu_data_all, 0, lu_first_col, axis = 1)
		all_lu_lut[0,0] = int(-9)
		litter_first_col = np.arange(n_lu + 1)
		all_litter_lut = np.insert(litter_data_all, 0, litter_first_col, axis = 1)
		all_litter_lut[0,0] = int(-9)
		
		# !!! To do: File should allow "generate lut with headers" from GUI !!!
		np.savetxt("lu_lut_all.csv", all_lu_lut, fmt = '%.5f')	# for numerical data, float showing 5 decimals
		np.savetxt("litter_lut_all.csv", all_litter_lut, fmt = '%.5f')	# for numerical data, float showing 5 decimals

		self.all_lu_lut = ("lu_lut_all.csv")
		self.all_litter_lut = ("litter_lut_all.csv")

		for LC in range(self.IC_rounds):
			self.surf_lit_dm[LC] = lookupscalar(self.all_litter_lut, 1, self.LandCoverList[LC])	 # [Mg/ha]
			# self.report(self.surf_lit_dm[LC], "slidm" + lc_string(LC))
			self.surf_lit_lig_conc[LC] = lookupscalar(self.all_litter_lut, 2 + self.n_hor, self.LandCoverList[LC])  # []
			# self.report(self.surf_lit_lig_conc[LC], "slilg" + lc_string(LC))
			self.surf_lit_n_conc[LC] = lookupscalar(self.all_litter_lut, 3 + 2 * self.n_hor, self.LandCoverList[LC])	 # []
			# self.report(self.surf_lit_n_conc[LC], "slin" + lc_string(LC))
			self.surf_lit_p_conc[LC] = lookupscalar(self.all_litter_lut, 4 + 3 * self.n_hor, self.LandCoverList[LC])	 # []
			# self.report(self.surf_lit_p[LC], "slip" + lc_string(LC))
			self.surf_lit_p[LC] = self.surf_lit_p_conc[LC] * self.surf_lit_dm[LC]		 # [Mg/ha]
			self.surf_lit_k_conc[LC] = lookupscalar(self.all_litter_lut, 5 + 4 * self.n_hor, self.LandCoverList[LC])	 # []
			# self.report(self.surf_lit_k[LC], "slik" + lc_string(LC))
			self.surf_lit_k[LC] = self.surf_lit_k_conc[LC] * self.surf_lit_dm[LC]		 # [Mg/ha]

		for h in range(self.n_hor):
			self.som_act_frac[h] = {}
			self.som_slow_frac[h] = {}
			self.lit_dm[h] = {}
			self.lit_lig[h] = {}
			self.lit_n_conc[h] = {}
			self.lit_p_conc[h] = {}
			self.lit_k_conc[h] = {}
			self.lit_p[h] = {}
			self.lit_k[h] = {}
			for LC in range(self.IC_rounds):
				self.som_act_frac[h][LC] = lookupscalar(self.all_lu_lut, 1 + h, self.LandCoverList[LC])	# []
				self.som_slow_frac[h][LC] = lookupscalar(self.all_lu_lut, self.n_hor + 1 + h, self.LandCoverList[LC])	# []

				self.lit_dm[h][LC] = lookupscalar(self.all_litter_lut, 2 + h, self.LandCoverList[LC])	# [Mg/ha]
				# self.report(self.lit_dm[h][LC], "lidm{}".format(h+1) + lc_string(LC) )
				self.lit_lig[h][LC] = lookupscalar(self.all_litter_lut, 3 + self.n_hor + h, self.LandCoverList[LC])	 # []
				# self.report(self.lit_lig[h][LC], "lilg{}".format(h+1) + lc_string(LC) )
				self.lit_n_conc[h][LC] = lookupscalar(self.all_litter_lut, 4 + 2 * self.n_hor + h, self.LandCoverList[LC])	# []
				# self.report(self.lit_n_conc[h][LC], "lin{}".format(h+1) + lc_string(LC) )
				self.lit_p_conc[h][LC] = lookupscalar(self.all_litter_lut, 5 + 3 * self.n_hor + h, self.LandCoverList[LC])	 # []
				# self.report(self.lit_p_conc[h][LC], "lip{}".format(h+1) + lc_string(LC) )
				self.lit_p[h][LC] = self.lit_p_conc[h][LC] * self.lit_dm[h][LC]
				self.lit_k_conc[h][LC] = lookupscalar(self.all_litter_lut, 6 + 4 * self.n_hor + h, self.LandCoverList[LC])	# []
				# self.report(self.lit_k_conc[h][LC], "lik{}".format(h+1) + lc_string(LC) )
				self.lit_k[h][LC] = self.lit_k_conc[h][LC] * self.lit_dm[h][LC]

	def runSPAW(self, h):
		print("Running SPAW pedotransfer functions")
		for h in range(self.n_hor):
			self.som[h] = self.soc[h] * 1.724
			self.pwp_approx[h] = - 0.024 * self.sand[h] + 0.487 * self.clay[h] + 0.006 * self.som[h]\
			+ 0.005 * self.sand[h] * self.som[h] - 0.013 * self.clay[h] * self.som[h] + 0.068\
			* self.sand[h] * self.clay[h] + 0.031 # [dec% vol]
			self.pwp_rel[h] = self.pwp_approx[h] + 0.14 * self.pwp_approx[h] - 0.02 # [dec% vol] --> exported as pwp_rel and then converted to pwp
			# self.report(self.pwp_rel[h], "pwpr{}_".format(h+1))
			self.fc_approx1[h] = - 0.251 * self.sand[h] + 0.195 * self.clay[h] + 0.011 * self.som[h]\
			+ 0.006 * self.sand[h] * self.som[h] - 0.027 * self.clay[h] * self.som[h] + 0.452\
			* self.sand[h] * self.clay[h] + 0.299 # [dec % vol]
			self.fc_approx2[h] = self.fc_approx1[h] + (1.283 * self.fc_approx1[h] * self.fc_approx1[h]\
			- 0.374 * self.fc_approx1[h] - 0.015) # [dec % vol] --> exported as fc
			# self.report(self.fc_approx2[h], "fc2H{}_".format(h+1))
			self.ac_approx1[h] = 0.278 * self.sand[h] + 0.034 * self.clay[h] + 0.022 * self.som[h]\
			- 0.018 * self.sand[h] * self.som[h] - 0.027 * self.clay[h] * self.som[h] - 0.584\
			* self.sand[h] * self.clay[h] + 0.078  # [dec % vol]
			self.ac_approx2[h] = self.ac_approx1[h] + (0.636 * self.ac_approx1[h] - 0.107) # [dec % vol]
			self.ac_fc_sum[h] = self.ac_approx2[h] + self.fc_approx2[h] # [dec % vol]
			self.sand_adj[h] = - 0.097 * self.sand[h] + 0.043
			self.sat_adj[h] = self.ac_fc_sum[h] + self.sand_adj[h] # [dec % vol] --> exported as tpv
			# self.report(self.sat_adj[h], "sadjH{}_".format(h+1))
			self.bd_matrix_om[h] = (1 - self.sat_adj[h]) * 2.65	   # [Mg / m^3]
			# Matric density (without stones)
			self.bd_mat[h] = self.bd_matrix_om[h] * self.bd_adj[h]	  # [Mg / m^3]
			if self.dynamic_section == 0:
				# Bulk density
				self.bd[h] = self.stones[h] * 2.65 + (1 - self.stones[h]) * self.bd_mat[h]	# [Mg/m³] --> exported as bd
				self.bd_prev[h] = self.bd[h]
				self.som_prev[h] = self.som[h]
			self.tpv_rel[h] = 1 - (self.bd_mat[h] / 2.65) # [dec % vol]
			self.poros_change_fac[h] = max(0, 1 - self.bd_mat[h] / 2.65) - (1 - self.bd_matrix_om[h] / 2.65)
			self.fc_rel[h] = self.fc_approx2[h] + 0.2 * self.poros_change_fac[h] # [dec %]
			self.ac_comp[h] = (max(0, self.tpv_rel[h] - self.fc_rel[h]))
			# Natural logarithm (corresponding to math.log, which is not spatial)
			self.lambd[h] =	(ln(self.fc_rel[h]) - ln(self.pwp_rel[h])) / (ln(1500.) - ln(33.)) # []	 --> exported as lambd
			# self.report(self.lambd[h], "lamb{}_".format(h+1))
			self.stones_wt[h] = self.stones[h] / ((- self.bd_matrix_om[h] / 2.65) * self.stones[h] + self.stones[h] + self.bd_matrix_om[h] / 2.65)
			self.gravel_red_fac_ksat[h] = (1 - self.stones_wt[h]) / (1 - self.stones_wt[h] * (1 - 1.5 * (self.bd_mat[h] / 2.65)))
			self.ksat[h] = (1930 * self.ac_comp[h] ** (3 - self.lambd[h]) * self.gravel_red_fac_ksat[h] * 24) / self.rain_intervals_per_day # [mm/d] --> exported as Ksat
			# self.report(self.ksat[h], "ksat{}_".format(h+1))
			self.tension_b[h] = (ln(1500.) - ln(33.)) / (ln(self.fc_rel[h]) - ln(self.pwp_rel[h]))
			self.tension_a[h] = exp(ln(33.) + (self.tension_b[h] * ln(self.fc_rel[h])))
			self.psiE_approx1[h] = - 21.674 * self.sand[h] - 27.932 * self.clay[h] - 81.975 * self.ac_comp[h]\
			+ 71.121 * self.sand[h] * self.ac_comp[h] + 8.294 * self.clay[h] * self.ac_comp[h] + 14.05 * self.sand[h] * self.clay[h] + 27.161
			self.psiE[h] = max(0.001, self.psiE_approx1[h] + 0.02 * self.psiE_approx1[h] ** 2 - 0.113 * self.psiE_approx1[h] - 0.7) # [kPa]	 --> exported as psiE
			# self.report(self.psiE[h], "psie{}_".format(h+1))
			self.avFC[h] = (self.fc_rel[h] - self.pwp_rel[h]) * (1 - self.stones[h])
			self.air_entry_to_fc[h] = self.fc_rel[h] - (10 - 33) * (self.tpv_rel[h] - self.fc_rel[h]) / (33 - self.psiE[h]) 
			
			# self.tpv[h] = self.tpv_rel[h] * self.thickness[h] * 10  # [mm]
			self.tpv[h] = self.sat_adj[h] * self.thickness[h] * 10	# [mm]
			# self.fc[h] = self.fc_rel[h] * self.thickness[h] * 10	# [mm]
			self.fc[h] = self.fc_approx2[h] * self.thickness[h] * 10  # [mm]
			self.pwp[h] = self.pwp_rel[h] * self.thickness[h] * 10	# [mm]
			self.report(self.pwp[h], "pwp{}_".format(h+1))
			self.report(self.fc[h], "fc{}_".format(h+1))
			self.report(self.tpv[h], "tpv{}_".format(h+1))

			if self.dynamic_section == 0:
				self.theta[h] = self.theta_rel[h] * self.tpv[h]	  # [mm]

				self.n_soil_av[h] = self.nmin[h] * self.bd[h] * self.thickness[h] / 10.	# [Mg/ha]
				self.p_soil_av[h] = self.pbray[h] * self.bd[h] * self.thickness[h] / 10000.	# Conversion [mg/kg] to [Mg/ha]
				self.k_soil_av[h] = self.kav[h] * self.bd[h] * self.thickness[h] / 10.	# [Mg/ha]
				# self.report(self.k_soil_av[h], "kav0{}_".format(h+1))

		# ----------------------------------------------------
		# LeachA water and solute initialisation -------------
		# ----------------------------------------------------
			if self.dynamic_section == 0:
				self.theta[h] = max(0.9 * self.pwp[h], self.theta_rel[h] * self.tpv[h])	  # [mm]
				self.immob_vol[h] = max((self.fc[h] + self.pwp[h])/2.3, self.pwp[h])   # [mm] current approximation for water content at division demarcation immobile-mobile water -1000 kPa
				self.theta_immob[h] = max(0.9 * self.pwp[h], ifthenelse(self.theta[h] <= self.immob_vol[h], self.theta[h], self.immob_vol[h]))	# [mm] initial immobile water content
				self.theta_mobile[h] = max(0, min(ifthenelse(self.theta[h] >= self.immob_vol[h], self.theta[h] - self.immob_vol[h], 0), self.tpv[h] - self.immob_vol[h]))   # [mm] intial mobile water content
				#self.report(self.theta[h], "thet0{}_".format(h+1))
				#self.report(self.immob_vol[h], "thImVo{}_".format(h+1))
				#self.report(self.theta_immob[h], "theIm0{}_".format(h+1))
				#self.report(self.theta_mobile[h], "theMo0{}_".format(h+1))
				#self.report(self.theta_rel[h], "theRe0{}_".format(h+1))

				self.n_soil_solute_av[h] = self.nmin[h] * self.bd[h] * self.thickness[h] / 10.	# [Mg/ha]
				self.n_soil_solute_tot[h] = self.n_soil_solute_av[h] + self.n_soil_solute_sorb[h] + self.n_soil_solute_prec[h] # [Mg N/ha] total mineral N amount (includes solution free, sorbed and precipiated chemical)
				self.n_soil_solute_av_pr = self.n_soil_solute_av_pr + self.n_soil_solute_av[h] # [Mg N/ha] available mineral N in solution amount profile
				self.n_soil_solute_sorb_pr = scalar(0) # [Mg N/ha] sorbed mineral N amount profile
				self.n_soil_solute_tot_pr = self.n_soil_solute_tot_pr + self.n_soil_solute_tot[h] # [Mg N/ha] total mineral N amount profile
				#self.report(self.n_soil_solute_av[h], "nsav0{}_".format(h+1))
				self.k_soil_solute_av[h] = self.kav[h] * self.bd[h] * self.thickness[h] / 10.	# [Mg/ha]
				self.k_soil_solute_tot[h] = self.k_soil_solute_av[h] + self.k_soil_solute_sorb[h] + self.k_soil_solute_prec[h] # [Mg N/ha] total mineral K amount (includes solution free, sorbed and precipiated chemical)
				#self.report(self.k_soil_solute_av[h], "ksav0{}_".format(h+1))
				self.p_soil_solute_av[h] = self.pbray[h] * self.bd[h] * self.thickness[h] / 10000.	# [Mg/ha] Conversion [mg/kg] to [Mg/ha]
				self.p_soil_solute_tot[h] = self.p_soil_solute_av[h] + self.p_soil_solute_sorb[h] + self.p_soil_solute_prec[h] # [Mg N/ha] total mineral P amount (includes solution free, sorbed and precipiated chemical)
				#self.report(self.p_soil_solute_av[h], "psav0{}_".format(h+1))
		# ----------------------------------------------------
		# LeachA End: water and solute initialisation --------
		# ----------------------------------------------------

	def water_balance_minute(self, h):
		print("Running minute water balance")
		self.surf_stor = min(self.rain_eff, self.pond_vol)	# [mm]
		self.infiltrability_pr = 0	# _pr stands for profile, i.e. sum over all horizons
		self.infiltration_pr = 0
		self.infiltration_mins_cm = 0
		self.deep_inf_mins_cm = 0
		self.horton_mins_cm = 0
		self.runoff_ldd_mm_mins_cm = 0
		self.runon_ldd_mm_mins_cm = 0

		for h in range(self.n_hor):
			# Unsaturated hydraulic conductivity from Saxton & Rawls 2006
# Very low values as long as the soil is dry; soil is not wetted quickly
			self.k_theta[h] = ifthenelse(pcror(self.tpv[h] == 0, self.lambd[h] == 0), 0,
			max(ifthenelse(self.top_soil[h], self.surf_stor, 0),\
			min(self.ksat[h], self.ksat[h] * ((self.theta[h] / self.tpv[h]) ** (3 + 2. / self.lambd[h])))))	 # [mm/rain interval]
#			self.report(self.k_theta[h], "kthH{}_".format(h+1))

			# Scaled saturation deficit as in KINEROS2 (satdef limited to > 10 (better 0.01?), otherwise inf_denom takes huge values --> numerical overflow):
			self.sat_def[h] = ifthenelse(self.tpv[h] == 0, 0,
			max(10, self.net_capill[h] * (self.tpv[h] - self.theta[h]) / self.tpv[h]))	# [mm]
			#Original: max(0.00001, self.net_capill[h] * (self.tpv[h] - self.theta[h]) / self.tpv[h]))	# [mm]
#			self.report(self.sat_def[h], "sat{}".format(h+1))

			self.inf_cum_prev[h] = self.theta[h]

			# Original equation after KINEROS2: self.infiltrability[h] = ifthenelse(pcror(self.sat_def[h] == 0, exp(self.alpha_infilt * self.inf_cum_prev / self.sat_def[h]) == 1), scalar(0), ...
			# However, second term in pcror not detected correctly, and self.infCumPrev == 0 is the only case the exponent becomes 1 and the denominator becomes 0
			# Cases: sat_def[h] == 0 --> no infiltrability; inf_cum_prev == 0 -->	min(K_thetaTop, k_thetaSub) (needed to avoid div 0)...

			self.inf_denom_exp = max(0, min(50, self.alpha_infilt * self.inf_cum_prev[h] / self.sat_def[h]))
			self.inf_denom[h] = max(0.01, min(25, ifthenelse(self.sat_def[h] == 0, 0, exp(self.inf_denom_exp) - 1)))
			self.inf_fac[h] = max(0, ifthenelse(self.inf_denom[h] == 0, 0, 1 + self.alpha_infilt / self.inf_denom[h]))
			# Ksat acc to https://www.nrcs.usda.gov/wps/portal/nrcs/detail/soils/survey/office/ssr10/tr/?cid=nrcs144p2_074846: For sands 42.34-141.14µm/s = 3629 - 12194 mm/d

			self.infiltrability[h] = ifthenelse(self.top_soil[h], self.inf_fac[h], 0) # [mm]
			# self.report(self.infiltrability[h], "iy{}".format(h+1))
			self.infiltration[h] = max(0, min(self.rain_eff, self.tpv[h] - self.theta[h], self.infiltrability[h]))	# [mm]
			if h == 0:
				pass
				# self.report(self.infiltration[h], "_i")
			self.infiltration_pr = self.infiltration_pr + self.infiltration[h]
			# Only the topsoil is subject to infiltration, equivalent to sum over profile
		self.infiltration_mins_cm = self.infiltration_mins_cm + self.infiltration_pr
		self.infiltration_ws = maptotal(self.infiltration_pr) / 1000 * self.pixelsize  # [cbm]

		# ------------------------------------------------------------------------------------------------------------------------------
		# ------ Deep infiltration	--------------------------------------------------------------------------------------------------
		# ------------------------------------------------------------------------------------------------------------------------------
		# Potentially infiltrating water that would surpass available pore space in the topsoil (concept from Wanulcas)
		# Limited by available space in horizons below topsoil, max conductivity in second horizon during rain event
		self.deep_inf_pr = 0
		for h in range(self.n_hor):
			self.deep_inf[h] = ifthenelse(self.top_soil[h], 0,\
			ifthenelse(pcror(self.sat_def[h] == 0, self.inf_cum_prev[h] == 0), 0,	# [mm]
			max(0, min((self.tpv_pr - self.tpv[h]) - (self.theta_pr - self.theta[h]),
			self.ksat[h],\
			self.theta[h] - self.tpv[h] + self.ksat[h] * self.inf_fac[h],	# theta and pot infiltration that would exceed av pore space
			self.rain_eff - self.infiltration_pr))))	# available rain water after deducting infiltration
			# self.report(self.deep_inf[h], "_dee{}".format(h+1))
			self.deep_inf_pr = self.deep_inf_pr + self.deep_inf[h]
		self.deep_inf_mins_cm = self.deep_inf_mins_cm + self.deep_inf_pr

		# ------------------------------------------------------------------------------------------------------------------------------
		# ------ Hortonian surface flow	 -----------------------------------------------------------------------------------------------
		# ------------------------------------------------------------------------------------------------------------------------------
		self.horton = max(0, self.rain_eff - self.surf_stor - self.infiltration_pr - self.deep_inf_pr)	 # [mm]
		# self.report(self.horton, "_ho")
		self.horton_mins_cm = self.horton_mins_cm + self.horton

		# ------------------------------------------------------------------------------------------------------------------------------
		# ------ Preliminary Water Contents	 (all inflows) -----------------------------------------------------------------------------
		# ------------------------------------------------------------------------------------------------------------------------------
		self.theta_pr = 0
		self.theta_prev_pr = 0
		for h in range(self.n_hor):
			# theta is frequently updated in the dynamic section - pick the right report
			# 0.9 * PWP is a rough estimate for an absolute minimum moisture
			# Deep infiltration is distributed according to horizon thickness after subtraction of topsoil thickness
			self.theta_prev[h] = self.theta[h] # This is used only for checking the wb
			if h == 0:
				self.theta[h] = max(0.9 * self.pwp[h], min(self.tpv[h], self.theta[h] + self.infiltration[h] + self.lateral[h]))

			else:
				self.theta[h] = max(0.9 * self.pwp[h], min(self.tpv[h], self.theta[h] + self.infiltration[h] + self.perco[h-1] + self.lateral[h]
				+ self.deep_inf_pr * (self.thickness[h] / (self.lower_bound_pr - self.lower_bound[0]))))
			# Update, accounting for erosion / deposition (assuming same water contents in deposited material)
			self.theta[h] = min(self.tpv[h], self.theta[h] * ifthenelse(self.top_soil[h], self.thickness_after_erosion[h] / self.thickness[h], scalar(1.)))
			# self.report(self.theta[h], "th3t{}_".format(h+1))
			# Add up over profile for WB
			self.theta_pr = self.theta_pr + self.theta[h]
			self.theta_prev_pr = self.theta_prev_pr + self.theta_prev[h]
			# ------------------------------------------------------------------------------------------------------------------------------
			# ------ Percolation -----------------------------------------------------------------------------------------------------------
			# ------------------------------------------------------------------------------------------------------------------------------
			# Potential total outflow, i.e. percolation into lower horizons plus lateral outflow
			self.percolat_pot[h] = min(max(0, self.theta[h] - self.fc[h]), self.ksat[h])
			# Weighting of disposable water proportional to slope
			self.perco_out_pot[h] = self.percolat_pot[h] * (1 - self.slope_degr / 90.)
			# self.report(self.perco_out_pot[h], "prcpH{}_".format(h+1))
			self.lat_out_pot[h] = self.percolat_pot[h] - self.perco_out_pot[h]
			# self.report(self.lat_out_pot[h], "latpH{}_".format(h+1))
			# Potential uptake per horizon
			self.uptake_pot[h] = min(self.k_theta[h], max(0, self.tpv[h]- self.theta[h]))
		for h in range(self.n_hor):
			if h < self.n_hor - 1:
				# Outflowing percolation water weighted by slope
				self.perco[h] = min((1 - self.slope_degr / 90.) * self.percolat_pot[h], self.uptake_pot[h+1])
			else:
				self.perco[h] = min((1 - self.slope_degr / 90.) * self.percolat_pot[h], self.ksat_parent)
			
			# Outflowing lateral water weighted by slope
			self.lateral[h] = min(self.slope_degr / 90. * self.percolat_pot[h], downstream(self.LDD, self.uptake_pot[h]))
			# self.report(self.lateral[h], "lat1H{}_".format(h+1))

		for h in range(self.n_hor):
			self.theta[h] = max(self.pwp[h], min(self.tpv[h], self.theta[h] - self.perco[h] - self.lateral[h]))
			# self.report(self.theta[h], "th4t{}_".format(h+1))
			# Update: Distribute left-over water without slope restriction
			if h < self.n_hor - 1:
				self.perco[h] = self.perco[h] + min(max(0, self.theta[h]- self.fc[h]), max(0, self.tpv[h+1] - self.theta[h+1]), self.k_theta[h+1], self.ksat[h])
			else:
				self.perco[h] = self.perco[h] + min(max(0, self.theta[h]- self.fc[h]), self.ksat_parent)
			# if h > 0:
				# self.report(self.perco[h], "percH{}_".format(h+1))
			
			self.lateral[h] = max(0,self.lateral[h] + min(max(0, self.theta[h] - self.fc[h]), self.ksat[h],\
			downstream(self.LDD, self.k_theta[h]), downstream(self.LDD, self.tpv[h]- self.theta[h])))
			# self.report(self.lateral[h], "lat{}_".format(h+1))
			# Update water balance
			self.theta[h] = max(self.pwp[h], min(self.tpv[h], self.theta[h] - self.perco[h] - self.lateral[h]))
			# self.report(self.theta[h], "th5t{}_".format(h+1))

		# Every time step, initialise groundwater level at bottom of profile
		self.gw_level_pr = self.lower_bound_pr
		# Iterate from bottom to top horizon (self.n_hor is the number of horizons, but we start counting from 0)
		# overflow[h] is theta > tpv, not theta > fc
		for h in range(self.n_hor - 1, -1, -1):
			self.overflow[h] = max(0, self.theta[h] - self.tpv[h])
			if h < self.n_hor - 1:
				self.theta[h] = max(self.pwp[h], min(self.tpv[h], self.theta[h] - self.overflow[h] + self.overflow[h+1]))
			else:
				self.theta[h] = max(self.pwp[h], min(self.tpv[h], self.theta[h] - self.overflow[h]))
			# self.report(self.theta[h], "th6t{}_".format(h+1))
			
			# overflow[h] of the profile is only what flows out of the top horizon
			self.overflow_pr = self.overflow[h]
			# self.report(self.overflow_pr, "over")
			# Calculate groundwater level: If gw reaches lower horizon bound and theta > fc, then fill up remaining pore space until tpv
			self.gw_level_pr = max(0, ifthenelse(self.gw_level_pr == self.lower_bound[h],\
			# self.gw_level_pr - self.thickness[h] * max(0, min(1, (self.theta[h] - self.fc[h]) / (self.tpv[h] - self.fc[h]))), self.lower_bound_pr))
			self.gw_level_pr - self.thickness[h] * max(0, min(1, (self.theta[h] - self.fc[h]) / (self.tpv[h] - self.fc[h]))), self.gw_level_pr))
			# self.gw_level_pr - self.theta[h] / self.tpv[h] * self.thickness[h], self.gw_level_pr))	# [cm] positive sign

			# Calculate current matric potential Psi per horizon for capillary rise
			# Coefficient for moisture - tension relationship (after Saxton & Rawls 2006)

			self.coeff_moist_tens[h] = ifthenelse(pcror(self.thickness[h] == 0, self.fc[h] == 0), 0,
			exp(ln(33.) + (1. / self.lambd[h]) * ln(0.1 * self.fc[h] / self.thickness[h])))
			# self.report(self.coeff_moist_tens[h], "cmt{}_".format(h+1))

			# psi[h] can assume extreme values and must be limited. # Empirically, matric potential is set above -150000 mm head, corresponding to 1500 kPa (PWP).
			# Psi is positive; if this is changed, it will have implications on capill[h] rise and soil ranking!
			# First rangePsi(1500-33), last line Psi (33-PsiE)
			# 1000 kPa	= 101.9 m head
			self.psi[h] = ifthenelse(pcror(self.fc[h] == 0, self.thickness[h] <= 0), 0,\
			max(0, min(150000, 101.971621 * ifthenelse(self.theta[h] < self.fc[h],\
			self.coeff_moist_tens[h] * (0.1 * self.theta[h] / self.thickness[h]) ** (-1. / self.lambd[h]),\
			33 - (0.1 * (self.theta[h] - self.fc[h]) / self.thickness[h]) * (33 - self.psiE[h]) / (0.1 * (self.tpv[h] - self.fc[h]) / self.thickness[h])))))  # [mm] positive sign
			# self.report(self.psi[h], "psi{}_".format(h+1))
			
			self.capill[h] = ifthenelse(pcror(self.top_soil[h], self.gw_level_pr == 0), 0,\
			ifthenelse(pcror(self.theta[h] == self.tpv[h], self.thickness[h] == 0), 0,\
			max(0, min(self.theta[h] - self.pwp[h], self.tpv[h-1] - self.theta[h-1],	# source and sink
			self.k_theta[h] * (0.1 * self.psi[h] / self.gw_level_pr - 1.),	# matric potential sink over GW depth
			self.k_theta[h-1]))))	# [mm]	# Considering full daily k_theta, because capill is independent of rain duration
			# self.report(self.capill[h], "capH{}_".format(h+1))
			self.capill_cm[h] = self.capill_cm[h] + self.capill[h]

		# ------------------------------------------------------------------------------------------------------------------------------
		# ------ Saturation overflow[h] and Surface Runoff	 -------------------------------------------------------------------------------
		# ------------------------------------------------------------------------------------------------------------------------------
		# Water that infiltrated + percolated in time but cannot be stored, because the soil is saturated
		# self.overflow[h] = max(0, (self.theta[h] + self.theta[h]) - (self.tpv[h] + self.tpv[h])
		# + self.percolat_pot[h] - self.perco[h] - self.lateral[h] + self.percolat_pot[h] - self.perco[h] - self.lateral[h])	 # [mm]
		
		self.runoff_pr = max(0, self.horton + self.overflow_pr)
		self.runoff_ldd_mm = accuthresholdflux(self.LDD, self.runoff_pr, self.surf_stor)	# [mm]
		# self.report(self.runoff_ldd_mm, "_ro")
		self.runoff_ldd_mm_mins_cm = self.runoff_ldd_mm_mins_cm + self.runoff_ldd_mm
		# self.runoff_ldd_m3 = self.runoff_ldd_mm * 0.001 * self.pixelsize / 86400.	 # [m^3/s/pixel]
		
		self.runon_ldd_mm = ifthenelse(self.ldd_endpoints == 1, 0, accuthresholdstate(self.LDD, self.runoff_pr, self.surf_stor))	# [mm]
		# self.report(self.runon_ldd_mm, "ron")
		self.runon_ldd_mm_mins_cm = self.runon_ldd_mm_mins_cm + self.runon_ldd_mm

		# Water balance checks:
		for h in range(self.n_hor):
			if h == 0:
				# self.theta[h] = max(0.9 * self.pwp[h], self.theta[h] + self.capill[h+1] - self.plant_up_wat_t[h] - self.evap)
				self.theta[h] = max(0.9 * self.pwp[h], self.theta[h] + self.capill[h+1] - self.plant_up_wat_t[h] - self.soil_evap[h])
				# Can horizon-wise all stocks and flows become > 0?
				self.wb_check[h] = self.theta_prev[h] - self.theta[h] + self.infiltration[h] + upstream(self.LDD, self.lateral[h])\
				- self.perco[h] - self.lateral[h] - self.evap + self.capill[h+1] - self.plant_up_wat_t[h]
				# self.report(self.wb_check[h], "wbcH{}_".format(h+1))
				# self.report(self.theta[h], "thet{}_".format(h+1))
			elif h < self.n_hor -1:
				#self.theta[h] = max(0.9 * self.pwp[h], self.theta[h] + self.capill[h+1] - self.capill[h] - self.plant_up_wat_t[h])
				self.theta[h] = max(0.9 * self.pwp[h], self.theta[h] + self.capill[h+1] - self.capill[h] - self.plant_up_wat_t[h] - self.soil_evap[h])
				# Can horizon-wise all stocks and flows become > 0?
				self.wb_check[h] = self.theta_prev[h] - self.theta[h] + self.deep_inf[h] + self.perco[h-1] + upstream(self.LDD, self.lateral[h])\
				- self.perco[h] - self.lateral[h] + self.capill[h+1] - self.capill[h] - self.plant_up_wat_t[h]
				# self.report(self.wb_check[h], "wbcH{}_".format(h+1))
				# self.report(self.theta[h], "thet{}_".format(h+1))
			else:
				#self.theta[h] = max(0.9 * self.pwp[h], self.theta[h] - self.capill[h] - self.plant_up_wat_t[h])
				self.theta[h] = max(0.9 * self.pwp[h], self.theta[h] - self.capill[h] - self.plant_up_wat_t[h] - self.soil_evap[h])
				self.wb_check[h] = self.theta_prev[h] - self.theta[h] + self.deep_inf[h] + self.perco[h-1] + upstream(self.LDD, self.lateral[h])\
				- self.perco[h] - self.lateral[h] - self.capill[h] - self.plant_up_wat_t[h]
				# self.report(self.wb_check[h], "wbcH{}_".format(h+1))

		wb_check_pr = self.rain_spat - self.interception - self.infiltration_pr - self.deep_inf_pr - self.surf_stor - self.horton# - self.runoff_pr #- self.perco_bottom#+ (self.theta_prev_pr - self.theta_pr)
		# self.report(wb_check_pr, "wbc_p")

		# ------------------------------------------------------------------------------------------------------------------------------
		# ------ Leaching --------------------------------------------------------------------------------------------------------------
		# ------------------------------------------------------------------------------------------------------------------------------
		for h in range(self.n_hor):
			# by G Cadisch (adaptation of leachA model)
			self.leach_n_solute_con[h] = ifthenelse(self.ads_coeff_N[h] * self.thickness[h] * self.bd[h] * 10 == self.theta[h], 0,
			(self.n_soil_av[h] / (self.ads_coeff_N[h] * self.thickness[h] * self.bd[h] * 10 + self.theta[h])))	# [Mg/ha]/[mm] Solute N conc. in leachate
			
			self.leach_vert_out_n[h] = (self.deep_inf[h] + self.perco[h]) * self.leach_n_solute_con[h]	 # [Mg/ha]
			self.leach_vert_out_n_cm[h] = self.leach_vert_out_n_cm[h] + self.leach_vert_out_n[h]

			self.leach_vert_in_n[h] = ifthenelse(self.top_soil[h], 0, self.leach_vert_out_n[h - 1])	 # [Mg/ha]
			self.leach_lat_out_n[h] = ifthenelse(self.thickness[h] == 0, 0, self.lateral[h] * self.leach_n_solute_con[h])  # [Mg/ha]

			self.leach_lat_out_pot_n[h] = max(0, cover(self.leach_lat_out_n[h], areaaverage(self.leach_lat_out_n[h], self.bool_map)))	 # [mm]
			# self.leach_lat_out_n[h] = accuthresholdflux(self.LDD, self.leach_lat_out_pot_n[h], self.lat_out_cov[h])  # [mm]
			self.leach_lat_out_n[h] = accuthresholdflux(self.LDD, self.leach_lat_out_pot_n[h], self.lateral[h])	 # [mm]
			self.leach_lat_out_n_cm[h] = self.leach_lat_out_n_cm[h] + self.leach_lat_out_n[h]
			
			# self.leach_lat_in_n[h] = accuthresholdstate(self.LDD, self.leach_lat_out_pot_n[h], self.lat_in_cov[h])  # [mm]
			self.leach_lat_in_n[h] = accuthresholdstate(self.LDD, self.leach_lat_out_pot_n[h], self.lateral[h])	 # [mm]
			self.leach_lat_in_n_cm[h] = self.leach_lat_in_n_cm[h] + self.leach_lat_in_n[h]
			
			self.leach_vert_out_p[h] = ifthenelse(pcror(self.thickness[h] == 0, self.p_soil_av[h] <= self.p_min[h]), 0,
			0.00001 * self.perco[h] * self.leachate_conc_p)	# [Mg/ha] 0.00001 converts mg/L * L/m^2, i.e. mg/m^2, into Mg/ha
			self.leach_vert_out_p_cm[h] = self.leach_vert_out_p_cm[h] + self.leach_vert_out_p[h]
			
			self.leach_lat_in_p[h] = ifthenelse(self.thickness[h] == 0, 0, 0.00001 * self.lateral[h] * self.leachate_conc_p)	# [Mg/ha] 0.00001 converts mg/L * L/m^2, i.e. mg/m^2, into Mg/ha
			self.leach_lat_out_p[h] = ifthenelse(pcror(self.thickness[h] == 0, self.p_soil_av[h] <= self.p_min[h]), 0,
			0.00001 * self.lateral[h] * self.leachate_conc_p)	 # [Mg/ha] 0.00001 converts mg/L * L/m^2, i.e. mg/m^2, into Mg/ha

	def water_balance_LeachA_hourly(self, h):
		print("Running calculated LeachA hourly water balance")
		# ----------------------------- LeachA module ----------------------------------------------------------------------------------------------------------------
		#---- Implemented/Developed by GCadisch 2015 resp. 2022 based on concept of ---------------------------------------------------------------------------------------
		#---  Hutson and Wagenet, A pragmatic field-scale approach for modeling pesticides, Journal of Environmental Quality, 22 (1993) 494-499) e.g. immobile/mobile water
		# -----------------------------------------------------------------------------------------------------------------------------------------------------------------

		self.surf_stor = min(self.rain_eff, self.pond_vol)	# [mm]
		self.infiltrability_pr = 0	# _pr stands for profile, i.e. sum over all horizons
		self.infiltration_pr = 0
		self.infiltration_mins_cm = 0 # for CM module
		self.deep_inf_mins_cm = 0 # for CM module

		for h in range(self.n_hor):
			# KINEROS2: Saturation deficit scaled (relative available pore space) at the beginning of rain (Parlange etal 1982), adjusted for change in moisture during infiltration during houurly infiltration
			self.sat_def[h] = ifthenelse(self.tpv[h] == 0, 0,
			max(0.00001, self.net_capill[h] * (self.tpv[h] - min(self.theta[h] + self.rain_intensity / 2, self.tpv[h] - 0.00001)) / (self.thickness[h] * 10))) 	# [mm]
			#self.report(self.sat_def[h], "sat{}".format(h+1))
			#self.report(self.rain_intensity, "RainI1")
	
			self.inf_cum_prev[h] = min(self.theta[h] + self.rain_intensity / 2.0, self.tpv[h])  # [mm] Infiltration cummulative previously e.g. water content at beginning of rain, adjusted for moisture change during infiltration with long (hourly) times
			self.inf_denom_exp = max(0, min(50, self.alpha_infilt * self.inf_cum_prev[h] / self.sat_def[h]))
			self.inf_denom[h] = max(0.01, min(25, ifthenelse(self.sat_def[h] == 0, 0, exp(self.inf_denom_exp) - 1)))
			# Ksat acc to https://www.nrcs.usda.gov/wps/portal/nrcs/detail/soils/survey/office/ssr10/tr/?cid=nrcs144p2_074846: For sands 42.34-141.14µm/s = 3629 - 12194 mm/d

			self.inf_fac[h] = max(0, ifthenelse(self.inf_denom[h] == 0, 0, self.ksat[h] / 24 * self.inf_timestep * (1 + self.alpha_infilt / self.inf_denom[h])))  # [mm/h]
			self.infiltrability[h] = ifthenelse(self.top_soil[h], self.inf_fac[h], 0) # [mm/hr] infiltration potential per hour
			#self.report(self.infiltrability[h], "iy{}".format(h+1))
			self.infiltration[h] = max(0, min(self.rain_intensity, self.tpv[h] - self.theta[h], self.infiltrability[h]))	# [mm] actual water infiltrating into topsoil 
			if h == 0:
				pass
				#self.report(self.infiltration[h], "_i")
			self.infiltration_pr = self.infiltration_pr + self.infiltration[h]
			# Only the topsoil is subject to infiltration, equivalent to sum over profile

			self.theta_immob_ini[h] = self.theta_immob[h]                   # [mm] initial immobile water content before new input from rain
			self.theta_immob[h] = ifthenelse(self.top_soil[h], self.theta_immob[h] + min(max(0, self.immob_vol[h] - self.theta_immob[h]), self.infiltration[h]), self.theta_immob[h])  # [mm] actual immobile water content after infiltration
			self.percolation_mob[h] = ifthenelse(self.top_soil[h], self.infiltration[h] - min(self.immob_vol[h] - self.theta_immob_ini[h], self.infiltration[h]), 0) # [mm] percolating water allocated to mobile water phase
			self.theta_mobile_prel[h] = ifthenelse(self.top_soil[h], max(0, self.theta_mobile[h] + self.percolation_mob[h]), self.theta_mobile[h])  # [mm] temporal potential mobile water eg might be greater than storage capacity 
			#self.report(self.theta[h], "thet1{}_".format(h+1))
			#self.report(self.theta_mobile[h], "theMo1{}_".format(h+1))
			#self.report(self.theta_immob[h], "theIm1{}_".format(h+1))
			#self.report(self.theta_mobile_prel[h], "theMP1{}_".format(h+1))
			#self.report(self.percolation_mob[h], "prcMo1{}_".format(h+1))
			#self.report(self.percolation[h], "prc1{}_".format(h+1))

			# Potential total water outflow, i.e. percolation into lower horizons plus lateral outflow
			self.percolation_pot[h] = min(max(0, self.theta_mobile_prel[h] - (self.fc[h] - self.immob_vol[h])), self.ksat[h] / 24 * self.inf_timestep)    # [mm]
			# Weighting of disposable water proportional to slope
			self.percolation_out_pot[h] = self.percolation_pot[h] * (1 - self.slope_degr / 90.)     # [mm]
			self.lateral_out_pot[h] = self.percolation_pot[h] - self.percolation_out_pot[h]    # [mm]
			# Potential water uptake per horizon
			self.uptake_pot[h] = min(self.inf_fac[h], max(0, self.tpv[h]- self.theta[h]))    # [mm]
			#self.report(self.percolation_pot[h], "prcp{}_".format(h+1))
			#self.report(self.ksat[h], "ksatH{}_".format(h+1))
			#self.report(self.percolation_out_pot[h], "prcpH{}_".format(h+1))
			#self.report(self.lateral_out_pot[h], "latpH{}_".format(h+1))
			#self.report(self.uptake_pot[h], "uptp{}_".format(h+1))

			# --------- Lateral flow calculations -------------------
			# Lateral flow limited by relative corresponding area to drain e.g. Pixelarea (vertical infiltration) vs Lateralarea (Pixel lenght x height of soil layer
			# lateral only if Wat>FC and soil slope >0 
			# Lateral flow restricted by Ksat of layer from which water is flowing out and from downstream (receiving) pixel
			self.ksat_down[h] = downstream(self.LDD, self.ksat[h])				# [mm/d] Downstream pixel Ksat 
			self.thickness_down[h] = downstream(self.LDD, self.thickness[h])	# [cm] Downstream pixel Depth 
			self.wat_lat_transp_capacity[h] = min(self.ksat[h] / 24 * self.inf_timestep * self.thickness[h] / 100 / celllength(),\
			self.ksat_down[h] / 24 * self.inf_timestep * self.thickness_down[h] / 100 / celllength())    # [mm/time step] lateral flow transport capacity downstream

			self.lateral_out[h] = accucapacityflux(self.LDD, self.lateral_out_pot[h], self.wat_lat_transp_capacity[h])  # [mm] actual porportion of total percolation as potential lateral outflow
			self.lateral_rem[h] = accucapacitystate(self.LDD, self.lateral_out_pot[h], self.wat_lat_transp_capacity[h]) # [mm] balance of lateral flows after one hour time step 
			self.lateral_change[h] = self.lateral_out_pot[h] - self.lateral_rem[h]                               # [mm] minus (-) values = overall loss = effective reduction of percolation
			self.lateral_in[h] =  self.lateral_rem[h] - self.lateral_out_pot[h] + self.lateral_out[h]            # [mm] actual lateral inflow during one hour time step 

		#self.infiltration_mins_cm = self.infiltration_mins_cm + self.infiltration_pr
		#self.infiltration_ws = maptotal(self.infiltration_pr) / 1000 * self.pixelsize  # [cbm]

		for h in range(self.n_hor):
			if h < self.n_hor - 1:
				self.percolation[h] = min(self.percolation_pot[h] - min(self.lateral_change[h], self.lateral_out_pot[h]), self.uptake_pot[h+1])   # [mm/time step] remaining water percolating vertical down to next layer
			else:
				self.percolation[h] = min(self.percolation_pot[h] - min(self.lateral_change[h], self.lateral_out_pot[h]), self.ksat_parent / 24 * self.inf_timestep)   # [mm/time step] remaining water percolating vertical down to next layer

			self.theta_mobile_prel[h] = ifthenelse(self.top_soil[h], 
			self.theta_mobile_prel[h] - self.percolation[h] - self.lateral_out[h] + self.lateral_in[h], # [mm] might induce overflow if large lateral inflow resulting in water content above TPV
			max(0, self.theta_mobile_prel[h] - max(0, self.immob_vol[h] - self.theta_immob[h]) - self.percolation[h] + self.percolation[h-1] - self.lateral_out[h] + self.lateral_in[h])) # [mm] might induce overflow if large lateral inflow resulting in water content above TPV
			# Rev. 99: Corrected water immob calculation with percolation
			#self.theta_immob[h] = self.theta_immob[h] + min(max(0, self.immob_vol[h] - self.theta_immob[h]), self.percolation[h-1])  # [mm] actual immobile water content after effective rain input 
			self.theta_immob[h] = self.theta_immob[h] + ifthenelse(self.top_soil[h], min(max(0, self.immob_vol[h] - self.theta_immob[h]), 0),
			+ min(max(0, self.immob_vol[h] - self.theta_immob[h]), self.percolation[h-1]))  # [mm] actual immobile water content after effective rain input 

			self.theta_mobile_ini[h] = self.theta_mobile[h]                                        # [mm] initial immobile water content before new input from rain
			self.theta_mobile[h] = min(self.theta_mobile_prel[h], self.tpv[h] - self.immob_vol[h]) # [mm] actual mobile water after rain/percolation, currently max FC as excess percolates to next layer 
			self.theta[h] = self.theta_immob[h] + self.theta_mobile[h]                             # [mm] total actual water content of layer 1 at end of day after rain/percolation
			#self.report(self.theta_mobile[h], "theMo3{}_".format(h+1))
			#self.report(self.theta_immob[h], "theIm3{}_".format(h+1))
			#self.report(self.theta[h], "thet3{}_".format(h+1))
			#self.report(self.lateral_out[h], "latOu2{}_".format(h+1))
			#self.report(self.lateral_in[h], "latIn2{}_".format(h+1))
			#self.report(self.percolation[h], "prc2{}_".format(h+1))
			#self.report(self.theta_mobile_prel[h], "theMP2{}_".format(h+1))

		# Every time step, initialise groundwater level at bottom of profile
		self.gw_level_pr = self.lower_bound_pr
		# Iterate from bottom to top horizon (self.n_hor is the number of horizons, but we start counting from 0)
		for h in range(self.n_hor - 1, -1, -1):
			self.overflow[h] = max(0, self.theta_mobile_prel[h] - self.theta_mobile[h])
			if h < self.n_hor - 1:
				self.theta_mobile_prel[h] = max(self.theta_mobile_prel[h], self.theta_mobile_prel[h] + self.overflow[h+1])
			else:
				self.theta_mobile_prel[h] = self.theta_mobile_prel[h]
			#self.report(self.theta[h], "thet4{}_".format(h+1))
			#self.report(self.theta_mobile_prel[h], "theMP4{}_".format(h+1))

			self.theta_mobile[h] = min(self.theta_mobile_prel[h], self.tpv[h] - self.immob_vol[h])              # [mm] actual mobile water after rain/percolation, currently max FC as excess percolates to next layer 
			self.theta[h] = self.theta_immob[h] + self.theta_mobile[h]                                          # [mm] total actual water content of layer 1 at end of day after rain/percolation
			#self.report(self.theta_mobile[h], "theMo4{}_".format(h+1))
			#self.report(self.theta[h], "thet4{}_".format(h+1))

			# overflow[h] of the profile is only what flows out of the top horizon
			self.overflow_pr = self.overflow[h]
			# Calculate groundwater level: If gw reaches lower horizon bound and theta > fc, then fill up remaining pore space until tpv
			self.gw_level_pr = max(0, ifthenelse(self.gw_level_pr == self.lower_bound[h],\
			self.gw_level_pr - self.thickness[h] * max(0, min(1, (self.theta[h] - self.fc[h]) / (self.tpv[h] - self.fc[h]))), self.gw_level_pr)) # [cm] positive sign
			#self.report(self.gw_level_pr, "gwlepr")
			#self.report(self.overflow_pr, "over")

	def water_balance_LeachA_daily_leaching(self, h):
		print("Running calculated hourly water balance")
		# -------------- LeachA module ----------------------------------------------------------------------------------------------------------------
		self.surf_stor = min(self.rain_eff, self.pond_vol)	# [mm]
		self.horton_mins_cm = 0
		self.runoff_ldd_mm_mins_cm = 0
		self.runon_ldd_mm_mins_cm = 0

		#-------------------------------------------------------------------------------------------------------------------------------------------------
		# LeachA: adjusting soil water contents for capillary rise to equilibrate water tension between neigbouring layers
		#-------------------------------------------------------------------------------------------------------------------------------------------------
		for h in range(self.n_hor):
			# Calculate current matric potential Psi per horizon for capillary rise
			# Coefficient for moisture - tension relationship (after Saxton & Rawls 2006)

			self.coeff_moist_tens[h] = ifthenelse(pcror(self.thickness[h] == 0, self.fc[h] == 0), 0,
			exp(ln(33.) + (1. / self.lambd[h]) * ln(0.1 * self.fc[h] / self.thickness[h])))
			# self.report(self.coeff_moist_tens[h], "cmt{}_".format(h+1))

#******CM version**
#			# psi[h] can assume extreme values and must be limited. # Empirically, matric potential is set above -150000 mm head, corresponding to 1500 kPa (PWP).
#			# Psi is positive; if this is changed, it will have implications on capill[h] rise and soil ranking!
#			# First rangePsi(1500-33), last line Psi (33-PsiE)
#			# 1000 kPa	= 101.9 m head
			self.psi[h] = ifthenelse(pcror(self.fc[h] == 0, self.thickness[h] <= 0), 0,\
			max(0, min(150000, 101.971621 * ifthenelse(self.theta[h] < self.fc[h],\
			self.coeff_moist_tens[h] * (0.1 * self.theta[h] / self.thickness[h]) ** (-1. / self.lambd[h]),\
			33 - (0.1 * (self.theta[h] - self.fc[h]) / self.thickness[h]) * (33 - self.psiE[h]) / (0.1 * (self.tpv[h] - self.fc[h]) / self.thickness[h])))))  # [mm] positive sign
#			self.report(self.psi[h], "psi2{}_".format(h+1))
#			
#			self.capill[h] = ifthenelse(pcror(self.top_soil[h], self.gw_level_pr == 0), 0,\
#			ifthenelse(pcror(self.theta[h] == self.tpv[h], self.thickness[h] == 0), 0,\
#			max(0, min(self.theta[h] - self.pwp[h], self.tpv[h-1] - self.theta[h-1],	# source and sink
#			#self.k_theta[h] * (0.1 * self.psi[h] / self.gw_level_pr - 1.),	# matric potential sink over GW depth
#			#self.k_theta[h-1]))))	# [mm]	# Considering full daily k_theta, because capill is independent of rain duration
#			self.ksat[h] * (0.1 * self.psi[h] / self.gw_level_pr - 1.),	# matric potential sink over GW depth
#			self.ksat[h-1]))))	# [mm]	# Considering full daily k_theta, because capill is independent of rain duration
#			self.report(self.capill[h], "cap2{}_".format(h+1))
#			self.capill_cm[h] = self.capill_cm[h] + self.capill[h]

#******CM version**

			# Carefull low soil moisture leads to apparent low tension = counter-intuitive
			self.moist_tens[h] = self.coeff_moist_tens[h] * (1 - (self.theta[h] - 0.9 * self.pwp[h]) / self.fc[h])		# [kPa] approx. relative water matrix deficit 
			# self.report(self.moist_tens[h], "kPa10{}_".format(h+1))
			# self.report(self.theta[h], "thet7{}_".format(h+1))

		for h in range(self.n_hor):
			# for segment losing water if rain eq 0  -------------------------------------------------------------------------------------------------------
			# up = +, down = -
			if h < self.n_hor -1:
				self.capill[h] = ifthenelse(self.gw_level_pr == 0, 0,\
				(self.moist_tens[h] - self.moist_tens[h+1]) * 101.971621 / self.gw_level_pr)
				self.capill[h] = ifthenelse(self.capill[h] >= 0,\
				min(max(0, self.theta[h-1] - self.pwp[h-1]), self.tpv[h] - self.theta[h], self.capill[h]),	# source and sink
				min(max(0, self.theta[h] - self.pwp[h]), self.capill[h]))	# source and sink

			else:
				self.capill[h] = scalar(0)
			#self.report(self.capill_prel[h], "cap10{}_".format(h+1))

#***************** Test *******************************************************************************************
			self.capill[h] = scalar(0)
#***************** Test *******************************************************************************************
			self.capill_cm[h] = self.capill_cm[h] + self.capill[h]

			#self.report(self.capill[h], "cap8{}_".format(h+1))
			#self.report(self.theta[h], "thet8{}_".format(h+1))
			#self.report(self.bare_soil_evap_prel[h], "evbp8{}_".format(h+1))
			#self.report(self.percolation_day[h], "perd8{}_".format(h+1))

		# -------------N movement with capillaryrise------------------
#		if self.nitrogenOnFlag == True:
			#N_WatSini = self.N_WatS
#			self.N_capill[h] = ifthenelse(self.perco[h] > 0,0,ifthenelse(self.moist_tens[h] > self.moist_tens[h+1],self.n_soil_solute_conc_mobile[h] * (self.theta_mobile_ini[h] - self.theta_mobile[h]) * 0.00001 + self.n_soil_solute_conc_immob[h] * (self.theta_immob_ini[h] - self.theta_immob[h]) * 0.00001,
#			self.n_soil_solute_conc_mobile[h+1] * (self.theta_mobile_ini[h+1] - self.theta_mobile[h+1]) * 0.00001 + self.n_soil_solute_conc_immob[h+1] * (self.theta_immob_ini[h+1] - self.theta_immob[h+1]) * 0.00001))  # [Mg N/ha] amount of N in moving capilary solute 
#			self.n_soil_solute_av[h] = ifthenelse(self.moist_tens[h] > self.moist_tens[h+1],self.n_soil_solute_av[h] - self.N_capill[h], self.n_soil_solute_av[h] + self.N_capill[h])  
#			#self.N_WatSL2 = ifthenelse(self.moist_tens[h] > self.moist_tens[h+1],self.N_WatSL2 + self.N_self.capill[h], self.N_WatSL2 - self.N_self.capill[h])
#			self.report(self.N_capill[h], "Ncap8{}_".format(h+1))
#			self.report(self.n_soil_solute_av[h], "Ns8{}_".format(h+1))

			# Daily balance
		for h in range(self.n_hor):
			if h == 0:
				self.theta[h] = max(0.9 * self.pwp[h], self.theta[h] + self.capill[h+1] - self.plant_up_wat_t[h] - self.soil_evap[h])
			elif h < self.n_hor -1:
				self.theta[h] = max(0.9 * self.pwp[h], self.theta[h] + self.capill[h] - self.capill[h-1] - self.plant_up_wat_t[h] - self.soil_evap[h])
			else:
				self.theta[h] = max(0.9 * self.pwp[h], self.theta[h] - self.capill[h-1] - self.plant_up_wat_t[h] - self.soil_evap[h])

			self.theta_immob[h] = max(0.9 * self.pwp[h], ifthenelse(self.theta[h] <= self.immob_vol[h], self.theta[h], self.immob_vol[h]))	# [mm] initial immobile water content
			self.theta_mobile[h] = max(0, min(ifthenelse(self.theta[h] >= self.immob_vol[h], self.theta[h] - self.immob_vol[h], 0), self.tpv[h] - self.immob_vol[h]))   # [mm] intial mobile water content

			self.theta_rel[h] = self.theta[h] / self.thickness[h] * 0.1 # [mm/mm] []  or [cm3/cm3] relative water content

			self.thetah1tss.sample(self.theta[0])
			self.thetah2tss.sample(self.theta[1])
			self.thetah3tss.sample(self.theta[2])
			self.thetah4tss.sample(self.theta[3])
			self.thetah5tss.sample(self.theta[4])
			self.thetarelh1tss.sample(self.theta_rel[0])
			self.thetarelh2tss.sample(self.theta_rel[1])
			self.thetarelh3tss.sample(self.theta_rel[2])
			self.thetarelh4tss.sample(self.theta_rel[3])
			self.thetarelh5tss.sample(self.theta_rel[4])
			self.drainh5tss.sample(self.percolation_day[4])

			#self.report(self.theta[h], "the7t{}_".format(h+1))
			#self.report(self.plant_up_wat_t[h], "plwupt{}_".format(h+1))
			#self.report(self.theta_immob[h], "theIm7{}_".format(h+1))
			#self.report(self.theta_mobile[h], "theMo7{}_".format(h+1))

		# ------------------------------------------------------------------------------------------------------------------------------
		# ------ Hortonian surface flow	 -----------------------------------------------------------------------------------------------
		# ------------------------------------------------------------------------------------------------------------------------------
		self.horton = max(0, self.rain_eff - self.surf_stor - self.infiltration_day)	 # [mm]
		#self.report(self.horton, "_ho")
		self.horton_mins_cm = self.horton_mins_cm + self.horton

		# ------------------------------------------------------------------------------------------------------------------------------
		# ------ Saturation overflow[h] and Surface Runoff	 -------------------------------------------------------------------------------
		# ------------------------------------------------------------------------------------------------------------------------------
		# Water that infiltrated + percolated in time but cannot be stored, because the soil is saturated
		# self.overflow[h] = max(0, (self.theta[h] + self.theta[h]) - (self.tpv[h] + self.tpv[h])
		# + self.percolat_pot[h] - self.perco[h] - self.lateral[h] + self.percolat_pot[h] - self.perco[h] - self.lateral[h])	 # [mm]
		
		self.runoff_pr = max(0, self.horton + self.overflow_pr)
		self.runoff_ldd_mm = accuthresholdflux(self.LDD, self.runoff_pr, self.surf_stor)	# [mm]
		# self.report(self.runoff_ldd_mm, "_ro")
		self.runoff_ldd_mm_mins_cm = self.runoff_ldd_mm_mins_cm + self.runoff_ldd_mm
		# self.runoff_ldd_m3 = self.runoff_ldd_mm * 0.001 * self.pixelsize / 86400.	 # [m^3/s/pixel]
		
		self.runon_ldd_mm = ifthenelse(self.ldd_endpoints == 1, 0, accuthresholdstate(self.LDD, self.runoff_pr, self.surf_stor))	# [mm]
		#self.report(self.runon_ldd_mm, "ron")
		self.runon_ldd_mm_mins_cm = self.runon_ldd_mm_mins_cm + self.runon_ldd_mm

		# Harmonisation with CM version
		self.perco[h] = self.percolation[h]
		#self.lat[h] = self.lateral[h]

		#----------------------------------------------------------------------------------------------------------------------------------------------------
		#--- LeachA Step 3a N Partion between sorbed, precipitated, solution chemical assuming complete daily equilibration between mobile and immobile phase 
		#----------------------------------------------------------------------------------------------------------------------------------------------------
		# ---- 0.00001 converts mg/L*L/m^2, i.e. mg/m^2, into Mg/ha ----
		self.n_soil_solute_lateral_in_day_pr = 0
		self.n_soil_solute_lateral_out_day_pr = 0
		for h in range(self.n_hor):
			self.n_soil_solute_tot[h] = self.n_soil_av[h] + self.n_soil_solute_sorb[h] + self.n_soil_solute_prec[h] # [Mg/ha]
			#self.report(self.n_soil_solute_tot[h], "ntot0{}_".format(h+1))

			self.n_soil_solute_conc_av[h] = ifthenelse(self.theta[h] <= 0, 0,\
			min(self.n_soil_solute_conc_sat[h], self.n_soil_solute_tot[h] / 0.00001 / (self.ads_coeff_N[h] * self.thickness[h] * self.bd[h] * 10.0 + self.theta[h])))  # [mg/L] avg solute N concentration of mobile and immobile phase
			#self.report(self.n_soil_solute_conc_av[h], "nsca1{}_".format(h+1))

			self.n_soil_solute_con_leach[h] = ifthenelse(self.theta[h] <= 0, 0,\
			min(self.n_soil_solute_conc_sat[h], self.n_soil_solute_tot[h] / 0.00001 / (self.ads_coeff_N[h] * self.thickness[h] * self.bd[h] * 10.0 + self.tpv[h])))  # [mg/L] avg solute N concentration of mobile and immobile phase
			#self.report(self.n_soil_solute_con_leach[h], "nscle{}_".format(h+1))

			self.n_soil_solute_conc_sorb[h] = self.ads_coeff_N[h] * self.n_soil_solute_conc_av[h]	 # [mg/kg] sorbed chemical in soil 
			self.n_soil_solute_sorb[h] = self.n_soil_solute_conc_sorb[h] * self.thickness[h] * self.bd[h] * 10.0 * 0.00001 # [Mg/ha] amount of sorbed N
			self.n_soil_solute_prec[h] = ifthenelse(self.n_soil_solute_conc_av[h] > self.n_soil_solute_conc_sat[h], \
			max(0, self.n_soil_solute_tot[h] - self.n_soil_solute_conc_av[h] * self.theta[h] * 0.00001 - self.n_soil_solute_sorb[h]), 0) # [Mg/ha] precipitated N in soil due to saturation 
			self.n_soil_solute_av[h] = self.n_soil_solute_conc_av[h] * self.theta[h] * 0.00001				# [Mg/ha] mineral N in soil solution
			self.n_soil_solute_tot[h] = self.n_soil_solute_av[h] + self.n_soil_solute_sorb[h] + self.n_soil_solute_prec[h] # [Mg/ha]
			#self.report(self.n_soil_solute_av[h], "nav1{}_".format(h+1))
			#self.report(self.n_soil_solute_tot[h], "ntot1{}_".format(h+1))

			self.n_soil_solute_conc_av[h] = self.n_soil_solute_av[h] / 0.00001 / self.theta[h]	# [mg/L] N concentration in soil water
			self.n_soil_solute_conc_immob[h] = self.n_soil_solute_conc_av[h]				# [mg/L] N concentration in immobile water
			self.n_soil_solute_conc_mobile[h] = ifthenelse(self.theta_mobile[h] > 0, self.n_soil_solute_conc_av[h], 0)	# [mg/L] N concentration in mobile water

			#self.report(self.n_soil_solute_av[h], "nav2{}_".format(h+1))
			#self.report(self.n_soil_solute_conc_av[h], "nca2{}_".format(h+1))
			#self.report(self.n_soil_solute_conc_immob[h], "ncim2{}_".format(h+1))
			#self.report(self.n_soil_solute_conc_mobile[h], "ncmo2{}_".format(h+1))
			#self.report(self.n_soil_solute_sorb[h], "nso2{}_".format(h+1))
			#self.report(self.n_soil_solute_prec[h], "npre2{}_".format(h+1))

		#-------------------------------------------------------------------------------------------------------------------------------------------------
		# LeachA: Step 4a- N dynamics during leaching if there is rain, percolation and/or lateral flow
		#-------------------------------------------------------------------------------------------------------------------------------------------------
		for h in range(self.n_hor):
			# Max. nutrient percolation is nutrient content in mobile phase
			self.n_percolation_day[h] = min(self.n_soil_solute_conc_mobile[h] * self.theta_mobile[h] * 0.00001, self.n_soil_solute_con_leach[h] * self.percolation_day[h] * 0.00001)		# [Mg/ha/day] daily amount of nutrients percolated

			self.n_soil_solute_conc_immob_ini[h] = self.n_soil_solute_conc_immob[h]				# [mg/L] N concentration in immobile water
			self.n_soil_solute_conc_immob[h] = ifthenelse(self.theta_immob[h] <= 0, 0, 	# [mg/L] N concentration in immobile water
			ifthenelse(self.top_soil[h], self.n_soil_solute_conc_immob[h],\
			(self.n_soil_solute_con_leach[h-1] * (self.theta_immob[h] - self.theta_immob_ini[h]) + self.n_soil_solute_conc_immob_ini[h] * self.theta_immob_ini[h]) / self.theta_immob[h]))

			self.n_soil_solute_conc_mobile_ini[h] = self.n_soil_solute_conc_mobile[h] 		# [mg/L] N concentration in mobile water
			self.n_soil_solute_conc_mobile[h] = ifthenelse((self.theta_mobile[h] + self.percolation[h]) <= 0, 0,\
			ifthenelse(self.top_soil[h], self.n_soil_solute_conc_mobile_ini[h],\
			(self.n_percolation_day[h-1] / 0.00001 - self.n_soil_solute_con_leach[h-1] * (self.theta_immob[h] - self.theta_immob_ini[h])	# [mg/L] N concentration in mobile water
			+ self.n_soil_solute_conc_mobile_ini[h] * self.theta_mobile_ini[h]) / (self.theta_mobile[h] + self.percolation_day[h])))	# [mg/L] N concentration in mobile waterself.n_soil_solute_conc_av[h], 0)	# [mg/L] N concentration in mobile water

			self.n_soil_solute_lateral_out_day[h] = self.lateral_out_day[h] * self.n_soil_solute_conc_mobile[h] * 0.00001    # [Mg N/ha] lateral N outflow 
			self.n_soil_solute_lateral_in_day[h] = max(0, upstream(self.LDD, self.n_soil_solute_lateral_out_day[h]))	# [Mg N/ha] lateral inflow
			# self.report(self.n_percolation_day[h], "nper{}_".format(h+1))
			# self.report(self.n_soil_solute_lateral_out_day[h], "nlaou{}_".format(h+1))
			# self.report(self.n_soil_solute_lateral_in_day[h], "nlain{}_".format(h+1))

			 # to add ----- N overflow -----

			# Handover parameter harmonisation
			self.n_soil_av[h] = self.n_soil_solute_av[h] # [Mg/ha]
			self.leach_vert_out_n[h] = self.n_percolation_day[h] # [Mg/ha]
			self.leach_lat_in_n[h] = self.n_soil_solute_lateral_in_day[h] # [Mg/ha]
			self.leach_lat_out_n[h] = self.n_soil_solute_lateral_out_day[h] # [Mg/ha]
			self.leach_vert_out_n_cm[h] = self.leach_vert_out_n_cm[h] + self.leach_vert_out_n[h] # [Mg/ha]

			self.nleachc4tss.sample(self.leach_vert_out_n_cm[3])

		# self.report(self.nb_check, "nb4")
		# self.report(self.n_soil_solute_tot_pr, "nssopr1")
		# self.report(self.n_soil_solute_lateral_in_day_pr, "nlinpr")
		# self.report(self.n_soil_solute_lateral_out_day_pr, "nloutpr")

		#-------------------------------------------------------------------------------------------------------------------------------------------------
		#--- Leach A Step 3b K - Partion between sorbed, precipitated, solution chemical assuming complete equilibration between mobile and immobile phase 
		#-------------------------------------------------------------------------------------------------------------------------------------------------
		# ---- 0.00001 converts mg/L*L/m^2, i.e. mg/m^2, into Mg/ha ----
		for h in range(self.n_hor):
			self.k_soil_solute_tot[h] = self.k_soil_av[h] + self.k_soil_solute_sorb[h] + self.k_soil_solute_prec[h]
			#self.report(self.k_soil_solute_tot[h], "ktot0{}_".format(h+1))
			#self.report(self.k_soil_av[h], "kav1{}_".format(h+1))

			self.k_soil_solute_conc_av[h] = ifthenelse(self.theta[h] <= 0, 0,\
			min(self.k_soil_solute_conc_sat[h], (self.k_soil_solute_tot[h] / 0.00001) / (self.ads_coeff_K[h] * self.thickness[h] * self.bd[h] * 10.0 + self.theta[h])))  # [mg/L] avg solute K concentration of mobile and immobile phase
			self.k_soil_solute_conc_sorb[h] = self.ads_coeff_K[h] * self.k_soil_solute_conc_av[h]	 # [mg/kg] sorbed chemical in soil 
			self.k_soil_solute_sorb[h] = self.k_soil_solute_conc_sorb[h] * self.thickness[h] * self.bd[h] * 10.0 * 0.00001 # [Mg/ha] total amount of sorbed chemical
			self.k_soil_solute_prec[h] = ifthenelse(self.k_soil_solute_conc_av[h] > self.k_soil_solute_conc_sat[h], \
			max(0, self.k_soil_solute_tot[h] - self.k_soil_solute_conc_av[h] * self.theta[h] * 0.00001 - self.k_soil_solute_sorb[h]), 0) # [Mg/ha] precipitated chemical in soil due to saturation 
			self.k_soil_solute_av[h] = self.k_soil_solute_conc_av[h] * self.theta[h] * 0.00001				# [Mg/ha] total chemical N in soil solution
			# check balance
			self.k_soil_solute_tot[h] = self.k_soil_solute_av[h] + self.k_soil_solute_sorb[h] + self.k_soil_solute_prec[h]
			#self.report(self.k_soil_solute_tot[h], "ktot1{}_".format(h+1))

			self.k_soil_solute_conc_av[h] = self.k_soil_solute_av[h]/0.00001/self.theta[h]	# [mg/L] N concentration in soil water
			self.k_soil_solute_conc_immob[h] = self.k_soil_solute_conc_av[h]				# [mg/L] N concentration in immobile water
			self.k_soil_solute_conc_mobile[h] = ifthenelse(self.theta_mobile[h] > 0, self.k_soil_solute_conc_av[h], 0)	# [mg/L] N concentration in mobile water
			#self.k_soil_solute_av_pr = self.k_soil_solute_av_pr + self.k_soil_solute_av[h]

			#self.report(self.k_soil_solute_av[h], "kav2{}_".format(h+1))
			#self.report(self.k_soil_solute_conc_av[h], "kca2{}_".format(h+1))
			#self.report(self.k_soil_solute_conc_immob[h], "kcim2{}_".format(h+1))
			#self.report(self.k_soil_solute_conc_mobile[h], "kcmo2{}_".format(h+1))
			#self.report(self.k_soil_solute_sorb[h], "kso2{}_".format(h+1))
			#self.report(self.k_soil_solute_prec[h], "kpre2{}_".format(h+1))
			#self.report(self.k_soil_solute_av_pr, "kavp2")
			#self.report(self.k_rel_parmat[h], "krel{}_".format(h+1))

		#-------------------------------------------------------------------------------------------------------------------------------------------------
		# LeachA: Step 4b - K dynamics during leaching if there is rain, percolation and/or lateral flow
		#-------------------------------------------------------------------------------------------------------------------------------------------------
		for h in range(self.n_hor):
			self.k_soil_solute_con_leach[h] = self.k_soil_solute_conc_mobile[h]  # [mgK/L] nutrient concentration of leaching solute
			# Max. nutrient percolation is nutrient content in mobile phase
			self.k_percolation_day[h] = min(self.k_soil_solute_conc_mobile[h] * self.theta_mobile[h]  * 0.00001, self.k_soil_solute_con_leach[h] * self.percolation_day[h] * 0.00001)		# [Mg/ha/day] daily amount of nutrients percolated

			self.k_soil_solute_conc_immob_ini[h] = self.k_soil_solute_conc_immob[h]				# [mg/L] N concentration in immobile water
			self.k_soil_solute_conc_immob[h] = ifthenelse(self.theta_immob[h] <= 0, 0, 	# [mg/L] K concentration in immobile water
			ifthenelse(self.top_soil[h], self.k_soil_solute_conc_immob[h],\
			(self.k_soil_solute_con_leach[h-1] * (self.theta_immob[h] - self.theta_immob_ini[h]) + self.k_soil_solute_conc_immob_ini[h] * self.theta_immob_ini[h]) / self.theta_immob[h]))

			self.k_soil_solute_conc_mobile_ini[h] = self.k_soil_solute_conc_mobile[h] 
			self.k_soil_solute_conc_mobile[h] = ifthenelse((self.theta_mobile[h] + self.percolation[h]) <= 0, 0,\
			ifthenelse(self.top_soil[h], self.k_soil_solute_conc_mobile_ini[h],\
			(self.k_percolation_day[h-1] / 0.00001 - self.k_soil_solute_con_leach[h-1] * (self.theta_immob[h] - self.theta_immob_ini[h])	# [mg/L] K concentration in mobile waterself.k_soil_solute_conc_av[h], 0)	# [mg/L] N concentration in mobile water
			+ self.k_soil_solute_conc_mobile_ini[h] * self.theta_mobile_ini[h]) / (self.theta_mobile[h] + self.percolation_day[h])))	# [mg/L] K concentration in mobile waterself.k_soil_solute_conc_av[h], 0)	# [mg/L] N concentration in mobile water

			self.k_soil_solute_lateral_out_day[h] = self.lateral_out_day[h] * self.k_soil_solute_conc_mobile[h] * 0.00001    # [Mg K/ha] lateral N outflow 
			self.k_soil_solute_lateral_in_day[h] = max(0, upstream(self.LDD, self.k_soil_solute_lateral_out_day[h]))	# [Mg K/ha] lateral inflow
			#self.report(self.k_percolation_day[h], "kper{}_".format(h+1))
			#self.report(self.k_soil_solute_lateral_out_day[h], "klaou{}_".format(h+1))
			#self.report(self.k_soil_solute_lateral_in_day[h], "klain{}_".format(h+1))

			 # to add ----- K overflow -----

			# Handover parameter harmonisation
			# Revision 97: LeachA - adjusting adsorption values of K
			self.k_soil_av[h] = self.k_soil_solute_av[h] # [Mg/ha]
			self.leach_vert_out_k[h] = self.k_percolation_day[h] # [Mg/ha]
			self.leach_lat_in_k[h] = self.k_soil_solute_lateral_in_day[h] # [Mg/ha]
			self.leach_lat_out_k[h] = self.k_soil_solute_lateral_out_day[h] # [Mg/ha]
			self.leach_vert_out_k_cm[h] = self.leach_vert_out_k_cm[h] + self.leach_vert_out_k[h] # [Mg/ha]
			#self.report(self.k_soil_av[h], "kav3{}_".format(h+1))

		#-------------------------------------------------------------------------------------------------------------------------------------------------
		#--- Leach A Step 3c P - Partion between sorbed, precipitated, solution chemical assuming complete equilibration between mobile and immobile phase 
		#-------------------------------------------------------------------------------------------------------------------------------------------------
		# ---- 0.00001 converts mg/L*L/m^2, i.e. mg/m^2, into Mg/ha ----
		for h in range(self.n_hor):
			# Harmonise with general routine self.p_soil_solute_av[h] = self.p_soil_av[h]
			self.p_soil_solute_tot[h] = self.p_soil_av[h] + self.p_soil_solute_sorb[h] # + self.p_soil_solute_prec[h]
			#self.report(self.p_soil_solute_tot[h], "ptot0{}_".format(h+1))
			#self.report(self.p_soil_solute_av[h], "pav0{}_".format(h+1))

			self.p_soil_solute_conc_av[h] = ifthenelse(self.theta[h] <= 0, 0,\
			min(self.p_soil_solute_conc_sat[h], (self.p_soil_solute_tot[h] / 0.00001) / (self.ads_coeff_P[h] * self.thickness[h] * self.bd[h] * 10.0 + self.theta[h])))  # [mg/L] avg solute N concentration of mobile and immobile phase

			self.p_soil_solute_conc_sorb[h] = self.ads_coeff_P[h] * self.p_soil_solute_conc_av[h]	 # [mg/kg] sorbed chemical in soil 
			self.p_soil_solute_sorb[h] = self.p_soil_solute_conc_sorb[h] * self.thickness[h] * self.bd[h] * 10.0 * 0.00001 # [Mg/ha] total amount of sorbed chemical
			self.p_soil_solute_av[h] = self.p_soil_solute_conc_av[h] * self.theta[h] * 0.00001				# [Mg/ha] total chemical N in soil solution
			#self.report(self.p_soil_solute_av[h], "pav1{}_".format(h+1))

			# check balance
			#self.p_soil_solute_tot[h] = self.p_soil_solute_av[h] + self.p_soil_solute_sorb[h] + self.p_soil_solute_prec[h]
			self.p_soil_solute_tot[h] = self.p_soil_solute_av[h] + self.p_soil_solute_sorb[h] # + self.p_soil_solute_prec[h]
			#self.report(self.p_soil_solute_tot[h], "ptot1{}_".format(h+1))

			self.p_soil_solute_conc_av[h] = self.p_soil_solute_av[h]/0.00001/self.theta[h]	# [mg/L] N concentration in soil water
			self.p_soil_solute_conc_immob[h] = self.p_soil_solute_conc_av[h]				# [mg/L] N concentration in immobile water
			self.p_soil_solute_conc_mobile[h] = ifthenelse(self.theta_mobile[h] > 0, self.p_soil_solute_conc_av[h], 0)	# [mg/L] N concentration in mobile water

			#self.report(self.p_soil_solute_av[h], "pav2{}_".format(h+1))
			#self.report(self.p_soil_solute_conc_av[h], "pca2{}_".format(h+1))
			#self.report(self.p_soil_solute_conc_immob[h], "pcim2{}_".format(h+1))
			#self.report(self.p_soil_solute_conc_mobile[h], "pcmo2{}_".format(h+1))
			#self.report(self.p_soil_solute_sorb[h], "pso2{}_".format(h+1))
			#self.report(self.p_soil_solute_prec[h], "ppre2{}_".format(h+1))
			#self.report(self.p_soil_solute_av_pr, "pavp2")
			#self.report(self.p_rel_parmat[h], "prel{}_".format(h+1))

		#-------------------------------------------------------------------------------------------------------------------------------------------------
		# LeachA: Step 4c - P dynamics during leaching if there is rain, percolation and/or lateral flow
		#-------------------------------------------------------------------------------------------------------------------------------------------------
		# ---- 0.00001 converts mg/L*L/m^2, i.e. mg/m^2, into Mg/ha ----
		for h in range(self.n_hor):
			self.p_soil_solute_con_leach[h] = self.p_soil_solute_conc_mobile[h]  # [mgP/L] nutrient concentration of leaching solute
			# Max. nutrient percolation is nutrient content in mobile phase
			self.p_percolation_day[h] = min(self.p_soil_solute_conc_mobile[h] * self.theta_mobile[h]  * 0.00001, self.p_soil_solute_con_leach[h] * self.percolation_day[h] * 0.00001)		# [Mg/ha/day] daily amount of nutrients percolated

			self.p_soil_solute_conc_immob_ini[h] = self.p_soil_solute_conc_immob[h]				# [mg/L] N concentration in immobile water
			self.p_soil_solute_conc_immob[h] = ifthenelse(self.theta_immob[h] <= 0, 0, 	# [mg/L] N concentration in immobile water
			ifthenelse(self.top_soil[h], self.p_soil_solute_conc_immob[h],\
			(self.p_soil_solute_con_leach[h-1] * (self.theta_immob[h] - self.theta_immob_ini[h]) + self.p_soil_solute_conc_immob_ini[h] * self.theta_immob_ini[h]) / self.theta_immob[h]))

			self.p_soil_solute_conc_mobile_ini[h] = self.p_soil_solute_conc_mobile[h] 
			self.p_soil_solute_conc_mobile[h] = ifthenelse((self.theta_mobile[h] + self.percolation[h]) <= 0, 0,\
			ifthenelse(self.top_soil[h], self.p_soil_solute_conc_mobile_ini[h],\
			(self.p_percolation_day[h-1] / 0.00001 - self.p_soil_solute_con_leach[h-1] * (self.theta_immob[h] - self.theta_immob_ini[h])	# [mg/L] N concentration in mobile waterself.p_soil_solute_conc_av[h], 0)	# [mg/L] P concentration in mobile water
			+ self.p_soil_solute_conc_mobile_ini[h] * self.theta_mobile_ini[h]) / (self.theta_mobile[h] + self.percolation_day[h])))	# [mg/L] N concentration in mobile waterself.p_soil_solute_conc_av[h], 0)	# [mg/L] P concentration in mobile water

			self.p_soil_solute_lateral_out_day[h] = self.lateral_out_day[h] * self.p_soil_solute_conc_mobile[h] * 0.00001    # [Mg P/ha] lateral N outflow 
			self.p_soil_solute_lateral_in_day[h] = max(0, upstream(self.LDD, self.p_soil_solute_lateral_out_day[h]))	# [Mg P/ha] lateral inflow
			#self.report(self.k_percolation_day[h], "kper{}_".format(h+1))
			#self.report(self.p_soil_solute_lateral_out_day[h], "plaou{}_".format(h+1))
			#self.report(self.p_soil_solute_lateral_in_day[h], "plain{}_".format(h+1))

			 # to add ----- P overflow -----

			#--------------------------------------------------------------------------------
			# Stable P dynamics modified from CM 
			# GCadisch 06022016 - currently implemented as second (stable) P pools apart from (labile) sorbed and solute (soil water) P pool
			self.p_soil_desorp_theta[h] = ifthenelse(self.tpv[h] > 0, min(1, 1.03 - exp( - 4 * self.theta[h]/self.tpv[h])), 0)  # []
			self.p_soil_desorp_ph[h] = min(1, max(0.2, ifthenelse(self.ph[h] < 5.5, 0.6 + 0.27 * (self.ph[h] - 4), ifthenelse(self.ph[h] > 6.5, 1 - 0.4 * (self.ph[h] - 6.5), 1)))) # []
			self.p_soil_desorp[h] = 0.01 * self.p_soil_desorp_ph[h] * (1/max(0.1, self.p_soil_solute_conc_sorb[h])) ** self.p_soil_desorp_theta[h]						# [mg/kg/timestep]
			self.p_soil_desorp[h] = min(self.p_soil_stable[h], self.p_soil_desorp[h] * self.bd[h] * self.thickness[h] * 10.0 * 0.00001)			# [Mg/ha]
			# careful self.p_soil_sorp[h] is not equal self.p_sorp[h]
			self.p_soil_sorp[h] = 0.01 * self.p_sorp[h]/2 * 1/max(1,self.soc[h]) * self.p_soil_solute_conc_sorb[h] ** self.P_sorp_clay[h]	# [mg/kg/timestep]
			self.p_soil_sorp[h] = (self.p_soil_sorp[h] + self.p_rel_parmat[h]) * self.bd[h] * self.thickness[h] * 10.0 * 0.00001			  # [Mg/ha/timestep]
			self.p_soil_sorp[h] = min(self.p_soil_sorp[h], self.p_soil_solute_sorb[h] + self.p_soil_desorp[h])													   # [Mg/ha]
			self.p_soil_stable[h] = self.p_soil_stable[h] + self.p_soil_sorp[h] - self.p_soil_desorp[h]											# [Mg/ha]
			self.p_soil_solute_sorb[h] = max(0, self.p_soil_solute_sorb[h] - self.p_soil_sorp[h] + self.p_soil_desorp[h])													# [Mg/ha]
			#self.report(self.p_soil_sorp[h], "psorb{}_".format(h+1))
			#self.report(self.p_soil_desorp[h], "pdeso{}_".format(h+1))
			#self.report(self.p_soil_stable[h], "pstab{}_".format(h+1))
			#self.report(self.p_soil_solute_sorb[h], "psorb{}_".format(h+1))

			# Handover parameter harmonisation
			self.p_soil_av[h] = self.p_soil_solute_av[h] # [Mg/ha]
			self.leach_vert_out_p[h] = self.p_percolation_day[h] # [Mg/ha]
			self.leach_lat_in_p[h] = self.p_soil_solute_lateral_in_day[h] # [Mg/ha]
			self.leach_lat_out_p[h] = self.p_soil_solute_lateral_out_day[h] # [Mg/ha]
			self.leach_vert_out_p_cm[h] = self.leach_vert_out_p_cm[h] + self.leach_vert_out_p[h] # [Mg/ha]

#			# Now in core mineral nutrients module
#			self.p_soil_av[h] = self.p_soil_av[h] + max(0, self.p_soil_solute_sorb[h] - self.p_soil_sorp[h] + self.p_soil_desorp[h]))	# [Mg/ha]

	def water_balance_daily(self, h):
		print("Running daily water balance")
		# ------------------------------------------------------------------------------------------------------------------------------
		# ------ Soil Evaporation  -----------------------------------------------------------------------------------------------------
		# ------------------------------------------------------------------------------------------------------------------------------
		# self.theta_top_mm = 0
		# self.pwp_top_mm = 0
		self.kR_top = scalar(0)
		self.kR_pr = scalar(0)
		self.bare_soil_evap_prel_pr = scalar(0)
		self.soil_evap_pr = scalar(0)
		self.soil_depth[h] = 0
		self.evap = 0
		self.bare_soil_evap = 0

		for h in range(self.n_hor):
			# Reduction factor for low water contents (CGMS)
			self.kR[h] = ifthenelse(self.fc[h] == 0, 0, ifthenelse(self.theta[h] >= 0.9 * self.fc[h], scalar(1), self.theta[h] / self.fc[h]))	 # []
			self.kR_top = self.kR_top + ifthenelse(self.top_soil[h], self.kR[h], 0)
			self.kR_pr = self.kR_pr + self.kR[h] / self.n_hor
			self.soil_depth[h] = ifthenelse(self.top_soil[h], 0, self.soil_depth[h-1] + self.thickness[h-1])  # [cm]
			#self.report(self.kR[h], "evkR{}_".format(h+1))
			#self.report(self.kR_top, "evkRt")
			#self.report(self.kR_pr, "evkRp")

			self.water_vapor_diff[h] = ifthenelse(self.top_soil[h],
			2.12 * 10E-5 * ((self.soil_temp[h] + 273.15) / 273.15) * (self.tpv_rel[h] - self.theta_rel[h])**(2/3) * (self.tpv_rel[h] - self.theta_rel[h]), # [m2/s] Water vapor diffusity in topsoil
			2.12 * 10E-5 * ((self.soil_temp[h] + 273.15) / 273.15) * (self.tpv_rel[h-1] - self.theta_rel[h-1])**(2/3) * (self.tpv_rel[h-1] - self.theta_rel[h-1])) # [m2/s] Water vapor diffusity in soil
			self.water_vapor_diff[h] = max(0, min(1, self.water_vapor_diff[h] * 60 * 60 * 24/ 10)) # [] scaling factor approx 0.2 - 0.6
			#self.report(self.water_vapor_diff[h], "Kvap{}_".format(h+1))

			#self.bare_soil_evap_prel[h] = ifthenelse(self.top_soil[h],
			self.bare_soil_evap_prel[h] = ifthenelse(self.thickness[h] == 0, 0, ifthenelse(self.top_soil[h],
			# min(1.2 * self.et0 * self.kR_top, max(0, (self.theta[h] - self.pwp[h]) / self.thickness[h] * 5.0)),
			min(self.et0 * self.kR_top, max(0, (self.theta[h] - self.pwp[h]) / self.thickness[h] * 5.0)),
			ifthenelse(self.theta[h-1] - 0.1 >= self.pwp[h-1], 0, ifthenelse(self.bare_soil_evap_prel[h-1] > 0.01, 0,
			ifthenelse(self.soil_depth[h] == 0, 0,
			ifthenelse(self.theta[h] > self.pwp[h], min(self.et0 * self.kR_top * self.kR_pr * 1/(self.soil_depth[h] * 0.1) * self.water_vapor_diff[h],
			max(0, (self.theta[h] - self.pwp[h]) / self.thickness[h] * 5.0)), 0))))))   # [mm]
			self.bare_soil_evap_prel_pr = self.bare_soil_evap_prel_pr + self.bare_soil_evap_prel[h]   # [mm]
			# self.evap = self.bare_soil_evap_prel_pr # [mm]

		self.bare_soil_evap = self.bare_soil_evap_prel_pr # [mm]
		self.shaded_soil_evap = self.bare_soil_evap * exp(-self.k_global * self.lai_plant_t)  # [mm]
		# mulch effect (MAI=mulch area index = b * self.surf_lit_dm_t) according to Sticks model Scope etal 2004, b=0.38=surface area covered per unit dry weight of crop residue (ha Mg–1 DM, crop specific), y=0.6=extinction coefficient for net radiation in the surface residue layer. 
		self.evap = ((1 - self.canopy_cover_t) * self.bare_soil_evap + self.canopy_cover_t * self.shaded_soil_evap) * exp(-0.6 * 0.38 * self.surf_lit_dm_t)  # [mm]
		self.evap_cm = self.evap_cm + self.evap
		self.evap_ws = maptotal(self.evap) * self.pixelsize / 1000	# [cbm]
		#self.report(self.bare_soil_evap, "evapbs")
		#self.report(self.shaded_soil_evap, "evapsh")

		self.evaptss.sample(self.evap)
		self.evap_cmtss.sample(self.evap_cm)

		for h in range(self.n_hor):
			self.soil_evap[h] = ifthenelse(self.top_soil[h],
			ifthenelse(self.theta[h] - self.pwp[h] >= self.evap, self.evap, max(0, self.theta[h] - self.pwp[h])),
			#ifthenelse(self.theta[h-1] - self.pwp[h-1] >= self.evap, 0, min(self.evap - (self.theta[h-1] - self.pwp[h-1]), max(0, self.theta[h] - self.pwp[h])))) # [mm] effective evaporation per horizon
			ifthenelse(self.evap - self.soil_evap_pr <= 0, 0, min(self.evap - self.soil_evap_pr, max(0, self.theta[h] - self.pwp[h])))) # [mm] effective evaporation per horizon
			self.soil_evap_pr = self.soil_evap_pr + self.soil_evap[h]   # [mm] profile evap should be = evap

			#self.report(self.soil_evap[h], "evaps{}_".format(h+1))
		#self.report(self.soil_evap_pr, "evappr")

		# ------------------------------------------------------------------------------------------------------------------------------
		# ------ Potential and actual transpiration, and evapotranspiration		--------------------------------------------------------
		# ------------------------------------------------------------------------------------------------------------------------------
		for LC in range(self.IC_rounds):
			self.w_lv_ini[LC] = 0.5 * 0.68 * self.thousand_seed_weight[LC] / 1000000. * self.plant_dens[LC]  # [Mg/ha]
			self.LAIini[LC] = self.w_lv_ini[LC] * self.SLA_P1[LC] / 10 # [] Mg/ha * [m2 / kg]/10 = [] note: here SLA is still in m2/kg
			# self.report(self.LAIini[LC], "laiin" + lc_string(LC))
			
			self.w_rt_pl_ini[LC] = 0.5 * 0.68 * self.thousand_seed_weight[LC] / 1000000. * self.plant_dens[LC]  # [Mg/ha] alternative seedDM - leave_iniDM

			# New initialisation reserves for annuals 
			self.Wreserves_ini[LC] = self.w_rt_pl_ini[LC]  # [Mg/ha]
			
			self.ReserveCrit[LC] = ifthenelse(self.veg_per[LC] == False, 0,\
			ifthenelse(self.PresVeg[LC], 10 * self.LAIini[LC] / self.SLA_P1[LC],\
			0.1 * self.thousand_seed_weight[LC] / 1000000. * self.plant_dens[LC]))	# [Mg / ha]
			# self.report(self.ReserveCrit[LC], "rescr" + lc_string(LC))

			self.ETc[LC] = self.et0 * self.kC[LC]	 # [mm]
			# Potential transpiration exists already before planting the seed, because it is a criterion for germination
			self.tr_pot[LC] = ifthenelse(pcror(self.PlantPlant[LC], self.veg_per[LC] == False),\
			max(0, self.ETc[LC] * (1 - exp(-self.k_global * self.LAIini[LC])) * 0.001) * self.canopy_cover[LC],
			max(0, self.ETc[LC] * (1 - exp(-self.k_global * self.lai_plant[LC])) * self.canopy_cover[LC]))	# [mm]
			# self.report(self.tr_pot[LC], "trpot" + lc_string(LC))
			# self.report(self.ETc[LC], "etc" + lc_string(LC))
			# WOFOST plant adaptation to water stress
			self.depl_frac[LC] = max(0, min(0.99, 1. / (0.76 + 0.15 * self.et0) - 0.1 * (5 - self.crop_drought_fac[LC])))	# []
			self.depl_frac[LC] = max(0, min(0.99, ifthenelse(self.crop_drought_fac[LC] < 3,
			self.depl_frac[LC] + (self.et0 * 0.1 - 0.6) / (self.crop_drought_fac[LC] * (self.crop_drought_fac[LC] + 3.)), self.depl_frac[LC])))	 # [] update

			self.tr_red_drought_pr[LC] = scalar(0)
			self.tr_red_stag_pr[LC] = scalar(0)
		for h in range(self.n_hor):
			self.tr_red_drought[h] = {}
			self.tr_red_drought_wtd[h] = {}
			self.theta_crit[h] =  {}
			# self.tr_red_stag[h] = {}
			self.tr_red_stag_wtd[h] = {}
			# Factor reducing transpiration under stagnic conditions (adapted from WOFOST for n_hor > 1)
			# in the range from fc (tr_red_stag = 1) to tpv (tr_red_stag = 0), plant-independent
			self.tr_red_stag[h] = ifthenelse(self.tpv[h] == self.fc[h], 0,
			max(0, min(1, (self.tpv[h] - self.theta[h]) / (self.tpv[h] - self.fc[h]))))	 # []

			for LC in range(self.IC_rounds):
				# Lowest soil moisture at which water can be extracted (high DeplFrac adds more on top of PWP)
				self.theta_crit[h][LC] = (1 - self.depl_frac[LC]) * (self.fc[h] - self.pwp[h]) + self.pwp[h]  # [mm]
				# Factor reducing transpiration if theta < theta crit (adapted from WOFOST for n_hor > 1)
				self.tr_red_drought[h][LC] = ifthenelse(self.theta_crit[h][LC] == self.pwp[h], 0,
				max(0.001, min(1, (self.theta[h] - self.pwp[h]) / (self.theta_crit[h][LC] - self.pwp[h]))))
				# New version, weighted tr_red_drought per rooted thickness of horizons
				self.tr_red_drought_wtd[h][LC] = ifthenelse(self.rt_sys_depth_pl[LC] == 0, 1. / self.n_hor, self.tr_red_drought[h][LC] * self.rooted_thickness[h][LC] / self.rt_sys_depth_pl[LC])
				self.tr_red_drought_pr[LC] = self.tr_red_drought_pr[LC] + self.tr_red_drought_wtd[h][LC]
				# self.report(self.tr_red_drought_wtd[h][LC], "trdw{}".format(h+1) + lc_string(LC))
				# self.report(self.tr_red_drought_pr[LC], "trd" + lc_string(LC))

				self.tr_red_stag_wtd[h][LC] = ifthenelse(self.rt_sys_depth_pl[LC] == 0, 1. / self.n_hor, self.tr_red_stag[h] * self.rooted_thickness[h][LC] / self.rt_sys_depth_pl[LC])
				# self.report(self.tr_red_stag_wtd[h][LC], "trsw{}".format(h+1) + lc_string(LC))

				self.tr_red_stag_pr[LC] = self.tr_red_stag_pr[LC] + self.tr_red_stag_wtd[h][LC]
				# self.report(self.tr_red_stag_pr[LC], "trs" + lc_string(LC))
		for LC in range(self.IC_rounds):
			self.tr_act[LC] = min(self.wat_av_pr[LC],
			min(self.tr_red_drought_pr[LC], self.tr_red_stag_pr[LC]) * self.tr_pot[LC] * (1 - self.DormancyFactor[LC]))	 # [mm/d]
			# self.report(self.tr_act[LC], "tract" + lc_string(LC))


		# Evapotranspiration including intercepted water that evaporates from the canopy
		self.et = max(0, min(self.fc_pr - self.pwp_pr, self.evap + self.plant_up_wat_pr_t + self.interception))	 # [mm/d]
		# self.report(self.et, "et")
		self.et_ws = maptotal(self.et) * self.pixelsize / 1000	# [cbm]
		self.et_cm = self.et_cm + self.et

	def initial(self):
		print("Running initial section")
		self.dynamic_section = 0
		self.initial_values_from_gui()
		if 'coupling_sequence' in self.dict_args:
			try:
				dday = int(self.dict_args['coupling_sequence'])
			except ValueError:
				dday = 305

			self.DecisionDay = scalar(dday)	 # Julian day when decisions on land use are taken
		else:
			self.DecisionDay = scalar(305)	# Julian day when decisions on land use are taken

		self.dataExchangeDay = ifthenelse(self.DecisionDay == 1, 365, self.DecisionDay)	 # day of data transfer to decision-making model
		
		# ------------------------------------------------------------------------------------------------------------------------------
		# ------ LandCover	  ----------------------------------------------------------------------------------------------------------
		# ------------------------------------------------------------------------------------------------------------------------------
		# ------ Crop rotation: Check whether a second crop per season is grown in any land use -----
		self.SecondCrop_YesNoList = np.genfromtxt(r'management.lut', dtype=int, skip_header=True, usecols=14)
		self.sum_SecondCrop_YesNoList = sum(self.SecondCrop_YesNoList) 
		if self.sum_SecondCrop_YesNoList > 0:
			self.SecondCrop_On = 1
			print("Second crop in one or more land uses")
		else:
			self.SecondCrop_On = 0
			print("No second crop in any land use")

		if self.isMPMAS() or self.isChoice() or self.isLIVSIM() or self.isMLL():
			self.call_back_time_steps(-1, -1, self.SecondCrop_On, -1, self)
		
		# ------------------------------------------------------------------------------------------------------------------------------
		# ------ Time series, weather data (daily) --------------------------------------------------------------------------------------
		# ------------------------------------------------------------------------------------------------------------------------------
		self.daily_rain_input = ("rain1.tss")  # [mm/d]
		self.I_ET0 = ("eto1.tss")  # [mm/d] Reference ETP
		self.Radiation = ("solarradiation1.tss")  # [W/m^2] Solar radiation
		self.Temp = ("airtemperature1.tss")	 # [°C] Air temperature
		self.SoilTemp = ("soiltemperature1.tss")  # [°C] Soil temperature at ~5cm depth
		self.rain_cum = scalar(0)  # [mm/yr]
		# Revision 125: Add irrigation routines
		self.irrigation_amount_t = scalar(0)  # [mm/day]

		if self.soilTmpAutoFlag == True:
			print("Automatic soil temp is on")
		else:
			print("Automatic soil temp is off")
		self.initLookupTables()

		# ------ Minute or daily rainfall --------------------------------------------------------------------------------------
		self.minute_rain_switch = 0	# user defines
		if self.minute_rain_switch == 1:
			maps_folder = os.getcwd()
			outputs_folder = os.path.join(maps_folder, "1/")
			os.mkdir("1/Rain_events")
			os.mkdir("1/Rain_events/Rain_events_renamed")
			self.rain_resolution = 10 # [min] user defined
			self.rain_table_minutes = np.genfromtxt(r'rain10min.tss', dtype=float, skip_header=True, usecols=1)
# Replace with rain_daily			
			self.rain_table_daily = np.genfromtxt(r'rain1.tss', dtype=float, skip_header=False, usecols=1)
		else:
			self.rain_resolution = 1440 # [min]
		self.rain_intervals_per_day = min(1440, roundoff(1440 / self.rain_resolution))

		# ------------------------------------------------------------------------------------------------------------------------------
		# ------ Topography		--------------------------------------------------------------------------------------------------------
		# ------------------------------------------------------------------------------------------------------------------------------
		self.pixelsize = cellarea()	 # [m^2]
		self.pixelLength = celllength()
		self.Slope = slope(self.DEM)  # [dec %] Range 0 - 1 (else check DEM resolution)
		self.PI = scalar(3.141592653)
		self.slope_degr = scalar(atan(self.Slope)) * 180. / self.PI
		self.SlopeLengthMin = scalar(100.)
		self.SlopeLength = scalar(slopelength(self.LDD, 1))
		self.SlopeAngle = scalar(cos(self.Slope))
		self.SlopeLengthEffective = ifthenelse(self.SlopeAngle == 0, 0, scalar(self.SlopeLength / self.SlopeAngle))
		self.report(self.Slope,"slope")

		self.ldd_endpoints = ifthenelse(upstream(self.LDD, self.scalar_map) == 0, nominal(1), 0)
		self.pit_cell = ifthenelse(self.LDD == ldd(5), boolean(1), boolean(0))	# Identify pits (true)
		self.pit_cell_scalar = scalar(self.pit_cell) # convert to scalar for windowtotal below
		self.CentrePit = ifthenelse(pcrand(self.pit_cell_scalar == 0, windowtotal(self.pit_cell_scalar, 3 * self.pixelLength) == 8), nominal(1), 0)	 # identify pits surrounded by other pixels (not on catchment margin)
		self.Outflows = ifthenelse(pcrand(self.pit_cell_scalar == 0, windowtotal(self.pit_cell_scalar, 3 * self.pixelLength) != 8), nominal(1), 0)

		# ------ Lake-related  ---------------------------------------------------------------------------------------------------------
		self.LakeCatchment = subcatchment(self.LDD, self.Lakes)	 # Catchment area feeding into lake(s)
		self.LakeLDD = lddmask(self.LDD, self.LakeCatchment)  # Local drain direction map for area feeding into the lake
		self.NoLakeCatch = scalar(self.bool_map) - scalar(self.LakeCatchment)  # Rest of catchment, not feeding into lake
		self.LakeArea = areaarea(self.Lakes)  # [m^2]  Area of lakes and not-lakes

		# ------------------------------------------------------------------------------------------------------------------------------
		# ------ Constants (generic rates and initialisation of stocks) ----------------------------------------------------
		# ------------------------------------------------------------------------------------------------------------------------------
		# ------ Meteo ------------------------------------------------------------------------------------------------------------------------
		self.k_diff = scalar(0.72)	# []
		self.k_dirblack = scalar(0.6)
		self.k_global = scalar(0.54)  # [] Corresponds to k_dirtotal in WOFOST

		# ------ Soil and water related constants ------------------------------------------------------------------------------------------------
		for h in range(self.n_hor):
			self.soil_temp[h] = ifthenelse(self.top_soil[h] == 1, scalar(20), 15)
			self.temp_lim[h] = scalar(1)
			self.wat_lim[h] = scalar(1)
			self.k_soil_litter_met[h] = 0.005
			self.n_min_imm[h] = scalar(0)
			self.n_min_imm_cm[h] = scalar(0)
			self.p_minimm[h] = scalar(0)
			self.k_min[h] = scalar(0)
			self.p_soil_stable[h] = ifthenelse(self.top_soil[h] == 1, scalar(0.5), 1)
			self.alox[h] = ifthenelse(self.top_soil[h] == 1, scalar(0.01), 0.05)	# [] oxalate extractable Al in kg/kg soil

			self.infiltration_pr = scalar(0)
			self.lateral[h] = self.scalar_map * 0
			self.perco[h] = self.scalar_map * 0
			self.perco_cm[h] = scalar(0)
			self.capill[h] = self.scalar_map * 0
			self.capill_cm[h] = self.scalar_map * 0
			self.lat_out_ldd_cm[h] = self.scalar_map * 0
			self.overflow[h] = scalar(0)  # [mm] # Saturation overflow

			self.leach_vert_out_n[h] = scalar(0)
			self.leach_vert_out_n_cm[h] = scalar(0)
			self.leach_lat_out_n_cm[h] = scalar(0)
			self.leach_lat_in_n[h] = scalar(0)
			self.leach_lat_in_n_cm[h] = scalar(0)
			self.leach_vert_out_p_cm[h] = scalar(0)

			#------------------------------------------------
			# GC== LeachA initialisation
			#------------------------------------------------
			self.theta_mobile_ini[h] = self.scalar_map * 0
			self.theta_mobile[h] = self.scalar_map * 0
			self.theta_immob[h] = self.scalar_map * 0
			self.theta_immob_ini[h] = self.scalar_map * 0
			self.immob_vol[h] = self.scalar_map * 0
			self.percolation[h] = self.scalar_map * 0
			self.n_percolation_day[h] = self.scalar_map * 0
			self.k_percolation_day[h] = self.scalar_map * 0
			self.p_percolation_day[h] = self.scalar_map * 0
			self.capill_prel[h] = self.scalar_map * 0
			self.moist_tens[h] = self.scalar_map * 0
			self.psi[h] = self.scalar_map * 0
			self.n_soil_solute_conc_mobile[h] = self.scalar_map * 0
			self.n_soil_solute_conc_immob[h] = self.scalar_map * 0

			self.nitrification_modifier = scalar(1) # []
			self.n_soil_solute_tot_pr = scalar(0)	# [Mg/ha]
			self.n_soil_solute_tot[h] = scalar(0)	# [Mg/ha]
			self.n_soil_solute_av_pr = scalar(0)	# [Mg/ha]
			self.n_soil_solute_sorb_pr = scalar(0)	# [Mg/ha]
			self.n_soil_solute_lateral_in_day_pr = scalar(0)	# [Mg/ha]
			self.n_soil_solute_lateral_out_day_pr = scalar(0)	# [Mg/ha]
			self.n_soil_solute_conc_sat[h] = scalar(320000)		# [mg/L] chemical concentration at which saturation and hence precipitation occurs -31~34% (w/w) at 25oC, some give ~470g NH3 gas/kg water
			self.n_soil_solute_sorb[h] = scalar(0) # [Mg/ha]
			self.n_soil_solute_prec[h] = scalar(0) # [Mg/ha]
			self.k_soil_solute_tot[h] = scalar(0)	# [Mg/ha]
			self.k_soil_solute_conc_sat[h] = scalar(320000)		# [mg/L] chemical concentration at which saturation and hence precipitation occurs 
			self.k_soil_solute_sorb[h] = scalar(0) # [Mg/ha]
			self.k_soil_solute_prec[h] = scalar(0) # [Mg/ha]
			self.p_soil_solute_tot[h] = scalar(0)	# [Mg/ha]
			self.p_soil_solute_conc_sat[h] = scalar(320000)		# [mg/L] chemical concentration at which saturation and hence precipitation occurs 
			self.p_soil_solute_sorb[h] = scalar(0) # [Mg/ha]
			self.p_soil_solute_prec[h] = scalar(0) # [Mg/ha]

			self.leach_vert_out_p[h] = scalar(0)
			self.leach_vert_out_k[h] = scalar(0)
			self.leach_vert_out_k_cm[h] = scalar(0)
			self.leach_lat_in_k[h] = scalar(0)
			self.leach_lat_out_k[h] = scalar(0)
			self.leach_vert_out_k_cm[h] = scalar(0)
			self.leach_vert_out_n_cm[h] = scalar(0)
			self.leach_lat_out_n_cm[h] = scalar(0)
			self.leach_lat_in_n_cm[h] = scalar(0)

			self.n_soil_solute_con_leach[h] = self.scalar_map * 0
			self.n_soil_solute_conc_mobile[h] = scalar(0)
			self.k_soil_solute_con_leach[h] = self.scalar_map * 0
			self.k_soil_solute_conc_mobile[h] = scalar(0)
			self.p_soil_solute_con_leach[h] = self.scalar_map * 0
			self.p_soil_solute_conc_mobile[h] = scalar(0)
			self.p_soil_stable[h] = ifthenelse(self.top_soil[h] == 1, scalar(0.5), 1)
			self.p_soil_solute_tot[h] = scalar(0)
			#------------------------------------------------
			# GC== LeachA initialisation end
			#------------------------------------------------

			self.entrain_coeff[h] = ifthenelse(self.top_soil[h] == 1, scalar(26), 8)  # [Mg soil / mm rain / ha] Entrainment coefficient, erosive force of flow in Wanulcas 0.002 [Mg soil mm - 1 m - 2]
			self.soil_loss[h] = scalar(0)
			self.sed_av_n_pix[h] = scalar(0)
			self.sed_av_p_pix[h] = scalar(0)
			self.sed_av_k_pix[h] = scalar(0)
			self.erod_pix_act_c[h] = scalar(0)
			self.erod_pix_slow_c[h] = scalar(0)
			self.erod_pix_pass_c[h] = scalar(0)
			self.dWDrt_t[h] = self.scalar_map * (0)

		# ------ Hydrological constants ------------------------------------------------------------------------------------------------
		self.pond_vol = scalar(2)  # Maximum ponding volume [mm]
		self.alpha_infilt = scalar(0.85)  # [] Constant referring to texture
		self.horton_days_cm = scalar(0)
		self.infiltration_days_cm = scalar(0)
		self.deep_inf_days_cm = scalar(0)
		self.evap_cm = scalar(0)
		self.et_cm = scalar(0)
		self.runoff_ldd_mm_days_cm = scalar(0)
		self.runon_ldd_mm_days_cm = scalar(0)
		self.bare_soil_evap_prel[h] =self.scalar_map * (0)
		self.surf_lit_dm_t = scalar(0)
		self.plant_up_wat_pr_t_cm = 0

		# ------ Erosion / depo ---------------------------------------------------------------------------------------------
		self.sed_conc_thresh = scalar(0.1)	# [Mg/m^3] Yu, Soil Sci. Soc. Am. J. 67:251 to 257 (2003) gives 100kg/m^3 for 10% slope.
		self.sed_load_land_cm = scalar(0)
		self.depo_cm = scalar(0)
		self.EnrichmentFactor_N = scalar(1.9)
		self.EnrichmentFactor_P = scalar(1)
		self.EnrichmentFactor_K = scalar(1)
		self.soil_loss_cm = scalar(0)
		self.soil_loss_cm_Mgha = scalar(0)
		self.runon_depo_n = scalar(0)
		self.runon_depo_p = scalar(0)
		self.runon_depo_k = scalar(0)

		# ------ Management related constants ------------------------------------------------------------------------------------------
		# ------ Ploughing -------------------------------------------------------------------------------------------------------------
		self.PloughEffect = 0
		self.plough_span = 0
		self.plough_erodibility = 0

		# ------ Burning ---------------------------------------------------------------------------------------------------------------
		self.N_Burn2Ash = scalar(0.025)	 # []
		self.P_Burn2Ash = scalar(0.222)	 # []
		self.K_Burn2Ash = scalar(0.497)	 # []
		self.ash_N = scalar(0)
		self.N_Ash_Cum = scalar(0)
		self.ash_p = scalar(0)
		self.ash_K = scalar(0)
		self.N_to_air = scalar(0)
		self.p_to_air = scalar(0)
		self.K_to_air = scalar(0)
		self.N2Air_Cum = scalar(0)
		self.P2Air_Cum = scalar(0)
		self.K2Air_Cum = scalar(0)

		# ------ Fertiliser and manure application -------------------------------------------------------------------------------------
		self.fert_min_app1_N_t = scalar(0)
		self.fert_min_app2_N_t = scalar(0)
		self.fert_min_app3_N_t = scalar(0)
		self.fert_min_app4_N_t = scalar(0)
		self.fert_min_app5_N_t = scalar(0)
		self.fert_min_app6_N_t = scalar(0)
		self.fert_min_app1_P_t = scalar(0)
		self.fert_min_app2_P_t = scalar(0)
		self.fert_min_app3_P_t = scalar(0)
		self.fert_min_app4_P_t = scalar(0)
		self.fert_min_app5_P_t = scalar(0)
		self.fert_min_app6_P_t = scalar(0)
		self.fert_min_app1_K_t = scalar(0)
		self.fert_min_app2_K_t = scalar(0)
		self.fert_min_app3_K_t = scalar(0)
		self.fert_min_app4_K_t = scalar(0)
		self.fert_min_app5_K_t = scalar(0)
		self.fert_min_app6_K_t = scalar(0)
		self.N_Fert_Cum = scalar(0)
		self.P_Fert_Cum = scalar(0)
		self.K_Fert_Cum = scalar(0)

		self.Q10 = scalar(1.8)	# []

		# ------ Plant-related constants -----------------------------------------------------------------------------------------------
		self.rootExtFact = scalar(0.1)
		self.y0FineRoots = scalar(0.01)
		self.coeffFineRoots = scalar(0.4)
		self.expoFineRoots = scalar(0.5)
		self.rootTortuosity = scalar(1.5)
		self.N_Exported_Cum = scalar(0)
		self.P_Exported_Cum = scalar(0)
		self.K_Exported_Cum = scalar(0)
	
		# ------ SOM section  ----------------------------------------------------------------------------------------------------------
		self.act_c_dep = scalar(0)
		self.slow_c_dep = scalar(0)
		self.pass_c_dep = scalar(0)
		self.co2_c_pr_cm = scalar(0)
		self.PBC_N = scalar(0.66) # [Mg/MgCT] BSA-N protein binding capacity - temporary for calibration - GUI input
		self.PBC_N_efficency = scalar(0.8) # [] not all CT is active/in close proxy to protein - temporary for calibration - GUI input

		# ------------------------------------------------------------------------------------------------------------------------------
		# ------ Values read from look-up tables  --------------------------------------------------------------------------------------
		# ------------------------------------------------------------------------------------------------------------------------------
		# ------ Read in look-up tables	----------------------------------------------------------------------------------------------
		self.read_in_soil_lut(h)
		# ------ Run pedotransfer functions ------------------------------------------------------------------------------------------
		self.runSPAW(h)
		print("Initialising SPAW")
		
		for h in range(self.n_hor):
			# ------ Soil and hydro variables derived from lut and SPAW -----------------------------------------------------------------
			self.c_som[h] = self.soc[h] * self.thickness[h] * self.bd[h]	 # [Mg/ha] =	[%] * [cm] * [Mg/m^3]
			# self.report(self.c_som[h], "csom{}".format(h + 1))
			self.P_sorp_clay[h] = self.clay[h]	 # []  Placeholder for coefficient for clay contents
			self.P_sorp_alox[h] = self.alox[h]	# [] Placeholder for sorption factor
			self.P_desorp_scaling = scalar(0.00015)	 # 0.00005 # []
			self.leachate_conc_p = scalar(0.01)	# [mg/L]
			self.p_min[h] = 0.01 / self.bd[h] * (self.thickness[h] / 100) # threshold for leaching and other processes
			
			# ------ Net capillary drive ---------------------------------------------------------------------------------------------------
			self.net_capill[h] = ifthenelse(1 + 3 * self.lambd[h] == 0, 0,
			101.2 * self.psiE[h] * (2 + 3. * self.lambd[h]) / (1 + 3. * self.lambd[h])) # [mm] 101.2 is conversion from [kPa] to [mm] head
			# self.report(self.net_capill[h], "capn{}".format(h + 1))

			# ------ Soil evaporation, first approximation ---------------------------------------------------------------------------------
			self.evap = self.scalar_map * 1.
			self.soil_evap[h] = self.scalar_map * 1.
			self.bare_soil_evap_prel[h] = self.scalar_map * 1.

			# ------ Derived leaching variables (adopted from Suprayogo et al 2002) ---------------------------------------------------------
			self.NO3_in_N_conc[h] = ifthenelse(pcrand(self.NO3_in_N_conc[h] > 0, self.NO3_in_N_conc[h] <= 1), self.NO3_in_N_conc[h], min(0.9, max(0.1, self.nitrification_modifier * (0.15 + 1 - 1 / ln(self.ph[h] + 1)))))	# [dimensionless proportion] decreasing NO3 proportion in mineral N in acid soils due to less nitrification
			self.ads_coeff_NO3[h] = ifthenelse(pcrand(self.ads_coeff_NO3[h] > 0, self.ads_coeff_NO3[h] <= 1), self.ads_coeff_NO3[h], (max(0, 0.76 - 0.14 * self.ph[h]) + (0.002 * self.clay[h] * 100)))  # Changed min to max, otherwise negative values; [L/kg]
			self.ads_coeff_NH4[h] = ifthenelse(pcrand(self.ads_coeff_NH4[h] > 0, self.ads_coeff_NH4[h] <= 5), self.ads_coeff_NH4[h], 0.18 * self.ph[h] + 0.02 * (0.7 - self.sand[h]) * 100 + 0.01 * self.clay[h] * 100 + self.soc[h])	# [L/kg]

			# GC LeachA variables definition
			self.ads_coeff_N[h] = max(0, (-1) * self.tpv_rel[h] + ((self.ads_coeff_NO3[h] + self.tpv_rel[h]) * (self.ads_coeff_NH4[h] + self.tpv_rel[h])) /
			(self.ads_coeff_NO3[h] + self.NO3_in_N_conc[h] * (self.ads_coeff_NH4[h] - self.ads_coeff_NO3[h]) + self.tpv_rel[h])) #	[L/kg]
			self.ads_coeff_K[h] = ifthenelse(pcrand(self.ads_coeff_K[h] > 0, self.ads_coeff_K[h] <= 10), self.ads_coeff_K[h], 2.0 * self.ads_coeff_NH4[h]) 	# [L/kg] estimate as K ion is smaller than NH4
			self.ads_coeff_P[h] = max(0.1,(-0.05 * self.ph[h] + 0.06 * (1 - self.sand[h]) * 100 + 0.16 * self.soc[h]) * (1 + self.p_sorp[h]))  # [cm3/g] adopted from NH4 from Suprayogo et al 2002
			self.p_soil_stable[h] = self.p_soil_solute_tot[h] * self.p_sorp[h] * ifthenelse(self.ph[h] < 6, 7 - self.ph[h], max(1, self.ph[h] - 6.5)) * (1 - self.sand[h])  # [Mg/ha]
			self.report(self.nitrification_modifier,"NO3mo1")
			self.report(self.NO3_in_N_conc[h], "NNO3{}".format(h + 1))
			self.report(self.ads_coeff_NO3[h], "adcoNo{}".format(h + 1))
			self.report(self.ads_coeff_NH4[h], "adcoNh{}".format(h + 1))
			self.report(self.ads_coeff_K[h], "adcoK{}".format(h + 1))
			self.report(self.ads_coeff_N[h], "adcoN{}".format(h + 1))
			#self.report(self.ads_coeff_K[h], "adcoK{}".format(h + 1))
			# GC LeachA End variables definition

			# ------ Erosion ---------------------------------------------------------------------------------------------------------------
			self.thickness_after_erosion[h] = self.thickness[h]
	# only for testing:
			self.infiltration_c[0] = scalar(0)

		# Hook for erosion module, after erosion initialisation
		for module in self.modules:
			if callable(getattr(module, 'erodepInitial', None)):
				module.erodepInitial(self)

		# ------ Define land cover loop ------------------------------------------------------------------------------------------------
		# Define two land use maps, self.LandCover for Sole cropping (SC) and self.LC_Intercropped for intercropping (IC)
		# Values from lut will be assigned to either land use map in two rounds if intercropping is switched on
		# Check whether intercropping option has been ticked in the GUI Plantation tab for any LU
		self.IC_YesNoList = np.genfromtxt(r'plantation.lut', dtype=int, skip_header=True, usecols=5)
		self.sum_IC_YesNoList = sum(self.IC_YesNoList)
		if self.sum_IC_YesNoList > 0:
			self.IntercropModuleOn = 1
		else:
			self.IntercropModuleOn = 0

		# In sole cropping (SC) mode we iterate over the intercrop loop once, in IC mode twice
		if self.IntercropModuleOn == 0:
			self.IC_rounds = 1
		else:
			self.IC_rounds = 2

		# First round is SC, second round IC
		SC = 0
		IC = 1

		# Define land cover maps for both intercrop rounds
		self.intercropped_plot = boolean(lookupscalar(self.PlantationLUT, 5, self.LandCover))
		self.LC_Intercropped = ifthenelse(self.intercropped_plot, nominal(lookupscalar(self.PlantationLUT, 6, self.LandCover)), 0)
		self.LandCoverList[SC] = self.LandCover
		self.LandCoverList[IC] = ifthenelse(self.intercropped_plot, self.LC_Intercropped, 0)
		
		# Initialise variables for both rounds Sole Crop [SC] and Intercrop [IC]
		for LC in range(self.IC_rounds):
			# self.RotationMember[LC] = self.LandCoverList[LC]
			self.Crop[LC] = self.LandCoverList[LC]

			# ------ Read in look-up variables used only in the initial section	 -----------------------------------------------------------
			# ------ Management tab ----------------------------------------------------------------------------------------------------
			self.PlantingDay1[LC] = lookupscalar(self.ManagementLUT, 13, self.LandCoverList[LC])
			self.PlantingDay2[LC] = lookupscalar(self.ManagementLUT, 14, self.LandCoverList[LC])

			self.D[LC] = 0
			self.cut_perennial_this_term[LC] = 0
			self.PresVeg[LC] = boolean(lookupscalar(self.ManagementLUT, 2, self.Crop[LC]))
			self.PlantPlant[LC] = boolean(0)

			# ------ Rubber tab --------------------------------------------------------------------------------------------------------
			self.LatexTapping_cum[LC] = scalar(0)
			self.LatexTapping_yearly[LC] = scalar(0)
			
			# ------- Weed tab ---------------------------------------------------------------------------------------------------------
			self.LAIWeedun[LC] = scalar(0)
			self.LAIWeedop[LC] = scalar(0)
			self.LAIWeed[LC] = scalar(0)
			
			# ------- Physiological stress tab -----------------------------------------------------------------------------------------
			self.NPK_Const[LC] = scalar(1)
			#self.SLA[LC] = scalar(10)
			self.SLA[LC] = scalar(1)
			# ------ Land cover tab ----------------------------------------------------------------------------------------------------
			self.NFix_Cum[LC] = scalar(0)
		
			# ------ Present vegetation tab --------------------------------------------------------------------------------------------
			# For non-present vegetation, these are 0
			self.W[LC] = lookupscalar(self.SuccessionLUT, 2, self.Crop[LC])  # [Mg/ha]
			self.veg_per[LC] = ifthenelse(pcror(self.W[LC] > 0., self.PlantPlant[LC]), boolean(True), False)
			self.w_rt_pl[LC] = lookupscalar(self.SuccessionLUT, 3, self.Crop[LC])	# [Mg/ha]
			self.w_lv[LC] = lookupscalar(self.SuccessionLUT, 4, self.Crop[LC])	# [Mg/ha]
			self.w_so[LC] = scalar(0)
			self.w_st[LC] = max(0, self.W[LC] - self.w_rt_pl[LC] - self.w_lv[LC] - self.w_so[LC])	 # [Mg/ha]
			self.agb[LC] = self.w_lv[LC] + self.w_st[LC] + self.w_so[LC]
			self.Wreserves[LC] = ifthenelse(self.PresVeg[LC], lookupscalar(self.SuccessionLUT, 6, self.Crop[LC]), 0)
			self.Wreserves_ini[LC] = self.Wreserves[LC]

			# Define separate crown ini for pres veg and new planting because of pruning
			# self.crown_rad_ini[LC] = ifthenelse(self.PresVeg[LC],
			self.crown_rad_ini_pv[LC] = ifthenelse(self.PresVeg[LC],
			lookupscalar(self.SuccessionLUT, 7, self.Crop[LC]), 0) # [m]
			self.crown_rad_ini[LC] = lookupscalar(self.CanopyStructureLUT, 5, self.Crop[LC]) # [m]
			self.rootSysDepthMax[LC] = min(self.thickness_pr, lookupscalar(self.LandcoverLUT, 3, self.Crop[LC]))	# [cm] Maximum species-specific rooting depth
			self.rt_sys_depth_pl[LC] = ifthenelse(self.PresVeg[LC],
			min(lookupscalar(self.SuccessionLUT, 8, self.Crop[LC]) * 100, self.rootSysDepthMax[LC]), 0) # [cm/plant]
			# self.report(self.rt_sys_depth_pl[SC],"rdSCpv")
			self.PlantAge[LC] = ifthenelse(self.PresVeg[LC], lookupscalar(self.SuccessionLUT, 9, self.Crop[LC]), scalar(0)) # [days] plant age of present vegetation
			self.PlantAge[LC] = ifthenelse(pcrand(self.PresVeg[LC], self.PlantAge[LC] == 0), max(2, self.W[SC] * 100), self.PlantAge[LC])  # [days] For present vegetation, this is very rough estimate

			self.dWlv[LC] = scalar(0)

			self.Tcum[LC] = scalar(0)	# [degreedays]
			self.Tcum_before[LC] = self.Tcum[LC] # [degreedays]
			self.germination[LC] = boolean(0)
			self.PlantDeath[LC] = boolean(0)
			# Counter for reallocation after pruning / grazing
			self.reallocate_count[LC] = self.scalar_map * 0
			# Maximum duration of reallocation period after pruning or grazing
			self.reall_count_max[LC] = 20. # [days]
			# Reference leaf weight the day before pruning
			self.Wlv_ref[LC] = self.scalar_map * 0
			self.reserve_remob_delay_count[LC] = self.scalar_map * 0

			# ------ Grassland tab	----------------------------------------------------------------------------------------------------
			self.MaintRespCoeffStem_dormant[LC] = 0.00002	# instead of drought resistance-dependent stem respiration coeff during dormancy, hard coded dormancy stem respiration coeff = minimum coeff GUI * 2 
			self.DormancyFactor[LC] = scalar(0)		# []
			self.DormancyFactor_prev[LC] = self.DormancyFactor[LC] # []
			self.DormancyCount[LC] = scalar(0)		# []

		for LC in range(self.IC_rounds):
			# ------ Read in look-up tables	----------------------------------------------------------------------------------------------
			self.read_in_lc_lut(LC)
		# For the lusom and litter luts, the loops are already in the function, so we don't need to iterate over LC, h here
		# This function is read only once, on day one
		self.read_in_lusom_litterini_lut(h, LC)

		# ------ Derived LC-related variables --------------------------------------------------------------------------------------------
		for LC in range(self.IC_rounds):

			self.TDmaxCheck = ifthenelse(self.TDmax2[LC] - self.TDmax1[LC] < 0, boolean(1), boolean(0))
			if mapmaximum(scalar(self.TDmaxCheck)) > 0:
				self.call_back_function("Tmax2 must be >= Toptlow")
			# Maintenance respiration [kgCO2/day/ha]. Average only in initial; later each coefficient is multiplied with w_lv and w_st, resp.
			self.MaintRespCoeff[LC] = (self.MaintRespCoeffStem[LC] + self.MaintRespCoeffLeaves[LC]) / 2.	

			# Necessary to initialise these here for herd_movement module
			# LAIini_plot - 0.5 = 50% of seed for leave formation , 0.68 conversion efficiency of seed-DM to leaf  
			self.w_lv_ini[LC] = 0.5 * 0.68 * self.thousand_seed_weight[LC] / 1000000. * self.plant_dens[LC]  # [Mg/ha]
			self.LAIini[LC] = self.w_lv_ini[LC] * self.SLA_P1[LC] / 10 # []; Mg/ha * [m2 / kg]/10 = [] note: here SLA is still in m2/kg
			
			self.w_rt_pl_ini[LC] = 0.5 * 0.68 * self.thousand_seed_weight[LC] / 1000000. * self.plant_dens[LC]  # [Mg/ha]

			self.ReserveCrit[LC] = ifthenelse(self.veg_per[LC] == False, 0,\
			ifthenelse(self.PresVeg[LC], 10 * self.LAIini[LC] / self.SLA_P1[LC],\
			0.1 * self.thousand_seed_weight[LC] / 1000000. * self.plant_dens[LC]))	# [Mg / ha]

			# ------ Canopy cover  -----------------------------------------------------------------------------------------------------
			# Adjusting crown radius to high density planting where CRini > RDistance or RDistandWithin
			self.CrownCoverAreaMax[LC] = ifthenelse(pcrand(self.RowDistanceWithin[LC] >= self.CrownRadiusMax[LC] * 2,
			self.RowDistance[LC] >= self.CrownRadiusMax[LC] * 2), (self.CrownRadiusMax[LC]) ** 2 * self.PI * self.plant_dens[LC],
			ifthenelse(self.RowDistance[LC] > (self.CrownRadiusMax[LC] * 2), self.CrownRadiusMax[LC] * 2,
			self.RowDistance[LC]) * ifthenelse(self.RowDistanceWithin[LC] > (self.CrownRadiusMax[LC] * 2),
			self.CrownRadiusMax[LC] * 2, self.RowDistanceWithin[LC]) * self.PI * self.plant_dens[LC])	# [m^2 / ha]
			# Restricting to CrownRadiusMax 
			self.CrownRadiusMaxEff[LC] = min(self.CrownRadiusMax[LC], sqrt(self.CrownCoverAreaMax[LC] / (self.plant_dens[LC] * self.PI)))	 # [m] 

			# Overwrites GUI value if max effective radius is smaller
			self.CrownRadius[LC] = ifthenelse(self.PresVeg[LC],\
			min(self.CrownRadiusMaxEff[LC], self.crown_rad_ini_pv[LC]), self.crown_rad_ini[LC])	 # [m]
			self.CrownCoverAreaFraction[LC] = min(1, (self.plant_dens[LC] * self.CrownRadius[LC] ** 2 * self.PI) / 10000)	 # [] 

			# ------ Planting distances and ground cover  ------------------------------------------------------------------------------
			# Overlap between canopies (height of circle segment)
			self.crown_overlap_rows[LC] = max(0, self.CrownRadius[LC]\
			- 0.5 * self.RowDistance[LC])	# [m]
			
			self.crown_overlap_line[LC] = max(0, self.CrownRadius[LC]\
			- 0.5 * self.RowDistanceWithin[LC])	 # [m]
			
			# Centre angle to calculate circle segment area
			self.alphaRows[LC] = ifthenelse(self.CrownRadius[LC] == 0, 0,\
			2 * scalar(acos(1 - self.crown_overlap_rows[LC] / self.CrownRadius[LC])))	# [rad]
			
			self.alphaLine[LC] = ifthenelse(self.CrownRadius[LC] == 0, 0,\
			2 * scalar(acos(1 - self.crown_overlap_line[LC] / self.CrownRadius[LC])))	# [rad]

			# Segment area of overlaps
			self.crown_overlap_seg_area_rows[LC] = ifthenelse(pcror(self.CrownRadius[LC] == scalar(0), self.veg_per[LC] == boolean(0)), 0,
			ifthenelse(self.alphaRows[LC] - sin(self.alphaRows[LC]) == 0, 0,
			min((self.PI * self.CrownRadius[LC] ** 2), (self.CrownRadius[LC] ** 2) / 2. * (self.alphaRows[LC] - sin(self.alphaRows[LC])))))	 # [m^2]

			self.crown_overlap_seg_area_line[LC] = ifthenelse(pcror(self.CrownRadius[LC] == scalar(0), self.veg_per[LC] == boolean(0)), 0,
			ifthenelse(self.alphaLine[LC] - sin(self.alphaLine[LC]) == 0, 0,
			min((self.PI * self.CrownRadius[LC] ** 2), (self.CrownRadius[LC] ** 2) / 2. * (self.alphaLine[LC] - sin(self.alphaLine[LC])))))	 # [m^2]

			# Calculate area covered by canopies of one species (underestimates cover where circle segments are subtracted in both directions)
			self.canopy_cover[LC] = min(1, ifthenelse(self.CrownRadius[LC] == 0, 0,
			ifthenelse(0.5 * sqrt(self.RowDistance[LC] ** 2\
			+ self.RowDistanceWithin[LC] ** 2) > self.CrownRadius[LC],
			(self.PI * self.CrownRadius[LC] ** 2 - 2 * self.crown_overlap_seg_area_rows[LC]\
			- 2 * self.crown_overlap_seg_area_line[LC]) / (self.RowDistance[LC] * self.RowDistanceWithin[LC]), 1)))	 # [sqm/sqm]

			self.lai_plot[LC] = ifthenelse(self.PresVeg[LC],
			self.w_lv[LC] * ((self.SLA_P1[LC] / 10. + self.SLA_P2[LC] / 10.) / 2.), 0)
			self.lai_plant[LC] = ifthenelse(self.canopy_cover[LC] > 0, self.lai_plot[LC] / self.canopy_cover[LC], 0) # []

			self.SLAaverage[LC] = ifthenelse(pcrand(self.veg_per[LC], self.w_lv[LC] > 0),
			max(self.lai_plot[LC] / self.w_lv[LC], 0.1 * self.SLA_P2[LC]), 0)	# [ha/Mg]

			if self.IntercropModuleOn == 1:
				if LC == IC:
	
					# Calculate width of rectangular block of SpB in between two rows of SpA (note: Block B width depends on radius and is thus dynamic)
					self.widthSpBZone = self.RowDistance[SC] - 2 * self.interSpeciesDist + 2 * self.CrownRadius[IC]	 # [m]
					# Calculate area in block B that is not under canopies of SpA: Area of block B - canopy segment SpA covering block B * number of SpA in a row * number of SpA rows per ha
					self.unshadedAreaBySpA = max(0, (self.widthSpBZone * 100. - 2. * self.crown_overlap_seg_area_rows[SC] * (100. / self.RowDistanceWithin[SC])) * (100. / self.RowDistance[SC]) / 10000.)	# [(m - m^2/m)/m] = []

					# Cover of SpB in the area not shaded by SpA
					self.canopyCover_SpB_unshaded = min(1, self.canopy_cover[IC] * self.unshadedAreaBySpA) # []

			# ------ Biomass -----------------------------------------------------------------------------------------------------------
			# Dead part of fruits, so far always zero, but linkages prepared
			self.dWDso[LC] = scalar(0)
			
			# Stem biomass
			self.WstPlant[LC] = self.w_st[LC] / self.plant_dens[LC]	 # [Mg/plant]
			
			# Tree branch biomass estimated from canopy shape
			self.WbrPlant[LC] = self.WstPlant[LC] * 0.3 * self.CrownShape[LC]  # [Mg/plant]
			
			# Tree trunk biomass
			self.WtrPlant[LC] = self.WstPlant[LC] - self.WbrPlant[LC]  # [Mg/plant]
			
			# Tree diameter at breast height.  Allometry: a + b = constants,	1000	 converts Mg to kg.
			# Wstem = a * exp(b * self.DBH[LC]}exp(b))
			self.DBH[LC] = ifthenelse(self.w_st[LC] <= 0, 0, max(0.3, exp(ln(self.w_st[LC] * 1000 / self.plant_dens[LC] / self.aStemAllometry[LC]) / self.bStemAllometry[LC])))	 #	[cm]
			
			self.h_crown[LC] = ifthenelse(self.veg_per[LC], self.CrownRadius[LC] / self.CrownShape[LC], scalar(0.000001))	# [m]
			# Height of trunk up to lower canopy bound
			self.HeightTrunk[LC] = ifthenelse(self.DBH[LC] == 0, 0, self.WtrPlant[LC] * 1000 * 1000 / 100. / (((self.DBH[LC] / 2) ** 2 * self.PI + (self.DBH[LC] / 2 * self.TrunkShape[LC]) ** 2 * self.PI) / 2 * self.WoodDensity[LC]))	 # [m]
			self.HeightPlant[LC] = self.h_crown[LC] + self.HeightTrunk[LC]	# [m]
			self.rh_ratio_crown[LC] = ifthenelse(self.h_crown[LC] == 0, 1, self.CrownRadius[LC] / self.h_crown[LC])
			self.n_plant_av_pr[LC] = scalar(0)
			self.p_plant_av_pr[LC] = scalar(0)
			self.k_plant_av_pr[LC] = scalar(0)

			# GC== cumulativve uptake
			self.plant_up_wat_pr_cm[LC] = scalar(0)
			self.n_plant_up_pr_cm[LC] = scalar(0)
			self.p_plant_up_pr_cm[LC] = scalar(0)
			self.k_plant_up_pr_cm[LC] = scalar(0)

			# Only first approximations
			self.n_demand[LC] = self.n_plant_av_pr[LC]
			self.p_demand[LC] = self.p_plant_av_pr[LC]
			self.k_demand[LC] = self.k_plant_av_pr[LC]
			self.Wreserves_rel_status[LC] = scalar(1)  # first approx.

			self.setback_devstage[LC] = boolean(0)

			self.YieldCum[LC] = scalar(0)
			self.FirstYield[LC] = scalar(0)
			self.SecondYield[LC] = scalar(0)
			self.monthly_yieldCum[LC] = scalar(0)
			self.litter_input_dm_lv_cum[LC] = scalar(0)
			self.litter_input_dm_st_cum[LC] = scalar(0)
			self.NFix[LC] = scalar(0)
			self.surf_lit_met_prot_c[LC] = scalar(0)
			self.surf_lit_met_prot_n[LC] = scalar(0)
			self.constr_wat_cum[LC] = scalar(0) 
			self.constr_n_cum[LC] = scalar(0) 
			self.constr_p_cum[LC] = scalar(0) 
			self.constr_k_cum[LC] = scalar(0) 

		# --------------------------------------------------------------------------------------------------------------------------
		# ------ Root system characteristics ---------------------------------------------------------------------------------------
		# --------------------------------------------------------------------------------------------------------------------------
		# Root systems are cylindrical, characterised by depth, radius and shape. It matters in which horizon roots grow, because resource supply differs.
		# Overall variables, generic for all horizons
		for LC in range(self.IC_rounds):
			# Allocation of root biomass to fine and coarse roots, first approximation
			# assuming that WrtFine / WrtCoarse = Wleaf / Wstem and WrtCoarse = w_rt - WrtFine
			self.w_rtf_pl[LC] = ifthenelse(self.annual[LC], self.w_rt_pl[LC],\
			ifthenelse(self.w_st[LC] == 0, self.w_rt_pl[LC],\
			self.w_rt_pl[LC] * self.w_lv[LC] / (self.w_lv[LC] + self.w_st[LC])))	 # [Mg/ha]
			self.w_rtc_pl[LC] = ifthenelse(self.annual[LC], 0, max(0, self.w_rt_pl[LC] - self.w_rtf_pl[LC]))

			# Genetic root system shape (e.g. tap root, shallow rooting) # [cm / cm]; describes the dimension of the root system cylinder per horizon. Does not imply conical shape per horizon
			self.rt_sys_shape[LC] = self.rt_sys_rad_max[LC] / self.rootSysDepthMax[LC]	# []
			# Volume of individual rootstock
			self.rtf_sys_vol_pl[LC] = self.w_rtf_pl[LC] / self.plant_dens[LC] * self.rt_sys_mass_to_vol[LC]	# [Mg / ha] / [plants / ha] * [m^3 / Mg] = [m^3 / plant]
			# self.rt_sys_depth_pl[LC] = (self.rtf_sys_vol_pl[LC] / (self.PI * self.rt_sys_shape[LC])) ** (1 / 3.) * 100	# [m^3/plant] ** (1/3) * 100 = [cm / plant ]
			self.rt_sys_depth_pl[LC] = ifthenelse(self.PresVeg[LC], self.rt_sys_depth_pl[LC],
			(self.rtf_sys_vol_pl[LC] / (self.PI * self.rt_sys_shape[LC])) ** (1 / 3.) * 100)	# [m^3/plant] ** (1/3) * 100 = [cm / plant ]

			self.plant_up_wat_pr[LC] = 0
			self.wat_av_pr[LC] = 0

			#self.report(self.w_rtf_pl[LC], "wrfp1"+ lc_string(LC))
			#self.report(self.w_rtc_pl[LC], "wrcp1"+ lc_string(LC))
			#self.report(self.w_rt_pl[LC], "wrp1"+ lc_string(LC))
			#self.report(self.rt_sys_shape[LC], "rssh"+ lc_string(LC))
			#self.report(self.rtf_sys_vol_pl[LC], "rsvp"+ lc_string(LC))
			#self.report(self.rt_sys_depth_pl[LC], "rsdp"+ lc_string(LC))

			# Needed here -> reason: builds on sum of [h] 
			self.w_rtf_pl[LC] = 0
			#self.report(self.w_rtf_pl[LC], "wrfp1b"+ lc_string(LC))

		# ------ Variables that are looped over both, soil horizons and LC ---------------------------------------------------------
		for h in range(self.n_hor):
			self.rt_sys_depth[h] = {}
			self.rooted_thickness[h] = {}
			self.rtf_sys_vol[h] = {}
			self.rt_sys_vol[h] = {}
			self.rt_sys_vol_ha[h] = {}
			self.rt_sys_rad[h] = {}
			self.w_rt[h] = {}
			self.w_rtf[h] = {}
			self.w_rtc[h] = {}
			self.wat_av[h] = {}
			self.n_plant_av[h] = {}
			self.p_plant_av[h] = {}
			self.k_plant_av[h] = {}
			self.n_plant_up[h] = {}
			self.p_plant_up[h] = {}
			self.k_plant_up[h] = {}
			self.plant_up_n_t[h] = {}
			self.plant_up_p_t[h] = {}
			self.plant_up_k_t[h] = {}
			self.plant_up_wat[h] = {}
			for LC in range(self.IC_rounds):
				# Vertical extension of root system in this horizon (must not be > horizon thickness)
				self.rt_sys_depth[h][LC] = min(self.thickness[h] , max(0, self.rt_sys_depth_pl[LC] - (self.lower_bound[h] - self.thickness[h])))	 # [cm]
				# Replaced this equation with the one we use later on (that accounts for shape)
				
				self.rtf_sys_vol[h][LC] = ifthenelse(self.rt_sys_depth_pl[LC] == 0, 0,\
				self.rtf_sys_vol_pl[LC] * self.rt_sys_depth[h][LC] / self.rt_sys_depth_pl[LC])	 # [m^3/ individual rootstock]
				self.rt_sys_vol_ha[h][LC] = min(0.7 * self.thickness[h] * 100, self.rtf_sys_vol[h][LC] * self.plant_dens[LC])	# [m^3 / ha]
				
				if h == 0:
					# Root radius at soil surface (can originally be top or subsoil)
					self.rt_sys_rad[h][LC] = min(self.rt_sys_rad_max[LC], self.rt_sys_shape[LC] * self.rt_sys_depth_pl[LC])	 # [cm]
				else:
					# Root radius at boundary of both horizons. Root system is modelled as a half ellipsoid
					# Zu kompliziert und widerspricht Rechnung im dyn. Besser ueber shape berechnen
					self.rt_sys_rad[h][LC] = ifthenelse(self.rt_sys_depth_pl[LC] == 0, 0,\
					self.rt_sys_rad[h-1][LC] * sqrt(1 - self.rt_sys_depth[h][LC] ** 2. / self.rt_sys_depth_pl[LC] ** 2.))	 # [cm]
				if h == 0:
					self.rooted_thickness[h][LC] = min(self.thickness[h], max(self.rt_sys_depth_pl[LC], self.rt_sys_depth_pl[LC] - self.thickness[h]))
				else:
					self.rooted_thickness[h][LC] = min(self.thickness[h], max(0, self.rt_sys_depth_pl[LC] - self.lower_bound[h-1]))

				# Horizon-wise root weight is initialised proportionally to volume; the following are stand level [Mg/ha]
				self.w_rt[h][LC] = ifthenelse(self.rtf_sys_vol_pl[LC] == 0, 0, self.w_rt_pl[LC] * (self.rtf_sys_vol[h][LC] / self.rtf_sys_vol_pl[LC]))	 # [Mg / ha]

				# First approximation, different calculation in dynamic
				self.w_rtf[h][LC] = ifthenelse(self.PresVeg[LC],\
				# min(self.w_rt[h][LC], self.y0FineRoots + self.coeffFineRoots * self.w_rt[h][LC] ** self.expoFineRoots), self.w_rt[h][LC])	 # [Mg/ha]
				min(self.w_rt[h][LC], self.w_rt[h][LC] * self.w_lv[LC] / (self.w_lv[LC] + self.w_st[LC])), self.w_rt[h][LC])	 # [Mg/ha]
				self.w_rtf_pl[LC] = self.w_rtf_pl[LC] + self.w_rtf[h][LC]
				self.w_rtc[h][LC] = max(0, self.w_rt[h][LC] - self.w_rtf[h][LC])

				#self.report(self.w_rtf_pl[LC], "wrfp2"+ lc_string(LC))
				#self.report(self.w_rtc_pl[LC], "wrcp2"+ lc_string(LC))
				#self.report(self.w_rt_pl[LC], "wrp2"+ lc_string(LC))
				#self.report(self.rtf_sys_vol_pl[LC], "rsvp2"+ lc_string(LC))
				#self.report(self.w_rtf[h][LC], "wrf2{}".format(h+1) + lc_string(LC))
				#self.report(self.w_rt[h][LC], "wr2{}".format(h+1) + lc_string(LC))

				# Following two are first approximations (based on previous approach), detailed equations in dynamic
				self.wat_av[h][LC] = self.theta[h] * min(1,\
				(self.rt_sys_depth[h][LC] * self.PI * self.rt_sys_rad[h][LC] ** 2 * self.plant_dens[LC]) / (self.thickness[h] * 100000000))	 # [mm]
				self.wat_av_pr[LC] = self.wat_av_pr[LC] + self.wat_av[h][LC]
		
				# --------------------------------------------------------------------------------------------------------------------------
				# ------ Plant available nutrient stocks, first approx ---------------------------------------------------------------------
				# --------------------------------------------------------------------------------------------------------------------------
				self.n_plant_av[h][LC] = ifthenelse(pcror(self.thickness[h] == scalar(0), self.veg_per[LC] == boolean(0)), scalar(0),
				self.n_soil_av[h] * self.rt_sys_depth[h][LC] / self.thickness[h])	# [Mg/ha]
				self.n_plant_av_pr[LC] = self.n_plant_av_pr[LC] + self.n_plant_av[h][LC]	 # [Mg/ha]
				
				self.p_plant_av[h][LC] = ifthenelse(pcror(self.thickness[h] == scalar(0), self.veg_per[LC] == boolean(0)), scalar(0),
				self.p_soil_av[h] * self.rt_sys_depth[h][LC] / self.thickness[h])	# [Mg/ha]
				self.p_plant_av_pr[LC] = self.p_plant_av_pr[LC] + self.p_plant_av[h][LC]	 # [Mg/ha]
				
				self.k_plant_av[h][LC] = ifthenelse(pcror(self.thickness[h] == scalar(0), self.veg_per[LC] == boolean(0)), scalar(0),
				self.k_soil_av[h] * self.rt_sys_depth[h][LC] / self.thickness[h])	# [Mg/ha]
				self.k_plant_av_pr[LC] = self.k_plant_av_pr[LC] + self.k_plant_av[h][LC]

				self.plant_up_wat[h][LC] = ifthenelse(self.top_soil[h],
				max(0, min(self.wat_av_pr[LC], 3 * (1 - exp(-self.k_global * self.lai_plant[LC])) * self.canopy_cover[LC])), 0)	 # [mm]
				
				self.plant_up_wat_pr[LC] = self.plant_up_wat_pr[LC] + self.plant_up_wat[h][LC]
				
				self.n_plant_up[h][LC] = scalar(0)
				self.p_plant_up[h][LC] = scalar(0)
				self.k_plant_up[h][LC] = scalar(0)
			self.plant_up_n_t[h] = scalar(0)
			self.plant_up_p_t[h] = scalar(0)
			self.plant_up_k_t[h] = scalar(0)

			self.plant_up_wat_pr_cm[LC] = self.plant_up_wat_pr_cm[LC] + self.plant_up_wat_pr[LC]

			#self.report(self.w_rtf_pl[LC], "wrfp2"+ lc_string(LC))

		# --------------------------------------------------------------------------------------------------------------------------
		# ------ SOM section pt 1	  ----------------------------------------------------------------------------------------------
		# --------------------------------------------------------------------------------------------------------------------------
		# ------ Surface litter	----------------------------------------------------------------------------------------------------
		for LC in range(self.IC_rounds):
			self.recol_surf_met_c[LC] = scalar(0)
			self.recol_surf_struc_c[LC] = scalar(0)
			self.burn_surf_met_c[LC] = scalar(0)
			self.burn_surf_struc_c[LC] = scalar(0)
			self.burn_surf_met_n[LC] = scalar(0)
			self.burn_surf_struc_n[LC] = scalar(0)
			self.burn_surf_met_p[LC] = scalar(0)
			self.burn_surf_struc_p[LC] = scalar(0)
			self.burn_surf_k[LC] = scalar(0)
			
			self.surf_lit_c[LC] = self.surf_lit_dm[LC] * 0.42	 # [Mg/ha]
			self.surf_lit_met_share[LC] = ifthenelse(self.surf_lit_n_conc[LC] == 0, 0,
			max(0, min(1, 0.85 - 0.018 * self.surf_lit_lig_conc[LC] / self.surf_lit_n_conc[LC])))	# []

			self.surf_lit_met_c[LC] = self.surf_lit_met_share[LC] * self.surf_lit_c[LC]	# [Mg/ha]
			self.surf_lit_struc_c[LC] = self.surf_lit_c[LC] - self.surf_lit_met_c[LC]	# [Mg/ha]
			# Rev 79 Avoiding division by 0
			# self.surf_lit_struc_n[LC] = self.surf_lit_struc_c[LC] / self.lit_struc_cn	 # [Mg/ha]
			self.surf_lit_struc_n[LC] = ifthenelse(self.lit_struc_cn == 0, 0, self.surf_lit_struc_c[LC] / self.lit_struc_cn)	 # [Mg/ha]
			self.surf_lit_met_n[LC] = max(0.0001, self.surf_lit_n_conc[LC] * self.surf_lit_dm[LC] - self.surf_lit_struc_n[LC])  # [Mg/ha]
			self.surf_lit_met_cn[LC] = ifthenelse(self.surf_lit_met_n[LC] == 0, 25,
			self.surf_lit_met_c[LC] / self.surf_lit_met_n[LC])	# []
			# Rev 76 Adding condensed tannins and protected metabolic C+N
			self.surf_lit_met_prot_c[LC] = scalar(0)	# [Mg/ha]
			self.surf_lit_met_prot_n[LC] = scalar(0)	# [Mg/ha]
			self.surf_lit_met_prot_cn[LC] = scalar(2.6)	# [Mg/ha]
			#self.report(self.surf_lit_met_n[LC], "slmn1" + lc_string(LC))

			# self.surf_lit_struc_p[LC] = self.surf_lit_struc_c[LC] / self.lit_struc_cp	 # [Mg/ha]
			self.surf_lit_struc_p[LC] = ifthenelse(self.lit_struc_cn == 0, 0, self.surf_lit_struc_c[LC] / self.lit_struc_cp)	 # [Mg/ha]
			self.surf_lit_met_p[LC] = max(0, self.surf_lit_p[LC] - self.surf_lit_struc_p[LC])	# [Mg/ha]
			self.surf_lit_met_cp[LC] = ifthenelse(self.surf_lit_met_p[LC] == 0, 500,
			min(500, max(90, self.surf_lit_met_c[LC] / self.surf_lit_met_p[LC])))	# []

		# ------ Soil litter -----------------------------------------------------------------------------------------------------
		for h in range(self.n_hor):
			self.lit_n[h] = {}
			self.lit_c[h] = {}
			self.lit_met_c[h] = {}
			self.lit_met_n[h] = {}
			self.lit_met_prot_c[h] = {}
			self.lit_met_prot_n[h] = {}
			self.lit_metprot2met_c[h] = {}
			self.lit_metprot2met_n[h] = {}
			self.lit_struc_c[h] = {}
			self.lit_struc_n[h] = {}
			self.lit_struc_p[h] = {}
			self.lit_met_p[h] = {}
			self.lit_met_cp[h] = {}
			self.lit_met_share[h] = {}

			for LC in range(self.IC_rounds):
				self.lit_c[h][LC] = self.lit_dm[h][LC] * 0.42	# [Mg/ha]
				self.lit_met_share[h][LC] = ifthenelse(self.lit_n_conc[h][LC] == 0, 0,	
				max(0, min(1, 0.85 - 0.018 * self.lit_lig[h][LC] / self.lit_n_conc[h][LC])))	 # []
				self.lit_n[h][LC] = ifthenelse(self.lit_n_conc[h][LC] == 0, 0,
				self.lit_c[h][LC] / 0.42 * self.lit_n_conc[h][LC])	# [Mg/ha]
				self.lit_met_c[h][LC] = self.lit_c[h][LC] * self.lit_met_share[h][LC]	# [Mg/ha]
				self.lit_struc_c[h][LC] = max(0, self.lit_c[h][LC] - self.lit_met_c[h][LC])	# [Mg/ha]
				# self.lit_struc_n[h][LC] = self.lit_struc_c[h][LC] / self.lit_struc_cn	 # [Mg/ha]
				self.lit_struc_n[h][LC] = ifthenelse(self.lit_struc_cn == 0, 0, self.lit_struc_c[h][LC] / self.lit_struc_cn)	 # [Mg/ha]
				self.lit_met_n[h][LC] = max(0, self.lit_n[h][LC] - self.lit_struc_n[h][LC])	# [Mg/ha]
				self.lit_met_prot_c[h][LC] = scalar(0)	# [Mg/ha]
				self.lit_met_prot_n[h][LC] = scalar(0)	# [Mg/ha]
				self.lit_metprot2met_c[h][LC] = scalar(0)	# [Mg/ha]
				self.lit_metprot2met_n[h][LC] = scalar(0)	# [Mg/ha]
				self.lit_struc_p[h][LC] = ifthenelse(self.lit_struc_cp == 0, 0, self.lit_struc_c[h][LC] / self.lit_struc_cp)	 # [Mg/ha]
				self.lit_met_p[h][LC] = max(0, self.lit_p[h][LC] - self.lit_struc_p[h][LC])	# [Mg/ha]
				self.lit_met_cp[h][LC] = ifthenelse(self.lit_met_p[h][LC] == 0, 500,
				self.lit_met_c[h][LC] / self.lit_met_p[h][LC])	 # []

			# ------ Sum up or average decomposed species-related parameters ---------------------------------------------------------------
		if self.IntercropModuleOn == 1:
			# Calculate width of rectangular block of SpB in between to rows of SpA (note: Block width depends on radius and is thus dynamic)
			self.widthSpBZone = self.RowDistance[SC] - 2 * self.interSpeciesDist + 2 * self.CrownRadius[IC]
			# Planting density of SpB, if existing: Number of zones between SpA rows * intrarow distance SpB * number of interplanted rows SpB
			self.plant_dens[LC] = max(1, ifthenelse(self.intercropped_plot,
			# (100 / self.RowDistance[SC] - 1) * (100 / self.RowDistanceWithin[IC] - 1) * self.interplantedRows, self.plant_dens[SC]))	# [ha^-1]
			# Rev 94: Alternate calculation
			(100 / self.RowDistance[SC] * self.interplantedRows) * (100 / self.RowDistanceWithin[IC]), self.plant_dens[SC]))	# [ha^-1]

			# Calculate area in block B that is not under canopies of SpA:
			# Area of block B - canopy segment SpA covering block B * number of SpA in a row * number of SpA rows per ha
			self.unshadedAreaBySpA = (self.widthSpBZone * 100 - 2. * self.crown_overlap_seg_area_rows[SC]\
			* (100 / self.RowDistanceWithin[SC])) * (100. / self.RowDistance[SC])	# [(m-m^2/m)/m] = []

			# Cover of SpB in the area not shaded by SpA
			self.canopyCover_SpB_unshaded = min(1, self.canopy_cover[IC] * self.unshadedAreaBySpA)	 #	[]

			# Add up cover of SpA and - in the block not shaded by SpA - of SpB
			self.canopy_cover_t = min(1, ifthenelse(self.intercropped_plot, self.canopy_cover[SC] + self.canopyCover_SpB_unshaded, self.canopy_cover[SC])) # []
			self.surf_lit_met_c_t = self.surf_lit_met_c[SC] + ifthenelse(self.intercropped_plot, self.surf_lit_met_c[IC], 0)	 # needed for Soil T
			self.surf_lit_struc_c_t = self.surf_lit_struc_c[SC] + ifthenelse(self.intercropped_plot, self.surf_lit_struc_c[IC], 0)
			self.agb_t = self.agb[SC] + ifthenelse(self.intercropped_plot, self.agb[IC], 0)
			self.lai_plot_t = self.lai_plot[SC] + ifthenelse(self.intercropped_plot, self.lai_plot[IC], 0)	 # needed for Soil T
			self.rootSysDeeper_IC = ifthenelse(self.intercropped_plot, max(self.rt_sys_depth_pl[SC], self.rt_sys_depth_pl[IC]), self.rt_sys_depth_pl[SC])
			self.plant_up_wat_pr_t = self.plant_up_wat_pr[SC] + ifthenelse(self.intercropped_plot, self.plant_up_wat_pr[IC], 0)

			for h in range(self.n_hor):
				self.som_act_frac_t[h] = {}
				self.som_slow_frac_t[h] = {}
				self.plant_up_wat_t[h] = {}
				for LC in range(self.IC_rounds):
					self.som_act_frac_t[h] = self.som_act_frac[h][SC] # + ifthenelse(self.intercropped_plot, self.som_act_frac[h][IC], 0) # []
					self.som_slow_frac_t[h] = self.som_slow_frac[h][SC]  # + ifthenelse(self.intercropped_plot, self.som_slow_frac[h][IC], 0) # []
					self.plant_up_wat_t[h] = self.plant_up_wat[h][SC] + ifthenelse(self.intercropped_plot, self.plant_up_wat[h][IC], 0)
					self.lit_met_c_t[h] = self.lit_met_c[h][SC] + ifthenelse(self.intercropped_plot, self.lit_met_c[h][IC], 0)
					self.lit_struc_c_t[h] = self.lit_struc_c[h][SC] + ifthenelse(self.intercropped_plot, self.lit_struc_c[h][IC], 0)

		else:
			self.canopy_cover_t = min(1, self.canopy_cover[SC])
			self.surf_lit_struc_c_t = self.surf_lit_struc_c[SC]
			self.agb_t = self.agb[SC]
			self.lai_plot_t = self.lai_plot[SC]
			self.rootSysDeeper_IC = self.rt_sys_depth[SC]
			self.surf_lit_met_c_t = self.surf_lit_met_c[SC] 
			self.plant_up_wat_pr_t = self.plant_up_wat_pr[SC]

			for h in range(self.n_hor):
				for LC in range(self.IC_rounds):
					self.plant_up_wat_t[h] = self.plant_up_wat[h][SC]
					self.plant_up_wat_t[h] = self.plant_up_wat[h][SC]
					self.som_act_frac_t[h] = self.som_act_frac[h][SC]
					self.som_slow_frac_t[h] = self.som_slow_frac[h][SC]
					self.lit_met_c_t[h] = self.lit_met_c[h][SC]
					self.lit_struc_c_t[h] = self.lit_struc_c[h][SC]

		self.plant_up_wat_pr_t_cm = self.plant_up_wat_pr_t_cm + self.plant_up_wat_pr_t

		# ------------------------------------------------------------------------------------------------------------------------------
		# ------ SOM section pt 2 ------------------------------------------------------------------------------------------------------
		# ------------------------------------------------------------------------------------------------------------------------------
		for h in range(self.n_hor):
			self.som_pass_frac_t[h] = 1 - self.som_act_frac_t[h] - self.som_slow_frac_t[h]

			self.act_c[h] = self.c_som[h] * self.som_act_frac_t[h]	 # [Mg/ha] * [] = [Mg/ha]
			self.act_n[h] = self.act_c[h] / self.cn_act	# [Mg/ha]/[] = [Mg/ha]
			self.act_p[h] = self.act_c[h] / self.cp_act	# [Mg/ha]

			self.slow_c[h] = self.c_som[h] * self.som_slow_frac_t[h]	 # [Mg/ha] * [] = [Mg/ha]
			self.slow_n[h] = self.slow_c[h] / self.cn_slow	# [Mg/ha]/[] = [Mg/ha]
			self.slow_p[h] = self.slow_c[h] / self.cp_slow	# [Mg/ha]

			self.pass_c[h] = self.c_som[h] * self.som_pass_frac_t[h]	 # [Mg/ha] * [] = [Mg/ha]
			self.pass_n[h] = self.pass_c[h] / self.cn_pass	# [Mg/ha]/[] = [Mg/ha]
			self.pass_p[h] = self.pass_c[h] / self.cp_pass	# [Mg/ha]
		
			# ------------------------------------------------------------------------------------------------------------------------------
			# --- Required for erodep ------------------------------------------------------------------------------------------------------
			# ------------------------------------------------------------------------------------------------------------------------------
			self.c_t[h] = max(0, ifthenelse(self.top_soil[h], self.surf_lit_met_c_t + self.surf_lit_struc_c_t, 0)\
			+ self.lit_met_c_t[h] + self.lit_struc_c_t[h]\
			+ self.act_c[h] + self.slow_c[h] + self.pass_c[h])	 # [Mg/ha]

		# ------------------------------------------------------------------------------------------------------------------------------
		# --- Required for Livsim ------------------------------------------------------------------------------------------------------
		# ------------------------------------------------------------------------------------------------------------------------------
		self.grazed_paddock_by_herd = {}
		self.total_faeces_metab_c = self.scalar_map * 0
		self.total_faeces_struc_c = self.scalar_map * 0
		self.total_faeces_metab_n = self.scalar_map * 0
		self.total_faeces_struc_n = self.scalar_map * 0
		self.total_faeces_metab_p = self.scalar_map * 0
		self.total_faeces_struc_p = self.scalar_map * 0
		self.total_faeces_k = self.scalar_map * 0
		self.total_urine_n = self.scalar_map * 0
		self.total_urine_p = self.scalar_map * 0
		self.total_urine_k = self.scalar_map * 0

		for LC in range(self.IC_rounds):
			self.litter_input_dm_lv[LC] = scalar(0)
			# self.litter_input_dm_st = scalar(0)
			self.grazed_lv_mass[LC] = self.scalar_map * scalar(0)
			self.grazed_st_mass[LC] = self.scalar_map * scalar(0)
			self.grazed_so_mass[LC] = self.scalar_map * scalar(0)
			self.grazed_standing_dead_DM[LC] = self.scalar_map * scalar(0.000001)
			self.standing_lv_litter_dm[LC] = ifthenelse(self.annual[LC], scalar(0), scalar(0.2)) * self.scalar_map
			self.standing_st_litter_dm[LC] = ifthenelse(self.annual[LC], scalar(0), scalar(0.1)) * self.scalar_map
			self.standing_dead_DM[LC] = ifthenelse(self.annual[LC], scalar(0), scalar(0.3)) * self.scalar_map
			self.standing_dead_cp[LC] = self.scalar_map * scalar(0)
			self.standing_dead_p[LC] = self.scalar_map * scalar(0)
			self.standing_dead_k[LC] = self.scalar_map * scalar(0)
			self.standing_dead_lignin[LC] = self.scalar_map * scalar(0)
			self.standing_dead_lv_turnover_time[LC] = 50#100
			self.standing_dead_st_turnover_time[LC] = 100#170
			self.n_reserves[LC] = scalar(0)
			self.constr_n[LC] = self.scalar_map * scalar(1)

		if self.IntercropModuleOn == 1:
			self.standing_dead_DM_t = self.standing_dead_DM[SC] + ifthenelse(self.intercropped_plot, self.standing_dead_DM[IC], 0)
			self.standing_dead_cp_t = self.standing_dead_cp[SC]	 + ifthenelse(self.intercropped_plot, self.standing_dead_cp[IC], 0)
			self.standing_dead_p_t = self.standing_dead_p[SC]  + ifthenelse(self.intercropped_plot, self.standing_dead_p[IC], 0)
			self.standing_dead_k_t = self.standing_dead_k[SC]  + ifthenelse(self.intercropped_plot, self.standing_dead_k[IC], 0)
			self.standing_dead_lignin_t = self.standing_dead_lignin[SC]	 + ifthenelse(self.intercropped_plot, self.standing_dead_lignin[IC], 0)
		else:
			self.standing_dead_DM_t = self.standing_dead_DM[LC]
			self.standing_dead_cp_t = self.standing_dead_cp[LC]
			self.standing_dead_p_t = self.standing_dead_p[LC]
			self.standing_dead_k_t = self.standing_dead_k[LC]
			self.standing_dead_lignin_t = self.standing_dead_lignin[LC]

		# ------------------------------------------------------------------------------------------------------------------------------
		# --- Required for Erodep GUI outputs when erodep not starting at day 1 --------------------------------------------------------
		# ------------------------------------------------------------------------------------------------------------------------------
		manning = self.scalar_map * 0
		manning_flux = self.scalar_map * 0
		E_flow_velo = self.scalar_map * 0
		E_water_d = self.scalar_map * 0
		E_sed_cap_trans = self.scalar_map * 0
		self.E_sed_mass_detach_free_through = self.scalar_map * 0
		self.E_sed_mass_detach_can_through = self.scalar_map * 0
		self.E_s_mass_det_cum = self.scalar_map * 0
		E_sed_conc_cap_entrain = self.scalar_map * 0
		E_sedload_land = self.scalar_map * 0
		self.E_soil_mass_change = self.scalar_map * 0
		self.E_soil_mass_change_cum = self.scalar_map * 0
		self.W_stream = self.scalar_map * 0
		self.W_stream_m3s = self.scalar_map * 0
		self.W_stream_m3 = self.scalar_map * 0
		self.W_stream_cum_m3 = self.scalar_map * 0
		self.streams_map = self.scalar_map * 0
		self.C_eroded_cum = self.scalar_map * 0
		self.C_E_surf_l_stream_cum_per_pix = self.scalar_map * 0
		self.C_E_stream_per_pix_cum = self.scalar_map * 0
		self.C_E_conc_sed_stream = self.scalar_map * 0
		self.N_E_stream_per_pix_cum = self.scalar_map * 0
		self.P_E_stream_per_pix_cum = self.scalar_map * 0
		self.N_E_wat_stream_per_pix_cum = self.scalar_map * 0
		self.P_E_wat_stream_per_pix_cum = self.scalar_map * 0
		self.K_E_wat_stream_per_pix_cum = self.scalar_map * 0

	# ----------------------------------------------------------------------------------------------------------------------------------
	# ------ Example for timseries outputs ---------------------------------------------------------------------------------------------
	# ----------------------------------------------------------------------------------------------------------------------------------
	# self.wlvICtss = TimeoutputTimeseries("wlvIC", self, self.my_to_string("TestPoints="), noHeader=False)
	# Below the parameter in the dynamic section we add this line:
	# self.wlvICtss.sample(self.w_lv[LC])

		self.wlvSCtss = TimeoutputTimeseries("wlvSC", self, self.my_to_string("TestPoints="), noHeader=False)
		self.wlvICtss = TimeoutputTimeseries("wlvIC", self, self.my_to_string("TestPoints="), noHeader=False)
		self.wstSCtss = TimeoutputTimeseries("wstSC", self, self.my_to_string("TestPoints="), noHeader=False)
		self.wsoSCtss = TimeoutputTimeseries("wsoSC", self, self.my_to_string("TestPoints="), noHeader=False)
		self.yieldSCtss = TimeoutputTimeseries("yieldSC", self, self.my_to_string("TestPoints="), noHeader=False)
		self.yieldcmSCtss = TimeoutputTimeseries("yieldcmSC", self, self.my_to_string("TestPoints="), noHeader=False)
		self.wagbSCtss = TimeoutputTimeseries("wagbSC", self, self.my_to_string("TestPoints="), noHeader=False)
		self.wagbstdSCtss = TimeoutputTimeseries("wagbstdSC", self, self.my_to_string("TestPoints="), noHeader=False)
		self.wrtSCtss = TimeoutputTimeseries("wrtSC", self, self.my_to_string("TestPoints="), noHeader=False)
		self.wrtfSCtss = TimeoutputTimeseries("wrtfSC", self, self.my_to_string("TestPoints="), noHeader=False)
		self.wrtcSCtss = TimeoutputTimeseries("wrtcSC", self, self.my_to_string("TestPoints="), noHeader=False)
		self.rdSCtss = TimeoutputTimeseries("rdSC", self, self.my_to_string("TestPoints="), noHeader=False)
		self.ccafSCtss = TimeoutputTimeseries("ccafSC", self, self.my_to_string("TestPoints="), noHeader=False)
		self.crradSCtss = TimeoutputTimeseries("crradSC", self, self.my_to_string("TestPoints="), noHeader=False)
		self.laiplantSCtss = TimeoutputTimeseries("laiplantSC", self, self.my_to_string("TestPoints="), noHeader=False)
		self.laiplotSCtss = TimeoutputTimeseries("laiplotSC", self, self.my_to_string("TestPoints="), noHeader=False)
		self.wcnSCtss = TimeoutputTimeseries("wcnSC", self, self.my_to_string("TestPoints="), noHeader=False)
		self.ncnSCtss = TimeoutputTimeseries("ncnSC", self, self.my_to_string("TestPoints="), noHeader=False)
		self.pcnSCtss = TimeoutputTimeseries("pcnSC", self, self.my_to_string("TestPoints="), noHeader=False)
		self.kcnSCtss = TimeoutputTimeseries("kcnSC", self, self.my_to_string("TestPoints="), noHeader=False)
		self.npkcnSCtss = TimeoutputTimeseries("npkcnfSC", self, self.my_to_string("TestPoints="), noHeader=False)
		self.dormfSCtss = TimeoutputTimeseries("dormfSC", self, self.my_to_string("TestPoints="), noHeader=False)
		self.WreservesSCtss = TimeoutputTimeseries("wresSC", self, self.my_to_string("TestPoints="), noHeader=False)
		self.Wreserves_rel_statusSCtss = TimeoutputTimeseries("wresrelSC", self, self.my_to_string("TestPoints="), noHeader=False)
		self.watavpSCtss = TimeoutputTimeseries("watavpSC", self, self.my_to_string("TestPoints="), noHeader=False)
		self.dbhSCtss = TimeoutputTimeseries("dbhSC", self, self.my_to_string("TestPoints="), noHeader=False)
		self.htruSCtss = TimeoutputTimeseries("htruSC", self, self.my_to_string("TestPoints="), noHeader=False)
		self.hcroSCtss = TimeoutputTimeseries("hcroSC", self, self.my_to_string("TestPoints="), noHeader=False)
		self.hplaSCtss = TimeoutputTimeseries("hplaSC", self, self.my_to_string("TestPoints="), noHeader=False)
		self.cancovSCtss = TimeoutputTimeseries("cancovSC", self, self.my_to_string("TestPoints="), noHeader=False)
		self.bnfcSCtss = TimeoutputTimeseries("bnfcSC", self, self.my_to_string("TestPoints="), noHeader=False)
		self.DSCtss = TimeoutputTimeseries("DSC", self, self.my_to_string("TestPoints="), noHeader=False)
		self.test1SCtss = TimeoutputTimeseries("test1SC", self, self.my_to_string("TestPoints="), noHeader=False)

		self.thetah1tss = TimeoutputTimeseries("thetah1", self, self.my_to_string("TestPoints="), noHeader=False)
		self.thetah2tss = TimeoutputTimeseries("thetah2", self, self.my_to_string("TestPoints="), noHeader=False)
		self.thetah3tss = TimeoutputTimeseries("thetah3", self, self.my_to_string("TestPoints="), noHeader=False)
		self.thetah4tss = TimeoutputTimeseries("thetah4", self, self.my_to_string("TestPoints="), noHeader=False)
		self.thetah5tss = TimeoutputTimeseries("thetah5", self, self.my_to_string("TestPoints="), noHeader=False)
		self.thetarelh1tss = TimeoutputTimeseries("thetarelh1", self, self.my_to_string("TestPoints="), noHeader=False)
		self.thetarelh2tss = TimeoutputTimeseries("thetarelh2", self, self.my_to_string("TestPoints="), noHeader=False)
		self.thetarelh3tss = TimeoutputTimeseries("thetarelh3", self, self.my_to_string("TestPoints="), noHeader=False)
		self.thetarelh4tss = TimeoutputTimeseries("thetarelh4", self, self.my_to_string("TestPoints="), noHeader=False)
		self.thetarelh5tss = TimeoutputTimeseries("thetarelh5", self, self.my_to_string("TestPoints="), noHeader=False)
		self.drainh5tss = TimeoutputTimeseries("drainh5", self, self.my_to_string("TestPoints="), noHeader=False)
		self.nsoilav1tss = TimeoutputTimeseries("nsoilav1", self, self.my_to_string("TestPoints="), noHeader=False)
		self.nsoilav2tss = TimeoutputTimeseries("nsoilav2", self, self.my_to_string("TestPoints="), noHeader=False)
		self.nsoilav3tss = TimeoutputTimeseries("nsoilav3", self, self.my_to_string("TestPoints="), noHeader=False)
		self.nsoilav4tss = TimeoutputTimeseries("nsoilav4", self, self.my_to_string("TestPoints="), noHeader=False)
		self.nsoilav5tss = TimeoutputTimeseries("nsoilav5", self, self.my_to_string("TestPoints="), noHeader=False)
		self.nleachc4tss = TimeoutputTimeseries("nleachc4", self, self.my_to_string("TestPoints="), noHeader=False)
		self.evaptss = TimeoutputTimeseries("evap", self, self.my_to_string("TestPoints="), noHeader=False)
		self.evap_cmtss = TimeoutputTimeseries("evap_cm", self, self.my_to_string("TestPoints="), noHeader=False)
		self.c_t1tss = TimeoutputTimeseries("c_t1", self, self.my_to_string("TestPoints="), noHeader=False)
		self.c_t2tss = TimeoutputTimeseries("c_t2", self, self.my_to_string("TestPoints="), noHeader=False)
		self.c_t3tss = TimeoutputTimeseries("c_t3", self, self.my_to_string("TestPoints="), noHeader=False)
		self.c_t4tss = TimeoutputTimeseries("c_t4", self, self.my_to_string("TestPoints="), noHeader=False)
		self.c_t5tss = TimeoutputTimeseries("c_t5", self, self.my_to_string("TestPoints="), noHeader=False)


		
		print("INITIAL LANDCOVER MAP NAME " + self.LandCoverNameString)
		
		for module in self.modules:
			if callable(getattr(module, 'initial', None)):
				module.initial(self)

	def dynamic(self):
		self.dynamic_section = 1
		self.call_back_function("dynamic Start Timestep: {}".format(self.currentTimeStep()))

#		 invoke 'dynamic' method for each registered module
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
		# §§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§
		# §§§§§§ DAYS and YEARS §§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§
		# §§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§
		self.JulianDay = scalar(self.currentTimeStep()) % 365
		self.JulianDay = ifthenelse(self.JulianDay > 0, self.JulianDay, 365)
		JulianNonSpat = self.currentTimeStep() % 365
		if JulianNonSpat == 0:
			JulianNonSpat = 365

		self.Year = (self.currentTimeStep() - 1) // 365 + 1

		start_year = 1999
		doy_time_delta = dt.timedelta(days=((self.currentTimeStep() - 1)  % 365))
		curr_date = dt.date(start_year, 1, 1) + doy_time_delta
		curr_month = curr_date.month
		self.curr_day = curr_date.day
		curr_year = curr_date.year

		# Time steps for Livsim coupling (day 28 of month)
		if self.curr_day == 28:
			self.LivsimExchangeDay = True
		else:
			self.LivsimExchangeDay = False

		# §§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§
		# §§§§§§ GENERATE LAND USE MAPS §§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§
		# §§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§
		self.LUC_today = 0
# Not anymore needed?
		self.pot_LUC = 0
		if self.isMPMAS() or self.isChoice() or self.isLIVSIM() or self.isMLL():		 
			if self.isMLL():
				# LC comes from MLL
				# Right now there is a bug in MPMAS so I override it
				pass
				#self.setCouplingMapNameFromMPMAS(map_name='mpmas_LU')
				if self.curr_day == 1:
					self.pot_LUC = 1
				
			elif self.JulianDay == self.dataExchangeDay:
				# LC comes from Choice or MPMAS
				self.LandCover = nominal(self.generateCouplingMapNameFromChoice(map_name='LCYear'))
				# self.LandCover = self.getLandcoverMapForYear(self.Year - 1)
			else:
				# LC comes from Lucia standalone or LUCgenerator
				pass
				# self.LandCover = ('1/LCYear00.00%d') % self.Year
				self.LandCover = ifthenelse(self.JulianDay == 1, nominal(self.getLandcoverMapForYear(self.Year - 1)), self.LandCover)
		else:
			self.LandCover = ifthenelse(self.JulianDay == 1, nominal(self.getLandcoverMapForYear(self.Year - 1)), self.LandCover)
		#self.report(self.LandCover, "lanCov")
			
		# ------ Create maps for intercropping -----------------------------------------------------------------------------------------
		# Read intercropped species from lut and export to list
		self.IC_YesNoList = np.genfromtxt(r'plantation.lut', dtype=int, skip_header=True, usecols=5)
		# Sum up intercrop crop ID to determine, whether intercrop is practised at all --> IC mode on / off
		self.sum_IC_YesNoList = sum(self.IC_YesNoList)
		if self.sum_IC_YesNoList > 0:
			self.IntercropModuleOn = 1
		else:
			self.IntercropModuleOn = 0

		# ------ Define number of loops run: 1 x for Sole Cropping (SC), 2 x for Intercropping (IC) ------------------------------------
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
		IC = 1

		# ------ Define land cover maps for both rounds --------------------------------------------------------------------------------
		# Remember past LC maps to detect LUC
		for LC in range(self.IC_rounds):
			self.PastLandCover[LC] = self.LandCoverList[LC]

		# Update LC map
		self.LandCoverList[SC] = self.LandCover
	    # Update IC map
		self.LandCoverList[IC] = ifthenelse(self.intercropped_plot, self.LC_Intercropped, 0)

		# §§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§
		# §§§§§§ LUCIA WEATHER §§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§
		# §§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§

		self.rain_daily = timeinputscalar(self.daily_rain_input, self.bool_map)	# [mm]
		self.GlobalRad = timeinputscalar(self.Radiation, self.bool_map)	# [W/m^2]
		self.T = timeinputscalar(self.Temp, self.bool_map) + 0.005 * (self.ElevationWeatherStation - self.DEM)	# [degrees C]
		self.et0 = timeinputscalar(self.I_ET0, self.bool_map) #/ self.rain_intervals_per_day  # [mm]				# Measured daily ET0

		self.rain_cum = ifthenelse(self.JulianDay == 1, 0, self.rain_cum + self.rain_daily) # [mm/year]

		#---------------- Soil temperature calculation, hybrid model -------------------------------------------------------------------
		# Kang et al (2000). Forest Ecology and Management 136 (2000) 173±184.
		# Check whether auto soil temp box has been ticked in the GUI
		if self.soilTmpAutoFlag == True:
			for h in range(self.n_hor):
				self.middle_hor[h] = self.lower_bound[h] - self.thickness[h] / 2.
				self.t_prev[h] = self.soil_temp[h]
			
				# Dampening ratio at given soil depth, 0.005 = ksj, mean thermal diffusivity [cm^2*s], 31536000 s per year:
				self.damp_r[h] = exp(-self.middle_hor[h] * (self.PI / (0.005 * 31536000)) ** 0.5)	# []

				self.soil_temp[h] = ifthenelse(self.T > self.t_prev[h], self.t_prev[h] + (self.T - self.t_prev[h]) * self.damp_r[h]\
				* exp(-0.45* (self.lai_plot_t + (self.surf_lit_met_c_t + self.surf_lit_struc_c_t))),
				self.t_prev[h] + (self.T - self.t_prev[h]) * self.damp_r[h]\
				* exp(-0.45 * (self.surf_lit_met_c_t + self.surf_lit_struc_c_t)))	 # [°C], 0.45 = Extinction coefficient
		else:
			for h in range(self.n_hor):
				self.soil_temp[h] = timeinputscalar(self.SoilTemp, self.bool_map)

		# ------ Meteorology  ----------------------------------------------------------------------------------------------------------
		# Day length etc from WOFOST astro routine (Supit 2003)
		self.declin = 0.409 * sin(2 * self.PI * self.JulianDay / 365. - 1.39)  # [rad] solar declination
		self.omega = scalar(acos(-tan(self.lat) * tan(self.declin)))  # [rad] omega =	sunset hour angle
		self.DayLength = (24 / self.PI) * self.omega  # [h]
		self.SolarConstant = 1370 * (1 + 0.033 * cos(2 * self.PI * self.JulianDay / 365))  # Solar constant at the top of the atmosphere for a certain day [W m^ - 2]
		self.sinld = sin(self.lat) * sin(self.declin)  # [] Seasonal offset of sine of solar height
		self.cosld = cos(self.lat) * cos(self.declin)  # [] Amplitude of sine of solar height
		self.AOB = ifthenelse(self.cosld == 0, 0, self.sinld / self.cosld)	# [] aggregated term for alpha over beta
		self.dsinbeta = 3600 * (self.DayLength * self.sinld + 24 * self.cosld * sqrt(1 - self.AOB ** 2) / self.PI)	# [s] Integral solar height
		self.dsinbeta_corr = 3600 * (self.DayLength * (self.sinld + 0.4 * (self.sinld ** 2 + self.cosld ** 2 * 0.5))\
		+ 12 * self.cosld * (2 + 3 * 0.4 * self.sinld) * sqrt(1 - self.AOB ** 2) / self.PI)	# [s]
		
		self.ExtraterrRad = self.SolarConstant * self.dsinbeta	# [J m^ - 2 d^ - 1] Daily extraterrestrial radiation (Angot)
		self.AtmosTransmission = ifthenelse(self.ExtraterrRad == 0, 0, self.GlobalRad * 86400 / self.ExtraterrRad)	# []
		self.DiffFrac = ifthenelse(self.AtmosTransmission > 0.75, 0.23,	 # [] Fraction of diffuse irradiation in global radiation
		ifthenelse(pcrand(self.AtmosTransmission <= 0.75, self.AtmosTransmission > 0.35), 1.33 - 1.46 * self.AtmosTransmission,
		ifthenelse(pcrand(self.AtmosTransmission <= 0.35, self.AtmosTransmission > 0.07), 1 - 2.3 * (self.AtmosTransmission - 0.07) ** 2, 1)))	# []
		self.DiffPerpend = self.DiffFrac * self.AtmosTransmission * 0.5 * self.SolarConstant  # [W m^ - 2] Diffuse irradiation perpendicular to direction of light

		# ------ Gaussian integration over different day times (sun angles) ------------------------------------------------------------
		self.Hour1 = 12 + 0.5 * self.DayLength * 0.1127017
		self.Hour2 = 12 + 0.5 * self.DayLength * 0.5
		self.Hour3 = 12 + 0.5 * self.DayLength * 0.8872983
		
		self.sinbeta1 = max(0, self.sinld + self.cosld * cos(2 * self.PI * (self.Hour1 + 12) / 24.))  # [] sine of solar elevation during certain daytime
		self.sinbeta2 = max(0, self.sinld + self.cosld * cos(2 * self.PI * (self.Hour2 + 12) / 24.))
		self.sinbeta3 = max(0, self.sinld + self.cosld * cos(2 * self.PI * (self.Hour3 + 12) / 24.))
		self.PAR1 = ifthenelse(self.dsinbeta_corr == 0, 0, 0.5 * self.GlobalRad * 86400 * self.sinbeta1 * (1 + 0.4 * self.sinbeta1) / self.dsinbeta_corr)  # [W m^ - 2]
		self.PAR2 = ifthenelse(self.dsinbeta_corr == 0, 0, 0.5 * self.GlobalRad * 86400 * self.sinbeta2 * (1 + 0.4 * self.sinbeta2) / self.dsinbeta_corr)
		self.PAR3 = ifthenelse(self.dsinbeta_corr == 0, 0, 0.5 * self.GlobalRad * 86400 * self.sinbeta3 * (1 + 0.4 * self.sinbeta3) / self.dsinbeta_corr)
		
		# ------ Splitting into diffuse and direct for later canopy differentiation ----------------------------------------------------
		# ------ Diffuse sky light, with incidence under various angles ----------------------------------------------------------------
		# PARdirect and PARdiffuse can be further reduced by a higher canopy (intercropping section) - no double-accounting
		self.PARdiffuse1 = min(self.PAR1, self.sinbeta1 * self.DiffPerpend)	 # [W m^ - 2] Empirical function
		self.PARdiffuse2 = min(self.PAR2, self.sinbeta2 * self.DiffPerpend)
		self.PARdiffuse3 = min(self.PAR3, self.sinbeta3 * self.DiffPerpend)
		self.PARdiffuse_T = self.PARdiffuse1 * 0.2777778 + self.PARdiffuse2 * 0.4444444 + self.PARdiffuse3 * 0.2777778	# [W m^ - 2]
		# ------ Direct sunlight, with an angle of incidence equal to the solar declination
		self.PARdirect1 = self.PAR1 - self.PARdiffuse1	# [W m^ - 2]
		self.PARdirect2 = self.PAR2 - self.PARdiffuse2
		self.PARdirect3 = self.PAR3 - self.PARdiffuse3
		self.PARdirect_T = self.PARdirect1 * 0.2777778 + self.PARdirect2 * 0.4444444 + self.PARdirect3 * 0.2777778	# [W m^ - 2]
		checkPAR = self.PARdiffuse_T + self.PARdirect_T

		# ------------------------------------------------------------------------------------------------------------------------------
		# ------ Soil cover, Albedo	 --------------------------------------------------------------------------
		# ------------------------------------------------------------------------------------------------------------------------------
		# LAI of intercropped species must be summed up for interception and soil temperature
		if self.IntercropModuleOn == 1:
			self.lai_plant_t = self.lai_plant[SC] + ifthenelse(self.intercropped_plot, self.lai_plant[IC], 0)
		else:
			self.lai_plant_t = self.lai_plant[SC]
		# self.report(self.lai_plant_t, "lait")
		self.potStorage = self.lai_plant_t * self.canopy_cover_t * 0.2	# [mm]
		
		# §§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§
		# §§§§§§ LUCIA SOIL §§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§
		# §§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§
		# ------ Dynamic SPAW routines -------------------------------------------------------------------------------------------------
		# Run SPAW routines only if sudden major changes occur in the topsoil (anywhere) or once yearly for gradual changes
		self.soil_change_pr = 0
		for h in range(self.n_hor):
			self.bd_change[h] = ifthenelse(pcrand(self.top_soil[h], mapmaximum(abs(self.bd[h] - self.bd_prev[h])) > 0.1), scalar(1), 0)
			self.som_change[h] = ifthenelse(pcrand(self.top_soil[h], mapmaximum(abs(self.som[h] - self.som_prev[h])) > 0.8), scalar(1), 0)
			self.thickness_change[h] = ifthenelse(pcrand(self.top_soil[h], mapmaximum(abs(self.thickness[h] - self.thickness_prev[h])) > 1.), scalar(1), 0)
			self.soil_change[h] = self.som_change[h] + self.bd_change[h] + self.thickness_change[h]
			self.soil_change_pr = self.soil_change_pr + self.soil_change[h]
		# if maptotal(self.soil_change_pr) > 0 or self.LUC_today == 1:
		if self.LUC_today == 1:
			self.call_back_function("LandCover MapName: {}".format(self.LandCoverNameString))
			self.runSPAW(h)
			if h == 0:
				self.call_back_function("Updating soil physical properties (pedotransfer functions)")
				print("Updating soil physical properties (pedotransfer functions)")
			if self.LUC_today == 1:
				print("LUC today")
		# ------------------------------------------------------------------------------------------------------------------------------
		# ------ Pore update w/ BDBDRefVeg	  ------------------------------------------------------------------------------------------
		# ------------------------------------------------------------------------------------------------------------------------------
		# For intercropped areas, root volume and ploughing of both species influences bulk density, so they need to be added up
		if self.IntercropModuleOn == 1:
			self.PloughDay1_t = boolean(min(1, ifthenelse(self.PloughDay1[SC] == self.JulianDay, scalar(1), 0)
			+ ifthenelse(self.intercropped_plot, ifthenelse(self.PloughDay1[IC] == self.JulianDay, scalar(1), 0), 0)))
			self.PloughDay2_t = boolean(min(1, ifthenelse(self.PloughDay2[SC] == self.JulianDay, scalar(1), 0)
			+ ifthenelse(self.intercropped_plot, ifthenelse(self.PloughDay2[IC] == self.JulianDay, scalar(1), 0), 0)))
			self.rt_sys_vol_ha_t = {}
			for h in range(self.n_hor):
				self.rt_sys_vol_ha_t[h] = {}
				for LC in range(self.IC_rounds):
					self.rt_sys_vol_ha_t[h] = self.rt_sys_vol_ha[h][SC] + ifthenelse(self.intercropped_plot, self.rt_sys_vol_ha[h][IC], 0)
#					self.report(self.rt_sys_vol_ha[h][LC], "rsv{}".format(h+1) + lc_string(LC))
			
		else:
			self.PloughDay1_t = boolean(ifthenelse(self.PloughDay1[SC] == self.JulianDay, scalar(1), 0))
			self.PloughDay2_t = boolean(ifthenelse(self.PloughDay2[SC] == self.JulianDay, scalar(1), 0))

			self.rt_sys_vol_ha_t = {}
			for h in range(self.n_hor):
				self.rt_sys_vol_ha_t[h] = {}
				for LC in range(self.IC_rounds):
					self.rt_sys_vol_ha_t[h] = self.rt_sys_vol_ha[h][SC]
					# self.report(self.rt_sys_vol_ha[h][LC], "rsv{}".format(h+1) + lc_string(LC))
		# Initialise variables that will be added up over horizons
		self.tpv_pr = scalar(0)
		self.fc_pr = scalar(0)
		self.pwp_pr = scalar(0)
		self.theta_pr = scalar(0)
		
		for h in range(self.n_hor):
			# Bulk density decreases as roots are being decomposed (leaving voids) and at ploughing
			self.bd_prev[h] = self.bd[h]
			self.bd[h] = ifthenelse(self.thickness[h] <= 0, 0, min(2.0, max(0.7, self.bd[h]\
			- self.dWDrt_t[h] * self.k_soil_litter_met[h] * self.rt_sys_vol_ha_t[h] / (self.thickness[h] * 100))))
			# self.report(self.bd[h], "bd{}_".format(h+1))
			
			self.tpv[h] = ifthenelse(pcrand(self.thickness[h] > 0, self.bd[h] > 0),\
			self.tpv[h] * self.bd_prev[h] / self.bd[h] * (self.thickness_after_erosion[h] / self.thickness[h]), 1)	 # [mm]
			# self.report(self.tpv[h], "tpv{}_".format(h+1))
			self.fc[h] = min(self.tpv[h], ifthenelse(pcrand(self.thickness[h] > 0, self.bd[h] > 0),\
			self.fc[h] * self.bd_prev[h] / self.bd[h] * (self.thickness_after_erosion[h] / self.thickness[h]), 1))	 # [mm]
			# self.report(self.fc[h], "fc{}_".format(h+1))
			self.pwp[h] = min(self.tpv[h], ifthenelse(pcrand(self.thickness[h] > 0, self.bd[h] > 0),\
			self.pwp[h] * (self.bd_prev[h] / self.bd[h]) * (self.thickness_after_erosion[h] / self.thickness[h]), 0))	 # [mm]
			# self.report(self.pwp[h], "pwp{}_".format(h+1))
			# self.report(self.fc[h], "fc{}_".format(h+1))

			# ------ Soil mass needed for concentrations of sediment contents  -------------------------------------------------------------
			self.soil_mass[h] = self.thickness[h] * self.bd[h] * 100  # 100 * [cm] * [Mg/m3]	= [Mg/ha]
#			self.report(self.soil_mass[h], "sm{}_".format(h+1))

			# ------ Sum up over profile -------------------------------------------------------------------------------------
			self.tpv_pr = self.tpv_pr + self.tpv[h]	 # [mm]	Total pore volume of entire profile
			self.fc_pr = self.fc_pr + self.fc[h]	# [mm] Field capacity over entire profile
			self.pwp_pr = self.pwp_pr + self.pwp[h]	 # [mm]	PWP over entire profile
			self.theta_pr = self.theta_pr + self.theta[h]	# [mm] theta over entire profile

		# ------------------------------------------------------------------------------------------------------------------------------
		# ------ High resolution rainfall and water balance ----------------------------------------------------------------------------
		# ------------------------------------------------------------------------------------------------------------------------------

		# ----------------------------- LeachA module ----------------------------------------------------------------------------------------------------------------
		#---- Implemented/Developed by GCadisch 2015 resp. 2022 based on concept of ---------------------------------------------------------------------------------------
		#---  Hutson and Wagenet, A pragmatic field-scale approach for modeling pesticides, Journal of Environmental Quality, 22 (1993) 494-499) e.g. immobile/mobile water
		# -----------------------------------------------------------------------------------------------------------------------------------------------------------------
		# LeachA water routine switch --------------------------------------------------------------------------------------------------
		# ------------------------------------------------------------------------------------------------------------------------------------------------------------
		LeachA = True
		# LeachA = False
		# ------------------------------------------------------------------------------------------------------------------------------

		# Pack the entire minute module into one function, which is executed here
		if self.minute_rain_switch == 1:
			min_loop = 0
			rain_cum = 0
			for h in range(self.n_hor):
				self.infiltration_c[h] = 0
			non_spat_daily_rain = self.rain_table_daily[self.currentTimeStep() - 1]
			# print("daily rain is: " + str(non_spat_daily_rain))
			for min_loop in range(self.rain_intervals_per_day):
				min_loop += 1
				# Only the selected col and without header is imported, row count starts with 0
				row = (self.currentTimeStep() - 1) * self.rain_intervals_per_day + min_loop - 1
				self.rain_nonspat_minutes = self.rain_table_minutes[row]
				self.rain_spat = self.rain_nonspat_minutes * self.scalar_map
				self.interception = ifthenelse(self.potStorage == 0, 0,
				min(self.rain_spat, max(self.potStorage * (1 - exp(-0.7 * self.rain_spat / self.potStorage)), 0)))	 # [mm]
				self.rain_eff = self.rain_spat - self.interception
				# self.call_back_function("rainfall day {0}, interval {1} is {2}".format(self.currentTimeStep(), min_loop, self.rain_table_hi_res[row]))
				# Run the water balance at a minute scale
				self.water_balance_minute(h)
				for h in range(self.n_hor):
					min_loop_adj = '{}'.format(min_loop).rjust(4, '0')
					self.infiltration_c[h] = self.infiltration_c[h] + self.infiltration[h]
					self.rain_intensity = self.rain_spat / self.rain_resolution
					self.report(self.rain_eff, "Rain_events/rae{}".format(min_loop_adj))
					self.report(self.theta[h], "Rain_events/t{0}c{1}".format(h+1, min_loop_adj))
					self.report(self.rain_intensity, "Rain_events/rai{}".format(min_loop_adj))
					self.report(self.infiltration[h], "Rain_events/i{0}_{1}".format(h+1, min_loop_adj))
					self.report(self.infiltration_c[h], "Rain_events/i{0}c{1}".format(h+1, min_loop_adj))
					self.report(self.horton, "Rain_events/ho_{}".format(min_loop_adj))
					self.report(self.runoff_ldd_mm_mins_cm, "Rain_events/rmc{}".format(min_loop_adj))
					self.report(self.deep_inf[h], "Rain_events/d{0}_{1}".format(h+1, min_loop_adj))
					self.report(self.perco[h], "Rain_events/p{0}_{1}".format(h+1, min_loop_adj))
					self.report(self.lateral[h], "Rain_events/l{0}_{1}".format(h+1, min_loop_adj))
					self.report(self.wb_check[h], "Rain_events/w{0}c{1}".format(h+1, min_loop_adj))

				rain_cum = rain_cum + self.rain_nonspat_minutes
				if rain_cum >= non_spat_daily_rain:
					self.call_back_function("Last rain event today ended after {0} minute interval # {1}".format(self.rain_resolution, min_loop))
					break
			# Contains evaporation and transpiration, which run only once a day after the last minute water round
			self.water_balance_daily(h)
			# Rename outputs to a minute index
			self.rename_minute_rain_outputs()

		# ------------------------------------------------------------------------------------------------------------------------------
		elif LeachA == True:
		# ------------------------------------------------------------------------------------------------------------------------------
			if self.dynamic_section == 1:
				self.rain_table_daily = np.genfromtxt(r'rain1.tss', dtype=float, skip_header=False, usecols=1)

		# LeachA water routines set up -------------
			min_loop = 0
			rain_cum = 0
			self.rain_intensity_cm = 0
			self.infiltration_day = 0

			for h in range(self.n_hor):
				self.percolation_day[h] = 0
				self.lateral_in_day[h] = 0
				self.lateral_out_day[h] = 0

			# Leach A user inputs
			self.inf_timestep = scalar(1)   # [hour] infiltration time step during rain using rainintensity [mm/h] according to Ziegler et al. (2004)
			self.rain_intervals_per_day = 4   # [] No of cycles for days with rain
			self.rain_single_limit = scalar(10)   # [mm] threshold above which rain is split according into hourly (rain intensity) steps

			non_spat_daily_rain = self.rain_table_daily[self.currentTimeStep() - 1] # [mm]
			#if non_spat_daily_rain > 10.0: # [mm] threshold above which rain is split according into hourly (rain intensity) steps
			if non_spat_daily_rain > self.rain_single_limit: 
				self.rain_intervals_per_day = self.rain_intervals_per_day 
			else:
				self.rain_intervals_per_day = 1
				self.inf_timestep = scalar(24)

			self.rain_spat = self.rain_daily # [mm] self.rain_table_daily * self.scalar_map
			# self.report(self.rain_spat, "rspat")
			self.interception = ifthenelse(self.potStorage == 0, 0,
			min(self.rain_spat, max(self.potStorage * (1 - exp(-0.7 * self.rain_spat / self.potStorage)), 0)))	 # [mm]
			self.rain_eff = self.rain_spat - self.interception + self.irrigation_amount_t

			self.rain_intensity = ifthenelse(self.rain_eff > self.rain_single_limit, 0.9871 * self.rain_eff **(0.8851), self.rain_eff)  # [mm/h] Rainintensity for first hour conversion Ziegler et al. (2004) (could be input)
			# self.report(self.rain_intensity, "RainI0")
			# self.report(self.rain_eff, "rainef")

			for min_loop in range(self.rain_intervals_per_day):
				min_loop += 1
				self.water_balance_LeachA_hourly(h)
				self.rain_intensity_cm = self.rain_intensity_cm + self.rain_intensity # [mm/h] cumulative rainintensity for subsequent hours 
				self.rain_intensity =  max(self.rain_eff - self.rain_intensity_cm, 0) # [mm/h] rainintensity for subsequent hours
				#self.report(self.rain_intensity_cm, "RainIcm")
				for h in range(self.n_hor):
					min_loop_adj = '{}'.format(min_loop).rjust(4, '0')
					self.infiltration_day = self.infiltration_day + self.infiltration[h]
					self.percolation_day[h] = self.percolation_day[h] + self.percolation[h]
					self.lateral_in_day[h] = self.lateral_in_day[h] + self.lateral_in[h]
					self.lateral_out_day[h] = self.lateral_out_day[h] + self.lateral_out[h]
					#self.report(self.infiltration_day[h], "infcm{}_".format(h+1))
					#self.report(self.infiltration_day, "infd{}_".format(h+1))
					#self.report(self.percolation_day[h], "prcd{}_".format(h+1))
					#self.report(self.lateral_in_day[h], "latind{}_".format(h+1))
					#self.report(self.lateral_out_day[h], "latoud{}_".format(h+1))
				rain_cum = rain_cum + 1
				if rain_cum >= 3:
					#self.inf_timestep = scalar(24)
					self.inf_timestep = scalar(24-rain_cum)
					
			self.water_balance_LeachA_daily_leaching(h)
			self.water_balance_daily(h)

		else:
			self.rain_spat = self.rain_daily # self.rain_table_daily * self.scalar_map
			# self.report(self.rain_spat, "rspat")
			self.interception = ifthenelse(self.potStorage == 0, 0,
			min(self.rain_spat, max(self.potStorage * (1 - exp(-0.7 * self.rain_spat / self.potStorage)), 0)))	 # [mm]
			self.rain_eff = self.rain_spat - self.interception
			# self.report(self.rain_eff, "rainef")
			self.water_balance_minute(h)
			self.water_balance_daily(h)
			if h == 0:
				pass
					# self.report(self.infiltration[h], "inf{}_".format(h+1))
				# self.report(self.horton, "hort")
				# self.report(self.runoff_ldd_mm_mins_cm, "rd")
				# self.report(self.rain_eff, "rae")
				# self.report(self.theta[h], "thet{}_".format(h+1))
				# self.report(self.deep_inf[h], "deep{}_".format(h+1))
				# self.report(self.perco[h], "perc{}_".format(h+1))
				# self.report(self.capill[h], "cap{}_".format(h+1))
				# self.report(self.lateral[h], "lat{}_".format(h+1))
				# self.report(self.wb_check[h], "w{}c".format(h+1))
		self.infiltration_days_cm = self.infiltration_days_cm + self.infiltration_mins_cm
		self.deep_inf_days_cm = self.deep_inf_days_cm + self.deep_inf_mins_cm
		self.horton_days_cm = self.horton_days_cm + self.horton_mins_cm
		self.runoff_ldd_mm_days_cm = self.runoff_ldd_mm_days_cm + self.runoff_ldd_mm_mins_cm
		# self.report(self.runoff_ldd_mm_days_cm, "rdc")
		self.runon_ldd_mm_days_cm = self.runon_ldd_mm_days_cm + self.runon_ldd_mm_mins_cm
		# ------------------------------------------------------------------------------------------------------------------------------
		# ------ Mineral plant nutrients   ---------------------------------------------------------------------------------------------
		# ------------------------------------------------------------------------------------------------------------------------------
		self.n_atmo = 0.14 * sqrt(self.rain_daily) / 1000  # [Mg/ha/d]
		self.n_soil_av_pr = 0
		self.p_soil_av_pr = 0
		self.k_soil_av_pr = 0
		self.n_conc_av_pr = 0
		self.p_conc_av_pr = 0
		self.k_conc_av_pr = 0
		self.n_soil_solute_tot_pr = 0
		self.n_soil_solute_av_pr = 0
		self.n_soil_solute_sorb_pr = 0
		self.k_soil_solute_tot_pr = 0
		for h in range(self.n_hor):
			self.n_soil_av[h] = max(0 - 0.8 * self.n_soil_solute_sorb[h], ifthenelse(self.thickness[h] == 0, 0,(max(0, self.thickness[h] - self.soil_loss[h])) / self.thickness[h] *\
			ifthenelse(self.top_soil[h], self.n_soil_av[h] + self.n_min_imm[h] - self.plant_up_n_t[h]\
			+ self.fert_min_app1_N_t + self.fert_min_app2_N_t + self.fert_min_app3_N_t + self.fert_min_app4_N_t + self.fert_min_app5_N_t + self.fert_min_app6_N_t\
			+ self.n_atmo + self.ash_N + self.total_urine_n - self.N_to_air\
			- self.leach_vert_out_n[h] + self.leach_lat_in_n[h] - self.leach_lat_out_n[h]\
			- self.sed_av_n_pix[h] + self.runon_depo_n,\
			self.n_soil_av[h] + self.n_min_imm[h] - self.plant_up_n_t[h]\
			- self.leach_vert_out_n[h] + self.leach_vert_out_n[h-1] + self.leach_lat_in_n[h] - self.leach_lat_out_n[h])))   # [Mg/ha]
			# self.report(self.n_soil_av[h], "nsav{}_".format(h+1))
			self.nsoilav1tss.sample(self.n_soil_av[0])
			self.nsoilav2tss.sample(self.n_soil_av[1])
			self.nsoilav3tss.sample(self.n_soil_av[2])
			self.nsoilav4tss.sample(self.n_soil_av[3])
			self.nsoilav5tss.sample(self.n_soil_av[4])

			self.n_soil_av_pr = self.n_soil_av_pr + self.n_soil_av[h]  # [] Profile N
			self.n_soil_solute_av_pr = self.n_soil_solute_av_pr + self.n_soil_solute_av[h]  # [] Profile N
			self.n_soil_solute_sorb_pr = self.n_soil_solute_sorb_pr + self.n_soil_solute_sorb[h]  # [] Profile N previous day
			self.n_soil_solute_tot_pr = self.n_soil_solute_tot_pr + self.n_soil_solute_tot[h]  # [] Profile N previous day
			# self.report(self.n_soil_solute_tot_pr, "nssopr2")

			self.p_soil_av[h] = max(0,ifthenelse(self.thickness[h] == 0, 0, (max(0, self.thickness[h] - self.soil_loss[h])) / self.thickness[h] * 
			ifthenelse(self.top_soil[h], max(self.p_min[h], self.p_soil_av[h] + self.p_minimm[h] - self.plant_up_p_t[h]\
			+ self.fert_min_app1_P_t + self.fert_min_app2_P_t + self.fert_min_app3_P_t + self.fert_min_app4_P_t + self.fert_min_app5_P_t + self.fert_min_app6_P_t
			+ self.ash_p + self.total_urine_p - self.p_to_air\
			+ (self.p_rel_parmat[h] * self.bd[h] * self.thickness[h] / 10000.)\
			- self.leach_vert_out_p[h] + self.leach_lat_in_p[h] - self.leach_lat_out_p[h]\
			- self.sed_av_p_pix[h] + self.runon_depo_p, 0),\
			max(self.p_min[h], self.p_soil_av[h] + self.p_minimm[h] - self.plant_up_p_t[h]\
			- self.leach_vert_out_p[h] + - self.leach_vert_out_p[h-1] + self.leach_lat_in_p[h] - self.leach_lat_out_p[h], 0))))   # [Mg/ha]
			self.p_soil_av_pr = self.p_soil_av_pr + self.p_soil_av[h]

			# ------ P sorption and desorption	  ------------------------------------------------------------------------------------------
			# We distinguish stable and plant available P, which correspond via sorption (av to stable) and desorption (stable to available)
			# Plant uptake and leaching are both linked to the available pool. Sorption is influenced by Al3+ and clay, desorption by pH and theta.
			self.P_desorp_wat[h] = ifthenelse(self.tpv[h] <= 0, 0, min(1, 1.03 - exp(-4. * self.theta[h] / self.tpv[h])))	 # []
			self.P_desorp_ph[h] = min(1, max(0, 1 - ifthenelse(self.ph[h] < 5.5, 0.6 + 0.27 * (self.ph[h] - 4), ifthenelse(self.ph[h] > 6.5, 1 - 0.4 * (self.ph[h] - 6.5), 1))))  # []
			self.P_desorp[h] = 0.1 * (ifthenelse(pcror(self.p_soil_av[h] <= self.p_min[h], self.p_soil_av[h] == 0),
			self.P_desorp_ph[h] * self.P_desorp_scaling ** self.P_desorp_wat[h],
			self.P_desorp_scaling * self.P_desorp_ph[h] * (1 / self.p_soil_av[h]) ** self.P_desorp_wat[h]))	 # [Mg/ha/timestep]
			self.P_sorp[h] = 0.1 * self.P_sorp_alox[h] * self.p_soil_av[h] ** self.P_sorp_clay[h]  # [Mg/ha/timestep]
			
			# ------ P stocks update  ------------------------------------------------------------------------------------------------------
			if LeachA == True:
				self.p_soil_av[h] = self.p_soil_av[h] # + max(0, self.p_soil_solute_sorb[h] - self.p_soil_sorp[h] + self.p_soil_desorp[h])	# [Mg/ha]
			else:
				self.p_soil_av[h] = max(self.p_min[h], self.p_soil_av[h] - self.P_sorp[h] + self.P_desorp[h])	# [Mg/ha]
				self.p_soil_stable[h] = self.p_soil_stable[h] + self.P_sorp[h] - self.P_desorp[h]  # [Mg/ha]

			self.k_soil_av[h] = max(0, ifthenelse(self.thickness[h] == 0, 0,(max(0, self.thickness[h] - self.soil_loss[h])) / self.thickness[h] *
			ifthenelse(self.top_soil[h], self.k_soil_av[h] + self.k_min[h] - self.plant_up_k_t[h]\
			+ self.fert_min_app1_K_t + self.fert_min_app2_K_t + self.fert_min_app3_K_t + self.fert_min_app4_K_t + self.fert_min_app5_K_t + self.fert_min_app6_K_t\
			+ self.ash_K + self.total_urine_k - self.K_to_air\
			+ (self.k_rel_parmat[h] * self.bd[h] * self.thickness[h] / 10000.)\
			- self.leach_vert_out_k[h] + self.leach_lat_in_k[h] - self.leach_lat_out_k[h]\
			- self.sed_av_k_pix[h] + self.runon_depo_k,\
			self.k_soil_av[h] + self.k_min[h] - self.plant_up_k_t[h]\
			+ (self.k_rel_parmat[h] * self.bd[h] * self.thickness[h] / 10000.)\
			- self.leach_vert_out_k[h] + self.leach_vert_out_k[h-1] + self.leach_lat_in_k[h] - self.leach_lat_out_k[h])))   # [Mg/ha]
			# self.report(self.k_soil_av[h], "kav4{}_".format(h+1))
			self.k_soil_av_pr = self.k_soil_av_pr + self.k_soil_av[h]
			self.k_soil_solute_tot_pr = self.k_soil_solute_tot_pr + self.k_soil_solute_tot[h]  # [] Profile K day

			# ------ Calculate soil nutrient concentrations --------------------------------------------------------------------------------
			self.n_conc_av[h] = ifthenelse(pcror(self.bd[h] == 0, self.thickness[h] == 0), 0, self.n_soil_av[h] * 0.1 / (self.thickness[h] * self.bd[h]))  # [Mg/ha / 100 / (cm * Mg / m3)]
			# self.report(self.n_conc_av[h], "ncav{}_".format(h+1))
			
			self.p_conc_av[h] = ifthenelse(pcror(self.bd[h] == 0, self.thickness[h] == 0), 0, self.p_soil_av[h] * 0.1 / (self.thickness[h] * self.bd[h]))  # []
			self.k_conc_av[h] = ifthenelse(pcror(self.bd[h] == 0, self.thickness[h] == 0), 0, self.k_soil_av[h] * 0.1 / (self.thickness[h] * self.bd[h]))  # []
			self.n_conc_av_pr = self.n_conc_av_pr + self.n_conc_av[h]
			self.p_conc_av_pr = self.p_conc_av_pr + self.p_conc_av[h]
			self.k_conc_av_pr = self.k_conc_av_pr + self.k_conc_av[h]
		self.n_mean_conc_pr = self.n_conc_av_pr / self.n_hor	# []
		self.p_mean_conc_pr = self.p_conc_av_pr / self.n_hor	# []
		self.k_mean_conc_pr = self.k_conc_av_pr / self.n_hor	# []

		# §§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§
		# §§§§§§ LAKES §§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§
		# §§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§
		
		# §§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§
		# §§§§§§ LAND USE CHANGE - SLASHING, PLANTING, PLOUGHING §§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§
		# §§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§

		for LC in range(self.IC_rounds):
			# Check whether there is any LUC (invoked by MLL, MPMAS, Choice, LUCgenerator or lucia standalone)
			self.LUC_any_pix[LC] = boolean(ifthenelse(self.LandCoverList[LC] != self.PastLandCover[LC], nominal(1), 0))
		if self.IntercropModuleOn == 1:
			self.LUC_any_pix_t = scalar(self.LUC_any_pix[SC]) + ifthenelse(self.intercropped_plot, scalar(self.LUC_any_pix[IC]), 0)
		else:
			self.LUC_any_pix_t = self.LUC_any_pix[SC] 
			
		LC_total = maptotal(scalar(self.LUC_any_pix_t))
		self.LUC_today = 0
		if LC_total > 0:
			self.LUC_today = 1

			# ------ Planting and slashing times  --------------------------------------------------------------------------------------
		for LC in range(self.IC_rounds):
			# Update at LUC: 1st day of a month (MLL, MPMAS) or of a year; timestep 1 is for completeness of outputs
			if self.currentTimeStep() == 1 or self.LUC_today == 1:
				self.annual[LC] = boolean(lookupscalar(self.ManagementLUT, 1, self.Crop[LC]))	# []
				# Reads: If the last Land cover was not annuals and LC is changing today, then it will be cut this period
				self.cut_perennial_this_term[LC] = boolean(ifthenelse(pcror(self.annual[LC],\
				self.LandCoverList[LC] == self.PastLandCover[LC]), nominal(0), 1))
				self.SlashingDay[LC] = lookupscalar(self.ManagementLUT, 16, self.LandCoverList[LC])	 # [] Julian
				self.Plough[LC] = boolean(lookupscalar(self.ManagementLUT, 4, self.LandCoverList[LC]))	# [] switch, ploughing yes/no
				self.PlantingDay1[LC] = lookupscalar(self.ManagementLUT, 13, self.LandCoverList[LC])
				self.PlantingDay2[LC] = lookupscalar(self.ManagementLUT, 14, self.LandCoverList[LC])

			self.PresVeg[LC] = ifthenelse(self.veg_per[LC], self.PresVeg[LC], False)
			# If a perennials plot is to be cut this period and today is slashing day, then cut it
			self.cut_perennial[LC] = ifthenelse(pcrand(self.cut_perennial_this_term[LC],\
			self.JulianDay == self.SlashingDay[LC]), boolean(True), False)
			# Annuals can only be harvested once they are mature
			self.cut_annual[LC] = ifthenelse(pcrand(self.annual[LC], self.D[LC] >= 2), boolean(True), False)
			self.PresVeg[LC] = ifthenelse(pcror(self.cut_annual[LC], self.cut_perennial[LC]), False, self.PresVeg[LC])

			self.veg_per[LC] = ifthenelse(pcror(self.cut_annual[LC], self.cut_perennial[LC]), False, self.veg_per[LC])	 # []
			self.veg_per[LC] = ifthenelse(self.PlantDeath[LC], boolean(0), self.veg_per[LC])
			# Fill mv pixels in IC maps with zeros
			self.veg_per[LC] = ifthenelse(pcrand(LC == IC, self.intercropped_plot == False), False, self.veg_per[LC])

			# ------ Planting time, development, plant age	----------------------------------------------------------------------------
			# Biomass fractions set back to zero outside vegetation period
			for h in range(self.n_hor):
				self.w_rt[h][LC] = ifthenelse(self.veg_per[LC], self.w_rt[h][LC], 0)	# [Mg/ha]
			self.w_rt_pl[LC] = ifthenelse(self.veg_per[LC], self.w_rt_pl[LC], scalar(0))	 # [Mg/ha]
			self.w_lv[LC] = ifthenelse(self.veg_per[LC], self.w_lv[LC], 0)	 # [Mg/ha]
			self.w_st[LC] = ifthenelse(self.veg_per[LC], self.w_st[LC], 0)	 # [Mg/ha]
			self.w_so[LC] = ifthenelse(self.veg_per[LC], self.w_so[LC], 0)	 # [Mg/ha]
			self.n_plant_up_pr_cm[LC] = ifthenelse(self.veg_per[LC], self.n_plant_up_pr_cm[LC], 0)	 # [Mg/ha]
			self.p_plant_up_pr_cm[LC] = ifthenelse(self.veg_per[LC], self.p_plant_up_pr_cm[LC], 0)	 # [Mg/ha]
			self.k_plant_up_pr_cm[LC] = ifthenelse(self.veg_per[LC], self.k_plant_up_pr_cm[LC], 0)	 # [Mg/ha]
			
			# Plant age: Set back to zero at slashing / harvest
			self.PlantAge[LC] = ifthenelse(pcror(self.cut_perennial[LC], self.cut_annual[LC]), scalar(0), self.PlantAge[LC])	 # [days]
			self.PlantAge[LC] = ifthenelse(self.PlantDeath[LC], scalar(0), self.PlantAge[LC])
			# Signal for planting, activates vegetation period. Planting can only occur outside the vegetation period
			# PlantPlant remains true until germination
			self.PlantPlant[LC] = ifthenelse(self.veg_per[LC], False,\
			ifthenelse(pcror(self.JulianDay == self.PlantingDay1[LC], self.JulianDay == self.PlantingDay2[LC]), boolean(True), self.PlantPlant[LC]))	 # [] switch
			# self.report(self.PlantPlant[LC], "plpl" + lc_string(LC))
			# Fill mv pixels in IC mode
			if LC == IC:
				self.PlantPlant[LC] = ifthenelse(self.intercropped_plot, self.PlantPlant[LC], False)

			# self.report(self.PlantPlant[LC], "plpl" + lc_string(LC))
			# Update plant age: Set to 1 at germination and then add up daily
			self.PlantAge[LC] = ifthenelse(self.germination[LC], scalar(0), self.PlantAge[LC])	# [days]
			self.PlantAge[LC] = ifthenelse(self.veg_per[LC], self.PlantAge[LC] + 1, self.PlantAge[LC])
			# self.report(self.PlantAge[LC], "plage" + lc_string(LC))
			# extra condition needed to distinguish between planting from seed and transplanting (already germinated)?


			self.germination[LC] = ifthenelse(self.PresVeg[LC], False, ifthenelse(self.PlantPlant[LC],
			ifthenelse(self.germination_switch[LC] == True, boolean(True),
			ifthenelse(self.wat_av_pr[LC] > self.tr_pot[LC], boolean(True), False)), False))
			# self.report(self.germination[LC], "germ"+ lc_string(LC))

			# Veg per starts at germination, because it determines D
			self.veg_per[LC] = ifthenelse(self.germination[LC], True, self.veg_per[LC])	# [] switch
			# self.report(self.veg_per[LC], "vegpr" + lc_string(LC))

			# §§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§
			# §§§§§§ FERTILISER and MANURE application, and PLOUGHING §§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§
			# §§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§
			# Fertiliser is applied on species-specific dates, but can spatially only be applied to both intercropped species at the same time.
			
			# If land use / cover changes, fertiliser and manure application dates are updated
			if self.currentTimeStep() == 1 or self.LUC_today == 1:
				self.ManDay1[LC] = lookupscalar(self.ManureLUT, 1, self.LandCoverList[LC])	# [] Julian day
				#self.report(self.ManDay1[LC],"mad1" + lc_string(LC))
				self.ManDay2[LC] = lookupscalar(self.ManureLUT, 9, self.LandCoverList[LC])	# [] Julian day
				self.ManDay3[LC] = lookupscalar(self.ManureLUT, 17, self.LandCoverList[LC])	 # [] Julian day

				self.FertDay1[LC] = lookupscalar(self.FertiliserLUT, 1, self.LandCoverList[LC])	# [] Julian day
				self.FertDay2[LC] = lookupscalar(self.FertiliserLUT, 6, self.LandCoverList[LC])	 # [] Julian day
				self.FertDay3[LC] = lookupscalar(self.FertiliserLUT, 11, self.LandCoverList[LC])  # [] Julian day
				self.FertDay4[LC] = lookupscalar(self.FertiliserLUT, 16, self.LandCoverList[LC])  # [] Julian day
				self.FertDay5[LC] = lookupscalar(self.FertiliserLUT, 21, self.LandCoverList[LC])  # [] Julian day
				self.FertDay6[LC] = lookupscalar(self.FertiliserLUT, 26, self.LandCoverList[LC])  # [] Julian day

			# By default we plough 7 days before planting; given two planting days per species, intercropped plots can be ploughed four times a year
			self.PloughDay1[LC] = ifthenelse(pcrand(self.Plough[LC], self.PlantingDay1[LC] != 0), (self.PlantingDay1[LC] + 358) % 365, 0)	# [] Julian day of ploughing
			self.PloughDay2[LC] = ifthenelse(pcrand(self.Plough[LC], self.PlantingDay2[LC] != 0), (self.PlantingDay2[LC] + 358) % 365, 0)	# [] Julian day of ploughing
			self.plough_event[LC] = boolean(ifthenelse(pcror(self.JulianDay == self.PloughDay1[LC], self.JulianDay == self.PloughDay2[LC]), nominal(1), 0))
			# self.report(self.plough_event[LC], "plough" + lc_string(LC))

			# Create a non-spatial list of all fertiliser day 1 in the catchment
			self.fertDayOne = pcr2numpy(self.FertDay1[LC], -9999)
			uniqueValues = np.unique(self.fertDayOne)
			fertDayOneList = list(uniqueValues)
			# print(fertDayOneList)

			self.fertDayTwo = pcr2numpy(self.FertDay2[LC], -9999)
			uniqueValues = np.unique(self.fertDayTwo)
			fertDayTwoList = list(uniqueValues)

			fertDayThree = pcr2numpy(self.FertDay3[LC], -9999)
			uniqueValues = np.unique(fertDayThree)
			fertDayThreeList = list(uniqueValues)

			fertDayFour = pcr2numpy(self.FertDay4[LC], -9999)
			uniqueValues = np.unique(fertDayFour)
			fertDayFourList = list(uniqueValues)

			fertDayFive = pcr2numpy(self.FertDay5[LC], -9999)
			uniqueValues = np.unique(fertDayFive)
			fertDayFiveList = list(uniqueValues)

			fertDaySix = pcr2numpy(self.FertDay6[LC], -9999)
			uniqueValues = np.unique(fertDaySix)
			fertDaySixList = list(uniqueValues)

			# Check if any land use is fertilised today (if not, skip this block)
			if JulianNonSpat in fertDayOneList:
				self.fert_min_app1_N[LC] = ifthenelse(self.JulianDay == self.FertDay1[LC], lookupscalar(self.FertiliserLUT, 3, self.LandCoverList[LC]) / 1000., 0)	# [Mg/ha]
				self.fert_min_app1_P[LC] = ifthenelse(self.JulianDay == self.FertDay1[LC], lookupscalar(self.FertiliserLUT, 4, self.LandCoverList[LC]) * (1 - self.p_sorp[h]) / 1000., 0)  # [Mg/ha]
				self.fert_min_app1_K[LC] = ifthenelse(self.JulianDay == self.FertDay1[LC], lookupscalar(self.FertiliserLUT, 5, self.LandCoverList[LC]) / 1000., 0)	# [Mg/ha]

			else:
				self.fert_min_app1_N[LC] = self.scalar_map * 0
				self.fert_min_app1_P[LC] = self.scalar_map * 0
				self.fert_min_app1_K[LC] = self.scalar_map * 0

			if JulianNonSpat in fertDayTwoList:
				self.fert_min_app2_N[LC] = ifthenelse(self.JulianDay == self.FertDay2[LC], lookupscalar(self.FertiliserLUT, 8, self.LandCoverList[LC]) / 1000., 0)	# [Mg/ha]
				self.fert_min_app2_P[LC] = ifthenelse(self.JulianDay == self.FertDay2[LC], lookupscalar(self.FertiliserLUT, 9, self.LandCoverList[LC]) * (1 - self.p_sorp[h]) / 1000., 0)  # [Mg/ha]
				self.fert_min_app2_K[LC] = ifthenelse(self.JulianDay == self.FertDay2[LC], lookupscalar(self.FertiliserLUT, 10, self.LandCoverList[LC]) / 1000., 0)	 # [Mg/ha]
			else:
				self.fert_min_app2_N[LC] = self.scalar_map * 0
				self.fert_min_app2_P[LC] = self.scalar_map * 0
				self.fert_min_app2_K[LC] = self.scalar_map * 0

			if JulianNonSpat in fertDayThreeList:
				self.fert_min_app3_N[LC] = ifthenelse(self.JulianDay == self.FertDay3[LC], lookupscalar(self.FertiliserLUT, 13, self.LandCoverList[LC]) / 1000., 0)	 # [Mg/ha]
				self.fert_min_app3_P[LC] = ifthenelse(self.JulianDay == self.FertDay3[LC], lookupscalar(self.FertiliserLUT, 14, self.LandCoverList[LC]) * (1 - self.p_sorp[h]) / 1000., 0)	# [Mg/ha]
				self.fert_min_app3_K[LC] = ifthenelse(self.JulianDay == self.FertDay3[LC], lookupscalar(self.FertiliserLUT, 15, self.LandCoverList[LC]) / 1000., 0)	 # [Mg/ha]
			else:
				self.fert_min_app3_N[LC] = self.scalar_map * 0
				self.fert_min_app3_P[LC] = self.scalar_map * 0
				self.fert_min_app3_K[LC] = self.scalar_map * 0

			if JulianNonSpat in fertDayFourList:
				self.fert_min_app4_N[LC] = ifthenelse(self.JulianDay == self.FertDay4[LC], lookupscalar(self.FertiliserLUT, 18, self.LandCoverList[LC]) / 1000., 0)	 # [Mg/ha]
				self.fert_min_app4_P[LC] = ifthenelse(self.JulianDay == self.FertDay4[LC], lookupscalar(self.FertiliserLUT, 19, self.LandCoverList[LC]) * (1 - self.p_sorp[h]) / 1000., 0)	# [Mg/ha]
				self.fert_min_app4_K[LC] = ifthenelse(self.JulianDay == self.FertDay4[LC], lookupscalar(self.FertiliserLUT, 20, self.LandCoverList[LC]) / 1000., 0)	 # [Mg/ha]
			else:
				self.fert_min_app4_N[LC] = self.scalar_map * 0
				self.fert_min_app4_P[LC] = self.scalar_map * 0
				self.fert_min_app4_K[LC] = self.scalar_map * 0

			if JulianNonSpat in fertDayFiveList:
				self.fert_min_app5_N[LC] = ifthenelse(self.JulianDay == self.FertDay5[LC], lookupscalar(self.FertiliserLUT, 23, self.LandCoverList[LC]) / 1000., 0)	 # [Mg/ha]
				self.fert_min_app5_P[LC] = ifthenelse(self.JulianDay == self.FertDay5[LC], lookupscalar(self.FertiliserLUT, 24, self.LandCoverList[LC]) * (1 - self.p_sorp[h]) / 1000., 0)	# [Mg/ha]
				self.fert_min_app5_K[LC] = ifthenelse(self.JulianDay == self.FertDay5[LC], lookupscalar(self.FertiliserLUT, 25, self.LandCoverList[LC]) / 1000., 0)	 # [Mg/ha]
			else:
				self.fert_min_app5_N[LC] = self.scalar_map * 0
				self.fert_min_app5_P[LC] = self.scalar_map * 0
				self.fert_min_app5_K[LC] = self.scalar_map * 0

			if JulianNonSpat in fertDaySixList:
				self.fert_min_app6_N[LC] = ifthenelse(self.JulianDay == self.FertDay6[LC], lookupscalar(self.FertiliserLUT, 28, self.LandCoverList[LC]) / 1000., 0)	 # [Mg/ha]
				self.fert_min_app6_P[LC] = ifthenelse(self.JulianDay == self.FertDay6[LC], lookupscalar(self.FertiliserLUT, 29, self.LandCoverList[LC]) * (1 - self.p_sorp[h]) / 1000., 0)	# [Mg/ha]
				self.fert_min_app6_K[LC] = ifthenelse(self.JulianDay == self.FertDay6[LC], lookupscalar(self.FertiliserLUT, 30, self.LandCoverList[LC]) / 1000., 0)	 # [Mg/ha]
			else:
				self.fert_min_app6_N[LC] = self.scalar_map * 0
				self.fert_min_app6_P[LC] = self.scalar_map * 0
				self.fert_min_app6_K[LC] = self.scalar_map * 0

			# ------ Manure inputs, metabolic and structural----------------------------------------------------------------------------
			manDayOne = pcr2numpy(self.ManDay1[LC], -9999)
			uniqueValues = np.unique(manDayOne)
			manDayOneList = list(uniqueValues)

			if JulianNonSpat in manDayOneList:
				self.ManureApp1_DM[LC] = ifthenelse(self.JulianDay == self.ManDay1[LC],
				lookupscalar(self.ManureLUT, 2, self.Crop[LC]) / 1000., 0)	# [Mg/ha]
				self.ManureApp1_C[LC] = self.ManureApp1_DM[LC] * lookupscalar(self.ManureLUT, 3, self.Crop[LC])  # Mg/ha
				self.ManureApp1_N_Conc[LC] = lookupscalar(self.ManureLUT, 4, self.Crop[LC])  # []
				self.ManureApp1_N[LC] = self.ManureApp1_DM[LC] * self.ManureApp1_N_Conc[LC]	# [Mg/ha]
				self.ManureApp1_P[LC] = self.ManureApp1_DM[LC] * lookupscalar(self.ManureLUT, 5, self.Crop[LC])  # Mg/ha
				self.ManureApp1_K[LC] = self.ManureApp1_DM[LC] * lookupscalar(self.ManureLUT, 6, self.Crop[LC])  # Mg/ha
				self.ManureApp1_Lignin_Conc[LC] = lookupscalar(self.ManureLUT, 7, self.Crop[LC])  # []
				self.ManureApp1_PP_Conc[LC] = lookupscalar(self.ManureLUT, 8, self.Crop[LC])	# [] total extractable tannin
				self.ManureApp1_CT_Conc[LC] = lookupscalar(self.ManureLUT, 8, self.Crop[LC])	# [] condensed tanins

				self.ManureApp1_MetabShare[LC] = ifthenelse(self.ManureApp1_N_Conc[LC] == 0, 0,
				max(0, min(1, 0.85 - 0.018 * (self.ManureApp1_Lignin_Conc[LC] + self.ManureApp1_PP_Conc[LC]) / self.ManureApp1_N_Conc[LC])))	# []
				self.ManureApp1_Metab_C[LC] = self.ManureApp1_MetabShare[LC] * self.ManureApp1_C[LC]
				self.ManureApp1_Struc_C[LC] = self.ManureApp1_C[LC] - self.ManureApp1_Metab_C[LC]  # [Mg/ha]
				self.ManureApp1_Struc_N[LC] = ifthenelse(self.lit_struc_cn == 0, 0, self.ManureApp1_Struc_C[LC] / self.lit_struc_cn)	 # [Mg/ha]
				self.ManureApp1_Metab_prot_N[LC] = min(0.5, self.ManureApp1_DM[LC] * self.ManureApp1_CT_Conc[LC] * self.PBC_N * self.PBC_N_efficency) # [MgN/ha] potential protected  metab N
				self.ManureApp1_Metab_prot_N[LC] = min(self.ManureApp1_Metab_prot_N[LC], (self.ManureApp1_N[LC] - self.ManureApp1_Struc_N[LC]) * 0.8) # [MgN/ha] actual protected metab N, not all N  is protein or accessible
				self.ManureApp1_Metab_prot_C[LC] = self.ManureApp1_Metab_prot_N[LC] * 2.6 # [Mg/ha] 2.6=C:N approx of BSA
				self.ManureApp1_Metab_C[LC] = self.ManureApp1_Metab_C[LC] - self.ManureApp1_Metab_prot_C[LC] # Mg/ha
				self.ManureApp1_Metab_N[LC] = max(0, self.ManureApp1_N[LC] - self.ManureApp1_Struc_N[LC] - self.ManureApp1_Metab_prot_N[LC])	# [Mg/ha]
				self.ManureApp1_Struc_P[LC] = ifthenelse(self.lit_struc_cp == 0, 0, self.ManureApp1_Struc_C[LC] / self.lit_struc_cp)	 # [Mg/ha]
				self.ManureApp1_Metab_P[LC] = max(0, self.ManureApp1_P[LC] - self.ManureApp1_Struc_P[LC])  # [Mg/ha]
				#self.report(self.ManureApp1_MetabShare[LC], "MaMeS1" + lc_string(LC))
				#self.report(self.ManureApp1_Metab_C[LC], "MaMeC1" + lc_string(LC))
				#self.report(self.ManureApp1_Metab_N[LC], "MaMeN1" + lc_string(LC))
				#self.report(self.ManureApp1_Metab_CN[LC], "MaMCN1" + lc_string(LC))
				#self.report(self.ManureApp1_Metab_prot_N[LC], "MaMpN1" + lc_string(LC))
				#self.report(self.ManureApp1_Metab_prot_C[LC], "MaMpC1" + lc_string(LC))
				#self.report(self.ManureApp1_Struc_C[LC], "MaStC1" + lc_string(LC))
				#self.report(self.ManureApp1_Struc_N[LC], "MaStN1" + lc_string(LC))
				#self.report(self.ManureApp1_Struc_CN[LC], "MaSCN1" + lc_string(LC))
				#self.report(self.ManureApp1_CT_Conc[LC], "MaCTc1" + lc_string(LC))
				#self.report(self.ManureApp1_DM[LC], "MaDM1" + lc_string(LC))

			else:
				self.ManureApp1_Metab_C[LC] = self.scalar_map * 0
				self.ManureApp1_Struc_C[LC] = self.scalar_map * 0
				self.ManureApp1_Struc_N[LC] = self.scalar_map * 0
				self.ManureApp1_Metab_N[LC] = self.scalar_map * 0
				self.ManureApp1_Metab_prot_C[LC] = self.scalar_map * 0
				self.ManureApp1_Metab_prot_N[LC] = self.scalar_map * 0
				self.ManureApp1_Struc_P[LC] = self.scalar_map * 0
				self.ManureApp1_Metab_P[LC] = self.scalar_map * 0
				self.ManureApp1_K[LC] = self.scalar_map * 0

			manDayTwo = pcr2numpy(self.ManDay2[LC], -9999)
			uniqueValues = np.unique(manDayTwo)
			manDayTwoList = list(uniqueValues)

			if JulianNonSpat in manDayTwoList:

				self.ManureApp2_DM[LC] = ifthenelse(self.JulianDay == self.ManDay2[LC],
				lookupscalar(self.ManureLUT, 10, self.Crop[LC]) / 1000., 0)	 # [Mg/ha]
				self.ManureApp2_C[LC] = self.ManureApp2_DM[LC] * lookupscalar(self.ManureLUT, 11, self.Crop[LC])	# Mg/ha
				self.ManureApp2_N_Conc[LC] = lookupscalar(self.ManureLUT, 12, self.Crop[LC])  # []
				self.ManureApp2_N[LC] = self.ManureApp2_DM[LC] * self.ManureApp2_N_Conc[LC]	# [Mg/ha]
				self.ManureApp2_P[LC] = self.ManureApp2_DM[LC] * lookupscalar(self.ManureLUT, 13, self.Crop[LC])	# Mg/ha
				self.ManureApp2_K[LC] = self.ManureApp2_DM[LC] * lookupscalar(self.ManureLUT, 14, self.Crop[LC])	# Mg/ha
				self.ManureApp2_Lignin_Conc[LC] = lookupscalar(self.ManureLUT, 15, self.Crop[LC])	# []
				self.ManureApp2_PP_Conc[LC] = lookupscalar(self.ManureLUT, 16, self.Crop[LC])	 # []
				self.ManureApp2_CT_Conc[LC] = scalar(0) # lookupscalar(self.ManureLUT, 9, self.Crop[LC])	# [] condensed tanins

				self.ManureApp2_MetabShare[LC] = ifthenelse(self.ManureApp2_N_Conc[LC] == 0, 0,
				max(0, min(1, 0.85 - 0.018 * (self.ManureApp2_Lignin_Conc[LC] + self.ManureApp2_PP_Conc[LC]) / self.ManureApp2_N_Conc[LC])))	# []
				self.ManureApp2_Metab_C[LC] = self.ManureApp2_MetabShare[LC] * self.ManureApp2_C[LC]
				self.ManureApp2_Struc_C[LC] = self.ManureApp2_C[LC] - self.ManureApp2_Metab_C[LC]  # [Mg/ha]
				self.ManureApp2_Struc_N[LC] = ifthenelse(self.lit_struc_cn == 0, 0, self.ManureApp2_Struc_C[LC] / self.lit_struc_cn) # [Mg/ha]
				self.ManureApp2_Metab_prot_N[LC] = min(0.5, self.ManureApp2_DM[LC] * self.ManureApp2_CT_Conc[LC] * self.PBC_N * self.PBC_N_efficency) # [MgN/ha] potential protected  metab N
				self.ManureApp2_Metab_prot_N[LC] = min(self.ManureApp2_Metab_prot_N[LC], (self.ManureApp2_N[LC] - self.ManureApp2_Struc_N[LC]) * 0.8) # [MgN/ha] actual protected metab N, not all N  is protein or accessible
				self.ManureApp2_Metab_prot_C[LC] = self.ManureApp2_Metab_prot_N[LC] * 2.6 # [Mg/ha] 2.6=C:N approx of BSA
				self.ManureApp2_Metab_C[LC] = self.ManureApp2_Metab_C[LC] - self.ManureApp2_Metab_prot_C[LC] # Mg/ha
				self.ManureApp2_Metab_N[LC] = max(0, self.ManureApp2_N[LC] - self.ManureApp2_Struc_N[LC] - self.ManureApp2_Metab_prot_N[LC])	# [Mg/ha]
				self.ManureApp2_Struc_P[LC] = ifthenelse(self.lit_struc_cp == 0, 0, self.ManureApp2_Struc_C[LC] / self.lit_struc_cp)	 # [Mg/ha]
				self.ManureApp2_Metab_P[LC] = max(0, self.ManureApp2_P[LC] - self.ManureApp2_Struc_P[LC])  # [Mg/ha]
			else:
				self.ManureApp2_Metab_C[LC] = self.scalar_map * 0
				self.ManureApp2_Struc_C[LC] = self.scalar_map * 0
				self.ManureApp2_Struc_N[LC] = self.scalar_map * 0
				self.ManureApp2_Metab_N[LC] = self.scalar_map * 0
				self.ManureApp2_Metab_prot_C[LC] = self.scalar_map * 0
				self.ManureApp2_Metab_prot_N[LC] = self.scalar_map * 0
				self.ManureApp2_Struc_P[LC] = self.scalar_map * 0
				self.ManureApp2_Metab_P[LC] = self.scalar_map * 0
				self.ManureApp2_K[LC] = self.scalar_map * 0

			manDayThree = pcr2numpy(self.ManDay3[LC], -9999)
			uniqueValues = np.unique(manDayThree)
			manDayThreeList = list(uniqueValues)

			if JulianNonSpat in manDayThreeList:
				self.ManureApp3_DM[LC] = ifthenelse(self.JulianDay == self.ManDay3[LC],
				lookupscalar(self.ManureLUT, 18, self.Crop[LC]) / 1000., 0)  # [Mg/ha]
				self.ManureApp3_C[LC] = self.ManureApp3_DM[LC] * lookupscalar(self.ManureLUT, 19, self.Crop[LC])	# Mg/ha
				self.ManureApp3_N_Conc[LC] = lookupscalar(self.ManureLUT, 20, self.Crop[LC])  # []
				self.ManureApp3_N[LC] = self.ManureApp3_DM[LC] * self.ManureApp3_N_Conc[LC]	# [Mg/ha] 
				self.ManureApp3_P[LC] = self.ManureApp3_DM[LC] * lookupscalar(self.ManureLUT, 21, self.Crop[LC])	# Mg/ha
				self.ManureApp3_K[LC] = self.ManureApp3_DM[LC] * lookupscalar(self.ManureLUT, 22, self.Crop[LC])	# Mg/ha
				self.ManureApp3_Lignin_Conc[LC] = lookupscalar(self.ManureLUT, 23, self.Crop[LC])	# []
				self.ManureApp3_PP_Conc[LC] = lookupscalar(self.ManureLUT, 24, self.Crop[LC])	 # []
				self.ManureApp3_CT_Conc[LC] = scalar(0) # lookupscalar(self.ManureLUT, 9, self.Crop[LC])	# [] condensed tanins


				self.ManureApp3_MetabShare[LC] = ifthenelse(self.ManureApp3_N_Conc[LC] == 0, 0,
				max(0, min(1, 0.85 - 0.018 * (self.ManureApp3_Lignin_Conc[LC] + self.ManureApp3_PP_Conc[LC]) / self.ManureApp3_N_Conc[LC])))	# []
				self.ManureApp3_Metab_C[LC] = self.ManureApp3_MetabShare[LC] * self.ManureApp3_C[LC]
				self.ManureApp3_Struc_C[LC] = self.ManureApp3_C[LC] - self.ManureApp3_Metab_C[LC]  # [Mg/ha]
				self.ManureApp3_Struc_N[LC] = ifthenelse(self.lit_struc_cn == 0, 0, self.ManureApp3_Struc_C[LC] / self.lit_struc_cn)	 # [Mg/ha]
				self.ManureApp3_Metab_prot_N[LC] = min(0.5, self.ManureApp3_DM[LC] * self.ManureApp3_CT_Conc[LC] * self.PBC_N * self.PBC_N_efficency) # [MgN/ha] potential protected  metab N
				# self.ManureApp3_Metab_prot_N[LC] = min(self.ManureApp3_Metab_prot_N[LC], self.ManureApp3_N[LC] - self.ManureApp3_Struc_N[LC]) # [MgN/ha] actual protected metab N
				self.ManureApp3_Metab_prot_N[LC] = min(self.ManureApp3_Metab_prot_N[LC], (self.ManureApp3_N[LC] - self.ManureApp3_Struc_N[LC]) * 0.8) # [MgN/ha] actual protected metab N
				self.ManureApp3_Metab_prot_C[LC] = self.ManureApp3_Metab_prot_N[LC] * 2.6 # [Mg/ha] 2.6=C:N approx of BSA
				self.ManureApp3_Metab_C[LC] = self.ManureApp3_Metab_C[LC] - self.ManureApp3_Metab_prot_C[LC] # Mg/ha
				self.ManureApp3_Metab_N[LC] = max(0, self.ManureApp3_N[LC] - self.ManureApp3_Struc_N[LC] - self.ManureApp3_Metab_prot_N[LC])	# [Mg/ha]
				self.ManureApp3_Struc_P[LC] = ifthenelse(self.lit_struc_cp == 0, 0, self.ManureApp3_Struc_C[LC] / self.lit_struc_cp)	 # [Mg/ha]
				self.ManureApp3_Metab_P[LC] = max(0, self.ManureApp3_P[LC] - self.ManureApp3_Struc_P[LC])  # [Mg/ha]
			else:
				self.ManureApp3_Metab_C[LC] = self.scalar_map * 0
				self.ManureApp3_Struc_C[LC] = self.scalar_map * 0
				self.ManureApp3_Struc_N[LC] = self.scalar_map * 0
				self.ManureApp3_Metab_N[LC] = self.scalar_map * 0
				self.ManureApp3_Metab_prot_C[LC] = self.scalar_map * 0
				self.ManureApp3_Metab_prot_N[LC] = self.scalar_map * 0
				self.ManureApp3_Struc_P[LC] = self.scalar_map * 0
				self.ManureApp3_Metab_P[LC] = self.scalar_map * 0
				self.ManureApp3_K[LC] = self.scalar_map * 0

			# ----------- Irrigation --------------------------------------------------
			# Create a non-spatial list of all irrigation day 1 events in the catchment
			self.irrigDayOne = pcr2numpy(self.irrigation_day1[LC], -9999)
			uniqueValues = np.unique(self.irrigDayOne)
			irrigDayOneList = list(uniqueValues)
			# print(irrigDayOneList)

			self.irrigDayTwo = pcr2numpy(self.irrigation_day2[LC], -9999)
			uniqueValues = np.unique(self.irrigDayTwo)
			irrigDayTwoList = list(uniqueValues)

			self.irrigDayThree = pcr2numpy(self.irrigation_day3[LC], -9999)
			uniqueValues = np.unique(self.irrigDayThree)
			irrigDayThreeList = list(uniqueValues)

			self.irrigDayFour = pcr2numpy(self.irrigation_day4[LC], -9999)
			uniqueValues = np.unique(self.irrigDayFour)
			irrigDayFourList = list(uniqueValues)

			self.irrigDayFive = pcr2numpy(self.irrigation_day5[LC], -9999)
			uniqueValues = np.unique(self.irrigDayFive)
			irrigDayFiveList = list(uniqueValues)

			self.irrigDaySix = pcr2numpy(self.irrigation_day6[LC], -9999)
			uniqueValues = np.unique(self.irrigDaySix)
			irrigDaySixList = list(uniqueValues)

			self.irrigDaySeven = pcr2numpy(self.irrigation_day7[LC], -9999)
			uniqueValues = np.unique(self.irrigDaySeven)
			irrigDaySevenList = list(uniqueValues)

			self.irrigDayEight = pcr2numpy(self.irrigation_day8[LC], -9999)
			uniqueValues = np.unique(self.irrigDayEight)
			irrigDayEightList = list(uniqueValues)

			self.irrigDayNine = pcr2numpy(self.irrigation_day9[LC], -9999)
			uniqueValues = np.unique(self.irrigDayNine)
			irrigDayNineList = list(uniqueValues)

			self.irrigDayTen = pcr2numpy(self.irrigation_day10[LC], -9999)
			uniqueValues = np.unique(self.irrigDayTen)
			irrigDayTenList = list(uniqueValues)


			# Check if any land use is irrigated today (if not, skip this block)
			if JulianNonSpat in irrigDayOneList:
				self.irrigation_amount1[LC] = ifthenelse(self.JulianDay == self.irrigation_day1[LC], lookupscalar(self.IrrigationLUT, 5, self.LandCoverList[LC]) * (1 - self.irrigation_loss[LC]), 0)	# [Mg/ha]
			else:
				self.irrigation_amount1[LC] = self.scalar_map * 0
			# self.report(self.irrigation_amount1[LC], "Irr1" + lc_string(LC))

			if JulianNonSpat in irrigDayTwoList:
				self.irrigation_amount2[LC] = ifthenelse(self.JulianDay == self.irrigation_day2[LC], lookupscalar(self.IrrigationLUT, 7, self.LandCoverList[LC]) * (1 - self.irrigation_loss[LC]), 0)	# [Mg/ha]
			else:
				self.irrigation_amount2[LC] = self.scalar_map * 0

			if JulianNonSpat in irrigDayThreeList:
				self.irrigation_amount3[LC] = ifthenelse(self.JulianDay == self.irrigation_day3[LC], lookupscalar(self.IrrigationLUT, 9, self.LandCoverList[LC]) * (1 - self.irrigation_loss[LC]), 0)	# [Mg/ha]
			else:
				self.irrigation_amount3[LC] = self.scalar_map * 0

			if JulianNonSpat in irrigDayFourList:
				self.irrigation_amount4[LC] = ifthenelse(self.JulianDay == self.irrigation_day4[LC], lookupscalar(self.IrrigationLUT, 11, self.LandCoverList[LC]) * (1 - self.irrigation_loss[LC]), 0)	# [Mg/ha]
			else:
				self.irrigation_amount4[LC] = self.scalar_map * 0

			if JulianNonSpat in irrigDayFiveList:
				self.irrigation_amount5[LC] = ifthenelse(self.JulianDay == self.irrigation_day5[LC], lookupscalar(self.IrrigationLUT, 13, self.LandCoverList[LC]) * (1 - self.irrigation_loss[LC]), 0)	# [Mg/ha]
			else:
				self.irrigation_amount5[LC] = self.scalar_map * 0

			if JulianNonSpat in irrigDaySixList:
				self.irrigation_amount6[LC] = ifthenelse(self.JulianDay == self.irrigation_day6[LC], lookupscalar(self.IrrigationLUT, 15, self.LandCoverList[LC]) * (1 - self.irrigation_loss[LC]), 0)	# [Mg/ha]
			else:
				self.irrigation_amount6[LC] = self.scalar_map * 0

			if JulianNonSpat in irrigDaySevenList:
				self.irrigation_amount7[LC] = ifthenelse(self.JulianDay == self.irrigation_day7[LC], lookupscalar(self.IrrigationLUT, 17, self.LandCoverList[LC]) * (1 - self.irrigation_loss[LC]), 0)	# [Mg/ha]
			else:
				self.irrigation_amount7[LC] = self.scalar_map * 0

			if JulianNonSpat in irrigDayEightList:
				self.irrigation_amount8[LC] = ifthenelse(self.JulianDay == self.irrigation_day8[LC], lookupscalar(self.IrrigationLUT, 19, self.LandCoverList[LC]) * (1 - self.irrigation_loss[LC]), 0)	# [Mg/ha]
			else:
				self.irrigation_amount8[LC] = self.scalar_map * 0

			# Revision 129: Irrigation option expanded to 10
			if JulianNonSpat in irrigDayNineList:
				self.irrigation_amount9[LC] = ifthenelse(self.JulianDay == self.irrigation_day9[LC], lookupscalar(self.IrrigationLUT, 21, self.LandCoverList[LC]) * (1 - self.irrigation_loss[LC]), 0)	# [Mg/ha]
			else:
				self.irrigation_amount9[LC] = self.scalar_map * 0

			if JulianNonSpat in irrigDayTenList:
				self.irrigation_amount10[LC] = ifthenelse(self.JulianDay == self.irrigation_day10[LC], lookupscalar(self.IrrigationLUT, 23, self.LandCoverList[LC]) * (1 - self.irrigation_loss[LC]), 0)	# [Mg/ha]
			else:
				self.irrigation_amount10[LC] = self.scalar_map * 0


		# ------ Add up fertiliser on SC and IC plants ---------------------------------------------------------------------------------
		if self.IntercropModuleOn == 1:
			self.fert_min_app1_N_t = self.fert_min_app1_N[SC] + ifthenelse(self.intercropped_plot, self.fert_min_app1_N[IC], 0)
			self.fert_min_app2_N_t = self.fert_min_app2_N[SC] + ifthenelse(self.intercropped_plot, self.fert_min_app2_N[IC], 0)
			self.fert_min_app3_N_t = self.fert_min_app3_N[SC] + ifthenelse(self.intercropped_plot, self.fert_min_app3_N[IC], 0)
			self.fert_min_app4_N_t = self.fert_min_app4_N[SC] + ifthenelse(self.intercropped_plot, self.fert_min_app4_N[IC], 0)
			self.fert_min_app5_N_t = self.fert_min_app5_N[SC] + ifthenelse(self.intercropped_plot, self.fert_min_app5_N[IC], 0)
			self.fert_min_app6_N_t = self.fert_min_app6_N[SC] + ifthenelse(self.intercropped_plot, self.fert_min_app6_N[IC], 0)

			self.fert_min_app1_P_t = self.fert_min_app1_P[SC] + ifthenelse(self.intercropped_plot, self.fert_min_app1_P[IC], 0)
			self.fert_min_app2_P_t = self.fert_min_app2_P[SC] + ifthenelse(self.intercropped_plot, self.fert_min_app2_P[IC], 0)
			self.fert_min_app3_P_t = self.fert_min_app3_P[SC] + ifthenelse(self.intercropped_plot, self.fert_min_app3_P[IC], 0)
			self.fert_min_app4_P_t = self.fert_min_app4_P[SC] + ifthenelse(self.intercropped_plot, self.fert_min_app4_P[IC], 0)
			self.fert_min_app5_P_t = self.fert_min_app5_P[SC] + ifthenelse(self.intercropped_plot, self.fert_min_app5_P[IC], 0)
			self.fert_min_app6_P_t = self.fert_min_app6_P[SC] + ifthenelse(self.intercropped_plot, self.fert_min_app6_P[IC], 0)

			self.fert_min_app1_K_t = self.fert_min_app1_K[SC] + ifthenelse(self.intercropped_plot, self.fert_min_app1_K[IC], 0)
			self.fert_min_app2_K_t = self.fert_min_app2_K[SC] + ifthenelse(self.intercropped_plot, self.fert_min_app2_K[IC], 0)
			self.fert_min_app3_K_t = self.fert_min_app3_K[SC] + ifthenelse(self.intercropped_plot, self.fert_min_app3_K[IC], 0)
			self.fert_min_app4_K_t = self.fert_min_app4_K[SC] + ifthenelse(self.intercropped_plot, self.fert_min_app4_K[IC], 0)
			self.fert_min_app5_K_t = self.fert_min_app5_K[SC] + ifthenelse(self.intercropped_plot, self.fert_min_app5_K[IC], 0)
			self.fert_min_app6_K_t = self.fert_min_app6_K[SC] + ifthenelse(self.intercropped_plot, self.fert_min_app6_K[IC], 0)

		else:
			self.fert_min_app1_N_t = self.fert_min_app1_N[SC]
			self.fert_min_app2_N_t = self.fert_min_app2_N[SC]
			self.fert_min_app3_N_t = self.fert_min_app3_N[SC]
			self.fert_min_app4_N_t = self.fert_min_app4_N[SC]
			self.fert_min_app5_N_t = self.fert_min_app5_N[SC]
			self.fert_min_app6_N_t = self.fert_min_app6_N[SC]

			self.fert_min_app1_P_t = self.fert_min_app1_P[SC]
			self.fert_min_app2_P_t = self.fert_min_app2_P[SC]
			self.fert_min_app3_P_t = self.fert_min_app3_P[SC]
			self.fert_min_app4_P_t = self.fert_min_app4_P[SC]
			self.fert_min_app5_P_t = self.fert_min_app5_P[SC]
			self.fert_min_app6_P_t = self.fert_min_app6_P[SC]

			self.fert_min_app1_K_t = self.fert_min_app1_K[SC]
			self.fert_min_app2_K_t = self.fert_min_app2_K[SC]
			self.fert_min_app3_K_t = self.fert_min_app3_K[SC]
			self.fert_min_app4_K_t = self.fert_min_app4_K[SC]
			self.fert_min_app5_K_t = self.fert_min_app5_K[SC]
			self.fert_min_app6_K_t = self.fert_min_app6_K[SC]

		# ------ Add up irrigation on SC and IC plants ---------------------------------------------------------------------------------
		if self.IntercropModuleOn == 1:
			self.irrigation_amount1_t = self.irrigation_amount1[SC] + ifthenelse(self.intercropped_plot, self.irrigation_amount1[IC], 0)
			self.irrigation_amount2_t = self.irrigation_amount2[SC] + ifthenelse(self.intercropped_plot, self.irrigation_amount2[IC], 0)
			self.irrigation_amount3_t = self.irrigation_amount3[SC] + ifthenelse(self.intercropped_plot, self.irrigation_amount3[IC], 0)
			self.irrigation_amount4_t = self.irrigation_amount4[SC] + ifthenelse(self.intercropped_plot, self.irrigation_amount4[IC], 0)
			self.irrigation_amount5_t = self.irrigation_amount5[SC] + ifthenelse(self.intercropped_plot, self.irrigation_amount5[IC], 0)
			self.irrigation_amount6_t = self.irrigation_amount6[SC] + ifthenelse(self.intercropped_plot, self.irrigation_amount6[IC], 0)
			self.irrigation_amount7_t = self.irrigation_amount7[SC] + ifthenelse(self.intercropped_plot, self.irrigation_amount7[IC], 0)
			self.irrigation_amount8_t = self.irrigation_amount8[SC] + ifthenelse(self.intercropped_plot, self.irrigation_amount8[IC], 0)
			self.irrigation_amount9_t = self.irrigation_amount9[SC] + ifthenelse(self.intercropped_plot, self.irrigation_amount9[IC], 0)
			self.irrigation_amount10_t = self.irrigation_amount10[SC] + ifthenelse(self.intercropped_plot, self.irrigation_amount10[IC], 0)
		else:
			self.irrigation_amount1_t = self.irrigation_amount1[SC]
			self.irrigation_amount2_t = self.irrigation_amount2[SC]
			self.irrigation_amount3_t = self.irrigation_amount3[SC]
			self.irrigation_amount4_t = self.irrigation_amount4[SC]
			self.irrigation_amount5_t = self.irrigation_amount5[SC]
			self.irrigation_amount6_t = self.irrigation_amount6[SC]
			self.irrigation_amount7_t = self.irrigation_amount7[SC]
			self.irrigation_amount8_t = self.irrigation_amount8[SC]
			self.irrigation_amount9_t = self.irrigation_amount9[SC]
			self.irrigation_amount10_t = self.irrigation_amount10[SC]

		self.irrigation_amount_t = self.irrigation_amount1_t + self.irrigation_amount2_t + self.irrigation_amount3_t + self.irrigation_amount4_t\
		+ self.irrigation_amount5_t + self.irrigation_amount6_t + self.irrigation_amount7_t + self.irrigation_amount8_t + self.irrigation_amount9_t + self.irrigation_amount10_t # [mm/day]

		# §§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§
		# §§§§§§ LAND COVERS and PLANT GROWTH §§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§
		# §§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§
			# ------ Crop rotation block	  ---------------------------------------------------------------------------------------------
			# Assign parameters of a second crop to land uses, if a second crop is planted (this is checked on every PlantDay)
		for LC in range(self.IC_rounds):
			# ------ Extract list of planting days	------------------------------------------------------------------------------------
			if LC == SC:
				PlantDay1SC = pcr2numpy(self.PlantingDay1[SC], -9999)
				PlantDay2SC = pcr2numpy(self.PlantingDay2[SC], -9999)
				PlantDay1SCList = list(np.unique(PlantDay1SC))
				PlantDay2SCList = list(np.unique(PlantDay2SC))
				allPlantDaysList = (sorted(set(PlantDay1SCList + PlantDay2SCList))[1:])
				if self.currentTimeStep() == 1:
					print("SC planting days are on days %s" % allPlantDaysList)
				#self.report(self.PlantingDay2[LC], "pd2" + lc_string(LC))
				#self.report(self.SecondCropID[LC], "c2id" + lc_string(LC))

			if LC == IC:
				PlantDay1IC = pcr2numpy(self.PlantingDay1[IC], -9999)
				PlantDay2IC = pcr2numpy(self.PlantingDay2[IC], -9999)
				PlantDay1ICList = list(np.unique(PlantDay1IC))
				PlantDay2ICList = list(np.unique(PlantDay2IC))
				allPlantDaysList = (sorted(set(PlantDay1SCList + PlantDay2SCList + PlantDay1ICList + PlantDay2ICList))[2:])
				if self.currentTimeStep() == 1:
					print("IC planting days are on days %s" % allPlantDaysList)


			# Update LC and management parameters on planting days
			if JulianNonSpat in allPlantDaysList:
				# print("JulianNonSpat is %s" % JulianNonSpat)
				print("Julian day %s" % JulianNonSpat)
				self.SecondCrop[LC] = ifthenelse(self.SecondCropID[LC] == 0,
				self.LandCoverList[LC], nominal(self.SecondCropID[LC]))
				self.SecondCropID[LC] = lookupscalar(self.ManagementLUT, 15, self.LandCoverList[LC])
				self.Crop[LC] = ifthenelse(pcrand(self.JulianDay == self.PlantingDay1[LC], self.veg_per[LC] == False), self.LandCoverList[LC],
				ifthenelse(pcrand(self.JulianDay == self.PlantingDay2[LC], self.veg_per[LC] == False), self.SecondCrop[LC], self.Crop[LC]))

				#self.report(self.SecondCrop[SC], "scSC")
				#self.report(nominal(self.SecondCropID[SC]), "scidSC")
				#self.report(self.RotationMember[SC], "rm0SC")
				#self.report(self.PlantingDay2[SC], "pd20SC")
				#self.report(self.SecondCrop[LC], "sc" + lc_string(LC))
				#self.report(self.SecondCropID[LC], "scid" + lc_string(LC))
				#self.report(self.PlantingDay1[LC], "pld1" + lc_string(LC))
				#self.report(self.PlantingDay2[LC], "pld2" + lc_string(LC))
				#self.report(self.LandCoverList[LC], "lcl" + lc_string(LC))
				#self.report(self.veg_per[LC], "vegp" + lc_string(LC))
				#self.report(self.Crop[LC], "crop" + lc_string(LC))

			# --------- Read in lut from module on planting days  ----------------------------------------------------------------------
				self.read_in_lc_lut(LC)
				
				# Adjusting to high density planting where crown_rad_ini is larger than RowDistance or RowDistanceWithin
				self.crown_rad_ini[LC] = min(sqrt(10000 / self.plant_dens[LC] / self.PI),
				ifthenelse(pcrand(self.RowDistanceWithin[LC] >= self.crown_rad_ini[LC] * 2, self.RowDistance[LC] >= self.crown_rad_ini[LC] * 2), self.crown_rad_ini[LC],
				sqrt((min(self.RowDistance[LC], self.crown_rad_ini[LC] * 2) * min(self.RowDistanceWithin[LC], self.crown_rad_ini[LC] * 2)) / self.PI))) 

				self.CrownCoverAreaMax[LC] = ifthenelse(pcrand(self.RowDistanceWithin[LC] >= self.CrownRadiusMax[LC] * 2,
				self.RowDistance[LC] >= self.CrownRadiusMax[LC] * 2), (self.CrownRadiusMax[LC]) ** 2 * self.PI * self.plant_dens[LC],
				min(self.RowDistance[LC], self.CrownRadiusMax[LC] * 2) * min(self.RowDistanceWithin[LC], self.CrownRadiusMax[LC] * 2) * self.plant_dens[LC])

			# self.report(self.SecondCrop[LC], "sc" + lc_string(LC))

			# Genetic root system shape (e.g. tap root, shallow rooting); describes the dimension of the root system cylinder per horizon. Does not imply conical shape per horizon
			self.rt_sys_shape[LC] = ifthenelse(self.rootSysDepthMax[LC] == 0, 0.5, self.rt_sys_rad_max[LC] / self.rootSysDepthMax[LC])	# [cm / cm]

			# We limit the crown to dbh for cases of radical pruning
			self.CrownRadius[LC] = ifthenelse(self.veg_per[LC], max(self.DBH[LC] / 100., self.CrownRadius[LC]), 0)	# [m]
			self.CrownCoverAreaFraction[LC] = min(1, (self.plant_dens[LC] * self.CrownRadius[LC] ** 2 * self.PI) / 10000)	 # [] 

			# Radius-height proportion of the canopy
			self.rh_ratio_crown[LC] = ifthenelse(self.h_crown[LC] == 0, 0.5, self.CrownRadius[LC] / self.h_crown[LC])	# []

			# §§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§
			# §§§§§§ LUCIA PLANT PHYSIOLOGY §§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§
			# §§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§
			# --------------------------------------------------------------------------------------------------------------------------
			# ------ Development D[LC]		--------------------------------------------------------------------------------------------
			# --------------------------------------------------------------------------------------------------------------------------
		for LC in range(self.IC_rounds):
			# ------ Temperature sums  -------------------------------------------------------------------------------------------------
			self.dTcum[LC] = ifthenelse(self.T < self.TDbase[LC], 0, self.T - self.TDbase[LC])	# [degreedays]
			self.dTcum[LC] = ifthenelse(self.T > self.TDmax1[LC], self.TDmax1[LC] - self.TDbase[LC], self.dTcum[LC])  # [degreedays]
			# Alternative 1 (WOFOST/CGMS): Degreedays don't accumulate beyond Tmax1
			#self.dTcum[LC] = ifthenelse(self.T > self.TDmax2[LC], 0, self.dTcum[LC])	 # [degreedays]
			# Alternative 2 (GC Wan Thong case): Degreedays accumulate beyond Tmax1: Update according to McMaster, G. S. & Wilhelm, W. Growing degree-days: one equation, two interpretations. Agricultural and Forest Meteorology 87, 291–300 (1997).
			self.dTcum[LC] = ifthenelse(self.T > self.TDmax2[LC], self.TDmax2[LC] - self.TDbase[LC], self.dTcum[LC])
			
			self.Tcum[LC] = ifthenelse(self.veg_per[LC], self.Tcum[LC] + max(0, self.dTcum[LC]), 0)	 # [degreedays]
			
			# Perennials are set back to beginning of vegetative phase after maturity
			self.Tcum[LC] = ifthenelse(pcrand(self.annual[LC] == boolean(0), self.setback_devstage[LC]),\
			#scalar(0), self.Tcum[LC])
			scalar(0.001), self.Tcum[LC])  # needed

		for module in self.modules:
			if callable(getattr(module, 'readGrasslandTcumDorm', None)):
				module.readGrasslandTcumDorm(self, LC)

		for LC in range(self.IC_rounds):
			# Plants are set to beginning of generative phase when dormant
			self.Tcum[LC] = ifthenelse(pcror(self.DormancyFactor[LC] >= 1, self.setback_devstage[LC]),
			ifthenelse(self.grassland_sink_switch[LC], self.DD2Flower[LC], scalar(0.001)), self.Tcum[LC])	 # [degreedays] update after jump

			self.D[LC] = ifthenelse(self.veg_per[LC], ifthenelse(self.annual[LC],\
			ifthenelse(self.Tcum[LC] <= self.DD2Flower[LC], self.Tcum[LC] / self.DD2Flower[LC],\
			1 + (self.Tcum[LC] - self.DD2Flower[LC]) / (self.DD2Harvest[LC] - self.DD2Flower[LC])),
			ifthenelse(self.PlantAge[LC] < self.Day1stFlower[LC], self.PlantAge[LC] / self.Day1stFlower[LC],\
			ifthenelse(self.Tcum[LC] < self.DD2Flower[LC], self.Tcum[LC] / self.DD2Flower[LC],\
			ifthenelse(pcror(self.JulianDay < self.StartFlowPer[LC], self.JulianDay > self.EndFlowPer[LC]), min(1., self.D[LC]),
			1 + (self.Tcum[LC] - self.DD2Flower[LC]) / (self.DD2Harvest[LC] - self.DD2Flower[LC]))))), 0)	# perennials

			# Switch to set	D back to 0 or 1 after maturity
			self.setback_devstage[LC] = boolean(ifthenelse(pcror(self.annual[LC], self.D[LC] < 2.), scalar(0), 1))
			self.D[LC] = min(2., self.D[LC]) 
			self.DSCtss.sample(self.D[SC])
			# self.report(self.D[LC], "d" + lc_string(LC))
			# self.report(self.DD2Harvest[LC], "DD2h" + lc_string(LC))
			# self.report(self.DD2Flower[LC], "DD2f" + lc_string(LC))
			# self.report(self.Day1stFlower[LC], "D1F" + lc_string(LC))
			# self.report(self.PlantAge[LC], "age" + lc_string(LC))
			# Yield at maturity
			self.Yield[LC] = ifthenelse(self.D[LC] == 2., self.w_so[LC], 0)	# [Mg/ha]
			# self.yieldSCtss.sample(self.Yield[SC])
			# Cumulative yield over the season and harvest index
			self.YieldCum[LC] = ifthenelse(self.JulianDay == self.PlantingDay1[LC], 0, self.YieldCum[LC] + self.Yield[LC])	# [Mg/ha]
			self.yieldcmSCtss.sample(self.YieldCum[SC])
			self.HarvestIndex[LC] = ifthenelse(self.agb[LC] == 0, 0, self.w_so[LC] / self.agb[LC])

			if self.isMPMAS() or self.isMLL():
				# After communication to MPMAS reset yield report to zero
				self.monthly_yieldCum[LC] = ifthenelse(self.curr_day == 2, \
				self.scalar_map * 0, self.monthly_yieldCum[LC] + self.Yield[LC])
				
				# Report monthly yield and overall AGB as exported to MPMAS (can be 1st or 2nd crop)
				if self.curr_day == 1:
					# Output needed for coupling, do not comment out
					self.report(self.monthly_yieldCum[LC], "monY" + lc_string(LC))
					self.report(self.agb_t, "agbMAS")

			# ------ Report yields of first and second rotation member (before planting next crop) -------------------------------------
			if self.SecondCrop_On == 1:
				self.FirstYield[LC] = ifthenelse(self.JulianDay + 1 == self.PlantingDay2[LC], self.YieldCum[LC], 0)
				# self.report(self.FirstYield[LC], "firY" + lc_string(LC))
				self.SecondYield[LC] = ifthenelse(self.JulianDay + 1 == self.PlantingDay1[LC], max(0, self.YieldCum[LC] - self.FirstYield[LC]), 0)
				# self.report(self.SecondYield[LC], "secY" + lc_string(LC))
			
			# §§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§
			# §§§§§§ SOLE / INTERCROP ABOVEGROUND §§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§
			# §§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§
			# Total direct radiation
			self.k_dirtotal[LC] = self.k_dirblack * sqrt(1 - self.AlbedoPlant[LC])	# []
			# self.report(self.k_dirtotal[LC], "kdt" + lc_string(LC))
		# This block has to stay outside the intercrop (LC) loop
		if self.IntercropModuleOn == 1:
			# Vertical difference from top of taller species to canopy centre of lower species
			self.diff_ht_top_mid = ifthenelse(self.intercropped_plot, ifthenelse(self.HeightPlant[SC] > self.HeightPlant[IC],
			self.HeightPlant[SC] - (self.HeightPlant[IC] - scalar(0.5) * self.h_crown[IC]),
			ifthenelse(self.HeightPlant[SC] < self.HeightPlant[IC],
			self.HeightPlant[IC] - (self.HeightPlant[SC] - scalar(0.5) * self.h_crown[SC]), 0)), 0)	# [m]
			# self.report(self.diff_ht_top_mid, "dif2tm")
			
			# Angle between horizontal and the line from tip of taller plant to canopy centre of lower plant (or zone of interplanted species)
			# * 180 / self.PI() converts radians to degrees (see setglobaloption("radians"))
			# 0.5 * self.RowDistance[SC] accounts for multiple rows of smaller species (in contrast to interSpeciesDist).
			self.beta_triangle_rad = ifthenelse(self.intercropped_plot,\
			ifthenelse(self.HeightPlant[SC] >= self.HeightPlant[IC],
			scalar(atan(self.diff_ht_top_mid / (0.5 * self.RowDistance[SC]))) * 180 / self.PI,
			scalar(atan(self.diff_ht_top_mid / (0.5 * self.RowDistance[IC]))) * 180 / self.PI), 0) # [degrees]
			# self.report(self.beta_triangle_rad, "betrad")
                
            #--------------- Angle beta for rounded canopies (tangent) ---------------------------------------------------------
			# Select taller species and assign its crown radius
			self.r_taller_sp = ifthenelse(self.HeightPlant[SC] >= self.HeightPlant[IC], self.CrownRadius[SC], self.CrownRadius[IC])	 # [m]
			# Average height between both species. In places without intercropping average height is sole crop height:
			self.averageHSpecies = ifthenelse(self.intercropped_plot, (self.HeightPlant[SC] + self.HeightPlant[IC]) / 2., self.HeightPlant[SC])

			# Select r/h proportion of the taller species for further calculations
			self.rhRatioHigherSp = ifthenelse(self.HeightPlant[SC] >= self.HeightPlant[IC], self.rh_ratio_crown[SC], self.rh_ratio_crown[IC])	# []
			
			# Tangent angle: Angle canopy tangent taller species to centre lower species, empirical
			self.beta_tangent = ifthenelse(self.HeightPlant[SC] >= self.HeightPlant[IC],
			max(0, 18.84683 - 3.5423 * (0.5 * self.RowDistance[SC]) + 4.68216 * self.diff_ht_top_mid + 0.8765 * self.beta_triangle_rad + 2.27907 * self.rhRatioHigherSp),	# [degrees]
			max(0, 18.84683 - 3.5423 * (0.5 * self.RowDistance[IC]) + 4.68216 * self.diff_ht_top_mid + 0.8765 * self.beta_triangle_rad + 2.27907 * self.rhRatioHigherSp))	# [degrees]
			# self.report(self.beta_tangent, "bettan")
			
			# Tangent angle improved, i.e. limited to 90 degrees
			self.beta_tangent_imp = ifthenelse(self.HeightPlant[SC] >= self.HeightPlant[IC],
			max(0, min(90, ifthenelse(self.r_taller_sp >= self.RowDistance[SC] / 2., 90, self.beta_tangent))),
			max(0, min(90, ifthenelse(self.r_taller_sp >= self.RowDistance[IC] / 2., 90, self.beta_tangent))))	 # [degrees]
			# self.report(self.beta_tangent_imp, "bettai")

			# ------------------------- Orientation of plant rows ----------------------------------------------------------------------
			# Tangent under given row direction, without intraspecific competition
			# To see the maximum shading effect, orientation should be parameterised to 90 degrees
			self.beta_direction = self.beta_tangent_imp / 90. * self.mod_orientation  # [degrees]
			# self.report(self.beta_direction, "betdir")

			# ------------------------ Diurnal variations of PAR -----------------------------------------------------------------------
			# PAR is a sinusoidal function with maximumm at noon (90°) and 0 at 0° zenith (?) angle.
			# Conversion factor from beta to a normalised x value (share of 1)
			self.beta_norm = 1 / 90. * self.beta_direction
			# self.report(self.beta_norm, "betnor")

			# Conversion of the integral into cumulative function scaled to daily PAR gives potential PAR (w/out shade) during 2 beta angles
			# Same function for direct and diffuse light
			self.PARdir_pot_2_beta = ifthenelse(self.HeightPlant[SC] == self.HeightPlant[IC], 0,
			self.PARdirect_T / (1 + exp(-(self.beta_norm - 0.5244) / 0.177)))	 # [W / m^2]

			self.PARdiff_pot_2_beta = ifthenelse(self.HeightPlant[SC] == self.HeightPlant[IC], 0,
			self.PARdiffuse_T / (1 + exp(-(self.beta_norm - 0.5244) / 0.177)))	# [W / m^2]

			# Calculation of gamma (daily time under open skies). Test: PARdir_pot_2_beta + PARdir_2_gamma = PARdirect
			self.PARdir_2_gamma = self.PARdirect_T - self.PARdir_pot_2_beta	 # [W / m^2]
			self.PARdiff_2_gamma = self.PARdiffuse_T - self.PARdiff_pot_2_beta	# [W / m^2]
			# self.report(self.PARdir_2_gamma, "pard2g")

			# -------------------------- Light available for both species --------------------------------------------------------------
			# Light transmission as a function of extinction factor k and LAI of the taller species at given shading angle beta
			self.PARdir_underCanopy = ifthenelse(self.HeightPlant[SC] > self.HeightPlant[IC],
			self.PARdir_pot_2_beta * exp(- self.k_dirtotal[SC] * self.lai_plant[SC]),
			ifthenelse(self.HeightPlant[SC] < self.HeightPlant[IC], self.PARdir_pot_2_beta * exp(-self.k_dirtotal[IC] * self.lai_plant[IC]), 0))  # [W / m^2]
			# self.report(self.PARdir_underCanopy, "parduC")

			self.PARdiff_underCanopy = ifthenelse(self.HeightPlant[SC] > self.HeightPlant[IC],
			self.PARdiff_pot_2_beta * exp(-self.k_diff * self.lai_plant[SC]),
			ifthenelse(self.HeightPlant[SC] < self.HeightPlant[IC], self.PARdiff_pot_2_beta * exp(-self.k_diff * self.lai_plant[IC]), 0))  # [W / m^2]

			# PAR for the lower species as the sum of sunlight during beta and gamma angles of the day
			self.PARdir_lower = ifthenelse(self.intercropped_plot, self.PARdir_2_gamma + self.PARdir_underCanopy, 0)
			self.PARdiff_lower = ifthenelse(self.intercropped_plot, self.PARdiff_2_gamma + self.PARdiff_underCanopy, 0)	 # [W / m^2]

			self.PARdir_relative = ifthenelse(self.PARdirect_T == 0, 0, self.PARdir_lower / self.PARdirect_T)
			self.PARdiff_relative = ifthenelse(self.PARdiffuse_T == 0, 0, self.PARdiff_lower / self.PARdiffuse_T)
			# ------ Light stress of intercrop  -------------------------------------------------------------------------------------
			self.constr_light_LC = (self.PARdir_relative + self.PARdiff_relative) / 2  # [] relative for lower species

			# These variables are for the erodep module
			self.height_trunk_min = ifthenelse(self.intercropped_plot, min(self.HeightTrunk[SC], self.HeightTrunk[IC]), self.HeightTrunk[SC])
			self.h_crown_min = ifthenelse(self.intercropped_plot, min(self.h_crown[SC], self.h_crown[IC]), self.h_crown[SC])

		else:
			self.averageHSpecies = self.HeightPlant[SC]
			self.PARdir_lower = self.PARdirect_T
			self.PARdiff_lower = self.PARdiffuse_T
			self.beta_triangle_rad = scalar(0)
			self.height_trunk_min = self.HeightTrunk[SC]
			self.h_crown_min = self.h_crown[SC]
		for LC in range(self.IC_rounds):
			if LC == SC:
				self.PARdirect[LC] = ifthenelse(self.HeightPlant[LC] < self.averageHSpecies, self.PARdir_lower, self.PARdirect_T)
				self.PARdiffuse[LC] = ifthenelse(self.HeightPlant[LC] < self.averageHSpecies, self.PARdiff_lower, self.PARdiffuse_T)
			if LC == IC:
				self.PARdirect[LC] = ifthenelse(pcrand(self.intercropped_plot, self.veg_per[LC]),
				ifthenelse(self.HeightPlant[LC] < self.averageHSpecies, self.PARdir_lower, self.PARdirect_T), 0)
				self.PARdiffuse[LC] = ifthenelse(pcrand(self.intercropped_plot, self.veg_per[LC]),
				ifthenelse(self.HeightPlant[LC] < self.averageHSpecies, self.PARdiff_lower, self.PARdiffuse_T), 0)

			# Factor that adapts canopy shape to shading (sun-loving plants will stretch as r/h will be reduced)
			# High betarad (close to 90, corresponding to dense stands) will induce a stretching effect through reduction of self.CrownShape
			self.ShadeToleranceFactor[LC] = ifthenelse(pcror(self.beta_triangle_rad == 0, self.HeightPlant[LC] >= self.averageHSpecies),
			scalar(1), self.beta_triangle_rad / 90. * (0.998 + self.ShadeToleranceInput[LC] * 0.002))
			# Shade factor < 1 leads to lower shape factor, i.e. relatively taller canopy
			self.CrownShape[LC] = ifthenelse(self.veg_per[LC],
			# min(3, max(0.01, ifthenelse(pcrand(self.HeightPlant[LC] < self.averageHSpecies, self.PlantPlant != 1),
			# allow 0 for non-tree cops  with no crown, e.g. maize
			min(3, max(0.0, ifthenelse(pcrand(self.HeightPlant[LC] < self.averageHSpecies, self.PlantPlant != 1),
			-0.01 * (1 - self.ShadeToleranceFactor[LC]), 0) + lookupscalar(self.CanopyStructureLUT, 7, self.Crop[LC]))), 1)	# [] Crown (Radius/Height) ratio
			# self.report(self.CrownShape[LC], "crshap" + lc_string(LC))

			# §§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§
			# §§§§§§ Assimilation and Dry Matter Production (WOFOST/CGMS-based; see Supit 2003) §§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§
			# §§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§
			# Reflection of a horizontal leaf
			self.ReflHorLeaf[LC] = ifthenelse(self.AlbedoPlant[LC] >= 1, 1,
			(1 - sqrt(1 - self.AlbedoPlant[LC])) / (1. + sqrt(1 - self.AlbedoPlant[LC])))	 # []
			
			# Supit: Reflection coefficient of a green leaf canopy (ReflSpherCan): Part of the total incoming photosynthetically active radiation flux is reflected by the canopy.
			# The reflection coefficient is defined as fraction of the downward radiation flux that is reflected by the whole canopy.
			# The first term denotes the canopy reflection of horizontal leaves and the second term is the approximate correction factor for a spherical leaf angle distribution.
			# Different sinbeta refer to sun elevation at different day times - integration over the day.
			# Reflection coefficient of a green leaf canopy with a random spherical leaf angle according to Goudriaan (1977)
			self.ReflSpherCan1[LC] = ifthenelse(pcror(self.veg_per[LC] == boolean(0), 1.6 * self.sinbeta1 == -1), 0, self.ReflHorLeaf[LC] * 2 / (1 + 1.6 * self.sinbeta1))	 # []
			self.ReflSpherCan2[LC] = ifthenelse(pcror(self.veg_per[LC] == boolean(0), 1.6 * self.sinbeta2 == -1), 0, self.ReflHorLeaf[LC] * 2 / (1 + 1.6 * self.sinbeta2))
			self.ReflSpherCan3[LC] = ifthenelse(pcror(self.veg_per[LC] == boolean(0), 1.6 * self.sinbeta3 == -1), 0, self.ReflHorLeaf[LC] * 2 / (1 + 1.6 * self.sinbeta3))
			# Integration over 3 canopy layers:
			self.ReflSpherCan[LC] = self.ReflSpherCan1[LC] * 0.2777778 + self.ReflSpherCan2[LC] * 0.4444444 + self.ReflSpherCan3[LC] * 0.2777778
			
			# Total direct radiation flux. k_dirblack is absorption of a "black" leaf without reflection and transmission
			self.k_dirtotal[LC] = self.k_dirblack * sqrt(1 - self.AlbedoPlant[LC])	# []

			# ------ Gaussian integration over three canopy depths ---------------------------------------------------------------------
			# LAI_i = (0.5 + i * sqrt(0.15)), where i takes values -1, 0, 1 for the three layers
			self.LAI1[LC] = self.lai_plant[LC] * 0.1127017	# []
			self.LAI2[LC] = self.lai_plant[LC] * 0.5
			self.LAI3[LC] = self.lai_plant[LC] * 0.8872983
			
			# Supit: Diffuse and direct radiation fluxes are associated with different extinction coefficients, resulting in different light profiles within the canopy.
			# Therefore three different radiation fluxes are distinguished (see below, a), b) and c))
			# a) Diffuse flux, with extinction coefficient k_diff; integrated over 3 canopy layers
			self.DiffPARAbsorbed1[LC] = ifthenelse(self.veg_per[LC], (1 - self.ReflSpherCan[LC]) * self.PARdiffuse[LC] * self.k_diff * exp(-self.k_diff * self.LAI1[LC]), 0)  # [J m^ - 2 s^ - 1] = [W m^ - 2]
			self.DiffPARAbsorbed2[LC] = ifthenelse(self.veg_per[LC], (1 - self.ReflSpherCan[LC]) * self.PARdiffuse[LC] * self.k_diff * exp(-self.k_diff * self.LAI2[LC]), 0)
			self.DiffPARAbsorbed3[LC] = ifthenelse(self.veg_per[LC], (1 - self.ReflSpherCan[LC]) * self.PARdiffuse[LC] * self.k_diff * exp(-self.k_diff * self.LAI3[LC]), 0)
			# b) Total direct flux, with extinction coefficient k_dirtotal; integrated over 3 canopy layers
			self.DirOrigAbsPAR1[LC] = ifthenelse(self.veg_per[LC], (1 - self.ReflSpherCan[LC]) * self.PARdirect[LC] * self.k_dirtotal[LC] * exp(-self.k_dirtotal[LC] * self.LAI1[LC]), 0)  # [W m^ - 2]
			self.DirOrigAbsPAR2[LC] = ifthenelse(self.veg_per[LC], (1 - self.ReflSpherCan[LC]) * self.PARdirect[LC] * self.k_dirtotal[LC] * exp(-self.k_dirtotal[LC] * self.LAI2[LC]), 0)
			self.DirOrigAbsPAR3[LC] = ifthenelse(self.veg_per[LC], (1 - self.ReflSpherCan[LC]) * self.PARdirect[LC] * self.k_dirtotal[LC] * exp(-self.k_dirtotal[LC] * self.LAI3[LC]), 0)
			# c) Direct component of direct flux, with extinction coefficient k_dirblack; integrated over 3 canopy layers
			self.DirLightAbsPAR1[LC] = ifthenelse(self.veg_per[LC], (1 - self.AlbedoPlant[LC]) * self.PARdirect[LC] * self.k_dirblack * exp(-self.k_dirblack * self.LAI1[LC]), 0)	# [W m^ - 2]
			self.DirLightAbsPAR2[LC] = ifthenelse(self.veg_per[LC], (1 - self.AlbedoPlant[LC]) * self.PARdirect[LC] * self.k_dirblack * exp(-self.k_dirblack * self.LAI2[LC]), 0)
			self.DirLightAbsPAR3[LC] = ifthenelse(self.veg_per[LC], (1 - self.AlbedoPlant[LC]) * self.PARdirect[LC] * self.k_dirblack * exp(-self.k_dirblack * self.LAI3[LC]), 0)

			# Total absorbed flux for shaded leaves = absorbed diffuse radiation and absorbed diffuse radiation of indirect component of direct radiation (absorbed flux of total radiation minus the absorbed flux of the direct component of the direct radiation); integrated over 3 canopy layers
			self.TotShadedLeafAbsPAR1[LC] = ifthenelse(self.veg_per[LC], self.DiffPARAbsorbed1[LC] + self.DirOrigAbsPAR1[LC] - self.DirLightAbsPAR1[LC], 0)	 # [W m^ - 2]
			self.TotShadedLeafAbsPAR2[LC] = ifthenelse(self.veg_per[LC], self.DiffPARAbsorbed2[LC] + self.DirOrigAbsPAR2[LC] - self.DirLightAbsPAR2[LC], 0)
			self.TotShadedLeafAbsPAR3[LC] = ifthenelse(self.veg_per[LC], self.DiffPARAbsorbed3[LC] + self.DirOrigAbsPAR3[LC] - self.DirLightAbsPAR3[LC], 0)

			# Direct flux absorbed by sun leaves, integrated over 3 different day times (sun elevation sin beta)
			self.AbsorpSunLeaf1[LC] = ifthenelse(pcror(self.veg_per[LC] == boolean(0), self.sinbeta1 == 0), 0, (1 - self.AlbedoPlant[LC]) * self.PARdirect[LC] / self.sinbeta1)	 # [W m^ - 2]
			self.AbsorpSunLeaf2[LC] = ifthenelse(pcror(self.veg_per[LC] == boolean(0), self.sinbeta2 == 0), 0, (1 - self.AlbedoPlant[LC]) * self.PARdirect[LC] / self.sinbeta2)
			self.AbsorpSunLeaf3[LC] = ifthenelse(pcror(self.veg_per[LC] == boolean(0), self.sinbeta3 == 0), 0, (1 - self.AlbedoPlant[LC]) * self.PARdirect[LC] / self.sinbeta3)

			self.TempAdjFactor[LC] = ifthenelse(pcror(self.Toptlow[LC] == 0, self.T < self.TDbase[LC]), 0,
			ifthenelse(self.T < self.Toptlow[LC], 1 / (self.Toptlow[LC] - self.TDbase[LC]) * (self.T - self.TDbase[LC]),
			ifthenelse(self.T <= self.TDmax1[LC], 1, max(0, 1 - 1. / (self.TDmax2[LC] - self.TDmax1[LC]) * (self.T - self.TDmax1[LC])))))
			# self.report(self.TempAdjFactor[LC], "taf" + lc_string(LC))

			# ------ From here on mass units are in [Mg/ha]	  --------------------------------------------------------------------------
			# Maximum assimilaton rate in [MgCH2O ha - 1 h - 1]
			self.AMD[LC] = ifthenelse(self.veg_per[LC] == boolean(0), 0,
			0.001 * self.TempAdjFactor[LC]
			* ifthenelse(self.D[LC] <= self.AMD_D1[LC], self.AMD_P1[LC],
			ifthenelse(self.D[LC] >= self.AMD_D2[LC], self.AMD_P2[LC],
			(self.AMD_P2[LC] - self.AMD_P1[LC]) / (self.AMD_D2[LC] - self.AMD_D1[LC])
			* self.D[LC] + (self.AMD_P1[LC] - (self.AMD_P2[LC] - self.AMD_P1[LC])
			/ (self.AMD_D2[LC] - self.AMD_D1[LC]) * self.AMD_D1[LC]))))
			
			# For gross photosynthesis modelled around 1.8 (30°C) to 2.8 (10°C) gC per MJ PAR
			# Ebd.: Russell et al (1989), in a review of empirical studies, found measured values of LUE for crop ecosystems of 1.1 - 1.4 gC / MJ IPAR.
			# Cannell et al (1987) measured values of 1.58 and 1.13 gC / MJ IPAR for stands of short-rotation willows, growing with and without irrigation.
			# Ruimy et al (1994) 0.6 gC/MJ IPAR for tropical and subtropical forests.
			# Runyon (1994) Oregon forests. 0.7 - 2.17 g biomass / MJ NPP, whereby BGB is > AGB
			# All these data refer to net biomass / C, while here gross assimilation is calculated. Respiration can be 30-70% of gross (Haxeltine), this has to be compensated in the LUE
			# EFFTB in WOFOST is given around 0.4-0.5 kg/ha/h/J*m2*s, depending on crop and temperature
			# 1 gC / MJ corresponds to 0.00072 [(Mg biomass / ha / h) / (J / m2 /s)]. http://www.onlineconversion.com/energy.htm : 1 watthour = 0.0036 megajoule
			# 1gC/MJ = 0.0000857 (Mg biomass/ha/h)/(W/sqm) at 0.42gC/g biomass
			
			# Light use efficiency of shaded and sun leaves
			# Haxeltine & Prentice (1996): Decrease of LUE with increasing PAR und temperature; shade leaves more efficient than sun leaves.
			# Medlyn (1997). Tree Physiology 18:167-176. LUE inverse function of PAR. At PAR 200µmol/sqm/s LUR is 2.7 gC/MJ, at PAR 1300 LUE is 0.8.
			self.LUEshaded = scalar(0.003)	# [(Mg ha^ - 1 h^ - 1)/(W m^ - 2)]
			self.LUEsun = scalar(0.001)	 # [(Mg ha^ - 1 h^ - 1)/(W m^ - 2)]

			# Instantaneous gross assimilation: The absorbed amount of radiation is introduced into an assimilation-light response function to obtain the CO2 assimilation-light response for individual leaves; integrated over 3 canopy layers
			# Supit: "It is assumed, that the initial light use efficiency is always higher than 2.0 [kg ha-1 leaf h-1]" (s. ASSIM.FOR)
			# Removed "max(2., self.AMD..." from these and AssimSunLeaf1 equations (minimum referred to LUE, not AMD, and was in kg, not Mg)
			self.AssimShaded1[LC] = ifthenelse(self.AMD[LC] == 0, 0, self.AMD[LC] * (1 - exp(-self.TotShadedLeafAbsPAR1[LC] * self.LUEshaded / max(0.002, self.AMD[LC]))))	 # [MgCH2O ha - 1 h - 1]
			self.AssimShaded2[LC] = ifthenelse(self.AMD[LC] == 0, 0, self.AMD[LC] * (1 - exp(-self.TotShadedLeafAbsPAR2[LC] * self.LUEshaded / max(0.002, self.AMD[LC]))))
			self.AssimShaded3[LC] = ifthenelse(self.AMD[LC] == 0, 0, self.AMD[LC] * (1 - exp(-self.TotShadedLeafAbsPAR3[LC] * self.LUEshaded / max(0.002, self.AMD[LC]))))

			# ------ Integration of canopy top over different sun angles ---------------------------------------------------------------
			# Over 3 different daytimes (AbsorpSunLeaf1) and canopy layers (AssimShaded1)
			# Term (self.AMD[LC] - self.AssimShaded1[LC]) relatively increases AssimSunLeaf when AssimShadeLeaf is low (dampening and compensation)
			self.AssimSunLeaf1[LC] = ifthenelse(pcror(self.AbsorpSunLeaf1[LC] == 0, self.AMD[LC] == 0), 0, ifthenelse(pcror(self.AbsorpSunLeaf1[LC] <= 0, self.LUEsun == 0), self.AssimShaded1[LC],	 # [MgCH2O ha - 1 h - 1]
			self.AMD[LC] * (1 - (self.AMD[LC] - self.AssimShaded1[LC]) * (1 - exp(-self.AbsorpSunLeaf1[LC] * self.LUEsun / max(0.002, self.AMD[LC]))) / (self.LUEsun * self.AbsorpSunLeaf1[LC]))))
			self.AssimSunLeaf2[LC] = ifthenelse(pcror(self.AbsorpSunLeaf1[LC] == 0, self.AMD[LC] == 0), 0, ifthenelse(pcror(self.AbsorpSunLeaf2[LC] <= 0, self.LUEsun == 0), self.AssimShaded2[LC],
			self.AMD[LC] * (1 - (self.AMD[LC] - self.AssimShaded2[LC]) * (1 - exp(-self.AbsorpSunLeaf2[LC] * self.LUEsun / max(0.002, self.AMD[LC]))) / (self.LUEsun * self.AbsorpSunLeaf2[LC]))))
			self.AssimSunLeaf3[LC] = ifthenelse(pcror(self.AbsorpSunLeaf1[LC] == 0, self.AMD[LC] == 0), 0, ifthenelse(pcror(self.AbsorpSunLeaf3[LC] <= 0, self.LUEsun == 0), self.AssimShaded3[LC],
			self.AMD[LC] * (1 - (self.AMD[LC] - self.AssimShaded3[LC]) * (1 - exp(-self.AbsorpSunLeaf3[LC] * self.LUEsun / max(0.002, self.AMD[LC]))) / (self.LUEsun * self.AbsorpSunLeaf3[LC]))))

			# Fraction of sun leaves from WOFOST; integrated over 3 canopy layers
			# The fraction self.PARdirect[LC] / self.PARdirect_T assigns a higher proportion of (higher LUE) shade leaves to the lower species
			self.FracSunLeaves1[LC] = self.PARdirect[LC] / self.PARdirect_T * exp(-self.k_dirblack * self.LAI1[LC])	 # []
			self.FracSunLeaves2[LC] = self.PARdirect[LC] / self.PARdirect_T * exp(-self.k_dirblack * self.LAI2[LC])
			self.FracSunLeaves3[LC] = self.PARdirect[LC] / self.PARdirect_T * exp(-self.k_dirblack * self.LAI3[LC])

			# Assimilation per canopy layer? Fraction of sun leaves is integrated over canopy layers, AssimSunLeaves over day times
			self.AssimLayer1[LC] = self.FracSunLeaves1[LC] * self.AssimSunLeaf1[LC] + (1 - self.FracSunLeaves1[LC]) * self.AssimShaded1[LC]	 # [MgCH2O ha - 1 h - 1]
			self.AssimLayer2[LC] = self.FracSunLeaves2[LC] * self.AssimSunLeaf2[LC] + (1 - self.FracSunLeaves2[LC]) * self.AssimShaded2[LC]
			self.AssimLayer3[LC] = self.FracSunLeaves3[LC] * self.AssimSunLeaf3[LC] + (1 - self.FracSunLeaves3[LC]) * self.AssimShaded3[LC]

			self.CanopyGrossAssim[LC] = (self.AssimLayer1[LC] * 0.2777778 + self.AssimLayer2[LC] * 0.4444444 + self.AssimLayer3[LC] * 0.2777778) * self.lai_plant[LC] * self.CrownCoverAreaFraction[LC]	 # [MgCH2O ha - 1 h - 1] #GC adjusted by area occupied by plant canopy
			# self.report(self.CanopyGrossAssim[LC], "cga" + lc_string(LC))

			#self.DailyCanopyGrossAssim[LC] = ifthenelse(pcrand(self.PlantPlant[LC], self.veg_per[LC] == False), self.Wreserves[LC] * self.ReserveRemobMax[LC],\
			# Reservemobilization only for perenials according to current set up
			self.DailyCanopyGrossAssim[LC] = ifthenelse(pcrand(self.PlantPlant[LC], self.veg_per[LC] == False), ifthenelse (self.annual[LC], 0, self.Wreserves[LC] * self.ReserveRemobMax[LC]),\
			ifthenelse(pcrand(self.D[LC] > 0, self.D[LC] <= 2), self.CanopyGrossAssim[LC] * self.DayLength, 0))	 # [MgCH2O/ha/d]
			# self.report(self.DailyCanopyGrossAssim[LC], "dcga" + lc_string(LC))
			
			# ------ Water stress and respiration  -------------------------------------------------------------------------------------
			self.constr_wat[LC] = ifthenelse(self.WaterLimit[LC] > 0, self.WaterLimit[LC],
			ifthenelse(pcror(self.tr_pot[LC] == 0, self.PlantPlant[LC]), 1,
			min(1, self.tr_act[LC] / self.tr_pot[LC])))	# [] 1 = no stress or not planted
			self.constr_wat[LC] = ifthenelse(self.PlantAge[LC] == 1, 1, self.constr_wat[LC])
			self.constr_wat_cum[LC] = ifthenelse(self.veg_per[LC],
			ifthenelse(self.annual[LC], self.constr_wat_cum[LC] + (1 - self.constr_wat[LC]),
			ifthenelse(self.JulianDay == 1, 0, self.constr_wat_cum[LC] + (1 - self.constr_wat[LC]))), 0) # [] cumulative water stress values
			self.wcnSCtss.sample(self.constr_wat[SC])
			# self.report(self.constr_wat[LC], "wcon" + lc_string(LC))

			self.WatAdjAssim[LC] = self.constr_wat[LC] * self.DailyCanopyGrossAssim[LC]
			# Plant photsynthesis reduced during dormancy
			self.WatAdjAssim[LC] = self.WatAdjAssim[LC] * ifthenelse(pcrand(self.DormancyFactor[LC] < 1, self.DormancyFactor_prev[LC] - self.DormancyFactor[LC] >= 0), 1, (1 - self.DormancyFactor[LC]))
			# self.report(self.WatAdjAssim[LC], "wasim" + lc_string(LC))
			
			# ------ Maintenance respiration, net assimilation, conversion to biomass  -------------------------------------------------
			self.RespTemp = self.Q10 ** ((self.T - 25) / 10.)  # []
			
			# --- Maintenance respiration coeff when dormant ----------------------------------------------------------------------
			self.MaintRespCoeffStem_dormant[LC] = self.MaintRespCoeffStem[LC] / 100 # [g/g] factor need to be check and maybe become an input
			self.MaintRespCoeffLeaves_dormant[LC] = self.MaintRespCoeffLeaves[LC] / 100 # [g/g] less reduction than stem as higher maintance needs to keep vital functions alive

			self.MaintRespirationShoot[LC] = (max(self.MaintRespCoeffStem[LC] * (1- self.DormancyFactor[LC])**3, self.MaintRespCoeffStem_dormant[LC]) * self.w_st[LC] * max(0.15, 1 - ln(1 + ifthenelse(self.IsTree[LC], self.w_st[LC] / self.plant_dens[LC], self.w_st[LC]) / 5))\
			+ max(self.MaintRespCoeffLeaves[LC] * (1- self.DormancyFactor[LC])**3, self.MaintRespCoeffLeaves_dormant[LC]) * (self.w_lv[LC] + self.w_so[LC])) * self.RespTemp
			# self.report(self.MaintRespirationShoot[LC], "mrs" + lc_string(LC))

			self.MaintRespirationRoot[LC] = (max(self.MaintRespCoeff_rtf[LC] * (1- self.DormancyFactor[LC])**3, self.MaintRespCoeffStem_dormant[LC]) * self.w_rtf_pl[LC]\
			+ max(self.MaintRespCoeffStem[LC] * (1- self.DormancyFactor[LC])**3, self.MaintRespCoeffStem_dormant[LC]) * self.w_rtc_pl[LC] * max(0.15, 1 - ln(1 + ifthenelse(self.IsTree[LC], self.w_rtc_pl[LC] / self.plant_dens[LC], self.w_rtc_pl[LC]) / 5))) * self.RespTemp

			self.MaintRespiration[LC] = ifthenelse(pcrand(self.PlantPlant[LC], self.veg_per[LC] == False), self.MaintRespCoeffStem_dormant[LC],\
			self.MaintRespirationShoot[LC] + self.MaintRespirationRoot[LC])
			# self.report(self.MaintRespiration[LC], "mr" + lc_string(LC))

			# Net assimilation - can be negative
			self.NetAssim[LC] = self.WatAdjAssim[LC] - self.MaintRespiration[LC]	 # [MgDM/d/ha]
			# self.report(self.NetAssim[LC], "netas" + lc_string(LC))
			# Potential biomass growth; factor 0.68 (= 30/44) accounts for growth respiration
			self.dW_wcon[LC] = ifthenelse(self.veg_per[LC], 0.68 * self.NetAssim[LC], 0)	# [MgDM/d/ha]
			# self.report(self.dW_wcon[LC], "dwpot" + lc_string(LC))

			# ------ Biomass partitioning and potential growth rates  ------------------------------------------------------------------
			self.RootRatio[LC] = ifthenelse(self.D[LC] <= self.PRT_D1[LC], self.PRT_P1[LC],
			ifthenelse(self.D[LC] >= self.PRT_D2[LC], self.PRT_P2[LC],
			(self.PRT_P2[LC] - self.PRT_P1[LC]) / (self.PRT_D2[LC] - self.PRT_D1[LC]) * self.D[LC]
			+ (self.PRT_P1[LC] - (self.PRT_P2[LC] - self.PRT_P1[LC]) / (self.PRT_D2[LC] - self.PRT_D1[LC]) * self.PRT_D1[LC])))
			#self.report(self.RootRatio[LC], "rrt" + lc_string(LC))
			
			self.ShootRatio[LC] = 1 - self.RootRatio[LC]

			self.LeafRatio[LC] = ifthenelse(self.D[LC] <= self.PLV_D1[LC], self.PLV_P1[LC],\
			ifthenelse(self.D[LC] >= self.PLV_D2[LC], self.PLV_P2[LC],
			(self.PLV_P2[LC] - self.PLV_P1[LC]) / (self.PLV_D2[LC] - self.PLV_D1[LC]) * self.D[LC]\
			+ (self.PLV_P1[LC] - (self.PLV_P2[LC] - self.PLV_P1[LC]) / (self.PLV_D2[LC] - self.PLV_D1[LC]) * self.PLV_D1[LC])))
			#self.report(self.LeafRatio[LC], "rlv" + lc_string(LC))
			
			self.HarvAllRatio[LC] = ifthenelse(self.D[LC] <= self.PSO_D1[LC], self.PSO_P1[LC],
			ifthenelse(self.D[LC] >= self.PSO_D2[LC], self.PSO_P2[LC],
			(self.PSO_P2[LC] - self.PSO_P1[LC]) / (self.PSO_D2[LC] - self.PSO_D1[LC]) * self.D[LC]
			+ (self.PSO_P1[LC] - (self.PSO_P2[LC] - self.PSO_P1[LC]) / (self.PSO_D2[LC] - self.PSO_D1[LC]) * self.PSO_D1[LC])))
			#self.report(self.HarvAllRatio[LC], "rha" + lc_string(LC))

			self.PST_P1[LC] = max(0, 1 - self.PLV_P1[LC] - self.PSO_P1[LC])
			self.PST_P2[LC] = max(0, 1 - self.PLV_P2[LC] - self.PSO_P2[LC])
			# --- Leaf-stem ratio of daily growth allocation as a function of LAI ------------------------------------------------------
			self.leaf_stem_ratio_P1[LC] = ifthenelse(self.PST_P1[LC] + self.PLV_P1[LC] == 0, 0,\
			self.PLV_P1[LC] / (self.PST_P1[LC] + self.PLV_P1[LC]))
			self.leaf_stem_ratio_P2[LC] = ifthenelse(self.PST_P2[LC] + self.PLV_P2[LC] == 0, 0,\
			self.PLV_P2[LC] / (self.PST_P2[LC] + self.PLV_P2[LC]))
			
			self.leaf_stem_ratio[LC] = ifthenelse(self.lai_plant[LC] <= self.LAIcritBranching[LC], self.leaf_stem_ratio_P1[LC],
			ifthenelse(self.lai_plant[LC] >= self.LAIcrit[LC], self.leaf_stem_ratio_P2[LC],
			(self.leaf_stem_ratio_P2[LC] - self.leaf_stem_ratio_P1[LC]) / (self.LAIcrit[LC] - self.LAIcritBranching[LC]) * self.lai_plant[LC] + \
			(self.leaf_stem_ratio_P1[LC] - (self.leaf_stem_ratio_P2[LC] - self.leaf_stem_ratio_P1[LC]) / (self.LAIcrit[LC]\
			- self.LAIcritBranching[LC]) * self.LAIcritBranching[LC])))
			
			# ------ Reallocation of assimilates after pruning or grazing (not tapping an existing reserve pool) --------
            # Deactivated because it is already accounted for in the source_sink concept
			# Window of reallocation between pruning day and max reallocation time, increasing with every time step
			self.reallocate_count[LC] = scalar(0)#ifthenelse(pcror(self.JulianDay == self.PruneDay1[LC], self.JulianDay == self.PruneDay2[LC]), 1,
			# ifthenelse(pcrand(self.reallocate_count[LC] > 0, self.reallocate_count[LC] < self.reall_count_max[LC]),
			# self.reallocate_count[LC] + 1, 0)) # [d]
			# self.report(self.reallocate_count[LC], "reall" + lc_string(LC))

			# Reference leaf weight the day before pruning
			self.Wlv_ref[LC] = ifthenelse(self.reallocate_count[LC] == 0, 0,
			ifthenelse(pcror(self.JulianDay == self.PruneDay1[LC], self.JulianDay == self.PruneDay2[LC]),\
			self.w_lv[LC], self.Wlv_ref[LC])) # [Mg/ha]

			# Assimilate allocation ratio to leaves is the reciprocal of leaf mass before and after pruning, normalised over leaf mass before pruning
			# (strong pruning --> strong regrowth)
			self.leaf_ratio_pruned[LC] = ifthenelse(self.Wlv_ref[LC] == 0, 0,\
			max(0, self.Wlv_ref[LC] - self.w_lv[LC]) / self.Wlv_ref[LC])	 # []

			self.root_ratio_pruned[LC] = (1 - self.leaf_ratio_pruned[LC]) * self.RootRatio[LC]
			self.harv_all_ratio_pruned[LC] = (1 - self.leaf_ratio_pruned[LC]) * self.HarvAllRatio[LC]
			# self.report(self.root_ratio_pruned[LC], "rtrpr" + lc_string(LC))

			# Reallocation rates are only read while w_lv has not recovered to 90% of the level before pruning
			self.LeafRatio[LC] = ifthenelse(pcrand(self.reallocate_count[LC] > 0, self.w_lv[LC] < 0.9 * self.Wlv_ref[LC]), 
			max(self.leaf_ratio_pruned[LC], self.LeafRatio[LC]), self.LeafRatio[LC])

			self.RootRatio[LC] = ifthenelse(pcrand(self.reallocate_count[LC] > 0, self.w_lv[LC] < 0.9 * self.Wlv_ref[LC]),
			self.root_ratio_pruned[LC], self.RootRatio[LC])
			# self.report(self.RootRatio[LC], "rrtp" + lc_string(LC))

			self.HarvAllRatio[LC] = ifthenelse(pcrand(self.reallocate_count[LC] > 0, self.w_lv[LC] < 0.9 * self.Wlv_ref[LC]),
			self.harv_all_ratio_pruned[LC], self.HarvAllRatio[LC])
			
			self.StemRatio[LC] = 1 - self.LeafRatio[LC] - self.HarvAllRatio[LC]

			# --- Dormancy -------------------------------------------------------------------------------------------------------------
			self.DormancyCount[LC] = ifthenelse(pcror(self.currentTimeStep() == 1, self.PlantAge[LC] == 1), self.DormancyCount_ini[LC], self.DormancyCount[LC])

			self.DormancyCount[LC] = ifthenelse(self.DormancyStart[LC] == 0, 
			ifthenelse(self.annual[LC], 0, min(self.DormancyCountMax[LC], max(0, self.DormancyCount[LC] + \
			ifthenelse(self.DormancyCount[LC] >= self.DormancyCountMax[LC], ifthenelse(self.wat_av_pr[LC] >= self.ThetaCrit_Dorm[LC], scalar(-1), scalar(0)), 
			ifthenelse(self.DormancyCount[LC] <= scalar(0), ifthenelse(self.wat_av_pr[LC] < self.ThetaCrit_Dorm[LC], scalar(1), scalar(0)), 
			ifthenelse(self.wat_av_pr[LC] >= self.ThetaCrit_Dorm[LC], scalar(-1), scalar(1))))))),
			ifthenelse(self.annual[LC], 0, min(self.DormancyCountMax[LC], max(0, self.DormancyCount[LC] + \
        	ifthenelse(self.DormancyStart[LC] < self.DormancyEnd[LC],  # []
			ifthenelse(self.DormancyCount[LC] >= self.DormancyCountMax[LC], ifthenelse(self.JulianDay >= self.DormancyEnd[LC], scalar(-1), scalar(0)), 
            ifthenelse(pcrand(self.JulianDay >= self.DormancyStart[LC], self.JulianDay <= self.DormancyEnd[LC]), scalar(1), scalar(-1))),   # []
			ifthenelse(self.JulianDay < self.DormancyEnd[LC], scalar(1), 
			ifthenelse(self.JulianDay >= self.DormancyStart[LC], scalar(1), scalar(-1))))))))

			# Normalized dormancy counter
			self.DormancyFactor_prev[LC] = self.DormancyFactor[LC]   # []
			self.DormancyFactor[LC] = min(1, ifthenelse(self.DormancyCountMax[LC] <= 0, 0, self.DormancyCount[LC] / self.DormancyCountMax[LC]))		# []
			self.dormfSCtss.sample(self.DormancyFactor[SC])
			#self.report(self.DormancyFactor[LC], "dormf" + lc_string(LC))
			#self.report(self.DormancyCount[LC], "dc" + lc_string(LC))
			

			# ------ Sink-source based assimilation and allocation -----------------------------------------------------------------
			source_sink = 1
			if source_sink == 1:
				# --- Maximum leaf sink determined by cardinal points of AMD and leaf allocation ---------------------------------------
				# Lv sink max for annuals as in WOFOST or in grassland module of Warth etal.
				self.Leaf_SinkRGR_max[LC] = ifthenelse(self.grassland_sink_switch[LC],
				(max(self.AMD_P1[LC], self.AMD_P2[LC]) * 0.001 * 0.68 * self.DayLength * max(self.PLV_P1[LC], self.PLV_P2[LC])),		 # [Mg/ha/d] as in DailyCanopyGrossAssim, dW_wcon
				self.AMD[LC] * 0.68 * self.DayLength * self.LeafRatio[LC]\
				* min(1, (self.plant_dens[LC] * self.CrownRadiusMax[LC] ** 2 * self.PI) / 10000))  # [Mg/ha/d] as in DailyCanopyGrossAssim, dW_wcon
				# self.report(self.Leaf_SinkRGR_max[LC], "rgr" + lc_string(LC))

				# ----- Calculate individual sinks -------------------------------------------------------------------------------------
				self.reserve_remob_delay_count[LC] = ifthenelse(pcror(self.JulianDay == self.PruneDay1[LC], self.JulianDay == self.PruneDay2[LC]),
				self.PruningRateLeaf[LC] + self.PruningRateBranches[LC], max(0, self.reserve_remob_delay_count[LC] - 0.1)) # [] counter for temporarily reduced reserve remobilisation efficiency
				self.reserve_remob_delay_count[LC] = scalar(0)  # switch off option
				# self.report(self.reserve_remob_delay_count[SC], "remode" + lc_string(LC))

				# self.Root_Sink[LC] = (1 - self.DormancyFactor[LC]) * self.AMD[LC] * 0.68 * self.DayLength \
				self.Root_Sink[LC] = ((1 - self.DormancyFactor[LC]) * self.AMD[LC] * 0.68 * self.DayLength \
				# limiting to crown cover area fraction max
				* min(1, (self.plant_dens[LC] * self.CrownRadiusMax[LC]**2 * self.PI) / 10000) \
				* (self.RootRatio[LC] + self.RootRatio[LC] * (1 - (min(self.constr_wat[LC],
				self.NPK_Const[LC]))**(0.0001 + self.Response_RootRatio[LC]))))	# [Mg/[ha]/d]
				# self.report(self.Root_Sink[LC], "snkr" + lc_string(LC))

				# Revised Sink calculations: reduce growth of stems and roots when reserves are declining 
				self.Root_Sink[LC] = ifthenelse(self.IsTree[LC], self.Root_Sink[LC] * (1 - self.rtcrs_prop[LC]) + self.Root_Sink[LC] * self.rtcrs_prop[LC] * self.Wreserves_rel_status[LC]**2, self.Root_Sink[LC])
				self.Root_Sink[LC] = ifthenelse(self.IsTree[LC], self.Root_Sink[LC] * (1 - min(1, self.reserve_remob_delay_count[LC])), self.Root_Sink[LC])
				# Revised root sink calculations of 117g of limiting root sink after heavy pruning/dromancy
				self.Root_Sink[LC] = ifthenelse(self.IsTree[LC], ifthenelse(pcror(self.w_rtf_pl[LC] <= 0, self.w_lv[LC] <= 0), 0, ifthenelse(self.w_lv[LC] / self.w_rtf_pl[LC] <= 1,
				self.Root_Sink[LC] * self.w_lv[LC] / self.w_rtf_pl[LC], self.Root_Sink[LC])), self.Root_Sink[LC])
				
				# Rev. 104: Option to reduce seed sink potential due to water, nutrient deficit or high temperature in cereales
				self.seed_sink_stress_days[LC] = ifthenelse(self.veg_per[LC], ifthenelse(pcrand(self.D[LC] > 0.8, self.D[LC] < 1.3),
				self.seed_sink_stress_days[LC] + 1, 0), 0) 	# [d]
				self.seed_sink_stress_sum[LC] = ifthenelse(self.veg_per[LC], ifthenelse(pcrand(self.D[LC] > 0.8, self.D[LC] < 1.3),
				self.seed_sink_stress_sum[LC] + self.constr_wat[LC], 0), 0) 	# []
				self.seed_sink_stress[LC] = min(1, max(0, ifthenelse(self.D[LC] >= 1.3, self.seed_sink_stress[LC],
				ifthenelse(self.seed_sink_stress_days[LC] == 0 , 1, min(self.seed_sink_stress_sum[LC] / self.seed_sink_stress_days[LC], 1))))) 	# []
				self.seed_sink_stress[LC] = scalar(1)  # switch off function
				# self.report(self.seed_sink_stress_sum[LC], "snkfss" + lc_string(LC))	# []
				# self.report(self.seed_sink_stress[LC], "snkfst" + lc_string(LC))	# []
				# self.report(self.seed_sink_stress_days[LC], "snkfsd" + lc_string(LC))	# [d]

				self.Seed_Sink[LC] = ifthenelse(self.veg_per[LC] == False, 0, ifthenelse(self.grassland_sink_switch[LC], 
				(1 - self.DormancyFactor[LC]) * self.AMD[LC] * 0.68 * self.DayLength * self.HarvAllRatio[LC] * self.ShootRatio[LC] * self.HarvAllRatio[LC],  #  [Mg/[ha]/d]
				(1 - self.DormancyFactor[LC]) * self.AMD[LC] * 0.68 * self.DayLength * self.HarvAllRatio[LC] * self.seed_sink_stress[LC] 
				* min(1, (self.plant_dens[LC] * self.CrownRadiusMax[LC] ** 2 * self.PI) / 10000))) 	# [Mg/[ha]/d]
				# self.report(self.Seed_Sink[LC], "snkf" + lc_string(LC))	# [Mg/ha/d]

				# reserve_remob_delay_count after pruning
				self.Seed_Sink[LC] = ifthenelse(self.IsTree[LC], self.Seed_Sink[LC] * (1 - min(1, self.reserve_remob_delay_count[LC])), self.Seed_Sink[LC])
				
				self.Leaf_Sink[LC] = ifthenelse(self.veg_per[LC] == False, 0, 
				ifthenelse(pcrand(self.lai_plant[LC] < self.LAIcrit[LC], self.DormancyFactor[LC] < 1), 
				ifthenelse(self.grassland_sink_switch[LC],
				min(self.Leaf_SinkRGR_max[LC], (1 - self.DormancyFactor[LC]) * self.Leaf_SinkRGR_max[LC]\
				* exp(-self.lai_plant[LC] / (self.LAIcrit[LC] - self.lai_plant[LC] * 0.5))),
				(1 - self.DormancyFactor[LC]) * min(self.Leaf_SinkRGR_max[LC],\
				max(0, self.Leaf_SinkRGR_max[LC] - ifthenelse(pcrand(self.HarvAllRatio[LC] != 0, self.HarvAllRatio[LC] >= 1 - self.LeafRatio[LC]), self.Seed_Sink[LC] / self.HarvAllRatio[LC] * (self.HarvAllRatio[LC] - (1 - self.LeafRatio[LC])), 0))\
				* ifthenelse(self.lai_plant[LC] >= self.LAIcrit[LC], 0, exp(-self.lai_plant[LC] / (self.LAIcrit[LC] * 1.05 - self.lai_plant[LC]) * ifthenelse(self.lai_plant[LC] / self.LAIcrit[LC] < 0.6, scalar(0.25), 0.4))))), 0))	# [Mg/ha/d]

				self.Leaf_Sink[LC] = ifthenelse(self.IsTree[LC], self.Leaf_Sink[LC] * (1 - min(1, self.reserve_remob_delay_count[LC])), self.Leaf_Sink[LC])
				# self.report(self.Leaf_Sink[LC], "snkl" + lc_string(LC))

				self.Stem_Sink[LC] = ifthenelse(self.veg_per[LC] == False, 0,
				ifthenelse(self.grassland_sink_switch[LC], 
				max(0, (1 - self.DormancyFactor[LC]) * self.AMD[LC] * 0.68 * self.DayLength - self.Leaf_Sink[LC] - self.Root_Sink[LC] - self.Seed_Sink[LC]),
				# During starting dormancy limited further investments in leaves, stem and root (sinks) for all --> reserve building
				max(0, (1 - self.DormancyFactor[LC])**3 * self.AMD[LC] * 0.68 * self.DayLength\
				* min(1, (self.plant_dens[LC] * self.CrownRadiusMax[LC] ** 2 * self.PI) / 10000)\
				- self.Leaf_Sink[LC] - self.Seed_Sink[LC])))   # [Mg/ha/d]

				# reduce growth of stems and roots when reserves are declining 
				self.Stem_Sink[LC] = ifthenelse(self.dW_wcon[LC] <=0, 0,
				ifthenelse(self.IsTree[LC], self.Stem_Sink[LC] * self.Wreserves_rel_status[LC]**10,
				ifthenelse(self.annual[LC], self.Stem_Sink[LC], self.Stem_Sink[LC]  * self.Wreserves_rel_status[LC]**3)))

				# During starting dormancy no further investments in leaves, stem and root (sinks) for trees --> reserve building
				self.Root_Sink[LC] = ifthenelse(pcrand(self.DormancyFactor[LC] < 1, self.DormancyFactor_prev[LC] - self.DormancyFactor[LC] >= 0), self.Root_Sink[LC], ifthenelse(self.dW_wcon[LC] <= self.Seed_Sink[LC] + self.Root_Sink[LC], max(0, self.dW_wcon[LC] - self.Seed_Sink[LC]), self.Root_Sink[LC]))
				self.Leaf_Sink[LC] = ifthenelse(pcrand(self.DormancyFactor[LC] < 1, self.DormancyFactor_prev[LC] - self.DormancyFactor[LC] >= 0), self.Leaf_Sink[LC], ifthenelse(self.IsTree[LC], 0, ifthenelse(self.dW_wcon[LC] <= self.Seed_Sink[LC] + self.Leaf_Sink[LC] + self.Root_Sink[LC], max(0, self.dW_wcon[LC] - self.Seed_Sink[LC] - self.Root_Sink[LC]), self.Leaf_Sink[LC])))
				self.Stem_Sink[LC] = ifthenelse(pcrand(self.DormancyFactor[LC] < 1, self.DormancyFactor_prev[LC] - self.DormancyFactor[LC] >= 0), self.Stem_Sink[LC], ifthenelse(self.dW_wcon[LC] <= self.Seed_Sink[LC] + self.Leaf_Sink[LC] + self.Root_Sink[LC] + self.Stem_Sink[LC], max(0, self.dW_wcon[LC] - self.Seed_Sink[LC] - self.Leaf_Sink[LC] - self.Root_Sink[LC]), self.Stem_Sink[LC]))

				self.Reserve_Sink[LC] = ifthenelse(self.veg_per[LC] == False, 0,
				ifthenelse(pcror(self.DormancyFactor[LC] == 1, self.DormancyFactor_prev[LC] - self.DormancyFactor[LC] > 0), 0,
				ifthenelse(pcror(self.dW_wcon[LC] <= 0, self.Wreserves_rel_status[LC] == 1), 0,
				ifthenelse(self.annual[LC], self.Wreserves[LC] * (1 - self.Wreserves_rel_status[LC]),
				max(ifthenelse(self.IsTree[LC], 0, min(self.ReserveRemobMax[LC] * ifthenelse(self.PlantAge[LC] == 1, self.Wreserves_ini[LC], self.Wreserves[LC]),
				self.Wreserves[LC] * (1 - self.Wreserves_rel_status[LC]))), 
				self.AMD[LC] * 0.68 * self.DayLength * (1 - self.DormancyFactor[LC])\
				* min(1, (self.plant_dens[LC] * self.CrownRadiusMax[LC] ** 2 * self.PI) / 10000)
				- self.Leaf_Sink[LC] - self.Stem_Sink[LC] - self.Seed_Sink[LC]) ))))  # [Mg/ha/d]

				self.SinkDemand[LC] = self.Root_Sink[LC] + self.Seed_Sink[LC] + self.Leaf_Sink[LC] + self.Stem_Sink[LC]

				# ------ Reserve pool, replenishment and depletion ---------------------------------------------------------------------
				self.ReserveRemob[LC] = min(self.ReserveRemobMax[LC]\
				* ifthenelse(self.PlantAge[LC] == 1, self.Wreserves_ini[LC], self.Wreserves[LC]),\
				max(ifthenelse(self.lai_plant[LC] < 1 * self.LAIcrit[LC], self.SinkDemand[LC] * self.CrownRadius[LC] / self.CrownRadiusMax[LC]\
				* ifthenelse(self.annual[LC], 1, (1 - (1 - self.Wreserves_rel_status[LC])**3)), 0) - self.dW_wcon[LC], 0))    # [Mg/ha/d]
				#self.report(self.ReserveRemob[LC], "rem1" + lc_string(LC))

				self.SinkDemand[LC] = self.Root_Sink[LC] + self.Seed_Sink[LC] + self.Leaf_Sink[LC] + self.Stem_Sink[LC] + self.Reserve_Sink[LC]
				# self.report(self.SinkDemand[LC], "snk" + lc_string(LC))

				self.Wtr[LC] = self.WtrPlant[LC] * self.plant_dens[LC]

				self.dW_wcon[LC] = ifthenelse(self.veg_per[LC], self.ReserveRemob[LC] + self.dW_wcon[LC], 0)
				# self.report(self.dWpot_SourceSink[LC], "dwpss" + lc_string(LC))
				# self.report(self.dW_wcon[LC], "dwpss" + lc_string(LC))

				self.RootRatio[LC] = max(0, min(1, ifthenelse(self.SinkDemand[LC] <= 0, 0, self.Root_Sink[LC] / self.SinkDemand[LC])))
				self.ShootRatio[LC] = 1 - self.RootRatio[LC] # need to be repeted here as self.RootRatio[LC] maybe changed
				self.HarvAllRatio[LC] = max(0, min(1, ifthenelse((self.SinkDemand[LC] * self.ShootRatio[LC]) <= 0, 0, self.Seed_Sink[LC] / (self.SinkDemand[LC] * self.ShootRatio[LC]))))
				self.LeafRatio[LC] = max(0, min(1, ifthenelse((self.SinkDemand[LC] * self.ShootRatio[LC]) <= 0, 0, self.Leaf_Sink[LC] / (self.SinkDemand[LC] * self.ShootRatio[LC]))))
				self.StemRatio[LC] = max(0, min(1, ifthenelse((self.SinkDemand[LC] * self.ShootRatio[LC]) <= 0, 0, self.Stem_Sink[LC] / (self.SinkDemand[LC] * self.ShootRatio[LC]))))
				self.ReserveRatio[LC] = ifthenelse(pcror(self.veg_per[LC] == False, self.DormancyFactor[LC] == 1), 0,
				max(0, 1- self.LeafRatio[LC] - self.StemRatio[LC] - self.HarvAllRatio[LC]))

			# self.report(self.Wreserves[LC], "wres" + lc_string(LC))
			# self.report(self.dW_wcon[LC], "dwcon" + lc_string(LC))
			
			self.dWrtPot[LC] = self.dW_wcon[LC] * self.RootRatio[LC]	# [MgDM/d/ha]
			self.dWrtFinePot[LC] = ifthenelse(self.dW_wcon[LC] > 0, self.dWrtPot[LC] * (1 - self.rtcrs_prop[LC] * self.Wreserves_rel_status[LC]**2), 0)
			self.dWrtCoarsePot[LC] = self.dWrtPot[LC] - self.dWrtFinePot[LC]
			self.dWShootPot[LC] = self.dW_wcon[LC] * self.ShootRatio[LC]

			self.dWlvPot[LC] =  ifthenelse(self.dW_wcon[LC] > 0, self.dWShootPot[LC] * self.LeafRatio[LC], 0)	# [MgDM/d/ha]
			self.dWsoPot[LC] =  ifthenelse(self.dW_wcon[LC] > 0, self.dWShootPot[LC] * self.HarvAllRatio[LC], 0)	# [MgDM/d/ha]
			self.dWstPot[LC] = max(0, self.dWShootPot[LC] - self.dWlvPot[LC] - self.dWsoPot[LC])  # [MgDM/d/ha]

			# --------------------------------------------------------------------------------------------------------------------------
			# ------ Plant target concentrations at dynamic development stages ---------------------------------------------------------
			# --------------------------------------------------------------------------------------------------------------------------
			self.NTar_lv[LC] = ifthenelse(self.D[LC] <= self.NTar_lvD1[LC], self.NTar_lvP1[LC],
			ifthenelse(self.D[LC] >= self.NTar_lvD2[LC], self.NTar_lvP2[LC],
			(self.NTar_lvP2[LC] - self.NTar_lvP1[LC]) / (self.NTar_lvD2[LC] - self.NTar_lvD1[LC]) * self.D[LC]
			+ (self.NTar_lvP1[LC] - (self.NTar_lvP2[LC] - self.NTar_lvP1[LC]) / (self.NTar_lvD2[LC] - self.NTar_lvD1[LC]) * self.NTar_lvD1[LC])))

			self.NTar_rt[LC] = ifthenelse(self.D[LC] <= self.NTar_rtD1[LC], self.NTar_rtP1[LC],
			ifthenelse(self.D[LC] >= self.NTar_rtD2[LC], self.NTar_rtP2[LC],
			(self.NTar_rtP2[LC] - self.NTar_rtP1[LC]) / (self.NTar_rtD2[LC] - self.NTar_rtD1[LC]) * self.D[LC]
			+ (self.NTar_rtP1[LC] - (self.NTar_rtP2[LC] - self.NTar_rtP1[LC]) / (self.NTar_rtD2[LC] - self.NTar_rtD1[LC]) * self.NTar_rtD1[LC])))
			self.NTar_st[LC] = ifthenelse(self.D[LC] <= self.NTar_stD1[LC], self.NTar_stP1[LC],
			ifthenelse(self.D[LC] >= self.NTar_stD2[LC], self.NTar_stP2[LC],
			(self.NTar_stP2[LC] - self.NTar_stP1[LC]) / (self.NTar_stD2[LC] - self.NTar_stD1[LC]) * self.D[LC]
			+ (self.NTar_stP1[LC] - (self.NTar_stP2[LC] - self.NTar_stP1[LC]) / (self.NTar_stD2[LC] - self.NTar_stD1[LC]) * self.NTar_stD1[LC])))
			self.NTar_so[LC] = ifthenelse(self.D[LC] <= self.NTar_soD1[LC], self.NTar_soP1[LC],
			ifthenelse(self.D[LC] >= self.NTar_soD2[LC], self.NTar_soP2[LC],
			(self.NTar_soP2[LC] - self.NTar_soP1[LC]) / (self.NTar_soD2[LC] - self.NTar_soD1[LC]) * self.D[LC]
			+ (self.NTar_soP1[LC] - (self.NTar_soP2[LC] - self.NTar_soP1[LC]) / (self.NTar_soD2[LC] - self.NTar_soD1[LC]) * self.NTar_soD1[LC])))

			self.PTar_lv[LC] = ifthenelse(self.D[LC] <= self.PTar_lvD1[LC], self.PTar_lvP1[LC],
			ifthenelse(self.D[LC] >= self.PTar_lvD2[LC], self.PTar_lvP2[LC],
			(self.PTar_lvP2[LC] - self.PTar_lvP1[LC]) / (self.PTar_lvD2[LC] - self.PTar_lvD1[LC]) * self.D[LC]
			+ (self.PTar_lvP1[LC] - (self.PTar_lvP2[LC] - self.PTar_lvP1[LC]) / (self.PTar_lvD2[LC] - self.PTar_lvD1[LC]) * self.PTar_lvD1[LC])))
			
			self.PTar_rt[LC] = ifthenelse(self.D[LC] <= self.PTar_rtD1[LC], self.PTar_rtP1[LC],
			ifthenelse(self.D[LC] >= self.PTar_rtD2[LC], self.PTar_rtP2[LC],
			(self.PTar_rtP2[LC] - self.PTar_rtP1[LC]) / (self.PTar_rtD2[LC] - self.PTar_rtD1[LC]) * self.D[LC]
			+ (self.PTar_rtP1[LC] - (self.PTar_rtP2[LC] - self.PTar_rtP1[LC]) / (self.PTar_rtD2[LC] - self.PTar_rtD1[LC]) * self.PTar_rtD1[LC])))
			self.PTar_st[LC] = ifthenelse(self.D[LC] <= self.PTar_stD1[LC], self.PTar_stP1[LC],
			ifthenelse(self.D[LC] >= self.PTar_stD2[LC], self.PTar_stP2[LC],
			(self.PTar_stP2[LC] - self.PTar_stP1[LC]) / (self.PTar_stD2[LC] - self.PTar_stD1[LC]) * self.D[LC]
			+ (self.PTar_stP1[LC] - (self.PTar_stP2[LC] - self.PTar_stP1[LC]) / (self.PTar_stD2[LC] - self.PTar_stD1[LC]) * self.PTar_stD1[LC])))
			self.PTar_so[LC] = ifthenelse(self.D[LC] <= self.PTar_soD1[LC], self.PTar_soP1[LC],
			ifthenelse(self.D[LC] >= self.PTar_soD2[LC], self.PTar_soP2[LC],
			(self.PTar_soP2[LC] - self.PTar_soP1[LC]) / (self.PTar_soD2[LC] - self.PTar_soD1[LC]) * self.D[LC]
			+ (self.PTar_soP1[LC] - (self.PTar_soP2[LC] - self.PTar_soP1[LC]) / (self.PTar_soD2[LC] - self.PTar_soD1[LC]) * self.PTar_soD1[LC])))

			self.KTar_lv[LC] = ifthenelse(self.D[LC] <= self.KTar_lvD1[LC], self.KTar_lvP1[LC],
			ifthenelse(self.D[LC] >= self.KTar_lvD2[LC], self.KTar_lvP2[LC],
			(self.KTar_lvP2[LC] - self.KTar_lvP1[LC]) / (self.KTar_lvD2[LC] - self.KTar_lvD1[LC]) * self.D[LC]
			+ (self.KTar_lvP1[LC] - (self.KTar_lvP2[LC] - self.KTar_lvP1[LC]) / (self.KTar_lvD2[LC] - self.KTar_lvD1[LC]) * self.KTar_lvD1[LC])))
			
			self.KTar_rt[LC] = ifthenelse(self.D[LC] <= self.KTar_rtD1[LC], self.KTar_rtP1[LC],
			ifthenelse(self.D[LC] >= self.KTar_rtD2[LC], self.KTar_rtP2[LC],
			(self.KTar_rtP2[LC] - self.KTar_rtP1[LC]) / (self.KTar_rtD2[LC] - self.KTar_rtD1[LC]) * self.D[LC]
			+ (self.KTar_rtP1[LC] - (self.KTar_rtP2[LC] - self.KTar_rtP1[LC]) / (self.KTar_rtD2[LC] - self.KTar_rtD1[LC]) * self.KTar_rtD1[LC])))
			self.KTar_st[LC] = ifthenelse(self.D[LC] <= self.KTar_stD1[LC], self.KTar_stP1[LC],
			ifthenelse(self.D[LC] >= self.KTar_stD2[LC], self.KTar_stP2[LC],
			(self.KTar_stP2[LC] - self.KTar_stP1[LC]) / (self.KTar_stD2[LC] - self.KTar_stD1[LC]) * self.D[LC]
			+ (self.KTar_stP1[LC] - (self.KTar_stP2[LC] - self.KTar_stP1[LC]) / (self.KTar_stD2[LC] - self.KTar_stD1[LC]) * self.KTar_stD1[LC])))
			self.KTar_so[LC] = ifthenelse(self.D[LC] <= self.KTar_soD1[LC], self.KTar_soP1[LC],
			ifthenelse(self.D[LC] >= self.KTar_soD2[LC], self.KTar_soP2[LC],
			(self.KTar_soP2[LC] - self.KTar_soP1[LC]) / (self.KTar_soD2[LC] - self.KTar_soD1[LC]) * self.D[LC]
			+ (self.KTar_soP1[LC] - (self.KTar_soP2[LC] - self.KTar_soP1[LC]) / (self.KTar_soD2[LC] - self.KTar_soD1[LC]) * self.KTar_soD1[LC])))

			# --------------------------------------------------------------------------------------------------------------------------
			# ------ Plant growth as constrained by nutrients  -------------------------------------------------------------------------
			# --------------------------------------------------------------------------------------------------------------------------
			# --- N Remobilization, by Benjamin Warth_051120 ---
			self.n_litter_remobilized[LC] = ifthenelse(pcrand(self.annual[LC], self.D[LC] >= 2), 0, 
			self.litter_input_dm_lv[LC] * self.NTar_lv[LC] * self.remob_efficacy_n[LC])
			# self.report(self.n_litter_remobilized[LC], "nlrem" + lc_string(LC))
			
			self.n_reserve_remobilized[LC] = min(self.n_demand[LC], 0.2 * self.n_reserves[LC])
			# self.report(self.n_reserve_remobilized[LC], "nrrem" + lc_string(LC))
			
			self.n_reserve_replenish[LC] = max(0, self.n_litter_remobilized[LC] - self.n_demand[LC], 0)
			# self.report(self.n_reserve_replenish[LC], "nrrep" + lc_string(LC))
			
			# Dynamic ceiling for N, trimmed to Wreserves as N is stored in amino acids (not pure N), i.e. C-limited
			self.n_reserves[LC] = ifthenelse(self.veg_per[LC], 
			min(max(0, self.n_reserves[LC] + self.n_reserve_replenish[LC] - self.n_reserve_remobilized[LC]), self.Wreserves[LC] / 6.25), 0)
			# self.report(self.n_reserves[LC], "nres" + lc_string(LC))

			# Nutrient demand; refers to growing tissue only
			self.n_demand[LC] = ifthenelse(self.veg_per[LC],
			max(0, (self.NTar_lv[LC] * self.dWlvPot[LC] + self.NTar_st[LC] * (self.dWstPot[LC] + self.dWrtCoarsePot[LC])\
			+ self.NTar_so[LC] * self.dWsoPot[LC] + self.NTar_rt[LC] * self.dWrtFinePot[LC]) * (1 - self.NFixRatio[LC])\
			-  self.n_litter_remobilized[LC] - self.n_reserve_remobilized[LC]), 0)	# [Mg/ha/d]
			# self.report(self.n_demand[LC], "ndem" + lc_string(LC))
			#self.report(self.dWlvPot[LC], "dwlvp" + lc_string(LC))
			#self.report(self.dWstPot[LC], "dwstp" + lc_string(LC))
			#self.report(self.dWrtFinePot[LC], "dwrfp" + lc_string(LC))
			#self.report(self.n_litter_remobilized[LC], "nlire" + lc_string(LC))
			#self.report(self.n_reserve_remobilized[LC], "nrerem" + lc_string(LC))

			self.p_demand[LC] = ifthenelse(self.veg_per[LC],
			max(0, self.PTar_lv[LC] * self.dWlvPot[LC] + self.PTar_st[LC] * (self.dWstPot[LC] + self.dWrtCoarsePot[LC])\
			+ self.PTar_so[LC] * self.dWsoPot[LC] + self.PTar_rt[LC] * self.dWrtFinePot[LC]), 0)	# [Mg/ha/d]
			# self.report(self.p_demand[LC], "pdem" + lc_string(LC))
			
			self.k_demand[LC] = ifthenelse(self.veg_per[LC],
			max(0, self.KTar_lv[LC] * self.dWlvPot[LC] + self.KTar_st[LC] * (self.dWstPot[LC] + self.dWrtCoarsePot[LC])\
			+ self.KTar_so[LC] * self.dWsoPot[LC] + self.KTar_rt[LC] * self.dWrtFinePot[LC]), 0)	# [Mg/ha/d]

			self.n_remob_frac[LC] = ifthenelse(self.dWlv[LC] <= 0, 0, min(1, max(0, (self.n_litter_remobilized[LC] + self.n_reserve_remobilized[LC]) / (self.dWlv[LC] * self.NTar_lv[LC]))))
			# self.report(self.n_remob_frac[LC], "ndemf" + lc_string(LC))

			# ------ NPK limitations as proportion supply / demand ----------------------------------
			self.constr_n[LC] = ifthenelse(self.N_Limit[LC] > 0, self.N_Limit[LC],	# [ ] 1	= no stress; 0 can mean full stress or not planted
			ifthenelse(pcrand(self.PlantAge[LC] > 2, self.n_demand[LC] > 0), max(0, min(1, self.n_plant_av_pr[LC] / self.n_demand[LC])), 1))
			self.constr_n_cum[LC] = ifthenelse(self.veg_per[LC],
			ifthenelse(self.annual[LC], self.constr_n_cum[LC] + (1 - self.constr_n[LC]),
			ifthenelse(self.JulianDay == 1, 0, self.constr_n_cum[LC] + (1 - self.constr_n[LC]))), 0) # [] cumulative N stress values
			self.ncnSCtss.sample(self.constr_n[SC])
			# self.report(self.constr_n[LC], "ncon" + lc_string(LC))
			
			self.constr_p[LC] = ifthenelse(self.P_Limit[LC] > 0, self.P_Limit[LC],	# [ ] 1	= no stress; 0 can mean full stress or not planted
			ifthenelse(pcrand(self.PlantAge[LC] > 2, self.p_demand[LC] > 0), max(0, min(1, self.p_plant_av_pr[LC] / self.p_demand[LC])), 1))
			self.constr_p_cum[LC] = ifthenelse(self.veg_per[LC],
			ifthenelse(self.annual[LC], self.constr_p_cum[LC] + (1 - self.constr_p[LC]),
			ifthenelse(self.JulianDay == 1, 0, self.constr_p_cum[LC] + (1 - self.constr_p[LC]))), 0) # [] cumulative N stress values
			self.pcnSCtss.sample(self.constr_p[SC])
			# self.report(self.constr_p[LC], "pcon" + lc_string(LC))
			
			self.constr_k[LC] = ifthenelse(self.K_Limit[LC] > 0, self.K_Limit[LC],	# [ ] 1 = no stress; 0 can mean full stress or not planted
			ifthenelse(pcrand(self.PlantAge[LC] > 2, self.k_demand[LC] > 0), max(0, min(1, self.k_plant_av_pr[LC] / self.k_demand[LC])), 1))
			self.constr_k_cum[LC] = ifthenelse(self.veg_per[LC],
			ifthenelse(self.annual[LC], self.constr_k_cum[LC] + (1 - self.constr_k[LC]),
			ifthenelse(self.JulianDay == 1, 0, self.constr_k_cum[LC] + (1 - self.constr_k[LC]))), 0) # [] cumulative N stress values
			self.kcnSCtss.sample(self.constr_k[SC])
			# self.report(self.constr_k[LC], "kcon" + lc_string(LC))

			# Use the most constraining reduction factor to calculate actual growth
			self.NPK_MinConst[LC] = min(self.constr_n[LC], self.constr_p[LC], self.constr_k[LC])
			self.NPK_Const[LC] = max(0, min(1, self.NPK_MinConst[LC]))
			self.npkcnSCtss.sample(self.NPK_Const[SC])
			# self.report(self.NPK_Const[LC], "npkc" + lc_string(LC))

            # From WOFOST; but why should growth become 0 below NPK constraint 0.2?
			self.dW_wnpkcon[LC] = ifthenelse(self.dW_wcon[LC] < 0, self.dW_wcon[LC],
			self.dW_wcon[LC] * ifthenelse(self.NPK_Const[LC] >= 0.2, self.NPK_Const[LC], 0))
			# self.report(self.dW_wnpkcon[LC], "dwwnpk" + lc_string(LC))
			# Allocate actual biomass growth to plant organs
			self.dWrt[LC] = ifthenelse(self.dW_wcon[LC] > 0, self.dW_wnpkcon[LC] * self.RootRatio[LC], 
			max(self.dW_wnpkcon[LC] * self.RootRatio[LC] * self.rtcrs_prop[LC], self.ReserveRemobMax[LC] * (-1) * self.Wreserves[LC] * self.RootRatio[LC] * self.rtcrs_prop[LC]))  	# [MgDM/d/ha] 
			# self.report(self.dWrt[LC], "dwrt" + lc_string(LC))
			self.dWlv[LC] = ifthenelse(self.dW_wcon[LC] > 0,
			min(self.dW_wnpkcon[LC] * self.ShootRatio[LC] * self.LeafRatio[LC], self.lai_plant_exprate_max[LC] * ifthenelse(self.annual[LC], 1, self.CrownCoverAreaFraction[LC]) / self.SLA[LC]), 0)	# [MgDM/d/ha]
			#self.report(self.dWlv[LC], "dWlv" + lc_string(LC))
			#self.report(self.lai_plant_exprate_max[LC], "laiepr" + lc_string(LC))
			#self.report(self.SLA[LC], "SLA" + lc_string(LC))

			self.dWso[LC] = ifthenelse(self.dW_wcon[LC] > 0, self.dW_wnpkcon[LC] * self.ShootRatio[LC] * self.HarvAllRatio[LC], 0)  # [MgDM/d/ha]
			self.dWst[LC] = ifthenelse(self.dW_wcon[LC] > 0, self.dW_wnpkcon[LC] * self.ShootRatio[LC] * self.StemRatio[LC],
			max(self.dW_wnpkcon[LC] * (1 - self.RootRatio[LC]), self.ReserveRemobMax[LC] * (-1) * self.Wreserves[LC] * (1 - self.RootRatio[LC] * self.rtcrs_prop[LC])))  	# [MgDM/d/ha] limited to half remobmax
			# self.report(self.dWst[LC], "dwst" + lc_string(LC))

			self.ReserveReplenish[LC] = ifthenelse(self.Wreserves_rel_status[LC] < 1, max(0, self.dW_wnpkcon[LC] * self.ReserveRatio[LC]), 0)

			# update with real demand
			self.ReserveRemob[LC] = min(self.ReserveRemobMax[LC]\
			* ifthenelse(self.PlantAge[LC] == 1, self.Wreserves_ini[LC], self.Wreserves[LC]),\
			ifthenelse(self.NetAssim[LC] < 0, self.ReserveRemob[LC],
			self.ReserveRemob[LC] * self.NPK_Const[LC]))


			self.Wreserves[LC] = ifthenelse(self.veg_per[LC] == False, scalar(0),
			ifthenelse(self.PlantAge[LC] == 1, self.Wreserves_ini[LC],
			min(max(0, self.Wreserves[LC] + self.ReserveReplenish[LC] - self.ReserveRemob[LC]),
			self.ReserveFraction_max[LC] * (self.w_rtf_pl[LC] + ifthenelse(self.IsTree[LC], self.w_rtc_pl[LC] + self.Wtr[LC], self.w_rtc_pl[LC])
			* max(0.15, 1 - ln(1 + ifthenelse(self.IsTree[LC], (self.w_rtc_pl[LC] + self.Wtr[LC]) / self.plant_dens[LC], self.w_rtc_pl[LC]) / 5))))))
			self.WreservesSCtss.sample(self.Wreserves[SC])
			#self.report(self.Wreserves_ini[LC], "resi" + lc_string(LC))
			#self.report(self.w_rt_pl[LC], "wrt2" + lc_string(LC))
			#self.report(self.Wreserves[LC], "res2" + lc_string(LC))
				
			self.Wreserves_rel_status[LC] = max(0, min(1, ifthenelse((self.ReserveFraction_max[LC] * (self.w_rt_pl[LC] + ifthenelse(self.IsTree[LC], self.Wtr[LC], 0))) == 0, 0,
			self.Wreserves[LC] / (self.ReserveFraction_max[LC] * (self.w_rtf_pl[LC] + ifthenelse(self.IsTree[LC], self.w_rtc_pl[LC] + self.Wtr[LC], self.w_rtc_pl[LC]))
			* max(0.15, 1 - ln(1 + ifthenelse(self.IsTree[LC], (self.w_rtc_pl[LC] + self.Wtr[LC]) / self.plant_dens[LC], self.w_rtc_pl[LC]) / 5))))))
			self.Wreserves_rel_statusSCtss.sample(self.Wreserves_rel_status[SC])


			# Tree diameter breast height [cm]; allometry: Wstem = a * DBH ^ b
			self.DBH[LC] = ifthenelse(self.w_st[LC] <= 0, 0,
			# GC== correct calculation
			max(max(0.3, self.DBH[LC]), # DBH is at least 0.1 cm and cannot shrink
			exp(ln(self.w_st[LC] * 1000 / self.plant_dens[LC] / self.aStemAllometry[LC]) / self.bStemAllometry[LC])))	# Factor 1000 converts Mg into kg
			self.dbhSCtss.sample(self.DBH[SC])

			#self.report(self.w_rtf_pl[LC], "wrfp4" + lc_string(LC))

			# --------------------------------------------------------------------------------------------------------------------------
			# ------ Root system morphology and belowground competition in intercropped systems ----------------------------------------
			# --------------------------------------------------------------------------------------------------------------------------
			# ------ Average over all weighting factors (water, N, P, K, Wrt previous timestep).  These should add up to 1 over the horizons
			# Step 1: Standardise resources between horizons (so that they add up to one) and then weigh resources by constraints for the plant.
			# The highest resource supply of the most limiting resource gets the highest score. Additionally, existing roots count for the weighting.
			# This section is not about actual uptake or root growth, but proportional distribution between hor.
		self.rt_wt_wat_linear_pr = 0
		for h in range(self.n_hor):
			self.wrt_wt_dm[h] = {}
			self.rt_wt_wat_lin[h] = {}
			self.wrt_wt_n[h] = {}
			self.wrt_wt_p[h] = {}
			self.wrt_wt_k[h] = {}
			for LC in range(self.IC_rounds):
				#  First, existing root distribution determines weighting (because new roots originate from existing ones).
				self.wrt_wt_dm[h][LC] = ifthenelse(pcrand(self.top_soil[h], self.PlantAge[LC] == 1), self.w_rt_pl_ini[LC],\
				ifthenelse(self.rt_sys_depth[h][LC] == 0, 0,\
				ifthenelse(self.w_rtf_pl[LC] == 0, 0, self.w_rtf[h][LC] / (self.w_rtf_pl[LC]))))	# []
				# self.report(self.wrt_wt_dm[h][LC], "wwdm{}".format(h+1) + lc_string(LC))
				# self.report(self.w_rtf[h][LC], "wrfdm{}".format(h+1) + lc_string(LC))
				# self.report(self.w_rt_pl_ini[LC], "wrini" + lc_string(LC))

				# NPK weighting: Concentrations, not stocks, are used as the root system cannot necessarily reach all parts of a horizon.
				# If nutrients are not limiting, weighting factor is the same for all horizons
				self.wrt_wt_n[h][LC] = ifthenelse(pcror(self.n_mean_conc_pr == 0, self.constr_n[LC] == 1),
				self.n_conc_av[h] / self.n_hor,
				self.n_conc_av[h] / self.n_mean_conc_pr * (1 - self.constr_n[LC]))	# []
				# self.report(self.wrt_wt_n[h][LC], "wwn{}".format(h+1) + lc_string(LC))
				# self.report(self.n_mean_conc_pr, "nmncp")
				# self.report(self.n_conc_av[h], "nca{}_".format(h+1))
				
				self.wrt_wt_p[h][LC] = ifthenelse(pcror(self.p_mean_conc_pr == 0, self.constr_p[LC] == 1),
				self.p_conc_av[h] / self.n_hor,
				self.p_conc_av[h] / self.p_mean_conc_pr * (1 - self.constr_p[LC]))	# []
				# self.report(self.wrt_wt_p[h][LC], "wwp{}".format(h+1) + lc_string(LC))
				self.wrt_wt_k[h][LC] = ifthenelse(pcror(self.k_mean_conc_pr == 0, self.constr_k[LC] == 1),
				self.k_conc_av[h] / self.n_hor,
				self.k_conc_av[h] / self.k_mean_conc_pr * (1 - self.constr_k[LC]))	# []
				# self.report(self.wrt_wt_k[h][LC], "wwk{}".format(h+1) + lc_string(LC))

			# Linearise matric head scale 0 to -150,000 mm (PWP) to reduction factor 1 to 0, using a non-linear empiric function
			self.rt_wt_wat_lin[h] = max(0, 1 - 0.000000000001 * self.psi[h] ** 3)	 # [] dimensionless
			self.rt_wt_wat_linear_pr = self.rt_wt_wat_linear_pr + self.rt_wt_wat_lin[h]
		self.rt_wt_wat_lin_mean = self.rt_wt_wat_linear_pr / self.n_hor
		# self.report(self.rt_wt_wat_lin_mean, "rwlm")

		for LC in range(self.IC_rounds):
			self.wrt_wt_all_mean_pr[LC] = 0
			# self.report(self.constr_wat[SC], "wcn1")
		for h in range(self.n_hor):
			self.wrt_wt_wat_norm[h] = {}
			self.wrt_wt_all_mean[h] = {}
			for LC in range(self.IC_rounds):
			# Normalise between horizons
				self.wrt_wt_wat_norm[h][LC] = ifthenelse(pcror(self.rt_wt_wat_lin_mean == 0, self.constr_wat[LC] == 1),
				self.rt_wt_wat_lin[h] / self.n_hor,
				self.rt_wt_wat_lin[h] / self.rt_wt_wat_lin_mean	* (1 - self.constr_wat[LC]))	# []
				# self.report(self.wrt_wt_wat_norm[h][LC], "wwwn{}".format(h+1) + lc_string(LC))
				# Future: self.soilBDRankTop: First normalise BD the lowest BD being 1

				# Step 2: Average between weighting factors per horizon (sum of resources multiplied by existing root weight), so that for wrt[h] = 0 mean is also 0. Horizons don't necessarily add up to 1!
				self.wrt_wt_all_mean[h][LC] = ifthenelse(pcrand(self.veg_per[LC], self.wrt_wt_dm[h][LC] > 0), (self.wrt_wt_dm[h][LC]\
				+ self.wrt_wt_n[h][LC] + self.wrt_wt_p[h][LC] + self.wrt_wt_k[h][LC] + self.wrt_wt_wat_norm[h][LC]) / 5., 0)
				# self.report(self.wrt_wt_all_mean[h][LC], "wwam{}".format(h+1) + lc_string(LC))
				
				self.wrt_wt_all_mean_pr[LC] = self.wrt_wt_all_mean_pr[LC] + self.wrt_wt_all_mean[h][LC]

		for LC in range(self.IC_rounds):
			self.dwnrt_p[LC] = 0
			self.w_rtf_pl[LC] = scalar(0)
			self.w_rtc_pl[LC] = 0
			self.dWDrt_pr[LC] = 0
			self.w_rtf_pruned[LC] = scalar(0)
			self.w_rtc_pruned[LC] = scalar(0)
		for h in range(self.n_hor):
			self.wrt_wt_all_norm[h] = {}
			self.dw_rt[h] = {}
			self.dWDrt[h] = {}
			self.dWDrt_exp[h] = {}
			self.dw_rtcrs[h] = {}
			self.dw_rtf[h] = {}
			self.dwnrt[h] = {}
			self.w_rtf_pruned[h] = {}
			self.w_rtc_pruned[h] = {}
			for LC in range(self.IC_rounds):
				# New loop to operate with the final value of self.wrt_wt_all_mean_pr[LC]
				# Normalise averages over horizons - so that they add up to one
				self.wrt_wt_all_norm[h][LC] = ifthenelse(self.wrt_wt_all_mean[h][LC] == 0, 0,
				self.wrt_wt_all_mean[h][LC] / self.wrt_wt_all_mean_pr[LC])
				# self.report(self.wrt_wt_all_norm[h][LC], "wwan{}".format(h+1) + lc_string(LC))

				# Step 3: Multiply horizon-wise weighting factors with dWrt
				self.dw_rt[h][LC] = self.dWrt[LC] * self.wrt_wt_all_norm[h][LC]
				# self.report(self.dw_rt[h][LC], "dwrt{}".format(h+1) + lc_string(LC))

				# ------ Root death due to age ---------------------------------------------------------------------------------------------
				# Define an empirical exponent for root death by age (a function of fine root weight)
				self.dWDrt_exp[h][LC] = ifthenelse(self.w_rtf[h][LC] == 0, 0, max(0.000000001, min(3, exp(-3. / self.w_rtf[h][LC]))))
				# self.report(self.dWDrt_exp[h][LC], "tst{}".format(h+1) + lc_string(LC))

				# Only fine roots older than root turnover time die
				self.dWDrt[h][LC] = ifthenelse(pcror(self.PlantAge[LC] > self.FineRootTurnoverTime[LC], self.PresVeg[LC]),
				ifthenelse(self.annual[LC], self.w_rtf[h][LC] / self.FineRootTurnoverTime[LC],
				(1. / self.FineRootTurnoverTime[LC]) * self.w_rtf[h][LC] * (1 - self.dWDrt_exp[h][LC])), 0)	 # [MgDM/d/ha]
				# self.report(self.dWDrt[h][LC], "dwdr{}".format(h+1) + lc_string(LC))
				self.dWDrt_pr[LC] = self.dWDrt_pr[LC] + self.dWDrt[h][LC]

				# Net root growth
				self.dwnrt[h][LC] = (self.dw_rt[h][LC] - self.dWDrt[h][LC])	# [MgDM/d/ha]
				# self.report(self.dwnrt[h][LC], "dwnr{}".format(h+1) + lc_string(LC))
				self.dwnrt_p[LC] = self.dwnrt_p[LC] + self.dwnrt[h][LC]	# [MgDM/d/ha]

				# User defined constant proportion of net root growth goes into coarse roots (only for woody plants)
				# reduced coarse root allocation if reserves are depleting (same as for stems)
				self.dw_rtcrs[h][LC] = ifthenelse(self.dWrt[LC] <= 0, self.dw_rt[h][LC], self.dwnrt[h][LC] * self.rtcrs_prop[LC] * ifthenelse(self.IsTree[LC], self.Wreserves_rel_status[LC]**2, 1)) 	 # [Mg/d/ha] adjusted
				# self.report(self.dw_rtcrs[h][LC], "dwrc{}".format(h+1) + lc_string(LC))
				# Fine root growth
				self.dw_rtf[h][LC] = self.dwnrt[h][LC] - self.dw_rtcrs[h][LC]	 # [Mg/d/ha]
				# self.report(self.dw_rtf[h][LC], "dwrf{}".format(h+1) + lc_string(LC))

				# GC==
				# --- Pruning induced root death --------------------------------------------------------------------------------------------------------------
				self.w_rtf_pruned[h][LC] = ifthenelse(self.veg_per[LC],
				ifthenelse(pcror(self.JulianDay == self.PruneDay1[LC], self.JulianDay == self.PruneDay2[LC]), min(0.9, 0.4 * self.PruningRateLeaf[LC]) * self.w_rtf[h][LC], 0), 0)  # factor 0.9 is estimated - need to be verified by literature review
				self.w_rtc_pruned[h][LC] = ifthenelse(self.veg_per[LC],
				# Adjusting impact of pruning on coarse root biomass 
				ifthenelse(pcror(self.JulianDay == self.PruneDay1[LC], self.JulianDay == self.PruneDay2[LC]), min(0.2, 0.0 * self.PruningRateBranches[LC]) * self.w_rtc[h][LC], 0), 0) # factor 0.5 is estimated - need to be verified by literature review

				#self.report(self.w_rtf[h][LC], "wrf4{}".format(h+1) + lc_string(LC))
				
				# ------- Convert root biomass to fine and coarse roots -------------------------------------
				# self.w_rtf[h][LC] = ifthenelse(self.veg_per[LC], max(0, self.w_rtf[h][LC] + self.dw_rtf[h][LC]), 0)	 # [Mg/d/ha]
				self.w_rtf[h][LC] = ifthenelse(self.veg_per[LC], max(0, self.w_rtf[h][LC] + self.dw_rtf[h][LC] - self.w_rtf_pruned[h][LC]), 0)	 # [Mg/d/ha]
				#self.report(self.w_rtf[h][LC], "wrf5{}".format(h+1) + lc_string(LC))
				self.w_rtf_pl[LC] = self.w_rtf_pl[LC] + self.w_rtf[h][LC]	 # [Mg/d/ha]
				self.wrtfSCtss.sample(self.w_rtf_pl[SC])
				#self.report(self.w_rtf_pl[LC], "wrfp5" + lc_string(LC))
				# self.w_rtc[h][LC] = ifthenelse(self.veg_per[LC], self.w_rtc[h][LC] + self.dw_rtcrs[h][LC], 0)	 # [Mg/d/ha]
				self.w_rtc[h][LC] = ifthenelse(self.veg_per[LC], max(0, self.w_rtc[h][LC] + self.dw_rtcrs[h][LC] - self.w_rtc_pruned[h][LC]), 0)	 # [Mg/d/ha]
				# self.report(self.w_rtc[h][LC], "wrc{}".format(h+1) + lc_string(LC))
				self.w_rtc_pl[LC] = self.w_rtc_pl[LC] + self.w_rtc[h][LC]	# [Mg/d/ha]
				self.wrtcSCtss.sample(self.w_rtc_pl[SC])
				# self.report(self.w_rtc_pl[LC], "wrcp" + lc_string(LC))
		
		for LC in range(self.IC_rounds):
			# ------ Root system morphology (unaffected by soil properties) ------------------------------------------------------------
			# Root system modelled as a series of cylinders (one per soil horizon) with given fixed radius / depth ratio (shape factor)
			# Individual plant level, thus w_rt needs to be divided by planting density
			# Calculate pure rhizosphere without fine root volume (calculated for whole plant independently of horizons)
			self.rhizo_cross[LC] = ifthenelse(self.veg_per[LC],
			(self.PI * (self.rad_rtf[LC] + self.rhizo_rad[LC]) ** 2 - self.PI * self.rad_rtf[LC] ** 2), 0)	# ([mm] + [mm])^2 - [mm^2]	= [mm^2]
			self.rt_sys_depth_pl_before[LC] = self.rt_sys_depth_pl[LC]
			self.rt_sys_depth_pl[LC] = 0
			self.w_rt_pl[LC] = 0

		for h in range(self.n_hor):
			self.rtc_sys_vol[h] = {}
			self.w_rt[h] = {}

			for LC in range(self.IC_rounds):
				# Convert root biomass into volume
				self.rtf_sys_vol[h][LC] = ifthenelse(self.veg_per[LC],
				max(0, self.rtf_sys_vol[h][LC] + (self.dw_rtf[h][LC]) * self.rt_sys_mass_to_vol[LC] / self.plant_dens[LC]), 0)	# [Mg / ha] * [m^3 / Mg] / [plants / ha] = [m^3 / plant]
				# self.report(self.rtf_sys_vol[h][LC], "rsv{}".format(h+1) + lc_string(LC))
				# self.rtf_sys_vol_pl[LC] = self.rtf_sys_vol_pl[LC] + self.rtf_sys_vol[h][LC]
				# self.report(self.rtf_sys_vol_pl[LC], "rsvp" + lc_string(LC))
				
				# Root volume per ha, used for BD calculation, cannot become > 70 % of the soil volume
				self.rt_sys_vol_ha[h][LC] = min(0.7 * self.thickness[h] * 100, self.rtf_sys_vol[h][LC] * self.plant_dens[LC])	# [m^3 / ha]
				# Coarse root volume is not calculated as root system volume but as pure root volume
				self.rtc_sys_vol[h][LC] = self.w_rtc[h][LC] / self.rtmdc[LC] / self.plant_dens[LC]	# [Mg / ha] / [Mg / m^3] / [plants / ha] = [m^3 / plant]
				# ------ Sum up root biomass -------------
				self.w_rt[h][LC] = self.w_rtc[h][LC] + self.w_rtf[h][LC]  # [Mg/ha]
				# self.report(self.w_rt[h][LC], "wrt{}".format(h+1) + lc_string(LC))
				self.w_rt_pl[LC] = self.w_rt_pl[LC] + self.w_rt[h][LC]
				self.wrtSCtss.sample(self.w_rt_pl[SC])
				# self.report(self.w_rt_pl[LC], "wrtp" + lc_string(LC))

		# New loop needed, because rtf_sys_vol_pl needs to be added up first for later update of fine root biomass (self.w_rtf[h][LC])
		for LC in range(self.IC_rounds):
			self.rtf_sys_vol_pl[LC] = 0
			
		for h in range(self.n_hor):
			self.rooted_thickness[h] = {}
			self.rt_sys_depth_before[h] = {}
			self.rt_sys_depth_overshoot[h] = {}
			self.len_rtf[h] = {}
			self.rhizo_vol[h] = {}
			self.rhizo_in_overlap[h] = {}
			self.rhizo_share_overlap[h] = {}

			for LC in range(self.IC_rounds):
				# ------ Root system depth	  ---------------------------------------------------------------------------------------------
				# Rooting (depth rt_sys_depth[h][LC]) is determined by volume and shape factor, limited to thickness[h].
				# Once depth exceeds thickness[h], overshoot[h] will be induced. Then root growth in [h+1] will be induced; rtf_sys_vol[h+1][LC] will be > 0 in the next timestep
				# In a first instance, top soil root depth is limited to initial topsoil depth as otherwise it will increase disproportionally in sedimentation areas.

				# Rooting depth set back to zero at end vegetation period
				self.rt_sys_depth_before[h][LC] = ifthenelse(self.veg_per[LC], self.rt_sys_depth[h][LC], 0)
				if h == 0:
					# Potential rooting depth
					self.rt_sys_depth[h][LC] = ifthenelse(self.rt_sys_depth_pl_before[LC] >= self.rootSysDepthMax[LC],
					min(self.rt_sys_depth[h][LC], self.rt_sys_depth_before[h][LC]),
					ifthenelse(self.rtf_sys_vol[h+1][LC] > 0, self.thickness[h],
					ifthenelse(self.rtf_sys_vol[h][LC] > 0,
					(self.rtf_sys_vol[h][LC] / (self.PI * self.rt_sys_shape[LC])) ** (1 / 3.) * 100, 0)))

					self.rt_sys_depth_overshoot[h][LC] = max(0, self.rt_sys_depth[h][LC] - self.thickness[h])
					# Actual rooting depth
					self.rt_sys_depth[h][LC] = min(self.thickness[h], self.rt_sys_depth[h][LC])

				elif h == self.n_hor - 1:
					self.rt_sys_depth[h][LC] = ifthenelse(self.rt_sys_depth_pl_before[LC] >= self.rootSysDepthMax[LC],
					min(self.rt_sys_depth[h][LC], self.rt_sys_depth_before[h][LC]),
					ifthenelse(pcrand(self.rt_sys_depth[h-1][LC] < self.thickness[h-1], self.rtf_sys_vol[h][LC] <= 0), 0,\
					self.rt_sys_depth_overshoot[h-1][LC] + ifthenelse(self.rtf_sys_vol[h][LC] > 0,\
					(self.rtf_sys_vol[h][LC] / (self.PI * self.rt_sys_shape[LC])) ** (1 / 3.) * 100, 0)))

					self.rt_sys_depth_overshoot[h][LC] = scalar(0)
				else:
					self.rt_sys_depth[h][LC] = ifthenelse(self.rt_sys_depth_pl_before[LC] >= self.rootSysDepthMax[LC],
					min(self.rt_sys_depth[h][LC], self.rt_sys_depth_before[h][LC]),
					ifthenelse(self.rtf_sys_vol[h+1][LC] > 0, self.thickness[h],
					ifthenelse(pcrand(self.rt_sys_depth[h-1][LC] < self.thickness[h-1], self.rtf_sys_vol[h][LC] <= 0), 0,\
					self.rt_sys_depth_overshoot[h-1][LC] + ifthenelse(self.rtf_sys_vol[h][LC] > 0,\
					(self.rtf_sys_vol[h][LC] / (self.PI * self.rt_sys_shape[LC])) ** (1 / 3.) * 100, 0))))

					self.rt_sys_depth_overshoot[h][LC] = max(0, self.rt_sys_depth[h][LC] - self.thickness[h])
					self.rt_sys_depth[h][LC] = min(self.thickness[h], self.rt_sys_depth[h][LC])

				#self.report(self.rt_sys_depth[h][LC], "rsd{}".format(h+1) + lc_string(SC))
				#self.report(self.rt_sys_depth_overshoot[h][LC], "ovr{}".format(h+1) + lc_string(SC))
				self.rt_sys_depth_pl[LC] = self.rt_sys_depth_pl[LC] + self.rt_sys_depth[h][LC]	# [cm]
				self.rdSCtss.sample(self.rt_sys_depth_pl[SC])
				# self.report(self.rt_sys_depth_pl[LC], "rsdp" + lc_string(LC))
				if h == 0:
					self.rooted_thickness[h][LC] = min(self.thickness[h], max(self.rt_sys_depth_pl[LC], self.rt_sys_depth_pl[LC] - self.thickness[h]))
				else:
					self.rooted_thickness[h][LC] = min(self.thickness[h], max(0, self.rt_sys_depth_pl[LC] - self.lower_bound[h-1]))
				# self.report(self.rooted_thickness[h][LC], "rtth{}".format(h+1) + lc_string(LC))
				
				# ------ Update rtf_sys_vol according to new rooting depths ----------------
				# We use the reverse calculation of depth
				self.rtf_sys_vol[h][LC] = self.PI * self.rt_sys_shape[LC] * ((self.rt_sys_depth[h][LC] / 100) ** 3.) # [m^3 / plant]
				# self.report(self.rtf_sys_vol[h][LC], "rsva{}".format(h+1) + lc_string(LC))
				# Sum up root volume across horizons (for later weighting of wrt_wt_dm[h][LC])
				self.rtf_sys_vol_pl[LC] = self.rtf_sys_vol_pl[LC] + self.rtf_sys_vol[h][LC] # [m^3 / plant]
				# self.report(self.rtf_sys_vol_pl[LC], "rsvap" + lc_string(LC))

				# ------ Root system radius ------------------------------------------------------------------------------------------------
				self.rt_sys_rad[h][LC] = ifthenelse(pcror(self.rtf_sys_vol_pl[LC] == 0, self.thickness[h] == 0), 0,
				ifthenelse(self.veg_per[LC], min(self.rt_sys_rad_max[LC],
				self.rt_sys_shape[LC] * self.rt_sys_depth[h][LC]), 0))
				# self.report(self.rt_sys_rad[h][LC], "rad{}".format(h+1) + lc_string(LC))
				# self.report(self.rt_sys_rad_max[LC], "radmax" + lc_string(LC))

		for h in range(self.n_hor):
			for LC in range(self.IC_rounds):
				# ------ Update weighting of fine root dm between horizons according to fine root volumes ----------------
				# New loop needed here because rtf_sys_vol_pl needs to be completed over all horizons first
				self.w_rtf[h][LC] = ifthenelse(self.rtf_sys_vol_pl[LC] == 0, 0, self.w_rtf_pl[LC] * self.rtf_sys_vol[h][LC] / self.rtf_sys_vol_pl[LC])
				#self.report(self.w_rtf[h][LC], "wrf6{}".format(h+1) + lc_string(LC))
		for LC in range(self.IC_rounds):
			self.w_rtf_pl[LC] = scalar(0)
		for h in range(self.n_hor):
			for LC in range(self.IC_rounds):
				# Needed to make all horizons addup to 1 for wrt_wt_dm in next ts
				self.w_rtf_pl[LC] = self.w_rtf_pl[LC] + self.w_rtf[h][LC]	 # [Mg/d/ha]
				# self.report(self.w_rtf_pl[LC], "wrfbp" + lc_string(LC))

				# ------ Fine root length --------------------------------------------------
				self.len_rtf[h][LC] = self.w_rtf[h][LC] / self.dens_rtf[LC] / (self.PI * self.rad_rtf[LC] ** 2) * 1000000	 # [Mg/ha]/[Mg/m^3]/[mm^2]*1000000 = [m/ha]
				# self.report(self.len_rtf[h][LC], "rld{}".format(h+1) + lc_string(LC))

				# ------ Rhizosphere volumne --------------------------------------------------
				# Rhizosphere is limited to volume determined by max root system volume and stone volume given by soil & species; fine root system vol; and RLD rhizosphere radius. All this multiplied with progressive discount for root overlap
				self.rhizo_vol[h][LC] = min(self.PI * self.rt_sys_rad_max[LC] ** 2 * self.thickness[h] * (1 - self.stones[h]) / 100, self.rtf_sys_vol[h][LC],
				self.len_rtf[h][LC] * (self.rhizo_cross[LC] / 10000.) / self.plant_dens[LC])\
				* (1 - exp(-self.len_rtf[h][LC] * self.rhizo_cross[LC] * self.rt_branch_fact[LC]))
				# Units in min brackets: [m²]*[cm], [m^3 / plant], [m/ha] * [mm^2] / [plants/ha], all resulting in [m³/plant]
				# Multiplied by an exponent for curve shape (units not relevant)
				# self.report(self.rhizo_vol[h][LC], "rhv{}".format(h+1) + lc_string(LC))

				# Update only topsoil for the time between planting and germination (start of veg_per)
				if h == 0:
# Should be a species-specific user input
					seed_radius = 0.008	# [m] including its "rhizosphere"
					self.rhizo_vol[h][LC] = ifthenelse(pcrand(self.PlantPlant[LC], self.veg_per[LC] == False),\
					4 / 3. * self.PI * seed_radius ** 3, self.rhizo_vol[h][LC])
					# self.report(self.rhizo_vol[h][LC], "rhv{}b".format(h+1) + lc_string(LC))

			# ------ Overlap of root systems -----------------------------------------------------------------------------------------------
			# Check whether there is any overlap: self.rootSysRadSpA > intercropDist.
			# In this case h in rt_overlap_h is height of the overlap segment in top view (not tree height!)
				if LC == SC:
					self.rt_overlap_h[h] = scalar(0)
				if LC == IC:
					self.rt_overlap_h[h] = ifthenelse(self.intercropped_plot, ifthenelse(pcror(self.rt_sys_rad[h][SC] == 0, self.rt_sys_rad[h][IC] == 0), 0,
					max(0, max(self.rt_sys_rad[h][SC], self.rt_sys_rad[h][IC]) - self.interSpeciesDist * 100)), 0)	 # [cm / per plant of SpA]
				# self.report(self.rt_overlap_h[h], "olH{}_".format(h+1))

			if self.IntercropModuleOn == 1:
				# If there is no overlap or root system radius is zero, this term becomes 1 and the segment area below becomes zero:
				self.rt_overlap_exp[h] = ifthenelse(self.rt_sys_rad[h][SC] == 0, 0, min(1, max(0, 1 - self.rt_overlap_h[h] / self.rt_sys_rad[h][SC])))
				# self.report(self.rt_overlap_exp[h], "rtove{}_".format(h+1))
				self.rt_overlap_alpha[h] = ifthenelse(pcror(self.intercropped_plot == False, self.rt_sys_rad[h][SC] == 0), 1,\
				2 * scalar(acos(self.rt_overlap_exp[h])))	 # [radians]
				# self.report(self.rt_overlap_alpha[h], "ovalp{}_".format(h+1))

				# https://rechneronline.de/pi/kreissegment.php
				self.rt_overlap_seg_area_SpA[h] = ifthenelse(pcror(self.intercropped_plot == False, self.rt_sys_rad[h][SC] == 0), 0,
				self.rt_sys_rad[h][SC] ** 2 / 2. * (self.rt_overlap_alpha[h] - sin(self.rt_overlap_alpha[h])) / 10000.)	 # [m^2/plant SpA]
				# self.report(self.rt_overlap_seg_area_SpA[h], "segA{}_".format(h+1))
				
				# Max area required for one plant of SpB (at its planting distance, i.e. full growth)
				self.areaReqSpB = ifthenelse(self.intercropped_plot, self.RowDistance[IC] * self.RowDistanceWithin[IC], 0)	 # [m^2 / plant]
				# self.report(self.areaReqSpB, "reqB")
				# Number of SpB (at given planting distance) that fit into one root system area of SpA (= 2 segments)
				self.nr_SpB_seg_SpA[h] = ifthenelse(self.areaReqSpB == 0, 0, (2 * self.rt_overlap_seg_area_SpA[h]) / self.areaReqSpB)	 # [m^2 / m^2]
				# self.report(self.nr_SpB_seg_SpA[h], "nrspB{}_".format(h+1))
				
				# Actual root system area and volume of SpB under all SpA segments
				self.rt_overlap_area[h] = min(10000, self.plant_dens[SC] * self.nr_SpB_seg_SpA[h] * min(self.areaReqSpB, self.PI * self.rt_sys_rad[h][IC] ** 2 / 10000.))	# [m^2 / ha]
				# self.report(self.rt_overlap_area[h], "ovar{}_".format(h+1))
				self.rt_overlap_vol[h] = ifthenelse(self.intercropped_plot, self.rt_overlap_area[h] * min(self.rt_sys_depth[h][SC], self.rt_sys_depth[h][IC]) / 100., 0)  # [m^2 / ha] * [cm /100] = [m^3 / ha]
				# self.report(self.rt_overlap_vol[h], "ovol{}_".format(h+1))
			else:
				# If the IC module is switched off, there will be no overlap in root systems accounted for
				self.rt_overlap_vol[h] = scalar(0)
				self.rhizo_share_overlap[h][SC] = scalar(0)

			for LC in range(self.IC_rounds):
				# Average rhizosphere volume per individual plant in overlap volume
				# rt_overlap_vol refers to both species and thus division by plant_dens[LC] is needed
				# Division by rtf_sys_vol[h][LC] is needed to relate overlap to entire rootstock volume
				self.rhizo_in_overlap[h][LC] = ifthenelse(self.rtf_sys_vol[h][LC] == 0, 0, self.rhizo_vol[h][LC] * self.rt_overlap_vol[h] / (self.rtf_sys_vol[h][LC] * self.plant_dens[LC]))	# [[m^3 / ha]
				# self.report(self.rhizo_in_overlap[h][LC], "rhio{}".format(h+1) + lc_string(LC))

				if LC == IC:
					# Proportional shares per species' rhizospheres
					# Inside IC loop, otherwise IC parameters are not found!
					self.rhizo_share_overlap[h][SC] = ifthenelse(self.intercropped_plot,\
					ifthenelse(self.rhizo_in_overlap[h][SC] + self.rhizo_in_overlap[h][IC] == 0, 0,
					self.rhizo_in_overlap[h][SC] / (self.rhizo_in_overlap[h][SC] + self.rhizo_in_overlap[h][IC])), 1)
					self.rhizo_share_overlap[h][IC] = ifthenelse(self.rhizo_in_overlap[h][SC] + self.rhizo_in_overlap[h][IC] == 0, 0,
					self.rhizo_in_overlap[h][IC] / (self.rhizo_in_overlap[h][SC] + self.rhizo_in_overlap[h][IC]))
				# self.report(self.rhizo_share_overlap[h][LC], "rhso{}".format(h+1) + lc_string(LC))

		# ------ Water uptake as determined by root system volume -----------------------------------------
		# New loop, because the previous one needs to have iterated over both LC first
		for LC in range(self.IC_rounds):
			# Revision 101: Unify nomenclatur: p --> pr for profile
			self.wat_av_pr[LC] = 0
			self.plant_up_wat_prel_pr[LC] = 0

		self.plant_up_wat_prel = {}
		for h in range(self.n_hor):
			self.plant_up_wat_prel[h] = {}
			for LC in range(self.IC_rounds):
				# self.report(self.rhizo_share_overlap[h][LC], "rhso{}".format(h+1) + lc_string(LC))
				# Available water is theta available in the soil multiplied with a reduction factor for soil volume under competition\
				# Division by thickness scales rooted volume to horizon volume; factor 10 is a conversion factor
				self.wat_av[h][LC] = ifthenelse(self.thickness[h] == 0, 0,
				max(0, self.theta[h] - self.theta_crit[h][LC]) * max(0, min(1, (self.rhizo_vol[h][LC] * self.plant_dens[LC]
				- (1 - self.rhizo_share_overlap[h][LC]) * self.rt_overlap_vol[h]) / (self.thickness[h] * 10))))	# [mm]
				# self.report(self.wat_av[h][LC], "wav{}".format(h+1) + lc_string(LC))
				
				self.wat_av_pr[LC] = self.wat_av_pr[LC] + self.wat_av[h][LC]
				self.watavpSCtss.sample(self.wat_av_pr[SC])
				# self.report(self.wat_av_p[LC], "wavp" + lc_string(LC))
			# If water demand (tr_act) cannot be met, all available water is taken up.
			# During luxury consumption, available water from the top horizon is depleted first according to the normalised water weighting factor.
				# Subsoil: During luxury consumption uptake limited by demand (after subtraction of what has been taken up from topsoil), supply, weighted uptake, and minimum of demand and weighted subsoil uptake
				# Revision 101: Unify nomenclatur: p --> pr for profile
				self.plant_up_wat_prel[h][LC] =	 ifthenelse(self.tr_act[LC] >= self.wat_av_pr[LC], self.wat_av[h][LC],\
				ifthenelse(self.top_soil[h],\
				# Revision 101: Unify nomenclatur: p --> pr for profile
				min(self.tr_act[LC], self.wat_av[h][LC], self.wat_av_pr[LC] / self.n_hor * self.wrt_wt_wat_norm[h][LC]),\
				min(self.tr_act[LC] - self.plant_up_wat_prel_pr[LC], self.wat_av[h][LC],
				self.wat_av_pr[LC] / self.n_hor * self.wrt_wt_wat_norm[h][LC],
				max(0, self.tr_act[LC] - self.wat_av_pr[LC] / self.n_hor * self.wrt_wt_wat_norm[h][LC]))))	# [mm]
				# self.report(self.plant_up_wat_prel[h][LC], "pupr{}".format(h+1) + lc_string(LC))

				self.plant_up_wat_prel_pr[LC] = self.plant_up_wat_prel_pr[LC] + self.plant_up_wat_prel[h][LC]
				# self.report(self.plant_up_wat_prel_pr[LC], "puprp" + lc_string(LC))
				
		for LC in range(self.IC_rounds):
			self.plant_up_wat_post_pr[LC] = 0
			self.plant_up_wat_pr[LC] = 0

		self.plant_up_wat_post = {}
		for h in range(self.n_hor):
			self.plant_up_wat_post[h] = {}
			for LC in range(self.IC_rounds):
				# Second round topsoil: If previous round was not sufficient to meet overall demand (supply in topsoil > weighted demand AND supply in subsoil not sufficient to complete overall demand), fill up rest from topsoil. Then fill up the rest from remaining water in subsoil until total demand is met
			# Revision 101: Unify nomenclatur: p --> pr for profile
				self.plant_up_wat_post[h][LC] = ifthenelse(self.plant_up_wat_prel_pr[LC] >= self.tr_act[LC], 0, \
				ifthenelse(self.top_soil[h],  
				min(self.wat_av[h][LC] - self.plant_up_wat_prel[h][LC], self.tr_act[LC] - self.plant_up_wat_prel_pr[LC]),
				min(self.tr_act[LC]- self.plant_up_wat_prel_pr[LC] - self.plant_up_wat_post_pr[LC],
				self.wat_av[h][LC] - self.plant_up_wat_prel[h][LC])))
				# self.report(self.plant_up_wat_post[h][LC], "pupo{}".format(h+1) + lc_string(LC))

				self.plant_up_wat_post_pr[LC] = self.plant_up_wat_post_pr[LC] + self.plant_up_wat_post[h][LC]
				# self.report(self.plant_up_wat_post_p[LC], "pupop" + lc_string(LC))
				
				# Overall water upake per horizon
				self.plant_up_wat[h][LC] = max(0, self.plant_up_wat_prel[h][LC] + self.plant_up_wat_post[h][LC])
				# self.report(self.plant_up_wat[h][LC], "pluw{}".format(h+1) + lc_string(LC))
				self.plant_up_wat_pr[LC] = self.plant_up_wat_pr[LC] + self.plant_up_wat[h][LC]
				# self.report(self.plant_up_wat_p[LC], "pluwp" + lc_string(LC))

			self.plant_up_wat_pr_cm[LC] = self.plant_up_wat_pr_cm[LC] + self.plant_up_wat_pr[LC]

			# --------------------------------------------------------------------------------------------------------------------------
			# --------------- Ground covered by weeds (G Cadisch) ----------------------------------------------------------------------
			# --------------------------------------------------------------------------------------------------------------------------
		for h in range(self.n_hor):
			for LC in range(self.IC_rounds):
				# Water stress for weeds
				self.WaterstressWeed = ifthenelse(self.top_soil[h], ifthenelse(pcrand(self.Weed_Switch, self.fc[h] - self.pwp[h] >= 0),
				max(0, min(1, (self.theta[h] - self.pwp[h]) / (self.fc[h] - self.pwp[h]))), 0), 0)

		self.PloughEffect = max(0, ifthenelse(pcror(self.PloughDay1_t, self.PloughDay2_t), scalar(7), self.PloughEffect - 1))
		self.RecentlyPloughed = boolean(ifthenelse(self.PloughEffect > 0, scalar(1), 0))
		for LC in range(self.IC_rounds):
			# Up to 7 days after weeding no regrowth
			self.RecentlyWeeded1[LC] = boolean(ifthenelse(self.Weed_Switch,
			ifthenelse(pcrand(self.PlantAge[LC] >= self.Weeding1st[LC], self.PlantAge[LC] <= self.Weeding1st[LC] + 7), nominal(1), 0), 0))
			self.RecentlyWeeded2[LC] = boolean(ifthenelse(self.Weed_Switch,
			ifthenelse(pcrand(self.PlantAge[LC] >= self.Weeding2nd[LC], self.PlantAge[LC] <= self.Weeding2nd[LC] + 7), nominal(1), 0), 0))
			
			# For perenials
			self.RecentlyWeededyearly1[LC] = boolean(ifthenelse(self.Weed_Switch,
			ifthenelse(pcrand(self.JulianDay >= self.Weedingyearly1[LC], self.JulianDay <= self.Weedingyearly1[LC] + 7), nominal(1), 0), 0))
			self.RecentlyWeededyearly2[LC] = boolean(ifthenelse(self.Weed_Switch,
			ifthenelse(pcrand(self.JulianDay >= self.Weedingyearly2[LC], self.JulianDay <= self.Weedingyearly2[LC] + 7), nominal(1), 0), 0))
			self.RecentlyWeeded[LC] = ifthenelse(self.Weed_Switch, ifthenelse(pcror(self.RecentlyWeeded1[LC], self.RecentlyWeeded2[LC]), boolean(1), boolean(0)), boolean(0))
			self.RecentlyWeededyearly[LC] = ifthenelse(self.Weed_Switch,
			ifthenelse(pcror(self.RecentlyWeededyearly1[LC], self.RecentlyWeededyearly2[LC]), boolean(1), boolean(0)), boolean(0))

			# Light transmission ratio
			self.LTR[LC] = 1 * exp(-0.8 * self.lai_plant[LC])  # []
			
			# LAI increase of understory weeds
			self.dLAIWeedun[LC] = ifthenelse(self.Weed_Switch, 
			self.LAIRGRmax[LC] * ifthenelse(self.veg_per[LC],
			self.LTR[LC] * min(1, self.RespTemp) * self.constr_wat[LC] * self.NPK_Const[LC],
			min(1, self.RespTemp) * self.WaterstressWeed * 0.5), 0)	 
			
			# LAI increase of weeds in open space of field
			self.dLAIWeedop[LC] = ifthenelse(self.Weed_Switch,
			self.LAIRGRmax[LC] * ifthenelse(self.veg_per[LC],
			min(1, self.RespTemp) * self.constr_wat[LC] * self.NPK_Const[LC],
			min(1, self.RespTemp) * self.WaterstressWeed * 0.5), 0)
			
			# LAI of understory weeds
			self.LAIWeedun[LC] = ifthenelse(pcrand(self.Weed_Switch, self.RecentlyPloughed),
			max(0, min(5, self.LAIWeedun[LC] + self.dLAIWeedun[LC] - self.LAIWeedop[LC] * 0.001)), 0)
			
			# LAI of weeds in open space of field
			self.LAIWeedop[LC] = ifthenelse(pcrand(self.Weed_Switch, self.RecentlyPloughed),
			max(0, min(5, self.LAIWeedop[LC] + self.dLAIWeedop[LC] - self.LAIWeedop[LC] * 0.001)), 0)

			self.LAIWeed[LC] = ifthenelse(pcrand(self.Weed_Switch, self.RecentlyPloughed),
			max(0, min(5, self.LAIWeed[LC] + self.dLAIWeedun[LC] * self.canopy_cover[LC]
			+ self.dLAIWeedop[LC] * (1 - self.canopy_cover[LC]) - self.LAIWeed[LC] * 0.001)), 0)

			self.LAIWeed[LC] = ifthenelse(pcrand(self.Weed_Switch, self.RecentlyWeeded[LC]),
			ifthenelse(self.annual[LC], max(0, min(5, self.LAIWeed[LC] + self.dLAIWeedun[LC] * self.canopy_cover[LC]
			+ self.dLAIWeedop[LC] * (1 - self.canopy_cover[LC]) - self.LAIWeed[LC] * 0.001)), self.LAIWeed[LC]), 0)
			
			self.LAIWeed[LC] = ifthenelse(pcrand(self.Weed_Switch, self.RecentlyWeededyearly[LC]),
			ifthenelse(self.annual[LC], self.LAIWeed[LC], max(0, min(5, self.LAIWeed[LC] + self.dLAIWeedun[LC] * self.canopy_cover[LC]
			+ self.dLAIWeedop[LC] * (1 - self.canopy_cover[LC]) - self.LAIWeed[LC] * 0.001))), 0)
			
			# Average weed cover of understory
			self.Weed_cover[LC] = ifthenelse(self.Weed_Switch, 1 - exp(-0.7 * self.LAIWeed[LC]), 0) # [] share of 1

			# --------------------------------------------------------------------------------------------------------------------------
			# ------ Rubber	(G Cadisch)	------------------------------------------------------------------------------------------------
			# --------------------------------------------------------------------------------------------------------------------------
			self.TappingDay[LC] = ifthenelse(pcror(self.Rubber_Switch[LC] == 0, self.W[LC] - self.w_rt_pl[LC] < self.plant_dens[LC] * 0.09), 0,
			ifthenelse(self.Tapping_season_start[LC] <= self.Tapping_season_end[LC],
			ifthenelse(pcrand(self.JulianDay >= self.Tapping_season_start[LC], self.JulianDay <= self.Tapping_season_end[LC]), scalar(1), 0),
			ifthenelse(pcror(self.JulianDay <= self.Tapping_season_end[LC], self.JulianDay >= self.Tapping_season_start[LC]), scalar(1), 0)))
			
			# Start first tapping when tree cirumference >= 50cm, i.e. self.DBH[LC] >= 16cm
			self.Tapping_initial_start[LC] = ifthenelse(self.Rubber_Switch[LC] == 0, 0,
			ifthenelse(self.DBH[LC] <= self.DBHstartTapping[LC], scalar(0), 1))	 
			
			# Up to 70% of daily stem photosynthate allocation for latex production according to P.Thaller (pers. comunication)
			self.LatexFlow_daily_pot[LC] = ifthenelse(self.Rubber_Switch[LC] == 0, 0, self.dWst[LC] * 0.7)	# [MgDM/d/ha]
			
			# Tapping yield max at Tapping_frequency of about 0.67 (polynomial function),
			# i.e. more frequent tapping up to 0.67 will stimulate the proportion of assimilates allocated to the reserves pool at the cost of growth
			# Tapping yield depends on panel size i.e. full latex yield assumed at / above 30cm DBH (large tapping line) below reduced (30 / DBH)
			# Max. 50% (0.5) flow tappable due to half circumference panel
			self.LatexTapping[LC] = ifthenelse(self.Rubber_Switch[LC] == 0, 0, min(self.Potential_Latex_flow[LC],
			self.Tapping_initial_start[LC] * self.TappingDay[LC] * (2.7 * self.Tapping_frequency[LC]
			- 2 * self.Tapping_frequency[LC] * self.Tapping_frequency[LC] + 0.07) * min(self.DBH[LC] / 30. * (self.LatexFlow_daily_pot[LC] * 0.5),
			self.LatexFlow_daily_pot[LC] * 0.5)))	# [MgDM/ha/d] 

			self.LatexTapping_cum[LC] = ifthenelse(self.Rubber_Switch[LC] == 0, 0, self.LatexTapping_cum[LC] + self.LatexTapping[LC])  # [MgDM/ha]
			self.LatexTapping_yearly[LC] = ifthenelse(self.Rubber_Switch[LC] == 0, 0, ifthenelse(self.JulianDay == 365, 0,
			self.LatexTapping_yearly[LC] + self.LatexTapping[LC]))

			self.dWst[LC] = ifthenelse(self.Rubber_Switch[LC] == 0, self.dWst[LC], self.dWst[LC] - self.LatexTapping[LC])	# [MgDM/d/ha]
			self.LatexMilkTapping_cum[LC] = ifthenelse(self.Rubber_Switch[LC] == 0, 0, self.LatexTapping_cum[LC] / 0.35) # [MgFW/ha]  35% rubber content in latex milk
			self.LatexCakeTapping_cum[LC] = ifthenelse(self.Rubber_Switch[LC] == 0, 0, self.LatexTapping_cum[LC] / 0.80) # [MgFW/ha]  20% water in rubbercake from field

			# --------------------------------------------------------------------------------------------------------------------------
			# ------ AGB death rates  --------------------------------------------------------------------------------------------------
			# --------------------------------------------------------------------------------------------------------------------------
			# --- Pruning --------------------------------------------------------------------------------------------------------------
			self.PrunedLeafMass[LC] = ifthenelse(self.veg_per[LC],
			ifthenelse(pcror(self.JulianDay == self.PruneDay1[LC], self.JulianDay == self.PruneDay2[LC]), self.PruningRateLeaf[LC] * self.w_lv[LC], 0), 0)
			self.PrunedStemMass[LC] = ifthenelse(self.veg_per[LC],
			ifthenelse(pcror(self.JulianDay == self.PruneDay1[LC], self.JulianDay == self.PruneDay2[LC]), self.PruningRateBranches[LC] * self.w_st[LC], 0), 0)
			# Revision 115: Missing Pruned Storage effect 
			self.PrunedStorageMass[LC] = ifthenelse(self.veg_per[LC],
			ifthenelse(pcror(self.JulianDay == self.PruneDay1[LC], self.JulianDay == self.PruneDay2[LC]), self.PruningRateBranches[LC] * self.w_so[LC], 0), 0)
			
			self.PrunedLeavesMulched[LC] = self.PruningRateMulchLeaf[LC] * self.PrunedLeafMass[LC]
			# Revision 115: Missing PrunedStorage effect 
			self.PrunedStemsMulched[LC] = self.PruningRateMulchStem[LC] * self.PrunedStemMass[LC]
			self.PrunedStorageMulched[LC] = self.PruningRateMulchStem[LC] * self.PrunedStorageMass[LC]
			self.PrunedLeavesExported[LC] = (1 - self.PruningRateMulchLeaf[LC]) * self.PrunedLeafMass[LC]
			self.PrunedStemsExported[LC] = (1 - self.PruningRateMulchStem[LC]) * self.PrunedStemMass[LC]
			self.PrunedStorageExported[LC] = (1 - self.PruningRateMulchStem[LC]) * self.PrunedStorageMass[LC]
			# self.report(self.PrunedLeavesMulched[LC], "plvmu" + lc_string(LC))
			# self.report(self.PrunedStemsMulched[LC], "pstmu" + lc_string(LC))
			
			# ------ Stem death due to age	(for trees only branches, not trunks) ------------------------------------------------------
			self.Lifetime[LC] = 10000	# [d]
			self.Wbr[LC] = self.WbrPlant[LC] * self.plant_dens[LC] # [Mg/ha]
			
			# Revision 115: Missing PrunedLeaves/StemsMulched effect 
			#self.dWDst[LC] = ifthenelse(pcror(self.JulianDay == self.PruneDay1[LC], self.JulianDay == self.PruneDay2[LC]), self.PrunedStemsMulched[LC],\
			self.dWDst[LC] = ifthenelse(pcrand(self.annual[LC], self.D[LC] > 1.5), 0.001,\
			ifthenelse(self.PlantAge[LC] > self.BranchTurnoverTime[LC],\
			ifthenelse(self.IsTree[LC], self.Wbr[LC] / self.BranchTurnoverTime[LC],\
			self.w_st[LC] / self.BranchTurnoverTime[LC]), 0))
			
			# ------ Leaf death due to age, water stress and shading  ------------------------------------------------------------------
			# Leaf ageing only from D > 1.2 on; requires jump back in D after grazing / pruning
			self.dWDAgelv[LC] = ifthenelse(pcror(self.D[LC] > 1.2, self.IsTree[LC]),
			ifthenelse(pcror(self.PresVeg[LC], self.PlantAge[LC] > self.LeafTurnoverTime[LC]),
			self.w_lv[LC] / self.LeafTurnoverTime[LC], 0), 0)
			# self.report(self.dWDAgelv[LC], "dwalv" + lc_string(LC))
			
			self.dWDlv[LC] = min(self.w_lv[LC],
			+ ifthenelse(self.annual[LC],
			self.dWDAgelv[LC] + 0.01 * self.w_lv[LC] * (1 - self.constr_wat[LC])
			+ ifthenelse(self.lai_plant[LC] >= self.LAIcrit[LC], self.w_lv[LC] * 0.03 * (self.lai_plant[LC] - self.LAIcrit[LC]) / self.LAIcrit[LC], 0),	# annuals
			max(self.dWDAgelv[LC], 0.02 * self.w_lv[LC] * (1 - self.constr_wat[LC]) * (1 / self.crop_drought_fac[LC]),
			+ 0.03 * self.w_lv[LC] * self.DormancyFactor[LC] * self.evergreen[LC])
			+ ifthenelse(self.lai_plant[LC] >= self.LAIcrit[LC], self.w_lv[LC] * 0.02 * (self.lai_plant[LC] - self.LAIcrit[LC]) / self.LAIcrit[LC], 0)))	# [MgDM/d/ha] perennials
			# self.report(self.dWDlv[LC], "dwdlv" + lc_string(LC))

		for module in self.modules:
			if callable(getattr(module, 'Grazing', None)):
				module.Grazing(self, LC)

		for LC in range(self.IC_rounds):
			# ------ Net growth in MgDM/d/ha  ------------------------------------------------------------------------------------------
			# Reduced net effect in case of pruning 
			self.dWnlv[LC] = self.dWlv[LC] - self.dWDlv[LC]	# [MgDM/d/ha]
			self.dWnlv[LC] = ifthenelse(pcror(self.JulianDay == self.PruneDay1[LC], self.JulianDay == self.PruneDay2[LC]), self.dWnlv[LC] * (1 - self.PruningRateLeaf[LC]), self.dWnlv[LC])	# [MgDM/d/ha]
			# self.report(self.dWnlv[LC], "dwnlv" + lc_string(LC))
			self.dWnst[LC] = self.dWst[LC] - self.dWDst[LC]	# [MgDM/d/ha]
			self.dWnst[LC] = ifthenelse(pcror(self.JulianDay == self.PruneDay1[LC], self.JulianDay == self.PruneDay2[LC]), self.dWnst[LC] * (1 - self.PruningRateBranches[LC]), self.dWnst[LC]) # [MgDM/d/ha]
			# self.report(self.dWnst[LC], "dwnst" + lc_string(LC))
			self.dWnso[LC] = self.dWso[LC] - self.dWDso[LC]	# [MgDM/d/ha]
			self.dWnso[LC] = ifthenelse(pcror(self.JulianDay == self.PruneDay1[LC], self.JulianDay == self.PruneDay2[LC]), self.dWnso[LC] * (1 - self.PruningRateBranches[LC]), self.dWnso[LC]) # [MgDM/d/ha]
			
			# ------ Cumulative biomass in Mg/ha  --------------------------------------------------------------------------------------
			# PrunedLeaves/Stems/Storage effect 
			self.w_lv[LC] = ifthenelse(self.veg_per[LC], max(0, self.w_lv[LC] + self.dWnlv[LC]) - self.PrunedLeafMass[LC] - self.grazed_lv_mass[LC], 0)	# [Mg/ha]
			# self.report(self.w_lv[LC], "wlv" + lc_string(LC))
			self.wlvSCtss.sample(self.w_lv[SC])
			self.w_st[LC] = ifthenelse(self.veg_per[LC],	max(0, self.w_st[LC] + self.dWnst[LC] - self.PrunedStemMass[LC] - self.grazed_st_mass[LC]), 0)	 # [Mg/ha]
			# self.report(self.w_st[LC], "wst" + lc_string(LC))
			self.wstSCtss.sample(self.w_st[SC])
			self.w_so[LC] = ifthenelse(pcror(self.veg_per[LC] == boolean(0), self.setback_devstage[LC]), 0,
			max(0, self.w_so[LC] + self.dWnso[LC] - self.PrunedStorageMass[LC] - self.grazed_so_mass[LC]))
			# self.report(self.w_so[LC], "wso" + lc_string(LC))
			self.wsoSCtss.sample(self.w_so[SC])
			self.agb[LC] = self.w_lv[LC] + self.w_st[LC] + self.w_so[LC]
			# self.report(self.agb[LC], "agb" + lc_string(LC))
			self.wagbSCtss.sample(self.agb[SC])
			self.AGB_herbaceous[LC] = ifthenelse(pcror(self.IsTree[LC], self.annual[LC]), 0, self.agb[LC])
			
			# Total biomass: Herbaceous plants are harvested completely, while from trees only storage organs are picked ---------------
			self.W[LC] = ifthenelse(self.Herbaceous[LC], ifthenelse(self.D[LC] <= 2, self.w_rt_pl[LC] + self.w_lv[LC] + self.w_st[LC] + self.w_so[LC], 0),
			ifthenelse(self.D[LC] < 2, self.w_rt_pl[LC] + self.w_lv[LC] + self.w_st[LC] + self.w_so[LC], self.w_rt_pl[LC] + self.w_lv[LC] + self.w_st[LC]))	# [Mg/ha]
				
			# Woody parts (trunks and branches) with trunks estimated from canopy shape
			self.WstPlant[LC] = self.w_st[LC] / self.plant_dens[LC]	 # [Mg/plant]
			self.WbrPlant[LC] = self.WstPlant[LC] * 0.3 * self.CrownShape[LC]  # [Mg/plant]
			self.WtrPlant[LC] = self.WstPlant[LC] - self.WbrPlant[LC]  # [Mg/plant]
			# self.report(self.WstPlant[LC], "Wstpl" + lc_string(LC))
			# self.report(self.WbrPlant[LC], "Wbrpl" + lc_string(LC))

			# --------------------------------------------------------------------------------------------------------------------------
			# Rev. 95: approox Nutrient content of biomass (note NTar is  varying with D) -----------------------------------------------------------------------------------------
			# --------------------------------------------------------------------------------------------------------------------------
			self.n_lv[LC] = self.w_lv[LC] * (self.NTar_lv[LC] + self.NTar_lvP1[LC]) / 2 # [Mg/ha]
			self.p_lv[LC] = self.w_lv[LC] * (self.PTar_lv[LC] + self.PTar_lvP1[LC]) / 2  # [Mg/ha]
			self.k_lv[LC] = self.w_lv[LC] * (self.KTar_lv[LC] + self.KTar_lvP1[LC]) / 2  # [Mg/ha]
			self.n_st[LC] = self.w_st[LC] * (self.NTar_st[LC] + self.NTar_stP1[LC]) / 2  # [Mg/ha]
			self.p_st[LC] = self.w_st[LC] * (self.PTar_st[LC] + self.PTar_stP1[LC]) / 2 # [Mg/ha]
			self.k_st[LC] = self.w_st[LC] * (self.KTar_st[LC] + self.KTar_stP1[LC]) / 2  # [Mg/ha]
			self.n_so[LC] = self.w_so[LC] * (self.NTar_so[LC] + self.NTar_soP1[LC]) / 2  # [Mg/ha]
			self.p_so[LC] = self.w_so[LC] * (self.PTar_so[LC] + self.PTar_soP1[LC]) / 2  # [Mg/ha]
			self.k_so[LC] = self.w_so[LC] * (self.KTar_so[LC] + self.KTar_soP1[LC]) / 2  # [Mg/ha]
			self.n_rtf[LC] = self.w_rtf_pl[LC] * (self.NTar_lv[LC] + self.NTar_lvP1[LC]) / 2 # [Mg/ha]
			self.n_rtc[LC] = self.w_rtc_pl[LC] * (self.NTar_st[LC] + self.NTar_stP1[LC]) / 2 # [Mg/ha]

			self.n_agb[LC] = self.n_lv[LC] + self.n_st[LC] + self.n_so[LC]
			self.p_agb[LC] = self.p_lv[LC] + self.p_st[LC] + self.p_so[LC]
			self.k_agb[LC] = self.k_lv[LC] + self.k_st[LC] + self.k_so[LC]

			# --------------------------------------------------------------------------------------------------------------------------
			# ------ Leaf area index increase  -----------------------------------------------------------------------------------------
			# --------------------------------------------------------------------------------------------------------------------------
			# Specific leaf area
			self.SLA[LC] = 0.1 * ifthenelse(self.D[LC] <= self.SLA_D1[LC], self.SLA_P1[LC],
			ifthenelse(self.D[LC] >= self.SLA_D2[LC], self.SLA_P2[LC],
			(self.SLA_P2[LC] - self.SLA_P1[LC]) / (self.SLA_D2[LC] - self.SLA_D1[LC]) * self.D[LC]
			+ (self.SLA_P1[LC] - (self.SLA_P2[LC] - self.SLA_P1[LC]) / (self.SLA_D2[LC] - self.SLA_D1[LC]) * self.SLA_D1[LC])))	# [ha/Mg]
			# self.report(self.SLA[LC], "sla" + lc_string(LC))

			#---------------------------------------------------------------------------------------------------------------------------
			# ------ Plantation Canopy Development (G Cadisch) -------------------------------------------------------------------------
			#---------------------------------------------------------------------------------------------------------------------------
			self.lai_plant_prev[LC] = self.lai_plant[LC]	# [] previous lai_plant, needed for crown area development

			# lai_plot = 'average green leaf cover' = total leave area of all plants / ha   # independent the area (e.g. via crown radius) each plant covers
			self.lai_plot[LC] = ifthenelse(self.germination[LC], self.LAIini[LC],\
			ifthenelse(self.veg_per[LC], max(0, self.lai_plot[LC] + self.dWnlv[LC] * ifthenelse(self.dWnlv[LC] > 0, self.SLA[LC], self.SLAaverage[LC])), 0))	# []
			# self.report(self.lai_plot[SC], "lai1o" + lc_string(LC)) 
			# self.report(self.dWnlv[SC], "dWnlv" + lc_string(LC)) 
			# self.report(self.w_lv[SC], "wlv1" + lc_string(LC)) 

			# Update CrownRadius 
			# First iteration keeps lai_plant constant during crown radius expansion 
			self.CrownRadius_previous[LC] = ifthenelse(self.veg_per[LC], max(self.crown_rad_ini[LC], min(self.CrownRadiusMaxEff[LC], self.CrownRadius[LC])), 0)  # [m] 
			#self.report(self.CrownRadius_previous[LC], "crrap" + lc_string(LC)) 

			self.CrownRadius[LC] = ifthenelse(self.veg_per[LC], 
			max(self.crown_rad_ini[LC], min(self.CrownRadiusMaxEff[LC], 
			ifthenelse(pcror(self.lai_plant[LC] < self.LAIcritBranching[LC], self.dWnlv[LC] <= 0), self.CrownRadius[LC], 
			ifthenelse(pcror(self.lai_plant_prev[LC] > 0, self.plant_dens[LC] > 0), 
			sqrt(self.lai_plot[LC] * 10000. / (self.plant_dens[LC] * max(self.LAIcritBranching[LC],  
			self.lai_plant_prev[LC]) * self.PI)), 0)))), 0)	 # [m] 
			#self.report(self.CrownRadius[SC], "crra1" + lc_string(LC)) 
			# self.report(self.CrownRadiusMaxEff[SC], "crrma" + lc_string(LC)) 


			# Second iteration allows a proportional increase in lai_plant constant during crown radius expansion - paramter 0.8 is first estimate based on testing
			self.CrownRadius[LC] = ifthenelse(self.annual[LC], ifthenelse(self.lai_plant[LC] > self.LAIcrit[LC] - 1., self.CrownRadius[LC],
			ifthenelse(self.CrownRadius[LC] > self.CrownRadius_previous[LC], min(self.CrownRadiusMaxEff[LC],
			self.CrownRadius_previous[LC] + (self.CrownRadius[LC] - self.CrownRadius_previous[LC]) * 0.8), self.CrownRadius[LC])), # [m]
			ifthenelse(self.lai_plant[LC] > self.LAIcrit[LC] * 0.9, self.CrownRadius[LC],
			ifthenelse(self.CrownRadius[LC] > self.CrownRadius_previous[LC], min(self.CrownRadiusMaxEff[LC],
			self.CrownRadius_previous[LC] + (self.CrownRadius[LC] - self.CrownRadius_previous[LC]) * 0.8), self.CrownRadius[LC]))) # [m]
			# self.report(self.LAIcrit[LC], "laicri" + lc_string(LC)) 
			#self.report(self.CrownRadius[SC], "crra2" + lc_string(LC)) 

			# Update for pruning cases
			# first recalculate LAIplot based on remaining lv mass after pruning
			self.lai_plot[LC] = ifthenelse(pcror(self.JulianDay == self.PruneDay1[LC], self.JulianDay == self.PruneDay2[LC]),\
			ifthenelse(self.veg_per[LC], max(0, self.w_lv[LC] * self.SLAaverage[LC]), 0), self.lai_plot[LC])	# []
			# self.report(self.lai_plot[SC], "lai2o" + lc_string(LC)) 

			self.SLAaverage[LC] = ifthenelse(pcrand(self.veg_per[LC], self.w_lv[LC] > 0), 
			self.lai_plot[LC] / self.w_lv[LC], self.SLA[LC])	# [ha/Mg] 
			# self.report(self.SLAaverage[SC], "slaav2" + lc_string(LC)) 


			self.CrownRadius[LC] = ifthenelse(pcror(self.JulianDay == self.PruneDay1[LC], self.JulianDay == self.PruneDay2[LC]),
			# keep LAI below crit. max after pruning
			max(self.CrownRadius[LC] * (1 - self.PruningRateBranches[LC]**2), self.DBH[LC] / 100,
			ifthenelse(self.lai_plant_prev[LC] == 0, 0, sqrt(self.lai_plot[LC] * 10000. / (self.plant_dens[LC] * self.lai_plant_prev[LC] * self.PI)))), self.CrownRadius[LC])	 # [m] 

			self.crradSCtss.sample(self.CrownRadius[SC])
			#self.report(self.CrownRadius[LC], "crra3" + lc_string(LC))
			#self.report(self.lai_plant_prev[LC], "laippr" + lc_string(LC))
			#self.report(self.DBH[LC], "dbh1" + lc_string(LC))

			self.CrownCoverAreaFraction[LC] = min(1, (self.plant_dens[LC] * self.CrownRadius[LC] ** 2 * self.PI) / 10000)	 # [] 
			self.ccafSCtss.sample(self.CrownCoverAreaFraction[SC])

			# Update LAI_plant with new CrownRadius
			self.lai_plant[LC] = ifthenelse(pcrand(self.veg_per[LC], self.CrownRadius[LC] > 0),
			self.lai_plot[LC] / self.CrownCoverAreaFraction[LC], 0) 	# []
			self.laiplantSCtss.sample(self.lai_plant[SC])
			self.laiplotSCtss.sample(self.lai_plot[SC])
			# self.report(self.lai_plant[SC], "lai1a" + lc_string(LC)) 
			# self.report(self.CrownCoverAreaFraction[SC], "ccAF" + lc_string(LC)) 

			# ------ Canopy cover  -----------------------------------------------------------------------------------------------------
			# ------ Planting distances and ground cover  ------------------------------------------------------------------------------
			# Overlap between canopies (height of circle segment)
			self.crown_overlap_rows[LC] = max(0, self.CrownRadius[LC] - 0.5 * self.RowDistance[LC])	# [m]
			self.crown_overlap_line[LC] = max(0, self.CrownRadius[LC] - 0.5 * self.RowDistanceWithin[LC])	 # [m]

			# Centre angle to calculate circle segment area
			self.alphaRows[LC] = ifthenelse(self.CrownRadius[LC] == 0, 0, 2 * scalar(acos(1 - self.crown_overlap_rows[LC] / self.CrownRadius[LC])))	# [rad]
			self.alphaLine[LC] = ifthenelse(self.CrownRadius[LC] == 0, 0, 2 * scalar(acos(1 - self.crown_overlap_line[LC] / self.CrownRadius[LC])))	# [rad]
			
			# Segment area of overlaps
			self.crown_overlap_seg_area_rows[LC] = ifthenelse(pcrand(self.CrownRadius[LC] > 0, self.veg_per[LC]),
			ifthenelse(self.alphaRows[LC] - sin(self.alphaRows[LC]) == 0, 0,
			min(self.PI * self.CrownRadius[LC] ** 2, (self.CrownRadius[LC] ** 2) / 2. * (self.alphaRows[LC] - sin(self.alphaRows[LC])))), 0)  # [m^2]
			# self.report(self.crown_overlap_seg_area_rows[LC], "cosar" + lc_string(LC))			
			
			self.crown_overlap_seg_area_line[LC] = ifthenelse(pcrand(self.CrownRadius[LC] > 0, self.veg_per[LC]),
			ifthenelse(self.alphaLine[LC] - sin(self.alphaLine[LC]) == 0, 0,
			min(self.PI * self.CrownRadius[LC] ** 2, (self.CrownRadius[LC] ** 2) / 2. * (self.alphaLine[LC] - sin(self.alphaLine[LC])))), 0)  # [m^2]
			
			# Calculate area covered by canopies of one species (cover underestimated when circle segments are subtracted in both directions)
			self.canopy_cover[LC] = min(1, ifthenelse(self.CrownRadius[LC] == 0, 0,
			ifthenelse(0.5 * sqrt(self.RowDistance[LC] ** 2 + self.RowDistanceWithin[LC] ** 2) > self.CrownRadius[LC],
			(self.PI * self.CrownRadius[LC] ** 2 - 2 * self.crown_overlap_seg_area_rows[LC]\
			- 2 * self.crown_overlap_seg_area_line[LC]) / (self.RowDistance[LC] * self.RowDistanceWithin[LC]), 1)))	 # [sqm/sqm]

			# Canopy cover for intercropped species
			if self.IntercropModuleOn == 1:
				if LC == IC:
					# Width of rectangular block of SpB (dynamic, depends on crown radius) in between two rows of SpA
					self.widthSpBZone = self.RowDistance[SC] - 2 * self.interSpeciesDist + 2 * self.CrownRadius[IC]	 # [m]
		
					#### ??? Cover of SpB in the area not shaded by SpA
					# Canopy Cover of SpB in the intercrop
					self.canopy_cover[LC] = min(1, ifthenelse(self.CrownRadius[LC] == 0, 0,
					ifthenelse(0.5 * sqrt(self.RowDistance[LC] ** 2 + self.RowDistanceWithin[LC] ** 2) > self.CrownRadius[LC],
					(self.PI * self.CrownRadius[LC] ** 2 - 2 * self.crown_overlap_seg_area_rows[LC]\
					- 2 * self.crown_overlap_seg_area_line[LC]) / (self.RowDistance[LC] * self.RowDistance[SC] / self.widthSpBZone * self.RowDistanceWithin[LC]), 1)))	# [sqm/sqm]
					#self.report(self.crown_overlap_seg_area_rows[LC], "crova" + lc_string(LC))			
					#self.report(self.crown_overlap_seg_area_line[LC], "crovl" + lc_string(LC))			
					#self.report(self.widthSpBZone, "wSpBz")			
					#self.report(self.RowDistance[LC], "rodi" + lc_string(LC))			
					#self.report(self.RowDistanceWithin[LC], "rodiwi" + lc_string(LC))			
			
			self.cancovSCtss.sample(self.canopy_cover[SC])
			# self.report(self.canopy_cover[LC], "canco" + lc_string(LC))			
			#self.report(self.crown_overlap_seg_area_rows[LC], "crova" + lc_string(LC))			
			#self.report(self.crown_overlap_seg_area_line[LC], "crovl" + lc_string(LC))			
			#self.report(self.widthSpBZone, "wSpBz")			
			#self.report(self.RowDistance[LC], "rodi" + lc_string(LC))			
			#self.report(self.RowDistanceWithin[LC], "rodiwi" + lc_string(LC))			

			# ------ Plant height ------------------------------------------------------------------------------------------------------
			# Canopy height can decrease, but trunk height cannot (because DBH cannot)
			self.h_crown[LC] = ifthenelse(pcrand(self.CrownShape[LC] > 0, self.veg_per[LC]),
			# avoid dipp of h_crown at fruit maturation in perenials
			ifthenelse(pcrand(self.D[LC] > 0, self.D[LC] < 2), self.CrownRadius[LC] / self.CrownShape[LC], ifthenelse(self.annual[LC], 0.000001, self.CrownRadius[LC] / self.CrownShape[LC])), 0)  # [m]
			self.hcroSCtss.sample(self.h_crown[SC])
			# self.report(self.CrownShape[LC], "crshap" + lc_string(LC))

			self.HeightTrunk[LC] = ifthenelse(self.DBH[LC] == 0, 0, 
			min(self.WtrPlant[LC] * 10000 / (((self.DBH[LC] / 2.) ** 2 * self.PI
			+ (self.DBH[LC] / 2. * self.TrunkShape[LC]) ** 2 * self.PI) / 2. * self.WoodDensity[LC]), self.CanopyHeightMax[LC]))	 # [m]
			self.htruSCtss.sample(self.HeightTrunk[SC])
			
			self.HeightPlant[LC] = ifthenelse(self.veg_per[LC], min(self.h_crown[LC] + self.HeightTrunk[LC], self.CanopyHeightMax[LC]), 0)	 # [m]
			self.hplaSCtss.sample(self.HeightPlant[SC])
						
			# --------------------------------------------------------------------------------------------------------------------------
			# ------ Plant available nutrient stocks  ----------------------------------------------------------------------------------
			# --------------------------------------------------------------------------------------------------------------------------
			# Biological N fixation
			self.NFix[LC] = self.NFixRatio[LC] * self.n_demand[LC]	# [Mg/ha/d]
			self.NFix_Cum[LC] = self.NFix_Cum[LC] + self.NFix[LC] # [Mg/ha]
			self.bnfcSCtss.sample(self.NFix_Cum[SC])

			# Totals over all horizons need to be initialised for every time step 
			self.n_plant_av_pr[LC] = 0
			self.p_plant_av_pr[LC] = 0
			self.k_plant_av_pr[LC] = 0
			self.n_plant_up_prel_pr[LC] = 0
			self.p_plant_up_prel_pr[LC] = 0
			self.k_plant_up_prel_pr[LC] = 0
			self.n_plant_up_post_pr[LC] = 0
			self.p_plant_up_post_pr[LC] = 0
			self.k_plant_up_post_pr[LC] = 0
				
		self.n_plant_up_prel = {}
		self.p_plant_up_prel = {}
		self.k_plant_up_prel = {}
		for h in range(self.n_hor):
			self.n_plant_up_prel[h] = {}
			self.p_plant_up_prel[h] = {}
			self.k_plant_up_prel[h] = {}
			for LC in range(self.IC_rounds):
				# ------ NPK that can be reached by the plant roots accounting for root competition ---------------------------------------
				# self.report(self.rhizo_share_overlap[h][LC], "rhsho{}".format(h+1) + lc_string(LC))
				self.n_plant_av[h][LC] = max(0, ifthenelse(pcrand(self.thickness[h] > 0, self.veg_per[LC]),
				ifthenelse(self.top_soil[h], self.NFix[LC], 0) + (self.n_soil_av[h] + self.nutrient_sorbed_access[LC] * self.n_soil_solute_sorb[h])
				* min(1, (self.rhizo_vol[h][LC] * self.plant_dens[LC]
				- (1 - self.rhizo_share_overlap[h][LC]) * self.rt_overlap_vol[h]) / (self.thickness[h] * 100)), 0))	# [Mg/ha]

				self.n_plant_av_pr[LC] = self.n_plant_av_pr[LC] + self.n_plant_av[h][LC]	 # [Mg/ha]
				
				self.p_plant_av[h][LC] = max(0, ifthenelse(pcrand(self.thickness[h] > 0, self.veg_per[LC]),
				self.p_soil_av[h] * min(1, (self.rhizo_vol[h][LC] * self.plant_dens[LC]
				 - (1 - self.rhizo_share_overlap[h][LC]) * self.rt_overlap_vol[h]) / (self.thickness[h] * 100)), 0))
				
				self.p_plant_av_pr[LC] =  self.p_plant_av_pr[LC] + self.p_plant_av[h][LC]	 # [Mg/ha]
				
				self.k_plant_av[h][LC] = max(0, ifthenelse(pcrand(self.thickness[h] > 0, self.veg_per[LC]),
				self.k_soil_av[h] * min(1, (self.rhizo_vol[h][LC] * self.plant_dens[LC]
				- (1 - self.rhizo_share_overlap[h][LC]) * self.rt_overlap_vol[h]) / (self.thickness[h] * 100)), 0))

				self.k_plant_av_pr[LC] =  self.k_plant_av_pr[LC] + self.k_plant_av[h][LC]

				# ------ NPK uptake into plants (in analogy to water uptake) ----------------------------------------------------------
				# If demand > supply, take up all available N. Else, for topsoil, acc. to weighted uptake between horizons;
				# for subsoils acc. to demand remaining after uptake from upper horizon(s)
				# X_plant_up_prel[h][LC] refers to this hor, ..._prel_p[LC] to all upper horizons up to this
				self.n_plant_up_prel[h][LC] = ifthenelse(self.n_demand[LC] >= self.n_plant_av_pr[LC], self.n_plant_av[h][LC],
				ifthenelse(self.top_soil[h],\
				min(self.n_demand[LC], self.n_plant_av[h][LC], self.n_plant_av_pr[LC] / self.n_hor * self.wrt_wt_n[h][LC]),
				min(self.n_demand[LC] - self.n_plant_up_prel_pr[LC], self.n_plant_av[h][LC],
				self.n_plant_av_pr[LC] / self.n_hor * self.wrt_wt_n[h][LC],
				max(0, self.n_demand[LC] - self.n_plant_av_pr[LC] / self.n_hor * self.wrt_wt_n[h][LC]))))
				
				self.n_plant_up_prel_pr[LC] = self.n_plant_up_prel_pr[LC] + self.n_plant_up_prel[h][LC]
				
				self.p_plant_up_prel[h][LC] = ifthenelse(self.p_demand[LC] >= self.p_plant_av_pr[LC], self.p_plant_av[h][LC],
				ifthenelse(self.top_soil[h],\
				min(self.p_demand[LC], self.p_plant_av[h][LC], self.p_plant_av_pr[LC] / self.n_hor * self.wrt_wt_p[h][LC]),
				min(self.p_demand[LC] - self.p_plant_up_prel_pr[LC], self.p_plant_av[h][LC],\
				self.p_plant_av_pr[LC] / self.n_hor * self.wrt_wt_p[h][LC],\
				max(0, self.p_demand[LC] - self.p_plant_av_pr[LC] / self.n_hor * self.wrt_wt_p[h][LC]))))
				
				self.p_plant_up_prel_pr[LC] = self.p_plant_up_prel_pr[LC] + self.p_plant_up_prel[h][LC]
				
				self.k_plant_up_prel[h][LC] = ifthenelse(self.k_demand[LC] >= self.k_plant_av_pr[LC], self.k_plant_av[h][LC],
				ifthenelse(self.top_soil[h],\
				min(self.k_demand[LC], self.k_plant_av[h][LC], self.k_plant_av_pr[LC] / self.n_hor * self.wrt_wt_k[h][LC]),
				
				min(self.k_demand[LC] - self.k_plant_up_prel_pr[LC], self.k_plant_av[h][LC],
				self.k_plant_av_pr[LC] / self.n_hor * self.wrt_wt_k[h][LC],
				max(0, self.k_demand[LC] - self.k_plant_av_pr[LC] / self.n_hor * self.wrt_wt_k[h][LC]))))

				self.k_plant_up_prel_pr[LC] = self.k_plant_up_prel_pr[LC] + self.k_plant_up_prel[h][LC]
				# We need to close this loop so that X_plant_up_prel_p is summed up over all hor before proceeding with 2np uptake round 

		self.n_plant_up_post = {}
		self.p_plant_up_post = {}
		self.k_plant_up_post = {}
		for h in range(self.n_hor):
			self.n_plant_up_post[h] = {}
			self.p_plant_up_post[h] = {}
			self.k_plant_up_post[h] = {}
			self.n_plant_up_pr[LC] = {}
			self.p_plant_up_pr[LC] = {}
			self.k_plant_up_pr[LC] = {}

			for LC in range(self.IC_rounds):
				# Second round of NPK uptake necessary if demand has not been covered in first iteration due to weighting between hor
				self.n_plant_up_post[h][LC] = ifthenelse(self.n_plant_up_prel_pr[LC] >= self.n_demand[LC], 0,\
				ifthenelse(self.top_soil[h],\
				min(self.n_plant_av[h][LC] - self.n_plant_up_prel[h][LC], self.n_demand[LC] - self.n_plant_up_prel_pr[LC]),
				min(self.n_demand[LC] - self.n_plant_up_prel_pr[LC] - self.n_plant_up_post_pr[LC],
				self.n_plant_av[h][LC] - self.n_plant_up_prel[h][LC])))

				self.n_plant_up_post_pr[LC] = self.n_plant_up_post_pr[LC] + self.n_plant_up_post[h][LC]
				#self.n_plant_up_post_pr_cm[LC] = self.n_plant_up_post_pr_cm[LC] + self.n_plant_up_post_pr[LC]
				self.n_plant_up[h][LC] = max(0, self.n_plant_up_prel[h][LC] + self.n_plant_up_post[h][LC]) * (1 - self.NFixRatio[LC])
				self.n_plant_up_pr[LC] = self.n_plant_up_prel_pr[LC] + self.n_plant_up_post_pr[LC] 

				self.p_plant_up_post[h][LC] = ifthenelse(self.p_plant_up_prel_pr[LC] >= self.p_demand[LC], 0,\
				ifthenelse(self.top_soil[h],\
				min(self.p_plant_av[h][LC] - self.p_plant_up_prel[h][LC], self.p_demand[LC] - self.p_plant_up_prel_pr[LC]),
				min(self.p_demand[LC] - self.p_plant_up_prel_pr[LC] - self.p_plant_up_post_pr[LC],\
				self.p_plant_av[h][LC] - self.p_plant_up_prel[h][LC])))

				self.p_plant_up_post_pr[LC] = self.p_plant_up_post_pr[LC] + self.p_plant_up_post[h][LC]
				#self.p_plant_up_post_pr_cm[LC] = self.p_plant_up_post_pr_cm[LC] + self.p_plant_up_post_pr[LC]
				self.p_plant_up[h][LC] = self.p_plant_up_prel[h][LC] + self.p_plant_up_post[h][LC]
				self.p_plant_up_pr[LC] = self.p_plant_up_prel_pr[LC] + self.p_plant_up_post_pr[LC] 

				self.k_plant_up_post[h][LC] = ifthenelse(self.k_plant_up_prel_pr[LC] >= self.k_demand[LC], 0,\
				ifthenelse(self.top_soil[h],\
				min(self.k_plant_av[h][LC] - self.k_plant_up_prel[h][LC], self.k_demand[LC] - self.k_plant_up_prel_pr[LC] ),
				min(self.k_demand[LC] - self.k_plant_up_prel_pr[LC] - self.k_plant_up_post_pr[LC],
				self.k_plant_av[h][LC] - self.k_plant_up_prel[h][LC])))

				self.k_plant_up_post_pr[LC] = self.k_plant_up_post_pr[LC] + self.k_plant_up_post[h][LC]
				#self.k_plant_up_post_pr_cm[LC] = self.k_plant_up_post_pr_cm[LC] + self.k_plant_up_post_pr[LC]
				self.k_plant_up[h][LC] = self.k_plant_up_prel[h][LC] + self.k_plant_up_post[h][LC]
				self.k_plant_up_pr[LC] = self.k_plant_up_prel_pr[LC] + self.k_plant_up_post_pr[LC] 

		for LC in range(self.IC_rounds):
			self.n_plant_up_pr_cm[LC] = self.n_plant_up_pr_cm[LC] + self.n_plant_up_pr[LC]
			self.p_plant_up_pr_cm[LC] = self.p_plant_up_pr_cm[LC] + self.p_plant_up_pr[LC]
			self.k_plant_up_pr_cm[LC] = self.k_plant_up_pr_cm[LC] + self.k_plant_up_pr[LC]

		# §§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§
		# §§§§§§ EXPORTS and BURNING (in loop, otherwise weighting would be needed for CNPK) §§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§
		# §§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§
		# ------ Exported prunings -------------------------------------------------------------------------------------------------
			self.prunings_exported[LC] = self.PrunedLeavesExported[LC] + self.PrunedStemsExported[LC] + self.PrunedStorageExported[LC]	 # [Mg/ha]
			self.N_prunings_exported[LC] = self.PrunedStemsExported[LC] * self.NTar_st[LC] + self.PrunedLeavesExported[LC] * self.NTar_lv[LC] + self.PrunedStorageExported[LC] * self.NTar_so[LC]
			self.P_prunings_exported[LC] = self.PrunedStemsExported[LC] * self.PTar_st[LC] + self.PrunedLeavesExported[LC] * self.PTar_lv[LC] + self.PrunedStorageExported[LC] * self.PTar_so[LC]
			self.K_prunings_exported[LC] = self.PrunedStemsExported[LC] * self.KTar_st[LC] + self.PrunedLeavesExported[LC] * self.KTar_lv[LC] + self.PrunedStorageExported[LC] * self.KTar_so[LC]
		
			# ------ NPK in crop yields ------------------------------------------------------------------------------------------------
			self.N_in_Harvest[LC] = self.Yield[LC] * self.NTar_so[LC]	 # [Mg/ha]
			self.P_in_Harvest[LC] = self.Yield[LC] * self.PTar_so[LC]
			self.K_in_Harvest[LC] = self.Yield[LC] * self.KTar_so[LC]

			# ------ Forage ------------------------------------------------------------------------------------------------------------
			self.Forage[LC] = ifthenelse(pcrand(self.annual[LC], self.D[LC] < 2), 0,
			self.w_st[LC] * self.FodderIndex_st[LC] + self.w_lv[LC] * self.FodderIndex_lv[LC])	 # [Mg/ha]
			
			self.N_in_Forage[LC] = self.w_st[LC] * self.FodderIndex_st[LC] * self.NTar_st[LC]
			+ self.w_lv[LC] * self.FodderIndex_lv[LC] * self.NTar_lv[LC]	 # [Mg/ha]
			self.P_in_Forage[LC] = self.w_st[LC] * self.FodderIndex_st[LC] * self.PTar_st[LC]
			+ self.w_lv[LC] * self.FodderIndex_lv[LC] * self.PTar_lv[LC]	 # [Mg/ha]
			self.K_in_Forage[LC] = self.w_st[LC] * self.FodderIndex_st[LC] * self.KTar_st[LC]
			+ self.w_lv[LC] * self.FodderIndex_lv[LC] * self.KTar_lv[LC]	 # [Mg/ha]

			# ------ C recollected + burned ----------------------------------------------------------------------------------------------------------
			self.recol_surf_met_c[LC] = ifthenelse(self.veg_per[LC], 0,\
			ifthenelse(pcrand(self.Collect[LC], self.JulianDay == self.CollectDay[LC]), self.surf_lit_met_c[LC] * self.RatioCollected[LC], 0))
			self.recol_surf_met_prot_c[LC] = ifthenelse(self.veg_per[LC], 0,\
			ifthenelse(pcrand(self.Collect[LC], self.JulianDay == self.CollectDay[LC]), self.surf_lit_met_prot_c[LC] * self.RatioCollected[LC], 0))
			self.recol_surf_struc_c[LC] = ifthenelse(self.veg_per[LC], 0,\
			ifthenelse(pcrand(self.Collect[LC], self.JulianDay == self.CollectDay[LC]), self.surf_lit_struc_c[LC] * self.RatioCollected[LC], 0))
			
			self.burn_surf_met_c[LC] = ifthenelse(self.veg_per[LC], 0, ifthenelse(self.JulianDay == self.BurnDay[LC],\
			max(0, self.surf_lit_met_c[LC] * self.BurnEfficacy[LC]), 0))
			self.burn_surf_met_prot_c[LC] = ifthenelse(self.veg_per[LC], 0, ifthenelse(self.JulianDay == self.BurnDay[LC],\
			max(0, self.surf_lit_met_prot_c[LC] * self.BurnEfficacy[LC]), 0))
			self.burn_surf_struc_c[LC] = ifthenelse(self.veg_per[LC], 0, ifthenelse(self.JulianDay == self.BurnDay[LC],\
			max(0, self.surf_lit_struc_c[LC] * self.BurnEfficacy[LC]), 0))
			
			# ------ N recollected + burned ----------------------------------------------------------------------------------------------------------
			# self.recol_surf_met_n[LC] = self.recol_surf_met_c[LC] / self.surf_lit_met_cn[LC]
			self.recol_surf_met_n[LC] = ifthenelse(self.surf_lit_met_cn[LC] == 0, 0, self.recol_surf_met_c[LC] / self.surf_lit_met_cn[LC])
			self.recol_surf_met_prot_n[LC] = ifthenelse(self.surf_lit_met_prot_cn[LC] == 0, 0, self.recol_surf_met_prot_c[LC] / self.surf_lit_met_prot_cn[LC])
			# self.recol_surf_struc_n[LC] = self.recol_surf_struc_c[LC] / self.lit_struc_cn
			self.recol_surf_struc_n[LC] = ifthenelse(self.lit_struc_cn == 0, 0, self.recol_surf_struc_c[LC] / self.lit_struc_cn)
			# self.burn_surf_met_n[LC] = self.burn_surf_met_c[LC] / self.surf_lit_met_cn[LC]
			self.burn_surf_met_n[LC] = ifthenelse(self.surf_lit_met_cn[LC] == 0, 0, self.burn_surf_met_c[LC] / self.surf_lit_met_cn[LC])
			self.burn_surf_met_prot_n[LC] = ifthenelse(self.surf_lit_met_prot_cn[LC] == 0, 0, self.burn_surf_met_prot_c[LC] / self.surf_lit_met_prot_cn[LC])
			# self.burn_surf_struc_n[LC] = self.burn_surf_struc_c[LC] / self.lit_struc_cn
			self.burn_surf_struc_n[LC] = ifthenelse(self.lit_struc_cn == 0, 0, self.burn_surf_struc_c[LC] / self.lit_struc_cn)
			
			# ------ P burned ----------------------------------------------------------------------------------------------------------
			# self.recol_surf_met_p[LC] = self.recol_surf_met_c[LC] / self.surf_lit_met_cp[LC]
			self.recol_surf_met_p[LC] = ifthenelse(self.surf_lit_met_cp[LC] == 0, 0, self.recol_surf_met_c[LC] / self.surf_lit_met_cp[LC])
			# self.recol_surf_struc_p[LC] = self.recol_surf_struc_c[LC] / self.lit_struc_cp
			self.recol_surf_struc_p[LC] = ifthenelse(self.lit_struc_cp == 0, 0, self.recol_surf_struc_c[LC] / self.lit_struc_cp)
			# self.burn_surf_met_p[LC] = self.burn_surf_met_c[LC] / self.surf_lit_met_cp[LC]
			self.burn_surf_met_p[LC] = ifthenelse(self.surf_lit_met_cp[LC] == 0, 0, self.burn_surf_met_c[LC] / self.surf_lit_met_cp[LC])
			# self.burn_surf_struc_p[LC] = self.burn_surf_struc_c[LC] / self.lit_struc_cp
			self.burn_surf_struc_p[LC] = ifthenelse(self.lit_struc_cp == 0, 0, self.burn_surf_struc_c[LC] / self.lit_struc_cp)
			
			# ------ K burned ----------------------------------------------------------------------------------------------------------
			# self.recol_surf_k[LC] = (self.recol_surf_met_c[LC] + self.recol_surf_struc_c[LC]) / 0.42 * self.KTar_st[LC]
			# self.burn_surf_k[LC] = (self.burn_surf_met_c[LC] + self.burn_surf_struc_c[LC]) / 0.42 * self.KTar_st[LC]
			self.recol_surf_k[LC] = (self.recol_surf_met_c[LC] + self.recol_surf_met_prot_c[LC] + self.recol_surf_struc_c[LC]) / 0.42 * self.KTar_st[LC]
			self.burn_surf_k[LC] = (self.burn_surf_met_c[LC] + self.burn_surf_met_prot_c[LC] + self.burn_surf_struc_c[LC]) / 0.42 * self.KTar_st[LC]

		# ------ Add up looped values of some parameters that need to be merged here----------------------------------------------------
		if self.IntercropModuleOn == 1:
			self.agb_t = self.agb[SC] + ifthenelse(self.intercropped_plot, self.agb[IC], 0)
			self.AGB_herbaceous_t = self.AGB_herbaceous[SC] + ifthenelse(self.intercropped_plot, self.AGB_herbaceous[IC], 0)

			# Width of rectangular block of SpB (dynamic, depends on crown radius) in between two rows of SpA
			self.widthSpBZone = self.RowDistance[SC] - 2 * self.interSpeciesDist + 2 * self.CrownRadius[IC]	 # [m]
			
			# Area in block B that is not under canopies of SpA:
			# Area block B - canopy segment SpA covering block B * number of SpA per row * number of SpA rows per ha
			self.unshadedAreaBySpA = max(0, (self.widthSpBZone * 100.\
			- 2. * self.crown_overlap_seg_area_rows[SC] * (100. / self.RowDistanceWithin[SC])) * (100. / self.RowDistance[SC]) / 10000.)	# []
			
			# Cover of SpB in the area not shaded by SpA
			self.canopyCover_SpB_unshaded = min(1, self.canopy_cover[IC] * self.unshadedAreaBySpA)	 # []
			
			# Add up cover of SpA and - in the block not shaded by SpA - of SpB
			self.canopy_cover_t = min(1, ifthenelse(self.intercropped_plot, self.canopy_cover[SC] + self.canopyCover_SpB_unshaded, self.canopy_cover[SC]))	 # []
			
			self.recol_surf_met_c_t = self.recol_surf_met_c[SC] + ifthenelse(self.intercropped_plot, self.recol_surf_met_c[IC], 0)
			self.recol_surf_met_prot_c_t = self.recol_surf_met_prot_c[SC] + ifthenelse(self.intercropped_plot, self.recol_surf_met_prot_c[IC], 0)
			self.recol_surf_struc_c_t = self.recol_surf_struc_c[SC] + ifthenelse(self.intercropped_plot, self.recol_surf_struc_c[IC], 0)
			self.recol_surf_met_n_t = self.recol_surf_met_n[SC] + ifthenelse(self.intercropped_plot, self.recol_surf_met_n[IC], 0)	 # [Mg/ha]
			self.recol_surf_met_prot_n_t = self.recol_surf_met_prot_n[SC] + ifthenelse(self.intercropped_plot, self.recol_surf_met_prot_n[IC], 0)	 # [Mg/ha]
			self.recol_surf_struc_n_t = self.recol_surf_struc_n[SC] + ifthenelse(self.intercropped_plot, self.recol_surf_struc_n[IC], 0)	 # [Mg/ha]
			self.recol_surf_met_p_t = self.recol_surf_met_p[SC] + ifthenelse(self.intercropped_plot, self.recol_surf_met_p[IC], 0)	 # [Mg/ha]
			self.recol_surf_struc_p_t = self.recol_surf_struc_p[SC] + ifthenelse(self.intercropped_plot, self.recol_surf_struc_p[IC], 0)	 # [Mg/ha]
			self.recol_surf_k_t = self.recol_surf_k[SC] + ifthenelse(self.intercropped_plot, self.recol_surf_k[IC], 0)	 # [Mg/ha]

			self.burn_surf_met_c_t = self.burn_surf_met_c[SC] + ifthenelse(self.intercropped_plot, self.burn_surf_met_c[IC], 0)
			self.burn_surf_met_prot_c_t = self.burn_surf_met_prot_c[SC] + ifthenelse(self.intercropped_plot, self.burn_surf_met_prot_c[IC], 0)
			self.burn_surf_struc_c_t = self.burn_surf_struc_c[SC] + ifthenelse(self.intercropped_plot, self.burn_surf_struc_c[IC], 0)
			self.burn_surf_met_n_t = self.burn_surf_met_n[SC] + ifthenelse(self.intercropped_plot, self.burn_surf_met_n[IC], 0)
			self.burn_surf_met_prot_n_t = self.burn_surf_met_prot_n[SC] + ifthenelse(self.intercropped_plot, self.burn_surf_met_prot_n[IC], 0)
			self.burn_surf_struc_n_t = self.burn_surf_struc_n[SC] + ifthenelse(self.intercropped_plot, self.burn_surf_struc_n[IC], 0)
			self.burn_surf_met_p_t = self.burn_surf_met_p[SC] + ifthenelse(self.intercropped_plot, self.burn_surf_met_p[IC], 0)
			self.burn_surf_struc_p_t = self.burn_surf_struc_p[SC] + ifthenelse(self.intercropped_plot, self.burn_surf_struc_p[IC], 0)
			self.burn_surf_k_t = self.burn_surf_k[SC] + ifthenelse(self.intercropped_plot, self.burn_surf_k[IC], 0)
			
			# ------ Exports of harvested and fodder biomass C, N, P, K ----------------------------------------------------------------
			self.C_in_Harvest_T = (self.Yield[SC] + ifthenelse(self.intercropped_plot, self.Yield[IC], 0)) * 0.42	 # [Mg/ha]
			self.N_in_Harvest_T = self.N_in_Harvest[SC] + ifthenelse(self.intercropped_plot, self.N_in_Harvest[IC], 0)	# [Mg/ha]
			self.P_in_Harvest_T = self.P_in_Harvest[SC] + ifthenelse(self.intercropped_plot, self.P_in_Harvest[IC], 0)	# [Mg/ha]
			self.K_in_Harvest_T = self.K_in_Harvest[SC] + ifthenelse(self.intercropped_plot, self.K_in_Harvest[IC], 0)	# [Mg/ha]
			
			self.C_in_Forage_T = (self.Forage[SC] + ifthenelse(self.intercropped_plot, self.Forage[IC], 0)) * 0.42	# [Mg/ha]
			self.N_in_Forage_T = self.N_in_Forage[SC] + ifthenelse(self.intercropped_plot, self.N_in_Forage[IC], 0)	 # [Mg/ha]
			self.P_in_Forage_T = self.P_in_Forage[SC] + ifthenelse(self.intercropped_plot, self.P_in_Forage[IC], 0)	 # [Mg/ha]
			self.K_in_Forage_T = self.K_in_Forage[SC] + ifthenelse(self.intercropped_plot, self.K_in_Forage[IC], 0)	 # [Mg/ha]
			
			self.prunings_exported_T = self.prunings_exported[SC] + ifthenelse(self.intercropped_plot, self.prunings_exported[IC], 0)	 # [Mg/ha]
			self.N_prunings_exported_T = self.N_prunings_exported[SC] + ifthenelse(self.intercropped_plot, self.N_prunings_exported[IC], 0)	 # [Mg/ha]
			self.P_prunings_exported_T = self.P_prunings_exported[SC] + ifthenelse(self.intercropped_plot, self.P_prunings_exported[IC], 0)	 # [Mg/ha]
			self.K_prunings_exported_T = self.K_prunings_exported[SC] + ifthenelse(self.intercropped_plot, self.K_prunings_exported[IC], 0)	 # [Mg/ha]
 
		else:
			self.agb_t = self.agb[LC]
			self.AGB_herbaceous_t = self.AGB_herbaceous[LC]
			self.canopy_cover_t = min(1, self.canopy_cover[SC])
			
			self.recol_surf_met_c_t = self.recol_surf_met_c[LC]
			self.recol_surf_met_prot_c_t = self.recol_surf_met_prot_c[LC]
			self.recol_surf_struc_c_t = self.recol_surf_struc_c[LC]
			self.recol_surf_met_n_t = self.recol_surf_met_n[LC]
			self.recol_surf_met_prot_n_t = self.recol_surf_met_prot_n[LC]
			self.recol_surf_struc_n_t = self.recol_surf_struc_n[LC]
			self.recol_surf_met_p_t = self.recol_surf_met_p[LC]
			self.recol_surf_struc_p_t = self.recol_surf_struc_p[LC]
			self.recol_surf_k_t = self.recol_surf_k[LC]

			self.burn_surf_met_c_t = self.burn_surf_met_c[LC]
			self.burn_surf_met_prot_c_t = self.burn_surf_met_prot_c[LC]
			self.burn_surf_struc_c_t = self.burn_surf_struc_c[LC]
			self.burn_surf_met_n_t = self.burn_surf_met_n[LC]
			self.burn_surf_met_prot_n_t = self.burn_surf_met_prot_n[LC]
			self.burn_surf_struc_n_t = self.burn_surf_struc_n[LC]
			self.burn_surf_met_p_t = self.burn_surf_met_p[LC]
			self.burn_surf_struc_p_t = self.burn_surf_struc_p[LC]
			self.burn_surf_k_t = self.burn_surf_k[LC]
			
			self.prunings_exported_T = self.prunings_exported[SC]
			self.N_prunings_exported_T = self.N_prunings_exported[SC]
			self.P_prunings_exported_T = self.P_prunings_exported[SC]
			self.K_prunings_exported_T = self.K_prunings_exported[SC]

			# ------ Exports of harvested and fodder biomass C, N, P, K ----------------------------------------------------------------
			self.C_in_Harvest_T = self.Yield[LC] * 0.42	# [Mg/ha]
			self.N_in_Harvest_T = self.N_in_Harvest[LC]	# [Mg/ha]
			self.P_in_Harvest_T = self.P_in_Harvest[LC]	# [Mg/ha]
			self.K_in_Harvest_T = self.K_in_Harvest[LC]	# [Mg/ha]

			self.C_in_Forage_T = self.Forage[LC] * 0.42	# [Mg/ha]
			self.N_in_Forage_T = self.N_in_Forage[LC]
			self.P_in_Forage_T = self.P_in_Forage[LC]  # [Mg/ha]
			self.K_in_Forage_T = self.K_in_Forage[LC]  # [Mg/ha]
			
		# §§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§
		# §§§§§§ Exports of harvested and fodder biomass C, N, P, K §§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§
		# §§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§
		self.C_Exported = self.C_in_Harvest_T + self.C_in_Forage_T + self.recol_surf_met_c_t + self.recol_surf_met_prot_c_t + self.recol_surf_struc_c_t
		+ self.prunings_exported_T * 0.42	# [Mg/ha]
		
		self.N_Exported = self.N_in_Harvest_T + self.N_in_Forage_T + self.recol_surf_met_n_t + self.recol_surf_struc_n_t\
		+ self.N_prunings_exported_T	# [Mg/ha]
		self.N_ExportedTot = maptotal(self.N_Exported) / 10000. * self.pixelsize  # [Mg]
		self.N_Exported_Cum = self.N_Exported_Cum + self.N_Exported
		
		self.P_Exported = self.P_in_Harvest_T + self.P_in_Forage_T + self.recol_surf_met_p_t + self.recol_surf_struc_p_t
		+ self.P_prunings_exported_T	# [Mg/ha]
		self.P_ExportedTot = maptotal(self.P_Exported) / 10000. * self.pixelsize  # [Mg]
		self.P_Exported_Cum = self.P_Exported_Cum + self.P_Exported
		
		self.K_Exported = self.K_in_Harvest_T + self.K_in_Forage_T + self.recol_surf_k_t + self.K_prunings_exported_T	# [Mg/ha]
		self.K_ExportedTot = maptotal(self.K_Exported) / 10000. * self.pixelsize  # [Mg]
		self.K_Exported_Cum = self.K_Exported_Cum + self.K_Exported
		
		# ------ CNPK in ashes and air -------------------------------------------------------------------------------------------------
		self.C2Air = self.burn_surf_met_c_t + self.burn_surf_met_prot_c_t + self.burn_surf_struc_c_t
		self.N_to_air = (self.burn_surf_met_n_t + self.burn_surf_met_prot_n_t + self.burn_surf_struc_n_t) * (1 - self.N_Burn2Ash)	# [Mg/ha]
		self.ash_N = (self.burn_surf_met_n_t + self.burn_surf_met_prot_n_t + self.burn_surf_struc_n_t) * self.N_Burn2Ash	# [Mg/ha]
		self.p_to_air = (self.burn_surf_met_p_t + self.burn_surf_struc_p_t) * (1 - self.P_Burn2Ash)	# [Mg/ha]
		self.ash_p = (self.burn_surf_met_p_t + self.burn_surf_struc_p_t) * self.P_Burn2Ash	# [Mg/ha]
		self.K_to_air = self.burn_surf_k_t * (1 - self.K_Burn2Ash)	# [Mg/ha]
		self.ash_K = self.burn_surf_k_t * self.K_Burn2Ash	 # [Mg/ha]

		# §§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§
		# §§§§§§ PLANT LITTER §§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§
		# §§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§
		# ------ Temperature and water regime curves (reduction factors) for decomposition	  ------------------------------------------
		for h in range(self.n_hor):
			self.temp_lim[h] = 1.026 * exp(-0.5 * ((self.soil_temp[h] - 31.5) / 8.871) ** 2.)	# []
			self.wat_lim[h] = ifthenelse(self.fc[h] == 0, 0,
			ifthenelse(exp(-6 * self.theta[h] / self.fc[h]) == -0.25, 0, 1 / (1. + 4 * exp(-6 * self.theta[h] / self.fc[h]))))	 # []
			if h == 0:
				self.temp_lim_surf_lit = self.temp_lim[h]
				self.wat_lim_surf_lit = self.wat_lim[h]

		for LC in range(self.IC_rounds):
			# --- Plant death ----------------------------------------------------------------------------------------------------------
			self.PlantDeath[LC] = ifthenelse(self.PlantAge[LC] < 10, False, ifthenelse(pcrand(self.Wreserves[LC] < self.ReserveCrit[LC],\
			# temporal fix as CM Lai_plot is divided by Plant density
			self.lai_plot[LC] * 10000 <= self.LAIini[LC]), boolean(True), False))
			# self.report(self.PlantDeath[LC], "pldth" + lc_string(LC))

			# ------ Surface litter inputs, structural and metabolic (shedding, death, pruning, harvest residues) ----------------------
			# --- Leaves
			# In case of plant death, add all wlv (subtracting leaves used as fodder)
			self.litter_input_dm_lv[LC] = max(0, self.dWDlv[LC] + self.PrunedLeavesMulched[LC]\
			+ ifthenelse(pcror(self.PlantDeath[LC], pcrand(self.annual[LC], self.D[LC] >= 2)),
			self.w_lv[LC] * (1 - self.FodderIndex_lv[LC]), 0))	# [Mg/ha]
			# self.report(self.FodderIndex_lv[LC], "FodIlv" + lc_string(LC))

			# ------ Standing leaf litter (necromass not in contact with surface litter; can be grazed) ---
			self.standing_lv_litter_dm[LC] = ifthenelse(self.IsTree[LC], 0,\
			max(0, self.standing_lv_litter_dm[LC] + self.litter_input_dm_lv[LC]\
			- ifthenelse(self.standing_dead_DM[LC] <= 0, 0, self.grazed_standing_dead_DM[LC] * max(0, min(1, self.standing_lv_litter_dm[LC] / self.standing_dead_DM[LC])))))

			# Update surface litter flow into surface litter pool BEFORE last standing_leaf_litter_dm update
			# IsTree condition ensures that tree litter goes straight into surface / soil litter, bypassing the standing litter pool
			# BUT: Are trees then still affected by cutting and ploughing?
			self.litter_input_dm_lv[LC] = ifthenelse(self.IsTree[LC], self.litter_input_dm_lv[LC],
			ifthenelse(pcror(self.cut_perennial[LC], self.plough_event[LC]), self.standing_lv_litter_dm[LC],
			self.standing_lv_litter_dm[LC] / self.standing_dead_lv_turnover_time[LC]))	  
			self.litter_input_dm_lv_cum[LC] = ifthenelse(self.JulianDay == 365, 0, self.litter_input_dm_lv_cum[LC] + self.litter_input_dm_lv[LC]) # [Mg/ha/year]
			
			self.standing_lv_litter_dm[LC] = ifthenelse(self.IsTree[LC], 0,
			ifthenelse(pcror(self.cut_perennial[LC], self.plough_event[LC]), 0,
			max(0, self.standing_lv_litter_dm[LC]
			- ifthenelse(pcrand(self.annual[LC], self.D[LC] == 2), self.standing_lv_litter_dm[LC] * self.FodderIndex_lv[LC], 0)
			- self.standing_lv_litter_dm[LC] / self.standing_dead_lv_turnover_time[LC])))

			self.LeafLitterIn_C[LC] = self.litter_input_dm_lv[LC] * 0.42	 # [Mg/ha]
			self.LeafLitterIn_N[LC] = self.litter_input_dm_lv[LC] * self.NTar_lv[LC]  # [Mg/ha]
			self.LeafLitterMetab_Share[LC] = max(0, min(1, 0.85 - 0.018 * (self.Leaf_Lignin_Conc[LC] + self.Leaf_PP_Conc[LC])/ self.NTar_lv[LC]))	# []
			self.LeafLitterMetabIn_C[LC] = self.LeafLitterIn_C[LC] * self.LeafLitterMetab_Share[LC]	# [Mg/ha]
			self.LeafLitterStrucIn_C[LC] = max(0, self.LeafLitterIn_C[LC] - self.LeafLitterMetabIn_C[LC])  # [Mg/ha]
			self.LeafLitterStrucIn_N[LC] = ifthenelse(self.lit_struc_cn == 0, 0, self.LeafLitterStrucIn_C[LC] / self.lit_struc_cn)	 # [Mg/ha]
			self.LeafLitterMetabIn_N[LC] = max(0, self.LeafLitterIn_N[LC] - self.LeafLitterStrucIn_N[LC])  # [Mg/ha]
			self.LeafLitterMetab_ProtIn_N[LC] = min(0.5, self.litter_input_dm_lv[LC] * self.Leaf_PP_Conc[LC] * self.PBC_N * self.PBC_N_efficency)  # [Mg/ha]
			self.LeafLitterMetab_ProtIn_N[LC] = min(self.LeafLitterMetab_ProtIn_N[LC], (self.LeafLitterIn_N[LC] - self.LeafLitterStrucIn_N[LC]) * 0.8)  # [Mg/ha] actual protected metab N, not all N  is protein or accessible
			self.LeafLitterMetab_ProtIn_C[LC] = self.LeafLitterMetab_ProtIn_N[LC] * 2.6 # [Mg/ha] 2.6=C:N approx of BSA
			self.LeafLitterMetabIn_C[LC] = self.LeafLitterMetabIn_C[LC] - self.LeafLitterMetab_ProtIn_C[LC]	# [Mg/ha]
			self.LeafLitterMetabIn_N[LC] = max(0, self.LeafLitterIn_N[LC] - self.LeafLitterStrucIn_N[LC] - self.LeafLitterMetab_ProtIn_N[LC])  # [Mg/ha]

			self.CN_LeafLitterMetab[LC] = ifthenelse(self.LeafLitterMetabIn_N[LC] == 0, 80,
			self.LeafLitterMetabIn_C[LC] / self.LeafLitterMetabIn_N[LC])
			self.LeafLitterIn_P[LC] = self.litter_input_dm_lv[LC] * self.PTar_lv[LC]  # [Mg/ha]
			self.LeafLitterStrucIn_P[LC] = ifthenelse(self.lit_struc_cp == 0, 0, self.LeafLitterIn_C[LC] / self.lit_struc_cp)
			self.LeafLitterMetabIn_P[LC] = max(0, self.LeafLitterIn_P[LC] - self.LeafLitterStrucIn_P[LC])
			self.LeafLitterMetabIn_K[LC] = self.litter_input_dm_lv[LC] * self.KTar_lv[LC]	# [Mg/ha] all K is metabolic
			# self.report(self.LeafLitterMetab_ProtIn_N[LC], "lvmpCT" + lc_string(LC))

			# --- Stems
			self.litter_input_dm_st[LC] = max(0, self.dWDst[LC] + self.PrunedStemsMulched[LC]\
			+ ifthenelse(pcror(self.PlantDeath[LC], pcrand(self.annual[LC], self.D[LC] >= 2)),
			self.w_st[LC] * (1 - self.FodderIndex_st[LC]), 0))	# [Mg/ha]
			# self.report(self.litter_input_dm_st[LC], "listD1" + lc_string(LC))
			# self.report(self.FodderIndex_st[LC], "FodIst" + lc_string(LC))

			# --- Standing stem litter ---
			self.standing_st_litter_dm[LC] = ifthenelse(self.IsTree[LC], 0,
			max(0, self.standing_st_litter_dm[LC] + self.litter_input_dm_st[LC]\
			- ifthenelse(self.standing_dead_DM[LC] <= 0, 0, self.grazed_standing_dead_DM[LC] * max(0, min(1, self.standing_st_litter_dm[LC] / self.standing_dead_DM[LC])))))
			
			# Update surface litter flow into litter pool for lucia, BEFORE last standing_stem_litter_dm update
			self.litter_input_dm_st[LC] = ifthenelse(self.IsTree[LC], self.litter_input_dm_st[LC],
			ifthenelse(pcror(self.cut_perennial[LC], self.plough_event[LC]), self.standing_st_litter_dm[LC],
			self.standing_st_litter_dm[LC] / self.standing_dead_st_turnover_time[LC]))
			# self.report(self.litter_input_dm_st[LC], "listD2" + lc_string(LC))
			self.litter_input_dm_st_cum[LC] = ifthenelse(self.JulianDay == 365, 0, self.litter_input_dm_st_cum[LC] + self.litter_input_dm_st[LC])  # [Mg/ha/year]
			
			self.standing_st_litter_dm[LC] = ifthenelse(self.IsTree[LC], 0,
			ifthenelse(pcror(self.cut_perennial[LC], self.plough_event[LC]), 0,
			max(0, self.standing_st_litter_dm[LC]
			- ifthenelse(pcrand(self.annual[LC], self.D[LC] == 2), self.standing_st_litter_dm[LC] * self.FodderIndex_st[LC], 0)
			- self.standing_st_litter_dm[LC] / self.standing_dead_st_turnover_time[LC])))
			
			# --- Total standing litter ---
			self.standing_dead_DM[LC] = self.standing_lv_litter_dm[LC] + self.standing_st_litter_dm[LC]

			self.agb_plus_standing_dead[LC] = self.agb[LC] + self.standing_dead_DM[LC]
			self.wagbstdSCtss.sample(self.agb_plus_standing_dead[SC])
			self.agb_pstdead_wo_treeb[LC] = ifthenelse(self.IsTree[LC], 0, self.agb_plus_standing_dead[LC])

			# Standing litter quality
			self.standing_dead_cp[LC] = 6.25 * (self.standing_lv_litter_dm[LC] * self.NTar_lvP2[LC] * (1 - self.remob_efficacy_n[LC])\
			+ self.standing_st_litter_dm[LC] * self.NTar_stP2[LC])
			# self.report(self.standing_dead_cp[LC], "sdcp" + lc_string(LC))
			self.standing_dead_p[LC] = self.standing_lv_litter_dm[LC] * self.PTar_lvP2[LC] + self.standing_st_litter_dm[LC] * self.PTar_stP2[LC]
			self.standing_dead_k[LC] = self.standing_lv_litter_dm[LC] * self.KTar_lvP2[LC] + self.standing_st_litter_dm[LC] * self.KTar_stP2[LC]
			self.standing_dead_lignin[LC] = self.standing_lv_litter_dm[LC] * self.Leaf_Lignin_Conc[LC] * 1.1  + self.standing_st_litter_dm[LC] * self.Stem_Lignin_Conc[LC] * 1.1   # [kg/kg] +10% more lignin during transformation

			# Sum up litter fractions of both IC species
		if self.IntercropModuleOn == 1:
			self.standing_dead_DM_t = self.standing_dead_DM[SC] + ifthenelse(self.intercropped_plot, self.standing_dead_DM[IC], 0)
			self.standing_dead_cp_t = self.standing_dead_cp[SC] + ifthenelse(self.intercropped_plot, self.standing_dead_cp[IC], 0)
			self.standing_dead_p_t = self.standing_dead_p[SC] + ifthenelse(self.intercropped_plot, self.standing_dead_p[IC], 0)
			self.standing_dead_k_t = self.standing_dead_k[SC] + ifthenelse(self.intercropped_plot, self.standing_dead_k[IC], 0)
			self.standing_dead_lignin_t = self.standing_dead_lignin[SC] + ifthenelse(self.intercropped_plot, self.standing_dead_lignin[IC], 0)
			self.agb_plus_standing_dead_t = self.agb_plus_standing_dead[SC] + ifthenelse(self.intercropped_plot, self.agb_plus_standing_dead[IC], 0)
		else:
			self.standing_dead_DM_t = self.standing_dead_DM[LC]
			self.standing_dead_cp_t = self.standing_dead_cp[LC]
			self.standing_dead_p_t = self.standing_dead_p[LC]
			self.standing_dead_k_t = self.standing_dead_k[LC]
			self.standing_dead_lignin_t = self.standing_dead_lignin[LC]
			self.agb_plus_standing_dead_t = self.agb_plus_standing_dead[LC]

###################################
		for LC in range(self.IC_rounds):
			self.StemLitterIn_C[LC] = self.litter_input_dm_st[LC] * 0.42	 # [Mg/ha]
			self.StemLitterIn_N[LC] = self.litter_input_dm_st[LC] * self.NTar_st[LC]  # [Mg/ha]
			self.StemLitterMetab_Share[LC] = max(0, min(1, 0.85 - 0.018 * (self.Stem_Lignin_Conc[LC] + self.Stem_PP_Conc[LC]) / self.NTar_st[LC]))	# []
			self.StemLitterMetabIn_C[LC] = self.StemLitterIn_C[LC] * self.StemLitterMetab_Share[LC]	# [Mg/ha]
			self.StemLitterStrucIn_C[LC] = max(0, self.StemLitterIn_C[LC] - self.StemLitterMetabIn_C[LC])  # [Mg/ha]
			self.StemLitterStrucIn_N[LC] = ifthenelse(self.lit_struc_cn == 0, 0, self.StemLitterStrucIn_C[LC] / self.lit_struc_cn)	 # [Mg/ha]
			self.StemLitterMetabIn_N[LC] = max(0, self.StemLitterIn_N[LC] - self.StemLitterStrucIn_N[LC])  # [Mg/ha]

			self.StemLitterMetab_ProtIn_N[LC] = min(0.5, self.litter_input_dm_st[LC] * self.Stem_PP_Conc[LC] * self.PBC_N * self.PBC_N_efficency)  # [Mg/ha]
			self.StemLitterMetab_ProtIn_N[LC] = min(self.StemLitterMetab_ProtIn_N[LC], (self.StemLitterIn_N[LC] - self.StemLitterStrucIn_N[LC]) * 0.8)  # [Mg/ha] actual protected metab N, not all N  is protein or accessible
			self.StemLitterMetab_ProtIn_C[LC] = self.StemLitterMetab_ProtIn_N[LC] * 2.6 # [Mg/ha] 2.6=C:N approx of BSA
			self.StemLitterMetabIn_C[LC] = self.StemLitterMetabIn_C[LC] - self.StemLitterMetab_ProtIn_C[LC]	# [Mg/ha]
			self.StemLitterMetabIn_N[LC] = max(0, self.StemLitterIn_N[LC] - self.StemLitterStrucIn_N[LC] - self.StemLitterMetab_ProtIn_N[LC])  # [Mg/ha]
			# self.report(self.litter_input_dm_st[LC], "listDM" + lc_string(LC))

			self.CN_StemLitterMetab[LC] = ifthenelse(self.StemLitterMetabIn_N[LC] == 0, 80,
			self.StemLitterMetabIn_C[LC] / self.StemLitterMetabIn_N[LC])
			self.StemLitterIn_P[LC] = self.litter_input_dm_st[LC] * self.PTar_st[LC]  # [Mg/ha]
			self.StemLitterStrucIn_P[LC] = ifthenelse(self.lit_struc_cp == 0, 0, self.StemLitterStrucIn_C[LC] / self.lit_struc_cp)	 # [Mg/ha]
			self.StemLitterMetabIn_P[LC] = max(0, self.StemLitterIn_P[LC] - self.StemLitterStrucIn_P[LC])  # [Mg/ha]
			self.StemLitterMetabIn_K[LC] = self.litter_input_dm_st[LC] * self.KTar_st[LC]	# [Mg/ha]

			# --- Fruits / storage organs
			self.StorageLitterIn_DM[LC] = max(0, self.dWDso[LC] + self.PrunedStorageMulched[LC]
			# Fruits at harvest should also be able to fall to ground
			+ ifthenelse(pcror(self.PlantDeath[LC], self.D[LC] >= 2),
			self.w_so[LC] * (1 - self.FodderIndex_so[LC]), 0))	 # [Mg/ha]
			self.StorageLitterIn_C[LC] = self.StorageLitterIn_DM[LC] * 0.42	 # [Mg/ha]
			self.StorageLitterIn_N[LC] = self.StorageLitterIn_DM[LC] * self.NTar_so[LC]	# [Mg/ha]
			self.StorageLitterMetab_Share[LC] = max(0, min(1, 0.85 - 0.018 * (self.Storage_Lignin_Conc[LC] + self.Storage_PP_Conc[LC]) / self.NTar_so[LC]))  # []
			self.StorageLitterMetabIn_C[LC] = self.StorageLitterIn_C[LC] * self.StorageLitterMetab_Share[LC]	 # [Mg/ha]
			self.StorageLitterStrucIn_C[LC] = max(0, self.StorageLitterIn_C[LC] - self.StorageLitterMetabIn_C[LC])	# [Mg/ha]
			self.StorageLitterStrucIn_N[LC] = ifthenelse(self.lit_struc_cn == 0, 0, self.StorageLitterStrucIn_C[LC] / self.lit_struc_cn)	 # [Mg/ha]
			self.StorageLitterMetabIn_N[LC] = max(0, self.StorageLitterIn_N[LC] - self.StorageLitterStrucIn_N[LC])	# [Mg/ha]

			self.StorageLitterMetab_ProtIn_N[LC] = min(0.5, self.StorageLitterIn_DM[LC] * self.Storage_PP_Conc[LC] * self.PBC_N * self.PBC_N_efficency)  # [Mg/ha]
			self.StorageLitterMetab_ProtIn_N[LC] = min(self.StorageLitterMetab_ProtIn_N[LC], (self.StorageLitterIn_N[LC] - self.StorageLitterStrucIn_N[LC]) * 0.8)  # [Mg/ha] actual protected metab N, not all N  is protein or accessible
			self.StorageLitterMetab_ProtIn_C[LC] = self.StorageLitterMetab_ProtIn_N[LC] * 2.6 # [Mg/ha] 2.6=C:N approx of BSA
			self.StorageLitterMetabIn_C[LC] = self.StorageLitterMetabIn_C[LC] - self.StorageLitterMetab_ProtIn_C[LC]	# [Mg/ha]
			self.StorageLitterMetabIn_N[LC] = max(0, self.StorageLitterIn_N[LC] - self.StorageLitterStrucIn_N[LC] - self.StorageLitterMetab_ProtIn_N[LC])  # [Mg/ha]

			self.CN_StorageLitterMetab[LC] = ifthenelse(self.StorageLitterMetabIn_N[LC] == 0, 80,
			self.StorageLitterMetabIn_C[LC] / self.StorageLitterMetabIn_N[LC])	# []
			self.StorageLitterIn_P[LC] = self.StorageLitterIn_DM[LC] * self.PTar_so[LC]	# [Mg/ha]
			self.StorageLitterStrucIn_P[LC] = ifthenelse(self.lit_struc_cp == 0, 0, self.StorageLitterStrucIn_C[LC] / self.lit_struc_cp)	 # [Mg/ha]
			self.StorageLitterMetabIn_P[LC] = max(0, self.StorageLitterIn_P[LC] - self.StorageLitterStrucIn_P[LC])	# [Mg/ha]
			self.StorageLitterMetabIn_K[LC] = self.StorageLitterIn_DM[LC] * self.KTar_so[LC]	 # [Mg/ha]
			self.agb_lit_in[LC] = self.LeafLitterIn_C[LC] + self.StemLitterIn_C[LC] + self.StorageLitterIn_C[LC]	 # [Mg/ha]
			
			# ------ Surface litter transformations, metabolic	  ----------------------------------------------------------------------
			# Calculating respiration first from fixed rates, then released and required N and P for (im)mobilisation
			self.SurfLitterMetabProt2Metab_C[LC] = self.surf_lit_met_prot_c[LC] * self.kr_surf_lit_struc * self.temp_lim_surf_lit * self.wat_lim_surf_lit	 # [Mg/ha]
			self.SurfLitterMetabProt2Metab_N[LC] = self.surf_lit_met_prot_n[LC] * self.kr_surf_lit_struc * self.temp_lim_surf_lit * self.wat_lim_surf_lit	 # [Mg/ha]
			# self.report(self.SurfLitterMetabProt2Metab_C[LC], "slmp2m" + lc_string(LC))

			self.SurfLitterMetabResp_C[LC] = ifthenelse(self.surf_lit_met_cn[LC] > 100, 0,
			self.surf_lit_met_c[LC] * self.kr_surf_lit_met * self.temp_lim_surf_lit * self.wat_lim_surf_lit * self.resp_frac)	 # [Mg/ha]
			self.surf_lit_met2act_c[LC] = ifthenelse(self.surf_lit_met_cn[LC] > 100, 0,
			self.surf_lit_met_c[LC] * self.kr_surf_lit_met * self.temp_lim_surf_lit * self.wat_lim_surf_lit * (1 - self.resp_frac))	 # [Mg/ha]
			self.SurfLitterMetab2Active_Nrel[LC] = ifthenelse(self.surf_lit_met_cn[LC] == 0, 0,
			(self.surf_lit_met2act_c[LC] + self.SurfLitterMetabResp_C[LC]) / self.surf_lit_met_cn[LC])  # [Mg/ha]
			self.SurfLitterMetab2Active_Nreq[LC] = self.surf_lit_met2act_c[LC] / self.cn_act	 # [Mg/ha]
			self.N_MI_1[LC] = self.SurfLitterMetab2Active_Nrel[LC] - self.SurfLitterMetab2Active_Nreq[LC]  # [Mg/ha]
			self.SurfLitterMetab2Active_Prel[LC] = (self.surf_lit_met2act_c[LC] + self.SurfLitterMetabResp_C[LC]) / self.surf_lit_met_cp[LC]  # [Mg/ha]
			self.SurfLitterMetab2Active_Preq[LC] = self.surf_lit_met2act_c[LC] / self.cp_act	 # [Mg/ha]
			self.P_MI_1[LC] = self.SurfLitterMetab2Active_Prel[LC] - self.SurfLitterMetab2Active_Preq[LC]  # [Mg/ha]
			self.K_M_1[LC] = self.surf_lit_k[LC] * self.K_relrate	# [Mg/ha]
			# self.report(self.SurfLitterMetab2Active_Nrel[LC], "slm2A1" + lc_string(LC))

			# ------ Surface litter transformations, structural		--------------------------------------------------------------------
			self.SurfLitterStrucResp2Active_C[LC] = self.surf_lit_struc_c[LC] * self.kr_surf_lit_struc * self.temp_lim_surf_lit * self.wat_lim_surf_lit * self.resp_frac_surf_lit_struc_to_act	# [Mg/ha]
			self.SurfLitterStruc2Active_C[LC] = self.surf_lit_struc_c[LC] * self.kr_surf_lit_struc * self.temp_lim_surf_lit * self.wat_lim_surf_lit * (1 - self.resp_frac_surf_lit_struc_to_act)	# [Mg/ha]
			self.SurfLitterStruc2Active_Nrel[LC] = (self.SurfLitterStruc2Active_C[LC] + self.SurfLitterStrucResp2Active_C[LC]) / self.lit_struc_cn	# [Mg/ha]
			self.SurfLitterStruc2Active_Nreq[LC] = self.SurfLitterStruc2Active_C[LC] / self.cn_act	 # [Mg/ha]
			self.N_MI_2[LC] = self.SurfLitterStruc2Active_Nrel[LC] - self.SurfLitterStruc2Active_Nreq[LC]  # [Mg/ha]
			self.SurfLitterStruc2Active_Prel[LC] = (self.SurfLitterStruc2Active_C[LC] + self.SurfLitterStrucResp2Active_C[LC]) / self.lit_struc_cp	# [Mg/ha]
			self.SurfLitterStruc2Active_Preq[LC] = self.SurfLitterStruc2Active_C[LC] / self.cp_act	 # [Mg/ha]
			self.P_MI_2[LC] = self.SurfLitterStruc2Active_Prel[LC] - self.SurfLitterStruc2Active_Preq[LC]  # [Mg/ha]
			self.SurfLitterStrucResp2Slow_C[LC] = self.surf_lit_struc_c[LC] * self.kr_surf_lit_struc * self.temp_lim_surf_lit * self.wat_lim_surf_lit * self.resp_frac_surf_lit_struc_to_slow	# [Mg/ha]
			self.SurfLitterStruc2Slow_C[LC] = self.surf_lit_struc_c[LC] * self.kr_surf_lit_struc * self.temp_lim_surf_lit * self.wat_lim_surf_lit * (1 - self.resp_frac_surf_lit_struc_to_slow)	# [Mg/ha]
			self.SurfLitterStruc2Slow_Nrel[LC] = (self.SurfLitterStruc2Slow_C[LC] + self.SurfLitterStrucResp2Slow_C[LC]) / self.lit_struc_cn	 # [Mg/ha]
			self.SurfLitterStruc2Slow_Nreq[LC] = self.SurfLitterStruc2Slow_C[LC] / self.cn_slow	 # [Mg/ha]
			self.N_MI_3[LC] = self.SurfLitterStruc2Slow_Nrel[LC] - self.SurfLitterStruc2Slow_Nreq[LC]  # [Mg/ha]
			self.SurfLitterStruc2Slow_Prel[LC] = (self.SurfLitterStruc2Slow_C[LC] + self.SurfLitterStrucResp2Slow_C[LC]) / self.lit_struc_cp
			self.SurfLitterStruc2Slow_Preq[LC] = self.SurfLitterStruc2Slow_C[LC] / self.cp_slow
			self.P_MI_3[LC] = self.SurfLitterStruc2Slow_Prel[LC] - self.SurfLitterStruc2Slow_Preq[LC]  # [Mg/ha]

		# added manure at ploughing as otherwise manure inputs get lost if plough event day = application day
		# Incorporation of surface litter into topsoil litter pools on ploughing days
		# Ploughing affects both intercropped plants in terms of litter input and bulk density
		# But litter inputs SC and IC are accounted for separately here and only added up later on
		for h in range(self.n_hor):
			for LC in range(self.IC_rounds):
				self.lit_met_prot_c[h][LC] = max(0, self.lit_met_prot_c[h][LC] - self.lit_metprot2met_c[h][LC]\
				+ ifthenelse(pcrand(self.plough_event[LC], self.top_soil[h]), self.surf_lit_met_prot_c[LC]\
				+ self.ManureApp1_Metab_prot_C[LC] + self.ManureApp2_Metab_prot_C[LC] + self.ManureApp3_Metab_prot_C[LC], 0))
				self.lit_met_prot_n[h][LC] = max(0, self.lit_met_prot_n[h][LC] - self.lit_metprot2met_n[h][LC]\
				+ ifthenelse(pcrand(self.plough_event[LC], self.top_soil[h]), self.surf_lit_met_prot_n[LC]\
				+ self.ManureApp1_Metab_prot_N[LC] + self.ManureApp2_Metab_prot_N[LC] + self.ManureApp3_Metab_prot_N[LC], 0))

				self.lit_met_c[h][LC] = max(0, self.lit_met_c[h][LC]\
				+ ifthenelse(pcrand(self.plough_event[LC], self.top_soil[h]), self.surf_lit_met_c[LC]\
				+ self.ManureApp1_Metab_C[LC] + self.ManureApp2_Metab_C[LC] + self.ManureApp3_Metab_C[LC], 0))
				self.lit_met_n[h][LC] = max(0, self.lit_met_n[h][LC]\
				+ ifthenelse(pcrand(self.plough_event[LC], self.top_soil[h]), self.surf_lit_met_n[LC]\
				+ self.ManureApp1_Metab_N[LC] + self.ManureApp2_Metab_N[LC] + self.ManureApp3_Metab_N[LC], 0))
				self.lit_met_p[h][LC] = max(0, self.lit_met_p[h][LC]\
				+ ifthenelse(pcrand(self.plough_event[LC], self.top_soil[h]), self.surf_lit_met_p[LC]\
				+ self.ManureApp1_Metab_P[LC] + self.ManureApp2_Metab_P[LC] + self.ManureApp3_Metab_P[LC], 0))
				self.lit_k[h][LC] = max(0, self.lit_k[h][LC]\
				+ ifthenelse(pcrand(self.plough_event[LC], self.top_soil[h]), self.surf_lit_k[LC]\
				+ self.ManureApp1_K[LC] + self.ManureApp2_K[LC] + self.ManureApp3_K[LC], 0))
				self.lit_struc_c[h][LC] = max(0, self.lit_struc_c[h][LC]\
				+ ifthenelse(pcrand(self.plough_event[LC], self.top_soil[h]), self.surf_lit_struc_c[LC]\
				+ self.ManureApp1_Struc_C[LC] + self.ManureApp2_Struc_C[LC] + self.ManureApp3_Struc_C[LC], 0))
				self.lit_struc_n[h][LC] = max(0, self.lit_struc_n[h][LC]\
				+ ifthenelse(pcrand(self.plough_event[LC], self.top_soil[h]), self.surf_lit_struc_n[LC]\
				+ self.ManureApp1_Struc_N[LC] + self.ManureApp2_Struc_N[LC] + self.ManureApp3_Struc_N[LC], 0))
				self.lit_struc_p[h][LC] = max(0, self.lit_struc_p[h][LC]\
				+ ifthenelse(pcrand(self.plough_event[LC], self.top_soil[h]), self.surf_lit_struc_p[LC]\
				+ self.ManureApp1_Struc_P[LC] + self.ManureApp2_Struc_P[LC] + self.ManureApp3_Struc_P[LC], 0))

		# ------ Surface litter balance, metabolic		----------------------------------------------------------------------------
		for LC in range(self.IC_rounds):
			# Rev 76 Adding condensed tannins and protected metabolic C+N
			self.surf_lit_met_prot_c[LC] = ifthenelse(self.plough_event[LC], 0,
			max(0, self.surf_lit_met_prot_c[LC] + self.ManureApp1_Metab_prot_C[LC] + self.ManureApp2_Metab_prot_C[LC] + self.ManureApp3_Metab_prot_C[LC]
			+ self.LeafLitterMetab_ProtIn_C[LC] + self.StemLitterMetab_ProtIn_C[LC] + self.StorageLitterMetab_ProtIn_C[LC]
			- self.SurfLitterMetabProt2Metab_C[LC] - self.recol_surf_met_prot_c[LC] - self.burn_surf_met_prot_c[LC]))  # [Mg/ha]

			self.surf_lit_met_c[LC] = ifthenelse(self.plough_event[LC], 0,
			max(0, self.ManureApp1_Metab_C[LC] + self.ManureApp2_Metab_C[LC] + self.ManureApp3_Metab_C[LC]
			+ self.SurfLitterMetabProt2Metab_C[LC]
			+ self.surf_lit_met_c[LC] + self.LeafLitterMetabIn_C[LC] + self.StemLitterMetabIn_C[LC] + self.StorageLitterMetabIn_C[LC]
			- self.SurfLitterMetabResp_C[LC] - self.surf_lit_met2act_c[LC] - self.recol_surf_met_c[LC] - self.burn_surf_met_c[LC]))	 # [Mg/ha]
			# self.report(self.plough_event[LC], "plough" + lc_string(LC))
			# self.report(self.surf_lit_met_c[LC], "limeC1" + lc_string(LC))

			self.surf_lit_met_prot_n[LC] = ifthenelse(self.plough_event[LC], 0,
			max(0, self.surf_lit_met_prot_n[LC] + self.ManureApp1_Metab_prot_N[LC] - + self.ManureApp2_Metab_prot_N[LC] + self.ManureApp3_Metab_prot_N[LC]
			+ self.LeafLitterMetab_ProtIn_N[LC] + self.StemLitterMetab_ProtIn_N[LC] + self.StorageLitterMetab_ProtIn_N[LC]
			- self.SurfLitterMetabProt2Metab_N[LC] - self.recol_surf_met_prot_n[LC] - self.burn_surf_met_prot_n[LC]))  # [Mg/ha]

			self.surf_lit_met_n[LC] = ifthenelse(self.plough_event[LC], 0,
			max(0, self.ManureApp1_Metab_N[LC] + self.ManureApp2_Metab_N[LC] + self.ManureApp3_Metab_N[LC]\
			+ self.SurfLitterMetabProt2Metab_N[LC]
			+ self.surf_lit_met_n[LC] + self.LeafLitterMetabIn_N[LC] + self.StemLitterMetabIn_N[LC] + self.StorageLitterMetabIn_N[LC]
			- self.SurfLitterMetab2Active_Nrel[LC] - self.recol_surf_met_n[LC] - self.burn_surf_met_n[LC]))	 # [Mg/ha]
			#self.report(self.surf_lit_met_n[LC], "slmn2" + lc_string(LC))
			#self.report(self.surf_lit_n_conc[LC], "slnc2" + lc_string(LC))
			#self.report(self.surf_lit_struc_n[LC], "slstn2" + lc_string(LC))
			#self.report(self.surf_lit_dm[LC], "sldm2" + lc_string(LC))
			#self.report(self.SurfLitterMetabProt2Metab_N[LC], "slmp2m" + lc_string(LC))
			#self.report(self.LeafLitterMetabIn_N[LC], "slmIn2" + lc_string(LC))
			#self.report(self.SurfLitterMetab2Active_Nrel[LC], "slm2A2" + lc_string(LC))
			#self.report(self.StemLitterMetabIn_N[LC], "sltmI2" + lc_string(LC))
			#self.report(self.StorageLitterMetabIn_N[LC], "slomI2" + lc_string(LC))
			#self.report(self.recol_surf_met_n[LC], "slrem2" + lc_string(LC))
			#self.report(self.burn_surf_met_n[LC], "slbum2" + lc_string(LC))

			self.surf_lit_met_cn[LC] = ifthenelse(self.surf_lit_met_n[LC] == 0, 25,
			# min(25, max(10, self.surf_lit_met_c[LC] / self.surf_lit_met_n[LC])))	# []
			max(2, self.surf_lit_met_c[LC] / self.surf_lit_met_n[LC]))	# []

			self.surf_lit_met_prot_cn[LC] = ifthenelse(self.surf_lit_met_prot_n[LC] == 0, 25,
			min(25, max(2, self.surf_lit_met_prot_c[LC] / self.surf_lit_met_prot_n[LC])))	# []

			self.surf_lit_met_p[LC] = ifthenelse(self.plough_event[LC], 0,
			max(0, self.ManureApp1_Metab_P[LC] + self.ManureApp2_Metab_P[LC] + self.ManureApp3_Metab_P[LC]\
			+ self.surf_lit_met_p[LC] + self.LeafLitterMetabIn_P[LC] + self.StemLitterMetabIn_P[LC] + self.StorageLitterMetabIn_P[LC]
			- self.SurfLitterMetab2Active_Prel[LC] - self.recol_surf_met_p[LC] - self.burn_surf_met_p[LC]))	 # [Mg/ha]

			self.surf_lit_met_cp[LC] = ifthenelse(self.surf_lit_met_p[LC] == 0, 500,
			min(500, max(90, self.surf_lit_met_c[LC] / self.surf_lit_met_p[LC])))	# []
					
			# There is only one (metabolic) K pool
			self.surf_lit_k[LC] = ifthenelse(self.plough_event[LC], 0,
			max(0, self.ManureApp1_K[LC] + self.ManureApp2_K[LC] + self.ManureApp3_K[LC]\
			+ self.surf_lit_k[LC] + self.LeafLitterMetabIn_K[LC] + self.StemLitterMetabIn_K[LC] + self.StorageLitterMetabIn_K[LC]
			- self.K_M_1[LC] - self.recol_surf_k[LC] - self.burn_surf_k[LC]))	 # [Mg/ha]

			# ------ Surface litter balance, structural		----------------------------------------------------------------------------
			self.surf_lit_struc_c[LC] = ifthenelse(self.plough_event[LC], 0,
			max(0, self.ManureApp1_Struc_C[LC] + self.ManureApp2_Struc_C[LC] + self.ManureApp3_Struc_C[LC]\
			+ self.surf_lit_struc_c[LC] + self.LeafLitterStrucIn_C[LC] + self.StemLitterStrucIn_C[LC] + self.StorageLitterStrucIn_C[LC]
			- self.SurfLitterStruc2Active_C[LC] - self.SurfLitterStrucResp2Active_C[LC]
			- self.SurfLitterStruc2Slow_C[LC] - self.SurfLitterStrucResp2Slow_C[LC]
			- self.recol_surf_struc_c[LC] - self.burn_surf_struc_c[LC]))	# [Mg/ha] Update
			
			self.surf_lit_struc_n[LC] = ifthenelse(self.plough_event[LC], 0,
			max(0, self.ManureApp1_Struc_N[LC] + self.ManureApp2_Struc_N[LC] + self.ManureApp3_Struc_N[LC]\
			+ self.surf_lit_struc_n[LC] + self.LeafLitterStrucIn_N[LC] + self.StemLitterStrucIn_N[LC] + self.StorageLitterStrucIn_N[LC]\
			- self.SurfLitterStruc2Active_Nrel[LC] - self.SurfLitterStruc2Slow_Nrel[LC]
			- self.recol_surf_struc_n[LC] - self.burn_surf_struc_n[LC]))	 # [Mg/ha] Balance
			#self.report(self.surf_lit_met_n[LC], "slmn3" + lc_string(LC))
			#self.report(self.surf_lit_n_conc[LC], "slnc3" + lc_string(LC))
			#self.report(self.surf_lit_struc_n[LC], "slstn3" + lc_string(LC))
			#self.report(self.surf_lit_dm[LC], "sldm3" + lc_string(LC))

			self.surf_lit_struc_p[LC] = ifthenelse(self.plough_event[LC], 0,
			max(0, self.ManureApp1_Struc_P[LC] + self.ManureApp2_Struc_P[LC] + self.ManureApp3_Struc_P[LC]\
			+ self.surf_lit_struc_p[LC] + self.LeafLitterStrucIn_P[LC] + self.StemLitterStrucIn_P[LC] + self.StorageLitterStrucIn_P[LC]\
			- self.SurfLitterStruc2Active_Prel[LC] - self.SurfLitterStruc2Slow_Prel[LC]
			- self.recol_surf_struc_p[LC] - self.burn_surf_struc_p[LC]))	 # [Mg/ha] Balance

			self.surf_lit_dm[LC] = (self.surf_lit_met_c[LC] + self.surf_lit_met_prot_c[LC] + self.surf_lit_struc_c[LC]) / 0.42 # [Mg/ha] only approx. as not all inputs have C conc. of 0.42
			# self.report(self.surf_lit_struc_c[LC], "clss1" + lc_string(LC))


		# ------ Root litter soil inputs, structural and metabolic  -------------------------------------------------------------
		for h in range(self.n_hor):
			self.rt_lit_in_dm[h] = {}
			self.rt_lit_in_c[h] = {}
			self.rt_lit_in_met_c[h] = {}
			self.rt_lit_in_struc_c[h] = {}
			self.lit_in_c[h] = {}
			self.rt_lit_in_met_n[h] = {}
			self.rt_lit_in_struc_n[h] = {}
			self.rt_lit_in_met_p[h] = {}
			self.rt_lit_in_struc_p[h] = {}
			self.rt_lit_in_k[h] = {}
			self.lit_met_c_ws[h] = {}
			self.lit_met_cn[h] = {}
			self.lit_met_resp_c[h] = {}
			self.lit_met2act_c[h] = {}
			self.lit_met2act_n_rel[h] = {}
			self.lit_met2act_n_req[h] = {}
			self.lit_met2act_p_rel[h] = {}
			self.lit_met2act_p_req[h] = {}
			self.n_minimm4[h] = {}
			self.p_minimm4[h] = {}
			self.k_min4[h] = {}
			self.n_minimm5[h] = {}
			self.p_minimm5[h] = {}
			self.k_min5[h] = {}
			self.n_minimm6[h] = {}
			self.p_minimm6[h] = {}
			self.lit_struc2act_resp_c[h] = {}
			self.lit_struc2act_c[h] = {}
			self.lit_struc2act_n_rel[h] = {}
			self.lit_struc2act_n_req[h] = {}
			self.lit_struc2act_p_rel[h] = {}
			self.lit_struc2act_p_req[h] = {}
			self.lit_struc2slow_resp_c[h] = {}
			self.lit_struc2slow_c[h] = {}
			self.lit_struc2slow_n_rel[h] = {}
			self.lit_struc2slow_n_req[h] = {}
			self.lit_struc2slow_p_rel[h] = {}
			self.lit_struc2slow_p_req[h] = {}
			self.lit_metprot2met_c[h] = {}
			self.lit_metprot2met_n[h] = {}
			self.lit_met_prot_cn[h] = {}
			
			for LC in range(self.IC_rounds):
				# add death roots induced by pruning
				self.rt_lit_in_dm[h][LC] = self.dWDrt[h][LC] + self.w_rtf_pruned[h][LC] + self.w_rtc_pruned[h][LC]\
				+ ifthenelse(pcror(self.PlantDeath[LC], pcrand(self.annual[LC], self.D[LC] >= 2)), self.w_rt[h][LC], 0)	# [Mg/ha]

				self.rt_lit_in_c[h][LC] = self.rt_lit_in_dm[h][LC] * 0.42	 # [Mg/ha]
				self.rt_lit_met_share[LC] = max(0, min(1, 0.85 - 0.018 * (self.Root_Lignin_Conc[LC] + self.Root_PP_Conc[LC]) / self.NTar_rt[LC]))	# []
				self.rt_lit_in_met_c[h][LC] = self.rt_lit_in_c[h][LC] * self.rt_lit_met_share[LC]	# [Mg/ha]
				self.rt_lit_in_struc_c[h][LC] = self.rt_lit_in_c[h][LC] - self.rt_lit_in_met_c[h][LC]  # [Mg/ha]
				self.lit_in_c[h][LC] = self.rt_lit_in_c[h][LC] + self.agb_lit_in[LC]	# [Mg/ha]

				self.rt_lit_in_struc_n[h][LC] = self.rt_lit_in_struc_c[h][LC] / self.lit_struc_cn	 # [Mg/ha]
				self.rt_lit_in_met_n[h][LC] = max(0, self.rt_lit_in_dm[h][LC] * self.NTar_rt[LC] - self.rt_lit_in_struc_n[h][LC])	 # [Mg/ha]

				self.rt_lit_in_struc_p[h][LC] = self.rt_lit_in_struc_c[h][LC] / self.lit_struc_cp	 # [Mg/ha]
				self.rt_lit_in_met_p[h][LC] = max(0, self.rt_lit_in_dm[h][LC] * self.PTar_rt[LC] - self.rt_lit_in_struc_p[h][LC])	 # [Mg/ha]
				
				self.rt_lit_in_k[h][LC] = self.rt_lit_in_dm[h][LC] * self.KTar_rt[LC]	 # [Mg/ha]
							
				# ------ Soil litter transformations, metabolic	to active pools	------------------------------------------------------------
				self.lit_met_prot_cn[h][LC] = ifthenelse(self.lit_met_prot_n[h][LC] == 0, 25,
				max(2, self.lit_met_prot_c[h][LC] / self.lit_met_prot_n[h][LC]))	 # []

				self.lit_metprot2met_c[h][LC] = self.lit_met_prot_c[h][LC] * self.k_lit_struc[h] * self.temp_lim[h] * self.wat_lim[h] 	 # [Mg/ha]
				self.lit_metprot2met_n[h][LC] = ifthenelse(self.lit_met_prot_n[h][LC] == 0, 0, self.lit_metprot2met_c[h][LC] / self.lit_met_prot_cn[h][LC]) # [Mg/ha]
				# self.report(self.lit_metprot2met_c[h][LC], "cmp2m{}".format(h+1) + lc_string(LC))

				self.lit_met_cn[h][LC] = ifthenelse(self.lit_met_n[h][LC] == 0, 25,
				max(2, self.lit_met_c[h][LC] / self.lit_met_n[h][LC]))	 # []
				self.lit_met_resp_c[h][LC] = ifthenelse(self.lit_met_cn[h][LC] > 100, 0,
				self.lit_met_c[h][LC] * self.k_lit_met[h]
				* self.temp_lim[h] * self.wat_lim[h] * self.resp_frac)	# [Mg/ha]
				self.lit_met2act_c[h][LC] = ifthenelse(self.lit_met_cn[h][LC] > 100, 0,
				self.lit_met_c[h][LC] * self.k_lit_met[h]
				* self.temp_lim[h] * self.wat_lim[h] * (1 - self.resp_frac))	 # [Mg/ha]
			
				self.lit_met2act_n_rel[h][LC] = ifthenelse(self.lit_met_cn[h][LC] == 0, 0,
				(self.lit_met2act_c[h][LC] + self.lit_met_resp_c[h][LC]) / self.lit_met_cn[h][LC])	 # [Mg/ha]
				self.lit_met2act_n_req[h][LC] = self.lit_met2act_c[h][LC] / self.cn_act	 # [Mg/ha]
				self.n_minimm4[h][LC] = self.lit_met2act_n_rel[h][LC] - self.lit_met2act_n_req[h][LC]  # [Mg/ha]
				
				self.lit_met2act_p_rel[h][LC] = ifthenelse(self.lit_met_cp[h][LC] == 0, 0,
				(self.lit_met2act_c[h][LC] + self.lit_met_resp_c[h][LC]) / self.lit_met_cp[h][LC])	# [Mg/ha]
				self.lit_met2act_p_req[h][LC] = self.lit_met2act_c[h][LC] / self.cp_act	 # [Mg/ha]
				self.p_minimm4[h][LC] = self.lit_met2act_p_rel[h][LC] - self.lit_met2act_p_req[h][LC]  # [Mg/ha]
				
				self.k_min4[h][LC] = self.lit_k[h][LC] * self.K_relrate	# [Mg/ha]

				# ------ Soil litter balance, metabolic		--------------------------------------------------------------------------------
				self.lit_met_c[h][LC] = max(0, self.lit_met_c[h][LC] + self.lit_metprot2met_c[h][LC] + self.rt_lit_in_met_c[h][LC]\
				- self.lit_met_resp_c[h][LC] - self.lit_met2act_c[h][LC])	 # [Mg/ha]
				self.lit_met_n[h][LC] = max(0, self.lit_met_n[h][LC] + self.lit_metprot2met_n[h][LC] + self.rt_lit_in_met_n[h][LC]
				- self.lit_met2act_n_rel[h][LC])	 # [Mg/ha]
				self.lit_met_p[h][LC] = max(0, self.lit_met_p[h][LC] + self.rt_lit_in_met_p[h][LC]
				- self.lit_met2act_p_rel[h][LC])	 # [Mg/ha]
				self.lit_k[h][LC] = max(0, self.lit_k[h][LC] + self.rt_lit_in_k[h][LC] - self.k_min4[h][LC])	 # [Mg/ha]

				# ------ Soil litter transformations, structural to active and slow pools	------------------------------------------------
				self.lit_struc2act_resp_c[h][LC] = self.lit_struc_c[h][LC] * self.k_lit_struc[h]\
				* self.temp_lim[h] * self.wat_lim[h] * self.resp_frac	 # [Mg/ha]
				self.lit_struc2act_c[h][LC] = self.lit_struc_c[h][LC] * self.k_lit_struc[h]\
				* self.temp_lim[h] * self.wat_lim[h] * (1 - self.resp_frac)	# [Mg/ha]
				self.lit_struc2act_n_rel[h][LC] = (self.lit_struc2act_c[h][LC] + self.lit_struc2act_resp_c[h][LC])\
				/ self.lit_struc_cn	# [Mg/ha]
				self.lit_struc2act_n_req[h][LC] = self.lit_struc2act_c[h][LC] / self.cn_act	# [Mg/ha]
				self.n_minimm5[h][LC] = self.lit_struc2act_n_rel[h][LC] - self.lit_struc2act_n_req[h][LC]  # [Mg/ha]
				self.lit_struc2act_p_rel[h][LC] = (self.lit_struc2act_c[h][LC] + self.lit_struc2act_resp_c[h][LC])\
				/ self.lit_struc_cp	# [Mg/ha]
				self.lit_struc2act_p_req[h][LC] = self.lit_struc2act_c[h][LC] / self.cp_act	# [Mg/ha]
				self.p_minimm5[h][LC] = self.lit_struc2act_p_rel[h][LC] - self.lit_struc2act_p_req[h][LC]  # [Mg/ha]

				self.lit_struc2slow_resp_c[h][LC] = self.lit_struc_c[h][LC] * self.k_lit_struc[h]\
				* self.temp_lim[h] * self.wat_lim[h] * self.resp_frac_surf_lit_struc_to_slow	 # [Mg/ha]
				self.lit_struc2slow_c[h][LC] = self.lit_struc_c[h][LC] * self.k_lit_struc[h]\
				* self.temp_lim[h] * self.wat_lim[h] * (1 - self.resp_frac_surf_lit_struc_to_slow)	# [Mg/ha]
				
				self.lit_struc2slow_n_rel[h][LC] = (self.lit_struc2slow_c[h][LC] + self.lit_struc2slow_resp_c[h][LC])\
				/ self.lit_struc_cn	 # [Mg/ha]
				self.lit_struc2slow_n_req[h][LC] = self.lit_struc2slow_c[h][LC] / self.cn_slow	 # [Mg/ha]
				self.n_minimm6[h][LC] = self.lit_struc2slow_n_rel[h][LC] - self.lit_struc2slow_n_req[h][LC]	 # [Mg/ha]
				
				self.lit_struc2slow_p_rel[h][LC] = (self.lit_struc2slow_c[h][LC] + self.lit_struc2slow_resp_c[h][LC])\
				/ self.lit_struc_cp
				self.lit_struc2slow_p_req[h][LC] = self.lit_struc2slow_c[h][LC] / self.cp_slow
				self.p_minimm6[h][LC] = self.lit_struc2slow_p_rel[h][LC] - self.lit_struc2slow_p_req[h][LC]	 # [Mg/ha]

				# ------ Soil litter balance, structural  ----------------------------------------------------------------------------------
				self.lit_struc_c[h][LC] = max(0, self.lit_struc_c[h][LC] + self.rt_lit_in_struc_c[h][LC]
				- self.lit_struc2act_c[h][LC] - self.lit_struc2act_resp_c[h][LC]
				- self.lit_struc2slow_c[h][LC] - self.lit_struc2slow_resp_c[h][LC])	 # [Mg/ha]
				
				self.lit_struc_n[h][LC] = max(0, self.lit_struc_n[h][LC] + self.rt_lit_in_struc_n[h][LC]
				- self.lit_struc2act_n_rel[h][LC] - self.lit_struc2slow_n_rel[h][LC])  # [Mg/ha]
				
				self.lit_struc_p[h][LC] = max(0, self.lit_struc_p[h][LC] + self.rt_lit_in_struc_p[h][LC]
				- self.lit_struc2act_p_rel[h][LC] - self.lit_struc2slow_p_rel[h][LC])  # [Mg/ha]


		if self.IntercropModuleOn == 1:
			# ------ Add up loop rounds ------------------------------------------------------------------------------------------------
			# ------ Surface litter transformations, metabolic	  ----------------------------------------------------------------------
			self.surf_lit_struc_resp2act_c_t = self.SurfLitterStrucResp2Active_C[SC]\
			+ ifthenelse(self.intercropped_plot, self.SurfLitterStrucResp2Active_C[IC], 0)
			self.surf_lit_met2act_c_t = self.surf_lit_met2act_c[SC] + ifthenelse(self.intercropped_plot, self.surf_lit_met2act_c[IC], 0)
			self.surf_lit_met2act_n_req_t = self.SurfLitterMetab2Active_Nreq[SC]\
			+ ifthenelse(self.intercropped_plot, self.SurfLitterMetab2Active_Nreq[IC], 0)
			self.n_minimm1_t = self.N_MI_1[SC] + self.total_faeces_metab_n + ifthenelse(self.intercropped_plot, self.N_MI_1[IC], 0)
			self.surf_lit_met2act_p_req_t = self.SurfLitterMetab2Active_Preq[SC]\
			+ ifthenelse(self.intercropped_plot, self.SurfLitterMetab2Active_Preq[IC], 0)
			self.p_minimm1_t = self.P_MI_1[SC] + self.total_faeces_metab_p + ifthenelse(self.intercropped_plot, self.P_MI_1[IC], 0)
			self.K_M_1_T = self.K_M_1[SC] + self.total_faeces_k + ifthenelse(self.intercropped_plot, self.K_M_1[IC], 0)
			# ------ Surface litter transformations, structural		--------------------------------------------------------------------
			self.surf_lit_struc2act_c_t = self.SurfLitterStruc2Active_C[SC] + ifthenelse(self.intercropped_plot, self.SurfLitterStruc2Active_C[IC], 0)
			self.surf_lit_struc2act_n_req_t = self.SurfLitterStruc2Active_Nreq[SC]\
			+ ifthenelse(self.intercropped_plot, self.SurfLitterStruc2Active_Nreq[IC], 0)
			self.n_minimm2_t = self.N_MI_2[SC] + self.total_faeces_struc_n * 0.5 + ifthenelse(self.intercropped_plot, self.N_MI_2[IC], 0)
			self.surf_lit_struc2act_p_req_t = self.SurfLitterStruc2Active_Preq[SC]\
			+ ifthenelse(self.intercropped_plot, self.SurfLitterStruc2Active_Preq[IC], 0)
			self.p_minimm2_t = self.P_MI_2[SC] + self.total_faeces_struc_p * 0.5 + ifthenelse(self.intercropped_plot, self.P_MI_2[IC], 0)
			self.surf_lit_struc_resp2slow_c_t = self.SurfLitterStrucResp2Slow_C[SC]\
			+ ifthenelse(self.intercropped_plot, self.SurfLitterStrucResp2Slow_C[IC], 0)
			self.surf_lit_struc2slow_c_t = self.SurfLitterStruc2Slow_C[SC] + ifthenelse(self.intercropped_plot, self.SurfLitterStruc2Slow_C[IC], 0)
			self.surf_lit_struc2slow_n_req_t = self.SurfLitterStruc2Slow_Nreq[SC]\
			+ ifthenelse(self.intercropped_plot, self.SurfLitterStruc2Slow_Nreq[IC], 0)
			self.n_minimm3_t = self.N_MI_3[SC] + self.total_faeces_struc_n * 0.5 + ifthenelse(self.intercropped_plot, self.N_MI_3[IC], 0)
			self.surf_lit_struc2slow_p_req_t = self.SurfLitterStruc2Slow_Preq[SC]\
			+ ifthenelse(self.intercropped_plot, self.SurfLitterStruc2Slow_Preq[IC], 0)
			self.p_minimm3_t = self.P_MI_3[SC] + self.total_faeces_struc_p * 0.5 + ifthenelse(self.intercropped_plot, self.P_MI_3[IC], 0)
			# ------ Surface litter balance, metabolic		----------------------------------------------------------------------------
			self.surf_lit_met_resp_c_t = self.SurfLitterMetabResp_C[SC] + ifthenelse(self.intercropped_plot, self.SurfLitterMetabResp_C[IC], 0)
			self.surf_lit_met_c_t = self.surf_lit_met_c[SC] + self.total_faeces_metab_c\
			+ ifthenelse(self.intercropped_plot, self.surf_lit_met_c[IC], 0)
			# Rev 76 add protected C&N
			self.surf_lit_met_prot_c_t = self.surf_lit_met_prot_c[SC]\
			+ ifthenelse(self.intercropped_plot, self.surf_lit_met_prot_c[IC], 0)
			# self.SurfLitterMetab_N_T = self.surf_lit_met_n[SC] + self.total_faeces_metab_n
			self.surf_lit_met_n_t = self.surf_lit_met_n[SC] + self.total_faeces_metab_n\
			+ ifthenelse(self.intercropped_plot, self.surf_lit_met_n[IC], 0)
			self.surf_lit_met_prot_n_t = self.surf_lit_met_prot_n[SC]\
			+ ifthenelse(self.intercropped_plot, self.surf_lit_met_prot_n[IC], 0)
			self.SurfLitterMetab_P_T = self.surf_lit_met_p[SC] + self.total_faeces_metab_p\
			+ ifthenelse(self.intercropped_plot, self.surf_lit_met_p[IC], 0)
			
			# ------ Surface litter balances, structural		------------------------------------------------------------------------
			self.surf_lit_struc_c_t = self.surf_lit_struc_c[SC] + self.total_faeces_struc_c\
			+ ifthenelse(self.intercropped_plot, self.surf_lit_struc_c[IC], 0)
			#self.report(self.surf_lit_struc_c_t, "slsct2a")
			#self.report(self.surf_lit_struc_c[SC], "clss2S")
			#self.report(self.surf_lit_struc_c[IC], "clss2I")
			#self.report(self.intercropped_plot, "icrop")

			self.SurfLitterStruc_N_T = self.surf_lit_struc_n[SC] + self.total_faeces_struc_n\
			+ ifthenelse(self.intercropped_plot, self.surf_lit_struc_n[IC], 0)
			self.SurfLitterStruc_P_T = self.surf_lit_struc_p[SC] + self.total_faeces_struc_p\
			+ ifthenelse(self.intercropped_plot, self.surf_lit_struc_p[IC], 0)
			self.lai_plant_t = self.lai_plant[SC] + ifthenelse(self.intercropped_plot, self.lai_plant[IC], 0)

			# ------ Some parameters cannot be simply added up, so that an average or maximum is appropriate
			self.terrestrial_t = boolean(ifthenelse(self.intercropped_plot,\
			ifthenelse(pcror(self.terrestrial[SC], self.terrestrial[IC]), boolean(1), boolean(0)), self.terrestrial[SC]))
			self.lai_plot_t = self.lai_plot[SC] + ifthenelse(self.intercropped_plot, self.lai_plot[IC], 0)
			self.plough_event_t = boolean(ifthenelse(self.intercropped_plot, scalar(self.plough_event[SC]) + scalar(self.plough_event[IC]), scalar(self.plough_event[SC])))
			self.rt_maintresp_t = self.MaintRespirationRoot[SC] + ifthenelse(self.intercropped_plot, self.MaintRespirationRoot[IC], 0)
			self.weed_cov_t = self.Weed_cover[SC] + ifthenelse(self.intercropped_plot, self.Weed_cover[IC], 0)
			self.cov_eff_lit_t = self.CovEffLitter[SC] + ifthenelse(self.intercropped_plot, self.CovEffLitter[IC], 0)
		else:
			# Surface litter transformations
			self.surf_lit_met_resp_c_t = self.SurfLitterMetabResp_C[LC]
			self.surf_lit_struc_resp2act_c_t = self.SurfLitterStrucResp2Active_C[LC]
			self.surf_lit_met2act_c_t = self.surf_lit_met2act_c[LC]
			self.surf_lit_met2act_n_req_t = self.SurfLitterMetab2Active_Nreq[LC]
			self.n_minimm1_t = self.N_MI_1[LC] + self.total_faeces_metab_n
			self.surf_lit_met2act_p_req_t = self.SurfLitterMetab2Active_Preq[LC]
			self.p_minimm1_t = self.P_MI_1[LC] + self.total_faeces_metab_p
			self.K_M_1_T = self.K_M_1[LC] + self.total_faeces_k
			# self.report(self.K_M_1_T, "km1t")
			self.surf_lit_struc2act_c_t = self.SurfLitterStruc2Active_C[LC]
			self.surf_lit_struc2act_n_req_t = self.SurfLitterStruc2Active_Nreq[LC]
			self.n_minimm2_t = self.N_MI_2[LC] + self.total_faeces_struc_n * 0.5 
			self.surf_lit_struc2act_p_req_t = self.SurfLitterStruc2Active_Preq[LC]
			self.p_minimm2_t = self.P_MI_2[LC] + self.total_faeces_struc_p * 0.5
			self.surf_lit_struc_resp2slow_c_t = self.SurfLitterStrucResp2Slow_C[LC]
			self.surf_lit_struc2slow_c_t = self.SurfLitterStruc2Slow_C[LC]
			self.surf_lit_struc2slow_n_req_t = self.SurfLitterStruc2Slow_Nreq[LC]
			self.n_minimm3_t = self.N_MI_3[LC] + self.total_faeces_struc_n * 0.5
			self.surf_lit_struc2slow_p_req_t = self.SurfLitterStruc2Slow_Preq[LC]
			self.p_minimm3_t = self.P_MI_3[LC] + self.total_faeces_struc_p * 0.5
			# Surface litter balances
			self.surf_lit_met_c_t = self.surf_lit_met_c[LC] + self.total_faeces_metab_c
			self.surf_lit_met_n_t = self.surf_lit_met_n[LC] + self.total_faeces_metab_n
			self.surf_lit_met_prot_c_t = self.surf_lit_met_prot_c[LC]
			self.surf_lit_met_prot_n_t = self.surf_lit_met_prot_n[LC] 
			self.SurfLitterMetab_P_T =self.surf_lit_met_p[LC] + self.total_faeces_metab_p
			self.surf_lit_struc_c_t = self.surf_lit_struc_c[LC] + self.total_faeces_struc_c
			#self.report(self.surf_lit_struc_c_t, "slsct2b")

			self.SurfLitterStruc_N_T =self.surf_lit_struc_n[LC] + self.total_faeces_struc_n
			self.SurfLitterStruc_P_T =self.surf_lit_struc_p[LC] + self.total_faeces_struc_p
			self.lai_plant_t = self.lai_plant[LC]
			self.lai_plot_t = self.lai_plot[LC]
			self.plough_event_t = self.plough_event[LC]
			self.rt_maintresp_t = self.MaintRespirationRoot[LC]
			self.weed_cov_t = self.Weed_cover[LC]
			self.cov_eff_lit_t = self.CovEffLitter[LC]
			self.terrestrial_t = self.terrestrial[LC]

		self.surf_lit_c_t = self.surf_lit_met_c_t + self.surf_lit_met_prot_c_t + self.surf_lit_struc_c_t	# [Mg C / ha]
		self.surf_lit_n_t = self.surf_lit_met_n_t + self.surf_lit_met_prot_n_t + self.SurfLitterStruc_N_T	# [Mg N / ha]
		self.surf_lit_dm_t = self.surf_lit_c_t / 0.42   # [Mg DM/ ha]
		# self.report(self.surf_lit_c_t, "slct")
		# self.report(self.surf_lit_struc_c_t, "slsct")

		self.CN_SurfLitterMetab_T = ifthenelse(self.surf_lit_met_n_t == 0, 25, self.surf_lit_met_c_t / self.surf_lit_met_n_t)
		self.CP_SurfLitterMetab_T = ifthenelse(self.SurfLitterMetab_P_T == 0, 500,
		min(500, max(90, self.surf_lit_met_c_t / self.SurfLitterMetab_P_T)))	# []

		for h in range(self.n_hor):
			for LC in range(self.IC_rounds):
				if self.IntercropModuleOn == 1:
					# ------ Soil litter transformations, metabolic	to active pools	------------------------------------------------------------
					self.lit_met2act_c_t[h] = self.lit_met2act_c[h][SC]
					+ ifthenelse(self.intercropped_plot, self.lit_met2act_c[h][IC], 0)
					self.lit_met2act_n_req_t[h] = self.lit_met2act_n_req[h][SC]
					+ ifthenelse(self.intercropped_plot, self.lit_met2act_n_req[h][IC], 0)
					self.n_minimm4_t[h] = self.n_minimm4[h][SC] + ifthenelse(self.intercropped_plot, self.n_minimm4[h][IC], 0)
					self.lit_met2act_p_req_t[h] = self.lit_met2act_p_req[h][SC]
					+ ifthenelse(self.intercropped_plot, self.lit_met2act_p_req[h][IC], 0)
					self.p_minimm4_t[h] = self.p_minimm4[h][SC] + ifthenelse(self.intercropped_plot, self.p_minimm4[h][IC], 0)
					self.k_min4_t[h] = self.k_min4[h][SC] + ifthenelse(self.intercropped_plot, self.k_min4[h][IC], 0)
					# ------ Soil litter balances, metabolic		----------------------------------------------------------------------------
					self.lit_met_c_t[h] = self.lit_met_c[h][SC] + ifthenelse(self.intercropped_plot, self.lit_met_c[h][IC], 0)
					self.lit_met_n_t[h] = self.lit_met_n[h][SC] + ifthenelse(self.intercropped_plot, self.lit_met_n[h][IC], 0)
					# Rev 76 Adding condensed tannins and protected metabolic C+N
					self.lit_met_prot_c_t[h] = self.lit_met_prot_c[h][SC] + ifthenelse(self.intercropped_plot, self.lit_met_prot_c[h][IC], 0)
					self.lit_met_prot_n_t[h] = self.lit_met_prot_n[h][SC] + ifthenelse(self.intercropped_plot, self.lit_met_prot_n[h][IC], 0)
					self.lit_met_p_t[h] = self.lit_met_p[h][SC] + ifthenelse(self.intercropped_plot, self.lit_met_p[h][IC], 0)
					self.lit_met_resp_c_t[h] = self.lit_met_resp_c[h][SC]
					+ ifthenelse(self.intercropped_plot, self.lit_met_resp_c[h][IC], 0)
					# ------ Soil litter transformations, structural to active and slow pools	------------------------------------------------
					self.lit_struc2act_resp_c_t[h] = self.lit_struc2act_resp_c[h][SC]
					+ ifthenelse(self.intercropped_plot, self.lit_struc2act_resp_c[h][IC], 0)
					self.lit_struc2act_c_t[h] = self.lit_struc2act_c[h][SC]
					+ ifthenelse(self.intercropped_plot, self.lit_struc2act_c[h][IC], 0)
					self.lit_struc2act_n_req_t[h] = self.lit_struc2act_n_req[h][SC]
					+ ifthenelse(self.intercropped_plot, self.lit_struc2act_n_req[h][IC], 0)
					self.n_minimm5_t[h] = self.n_minimm5[h][SC] + ifthenelse(self.intercropped_plot, self.n_minimm5[h][IC], 0)
					self.lit_struc2act_p_req_t[h] = self.lit_struc2act_p_req[h][SC]
					+ ifthenelse(self.intercropped_plot, self.lit_struc2act_p_req[h][IC], 0)
					self.p_minimm5_t[h] = self.p_minimm5[h][SC] + ifthenelse(self.intercropped_plot, self.p_minimm5[h][IC], 0)
					self.lit_struc2slow_resp_c_t[h] = self.lit_struc2slow_resp_c[h][SC]
					+ ifthenelse(self.intercropped_plot, self.lit_struc2slow_resp_c[h][IC], 0)
					self.lit_struc2slow_c_t[h] = self.lit_struc2slow_c[h][SC]
					+ ifthenelse(self.intercropped_plot, self.lit_struc2slow_c[h][IC], 0)
					self.lit_struc2slow_n_req_t[h] = self.lit_struc2slow_n_req[h][SC]
					+ ifthenelse(self.intercropped_plot, self.lit_struc2slow_n_req[h][IC], 0)
					self.n_minimm6_t[h] = self.p_minimm6[h][SC] + ifthenelse(self.intercropped_plot, self.p_minimm6[h][IC], 0)
					self.lit_struc2slow_p_req_t[h] = self.lit_struc2slow_p_req[h][SC]
					+ ifthenelse(self.intercropped_plot, self.lit_struc2slow_p_req[h][IC], 0)
					self.p_minimm6_t[h] = self.p_minimm6[h][SC] + ifthenelse(self.intercropped_plot, self.p_minimm6[h][IC], 0)
					# ------ Soil litter balance, structural  ----------------------------------------------------------------------------------
					self.lit_struc_c_t[h] = self.lit_struc_c[h][SC] + ifthenelse(self.intercropped_plot, self.lit_struc_c[h][IC], 0)
					self.lit_struc_n_t[h] = self.lit_struc_n[h][SC] + ifthenelse(self.intercropped_plot, self.lit_struc_n[h][IC], 0)
					self.lit_struc_p_t[h] = self.lit_struc_p[h][SC] + ifthenelse(self.intercropped_plot, self.lit_struc_p[h][IC], 0)
					# ------ Miscellaneous -----------------------------------------------------------------------------------------------------
					self.dWDrt_t[h] = self.dWDrt[h][SC] + ifthenelse(self.intercropped_plot, self.dWDrt[h][IC], 0)
					# self.report(self.dWDrt_t[h], "dwdt{}_".format(h+1))
					self.plant_up_wat_t[h] = self.plant_up_wat[h][SC] + ifthenelse(self.intercropped_plot, self.plant_up_wat[h][IC], 0)
					self.plant_up_n_t[h] = self.n_plant_up[h][SC] + ifthenelse(self.intercropped_plot, self.n_plant_up[h][IC], 0)
					self.plant_up_p_t[h] = self.p_plant_up[h][SC] + ifthenelse(self.intercropped_plot, self.p_plant_up[h][IC], 0)
					self.plant_up_k_t[h] = self.k_plant_up[h][SC] + ifthenelse(self.intercropped_plot, self.k_plant_up[h][IC], 0)

				else:
					# Soil litter transformations
					self.lit_met2act_c_t[h] = self.lit_met2act_c[h][LC]
					self.lit_met2act_n_req_t[h] = self.lit_met2act_n_req[h][LC]
					self.n_minimm4_t[h] = self.n_minimm4[h][LC]
					self.lit_met2act_p_req_t[h] = self.lit_met2act_p_req[h][LC]
					self.p_minimm4_t[h] = self.p_minimm4[h][LC]
					self.k_min4_t[h] = self.k_min4[h][LC]
					self.lit_struc2act_resp_c_t[h] =  self.lit_struc2act_resp_c[h][LC]
					self.lit_struc2act_c_t[h] =	 self.lit_struc2act_c[h][LC]
					self.lit_struc2act_n_req_t[h] =	 self.lit_struc2act_n_req[h][LC]
					self.n_minimm5_t[h] =	 self.n_minimm5[h][LC]
					self.lit_struc2act_p_req_t[h] =	 self.lit_struc2act_p_req[h][LC]
					self.p_minimm5_t[h] =	 self.p_minimm5[h][LC]
					self.lit_struc2slow_resp_c_t[h] =	 self.lit_struc2slow_resp_c[h][LC]
					self.lit_struc2slow_c_t[h] =	 self.lit_struc2slow_c[h][LC]
					self.lit_struc2slow_n_req_t[h] =	self.lit_struc2slow_n_req[h][LC]
					self.n_minimm6_t[h] =	 self.p_minimm6[h][LC]
					self.lit_struc2slow_p_req_t[h] =	self.lit_struc2slow_p_req[h][LC]
					self.p_minimm6_t[h] =	 self.p_minimm6[h][LC]
					# Soil litter balances
					self.lit_met_resp_c_t[h] = self.lit_met_resp_c[h][LC]
					self.lit_met_c_t[h] = self.lit_met_c[h][LC]
					self.lit_met_n_t[h] = self.lit_met_n[h][LC]
					# Rev 76 Adding condensed tannins and protected metabolic C+N
					self.lit_met_prot_c_t[h] = self.lit_met_prot_c[h][LC]
					self.lit_met_prot_n_t[h] = self.lit_met_prot_n[h][LC]
					self.lit_met_p_t[h] = self.lit_met_p[h][LC]
					self.lit_struc_c_t[h] = self.lit_struc_c[h][LC]
					self.lit_struc_n_t[h] = self.lit_struc_n[h][LC]
					self.lit_struc_p_t[h] = self.lit_struc_p[h][LC]
					# Miscellaneous
					self.dWDrt_t[h] = self.dWDrt[h][LC]
					self.plant_up_wat_t[h] = self.plant_up_wat[h][LC]
					self.plant_up_n_t[h] = self.n_plant_up[h][LC]
					self.plant_up_p_t[h] = self.p_plant_up[h][LC]
					self.plant_up_k_t[h] = self.k_plant_up[h][LC]

			self.lit_c_t[h] = self.lit_met_c_t[h] + self.lit_met_prot_c_t[h] + self.lit_struc_c_t[h]    # [Mg/ha]
			self.lit_n_t[h] = self.lit_met_n_t[h] + self.lit_met_prot_n_t[h] + self.lit_struc_n_t[h]    # [Mg/ha]
					
		# §§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§
		# §§§§§§ SOIL ORGANIC MATTER   §§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§
		# §§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§
		self.c_pr = 0
		for h in range(self.n_hor):

			# ------ SOM transformations topsoil -------------------------------------------------------------------------------------------
			self.act_resp_c[h] = self.act_c[h] * self.k_act[h] * self.wat_lim[h] * self.temp_lim[h]\
			* (0.85 - 0.68 * (1 - self.sand[h]))  # [Mg/ha]
			self.act2slow_c[h] = self.act_c[h] * self.k_act[h] * self.wat_lim[h] * self.temp_lim[h]\
			* (1 - (0.85 - 0.68 * (1 - self.sand[h])) - 0.004)	 # [Mg/ha]
			self.act2pass_c[h] = self.act_c[h] * self.k_act[h] * self.wat_lim[h] * self.temp_lim[h] * 0.004	 # [Mg/ha]
			self.act_n_rel[h] = (self.act2slow_c[h] + self.act2pass_c[h] + self.act_resp_c[h]) / self.cn_act
			self.act2slow_n_req[h] = self.act2slow_c[h] / self.cn_slow	# [Mg/ha]
			self.act2pass_n_req[h] = self.act2pass_c[h] / self.cn_pass	# [Mg/ha]
			self.act_n_minimm[h] = self.act_n_rel[h] - self.act2slow_n_req[h] - self.act2pass_n_req[h]	# [Mg/ha]
			self.act_p_rel[h] = (self.act2slow_c[h] + self.act2pass_c[h] + self.act_resp_c[h]) / self.cp_act  # [Mg/ha]
			self.act2slow_p_req[h] = self.act2slow_c[h] / self.cp_slow	# [Mg/ha]
			self.act2pass_p_req[h] = self.act2pass_c[h] / self.cp_pass	# [Mg/ha]
			self.act_p_minimm[h] = self.act_p_rel[h] - self.act2slow_p_req[h] - self.act2pass_p_req[h]	# [Mg/ha]

			self.slow_resp_c[h] = self.slow_c[h] * self.k_slow[h] * self.wat_lim[h] * self.temp_lim[h] * self.resp_frac	 # [Mg/ha]
			self.slow2act_c[h] = self.slow_c[h] * self.k_slow[h] * self.wat_lim[h] * self.temp_lim[h] * 0.42	 # [Mg/ha]
			self.slow2pass_c[h] = self.slow_c[h] * self.k_slow[h] * self.wat_lim[h] * self.temp_lim[h] * 0.03	 # [Mg/ha]
			self.slow_n_rel[h] = (self.slow2act_c[h] + self.slow2pass_c[h] + self.slow_resp_c[h]) / self.cn_slow  # [Mg/ha]
			self.slow2act_n_req[h] = self.slow2act_c[h] / self.cn_act	 # [Mg/ha]
			self.slow2pass_n_req[h] = self.slow2pass_c[h] / self.cn_pass	# [Mg/ha]
			self.slow_n_minimm[h] = self.slow_n_rel[h] - self.slow2act_n_req[h] - self.slow2pass_n_req[h]  # [Mg/ha]
			self.slow_p_rel[h] = (self.slow2act_c[h] + self.slow2pass_c[h] + self.slow_resp_c[h]) / self.cp_slow  # [Mg/ha]
			self.slow2act_p_req[h] = self.slow2act_c[h] / self.cp_act	 # [Mg/ha]
			self.slow2pass_p_req[h] = self.slow2pass_c[h] / self.cp_pass	# [Mg/ha]
			self.slow_p_minimm[h] = self.slow_p_rel[h] - self.slow2act_p_req[h] - self.slow2pass_p_req[h]  # [Mg/ha]

			self.pass_resp_c[h] = self.pass_c[h] * self.k_pass[h] * self.wat_lim[h] * self.temp_lim[h] * self.resp_frac	 # [Mg/ha]
			self.pass2act_c[h] = self.pass_c[h] * self.k_pass[h] * self.wat_lim[h] * self.temp_lim[h] * (1 - self.resp_frac)	# [Mg/ha]
			self.pass2act_n_rel[h] = (self.pass2act_c[h] + self.pass_resp_c[h]) / self.cn_pass	# [Mg/ha]
			self.pass2act_n_req[h] = self.pass2act_c[h] / self.cn_act	# [Mg/ha]
			self.pass_n_minimm[h] = self.pass2act_n_rel[h] - self.pass2act_n_req[h]	 # [Mg/ha]
			self.pass2act_p_rel[h] = (self.pass2act_c[h] + self.pass_resp_c[h]) / self.cp_pass	# [Mg/ha]
			self.pass2act_p_req[h] = self.pass2act_c[h] / self.cp_act	# [Mg/ha]
			self.pass_p_minimm[h] = self.pass2act_p_rel[h] - self.pass2act_p_req[h]	 # [Mg/ha]
			
			# ------ SOM balances ---------------------------------------------------------------------------------------------------------
			self.act_c[h] = max(0, ifthenelse(self.top_soil[h], self.surf_lit_met2act_c_t + self.surf_lit_struc2act_c_t - self.erod_pix_act_c[h] + self.act_c_dep, 0)\
			+ self.act_c[h] + self.lit_met2act_c_t[h] + self.lit_struc2act_c_t[h]
			+ self.slow2act_c[h] + self.pass2act_c[h]
			- self.act2slow_c[h] - self.act2pass_c[h] - self.act_resp_c[h])	# [Mg/ha]

			self.act_n[h] = max(0, ifthenelse(self.top_soil[h], self.surf_lit_met2act_n_req_t + self.surf_lit_struc2act_n_req_t, 0)\
			+ self.act_n[h] + self.lit_met2act_n_req_t[h] + self.lit_struc2act_n_req_t[h]
			+ self.slow2act_n_req[h] + self.pass2act_n_req[h] - self.act_n_rel[h])	 # [Mg/ha]
			
			self.act_p[h] = max(0, ifthenelse(self.top_soil[h], self.surf_lit_met2act_p_req_t + self.surf_lit_struc2act_p_req_t, 0)\
			+ self.act_p[h] + self.lit_met2act_p_req_t[h] + self.lit_struc2act_p_req_t[h]
			+ self.slow2act_p_req[h] + self.pass2act_p_req[h] - self.act_p_rel[h])	 # [Mg/ha]

			self.slow_c[h] = max(0, ifthenelse(self.top_soil[h], self.surf_lit_struc2slow_c_t - self.erod_pix_slow_c[h] + self.slow_c_dep, 0)\
			+ self.slow_c[h] + self.lit_struc2slow_c_t[h] + self.act2slow_c[h]
			- self.slow2act_c[h] - self.slow2pass_c[h] - self.slow_resp_c[h])  # [Mg/ha]
			# self.slow_c_ws[h] = maptotal(self.slow_c[h]) / 10000. * self.pixelsize	 # [Mg]

			self.slow_n[h] = max(0, ifthenelse(self.top_soil[h], self.surf_lit_struc2slow_n_req_t, 0)\
			+ self.slow_n[h] + self.lit_struc2slow_n_req_t[h] + self.act2slow_n_req[h] - self.slow_n_rel[h])	# [Mg/ha]
			
			self.slow_p[h] = max(0, ifthenelse(self.top_soil[h], self.surf_lit_struc2slow_p_req_t, 0)\
			+ self.slow_p[h] + self.lit_struc2slow_p_req_t[h] + self.act2slow_p_req[h] - self.slow_p_rel[h])	# [Mg/ha]

			self.pass_c[h] = max(0, self.pass_c[h] + self.act2pass_c[h] + self.slow2pass_c[h]
			- self.pass2act_c[h] - self.pass_resp_c[h] - self.erod_pix_pass_c[h] + self.pass_c_dep)	 # [Mg/ha]
			
			self.pass_n[h] = max(0, self.pass_n[h] + self.act2pass_n_req[h] + self.slow2pass_n_req[h]
			- self.pass2act_n_rel[h])	 # [Mg/ha]
			
			self.pass_p[h] = max(0, self.pass_p[h] + self.act2pass_p_req[h] + self.slow2pass_p_req[h]
			- self.pass2act_p_rel[h])	 # [Mg/ha]
			
			# ------ All C pools summed up
			self.c_t[h] = max(0, ifthenelse(self.top_soil[h], self.surf_lit_c_t, 0)\
			+ self.lit_c_t[h]\
			+ self.act_c[h] + self.slow_c[h] + self.pass_c[h])	 # [Mg/ha]

			self.c_t1tss.sample(self.c_t[0])
			self.c_t2tss.sample(self.c_t[1])
			self.c_t3tss.sample(self.c_t[2])
			self.c_t4tss.sample(self.c_t[3])
			self.c_t5tss.sample(self.c_t[4])

			# ------ All N pools summed up
			self.n_t[h] = max(0, ifthenelse(self.top_soil[h], self.surf_lit_n_t, 0)\
			+ self.lit_n_t[h]\
			+ self.act_n[h] + self.slow_n[h] + self.pass_n[h])	 # [Mg/ha]


			# Update for SPAW routines
			self.som_prev[h] = self.som[h]
			self.som[h] = ifthenelse(pcror(self.thickness[h] == 0, self.bd[h] == 0), 0, self.c_t[h] / self.thickness[h] / self.bd[h] * 1.724)	# [Mg/ha] / cm / [Mg/ha] = [%]
			# self.report(self.som[h], "som{}_".format(h+1))
			self.co2_c_t[h] = ifthenelse(self.top_soil[h], self.surf_lit_met_resp_c_t + self.surf_lit_struc_resp2act_c_t + self.surf_lit_struc_resp2slow_c_t\
			+ self.burn_surf_met_c_t + self.burn_surf_struc_c_t, 0)\
			+ self.lit_met_resp_c_t[h] + self.lit_struc2act_resp_c_t[h] + self.lit_struc2slow_resp_c_t[h]\
			+ self.act_resp_c[h] + self.slow_resp_c[h] + self.pass_resp_c[h]	# [Mg/ha]

			# ------ N mineralisation / immobilisation, total  -----------------------------------------------------------------------------
			self.n_min_imm[h] = ifthenelse(self.top_soil[h], self.n_minimm1_t + self.n_minimm2_t + self.n_minimm3_t, 0)\
			+ self.n_minimm4_t[h] + self.n_minimm5_t[h] + self.n_minimm6_t[h]\
			+ self.act_n_minimm[h] + self.slow_n_minimm[h] + self.pass_n_minimm[h]	 # [Mg/ha]
			self.n_min_imm_cm[h] = self.n_min_imm_cm[h] + self.n_min_imm[h]
			# self.report(self.n_min_imm[h], "nmi{}_".format(h+1))
			# self.report(self.slow_n_minimm[h], "nmis{}_".format(h+1))

			# # ------ P mineralisation / immobilisation, total	 -----------------------------------------------------------------------------
			self.p_minimm[h] = ifthenelse(self.top_soil[h], self.p_minimm1_t + self.p_minimm2_t + self.p_minimm3_t, 0)\
			+ self.p_minimm4_t[h] + self.p_minimm5_t[h] + self.p_minimm6_t[h]\
			+ self.act_p_minimm[h] + self.slow_p_minimm[h] + self.pass_p_minimm[h]	 # [Mg/ha]
			# self.p_minimm[h] = ifthenelse(self.p_minimm[h] > 0, self.p_minimm[h] * (1 - self.P_SosrpCoeff), self.p_minimm[h])

			# ------ K mineralisation, total  ----------------------------------------------------------------------------------------------
			self.k_min[h] = self.K_M_1_T + self.k_min4_t[h]	 # [Mg/ha]
			
		# ------ Sum up over profile  ---------------------------------------------------------------------------------------------------------
			self.c_pr = max(0, self.c_pr + self.c_t[h])	# [Mg/ha]
		self.c_pr_ws = maptotal(self.c_pr) / 10000. * self.pixelsize	 # [Mg]
		self.rt_resp_c = self.rt_maintresp_t / 30. * 12	 # [MgC/ha/d] 12/30 = Conversion from [MgCH2O/ha/d]
		self.co2_c_pr = 0
		for h in range(self.n_hor):
			self.co2_c_pr = max(0, self.co2_c_pr + self.co2_c_t[h] + self.rt_resp_c)  # [Mg/ha]
		self.co2_c_pr_ws = maptotal(self.co2_c_pr) / 10000. * self.pixelsize	# [Mg]
		self.co2_c_pr_cm = self.co2_c_pr_cm + self.co2_c_pr	 # [Mg/ha]
		self.co2_c_pr_cm_ws = maptotal(self.co2_c_pr_cm) / 10000. * self.pixelsize	# [Mg]

		# §§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§
		# §§§§§§ EROSION §§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§
		# §§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§§
		# Entrainment coefficient from WaNuLCAS (Lusiana & v Noordwijk 1999) contains cohesion; unit [Mg soil / mm rain / ha]
# To do: Read entrainment coefficient from GUI (soil.lut)
		for h in range(self.n_hor):
			self.entrain_coeff[h] = ifthenelse(self.top_soil[h], scalar(26), 8)	 # [Mg soil / mm rain / ha] Entrainment coefficient, erosive force of flow in Wanulcas 0.002 [Mg soil mm - 1 m - 2]

# To do: cov_fac needs to be per hor, assuming that cover is partly flushed away with topsoil (separate litter and canopy cover)
		self.cov_fac = max(0, min(1, self.canopy_cover_t + self.weed_cov_t + self.cov_eff_lit_t\
		* (self.surf_lit_struc_c_t / 0.42 + self.surf_lit_met_c_t / 0.42 + self.standing_dead_DM_t)))	 # [] range 0 - 1.
		# Reduced impact of large amounts of water as with increasing water depth not all water is in contact with the soil surface
		self.contact_coeff = ifthenelse(self.runoff_ldd_mm_mins_cm == 0, 0, 1 / (0.05 * self.runoff_ldd_mm_mins_cm + 1))	 # [1/mm]

		# Dynamic plouhging effect on erodibility[h]
		self.plough_span_max = 30	 # [days]
		self.plough_span = ifthenelse(self.plough_event_t, self.plough_span_max, max(scalar(0), self.plough_span - 1))
		self.plough_erodibility = ifthenelse(self.plough_event_t, 0.25,\
		ifthenelse(self.plough_span > 0, max(self.plough_erodibility - 0.006, 0), scalar(0))) # [] 

		erodep_erosion_called = False
		for module in self.modules:
			# e_value = erosion_list.e_value
			# if callable(getattr(module, 'erodepErosion', None)) and self.non_spat_daily_rain >= e_value:
			# if callable(getattr(module, 'erodepErosion', None)) and self.non_spat_daily_rain >= 10:
			if callable(getattr(module, 'erodepErosion', None)) and non_spat_daily_rain >= 10:
			#if callable(getattr(module, 'erodepErosion', None)) and non_spat_daily_rain >= 0:
				module.erodepErosion(self)
				erodep_erosion_called = True
				print ("erodep called")
# To do: erodep auf hor umbauen
		if erodep_erosion_called:
			self.runoff_ldd_mm_mins_cm = self.get_module('erosionModule').landscape_runoff_mm	# [Mg/ha]
			self.runoff_ldd_m3 = self.runoff_ldd_mm_mins_cm * 0.001 * self.pixelsize / 86400.	 # [m^3/s/pixel]
			self.runoff_ldd_mm_days_cm = self.runoff_ldd_mm_days_cm + self.runoff_ldd_mm_mins_cm
			self.thickness_prev[h] = self.thickness[h]

			self.thickness[0] = self.get_module('erosionModule').tops_depth
			self.thickness[1] = self.get_module('erosionModule').subs_depth		
			self.soil_mass[0] = self.get_module('erosionModule').top_soil_mass
			self.soil_mass[1] = self.get_module('erosionModule').sub_soil_mass
			self.sand[0] = self.get_module('erosionModule').sand_sl1
			self.sand[1] = self.get_module('erosionModule').sand_sl2
			self.clay[0] = self.get_module('erosionModule').clay_sl1
			self.clay[1] = self.get_module('erosionModule').clay_sl2

			self.runon_depo_n = self.get_module('erosionModule').N_inf_runon
			self.runon_depo_p = self.get_module('erosionModule').P_inf_runon
			self.runon_depo_k = self.get_module('erosionModule').K_inf_runon

			#self.report(self.E_soil_mass_change_cum, "EMCh")

		else:
			# Transport capacity. All sediment deposits in pits. No transport without runoff. Unit: [Mg/m^3] * [L/m^2] * 10	 =	[Mg/ha]
			self.trans_cap_pr = ifthenelse(self.pit_cell, scalar(0), self.sed_conc_thresh * self.runoff_ldd_mm_mins_cm * 10)  # [Mg/ha]
			self.sed_load_pix_pr = 0
			self.soil_loss_pr = 0
			for h in range(self.n_hor):
				# cov_fac multiplier -0.05 leads to about linear decrease of erodibility[h]; increasing cov_fac to exponential decay
				# The terrestrial_t switch prevents erosion in lakes, but can also be used for testing scenarios without erosion
				self.erodibility[h] = ifthenelse(self.top_soil[h], 0.1 * ifthenelse(self.terrestrial_t,\
				max(0, 2.7 * sin(atan(self.Slope)) * (1 - self.cov_fac) * self.entrain_coeff[h]\
				* exp(-0.05 * self.cov_fac)) * (1 + self.plough_erodibility), 0), 0)  # [Mg/ha/mm runoff]
				# self.report(self.erodibility[h], "erd{}_".format(h+1))
				
				self.trans_cap[h] = self.trans_cap_pr - self.sed_load_pix_pr
				
				self.sed_load_pix[h] = min(self.trans_cap[h],\
				self.thickness[h] * self.bd[h] * 100 * self.contact_coeff * self.runoff_ldd_mm_mins_cm * self.erodibility[h])	# [Mg/ha/mm] * [mm]	  =	 [Mg/ha]
				self.sed_load_pix_pr = self.sed_load_pix_pr + self.sed_load_pix[h]
			# Sediment load and deposition at landscape level are limited to trans_cap (important also for NPK transport)
			self.sed_load_land = accucapacityflux(self.LDD, self.sed_load_pix_pr, self.trans_cap_pr)	# [Mg/ha]
			self.sed_load_land_cm = self.sed_load_land_cm + self.sed_load_land	# [Mg/ha]
			# self.report(self.sed_load_land_cm, "sedlc")
			# ------ Deposition	----------------------------------------------------------------------------------------------------
			self.dep_land = ifthen(self.AreaMap, accucapacitystate(self.LDD, self.sed_load_pix_pr, self.trans_cap_pr))	 # [Mg/ha]
			self.sed_conc = ifthenelse(self.runoff_ldd_mm_mins_cm == 0, 0, min(self.sed_conc_thresh, 0.1 * self.sed_load_land / self.runoff_ldd_mm_mins_cm))	# [Mg/ha]/[L/m^2] = [Mg/m^3]
			self.dep_land_run_on = self.runon_ldd_mm_mins_cm * self.sed_conc * 10	# [L/m^2] * [Mg/m^3] * 10  =  [Mg/ha]
			# In lakes deposition will be evenly distributed over all lake bottoms; so every lake must have a separate LU identifier!
			self.depo = ifthenelse(self.Lakes == 1, areaaverage(self.dep_land + self.dep_land_run_on, self.LandCover),
			self.dep_land + self.dep_land_run_on)	# [Mg/ha]
			self.depo_cm = self.depo + self.depo_cm
			self.depo_cm_ws = maptotal(self.depo_cm)
	
			# Balance check erosion - deposition (should be => 0)
			check_erodepo_bal = maptotal(self.sed_load_land - self.depo)
			# self.report(check_erodepo_bal, "edb")
	
			# ------ Mass balance  -----------------------------------------------------------------------------------------------------
			self.sed_av_n_land_pr = 0
			self.sed_av_p_land_pr = 0
			self.sed_av_k_land_pr = 0
			for h in range(self.n_hor):
				# Positive value indicates loss, negative deposition
				self.soil_loss[h] = (self.sed_load_pix[h] - self.depo) / (self.bd[h] * 100.)	# [cm]
				# self.report(self.soil_loss[h], "sls{}_".format(h+1))
				self.soil_loss_pr = self.soil_loss_pr + self.soil_loss[h]	 # [cm]
				self.soil_loss_cm = self.soil_loss_cm + self.soil_loss_pr
				self.soil_loss_ws = maptotal(self.soil_loss_pr)

				self.thickness_prev[h] = self.thickness[h]
				self.thickness[h] = self.thickness_after_erosion[h]	 # [cm]
				# self.report(self.thickness[h], "thck{}_".format(h+1))
				# Remaining topsoil depth once erosion has been considered
				self.thickness_after_erosion[h] = ifthenelse(self.top_soil[h], max(0, self.thickness[h] - self.soil_loss[h]),\
				max(0, self.thickness[h] - max(0, self.soil_loss[h] - self.lower_bound[h])))	# [cm]
				# Update of topsoil property:
				if h == 0:
					self.top_soil[h] = boolean(ifthenelse(self.thickness[h] > 0, scalar(1), 0))
				else:
					self.top_soil[h] = boolean(ifthenelse(self.thickness[h-1] > 0, scalar(0), 1))
			
				# ------ N translocation  ---------------------------------------------------------------------------------------------------------
				# In the following we use thickness[h], not thickness_after_erosion[h], because NPK_Soil_Av_Top refer to the previous time step
				# N concentration in topsoil; unit [Mg/ha]/[cm]/[Mg/m^3] * 0.01 = [Mg/Mg]
				self.n_soil_av_conc[h] = ifthenelse(pcrand(self.thickness[h] > 0, self.bd[h] > 0),\
				self.n_soil_av[h] / self.thickness[h] / self.bd[h] * 0.01, 0)	 # [Mg/Mg]
				# N loss by erosion per pixel; unit [Mg/ha] [Mg/Mg] = [Mg/ha]
				self.sed_av_n_pix[h] = self.sed_load_pix[h] * self.n_soil_av_conc[h]	 # [Mg/ha] 
				self.sed_av_n_land[h] = accuflux(self.LDD, self.sed_av_n_pix[h])  # [Mg/ha] N in Runoff_Land
				self.sed_av_n_land_pr = self.sed_av_n_land_pr + self.sed_av_n_land[h]
		
				# ------ P translocation  ---------------------------------------------------------------------------------------------------------
				self.p_soil_av_conc[h] = ifthenelse(pcrand(self.thickness[h] > 0, self.bd[h] > 0),
				self.p_soil_av[h] / self.thickness[h] / self.bd[h] * 0.01, 0)  # [Mg/Mg]
				self.sed_av_p_pix[h] = self.sed_load_pix[h] * self.p_soil_av_conc[h]	 # [Mg/ha]
				self.sed_av_p_land[h] = accuflux(self.LDD, self.sed_av_p_pix[h])  # [Mg/ha]
				self.sed_av_p_land_pr = self.sed_av_p_land_pr + self.sed_av_p_land[h]
				
				# ------ K translocation  ---------------------------------------------------------------------------------------------------------
				self.k_soil_av_conc[h] = ifthenelse(pcrand(self.thickness[h] > 0, self.bd[h] > 0),
				self.k_soil_av[h] / self.thickness[h] / self.bd[h] * 0.01, 0)  # [Mg/Mg]
				self.sed_av_k_pix[h] = self.sed_load_pix[h] * self.k_soil_av_conc[h]	 # [Mg/ha]
				self.sed_av_k_land[h] = accuflux(self.LDD, self.sed_av_k_pix[h])  # [Mg/ha]
				self.sed_av_k_land_pr = self.sed_av_k_land_pr + self.sed_av_k_land[h]

			# NPK concentration in run-off; unit [Mg/ha] / [mm] * 0.1 = [Mg/m^3]
			self.runoff_n_conc = ifthenelse(self.runoff_ldd_mm_mins_cm == 0, 0, 0.1 * self.sed_av_n_land_pr / self.runoff_ldd_mm_mins_cm)	# [Mg/m^3]
			self.runoff_p_conc = ifthenelse(self.runoff_ldd_mm_mins_cm == 0, 0, 0.1 * self.sed_av_p_land[h] / self.runoff_ldd_mm_mins_cm)	# [Mg/m^3] 
			self.runoff_k_conc = ifthenelse(self.runoff_ldd_mm_mins_cm == 0, 0, 0.1 * self.sed_av_k_land[h] / self.runoff_ldd_mm_mins_cm)	# [Mg/m^3]
			# Deposited NPK from run-off; unit [mm] * [Mg/m^3] * 10 = [Mg/ha]
			self.runon_depo_n = self.runon_ldd_mm_mins_cm * self.runoff_n_conc * 10 # [Mg/ha]
			self.runon_depo_p = self.runon_ldd_mm_mins_cm * self.runoff_p_conc * 10	 # [Mg/ha]
			self.runon_depo_k = self.runon_ldd_mm_mins_cm * self.runoff_k_conc * 10	 # [Mg/ha]

		if erodep_erosion_called:
			self.surf_lit_met_c_t = self.get_module('erosionModule').surf_lm_C	 # [Mg/ha]
			self.surf_lit_met_n_t = self.get_module('erosionModule').surf_lm_N
			self.SurfLitterMetab_P_T = self.get_module('erosionModule').surf_lm_P
			
			self.surf_lit_struc_c_t = self.get_module('erosionModule').surf_ls_C
			self.SurfLitterStruc_N_T = self.get_module('erosionModule').surf_ls_N
			self.SurfLitterStruc_P_T = self.get_module('erosionModule').surf_ls_P
			
			self.lit_met_c_t[h] = ifthenelse(self.top_soil[h], self.get_module('erosionModule').soil_lm_C_top, self.lit_met_c_t[h])	 # [Mg/ha]
			self.lit_met_n_t[h] = ifthenelse(self.top_soil[h], self.get_module('erosionModule').soil_lm_N_top, self.lit_met_n_t[h])	 # [Mg/ha]
			self.lit_met_p_t[h] = ifthenelse(self.top_soil[h], self.get_module('erosionModule').soil_lm_P_top, self.lit_met_p_t[h])	 # [Mg/ha]
	
			self.lit_struc_c_t[h] = ifthenelse(self.top_soil[h], self.get_module('erosionModule').soil_ls_C_top, self.lit_struc_c_t[h])   # [Mg/ha]
			self.lit_struc_n_t[h] = ifthenelse(self.top_soil[h], self.get_module('erosionModule').soil_ls_N_top, self.lit_struc_n_t[h])	  # [Mg/ha]
			self.lit_struc_p_t[h] = ifthenelse(self.top_soil[h], self.get_module('erosionModule').soil_ls_P_top, self.lit_struc_p_t[h])	  # [Mg/ha]
		   
			self.lit_met_c_t[1] = self.get_module('erosionModule').soil_lm_C_sub	  # [Mg/ha]
			self.lit_met_n_t[1] = self.get_module('erosionModule').soil_lm_N_sub	 # [Mg/ha]
			self.lit_met_p_t[1] = self.get_module('erosionModule').soil_lm_P_sub	 # [Mg/ha]
	
			self.lit_struc_c_t[1] = self.get_module('erosionModule').soil_ls_C_sub	  # [Mg/ha]
			self.lit_struc_n_t[1] = self.get_module('erosionModule').soil_ls_N_sub	  # [Mg/ha]
			self.lit_struc_p_t[1] = self.get_module('erosionModule').soil_ls_P_sub	  # [Mg/ha]
	 
			self.act_c[h] = ifthenelse(self.top_soil[h], self.get_module('erosionModule').act_C_top, self.act_c[h])	   # [Mg/ha]
			self.slow_c[h] = ifthenelse(self.top_soil[h], self.get_module('erosionModule').slow_C_top, self.slow_c[h]) # [Mg/ha]
			self.pass_c[h] = ifthenelse(self.top_soil[h], self.get_module('erosionModule').pass_C_top, self.pass_c[h]) # [Mg/ha]
			
			self.act_n[h] = ifthenelse(self.top_soil[h], self.get_module('erosionModule').act_N_top, self.act_n[h])    # [Mg/ha]
			self.slow_n[h] = ifthenelse(self.top_soil[h], self.get_module('erosionModule').slow_N_top, self.slow_n[h]) # [Mg/ha]
			self.pass_n[h] = ifthenelse(self.top_soil[h], self.get_module('erosionModule').pass_N_top, self.pass_n[h]) # [Mg/ha]
	
			self.act_p[h] = ifthenelse(self.top_soil[h], self.get_module('erosionModule').act_P_top, self.act_p[h])    # [Mg/ha]
			self.slow_p[h] = ifthenelse(self.top_soil[h], self.get_module('erosionModule').slow_P_top, self.slow_p[h]) # [Mg/ha]
			self.pass_p[h] = ifthenelse(self.top_soil[h], self.get_module('erosionModule').pass_P_top, self.pass_p[h]) # [Mg/ha]
	
			self.act_c[1] = self.get_module('erosionModule').act_C_sub	 # [Mg/ha]
			self.slow_c[1] = self.get_module('erosionModule').slow_C_sub # [Mg/ha]
			self.pass_c[1] = self.get_module('erosionModule').pass_C_sub # [Mg/ha]
	
			self.act_n[1] = self.get_module('erosionModule').act_N_sub   # [Mg/ha]
			self.slow_n[1] = self.get_module('erosionModule').slow_N_sub # [Mg/ha]
			self.pass_n[1] = self.get_module('erosionModule').pass_N_sub # [Mg/ha]
	
			self.act_p[1] = self.get_module('erosionModule').act_P_sub   # [Mg/ha]
			self.slow_p[1] = self.get_module('erosionModule').slow_P_sub # [Mg/ha]
			self.pass_p[1] = self.get_module('erosionModule').pass_P_sub # [Mg/ha]

		else:
			self.erod_pix_act_c_pr = 0
			self.erod_pix_slow_c_pr = 0
			self.erod_pix_pass_c_pr = 0
			for h in range(self.n_hor):
				# ------ Active C  ----------------------------------------------------------------------------------------------------------------
				self.act_c_conc[h] = ifthenelse(self.soil_mass[h] == 0, 0, self.act_c[h] / self.soil_mass[h])	 # [Mg/Mg soil]
				self.erod_pix_act_c[h] = self.sed_load_pix[h] * self.act_c_conc[h]	 # [Mg/ha] * [Mg/Mg] = [Mg/ha]
				self.erod_pix_act_c_pr = self.erod_pix_act_c_pr + self.erod_pix_act_c[h]
				self.sed_land_act_c = accuflux(self.LDD, self.erod_pix_act_c_pr)	# [Mg/ha]
				self.sed_land_act_c_conc = ifthenelse(self.sed_load_land == 0, 0, self.sed_land_act_c / self.sed_load_land)	 # [Mg/Mg]
				self.act_c_dep = self.depo * self.sed_land_act_c_conc	# [Mg/ha]
		
				# ------ Slow C		---------------------------------------------------------------------------------------------------------------
				self.slow_c_conc[h] = ifthenelse(self.soil_mass[h] == 0, 0, self.slow_c[h] / self.soil_mass[h])	 # [Mg/Mg soil]
				self.erod_pix_slow_c[h] = self.sed_load_pix[h] * self.slow_c_conc[h]	 # [Mg/ha] * [Mg/Mg] = [Mg/ha]
				self.erod_pix_slow_c_pr = self.erod_pix_slow_c_pr + self.erod_pix_slow_c[h]
				self.sed_land_slow_c = accuflux(self.LDD, self.erod_pix_slow_c_pr)	# [Mg/ha]
				self.sed_land_slow_c_conc = ifthenelse(self.sed_load_land == 0, 0, self.sed_land_slow_c / self.sed_load_land)  # [Mg/Mg]
				self.slow_c_dep = self.depo * self.sed_land_slow_c_conc	 # [Mg/ha]
		
				# ------ Passive C	  -------------------------------------------------------------------------------------------------------------
				self.pass_c_conc[h] = ifthenelse(self.soil_mass[h] == 0, 0, self.pass_c[h] / self.soil_mass[h])	 # [Mg/Mg soil]
				self.erod_pix_pass_c[h] = self.sed_load_pix[h] * self.pass_c_conc[h]	# [Mg/Mg] * [Mg/ha] = [Mg/ha]
				self.erod_pix_pass_c_pr = self.erod_pix_pass_c_pr + self.erod_pix_pass_c[h]
				self.sed_land_pass_c = accuflux(self.LDD, self.erod_pix_pass_c_pr)	# [Mg/ha]
				self.sed_land_pass_c_conc = ifthenelse(self.sed_load_land == 0, 0, self.sed_land_pass_c / self.sed_load_land)	 # [Mg/Mg]
				self.pass_c_dep = self.depo * self.sed_land_pass_c_conc	 # [Mg/ha]
		
				self.erod_c = self.erod_pix_act_c[h] + self.erod_pix_slow_c[h] + self.erod_pix_pass_c[h]	# [Mg/ha]
				# self.report(self.erod_c, "erodc")

		# ------ Reports from the GUI  --------------------------------------------------------------------------------------------------------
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

		if 'SensitivityRun' in self.dict_args:
			if self.dict_args['SensitivityRun'] == True:
				self.call_back_function(str("Variation: " + str(self.currentSampleNumber()) + " of " + str(self.nrSamples()) + " step: " + str(self.currentTimeStep()) + " of " + str(self.nrTimeSteps()) + current_time_step))
				self.call_back_function(time_string)
			else:
				# self.call_back_function(str("End of step: " + str(self.currentTimeStep()) + " of " + str(self.nrTimeSteps()) + current_time_step))
				self.call_back_function(time_string)
		for module in self.modules:
			if callable(getattr(module, 'PaddockSelection', None)):
				module.PaddockSelection(self, LC)
			if callable(getattr(module, 'SumUpFaecesUrine', None)):
				module.SumUpFaecesUrine(self)

	def debug_maps(self, _locals):
		a_dict = {}
		a_global_dict = {}
		a_local_dict = {}
		for key, value in self.__dict__.items():
			if isinstance(value, pcraster._pcraster.Field):
				a_global_dict[key] = value

		for key, value in _locals.items():
			if isinstance(value, pcraster._pcraster.Field):
				a_local_dict[key] = value

		counter = 0
		te = []
		a_dict.update(a_global_dict)
		a_dict.update(a_local_dict)
		for key, value in _locals.items():
			if isinstance(value, pcraster._pcraster.Field):
				te.append(key)
				counter += 1
				print("{0}, {1}".format(key, counter))

		if len(te) != 0:
			print(te)
		if self.currentTimeStep() == 1 or self.currentTimeStep() == 10:
			if self.currentTimeStep() == 1:
				if os.path.exists("./_Debug"):
					shutil.rmtree("./_Debug")
				if not os.path.exists("./_Debug"):
					os.mkdir("./_Debug")
				file_name = "./_Debug/1-AreaMap_NaN_Bool.map"
				self.area_num_as_nan = np.isnan(pcr2numpy(self.scalar_map, np.nan))
				report(numpy2pcr(Scalar, self.area_num_as_nan, 0), file_name)

			n = np.isnan(pcr2numpy(self.scalar_map, np.nan))
			n[0, 0] = n[0, 1] = n[1, 0]
			n[int(n.shape[0] / 2), int(n.shape[1] / 2)] = not n[int(n.shape[0] / 2), int(n.shape[1] / 2)]  # = not n[int(n.shape[0] / 2), int(n.shape[1] / 2)]
			self.TEST_VARIABLE = numpy2pcr(Scalar, n, 1)
		else:
			self.TEST_VARIABLE = None

#		   pcr_as_numpy()
		s = time.time()
		counter = 0
#		   for i, j in zip(self._Field_members.items(), a_dict.items()):
#			   if i == j:
#				   counter+=1

		area_map_has_error, false_map_file_name = self.checkForMissingValues(self.area_num_as_nan, a_dict)

		if self.IntercropModuleOn == 1 and area_map_has_error:
			LC_IC_bool_as_nan = np.isnan(pcr2numpy(self.intercropped_plot, np.nan))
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
		check_inside = True
		check_outside = False

		counter = 0
		file_name = ""
		validate_false_map = False
		for name, vtmp in self._Field_members.items():
			if name in a_dict:
				# if name == 'N_LeachLatInTop_Cum':
				#	abc = 123

				if name == 'LDD_Endpoints':
					abc = 123
				
				a_map = a_dict[name]

				# skip non-spatial maps
							   
				if not a_map.isSpatial():
					continue

				# convert to a numpy array map_nans which
				# will have True for nan and False for non-nan
				map_array = pcr2numpy(a_map, np.nan)
				#map_array[0, 0] = map_array[0, 1] = map_array[1, 0]
				map_nans = np.isnan(map_array)

				if not np.any(map_nans):
					continue

				#map_nans[0, 0] = map_nans[0, 1] = map_nans[1, 0]

				# area_num_as_nan is a boolean map, with True as the outside area,
				# and False as the inside area

				arr_compare_outside = np.logical_and(area_num_as_nan, np.invert(map_nans))
				wrong_outside_count = np.count_nonzero(arr_compare_outside)

				arr_compare_inside = np.logical_and(np.invert(area_num_as_nan), map_nans)
				wrong_inside_count = np.count_nonzero(arr_compare_inside)

				if (check_outside and wrong_outside_count > 0) or (check_inside and wrong_inside_count > 0):
					counter += 1
					file_name = "./_Debug/TS_{0}_chronological_sequence_{1}_{2}.map".format(self.currentTimeStep(), str(counter).rjust(4,'0'), name)
					file_name_test = "./_Debug/TS_{0}_chronological_sequence_{1}_{2}_original.map".format(self.currentTimeStep(), str(counter).rjust(4,'0'), name)
	#				   report(numpy2pcr(Scalar, map_nans, 0), file_name)
					report(a_map, file_name_test)
					if "TEST_VARIABLE" in name:
						continue

					validate_false_map = True  # only output maps for steps up until the error condition
					break
			else:
				if name != "TEST_VARIABLE":
					print("Note: Map '" + name + "' not in locals but in self._Field_members")

		return (validate_false_map, file_name)
	def time_calculation(self):
		self.endTime = time.time()
		# <>
		if len(self.elapsedTimeStepTime) > 35:
			self.elapsedTimeStepTime.pop()

		self.elapsedTimeStepTime.appendleft(self.endTime - self.startTimeTimeStep)

#		   self.elapsedTimeStepTime = self.endTime -	 self.startTimeTimeStep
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
		if 'SensitivityRun' in self.dict_args:
			sensitivityRun = self.dict_args['SensitivityRun']

		folder = ""
		if sensitivityRun:
			if "analyse_name" in self.dict_args:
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

			# tmp_dest ist der umbenannte alte Ordner falls es ihn schon gibt Umbennen und dann loeschen ist oft besser falls das loeschen fehlschlaegt. Umbennnen geht meistens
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
	mapPath = "/home/carsten/Desktop/carsten_exp_LaDanta/s1/maps"
	path_to_sceanrio = os.path.normpath(mapPath)
	if os.path.exists(path_to_sceanrio):
		os.chdir(path_to_sceanrio)

	d = get_stand_alone_parameter(path_to_sceanrio)
#	   d["End="] = 1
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



#	   dynModelFw.run()
	stand_alone_callback("Ende")

if __name__ == "__main__":
	# Falls nicht aus dem Map-Ordner gestartet wird
	# muss der Pfad zu einem Szenario Map Ordner angegeben werden
	if False:
		cProfile.run("start_all()", "profile_run_lucia_master")
		import pstats
		p = pstats.Stats('profile_run_lucia_master')
		p.sort_stats('time').print_stats(40)
	else:
		start_all()
	print("")
