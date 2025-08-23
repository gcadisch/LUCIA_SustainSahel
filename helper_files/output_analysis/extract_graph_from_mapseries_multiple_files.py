# #!/home/cm/.local/lib/python3.6/site-packages
#!/home/cm/.local/lib/python2.7/site-packages
# -*- coding: utf-8 -*-

# Code snippet "extract point data time series from map series and produce multiple line graphs (from different points or scenarios) in one figure"
# Purpose: Before a model run, interesting points for time series analysis may not be known.
# This code allows to determine sample points a posteriori if map series have been reported from the run.
# Matplotlib also allows to create decent graphs for publications (in contrast to aguila).
import sys
import os
from os.path import join, pardir, dirname
import numpy as np
from pcraster import pcr2numpy, readmap, setglobaloption, xcoordinate, ycoordinate, cellvalue, report, max
import matplotlib.pyplot as plt
import matplotlib.pylab as pylab
from pylab import *

setglobaloption("unitcell")	# gives pixel index independently of size
setglobaloption("coorul")	# enumerate from upper left (alternatives: coorlr or coorcentre)

def generate_coord_ref_maps():
	# Generate reference maps from which data points can be selected
	# area_map_name = join(mapPath, "areaCalib.map")	# a boolean map of the area
	area_map_name = join(scenarioFolder, name_area_map)	# a boolean map of the area
	area = readmap(area_map_name)
	# x and y are swapped in pcraster 
	x_coordinates = ycoordinate(area) + 1	# shows x values for all true pixels
	y_coordinates = xcoordinate(area) + 1	# shows y values for all true pixels
	report(x_coordinates, "xcors.map")
	report(y_coordinates, "ycors.map")

#######################################################################################
###### User input section #############################################################
#######################################################################################
# Enter path to Lucia scenario folder (the one that contains the maps folder)
# scenarioFolder = "/home/cm/Desktop/La_Danta_Calibration_light/Dec2019/"
scenarioFolder = "/home/cm/Desktop/MLL_results/"
scenario_list = [\
"troost-2021-03-20-02-19-29_boranaST_S49C60Xr2o10W4M0_cattleDecisions_Jan_2020_drought_new_GCTestingMilk/Outputs_boranaST_S49C60Xr2o10W4M0",
"troost-2021-03-20-06-18-52_boranaST_S49C60Xr2o10W4M0_cattleDecisions_Jan_2020_GCTestingMilk/Outputs_boranaST_S49C60Xr2o10W4M0",
"troost-2021-03-20-09-47-43_boranaST_S50C60Xr2o10W4M0_cattleDecisions_Jan_2020_drought_new_GCTestingMilk/Outputs_boranaST_S50C60Xr2o10W4M0"]

# Short scenario name for saving to plots and data files
scenario_name_list = [\
"S49C60Xr2o10W4M0_dr",
"S49C60Xr2o10W4M0_avr",
"S50C60Xr2o10W4M0_dr"]

variable_name_list = [\
'agbSCD',
'gragb']#,
# 'grlv',
# 'grst',
# 'grso',
# 'grdead'
# 'edCPagb'.
# 'tpasdm']

y_label_list = [\
"AGB [Mg/ha]",
"Grazed AGB [Mg/ha]"]#,
# "Grazed leaf biomass [Mg/ha]",
# "Grazed stem biomass [Mg/ha]",
# "Grazed sotrage organ biomass [Mg/ha]",
# "Grazed standing litter [Mg/ha]",
# "Edible crude protein in AGB [Mg/ha]",
# "Total pasture demand [Mg/ha]"]

for scen in range(len(scenario_name_list)):
	print("Scenario (outer) loop iteration " + str(scen+1))
	mapPath = join(scenarioFolder, scenario_list[scen])
	outputFolder = join(mapPath, "Outputs")

	name_area_map = "borana_area.map"

	# Pixels from which to produce timeseries (optionally create map with coordinates gen_ref_map = 1)
	# Counterintuitive: x is y and y is x, when comparing to xcors and ycors.map
	# y_values = [104,105,106,107,107,108,107,108,107,108,109,107,108,109,110,106,107,108,109,109]
	# x_values = [51,51,51,51,52,52,53,53,54,54,54,55,55,55,55,56,56,56,56,57]
	# Centre pixels
	y_values = [88,89,90,87,88,89]
	# y_values = [81,79,80,81,81,82,83,81,82,83,83,84,89,90,91,83,84,88,89,90,81]
	x_values = [49,49,49,50,50,50]
	xy_range = len(x_values)

	# How many timesteps to plot in graphs?
