#!/home/cm/.local/lib/python3.6/site-packages
# #!/home/cm/.local/lib/python2.7/site-packages
# -*- coding: utf-8 -*-

import sys
import os
import glob
from os.path import join
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.lines as mlines

# ############## User input section #########################################################
# results_folder = "/home/user/Desktop/MLL_outputs_combined_AGB_herdBW_script_11j/"
# results_folder = "/home/user/Desktop/MLL_outputs_combined_AGB_herdBW/"
# scenarioFolder = "/home/user/Desktop/MLL_outputs_combined_AGB_herdBW/troost-2021-03-20-02-19-29_boranaST_S49C60Xr2o10W4M0_cattleDecisions_Jan_2020_drought_new/"
# test_file_name = "agbSCD_S49C60Xr2o10W4M0_dr"

#---- Select files for extraction ---
# Druckt eine Liste der Dateinamen mit Pfad, aber in zufälliger Reihenfolge
# csv_list = glob.glob(join(results_folder,'/home/user/Desktop/MLL_outputs_combined_AGB_herdBW/**/agbSCD_S*.csv'), recursive=True)

# Waere gut, hier einen falschen Pfad bzw Filter abzufangen
csv_list = glob.glob('/media/user/Elements/Savanna friends/Publications Presentations/Savanna coupling paper 1/Lucia outputs/MLL_Laeufe_Juli_2021_zu_Manuskript_v11c/**/agbSCD_herdbw_*.csv', recursive=True)
# csv_list = glob.glob('/media/user/Elements/Savanna friends/Publications Presentations/Savanna coupling paper 1/MLL_outputs_combined_AGB_herdBW/**/agbSCD_S*.csv', recursive=True)

# In our case the folders are indexed by date and the scenarios were run in the sequence needed, so we can sort by folder name
csv_list_sorted = sorted(csv_list)
# print(csv_list_sorted) # Getestet: Diese reihenfolge wird in den subplots von oben links nach rechts zeilenweise eingelesen
# --- Define composite plot format ---
left_y_label = "AGB [Mg/ha]"
right_y_label = "Herd bw [kg]"
x_label = "Simulation time [d]"

# Define headers of the cols and rows in the composite figure (i.e. the scenarios)
subplot_col_headers = ["avr", "drought", "norm_prices", "red_prices"]
subplot_row_headers = ["54 ha no res.", "54 ha half res.", "27 ha no res."]

##############################################################################################
mlh_col1 = '''Std cattle prices
Typical rain'''
mlh_col2 = '''Std cattle prices
Drought'''
mlh_col3 = '''Reduced prices
Typical rain'''
mlh_col4 = '''Reduced prices
Drought'''
mlh_row1 = '''54 ha no reserve'''
mlh_row2 = '''54 ha 1/2 reserve'''
# --- Original
# mlh_row2 = '''Herd bw [kg]
# 54 ha half res.'''
mlh_row3 = '''27 ha no reserve'''

# --- Determine how subplots are arranged in the composite fig ---
rows_in_fig = len(subplot_row_headers)
cols_in_fig = len(subplot_col_headers)

fig = plt.figure()
# Diese Zeile hat einen zusätzlichen Satz an ticks und tick labels eingeführt, die den korrekten Satz unterlagerten
# fig, axs = plt.subplots(rows_in_fig, cols_in_fig, sharex=True, sharey=True)
# plt.suptitle("Grassland AGB and herd body weight")

for i in range (len(csv_list_sorted)):
    time_steps = np.genfromtxt(csv_list_sorted[i], skip_header=1, usecols=0)
    AGB_average = np.genfromtxt(csv_list_sorted[i], skip_header=1, usecols=7)
    AGB_stdev = np.genfromtxt(csv_list_sorted[i], skip_header=1, usecols=8)
    herd_bw = np.genfromtxt(csv_list_sorted[i], skip_header=1, usecols=9, missing_values = 'n.a.', filling_values = None)
    
    # Adding subplots one by one
    file_identifier = csv_list_sorted[i]
    ax1 = fig.add_subplot(rows_in_fig,cols_in_fig, i+1)
    # Create a second y axis
    ax2 = ax1.twinx()
    # Plot error line plot with bars and then on top (zorder = 2) the line without error bars in a different colour; alpha is transparency (0-1, low value = very transparent)
	# List of named colours: https://matplotlib.org/stable/gallery/color/named_colors.html
    ax1.errorbar(time_steps, AGB_average, yerr = AGB_stdev, color = "orange", alpha = 0.4, elinewidth=0.1, zorder=1)
    ax1.plot(time_steps, AGB_average, color="blue", label = csv_list_sorted[i], linewidth = 0.5, zorder=2)
    ax1.set_ylim(0, 2.7)
