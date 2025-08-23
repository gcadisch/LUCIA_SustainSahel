#!/usr/bin/env python
# -*- coding: utf-8 -*-

# C. Marohn, I. Chukwumah, R. Schaufelberger 2011-13
# Version added to Mercurial on August 27th, 2015
# Av_Loans changed into credit_line per HH, not per plot anymore
# based on Choice070114_CM, synced up with Choice210314_RS.py and Choice241014_RS_IC.py
# Changes 200315: avc0, fixcost and avloans are now hh-specific (replaced self.Area with new parameter self.Household_ID_scal)

from pcraster import *
from pcraster.framework import *
import numpy as np
import time
import datetime
import pprint, pickle
import random  # import python - random packet for gauss distribution (initial cash)
import xml.dom.minidom as xml_dom
from pcraster.operations import areaarea, ifthenelse, mapmaximum

# Switch off randomisation setting second term in bracket to zero:
# Av_cash_random = ifthenelse(self.Household_ID > 0, random.gauss(Av_cash_ini, 0), scalar(0))
# Get random spread:
# Av_cash_random = ifthenelse(self.Household_ID > 0, random.gauss(Av_cash_ini, 1000), scalar(0))
# Runtime restriction: Max number of years to run = number of lines in general.lut

from collections import OrderedDict

CONST_YEAR = 365

setglobaloption("unittrue")
setglobaloption("matrixtable")
setglobaloption("diagonal")

class Choice(DynamicModel, MonteCarloModel):
	def __init__(self, cloneMap, call_back_function, call_back_time_steps, **my_args_Lupy):
		DynamicModel.__init__(self)
		MonteCarloModel.__init__(self)

		#################################################################
		# Switch for map validation: Missing values in the first variable will
		# stop the model and indicate in maps/_Debug/ where the mv occurred;
		# Position of this switch must be right after  MonteCarloModel call
		# Choice model contains intended missing values (pixels that are not selected for cropping)

		self.debug_mode = False
		if self.debug_mode:
			self._Field_members = OrderedDict()
		
		#setclone(cloneMap)
		self.myCloneMap = cloneMap
		pcraster.setclone(self.myCloneMap.encode("utf-8"))
		
		self._cancel_this_run = False
		self.call_back_function =  call_back_function
		self.call_back_time_steps = call_back_time_steps
		self.dict_args = my_args_Lupy
	
		self.init_output_flag = True
		self.runTimeLucia = int(self.my_to_int("End="))
		
		if 'coupling_sequence' in self.dict_args:
			try:
				self.dataExchangeDay = int(self.dict_args['coupling_sequence'])
			except ValueError:
				self.dataExchangeDay = 365
				
				
		self.call_back_function("__INITAL__ OK...")
		
	## GUIReport beginning ##################
	def getCurrentOutputPath(self):
		cd = "."
		if not os.path.exists(cd):
			os.mkdir(cd)
		return cd
	
	def handle_report(self, gui_report, locals_from_caller):

		if gui_report.getAttribute("T") == "True":
			self.add_total_output(gui_report, locals_from_caller)

		if gui_report.getAttribute("TP") == "True":
			self.add_test_point_output(gui_report, locals_from_caller)

		if gui_report.getAttribute("Y") == "True":
			self.add_map_output(gui_report, locals_from_caller, self.yearly_output_list, "Y")

		if gui_report.getAttribute("D") == "True":
			self.add_map_output(gui_report, locals_from_caller, self.daily_output_list, "D")

		if gui_report.getAttribute("EROSION") == "True":
			self.add_map_output(gui_report, locals_from_caller, self.erosion_output_list, "E")


	## ADD functions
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
			except AttributeError:
				x = None
				self.call_back_function("Error unpack Output-Var-Name {0}".format(para_name))
		return x

	## GENERATE Functions ###################################
	def generate_map_outputs(self, output_list, locals_from_caller):
		#if not os.path.exists("./1"):
		# os.mkdir("./1")
		for i in output_list:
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
		#if not os.path.exists("./1"):
		#	 os.mkdir("./1")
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
	def init_outputs(self, locals_from_caller):
		self.yearly_output_list = []
		self.daily_output_list = []
		self.erosion_output_list = []
		self.testpoint_output_list = []
		self.total_output_list = []

		xml_file = os.path.join(os.getcwd(), "GUIReportChoice.xml")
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

	## GUIReport end
	def isMPMAS(self, print_it=False):
		ret = False
		model_name = ""
		if 'ModelName' in self.dict_args:
			model_name = self.dict_args['ModelName']
			if self.dict_args['ModelName'] == 'MPMAS' or self.dict_args['ModelName'] == 'Choice':
				ret = True
		if print_it:
			self.call_back_function("Coupled Model {}  {}".format(ret, model_name))
		return ret

	def __setattr__(self, name, value):
		object.__setattr__(self, name, value)
		if isinstance(value, pcraster._pcraster.Field):
			if self.debug_mode:
				self._Field_members[name] = value
	
	# --- Land Suitability (yes/no)---------------------------------------------------------
	def Suit_crop(self, LC_index):
		# function will be used later in a loop, LC_index counts from 1 to the max. land use ID--> Look up table is read line by line
		self.Select_LU = lookupscalar(self.Choice_LU_LUT, 13, LC_index)  # [] -1 if LU not to be selected for Choice (e.g. Lake) and 1 if it can be grown
		Elev_min = lookupscalar(self.SuitLUT, 1, LC_index)  # [m a.s.l.] FAO Ecocrop
		Elev_max = lookupscalar(self.SuitLUT, 2, LC_index)
		Slope_max = lookupscalar(self.SuitLUT, 3, LC_index)
		Soildepth_min = lookupscalar(self.SuitLUT, 4, LC_index)
		SandSub_max = lookupscalar(self.SuitLUT, 5, LC_index)
		ClaySub_max = lookupscalar(self.SuitLUT, 6, LC_index)
		CorgTop_min = lookupscalar(self.SuitLUT, 7, LC_index)  # [%]
		Staple_main = lookupscalar(self.Choice_LU_LUT, 16, LC_index)  # [] if main staple crop: 1
		# Fallow = lookupscalar(self.Choice_LU_LUT, 18, LC_index)  # [] if fallow: 1
		self.SuitElev = ifthenelse(pcrand(self.DEM >= Elev_min, self.DEM <= Elev_max), boolean(1), 0)
		self.SuitSlope = self.Slopes <= Slope_max
		self.SuitSand = self.SandSub <= SandSub_max
		self.SuitClay = self.ClaySub <= ClaySub_max
		self.SuitSDepth = self.SoilDepth >= Soildepth_min
		self.SuitCorg = self.Corg_Top >= CorgTop_min
		self.Suit = scalar(self.SuitElev & self.SuitSlope & self.SuitSDepth & self.SuitSand & self.SuitClay & self.SuitCorg)
		# self.Suit_Sel = ifthenelse(pcrand(self.Select_LU == 1, pcrand(Fallow == 0, self.Suit == 1)), boolean(1), self.Suit_Sel)	# needed to give plotIDs only to plots where its possible to plant any of the crops (not fallow), otherwise plots will be selected, where none of the crops is suitable
		self.Suit_Sel = ifthenelse(pcrand(self.Select_LU == 1, self.Suit == 1), boolean(1), 0)  # needed to give plotIDs only to plots where its possible to plant any of the crops (not fallow), otherwise plots will be selected, where none of the crops is suitable
		# self.report(self.Suit_Sel, "suitsel")
