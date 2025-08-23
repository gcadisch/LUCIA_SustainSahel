#!/usr/bin/python2.7
# -*- coding: utf-8 -*-

# preamble to allow importing of modules relative to base folder
import os, sys, inspect
currentdir = os.path.dirname(os.path.abspath(inspect.getfile(inspect.currentframe())))
basedir = os.path.dirname(os.path.dirname(currentdir))
sys.path.insert(0, basedir) 
import numpy as np
import datetime as dt
# import calendar

from src.lupy import initial_ic_part as IC_Initial
from pcraster import mapminimum, mapmaximum, boolean, areamaximum, areaarea, \
					 ifthenelse, scalar, nominal, ordinal, min, maptotal, areaaverage, \
					 pcrand, pcror, uniqueid,\
					 cellarea, lookupscalar, max, pcr2numpy
def lc_string(LC):
	if LC == 0:
		return 'SC'
	elif LC == 1:
		return 'IC'
	else:
		return 'XX' # unknown


class HerdMovementModule:

	def __init__(self):
		# whatever class initialization code you need goes here
		IC_Initial.readListInitialisation(self)
		
		self.grazing_priority_by_herd = {}
		self.lowest_priority_for_grazing = {}
		self.highest_priority_for_grazing = {}
		self.eligible_paddocks = {}
		self.grazed_paddock_by_herd = {}
		self.pasture_demand_by_herd = {}
		self.move_herd = {}
		self.exclude_zeros = {}
		self.max_ed_cp_agb = {}
		self.hi_pri_max_cps = {}
		self.hi_pri_max_cp_bool = {}
		self.unique_hi_pri_max_cp = {}
		self.hi_pri_max_cp = {}
		self.body_weight_by_herd = {}
		self.grazing_freq_by_herd = {}
		self.grazing_freq_by_herd_cum = {}
		self.edible_CP_AGB_padd_ha = {}
		self.feed_padd_ha = {}
		self.feed_padd_abs = {}
		self.feed_man_abs = {}
		self.edible_CP_AGB_padd_abs = {}
		self.area_mangraz = {}
		self.ed_cp_agb_mangraz_abs = {}
		self.edible_CP_AGB_mangraz_abs_tot = {}
		self.mangraz_areas = {}
		self.edible_CP_AGB_mangraz_ha = {}
		self.feed_man_ha = {}
		self.area_freegraz = {}
		self.ed_cp_agb_freegraz_abs = {}
		self.edible_CP_AGB_freegraz_abs_tot = {}
		self.freegraz_areas = {}
		self.edible_CP_AGB_freegraz_ha = {}
		self.max_edw_t = {}
		
		# add initialization of additional variables here...

		self.av_reserves_managed_grz_site = {}
		self.av_reserves_free_grz_site = {}
		self.av_reserves_managed_grz_site_map = {}
		self.av_reserves_free_grz_site_map = {}
		self.avwrsv_mngd = {}
		self.avwrsv_free = {}
		self.av_reserves_managed_grz_site_tp = {}
		self.av_reserves_free_grz_site_tp = {}
		self.av_reserves_managed_grz_site_tp_tot_ = {}
		self.rel_av_reserves_managed_grz_site = {}

		self.free_grz_site = {}
		self.rel_av_reserves_free_grz_site = {}
		self.rel_av_reserves_managed_grz_site_tp = {}
		self.rel_av_reserves_free_grz_site_tp = {}
		self.av_regrowth_free_grz_site = {}
		self.av_regrowth_free_grz_site_tp = {}
		self.free_grz_regrowth_site = {}
		self.av_reserves_managed_grz_site_tp_tot = {}
		self.av_reserves_free_grz_site_tp_tot = {}
		self.avwrsv_managed_tot = {}
		self.avwrsv_free_tot = {}
		self.avwrsv_managed_single = {}
		self.avwrsv_free_single = {}
		self.av_reserves_managed_grz_site_map = {}
		self.av_reserves_free_grz_site_map = {}
		self.rel_av_reserves_managed_grz_site_tp_tot = {}
		self.rel_av_reserves_free_grz_site_tp_tot = {}
		self.rel_avwrsv_managed_tot = {}
		self.rel_avwrsv_free_tot = {}
		self.rel_avwrsv_managed_single = {}
		self.rel_avwrsv_free_single = {}
		self.rel_av_reserves_managed_grz_site_map = {}
		self.rel_av_reserves_free_grz_site_map = {}
		self.relavwrsv_mngd = {}
		self.relavwrsv_free = {}
		self.av_regrowth_free_grz_site_tp_tot = {}
		self.avregro_free_tot = {}
		self.avregro_free_single = {}
		self.av_regrowth_free_grz_site_map = {}
		self.avregro_free = {}

		self.grazed_agb_cum = {}
		self.body_weight_by_herd_101 = {}

		
	def initial(self, lupy):

#		# First round is SC, second round IC
		SC = 0
		IC = 1

		# Option proportion of excreta deposited in field during grazing and creation of manure heap
		self.excreta_field_deposit_prop = scalar(0.4)	# [] SustainSahel, proportion of excreta (manure + urine) deposited in field during grazing
		#self.mnaure_heapLUT = ("manure_heap.lut")
		#self.excreta_field_deposit_prop = lookupscalar(self.mnaure_heapLUT, 1)	# [] proportion of excreta (manure + uring) deposited in field during grazing
		lupy.report(self.excreta_field_deposit_prop, "excretadep")

		self.depl_thresh_edw1 = scalar(0.5) # [Mg/ha] first threshold initialisation

		for LC in range(lupy.IC_rounds):
			# edfrac... are switches that need to be land use-specific (GUI)
			# they can be used to restrict grazing on specific LU or plant parts

			self.grazingLUT = ("grazing.lut")
			self.edFrac_lv[LC] = lookupscalar(self.grazingLUT, 1, lupy.LandCoverList[LC])	# []
			self.edFrac_st[LC] = lookupscalar(self.grazingLUT, 2, lupy.LandCoverList[LC])	# []
			self.edFrac_so[LC] = lookupscalar(self.grazingLUT, 3, lupy.LandCoverList[LC])	# []
			
			# These are for initialisation, in dynamic section, values come from lut
			lupy.NTar_lv[LC] = scalar(0.02)
			lupy.PTar_lv[LC] = scalar(0.0015)
			lupy.KTar_lv[LC] = scalar(0.01)
			lupy.Leaf_Lignin_Conc[LC]  = scalar(0.04)
			lupy.NTar_so[LC] = scalar(0.01)
			lupy.PTar_so[LC] = scalar(0.001)
			lupy.KTar_so[LC] = scalar(0.01)
			lupy.NTar_st[LC] = scalar(0.01)
			lupy.PTar_st[LC] = scalar(0.001)
			lupy.KTar_st[LC] = scalar(0.01)
			lupy.Stem_Lignin_Conc[LC] = scalar(0.10) 
			self.ReserveCrit[LC] = lupy.ReserveCrit[LC]
			self.is_regrowing[LC] = boolean(0)
			self.agb_regrowth_cum[LC] = 0
			
		self.total_pasture_demand = lupy.RainMap * 0

		self.bool_false_map = lupy.AreaMap * 0
		self.pasture_depleted_t = self.bool_false_map
			
		# We need to run this function to get ed_CP_AGB
		self.Grazing(lupy, LC)
		
		for herd_id in lupy.herd_ids:
			self.calculate_initial_pasture_demand(herd_id, lupy)

		lupy.grazed_agb_t = scalar(0)

		self.heap_faeces_metab_c_cum = scalar(0)
		self.heap_faeces_struc_c_cum = scalar(0)
		self.heap_faeces_metab_n_cum = scalar(0)
		self.heap_faeces_struc_n_cum = scalar(0)
		self.heap_faeces_metab_p_cum = scalar(0)
		self.heap_faeces_struc_p_cum = scalar(0)
		self.heap_faeces_k_cum = scalar(0)
		self.heap_urine_n_cum = scalar(0)
		self.heap_urine_p_cum = scalar(0)
		self.heap_urine_k_cum = scalar(0)

		lupy.heap_faeces_dm_cumt = scalar(0)
		lupy.heap_faeces_metab_c_cumt = scalar(0)
		lupy.heap_faeces_struc_c_cumt = scalar(0)
		lupy.heap_faeces_metab_n_cumt = scalar(0)
		lupy.heap_faeces_struc_n_cumt = scalar(0)
		lupy.heap_faeces_n_cumt = scalar(0)
		lupy.heap_faeces_metab_p_cumt = scalar(0)
		lupy.heap_faeces_struc_p_cumt = scalar(0)
		lupy.heap_faeces_p_cumt = scalar(0)
		lupy.heap_faeces_k_cumt = scalar(0)
		lupy.heap_urine_n_cumt = scalar(0)
		lupy.heap_urine_p_cumt = scalar(0)
		lupy.heap_urine_k_cumt = scalar(0)

	def calculate_initial_pasture_demand(self, herd_id, lupy):
		self.grazing_freq_by_herd_cum[herd_id] = 0
		self.move_herd[herd_id] = lupy.RainMap * 0

		# ------- Identify grazed paddock by CP_AGB and MPMAS priority
		self.grazing_priority_by_herd[herd_id] = lupy.grazing_priority_by_herd[herd_id]
		self.lowest_priority_for_grazing[herd_id] = mapmaximum(self.grazing_priority_by_herd[herd_id]) * lupy.RainMap
		#lupy.report(self.grazing_priority_by_herd[herd_id], "_" + str(herd_id) + "gp")

		# Priority is set to lowest level after pasture depletion, \
		# i.e. every pixel will be grazed only once per MPMAS round
		self.grazing_priority_by_herd[herd_id] = ifthenelse(self.pasture_depleted_t == True, \
		scalar(self.lowest_priority_for_grazing[herd_id]) + 1, \
		scalar(self.grazing_priority_by_herd[herd_id]))

		self.exclude_zeros[herd_id] = ifthenelse(self.grazing_priority_by_herd[herd_id] == 0, \
		mapmaximum(self.grazing_priority_by_herd[herd_id]) + 1, \
		self.grazing_priority_by_herd[herd_id])
		
		# Boolean map per herd with all pixels of highest priority
		self.highest_priority_for_grazing[herd_id] = \
		boolean(ifthenelse(self.exclude_zeros[herd_id] == \
		mapminimum(self.exclude_zeros[herd_id]), \
		nominal(1), 0))
		
		# Identify highest ed_cp_agb value per herd and assign this value to the entire herd
		self.max_ed_cp_agb[herd_id] = areamaximum(self.edible_CP_AGB_t, self.highest_priority_for_grazing[herd_id])

		# Select all cells of highest priority that have highest ed_cp_agb
		self.hi_pri_max_cps[herd_id] = ifthenelse(self.highest_priority_for_grazing[herd_id], \
		ifthenelse(self.edible_CP_AGB_t == self.max_ed_cp_agb[herd_id], self.max_ed_cp_agb[herd_id], 0), 0)
		
		# Select one cell if there are several with same hi_pri_max_cp[herd_id] value
		self.hi_pri_max_cp_bool[herd_id] = boolean(ifthenelse(self.hi_pri_max_cps[herd_id] > 0, nominal(1), 0))
		
		self.unique_hi_pri_max_cp[herd_id] = uniqueid(self.hi_pri_max_cp_bool[herd_id])
		
		self.hi_pri_max_cp[herd_id] = boolean(ifthenelse(self.unique_hi_pri_max_cp[herd_id] == 1, nominal(1), 0))  # + lupy.RainMap * 0

		self.grazed_paddock_by_herd[herd_id] = self.hi_pri_max_cp[herd_id]

		# we need to find a better way to communicate variables like grazed_paddock_by_herd
		# with other components that need them; right now we're going to patch it through
		# via lucia.py

		lupy.grazed_paddock_by_herd[herd_id] = self.grazed_paddock_by_herd[herd_id]
	#	  # print("HERD MANAGEMENT DEBUG: Initializing grazing priority (to zero) for herd id " + str(herd_id))

		self.max_edw_t[herd_id] = areamaximum(self.edW_t, self.highest_priority_for_grazing[herd_id])

