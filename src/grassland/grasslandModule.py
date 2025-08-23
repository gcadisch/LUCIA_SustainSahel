# Find grassland module hooks in lucia.py under # GrasslandM
# Find code to bypass lucia master code that produces weird model behavior under # masterbug in this script

# --- Functions ---
# new grassland module on/off switch in lucia.py for whole module script
# --> need to switch grassland functions off for certain land use types (e.g. crops)
# crop parameterization which de facto switches off grassland functions
#	  ??Dormancy: DormancyCount = 0; DormancyCountMax > 0; ThetaCrit_Dorm = 0 --> plant never reaches dormancy even if soil is completely dry
#	  ??Stem turnover: StemTurnoverTime > 7300
#	  ??Reserves: Leaf_SinkRGR_max > 100 --> avoid sink limitation (no sink influence wanted); ReserveFraction_max = 0 (reserve pool stays empty)
# better solution would be an on/off switch for different grassland module code blocks and different land use types!!! 
# additional variables defined here
# additional user-defined initialisations read from look up table "grassland.lut" called under "initial" 
# senescence-driven stem turnover similar to leaf turnover
# sink-source difference-driven growth reserve dynamics, LAI-sink demand feedback; plant available water-driven sink dormancy
#### many sinks to allow preferential leaf allocation as f(LAI)
#### stem sink demand depending on leaf area to build support structure for leaves
#### sink demand dependent on AMD and allocation taken from GUI - no sink priorities (problem of 2-stage limitation through water and nutrients in lucia)
#### root-shoot allocation depending on soil resource constraint (following Wanulcas concept) 
# plant death when leaf area and growth reserves fall below critical values (not 0, because always fraction of leaf and reserve pool is lost)
# changed position of plant death hook --> several times in lucia.py litter section, which allows shifting biomass to litter when plant dies
# !! Disabled: compensatory growth after defoliation through canopy rejuvenation and preferential leaf allocation, driven by D stage jump-back (max back to D=1); extent of rejuvenation depending on regrowing leaf biomass, increasing canopy's young leaf-share
# !! Disabled: D stage progress stop during rejuvenation regrowth time, independent of regrowing leaf biomass
# D stage dormancy
# inactivate constant fine to coarse root fraction
# inactivate trunk formation, depending user input IsTree?
# MISSING: generate SC-IC outputs directly in grassland module
# MISSING: LAIini cannot be 0!!!! - safety variable in lucia.py
# MISSING: growth reserve remobilisation for seed filling - needs additional fruit sink demand, independent of LAI (max. of LAI & fruit sinks)
# MISSING: grass cutting (currently pruning function) and grazing impact on canopy and LAI - currently canopy radius gets very small after intensive pruning, resulting in huge LAI

# --- Improvements ---
# 2019 grassland module version currently tested
# max. reserve remobilisation as f(reserve status), which is currently fixed amount, set in lookup section
# link sink growth to potential assimilation (AMD), to avoid unrealistic differences between sink and source growth demand 
# preferential leaf allocation after defoliation independent of D stage, but limited by leaf-stem ratio as f(LAI) - support structure for leaves needed
# canopy re-juvenation simply via preferential leaf allocation, which covers the major effects of enhanced quality of regrowth, enhanced nutrient demand for regrowth, enhanced assimilation
# preferential leaf allocation allows to re-build foliage rapidly after defoliation which avoids rapid reserve depletion under overgrazing (after year 1 already)
# root-shoot allocation depending on soil resource constraint
# --- 08082019 --- 
# max storagable reserves not only in roots, but now also in trunk

# 2019 v2 grassland module
# tree ecology functions of scattered and clumped tree arrangement
# clumping alters light availability for understory due to non-linear relationship between plant density and light penetration through tree canopy

#!/usr/bin/python2.7
# -*- coding: utf-8 -*-

# preamble to allow importing of modules relative to base folder
import os, sys, inspect
currentdir = os.path.dirname(os.path.abspath(inspect.getfile(inspect.currentframe())))
basedir = os.path.dirname(os.path.dirname(currentdir))
sys.path.insert(0,basedir) 

from src.lupy import initial_ic_part as IC_Initial
from pcraster import pcraster, scalar, ordinal, report, \
					 ifthenelse, boolean, lookupscalar, \
					 sqrt, pcrand, pcror, nominal, exp, \
					 min, max, abs
import datetime as dt
import calendar

class GrasslandModule:

	def __init__(self):
		# whatever class initialization code you need goes here
		IC_Initial.readListInitialisation(self)

		# add initialization of additional variables here...
		# ------ Grassland module 29.05.18 -------------------------------
		self.ThetaCrit_Dorm = [None, None]
		self.DormancyCountMax = [None, None]
		self.DormancyCount = [None, None]
		self.DormancyFactor = [None, None]
		self.Tcum_before = [None, None]
		self.Leaf_SinkRGR_max = [None, None]
		self.SinkDemand = [None, None]
		self.dWpot_NetResp = [None, None]
		self.ReserveRemobMax = [None, None]
		self.ReserveRemob = [None, None]
		self.ReserveReplenish = [None, None]
		self.Wreserves = [None, None]
		self.dWpot_SourceSink = [None, None]
		self.SinkLimited = [None, None]
		self.ReserveCrit = [None, None]
		self.PlantDeath = [None, None]
		self.Wtr = [None, None]
		# self.TrunkTurnoverTime = [None, None]
		self.ReserveFraction_max = [None, None]
		# self.Stock_dens = [None, None]
		# self.Grz_period = [None, None]
		self.AGB_removed = [None, None]
		# self.stocking_rate_effective = [None, None]
		self.LeafLitterIn_DM = [None, None]
		self.StemLitterIn_DM = [None, None]
		self.StorageLitterIn_DM = [None, None]
