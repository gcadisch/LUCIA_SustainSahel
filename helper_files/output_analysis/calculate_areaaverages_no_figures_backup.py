#===============================================================================
# #!/usr/bin/python2.7
# # -*- coding: utf-8 -*-
# # import os
# from os.path import join, pardir, dirname
# import numpy as np
# # from spotpy import *
# # import matplotlib.pyplot as plt
# # import ReportTemplates
# from pcraster import pcr2numpy, readmap
# from openpyxl import Workbook, load_workbook
# from openpyxl.chart import (ScatterChart, Reference, Series, )
# from openpyxl.chart.trendline import Trendline
# # from openpyxl.formatting import Rule
# from openpyxl.styles import PatternFill
# from openpyxl.formatting.rule import CellIsRule
#===============================================================================
#!/usr/bin/python2.7
# -*- coding: utf-8 -*-
# import os
from os.path import join, pardir, dirname
import numpy as np
import itertools
# from spotpy import *
# import matplotlib.pyplot as plt
# import ReportTemplates
from pcraster import pcr2numpy, readmap, areaaverage, ifthenelse
from openpyxl import Workbook, load_workbook
from openpyxl.chart import (ScatterChart, Reference, Series, )
from openpyxl.chart.trendline import Trendline
# from openpyxl.formatting import Rule
from openpyxl.styles import PatternFill
from openpyxl.formatting.rule import CellIsRule
from datetime import datetime
from shutil import copy2

path2maps = "H:\publications\Intercropping paper\Scenarios\La_Danta_Landscape_Scenarios\Landscape_Dispersos_LUCGen_NoLUC"
path2maps = "H:\publications\Intercropping paper\Scenarios\La_Danta_Landscape_Scenarios\Landscape_Dispersos_LUCGen_NoLUC"
output_folders = ["Dispersos_10y_LUCGen\maps\Disp10y_LUCGen_out_round1", "Dispersos_10y_NoLUC\maps\Disp10y_NoLUCout_round1"]
# define list with output names
outputs = ["actcs", "c_atD"]
# user entry: number of time steps
timesteps = 2190
# user input: highest id of lc
max_lc = 11
# name of LC map and LC map must be the same in all scenarios
landcover_map_name = join(path2maps, "Dispersos_10y_LUCGen\maps\landuse01.map")
landcovermap = readmap(landcover_map_name)
landcoverasc = pcr2numpy(landcovermap, np.nan)
landcoverasc = landcoverasc[np.logical_not(np.isnan(landcoverasc))]
# print(landcoverasc)
lc_legend_prel = np.unique(landcoverasc)
# print(lc_legend)
lc_legendb = np.clip(lc_legend_prel, 1, max_lc)
lc_legend = np.unique(lc_legendb)
print("check lc legend: " + str(lc_legend))
block_size = 2 * len(lc_legend) + 1
print("block_size: " + str(block_size))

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
		# create headers, two per LU (mean, std)
		for header_col in range(len(lc_legend)):
			header_col += 1
			header_mean = ws.cell(row = 1, column = scen * block_size + 2 * header_col, value = 'S{}_LC{}'.format(scen + 1, header_col) + '_mean')
			header_std = ws.cell(row = 1, column = scen * block_size + 1 + 2 * header_col, value = 'S{}_LC{}'.format(scen + 1, header_col) + '_std')
		# zaehle output files mit gleichem Namen --> timesteps bestimmt
		# oder gehe immer einen timestep hoeher bis keiner mehr kommt
		for time in range(timesteps):
			time += 1
			# oeffne file 001 von output1
			fill_up = 11 - len(output_variable) - len(str(time))
			outfile_name = output_variable + fill_up * "0" + str(time)
			outfile = outfile_name[:8] + "." + outfile_name[8:]
			outfile_path = join(path2outputs, outfile)
			print("outfile_path: " + str(outfile_path))
			var = readmap(outfile_path)
			# iteriere ueber LU oder verwende landcover map, dann werden alle averages gleichzeitig erstellt. Wie erfolgt die Extraktion als non-spatial je Klasse?
			for lc in range(len(lc_legend)):
				lc_to_check = lc_legend[lc]
				# print("lc_to_check is " + str(lc_to_check))
				filter_map = ifthenelse(landcovermap == lc_to_check, var, np.nan)
				var_array = pcr2numpy(filter_map, np.nan)
				var_array_lc = np.ma.masked_invalid(var_array)
				single_mean = np.mean(var_array_lc)
				single_stdev = np.std(var_array_lc)
				# nur den gesuchten lc filtern, muss nicht lueckenlos von 1 hochgezaehlt sein
				print("single_mean_lc{}".format(lc_to_check) + ": " + str(single_mean))
				print("single_stdev_lc{}".format(lc_to_check) + ": " + str(single_stdev))
				# enter values into excel cells, always mean + std per LU and timestep
				ws.cell(row = time + 1, column = scen * block_size + 2 + 2 * lc).value = single_mean
				ws.cell(row = time + 1, column = scen * block_size + 3 + 2 * lc).value = single_stdev
				lc += 1
		# Save workbook
		wb_name = "area_av_" + outputs[out_count] + ".xlsx"
		wb.save(join(path2maps, wb_name))
		scen += 1
	out_count += 1
print("kenna")		

# create one graph of mean and stdev per LU
# combine graphs of all scenarios in each figure	