# Braucht man dies noch im loop? Oder reicht self.Staple unten?		
		self.Staple_main_bool = boolean(self.AreaScal * 0)
		# --- Identify main staple crop---------------------------------------------------------
		if Staple_main == 1:
			# Staple_main kommt aus lut, hier wird die entsprechende LC-Nummer dem main staple crop zugeordnet
			self.StapleCropID = ordinal(ifthenelse(self.LandCover != 0, ordinal(LC_index), 0))
			# self.report(self.StapleCropID, "stapleID")	# OK
			self.Staple_main_bool = boolean(lookupscalar(self.Choice_LU_LUT, 16, self.LandCover))  # [] where does staple crop grow now
			# Hier wird die entsprechende suitability Karte der main staple crop zugeordnet
			self.Suit_Staple = self.Suit
			# print("Staple crop: %d" % LC_index)   # OK
			
	def my_to_int(self, key_string):
		if key_string in self.dict_args:
			return int(self.dict_args[key_string])
		else:
			self.call_back_function("{0} is not in export dict".format(key_string))
			return -1
		
		
	def my_to_string(self, key_string):
		if key_string in self.dict_args:
			return str(self.dict_args[key_string]).encode("utf-8")
		else:
			self.call_back_function("{0} is not in export dict".format(key_string))
			return "NO"

	def initial_values_from_gui(self):        
		# ------ Maps ------------------------------------------------------------------	        
		# shouldn't this be a boolean?
		self.Area 		= scalar(self.my_to_string("AreaMap="))
		self.AreaScal 	= scalar(self.my_to_string("AreaMap="))

		self.Soils 		= (self.my_to_string("SoilUnit="))
		self.LandCover 	= ordinal(self.my_to_string("LandCover="))
		# self.LandCover = ordinal(self.LandCover)  # *** from LUCIA
		self.DEM 		= (self.my_to_string("DEM="))	# elevation model
		self.LDD 		= (self.my_to_string("LDD="))	# local drain direction map
		# self.Outflow =      (self.my_to_string("OUTFLOW="))   #("outflow.map")            ### ?ndern
		self.Lakes 		= (self.my_to_string("Lakes="))	# water bodies (boolean)
		self.Subsistence_land_pot = self.Area
		self.Roads = (self.my_to_string("RoadMap="))

	def initLookupTables(self):	        
		# --- Look-up tables -------------------------------------------------------------
		self.SuitLUT = ("suit.lut")  # Land suitability for crops, per LU
		self.Choice_LU_LUT = ("choice.lut")  # Land use based choice parameters, per LU
		self.Choice_HH_LUT = ("households.lut")  # household based data, if households differ, per HH
		self.Plot_Q_Weight_LUT = ("plotqweight.lut")  # weighting factors for subsistence and choice plots, per LU
		self.GeneralLUT = ("general.lut")  # general inputs and population related data, per year
		self.SoilLUT = ("soil.lut")

	def generateCrossCouplingMapName(self, map_name):
		# a pcraster map is in 8.3 format.
		# 8 char for the file name and 3 for the suffix
		# extra chars of the file name can be time steps values as well. So I need to calculate the suffix length
		if len(map_name) < 1 or len(map_name)> 8:
			return "MAP_NAME_ERROR"
			
		if self.currentTimeStep() == 0:
			suffix = self.dataExchangeDay
		else:
			suffix = (int((self.currentTimeStep() - 1 )) * CONST_YEAR) + self.dataExchangeDay
			

		self.call_back_function("timePostFix {} ".format(suffix))
		fillup_count = 8 + 3 - len(map_name)
		suffix = '{}'.format(suffix).rjust(fillup_count, '0')
		l = list(suffix)
		l.insert(-3, '.')
		suffix = ''.join(l)
		
		_map_name =  os.path.join('1', '{}{}'.format(map_name,  suffix))
		
		self.call_back_function("MapName generated: {}".format(os.path.join(os.getcwd(), _map_name)))
		if not os.path.exists(os.path.join(os.getcwd(), _map_name)):
			self.call_back_function("Map not found !!!  {}".format(_map_name))
			_map_name = "standalone_yields.map"
			self.call_back_function("I will try this default map:  {}".format(_map_name))
		
		
		return _map_name
			
	def initial(self):
		self.call_back_function("initial START ...")
		self.initial_values_from_gui()
		self.initLookupTables()
		
		self.call_back_time_steps(timeStep=self.currentTimeStep(), nrTimeSteps=self.nrTimeSteps(), choiceModel=self, SecondCrop=True)
				
		self.Year = 1
		Streamorders = streamorder(self.LDD)
		# self.report(Streamorders, "streamo")	#	 groesster Fluss = groesste streamorder
		

		self.Slopes = slope(self.DEM)
		# self.report(self.Slopes, "slopes")
		self.SandSub = lookupscalar(self.SoilLUT, 8, self.Soils)
		# self.report(self.SandSub, "sandsub")
		self.ClaySub = lookupscalar(self.SoilLUT, 10, self.Soils)
		# self.report(self.ClaySub, "claysub")
		self.Corg_Top = lookupscalar(self.SoilLUT, 11, self.Soils)
		# self.report(self.Corg_Top, "corgtop")

		# ----------------------------------------------------------------------------------
		# --- self.General data ------------------------------------------------------------------
		# ----------------------------------------------------------------------------------
		self.Cell_area = cellarea() * self.Area
		# self.report(self.Cell_area, "cellarea")
		# The following lut entries in general.lut can be made dynamic by moving them into the dynamic section
		# --- self.Population ---------------------------------------------------------------
		
		self.Population_new = scalar(0) * self.Area
		# self.Population_prev = self.Population
		self.Households_new = scalar(0) * self.Area
		self.Persons_household = lookupscalar(self.GeneralLUT, 7, self.Year)  # [persons] Average number of persons per household, irrespective of age, sex etc
		# self.Households_total = max(lookupscalar(self.Choice_HH_LUT, 1, self.Area))
		HH_list = np.genfromtxt(r'households.lut', dtype=int, skip_header=True, usecols=1)
		HH_list_max = np.nanmax(HH_list)
		print(HH_list_max)
		self.Households_total = HH_list_max * self.AreaScal
		# self.report(self.Households_total, "hhtot")
		self.Population = self.Households_total * self.Persons_household
		self.report(self.Population, "pop")
		# self.Households_total = roundup(self.Population / self.Persons_household)  # [ ] # Number of households, non-spatial
		Navigable_Stream_Order = min(ordinal(lookupscalar(self.GeneralLUT, 15, self.Year)), mapmaximum(Streamorders))
		# self.report(Navigable_Stream_Order, "nav_str")
		self.Streams = ifthenelse(streamorder(self.LDD) == Navigable_Stream_Order, boolean(1), 0)
		# self.report(self.Streams, "streams")
		Resi_switch = lookupscalar(self.Choice_LU_LUT, 15, self.LandCover)  # Residential area? lookupboolean funktioniert hier nicht, waere eigentlich korrekt
		# self.report(Resi_switch, "resiswit")
		self.Residential = ifthenelse(Resi_switch == 1, boolean(1), 0)
		# self.report(self.Residential, "resi")
		totResiArea = maptotal(scalar(self.Residential))
		if totResiArea == 0:
			print("Please specify residential areas in your land cover map, otherwise the model will not work correctly")
		Residential_distri = uniform(self.Residential)
		# self.report(Residential_distri, "residist")
		self.Residential_ord = ifthenelse(self.Residential == 1, order(Residential_distri), 0)
		# self.report(self.Residential_ord, "resiord")
		# self.Residential_ord = ifthenelse(self.Year == 1, ifthenelse(self.Residential == 1, order(Residential_distri), 0), "resiord.map")
		self.Household_ID = ordinal(ifthenelse(self.Residential_ord <= self.Households_total, self.Residential_ord, 0))
		self.Household_ID_scal = scalar(self.Household_ID)
		# self.report(self.Household_ID_scal, "hh_id")
		max_HH_ID = scalar(mapmaximum(self.Household_ID))
		# self.report(max_HH_ID, "maxhh")
		# --- Financial --------------------------------------------------------------------------
		# Switch for individual random or homogeneous cash initialisation from lut
		
		### MÖGLICHER LOGIKFEHLER
		Random_cash_initialisation = 0

		if Random_cash_initialisation == 0:
			# --- Non-randomised cash distribution
			Av_cash_ini = ifthenelse(self.Household_ID > 0, lookupscalar(self.Choice_HH_LUT, 2, self.Household_ID_scal), 0)
			# self.report(Av_cash_ini, "avc0")
			# self.Av_cash_HH = ("avc.map")  # [Currency] for uniform initial cash distribution, no "if year eq 1,..." neccessary--> comes later
			# self.Av_cash_HH = ifthenelse(self.Year == scalar(1), ifthenelse(self.Household_ID != 0, lookupscalar(self.Choice_HH_LUT, 1, self.Household_ID), 0), self.Av_cash_HH)  # [Currency] for HH-specific initial cash distribution
			# self.Av_cash_HH = ifthenelse(self.Year == scalar(1), lookupscalar(self.Choice_HH_LUT, 1 , self.Area), "avc.map") # non-spatial alternative # [Currency / HH] changed 20120511
			# self.report(self.Av_cash_HH, "avc1")	# = avc.map (of last year)
			self.Mortgage_ini = ifthenelse(self.Household_ID_scal == 1, lookupscalar(self.Choice_HH_LUT, 3, self.Household_ID_scal), 0)
			
		else:
			# --- Randomised cash distribution (looped Gauss distributed random function)
			# max_HH_ID = mapmaximum(self.Household_ID)
			max_HH_ID += 1
			# self.report(max_HH_ID, "max_HH_ID")
			Av_cash_ini = scalar(0)
			SD_Random = 20

		# loop to give each household its own cash amount, taken from a gauss distribution (mean: Av_cash_ini, SD: 1.2), without loop: each household would get the same random value
			for HH_ID in range (1, max_HH_ID):
				cash = ifthenelse(self.Household_ID == HH_ID, random.gauss(Av_cash_ini, SD_Random), scalar(0))  # gives Gauss distributed random value to HH
				# cash = ifthenelse(self.Household_ID == HH_ID, numpy.random.poisson(Av_cash_ini, SD_Random), scalar(0))	# gives Poisson distributed random value to HH
				Av_cash_ini = ifthenelse(cash > 0 , cash, Av_cash_ini)  # this value will be given later to the households in the first year--> maybe copy down?
				# self.report(cash, "cash_gauss")
			# self.report(Av_cash_ini, "cash_rand")	# Gibt eine Verteilung, aber > SD 080915

		self.Av_cash_HH = Av_cash_ini
		# self.report(self.Av_cash_HH, "avc1_")

		# --- Private land -------------------------------------------------------------
		self.Private_cropland = boolean(lookupscalar(self.Choice_LU_LUT, 14, self.LandCover))  # [] Crops can only be grown on these plots
		# self.report(self.Private_cropland, "cropriv")

		# --- Allocation of subsistence land -------------------------------------------
		# --- Area ---------------------------------------------------------------------
		self.Loss_postharv = lookupscalar(self.Choice_LU_LUT, 6, self.LandCover)  # [dec %] Storage and transport losses as proportion of the main staple crop
		# self.report(self.Loss_postharv, "losspost") # OK

		# ----------------------------------------------------------------------------------
		# --- Initialisation of Subsistence plots --------------- --------------------------
		# ----------------------------------------------------------------------------------
		# --- Land suitability  --------------------------
		self.SoilDepth = lookupscalar(self.SoilLUT, 1, self.Soils) + lookupscalar(self.SoilLUT, 2, self.Soils)
		# self.report(self.SoilDepth, "depth")
		total_LC_Count = scalar(mapmaximum(ordinal(self.LandCover)))
		# self.report(total_LC_Count, "countLC")	# OK 080915
		self.Suit_Sel = boolean (0)
		for LC_index in range(1, total_LC_Count + 1):
			# print("LCNumber %d" % LC_index)
			self.Suit_crop(LC_index)  # calls function defined at the beginning of the code and runs it for each land use ID (must be ascending without one missing in between)
			# Suit_name = "Suit%s_" % LC_index  # report suit1.map until suit[totalLCount-1].map
			# self.report(self.Suit, Suit_name)
		# ------- Subsistence plots --------------------------------------------------------
				
		self.Staple = lookupscalar(self.Choice_LU_LUT, 16, self.LandCover)
		self.Act_Yield = self.generateCrossCouplingMapName(map_name='YldCSC')  # [Mg/ha] actual yield per crop (of last year)
		# org: self.Staple_av_yield = mapmaximum(ifthenelse(self.Staple_main_bool == 1, areaaverage(self.Act_Yield, self.Staple_main_bool), 0))  # [Mg ha-1] Non-spatial average yield of the staple crop - this is updated annually
		self.Staple_av_yield = mapmaximum(ifthenelse(self.Staple == 1, areaaverage(self.Act_Yield, boolean(self.Staple)), 0))  # [Mg ha-1] Non-spatial average yield of the staple crop - this is updated annually
		# self.report(self.Staple_av_yield, "stapYav")
		if self.Staple_av_yield == 0:
			self.call_back_function("No staple food being produced, please re-run LUCIA with changed settings or define another staple food")
		self.Req_food_person = lookupscalar(self.GeneralLUT, 9, self.Year)  # [Mg person-1 year-1] Requirements of the staple crop per person and year
		self.Subsist_area_demand_tot = ifthenelse(self.Staple_av_yield == 0, 0, mapmaximum(self.Req_food_person * self.Population / (self.Staple_av_yield * (1 - self.Loss_postharv))))  # [ha y-1] non-spatial; area required to produce enough food, considering postharvest losses
		# self.report(self.Subsist_area_demand_tot, "subADTi")
		self.Subsist_area_HH = self.Subsist_area_demand_tot / self.Households_total  # [ha y-1 household-1]
		# self.report(self.Subsist_area_HH, "subAHHi")
		self.Subsist_pixels_HH = roundup(self.Subsist_area_HH * 10000 / cellarea())  # [number of pixels in a given year]	hier koennte auch roundoff stehen
		# self.report(self.Subsist_pixels_HH, "subsHHPi")
		self.Subsist_plots_spread = ifthenelse(pcrand(self.Suit_Staple == 1, self.Private_cropland == 1), spread(self.Residential, 1, 1), -1)
		# long distance from village  =  high score. Identical scores possible. Zweiter Term in spread Funktion darf nicht Null sein, sonst mv in self.Subsist_plots_rank
		self.Subsist_plots_rank = ifthenelse(self.Subsist_plots_spread >= 0, order(1 - 1 / self.Subsist_plots_spread), -1)  # unique numbers for previous term
		# self.report(self.Subsist_plots_rank, "subsPRi")
		self.Subsist_plots_HH_ID = ordinal(ifthenelse(self.Subsist_plots_rank <= self.Subsist_pixels_HH * self.Households_total, (self.Subsist_plots_rank % self.Households_total) + 1, 0))  # modulate over HH number
		# self.report(scalar(self.Subsist_plots_HH_ID), "subHHIDi")	# this is for plausibility checks

		# ------- Choice plots --------------------------------------------------------
		self.Free_land = ifthenelse(pcrand(self.Private_cropland == 1, boolean(self.Subsist_plots_HH_ID < 1)), boolean(1), 0)
		# self.report(self.Free_land, "free")
		self.Choice_spread = ifthenelse(self.Free_land == 1, spread(self.Residential, 0, 1), 0)  # new choice plots by distance to village
		self.Choice_plots_rank = ifthenelse(self.Choice_spread != 0, order(1 - 1. / self.Choice_spread), 0)  # new choice pixels by ID
		self.Choice_pot_pix_HH = lookupscalar(self.GeneralLUT, 14, self.Year)  # [pixel/HH/year] Number of choice pixels a farm can manage at one time
		self.Choice_pot_area_Tot = self.Choice_pot_pix_HH * self.Cell_area / 10000 * self.Households_total  # [ha y-1] capacity of all households to farm land, will be farm-specific, depending on resources, in the future.
		# self.report(self.Choice_pot_area_Tot, "choCpA1T")
		self.Choice_area_pot = min(areaarea(self.Free_land), self.Choice_pot_area_Tot)  # [ha y-1] non-spatial
		# self.report(self.Choice_area_pot, "choi1are")
		# self.Choice_pixels = roundoff(self.Choice_area_pot * 10000 / cellarea())  # [overall number of pixels in a given year]
		self.Choice_pixels = mapmaximum(roundoff(self.Choice_area_pot * 10000 / cellarea()))
		# self.report(self.Choice_pixels, "choi1pix")
		self.Choice_plots_HH_ID = ordinal(ifthenelse(pcrand(self.Choice_plots_rank <= self.Choice_pixels, self.Choice_plots_rank > 0), (self.Choice_plots_rank % self.Households_total) + 1, 0))
		# self.report(self.Choice_plots_HH_ID, "chhhidin")	# korrekt 11112015
		self.LandCover_New = self.LandCover
		self.call_back_function("initial END ...")


	def dynamic(self):
		#self.call_back_time_steps(timeStep=self.currentTimeStep(), nrTimeSteps=self.nrTimeSteps(), choiceModel=self, SecondCrop=True)
		if self._cancel_this_run:
			self.call_back_function("Run was cancelled!")
			return