# dummy
	last_time_step = 7

	for var in range(len(variable_name_list)):
		print("Variable (inner) loop iteration " + str(var+1))
		
		# Which variable to report? First seven letters of lucia output files
		variable_name = variable_name_list[var]
		# y-axis label for plots
		y_label = y_label_list[var]
		# To do: Report multiple variables

		# Determine how subplots are arranged
		rows_in_fig = 2
		cols_in_fig = 3

		########### User extras #######
		# Do you want (1) a reference map to locate coordinates or not (0)?
		gen_ref_map = 1
		# Check if # of maps >= time steps
		input_check = 1

		#######################################################################################
		#######################################################################################
		#######################################################################################

		# Extract all files of the requested variable into a list
		path = outputFolder
		file_list = []
		for i in os.listdir(path):
			if os.path.isfile(os.path.join(path,i)) and variable_name in i:
				file_list.append(i)
			# grab last 5 characters of the file name:
			def last_5chars(x):
				return(x[-5:])
			sorted_file_list = sorted(file_list, key = last_5chars)

		#### Checks ###
		# Produce map with x and y coordinate (to select coordinates for graphs)
		if gen_ref_map == 1:
			generate_coord_ref_maps()
		# Check whether map name is unique: Number of files must be equal to last_time_step
		if input_check == 1 and len(file_list) < last_time_step:
			print("Number of output variable maps must be >= last time step entered; the script will stop now")
			sys.exit()
		# To do: Make sure x_values and y_values are on boolean true cells of sampled map
		# if max(x_values) > max(x_coordinates):
			# print("Choose sample point inside map; the script will stop now")
			# sys.exit()

		####### Extract and plot graphs per pair of coordinates ###########
		list_of_lists = []
		data_indexed = {}
		legend_index = []
		s = []

		# To produce multiple plots in one figure
		# fig, ax = plt.subplots(rows_in_fig, cols_in_fig, sharex='col', sharey='row', gridspec_kw={'hspace': 0, 'wspace': 0})
		# fig, ax = plt.subplots(rows_in_fig, cols_in_fig, sharex=True, sharey=True, gridspec_kw={'hspace': 0, 'wspace': 0})
		fig, ax = plt.subplots(sharex=True, sharey='row')
		plt.tick_params(axis='x',bottom=False,labelbottom=False)
		plt.tick_params(axis='y',left=False,labelleft=False)
		
		scenario_name = scenario_name_list[scen]
		fig.suptitle(variable_name[0:7] + " " + scenario_name)
		fig.text(0.5, 0.04, 'time (d)', ha='center')
		fig.text(0.04, 0.5, y_label, va='center', rotation='vertical')
			
		for xy_pair in range(xy_range):
			# For every coordinate call the resp cell value
			x_val = x_values[xy_pair] + 1
			y_val = y_values[xy_pair] + 1
			data_indexed[xy_pair] = {}
			point_data_list = []
			legend_index.append(xy_pair + 1)
			for time_step in range(last_time_step):
				# For every time step call the resp map
				curr_file = sorted_file_list[time_step]
				sampled_map = readmap(join(outputFolder, curr_file))
				# Extract the value of this cell and append to list
				cel_val = cellvalue(sampled_map, x_val, y_val)
				point_data_list.append(cel_val[0])
				# print("point_data_values for xy_pair " + str(xy_pair + 1) + " and timestep " + str(time_step + 1) + "is: " + str(point_data_list))
				if time_step == last_time_step - 1:
					data_indexed[xy_pair] = point_data_list
					# print("point_data_values for xy_pair " + str(xy_pair + 1) + " and timestep " + str(time_step + 1) + " is: " + str(data_indexed[xy_pair]))

			max_val = np.max(point_data_list)
			t = arange(0.0, last_time_step, 1)
			s = data_indexed[xy_pair]
			# legend(legend_index)

			ax = fig.add_subplot(rows_in_fig,cols_in_fig,xy_pair+1)
			ax.text(.5,.9,"pixel" + str(x_val) + " / " + str(y_val),horizontalalignment='center',transform=ax.transAxes,fontsize=6)
			# ax.set_ylim(0,max_val)
			# This would label every single subplot
			# ax.set(xlabel='time (d)', ylabel=y_label)
			ax.label_outer()
			plt.plot(t,s)
			
			# This is for saving the array, not for plotting
			list_of_lists.append(data_indexed[xy_pair])

		output_name = str(variable_name) + "_" + str(scenario_name)
		output_path = join(mapPath, output_name)
		# Produce a jpg as output
		fig.savefig(output_path + str('.jpg'))
		# Open the figure for checking (BUT the script will not continue until figure is closed again!)
        # show()

		# Produce and transpose an array of all timeseries and save it
		mat = np.array(list_of_lists)
		transposed = mat.T
		np.savetxt(output_path + str('.csv'), transposed, delimiter=",")