#    legend1 = ax1.plot
    # Zur Kontrolle der korrekten Anordnung der subplots:
    # ax2.set_title(file_identifier[-30:], fontsize=6, y=1.0, pad=-14)
    ax2.tick_params(left = False, labelleft = False)
    ax2.scatter(time_steps, herd_bw, color = "green", s = 2)
    ax2.set_ylim(0, 20000)
    
    # Formatting ticks and tick labels
    major_xticks = np.arange(0, 7201, 7200)
    ax1.set_xticks(major_xticks)
    major_y1ticks = np.arange(0,3.1,1)
    major_y2ticks = np.arange(0,17000,5000)
    
    # Label only the upper left axis
    if i == 0:
        ax1.set_ylabel(left_y_label, fontsize=9)

    # Set left y-axis ticks and tick labels only on the left subplots
    if i % cols_in_fig == 0:
        ax1.axes.yaxis.set_ticks(major_y1ticks)
        ax1.axes.yaxis.set_ticklabels(major_y1ticks, fontsize=8)
    else:
        ax1.axes.yaxis.set_ticks([])
        ax1.axes.yaxis.set_ticklabels([])
        
    # Set right y-axis ticks and tick labels only on the right subplots
    if i == 0:
        ax1.set_title(mlh_col1, fontsize=9, backgroundcolor="gainsboro")
    if i == 1:
        ax1.set_title(mlh_col2, fontsize=9, backgroundcolor="gainsboro")
    if i == 2:
        ax1.set_title(mlh_col3, fontsize=9, backgroundcolor="gainsboro")
    if i == 3:
        ax1.set_title(mlh_col4, fontsize=9, backgroundcolor="gainsboro")
    if i == cols_in_fig - 1:
        ax2.set_ylabel(mlh_row1, fontsize=9, backgroundcolor="gainsboro")
        ax2.yaxis.set_label_coords(1.8, 0.5)
        # This cannot be added as additional y_label, it would be overwritten by the one above --> text
        ax2.text(1.5, 0.95, right_y_label, fontsize=9, transform=ax2.transAxes, rotation = 90, verticalalignment='top') #  
    if i == 2 * cols_in_fig - 1:
        ax2.set_ylabel(mlh_row2, fontsize=9, backgroundcolor="gainsboro")
        ax2.yaxis.set_label_coords(1.8, 0.5)
    if i == 3 * cols_in_fig - 1:
        ax2.set_ylabel(mlh_row3, fontsize=9, backgroundcolor="gainsboro")
        ax2.yaxis.set_label_coords(1.8, 0.5)

    if i % cols_in_fig == cols_in_fig - 1:
        ax2.axes.yaxis.set_ticks(major_y2ticks)
        ax2.axes.yaxis.set_ticklabels(major_y2ticks, fontsize=8)
        # ax2.ticklabel_format(useMathText=True)
    else:
        ax2.axes.yaxis.set_ticks([])
        ax2.axes.yaxis.set_ticklabels([])
    
    # Set the x-axis label ("Time step [days]") only on the right bottom subplot
    if i == len(csv_list_sorted) - 1:
        ax1.set_xlabel(x_label, fontsize=10)

    # Set x-axis ticks and tick labels only on the bottom row subplots
    if (i + 1) // rows_in_fig >= rows_in_fig:
        ax1.axes.xaxis.set_ticks(major_xticks)
        ax1.axes.xaxis.set_ticklabels(major_xticks, fontsize=8)
    else:
    # if (i + 1) // rows_in_fig < rows_in_fig:
        ax1.axes.xaxis.set_ticks([])
        ax1.axes.xaxis.set_ticklabels([])
    # ax2.tick_params(left = False, labelleft = False, labelbottom = False, bottom = False)
# Hier fehlts noch:
agb_marker = mlines.Line2D([], [], color='blue', marker=None, linestyle='-', label=left_y_label)
bw_marker = mlines.Line2D([], [], color='green', marker='o', linestyle='None', markersize=3, label=right_y_label)
fig.legend(handles=[agb_marker, bw_marker], loc='lower left', fontsize=8, frameon=False, framealpha=0)

fig.tight_layout()
plt.subplots_adjust(hspace=0.1, wspace=0.1)
plt.show()
# output_file = str(join(results_folder, "agb_herdbw"))
# fig.savefig(output_file)
fig.savefig('agb_herdbw.png', dpi=300)

### TO DO ####
# Test: Passen herd bw und AGB zusammen (gehören sie immer zum selben Szenario)?
# Legendeneinträge identifizieren, Position mit offset
# red_patch = mpatches.Patch(color='red', label='The red data')
# blue_patch = mpatches.Patch(color='blue', label='The blue data')
# plt.legend(handles=[red_patch, blue_patch])
# Scientific notation for herd bw

# Hat nicht funktioniert:
#---- Select files for extraction ---
# Klappt nicht:
# for files in scenarioFolder:
# for file in os.listdir('.'):
#	 if fnmatch.fnmatch(file, '*.csv'):
# possible_file_endings = ['_avr.csv', '_dr.csv']

# funktioniert (aber nicht mit results_folder):
# for file in os.listdir(scenarioFolder):
	 # if file.endswith(".csv"):
		 # print(os.path.join(scenarioFolder, file))

# Druckt nur die Dateinamen ohne Pfad in zufälliger Reihenfolge ##########
# for root, dirs, files in os.walk(results_folder):
	# for csv_file in files:
		# if csv_file.startswith("agbSCD_S") and csv_file.endswith(".csv"):
			# path = abspath(csv_file)
			# print(csv_file)

# Klappt nicht: time_steps, AGB_average = ... usecols = (0,7)
# Klappt nicht: Erkenne Leerstellen in csv files als mv

# Dynamische Maxima müssten über alle Runden aktualisiert werden, dh raus aus dem loop und wieder rein oder alle in einen array, max AGB_av+AGB_stdev bzw np.nanmax(herd_bw)
    # max_y_ax1 = max(AGB_stdev)
    # max_y_ax2 = np.nanmax(herd_bw)
    # ax1.set_ylim(0,max_y_ax1)
    # ax2.set_ylim(0,max_y_ax2)
    # axs[i].label_outer()