# manually switched off
		self._cancel_this_run = False
		print("Year %i"	 % self.Year)
		
		self.Exp_Yield = (self.generateCrossCouplingMapName(map_name='YldCSC')) # [Mg/ha] expected yield per crop--> later: average of last five years(?)     # *** from LUCIA
		self.Act_Yield = (self.generateCrossCouplingMapName(map_name='YldCSC'))  # [Mg/ha] actual yield per crop (of last year)
		self.TopSDepth =(self.generateCrossCouplingMapName(map_name='topsder')) 
		self.SubSDepth =(self.generateCrossCouplingMapName(map_name='subsder')) 
		# self.SoilDepth = self.TopSDepth + self.SubSDepth  # [cm]
		# self.report(self.SoilDepth, "depth")
		
		# --- General ------------------------------------------------------------------
		self.Interest_rate = lookupscalar(self.GeneralLUT, 2, self.Year)  # [decimal percent] # need to differentiate between loan and discount rates
		# self.report(self.Interest_rate,"interest")
		self.Payment_work_manday = lookupscalar(self.GeneralLUT, 3, self.Year)  # [Currency / man day]
		
		# self.report(self.Payment_work_manday, "pay") # OK
		self.Persons_household = lookupscalar(self.GeneralLUT, 7, self.Year)  # [persons] Average number of persons per household, irrespective of age, sex etc
		self.Eaters_household = lookupscalar(self.GeneralLUT, 8, self.Year)  # [persons] MAE eaters
		self.Workers_household = lookupscalar(self.GeneralLUT, 10, self.Year)  # [persons] MAE workers
		self.Workdays_year = lookupscalar(self.GeneralLUT, 12, self.Year)  # Potential MAE work days per year. Off-farm work is later subtracted from this pool
		self.Off_farm_days = lookupscalar(self.GeneralLUT, 13, self.Year)  # [Days per year and HH] Time spent outside for work
		self.Choice_pot_pix_HH = lookupscalar(self.GeneralLUT, 14, self.Year)  # [pixel/HH/year] Number of choice pixels a farm can manage at one time
		
		# --- Population ---------------------------------------------------------------
		# output für Bevoelkerung am Ende des letzten Jahres
		# self.report(self.Population, "pop")	# OK 080915
		
		self.Pop_growth = scalar(self.Population) * lookupscalar(self.GeneralLUT, 5, self.Year)  # [dec %] Yearly population growth in decimal percent
		# self.report(self.Pop_growth, "pop_gro")	# OK 080915
		# Popgrowth = timeinputscalar("popgrowth.tss", self.Area)  # self.Population growth rates [dec % per year], Tests f�r negative pop growth
		self.Migration = scalar(self.Population) * lookupscalar(self.GeneralLUT, 6, self.Year)
		# self.report(self.Migration, "migrate")	# OK 080915
		# Migrate = timeinputscalar("migration.tss", self.Area) # Migration rates [dec % per year], can be negative
		# self.Population_prev = self.Population
			
		# ----------------------------------------------------------------------------------
		# --- Household level data -----------------------------------------------------
		# ----------------------------------------------------------------------------------
		self.Households_total = roundoff(self.Households_total + self.Households_new)  # [ ] # Number of households, non-spatial
		self.report(self.Households_total, "HH_Tot")	# OK 080915

		# --- self.Household_ID ---------------------------------------------------
		self.Household_ID = ordinal(ifthenelse(self.Residential_ord <= self.Households_total, self.Residential_ord, 0))
		# self.report(scalar(self.Household_ID), "HHIDupdt")
		self.Household_ID_scal = scalar(self.Household_ID)  # outputs besser zum Testen
		# self.report(self.Household_ID_scal, "hh_id")	# OK 080915

		# --- Financial ----------------------------------------------------------------
		# DiscountFactor= scalar(1 / ((1 + self.Interest_rate) ** self.Year))
		# self.report(DiscountFactor,"discountfactor")
		self.MAE_costs = lookupscalar(self.GeneralLUT, 11, self.Year)  # Living costs per Male Adult Equivalent
		# self.report(self.MAE_costs, "maecosts")	# OK 080915
		self.Req_food_person = lookupscalar(self.GeneralLUT, 9, self.Year)  # [Mg person-1 year-1] Requirements of the staple crop per person and year
		# self.report(self.Req_food_person, "rfoodp") # OK 080915

		# --- Non-spatial crop data ----------------------------------------------------
		self.Crop_price = lookupscalar(self.Choice_LU_LUT, 1, self.LandCover)  # [Currency / Mg yield]	Price obtained for the product
		# self.report(self.Crop_price, "c_price") # OK
		# Costs in the lut are given per hectare and are converted: /10000 * self.Cell_area
		self.Crop_risk = 1 - lookupscalar(self.Choice_LU_LUT, 7, self.LandCover)  # [] range 0-1 Risk related to cropping (can be risk of crop failure or illegal plantation) the lower the better
		# self.report(self.Crop_risk, "c_risk")
		self.Crop_knowl = 1 - lookupscalar(self.Choice_LU_LUT, 8, self.LandCover)  # [] range 0-1. Knowledge required to grow the crop (the less the easier = better)
		# self.report(self.Crop_knowl, "c_knowl")
		self.Crop_w_profit = lookupscalar(self.Choice_LU_LUT, 9, self.LandCover)  # [] range 0-1. Weighting factor for importance of profit to the decision-maker
		# self.report(self.Crop_w_profit, "c_w_profit")
		self.Crop_w_costs = lookupscalar(self.Choice_LU_LUT, 10, self.LandCover)  # [] range 0-1. Weighting factor for importance of costs to the decision-maker
		# self.report(self.Crop_w_costs, "c_w_costs")
		self.Crop_w_risk = lookupscalar(self.Choice_LU_LUT, 11, self.LandCover)  # [] range 0-1. Weighting factor for importance of risk to the decision-maker
		# self.report(self.Crop_w_risk, "c_w_risk")
		self.Crop_w_knowl = lookupscalar(self.Choice_LU_LUT, 12, self.LandCover)  # [] range 0-1. Weighting factor for importance of knowledge to the decision-maker
		# self.report(self.Crop_w_knowl, "c_w_knowl")
		self.Loss_postharv = lookupscalar(self.Choice_LU_LUT, 6, self.LandCover)  # [dec %] Storage and transport losses as proportion of the main staple crop
		# self.report(self.Loss_postharv, "losspost") # OK


# Dieser loop kann eigentlich raus! (Vorher testen)
		# ----------------------------------------------------------------------------------
		# --- Land suitability  --------------------------
		# ----------------------------------------------------------------------------------
		total_LC_Count = scalar(mapmaximum(ordinal(self.LandCover)))
		# self.report(total_LC_Count, "countLC")	# OK 080915
		self.Suit_Sel = boolean (0)
		for LC_index in range(1, total_LC_Count + 1):
			# print("LCNumber %d" % LC_index)
			self.Suit_crop(LC_index)  # calls function defined at the beginning of the code and runs it for each land use ID (must be ascending without one missing in between)
			# Suit_name = "Suit%s_" % LC_index			# report suit1.map until suit[totalLCount-1].map
			# self.report(self.Suit, Suit_name)

		# ------------------------------------------------------------------------------
		# --- Plot quality for subsistence ---------------------------------------------
		# ------------------------------------------------------------------------------
		# All factors are normalised to 0-1 by division over the maximum occurrence (this means that all factors have the same weight, if set to the same value).
		# Weighting factors are between 0 and 1 and do not need to add up to 1.

		# ------ Spatial allocation following plot quality criteria

		# ------ Plot size -------------------------------------------------------------
		self.Plot_size_s = ifthenelse(self.Subsist_plots_HH_ID > 0, areatotal(self.Cell_area, clump(self.Subsist_plots_HH_ID)), 0)  # [sqm] 1 plot can be > 1 pixel
		# self.report(self.Plot_size_s, "sizeS") # see pixels [246,51],[245,52] # scheint OK, nicht anhand IDs geprueft
		self.Plot_size_max_s = max(self.Cell_area, mapmaximum(self.Plot_size_s))  # maximum plot size; non-spatial value
		# self.report(self.Plot_size_max_s, "sizemaxS") # OK
		self.Plot_size_norm_s = self.Plot_size_s / self.Plot_size_max_s  # normalised value: plot size over max plot size
		# self.report(self.Plot_size_norm_s, "sizenorS") # OK
		self.Plot_qs_weight_size = lookupscalar(self.Plot_Q_Weight_LUT, 1, 1)  # [] range 0-1
		# self.report(self.Plot_qs_weight_size, "sizeSWF")		# OK
		self.Plot_qs_size = self.Plot_size_norm_s * self.Plot_qs_weight_size
		# self.report(self.Plot_qs_size, "qs_size") # OK

		# ------ Slope -----------------------------------------------------------------
		self.Plot_slope_s = ifthen(self.Subsist_plots_HH_ID != 0, self.Slopes)  # this will create MV!
		# self.report(self.Plot_slope_s, "slopemiS") # OK
		self.Plot_slope_max_s = mapmaximum(self.Plot_slope_s)
		# self.report(self.Plot_slope_max_s, "slopemaS")  # non-spatial # OK
