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

class LuPy(object):	

	# def __init__(self):
		# # Create a LuPy object
		# self = LuPy()

	def arrange_ini_soil_data(self, h, hor):
		# Determine number of soil types from soil map, which does not change during a model run; this would work without GUI, too
		# Get PCR soil map
		self.pcr_soil_map = readmap('soil.map')
		base_map = boolean(self.pcr_soil_map)
		np_soil_map = pcr2numpy(self.pcr_soil_map,1e31)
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
			
			# soil_data_nohead = np.loadtxt(soil_luts, dtype = str, skiprows = 1)
			soil_data_nohead = np.loadtxt(soil_luts, skiprows = 1)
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
		# np.savetxt("soil_lut_all.csv", all_soils_lut, fmt = '%s')	# string, must be combined with dtype = str in soil_data_nohead
		np.savetxt("soil_lut_all.csv", all_soils_lut, fmt = '%.5f')	# for numerical data, float showing 5 decimals
		# np.savetxt("soil_lut_all.csv", all_soils_lut, fmt='%.5e')	# for numerical data, exponential notation showing 5 decimals

		# Determine number of horizons from the last lut (all are of equal dimensions)
		self.all_soil_lut = ("soil_lut_all.csv")
		self.n_hor = soil_data_nohead.shape[0]
		# n_cols = all_soils_lut.shape[1]

		# Initialise lists for each parameter with one element per horizon (plus one extra for element 0, which we don't iterate later)
		self.thickness = [None] * (self.n_hor)
		self.ph = [None] * (self.n_hor)
		self.stones = [None] * (self.n_hor)
		self.bd_adj = [None] * (self.n_hor)
		self.sand = [None] * (self.n_hor)
		self.clay = [None] * (self.n_hor)
		self.soc = [None] * (self.n_hor)
		self.nt = [None] * (self.n_hor)
		self.nmin = [None] * (self.n_hor)
		self.pbray = [None] * (self.n_hor)
		self.p_sorp = [None] * (self.n_hor)
		self.kav = [None] * (self.n_hor)
		self.theta = [None] * (self.n_hor)
		self.ksat_parent = [None] * (self.n_hor)
		self.p_parent = [None] * (self.n_hor)
		self.k_parent = [None] * (self.n_hor)
		self.top_soil = [None] * (self.n_hor)
		self.soc_save = [None] * (self.n_hor)
		self.lower_bound = [None] * (self.n_hor)
		self.som = [None] * (self.n_hor)
		soc_out = [None] * (self.n_hor)
		self.lower_bound_gen = scalar(0)
		hor = 0
		for h in range(self.n_hor):
	# In neuer GUI umstellen, so dass Parameter ohne hor hinten stehen (falls noch nötig, ggf auch andere Eingabe machen?)
			hor += 1
			# print("h is: " + str(h))
			if h == 0:
				self.top_soil[h] = scalar(base_map)
			else:
				self.top_soil[h] = scalar(base_map) * 0
			self.thickness[h] = lookupscalar(self.all_soil_lut, hor, self.pcr_soil_map)  # [cm]
			# lower bounds are added up over horizons
			self.lower_bound_gen = self.lower_bound_gen + self.thickness[h]
			self.lower_bound[h] = self.lower_bound_gen
			# report(self.lower_bound[h], "lowb_H{}.map".format(hor))
			self.stones[h] = lookupscalar(self.all_soil_lut, self.n_hor + hor, self.pcr_soil_map)  # [% vol]
			self.bd_adj[h] = lookupscalar(self.all_soil_lut, 2 * self.n_hor + hor, self.pcr_soil_map)  # []
			self.sand[h] = lookupscalar(self.all_soil_lut, 3 * self.n_hor + hor, self.pcr_soil_map)  # []
			self.clay[h] = lookupscalar(self.all_soil_lut, 4 * self.n_hor + hor, self.pcr_soil_map)  # []
			self.soc[h] = lookupscalar(self.all_soil_lut, 5 * self.n_hor + hor, self.pcr_soil_map)  # [%]
			# soc_out[h] = pcr2numpy(self.soc[h], -1)
			# print("soc_out{}".format(h))
			# print(soc_out[h])
			self.nt[h] = lookupscalar(self.all_soil_lut, 6 * self.n_hor + hor, self.pcr_soil_map)  # [g/kg]
			self.nmin[h] = lookupscalar(self.all_soil_lut, 7 * self.n_hor + hor, self.pcr_soil_map)  # [g/kg]
			self.pbray[h] = lookupscalar(self.all_soil_lut, 8 * self.n_hor + hor, self.pcr_soil_map)  # [mg/kg]
			self.kav[h] = lookupscalar(self.all_soil_lut, 9 * self.n_hor + hor, self.pcr_soil_map)  # [g/kg]
			self.ph[h] = lookupscalar(self.all_soil_lut, 10 * self.n_hor + hor, self.pcr_soil_map)  # []
			self.report(self.soc[h], "soc_H{}.map".format(hor))
			print("hor3 is: " + str(hor))
			print("indph is: " + str(10 * self.n_hor + hor))
			self.ksat_parent = lookupscalar(self.all_soil_lut, 34 * self.n_hor + hor, self.pcr_soil_map)# [mm / d]# ohne h, sollte am Schluss stehen
			self.theta[h] = lookupscalar(self.all_soil_lut, 11 * self.n_hor + hor + 1, self.pcr_soil_map)  # [] # sollte weiter vorne stehen
			# self.p_sorp[h] = lookupscalar(self.all_soil_lut, 9 * self.n_hor + hor, self.pcr_soil_map)  # []	# sollte per h sein und weiter vorne stehen
			self.p_sorp = lookupscalar(self.all_soil_lut, 38, self.pcr_soil_map)  # []	# sollte per h sein und weiter vorne stehen
			self.p_parent = lookupscalar(self.all_soil_lut, 39, self.pcr_soil_map)# [mg / kg / d] # ohne h, sollte am Schluss stehen
			self.k_parent = lookupscalar(self.all_soil_lut, 40, self.pcr_soil_map)# [mg / kg / d] # ohne h, sollte am Schluss stehen
			
	def SPAW(self):
	############################ SPAW ######################################################################		
		# This part was used for reading values from GUI - still needed?
	# def calculatePedoTransferH1( **kwargs):
		# errorString = ""
		# self.sand[h] = kwargs["self.sand"]
		# self.clay[h] = kwargs["self.clay"]
		# self.soc[h] = kwargs["corg"]
		# self.bd_adj[h] = kwargs["densityFactor"]
		# self.stones[h]  = kwargs["stonesVol"]
		# try:        
	# Klausel: Run nur bei Regen > X mm		 
		# Equations from Saxton & Rawls (2006), SPAW model
		pwp_approx = [None] * (self.n_hor)
		self.pwp = [None] * (self.n_hor)
		fc_approx1 = [None] * (self.n_hor)
		fc_approx2 = [None] * (self.n_hor)
		ac_approx1 = [None] * (self.n_hor)
		ac_approx2 = [None] * (self.n_hor)
		ac_fc_sum = [None] * (self.n_hor)
		sand_adj = [None] * (self.n_hor)
		sat_adj = [None] * (self.n_hor)
		bd_matrix_om = [None] * (self.n_hor)
		bd_mat = [None] * (self.n_hor)
		self.tpv = [None] * (self.n_hor)
		poros_change_fac = [None] * (self.n_hor)
		self.fc = [None] * (self.n_hor)
		ac_comp = [None] * (self.n_hor)
		self.lambd = [None] * (self.n_hor)
		stones_wt = [None] * (self.n_hor)
		gravel_red_fac_ksat = [None] * (self.n_hor)
		self.ksat = [None] * (self.n_hor)
		tension_b = [None] * (self.n_hor)
		tension_a = [None] * (self.n_hor)
		psiE_approx1 = [None] * (self.n_hor)
		self.psiE = [None] * (self.n_hor)
		avFC = [None] * (self.n_hor)
		self.bd = [None] * (self.n_hor)
		air_entry_to_fc = [None] * (self.n_hor)
		self.som = [None] * (self.n_hor)
		hor = 0
		for h in range(self.n_hor):
			hor += 1
			self.som[h] = self.soc[h] * 1.724
			self.report(self.som[h], "som_H{}.map".format(hor))
			pwp_approx[h] = - 0.024 * self.sand[h] + 0.487 * self.clay[h] + 0.006 * self.som[h] + 0.005 * self.sand[h] * self.som[h] - 0.013 * self.clay[h] * self.som[h] + 0.068 * self.sand[h] * self.clay[h] + 0.031 # [dec% vol]
			self.pwp[h] = pwp_approx[h] + 0.14 * pwp_approx[h] - 0.02 # [dec% vol]
			fc_approx1[h] = - 0.251 * self.sand[h] + 0.195 * self.clay[h] + 0.011 * self.som[h] + 0.006 * self.sand[h] * self.som[h] - 0.027 * self.clay[h] * self.som[h] + 0.452 * self.sand[h] * self.clay[h] + 0.299 # [dec % vol]
			fc_approx2[h] = fc_approx1[h] + (1.283 * fc_approx1[h] * fc_approx1[h] - 0.374 * fc_approx1[h] - 0.015) # [dec % vol]
			ac_approx1[h] = 0.278 * self.sand[h] + 0.034 * self.clay[h] + 0.022 * self.som[h] - 0.018 * self.sand[h] * self.som[h] - 0.027 * self.clay[h] * self.som[h] - 0.584 * self.sand[h] * self.clay[h] + 0.078  # [dec % vol]
			ac_approx2[h] = ac_approx1[h] + (0.636 * ac_approx1[h] - 0.107) # [dec % vol]
			ac_fc_sum[h] = ac_approx2[h] + fc_approx2[h] # [dec % vol]
			sand_adj[h] = - 0.097 * self.sand[h] + 0.043
			sat_adj[h] = ac_fc_sum[h] + sand_adj[h] # [dec % vol]
			bd_matrix_om[h] = (1 - sat_adj[h]) * 2.65    # [Mg / m^3]
			bd_mat[h] = bd_matrix_om[h] * self.bd_adj[h]    # [Mg / m^3]
			self.tpv[h] = 1 - (bd_mat[h] / 2.65)
			poros_change_fac[h] = max(0, 1 - bd_mat[h] / 2.65) - (1 - bd_matrix_om[h] / 2.65)
			self.fc[h] = fc_approx2[h] + 0.2 * poros_change_fac[h] # [dec %]
			ac_comp[h] = self.tpv[h] - self.fc[h]
			# Natural logarithm (corresponding to math.log, which is not spatial)
			self.lambd[h] =  (ln(self.fc[h]) - ln(self.pwp[h])) / (ln(1500.) - ln(33.))
			stones_wt[h] = self.stones[h] / ((- bd_matrix_om[h] / 2.65) * self.stones[h] + self.stones[h] + bd_matrix_om[h] / 2.65)
			gravel_red_fac_ksat[h] = (1 - stones_wt[h]) / (1 - stones_wt[h] * (1 - 1.5 * (bd_mat[h] / 2.65)))
			self.ksat[h] = 1930 * ac_comp[h] ** (3 - self.lambd[h]) * gravel_red_fac_ksat[h] * 24
			tension_b[h] = (ln(1500) - ln(33)) / (ln(self.fc[h]) - ln(self.pwp[h]))
			tension_a[h] = exp(ln(33) + (tension_b[h] * ln(self.fc[h])))
			psiE_approx1[h] = - 21.674 * self.sand[h] - 27.932 * self.clay[h] - 81.975 * ac_comp[h] + 71.121 * self.sand[h] * ac_comp[h] + 8.294 * self.clay[h] * ac_comp[h] + 14.05 * self.sand[h] * self.clay[h] + 27.161
			self.psiE[h] = max(0.001, psiE_approx1[h] + 0.02 * psiE_approx1[h] ** 2 - 0.113 * psiE_approx1[h] - 0.7)
			avFC[h] = (self.fc[h] - self.pwp[h]) * (1 - self.stones[h])
			self.bd[h] = self.stones[h] * 2.65 + (1 - self.stones[h]) * bd_mat[h]
			air_entry_to_fc[h] = self.fc[h] - (10 - 33) * (self.tpv[h] - self.fc[h]) / (33 - self.psiE[h])
			self.report(self.bd[h], "bd_H{}.map".format(hor))
			
		# Closing part for reading values from GUI - see above
		# except ValueError as e:
			# errorString = str(e)
		 
		# returnDict = {'self.bd': self.bd[h], 
					  # 'saturationAdj': sat_adj[h], 
					  # 'fcApprox2': fc_approx2[h], 
					  # 'self.pwp': self.pwp[h], 
					  # 'lambda': self.lambd[h], 
					  # 'kSat': self.ksat[h], 
					  # 'psiEApprox2': self.psiE[h], 
					  # 'errorString': errorString} 
		# return returnDict
	def soil_temp(self):
	################################# Soil temperature  ###################################################################
		#---------------- Soil temperature calculation, hybrid model -------------------------------------------------------------------
			# Kang et al (2000). Forest Ecology and Management 136 (2000) 173±184.
		# self.SPAW()
		for h in range(self.n_hor):
			pass
			# Iterate over horizons: We modify the loop range starting from 1 as a convention for horizon names
			# To do: needs to be expanded for dynamic: If thickness becomes 0, self.top_soil needs to be passed on to next lower horizon
			# For deposition, novic topsoil needs to be created
			# This would need to go into the dynamic section
			# if IsTopsoil:
				# This is reserved for surface litter, erosion and deposition, which apply only to the current top soil
				# pass
			# For all horizons (make sure Topsoil values are considered)
			# self.lower_bound[h] = thickness[h] + ifthenelse(self.top_soil[h] == 1, scalar(0), self.lower_bound[h])
			# self.lower_bound[h] = self.thickness[h] + self.lower_bound[h]
			# report(self.lower_bound[h], "low2b_H{}.map".format(h))
	# # output stimmt nicht
			# report(self.thickness[h], "th3k_H{}.map".format(h))
			# MiddleSubsoil = TopSDepth + (SubSDepth - TopSDepth) / 2.0  # [cm]
			# MiddleSubsoil = thickness[h] + (thickness[h] - thickness[max(1,h-1)]) / 2.0  # [cm]
			# Check whether box has been ticked in the GUI (weather tab)
			# soilTmpAutoFlag = True
			# if soilTmpAutoFlag == True:
				# if currentTimeStep() == 1:
					# print("Automatic soil temp is on")
				# # soil_t_old[h] = ifthenelse(currentTimeStep() == 1, T, soil_t[h])
				# # Dampening ratio at given soil depth, 0.005 = ksj, mean thermal diffusivity [cm^2*s], 31536000 s per year:
				# damp_r[h] = exp(-thickness[h] / 2.0 * (PI / (0.005 * 31536000)) ** 0.5)	# []

				# soil_t[h] = ifthenelse (currentTimeStep() == 1, T, ifthenelse(T > soil_t_old[h],
				# soil_t_old[h] + (T - soil_t_old[h]) * damp_r[h]\
				# * exp(-0.45* (LAItotArea_T + (SurfLitterMetab_C_T + SurfLitterMetab_C_T))),
				# soil_t_old[h] + (T - soil_t_old[h]) * damp_r[h]\
				# * exp(-0.45 * (SurfLitterStruc_C_T + SurfLitterMetab_C_T))))  # [°C], 0.45 = Extinction coefficient

				# DampRSub = exp(-MiddleSubsoil * (PI / (0.005 * 31536000)) ** 0.5)
				# SoilTSub = ifthenelse(MiddleSubsoil == 0, soil_t[h],
				# ifthenelse(currentTimeStep() == 1,T, ifthenelse(T > SoilTSubold,
				# SoilTSubold + (T - SoilTSubold) * DampRSub\
				# * exp(-0.45 * (LAItotArea_T + (SurfLitterMetab_C_T + SurfLitterMetab_C_T))),
				# SoilTSubold + (T - SoilTSubold) * DampRSub\
				# * exp(-0.45 * (SurfLitterStruc_C_T + SurfLitterMetab_C_T)))))	# [°C]

self = LuPy()
self.report = report
h = 0
hor = 0
self.arrange_ini_soil_data(h,hor)
self.SPAW()
print("durch")

