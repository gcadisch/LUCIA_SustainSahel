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
#     print(file)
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


# print(len(conntent))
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
            if not lutDict.has_key(my_lut_var):
                print("does not exist", my_lut_var)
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
            
                print('')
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
