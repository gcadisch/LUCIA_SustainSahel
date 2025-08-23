#!/usr/bin/env python
# -*- coding: utf-8 -*-
try:
    from pcraster import *
    from pcraster.framework import *
except ImportError:
    pass
import os

import re
import numpy as np
from numpy import ndenumerate

from collections import deque

def list_stack():
    max_lenght = 5
    a_deque = deque()
    #['A','B','C','D','E','F','G','H','I','J','K','L','M','N','O','P']
    for year in range(2000, 2050):
        
        
            
        if len(a_deque)  >= max_lenght:
            a_deque.pop()
            
        while len(a_deque) < max_lenght:
            a_deque.appendleft("{}".format(year))
        
        print(a_deque)
        print(80*"#")
    
if __name__ == '__main__':
    list_stack()

def test_landcover_year():
    with open("current_lucia.version", 'w') as f:
        f.write("LUCIA_GUI_VERSION=\"{0}\"".format(19))
    last = 0
    for i in range(1, 36*10):
        k = i / 36
        n =  (i - 1 ) / 36 + 1 
        print(i, k, n)
         
#         n =  (i - 1 ) / 365 + 1  
#         if n != last:
#             print(n)
#         last = n
#     landcoverList = 10
    for year in range(20):
        if landcoverList > 0:
            listIndex = year % landcoverList
            print(("Year: {0} Landcover MapIndex {1}".format(year, listIndex)))

def extract_time_series_suffix(prefix, file_name):
    s = ""
    s = file_name
    s = s.replace(prefix, "")
    s = s.replace(".", "")
    if (int(s)):
        return int(s)
    else:
        return -1
    
def raname_timestep_series():
    
    prefix = "TESTErosio"
    
    a_list = [prefix + "000.001", prefix + "000.002", prefix + "000.0056", prefix + "000.145", prefix + "002.001"]
    for i , e in enumerate(a_list):
        print(i, e)
#         new_number = extract_time_series_suffix(prefix, e)
        new_number = str(i).rjust(6, "0")
        new_number = new_number[:3] + '.' + new_number[3:]
        print(new_number, e)



############################################################################################
def test1():
    fileName = "test.lut"
    the_array = []
    for i in range(10):
        nl = []
        for k in range (5):
            nl.append(random.uniform(0.1, 456.9))
        the_array.append(nl)
        nl = []
        for k in range (5):
            nl.append(random.uniform(0.1, 6.9))
        the_array.append(nl)
        nl = []
        for k in range (5):
            nl.append(random.randint(0, 119))
        the_array.append(nl)
    print(the_array)
            
    numpy.savetxt("test_out.lut", the_array, fmt='%10.7s', delimiter=" ")
    print("ende")


# if __name__ =='__main__':
#      
#     os.chdir("P:\\Scenarios\\S111\\maps")
#      
#      
#     landocver = readmap("LC420_1.map")
#      
#     a_map = pcr2numpy(landocver, 9999)
#     k = numpy.unique(a_map)
#     k = list(k)
#     k.remove(9999)
#     print(k)
#     
#     print(landcoverMapToBool)
#     landcoverList = [1, 2]


def getNameAtIndexFromHelperLUT(the_lut_file ,myIndex):
    file = os.getcwd() + "/" + the_lut_file
    lut_as_arra = numpy.genfromtxt(file ,dtype='str')
    print(file)
    try:
        name = lut_as_arra[(0, myIndex)]
    except(IndexError) as why:
        print(str(why))
        print("{} {}".format(the_lut_file, myIndex))
        name = "Index was {}".format(myIndex)
    try:
        int(name)
        name = ""
    except ValueError:
        pass
    return name

      