#		self.Plot_slope_norm_s = ifthenelse(self.Plot_slope_max_s == 0, 0, self.Plot_slope_s / self.Plot_slope_max_s)
		if self.Plot_slope_max_s != 0:
			self.Plot_slope_norm_s = self.Plot_slope_s / self.Plot_slope_max_s
		else:
			self.Plot_slope_norm_s = scalar(0)
		# self.report(self.Plot_slope_norm_s, "slopeNmS")
		self.Plot_qs_weight_slope = lookupscalar(self.Plot_Q_Weight_LUT, 2, 1)  # [] range 0-1
		# self.report(self.Plot_qs_weight_slope, "slopeSWF")
		self.Plot_qs_slope = (1 - self.Plot_slope_norm_s) * self.Plot_qs_weight_slope  # flatter is better
		# self.report(self.Plot_qs_slope, "qs_slope")

		# ------ Total C Top -----------------------------------------------------------
		# Plot_C_s = if(self.Subsist_plots_HH_ID != 0, Corg_Top)	# Corg_Top from LUCIA
		# Irene: Plot_C_s = ifthenelse(boolean(self.Subsist_plots_HH_ID), self.Corg_Top, -1)	# Corg_Top from LUCIA
		# Plot_C_max_s = mapmaximum(Plot_C_s)
		# Plot_C_norm_s = Plot_C_s/Plot_C_max_s
		# Plot_qs_weight_C = lookupscalar(self.Plot_Q_Weight_LUT, 3, 1) # [] range 0-1
		# Plot_qs_C = Plot_C_norm_s * Plot_qs_weight_C

		# ------ Soil type -------------------------------------------------------------
		# unklar, ob das hier sinnvoll ist, da je nach crop andere Boeden geeignet sind (enthalten in self.Suitability)
		# Plot_soiltype_s = if(self.Subsist_plots_HH_ID != 0, lookupnominal(Choice, ..., ...) # nominal, not ordinal, ranking by user (highest score is best soil types can have same value)
		# Plot_soiltype_max_s = mapmaximum(Plot_soiltype_s)
		# Plot_soiltype_norm_s = Plot_soiltype_s/Plot_soiltype_max_s
		# Plot_qs_weight_soiltype = lookupscalar(self.Plot_Q_Weight_LUT, 4, 1) # [] range 0-1
		# Plot_qs_soiltype = Plot_soiltype_norm_s * Plot_qs_weight_soiltype

		# ------ Distance to village ---------------------------------------------------
		self.Plot_distvill_s = ifthen(self.Subsist_plots_HH_ID != 0, spread(self.Residential, 0, 1))  # this will create MV!
		# self.report(self.Plot_distvill_s, "distS")
		self.Plot_distvill_max_s = mapmaximum(self.Plot_distvill_s)
		# self.Plot_distvill_max_s = ifthen(self.Plot_distvill_s != 0, mapmaximum(self.Plot_distvill_s))	#ohne ifthen gehts nicht--> sonst w?re self.Plot_distvill_norm_s non-spation dif spatial-> gab Fehler?! [nicht nachvollziehbar - CM]
		# self.report(self.Plot_distvill_max_s, "distmaxS")
		self.Plot_distvill_norm_s = self.Plot_distvill_s / self.Plot_distvill_max_s
		# self.report(self.Plot_distvill_norm_s, "distNmS")
		self.Plot_qs_weight_distvill = lookupscalar(self.Plot_Q_Weight_LUT, 5, 1)  # [] range 0-1; original 0.7s
		self.Plot_qs_distvill = (1 - self.Plot_distvill_norm_s) * self.Plot_qs_weight_distvill  # short distance is better
		# self.report(self.Plot_qs_distvill, "qs_dist")
		# Argorder_test = argorder(self.Plot_qs_size, self.Plot_qs_slope, self.Plot_size_norm_s, self.DEM)

		# ------ Distance to road / river ----------------------------------------------
		# self.Transport = ifthenelse(pcror(self.Streams == 1, self.Roads == 1), 1, 0)
		self.Transport = self.Streams | self.Roads
		# self.report(self.Transport, "transp")
		self.Plot_disttransp_s = ifthen(self.Subsist_plots_HH_ID != 0, spread(self.Transport, 0, 1))
		# self.report(self.Plot_disttransp_s, "traS")
		self.Plot_disttransp_max_s = mapmaximum(self.Plot_disttransp_s)
		# self.report(self.Plot_disttransp_max_s, "tramaxS")
		if self.Plot_disttransp_max_s != 0:
			self.Plot_disttransp_norm_s = self.Plot_disttransp_s / self.Plot_disttransp_max_s
		else:
			self.Plot_disttransp_norm_s = scalar(0)
		# self.report(self.Plot_disttransp_norm_s, "traNormS")
		self.Plot_qs_weight_disttransp = lookupscalar(self.Plot_Q_Weight_LUT, 6, 1)  # [] range 0-1
		self.Plot_qs_disttransp = (1 - self.Plot_disttransp_norm_s) * self.Plot_qs_weight_disttransp  # short distance is better
		# self.report(self.Plot_qs_disttransp,"qs_traS")

		# --- Overall subsistence plot quality -----------------------------------------------------
		self.Plot_qs_tot = self.Plot_qs_size + self.Plot_qs_slope + self.Plot_qs_distvill + self.Plot_qs_disttransp  #  + Plot_qs_soiltype + Plot_qs_C
		# Order plots of each household according to their overall plot quality
		# self.report(self.Plot_qs_tot, "plotqst") # looks OK
		# Manche Bauern können mehr Subsistenzplots als andere haben (liegt am modulo in Subsist_plots_HH_ID)
		self.Plot_qs_HH_order = ifthenelse(boolean(self.Subsist_plots_HH_ID), areaorder(1. / self.Plot_qs_tot, ordinal(self.Subsist_plots_HH_ID)), 0)  # Ranking: 1 is the best plot of each HH etc
		# self.Plot_qs_HH_order = areaorder(1. / self.Plot_qs_tot, self.Subsist_plots_HH_ID)  # Ranking: 1 is the best plot of each HH etc
		# self.report(self.Plot_qs_HH_order, "qsHH_ord")
		# ------------------------------------------------------------------------------
		# --- Plot quality for choice --------------------------------------------------
		# ------------------------------------------------------------------------------
		# These factors refer only to farmers perception and apply equally to all crops.
		# As for plot q for subsistence, factors are normalised and weighted.
		# Weighting factors can be different from those used for subsistence

		# ------ Plot size -------------------------------------------------------------
		self.Plot_size_c = ifthenelse(boolean(self.Choice_plots_HH_ID), areatotal(self.Cell_area, clump(self.Choice_plots_HH_ID)), 0)  # [sqm] 1 plot can be > 1 pixel
		# self.report(self.Plot_size_c, "sizeC")  # shape=choice_hhid.out?
		self.Plot_size_max_c = max(self.Cell_area, mapmaximum(self.Plot_size_c))
		# self.report(self.Plot_size_max_c, "sizemaxC")
		self.Plot_size_norm_c = self.Plot_size_c / self.Plot_size_max_c
		# self.report(self.Plot_size_norm_c, "siznormC")
		self.Plot_qc_weight_size = lookupscalar(self.Plot_Q_Weight_LUT, 1, 2)  # [] range 0-1
		# self.report(self.Plot_qc_weight_size, "sizeCWF")
		self.Plot_qc_size = self.Plot_size_norm_c * self.Plot_qc_weight_size
		# self.report(self.Plot_qc_size, "qc_size")

		# ------ Slope -----------------------------------------------------------------
		self.Plot_slope_c = ifthenelse(boolean(self.Choice_plots_HH_ID), self.Slopes, -1)  # Slope kann auch Null sein, daher muss hinten "-1" stehen
		# self.report(self.Plot_slope_c, "slopeC")
		self.Plot_slope_max_c = mapmaximum(self.Plot_slope_c)
		# self.report(self.Plot_slope_max_c, "slopmaxC")
		if self.Plot_slope_max_c != 0:
			self.Plot_slope_norm_c = max(0, ifthenelse(self.Plot_slope_max_c == 0, 1, self.Plot_slope_c / self.Plot_slope_max_c))
		else:
			self.Plot_slope_norm_c = scalar(0) 
			
		# self.report(self.Plot_slope_norm_c, "slopnrmC")
		self.Plot_qc_weight_slope = lookupscalar(self.Plot_Q_Weight_LUT, 2, 2)  # [] range 0-1
		self.Plot_qc_slope = ifthenelse(self.Plot_slope_c >= 0, (1 - self.Plot_slope_norm_c) * self.Plot_qc_weight_slope, 0)  # flatter is better
		# self.report(self.Plot_qc_slope, "qc_slope")

		# ------ Total C Top -----------------------------------------------------------
		# Plot_C_c = ifthenelse(boolean(self.Choice_plots_HH_ID), Corg_Top, -1)      # korrekt 20120515
		# Plot_C_max_c = mapmaximum(Plot_C_c, Choice_pot)
		# Plot_C_norm_c = Plot_C_c/Plot_C_max_c
		# Plot_qc_weight_C = lookupscalar(self.Plot_Q_Weight_LUT, 3, 2) # [] range 0-1
		# Plot_qc_C = ifthenelse(Plot_C_c >= 0, Plot_C_norm * Plot_qc_weight_C, 0)     # korrekt 20120515

		# ------ Soil type -------------------------------------------------------------
		# Plot_soiltype_c = ifthenelse(boolean(self.Choice_plots_HH_ID), lookupnominal(Choice, ..., ...), 0) # nominal, not ordinal, ranking by user (highest score is best; soil types can have same value, not 0)
		# Plot_soiltype_max_c = mapmaximum(Plot_soiltype_c)
		# Plot_soiltype_norm_c = Plot_soiltype_c/Plot_soiltype_max_c
		# Plot_qc_weight_soiltype = lookupscalar(self.Plot_Q_Weight_LUT, 4, 2) # [] range 0-1
		# Plot_qc_soiltype = Plot_soiltype_norm_c * Plot_qc_weight_soiltype

		# ------ Distance to village ---------------------------------------------------
		self.Plot_distvill_c = ifthenelse(boolean(self.Choice_plots_HH_ID), spread(self.Residential, 0, 1), -1)  # Distance kann auch Null sein, daher muss hinten "-1" stehen
		# self.report(self.Plot_distvill_c, "distC")
		self.Plot_distvill_max_c = mapmaximum(self.Plot_distvill_c)
		# self.report(self.Plot_distvill_max_c, "distmaxC")
		self.Plot_distvill_norm_c = max(0, ifthenelse(self.Plot_distvill_max_c == 0, 1, self.Plot_distvill_c / self.Plot_distvill_max_c))
		# self.report(self.Plot_distvill_norm_c, "distnorC")
		self.Plot_qc_weight_distvill = lookupscalar(self.Plot_Q_Weight_LUT, 5, 2)  # [] range 0-1
		self.Plot_qc_distvill = ifthenelse(self.Plot_distvill_c >= 0, (1 - self.Plot_distvill_norm_c) * self.Plot_qc_weight_distvill, 0)
		# self.report(self.Plot_qc_distvill, "qc_dist")

		# ------ Distance to road / river ----------------------------------------------
		# Transport_c = boolean(pcror(self.Streams == 1, self.Roads == 1))
		# self.report(Transport_c, "transport")
		self.Plot_disttransp_c = ifthenelse(boolean(self.Choice_plots_HH_ID), spread(self.Transport, 0, 1), -1)
		# self.report(self.Plot_disttransp_c, "transpC")
		self.Plot_disttransp_max_c = mapmaximum(self.Plot_disttransp_c)
		# self.report(self.Plot_disttransp_max_c, "trnsmaxC")
		if self.Plot_disttransp_max_c != 0:
			self.Plot_disttransp_norm_c = max(0, self.Plot_disttransp_c / self.Plot_disttransp_max_c)
		else:
			self.Plot_disttransp_norm_c = scalar(0)
		# self.report(self.Plot_disttransp_norm_c, "trnspNoC")
		self.Plot_qc_weight_disttransp = lookupscalar(self.Plot_Q_Weight_LUT, 6, 2)  # [] range 0-1
		self.Plot_qc_disttransp = ifthenelse(self.Plot_disttransp_c >= 0, (1 - self.Plot_disttransp_norm_c) * self.Plot_qc_weight_disttransp, 0)
		# self.report(self.Plot_qc_disttransp, "qc_trnsp")

		# --- Overall choice plot quality -----------------------------------------------------
		# Relativer (gemittelter) Wert, kann sich daher leicht ändern, wenn weitere plots mit anderen Eigenschaften als choice plots dazukommen 
		self.Plot_qc_tot = self.Plot_qc_size + self.Plot_qc_slope + self.Plot_qc_distvill + self.Plot_qc_disttransp  #  + Plot_qc_C + Plot_q_soiltype
		# self.report(self.Plot_qc_tot, "plotqct")
		# Plot_qc_tot_norm = mapmaximum(self.Plot_qc_tot) / self.Plot_qc_tot
		# self.report(self.Plot_qc_tot, "plotqctn") 
		# Order plots of each household according to their overall plot quality
		self.Plot_qc_HH_order = ifthenelse(boolean(self.Choice_plots_HH_ID), areaorder(1. / self.Plot_qc_tot, ordinal(self.Choice_plots_HH_ID)), 0)  # 1 is the best etc
		# self.report(self.Plot_qc_HH_order, "qcHH_ord")
		# Test: pcrcalc test.map=scalar(if(choice_hhid_scal.map eq 1,plot_qc_HH_order.map,0)) # shows choice plots of all qualities of a farm (1 is farm index)

		# ------------------------------------------------------------------------------
		# ------ Farm level resources and costs  ---------------------------------------
		# ------------------------------------------------------------------------------

		# ------ Associate choice plots and HH -----------------------------------------
		# Pixel dürfen nicht den Besitzer wechseln
		self.Combine_plot_HH_ID = ifthenelse(self.Household_ID > 0, self.Household_ID, self.Choice_plots_HH_ID)
		# self.report(scalar(self.Combine_plot_HH_ID), "combine")	# OK 110915
		# ------ Financial -------------------------------------------------------------
		self.Fixed_prod_costs = ifthenelse(self.Household_ID > 0, lookupscalar(self.Choice_HH_LUT, 4, self.Household_ID_scal), 0)  # [Currency/HH/y]
		# self.report(self.Fixed_prod_costs, "fixcost") 	# OK 080915
		# Sollte in self.Residential plots = 0 sein (kommt wahrscheinlich aus der vorgegebenen LUCIA-Karte)
		self.Crop_income_plot = self.Act_Yield * self.Crop_price * cellarea() / 10000.  # [(Mg/ha) * (Currency/Mg yield/ha) * (pixelsize/ha)=Currency/yield/pixel] # OK
		# self.report(self.Crop_income_plot, "cropin_p")	# OK 080915
		# The following adds all available resources per farm and allocates them to each plot/pixel of the farm.
		self.Crop_income_HH = ifthenelse(self.Combine_plot_HH_ID > 0, areatotal(self.Crop_income_plot, self.Combine_plot_HH_ID), 0)
		# self.report(self.Crop_income_HH, "cropinHH") # OK 110915
		self.Off_farm = ifthenelse(self.Household_ID > 0, scalar(self.Off_farm_days * self.Payment_work_manday), 0)
		# self.report(scalar(self.Off_farm), "off_farm") # non-spatial # OK 080915
		self.Living_costs = self.MAE_costs * self.Eaters_household  # [Currency / HH / year]
		# self.report(scalar(self.Living_costs), "living")  # non-spatial		# OK 080915
		# [Currency] Credit line, money potentially available to cover production costs
		# self.report(self.Av_cash_HH, "testcash")
		
		self.Credit_per_security = lookupscalar(self.GeneralLUT, 4, self.Year)
		self.Mortgage = self.Mortgage_ini + self.Av_cash_HH
		self.Credit_line = ifthenelse(self.Household_ID > 0, self.Credit_per_security * self.Mortgage, 0)
		# self.report(self.Credit_line, "cred_lin")	# OK 110915
		self.Av_cash_HH = ifthenelse(self.Household_ID > 0, self.Av_cash_HH + self.Off_farm + self.Credit_line + self.Crop_income_HH - self.Living_costs - self.Fixed_prod_costs, 0)  # [Currency per HH and year]
		# self.report(self.Av_cash_HH, "avc2_")  # 110915: Von Hand nachgerechnet, Abweichungen < 1

		# --- Crop costs (rest is now in loop) --------------------------------------------------------------------
		self.Crop_cost_seeds = lookupscalar(self.Choice_LU_LUT, 2, self.LandCover) / 10000 * self.Cell_area  # [Currency / pixel] Costs for planting material
		# self.report(self.Crop_cost_seeds, "cc_seed")
		self.Crop_cost_pesticides = lookupscalar(self.Choice_LU_LUT, 4, self.LandCover)  # [Currency/pixel]
		# self.report(self.Crop_cost_pesticides, "c_pest")
		self.Crop_cost_fert_unit = lookupscalar(self.Choice_LU_LUT, 3, self.LandCover)  # [Currency/kg fert] Fertiliser cost
		# self.report(self.Crop_cost_fert_unit, "c_fertu")