# Adapt to multi-horizon approach
		# self.RootLitterIn_DM_Top = [None, None]
		# self.RootLitterIn_DM_Sub = [None, None]
		self.Response_RootRatio = [None, None]
		self.leaf_stem_ratio = [None, None]
		self.Root_Sink = [None, None]
		self.Seed_Sink = [None, None]
		self.Leaf_Sink = [None, None]
		self.Stem_Sink = [None, None]
		self.StemRatio = [None, None]
		self.RootRatio = [None, None]
		self.HarvAllRatio = [None, None]
		self.LeafRatio = [None, None]
		self.PST_P1 = [None, None]
		self.PST_P2 = [None, None]
		self.leaf_stem_ratio_P1 = [None, None]
		self.leaf_stem_ratio_P2 = [None, None]
		self.alloc_sum_check = [None, None]
		
		self.Wreserves_rel_status = [None, None]
		# self.av_reserves_managed_grz_site = [None, None]
		# self.av_reserves_grz_site = [None, None]
		self.is_regrowing = [None, None]
		self.agb_regrowth = [None, None]
		self.agb_regrowth_cum = [None, None]
		
		self.MaintRespCoeffStem_dormant = [None, None]
		# ------ Change by GC for GC_TestingMilk start
		self.AGB_herbaceous_L = [None, None]
		# ------ Change by GC for GC_TestingMilk end
		
	def initial(self, lupy):
		for LC in range(lupy.IC_rounds):
			# --- values read from look up tables ---
			self.GrasslandLUT = ("grassland.lut")	

			self.Response_RootRatio[LC] = lookupscalar(self.GrasslandLUT, 1, lupy.LandCoverList[LC])  # []
			# Now calculated in lucia:
            # self.Wreserves[LC] = lookupscalar(self.GrasslandLUT, 2, lupy.LandCoverList[LC])	 # [Mg/ha]
			# lupy.Wreserves[LC] = self.Wreserves[LC]
			self.Wreserves[LC] = lupy.Wreserves[LC]
			self.ReserveFraction_max[LC] = lookupscalar(self.GrasslandLUT, 2, lupy.LandCoverList[LC])	  # max fraction of growth reserves, related to root mass [Mg/Mg]
			self.ReserveRemobMax[LC] = lookupscalar(self.GrasslandLUT, 3, lupy.LandCoverList[LC])	# [Mg/ha/d]
			self.DormancyCount[LC] = lookupscalar(self.GrasslandLUT, 4, lupy.LandCoverList[LC])	 # [days]
			self.DormancyCountMax[LC] = lookupscalar(self.GrasslandLUT, 5, lupy.LandCoverList[LC])	# [days]
			self.ThetaCrit_Dorm[LC] = lookupscalar(self.GrasslandLUT, 6, lupy.LandCoverList[LC])  # [mm]
			self.DormancyFactor[LC] = min(1, self.DormancyCount[LC] / self.DormancyCountMax[LC])		 # [], range 0-1 # normalized dormancy counter

			# --- Canopy rejuvenation after defoliation ---
			#self.RegrowthTime[LC] = scalar(10)	# [days] user-defined period where regrowth of young leaves re-juvenates leafage via D stage jump-back (time period for regrown leaves to catch up in age with residual leaves resulting in uniform leafage age) 
			#self.dTcum_LeafageReJuv[LC] = scalar(0)
			#self.Tcum_LeafageReJuv_Pot[LC] = scalar(0)	 # [degreedays]
			#self.Tcum_LeafageReJuv[LC] = scalar(0) # [degreedays]
			#self.Leaf_RegrowthPot[LC] = scalar(0)	   # [Mg/ha]
			#self.Grazed_beforeDay[LC] = scalar(0)
			lupy.dWlv[LC] = scalar(0)	 # [Mg/ha]
			#self.IsRegrowth[LC] = lupy.AreaMap
			#self.IsDefoliated[LC] = lupy.AreaMap
			#lupy.grazed_lv_mass[LC] = lupy.RainMap
			#self.IsRegrowth[LC] = boolean(0)
			#self.IsDefoliated[LC] = boolean(0)
			#lupy.grazed_lv_mass[LC] = scalar(0)
			
			self.AGB_removed[LC] = scalar(0)	 # [Mg/ha]
			lupy.PrunedLeafMass[LC] = scalar(0)	 # [Mg/ha]
			lupy.PrunedStemMass[LC] = scalar(0)	 # [Mg/ha]
			self.agb_regrowth_cum[LC] = scalar(0)

			# --- Reserves & Dormancy ---
			self.Tcum_before[LC] = lupy.Tcum[LC]    # [degreedays]
			self.ReserveCrit[LC] = lupy.ReserveCrit[LC]	 # [Mg/ha]
			
			lupy.HeightTrunk[LC] = ifthenelse(lupy.IsTree[LC], lupy.HeightTrunk[LC], scalar(0)) # [m]
		   
			# self.Stock_dens[LC] = scalar(6)
			# self.Grz_period[LC]	 = scalar(100)
			
			lupy.NPK_Const[LC] = scalar(0)
			lupy.dWnlv[LC] = scalar(0)	 # [Mg/d/ha]
			lupy.dWnst[LC] = scalar(0)	 # [Mg/d/ha]
			lupy.dWnso[LC] = scalar(0)	 # [Mg/d/ha]

	def dynamic(self, lupy):
		for LC in range(lupy.IC_rounds):
			
# CM: Values from lut now in read_in_lut.lucia
			# --- values read from look up tables ---
			self.Response_RootRatio[LC] = lookupscalar(self.GrasslandLUT, 1, lupy.LandCoverList[LC])  #
			self.ReserveFraction_max[LC] = lookupscalar(self.GrasslandLUT, 2, lupy.LandCoverList[LC])	  # max fraction of growth reserves, related to root mass
