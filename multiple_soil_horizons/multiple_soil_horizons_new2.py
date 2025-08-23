#!/usr/bin/python2.7
# -*- coding: utf-8 -*-
# Created March 2020 by C Marohn
# Purpose: Dynamic pedotransfer functions; test case for multiple soil horizons called as list
# GUI: Create multiple soil luts, soil1.lut, soil2.lut etc
# Each lut contains the same cols (parameters) over a soil-specific number of rows (horizons H)

import math
import numpy as np
from pcraster import pcr2numpy, readmap, report, lookupscalar
from pcraster.framework import DynamicModel, MonteCarloModel

class LuPy(DynamicModel):
	
	def __init__(self, **kwargs):
		DynamicModel.__init__(self)
		MonteCarloModel.__init__(self)

	def arrange_ini_soil_data(self, **kwargs):
		# Determine number of soil types from soil map, which does not change during a model run; this would work without GUI, too
		# Get PCR soil map
		self.pcr_soil_map = readmap('soil.map')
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
			soil_luts = "soil{}.lut".format(s)
			# soil_luts = f"soil{s}.lut"	# Python3
			soil_index = "S{}".format(s)
			# soil_index = f"S{s}"	# Python3
			Soils.append(soil_luts)
			# print(Soils)

			# For every soil, determine number of horizons and allocate horizon identifiers
			# soil_lut_name = "soil1{}.lut".format(s)
			# soilLUT = np.loadtxt(soil_lut_name)
			soilLUT = np.loadtxt(soil_luts)

		# for s in range(1, 4):
			# soil_file = "reshape{}.lut".format(s)
			# # Besser: soil_data = np.genfromtxt(soil_luts, dtype = str, skip_header = 1)
			# # Mit genfromtxt kann definiert werden wie nans behandelt werden sollen, mit loadtxt nicht
			# # soil_data = np.genfromtxt(soil_file, skip_header = 1)
			
			# soil_data = np.loadtxt(soil_file, dtype = str)
			# # print("Soil data read from luts")
			# # print(str(soil_data))
			
			# soil_data_nohead = np.loadtxt(soil_file, dtype = str, skiprows = 1)
			soil_data_nohead = np.loadtxt(soil_luts, dtype = str, skiprows = 1)
			# print("Soil data without header")
			# print(str(soil_data_nohead))
			
			soil_data_skip_col = np.delete(soil_data_nohead, 0, 1)
			# print("Soil data without first col")
			# print(str(soil_data_skip_col))
			
			soil_data_transposed = soil_data_skip_col.T
			# print("Transposed soil data")
			# print(str(soil_data_transposed))
			
			a = np.size(soil_data_transposed)
			soil_data_reshaped = np.reshape(soil_data_transposed, a)
			# print("Reshaped soil data soil{}".format(s))
			# print(str(soil_data_reshaped))
			if s == 1:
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
		np.savetxt("soil_lut_all.csv", all_soils_lut, fmt = '%s')
		# np.savetxt("soil_lut_all.csv", all_soils_lut, fmt = '%.5e')	# for numerical data, showing 5 decimals

	def look_up_lut_values(self, **kwargs):
		self.arrange_ini_soil_data()

