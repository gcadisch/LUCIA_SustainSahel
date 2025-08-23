#!/usr/bin/python2.7
# -*- coding: utf-8 -*-
# import os
from os.path import join, pardir, dirname
from datetime import datetime
from shutil import copyfile
import numpy as np
# from spotpy import *
# import matplotlib.pyplot as plt
# import ReportTemplates
from pcraster import pcr2numpy, readmap
from openpyxl import Workbook, load_workbook
from openpyxl.chart import (ScatterChart, Reference, Series, )
from openpyxl.chart.trendline import Trendline
# from openpyxl.formatting import Rule
from openpyxl.styles import PatternFill
from openpyxl.formatting.rule import CellIsRule

# ----- Calculate CD -------------
def CD(pred, obs
):
    obsAv = (np.array(obs)).sum() / float(len(obs))
    enum = ((np.array(obs) - obsAv) ** 2).sum()
    denom =  ((np.array(pred) - np.array(obsAv)) ** 2).sum()
    return enum / denom
# ----- Calculate Nash Sutcliffe EF -------------
def NSE(pred, obs):
    obsAv = (np.array(obs)).sum() / float(len(obs))
    obsObsAv = ((np.array(obs) - obsAv) ** 2).sum()
    predObs =  ((np.array(pred) - np.array(obs)) ** 2).sum()
    return (obsObsAv - predObs) / obsObsAv
# ----- Calculate Root mean squared error  -------------
def RMSE(pred, obs):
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

####################### General user inputs (from future GUI)  #######################
scenarioFolder= "/home/cm/Desktop/La_Danta_Calibration_light/Dec2019"
mapPath = join(scenarioFolder, "maps")
outputFolder = join(mapPath, "6")

# x and y coordinates of pixels to be reported (case-specific)
x_coord = [0, 3, 6]
y_coord = [1]

# Observed data
# Sequence per array: Fredy S&B, Fredy QSMAS, Gero S&B, Gero QSMAS, Rob S&B, Rob QSMAS
maize2011obs = [2.457, 2.422, 2.491, 1.384, 1.419, 1.176]
maize2013obs = [1.472, 1.288, 1.688, 1.376, 1.192, 1.24]
beans2011obs = [0.395, 0.387, 0.347, 0.169, 0.243, 0.869]
beans2013obs = [0.782, 0.791, 0.607, 0.655, 0.919, 0.791]

# If CreateNewWorkbook == 1, a new workbook will be created, else columns are added into the existing one 
# to do: If 0, then a file named Validation.xlsx must be in the same folder as this file
CreateNewWorkbook = 0
if CreateNewWorkbook:
    # --- Create a new workbook ----------
    wb = Workbook()
    ws = wb.active

####################### Enter headers for and values of observed data  #######################
    x = 0
    headerList = ["Maize 2011","Maize 2013","Beans 2011","Beans 2013"]
    for header in range(2, 33, 10):
        h = ws.cell(row = header, column = 1, value = headerList[x])
        x += 1

    # Enter plot denominations
    y = 0
    plot = 3
    plotList = ["Fredy Conv","Fredy QSMAS","Gero Conv","Gero QSMAS","Rob Conv","Rob QSMAS"]
    for plot in range(3, 39, 10):
        for y in range (len(plotList)):
            p = ws.cell(row = plot + y, column = 1, value = plotList[y])
            y+=1
        plot += 1

    # Enter stats headers
    ws['A9'] = ws['A29'] = "CD 2011"
    ws['A10'] = ws['A30'] = "EF 2011"
    ws['A11'] = ws['A31'] = "RMSE 2011"
    ws['A19'] = ws['A39'] = "CD 2013"
    ws['A20'] = ws['A40'] = "EF 2013"
    ws['A21'] = ws['A41'] = "RMSE 2013"
    
    # Enter observed values
    ws['B1'] = "Observed"

    for q, maizeA in enumerate(maize2011obs):
        ws.cell(row = q + 3, column = 2).value = maizeA
    for r, maizeB in enumerate(maize2013obs):
        ws.cell(row = r + 13, column = 2).value = maizeB
    for s, beanA in enumerate(beans2011obs):
        ws.cell(row = s + 23, column = 2).value = beanA
    for t, beanB in enumerate(beans2013obs):
        ws.cell(row=t + 33, column = 2).value = beanB