########################################################    
os.chdir("P:\\Convert_LuPy_LUTS\\")
fileName = "LuciaMaster.py"
####################
lutDict = {}
lutDict["self.ManagementLUT"] =         "management.lut"
lutDict["self.FertiliserLUT"] =         "fertiliser.lut"
lutDict["self.ManureLUT"] =             "manure.lut"
lutDict["self.IrrigationLUT"] =         "irrigation.lut"
lutDict["self.PlantStressLUT"] =        "plantstress.lut"
lutDict["self.BurnLUT"] =               "burn.lut"
lutDict["self.LandcoverLUT"] =          "landcover.lut"
lutDict["self.AssimilatesLUT"] =        "assimilates.lut"
lutDict["self.NPKPlantLUT"] =           "npkplant.lut"
lutDict["self.PlantQualityLUT"] =       "plantquality.lut"
lutDict["self.SuccessionLUT"] =         "succession.lut"
lutDict["self.LU_SOMInitLUT"] =         "lusomInit.lut"      
lutDict["self.PlantImpactLUT"] =        "plantimpact.lut"
lutDict["self.LitterInitLUT"] =         "litterInit.lut"        
lutDict["self.SoilLUT"] =               "soil.lut"                    
lutDict["self.RubberLUT"] =             "rubber.lut"
lutDict["self.CanopyLUT"] =             "singleplant.lut" 
lutDict["self.CanopyStructureLUT"] =    "canopystructure.lut" 
lutDict["self.HarvResiduesLUT"] =       "harvestresidues.lut"
lutDict["self.PlantationLUT"] =         "plantation.lut" 
lutDict["self.WeedLUT"] =               "weeds.lut" 



###########################
with open(fileName, 'r') as f:
    conntent = f.readlines()


print(len(conntent))
LUT = 0
INDEX = 1
TARGET = 2

replace_it_with_that = ""
replace_this = ""
new_file = []
getterList = []
for index, line in enumerate(conntent):
    tmp_line = line.split("#")[0]
    if 'lookupscalar(' in tmp_line:
        for matchedtext in re.findall(r'(?<=lookupscalar\().*?(?=\))', tmp_line):
            replace_this = matchedtext
            myIndex = matchedtext.split(',')[INDEX]
            my_lut_var = matchedtext.split(',')[LUT]
            if my_lut_var not in lutDict:
                print("gibts nicht", my_lut_var)
                continue
            the_lut_file = lutDict[my_lut_var]
            name = getNameAtIndexFromHelperLUT(the_lut_file ,myIndex)
            replace_it_with_that = str("{0}, self.{1}, {2}".format(matchedtext.split(',')[LUT], name, matchedtext.split(',')[TARGET]))
            new_line = line.replace(replace_this, replace_it_with_that)

            k = re.finditer(name, new_line)
            h = len(list(k))
            if h > 1:
                print(h)
                print('found: \"{}\" at line {}"'.format(name, index))
                for m in re.finditer(name, new_line):
                     print('\tstart: {} - End: {}, '.format(m.start(), m.end()))
            
                print() 
            new_file.append(new_line)
            
            command = "self.{0} = getIndexFromNameFromLut(\"{0}\", \"{1}\")".format(name, the_lut_file)
            getterList.append(command)
            
            break
    else:
        new_file.append(line)
        
print(len(new_file))   

with open("getIndexFromName_Function.py", 'w') as f:
    f.write("def mapIndexToParameterNames():\n")
    for s in getterList:
        f.write("    {0}\n".format(s))


   
with open("newLUCIAMaster.py", 'w') as f:
    for s in new_file:
        f.write(s)
                       
                       


                
                                                              
#####################################################################


  

#        finde alles was vor einem '#' ist also was nicht auskommentiert ist
#          schaue ob dort the_LUT vorkommt.
#          #in line:
#         print(line)
#         process_line(line, non_dec)
    

# non_dec = re.compile(r'[\D]+')



    
print("ENDE")






# 
# def check_if_value_in_list(value, aList):
#     if value in aList:
#         return True
#     else:        
#         return False
#     
# if __name__ =='__main__':
#     
#     os.chdir("P:\\Scenarios\\S111\\maps")
#     
#     
#     landocver = readmap("LC420_1.map")
#     
#     landcoverMapToBool = pcr2numpy(landocver, 9999)
#     print(landcoverMapToBool)
#     landcoverList = [1, 2]
#     
#     for index , value in ndenumerate(landcoverMapToBool):
#         landcoverMapToBool[index] = check_if_value_in_list(value, landcoverList)
# 
#     
#     print(landcoverMapToBool)
# 
#     n2p = numpy2pcr(Boolean, landcoverMapToBool, 9999)
#     report(n2p, "n2p.map")
#     
 


