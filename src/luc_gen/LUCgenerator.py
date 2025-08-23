#!/usr/bin/env python
# -*- coding: utf-8 -*-
# LUC generator by Carsten Marohn, 05. Feb 2013

########################################################################################################
# Version für SURUMER von Mitte Oktober 2014, basiert auf MotherExperimental 190313 file
# # Es gibt keine Rotation wie in der ersten Version, dafür können mehrere Landnutzungen expandieren
# # Nächster Schritt: Mergen mit dem alten LUC generator: Wenn keine Rotation stattfinden soll, kann hier nur ein crop gesetzt werden. Mehrere expandierende LU möglich.
# # Tab in GUI einbauen, Skript von dort starten. Karten sollten dann gleich korrekt in LUC tab geladen werden.
# To do:
# Automatisches Auslesen der Fruchtfolgeglieder, wenn keine Brache in der FF vorkommt, wird sie trotzdem f�r evtl.e Restfl�chen vergeben. Allerdings darf sie  nicht im LUC (dynamic) vergeben werden
# Abfangen von fehlenden Fruchtfolgegliedern: self.Crop3TargetArea == 0 und ConsecutiveYearsCrop2 etc == 0. Evtl aus der GUI heraus
# Probleme bei der Legendenzuordnung wenn LU im ersten Jahr anders sind als in der folgenden Rotation
#########################################################################################################

from pcraster import *
from pcraster.framework import *
import numpy as np

from PyQt5.QtCore import QObject, QProcess
from PyQt5.QtWidgets import QDialog, QApplication, QGridLayout, QPushButton, QListWidget, QVBoxLayout
import traceback
import os
import sys
from multiprocessing import Process, Pipe, Queue, freeze_support
from time import sleep
try:
    from src.core.DebugOutput import DebugAndLog
except ImportError:
    class DebugAndLog():
        def writeLog(self, *d):
            print(d)
        def setFile(self, *d):
            print(d)

setglobaloption("unittrue")
setglobaloption("matrixtable")

setglobaloption("diagonal")
        
        
class LUC_generator(DynamicModel):    
    def __init__(self, mapPath,call_back,  **keywords):
        self.call_back = call_back
        self.call_back("init ## LUC_generator ###:", __name__)
        DynamicModel.__init__(self)
        #("SoilUnit" , "DEM" , "LandCover", "AreaMap")
        self.AreaMap = str(keywords["AreaMap"])
        setclone(self.AreaMap)
        l = str(keywords["LandCover"])
        self.LandCover = ordinal(l)
        self.LandCover = self.LandCover
        self.SoilMap = str(keywords["SoilUnit"])
        self.DEM = str(keywords["DEM"])
        self.SpreadCore = str(keywords["SettlementMap"])

    def initial(self):
        ### Enter names of land cover, area and soil map here
        # self.call_back("initial ## LUC_generator ###:", __name__)
        lcArray = pcr2numpy(self.LandCover,-9999)
        uniqueValues = numpy.unique(lcArray)
        lcList = list(uniqueValues)
        lcList.remove(-9999)
        self.TotalNumberLC = len(lcList)
        print(len(lcList))    # OK
        
#         self.SoilMap = ("naban_soils.map")
#         self.DEM = ("naban_dem.map")
        self.area = ifthenelse(self.LandCover >=1,boolean(1),0)
        LDD = lddcreate(self.DEM, 1e31, 1e31, 1e31, 1e31)
        
        self.LUCCropLUT = ("luccrop.lut")
        self.LUCSoilLUT = ("lucsoil.lut")
        self.ExpansionRatesLUT = ("expansionRates.lut") # [decimal percent]
        
        Streams = streamorder(LDD)
        # self.report(Streams, "streams")
        self.Slopes = slope(self.DEM)   # [x/z]
        # # !!! Caution with cell dimensions, the DEM should be 1 m in order to get reasonable slopes!!!
        # self.report(self.Slopes, "slopes")
        ## normalise AND JUDGE slope from 0-1; less slope is better, thus no slope = 1
        self.Slopenormal = 1 - self.Slopes / mapmaximum(self.Slopes)    # ()
        # self.report(self.Slopenormal, "slopen")    # OK
        # Spreadcore can be any point(s) or LU(s) in the watershed; for Naban, this is Settlement
        # # self.IniSpread determines the initial step at which the distance function is expanded
        self.IniSpread = 1
        Spread = spread(self.SpreadCore, 0, self.IniSpread)  # [m]
        # self.report(Spread, "spread")    # OK
        # # normalise distance from SpreadCore; least distance is best (score = 1), farthest is last (score = 0)
        self.Spreadnormal = 1 - Spread / mapmaximum(Spread) # []
        # self.report(self.Spreadnormal,"spreadn")    # OK
        self.Expansion_spat = 0
        self.MostPreferred_LU_ID = 1
    
    def dynamic(self):
        try:
            Year = scalar(self.currentTimeStep())
            print("YEAR%d" % Year)
            
            
            self.call_back("dynamic ## LUC_generator ###:", __name__, "YEAR%d"    %Year)
            # self.report(Year, "year")    # OK
            self.Changes = 0
            self.LU_counter = 0
            while self.LU_counter <= self.TotalNumberLC - 1:
                self.LU_counter += 1
                print("Round %d"    %self.LU_counter)
                select_pref = 0
                while select_pref <= self.TotalNumberLC - 1:
                    select_pref += 1