# Warum wird DormancyCount nicht nochmal eingelesen?								
			self.ReserveRemobMax[LC] = self.Wreserves[LC] * lookupscalar(self.GrasslandLUT, 3, lupy.LandCoverList[LC])	  # 
			self.DormancyCountMax[LC] = lookupscalar(self.GrasslandLUT, 6, lupy.LandCoverList[LC])	#
			self.ThetaCrit_Dorm[LC] = lookupscalar(self.GrasslandLUT, 7, lupy.LandCoverList[LC])  #
# 280419
			start_year = 1999
			self.currentTimeStep = lupy.currentTimeStep()
			doy_time_delta = dt.timedelta(days=((self.currentTimeStep - 1) % 365))
			curr_date = dt.date(start_year, 1, 1) + doy_time_delta
			curr_month = curr_date.month
			self.curr_day = curr_date.day
			curr_year = curr_date.year

	def readGrasslandPlDeath(self, lupy, LC):			 
# CM: readGrasslandPlDeath has been implemented in the Lucia core module for all plants, not only annuals
### new hooks in lucia.py around lines 4850 (after LeafLitterIn_DM), 4870 (after StemLitterIn_DM), 4900 (after StorageLitterIn_DM), 5030 (after RootLitterIn_DM_Top), 5060 (after RootLitterIn_DM_Sub) 
		for LC in range(lupy.IC_rounds):
			# --- Plant death ---
			self.PlantDeath[LC] = ifthenelse(lupy.Annual[LC] != 0, 0, ifthenelse(pcrand(self.Wreserves[LC] < self.ReserveCrit[LC], lupy.LAItot[LC] <= 0.001), scalar(1), 0))
			self.veg_per[LC] = ifthenelse(self.PlantDeath[LC] == 1, 0, lupy.veg_per[LC])
			# --- Plant death shifts live biomass to litter pool (no standing litter)
			self.LeafLitterIn_DM[LC] = max(0, lupy.dWDlv[LC] + ifthenelse(pcror(self.PlantDeath[LC] == 1, pcrand(lupy.Annual[LC] != 0, lupy.D[LC] >= 2)), \
			lupy.Wlv[LC] * (1 - lupy.FodderIndex_lv[LC]), 0))	 # [Mg/ha]
			self.StemLitterIn_DM[LC] = max(0, lupy.dWDst[LC] + ifthenelse(pcror(self.PlantDeath[LC] == 1, pcrand(lupy.Annual[LC] != 0, lupy.D[LC] >= 2)),\
			lupy.Wst[LC] * (1 - lupy.FodderIndex_st[LC]), 0))	 # [Mg/ha]
			self.StorageLitterIn_DM[LC] = max(0, lupy.dWDso[LC] + ifthenelse(pcror(self.PlantDeath[LC] == 1, pcrand(lupy.Annual[LC] != 0, lupy.D[LC] >= 2)),\
			lupy.Wso[LC] * (1 - lupy.FodderIndex_so[LC]), 0))	 # [Mg/ha]
			self.RootLitterIn_DM_Top[LC] = ifthenelse(lupy.WrtFineTop[LC] == 0, 0,
			(lupy.dWDrtTop[LC] + ifthenelse(pcror(self.PlantDeath[LC] == 1, pcrand(lupy.Annual[LC] != 0, lupy.D[LC] >= 2)), lupy.WrtTop[LC], 0)))	# [Mg/ha]
			self.RootLitterIn_DM_Sub[LC] = ifthenelse(lupy.WrtFineSub[LC] == 0, 0,
			(lupy.dWDrtSub[LC] + ifthenelse(pcror(self.PlantDeath[LC] == 1, pcrand(lupy.Annual[LC] != 0, lupy.D[LC] >= 2)), lupy.WrtSub[LC], 0)))	# [Mg/ha]

#--- GL switch ---	
			#lupy.veg_per[LC] = ifthenelse(self.Grassland[LC] == 0, lupy.veg_per[LC], self.veg_per[LC])			  
			lupy.veg_per[LC] = self.veg_per[LC]
			
			lupy.LeafLitterIn_DM[LC] = self.LeafLitterIn_DM[LC]
			lupy.StemLitterIn_DM[LC] = self.StemLitterIn_DM[LC]
			lupy.StorageLitterIn_DM[LC] = self.StorageLitterIn_DM[LC]
# Adapt to multi-horizon approach
			lupy.RootLitterIn_DM_Top[LC] = self.RootLitterIn_DM_Top[LC]
			lupy.RootLitterIn_DM_Sub[LC] = self.RootLitterIn_DM_Sub[LC]

	def readGrasslandTcumDorm(self, lupy, LC):		 # in LuciaMasterIC between Tcum and D (L 3260)		  
		for LC in range(lupy.IC_rounds):	   