# ########################################################    
# def displaymatch(match):
#     if match is None:
#         return None
#     return match.group(0)
# 
# os.chdir("P:\\Scenarios\\S111\\maps\\name\\Outputs")
# ll = os.listdir("./1")
# non_dec = re.compile(r'\A[a-zA-Z.]+')
# non_dec = re.compile(r'[\D]+')
# 
# l =  "KKKbdsubD00.001asdasdas"
# p = set()
# p.add(displaymatch(non_dec.match(l)))
# 
# for l in ll:
#     p.add(displaymatch(non_dec.match(l)))
# 
# if None in p:
#     p.remove(None)
# print(p)
    
                
########################################################    

# def getRow_Line_Aguila(count):
#     
#     if math.sqrt(count) <= 2:
#         return (2,2)
#     elif math.sqrt(count) <= 3:
#         return (3,3)
#     elif (math.sqrt(count)) <= 4:
#         return (4,4)
#     elif (math.sqrt(count)) <= 5:
#         return (5,5)
#     else:
#         l = 6
#         for k in range(26, count):
#             if k % 5 == 0:
#                 l +=1
#             
#         return (5, l) 
# 
# while True:
#     print(getRow_Line_Aguila(29))
#     print(getRow_Line_Aguila(30))
#     print(getRow_Line_Aguila(31))
#     print(getRow_Line_Aguila(34))
#     print(getRow_Line_Aguila(35))
#     print(getRow_Line_Aguila(36))
#######################################################


# def repl(matchobj):
#     return re.sub('.$','*',matchobj.group(0))
# 
# 
# def replaceN(str, n):
#     return re.sub('.'*n,repl,str)
# 
# 
# def replace_N_with(the_string, count, with_string):
#     new_String = ""
#     word_list = the_string.split(" ")
#     for i in range(len(word_list)):
#         
#         print(i % 3)
#         if i % 3 == 0 and i > 0:
#             new_String = new_String.strip()
#             new_String +=with_string
# 
#         
#         new_String += word_list[i]
#         new_String += " "
#             
#     return new_String.strip()
# 
# print(replace_N_with("hallo Welt ich rate dir es nicht zu tun weil das reh hoch spirng morgen fruh lore ipsum loeffel stiel", 3, "\n"))
########################################################################################
# 
# 
# class Dyn(DynamicModel):
#   def __init__(self):
#     DynamicModel.__init__(self)
#     setclone("area.map")
# 
# #   def premcloop(self):
# #       print("premcloop")
# 
#   def initial(self):
#     print("intital")
# 
#   def dynamic(self):
#     print("Dynamic")
# 
# 
# class Mc(Dyn, MonteCarloModel):
#     def __init__(self):
#         Dyn.__init__(self)
#         MonteCarloModel.__init__(self)
#         setclone("area.map")
#     
#     def premcloop(self):
#         print("premcloop")
#         
#     def postmcloop(self):
#         print(self.sampleNumbers())
# 
# 
# os.chdir("P:\Scenarios\S111\maps")
# 
# 
# test = "dyn_"
# if test == "dyn":
#     myModel = Dyn()
# else:
#     myModel = Mc()
# 
# dynamicModel = DynamicFramework(myModel, lastTimeStep=5, firstTimestep=1)
# 
# if test == "dyn":
#     dynamicModel.run()
# else:
#     mcModel = MonteCarloFramework(dynamicModel, nrSamples=2)
#     mcModel.run()