else:
    # ---- Fill data into existing worksheet adding columns ----------
    wb = load_workbook(filename = join(scenarioFolder, 'Validation.xlsx'))
    ws = wb.active

####################### Extract predictions from output maps #######################
# ---- Determine last column with data
dataCol = ws.max_column + 1
ws.cell(row = 2, column = dataCol).value = datetime.now().strftime('%d-%m-%Y_%H:%M:%S')
# ---- Predicted data entry
startSCBlocks = [3, 13, 23, 33]
startICBlocks = [4, 14, 24, 34]
# outputFileName = ["yCSCD000.641","yCSCD001.371","secYSC00.617","secYSC01.347","yCICD000.641","yCICD001.371","secYIC00.617","secYIC01.347"]
outputFileName = ["yCSCD000.641","yCSCD001.371","secYSC00.730","secYSC01.460","yCICD000.641","yCICD001.371","secYIC00.730","secYIC01.460"]
# outputFileName = ["yCSCD000.641","yCSCD001.371","secYSCD0.730","secYSCD1.460","yCICD000.641","yCICD001.371","secYICD0.730","secYICD1.460"]

jn = 0
jo = 0
while jn < len(outputFileName):
    outputFilePath = join(outputFolder, outputFileName[jn])
    print(outputFilePath)
    outputFile = readmap(outputFilePath)
    outputArray = pcr2numpy(outputFile, np.nan)
    
    kl = 0
    if jn <= 3:
        pix = 0
        startBlock = startSCBlocks[jn]
        
    elif jn > 3:
        pix = 1
        startBlock = startICBlocks[jo]
        jo += 1

    while kl < len(x_coord):
        outputValue = outputArray[y_coord, pix]
        print(outputValue)
        ws.cell(row = startBlock + 2 * kl, column = dataCol).value = outputValue[0]
        kl += 1
        pix += 3
    jn += 1

####################### Scatter plots obs vs pred #######################
# --- Create charts on extra chart sheets
# cs = wb.create_chartsheet()
# ------ Maize 2011 -----------
chart1 = ScatterChart()
chart1.title = "Validation Maize 2011"
chart1.x_axis.title = 'Observed'
chart1.y_axis.title = 'Predicted'
chart1.x_axis.majorGridlines = None
chart1.y_axis.majorGridlines = None
chart1.legend = None
x = Reference(ws, min_col=2, min_row=3, max_row=8)
y = Reference(ws, min_col=dataCol, min_row=3, max_row=8)
s = Series(y, xvalues=x)
chart1.append(s)
s.graphicalProperties.line.noFill = True
s.marker.symbol = "circle"
s.trendline = Trendline(dispRSqr=True, dispEq=True)
# cs.add_chart(chart)
ws.add_chart(chart1, "C42")
# ----------------------------------------------
# ---------- Scatter plot obs vs pred Maize 2013 ------------------------------------
chart2 = ScatterChart()
chart2.title = "Validation Maize 2013"
chart2.x_axis.title = 'Observed'
chart2.y_axis.title = 'Predicted'
chart2.x_axis.majorGridlines = None
chart2.y_axis.majorGridlines = None
chart2.legend = None
x = Reference(ws, min_col=2, min_row=13, max_row=18)
y = Reference(ws, min_col=dataCol, min_row=13, max_row=18)
s = Series(y, xvalues=x)
chart2.append(s)
s.graphicalProperties.line.noFill = True
s.marker.symbol = "circle"
s.trendline = Trendline(dispRSqr=True, dispEq=True)
# cs.add_chart(chart2)
ws.add_chart(chart2, "L42")
# ---------- Scatter plot obs vs pred Bean 2011 ------------------------------------
chart3 = ScatterChart()
chart3.title = "Validation Bean 2011"
chart3.x_axis.title = 'Observed'
chart3.y_axis.title = 'Predicted'
chart3.x_axis.majorGridlines = None
chart3.y_axis.majorGridlines = None
chart3.legend = None
x = Reference(ws, min_col=2, min_row=23, max_row=28)
y = Reference(ws, min_col=dataCol, min_row=23, max_row=28)
s = Series(y, xvalues=x)
chart3.append(s)
s.graphicalProperties.line.noFill = True
s.marker.symbol = "circle"
s.trendline = Trendline(dispRSqr=True, dispEq=True)
# cs.add_chart(chart2)
ws.add_chart(chart3, "C58")
# ---------- Scatter plot obs vs pred Bean 2013 ------------------------------------
chart4 = ScatterChart()
chart4.title = "Validation Bean 2013"
chart4.x_axis.title = 'Observed'
chart4.y_axis.title = 'Predicted'
chart4.x_axis.majorGridlines = None
chart4.y_axis.majorGridlines = None
chart4.legend = None
x = Reference(ws, min_col=2, min_row=33, max_row=38)
y = Reference(ws, min_col=dataCol, min_row=33, max_row=38)
s = Series(y, xvalues=x)
chart4.append(s)
s.graphicalProperties.line.noFill = True
s.marker.symbol = "circle"
s.trendline = Trendline(dispRSqr=True, dispEq=True)
# cs.add_chart(chart2)
ws.add_chart(chart4, "L58")

