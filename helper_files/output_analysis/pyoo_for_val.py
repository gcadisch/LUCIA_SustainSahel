#!/home/cm/.local/lib/python3.6/site-packages
# -*- coding: utf-8 -*-
##!/home/cm/.local/lib/python2.7/site-packages
# ------ Start LibreOffice in the background --------------------------------------------------------------------
import subprocess
# Precondition: LibreOffice must run in the background
# subprocess.Popen(["soffice","'--accept=socket,host=localhost,port=2002;urp;'"])
subprocess.Popen(["soffice","'--accept=socket,host=localhost,port=2002;urp;'"])
# subprocess.Popen(["soffice", "'--accept=socket,host=localhost,port=2002;urp;', '--norestore', '--nologo', '--nodefault'"])#, '--headless'])
# pyoo recommends to start this from a different console (inside the folder where the pyoo files lives?)
# (--headless means LibreOffice will not open to show the results)
# soffice --accept="socket,host=localhost,port=2002;urp;" --norestore --nologo --nodefault # --headless
# Alternatively:
# soffice --accept="pipe,name=hello;urp;" --norestore --nologo --nodefault # --headless
# ------------------------------------------------------------------------------------------------------------------
from os.path import join, pardir, dirname
from datetime import datetime
from shutil import copyfile
import numpy as np
# from spotpy import *
# import matplotlib.pyplot as plt
# import ReportTemplates
from pcraster import pcr2numpy, readmap

import os
import pyoo
import uno
import itertools
import matplotlib.pyplot as plt
import matplotlib.pylab as pylab


desktop = pyoo.Desktop('localhost', 2002)
# desktop = pyoo.Desktop()

def CD(pred, obs):
	# ----- Calculate CD -------------
	obsAv = (np.array(obs)).sum() / float(len(obs))
	enum = ((np.array(obs) - obsAv) ** 2).sum()
	denom =	 ((np.array(pred) - np.array(obsAv)) ** 2).sum()
	return enum / denom

def NSE(pred, obs):
	# ----- Calculate Nash Sutcliffe EF -------------
	obsAv = (np.array(obs)).sum() / float(len(obs))
	obsObsAv = ((np.array(obs) - obsAv) ** 2).sum()
	predObs =  ((np.array(pred) - np.array(obs)) ** 2).sum()
	return (obsObsAv - predObs) / obsObsAv

def RMSE(pred, obs):
	# ----- Calculate Root mean squared error  -------------
	predObs =  ((np.array(pred) - np.array(obs)) ** 2).sum()
	obsAv = (np.array(obs)).sum() / float(len(obs))
	return np.sqrt((predObs / float(len(obs)))) * 100 / obsAv

def save_settings_file_with_timestamp():
	# Save the current Lucia settings so that runs with good model fit can always be reproduced
	logfilename = 'settings_%s.xml'%datetime.now().strftime('%d-%m-%Y_%H:%M:%S')
	logfile = join(scenarioFolder, logfilename)
	# sourcefile_name = 'settings.xml'
	sourcefile = join(scenarioFolder,  'settings.xml')
	copyfile(sourcefile, logfile)

######################################################################################
####################### User inputs ##################################################
######################################################################################
# Enter path to Lucia scenario folder (the one that contains the maps folder)
scenarioFolder = "/home/cm/Desktop/La_Danta_Calibration_light/Dec2019/"
# scenarioFolder = "/home/user/Schreibtisch/La_Danta_Calibration_light/Dec2019"
mapPath = join(scenarioFolder, "maps")
outputFolder = join(mapPath, "Outputs")

# Entr x and y coordinates of PCR output pixels to be reported
x_coord = [0, 3, 6]
y_coord = [1]

# Observed data
# Sequence per array: Fredy S&B, Fredy QSMAS, Gero S&B, Gero QSMAS, Rob S&B, Rob QSMAS
maize2011obs = [2.457, 2.422, 2.491, 1.384, 1.419, 1.176]
maize2013obs = [1.472, 1.288, 1.688, 1.376, 1.192, 1.24]
beans2011obs = [0.395, 0.387, 0.347, 0.169, 0.243, 0.869]
beans2013obs = [0.782, 0.791, 0.607, 0.655, 0.919, 0.791]

# Set tolerances for validation (conditional background colours of cells)
cd_min = 0.6
cd_max = 1.0
nse_min = 0.5
nse_max = 0.65
rmse_min = -10.
rmse_max = 10.0

