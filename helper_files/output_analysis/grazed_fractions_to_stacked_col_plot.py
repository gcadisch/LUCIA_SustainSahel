# #!/home/cm/.local/lib/python3.6/site-packages
#!/home/cm/.local/lib/python2.7/site-packages
# -*- coding: utf-8 -*-

# Output extraction written for fractions of grazed biomass added up in a stacked (not standardized to 100%) column chart.
# Input data are provided in a text (e.g. csv) file, with x-axis (time step) as col0 and stacked y-axis columns in following cols.
# Colour codes are CSS4 standards
# A png is shown and saved to the folder where the input data live

import matplotlib.pyplot as plt
from os.path import join
import numpy as np

input_folder="/home/cm/Desktop/MLL paper 1/Lucia outputs/base_scen_fig6/"
file_name="grazed_fractions_S49C60Xr2o10W4M0_dr"
# file_name="grazed_fractions_S49C60Xr2o10W4M0_avr"
complete_path=join(input_folder,file_name)
complete_path_extension = complete_path + str(".csv")

timestep = np.genfromtxt(complete_path_extension, dtype=int, usecols=0)
leaves = np.genfromtxt(complete_path_extension, dtype=float, usecols=1)
stems = np.genfromtxt(complete_path_extension, dtype=float, usecols=2)
storage_organs = np.genfromtxt(complete_path_extension, dtype=float, usecols=3)
stand_lit = np.genfromtxt(complete_path_extension, dtype=float, usecols=4)

# key word labels refers to x-axis labels
labels = timestep

fig, ax = plt.subplots()

# using CSS4 colours
ax.bar(labels, leaves, label = 'Leaves', color = 'lightgreen')
ax.bar(labels, stems, label = 'Stems', color = 'black')
ax.bar(labels, storage_organs, label = 'Storage organs', color = 'red')
ax.bar(labels, stand_lit, label = 'Standing litter', color = 'peru')

ax.set_xlabel('Time step [days]')
ax.set_ylabel('Plant mass [Mg/ha/day]')
# Keep some free space left and right of the axis min and max
ax.set_xlim(-100, 7300)
ax.set_ylim(0, 0.045)
major_ticks = np.arange(0, 7201, 360)
ax.set_xticks(major_ticks)
ax.set_xticklabels(major_ticks, Rotation=45)
# plt.xticks(labels, rotation=45)
# plt.xticks, rotation=45)
ax.xaxis.grid(True)
# ax.grid(b = None)
plt.suptitle('Grazed plant fractions', fontsize=12)
plt.title(str(file_name), fontsize=9)
ax.legend()

plt.show()
fig.savefig(complete_path + str('.png'))