# Kann eigentlich in den initial Teil
                    # # Laufe die Spalte mit LU-Präferenzen in der crop lut von oben nach unten ab
                    self.LU_PrefList = lookupscalar(self.LUCCropLUT, 4, select_pref)    # ranking of crops in farmers' preference, from 1-n
                    # luPrefList_name = "prfls%d_"    %select_pref
                    # self.report(self.LU_PrefList, luPrefList_name)
                    # Lists land use classes by preference (as given in luccrop.lut, col 4)
                    preflistlist = np.genfromtxt(r'luccrop.lut', dtype = int, skip_header = True, usecols = 4)
                    # print(preflistlist)
                    if self.LU_counter not in preflistlist:
                        print("No more preferred LU")
                        break
                    else:
                        if self.LU_PrefList == self.LU_counter:
                            print("Preferred LU is %d"    %select_pref)  # OK
                            # Assign LU index number to preferences of LU
                            self.MostPreferred_LU_ID = lookupscalar(self.LUCCropLUT, 1, select_pref)
                            # mostpref_name = "moprf%d_"    %self.LU_counter
                            # self.report(self.MostPreferred_LU_ID, mostpref_name)
                        
                if self.LU_counter not in preflistlist:
                    break
                # # Assign weighting factors to the resp most preferred LU 
                self.SoilWeightCrop = lookupscalar(self.LUCCropLUT, 6, self.MostPreferred_LU_ID) # importance of soil quality
                # soilw_name = "soilw%d_"    %self.LU_counter
                # self.report(self.SoilWeightCrop, soilw_name)   # stimmt
                self.SlopeWeightCrop = lookupscalar(self.LUCCropLUT, 7, self.MostPreferred_LU_ID) # importance of slope (the less steep the better)
                # slopew_name = "slopw%d_"    %self.LU_counter
                # self.report(self.SlopeWeightCrop, slopew_name)   # stimmt
                self.DistWeightCrop = lookupscalar(self.LUCCropLUT, 8, self.MostPreferred_LU_ID) # importance of proximity to Spreadcore area
                # distw_name = "distw%d_" %self.LU_counter
                # self.report(self.DistWeightCrop, distw_name)   # stimmt
                self.RandomWeightCrop = lookupscalar(self.LUCCropLUT, 9, self.MostPreferred_LU_ID) # importance of fuzziness
                # randw_name = "randw%d_" %self.LU_counter
                # self.report(self.RandomWeightCrop, randw_name)   # stimmt
                SoilRankCrop = lookupscalar(self.LUCSoilLUT, self.MostPreferred_LU_ID, self.SoilMap)
                # soilRankCrop_name = "soilrk%d_"    %self.LU_counter
                # self.report(SoilRankCrop, soilRankCrop_name)   # stimmt
                # # Read dynamic expansion rates for most preferred LU from lut
                self.ExpansionRate = lookupscalar(self.ExpansionRatesLUT, self.MostPreferred_LU_ID, Year)
                # expansionRate_name = "exprt%d_"    %self.LU_counter
                # self.report(self.ExpansionRate, expansionRate_name)    # stimmt nicht, wenn MostPreferred_LU_ID == 0 wird vorige Runde zugeordnet. Zuordnung über mehrere Jahre stimmt dagegen
                # # Assign potential expansion areas per most preferred land cover
                self.MaxSlope = lookupscalar(self.LUCCropLUT, 10, self.MostPreferred_LU_ID)
                # maxSlope_name = "maxslp%d_"    %self.LU_counter
                # self.report(self.MaxSlope, maxSlope_name)    # stimmt
                self.MinElevation = lookupscalar(self.LUCCropLUT, 11, self.MostPreferred_LU_ID)
                # minel_name = "minel%d_" %self.LU_counter
                # self.report(self.MinElevation, minel_name)
                self.MaxElevation = lookupscalar(self.LUCCropLUT, 12, self.MostPreferred_LU_ID)
                # maxel_name = "maxel%d_" %self.LU_counter
                # self.report(self.MaxElevation, maxel_name)
                # # Lies die Indexnummern der LU aus, die der jew laufende LU ersetzen darf und schreibe sie in eine Liste (entspricht der jew Spalte in luccrop.lut, die mit self.LU_counter hochgezählt wird)
                LC_2b_replaced = np.genfromtxt(r'luccrop.lut', dtype = int, skip_header = True, usecols = int(self.MostPreferred_LU_ID) + 12)
                # # Sortiere die Liste aufsteigend und entferne Doppelnennungen
                LC_2b_replaced_sorted = sorted(set(LC_2b_replaced))
                # hier sollten alle <= 0 und Nicht-ganzzahligen ausgeschlossen werden, nicht nur 0 und -9999!
                if 0 in LC_2b_replaced_sorted:
                    LC_2b_replaced_sorted.remove(0)
                if -9999 in LC_2b_replaced_sorted:
                    LC_2b_replaced_sorted.remove(-9999)
                # print("LC_2b_replaced_sorted%s"    %LC_2b_replaced_sorted)    # stimmt
                    
                # # Generiere eine Karte der Flächen, auf denen angebaut werden darf. Diese ändert sich mit den LU im loop
                free4change = boolean(0)
                # # erste Listenposition in Python ist die Null, nicht 1: 
                for i in range (0, len(LC_2b_replaced_sorted)):
                # while potential_agri_counter <= self.TotalNumberLC:
                # while potential_agri_counter <= len(LC_2b_replaced_sorted):
                    # replaceable = LC_2b_replaced_sorted[potential_agri_counter]
                    replaceable = LC_2b_replaced_sorted[i]
                    # print("rplcbl%d"    %replaceable)    # stimmt
                    free4change = ifthenelse(self.LandCover == (replaceable), boolean(1), free4change)
                    # free4change_name = "free%d_"    %self.LU_counter
                    # self.report(free4change, free4change_name)    # stimmt

                    self.SuitElev = ifthenelse(pcrand(self.DEM >= self.MinElevation, self.DEM <= self.MaxElevation), boolean(1), 0)
                    # self.report(self.SuitElev, "suitelev")
                    self.SuitSlopeFree = ifthenelse(pcrand(self.Slopes < self.MaxSlope, free4change), boolean(1), 0)
                    # self.report(self.SuitSlopeFree, "suitslfr")
                    # # Changes Funktion besagt, dass Flächen, die in der letzten Runde (im selben Zeitschritt) geändert wurden, nicht überschrieben werden können
                    self.Suitable = ifthenelse(self.Changes == 0, pcrand(self.SuitElev == 1, self.SuitSlopeFree == 1), 0)
                    # suitable_name = "suitb%d_" %self.LU_counter
                    # self.report(self.Suitable, suitable_name)    # stimmt
                    RandomExpand = uniform(self.Suitable)
                    # RandomExpand_name = "randx%d_"    %self.LU_counter
                    # self.report(RandomExpand, RandomExpand_name)
                # Shows position of most preferred LU of this round
                spat_MostPref = ifthenelse(self.MostPreferred_LU_ID == scalar(self.LandCover), scalar(1), 0)
                # spat_MostPref_name = "spmos%d_"    %self.LU_counter
                # self.report(spat_MostPref, spat_MostPref_name)
                TargetedExpansionArea_LU = maptotal(spat_MostPref) * self.ExpansionRate # [pixel]
                # expArea_name = "targx%d_"     %self.LU_counter
                # self.report(TargetedExpansionArea_LU,expArea_name)
                # # Warning in case of insufficient land area for expansion
                # if maptotal(spat_MostPref) * (1 + self.ExpansionRate) > maptotal(scalar(self.Suitable)):
                if TargetedExpansionArea_LU > maptotal(scalar(self.Suitable)):
                    self.call_back("Not sufficient suitable land for expansion of LU%d in year %i" % (self.MostPreferred_LU_ID , Year))
                    break
                # # Iterate over preferred land covers and expand accordingly
                # # ------ Rank potential areas according to Crop criteria
                WeightPotExpand = ifthenelse(self.Suitable, self.Slopenormal * self.SlopeWeightCrop + self.Spreadnormal * self.DistWeightCrop + RandomExpand * self.RandomWeightCrop + SoilRankCrop * self.SoilWeightCrop, -1)
                # RankPotExpand_name = "exprf%d_"    %self.LU_counter    # scheint zu stimmen
                # self.report(WeightPotExpand, RankPotExpand_name) # Preferential zones static while crop expanding
                ExpansionOrder = ifthenelse(self.Suitable, order(-WeightPotExpand), -1)
                # exporder_name = "expor%d_"    %self.LU_counter    # scheint zu stimmen
                # self.report(ExpansionOrder, exporder_name)   # ranking moves as expansion zone does
    
                # ------ Select best plots until expansion area is filled
                Expansion_area = scalar(0)
                # Anfangswert Pixel, damit nicht von Null hochgezaehlt werden muss:
                ExpansionIncrement = TargetedExpansionArea_LU - 2    # [m^2]*[dec%]/[m^2], dh Pixel
                # incr_name = "incr%d_"   %self.LU_counter
                # self.report(ExpansionIncrement, incr_name)
                while (TargetedExpansionArea_LU - Expansion_area > 0.5):
                    print("Calculating expansion increment %d")    %ExpansionIncrement
                    # Gibt die Limitfaktoren fuer die Expansion: Muss gerankt sein und innerhalb des - zunehmenden - Expansionsbereichs liegen
                    Expansion_spat = ifthenelse(pcrand(ExpansionOrder != -1, ExpansionOrder <= ExpansionIncrement), scalar(1), 0)   # gibt skalare Karte (boolean gäbe Probleme bei LandCoverNew)
                    # expansion_spat_name = "expan%d_"    %self.LU_counter
                    # self.report(Expansion_spat, expansion_spat_name)    # stimmt, entspricht erstgerankten bei ExpansionOrder
                    Expansion_area = maptotal(scalar(Expansion_spat))        # nonspatial number [pixel]
                    # Expansion_area_name = "expar%d_"    %self.LU_counter
                    # self.report(Expansion_area, Expansion_area_name)    # korrekt
                    LandCoverNew = ordinal(ifthenelse(Expansion_spat == 1, self.MostPreferred_LU_ID + scalar(self.TotalNumberLC), scalar(self.LandCover)))
                    # lc_New_name = "lcnew%d_"    %self.LU_counter
                    # self.report(LandCoverNew, lc_New_name)    # stimmt
                    # # Vermeiden, dass frisch angelegte Flächen im selben Jahr geändert werden: Change map exportieren, die nach jedem LC ausgeweitet wird (daher am Schluss Changes, nicht 0)
                    self.Changes = ifthenelse(scalar(self.LandCover) != scalar(LandCoverNew), ordinal(1), ordinal(self.Changes))
                    # Changes_name = "chang%d_"    %self.LU_counter
                    # self.report(nominal(self.Changes), Changes_name)    # Stimmt
                    # # LU map updaten
                    self.LandCover = ifthenelse(LandCoverNew > self.TotalNumberLC, scalar(LandCoverNew) - scalar(self.TotalNumberLC), scalar(LandCoverNew))
                    self.report(nominal(self.LandCover), "lucgenY")
                    # Increment sollte 1 sein, nur bei sehr großen Karten mehr, da sonst Pixel übersprungen werden
                    ExpansionIncrement = ExpansionIncrement + 1
                    # print("end of expansion loop %d"    %ExpansionIncrement)
                print("loop ended")
        except:
            y = "%d"    %Year
            self.call_back("dynamic in year[{0}]\n{1} ".format(y, traceback.format_exc(limit=5))) 

def my_call_back(*kw):    
    print(kw)
            
def start_LUC_Gen_model(mapPath, _lastTimeStep,  **keywords):   
        if os.path.exists(mapPath):
            os.chdir(mapPath)

            myModel = LUC_generator(mapPath, my_call_back, **keywords)
            dynModelFw = DynamicFramework(myModel, lastTimeStep = _lastTimeStep, firstTimestep = 1)
            dynModelFw.run() 
            
if __name__ == '__main__':
    mapPath = "P:/LUCIA_Huilao_Neu/LUCIA_Huilao/Baseline_2014/maps"
    scenarioName =  "jajaja"
    d = {'AreaMap': 'area.map', 'LandCover': 'Huilao_LU2013_upd_20151109.map', 'SettlementMap': 'Huilao_stlmnt1.map', 'DEM': 'dem.map', 'SoilUnit': 'soil.map'}
    mapCount = 10

#    RunLUCGenerator(mapPath, 20, **d)
    start_LUC_Gen_model(mapPath, mapCount, **d)