# If CreateNewWorkbook == 1, a new workbook will be created,
# else columns are added into the existing one 
CreateNewWorkbook = 0
######################################################################################
####################### User inputs - end ############################################
######################################################################################

if CreateNewWorkbook:
	doc = desktop.create_spreadsheet()
	locale = doc.get_locale('en', 'us')
	sheet = doc.sheets[0]
	cells = sheet[:,:]
	cells.font_size = 10

####################### Enter headers for and values of observed data  ###############
	x = 0
	headerList = ["Maize 2011", "Beans 2011","Maize 2013","Beans 2013"]
	for header in range(1, 35, 11):
		h = sheet[header,0].value = headerList[x]
		sheet[header,0].font_weight = pyoo.FONT_WEIGHT_BOLD
		x += 1

	# Enter plot denominations
	y = 0
	plot = 3
	plotList = ["Fredy Conv","Fredy QSMAS","Gero Conv","Gero QSMAS","Rob Conv","Rob QSMAS"]
	for plot in range(2, 39, 11):
		for y in range (len(plotList)):
			p = sheet[plot + y, 0].value = plotList[y]
			y+=1
		plot += 1

	# Enter stats headers
	sheet[8,0].value = sheet[19,0].value = "CD 2011"
	sheet[9,0].value = sheet[20,0].value = "EF 2011"
	sheet[10,0].value = sheet[21,0].value = "RMSE 2011"
	sheet[30,0].value = sheet[41,0].value = "CD 2013"
	sheet[31,0].value = sheet[42,0].value = "EF 2013"
	sheet[32,0].value = sheet[43,0].value = "RMSE 2013"
	
	# Enter observed values
	sheet[1,1].value = "Observed"

	for q, maizeA in enumerate(maize2011obs):
		sheet[q + 2,1].value = maizeA
	for r, beanA in enumerate(beans2011obs):
		sheet[r + 13,1].value = beanA
	for s, maizeB in enumerate(maize2013obs):
		sheet[s + 24,1].value = maizeB
	for t, beanB in enumerate(beans2013obs):
		sheet[t + 35,1].value = beanB

else:
	# ---- Fill data into existing worksheet adding columns ----------------------
	filename = scenarioFolder + str("validation.ods")
	doc = desktop.open_spreadsheet(filename)	 
	locale = doc.get_locale('en', 'us')
	sheet = doc.sheets[0]	
####################### Extract predictions from output maps #######################
# ---- Determine last column with data and print header (time) ---------------------
for col in range(100):
	col += 1
	if sheet[1, col].value == str(""):
		dataCol = col
		break
		
sheet[1,dataCol].value = datetime.now().strftime('%d-%m-%Y_%H:%M:%S')

# ---- Predicted data entry ---------------------------------------------------------
startSCBlocks = [2, 13, 24, 35]
startICBlocks = [3, 14, 25, 36]
outputFileName = ["yCSCD000.641","yCSCD001.371","secYSC00.730","secYSC01.460","yCICD000.641","yCICD001.371","secYIC00.730","secYIC01.460"]

jn = 0
jo = 0
while jn < len(outputFileName):
	outputFilePath = join(outputFolder, outputFileName[jn])
	outputFile = readmap(outputFilePath)
	outputArray = pcr2numpy(outputFile, np.nan)
	outputArray = np.around(outputArray, decimals=3, out=None)
	# print("outputArray: " + str(outputArray))
	
	kl = 0
	if jn <= 3:
		pix = 0
		startBlock = startSCBlocks[jn]
		
	elif jn > 3:
		pix = 1
		startBlock = startICBlocks[jo]
		jo += 1

	while kl < len(x_coord):
		outputValue = (outputArray[y_coord, pix]).item()
		outputValue = np.around(outputValue, decimals=3, out=None)
		# print("outputValue: " + str(outputValue))
		sheet.number_format = locale.format(pyoo.FORMAT_FLOAT)
		sheet[startBlock + 2 * kl, dataCol].value = float(outputValue)
		kl += 1
		pix += 3
	jn += 1

####################### Statistics ################################
# ------ Extract arrays with predictions --------------------------
maize2011pred = []
ini_maize2011 = 2	# ini stands for start row
for l in range(ini_maize2011, ini_maize2011 + 6):
	val = sheet[l,dataCol].value
	maize2011pred.append(val)
	l+=1