#############################
############################
# The second line (0.025 ... ) will lead to a crash in lucia-livims without mpmas!!!
#############################
		self.pasture_demand_by_herd[herd_id] = ifthenelse(self.grazed_paddock_by_herd[herd_id], \
		0.025 * 10 / cellarea() * scalar(self.body_weight_by_herd[herd_id]), 0)	 # 2.5 % of body weight; Conversion LIVSIM kg/pixel --> LUCIA Mg/ha
#############################
############################
#############################
		lupy.pasture_demand_by_herd[herd_id] = self.pasture_demand_by_herd[herd_id]
		print("body_weight_by_herd " + str(herd_id) + " is " + str(self.body_weight_by_herd[herd_id]))
		lupy.report(lupy.pasture_demand_by_herd[herd_id], "_" + str(herd_id ) + "pd")


	def SumUpFaecesUrine(self, lupy):
#################################################################################		 
############# Sum up faeces and urine ##############################################		 
#################################################################################		 
		urine_n_by_herd = {}
		urine_p_by_herd = {}
		urine_k_by_herd = {}
		faeces_k_by_herd = {}
		faeces_metab_c_by_herd = {}
		faeces_struc_c_by_herd = {}
		faeces_metab_n_by_herd = {}
		faeces_struc_n_by_herd = {}
		faeces_metab_p_by_herd = {}
		faeces_struc_p_by_herd = {}

		# These must be set to zero at every time step, not in initial. Total refers to different herds
		total_urine_n = lupy.RainMap * 0
		total_urine_p = lupy.RainMap * 0
		total_urine_k = lupy.RainMap * 0
		total_faeces_k = lupy.RainMap * 0
		total_faeces_metab_c = lupy.RainMap * 0
		total_faeces_struc_c = lupy.RainMap * 0
		total_faeces_metab_n = lupy.RainMap * 0
		total_faeces_struc_n = lupy.RainMap * 0
		total_faeces_metab_p = lupy.RainMap * 0
		total_faeces_struc_p = lupy.RainMap * 0
		
		for herd_id in lupy.herd_ids:
			# Spatialise input data from LIVSIM

			urine_n_by_herd[herd_id] = ifthenelse(self.grazed_paddock_by_herd[herd_id], mapmaximum(lupy.urine_n_by_herd[herd_id]), 0)
			urine_p_by_herd[herd_id] = ifthenelse(self.grazed_paddock_by_herd[herd_id], mapmaximum(lupy.urine_p_by_herd[herd_id]), 0)
			urine_k_by_herd[herd_id] = ifthenelse(self.grazed_paddock_by_herd[herd_id], mapmaximum(lupy.urine_k_by_herd[herd_id]), 0)
			faeces_k_by_herd[herd_id] = ifthenelse(self.grazed_paddock_by_herd[herd_id], mapmaximum(lupy.faeces_k_by_herd[herd_id]), 0)
			faeces_metab_c_by_herd[herd_id] = ifthenelse(self.grazed_paddock_by_herd[herd_id], mapmaximum(lupy.faeces_metab_c_by_herd[herd_id]), 0)
			faeces_struc_c_by_herd[herd_id] = ifthenelse(self.grazed_paddock_by_herd[herd_id], mapmaximum(lupy.faeces_struc_c_by_herd[herd_id]), 0)
			faeces_metab_n_by_herd[herd_id] = ifthenelse(self.grazed_paddock_by_herd[herd_id], mapmaximum(lupy.faeces_metab_n_by_herd[herd_id]), 0)
			faeces_struc_n_by_herd[herd_id] = ifthenelse(self.grazed_paddock_by_herd[herd_id], mapmaximum(lupy.faeces_struc_n_by_herd[herd_id]), 0)
			faeces_metab_p_by_herd[herd_id] = ifthenelse(self.grazed_paddock_by_herd[herd_id], mapmaximum(lupy.faeces_metab_p_by_herd[herd_id]), 0)
			faeces_struc_p_by_herd[herd_id] = ifthenelse(self.grazed_paddock_by_herd[herd_id], mapmaximum(lupy.faeces_struc_p_by_herd[herd_id]), 0)
			
			# Add up faeces and urine of all herds
			total_urine_n = total_urine_n + urine_n_by_herd[herd_id]
			total_urine_p = total_urine_p + urine_p_by_herd[herd_id]
			total_urine_k = total_urine_k + urine_k_by_herd[herd_id]
			total_faeces_k = total_faeces_k + faeces_k_by_herd[herd_id]
			total_faeces_metab_c = total_faeces_metab_c + faeces_metab_c_by_herd[herd_id]
			total_faeces_struc_c = total_faeces_struc_c + faeces_struc_c_by_herd[herd_id]
			total_faeces_metab_n = total_faeces_metab_n + faeces_metab_n_by_herd[herd_id]
			total_faeces_struc_n = total_faeces_struc_n + faeces_struc_n_by_herd[herd_id]
			total_faeces_metab_p = total_faeces_metab_p + faeces_metab_p_by_herd[herd_id]
			total_faeces_struc_p = total_faeces_struc_p + faeces_struc_p_by_herd[herd_id]
			
			# Outputs for MLL
			# lupy.report(total_urine_n, "t_urN")
			# lupy.report(total_urine_p, "t_urP")
			# lupy.report(total_urine_k, "t_urK")
			# lupy.report(total_faeces_struc_c, "t_fc_CS")
			# lupy.report(total_faeces_struc_n, "t_fc_NS")
			# lupy.report(total_faeces_struc_p, "t_fc_PS")
			# lupy.report(total_faeces_metab_c, "t_fc_CM")
			# lupy.report(total_faeces_metab_n, "t_fc_NM")
			# lupy.report(total_faeces_metab_p, "t_fc_PM")
			# lupy.report(total_faeces_k, "t_fc_K")
			
			# Send back to lupy
			lupy.total_faeces_metab_c = total_faeces_metab_c * self.excreta_field_deposit_prop   # [Mg/ha]
			lupy.total_faeces_struc_c = total_faeces_struc_c * self.excreta_field_deposit_prop
			lupy.total_faeces_metab_n = total_faeces_metab_n * self.excreta_field_deposit_prop
			lupy.total_faeces_struc_n = total_faeces_struc_n * self.excreta_field_deposit_prop
			lupy.total_faeces_metab_p = total_faeces_metab_p * self.excreta_field_deposit_prop
			lupy.total_faeces_struc_p = total_faeces_struc_p * self.excreta_field_deposit_prop
			lupy.total_faeces_k = total_faeces_k * self.excreta_field_deposit_prop
			lupy.total_urine_n = total_urine_n * self.excreta_field_deposit_prop
			lupy.total_urine_p = total_urine_p * self.excreta_field_deposit_prop
			lupy.total_urine_k = total_urine_k * self.excreta_field_deposit_prop

			# Manure heap
			heap_faeces_metab_c = total_faeces_metab_c * (1 - self.excreta_field_deposit_prop)    # [Mg/ha]
			heap_faeces_struc_c = total_faeces_struc_c * (1 - self.excreta_field_deposit_prop)
			heap_faeces_metab_n = total_faeces_metab_n * (1 - self.excreta_field_deposit_prop)
			heap_faeces_struc_n = total_faeces_struc_n * (1 - self.excreta_field_deposit_prop)
			heap_faeces_metab_p = total_faeces_metab_p * (1 - self.excreta_field_deposit_prop)
			heap_faeces_struc_p = total_faeces_struc_p * (1 - self.excreta_field_deposit_prop)
			heap_faeces_k = total_faeces_k * (1 - self.excreta_field_deposit_prop)
			heap_urine_n = total_urine_n * (1 - self.excreta_field_deposit_prop)
			heap_urine_p = total_urine_p * (1 - self.excreta_field_deposit_prop)
			heap_urine_k = total_urine_k * (1 - self.excreta_field_deposit_prop)

			self.heap_faeces_metab_c_cum = self.heap_faeces_metab_c_cum + heap_faeces_metab_c    # [Mg/ha] cumulative
			self.heap_faeces_struc_c_cum = self.heap_faeces_struc_c_cum + heap_faeces_struc_c
			self.heap_faeces_metab_n_cum = self.heap_faeces_metab_n_cum + heap_faeces_metab_n
			self.heap_faeces_struc_n_cum = self.heap_faeces_struc_n_cum + heap_faeces_struc_n
			self.heap_faeces_metab_p_cum = self.heap_faeces_metab_p_cum + heap_faeces_metab_p
			self.heap_faeces_struc_p_cum = self.heap_faeces_struc_p_cum + heap_faeces_struc_p
			self.heap_faeces_k_cum = self.heap_faeces_k_cum + heap_faeces_k
			self.heap_urine_n_cum = self.heap_urine_n_cum + heap_urine_n
			self.heap_urine_p_cum = self.heap_urine_p_cum + heap_urine_p
			self.heap_urine_k_cum = self.heap_urine_k_cum + heap_urine_k
			# lupy.report(self.heap_faeces_k_cum, "heapK1")

			lupy.heap_faeces_metab_c_cumt = maptotal(self.heap_faeces_metab_c_cum) * cellarea() * 0.1  # [kg] cumulative over whole grazing area
			lupy.heap_faeces_struc_c_cumt = maptotal(self.heap_faeces_struc_c_cum) * cellarea() * 0.1  # [kg]
			lupy.heap_faeces_metab_n_cumt = maptotal(self.heap_faeces_metab_n_cum) * cellarea() * 0.1  # [kg]
			lupy.heap_faeces_struc_n_cumt = maptotal(self.heap_faeces_struc_n_cum) * cellarea() * 0.1  # [kg]
			lupy.heap_faeces_n_cumt = lupy.heap_faeces_metab_n_cumt + lupy.heap_faeces_struc_n_cumt    # [kg]
			lupy.heap_faeces_metab_p_cumt = maptotal(self.heap_faeces_metab_p_cum) * cellarea() * 0.1  # [kg]
			lupy.heap_faeces_struc_p_cumt = maptotal(self.heap_faeces_struc_p_cum) * cellarea() * 0.1  # [kg]
			lupy.heap_faeces_p_cumt = lupy.heap_faeces_metab_p_cumt + lupy.heap_faeces_struc_p_cumt    # [kg]
			lupy.heap_faeces_k_cumt = maptotal(self.heap_faeces_k_cum) * cellarea() * 0.1  # [kg]
			lupy.heap_urine_n_cumt = maptotal(self.heap_urine_n_cum) * cellarea() * 0.1  # [kg]
			lupy.heap_urine_p_cumt = maptotal(self.heap_urine_p_cum) * cellarea() * 0.1  # [kg]
			lupy.heap_urine_k_cumt = maptotal(self.heap_urine_k_cum) * cellarea() * 0.1  # [kg]
			#lupy.report(lupy.heap_faeces_k_cumt, "heapK")

			lupy.heap_faeces_dm_cumt = (lupy.heap_faeces_metab_c_cumt + lupy.heap_faeces_struc_c_cumt) / 0.4  # [kg] cumulative manure dry matter over whole grazing area

	def Grazing(self, lupy, LC):
	#################################################################################		 
	############# Pasture CP contents and consumption ###############################		 
	#################################################################################		 
		if lupy.currentTimeStep() >= 1:
			# total_pasture_demand is set back to zero at every time step, otherwise keeps adding up	
			self.total_pasture_demand = lupy.RainMap * 0	# [Mg/ha]
			for herd_id in lupy.herd_ids:
				self.pasture_demand_by_herd[herd_id] = \
				ifthenelse(self.grazed_paddock_by_herd[herd_id], \
				mapmaximum(lupy.pasture_demand_by_herd[herd_id]), 0)		# [Mg/ha]
				# lupy.report(self.pasture_demand_by_herd[herd_id], "_" + herd_id + "psd")
				
				self.total_pasture_demand = self.total_pasture_demand + \
				self.pasture_demand_by_herd[herd_id]	# [Mg/ha]
				# lupy.report(self.grazed_paddock_by_herd[herd_id], "_" + herd_id + "pad")

				#self.grazed_paddock_by_herd_101 = ifthenelse(herd_id == "101", scalar(10) * lupy.RainMap, 0 * lupy.RainMap) #ifthenelse(self.grazed_paddock_by_herd[herd_id],
				if herd_id == "101":
					self.grazed_paddock_by_herd_101 = ifthenelse(self.grazed_paddock_by_herd[herd_id], scalar(lupy.TestPoints), scalar(0))
					lupy.grazed_paddock_by_herd_101 = mapmaximum(self.grazed_paddock_by_herd_101) * lupy.RainMap
					lupy.body_weight_by_herd_101 = scalar(self.body_weight_by_herd[herd_id]) * lupy.RainMap
					lupy.grazing_freq_by_herd_cum_101 = scalar(self.grazing_freq_by_herd_cum[herd_id]) #* lupy.RainMap
				# lupy.report(self.grazed_paddock_by_herd_101, "GP101")
				# lupy.report(lupy.TestPoints, "TP")

				# lupy.report(self.body_weight_by_herd_101, "BW101")
			# lupy.report(self.total_pasture_demand, "tpasdm")

			lupy.body_weight = scalar(self.body_weight_by_herd[herd_id]) * lupy.RainMap
			# lupy.report(lupy.body_weight, "herdBW")

		# Distribute consumption among plant species (SC and IC) and plant organs
		# Sequential grazing of leaves, then fruits and then stems, but \
		# simultaneous (proportionally by CP) of SC and IC. Proportion could be \
		# replaced by palatability as N_conc / Lig_Conc
		SC = 0
		IC = 1
		# ------ Leaves -------------------------
		# Grazed leaf biomass is most preferred and all <= demand is eaten 
		# distributed over SC and IC according to their biomass proportions
		# This value determines when herds move; it should be close to what the herd requires per day, otherwise herds move on hungry!
		# self.grazing_threshold = scalar(0.2) * lupy.RainMap  # [Mg/ha]
		# self.grazing_threshold_lai = scalar(0.2) * lupy.RainMap	 # [m^2/m^2]
		
		for LC in range(lupy.IC_rounds):
			self.grazing_selectivity[LC] =scalar(0.6)	# range 0 - 1, where 1 is most selective (preferentially leaves) (by B Warth), 0.5 default value for cows, sheep 
			# This is the amount of CP per area, not the concentration
			# Contents of edible CP in leaves
			# Temporary workaround to prevent that grass is grazed down to death - to be removed once we have a real overgrazing mechanism
			self.edible_lv[LC] = max(0, lupy.w_lv[LC] - 0.05) * self.edFrac_lv[LC]	 # [Mg/ha]
			self.edible_CP_lv[LC] = (lupy.NTar_lv[LC] * \
			self.edible_lv[LC]) * 6.25	 # [Mg/ha]

			self.edible_so[LC] = lupy.w_so[LC] * self.edFrac_so[LC]	 # [Mg/ha]
			self.edible_CP_so[LC] = lupy.NTar_so[LC] * 6.25 * \
			lupy.w_so[LC] * self.edFrac_so[LC]	 # [Mg/ha]

			self.edible_st[LC] = lupy.w_st[LC] * self.edFrac_st[LC]	 # [Mg/ha]
			self.edible_CP_st[LC] = lupy.NTar_st[LC]	* 6.25 * \
			lupy.w_st[LC] * self.edFrac_st[LC]	 # [Mg/ha]
		
			self.edW[LC] = self.edible_lv[LC] + self.edible_st[LC] + self.edible_so[LC] 
			self.Test1[LC] = lupy.agb[LC] - self.edW[LC]

		if lupy.IntercropModuleOn == 1:
			self.edible_lv_t = self.edible_lv[SC] + \
			ifthenelse(lupy.intercropped_plot, self.edible_lv[IC], 0)  # [Mg/ha]
			self.edible_CP_lv_t = self.edible_CP_lv[SC] + \
			ifthenelse(lupy.intercropped_plot, self.edible_CP_lv[IC], 0)  # [Mg/ha]

			self.edible_so_t = self.edible_so[SC] + \
			ifthenelse(lupy.intercropped_plot, self.edible_so[IC], 0)  # [Mg/ha]
			self.edible_CP_so_t = self.edible_CP_so[SC] + \
			ifthenelse(lupy.intercropped_plot, self.edible_CP_so[IC], 0)  # [Mg/ha]

			self.edible_st_t = self.edible_st[SC] + \
			ifthenelse(lupy.intercropped_plot, self.edible_st[IC], 0)  # [Mg/ha]
			self.edible_CP_st_t = self.edible_CP_st[SC] + \
			ifthenelse(lupy.intercropped_plot, self.edible_CP_st[IC], 0)  # [Mg/ha]
			
			self.edW_t = self.edW[SC] + ifthenelse(lupy.intercropped_plot, self.edW[IC], 0)

		else:
			self.edible_CP_lv_t = self.edible_CP_lv[LC]	 # [Mg/ha]
			self.edible_lv_t = self.edible_lv[LC]  # [Mg/ha]
			self.edible_so_t = self.edible_so[LC]  # [Mg/ha]
			self.edible_CP_so_t = self.edible_CP_so[LC]	# [Mg/ha]
			self.edible_st_t = self.edible_st[LC]  # [Mg/ha]
			self.edible_CP_st_t = self.edible_CP_st[LC]	# [Mg/ha]
			self.edW_t = self.edW[LC]

		for LC in range(lupy.IC_rounds):
			# --- Standing litter ---
			self.edW_plus_litter[LC] = self.edW[LC] + lupy.standing_dead_DM[LC]
			
			# Grazing selectivity allows balancing grazing between biomass fractions 
			# Proportion of leaves consumed relative to overall edible biomass
			# BWa version including standing dead litter in grazing
			# ###################################
			# Problem war in der Originalversion, dass die grazed frac der Biomassefraktionen hierarchisch aufeinander aufbauen,
			# bei selektivem Abfraß (via grazing selectivity). Hat es also absolut z. B. zu wenig Blattbiomasse um die grazed lv frac zu bedienen,
			# wird nicht durch andere Biomassefraktionen ergänzt - Absolute abgegraste Biomasse wird unterschätzt, da Tiere im Feld doch eher schlecht essen als gar nicht. 
			# Dieses Problem sollte durch mein Konzept behoben werden:
			# Ist der Futterbedarf größer als verfügbare Gesamtbiomasse, wird alles Verfügbare runtergefressen,
			# prop. zu stehenden verfügbaren Fraktionen (zweites ifthenelse).
			# Auch wenn Futterbedarf kleiner Gesamtbiomasse kann die Selektivität nach z. B. Blättern dazu führen,
			# dass die absolute Blattbiomasse die grazed lv frac nicht komplett bedienen kann. Die Lücke muss durch die anderen Fraktionen kompensiert werden.
			# Dies muss bereits in den grazed frac abgefangen werden.
			# Da kommen wir auf deine konkrete Frage: Es kann an der besagten Stelle nicht min(1, ...) heißen,
			# wie im Original, denn die maximale grazed frac ist begrenzt durch die tatsächlich verfügbare absolute Biomassefraktion bezogen auf das
			# was durch die Tiere abgerufen wird, kann also kleiner 1 sein.
			# ###################################

			self.grazed_lv_frac[LC] = ifthenelse(pcror(self.edW_plus_litter[LC] <= 0, self.total_pasture_demand <= 0), 0,
			max(0, min(1, ifthenelse(self.total_pasture_demand > self.edW_plus_litter[LC],
			self.edible_lv[LC] / self.edW_plus_litter[LC],
			min(self.edible_lv[LC] / self.total_pasture_demand,
			(1 - self.edible_lv[LC] / self.edW_plus_litter[LC]) * self.grazing_selectivity[LC]
			+ self.edible_lv[LC] / self.edW_plus_litter[LC])))))	 # []
			lupy.grazed_lv_frac[LC] = self.grazed_lv_frac[LC]
			# lupy.report(self.grazed_lv_frac[SC], "glvf")

			# Splitting grazed leaf biomass among SC and IC
			self.grazed_lv_mass[LC] = ifthenelse(self.edible_CP_lv_t <= 0, 0, \
			min(self.edible_lv[LC],
			max(0, min(self.total_pasture_demand, self.edW_plus_litter[LC]) * self.grazed_lv_frac[LC]
			* self.edible_CP_lv[LC] / self.edible_CP_lv_t)))  # [Mg/ha]
			# lupy.report(self.grazed_lv_mass[SC], "glvmSC")

			# Update variables in lupy
			lupy.grazed_lv_mass[LC] = self.grazed_lv_mass[LC]	 # [Mg/ha]

			self.grazed_lv_cp[LC] = self.grazed_lv_mass[LC] * lupy.NTar_lv[LC] * 6.25	 # [Mg/ha]
			self.grazed_lv_p[LC] = self.grazed_lv_mass[LC] * lupy.PTar_lv[LC]  # [Mg/ha]
			self.grazed_lv_k[LC] = self.grazed_lv_mass[LC] * lupy.KTar_lv[LC]  # [Mg/ha]
			self.grazed_lv_lignin[LC] = self.grazed_lv_mass[LC] * lupy.Leaf_Lignin_Conc[LC]   # [Mg/ha]
			# lupy.report(self.grazed_lv_lignin[SC], "glvlgSC")
			# lupy.report(lupy.Leaf_Lignin_Conc[SC], "lvlgcSC")

		# Add up SC and IC
		if lupy.IntercropModuleOn == 1:
			self.grazed_lv_mass_t = self.grazed_lv_mass[SC] + \
			ifthenelse(lupy.intercropped_plot, self.grazed_lv_mass[IC], 0)	# [Mg/ha]
			self.grazed_lv_cp_t = self.grazed_lv_cp[SC] + \
			ifthenelse(lupy.intercropped_plot, self.grazed_lv_cp[IC], 0)  # [Mg/ha]
			self.grazed_lv_p_t = self.grazed_lv_p[SC] + \
			ifthenelse(lupy.intercropped_plot, self.grazed_lv_p[IC], 0)	 # [Mg/ha]
			self.grazed_lv_k_t = self.grazed_lv_k[SC] + \
			ifthenelse(lupy.intercropped_plot, self.grazed_lv_k[IC], 0)	 # [Mg/ha]
			self.grazed_lv_lignin_t = self.grazed_lv_lignin[SC] + \
			ifthenelse(lupy.intercropped_plot, self.grazed_lv_lignin[IC], 0)  # [Mg/ha]
			self.edW_plus_litter_t = self.edW_plus_litter[SC] + \
			ifthenelse(lupy.intercropped_plot, self.edW_plus_litter[IC], 0)	# [Mg/ha]

		else:
			self.grazed_lv_mass_t = self.grazed_lv_mass[LC]	# [Mg/ha]
			self.grazed_lv_cp_t = self.grazed_lv_cp[LC]	# [Mg/ha]
			self.grazed_lv_p_t = self.grazed_lv_p[LC]  # [Mg/ha]
			self.grazed_lv_k_t = self.grazed_lv_k[LC]  # [Mg/ha]
			self.grazed_lv_lignin_t = self.grazed_lv_lignin[LC]	 # [Mg/ha]
			self.edW_plus_litter_t = self.edW_plus_litter[LC]	# [Mg/ha]
		
		# ------ Fruits and seeds ----------------
		# Storage organs are preferred after leaves, remainder of demand 
		# after deduction of leaves is distributed proportionally to SC / IC

		for LC in range(lupy.IC_rounds):
			# Proportion of fruits / seeds consumed relative to overall edible biomass
			self.grazed_so_frac[LC] = ifthenelse(pcror(self.edW_plus_litter[LC] <= 0, self.total_pasture_demand <= 0), 0,
			max(0, min(1 - self.grazed_lv_frac[LC],
			ifthenelse(self.total_pasture_demand > self.edW_plus_litter[LC], self.edible_so[LC] / self.edW_plus_litter[LC],
			min(self.edible_so[LC] / self.total_pasture_demand,
			max(0, (1 - self.edible_so[LC] / self.edW_plus_litter[LC] - self.grazed_lv_frac[LC])) * self.grazing_selectivity[LC]
			+ self.edible_so[LC] / self.edW_plus_litter[LC]))))) # []			
			lupy.grazed_so_frac[LC] = self.grazed_so_frac[LC]
			# lupy.report(self.grazed_so_frac[SC], "gsof")

			# Grazed fruit / seed biomass for SC and IC
			self.grazed_so_mass[LC] = max(0, ifthenelse(self.edible_CP_so_t <= 0, 0, \
			min(self.edible_so[LC], min(self.edW_plus_litter[LC], \
			self.total_pasture_demand) *  self.grazed_so_frac[LC]\
			* self.edible_CP_so[LC] / self.edible_CP_so_t)))	 # [Mg/ha]

			# Update variables in lupy
			lupy.grazed_so_mass[LC] = self.grazed_so_mass[LC]	 # [Mg/ha]

			self.grazed_so_cp[LC] = self.grazed_so_mass[LC] * lupy.NTar_so[LC] * 6.25	 # [Mg/ha]
			# lupy.NTar_so[LC] * 6.25	 # [Mg/ha]
			self.grazed_so_p[LC] = self.grazed_so_mass[LC] * lupy.PTar_so[LC]  # [Mg/ha]
			# lupy.PTar_so[LC]  # [Mg/ha]
			self.grazed_so_k[LC] = self.grazed_so_mass[LC] * lupy.KTar_so[LC]  # [Mg/ha]
			#lupy.KTar_so[LC]  # [Mg/ha]
			self.grazed_so_lignin[LC] = self.grazed_so_mass[LC] * lupy.Leaf_Lignin_Conc[LC]  # [Mg/ha]; we use the same concentration for leaves and fruits / seeds
			# lupy.Leaf_Lignin_Conc[LC]  # [Mg/ha]; we use the same concentration for leaves and fruits / seeds
		
		if lupy.IntercropModuleOn == 1:
			self.grazed_so_mass_t = self.grazed_so_mass[SC] + \
			ifthenelse(lupy.intercropped_plot, self.grazed_so_mass[IC], 0)	# [Mg/ha]
			self.grazed_so_cp_t = self.grazed_so_cp[SC] + \
			ifthenelse(lupy.intercropped_plot, self.grazed_so_cp[IC], 0)  # [Mg/ha]
			self.grazed_so_p_t = self.grazed_so_p[SC] + \
			ifthenelse(lupy.intercropped_plot, self.grazed_so_p[IC], 0)	 # [Mg/ha]
			self.grazed_so_k_t = self.grazed_so_k[SC] + \
			ifthenelse(lupy.intercropped_plot, self.grazed_so_k[IC], 0)	 # [Mg/ha]
			self.grazed_so_lignin_t = self.grazed_so_lignin[SC] + \
			ifthenelse(lupy.intercropped_plot, self.grazed_so_lignin[IC], 0)  # [Mg/ha]
		else:
			self.grazed_so_mass_t = self.grazed_so_mass[LC]	# [Mg/ha]
			self.grazed_so_cp_t = self.grazed_so_cp[LC]	# [Mg/ha]
			self.grazed_so_p_t = self.grazed_so_p[LC]  # [Mg/ha]
			self.grazed_so_k_t = self.grazed_so_k[LC]  # [Mg/ha]
			self.grazed_so_lignin_t = self.grazed_so_lignin[LC]	# [Mg/ha]

		# ------ Stems ------------------------
		for LC in range(lupy.IC_rounds):
			self.grazed_st_frac[LC] = ifthenelse(pcror(self.edW_plus_litter[LC] <= 0, self.total_pasture_demand <= 0), 0,
			max(0, min(1 - self.grazed_lv_frac[LC] - self.grazed_so_frac[LC],
			ifthenelse(self.total_pasture_demand > self.edW_plus_litter[LC],
			self.edible_st[LC] / self.edW_plus_litter[LC],
			min(self.edible_st[LC] / self.total_pasture_demand,
			max(0, (1 - self.edible_st[LC] / self.edW_plus_litter[LC] - self.grazed_lv_frac[LC] - self.grazed_so_frac[LC]))\
			* self.grazing_selectivity[LC]
			+ self.edible_st[LC] / self.edW_plus_litter[LC])))))	# []
			lupy.grazed_st_frac[LC] = self.grazed_st_frac[LC]
			# lupy.report(self.grazed_st_frac[SC], "gstf")
			
			self.grazed_st_mass[LC] = max(0, ifthenelse(self.edible_CP_st_t <= 0, 0, \
			min(self.edible_st[LC],
			min(self.edW_plus_litter[LC], self.total_pasture_demand)
			* self.grazed_st_frac[LC] * self.edible_CP_st[LC] / self.edible_CP_st_t)))	 # [Mg/ha]
			
			# Update variable in lupy
			lupy.grazed_st_mass[LC] = self.grazed_st_mass[LC]	 # [Mg/ha]

			self.grazed_st_cp[LC] = self.grazed_st_mass[LC] * lupy.NTar_st[LC] * 6.25	 # [Mg/ha]
			self.grazed_st_p[LC] = self.grazed_st_mass[LC] * lupy.PTar_st[LC]  # [Mg/ha]
			self.grazed_st_k[LC] = self.grazed_st_mass[LC] * lupy.KTar_st[LC]  # [Mg/ha]
			self.grazed_st_lignin[LC] = self.grazed_st_mass[LC] * lupy.Stem_Lignin_Conc[LC]  # [Mg/ha]

		if lupy.IntercropModuleOn == 1:
			self.grazed_st_mass_t = self.grazed_st_mass[SC] + \
			ifthenelse(lupy.intercropped_plot, self.grazed_st_mass[IC], 0)	# [Mg/ha]
			self.grazed_st_cp_t = self.grazed_st_cp[SC] + \
			ifthenelse(lupy.intercropped_plot, self.grazed_st_cp[IC], 0)  # [Mg/ha]
			self.grazed_st_p_t = self.grazed_st_p[SC] + \
			ifthenelse(lupy.intercropped_plot, self.grazed_st_p[IC], 0)	 # [Mg/ha]
			self.grazed_st_k_t = self.grazed_st_k[SC] + \
			ifthenelse(lupy.intercropped_plot, self.grazed_st_k[IC], 0)	 # [Mg/ha]
			self.grazed_st_lignin_t = self.grazed_st_lignin[SC] + \
			ifthenelse(lupy.intercropped_plot, self.grazed_st_lignin[IC], 0)  # [Mg/ha]
		else:
			self.grazed_st_mass_t = self.grazed_st_mass[LC]	# [Mg/ha]
			self.grazed_st_cp_t = self.grazed_st_cp[LC]	# [Mg/ha]
			self.grazed_st_p_t = self.grazed_st_p[LC]  # [Mg/ha]
			self.grazed_st_k_t = self.grazed_st_k[LC]  # [Mg/ha]
			self.grazed_st_lignin_t = self.grazed_st_lignin[LC]

		for LC in range(lupy.IC_rounds):
			self.grazed_standing_dead_frac[LC] = ifthenelse(pcror(self.edW_plus_litter[LC] == 0, self.total_pasture_demand == 0), 0,
			max(0, 1 - self.grazed_lv_frac[LC] - self.grazed_so_frac[LC] - self.grazed_st_frac[LC]))
			# Check that grazed biomass fractions adding up to 1
			self.check_grz_frac[LC] = self.grazed_lv_frac[LC] + self.grazed_so_frac[LC] + \
			self.grazed_st_frac[LC] + self.grazed_standing_dead_frac[LC]
			lupy.grazed_standing_dead_frac[LC] = self.grazed_standing_dead_frac[LC]
			# lupy.report(self.grazed_standing_dead_frac[SC], "gstdf")
			# lupy.report(self.check_grz_frac[SC], "checkF")

			self.grazed_standing_dead_DM[LC] = min(lupy.standing_dead_DM[LC],
			max(0, min(self.edW_plus_litter[LC], \
			self.total_pasture_demand) * self.grazed_standing_dead_frac[LC]))	 # [Mg/ha]
			lupy.grazed_standing_dead_DM[LC] = self.grazed_standing_dead_DM[LC]

		# sum up grazed standing litter of both IC species	
		if lupy.IntercropModuleOn == 1:
			self.grazed_standing_dead_DM_t = self.grazed_standing_dead_DM[SC] + \
			ifthenelse(lupy.intercropped_plot, self.grazed_standing_dead_DM[IC], 0)	 # [Mg/ha]
		else:
			self.grazed_standing_dead_DM_t = self.grazed_standing_dead_DM[LC]  # [Mg/ha]	

		# Standing litter quality
		for LC in range(lupy.IC_rounds):	
			self.grazed_standing_dead_cp_t = ifthenelse(lupy.standing_dead_DM_t <= 0, 0,
			self.grazed_standing_dead_DM_t * min(1, max(0, lupy.standing_dead_cp_t / lupy.standing_dead_DM_t)))
			self.grazed_standing_dead_p_t = ifthenelse(lupy.standing_dead_DM_t <= 0, 0,
			self.grazed_standing_dead_DM_t * min(1, max(0, lupy.standing_dead_p_t / lupy.standing_dead_DM_t)))
			self.grazed_standing_dead_k_t = ifthenelse(lupy.standing_dead_DM_t <= 0, 0,
			self.grazed_standing_dead_DM_t * min(1, max(0, lupy.standing_dead_k_t / lupy.standing_dead_DM_t)))
			self.grazed_standing_dead_lignin_t = ifthenelse(lupy.standing_dead_DM_t <= 0, 0,
			self.grazed_standing_dead_DM_t * min(1, max(0, lupy.standing_dead_lignin_t / lupy.standing_dead_DM_t)))

			# Updating standing litter pools in grassland module
			lupy.grazed_standing_dead_DM_t = self.grazed_standing_dead_DM_t
			lupy.grazed_standing_dead_lignin_t = self.grazed_standing_dead_lignin_t
			lupy.grazed_agb[LC] = self.grazed_lv_mass[LC] + \
			self.grazed_so_mass[LC] + self.grazed_st_mass[LC] + self.grazed_standing_dead_DM[LC]

		for LC in range(lupy.IC_rounds):			   
			self.edible_CP_AGB[LC] = self.edible_CP_lv[LC] + \
			self.edible_CP_st[LC] + self.edible_CP_so[LC] + \
			ifthenelse(pcrand(lupy.annual[LC], lupy.veg_per[LC] == False), lupy.standing_dead_cp[LC], 0)

		if lupy.IntercropModuleOn == 1:
			self.edible_CP_AGB_t = self.edible_CP_AGB[SC] + \
			ifthenelse(lupy.intercropped_plot, self.edible_CP_AGB[IC], 0)  # [Mg/ha]
		else:
			self.edible_CP_AGB_t = self.edible_CP_AGB[LC]  # [Mg/ha]
		# lupy.report(self.edible_CP_AGB_t, "edcpa")

		# Update variable in lupy
		lupy.edible_CP_AGB_t = self.edible_CP_AGB_t	 # [Mg/ha]

		# GC== lupy for report template
		lupy.edW_plus_litter_t = self.edW_plus_litter_t	 # [Mg/ha]
		lupy.edW_t = self.edW_t
		# Output needed for MPMAS coupling - do not delete
		# lupy.report(self.edW_plus_litter_t, "edWMAS")
		
		# lupy.grazed_agb_t = self.grazed_lv_mass_t + self.grazed_so_mass_t + self.grazed_st_mass_t + lupy.grazed_standing_dead_DM_t # [Mg/ha]
		self.grazed_agb_t = self.grazed_lv_mass_t + self.grazed_so_mass_t + self.grazed_st_mass_t + lupy.grazed_standing_dead_DM_t # [Mg/ha]
		lupy.grazed_agb_t = self.grazed_agb_t # [Mg/ha]
		lupy.grazed_lv_frac_t = ifthenelse(self.grazed_agb_t <= 0, 0, self.grazed_lv_mass_t / self.grazed_agb_t)  # [] 
		lupy.grazed_st_frac_t = ifthenelse(self.grazed_agb_t <= 0, 0, self.grazed_st_mass_t / self.grazed_agb_t)  # [] 
		lupy.grazed_so_frac_t = ifthenelse(self.grazed_agb_t <= 0, 0, self.grazed_so_mass_t / self.grazed_agb_t)  # [] 
		lupy.grazed_standing_dead_frac_t = ifthenelse(self.grazed_agb_t <= 0, 0, self.grazed_standing_dead_DM_t / self.grazed_agb_t)  # [] 

		# lupy.report(self.grazed_lv_mass_t, "grlv")
		# lupy.report(self.grazed_so_mass_t, "grso")
		# lupy.report(self.grazed_st_mass_t, "grst")
		# lupy.report(lupy.grazed_agb_t, "gragb")

		self.grazed_lv_st_prop = ifthenelse(pcror(self.grazed_lv_mass_t == 0, self.grazed_st_mass_t == 0), 0,\
		self.grazed_lv_mass_t / self.grazed_st_mass_t)
		# lupy.report(self.grazed_lv_st_prop, "grlfst")

		# Factor 1.2 "fodder shortage on one day can be compensated by eating more the next day".
		lupy.grazed_agb_4_livsim = ifthenelse(lupy.grazed_agb_t == 0, 0, min(lupy.grazed_agb_t * 1.2, self.edW_plus_litter_t)) * cellarea() * 0.1  # potential fodder on offer on pixel, conversion from Mg/ha to kg/pixel
		# lupy.grazed_agb_4_livsim = lupy.grazed_agb_t * cellarea() * 0.1	 # conversion from Mg/ha to kg/pixel
		# lupy.report(lupy.grazed_agb_4_livsim, "graliv")

		lupy.grazed_agb_cp_t= self.grazed_lv_cp_t + self.grazed_so_cp_t + self.grazed_st_cp_t + self.grazed_standing_dead_cp_t	# [Mg/ha]
		# lupy.report(lupy.grazed_agb_cp, "gragbcp")
		lupy.grazed_agb_p_t= self.grazed_lv_p_t + self.grazed_so_p_t + self.grazed_st_p_t + self.grazed_standing_dead_p_t	# [Mg/ha]
		lupy.grazed_agb_k_t= self.grazed_lv_k_t + self.grazed_so_k_t + self.grazed_st_k_t + self.grazed_standing_dead_k_t	# [Mg/ha]
		lupy.grazed_agb_lignin_t= self.grazed_lv_lignin_t + self.grazed_so_lignin_t + self.grazed_st_lignin_t + self.grazed_standing_dead_lignin_t	# [Mg/ha]
		# lupy.report(lupy.grazed_agb_lignin_t, "grablgt")
		# lupy.report(self.grazed_lv_lignin_t, "grlvlgt")
		# lupy.report(self.grazed_st_lignin_t, "grstlgt")
		# lupy.report(self.grazed_so_lignin_t, "grsolgt")
		# lupy.report(self.grazed_standing_dead_lignin_t, "grsdlgt")

		# Calculate concentrations in AGB
		lupy.grazed_agb_cp_conc = ifthenelse(lupy.grazed_agb_t <= 0, 0, lupy.grazed_agb_cp_t / lupy.grazed_agb_t)	 # [kg/kg] later converted to g/kg for LIVSIM (in livsim_extended)
		# lupy.report(lupy.grazed_agb_cp_conc, "agb_cgC")
		lupy.grazed_agb_p_conc = ifthenelse(lupy.grazed_agb_t <= 0, 0, lupy.grazed_agb_p_t / lupy.grazed_agb_t)	 # [kg/kg]
		# lupy.report(lupy.grazed_agb_p_conc, "agb_pC")
		lupy.grazed_agb_k_conc = ifthenelse(lupy.grazed_agb_t <= 0, 0, lupy.grazed_agb_k_t / lupy.grazed_agb_t)	 # [kg/kg]
		# lupy.report(lupy.grazed_agb_k_conc, "agb_kC")
		lupy.grazed_agb_lignin_conc = ifthenelse(lupy.grazed_agb_t <= 0, 0, lupy.grazed_agb_lignin_t / lupy.grazed_agb_t)	 # [kg/kg]
		# lupy.report(lupy.grazed_agb_lignin_conc, "agb_lg")
		
		check1_ = self.total_pasture_demand - (self.grazed_lv_mass_t + self.grazed_so_mass_t + self.grazed_st_mass_t + lupy.grazed_standing_dead_DM_t)
		# lupy.report(check1_, "ch1ck")

	def PaddockSelection(self, lupy, LC):
		# Herd-specific, includes managed grazing by priorities (MPMAS) \
		# and free ranging (selection by highest AGB_CP)
		# Edible overall CP in AGB is the basis for decisions on paddock selection

		# Time steps for LiVsim coupling (day 28 of month)
		start_year = 1999
		self.currentTimeStep = lupy.currentTimeStep()
		doy_time_delta = dt.timedelta(days=((self.currentTimeStep - 1) % 365))
		curr_date = dt.date(start_year, 1, 1) + doy_time_delta
		self.curr_month = curr_date.month
		self.curr_day = curr_date.day
		self.curr_year = curr_date.year
		print("CUR_TIME_STEP: " + str(self.currentTimeStep))
		print("TIME_DELTA: " + str(doy_time_delta))
		print("CUR_DATE: " + str(curr_date))
		#print("DAY " + str(self.curr_day))
		#print("MONTH " + str(self.curr_month))
		#print("YEAR " + str(self.curr_year)) 
		
		if lupy.LivsimExchangeDay == True:
			self.grazing_priority_by_herd = {}
		
		
		for herd_id in lupy.herd_ids:
			# Get highest value (lowest priority) from each herd's priority map
			self.grazing_priority_by_herd[herd_id] = lupy.grazing_priority_by_herd[herd_id]
			# lupy.report(self.grazing_priority_by_herd[herd_id], "_" + herd_id + "grr")

			self.lowest_priority_for_grazing[herd_id] = mapmaximum(self.grazing_priority_by_herd[herd_id])	# non-spatial dimensionless
			# lupy.report(self.lowest_priority_for_grazing[herd_id], herd_id + "lpr")

		SC = 0
		IC = 1
			
		# lupy.report(self.edW, "edW")
		for LC in range(lupy.IC_rounds):
			for herd_id in lupy.herd_ids:
				# Conditions for depletion: Lignin too high or CP too low or edible biomass too low
				self.eligible_paddocks[herd_id] = maptotal(scalar(self.highest_priority_for_grazing[herd_id]))
				# lupy.report(self.eligible_paddocks[herd_id], herd_id + "eli")
				if self.eligible_paddocks[herd_id] > 1 and mapmaximum(self.max_edw_t[herd_id]) > self.depl_thresh_edw1:
					depl_thresh_agb_cp = scalar(0.05)      # grazed CP concentration
					depl_thresh_lig = scalar(0.08)         # grazed lignin concentration
					# depl_thresh_edw = max(scalar(0.2), 2.5 * self.total_pasture_demand) # min. 0.2 Mg/ha 
					depl_thresh_edw = max(scalar(0.5), 2.5 * self.total_pasture_demand) # min. 0.5 Mg/ha for SustainSahel

				elif mapmaximum(self.max_edw_t[herd_id]) > scalar(0.1):
					depl_thresh_agb_cp = scalar(0)
					depl_thresh_lig = scalar(1)
					# depl_thresh_edw = scalar(0.05)
					depl_thresh_edw = scalar(0.1)

				else:
					depl_thresh_agb_cp = scalar(0)
					depl_thresh_lig = scalar(1)
					depl_thresh_edw = scalar(0.05)

				if self.curr_day == 1:
					self.pasture_depleted[LC] =	 lupy.RainMap * 0
				else:
					self.pasture_depleted[LC] = ifthenelse(pcrand(self.grazed_paddock_by_herd[herd_id],\
					lupy.grazed_agb_lignin_conc > depl_thresh_lig), scalar(1), self.pasture_depleted[LC])

					self.pasture_depleted[LC] = ifthenelse(pcrand(self.grazed_paddock_by_herd[herd_id],\
					lupy.grazed_agb_cp_conc < depl_thresh_agb_cp), scalar(1), self.pasture_depleted[LC])

					# Additional condition: Feed quantity. There should be pasture + std litter for 2 days on the pixel, so that the herd moves on in time
					self.pasture_depleted[LC] = ifthenelse(pcrand(self.grazed_paddock_by_herd[herd_id],\
					ifthenelse(depl_thresh_edw == self.depl_thresh_edw1, self.edW[LC], self.edW_plus_litter_t) <= depl_thresh_edw), scalar(1), self.pasture_depleted[LC])
					
		# Both SC and IC have to be depleted for the herd to move on
		if lupy.IntercropModuleOn == 1:
			self.depleted_sum_t = self.pasture_depleted[SC] + \
			ifthenelse(lupy.intercropped_plot, self.pasture_depleted[IC], 0)
			self.pasture_depleted_t = boolean(ifthenelse(self.depleted_sum_t >= 1, nominal(1), 0))
		else:
			self.pasture_depleted_t = boolean(self.pasture_depleted[LC])
		# lupy.report(self.pasture_depleted_t, "pasdep")
		for herd_id in lupy.herd_ids:
			# Priority is set to lowest level (= highest index) after pasture depletion, \
			# i.e. every pixel will be grazed only once per MPMAS round
			# Additional safety: If all pixels are depleted we reduce depletion thresholds and downgrade priority once edCPagb becomes zero.
			# Then a second depletion round can start
			self.grazing_priority_by_herd[herd_id] = ifthenelse(pcror(self.pasture_depleted_t, \
			self.edible_CP_AGB_t + ifthenelse(self.eligible_paddocks[herd_id] <= 1, lupy.standing_dead_cp_t, 0) == 0),\
			scalar(self.lowest_priority_for_grazing[herd_id]) + 1, \
			scalar(self.grazing_priority_by_herd[herd_id]))
			# lupy.report(ordinal(self.grazing_priority_by_herd[herd_id]), "_" + herd_id + "grp")

			# Augment zeros so that they are not highest priority 
			self.exclude_zeros[herd_id] = ifthenelse(self.grazing_priority_by_herd[herd_id] == 0, \
			mapmaximum(self.grazing_priority_by_herd[herd_id]) + 1, \
			self.grazing_priority_by_herd[herd_id])
			# lupy.report((self.exclude_zeros[herd_id]), "_" + herd_id + "exz")
			
			# Boolean map per herd with all pixels of highest priority (can be > 1)
			self.highest_priority_for_grazing[herd_id] = \
			ifthenelse(self.exclude_zeros[herd_id] == \
			mapminimum(self.exclude_zeros[herd_id]), \
			boolean(1), boolean(0))
			# lupy.report(ordinal(self.highest_priority_for_grazing[herd_id]), herd_id + "hipr")

			# Identify highest ed_cp_agb value per area and assign this value to the entire area
			# This is how PCR identifies a maximum; the next equation will identify the very spot holding the highest value
			# self.max_ed_cp_agb[herd_id] = areamaximum(self.edible_CP_AGB_t, self.highest_priority_for_grazing[herd_id])
			self.max_ed_cp_agb[herd_id] = areamaximum(self.edible_CP_AGB_t + ifthenelse(pcror(self.eligible_paddocks[herd_id] <= 1, self.edible_CP_AGB_t == 0), lupy.standing_dead_cp_t, 0),\
			self.highest_priority_for_grazing[herd_id])
			# lupy.report(self.max_ed_cp_agb[herd_id], herd_id + "mecp")
			self.max_ed_cp_agb[herd_id] = ifthenelse(self.highest_priority_for_grazing[herd_id], self.max_ed_cp_agb[herd_id], 0)

			# Identify all cells of highest priority that have highest ed_cp_agb (in most cases this will be only one)
			# Match max_ed_cp_agb with the highest edible_CP_AGB
			self.hi_pri_max_cps[herd_id] = ifthenelse(self.highest_priority_for_grazing[herd_id], \
			ifthenelse((self.edible_CP_AGB_t + ifthenelse(self.edible_CP_AGB_t == 0, lupy.standing_dead_cp_t, 0)) == self.max_ed_cp_agb[herd_id], self.max_ed_cp_agb[herd_id], 0), 0)
			# lupy.report(self.hi_pri_max_cps[herd_id], herd_id + "prcp")
			
			# Select one cell if there are several with same hi_pri_max_cp[herd_id] value
			self.hi_pri_max_cp_bool[herd_id] = boolean(ifthenelse(self.hi_pri_max_cps[herd_id] > 0, nominal(1), 0))
			# lupy.report(self.hi_pri_max_cp_bool[herd_id],	 herd_id + "hipm") 
			
			self.unique_hi_pri_max_cp[herd_id] = uniqueid(self.hi_pri_max_cp_bool[herd_id])
			# lupy.report(self.unique_hi_pri_max_cp[herd_id], herd_id + "uhpr")
			
			self.hi_pri_max_cp[herd_id] = boolean(ifthenelse(self.unique_hi_pri_max_cp[herd_id] == 1, nominal(1), 0))  # + lupy.RainMap * 0
			# lupy.report(self.hi_pri_max_cp[herd_id], herd_id + "best")

			# if a pixel is depleted and it is the grazed one --> move herd 
			self.move_herd[herd_id] = ifthenelse \
			(pcrand(self.pasture_depleted_t, \
			self.grazed_paddock_by_herd[herd_id]), \
			scalar(1), 0)
			# lupy.report(self.move_herd[herd_id], "_" + herd_id + "mv")
				
			# Herds on depleted pixels move on (NOT: all herds)
			if maptotal(self.move_herd[herd_id]) > 0:
				# self.grazed_paddock_by_herd[herd_id] = self.hi_pri_max_cp[herd_id]
				# We move only, if there is still another undepleted pixel available
				if self.eligible_paddocks[herd_id] > 1:
					self.grazed_paddock_by_herd[herd_id] = self.hi_pri_max_cp[herd_id]
					print("DEBUG MSG: Moving herd " + herd_id)
				else:
					self.grazed_paddock_by_herd[herd_id] = self.grazed_paddock_by_herd[herd_id]
					print("DEBUG MSG: Not moving herd due to lack of paddocks" + herd_id)
				
			# lupy.report(self.grazed_paddock_by_herd[herd_id], "_" + herd_id + "pdk")
			# lupy.report(self.grazed_paddock_by_herd[herd_id], herd_id + "pd" + str(self.curr_month))

		# BWi: We need to find a better way to communicate variables like grazed_paddock_by_herd
		# with other components that need them; right now we're going to patch it through
		# via lucia.py
			lupy.grazed_paddock_by_herd[herd_id] = self.grazed_paddock_by_herd[herd_id]
			# lupy.report(lupy.grazed_paddock_by_herd[herd_id], herd_id + "paluk")
			self.grazing_freq_by_herd[herd_id] = ifthenelse(self.grazed_paddock_by_herd[herd_id], scalar(1), 0)
			# lupy.report(self.grazing_freq_by_herd[herd_id], "_" + herd_id + "gf")
			self.grazing_freq_by_herd_cum[herd_id] = self.grazing_freq_by_herd_cum[herd_id] + self.grazing_freq_by_herd[herd_id]
			# lupy.report(self.grazing_freq_by_herd_cum[herd_id], "_" + herd_id + "gfc")

			self.max_edw_t[herd_id] = areamaximum(ifthenelse(pcror(self.eligible_paddocks[herd_id] <= 1, self.edW_t == 0), self.edW_plus_litter_t, self.edW_t), self.highest_priority_for_grazing[herd_id])
			self.max_edw_t[herd_id] = ifthenelse(self.highest_priority_for_grazing[herd_id], self.max_edw_t[herd_id], 0)
			# lupy.report(self.max_edw_t[herd_id], herd_id + "medw")

			if self.curr_day == 28:
				# convert to text file 
				self.grfr = pcr2numpy(self.grazing_freq_by_herd_cum[herd_id], -1)
				# write to disk incl herd id and month in file name
				# np.savetxt(str(herd_id) + "_cum_grazed_monthly_ts" + str(lupy.currentTimeStep()) + ".csv", self.grfr, fmt='%1.4f')
				# reset grazing frequency for next month 
				# self.grazing_freq_by_herd_cum[herd_id] = 0
				
				# The following outputs refer only to day 28 of a month, before transfer to MPMAS
				# Note that values may be smaller if several herds graze the same area
				# Edible CP of AGB on the pixel where the herd is currently grazing
				self.edible_CP_AGB_padd_ha[herd_id] = ifthenelse(self.grazed_paddock_by_herd[herd_id], self.edible_CP_AGB_t, 0) # [Mg/ha]
				# lupy.report(self.edible_CP_AGB_padd_ha[herd_id], herd_id + "ecph")
				
				self.avagbcp_padd_ha = pcr2numpy(self.edible_CP_AGB_padd_ha[herd_id], -1)
				# np.savetxt(str(herd_id) + "_avagbcp_padd_ha_monthly_ts" + str(lupy.currentTimeStep()) + ".csv", self.avagbcp_padd_ha, fmt='%1.4f')
				# np.savetxt(str(herd_id) + "_avagbcp_padd_ha_m" + str(self.curr_month) + "_y" + str(self.curr_year) + ".csv", self.avagbcp_padd_ha, fmt='%1.4f')
		
				self.edible_CP_AGB_padd_abs[herd_id] = self.edible_CP_AGB_padd_ha[herd_id] * lupy.pixelsize / 10000. # [Mg/pixel]
				# lupy.report(self.edible_CP_AGB_padd_abs[herd_id], herd_id + "ecpa")
				self.avagbcp_padd_abs = pcr2numpy(self.edible_CP_AGB_padd_ha[herd_id], -1)
				# np.savetxt(str(herd_id) + "_avagbcp_padd_abs_monthly_ts" + str(lupy.currentTimeStep()) + ".csv", self.avagbcp_padd_abs, fmt='%1.4f')
				
				# Identify highest priority pixels
				self.area_mangraz[herd_id] = ifthenelse(self.highest_priority_for_grazing[herd_id], boolean(1), boolean(0))
				# lupy.report(self.area_mangraz[herd_id], herd_id + "m")
				
				# Assign absolute edible AGB CP to these pixels
				self.ed_cp_agb_mangraz_abs[herd_id] = ifthenelse(self.area_mangraz[herd_id], self.edible_CP_AGB_t * lupy.pixelsize / 10000., 0) # [Mg / pixel]
				# lupy.report(self.ed_cp_agb_mangraz_abs[herd_id], herd_id + "ecma")
				
				# Sum up absolute edible AGB CP of current managed grazing area
				self.edible_CP_AGB_mangraz_abs_tot[herd_id] = maptotal(self.ed_cp_agb_mangraz_abs[herd_id])	 # [Mg/managed grazing area]
				# lupy.report(self.edible_CP_AGB_mangraz_abs_tot[herd_id], herd_id + "ecmt")
				
				# Convert to txt file and save to csv
				self.avagbcp_man_abs = pcr2numpy(self.edible_CP_AGB_mangraz_abs_tot[herd_id], -1)
				# np.savetxt(str(herd_id) + "_avagbcp_man_abs_monthly_ts" + str(lupy.currentTimeStep()) + ".csv", self.avagbcp_man_abs, fmt='%1.4f')
				# calculate area of managed grazing paddocks
				self.mangraz_areas[herd_id] = areaarea(self.area_mangraz[herd_id])
				# lupy.report(self.mangraz_areas[herd_id], herd_id + "arm")
		
		# --> selecting the boolean area may be needed
				
				# Calculate ed_CP_AGB per ha basis for managed grazing pixels 
				self.edible_CP_AGB_mangraz_ha[herd_id] = self.edible_CP_AGB_mangraz_abs_tot[herd_id] / self.mangraz_areas[herd_id] # [Mg/ha]
				# lupy.report(self.edible_CP_AGB_mangraz_ha[herd_id], herd_id + "ecmh")
				
				self.avagbcp_man_ha = pcr2numpy(self.edible_CP_AGB_mangraz_ha[herd_id], -1)
				# np.savetxt(str(herd_id) + "_avagbcp_man_ha_monthly_ts" + str(lupy.currentTimeStep()) + ".csv", self.avagbcp_man_ha, fmt='%1.4f')
			   
				# Sum up ed_CP_agb for all pixels per herd under free grazing
				self.area_freegraz[herd_id] = boolean(ifthenelse(self.grazing_priority_by_herd[herd_id] > 0, nominal(1), 0))
				# lupy.report(self.area_freegraz[herd_id], herd_id + "f")
				
				self.ed_cp_agb_freegraz_abs[herd_id] = ifthenelse(self.area_freegraz[herd_id], self.edible_CP_AGB_t * lupy.pixelsize / 10000., 0) # [Mg / pixel]
				# lupy.report(self.ed_cp_agb_freegraz_abs[herd_id], herd_id + "ecfa")
				self.edible_CP_AGB_freegraz_abs_tot[herd_id] = maptotal(self.ed_cp_agb_freegraz_abs[herd_id])  # [Mg/managed grazing area]
				# lupy.report(self.edible_CP_AGB_freegraz_abs_tot[herd_id], herd_id + "ecft")
				
				self.avagbcp_free_abs = pcr2numpy(self.edible_CP_AGB_freegraz_abs_tot[herd_id], -1)
				# np.savetxt(str(herd_id) + "_avagbcp_free_abs_monthly_ts" + str(lupy.currentTimeStep()) + ".csv", self.avagbcp_free_abs, fmt='%1.4f')
				
				self.freegraz_areas[herd_id] = areaarea(self.area_freegraz[herd_id])
				# lupy.report(self.freegraz_areas[herd_id], herd_id + "arf")

		# --> selecting the boolean area may be needed
				self.edible_CP_AGB_freegraz_ha[herd_id] = self.edible_CP_AGB_freegraz_abs_tot[herd_id] / self.freegraz_areas[herd_id] # [Mg/ha]
				# lupy.report(self.edible_CP_AGB_freegraz_ha[herd_id], herd_id + "ecfh")

				self.avagbcp_free_ha = pcr2numpy(self.edible_CP_AGB_freegraz_ha[herd_id], -1)
				# np.savetxt(str(herd_id) + "_avagbcp_free_ha_monthly_ts" + str(lupy.currentTimeStep()) + ".csv", self.avagbcp_free_ha, fmt='%1.4f')

		for herd_id in lupy.herd_ids:
			self.av_reserves_managed_grz_site[herd_id] = {}
			self.av_reserves_free_grz_site[herd_id] = {}
			self.av_reserves_managed_grz_site_map[herd_id] = {}
			self.av_reserves_free_grz_site_map[herd_id] = {}
			self.avwrsv_mngd[herd_id] = {}
			self.avwrsv_free[herd_id] = {}
			self.av_reserves_managed_grz_site_tp[herd_id] = {}
			self.av_reserves_free_grz_site_tp[herd_id] = {}
			self.av_reserves_managed_grz_site_tp_tot_[herd_id] = {}
			self.av_reserves_free_grz_site_tp_tot[herd_id] = {}
			self.avwrsv_managed_tot[herd_id] = {}
			self.avwrsv_free_tot[herd_id] = {}
			self.rel_av_reserves_managed_grz_site[herd_id] = {}
			self.rel_av_reserves_managed_grz_site_map[herd_id] = {}
			self.rel_av_reserves_free_grz_site_map[herd_id] = {}
			self.relavwrsv_mngd[herd_id] = {}
			self.relavwrsv_free[herd_id] = {}
			self.rel_av_reserves_managed_grz_site_tp[herd_id] = {}
			self.rel_av_reserves_free_grz_site_tp[herd_id] = {}
			self.rel_av_reserves_managed_grz_site_tp_tot[herd_id] = {}
			self.rel_av_reserves_free_grz_site_tp_tot[herd_id] = {}
			self.rel_avwrsv_managed_tot[herd_id] = {}
			self.rel_avwrsv_free_tot[herd_id] = {}
			self.rel_av_reserves_free_grz_site[herd_id] = {}
			self.free_grz_regrowth_site[herd_id] = {}
			self.av_regrowth_free_grz_site[herd_id] = {}
			self.av_regrowth_free_grz_site_map[herd_id] = {}
			self.avregro_free[herd_id] = {}
			self.av_regrowth_free_grz_site_tp[herd_id] = {}
			self.av_regrowth_free_grz_site_tp_tot[herd_id] = {}
			self.avregro_free_tot[herd_id] = {}
			self.avwrsv_managed_single[herd_id] = {}
			self.avwrsv_free_single[herd_id] = {}
			self.rel_avwrsv_managed_single[herd_id] = {}
			self.rel_avwrsv_free_single[herd_id] = {}
			self.avregro_free_single[herd_id] = {}
			
			for LC in range(lupy.IC_rounds):
				self.av_reserves_managed_grz_site[herd_id][LC] = areaaverage(lupy.Wreserves[LC], self.highest_priority_for_grazing[herd_id])
				# lupy.report(self.av_reserves_managed_grz_site[herd_id][LC], "tc" + herd_id + lc_string(LC))
				
				# Average reserves for total 'seasonal' grazing area
				self.free_grz_site[herd_id] = ifthenelse(self.grazing_priority_by_herd[herd_id] >= 1, boolean(1), boolean(0))
				self.av_reserves_free_grz_site[herd_id][LC] = areaaverage(lupy.Wreserves[LC], self.free_grz_site[herd_id])
				
				# Average reserves, same value for grazed areas
				self.av_reserves_managed_grz_site_map[herd_id][LC] = ifthenelse(self.highest_priority_for_grazing[herd_id], self.av_reserves_managed_grz_site[herd_id][LC], 0)
				self.av_reserves_free_grz_site_map[herd_id][LC] = ifthenelse(self.free_grz_site[herd_id], self.av_reserves_free_grz_site[herd_id][LC], 0)
				self.avwrsv_mngd[herd_id][LC] = pcr2numpy(self.av_reserves_managed_grz_site_map[herd_id][LC], -1)
				self.avwrsv_free[herd_id][LC] = pcr2numpy(self.av_reserves_free_grz_site_map[herd_id][LC], -1)
				
				# Map csv output
				# np.savetxt(str(herd_id) + "_avwrsv_mngd_sc" + str(self.curr_year) + "_" + str(self.curr_month) + ".csv", self.avwrsv_mngd[LC], fmt='%1.4f')
				# np.savetxt(str(herd_id) + "_avwrsv_free_sc" + str(self.curr_year) + "_" + str(self.curr_month) + ".csv", self.avwrsv_free[LC], fmt='%1.4f')
				# if LC == IC:
					# np.savetxt(str(herd_id) + "_avwrsv_mngd_ic" + str(self.curr_year) + "_" + str(self.curr_month) + ".csv", self.avwrsv_mngd[IC], fmt='%1.4f')
					# np.savetxt(str(herd_id) + "_avwrsv_free_ic" + str(self.curr_year) + "_" + str(self.curr_month) + ".csv", avwrsv_free[IC], fmt='%1.4f')

				# Get reserves value for unique pixel within grazing area, which is = grazed pixel!
				self.av_reserves_managed_grz_site_tp[herd_id][LC] = ifthenelse(self.grazed_paddock_by_herd[herd_id], self.av_reserves_managed_grz_site[herd_id][LC], 0)
				self.av_reserves_free_grz_site_tp[herd_id][LC] = ifthenelse(self.grazed_paddock_by_herd[herd_id], self.av_reserves_free_grz_site[herd_id][LC], 0)
				
				# Produce full map with same reserve value from unique pixel
				self.av_reserves_managed_grz_site_tp_tot_[herd_id][LC] = maptotal(self.av_reserves_managed_grz_site_tp[herd_id][LC])
				self.av_reserves_free_grz_site_tp_tot[herd_id][LC] = maptotal(self.av_reserves_free_grz_site_tp[herd_id][LC])
				
				# Produce map array from map where all pixels have the same reserve value
				self.avwrsv_managed_tot[herd_id][LC] = pcr2numpy(self.av_reserves_free_grz_site_tp_tot[herd_id][LC], -1)
				self.avwrsv_free_tot[herd_id][LC] = pcr2numpy(self.av_reserves_free_grz_site_tp_tot[herd_id][LC], -1)
				
				# Average reserves relative to max reserves for managed grazing area within 'seasonal' grazing area, according to MPMAS decision
				self.rel_av_reserves_managed_grz_site[herd_id][LC] = areaaverage(lupy.Wreserves_rel_status[LC], self.highest_priority_for_grazing[herd_id])
				
				# Average reserves relative to max reserves for total 'seasonal' grazing area (also MPMAS decision?)
				self.rel_av_reserves_free_grz_site[herd_id][LC] = areaaverage(lupy.Wreserves_rel_status[LC], self.free_grz_site[herd_id])
				
				# Relative reserves, same value for grazed areas
				self.rel_av_reserves_managed_grz_site_map[herd_id][LC] = ifthenelse(self.highest_priority_for_grazing[herd_id], self.rel_av_reserves_managed_grz_site[herd_id][LC], 0)
				self.rel_av_reserves_free_grz_site_map[herd_id][LC] = ifthenelse(self.free_grz_site[herd_id], self.rel_av_reserves_free_grz_site[herd_id][LC], 0)
				self.relavwrsv_mngd[herd_id][LC] = pcr2numpy(self.rel_av_reserves_managed_grz_site_map[herd_id][LC], -1)
				self.relavwrsv_free[herd_id][LC] = pcr2numpy(self.rel_av_reserves_free_grz_site_map[herd_id][LC], -1)
				
				# Map csv output
				# np.savetxt(str(herd_id) + "_relavwrsv_mngd_sc" + str(self.curr_year) + "_" + str(self.curr_month) + ".csv", self.relavwrsv_mngd[herd_id][LC], fmt='%1.4f')
				# np.savetxt(str(herd_id) + "_relavwrsv_free_sc" + str(self.curr_year) + "_" + str(self.curr_month) + ".csv", self.relavwrsv_free[herd_id][LC], fmt='%1.4f')
				# if LC == IC:
					# np.savetxt(str(herd_id) + "_relavwrsv_mngd_ic" + str(self.curr_year) + "_" + str(self.curr_month) + ".csv", self.relavwrsv_mngd[herd_id][IC], fmt='%1.4f')
					# np.savetxt(str(herd_id) + "_relavwrsv_free_ic" + str(self.curr_year) + "_" + str(self.curr_month) + ".csv", self.relavwrsv_free[herd_id][IC], fmt='%1.4f')

				# Get reserves value for unique pixel within grazing area, which is = grazed pixel!
				self.rel_av_reserves_managed_grz_site_tp[herd_id][LC] = ifthenelse(self.grazed_paddock_by_herd[herd_id], self.rel_av_reserves_managed_grz_site[herd_id][LC], 0)
				self.rel_av_reserves_free_grz_site_tp[herd_id][LC] = ifthenelse(self.grazed_paddock_by_herd[herd_id], self.rel_av_reserves_free_grz_site[herd_id][LC], 0)
				
				# Produce whole map with same reserve value from unique pixel
				self.rel_av_reserves_managed_grz_site_tp_tot[herd_id][LC] = maptotal(self.rel_av_reserves_managed_grz_site_tp[herd_id][LC])
				self.rel_av_reserves_free_grz_site_tp_tot[herd_id][LC] = maptotal(self.rel_av_reserves_free_grz_site_tp[herd_id][LC])
				
				# Produce map array from map where all pixels have the same reserve value
				self.rel_avwrsv_managed_tot[herd_id][LC] = pcr2numpy(self.rel_av_reserves_managed_grz_site_tp_tot[herd_id][LC], -1)
				self.rel_avwrsv_free_tot[herd_id][LC] = pcr2numpy(self.rel_av_reserves_free_grz_site_tp_tot[herd_id][LC], -1)
				
				# Cumlative AGB regrowth after grazing as average of grazed pixels within free ranging area - updated every month
				self.is_regrowing[LC] = boolean(ifthenelse(self.curr_day == 1, nominal(0), ifthenelse(pcror(self.is_regrowing[LC], lupy.grazed_agb[LC] > 0), nominal(1), 0)))
				self.agb_regrowth[LC] = ifthenelse(self.is_regrowing[LC], lupy.dWnlv[LC] + lupy.dWnst[LC] + lupy.dWnso[LC], 0)
				self.agb_regrowth_cum[LC] = ifthenelse(self.curr_day == 1, 0, self.agb_regrowth_cum[LC] + self.agb_regrowth[LC]) 
				

				self.free_grz_regrowth_site[herd_id][LC] = ifthenelse(pcrand(self.free_grz_site[herd_id], self.is_regrowing[LC]), boolean(1), boolean(0))
				self.av_regrowth_free_grz_site[herd_id][LC] = areaaverage(self.agb_regrowth_cum[LC], self.free_grz_regrowth_site[herd_id][LC])
				
				# Regrowth, same value for grazed areas
				self.av_regrowth_free_grz_site_map[herd_id][LC] = ifthenelse(self.free_grz_regrowth_site[herd_id][LC], self.av_regrowth_free_grz_site[herd_id][LC], 0)
				self.avregro_free[herd_id][LC] = pcr2numpy(self.av_regrowth_free_grz_site_map[herd_id][LC], -1)
				
				# Map csv outputs
				# np.savetxt(str(herd_id) + "_avregro_free_sc" + str(self.curr_year) + "_" + str(self.curr_month) + ".csv", self.avregro_free[herd_id][LC], fmt='%1.4f')
				# if LC == IC:
					# np.savetxt(str(herd_id) + "_avregro_free_ic" + str(self.curr_year) + "_" + str(self.curr_month) + ".csv", self.avregro_free[herd_id][IC], fmt='%1.4f')
				
				# Get regrowth value for unique pixel within grazing area, which is = grazed pixel!
				self.av_regrowth_free_grz_site_tp[herd_id][LC] = ifthenelse(uniqueid(self.free_grz_regrowth_site[herd_id][LC]) == 1, self.av_regrowth_free_grz_site[herd_id][LC], 0)
				
				# Produce whole map with same regrowth value from unique pixel
				self.av_regrowth_free_grz_site_tp_tot[herd_id][LC] = maptotal(self.av_regrowth_free_grz_site_tp[herd_id][LC])
				
				# Produce map array from map where all pixels have the same regrowth value
				self.avregro_free_tot[herd_id][LC] = pcr2numpy(self.av_regrowth_free_grz_site_tp_tot[herd_id][LC], -1)
				
				# Timeseries csv outputs - column 1 = year (starting from 1), column 2 = month, column 3 = value
				if self.curr_month == 1 and self.curr_year == 1999:	   
					self.avwrsv_managed_single[herd_id][LC] = np.array([[self.curr_year - 1998, self.curr_month, self.avwrsv_managed_tot[herd_id][LC].item((0, 0))]])
					self.avwrsv_free_single[herd_id][LC] = np.array([[self.curr_year - 1998, self.curr_month, self.avwrsv_free_tot[herd_id][LC].item((0, 0))]])
					
					# Relative reserves
					self.rel_avwrsv_managed_single[herd_id][LC] = np.array([[self.curr_year - 1998, self.curr_month, self.rel_avwrsv_managed_tot[herd_id][LC].item((0, 0))]])
					self.rel_avwrsv_free_single[herd_id][LC] = np.array([[self.curr_year - 1998, self.curr_month, self.rel_avwrsv_free_tot[herd_id][LC].item((0, 0))]])
					
					# Regrowth
					self.avregro_free_single[herd_id][LC] = np.array([[self.curr_year - 1998, self.curr_month, self.avregro_free_tot[herd_id][LC].item((0, 0))]])

	# #===========================================================================
	# def dynamicICLoopInner2(self, lupy, LC):
	#	  # first entry point, called during lupy.dynamic
	#	  # LC contains the current index in the lupy.IC_rounds for loop
	#			  print("now in herd_movement, dynamic section, second IC loop")
	#===========================================================================

	def update_body_weight_by_herd(self, body_weight_by_herd):
		self.body_weight_by_herd = body_weight_by_herd

