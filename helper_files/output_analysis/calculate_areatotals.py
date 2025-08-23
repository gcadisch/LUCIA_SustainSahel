#!/usr/bin/python2.7
# -*- coding: utf-8 -*-
# import os
from os.path import join #, pardir, dirname
import numpy as np
# import itertools
from pcraster import pcr2numpy, readmap, ifthenelse, scalar
from openpyxl import Workbook# , load_workbook
from openpyxl.chart import ScatterChart, Reference, Series
from openpyxl.chart.series_factory import SeriesFactory
from openpyxl.chart.error_bar import ErrorBars
from openpyxl.chart.error_bar import GraphicalProperties
from openpyxl.chart.data_source import NumDataSource, NumRef
from openpyxl.drawing.text import CharacterProperties, LineProperties

# ------ APPLICATION ----------------------------------------------------------
# For comparison of landscape-scale LU with the same LUC in all scenarios
# If LUC differs between scenarios, areatotals should be calculated, not averages 
# ------------- User entries ----------------------------------------------------
path2maps = "H:\publications\Intercropping paper\Scenarios\La_Danta_Landscape_Scenarios\Landscape_Dispersos_LUCGen_NoLUC"
# path2maps = "H:\publications\Intercropping paper\Scenarios\La_Danta_Landscape_Scenarios\Landscape_Dispersos_LUCGen_NoLUC"
output_folders = ["Dispersos_10y_NoLUC\maps\Disp10y_NoLUCout_round1",
				"Dispersos_10y_LUCGen\maps\Disp10y_LUCGen_out_round1"]
# Hier muss eine Liste mit Szenarien rein, die dann für Ordner, Karten und Runden (unten) immer abgeglichen werden
# Ggf dictionary mit Namen und Indices
scenario_list = []
# define the LC maps for each scenario - should be looped if LC maps < years
LC_maps_S1 = ["landuse01.map", "landuse01.map", "landuse01.map", "landuse01.map",\
			"landuse01.map", "landuse01.map", "landuse01.map", "landuse01.map",\
			"landuse01.map", "landuse01.map"]
LC_maps_S2 = ["landuse01.map", "lucgenY0.001", "lucgenY0.002", "lucgenY0.003",\
			"lucgenY0.004", "lucgenY0.005", "lucgenY0.006", "lucgenY0.007",\
			"lucgenY0.008", "lucgenY0.009"]
LC_maps_S3 = []
LC_maps_S4 = []
# user-defined list of output names (without zeroes)
outputs = ["actcs","alpOvrS", "c_asD", "c_atD", "c_pD", "c_ssD", "c_stD",\
		"c_ttD", "cCovSCD", "depoCD", "lc", "NltsCD", "NlvsCD", "perCD",\
		"prStTSC", "rICtSCD", "rommCD", "rShOSIC", "rShOSSC", "rShOTIC",\
		"rShOTSC", "secYIC", "secYSC", "sedlCD", "slocs", "sloct", "traSCD",\
		"uliSCD", "wICD", "wSCD", "yCICD", "yCSCD"]
# finished:   
# user entry: number of time steps
timesteps = 3650
# user input: highest id of lc (not necessarily the number of LC classes)
max_lc = 11
# name of LC map and LC map must be the same in all scenarios
pixelsize_in_ha = 0.09	# catchment area La Danta = 1056.96 ha
landcover_map_name = join(path2maps, "landuse01.map")
# ---------End of user entries -------------------------------------------------

landcovermap = readmap(landcover_map_name)
landcoverasc = pcr2numpy(landcovermap, np.nan)
landcoverasc = landcoverasc[np.logical_not(np.isnan(landcoverasc))]
# print(landcoverasc)
lc_legend_prel = np.unique(landcoverasc)
# print(lc_legend)
lc_legendb = np.clip(lc_legend_prel, 1, max_lc)
lc_legend = np.unique(lc_legendb)
print("check lc legend: " + str(lc_legend))
block_size = len(lc_legend) + 1
# print("block_size: " + str(block_size))