beans2011pred = []
ini_beans2011 = 13
for m in range(ini_beans2011, ini_beans2011 + 6):
	val = sheet[m,dataCol].value
	beans2011pred.append(val)
	m+=1

maize2013pred = []
ini_maize2013 = 24
for n in range(ini_maize2013, ini_maize2013 + 6):
	val = sheet[n,dataCol].value
	maize2013pred.append(val)
	n+=1

beans2013pred = []
ini_beans2013 = 35
for o in range(ini_beans2013, ini_beans2013 + 6):
	val = sheet[o,dataCol].value
	beans2013pred.append(val)
	o+=1

# ------ Apply stats functions and export values to excel ----------------
cd_maize2011 = CD(maize2011pred, maize2011obs)
sheet[8, dataCol].value = cd_maize2011
nse_maize2011 = NSE(maize2011pred, maize2011obs)
sheet[9,dataCol].value = nse_maize2011
rmse_maize2011 = RMSE(maize2011pred, maize2011obs)
sheet[10,dataCol].value = rmse_maize2011
corr = np.corrcoef(maize2011obs, maize2011pred)[0,1]
rsq_maize2011 = np.around(corr**2, decimals=2, out=None)

cd_beans2011 = CD(beans2011pred, beans2011obs)
sheet[19,dataCol].value = cd_beans2011
nse_beans2011 = NSE(beans2011pred, beans2011obs)
sheet[20,dataCol].value = nse_beans2011
rmse_beans2011 = RMSE(beans2011pred, beans2011obs)
sheet[21,dataCol].value = rmse_beans2011
corr = np.corrcoef(beans2011obs, beans2011pred)[0,1]
rsq_beans2011 = np.around(corr**2, decimals=2, out=None)

cd_maize2013 = CD(maize2013pred, maize2013obs)
sheet[30,dataCol].value = cd_maize2013
nse_maize2013 = NSE(maize2013pred, maize2013obs)
sheet[31,dataCol].value = nse_maize2013
rmse_maize2013 = RMSE(maize2013pred, maize2013obs)
sheet[32,dataCol].value = rmse_maize2013
corr = np.corrcoef(maize2013obs, maize2013pred)[0,1]
rsq_maize2013 = np.around(corr**2, decimals=2, out=None)

cd_beans2013 = CD(beans2013pred, beans2013obs)
sheet[41,dataCol].value = cd_beans2013
nse_beans2013 = NSE(beans2013pred, beans2013obs)
sheet[42,dataCol].value = nse_beans2013
rmse_beans2013 = RMSE(beans2013pred, beans2013obs)
sheet[43,dataCol].value = rmse_beans2013
corr = np.corrcoef(beans2013obs, beans2013pred)[0,1]
rsq_beans2013 = np.around(corr**2, decimals=2, out=None)

####################### Conditional formatting #######################
green = 0xCAFF97
red = 0xEA9999

# Koennte man eleganter in eine Schleife packen
# CD_values = [cd_maize2011, cd_beans2011, cd_maize2013, cd_beans2011]
# CD_ranges = [8, 19, 30, 41]
# for a in range(CD_values):
	# for b in range(CD_ranges):
		# sheet[CD_ranges,dataCol].background_color == green if cd_min < CD_values <= cd_max\
		# else sheet[CD_ranges,dataCol].background_color == red
		# b+=1
	# a+=1

if cd_min < cd_maize2011 <= cd_max:
	sheet[8,dataCol].background_color = green
else:
	sheet[8,dataCol].background_color = red

if nse_min < nse_maize2011 <= nse_max:
	sheet[9,dataCol].background_color = green
else:
	sheet[9,dataCol].background_color = red

if rmse_min < rmse_maize2011 <= rmse_max:
	sheet[10,dataCol].background_color = green
else:
	sheet[10,dataCol].background_color = red

if cd_min < cd_beans2011 <= cd_max:
	sheet[19,dataCol].background_color = green
else:
	sheet[19,dataCol].background_color = red

if nse_min < nse_beans2011 <= nse_max:
	sheet[20,dataCol].background_color = green
else:
	sheet[20,dataCol].background_color = red

if rmse_min < rmse_beans2011 <= rmse_max:
	sheet[21,dataCol].background_color = green
else:
	sheet[21,dataCol].background_color = red