#############################################################################
# class SnowModel(DynamicModel, MonteCarloModel):
#   def __init__(self):
#     DynamicModel.__init__(self)
#     MonteCarloModel.__init__(self)
#     setclone("area.map")
# 
#   def premcloop(self):
#     dem = self.readmap("dem")
#     self.ldd = lddcreate(dem, 1e31, 1e31, 1e31, 1e31)
#     elevationMeteoStation = scalar(2058.1)
#     self.elevationAboveMeteoStation = dem - elevationMeteoStation
#     self.degreeDayFactor = 0.01
# 
#   def initial(self):
#     self.snow = scalar(0)
#     self.temperatureLapseRate = 0.005 + (mapnormal() * 0.001)
#     self.report(self.temperatureLapseRate, "lapse")
#     self.temperatureCorrection = self.elevationAboveMeteoStation\
#          * self.temperatureLapseRate
# 
#   def dynamic(self):
# #     temperatureObserved = self.readDeterministic("tavgo")
# #     precipitationObserved = self.readDeterministic("pr")
# #     precipitation = max(0, precipitationObserved * (mapnormal() * 0.2 + 1.0))
# #     temperature = temperatureObserved - self.temperatureCorrection
# #     snowFall = ifthenelse(temperature < 0, precipitation, 0)
# #     self.snow = self.snow + snowFall
# #     potentialMelt = ifthenelse(temperature > 0, temperature\
# #          * self.degreeDayFactor, 0)
# #     actualMelt = min(self.snow, potentialMelt)
# #     self.snow = max(0, self.snow - actualMelt)
# #     rain = ifthenelse(temperature >= 0, precipitation, 0)
# #     discharge = accuflux(self.ldd, actualMelt + rain)
# #     self.report(self.snow, "s")
# #     self.report(discharge, "q")
#     print("Dynamic")
# 
#   def postmcloop(self):
#     names = ["s", "q"]
#     print(self.timeSteps())
#     print(self.sampleNumbers())
# #     mcaveragevariance(names, self.sampleNumbers(), self.timeSteps())
# #     
# #     percentiles = [0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9]
# #     mcpercentiles(names, percentiles, self.sampleNumbers(), self.timeSteps())
# os.chdir("P:\Scenarios\S111\maps")
# myModel = SnowModel()
# dynamicModel = DynamicFramework(myModel, lastTimeStep=180, firstTimestep=1)
# mcModel = MonteCarloFramework(dynamicModel, nrSamples=10)
# mcModel.run()


#############################################################################################
# import numpy 
# 
# import os
# from array import array
# if __name__ == '__main__':
#     path = "P:\\LookupTables\\Normal\\"
# #     paht = "P:\\LookupTables\\Mit Header\\"
#     fileName = "management.lut"
#     allFiles = os.listdir(path)
#     for f in allFiles:
#         a = numpy.loadtxt(path + f, skiprows=0)
# #         print(a)
#     
#     t1 = [u'-9' ,u'1' ,u'23' ,u'34' ,u'44', u'55']
#     t2 = [u'1' ,u'0' ,u'0' ,u'0' ,u'0' ,u'0' ] 
#     t3 = [u'2' ,u'0' ,u'0' ,u'0' ,u'0' ,u'0' ]
#     t4 = [u'3' ,u'0' ,u'0' ,u'0' ,u'0' ,u'0' ]
#     t5 = [u'4' ,u'0' ,u'0' ,u'0' ,u'0' ,u'0' ]
#     
# #     t1 = ["-9", "EINSEINSEINSEINSEINSEINS", "ZWEI", "DREIDREIDREIDREIDREIDREIDREI"]
# #     t2 = [1, 2, 3, 4]
# #     t3 = [2, 2, 3, 4]
# #     t4 = [3, 2, 3, 4]
#     
#     t = []
#     t.append(t1)
#     t.append(t2)
#     t.append(t3)
#     t.append(t4)
#     t.append(t5)
#     
#     k = numpy.array(t, dtype=unicode)
#     print(k)
#     numpy.savetxt("test_out.lut", k, fmt='%s', delimiter=" ")
#     print("ende")


########################################################
# import xml.etree.cElementTree as ET
# 
# from xml.dom.minidom import getDOMImplementation    
#     
# if __name__ == '__main__':
#     
#     # <?xml version="1.0" ?>
#     
#     root = ET.Element("GUIReports")
#     root.set("VERSION", "1.0")
#     
#     doc = ET.SubElement(root, "Report")
#     
#     e = ET.SubElement(doc, "report")
#     
#     e.set("T", "True")
#     e.set("TP", "False")
#     e.set("Y", "False")
#     e.set("D", "False")
# 
#     t = ET.ElementTree(root)
#     t.write("test_local.xml", "utf-8", xml_declaration="1", default_namespace=None, method="xml")
#     i = 0
        
 ###########################################################################################       