# iteriere ueber liste mit outputnamen
for out_count in range(len(outputs)):
	output_variable = outputs[out_count]
	# open a new workbook for every parameter
	wb = Workbook()
	ws = wb.active
	ws.title = output_variable
	# Create column 1 containing the header Timestep and the number of timesteps
	ws['A1'] = "Timestep"
	for r in range(timesteps):
		time_cell = 'A{}'.format(r + 2)
		ws[time_cell] = r + 1
		r += 1

	for scen in range(len(output_folders)):
		path2outputs = join(path2maps, output_folders[scen])
		if scen == 0:
			scen_LU_map_series = LC_maps_S1
		elif scen == 1:
			scen_LU_map_series = LC_maps_S2
		elif scen == 2:
			scen_LU_map_series = LC_maps_S3
		elif scen == 3:
			scen_LU_map_series = LC_maps_S4

		print("scen_LU_map_series = " + str(scen_LU_map_series))
		# create headers, two per LU (mean, std)
		for header_col in range(len(lc_legend)):
			header_col += 1
			header_total = ws.cell(row = 1, column = 1 + scen * block_size + \
			header_col, value = 'S{}_LC{}'.format(scen + 1, header_col) + '_total')

		for time in range(timesteps):
			time += 1
			# open file 001 of output1 etc
			fill_up = 11 - len(output_variable) - len(str(time))
			outfile_name = output_variable + fill_up * "0" + str(time)
			outfile = outfile_name[:8] + "." + outfile_name[8:]
			outfile_path = join(path2outputs, outfile)
			print("outfile_path: " + str(outfile_path))
			var = readmap(outfile_path)
			var_array_all_prel = pcr2numpy(var, np.nan)
			var_array_all_lc = np.ma.masked_invalid(var_array_all_prel)
			var_map_total = np.sum(var_array_all_lc) * pixelsize_in_ha
			# print("var_map_total " + str(output_variable) + " = " + str(var_map_total))
			py_year = (time - 1) // 365
			# print("py_year = " + str(py_year))
			landcover_map_title = scen_LU_map_series[py_year]

			print("LC map = " + str(landcover_map_title))
			landcover_map_name = join(path2maps, landcover_map_title)
			landcovermap = readmap(landcover_map_name)

			for lc in range(len(lc_legend)):
				lc_to_check = lc_legend[lc]
				# print("lc_to_check is " + str(lc_to_check))
				filter_map = ifthenelse(landcovermap == lc_to_check, scalar(var), np.nan)
				var_array = pcr2numpy(filter_map, np.nan)
				var_array_lc = np.ma.masked_invalid(var_array)
				lc_total = np.sum(var_array_lc) * pixelsize_in_ha
				# single_mean = np.mean(var_array_lc)
				# single_stdev = np.std(var_array_lc)
				# nur den gesuchten lc filtern, muss nicht lueckenlos von 1 hochgezaehlt sein
				# print("total_lc{}".format(lc_to_check) + ": " + str(lc_total))
				# enter values into excel cells, always mean + std per LU and timestep
				try:
					ws.cell(row = time + 1, column = scen * block_size + 2 + lc).value = lc_total
					# ws.cell(row = time + 1, column = scen * block_size + 2 + 2 * lc).value = single_mean
					# ws.cell(row = time + 1, column = scen * block_size + 3 + 2 * lc).value = single_stdev
				except:
					ws.cell(row = time + 1, column = scen * block_size + 2 + lc).value = "n.a."
					# ws.cell(row = time + 1, column = scen * block_size + 3 + 2 * lc).value = "n.a."
				lc += 1
			header_totals = ws.cell(row = 1, column = 2 + scen * block_size + \
			header_col, value = 'S{}'.format(scen + 1) + '_total')
			try:
				ws.cell(row = time + 1, column = 2 + scen * block_size + \
			header_col).value = var_map_total
			except:
				ws.cell(row = time + 1, column = 2 + scen * block_size + \
			header_col).value = "n.a."
		# Save workbook
		wb_name = "area_tot_" + outputs[out_count] + ".xlsx"
		wb.save(join(path2maps, wb_name))
		scen += 1

	# -------- Create charts once the data of all scenarios have been entered
	# One chart per LC, in which scenario graphs are compared
	for lc in range(len(lc_legend)):
		chart1 = ScatterChart()
		chart1.title = str(output_variable) + " _LC {}".format(lc + 1)
		chart1.x_axis.title = 'Time step'
		chart1.y_axis.title = output_variable

		#=======================================================================
		# cp = CharacterProperties(sz=1100)  # Potenttial size 100 to 40000
		# chart1.x_axis.title.tx.rich.p[0].r.rPr = cp
		# chart1.y_axis.title.tx.rich.p[0].r.rPr = cp
		# chart1.title.tx.rich.p[0].r.rPr = cp
		#=======================================================================

		# 9 colours symbolising increasingly heavy pruning: Dark yellow, orange,
		# red, turquoise, bright green, very dark green, black, pink, blue, yellow
		colour_list = ["f4c109", "f2701a","8c040d","05c6c6","9def04","01510e","0a090a", "709f2", "045ded", "f2f20c"] 
		chart1.x_axis.scaling.min = 1
		chart1.x_axis.scaling.max = timesteps

		chart1.x_axis.majorGridlines = None
		chart1.y_axis.majorGridlines = None
		chart1.legend.position = 'b'
		# plot one graph per scenario (of the same LC)

		for series_id in range(len(output_folders)):
			x = Reference(ws, min_col=1, min_row=2, max_row=ws.max_row)
			y = Reference(ws, min_col = 2 + lc + block_size * series_id, min_row=1, max_row=ws.max_row)
			s = Series(y, xvalues=x, title_from_data=True)

			# Define ranges of error bars
			nds_plus = NumDataSource(NumRef(Reference(ws, min_col = 3 + block_size * series_id, min_row=2, max_row=ws.max_row)))
			nds_minus = NumDataSource(NumRef(Reference(ws, min_col = 3 + block_size * series_id, min_row=2, max_row=ws.max_row)))
			
			# Create error bars
			# s.errBars = ErrorBars(plus=nds_plus, minus=nds_minus, errDir='y', errValType='cust')
			# formatting of graph
			s.graphicalProperties.line.solidFill = colour_list[series_id]
			s.graphicalProperties.line.width = 14000 # width in EMUs
			chart1.append(s)
			
		chart_position = str("A") + str(14 * lc + 2)
		ws.add_chart(chart1, chart_position)
		print("plotting LC " + str(lc + 1))
		lc += 1