# this section of D stage jump-back is not working 100% correct!!!
# in 2019 grassland module version, these functions are replaced by source-sink functions for preferential leaf allocation after grazing. Canopy re-juvenation happens through preferential leaf allocation over stem allocation 
#			  #self.PrunedLeafMass[LC] = ifthenelse(lupy.veg_per[LC] == 0, 0, ifthenelse(pcror(lupy.JulianDay == lupy.PruneDay1[LC], lupy.JulianDay == lupy.PruneDay2[LC]), lupy.PruningRateLeaf[LC] * lupy.Wlv[LC], 0))
#			  #self.PrunedStemMass[LC] = ifthenelse(lupy.veg_per[LC] == 0, 0, ifthenelse(pcror(lupy.JulianDay == lupy.PruneDay1[LC], lupy.JulianDay == lupy.PruneDay2[LC]), lupy.PruningRateStem[LC] * lupy.Wst[LC], 0))
# 
#			  self.PrunedLeafMass[LC] = max(0, lupy.PrunedLeafMass[LC])
#			  self.PrunedStemMass[LC] = max(0, lupy.PrunedStemMass[LC])
#	   
#			  #self.Defoliated_before_day[LC] = ifthenelse(pcror(self.IsDefoliated[LC] == 1, self.IsRegrowth[LC] == 1), lupy.JulianDay, 366)
#			  # defoliation includes partly defoliation. This is valid for only one day (unless renewed), Tcum is then set back
#			  self.IsDefoliated[LC] = ifthenelse(pcror(self.PrunedLeafMass[LC] > 0, lupy.grazed_lv_mass[LC] > 0), boolean(1), 0)	   # is plant defoliated today (pruning, grazing, browsing)?
#			   
#			  self.Tcum_LeafageReJuv_Pot[LC] = ifthenelse(lupy.Wlv[LC] == 0, 0, \
#			  # i.e. if any grazing or pruning takes place (not: complete defoliation)
#			  ifthenelse(self.IsDefoliated[LC] == 1, \
#			  # proportion of grazed / pruned leaves over total leaf biomass (should be the sum, not max)
#			  min(1, max(self.PrunedLeafMass[LC], lupy.grazed_lv_mass[LC]) / lupy.Wlv[LC]) \
#			  # multiplied with current degreedays - days to flowering: If grazed / pruned b4 flower, this will become negative?!
#			  * (lupy.Tcum[LC] - lupy.DD2Flower[LC]), \
#			  # can probably be simplified, else separate term
#			  ifthenelse(self.IsRegrowth[LC] == 1, self.Tcum_LeafageReJuv_Pot[LC], 0)))	 # [degreedays] potential jump-back within regrowth time, proportional to defoliation fraction
#			   
#			  self.Leaf_RegrowthPot[LC] = ifthenelse(self.IsDefoliated[LC] == 1, \
#			  # Why max, not sum? Why can only the max in brackets regrow?
#			  max(self.PrunedLeafMass[LC], lupy.grazed_lv_mass[LC]), \
#			  ifthenelse(self.IsRegrowth[LC] == 1, self.Leaf_RegrowthPot[LC], 0))	   # [Mg/ha] potential leaf biomass regrowth needed within regrowth time for potential D stage jump-back
#			   
#	  #			# Orig self.dTcum_LeafageReJuv[LC] = ifthenelse(pcror(lupy.veg_per[LC] == 0, self.IsRegrowth[LC] != 1), 0, \
#			  self.dTcum_LeafageReJuv[LC] = ifthenelse(pcror(pcror(self.Leaf_RegrowthPot[LC] == 0, \
#			  self.IsRegrowth[LC] != 1), self.Tcum_LeafageReJuv_Pot[LC] == 0), 0, \
#			  lupy.dTcum[LC] + ifthenelse(self.Leaf_RegrowthPot[LC] == 0, 0, \
#			  min(self.Tcum_LeafageReJuv_Pot[LC], \
#			  lupy.dWlv[LC] / self.Leaf_RegrowthPot[LC] * self.Tcum_LeafageReJuv_Pot[LC])))	  # [degreedays] daily jump-back proportional to daily regrowth of young leaves - before PrunJumpPot 
#			  
#			  self.Tcum_LeafageReJuv[LC] = ifthenelse(self.IsRegrowth[LC] == 1, \
#			  ifthenelse(self.IsDefoliated[LC] == 1, self.dTcum_LeafageReJuv[LC] - lupy.dTcum[LC], 
#			  self.Tcum_LeafageReJuv[LC] + self.dTcum_LeafageReJuv[LC] - lupy.dTcum[LC]), 0)	   # [degreedays] accumulated jump-back within regrowth time period after a single defoliation event, depending on regrown leaf biomass
#			   
#			  self.Tcum[LC] = ifthenelse(self.DormancyFactor[LC] >= 1, lupy.Tcum[LC], \
#			  max(0, lupy.Tcum[LC] - self.dTcum_LeafageReJuv[LC]))	# [degreedays] update after jump		   
#			   
# #				self.IsRegrowth[LC] = ifthenelse(self.Defoliated_before_day[LC] + self.RegrowthTime[LC] <= 365, \
# #				ifthenelse(pcrand(lupy.JulianDay >= self.Defoliated_before_day[LC], lupy.JulianDay < self.Defoliated_before_day[LC] + self.RegrowthTime[LC]), boolean(1), 0), \
# #				ifthenelse(lupy.JulianDay >= self.Defoliated_before_day[LC], boolean(1), \
# #				ifthenelse(lupy.JulianDay < self.Defoliated_before_day[LC] + self.RegrowthTime[LC] - 366, boolean(1), 0)))
#			   
# #				self.IsRegrowth[LC] = ifthenelse(pcrand(self.Tcum_LeafageReJuv[LC] < self.Tcum_LeafageReJuv_Pot[LC], \
# #				pcror(pcrand(lupy.JulianDay >= lupy.PruneDay1[LC], lupy.JulianDay <= lupy.PruneDay1[LC] + self.RegrowthTime[LC]), \
# #				pcrand(lupy.JulianDay >= lupy.PruneDay2[LC], lupy.JulianDay <= lupy.PruneDay2[LC] + self.RegrowthTime[LC]))), boolean(1), 
# #				ifthenelse(pcror(lupy.grazed_lv_mass[LC] > 0, pcrand(self.Tcum_LeafageReJuv[LC] < self.Tcum_LeafageReJuv_Pot[LC], pcrand(self.Grazed_beforeDay[LC] > 0, \
# #				pcrand(lupy.JulianDay >= self.Grazed_beforeDay[LC], lupy.JulianDay <= self.Grazed_beforeDay[LC] + self.RegrowthTime[LC])))), boolean(1), boolean(0)))	# is regrowth time today? 
#			   
#			  self.IsRegrowth[LC] = ifthenelse(pcrand(self.Tcum_LeafageReJuv[LC] < self.Tcum_LeafageReJuv_Pot[LC], \
#			  pcror(pcrand(lupy.JulianDay >= lupy.PruneDay1[LC] + self.Grz_period[LC], lupy.JulianDay <= lupy.PruneDay1[LC] + self.RegrowthTime[LC] + self.Grz_period[LC]), \
#			  pcrand(lupy.JulianDay >= lupy.PruneDay2[LC] + self.Grz_period[LC], lupy.JulianDay <= lupy.PruneDay2[LC] + self.RegrowthTime[LC] + self.Grz_period[LC]))), boolean(1), 
#			  ifthenelse(pcror(lupy.grazed_lv_mass[LC] > 0, pcrand(self.Tcum_LeafageReJuv[LC] < self.Tcum_LeafageReJuv_Pot[LC], pcrand(self.Grazed_beforeDay[LC] > 0, \
#			  pcrand(lupy.JulianDay >= self.Grazed_beforeDay[LC], lupy.JulianDay <= self.Grazed_beforeDay[LC] + self.RegrowthTime[LC])))), boolean(1), boolean(0)))	  # is regrowth time today? 

			# --- Dormancy ----
			# definitely needed to synchronise dormancy-controlled growth and development pattern 
			self.Tcum[LC] = lupy.Tcum[LC]   # [degreedays]
			self.Tcum[LC] = ifthenelse(pcrand(lupy.DormancyFactor[LC] >= scalar(1),\
			pcror(lupy.setback_devstage[LC], lupy.veg_per[LC] == False)), scalar(0), self.Tcum[LC]) # [degreedays] update after jump
																		
			self.Tcum_before[LC] = self.Tcum[LC]