# Dummy, link to LUCIA. Die entsprechende Spalte gibt es aber in LUCIA nicht, da nur die NPK-Mengen in lut exportiert werden
		self.Crop_fert_amount = scalar(100)# lookupscalar(self.Choice_LU_LUT, 4, self.LandCover) / 10000 * self.Cell_area  # [kg / pixel]  # Amount of fertiliser applied (from LUCIA)
		# self.report(self.Crop_fert_amount, "c_ferta")
		self.Crop_cost_fertiliser = self.Crop_cost_fert_unit * self.Crop_fert_amount  # [Currency / pixel] # Parameterise different fert levels as different LU
		# self.report(self.Crop_cost_fertiliser, "crcofert") # OK 080915

		# --- Family labour ------------------------------------------------------------
		# Labour is the same for all HH (non-spatial), but the ability to compensate for missing work force depends on financial resources --> HH-specific
		# Refers only to Choice plots! If labour is used up for subsistence plots, then this is zero
		self.Unpaid_labour_for_Choice = max(0, (self.Workers_household * self.Workdays_year) - self.Off_farm_days)  # [man days per HH and year] non-spatial
		# self.report(scalar(self.Unpaid_labour_for_Choice), "avlab")	# OK 080915
		self.Crop_work_req = lookupscalar(self.Choice_LU_LUT, 5, self.LandCover)  # [man days per year and pixel] Labour requirement	# OK
		# self.report(self.Crop_work_req, "c_work")

		# ------ Crop Preference -------------------------------------------------------
		# --- All units here refer to the pixel level ---------------------------
		# Costs will also be dynamic once interest rates are implemented correctly
		# ------ Calculation of maximum revenues of all LC for normalisation in loop ------------------------
		# self.report(areaaverage(self.Exp_Yield, self.LandCover), "av_yield") # for checking
		self.Crop_revenue_exp = self.Crop_price * areaaverage(self.Exp_Yield, self.LandCover)  # [Currency/ha] average expected revenue per LU (Price * average yield of last year)
		# self.report(self.Crop_revenue_exp, "rev_exp") # OK 080915
		# self.Crop_revenue_max = areamaximum(self.Crop_revenue_exp, boolean(self.Choice_area_pot))  # [Currency/ha] highest expected revenue among all crops
		self.Crop_revenue_max = max(0, mapmaximum(self.Crop_revenue_exp))  # [Currency/ha] highest expected revenue among all crops, erst sp�ter wird auf Choice plot per LC_Index eingegrenzt
		self.report(self.Crop_revenue_max, "rev_max") # scheint OK. Variiert zw Jahren mit av yields, vermutlich durch LUC

		# ------ Decision algorithm  ----------------------------------------------------
		# Non-spatial number of plots per HH for for-loop
		self.Choice_plots_HH = mapmaximum(roundoff(self.Choice_pixels / self.Households_total))
		# self.Choice_plots_HH += 1			## 10 + 1 last number will not be run in for-loop
		# self.report(self.Choice_pixels / self.Households_total, "testround")
		# self.report(self.Choice_plots_HH, "choPloHH")

		# ------ Calculation of maximum cropping costs for the given LC map for later normalisation (in loop) --------------
		self.Cost_paid_labour = max(0, (self.Crop_work_req - self.Unpaid_labour_for_Choice) * self.Payment_work_manday)  # [Currency / pixel] # OK
		# self.report(self.Cost_paid_labour, "costlab")	# OK 110915
		self.Crop_cost_spat = self.Crop_cost_seeds + self.Crop_cost_fertiliser + self.Crop_cost_pesticides + self.Cost_paid_labour
		# self.report(self.Crop_cost_spat, "costspat")	# OK 110915
		self.Crop_cost_max = mapmaximum(self.Crop_cost_spat)
		# self.report(self.Crop_cost_max, "costmax")	# OK 110915

		# # ----------- Transform everything needed in the following loop from household to plot level ------------------
		self.Av_cash_plots = ifthenelse(self.Combine_plot_HH_ID > 0, max(0, areamaximum(self.Av_cash_HH, self.Combine_plot_HH_ID)), 0)
		# self.report(self.Av_cash_plots, "avcploti")  # OK 120915
		# Av_cash_plots_ini = self.Av_cash_plots

		# # ----------- Set those loop inputs to zero that are cumulated over LU_plots (cash-related) ------------------
		self.LU_Plot_index = ordinal(0)  # to get an initial map -> will be overwritten in the loop
		# Work_req_plot = scalar(0)		# yearly reset of work requirement for selected LU after decision
		self.CroppingCost_plots = self.Area * scalar(0)
		self.CroppingCost_plots_Cum = self.Area * scalar(0)