####################### Validation statistics #######################
# ------ Extract arrays with predictions --------------------------------
maize2011pred = []
for col in ws.iter_cols(min_row=3, min_col=dataCol, max_col=dataCol, max_row=8):
    for cell in col:
        val = cell.value
        maize2011pred.append(val)
maize2013pred = []
for col in ws.iter_cols(min_row=13, min_col=dataCol, max_col=dataCol, max_row=18):
    for cell in col:
        val = cell.value
        maize2013pred.append(val)
beans2011pred = []
for col in ws.iter_cols(min_row=23, min_col=dataCol, max_col=dataCol, max_row=28):
    for cell in col:
        val = cell.value
        beans2011pred.append(val)
beans2013pred = []
for col in ws.iter_cols(min_row=33, min_col=dataCol, max_col=dataCol, max_row=38):
    for cell in col:
        val = cell.value
        beans2013pred.append(val)

# ------ Apply stats functions and export values to excel ----------------
CD(maize2011pred, maize2011obs)
ws.cell(row = 9, column = dataCol).value = CD(maize2011pred, maize2011obs)
NSE(maize2011pred, maize2011obs)
ws.cell(row = 10, column = dataCol).value = NSE(maize2011pred, maize2011obs)
RMSE(maize2011pred, maize2011obs)
ws.cell(row = 11, column = dataCol).value = RMSE(maize2011pred, maize2011obs)

CD(maize2013pred, maize2013obs)
ws.cell(row = 19, column = dataCol).value = CD(maize2013pred, maize2013obs)
NSE(maize2013pred, maize2013obs)
ws.cell(row = 20, column = dataCol).value = NSE(maize2013pred, maize2013obs)
RMSE(maize2013pred, maize2013obs)
ws.cell(row = 21, column = dataCol).value = RMSE(maize2013pred, maize2013obs)

CD(beans2011pred, beans2011obs)
ws.cell(row = 29, column = dataCol).value = CD(beans2011pred, beans2011obs)
NSE(beans2011pred, beans2011obs)
ws.cell(row = 30, column = dataCol).value = NSE(beans2011pred, beans2011obs)
RMSE(beans2011pred, beans2011obs)
ws.cell(row = 31, column = dataCol).value = RMSE(beans2011pred, beans2011obs)

CD(beans2013pred, beans2013obs)
ws.cell(row = 39, column = dataCol).value = CD(beans2013pred, beans2013obs)
NSE(beans2013pred, beans2013obs)
ws.cell(row = 40, column = dataCol).value = NSE(beans2013pred, beans2013obs)
RMSE(beans2013pred, beans2013obs)
ws.cell(row = 41, column = dataCol).value = RMSE(beans2013pred, beans2013obs)

####################### Conditional formatting #######################
greenFill = PatternFill(start_color='c5f2ba', end_color='c5f2ba', fill_type='solid')
ws.conditional_formatting.add('C9:AA10', CellIsRule(operator='between', formula=['0.6','1'], stopIfTrue=True, fill=greenFill))
ws.conditional_formatting.add('C19:AA20', CellIsRule(operator='between', formula=['0.6','1'], stopIfTrue=True, fill=greenFill))
ws.conditional_formatting.add('C29:AA30', CellIsRule(operator='between', formula=['0.6','1'], stopIfTrue=True, fill=greenFill))
ws.conditional_formatting.add('C39:AA40', CellIsRule(operator='between', formula=['0.6','1'], stopIfTrue=True, fill=greenFill))
# ----------------------------------------------
# Save workbook
wb.save(join(scenarioFolder, "Validation.xlsx"))
print("Outputs entered into spreadsheet")

save_settings_file_with_timestamp()
print("Saved settings file with timestamp")