#--- GL switch ---	
			#lupy.Tcum[LC] = ifthenelse(self.Grassland[LC] == 0, lupy.Tcum[LC], self.Tcum[LC])			
			lupy.Tcum[LC] = self.Tcum[LC]	  
			
			
	def readGrasslandReservesDorm(self, lupy, LC):		# implemented in lucia.py between StemRatio and dWrtpot (L 3630) 
		SC = 0
		IC = 1
		for LC in range(lupy.IC_rounds):
			# --- Dormancy ---
			self.DormancyCount[LC] = scalar(min(self.DormancyCountMax[LC], max(0, self.DormancyCount[LC] +
			ifthenelse(lupy.PlantAvWatProfile[LC] >= self.ThetaCrit_Dorm[LC], scalar(-1),
			scalar(1)))))
			self.DormancyFactor[LC] = min(1, self.DormancyCount[LC] / self.DormancyCountMax[LC])		# 0-1 # normalized dormancy counter

			# --- Stem maintenance respiration coeff when dormant
			self.MaintRespCoeffStem_dormant[LC] = 0.00002	# instead of drought resistance-dependent stem respiration coeff during dormancy, hard coded dormancy stem respiration coeff = minimum coeff GUI * 2 
			# self.MaintRespCoeffStem_dormant[LC] = (0.00001 - lupy.MaintRespCoeffStem[LC]) / (5 - 1) * (lupy.CropDrought[LC] - 1) + lupy.MaintRespCoeffStem[LC]
			lupy.MaintRespCoeffStem[LC] = ifthenelse(pcrand(self.DormancyFactor[LC] == 1, lupy.IsTree[LC]), self.MaintRespCoeffStem_dormant[LC], lupy.MaintRespCoeffStem[LC])
			
            # --- Sink-source & Reserves ---
			# self.SinkDemand[LC] = ifthenelse(lupy.D[LC] < 1, 0, ifthenelse(pcrand(lupy.LAItot[LC] < lupy.LAIcrit[LC], self.DormancyFactor[LC] < 1), 
			# min(self.Leaf_SinkRGR_max[LC], 
			# (1 - self.DormancyFactor[LC]) * self.Leaf_SinkRGR_max[LC] * exp(-lupy.LAItot[LC] / (lupy.LAIcrit[LC] - lupy.LAItot[LC] * 0.5))), 0))	 # Mg/ha/d
			self.Leaf_SinkRGR_max[LC] = max(lupy.AMD_P1[LC],lupy.AMD_P2[LC])\
			* 0.001 * 0.68 * lupy.DayLength * max(lupy.PLV_P1[LC], lupy.PLV_P2[LC]) 
			# --- stem sink f(LAI)
			self.PST_P1[LC] = max(0, 1 - lupy.PLV_P1[LC] - lupy.PSO_P1[LC])
			self.PST_P2[LC] = max(0, 1 - lupy.PLV_P2[LC] - lupy.PSO_P2[LC])
			self.leaf_stem_ratio_P1[LC] = lupy.PLV_P1[LC] / (self.PST_P1[LC] + lupy.PLV_P1[LC])
			self.leaf_stem_ratio_P2[LC] = lupy.PLV_P2[LC] / (self.PST_P2[LC] + lupy.PLV_P2[LC])