#		return
		# --- Outter loop: Iterate over all plots per household
		for plot in range(1, self.Choice_plots_HH + 1):
			print("plotNo%s"	 % plot)
			if maptotal(self.Av_cash_plots) <= 0:
				print("no cash for planting")
				# break
			# Set those inputs to zero that are reset for every LU_plot (score-related)
			self.SelCrop = self.Area * scalar(0)  # initial map -> will be overwritten in the loop
			self.LU_LC_index = scalar(0)
			self.CroppingCost_act = scalar(0)
			self.SelCropOld = self.Area * scalar(-1)  # initial map -> will be overwritten in the loop

			# --- Inner loop: Iterate over all potential land covers per plot and select the best option
			for LC_index in range(1, total_LC_Count + 1):
				# Call suitability function to get self.Select_LU und self.Suit
				self.Suit_crop(LC_index)
				# suit_sel_name = "SuiSel%i_"	% LC_index
				# self.report(self.Suit_Sel, suit_sel_name)  # OK 120915

				# --- Calculate non-spatial crop preference factor --------------------------------------------
				# ------ Calculate normalised LC-specific costs for comparison in self.CropScore
				# non-spatial durch mapmaximum. Es sollten ohne mapmaximum aber nur 0 und der Wert der jew Klasse auftreten
				self.Crop_cost_seeds = (ifthenelse(self.LandCover == LC_index, lookupscalar(self.Choice_LU_LUT, 2, self.LandCover) / 10000 * self.Cell_area, 0))  # [Currency / pixel] Costs for planting material
				# self.Crop_cost_seeds = mapmaximum(ifthenelse(self.LandCover == LC_index, lookupscalar(self.Choice_LU_LUT, 2, self.LandCover)/10000 * self.Cell_area, 0)) # [Currency / pixel] Costs for planting material
				# seedcost_name = "seed%i_"	% LC_index
				# self.report(self.Crop_cost_seeds, seedcost_name)	# OK 041015. Auch ohne mapmaximum nur jew Kostenfaktor auf versch Pixeln (LUC) je Zeitschritt
				# self.Crop_cost_fert_unit = ifthenelse(self.LandCover == LC_index, lookupscalar(self.Choice_LU_LUT, 3, self.LandCover), 0)
				# self.Crop_fert_amount = ifthenelse(self.LandCover == LC_index, lookupscalar(self.Choice_LU_LUT, 4, self.LandCover), 0)
				self.Crop_cost_fertiliser = (ifthenelse(self.LandCover == LC_index, self.Crop_cost_fert_unit * self.Crop_fert_amount, 0))  # [Currency / pixel] # Parameterise different fert levels as different LU
				# self.Crop_cost_fertiliser = mapmaximum(ifthenelse(self.LandCover == LC_index, self.Crop_cost_fert_unit * self.Crop_fert_amount, 0))  # [Currency / pixel] # Parameterise different fert levels as different LU
				# fertcostname = "ferti%i_"	% LC_index
				# self.report(self.Crop_cost_fertiliser, fertcostname)	# OK 041015
				self.Crop_cost_pesticides = (ifthenelse(self.LandCover == LC_index, lookupscalar(self.Choice_LU_LUT, 4, self.LandCover), 0))  # [Currency/pixel]
				# self.Crop_cost_pesticides = mapmaximum(ifthenelse(self.LandCover == LC_index, lookupscalar(self.Choice_LU_LUT, 5, self.LandCover), 0))	# [Currency/pixel]
				# pestname = "pest%i_"	% LC_index
				# self.report(self.Crop_cost_pesticides, pestname)	# OK 041015
				self.Crop_work_req = ifthenelse(self.LandCover == LC_index, lookupscalar(self.Choice_LU_LUT, 5, self.LandCover), 0)
				self.Cost_paid_labour = (ifthenelse(self.LandCover == LC_index, max(0, (self.Crop_work_req - self.Unpaid_labour_for_Choice) * self.Payment_work_manday), 0))  # [Currency / pixel] # OK
				# self.Cost_paid_labour = mapmaximum(ifthenelse(self.LandCover == LC_index, max(0, (self.Crop_work_req - self.Unpaid_labour_for_Choice) * self.Payment_work_manday), 0))  # [Currency / pixel] # OK
				# labor_name = "labor%i_"	% LC_index
				# self.report(self.Cost_paid_labour, labor_name)	# OK 041015
				# Eleganter, wenn vorher alle LC_Index Klausel haben:
				# self.CroppingCost_LC = self.Crop_cost_seeds + self.Crop_cost_fertiliser + self.Crop_cost_pesticides + self.Cost_paid_labour	#[currency/pixel]
				# self.CroppingCost_LC = self.Area * (ifthenelse(self.LandCover == LC_index, self.Crop_cost_seeds + self.Crop_cost_fertiliser + self.Crop_cost_pesticides + self.Cost_paid_labour, 0))	#[currency/pixel]
				# Non-spatial costs per LU, temporally stable
				self.CroppingCost_LC = self.Area * mapmaximum(ifthenelse(self.LandCover == LC_index, self.Crop_cost_seeds + self.Crop_cost_fertiliser + self.Crop_cost_pesticides + self.Cost_paid_labour, 0))  # [currency/pixel]
				# CroppingCost_LC_name = "CCoLC%i_" % LC_index		# output needed for cost calculation
				# self.report(self.CroppingCost_LC, CroppingCost_LC_name) # OK 160915
				self.Crop_cost_norm = ifthenelse(self.LandCover == LC_index, 1 - self.CroppingCost_LC / self.Crop_cost_max, 0)  # the lower the better: "1 - ..."
				# self.Crop_cost_norm = mapmaximum(ifthenelse(self.LandCover == LC_index, 1 - self.CroppingCost_LC / self.Crop_cost_max, 0))   # the lower the better: "1 - ..."
				# Crop_cost_norm_name = "CCostn%i_"	 % LC_index
				# self.report(self.Crop_cost_norm, Crop_cost_norm_name) # OK 120915
				# self.Crop_revenue_exp wird oben �ber bestehende LC errechnet, dann werden diese LC hier nacheinander aufgerufen
				# Schwankungen ueber die Jahre schwer zu beurteilen, weil im Moment nur eine konstanten yield map vorliegt, dh bei LUC werden yields und LU gemischt
				self.Crop_revenue_exp = self.Area * mapmaximum(ifthenelse(self.LandCover == LC_index, self.Crop_price * areaaverage(self.Exp_Yield, self.LandCover), 0))  # [Currency/ha] average expected revenue per LU (Price * average yield of last year)
				Crop_revenue_exp_name = "revexp%i_"	 % LC_index
				self.report(self.Crop_revenue_exp, Crop_revenue_exp_name)  #
				# spatial zum Testen
				# Rev_test = ifthenelse(self.LandCover == LC_index, self.Crop_price * areaaverage(self.Exp_Yield, self.LandCover), 0)
				# Rev_test_name = "revtst%i_"	% LC_index
				# self.report(Rev_test, Rev_test_name)
				self.Crop_revenue_norm = scalar(10)#ifthenelse(self.Crop_revenue_max == 0, 0,
				# mapmaximum(ifthenelse(self.LandCover == LC_index, self.Crop_revenue_exp / self.Crop_revenue_max, 0)))
				# Original self.Crop_revenue_norm = self.Area * mapmaximum(ifthenelse(self.LandCover == LC_index, self.Crop_price * areaaverage(self.Exp_Yield, self.LandCover)/self.Crop_revenue_max, 0))
				# Crop_rev_name = "CRevn%i_" % LC_index
				# self.report(self.Crop_revenue_norm, Crop_rev_name) # OK 120915

				# self.CropScore = (self.Crop_revenue_norm * self.Crop_w_profit - self.Crop_cost_norm * self.Crop_w_costs - self.Crop_risk * self.Crop_w_risk + self.Crop_knowl * self.Crop_w_knowl)
				# self.CropScore = self.Area * mapmaximum(self.Crop_revenue_norm * self.Crop_w_profit - self.Crop_cost_norm * self.Crop_w_costs - self.Crop_risk * self.Crop_w_risk + self.Crop_knowl * self.Crop_w_knowl)
				# Geringfuegige Schwankungen aufgrund unterschiedlicher erwarteter Revenues (vermutlich wg gleicher Av_yields trotz LUC)
				self.CropScore = self.Area * mapmaximum(ifthenelse(self.LandCover == LC_index, self.Crop_revenue_norm * self.Crop_w_profit - self.Crop_cost_norm * self.Crop_w_costs - self.Crop_risk * self.Crop_w_risk + self.Crop_knowl * self.Crop_w_knowl, 0))
				# Score_name = "CrScLC%i_"	 % LC_index
				# self.report(self.CropScore, Score_name)  # non-spatial; OK 140915

				# --- Korrekte Reihenfolge: self.CroppingCost_plots (input fuer self.SelCrop), self.SelCrop, self.LU_LC_index, self.CroppingCost_act, self.SelCropOld ---
				# --- Score including suitability and Select_LU (access to land) --------------------------------
				# Score for eligible plots, i.e. those that are in the resp HH Choice rank, accessible, suitable, and affordable (incl pot loans). Others are set -1 (0 are eligible but unattractive plots)
				# Pr�fen: pcrand(self.Select_LU <= 1, self.Suit == 1) m�sste durch self.Suit_Sel ersetzt werden k�nnen, dies m�sste dann aber vor dem loop = 0 gesetzt werden
				# self.SelCrop = ifthenelse(pcrand(self.Plot_qc_HH_order == plot, self.LandCover == LC_index), ifthenelse(pcrand(self.Select_LU == 1, self.Suit == 1), ifthenelse(self.Av_cash_plots - self.CroppingCost_LC >= 0, self.CropScore, -1), -1), -1)
				# Kann dieser plot gew�hlt werden?
				# Wird gewählt? > 0 = yes, 0 too costly, -1 not suitable, -2 not a choice plot 
				self.SelCrop = ifthenelse(self.Plot_qc_HH_order == plot, ifthenelse(pcrand(self.Suit_Sel == 1, self.Av_cash_plots >= self.CroppingCost_LC), self.CropScore, -1), -2)
				# self.SelCrop = ifthenelse(self.Plot_qc_HH_order == plot, ifthenelse(pcrand(self.Select_LU <= 1, self.Suit == 1), ifthenelse(self.Av_cash_plots - self.CroppingCost_LC >= 0, self.CropScore, -1), -1), -1)
				# sel_name = "SelLC%i_" % LC_index
				# self.report(self.SelCrop, sel_name) 	# scheint OK, self.LandCover == LC_index war falsch, weil es sich auf die derzeitige Land cover map bezog

				# --- Assign LC_index to crop with currently highest score --------------------------------------
				self.LU_LC_index = ordinal(ifthenelse(pcrand(self.Plot_qc_HH_order == plot, self.SelCrop > self.SelCropOld), LC_index, self.LU_LC_index))
				# self.LU_LC_index = ordinal(ifthenelse(pcrand(self.Plot_qc_HH_order == plot, self.LandCover == LC_index), ifthenelse(self.SelCrop > self.SelCropOld, LC_index, self.LU_LC_index), self.LU_LC_index))
				# LU_name = "LU_LC%i_" % LC_index
				# self.report(self.LU_LC_index, LU_name)  # OK
				self.CroppingCost_act = ifthenelse(self.Plot_qc_HH_order == plot, ifthenelse(pcrand(self.SelCrop > self.SelCropOld, self.Suit_Sel == 1), self.CroppingCost_LC, self.CroppingCost_act), self.CroppingCost_act)
				# self.CroppingCost_act = ifthenelse(self.Plot_qc_HH_order == plot, ifthenelse(pcrand(self.LU_LC_index > 0, self.Suit_Sel == 1), self.CroppingCost_LC, self.CroppingCost_act), self.CroppingCost_act)
				# CrCo_LC_Name = "crcoLA%i_"	 % LC_index
				# self.report(self.CroppingCost_act, CrCo_LC_Name)  # OK
				# Work_req_plot = ifthenelse(self.SelCrop > self.SelCropOld, lookupscalar(self.Choice_LU_LUT, 6, self.LandCover_New)/10000 * self.Cell_area, Work_req_plot)
				# Nicht ueber LC_index iterieren, sonst wird nie ueberschrieben, kein Vergleich kommt zustande
				self.SelCropOld = ifthenelse(self.Plot_qc_HH_order == plot, ifthenelse(scalar(self.SelCrop) > self.SelCropOld, self.SelCrop, self.SelCropOld), 0)
				# selscore_name = "SelOl%i_"	% LC_index
				# self.report(self.SelCropOld, selscore_name)	# OK
			# Show resulting inner loop values for each outer loop round
			# Score_name = "prefpl%i_"	% plot
			# self.report(self.CropScore, Score_name)
# Unklar: Aus welchem Durchgang des loops werden self.LU_LC_index Werte in LU_Plot_Index übertragen? Muss Runde 8 kumulativ sein. 
			# self.LU_Plot_index = ifthenelse(self.Plot_qc_HH_order == plot, ifthenelse(self.LU_LC_index >= ordinal (0), self.LU_LC_index, self.LU_Plot_index), 0)
			# Jetzt wird der jeweils attraktivste LU des inneren loops auf den jeweiligen farmer plot überschrieben, hierbei werden die farmer plots kumulativ abgebildet 
			self.LU_Plot_index = ifthenelse(self.LU_LC_index > ordinal (0), self.LU_LC_index, self.LU_Plot_index)
			# LU_plot_name = "LUplot%i_" % plot
			# self.report(self.LU_Plot_index, LU_plot_name)  # Kumulativ ?ber alle plot Runden
			# ------- Cost calculation ----------------------------------------------------
			# Calculate costs of selected land use
			# Costs of last round are not shown, otherwise they would be double-accounted for in self.Av_cash_plots
			self.CroppingCost_plots = ifthenelse(self.Plot_qc_HH_order == plot, ifthenelse(self.LU_Plot_index > 0, self.CroppingCost_act, self.CroppingCost_plots), 0)
			# Crop_Cost_name = "CrCoPl%i_"	 % plot
			# self.report(self.CroppingCost_plots, Crop_Cost_name)  # OK: LU_plot und self.CroppingCost_act werden hier kombiniert, no cost LU erscheinen nicht
			self.CroppingCost_plots_Cum = self.CroppingCost_plots_Cum + self.CroppingCost_plots
			# self.report(self.CroppingCost_plots_Cum, "crcocum")

			# ------- Land cover change ----------------------------------------------------
			# In each Choice plot round, the best LC scores overwrite current LU
			self.LandCover_New = ifthenelse(self.Subsist_plots_HH_ID != ordinal (0), self.StapleCropID, ifthenelse(self.LU_Plot_index != ordinal (0), self.LU_Plot_index, self.LandCover))  # overwrites the old LCs on choice and subsistence plots with the new ones
			LandCover_Name = "LCYear"
			# self.report(self.LandCover_New, LandCover_Name)
			self.report(self.LandCover_New, "LCYear")

			# ------ Work balance for next round ---------------------------------------------
			# Plot_qc_HH_order scheint der falsche Filter zu sein
			# Work_req_plot = ifthenelse(self.Plot_qc_HH_order == plot, lookupscalar(self.Choice_LU_LUT, 6, self.LandCover_New)/10000 * self.Cell_area, Work_req_plot)
			# Work_name = "work_plot%s"	% plot
			# self.report(Work_req_plot, Work_name)
			# self.report(Work_req_plot, "work_req")	# OK

			# Update remaining HH resources after implementation of cropping activities on one plot; areaminimum levels all plots and the HH pixel to farm level
			self.Av_cash_plots = areaminimum(ifthenelse(self.Plot_qc_HH_order == plot, self.Av_cash_plots - self.CroppingCost_plots, self.Av_cash_plots), self.Combine_plot_HH_ID)  # korrekt kombiniert
			# Cash_plot_name = "cashPl%i_"	% plot
			# self.report(self.Av_cash_plots, Cash_plot_name)	# OK: Test self.Av_cash_plots = Av_cash_ini - self.CroppingCost_plots; Abnahme von Plot 1 auf Plot 2 und 3 im selben Zeitschritt korrekt
			# ------- Update available labour ----------------------------------------------------
			# Labour is not accumulated after the loop and thus not carried over to the next year
			# self.Unpaid_labour_for_Choice = ifthenelse(self.Combine_plot_HH_ID > 0, areaminimum(ifthenelse(self.Plot_qc_HH_order == plot, max(0, self.Unpaid_labour_for_Choice - Work_req_plot), self.Unpaid_labour_for_Choice), self.Combine_plot_HH_ID), 0)
			# Labour_name = "self.Unpaid_labour_for_Choice%s" % plot
			# self.report(self.Unpaid_labour_for_Choice, Labour_name)	# reports available labour after each loop step/LC to plot assignment

		# Check for changes (show new LC values of changed pixels):