# from PyQt4.QtCore import *
# from PyQt4.QtGui import *
# 
# class ThreadManagerDialog(QDialog):
#     def __init__( self, iface, title="Worker Thread"):
#         QDialog.__init__( self)
#         self.setWindowTitle(title)
#         self.setLayout(QVBoxLayout())
#         self.primaryLabel = QLabel(self)
#         self.layout().addWidget(self.primaryLabel)
#         self.primaryBar = QProgressBar(self)
#         self.layout().addWidget(self.primaryBar)
#         self.secondaryLabel = QLabel(self)
#         self.layout().addWidget(self.secondaryLabel)
#         self.secondaryBar = QProgressBar(self)
#         self.layout().addWidget(self.secondaryBar)
#         self.closeButton = QPushButton("Close")
#         self.closeButton.setEnabled(False)
#         self.layout().addWidget(self.closeButton)
#         self.closeButton.clicked.connect(self.reject)
#     def run(self):
#         self.runThread()
#         self.exec_()
#     def runThread( self):
#         QObject.connect( self.workerThread, SIGNAL( "jobFinished( PyQt_PyObject )" ), self.jobFinishedFromThread )
#         QObject.connect( self.workerThread, SIGNAL( "primaryValue( PyQt_PyObject )" ), self.primaryValueFromThread )
#         QObject.connect( self.workerThread, SIGNAL( "primaryRange( PyQt_PyObject )" ), self.primaryRangeFromThread )
#         QObject.connect( self.workerThread, SIGNAL( "primaryText( PyQt_PyObject )" ), self.primaryTextFromThread )
#         QObject.connect( self.workerThread, SIGNAL( "secondaryValue( PyQt_PyObject )" ), self.secondaryValueFromThread )
#         QObject.connect( self.workerThread, SIGNAL( "secondaryRange( PyQt_PyObject )" ), self.secondaryRangeFromThread )
#         QObject.connect( self.workerThread, SIGNAL( "secondaryText( PyQt_PyObject )" ), self.secondaryTextFromThread )
#         self.workerThread.start()
#     def cancelThread( self ):
#         self.workerThread.stop()
#     def jobFinishedFromThread( self, success ):
#         self.workerThread.stop()
#         self.primaryBar.setValue(self.primaryBar.maximum())
#         self.secondaryBar.setValue(self.secondaryBar.maximum())
#         self.emit( SIGNAL( "jobFinished( PyQt_PyObject )" ), success )
#         self.closeButton.setEnabled( True )
#     def primaryValueFromThread( self, value ):
#         self.primaryBar.setValue(value)
#     def primaryRangeFromThread( self, range_vals ):
#         self.primaryBar.setRange( range_vals[ 0 ], range_vals[ 1 ] )
#     def primaryTextFromThread( self, value ):
#         self.primaryLabel.setText(value)
#     def secondaryValueFromThread( self, value ):
#         self.secondaryBar.setValue(value)
#     def secondaryRangeFromThread( self, range_vals ):
#         self.secondaryBar.setRange( range_vals[ 0 ], range_vals[ 1 ] )
#     def secondaryTextFromThread( self, value ):
#         self.secondaryLabel.setText(value)
# 
# class WorkerThread( QThread ):
#     def __init__( self, parentThread):
#         QThread.__init__( self, parentThread )
#     def run( self ):
#         self.running = True
#         success = self.doWork()
#         self.emit( SIGNAL( "jobFinished( PyQt_PyObject )" ), success )
#     def stop( self ):
#         self.running = False
#         pass
#     def doWork( self ):
#         return True
#     def cleanUp( self):
#         pass
# 
# class CounterThread(WorkerThread):
#     def __init__(self, parentThread):
#         WorkerThread.__init__(self, parentThread)
#     def doWork(self):
#         target = 100000000
#         stepP= target/100
#         stepS=target/10000
#         self.emit( SIGNAL( "primaryText( PyQt_PyObject )" ), "Primary" )
#         self.emit( SIGNAL( "secondaryText( PyQt_PyObject )" ), "Secondary" )
#         self.emit( SIGNAL( "primaryRange( PyQt_PyObject )" ), ( 0, 100 ) )
#         self.emit( SIGNAL( "secondaryRange( PyQt_PyObject )" ), ( 0, 100 ) )
#         count = 0
#         while count < target:
#             if count % stepP == 0:
#                 self.emit( SIGNAL( "primaryValue( PyQt_PyObject )" ), int(count / stepP) )
#             if count % stepS == 0:  
#                 self.emit( SIGNAL( "secondaryValue( PyQt_PyObject )" ), count % stepP / stepS )
#             if not self.running:
#                 return False
#             count += 1
#         return True
#     
# import sys
# from qgis.core import *
# app = QApplication(sys.argv)
# 
# 
# dia = QDialog()
# d = ThreadManagerDialog(dia, "CounterThread Demo")
# d.workerThread = CounterThread(dia.iface.mainWindow())
# d.run()
# app.exec_()


