# 280419
# # intercept is new			
			self.leaf_stem_ratio[LC] = ifthenelse(lupy.LAItot[LC] <= lupy.LAIcritBranching[LC], self.leaf_stem_ratio_P1[LC], ifthenelse(lupy.LAItot[LC] >= lupy.LAIcrit[LC], self.leaf_stem_ratio_P2[LC],
			(self.leaf_stem_ratio_P2[LC] - self.leaf_stem_ratio_P1[LC]) / (lupy.LAIcrit[LC] - lupy.LAIcritBranching[LC]) * lupy.LAItot[LC] + \
			(self.leaf_stem_ratio_P1[LC] - (self.leaf_stem_ratio_P2[LC] - self.leaf_stem_ratio_P1[LC]) / (lupy.LAIcrit[LC] - lupy.LAIcritBranching[LC]) * lupy.LAIcritBranching[LC]))) # intercept
			# --- stem sink f(D stage)
			# self.StemRatio[LC] = lupy.ShootRatio[LC] - lupy.LeafRatio[LC] - lupy.HarvAllRatio[LC]
			# self.leaf_stem_ratio[LC] = ifthenelse(self.StemRatio[LC] <= 0, 0, lupy.LeafRatio[LC] / self.StemRatio[LC])
			
			self.Root_Sink[LC] = (1 - self.DormancyFactor[LC]) * lupy.AMD[LC] * 0.68 * lupy.DayLength * \
			(lupy.RootRatio[LC] + lupy.RootRatio[LC] * (1 - (min(lupy.WaterStress[LC], lupy.NPK_Const[LC]))**(0.0001 + self.Response_RootRatio[LC])))
			self.Seed_Sink[LC] = (1 - self.DormancyFactor[LC]) * lupy.AMD[LC] * 0.68 * lupy.ShootRatio[LC] * lupy.HarvAllRatio[LC] * lupy.DayLength
			self.Leaf_Sink[LC] = ifthenelse(lupy.D[LC] < 1, 0, ifthenelse(pcrand(lupy.LAItot[LC] < lupy.LAIcrit[LC], self.DormancyFactor[LC] < 1), 
			min(self.Leaf_SinkRGR_max[LC], 
			(1 - self.DormancyFactor[LC]) * self.Leaf_SinkRGR_max[LC] * exp(-lupy.LAItot[LC] / (lupy.LAIcrit[LC] - lupy.LAItot[LC] * 0.5))), 0))	# Mg/ha/d
			self.Stem_Sink[LC] = ifthenelse(self.leaf_stem_ratio[LC] <= 0, 0, self.Leaf_Sink[LC] / self.leaf_stem_ratio[LC] * (1 - self.leaf_stem_ratio[LC]))		 # dormancy factor already included via leaf sink
			
			self.SinkDemand[LC] = self.Root_Sink[LC] + self.Seed_Sink[LC] + self.Leaf_Sink[LC] + self.Stem_Sink[LC]
					  
			self.dW_wcon[LC] = ifthenelse(lupy.veg_per[LC], 0.68 * lupy.NetAssim[LC], 0)  # [MgDM/d/ha]
			
			self.ReserveRemob[LC] = min(self.ReserveRemobMax[LC] * self.Wreserves[LC], max(self.SinkDemand[LC] - self.dW_wcon[LC], 0))
				
			self.ReserveReplenish[LC] = max(0, self.dW_wcon[LC] - self.SinkDemand[LC])
				
			self.Wtr[LC] = lupy.WtrPlant[LC] * lupy.PlantDensity[LC]
			
			self.Wreserves[LC] = ifthenelse(lupy.veg_per[LC], 
			min(max(0, self.Wreserves[LC] + self.ReserveReplenish[LC] - self.ReserveRemob[LC]), \
			self.ReserveFraction_max[LC] * (lupy.Wrt[LC] + ifthenelse(lupy.IsTree[LC], self.Wtr[LC], 0))), 0)

			self.dWpot_SourceSink[LC] = ifthenelse(lupy.veg_per[LC],\
			min(self.SinkDemand[LC], max(0, self.ReserveRemob[LC] + self.dW_wcon[LC])), 0)
			lupy.dW_wcon[LC] = ifthenelse(lupy.Annual[LC], lupy.dW_wcon[LC], self.dWpot_SourceSink[LC])

			self.SinkLimited[LC] = ifthenelse(self.SinkDemand[LC] < self.ReserveRemob[LC] + self.dW_wcon[LC], scalar(1), 0)

			self.RootRatio[LC] = max(0, min(1, ifthenelse(self.SinkDemand[LC] <= 0, 0, self.Root_Sink[LC] / self.SinkDemand[LC])))
			self.HarvAllRatio[LC] = max(0, min(1, ifthenelse(self.SinkDemand[LC] <= 0, 0, self.Seed_Sink[LC] / self.SinkDemand[LC])))
			self.LeafRatio[LC] = max(0, min(1, ifthenelse(self.SinkDemand[LC] <= 0, 0, self.Leaf_Sink[LC] / self.SinkDemand[LC])))
			self.StemRatio[LC] = max(0, min(1, ifthenelse(self.SinkDemand[LC] <= 0, 0, self.Stem_Sink[LC] / self.SinkDemand[LC])))

			self.alloc_sum_check[LC] = self.RootRatio[LC] + self.HarvAllRatio[LC] + self.LeafRatio[LC] + self.StemRatio[LC]	 
			
			lupy.RootRatio[LC] = ifthenelse(lupy.Annual[LC], lupy.RootRatio[LC], self.RootRatio[LC])
			lupy.HarvAllRatio[LC] = ifthenelse(lupy.Annual[LC], lupy.HarvAllRatio[LC], self.HarvAllRatio[LC])
			lupy.LeafRatio[LC] = ifthenelse(lupy.Annual[LC], lupy.LeafRatio[LC], self.LeafRatio[LC])
			lupy.StemRatio[LC] = ifthenelse(lupy.Annual[LC], lupy.StemRatio[LC], self.StemRatio[LC])
			# --- Test Outputs ---
			lupy.Wreserves[LC] = self.Wreserves[LC]
			