# Hier stand ursprünglich statt self.LandCover "landcover.map"
		self.Check_LC_change = ifthenelse(self.LandCover != self.LandCover_New, self.LandCover_New, 0)
		self.report(self.Check_LC_change, "change")  # OK
		# Assign cash (including loans) and debts only to household-pixels again:
		self.CroppingCost_HH = ifthenelse(self.Combine_plot_HH_ID > 0, areamaximum(self.CroppingCost_plots_Cum, self.Combine_plot_HH_ID), 0)
		# self.report(self.CroppingCost_HH, "crcostHH")
		# Nur ein Test, sollte den gleichen output liefern wie self.Debts_HH darunter:
		# Debts_check = ifthenelse(self.Household_ID > 0, areamaximum(max(0, self.CroppingCost_HH - Av_cash_plots_ini - self.Credit_line), self.Combine_plot_HH_ID), 0)
		# self.report(Debts_check, "testdebt")
		self.Debts_HH = ifthenelse(self.Household_ID > 0, max(0, self.CroppingCost_HH - self.Av_cash_HH - self.Credit_line), 0)
		# self.report(self.Debts_HH, "debts1_")
		self.Debts_HH = ifthenelse(self.Household_ID > 0, self.Debts_HH, 0)
		# self.report(self.Debts_HH, "debts2_")
		self.Av_cash_HH = ifthenelse(self.Household_ID > 0, self.Av_cash_plots, 0)
		# self.report(self.Av_cash_HH, "avc3_")
		self.Year = self.Year + scalar(1)
		self.report(self.Year, "year")
		self.LandCover = self.LandCover_New

		# ------- Debt service ---------------------------------------------------------
		self.Debts_HH = ifthenelse(self.Household_ID > 0, self.Debts_HH * (1 + self.Interest_rate), 0)
		# self.report(self.Debts_HH, "debts3_")	# OK
		self.Debt_service = min(0.5 * self.Debts_HH, 0.2 * self.Av_cash_HH)  # [Currency per HH]
		# self.report(self.Debt_service, "debtserv")   # OK
		self.Debts_HH = self.Debts_HH - self.Debt_service
		# self.report(self.Debts_HH, "dbtsSrvd")	# OK
		# self.Av_cash_HH balance needed here as credit_line is calculated after debt service
		self.Av_cash_HH = max(0, self.Av_cash_HH - self.Debt_service)
		self.report(self.Av_cash_HH, "avc_hh")	# OK

		# ------ Remaining free land ---------------------------------------------------
		self.Free_land = ifthenelse(pcrand(self.Private_cropland == 1, pcrand(boolean(self.Subsist_plots_HH_ID < 1), boolean(self.Choice_plots_HH_ID < 1))), boolean(1), 0)
		# self.report(self.Free_land, "free4sub")
		self.Free_area = mapmaximum(areaarea(ifthen(self.Free_land == 1, boolean(1))))  # [m^2]
		# self.report(self.Free_area, "freeArSu")
		# Test: pcrcalc test.map=boolean(if(subsist_hh_id.map gt 0 and free_prel1.map eq 1,1,0))
		# Test: pcrcalc test.map=boolean(if(choice_hhid.map gt 0 and free_prel1.map eq 1,1,0))
		# Test: pcrcalc test.map=boolean(if(subsist_hh_id.map gt 0 and choice_hhid.map eq 1,1,0))

		# ----------------------------------------------------------------------------------
		# ------- Subsistence plots --------------------------------------------------------
		# ----------------------------------------------------------------------------------
# 5-Jahres-Mittel berechnen
		# Orig: self.Staple_av_yield = mapmaximum(ifthenelse(self.Staple_main_bool == 1, areaaverage(self.Act_Yield, self.Staple_main_bool), 0))  # [Mg ha-1] Non-spatial average yield of the staple crop - this is updated annually
		self.Staple_av_yield = mapmaximum(ifthenelse(self.Staple == 1, areaaverage(self.Act_Yield, boolean(self.Staple)), 0))  # [Mg ha-1] Non-spatial average yield of the staple crop - this is updated annually
		# self.Staple_av_yield = areaaverage(ifthenelse(self.Staple_main_bool == 1, self.Act_Yield, 0), self.Staple_main_bool) # [Mg ha-1] Average yield of the staple crop - this is updated annually
		# self.report(self.Staple_av_yield, "stapyiel")	# von Hand nachrechnen: pcrcalc test.map=if(landcover.map eq 4,areaaverage(yieldc00.365,landcover.map),0)
		# self.Subsist_area_demand_tot = mapmaximum(self.Req_food_person * self.Population / (self.Staple_av_yield * (1 - self.Loss_postharv)))  # [ha y-1] non-spatial; area required to produce enough food, considering postharvest losses
		# self.report(self.Subsist_area_demand_tot, "subArTot") # non-spatial
		# Achtung! self.Subsist_demand_new ist in self.Subsist_area_demand_tot bereits enthalten
		self.Subsist_demand_new = max(0, mapmaximum(self.Req_food_person * self.Population_new / (self.Staple_av_yield * (1 - self.Loss_postharv))))  # [ha y-1]
		# self.report(self.Subsist_demand_new, "subDemNw") # OK
		if self.Free_area / 10000. < self.Subsist_demand_new:
			self.call_back_function("No area left for additional subsistence plots")
		self.Subsist_pix_demand_new = roundoff(self.Subsist_demand_new * 10000 / cellarea())
		# self.report(self.Subsist_pix_demand_new, "subpix_N") # OK
		# self.Subsist_area_HH = self.Subsist_area_demand_tot / self.Households_total # [ha y-1 household-1]
		# self.report(self.Subsist_area_HH, "subAreHh") # OK
		# Subsist_area_HH_new = self.Subsist_demand_new/self.Households_new # [ha y-1 household-1]	# Rundungsfehler, sollte eigentlich gleich gro? sein wie Subsist_area_HH
		# self.report(Subsist_area_HH_new, "subst_area_hh_new")
		# self.Subsist_pixels_HH = roundup(self.Subsist_area_HH * 10000 / cellarea())  # [number of pixels in a given year]	hier koennte auch roundoff stehen
		# self.report(self.Subsist_pixels_HH, "subPixHH") # OK
		# Subsist_pixels_HH_new = roundup(Subsist_area_HH_new * 10000/cellarea())  # [number of pixels in a given year]
		# self.report(self.Subsist_pixels_HH, "subst_pix_new_hh")

		# ------ Spatially allocate subsistence plots to HH ----------------------------
		# self.report(self.Suit_Staple, "staple")	# OK 080915
		self.Subsist_plots_spread = ifthenelse(pcrand(self.Free_land == 1, self.Suit_Staple == 1), spread(self.Residential, 0, 1), 0) # Spread nach Entfernung vom Dorf, spread selbst vergibt keine Null
		self.Subsist_plots_rank = ifthenelse(self.Subsist_plots_spread > 0, order(1 - 1. / self.Subsist_plots_spread), 0)  # Ranking = Vergabe ganzzahliger Nummern für spread Pixel
		# self.report(self.Households_new, "hhnewtst")
		if mapmaximum(self.Households_new) > 0:
			self.Subsist_plots_HH_ID = ifthenelse(pcrand(self.Households_new > 0, self.Subsist_plots_HH_ID == 0),
			ordinal(ifthenelse(pcrand(self.Subsist_plots_rank <= self.Subsist_pix_demand_new, self.Subsist_plots_rank > 0),
			self.Households_total + (self.Subsist_plots_rank % self.Households_new) + 1, 0)), self.Subsist_plots_HH_ID)
			# self.report(scalar(self.Subsist_plots_HH_ID), "subHHID")  # Maximum wie das der HH - OK. HH können verschieden  viele Pixel haben, sollte aber je HH über Zeit gleich bleiben
		# self.report(maptotal(scalar(boolean(self.Subsist_plots_HH_ID))), "ckSubAre")	# Check total number of subsistence pixels	# OK 080915

		# ------ Expansion of choice plots ---------------------------------------------
		self.notUsed = ifthenelse(pcrand(scalar(self.Subsist_plots_HH_ID) == 0, scalar(self.Choice_plots_HH_ID) == 0), boolean(1), 0)
		self.Free_land = ifthenelse(pcrand(self.Free_land == 1, self.notUsed == 1), boolean(1), 0)
		# self.report(boolean(self.Free_land), "free4cho")	# Fläche plausibel, Abnahme nicht zw time step 
		# Orig: self.Free_area = mapmaximum(areaarea(ifthen(self.Free_land == 1, boolean(1))))  # [m^2] Non-spatial
		self.Free_area = maptotal(scalar(self.Free_land))  # [m^2] Non-spatial
		# self.report(self.Free_area, "freeArCh")	# Größenordnung [m^2] plausibel, nimmt ab. 
		self.Choice_pot_area_Tot = self.Choice_pot_pix_HH * self.Cell_area / 10000 * self.Households_total  # [ha y-1] capacity of all households to farm land, will be farm-specific, depending on resources, in the future.
		# self.report(self.Choice_pot_area_Tot, "choCpA2T")	# OK 11112015
		self.Choice_area_pot = min(self.Free_area / 10000, self.Choice_pot_area_Tot)  # [ha y-1] non-spatial
		# self.report(self.Choice_area_pot, "choi2are")	# OK 11112015
		self.Choice_pixels = roundoff(self.Choice_area_pot * 10000 / cellarea())  # [overall number of pixels in a given year]
		# self.report(self.Choice_pixels, "choipix")	# OK
		
		self.Choice_spread = ifthenelse(self.Suit_Sel == 0, 0, ifthenelse(self.Free_land, spread(self.Residential, 0, 1), 0))  # [], spread based on distance Choice_pot Pixel !> 0 # Null wird von spread-Funktion nicht vergeben!
		# self.report(self.Choice_spread, "choiSprd") # OK, alle free_4_choice und SuitSel Flaechen scheinen belegt, aber nichts darueber hinaus
		self.Choice_plots_rank = ifthenelse(self.Choice_spread > 0, order(1 - 1. / self.Choice_spread), 0)  # spreaded pixels ranked (integers)
		# self.report(self.Choice_plots_rank, "choRankN") # OK
		self.Choice_pot_area_new_Tot = self.Choice_pot_pix_HH * self.Cell_area / 10000 * self.Households_new  # [ha y-1] capacity of all households to farm land, may be farm-specific, depending on resources, in the future
		# self.report(self.Choice_pot_area_new_Tot, "choCpA3T")   # [ha y-1] non-spatial
		self.Choice_area_new = min(self.Free_area, self.Choice_pot_area_new_Tot)  # [ha y-1] non-spatial
		# self.report(self.Choice_area_new, "choAreaN")
		self.Choice_area_new_nonspat = mapmaximum(self.Choice_area_new)
		if self.Free_area / 10000. < self.Choice_area_new_nonspat:
			print("No area left for additional choice plots")
		self.Choice_pixels_new = roundoff(self.Choice_area_new * 10000 / cellarea())  # [overall number of pixels of all HH in a given year]
		# self.report(self.Choice_pixels_new, "choPixN")
		# Test = ordinal(ifthenelse(pcrand(self.Choice_plots_rank <= self.Choice_pixels_new, self.Choice_plots_rank > 0), self.Households_total + (self.Choice_plots_rank % self.Households_new) + 1, 0))
		# self.report(Test, "test")
		# Evtl diesen Block an dynamic Anfang (inkl self.free_land und subsist plots) stellen? Dann k�nnte auch der Block im initial wieder raus
		if mapmaximum(self.Households_new) > 0:
			self.Choice_plots_HH_ID = ifthenelse(pcrand(self.Households_new > 0, self.Choice_plots_HH_ID == 0),
			ordinal(ifthenelse(pcrand(self.Choice_plots_rank <= self.Choice_pixels_new, self.Choice_plots_rank > 0),
			self.Households_total + (self.Choice_plots_rank % self.Households_new) + 1, 0)), self.Choice_plots_HH_ID)
		# self.report(scalar(self.Choice_plots_HH_ID), "choiHHID")  # Stimmt jetzt 11112015, keine Zunahme der Anzahl neuer plots mit der Zeit
		# self.report(maptotal(scalar(boolean(self.Choice_plots_HH_ID))), "ckChoAre")	# OK 080915

		self.Population_new = ifthenelse(mapmaximum(self.Households_total) <= maptotal(scalar(self.Residential)), self.Pop_growth + self.Migration, 0)  # [persons] self.Population in the modelled area
		# self.report(self.Population_new, "pop_new")	# OK 080915
#		self.Population = self.Population + self.Population_new
		# output is at beginning of the next round
		self.Population = self.Population + ifthenelse(mapmaximum(self.Households_total) <= maptotal(scalar(self.Residential)), roundoff(self.Population_new), 0)

		if mapmaximum(self.Households_total) > maptotal(scalar(self.Residential)):
			self.call_back_function("Residential area occupied, no further population growth")
		self.Households_new = roundoff(self.Population_new / self.Persons_household)
		# self.report(self.Households_new, "hh_new") # non-spatial	# OK 080915
		
		if self.init_output_flag:
			self.init_outputs(locals())
			self.init_output_flag = False

		self.generate_timesseries_output(self.testpoint_output_list,	locals())
		self.generate_timesseries_output(self.total_output_list,		locals())

		self.generate_map_outputs(self.daily_output_list,			   locals())

		# Choice laeuft nur Jaehrlich, also muss jeden Durchlauf aufgerufen werden ...