# from PyQt4.QtXml import QDomDocument, QDomNode, QDomElement
# from PyQt4.QtCore import (QIODevice, QFile, 
#                           QTextStream, QFile, 
#                           QDir, QFileInfo, QProcess, QObject)
# from src.core.QtPolyfills import QString, QStringList
# 
#         
# if __name__ == "__main__":
#     
#     name = "test"
#     
#     dom = QDomDocument("LUCIA")
#     dom.appendChild(dom.createProcessingInstruction("xml", "version=\"1.0\" encoding=\"utf-8\""))
#     
#     rootDomElement = dom.createElement("LUCIA")
#     dom.appendChild(rootDomElement)
#     rootDomElement.setAttribute("VERSION", "1.1")
#     
#     tabList =["landuse","soil","init","maps","fertiliser","manure","weather","scenarioTab","som","runSpecTab","managementTab","outputTab",] 
#     
#     scenarioDomElement = dom.createElement("scenario")
#     scenarioDomElement.setAttribute("name", name)
#     rootDomElement.appendChild(scenarioDomElement)
#     scenarioDomElement.setAttribute("activTab", "YES")
#     rootDomElement.appendChild(scenarioDomElement)
#     
#     
#     for tab in tabList:
#         tabDomElement = dom.createElement("tab")
#         tabDomElement.setAttribute("name", tab)
#         scenarioDomElement.appendChild(tabDomElement)
#     
#     print(dom.toString(1))
#     
#     
#     docElement = dom.namedItem("LUCIA").toElement()
#     if not docElement.isNull():
#         print(docElement.tagName(), ": ", docElement.attribute("VERSION"))
#         
#     docElement = dom.namedItem("LUCIA").toElement()
#     if not docElement.isNull():
#         docElement.setAttribute("VERSION", str(1.3))
#         print(dom.toString(1))




#"<?xml version='1.0' encoding='UTF-8'?> \
#                    <!DOCTYPE LUCIA> \
#                    <LUCIA VERSION='1.0'> \
#                    <scenario name='%s' activTab=''> \
#                    <tab name='landuse'></tab> \
#                    <tab name='soil'></tab> \
#                    <tab name='init'></tab> \
#                    <tab name='maps'></tab> \
#                    <tab name='fertiliser'></tab> \
#                    <tab name='manure'></tab> \
#                    <tab name='weather'></tab> \
#                    <tab name='scenarioTab'></tab> \
#                    <tab name='som'></tab> \
#                    <tab name='runSpecTab'></tab> \
#                    <tab name='managementTab'></tab> \
#                    <tab name='outputTab'></tab> \
#                    </scenario> \
#                    </LUCIA>" % name
    
    
#    
#     QDomDocument doc("MyML");
# QDomElement root = doc.createElement("MyML");
# doc.appendChild(root);
#
# QDomElement tag = doc.createElement("Greeting");
# root.appendChild(tag);
#
# QDomText t = doc.createTextNode("Hello World");
# tag.appendChild(t);
#
# QString xml = doc.toString();