# 280419   
# Summary Outputs coupling
			if lupy.isLIVSIM() or lupy.isMLL():							 
				self.Wreserves_rel_status[LC] = max(0, min(1, self.Wreserves[LC] / (self.ReserveFraction_max[LC] * lupy.Wrt[LC])))
				self.is_regrowing[LC] = boolean(ifthenelse(self.curr_day == 1, nominal(0), ifthenelse(pcror(self.is_regrowing[LC], lupy.grazed_agb[LC] > 0), nominal(1), 0)))	  # grazed pixel within one month, even if grazed more than once. Reset every month
				self.agb_regrowth[LC] = ifthenelse(self.is_regrowing[LC], lupy.dWnlv[LC] + lupy.dWnst[LC] + lupy.dWnso[LC], 0)
				self.agb_regrowth_cum[LC] = ifthenelse(self.curr_day == 1, 0, self.agb_regrowth_cum[LC] + self.agb_regrowth[LC]) 
			
			SC = 0
			IC = 1
			
			if LC == SC:
				lupy.Wreserves_SC = self.Wreserves[SC]
				# lupy.report(lupy.Wreserves_SC, "WrsvSC")
				lupy.Wreserves_rel_status_SC = self.Wreserves_rel_status[SC]
				# lupy.report(lupy.Wreserves_rel_status_SC, "WrRelSC")
				lupy.agb_regrowth_cum_SC = self.agb_regrowth_cum[SC]
				# lupy.report(lupy.agb_regrowth_cum_SC, "agbRe")
				lupy.is_regrowing_SC = self.is_regrowing[SC]
				# lupy.report(lupy.is_regrowing_SC, "IsReSC")
			if LC == IC:	   
				lupy.Wreserves_SC = self.Wreserves[SC]
				lupy.Wreserves_IC = self.Wreserves[IC]
				# lupy.report(lupy.Wreserves_SC, "WrsvSC")
				# lupy.report(lupy.Wreserves_IC, "WrsvIC")
				lupy.Wreserves_rel_status_SC = self.Wreserves_rel_status[SC]
				lupy.Wreserves_rel_status_IC = self.Wreserves_rel_status[IC]
				# lupy.report(lupy.Wreserves_rel_status_SC, "WrRelSC")
				# lupy.report(lupy.Wreserves_rel_status_IC, "WrRelIC")
				lupy.agb_regrowth_cum_SC = self.agb_regrowth_cum[SC]
				lupy.agb_regrowth_cum_IC = self.agb_regrowth_cum[IC]
				# lupy.report(lupy.agb_regrowth_cum_SC, "agbReSC")
				# lupy.report(lupy.agb_regrowth_cum_IC, "agbReIC")
				lupy.is_regrowing_SC = self.is_regrowing[SC]
				# lupy.report(lupy.is_regrowing_SC, "IsReSC")
				lupy.is_regrowing_IC = self.is_regrowing[IC]
				# lupy.report(lupy.is_regrowing_IC, "IsReIC")
# masterbug
# switches off automatic fine root conversion to coarse roots - rubber relict?			  
	def readGrasslandCoarseRtOff(self, lupy, LC):	 # in lucia.py between Wrtfine2coarsteSub and WrtFineTop (L 3960)
		for LC in range(lupy.IC_rounds):	   
			self.wrtFine2CoarseTop[LC] = scalar(0)
			self.wrtFine2CoarseSub[LC] = scalar(0)
#--- GL switch ---	
			lupy.wrtFine2CoarseTop[LC] = self.wrtFine2CoarseTop[LC]
			lupy.wrtFine2CoarseSub[LC] = self.wrtFine2CoarseSub[LC]	 
	
	def readGrasslandGrazePlReaction(self, lupy, LC):	   # in lucia.py after Pruning, Grazing and dWDst, before Net growth  (L 4450)
		# for LC in range(lupy.IC_rounds):					  
			# --- Stem turnover ---
			#self.dWDst[LC] = ifthenelse(pcror(lupy.JulianDay == lupy.PruneDay1[LC], lupy.JulianDay == lupy.PruneDay2[LC]), lupy.PrunedStemsMulched[LC], 
			#ifthenelse(pcrand(lupy.PresVeg[LC] == 1, lupy.currentTimeStep() < 366), lupy.Wst[LC] / self.StemTurnoverTime[LC], \
			#ifthenelse(lupy.veg_per[LC] == 1, ifthenelse(lupy.PlantAge[LC] > self.StemTurnoverTime[LC], lupy.Wst[LC] / self.StemTurnoverTime[LC], 0), 0)))
			# lupy.Wbr[LC] = lupy.WbrPlant[LC] * lupy.PlantDensity[LC]
			self.Wtr[LC] = lupy.WtrPlant[LC] * lupy.PlantDensity[LC]
			
			# pruning & first day flower???
			self.dWDst[LC] = ifthenelse(pcror(lupy.PresVeg[LC], lupy.PlantAge[LC] > lupy.BranchTurnoverTime[LC]),
			ifthenelse(lupy.IsTree[LC], lupy.Wbr[LC], lupy.Wst[LC]) / lupy.BranchTurnoverTime[LC], 0)
			