# 		if self.currentTimeStep() % 365 == 0:
		self.generate_map_outputs(self.yearly_output_list,		  locals())
		
		if self.debug_mode:
			self.debug_maps(locals())
			
		self.call_back_time_steps(timeStep=self.currentTimeStep(), nrTimeSteps=self.nrTimeSteps(), choiceModel=self, SecondCrop=True)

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
				counter +=1
				print("{0}, {1}".format(key, counter))


		import sets
		print(len(sets.Set(te)))
		print(sets.Set(te))
		if self.currentTimeStep() == 1 or  self.currentTimeStep() == 10 :
			if self.currentTimeStep() == 1:
				if not os.path.exists("./_Debug"):
					os.mkdir("./_Debug")
				file_name = "./_Debug/1-AreaMap_NaN_Bool.map"
				self.area_num_as_nan = numpy.isnan(pcr2numpy(self.AreaScal, numpy.nan))
				report(numpy2pcr(Scalar, self.area_num_as_nan, 0), file_name)

			
			n = numpy.isnan(pcr2numpy(self.AreaScal, numpy.nan))
			n[0,0] = n[0,1] = n[1,0]
			n[int(n.shape[0] / 2), int(n.shape[1] / 2)] = not n[int(n.shape[0] / 2), int(n.shape[1] / 2)]# = not n[int(n.shape[0] / 2), int(n.shape[1] / 2)]
			self.TEST_VARIABLE = numpy2pcr(Scalar, n, 1)
		else:
			self.TEST_VARIABLE = None

		s = time.time()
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
				myarray = pcr2numpy(a_map, numpy.nan)
				myarray[0,0] = myarray[0,1] = myarray[1,0]
				new_map = numpy.isnan(myarray)
				if not numpy.any(new_map):
					continue
				new_map[0,0] = new_map[0,1] = new_map[1,0]
				if not (area_num_as_nan == new_map).all():
					if not a_map.isSpatial():									  
						continue
					counter +=1
					file_name = "./_Debug/TS_{0}_chronological_sequence_{1}_{2}.map".format(self.currentTimeStep(), counter, name)
					file_name_test = "./_Debug/TS_{0}_chronological_sequence_{1}_{2}_original.map".format(self.currentTimeStep(), counter, name)
	#				 report(numpy2pcr(Scalar, new_map, 0), file_name)
					report(a_map, file_name_test)
					if "TEST_VARIABLE" in name:
						continue 
					
					validate_false_map = True
			else:
				print("Ups Map not in locals but in self._Field_members")
		
		if validate_false_map:
			self.call_back_function("Debugmode: discovered a missing value in a map.")
			self.call_back_function("Debugmode: please look in folder \"maps\_Debug\" for further information.")
			self.call_back_function("Debugmode: The model run will stop now ....")
			self.call_back_function("Debugmode: Please wait ...")
			self.stopModel()
			
	def call_back_function(self, print_message):
		print(print_message)

	def stopModel(self):
		self._cancel_this_run = True
		
	def markAsRunning(self, start_run):
		if start_run:
			with open("./.choice_is_running", 'w') as f:
				f.write("")
		else:
			if os.path.exists("./.choice_is_running"):
				os.remove("./.choice_is_running")
				

	def premcloop(self):		
		pass


			
	def postmcloop(self):
# 		self.call_back_function("copy outputs start") 
# 		sensitivityRun = False
# 		if self.dict_args.has_key('SensitivityRun'):
# 			sensitivityRun = self.dict_args['SensitivityRun']
# 		
# 		folder = ""
# 		if sensitivityRun:
# 			if self.dict_args.has_key("analyse_name"):
# 				folder = self.dict_args["analyse_name"]
# 			
# 		for i in range(self.nrSamples()):
# 			
# 			# src ist der Ordner in maps
# 			src = "./{0}".format(i + 1)
# 			# ziel ist der Ordner in der Analyse, Outputs
# 			
# 			#tmp_dest ist der umbenannte alte Ordner falls es ohn schon gibt Umbennen und dann lÃ¶schen ist oft besser fals das lÃ¶schen fehlschlÃ¤gt. Umbennnen geht meistens
# 			if sensitivityRun:
# 				s = "{0}".format(i+1)
# 				s = s.rjust(3, "0")
# 				dest = str("./" + folder + "/OutputsCHOICE/{0}").format(s)
# 				tmp_dest_folder = str("./" + folder + "/OutputsCHOICE/_{0}").format(i+1)
# 			else:
# 				dest = str("./OutputsCHOICE")
# 				tmp_dest_folder = str("./_OutputsCHOICE")
# 				
# 			if os.path.exists(dest):
# 				try:
# 					shutil.move(dest, tmp_dest_folder)
# 					shutil.rmtree(tmp_dest_folder)
# 				except IOError as why:
# 					self.call_back_function(str(why))
# 					
# 			self.call_back_function("Move folder: Index: {0} - from: {1} to: {2}".format(i + 1, src, dest))
# 			if os.path.exists(src) and not os.path.exists(dest):
# 				try:
# # 					shutil.move(src, dest)
# 					self.copy_and_overwrite(src, dest)
# 				except(IOError, WindowsError) as why:
# 					self.call_back_function("Error occurred: {0} -- {1}".format(src, dest))
# 					self.call_back_function(str(why))
# 					
# 		src = "./../settings.xml"
# 		dest = "./OutputsCHOICE/settings_backup.xml"
# 		if os.path.exists(src) and os.path.exists("./OutputsCHOICE"):
# 			try:
# 				self.call_back_function("copy Settings.xml in output as settings_backup.xml")
# 				shutil.copyfile(src, dest)
# 			except (IOError, WindowsError) as why:
# 				self.call_back_function("Error occurred copy {0} -->> {1}".format(src, dest))
# 				self.call_back_function(str(why))
				
		self.markAsRunning(False)

		self.call_back_function("End")

	def copy_and_overwrite(self, from_path, to_path):
	    if os.path.exists(to_path):
	        shutil.rmtree(to_path)
	    shutil.copytree(from_path, to_path)

def stand_alone_callback(print_message):
    print(print_message)
    
    
def stand_alone_callback_time_steps(timeStep, nrTimeSteps, choiceModel, SecondCrop):
    print(SecondCrop)
    print(timeStep)
    print(nrTimeSteps)
    print(choiceModel)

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

if __name__ == "__main__":
	mapPath = r'C:\Users\cm\Desktop\La_Danta_Calibration backup\Baseline\maps'
	# mapPath = r'E:\LUCIA\code\develop\Choice\choice python\Choice release IC Nov 2014\minimum fileset'
	path_to_sceanrio = os.path.normpath(mapPath)
	if os.path.exists(path_to_sceanrio):
		os.chdir(path_to_sceanrio)
	
	
	d = get_stand_alone_parameter(path_to_sceanrio)
	myModel = Choice("area.map", stand_alone_callback, stand_alone_callback_time_steps, **d)
	dynModelFw = DynamicFramework(myModel, lastTimeStep=7, firstTimestep=1)
	dynModelFw.run()

	# --- Delete temporary outputs ----------
	path = os.curdir
	file_list = os.listdir(path)
	for file in file_list:
		if file.startswith('CrReve') or file.startswith('CrCoLC'):
			os.remove(file)

# To do:
# Maisanbau über mehrere Jahre erzeugen
# Schulden erzeugen
# Unklar: Was geschieht auf den plots, die nicht expandieren? Dort sollte auch optimiert werden, da ja keine Rotation vorliegt.
# Alle mapmaximum durch eine andere Transformation in non-spatials ändern, sonst gibt es bei booleanischen Probleme, wenn die Mehrheit der Pixel nicht den gefragten Wert hat!
# GUI comment streamorder: Give minimum streamorder that can be navigated
# negatives Bev.wachstum testen, plots muessten in Familienbesitz bleiben aber nicht mehr bewirtschaftet werden 
# self.Subsist_area_demand_tot kann zwischen Jahren abnehmen, wenn die Ertr�ge steigen (wird langsam gehen, sobald Ertr�ge �ber 5 Jahre expectation gemittelt werden
# Dann sollten die plots aber trotzdem den selben HH zugeordnet bleiben (aber Brache werden? Oder choice plots?)
# if maptotal(self.Av_cash_plots) <= 0 muss wohl ein areatotal ?ber HH sein (im Moment m?ssen alle HH pleite sein)
# Wie funktioniert die Ressourcenausstattung f?r neue HH?
# Eine Art der Ressourcenausstattung festlegen?
# Exp_Yield sollte als 5-Jahresmittelwert berechnet werden
# Ausstieg und Meldung wenn mehr HH als Residential area vorhanden sind
# Wenn Residential area voll ist, muss Migration = -Popiulation growth werden 
# Betriebe sollten unterschiedlich viele Parzellen haben k?nnnen (Werte f?r Choice_pot_pix_HH aus households.lut statt aus general.lut lesen)
# LC_index aus Tabelle auslesen, so dass er nicht anf?llig f?r Nullwerte und L?cken ist. Liste mit LC_index erstellen wie im LUCgenerator
# Clean comments
# Consider case of pure subsistence (no choice plots) - how to parameterise? # Set Choice_pot_pix_HH to zero for pure subsistence sites (no choice plots), not yet operable
# Consider the case in plot allocation that choice production has priority over subsistence production
# calculate profit as revenue - costs (may be negative, what happens if the best choice has negative profit?)
# calculate present value: PV = (Currency)/((1+n)^Year), where n is the discount factor = interest rate. Is this really needed? Costs and revenues are calculated for one year only. Cash, debts, loans might undergo depreciation, but should PV considered?
# include off-farm labour to income
# self.Crop_price etc sollten sich ?ber die Jahre ?ndern k?nnen
# Mark values that come directly from GUI (not lut)
# Gauss Geschichte sauber testen und ggf aktivieren
# Concept for > 1 year and interaction with LUCIA (e.g. do plots remain with the same household, do subsistence plots remain the same etc)
# Av_cash_ini sollte aus lut kommen: Nur wenn per HH, nicht f?r allgemeinen Av_cash_ini
# capacity of all households to farm land, will be farm-specific, depending on resources, in the future
# self.LandCover = ordinal("landcover.map") # erfordert eine Validierung, dass keine Luecken im LC Index vorhanden sind oder direktes Auslesen aus der Legende (oder windowdiversity ueber die gesamte Karte)). Dies sollte schon aus LUCIA gegeben sein.
# Av_cash_ini = scalar(30) Hier sollte der Mittelwert stehen, wenn SD = 1, dann haben alle gleich viel.
# Av_cash_random = ifthenelse(self.Household_ID > 0, random.gauss(Av_cash_ini, 100), scalar(0)) Die Verteilung sollte eher Poisson o.a. sein statt Gauss
# Was geschieht, wenn mehrere crops als Staple_main angegeben werden? Initialisierung von staple crops aus Karte ueber GUI (Subsistence_land_pot)?
# protected areas should be included in the suitability phase
# self.Private_cropland = boolean(lookupscalar(self.Choice_LU_LUT, 14, self.LandCover)) Hier waere es ggf besser eine tenure Karte abzufragen, da Besitz nicht nur an LU gebunden sein muss
# self.Subsist_plots_spread = ifthenelse(self.Suit_Staple == 1, spread(self.Residential, 1, 1), -1) # erst auf former subsistence plots, wenn diese nicht ausreichen, spread Funktion nehmen
# self.Subsist_plots_spread wenn Fl?che (im 1. Jahr) nicht ausreicht
# Negatives popgrowth sollte m?glich sein, aber wo werden die Felder frei?
# Einstweilen muss gepr?ft werden, dass die Summe von Migration und self.Pop_growth nicht < 0 wird.
# Bemerkung in GUI, dass self.Unpaid_labour_for_Choice nur eingegeben wird, wenn Labour for subsistence bereits ber?cksichtigt wurde
# Staples should not be included in crop income - exclude staple price
# # Delete temporary outputs section still needed?