if cd_min < cd_maize2013 <= cd_max:
	sheet[30,dataCol].background_color = green
else:
	sheet[30,dataCol].background_color = red

if nse_min < nse_maize2013 <= nse_max:
	sheet[31,dataCol].background_color = green
else:
	sheet[31,dataCol].background_color = red

if rmse_min < rmse_maize2013 <= rmse_max:
	sheet[32,dataCol].background_color = green
else:
	sheet[32,dataCol].background_color = red

if cd_min < cd_beans2013 <= cd_max:
	sheet[41,dataCol].background_color = green
else:
	sheet[41,dataCol].background_color = red

if nse_min < nse_beans2013 <= nse_max:
	sheet[42,dataCol].background_color = green
else:
	sheet[42,dataCol].background_color = red

if rmse_min < rmse_beans2013 <= rmse_max:
	sheet[43,dataCol].background_color = green
else:
	sheet[43,dataCol].background_color = red

####################### Scatter plots obs vs pred #######################
# ------ Using matplotlib (pyoo chart editing is poorly documented) -----
plt.figure(1)
plt.subplot(221)
plt.scatter(maize2011obs,maize2011pred)
plt.axis([0, max(maize2011obs) + 0.5, 0, max(maize2011pred) + 0.5])
plt.text(0.2,0.2, "Maize 2011\nr-sqr: " + str(rsq_maize2011), fontsize=10)
plt.ylabel('Predicted')

# Fit trendline (3rd argument being dimension, i.e. 1 = linear) ---------
z = np.polyfit(maize2011obs, maize2011pred, 1)
p = np.poly1d(z)
pylab.plot(maize2011obs,p(maize2011obs),"-r")
# Regression equation:
# print("y = {}x + {}".format(z[0],z[1]))

plt.subplot(222)
plt.scatter(beans2011obs,beans2011pred)
plt.axis([0, max(beans2011obs) + 0.5, 0, max(beans2011pred) + 0.5])
plt.text(0.2,0.2, "Beans 2011\nr-sqr: " + str(rsq_beans2011), fontsize=10)
z = np.polyfit(beans2011obs, beans2011pred, 1)
p = np.poly1d(z)
pylab.plot(beans2011obs,p(beans2011obs),"-r")
# print("y = {}x + {}".format(z[0],z[1]))

plt.subplot(223)
plt.scatter(maize2013obs,maize2013pred)
plt.axis([0, max(maize2013obs) + 0.5, 0, max(maize2013pred) + 0.5])
plt.text(0.2,0.2, "Maize 2013\nr-sqr: " + str(rsq_maize2013), fontsize=10)
z = np.polyfit(maize2013obs, maize2013pred, 1)
p = np.poly1d(z)
pylab.plot(maize2013obs,p(maize2013obs),"-r")
# print("y = {}x + {}".format(z[0],z[1]))

plt.subplot(224)
plt.scatter(beans2013obs,beans2013pred)
plt.axis([0, max(beans2013obs) + 0.5, 0, max(beans2013pred) + 0.5])
plt.text(0.2,0.2, "Beans 2013\nr-sqr: " + str(rsq_beans2013), fontsize=10)
plt.xlabel('Observed')
plt.show()
z = np.polyfit(beans2013obs, beans2013pred, 1)
p = np.poly1d(z)
pylab.plot(beans2013obs,p(beans2013obs),"-r")
# print("y = {}x + {}".format(z[0],z[1]))

########## Save and close ############################################################	
input("Press Enter to save & close table and save settings file (in scenario folder)")
doc.save()
plt.close(fig=None)
doc.close()
save_settings_file_with_timestamp()
print("Saved settings file with timestamp")

# to do
# soffice laeuft noch nicht korrekt im Hintergrund, man muss erst soffice aus dem pyoo folder oeffnen, dann geht auch subprocess
# wichtig: Version, die mit python 2 PCRaster harmoniert (Pfad entsprechend setzen)
# Check if create file == 0, then validation.ods must be in the scenario folder; if not issue warning
# try fuer	CreateNewWorkbook bauen: Falls keine Datei vorhanden, dann eins anlegen und user feedback geben
# try einbauen fuer den Fall, dass Laufzeit 1460 d betraegt und ein Teil der Daten nicht vorliegen (dann muss auch die Statistik anders sein bzw der zweite Teil muss einfach n.a. gesetzt werden)