# ---------Chart for maptotals -------------------------------------------------
	chart2 = ScatterChart()

	chart2.title = 'Map totals'
	chart2.x_axis.title = 'Time step'
	chart2.y_axis.title = output_variable

	#=======================================================================
	# cp = CharacterProperties(sz=1100)  # Potenttial size 100 to 40000
	# chart2.x_axis.title.tx.rich.p[0].r.rPr = cp
	# chart2.y_axis.title.tx.rich.p[0].r.rPr = cp
	# chart2.title.tx.rich.p[0].r.rPr = cp
	#=======================================================================

	# 9 colours symbolising increasingly heavy pruning: Dark yellow, orange,
	# red, turquoise, bright green, very dark green, black, pink, blue, yellow
	colour_list = ["f4c109", "f2701a","8c040d","05c6c6","9def04","01510e","0a090a", "709f2", "045ded", "f2f20c"] 
	chart2.x_axis.scaling.min = 1
	chart2.x_axis.scaling.max = timesteps

	chart2.x_axis.majorGridlines = None
	chart2.y_axis.majorGridlines = None
	chart2.legend.position = 'b'
	# plot one graph per scenario (of the same LC)

	for series_id in range(len(output_folders)):
		x = Reference(ws, min_col=1, min_row=2, max_row=ws.max_row)
		# Original: y = Reference(ws, min_col = 2 + 2 * lc + block_size * series_id, min_row=1, max_row=ws.max_row)
		y = Reference(ws, min_col = 2 + series_id * block_size + len(lc_legend), min_row=1, max_row=ws.max_row)
		# y = Reference(ws, min_col = 2 + series_id * block_size + len(lc_legend), min_row=1, max_row=ws.max_row)
		s = Series(y, xvalues=x, title_from_data=True)

		# formatting of graph
		s.graphicalProperties.line.solidFill = colour_list[series_id]
		s.graphicalProperties.line.width = 14000 # width in EMUs
		chart2.append(s)
		
	chart_position = str("N") + str(2)
	ws.add_chart(chart2, chart_position)
	print("plotting map totals")
# ---------End of chart for maptotals -------------------------------------------------
		
	wb_name = "area_tot_" + outputs[out_count] + ".xlsx"
	wb.save(join(path2maps, wb_name))

	out_count += 1
print("kenna")
# to do: Abwählbarer Vortest: Von allen outputs einmal Karte 001 und Karte mit max Index öffnen.
# Error bars formatieren: light grey, 80% transparency