# # Geht so nicht: Globale Variablen müssen aus voriger Funktion eingelesen werden (Problem, dass diese oben nur innerhalb des soil-loops definiert wurden?).

		# soil1lut = "soil1.lut"
		# soil1LUT = np.loadtxt(soil1lut)
		# n_horizons = soil1LUT.shape[0] - 1
		# print("number of horizons of " + str(soil1lut) + " is: " + str(n_horizons))

		# Horizons = []
		# for h in range(1, n_horizons + 1):
		# # for h in range(1, 5 + 1):
			# hor_index = "{}H{}".format(soil_index, h)
			# # # hor_index = f"{soil_index}H{h}"	# nicer, but Python3
			# Horizons.append(hor_index)
			# # # if IsTopsoil:
				# # # # This is reserved for surface litter, erosion and deposition, which apply only to the current top soil
				# # # pass
			# # # # For all horizons (make sure Topsoil values are considered)
			# # # self.TopSDepth[h] = lookupscalar(soil_luts, 1, self.SoilUnit)  # [cm]
			# # pcr_soil_map = readmap('soil.map')
		
			# TopSDepth[h] = lookupscalar(all_soils_properties, 1, self.pcr_soil_map)  # [cm]
			# report(TopSDepth[h], "topsdh{}".format(h))
		# print(Horizons)
	# arrange_ini_soil_data(self)
	look_up_lut_values(DynamicModel)
 
 
	# def calculatePedoTransferH1( **kwargs):
		# errorString = ""
		# sandH1 = kwargs["sand"]
		# clayH1 = kwargs["clay"]
		# corgH1 = kwargs["corg"]
		# densityFactorH1 = kwargs["densityFactor"]
		# stonesVolH1  = kwargs["stonesVol"]
		 
		 
		# bdH1 = saturationAdjH1 = fcApprox2H1 = pwpH1 = lambdaH1 = kSatH1 = psiEApprox2H1 = None
		 
		# try:        
			# # Equations from Saxton & Rawls (2006), SPAW model
			# # SPAW computations H1
			# somH1 = corgH1 * 1.724
			# pwpApproxH1 = - 0.024 * sandH1 + 0.487 * clayH1 + 0.006 * somH1 + 0.005 * sandH1 * somH1 - 0.013 * clayH1 * somH1 + 0.068 * sandH1 * clayH1 + 0.031 # [dec% vol]
			# pwpH1 = pwpApproxH1 + 0.14 * pwpApproxH1 - 0.02 # [dec% vol]
			# fcApprox1H1 = - 0.251 * sandH1 + 0.195 * clayH1 + 0.011 * somH1 + 0.006 * sandH1 * somH1 - 0.027 * clayH1 * somH1 + 0.452 * sandH1 * clayH1 + 0.299 # [dec % vol]
			# fcApprox2H1 = fcApprox1H1 + (1.283 * fcApprox1H1 * fcApprox1H1 - 0.374 * fcApprox1H1 - 0.015) # [dec % vol]
			# acApprox1H1 = 0.278 * sandH1 + 0.034 * clayH1 + 0.022 * somH1 - 0.018 * sandH1 * somH1 - 0.027 * clayH1 * somH1 - 0.584 * sandH1 * clayH1 + 0.078  # [dec % vol]
			# acApprox2H1 = acApprox1H1 + (0.636 * acApprox1H1 - 0.107) # [dec % vol]
			# ACandFCH1 = acApprox2H1 + fcApprox2H1 # [dec % vol]
			# sandAdjFactorH1 = - 0.097 * sandH1 + 0.043
			# saturationAdjH1 = ACandFCH1 + sandAdjFactorH1 # [dec % vol]
			# bdMatrixOMH1 = (1 - saturationAdjH1) * 2.65    # [Mg / m^3]
			# bdMatH1 = bdMatrixOMH1 * densityFactorH1    # [Mg / m^3]
			# tpvH1 = 1 - (bdMatH1 / 2.65)
			# porosChangeFactorH1 = max(0, 1 - bdMatH1 / 2.65) - (1 - bdMatrixOMH1 / 2.65)
			# fcH1 = fcApprox2H1 + 0.2 * porosChangeFactorH1 # [dec %]
			# acCompactedH1 = tpvH1 - fcH1
			# lambdaH1 =  (math.log(fcH1) - math.log(pwpH1)) / (math.log(1500) - math.log(33))
			# stonesWtH1 = stonesVolH1 / ((- bdMatrixOMH1 / 2.65) * stonesVolH1 + stonesVolH1 + bdMatrixOMH1 / 2.65)
			# gravelRedFactorKsatH1 = (1 - stonesWtH1) / (1 - stonesWtH1 * (1 - 1.5 * (bdMatH1 / 2.65)))
			# kSatH1 = 1930 * acCompactedH1 ** (3 - lambdaH1) * gravelRedFactorKsatH1 * 24
			# TensionB = (math.log(1500) - math.log(33)) / (math.log(fcH1) - math.log(pwpH1))
			# TensionA = math.exp(math.log(33) + (TensionB * math.log(fcH1)))
			# psiEApprox1H1 = - 21.674 * sandH1 - 27.932 * clayH1 - 81.975 * acCompactedH1 + 71.121 * sandH1 * acCompactedH1 + 8.294 * clayH1 * acCompactedH1 + 14.05 * sandH1 * clayH1 + 27.161
			# psiEApprox2H1 = max(0.001, psiEApprox1H1 + 0.02 * psiEApprox1H1 ** 2 - 0.113 * psiEApprox1H1 - 0.7)
			# avFCH1 = (fcH1 - pwpH1) * (1 - stonesVolH1)
			# bdH1 = stonesVolH1 * 2.65 + (1 - stonesVolH1) * bdMatH1
			# airEntryToFCH1 = fcH1 - (10 - 33) * (tpvH1 - fcH1) / (33 - psiEApprox2H1)

		# except ValueError as e:
			# errorString = str(e)
		 
		# returnDict = {'bd': bdH1, 
					  # 'saturationAdj': saturationAdjH1, 
					  # 'fcApprox2': fcApprox2H1, 
					  # 'pwp': pwpH1, 
					  # 'lambda': lambdaH1, 
					  # 'kSat': kSatH1, 
					  # 'psiEApprox2': psiEApprox2H1, 
					  # 'errorString': errorString} 
		# return returnDict
		
	# # Example for nested loops, approved by Ben
	# # for LC in IC_rounds:
	# #     for horizon in total_horizons:
	# #         self.rootSysDepth[horizon][LC] = min(self.Depth[horizon], self.rootSysDepth_L[loop_index])
