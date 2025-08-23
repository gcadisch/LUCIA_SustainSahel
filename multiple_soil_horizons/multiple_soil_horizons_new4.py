#!/usr/bin/python2.7
# -*- coding: utf-8 -*-

# Created March 2020 by C Marohn
# Purpose: Dynamic pedotransfer functions; test case for multiple soil horizons called as list
# GUI: Create multiple soil luts, soil1.lut, soil2.lut etc
# Each lut contains the same cols (parameters) over a soil-specific number of rows (horizons H)

import math
import numpy as np
from pcraster import pcr2numpy, readmap, report, lookupscalar, setglobaloption, max, min, ln, exp, boolean,\
					ifthenelse, scalar
from pcraster.framework import DynamicModel, MonteCarloModel

setglobaloption("matrixtable")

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

	def arrange_ini_soil_data(self):
		# Determine number of soil types from soil map, which does not change during a model run; this would work without GUI, too
		# Get PCR soil map
		pcr_soil_map = readmap('soil.map')
		base_map = boolean(pcr_soil_map)
		np_soil_map = pcr2numpy(pcr_soil_map,1e31)
		# In the future, soil map should not be a hard-coded name, but imported from Lucia
		# np_soil_map = pcr2numpy(lupy.SoilUnit,1e31)
		# print(np_soil_map)

		# Extract number of soil units
		n_soils = len(np.unique(np_soil_map))
		# print("# of soil classes: " + str(n_soils))

		# Define a list of soils and fill it with soil identifiers
		Soils = []
		for s in range(1, n_soils + 1):
			# !!! To do: All lut must have the same number of horizons !!!
			# For soil with less horizons, the lowest ones should be parameterised as thickness == 0
			soil_luts = "soil{}.lut".format(s)
			# soil_luts = f"soil{s}.lut"	# Python3
			soil_index = "S{}".format(s)
			# soil_index = f"S{s}"	# Python3
			Soils.append(soil_luts)
			# print(Soils)

			# Read in data from soil-specific luts omitting headers (because these start from 1 for every lut)
			# # Mit genfromtxt kann definiert werden wie nans behandelt werden sollen, mit loadtxt nicht
			# # soil_data = np.genfromtxt(soil_luts, dtype = str, skip_header = 1)
			
			soil_data_nohead = np.loadtxt(soil_luts, dtype = str, skiprows = 1)
			# print("Soil data without header")
			# print(str(soil_data_nohead))
			
			# Delete first col of each lut
			soil_data_skip_col = np.delete(soil_data_nohead, 0, 1)
			# print("Soil data without first col")
			# print(str(soil_data_skip_col))
			
			# Transpose luts
			soil_data_transposed = soil_data_skip_col.T
			# print("Transposed soil data")
			# print(str(soil_data_transposed))
			
			# Reshape all lut into one line per horizon
			a = np.size(soil_data_transposed)
			soil_data_reshaped = np.reshape(soil_data_transposed, a)
			# print("Reshaped soil data soil{}".format(s))
			# print(str(soil_data_reshaped))
			if s == 1:
				# Add new header row
				headers = [np.arange(a) + 1]
				# print("headers:")
				# print(headers)
				soil_data_all = np.append(headers, [soil_data_reshaped], axis = 0)
				# print("First appendix:")
				# print(soil_data_all)

			else:
				soil_data_all = np.append(soil_data_all, [soil_data_reshaped], axis = 0)
		# print("Appended rows:")
		# print(soil_data_all)

		# Add first column and upper left
		first_col = np.arange(n_soils + 1)
		# print("first_col")
		# print(first_col)
		all_soils_lut = np.insert(soil_data_all, 0, first_col, axis = 1)
		all_soils_lut[0,0] = int(-9)
		# print("all_soils_lut")
		# print(all_soils_lut)
		
		# Save to file (for checking)
		# !!! To do: File should allow "generate lut with headers" from GUI !!!
		np.savetxt("soil_lut_all.csv", all_soils_lut, fmt = '%s')
		# np.savetxt("soil_lut_all.csv", all_soils_lut, fmt = '%.5e')	# for numerical data, showing 5 decimals

		# Determine number of horizons from the last lut (all are of equal dimensions)
		all_soil_lut = ("soil_lut_all.csv")
		n_hor = soil_data_nohead.shape[0]
		n_cols = all_soils_lut.shape[1]
		
		# print("number of cols is: " + str(n_cols))
		# print("number of horizons is: " + str(n_hor))

		Horizons = []
		# Initialise lists for each parameter with one element per horizon
		self.thickness = self.stones = bd_adj = self.sand = self.clay = self.soc = self.nt = self.nmin\
		= self.pbray = self.p_sorp = self.kav = self.ph = self.theta = self.ksat_parent = self.p_parent = self.k_parent\
		= som = pwp_approx = self.pwp = fc_approx1 = fc_approx2 = ac_approx1 = ac_approx2 = ac_fc_sum = sand_adj\
		= sat_adj = bd_matrix_om = bd_mat = self.tpv = poros_change_fac = fc = ac_comp = lambd = stones_wt\
		= gravel_red_fac_ksat = ksat = tension_b = tension_a = psiE_approx1 = psiE = avFC = bd\
		= air_entry_to_fc = self.lower_bound = self.top_soil = [None] * n_hor
		# print("self.top_soil is: " + str(self.top_soil))
		
		for h in range(1, n_hor + 1):
	# In neuer GUI umstellen, so dass Parameter ohne hor hinten stehen (falls noch nötig, ggf auch andere Eingabe machen?)
			self.thickness[h] = lookupscalar(all_soil_lut, h, pcr_soil_map)  # [cm]
			report(self.thickness[h], "thck_H{}.map".format(h))
			self.stones[h] = lookupscalar(all_soil_lut, n_hor+h, pcr_soil_map)  # [% vol]
			bd_adj[h] = lookupscalar(all_soil_lut, 2 * n_hor + h, pcr_soil_map)  # []
			self.sand[h] = lookupscalar(all_soil_lut, 3 * n_hor + h, pcr_soil_map)  # []
			self.clay[h] = lookupscalar(all_soil_lut, 4 * n_hor + h, pcr_soil_map)  # []
			self.soc[h] = lookupscalar(all_soil_lut, 5 * n_hor + h, pcr_soil_map)  # [%]
			self.nt[h] = lookupscalar(all_soil_lut, 6 * n_hor + h, pcr_soil_map)  # [g/kg]
			self.nmin[h] = lookupscalar(all_soil_lut, 7 * n_hor + h, pcr_soil_map)  # [g/kg]
			self.pbray[h] = lookupscalar(all_soil_lut, 8 * n_hor + h, pcr_soil_map)  # [mg/kg]
			self.kav[h] = lookupscalar(all_soil_lut, 9 * n_hor + h, pcr_soil_map)  # [g/kg]
			self.ph[h] = lookupscalar(all_soil_lut, 10 * n_hor + h, pcr_soil_map)  # []
			self.ksat_parent # [mm / d]# ohne h, sollte am Schluss stehen
			self.theta[h] = lookupscalar(all_soil_lut, 12 * n_hor + h, pcr_soil_map)  # [] # sollte weiter vorne stehen
			self.p_sorp[h] = lookupscalar(all_soil_lut, 9 * n_hor + h, pcr_soil_map)  # []	# sollte per h sein und weiter vorne stehen
			self.p_parent # [mg / kg / d] # ohne h, sollte am Schluss stehen
			self.k_parent # [mg / kg / d] # ohne h, sollte am Schluss stehen

	def SPAW(self):
	############################ SPAW ######################################################################		
		# This part was used for reading values from GUI - still needed?
		# def calculatePedoTransferH1( **kwargs):
			# errorString = ""
			# self.sand[h] = kwargs["self.sand"]
			# self.clay[h] = kwargs["self.clay"]
			# self.soc[h] = kwargs["corg"]
			# bd_adj[h] = kwargs["densityFactor"]
			# self.stones[h]  = kwargs["stonesVol"]
			# try:        
	# Klausel: Run nur bei Regen > X mm		 
			som.append(n_hor +1) 
			# Equations from Saxton & Rawls (2006), SPAW model
			som[h] = self.soc[h] * 1.724
			pwp_approx[h] = - 0.024 * self.sand[h] + 0.487 * self.clay[h] + 0.006 * som[h] + 0.005 * self.sand[h] * som[h] - 0.013 * self.clay[h] * som[h] + 0.068 * self.sand[h] * self.clay[h] + 0.031 # [dec% vol]
			self.pwp[h] = pwp_approx[h] + 0.14 * pwp_approx[h] - 0.02 # [dec% vol]
			fc_approx1[h] = - 0.251 * self.sand[h] + 0.195 * self.clay[h] + 0.011 * som[h] + 0.006 * self.sand[h] * som[h] - 0.027 * self.clay[h] * som[h] + 0.452 * self.sand[h] * self.clay[h] + 0.299 # [dec % vol]
			fc_approx2[h] = fc_approx1[h] + (1.283 * fc_approx1[h] * fc_approx1[h] - 0.374 * fc_approx1[h] - 0.015) # [dec % vol]
			ac_approx1[h] = 0.278 * self.sand[h] + 0.034 * self.clay[h] + 0.022 * som[h] - 0.018 * self.sand[h] * som[h] - 0.027 * self.clay[h] * som[h] - 0.584 * self.sand[h] * self.clay[h] + 0.078  # [dec % vol]
			ac_approx2[h] = ac_approx1[h] + (0.636 * ac_approx1[h] - 0.107) # [dec % vol]
			ac_fc_sum[h] = ac_approx2[h] + fc_approx2[h] # [dec % vol]
			sand_adj[h] = - 0.097 * self.sand[h] + 0.043
			sat_adj[h] = ac_fc_sum[h] + sand_adj[h] # [dec % vol]
			bd_matrix_om[h] = (1 - sat_adj[h]) * 2.65    # [Mg / m^3]
			bd_mat[h] = bd_matrix_om[h] * bd_adj[h]    # [Mg / m^3]
			self.tpv[h] = 1 - (bd_mat[h] / 2.65)
			poros_change_fac[h] = max(0, 1 - bd_mat[h] / 2.65) - (1 - bd_matrix_om[h] / 2.65)
			fc[h] = fc_approx2[h] + 0.2 * poros_change_fac[h] # [dec %]
			ac_comp[h] = self.tpv[h] - fc[h]
			# Natural logarithm (corresponding to math.log, which is not spatial)
			lambd[h] =  (ln(fc[h]) - ln(self.pwp[h])) / (ln(1500.) - ln(33.))
			stones_wt[h] = self.stones[h] / ((- bd_matrix_om[h] / 2.65) * self.stones[h] + self.stones[h] + bd_matrix_om[h] / 2.65)
			gravel_red_fac_ksat[h] = (1 - stones_wt[h]) / (1 - stones_wt[h] * (1 - 1.5 * (bd_mat[h] / 2.65)))
			ksat[h] = 1930 * ac_comp[h] ** (3 - lambd[h]) * gravel_red_fac_ksat[h] * 24
			tension_b[h] = (ln(1500) - ln(33)) / (ln(fc[h]) - ln(self.pwp[h]))
			tension_a[h] = exp(ln(33) + (tension_b[h] * ln(fc[h])))
			psiE_approx1[h] = - 21.674 * self.sand[h] - 27.932 * self.clay[h] - 81.975 * ac_comp[h] + 71.121 * self.sand[h] * ac_comp[h] + 8.294 * self.clay[h] * ac_comp[h] + 14.05 * self.sand[h] * self.clay[h] + 27.161
			psiE[h] = max(0.001, psiE_approx1[h] + 0.02 * psiE_approx1[h] ** 2 - 0.113 * psiE_approx1[h] - 0.7)
			avFC[h] = (fc[h] - self.pwp[h]) * (1 - self.stones[h])
			bd[h] = self.stones[h] * 2.65 + (1 - self.stones[h]) * bd_mat[h]
			air_entry_to_fc[h] = fc[h] - (10 - 33) * (self.tpv[h] - fc[h]) / (33 - psiE[h])

			# Closing part for reading values from GUI - see above
			# except ValueError as e:
				# errorString = str(e)
			 
			# returnDict = {'bd': bd[h], 
						  # 'saturationAdj': sat_adj[h], 
						  # 'fcApprox2': fc_approx2[h], 
						  # 'self.pwp': self.pwp[h], 
						  # 'lambda': lambd[h], 
						  # 'kSat': ksat[h], 
						  # 'psiEApprox2': psiE[h], 
						  # 'errorString': errorString} 
			# return returnDict
	def soil_temp(self):
	################################# Soil temperature  ###################################################################
			#---------------- Soil temperature calculation, hybrid model -------------------------------------------------------------------
			# Kang et al (2000). Forest Ecology and Management 136 (2000) 173±184.
		for h in range(1, n_hor + 1):
			# Iterate over horizons: We modify thte loop range starting from 1 as a convention for horizon names
			# To do: needs to be expanded for dynamic: If thickness becomes 0, self.top_soil needs to be passed on to next lower horizon
			# For deposition, novic topsoil needs to be created
			# if h == 1:
				# self.top_soil[h] = scalar(base_map)
			# else:
				# self.top_soil[h] = scalar(base_map) * 0
			# report(self.top_soil[h], "tops_H{}.map".format(h))
			# This would need to go into the dynamic section
			# if IsTopsoil:
				# This is reserved for surface litter, erosion and deposition, which apply only to the current top soil
				# pass
			# For all horizons (make sure Topsoil values are considered)
			report(self.thickness[h], "th2k_H{}.map".format(h))
			report(self.lower_bound[h], "low1b_H{}.map".format(h))
			# self.lower_bound[h] = self.thickness[h] + ifthenelse(self.top_soil[h] == 1, scalar(0), self.lower_bound[h])
			self.lower_bound[h] = self.thickness[h] + self.lower_bound[h]
			report(self.lower_bound[h], "low2b_H{}.map".format(h))
			# self.lower_bound[h] = thickness[h]# + self.lower_bound[h])
	# output stimmt nicht
			report(self.thickness[h], "th3k_H{}.map".format(h))
			# self.MiddleSubsoil = self.TopSDepth + (self.SubSDepth - self.TopSDepth) / 2.0  # [cm]
			# self.MiddleSubsoil = self.thickness[h] + (self.thickness[h] - self.thickness[max(1,h-1)]) / 2.0  # [cm]
			# Check whether box has been ticked in the GUI (weather tab)
			# self.soilTmpAutoFlag = True
			# if self.soilTmpAutoFlag == True:
				# if self.currentTimeStep() == 1:
					# print("Automatic soil temp is on")
				# # self.soil_t_old[h] = ifthenelse(self.currentTimeStep() == 1, self.T, self.soil_t[h])
				# # Dampening ratio at given soil depth, 0.005 = ksj, mean thermal diffusivity [cm^2*s], 31536000 s per year:
				# self.damp_r[h] = exp(-self.thickness[h] / 2.0 * (self.PI / (0.005 * 31536000)) ** 0.5)	# []

				# self.soil_t[h] = ifthenelse (self.currentTimeStep() == 1, self.T, ifthenelse(self.T > self.soil_t_old[h],
				# self.soil_t_old[h] + (self.T - self.soil_t_old[h]) * self.damp_r[h]\
				# * exp(-0.45* (self.LAItotArea_T + (self.SurfLitterMetab_C_T + self.SurfLitterMetab_C_T))),
				# self.soil_t_old[h] + (self.T - self.soil_t_old[h]) * self.damp_r[h]\
				# * exp(-0.45 * (self.SurfLitterStruc_C_T + self.SurfLitterMetab_C_T))))  # [°C], 0.45 = Extinction coefficient

				# self.DampRSub = exp(-self.MiddleSubsoil * (self.PI / (0.005 * 31536000)) ** 0.5)
				# self.SoilTSub = ifthenelse(self.MiddleSubsoil == 0, self.soil_t[h],
				# ifthenelse(self.currentTimeStep() == 1,self.T, ifthenelse(self.T > self.SoilTSubold,
				# self.SoilTSubold + (self.T - self.SoilTSubold) * self.DampRSub\
				# * exp(-0.45 * (self.LAItotArea_T + (self.SurfLitterMetab_C_T + self.SurfLitterMetab_C_T))),
				# self.SoilTSubold + (self.T - self.SoilTSubold) * self.DampRSub\
				# * exp(-0.45 * (self.SurfLitterStruc_C_T + self.SurfLitterMetab_C_T)))))	# [°C]
self = LuPy()
self.a = a
self.arrange_ini_soil_data()
self.SPAW()
self.soil_temp()
print("durch")
			
		# # Example for nested loops, approved by Ben
		# # for LC in IC_rounds:
		# #     for horizon in total_horizons:
		# #         self.rootSysDepth[horizon][LC] = min(self.Depth[horizon], self.rootSysDepth_L[loop_index])