#			  # --- Grazing like pruning ---
#			  # grazing pattern simulation via pruning function - stand-alone grazing impact test version
#			  lupy.PrunedLeafMass[LC] = ifthenelse(pcrand(lupy.veg_per[LC] != 0, lupy.Prune_Switch[LC] != 0), \
#			  ifthenelse(pcror(pcrand(lupy.JulianDay >= lupy.PruneDay1[LC], lupy.JulianDay < lupy.PruneDay1[LC] + self.Grz_period[LC]), \
#			  pcrand(lupy.JulianDay >= lupy.PruneDay2[LC], lupy.JulianDay < lupy.PruneDay2[LC] + self.Grz_period[LC])), \
#			  max(0.001, self.Stock_dens[LC] * 250 / 1000 * 0.03 * lupy.Wlv[LC] / (lupy.Wlv[LC] + lupy.Wst[LC])), 0), 0)
#				
#			  lupy.PrunedStemMass[LC] = ifthenelse(pcrand(lupy.veg_per[LC] != 0, lupy.Prune_Switch[LC] != 0), \
#			  ifthenelse(pcror(pcrand(lupy.JulianDay >= lupy.PruneDay1[LC], lupy.JulianDay < lupy.PruneDay1[LC] + self.Grz_period[LC]), \
#			  pcrand(lupy.JulianDay >= lupy.PruneDay2[LC], lupy.JulianDay < lupy.PruneDay2[LC] + self.Grz_period[LC])), \
#			  max(0.001, self.Stock_dens[LC] * 250 / 1000 * 0.03 * lupy.Wst[LC] / (lupy.Wlv[LC] + lupy.Wst[LC])), 0), 0)
			 
			 # --- pruning rate ---
			 #==================================================================
			 # lupy.PrunedLeafMass[LC] = ifthenelse(pcrand(lupy.veg_per[LC] != 0, lupy.Prune_Switch[LC] != 0), \
			 # ifthenelse(pcror(pcrand(lupy.JulianDay >= lupy.PruneDay1[LC], lupy.JulianDay < lupy.PruneDay1[LC] + self.Grz_period[LC]), \
			 # pcrand(lupy.JulianDay >= lupy.PruneDay2[LC], lupy.JulianDay < lupy.PruneDay2[LC] + self.Grz_period[LC])), \
			 # lupy.PruningRateLeaf[LC] * lupy.Wlv[LC], 0), 0)
			 # 
			 # lupy.PrunedStemMass[LC] = ifthenelse(pcrand(lupy.veg_per[LC] != 0, lupy.Prune_Switch[LC] != 0), \
			 # ifthenelse(pcror(pcrand(lupy.JulianDay >= lupy.PruneDay1[LC], lupy.JulianDay < lupy.PruneDay1[LC] + self.Grz_period[LC]), \
			 # pcrand(lupy.JulianDay >= lupy.PruneDay2[LC], lupy.JulianDay < lupy.PruneDay2[LC] + self.Grz_period[LC])), \
			 # lupy.PruningRateStem[LC] * lupy.Wst[LC], 0), 0)
			 #==================================================================

			
#			  lupy.PrunedLeavesMulched[LC] = lupy.PruningRateMulchLeaf[LC] * lupy.PrunedLeafMass[LC]
#			  lupy.PrunedStemsMulched[LC] = lupy.PruningRateMulchStem[LC] * lupy.PrunedStemMass[LC]
#			  lupy.PrunedLeavesExported[LC] = (1 - lupy.PruningRateMulchLeaf[LC]) * lupy.PrunedLeafMass[LC]
#			  lupy.PrunedStemsExported[LC] = (1 - lupy.PruningRateMulchStem[LC]) * lupy.PrunedStemMass[LC]
#			  
#			  self.AGB_removed[LC] = ifthenelse(pcror(pcrand(lupy.JulianDay >= lupy.PruneDay1[LC], lupy.JulianDay < lupy.PruneDay1[LC] + self.Grz_period[LC]), \
#			  pcrand(lupy.JulianDay >= lupy.PruneDay2[LC], lupy.JulianDay < lupy.PruneDay2[LC] + self.Grz_period[LC])), \
#			  max(0, self.AGB_removed[LC] + lupy.PrunedLeavesExported[LC] + lupy.PrunedStemsExported[LC]), 0)
			
			#self.stocking_rate_effective[LC] = self.AGB_removed[LC] * 1000 / 0.03 / 250 * min(self.Grz_period[LC], 365 - 
			
#--- GL switch ---			  
			#lupy.dWDst[LC] = ifthenelse(self.Grassland[LC] == 0, lupy.dWDst[LC], self.dWDst[LC])
			lupy.dWDst[LC] = self.dWDst[LC]
 
# masterbug
# bypassed, because strange LAI and crown radius values are produced under pruning defoliation, BUT
# better understory grass growth and way less plant death after several simulation years --> deactivate bypass (16.05.19)		  
	def readGrasslandSLAav(self, lupy, LC):			 # in lucia.py between SLAaverage and LAItot (L 4560)
		for LC in range(lupy.IC_rounds):	   
			self.SLAaverage[LC] = lupy.SLA[LC]
			
			lupy.WtrPlant[LC] = ifthenelse(lupy.IsTree[LC], lupy.WtrPlant[LC], scalar(0))
			# ------ Change by GC for GC_TestingMilk start
			self.AGB_herbaceous_L[loopIndex] = ifthenelse(pcror(lupy.IsTree_L[loopIndex] == 1, lupy.Annual_L[loopIndex] == 1), 0, lupy.AGB_L[loopIndex])
		
			SC = 0
			IC = 1	
		if lupy.IntercropModuleOn == 1:
			lupy.AGB_herbaceous = self.AGB_herbaceous_L[SC] + ifthenelse(lupy.LC_IC_bool != 0, self.AGB_herbaceous_L[IC], 0)
		else:
			lupy.AGB_herbaceous = self.AGB_herbaceous_L[loopIndex]
			# ------ Change by GC for GC_TestingMilk end
			
#--- GL switch ---	  
			#lupy.SLAaverage[LC] = ifthenelse(self.Grassland[LC] == 0, lupy.SLAaverage[LC], self.SLAaverage[LC])
			#lupy.SLAaverage[LC] = self.SLAaverage[LC]
		
