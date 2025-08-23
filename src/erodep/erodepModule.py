#!/usr/bin/python2.7
# -*- coding: utf-8 -*-

# preamble to allow importing of modules relative to base folder
import os, sys, inspect
currentdir = os.path.dirname(os.path.abspath(inspect.getfile(inspect.currentframe())))
basedir = os.path.dirname(os.path.dirname(currentdir))
sys.path.insert(0,basedir) 

from src.lupy import initial_ic_part as IC_Initial

from pcraster import pcraster, Scalar, scalar, report, ifthenelse, atan, boolean,\
					lookupscalar, upstream, pcrand, sqrt, pcror, timeinputscalar,\
					exp, maptotal, areaaverage, sin, accucapacityflux, log10,\
					accucapacitystate, accuflux, slopelength, min, max,\
					accufractionstate, accufractionflux, nominal

		# Erodep Module version 2.0. (July 2023, adaptation to new variable denomination)
		################################################################################################################################################
		# ---------------------------------------------------------------------------------------------------------------------------------------------#
		# ------------------------------- Erodep Module for LUCIA  ------------------------------------------------------------------------------------# 
		# -----------------------  Based on concepts (and developed by): ------------------------------------------------------------------------------#
		# - Stream power induced sheet erosion (Lippe et al. 1014, Catena 120, 134-148; Hairsine and Rose 1992. Water Resources Research 28, 237-243) -#
		# - Raindrop detachment from both free-fall and canopy trough-fall (LISEM and adapted by Lui et al. (2019) Catena 172, 345-355) ---------------#
		#------------------------------------ Concepts adapted and implemented by: --------------------------------------------------------------------#
		#------------------- Georg Cadisch, Hans-Ruthenberg-Insitute, University of Hohenheim ---------------------------------------------------------#
		#--------------------------------Contains added routines for: ---------------------------------------------------------------------------------#
		# - Cumulative Manning function along the slope to account for land use diversity (mosaic landscapes) -----------------------------------------#								   
		# - Pedotransfer function for erosivity based on texture and SOM ------------------------------------------------------------------------------#
		# - Simplified and selectable degree of re-entrainment as proportion of deposition and flow velocity ------------------------------------------#								   
		# - Routines for soil C, N, P, K transport in landscape and changes in soil and litter fractions ----------------------------------------------#								   
		# - Stream mapping and stream sediment functions by diverting part of the sediment load into river/streams	-----------------------------------#
		################################################################################################################################################

class Erodep:

	def __init__(self):
		# whatever class initialization code you need goes here
		
		IC_Initial.readListInitialisation(self)

		# add initialization of additional variables here...

	def erodepInitial(self, lupy):

		# ------------- GUI USER INPUT ----------------------------------------------------------
		self.slope_length_min = scalar(10000)				   # [m] Minimum slope lenght before a stream is formed, default = 10000 to avoid streams (SURUMER landscape 300m), range 10-1000000
		self.stream_id = scalar(0.5)						   # [] runoff fraction which is not entering stream (default 0.5), range 0-1
		self.phi_dep_rate = scalar(0.053)					   # [m s-1] average sediment depositabolity, Average of Beuselinck et al. (1999), Misra and Rose (1996), Yu et al. (1999)
		self.sand_dep_rate = scalar(0.0255)					   # [m s-1] sand sediment depositabolity, Melvin 
		self.silt_dep_rate = scalar(0.0098)					   # [m s-1] silt sediment depositabolity, Melvin	 
		self.clay_dep_rate = scalar(0.0046)					   # [m s-1] clay sediment depositabolity, Melvin  
		self.surf_l_dep_rate = scalar(0.003)				   # [m s-1] surface litter depositability can be relatively high if entrappment with soil considered
		self.E_reentrain_fract_input = scalar(0)			   # [] default 0, values 0-5 approximating zero to max 0.5 (50%) re-entrainment
		self.C_E_enrich_ratio = scalar(1.1)					   # [] proportional increase in organic matter eroded compared to sediment load given that OM is mainly in light and fine fractions which are easier detached - could be an input
		self.alpha_surf_cov = scalar(5.0)					   # [] alpha decides 'steepnees' of surface cover function
		self.betha_bare_soil = scalar(0.20)					   # [] Coefficient of bare soil erodibility in the absence of vegetation, texture and SOM, default 0.2, range 0.01 bis 0.50		
		self.rain_int_a = scalar(0.9871)					   # Rainintensity parameter a Ziegler et al. (2004) (could be input)
		self.rain_int_b = scalar(0.8851)					   # Rainintensity parameter b Ziegler et al. (2004) (could be input)
		self.rain_single_limit = scalar(10)					   # [mm] max. rainfall before rainfall is split into different intensities during rainfall time see parameters a+b above

		############# Imports from lucia ##########################
		
		self.DEM = lupy.DEM									   # [m]
		self.LDD = lupy.LDD									   # []

		self.slope = lupy.Slope								   # [dec %] must be range 0 - 1 (else check DEM resolution)
		self.SlopeDegrees = scalar(atan(self.slope)) * 180. / 3.141592653
		self.slope_GUEST = sin(atan(self.slope))			   # [] slope expression used in Rose equations
		self.outflows = lupy.Outflows						   # []
		self.lakes = lupy.Lakes								   # []
		self.pixel_length = lupy.pixelLength				   # [m]
		self.slope_length = slopelength(self.LDD,1)			   # [m] added slope lenght units along ldd

		# ------------------------------------------------------------------------------------------
		# ------------- Stream definition ----------------------------------------------------------
		#--- Implement/Developed by GCadisch 42016 -------------------------------------------------
		# ------------------------------------------------------------------------------------------
		# Aim: to divert part of the landscape runoff and landscape sediments into river beds
		# 1. Stream initialisation requires minimum travel distance (slopelength) of runoffs
		# 2. On steep valleys a stream is formed earlier than on flat valley (=effective slope length), If slope is 100% = 45o then pixel length=effective slope length, at slope <10% adjustment factor is min. 0.1 (otherwise becomes indefinite at 0%)
		# 3. ALl cells downstream of a stream initialisation cell become streams
		# Give proportion of run-off diverted into stream if cell contains a stream (self.stream_id), i.e. GUI input
		# Give min effective threshold slope length in metres for stream initialisation (SlopeLengthMin) i.e. GUI input
		# -----------------------------------------------------------------------------------
		#self.slope_length_min = scalar(10000)					  # [m] Minimum slope lenght before a stream is formed, default = 10000 to avoid streams (SURUMER landscape 300m)
		self.slope_length_effective = scalar(self.slope_length * max(0.1, min(1, self.slope)))	# [m] estimated stream effective slope lenght given that streams are earlier formed on steep slopes rather than flat soils, slope 1 = 100%=45o
		stream_ini = ifthenelse(self.slope_length_effective >= self.slope_length_min, scalar(1.), 0)
		streams_prel = accuflux(self.LDD, stream_ini)
		self.streams_map = boolean(ifthenelse(streams_prel >= 1, nominal(1), 0))		   # [True/False] stream map
		self.stream_id = ifthenelse(self.streams_map, self.stream_id, 1)  # [] proportion of runoff not diverted into stream

				
		# ------------------- Initial ERODEP Paramters -------- -#
		self.sand_sl1 = lupy.sand[0]										   # [dec % vol] Sand contents topsoil
		self.sed_dens = 1460 + 48 * (1.0326 ** self.sand_sl1)				   # [kg m-3] Sediment density, Loch and Rosewell (1992); SandTex as spatial sand texture map, here derived from soil.map
		self.wat_dens = scalar(1000)										   # [kg m-3] Water density
		self.phi_dep_rate = scalar(0.053)									   # [m s-1] average sediment depositabolity, Average of Beuselinck et al. (1999), Misra and Rose (1996), Yu et al. (1999)
		self.g = scalar(9.81)												   # [m s2] gravitation constant
		
		# ---- Initialisation of cumulative parameters, see definition in script below ---------
		self.E_s_mass_det_cum = scalar(0)									   # [Mg/ha] cumulative detached soil mass by splash erosion
		self.E_soil_mass_change_pot_cum = 0
		self.E_sedload_stream_cum = 0
		self.E_soil_mass_change_cum = 0
		self.W_stream_cum = 0
		self.W_stream_cum_m3 = 0
		self.C_E_surf_l_stream_cum = 0
		self.N_E_stream_per_pix_cum = 0
		self.N_E_wat_stream_per_pix_cum = 0
		self.P_E_stream_per_pix_cum = 0
		self.P_E_wat_stream_per_pix_cum = 0
		self.K_E_wat_stream_per_pix_cum = 0
		self.C_E_soil_l_stream_cum = 0
		self.C_E_change_pot_cum = 0
		self.C_eroded_cum = 0
		self.C_E_stream_per_pix_cum = 0
		self.C_E_change_pot_cum = 0

		self.soil_loss_sl1_cum = scalar(0)		  # temporally, can be replaced later by self.SoilLossCum
		self.E_s_depth_change_cum = scalar(0)
		self.C_E_active_change_top = scalar(0)		 
		self.C_E_active_change_sub = scalar(0)		 
		self.C_E_slow_change_top = scalar(0)	   
		self.C_E_slow_change_sub = scalar(0)	   
		self.C_E_pass_change_top = scalar(0)	   
		self.C_E_passive_change_sub = scalar(0)		  
		self.C_E_sed_out_P = scalar(0)
		self.C_E_surf_lm_change = scalar(0)
		self.C_E_surf_ls_change = scalar(0)
		self.C_E_soil_lm_change_top = scalar(0)
		self.C_E_soil_lm_change_sub = scalar(0)
		self.C_E_soil_ls_change_top = scalar(0)
		self.C_E_soil_ls_change_sub = scalar(0)
		self.N_E_stream_per_pix = scalar(0)	   
		self.N_E_stream_per_pix_cum = scalar(0)	  
		self.N_E_conc_stream = scalar(0)		  
		self.P_E_stream_per_pix = scalar(0)		  
		self.P_E_stream_per_pix_cum = scalar(0)	  
		self.P_E_conc_stream = scalar(0)		  
	   
	def erodepErosion(self, lupy):
	   # --- Imports from lucia, for erosion calculations ----#		
		self.land_cover = lupy.LandCover
		self.terrestrial = lupy.terrestrial_t
		self.pixel_size = lupy.pixelsize

		# self.runoff_patch = lupy.RunoffPatch	 ############################ replace by self.landscape_runoff_mm after revision of main script
		self.runoff_patch = lupy.runoff_pr	 # [mm] use this rather than self.landscape_runoff_mm to then inlcude stream diversion
		self.landscape_runoff_mm = accufractionflux(self.LDD, self.runoff_patch, self.stream_id) # [mm] Diverting part of runoff into a river bed = accufractionflux(ldd, material, transportfraction)

		# ------ Meteorological data  -----------------------------------------------
		self.daily_rain = lupy.rain_daily						   # [mm]

		#RainI60 = timeinputscalar(self.RainI60, self.AreaMap)		   # [mm/h] hourly rain intensity. Potential alternative to import measured rain intensity data
		self.rain_int = ifthenelse(self.daily_rain > self.rain_single_limit,\
		self.rain_int_a * self.daily_rain ** (self.rain_int_b), self.daily_rain)  # [mm/h] Rainintensity for first hour conversion Ziegler et al. (2004) (could be input)

		self.tops_depth = lupy.thickness[0]						 # [cm] export back to lucia from erodepErosion
		self.bd_top = lupy.bd[0]								 # [g/cm3] topsoil
		self.bd_sub = lupy.bd[1]								 # [g/cm3] layer 2
		self.depth_sl_1 = lupy.thickness[0]						 # [cm] Soil depth layer 1 in leaching module
		self.subs_depth = lupy.thickness[1]						 # [cm] Soil depth subsoil
		self.clay_sl1 = lupy.clay[0]							 # [] proportion of clay topsoil
		self.sand_sl2 = lupy.sand[1]							 # [] proportion of sand layer 2
		self.clay_sl2 = lupy.clay[1]							 # [] proportion of clay layer 2
		self.E_soil_av_top = lupy.soil_mass[0]					 # [Mg/ha] potential soil mass available for erosion
		self.E_soil_av_sub = lupy.soil_mass[1]					 # [Mg/ha] potential soil mass available for erosion

		self.canopy_cover = lupy.canopy_cover_t
		self.weed_cover = lupy.weed_cov_t
		self.surface_litter_DM = lupy.surf_lit_dm_t
		self.cov_eff_litter = lupy.cov_eff_lit_t
		self.surf_cover_factor = lupy.cov_fac
		
		self.height_trunk_min = lupy.height_trunk_min			 # [m] For intercrop this is the trunk height of the smaller species
		self.height_canopy_min = lupy.h_crown_min
		self.intercept_evap = lupy.interception

		self.inf_pot_sl1 = lupy.infiltrability[0]
		self.N_wat_sl1 = lupy.n_min_imm[0]						 # [Mg/ha] N content in top soil solution
		self.P_wat_sl1 = lupy.p_minimm[0]						 # [Mg/ha] P content in top soil solution
		self.K_wat_sl1 = lupy.k_min[0]						     # [Mg/ha] K content in top soil solution
		
	   
	   ############# Imports from lucia, for C,N,P erosion calculations ##########################	   
		self.C_total_top = lupy.c_t[0]						 # [Mg/ha]
		self.C_total_sub = lupy.c_t[1]						 # [Mg/ha]

		self.c_org_top = lupy.soc[0]
		self.c_org_sub = lupy.soc[1]

		self.C_org_conc_top = ifthenelse(self.tops_depth <= 0, 0, self.C_total_top / self.bd_top / self.tops_depth)	 # [] Topsoil C concentration
		self.C_org_conc_sub = ifthenelse(self.subs_depth <= 0, 0,self.C_total_sub / self.bd_sub / self.subs_depth) 
		self.c_org_conc_sl1 = self.C_org_conc_top

		self.CN_struc = lupy.lit_struc_cn
		self.CP_struc = lupy.lit_struc_cp
		self.CN_target_metab = lupy.cn_target_met
		self.CN_act = lupy.cn_act
		self.CN_slow = lupy.cn_slow
		self.CN_pass = lupy.cn_pass
		self.CP_act = lupy.cp_act
		self.CP_slow = lupy.cp_slow
		self.CP_pass = lupy.cp_pass

		# ------ Litter for later update for erosion loss ----------------------------------------------------
		self.CN_surf_litter_metab = lupy.CN_SurfLitterMetab_T
		self.CP_surf_litter_metab = lupy.CP_SurfLitterMetab_T
		
		self.surf_lm_C = lupy.surf_lit_met_c_t	 # [Mg/ha]
		# self.surf_lm_N = lupy.SurfLitterMetab_N_T 
		self.surf_lm_N = lupy.surf_lit_met_n_t 
		self.surf_lm_P = lupy.SurfLitterMetab_P_T 
		
		self.surf_ls_C = lupy.surf_lit_struc_c_t 
		self.surf_ls_N = lupy.SurfLitterStruc_N_T 
		self.surf_ls_P = lupy.SurfLitterStruc_P_T 
		
		self.soil_lm_C_top = ifthenelse(self.tops_depth == 0, 0, max(0, lupy.lit_met_c_t[0]))
		self.soil_lm_N_top = ifthenelse(self.tops_depth == 0, 0, max(0, lupy.lit_met_n_t[0]))   # [Mg/ha]
		self.soil_lm_P_top = ifthenelse(self.tops_depth == 0, 0, max(0, lupy.lit_met_p_t[0]))   # [Mg/ha]

		self.soil_ls_C_top = ifthenelse(self.tops_depth == 0, 0, max(0, lupy.lit_struc_c_t[0]))   # [Mg/ha]
		self.soil_ls_N_top = ifthenelse(self.tops_depth == 0, 0, max(0, lupy.lit_struc_n_t[0]))   # [Mg/ha]
		self.soil_ls_P_top = ifthenelse(self.tops_depth == 0, 0, max(0, lupy.lit_struc_p_t[0]))   # [Mg/ha]
		
		self.soil_lm_C_sub = max(0, lupy.lit_met_c_t[1])	  # [Mg/ha]
		self.soil_lm_N_sub = max(0, lupy.lit_met_n_t[1])	  # [Mg/ha]
		self.soil_lm_P_sub = max(0, lupy.lit_met_p_t[1])	  # [Mg/ha]

		self.soil_ls_C_sub = max(0, lupy.lit_struc_c_t[1])	  # [Mg/ha]
		self.soil_ls_N_sub = max(0, lupy.lit_struc_n_t[1])	  # [Mg/ha]
		self.soil_ls_P_sub = max(0, lupy.lit_struc_p_t[1])	  # [Mg/ha]
 
		# ---------- SOM definition for later update for erosion loss ------------------------------
		self.act_C_top = ifthenelse(self.tops_depth == 0, 0, max(0, lupy.act_c[0]))	 # [Mg/ha]
		self.slow_C_top = ifthenelse(self.tops_depth == 0, 0, max(0, lupy.slow_c[0]))	 # [Mg/ha]
		self.pass_C_top =ifthenelse(self.tops_depth == 0, 0, max(0, lupy.pass_c[0])) # [Mg/ha]

		self.act_N_top = ifthenelse(self.tops_depth == 0, 0, max(0, lupy.act_n[0]))	 # [Mg/ha]
		self.slow_N_top = ifthenelse(self.tops_depth == 0, 0, max(0, lupy.slow_n[0]))	 # [Mg/ha]
		self.pass_N_top = ifthenelse(self.tops_depth == 0, 0, max(0, lupy.pass_p[0]))# [Mg/ha]

		self.act_P_top = ifthenelse(self.tops_depth == 0, 0, max(0, lupy.act_p[0]))	  # [Mg/ha]
		self.slow_P_top = ifthenelse(self.tops_depth == 0, 0, max(0, lupy.slow_p[0]))	  # [Mg/ha]
		self.pass_P_top = ifthenelse(self.tops_depth == 0, 0, max(0, lupy.pass_p[0])) # [Mg/ha]

		self.act_C_sub = max(0, lupy.act_c[1] )	  # [Mg/ha]
		self.slow_C_sub = max(0, lupy.slow_c[1])	  # [Mg/ha]
		self.pass_C_sub = max(0, lupy.pass_c[1])  # [Mg/ha]

		self.act_N_sub = max(0, lupy.act_n[1])	  # [Mg/ha]
		self.slow_N_sub = max(0, lupy.slow_n[1])	  # [Mg/ha]
		self.pass_N_sub = max(0, lupy.pass_p[1])  # [Mg/ha]

		self.act_P_sub = max(0, lupy.act_p[1])	  # [Mg/ha]
		self.slow_P_sub = max(0, lupy.slow_p[1])	  # [Mg/ha]
		self.pass_P_sub = max(0, lupy.pass_p[1])		

	  
		#=======================================================================
		# Merged and implemented in the lucia core model
		#--- Add dynamic ploughing effect, e.g. 0.25 beta_erodibility, declining daily by a factor as soil is settling again, e.g. 0.006 (CM fixed = ifthenelse(self.Plough != 0, 1.1, scalar(1))
		# self.plough_erodibility = ifthenelse(pcrand(self.Plough_L[loopIndex] != 0,\
		# pcror(JulianDay == self.PloughDay1_L[loopIndex], JulianDay == self.PloughDay2_L[loopIndex])), 0.25,\
		# ifthenelse(pcror(JulianDay <= self.PloughDay1_L[loopIndex] + 30, JulianDay <= self.PloughDay2_L[loopIndex] + 30),\
		# max(self.plough_erodibility - 0.006, 0), 0)) # [] dynamic plouhging effect on erodibility
		#=======================================================================
		self.plough_erodibility = lupy.plough_erodibility			# [] ploughing increases erosion by enhancing erodibility factor Beta

		self.beta_erodibility = min(1, self.plough_erodibility + ifthenelse(self.tops_depth > 0.01,\
		min(1.0, self.betha_bare_soil / ((1 - self.sand_sl1 - self.clay_sl1) + self.clay_sl1 / 2)) * min(1.0, 0.49 + 0.84 * exp(-self.c_org_conc_sl1)),
		min(1.0, self.betha_bare_soil / ((1 - self.sand_sl2 - self.clay_sl2) + self.clay_sl2 / 2)) * min(1.0, 0.49 + 0.84 * exp(-self.C_org_conc_sub)))) # [] 0-1 Soil erodibility factor, 0.2 calibration factor 

		
		# ------------------ Dynamic surface cover factors ------------------------------------#
		# from LUCIA
		# self.canopy_cover = (1 - exp(- 0.7 * self.LAItot)) * self.canopy_cover	# [] share of 1,  avg crop/tree canopy cover over plot 
		# CovEffLitter is the efficiency of surface litter DM (Mg/ha) to provide full soil cover; an estimated 0.5 kg m-2 (or 5 Mg/ha) of Mc_Struc is needed for full cover, so the factor is 1/500 (Wanulcas, Pansak etal. 2010) or for LUCIA 1/5=0.2
		# self.CoverFactor = max(0, min(1, self.canopyCover + self.Weed_cover + self.CovEffLitter * (self.SurfLitterStruc_C + self.SurfLitterMetab_C)))	# [] range 0 - 1.
		
		self.surf_contact_factor = min(1, self.canopy_cover) + min(1, self.weed_cover) + min(1, self.cov_eff_litter * self.surface_litter_DM) # considers the added importance of weeds and litter as roughness factors	 
		manning = 0.025 + 0.055 * self.surf_contact_factor															  # Adapted from Lippe etal. 2014, giving max. Mannings of 0.19 for forest with weeds and 5t/ha litter (other reported literature values upto 0.5 for forest)
		
		# Accounting for accumulated friction (i.e. manning) along the way to account for barriers, reduced flow etc. of above pixels
		PixelLDD = accuflux(self.LDD, 1)						# [] No of pixel along LDD
		manning_flux = accuflux(self.LDD, manning)				# [] cumulative manning along LDD
		manning_flux = min(0.8, manning_flux / PixelLDD)		# [] average Manning along slope 
		
		# ------------------- Erosion effective runoff rate -------------- --------------------------------- #
		E_q_dis = ifthenelse(self.daily_rain == 0, 0, self.landscape_runoff_mm / self.daily_rain * self.rain_int / 3600 / 1000) # [m3 m-1 s-1] time weighted discharge rate effective in streampower erosion. Note: landscape runoff includes effect of slope lenght as described in Lippe etal. 2014 
			   
		# ------------------- FLow velocity and water depth of flow ---------------------------------------- #
		E_flow_velo = (((self.slope_GUEST ** 0.5) / manning_flux) ** 0.6) * self.pixel_length ** 0.4 * E_q_dis ** 0.4	# [m s-1] Yu et al., 1997, valid for single plot				 
		E_water_d = ifthenelse(E_flow_velo != 0, E_q_dis * self.pixel_length / E_flow_velo, 0)				# [m] Ciesiolka et al., 1995, Melvin etal 2014																	  
		
		# ------------------- Stream power ----------------------------------------------------------------- #																				
		E_omega = self.wat_dens * self.g * self.slope_GUEST * E_water_d * E_flow_velo						 # [W m-2] Stream power Misra and Rose, 1996
		
		# ------------------- Sediment transport capacity at transport limit ------------------------------- #
		E_sed_cap_trans = min(1500, (0.1 * self.sed_dens * self.slope_GUEST * E_flow_velo) / ((self.sed_dens / self.wat_dens - 1) * self.phi_dep_rate))	 # [kg m-3] Max. sediment concentration for pixel, Yu et al., 1997														
		
		#--------------------------------------------------------------------------------------
		#---------HL: Splash erosion (Hongxie etal 2019, basic equation from LISEM) -----------
		#--------------------------------------------------------------------------------------
		# -- soil aggregate erodibility to rainfall drop kinetic energy. PTF developed by GrÃ¸nsten (2008) based on untilled soil
		E_aggregate_stability = max(1, ifthenelse(self.tops_depth > 0, 91.6 + 3.5 * self.c_org_top * 1.723 - 1.06 * (1 - self.clay_sl1) * 100,\
		91.6 + 3.5 * self.c_org_sub * 1.723 - 1.06 * (1 - self.clay_sl2) * 100 ))					 # [dimensionless] soil aggregate erodibility to rainfall drop kinetic energy. PTF developed by GrÃ¸nsten (2008) based on untilled soil
		E_strength = ifthenelse(E_aggregate_stability == 0, 0, 2.82 / E_aggregate_stability)		 # [g J-1] empirical factor 2.82 converts the dimensionless aggregate stability into a strength factor with unit of g J-1
		
		# -- Rainfall drop kinetic energy of FreeThroughfall and CanopyThroughfall
		self.ekin_free_through = ifthenelse(self.rain_int == 0, 0, 8.95 + 8.44 * log10 (self.rain_int))	 # [J m-2 mm-1] free throughfall kinetic energyï¼ŒLISEM 
		self.ekin_can_through = ifthenelse(self.rain_int == 0, 0,\
		max(0, 15.8 * sqrt (self.height_trunk_min + 0.5 * self.height_canopy_min) - 5.87))			  # [J m-2 mm-1] canopy throughfall kinetic energy
		# -- In ERODEP, Unit of D is m, so when change to D, need * 1000
		E_runoff_protection = exp (-1.48 * E_water_d * 1000)										  # [dimensionless] range (0,1) raindrop kinetic energy decreases with increasing of runoff depth; E_water_d * 1000 transfer m to mm
		self.bare_soil_area = 1 - self.surf_cover_factor											  # [] range 0-1
		E_free_through_int = self.rain_int * (1 - self.canopy_cover) / 3600							  # [mm/s]
		self.E_detach_throughfall_1 = (E_strength * self.ekin_free_through * E_runoff_protection + 2.96)\
		* E_free_through_int * self.bare_soil_area * 0.1	 # [g J-1 * J m-2 mm-1 * mm s-1 = g m-2 s-1] detachement by free through fall, 0.1 follows ERODEP/GUEST parameter of H, the fractional shielding of th original soil by the deposited layer assumed to be 0.9; then detachment takes place on area with * 0.1 (0.9 covered by deposited layer and redetachment took place)
		E_canopy_through_int = max(0, (self.rain_int * self.canopy_cover - self.intercept_evap)) * 0.9 / 3600	# [mm/s] 0.9 from measured data in rubber Hongxi
		E_detach_throughfall_2 = (E_strength * self.ekin_can_through * E_runoff_protection + 2.96) * E_canopy_through_int * self.bare_soil_area * 0.1 # [g J-1 * J m-2 mm-1 * mm s-1 = g m-2 s-1]
		E_conc_in_detached = ifthenelse(E_water_d == 0, 0, (self.E_detach_throughfall_1 + E_detach_throughfall_2) / E_q_dis / 1000)	 # [g m-2 s-1/(m3 m-2 s-1)/1000 = kg/m3] concentration of material in detached sediment; based on EUROSEM model								   # [kg/m3] concentration of material in detached sediment
		self.E_sed_mass_detach_free_through = self.E_detach_throughfall_1 * 3600 / 100				   # [Mg/ha] FreeThroughfall 
		self.E_sed_mass_detach_can_through = E_detach_throughfall_2 * 3600 / 100					   # [Mg/ha] CanopyThroughfall
		E_sed_mass_detach_tot = (self.E_detach_throughfall_1 + E_detach_throughfall_2) * 3600 / 100	   # [Mg/ha] Splash erosion total
		self.E_s_mass_det_cum = self.E_s_mass_det_cum + E_sed_mass_detach_tot						   # [Mg/ha] cumulative Splash erosion
		
		# --------------------------------------------------------------------------------------------------
		# -----EROFLUX, Sediment concentration of entrained sediment in flow ------------------------------- 
		# --------------------------------------------------------------------------------------------------
		E_sed_conc_cap_entrain = min(E_sed_cap_trans, E_sed_cap_trans ** self.beta_erodibility * exp(-self.alpha_surf_cov * self.surf_cover_factor) + E_conc_in_detached) # [kg m-3] Yu et al., 1997, sediment entrainment concentration capacity																	   
		E_sed_entrain_pot = E_sed_conc_cap_entrain * self.landscape_runoff_mm**0.4 / 100	 # [Mg ha] Yu et al., 1997, max transport capacity																	   
		
		#--------------------------------------------------------------------
		#		Stream power erosion module - GC 122016	 
		#--------------------------------------------------------------------
		#self.E_soil_av_top = 0.5 * self.E_soil_av_top											 # [Mg/ha] potential soil mass available for erosion, CM: Max die Haelfte des Unterbodens (0.5 * self.subs_depth) kann je Zeitschritt abgetragen werden
		self.E_soil_av_sub = ifthenelse(self.E_soil_av_top > 500, 0, 0.5 * self.E_soil_av_sub)	 # [Mg/ha] potential soil mass available for erosion, CM: Max die Haelfte des Unterbodens (0.5 * self.subs_depth) kann je Zeitschritt abgetragen werden
		self.E_soil_av = self.E_soil_av_top + self.E_soil_av_sub								 # [Mg/ha] potential soil mass available for erosion

		# ----- Erosion/Sedimentation  ------------
		E_sedload_pix_pot = min(E_sed_entrain_pot, self.E_soil_av)								 # [Mg/ha] potential available soil to be eroded
		
		# ----- Erosion/Sedimentation considering texture effects for sedimentation -------------------
		E_sedload_pix_pot_sand = min(E_sed_entrain_pot * ifthenelse(self.E_soil_av_top > 0, self.sand_sl1, self.sand_sl2),\
		self.E_soil_av * ifthenelse(self.E_soil_av_top > 0, self.sand_sl1, self.sand_sl2))							 # [Mg/ha] potential available sand to be eroded
		E_depo_fraction_sand = ifthenelse(E_flow_velo == 0, 0, min(1, self.sand_dep_rate / E_flow_velo))			 # [] fraction sand deposited

		#-Re-entrainment as f(V), not texture specific, simplified version of full implementation as in Lippe etal. 2014 ---
		#self.E_reentrain_fract_input = scalar(0)																		   # [] default 0, values 0-9 approximating zero to max 0.9 re-entrainment
		E_reentrain_fract = min(0.9, self.E_reentrain_fract_input * E_flow_velo)   # [] actual fraction of sediment re-entrained (need to be balanced with depostion)
		#E_reentrain_fract = 0	 # [] often used: No re-entrainment - to obtain more realistic simulations along slope 
		E_depo_fraction_sand = min(1, max(0, E_depo_fraction_sand * (1 - E_reentrain_fract) + (1 - self.stream_id))) # [] net fraction sand deposited
		E_remain_sedload_land_sand = accufractionstate(self.LDD, E_sedload_pix_pot_sand, 1 - E_depo_fraction_sand)	 # [Mg/ha] remaining soil mass in pixel after erosion in and out includes part diverted to stream
		E_sedload_land_sand = accufractionflux(self.LDD, E_sedload_pix_pot_sand, 1 - E_depo_fraction_sand)			 # [Mg/ha] actual soil flux out of pixel (sum pix out and influx)
		
		E_sedload_pix_pot_clay = min(E_sed_entrain_pot * ifthenelse(self.E_soil_av_top > 0, self.clay_sl1, self.clay_sl2),\
		self.E_soil_av * ifthenelse(self.E_soil_av_top > 0, self.clay_sl1, self.clay_sl2))							 # [Mg/ha]
		E_depo_fraction_clay = ifthenelse(E_flow_velo == 0, 0, min(1, self.clay_dep_rate / E_flow_velo))			 # [] fraction clay deposited
		E_depo_fraction_clay = min(1, max(0, E_depo_fraction_clay * (1 - E_reentrain_fract) + (1 - self.stream_id))) # [] fraction clay deposited minus re-entrainment
		E_remain_load_land_clay = accufractionstate(self.LDD, E_sedload_pix_pot_clay, 1 - E_depo_fraction_clay)		 # [Mg/ha] remaining soil mass in pixel after erosion in and out
		E_sedload_land_clay = accufractionflux(self.LDD, E_sedload_pix_pot_clay, 1 - E_depo_fraction_clay)			 # [Mg/ha] actual soil flux out of pixel (sum pix out and influx)
		
		E_sedload_pix_pot_silt = min(E_sed_entrain_pot *ifthenelse(self.E_soil_av_top > 0, 1 - self.sand_sl1 - self.clay_sl1, 1 - self.sand_sl2 - self.clay_sl2),\
		self.E_soil_av * ifthenelse(self.E_soil_av_top > 0, 1 - self.sand_sl1 - self.clay_sl1, 1 - self.sand_sl2 - self.clay_sl2))	  # [Mg/ha]
		E_depo_fraction_silt = ifthenelse(E_flow_velo == 0, 0, min(1, self.silt_dep_rate / E_flow_velo))			 # [] fraction silt deposited
		E_depo_fraction_silt = min(1, max(0, E_depo_fraction_silt * (1 - E_reentrain_fract) + (1 - self.stream_id))) # [] fraction silt deposited minus re-entrainment
		E_remain_load_land_silt = accufractionstate(self.LDD, E_sedload_pix_pot_silt, 1 - E_depo_fraction_silt)		 # [Mg/ha] aremaining soil mass in pixel after erosion in and out
		E_sedload_land_silt = accufractionflux(self.LDD, E_sedload_pix_pot_silt, 1 - E_depo_fraction_silt)			 # [Mg/ha] actual soil flux out of pixel (sum pix out and influx)
		
		# ------ Combined Fluxes after substracting deposition and re-entrainment ------------
		E_sedload_land_dep = E_sedload_land_sand + E_sedload_land_clay + E_sedload_land_silt	  # [Mg/ha] actual soil flux out of pixel (sum pix out and influx)																			 # [Mg ha-1] link to output of carsten version
		E_remain_load_land_dep = E_remain_sedload_land_sand + E_remain_load_land_clay + E_remain_load_land_silt		 # [Mg/ha] remaining soil mass in pixel after erosion in and out																		   # [Mg ha-1] link to output of carsten version
		E_sedload_land = E_sedload_land_dep
		E_remain_load_land = E_remain_load_land_dep
		
		# ------ Mass change balance ------------------
		E_soil_mass_change_pot = E_remain_load_land - E_sedload_pix_pot								 # [Mg/ha] potential change, if negative = soil loss, if + soil deposition, without diversion to stream 
		self.E_soil_mass_change_pot_cum = self.E_soil_mass_change_pot_cum + E_soil_mass_change_pot	 # [Mg/ha] net balance between potential loss and deposition

		# ---- Stream function- diverting part of landscape runoff to a river (stream)		   
		W_stream_in = accufractionstate(self.LDD, self.runoff_patch, self.stream_id)				 # [mm] part of runoff which goes into stream
		self.W_stream = accufractionflux(self.LDD, W_stream_in, 1) + ifthenelse(self.outflows == 1, self.landscape_runoff_mm, 0) # [mm/pixel] including runoff from outflow pixel
		self.W_stream_cum = self.W_stream_cum + self.W_stream										 # [mm/pixel]
		self.W_stream_m3s = self.W_stream * 0.001 * self.pixel_size/86400							 # [m^3/s]
		self.W_stream_m3 = self.W_stream * 0.001 * self.pixel_size									 # [m^3/d]
		self.W_stream_cum_m3 = self.W_stream_cum_m3 + self.W_stream_m3								 # [m^3]

		# ---- Stream function - diverting part of landscape sediment load to river; self.stream_id = sediment proportion not entering stream
		E_sedload_in = max(0, E_remain_load_land - E_sedload_pix_pot + E_sedload_land)		   # [Mg/ha] potential lateral sediment inflow during erosive events without diversion to stream 
		E_stream_in = E_sedload_in * (1 - self.stream_id)									   # [Mg/ha] part of lateral sediment inflow which goes into stream
		E_sedload_stream = accufractionflux(self.LDD, E_stream_in, 1) + ifthenelse(self.outflows == 1, E_sedload_land, 0)  # [Mg/ha] sediment load at outlet
		E_sedload_stream_per_pix = E_sedload_stream / 10000 * self.pixel_size				   # [Mg/d] daily sediment load at outlet
		self.E_sedload_stream_cum = self.E_sedload_stream_cum + E_sedload_stream			   # [Mg/ha] cumulative sediment load at outlet
		E_sedload_stream_per_pix_cum = self.E_sedload_stream_cum / 10000 * self.pixel_size	   # [Mg] cumulative sediment load at outlet
		E_sed_conc_stream = ifthenelse(self.W_stream == 0, 0, E_sedload_stream / 0.00001 / scalar(self.W_stream) / 1000)  # [g/L] concentration of sediment in stream
		
		# -------- recalculating pixel loss/deposition due to reduced pixel inflow (minus fraction which is going into stream (1 - stream_id))
		E_sedload_land_up = max(0, upstream(self.LDD,E_sedload_land))						   # [Mg/ha] actual soil flux out of pixel above
		self.E_soil_mass_change = E_soil_mass_change_pot - E_stream_in						   # [Mg/ha] actual soil mass change, if negative = soil loss, if + soil deposition (minus sediment diversion to stream)
		self.E_soil_mass_change = ifthenelse(self.E_soil_mass_change > 0,\
		ifthenelse(self.lakes == 1, areaaverage(self.E_soil_mass_change, self.land_cover), self.E_soil_mass_change), self.E_soil_mass_change)  # [Mg/ha] makes a an average deposition in lake rather than high deposition in bottom pixel only
		self.E_soil_mass_change_cum = self.E_soil_mass_change_cum + self.E_soil_mass_change	   # [Mg/ha] net balance between loss and deposition

		E_soil_mass_change_top = ifthenelse(self.E_soil_av_top <= 0, 0, max(self.E_soil_av_top * scalar(-1.), self.E_soil_mass_change))		# [Mg/ha] max loss available is self.E_soil_av_top, further loss has to come from subsoil
		E_soil_mass_change_sub = ifthenelse(self.E_soil_av_top + self.E_soil_mass_change > 0,\
		ifthenelse(self.E_soil_av_top <=0, self.E_soil_mass_change, 0), self.E_soil_mass_change - E_soil_mass_change_top) # [Mg/ha]
		E_sed_ratio_top = ifthenelse(E_soil_mass_change_top == 0, 0,\
		E_soil_mass_change_top / (E_soil_mass_change_top + E_soil_mass_change_sub))		 # proportion of sediment in topsoil 
		self.top_soil_mass = lupy.soil_mass[0] + E_soil_mass_change_top					 # [Mg/ha] update
		self.sub_soil_mass = lupy.soil_mass[1] + E_soil_mass_change_sub					 # [Mg/ha] update
		#E_SMassChange_Check = E_soil_mass_change_top + E_soil_mass_change_sub			  # should be same as E_soil_mass_change  - test ok
		
		# ------ Soil depth balance	 -----------------------------------------------
		E_top_soil_change = ifthenelse(self.bd_top == 0, 0, E_soil_mass_change_top / (self.bd_top * 100.))	# [cm] change in topsoil depth due to erosion
		E_sub_soil_change = ifthenelse(self.bd_sub == 0, 0, E_soil_mass_change_sub / (self.bd_sub * 100.))	# [cm] change in subsoil depth due to erosion
		E_soil_depth_change = E_top_soil_change + E_sub_soil_change						# [cm]
		self.E_s_depth_change_cum = self.E_s_depth_change_cum + E_soil_depth_change		# [cm] change in soil depth, positive=deposition, negative=soil loss=erosion
		self.tops_depth = max(0, self.tops_depth + E_top_soil_change)			 # [cm] tops_depth after erosion
		self.subs_depth = max(0.001, self.subs_depth + E_sub_soil_change)		 # [cm] SubSDepth after erosion

		# ------ Texture change due to net deposition (only in net deposition areas)--------------------------------------------
		E_soil_mass_change_top_sand = ifthenelse(E_soil_mass_change_pot == 0, 0,\
		E_soil_mass_change_top * (E_remain_sedload_land_sand - E_sedload_pix_pot_sand) / E_soil_mass_change_pot)   # [Mg/ha] potential sand deposition, change in texture only in deposition areas 
		E_soil_mass_change_sub_sand = ifthenelse(E_soil_mass_change_pot == 0, 0,\
		E_soil_mass_change_sub * (E_remain_sedload_land_sand - E_sedload_pix_pot_sand) / E_soil_mass_change_pot)   # [Mg/ha] potential sand deposition, change in texture only in deposition areas 
		self.sand_sl1 = ifthenelse(self.top_soil_mass == 0, self.sand_sl1, (lupy.soil_mass[0] * self.sand_sl1 + E_soil_mass_change_top_sand) / self.top_soil_mass) # []
		self.sand_sl2 = ifthenelse(self.sub_soil_mass == 0, self.sand_sl2, (lupy.soil_mass[1] * self.sand_sl2 + E_soil_mass_change_sub_sand) / self.sub_soil_mass) # []
		
		E_soil_mass_change_top_clay = ifthenelse(E_soil_mass_change_pot == 0, 0,\
		E_soil_mass_change_top * (E_remain_load_land_clay - E_sedload_pix_pot_clay)/E_soil_mass_change_pot)	  # [Mg/ha] potential Clay deposition, change in texture only in deposition areas 
		E_soil_mass_change_sub_clay = ifthenelse(E_soil_mass_change_pot == 0, 0,\
		E_soil_mass_change_sub * (E_remain_load_land_clay - E_sedload_pix_pot_clay)/E_soil_mass_change_pot)	  # [Mg/ha] potential Clay deposition, change in texture only in deposition areas 
		self.clay_sl1 = ifthenelse(self.top_soil_mass == 0, self.clay_sl1, (lupy.soil_mass[0] * self.clay_sl1 + E_soil_mass_change_top_clay) / self.top_soil_mass) # []
		self.clay_sl2 = ifthenelse(self.sub_soil_mass == 0, self.clay_sl2, (lupy.soil_mass[1] * self.clay_sl2 + E_soil_mass_change_sub_clay) / self.sub_soil_mass) # []
	   
		
		# ------ SurfaceLitter_C - Eroded/Deposited -----------------------------------------------
		# ------ Metabolic surface litter ------
		C_surf_lm_erodibility = 0.1 * ifthenelse(self.terrestrial == 1,\
		max(0, 2.7 * sin(atan(self.slope)) * (1 - self.surf_cover_factor) * self.surf_lm_C\
		* exp( - 0.05 * self.surf_cover_factor)) * (1 + self.plough_erodibility), 0)		   # [Mg/ha/mm runoff]
		C_E_surf_lm_av = self.surf_lm_C * 0.7												   # [Mg/ha] potential SurfLitterMetab_C available for erosion i.e. not shielded by soil entrapping; higher for lm than for ls, could be replaced by a leave/stem or litter type specific factor
		C_E_surf_lm_load_pix_pot = min(C_E_surf_lm_av, self.landscape_runoff_mm**0.4 * C_surf_lm_erodibility)	# [Mg C/ha] potentially erodible litter

		self.surf_lm_dep_rate = self.surf_l_dep_rate										   # [m s-1] surface litter depositability can be relatively high if entrappment with soil considered
		E_depo_fraction_surf_lm = ifthenelse(E_flow_velo == 0, 0, min(1, self.surf_lm_dep_rate / E_flow_velo))		 # [] fraction deposited
		E_depo_fraction_surf_lm = min(1, max(0, E_depo_fraction_surf_lm * (1 - E_reentrain_fract) + (1 - self.stream_id)))						  # [] net fraction deposited
		
		C_E_surf_lm_load_land = accufractionflux(self.LDD, C_E_surf_lm_load_pix_pot, 1 - E_depo_fraction_surf_lm)	 # [Mg/ha] actual SurfLM flux out of pixel (sum pix and influx)
		C_E_surf_lm_remain_land = accufractionstate(self.LDD, C_E_surf_lm_load_pix_pot, 1 - E_depo_fraction_surf_lm) # [Mg/ha] remaining SurfLM in pixel after erosion in and out
		C_E_surf_lm_in = max(0, C_E_surf_lm_remain_land - C_E_surf_lm_load_pix_pot + C_E_surf_lm_load_land)	   # [mm] actual lateral inflow during erosive event without diversion to stream 
		self.C_E_surf_lm_change = C_E_surf_lm_remain_land - C_E_surf_lm_load_pix_pot			# [Mg/ha] potential, if negative = SurfLM loss, if + SurfLM deposition 

		# Stream function - diverting part of landscape surface litter load to river
		C_E_surf_lm_stream_in = C_E_surf_lm_in * (1 - self.stream_id)							# [Mg/ha] part of landscape sediment load which goes into stream
		C_E_surf_lm_stream = accufractionflux(self.LDD, C_E_surf_lm_stream_in, 1)\
		+ ifthenelse(self.outflows == 1, C_E_surf_lm_load_land, 0)								# [Mg] amount of surface litter in stream at outlet
		self.C_E_surf_lm_change = self.C_E_surf_lm_change - C_E_surf_lm_stream_in				# [Mg/ha] revised change, if negative = soil loss, if + soil deposition 
		
		#------- Structural surface litter ------
		#C_surf_ls_erodibility = 0.1 * ifthenelse(self.terrestrial == 1, max(0, 2.7 * sin(atan(self.slope)) * (1 - CoverFactor) * self.surf_ls_C * exp( - 0.05 * CoverFactor)) * ifthenelse(self.Plough_L[loopIndex] != 0, 1.1, scalar(1)), 0) # [Mg/ha/mm runoff]
		C_surf_ls_erodibility = 0.1 * ifthenelse(self.terrestrial == 1,\
		max(0, 2.7 * sin(atan(self.slope)) * (1 - self.surf_cover_factor) * self.surf_ls_C\
		* exp( - 0.05 * self.surf_cover_factor)) * (1 + self.plough_erodibility), 0)			 # [Mg/ha/mm runoff]
		C_E_surf_ls_av = self.surf_ls_C * 0.5													 # [Mg/ha] potential self.surf_ls_C available for erosion  i.e. not shielded by soil entrapping; higher for lm than for ls, could be replaced by a leave/stem or litter type specific facto
		C_E_surf_ls_load_pix_pot = min(C_E_surf_ls_av, self.landscape_runoff_mm**0.4 * C_surf_ls_erodibility)	 # [Mg C/ha]

		self.surf_ls_dep_rate = self.surf_l_dep_rate + 0.001									  # [m s-1] surface litter depositability can be relatively high if entrappment with soil considered, higher for ls than lm
		E_depo_fraction_surf_ls = ifthenelse(E_flow_velo == 0, 0, min(1, self.surf_ls_dep_rate / E_flow_velo))		 # [] fraction deposited
		E_depo_fraction_surf_ls = min(1, max(0, E_depo_fraction_surf_ls * (1 - E_reentrain_fract) + (1 - self.stream_id)))						  # [] net fraction deposited

		C_E_surf_ls_load_land = accufractionflux(self.LDD, C_E_surf_ls_load_pix_pot, 1 - E_depo_fraction_surf_ls)	 # [Mg/ha] actual litter flux out of pixel (sum pix and influx)
		C_E_surf_ls_remain_land = accufractionstate(self.LDD, C_E_surf_ls_load_pix_pot, 1 - E_depo_fraction_surf_ls) # [Mg/ha] remaining litter in pixel after erosion in and out
		C_E_surf_ls_in = max(0, C_E_surf_ls_remain_land - C_E_surf_ls_load_pix_pot + C_E_surf_ls_load_land)			 # [mm] actual lateral inflow during erosive event without diversion to stream 
		self.C_E_surf_ls_change = C_E_surf_ls_remain_land - C_E_surf_ls_load_pix_pot								 # [Mg/ha] potential, if negative = SurfLS loss, if + SurfLM deposition 

		# Stream function - diverting part of landscape surface litter load to river
		C_E_surf_ls_stream_in = C_E_surf_ls_in * (1 - self.stream_id)							  # [Mg/ha] part of surface litter load which goes into stream
		C_E_surf_ls_stream = accufractionflux(self.LDD, C_E_surf_ls_stream_in, 1)\
		+ ifthenelse(self.outflows == 1, C_E_surf_ls_load_land, 0)								  # [Mg/ha] surface litter in stream
		self.C_E_surf_l_stream_cum = self.C_E_surf_l_stream_cum + C_E_surf_lm_stream + C_E_surf_ls_stream  # [Mg/ha] cumulative surface litter in stream
		self.C_E_surf_l_stream_cum_per_pix = self.C_E_surf_l_stream_cum / 10000 * self.pixel_size # [Mg] cumulative surface litter in stream
		
		# recalculating pixel loss/deposition due to reduced pixel inflow (minus fraction which is going into stream (1 - stream_id))
		self.C_E_surf_ls_change = self.C_E_surf_ls_change - C_E_surf_ls_stream_in				  # [Mg/ha] revised change, if negative = soil loss, if + soil deposition 
		self.C_E_surf_l_change = self.C_E_surf_ls_change + self.C_E_surf_lm_change				  # [Mg/ha] change in surface litter C
		
		# ------ SoilLitter_C - Eroded/Deposited -----------------------------------------------
		soil_lm_C_top_conc = min(0.58, ifthenelse(lupy.soil_mass[0] == 0, 0, self.soil_lm_C_top / lupy.soil_mass[0]))		 # [Mg/Mg soil] upper limit 0.58=SOM-C due to errors in calculations at very small SoilMass
		soil_lm_C_sub_conc = min(0.58, ifthenelse(lupy.soil_mass[1] == 0, 0, self.soil_lm_C_sub / lupy.soil_mass[1]))		 # [Mg/Mg soil]

		C_E_soil_lm_sedload_pix_pot = E_sedload_pix_pot\
		* (E_sed_ratio_top * soil_lm_C_top_conc + (1 - E_sed_ratio_top) * soil_lm_C_sub_conc) * self.C_E_enrich_ratio  # [Mg C/ha] potential soil litter for erosion
		C_E_soil_lm_sedload_in = E_sedload_land\
		* (E_sed_ratio_top * soil_lm_C_top_conc + (1 - E_sed_ratio_top) * soil_lm_C_sub_conc)	   # [Mg C/ha] actual soil litter sediment flux out of pixel

		C_E_soil_lm_sedload_in = max(0, upstream(self.LDD, C_E_soil_lm_sedload_in))				   # [Mg/ha] actual soil litter sediment flux out of pixel above = soil litter sediment flux into pixel
		C_E_soil_lm_conc_sedload_in = ifthenelse(E_sedload_land_up == 0, 0, C_E_soil_lm_sedload_in / E_sedload_land_up)	 # [MgC/Mg]		   
		C_E_soil_lm_sedload_tot = C_E_soil_lm_sedload_pix_pot + C_E_soil_lm_sedload_in			   # [MgC/ha] mixing of incoming and pixel sediment
		C_E_soil_lm_conc_sedload_tot = ifthenelse(E_sedload_pix_pot + E_sedload_land_up == 0, 0,\
		C_E_soil_lm_sedload_tot / (E_sedload_pix_pot + E_sedload_land_up))						   # [] C concentration %/100
		C_E_soil_lm_sedload_land = E_sedload_land * C_E_soil_lm_conc_sedload_tot				   # [Mg C/ha] soil litter sediment flux out of pixel
		C_E_soil_lm_change_pot = E_soil_mass_change_pot * C_E_soil_lm_conc_sedload_tot			   # [Mg C/ha] if negative = soil litter loss, if positive soil litter deposition  
		
		# Stream function - diverting part of landscape soil litter load to river
		C_E_soil_lm_stream_in = C_E_soil_lm_sedload_in * (1 - self.stream_id)						# [Mg/ha] part of soil litter eroded which goes into stream
		C_E_soil_lm_stream = accufractionflux(self.LDD, C_E_soil_lm_stream_in, 1) + ifthenelse(self.outflows == 1, C_E_soil_lm_sedload_land, 0)		 # [Mg/ha] soil litter eroded at outlet
		# recalculating pixel loss/deposition due to reduced pixel inflow (minus fraction which is going into stream (1 - stream_id))
		C_E_soil_lm_sedload_in = C_E_soil_lm_sedload_in * self.stream_id							# [Mg/ha] actual soil influx into pixel
		self.C_E_soil_lm_change = C_E_soil_lm_change_pot - C_E_soil_lm_stream_in					# [Mg/ha] revised soil litter change, if negative = soil loss, if + soil deposition 
		self.C_E_soil_lm_change_top = ifthenelse(self.E_soil_av_top <=0, 0, max(self.E_soil_av_top * scalar(-1.) * soil_lm_C_top_conc, self.C_E_soil_lm_change)) # [Mg C/ha]
		self.C_E_soil_lm_change_sub = ifthenelse(self.E_soil_av_top + self.E_soil_mass_change > 0, ifthenelse(self.E_soil_av_top <=0, self.C_E_soil_lm_change, 0), self.C_E_soil_lm_change - self.C_E_soil_lm_change_top) # [Mg C/ha]
		
		#-----Structural----
		soil_ls_C_top_conc = min(0.58, ifthenelse(lupy.soil_mass[0] == 0, 0, self.soil_ls_C_top/lupy.soil_mass[0]))	   # [Mg/Mg soil] upper limit 0.58=SOM-C due to errors in calculations at very small SoilMass
		soil_ls_C_sub_conc = min(0.58, ifthenelse(lupy.soil_mass[1] == 0, 0, self.soil_ls_C_sub/lupy.soil_mass[1]))	   # [Mg/Mg soil]
		
		C_E_soil_ls_sedload_pix_pot = E_sedload_pix_pot\
		* (E_sed_ratio_top * soil_ls_C_top_conc + (1 - E_sed_ratio_top) * soil_ls_C_sub_conc) * self.C_E_enrich_ratio  # [Mg C/ha] potential soil litter for erosion
		C_E_soil_ls_sedload_in = E_sedload_land\
		* (E_sed_ratio_top * soil_ls_C_top_conc + (1 - E_sed_ratio_top) * soil_ls_C_sub_conc)	   # [Mg C/ha] actual soil litter sediment flux out of pixel

		C_E_soil_ls_sedload_in = max(0, upstream(self.LDD, C_E_soil_ls_sedload_in))				   # [Mg/ha] actual soil litter sediment flux out of pixel above = soil litter sediment flux into pixel
		C_E_soil_ls_conc_sedload_in = ifthenelse(E_sedload_land_up == 0, 0, C_E_soil_ls_sedload_in / E_sedload_land_up)	 # [MgC/Mg]		   
		C_E_soil_ls_sedload_tot = C_E_soil_ls_sedload_pix_pot + C_E_soil_ls_sedload_in			   # [MgC/ha] mixing of incoming and pixel sediment
		C_E_soil_ls_conc_sedload_tot = ifthenelse(E_sedload_pix_pot + E_sedload_land_up == 0, 0,\
		C_E_soil_ls_sedload_tot / (E_sedload_pix_pot + E_sedload_land_up))						   # [] C concentration %/100
		C_E_soil_ls_sedload_land = E_sedload_land * C_E_soil_ls_conc_sedload_tot				   # [Mg C/ha] soil litter sediment flux out of pixel
		C_E_soil_ls_change_pot = E_soil_mass_change_pot * C_E_soil_ls_conc_sedload_tot			   # [Mg C/ha] if negative = soil litter loss, if positive soil litter deposition  
		
		# Stream function - diverting part of landscape soil litter load to river
		C_E_soil_ls_stream_in = C_E_soil_ls_sedload_land * (1 - self.stream_id)					   # [Mg/ha] part of soil litter load which goes into stream
		C_E_soil_ls_stream = accufractionflux(self.LDD, C_E_soil_ls_stream_in, 1)\
		+ ifthenelse(self.outflows == 1, C_E_soil_ls_sedload_land, 0)							   # [Mg/ha] eroded soil litter at outlet
		# recalculating pixel loss/deposition due to reduced pixel inflow (minus fraction which is going into stream (1 - stream_id))
		C_E_soil_ls_sedload_in = C_E_soil_ls_sedload_land * self.stream_id									 # [Mg/ha] actual soil litter influx into pixel
		self.C_E_soil_ls_change = C_E_soil_ls_change_pot - C_E_soil_ls_stream_in				   # [Mg/ha] revised soil litter change, if negative = soil loss, if + soil deposition 
		self.C_E_soil_ls_change_top = ifthenelse(self.E_soil_av_top <=0, 0,\
		max(self.E_soil_av_top * scalar(-1.) * soil_ls_C_top_conc, self.C_E_soil_ls_change))	   # [Mg C/ha]
		self.C_E_soil_ls_change_sub = ifthenelse(self.E_soil_av_top + self.E_soil_mass_change > 0,\
		ifthenelse(self.E_soil_av_top <=0, self.C_E_soil_ls_change, 0), self.C_E_soil_ls_change - self.C_E_soil_ls_change_top) # [Mg C/ha]

		self.C_E_soil_l_stream_cum = self.C_E_soil_l_stream_cum + C_E_soil_lm_stream + C_E_soil_ls_stream  # [Mg/ha] soil litter in stream
		
		# ------ Active C - Eroded/Deposited -----------------------------------------------
		act_C_top_conc = min(0.1, ifthenelse(lupy.soil_mass[0] == 0, 0, self.act_C_top / lupy.soil_mass[0]))					 # [Mg/Mg soil] upper limit 0.1 due to errors in calculations at very small SoilMass
		act_C_sub_conc = min(0.1, ifthenelse(lupy.soil_mass[1] == 0, 0, self.act_C_sub / lupy.soil_mass[1]))					 # [Mg/Mg soil]
		
		C_E_act_sedload_pix_pot = E_sedload_pix_pot\
		* (E_sed_ratio_top * act_C_top_conc + (1 - E_sed_ratio_top) * act_C_sub_conc) * self.C_E_enrich_ratio  # [Mg C/ha]
		C_E_act_sedload_in = E_sedload_land\
		* (E_sed_ratio_top * act_C_top_conc + (1 - E_sed_ratio_top) * act_C_sub_conc)  # [Mg C/ha] actual SOC sediment flux out of pixel
		C_E_act_sedload_in = max(0, upstream(self.LDD, C_E_act_sedload_in))	  # [Mg/ha] actual SOC sediment flux out of pixel above = SOC sediment flux into pixel
		C_E_act_conc_sedload_in = ifthenelse(E_sedload_land_up == 0, 0, C_E_act_sedload_in / E_sedload_land_up)	 # [MgC/Mg]		   
		C_E_act_sedload_tot = C_E_act_sedload_pix_pot + C_E_act_sedload_in									# [MgC/ha] mixing of incoming and pixel sediment
		C_E_act_conc_sedload_tot = ifthenelse(E_sedload_pix_pot + E_sedload_land_up == 0, 0,\
		C_E_act_sedload_tot / (E_sedload_pix_pot + E_sedload_land_up)) # [] C concentration %/100
		C_E_act_sedload_land = E_sedload_land * C_E_act_conc_sedload_tot		# [Mg C/ha] SOC sediment flux out of pixel
		C_E_act_change_pot = E_soil_mass_change_pot * C_E_act_conc_sedload_tot		 # [Mg C/ha] if negative = SOC loss, if positive SOC deposition	 
		
		# Stream function - diverting part of landscape active SOC load to river
		C_E_act_stream_in = C_E_act_sedload_in * (1 - self.stream_id)						  # [Mg/ha] part of landscape sediment load which goes into stream
		C_E_act_stream = accufractionflux(self.LDD, C_E_act_stream_in, 1) + ifthenelse(self.outflows == 1, C_E_act_sedload_land, 0)				   # [Mg/ha]
		# recalculating pixel loss/deposition due to reduced pixel inflow (minus fraction which is going into stream (1 - stream_id))
		C_E_act_sedload_in = C_E_act_sedload_in * self.stream_id							# [Mg/ha] actual active SOC influx into pixel
		#self.C_E_act_change = C_E_act_sedload_in - C_E_act_sedload_land				 # [Mg/ha] revised active SOC change, if negative = soil loss, if + soil deposition 
		self.C_E_act_change = C_E_act_change_pot - C_E_act_stream_in					# [Mg/ha] revised active SOC change, if negative = soil loss, if + soil deposition 
		self.C_E_active_change_top = ifthenelse(self.E_soil_av_top <= 0, 0,\
		max(self.E_soil_av_top * scalar(-1.)* act_C_top_conc, self.C_E_act_change)) # [Mg C/ha]
		
		self.C_E_active_change_sub = ifthenelse(self.E_soil_av_top + self.E_soil_mass_change > 0,\
		ifthenelse(self.E_soil_av_top <=0, self.C_E_act_change, 0), self.C_E_act_change - self.C_E_active_change_top) # [Mg C/ha]
		
		# ------ Slow C - Eroded/Deposited -----------------------------------------------
		slow_C_top_conc = min(0.2, ifthenelse(lupy.soil_mass[0] == 0, 0, self.slow_C_top / lupy.soil_mass[0]))		# [Mg/Mg soil]
		Slow_C_sub_conc = min(0.2, ifthenelse(lupy.soil_mass[1] == 0, 0, self.slow_C_sub / lupy.soil_mass[1]))		# [Mg/Mg soil]
		
		C_E_slow_sedload_pix_pot = E_sedload_pix_pot\
		* (E_sed_ratio_top * slow_C_top_conc + (1 - E_sed_ratio_top) * Slow_C_sub_conc) * self.C_E_enrich_ratio	 # [Mg C/ha]
		
		C_E_slow_sedload_in = E_sedload_land\
		* (E_sed_ratio_top * slow_C_top_conc + (1 - E_sed_ratio_top) * Slow_C_sub_conc)	 # [Mg C/ha]
		
		C_E_slow_sedload_in = max(0, upstream(self.LDD, C_E_slow_sedload_in))			# [Mg/ha] actual SOC sediment flux out of pixel above = SOC sediment flux into pixel
		C_E_slow_conc_sedload_in = ifthenelse(E_sedload_land_up ==0, 0, C_E_slow_sedload_in / E_sedload_land_up)  # [MgC/Mg]		
		C_E_slow_sedload_tot = C_E_slow_sedload_pix_pot + C_E_slow_sedload_in								 # [MgC/ha] mixing of incoming and pixel sediment
		C_E_slow_conc_sedload_tot = ifthenelse(E_sedload_pix_pot + E_sedload_land_up == 0, 0,\
		C_E_slow_sedload_tot / (E_sedload_pix_pot + E_sedload_land_up)) # [] C concentration %/100
		
		C_E_slow_sedload_land = E_sedload_land * C_E_slow_conc_sedload_tot		# [Mg C/ha] SOC sediment flux out of pixel
		C_E_slow_change_pot = E_soil_mass_change_pot * C_E_slow_conc_sedload_tot	 # [Mg C/ha] potential change, if negative = SOC loss, if positive SOC deposition  
		
		# Stream function - diverting part of landscape active SOC load to river
		C_E_slow_stream_in = C_E_slow_sedload_in * (1 - self.stream_id)							# [Mg/ha] part of landscape sediment load which goes into stream
		C_E_slow_stream = accufractionflux(self.LDD, C_E_slow_stream_in, 1)\
		+ ifthenelse(self.outflows == 1, C_E_slow_sedload_land, 0)				  # [Mg/ha]
		
		# recalculating pixel loss/deposition due to reduced pixel inflow (minus fraction which is going into stream (1 - stream_id))
		C_E_slow_sedload_in = C_E_slow_sedload_in * self.stream_id							  # [Mg/ha] actual slow SOC influx into pixel
		#self.C_E_slow_change = C_E_slow_sedload_in - C_E_slow_sedload_land					  # [Mg/ha] revised slow SOC change, if negative = soil loss, if + soil deposition 
		self.C_E_slow_change = C_E_slow_change_pot - C_E_slow_stream_in						 # [Mg/ha] revised slow SOC change, if negative = soil loss, if + soil deposition 
		self.C_E_slow_change_top = ifthenelse(self.E_soil_av_top <=0, 0,\
		max(self.E_soil_av_top * scalar(-1.)* slow_C_top_conc, self.C_E_slow_change)) # [Mg C/ha]
		
		self.C_E_slow_change_sub = ifthenelse(self.E_soil_av_top + self.E_soil_mass_change > 0,\
		ifthenelse(self.E_soil_av_top <=0, self.C_E_slow_change, 0), self.C_E_slow_change - self.C_E_slow_change_top) # [Mg C/ha]
		
		# ------ Passive C - Eroded/Deposited -----------------------------------------------
		pass_C_top_conc = min(0.3, ifthenelse(lupy.soil_mass[0] == 0, 0, self.pass_C_top / lupy.soil_mass[0]))		# [Mg/Mg soil]
		pass_C_sub_conc = min(0.3, ifthenelse(lupy.soil_mass[1] == 0, 0, self.pass_C_sub / lupy.soil_mass[1]))		# [Mg/Mg soil]
		
		C_E_pass_sedload_pix_pot = E_sedload_pix_pot\
		* (E_sed_ratio_top * pass_C_top_conc + (1 - E_sed_ratio_top) * pass_C_sub_conc) * self.C_E_enrich_ratio	 # [Mg C/ha]
		
		C_E_pass_sedload_in = E_sedload_land * (E_sed_ratio_top * pass_C_top_conc + (1 - E_sed_ratio_top) * pass_C_sub_conc)  # [Mg C/ha]
		C_E_pass_sedload_in = max(0, upstream(self.LDD, C_E_pass_sedload_in))			# [Mg/ha] actual SOC sediment flux out of pixel above = SOC sediment flux into pixel
		C_E_pass_conc_sedload_in = ifthenelse(E_sedload_land_up ==0, 0, C_E_pass_sedload_in / E_sedload_land_up)  # [MgC/Mg]		
		C_E_pass_sedload_tot = C_E_pass_sedload_pix_pot + C_E_pass_sedload_in								 # [MgC/ha] mixing of incoming and pixel sediment
		C_E_pass_conc_sedload_tot = ifthenelse(E_sedload_pix_pot + E_sedload_land_up == 0, 0, C_E_pass_sedload_tot / (E_sedload_pix_pot + E_sedload_land_up)) # [] C concentration %/100
		C_E_pass_sedload_land = E_sedload_land * C_E_pass_conc_sedload_tot		# [Mg C/ha] SOC sediment flux out of pixel
		C_E_pass_change_pot = E_soil_mass_change_pot * C_E_pass_conc_sedload_tot	 # [Mg C/ha] potential change, if negative = SOC loss, if positive SOC deposition  
		
		# Stream function - diverting part of landscape active SOC load to river
		C_E_pass_stream_in = C_E_pass_sedload_in * (1 - self.stream_id)					   # [Mg/ha] part of landscape sediment load which goes into stream
		C_E_pass_stream = accufractionflux(self.LDD, C_E_pass_stream_in, 1)\
		+ ifthenelse(self.outflows == 1, C_E_pass_sedload_land, 0)			 # [Mg/ha]
		
		# recalculating pixel loss/deposition due to reduced pixel inflow (minus fraction which is going into stream (1 - stream_id))
		C_E_pass_sedload_in = C_E_pass_sedload_in * self.stream_id						 # [Mg/ha] actual passive SOC influx into pixel
		#self.C_E_pass_change = C_E_pass_sedload_in - C_E_pass_sedload_land			  # [Mg/ha] revised passive SOC change, if negative = soil loss, if + soil deposition 
		self.C_E_pass_change = C_E_pass_change_pot - C_E_pass_stream_in				 # [Mg/ha] revised passive SOC change, if negative = soil loss, if + soil deposition 
		
		self.C_E_pass_change_top = ifthenelse(self.E_soil_av_top <=0, 0,\
		max(self.E_soil_av_top * scalar(-1.)* pass_C_top_conc, self.C_E_pass_change)) # [Mg C/ha]
		
		self.C_E_passive_change_sub = ifthenelse(self.E_soil_av_top + self.E_soil_mass_change > 0,\
		ifthenelse(self.E_soil_av_top <=0, self.C_E_pass_change, 0),\
		self.C_E_pass_change - self.C_E_pass_change_top) # [Mg C/ha]
		
		# ------ C - Eroded/Deposited sumary -----------------------------------------------
		self.C_E_change_pot = C_E_act_change_pot + C_E_slow_change_pot + C_E_pass_change_pot\
		+ C_E_soil_lm_change_pot + C_E_soil_ls_change_pot  # [Mg/ha] without surface litter and stream diversion 
		
		self.C_E_change_pot_cum = self.C_E_change_pot_cum + self.C_E_change_pot
		C_E_change_pot_conc_cum = ifthenelse(self.E_soil_mass_change_pot_cum == 0, 0,\
		self.C_E_change_pot_cum / self.E_soil_mass_change_pot_cum)	  # [] average C concentration of eroded material
		
		self.C_eroded = self.C_E_act_change + self.C_E_slow_change + self.C_E_pass_change\
		+ self.C_E_soil_lm_change + self.C_E_soil_ls_change + self.C_E_surf_lm_change + self.C_E_surf_ls_change # [Mg/ha] 
		
		self.C_eroded_cum = self.C_eroded_cum + self.C_eroded	 # [Mg/ha]
		C_eroded_conc_cum = ifthenelse(self.E_soil_mass_change_cum == 0, 0,\
		self.C_eroded_cum / self.E_soil_mass_change_cum)	# [] average C concentration of eroded material
		
		self.C_E_stream = C_E_act_stream + C_E_slow_stream + C_E_pass_stream + C_E_soil_lm_stream\
		+ C_E_soil_ls_stream + C_E_surf_lm_stream + C_E_surf_lm_stream # [Mg C/ha] 
		
		self.C_E_stream_per_pix = self.C_E_stream / 10000 * self.pixel_size			   # [Mg/d] total C input into stream
		self.C_E_stream_per_pix_cum = self.C_E_stream_per_pix_cum + self.C_E_stream_per_pix		 # [Mg] cumulative total C input into stream
		self.C_E_conc_sed_stream = ifthenelse(E_sedload_stream_per_pix == 0, 0,\
		self.C_E_stream_per_pix / E_sedload_stream_per_pix)	 # [MgC/Mg] average C concentration in sediment material of all stream inputs
		
		C_E_conc_stream = ifthenelse(self.W_stream == 0, 0, self.C_E_stream / 0.01 / scalar(self.W_stream))			# [g/L] concentration of organci C in stream
		
		
		if lupy.nitrogenOnFlag == True:
			# ------ SurfaceLitter_N - Eroded/Deposited -----------------------------------------------
		
			#------Eroded N material: Simplified calculation based on C movement -----------
			N_E_surf_lm_stream = accufractionflux(self.LDD, C_E_surf_lm_stream_in / self.CN_surf_litter_metab, 1)	# [Mg] amount of surface litter in stream at outlet
			N_E_surf_ls_stream = accufractionflux(self.LDD, C_E_surf_ls_stream_in / self.CN_struc, 1)			  # [Mg] amount of surface litter in stream at outlet
		
			N_E_soil_lm_stream = accufractionflux(self.LDD, C_E_soil_lm_stream_in / self.CN_surf_litter_metab, 1)	   # [Mg] amount of Soil litter in stream at outlet
			N_E_soil_ls_stream = accufractionflux(self.LDD, C_E_soil_ls_stream_in / self.CN_struc, 1)				 # [Mg] amount of soil litter in stream at outlet
		
			N_E_act_stream = accufractionflux(self.LDD, C_E_act_stream_in / self.CN_act, 1)			 # [Mg] amount of active SOM in stream at outlet
			N_E_slow_stream = accufractionflux(self.LDD, C_E_slow_stream_in / self.CN_slow, 1)				  # [Mg] amount of slow SOM in stream at outlet
			N_E_pass_stream = accufractionflux(self.LDD, C_E_pass_stream_in / self.CN_pass, 1)		 # [Mg] amount of passive SOM in stream at outlet
		
			self.N_E_stream = N_E_act_stream + N_E_slow_stream + N_E_pass_stream\
			+ N_E_soil_lm_stream + N_E_soil_ls_stream + N_E_surf_lm_stream + N_E_surf_lm_stream # [Mg N/ha] 
			
			self.N_E_stream_per_pix = self.N_E_stream / 10000 * self.pixel_size			   # [Mg/d] total N input into stream
			self.N_E_stream_per_pix_cum = self.N_E_stream_per_pix_cum + self.N_E_stream_per_pix		# [Mg] cumulative total N input into stream
		
		#------------------------------------------------------------------------------------------
		# ------ mineral N translocation in run-off -----------------------------------------------
			N_overflow = 0

			N_E_wat_pix_pot_sl1 = E_sedload_pix_pot / (self.depth_sl_1 * self.bd_top * 100) * self.N_wat_sl1 + N_overflow # [Mg/ha] mineral N in Runoff from pixel eroded material and overflow
			N_E_wat = accufractionflux(self.LDD, N_E_wat_pix_pot_sl1, self.stream_id)					# [Mg/ha] potential mineral N in Runoff_land
			N_E_wat_conc = ifthenelse(self.landscape_runoff_mm == 0, 0, N_E_wat / 0.00001 / self.landscape_runoff_mm) # [mg/L] concentration of mineral N in stream		 
			self.N_inf_runon = max(0, min(N_E_wat, self.inf_pot_sl1 * N_E_wat_conc / 0.00001))			# [Mg/ha] actual N infiltration from run-on
			#N_E_wat_stream_in = N_E_wat_pix_pot_sl1 * (1 - self.stream_id)								# [Mg/ha] part of mineral N load which goes into stream
			N_E_wat_stream_in = accufractionstate(self.LDD, N_E_wat_pix_pot_sl1, self.stream_id)		# [Mg/ha] mineral N in stream
			N_E_wat_stream = accufractionflux(self.LDD, N_E_wat_stream_in, 1)							# [Mg/ha] mineral N in stream
			N_E_wat_stream_per_pix = N_E_wat_stream / 10000 * self.pixel_size							# [Mg/d] mineral N in stream
			self.N_E_wat_stream_per_pix_cum = self.N_E_wat_stream_per_pix_cum + N_E_wat_stream_per_pix	# [Mg] cumulative mineral N in stream
			N_E_wat_conc_stream = ifthenelse(self.W_stream == 0, 0, N_E_wat_stream / 0.00001 / scalar(self.W_stream))  # [mg/L] concentration of mineral N in stream	  
		
		
		if lupy.phosphorusOnFlag == True:
			#------Eroded P material: Simplified calculation based on C movement -----------
			P_E_surf_lm_stream = accufractionflux(self.LDD, C_E_surf_lm_stream_in / self.CP_surf_litter_metab, 1)	# [Mg] amount of surface litter in stream at outlet
			P_E_surf_ls_stream = accufractionflux(self.LDD, C_E_surf_ls_stream_in / self.CP_struc, 1)			  # [Mg] amount of surface litter in stream at outlet
		
			P_E_soil_lm_stream = accufractionflux(self.LDD, C_E_soil_lm_stream_in / self.CP_surf_litter_metab, 1)	   # [Mg] amount of soil litter in stream at outlet
			P_E_soil_ls_stream = accufractionflux(self.LDD, C_E_soil_ls_stream_in / self.CP_struc, 1)				 # [Mg] amount of soil litter in stream at outlet
		
			P_E_act_stream = accufractionflux(self.LDD, C_E_act_stream_in / self.CP_act, 1)			 # [Mg] amount of active SOM in stream at outlet
			P_E_slow_stream = accufractionflux(self.LDD, C_E_slow_stream_in / self.CP_slow, 1)				  # [Mg] amount of slow SOM in stream at outlet
			P_E_pass_stream = accufractionflux(self.LDD, C_E_pass_stream_in / self.CP_pass, 1)		 # [Mg] amount of passive SOM in stream at outlet
		
			self.P_E_stream = P_E_act_stream + P_E_slow_stream + P_E_pass_stream\
			+ P_E_soil_lm_stream + P_E_soil_ls_stream + P_E_surf_lm_stream + P_E_surf_lm_stream # [Mg N/ha] 
			
			self.P_E_stream_per_pix = self.P_E_stream / 10000 * self.pixel_size			   # [Mg/d] total N input into stream
			self.P_E_stream_per_pix_cum = self.P_E_stream_per_pix_cum + self.P_E_stream_per_pix		# [Mg] cumulative total N input into stream
		
		# ------ mineral P translocation in run-off -----------------------------------------------
			P_overflow = 0
			
			P_E_wat_pot_sl1_per_pix = E_sedload_pix_pot / (self.depth_sl_1 * self.bd_top * 100) * self.P_wat_sl1 + P_overflow # [Mg/ha] mineral P in Runoff from eroded pixel material and overflow
			P_E_wat = accufractionflux(self.LDD, P_E_wat_pot_sl1_per_pix, self.stream_id)					# [Mg/ha] potential mineral P in Runoff_land
			P_E_wat_conc = ifthenelse(self.landscape_runoff_mm == 0, 0, P_E_wat / 0.00001 / self.landscape_runoff_mm) # [mg/L] concentration of mineral P in stream		 
			self.P_inf_runon = max(0, min(P_E_wat, self.inf_pot_sl1 * P_E_wat_conc / 0.00001))	 # [Mg/ha] actual P infiltration from run-on
			#P_E_wat_stream_in = P_E_wat_pot_sl1_per_pix * (1 - self.stream_id)								   # [Mg/ha] part of mineral P load which goes into stream
			P_E_wat_stream_in = accufractionstate(self.LDD, P_E_wat_pot_sl1_per_pix, self.stream_id)		 # [Mg/ha] mineral P in stream
			P_E_wat_stream = accufractionflux(self.LDD, P_E_wat_stream_in, 1)						 # [Mg/ha] mineral P in stream
			P_E_wat_stream_per_pix = P_E_wat_stream / 10000 * self.pixel_size							   # [Mg/d] mineral P in stream
			self.P_E_wat_stream_per_pix_cum = self.P_E_wat_stream_per_pix_cum + P_E_wat_stream_per_pix				  # [Mg] cumulative mineral P in stream
			P_E_wat_conc_stream = ifthenelse(self.W_stream == 0, 0, P_E_wat_stream / 0.00001 / scalar(self.W_stream))	  # [mg/L] concentration of mineral P in stream		 
		
		# ------ mineral K translocation in run-off -----------------------------------------------
		if lupy.potassiumOnFlag == True:
			K_overflow = 0
			K_E_wat_pix_pot_sl1 = E_sedload_pix_pot / (self.depth_sl_1 * self.bd_top * 100) * self.K_wat_sl1 + K_overflow # [Mg/ha] mineral P in Runoff from eroded pixel material and overflow

			K_E_wat = accufractionflux(self.LDD, K_E_wat_pix_pot_sl1, self.stream_id)					# [Mg/ha] potential mineral K in Runoff_land
			K_E_wat_conc = ifthenelse(self.landscape_runoff_mm == 0, 0, K_E_wat / 0.00001 / self.landscape_runoff_mm) # [mg/L] concentration of mineral K in stream		 
			self.K_inf_runon = max(0, min(K_E_wat, self.inf_pot_sl1 * K_E_wat_conc / 0.00001))	 # [Mg/ha] actual K infiltration from run-on
			K_E_wat_stream_in = accufractionstate(self.LDD, K_E_wat_pix_pot_sl1, self.stream_id)		 # [Mg/ha] mineral K in stream
			K_E_wat_stream = accufractionflux(self.LDD, K_E_wat_stream_in, 1)						 # [Mg/ha] mineral K in stream
			K_E_wat_stream_per_pix = K_E_wat_stream / 10000 * self.pixel_size							   # [Mg/d] mineral K in stream
			self.K_E_wat_stream_per_pix_cum = self.K_E_wat_stream_per_pix_cum + K_E_wat_stream_per_pix				  # [Mg] cumulative mineral K in stream
			K_E_wat_conc_stream = ifthenelse(self.W_stream == 0, 0, K_E_wat_stream / 0.00001 / scalar(self.W_stream))	  # [mg/L] concentration of mineral K in stream		 

		# ------ Litter update for erosion loss ----------------------------------------------------
		self.surf_lm_C = lupy.surf_lit_met_c_t + self.C_E_surf_lm_change # [Mg/ha]
		# self.surf_lm_N = lupy.SurfLitterMetab_N_T + self.C_E_surf_lm_change / self.CN_surf_litter_metab
		self.surf_lm_N = lupy.surf_lit_met_n_t + self.C_E_surf_lm_change / self.CN_surf_litter_metab
		self.surf_lm_P = lupy.SurfLitterMetab_P_T + self.C_E_surf_lm_change / self.CP_surf_litter_metab
		
		self.surf_ls_C = lupy.surf_lit_struc_c_t + self.C_E_surf_ls_change
		self.surf_ls_N = lupy.SurfLitterStruc_N_T + self.C_E_surf_ls_change / self.CN_struc
		self.surf_ls_P = lupy.SurfLitterStruc_P_T + self.C_E_surf_ls_change / self.CP_struc
		
		self.soil_lm_C_top = ifthenelse(self.tops_depth == 0, 0, max(0, lupy.lit_met_c_t[0] + self.C_E_soil_lm_change_top))
		self.soil_lm_N_top = ifthenelse(self.tops_depth == 0, 0, max(0, lupy.lit_met_n_t[0] + self.C_E_soil_lm_change_top / self.CN_target_metab))  # [Mg/ha]
		self.soil_lm_P_top = ifthenelse(self.tops_depth == 0, 0, max(0, lupy.lit_met_p_t[0] + self.C_E_soil_lm_change_top / self.CP_surf_litter_metab))	# [Mg/ha]

		self.soil_ls_C_top = ifthenelse(self.tops_depth == 0, 0, max(0, lupy.lit_struc_c_t[0] + self.C_E_soil_ls_change_top))	   # [Mg/ha]
		self.soil_ls_N_top = ifthenelse(self.tops_depth == 0, 0, max(0, lupy.lit_struc_n_t[0] + self.C_E_soil_ls_change_top / self.CN_struc))	 # [Mg/ha]
		self.soil_ls_P_top = ifthenelse(self.tops_depth == 0, 0, max(0, lupy.lit_struc_p_t[0] + self.C_E_soil_ls_change_top / self.CP_struc))	 # [Mg/ha]
		
		self.soil_lm_C_sub = max(0, lupy.lit_met_c_t[1] + self.C_E_soil_lm_change_sub)	# [Mg/ha]
		self.soil_lm_N_sub = max(0, lupy.lit_met_n_t[1] + self.C_E_soil_lm_change_sub / self.CN_target_metab)  # [Mg/ha]
		self.soil_lm_P_sub = max(0, lupy.lit_met_p_t[1] + self.C_E_soil_lm_change_sub / self.CP_surf_litter_metab)  # [Mg/ha]

		self.soil_ls_C_sub = max(0, lupy.lit_struc_c_t[1] + self.C_E_soil_ls_change_sub)	  # [Mg/ha]
		self.soil_ls_N_sub = max(0, lupy.lit_struc_n_t[1] + self.C_E_soil_ls_change_sub / self.CN_struc)	# [Mg/ha]
		self.soil_ls_P_sub = max(0, lupy.lit_struc_p_t[1] + self.C_E_soil_ls_change_sub / self.CP_struc)	# [Mg/ha]
 
		# ---------- SOM update for erosion loss ------------------------------
		self.act_C_top = ifthenelse(self.tops_depth == 0, 0,\
		max(0, lupy.act_c[0] + self.C_E_active_change_top))	 # [Mg/ha]

		self.slow_C_top = ifthenelse(self.tops_depth == 0, 0,\
		max(0, lupy.slow_c[0] + self.C_E_slow_change_top)) # [Mg/ha]

		self.pass_C_top =ifthenelse(self.tops_depth == 0, 0,\
		max(0, lupy.pass_c[0]  + self.C_E_pass_change_top))

		self.act_N_top = ifthenelse(self.tops_depth == 0, 0,\
		max(0, lupy.act_n[0] + self.C_E_active_change_top / self.CN_act)) # [Mg/ha]

		self.slow_N_top = ifthenelse(self.tops_depth == 0, 0,\
		max(0, lupy.slow_n[0] + self.C_E_slow_change_top / self.CN_slow)) # [Mg/ha]

		self.pass_N_top = ifthenelse(self.tops_depth == 0, 0,\
		max(0, lupy.pass_n[0] + self.C_E_pass_change_top / self.CN_pass)) # [Mg/ha]

		self.act_P_top = ifthenelse(self.tops_depth == 0, 0,\
		max(0, lupy.act_p[0] + self.C_E_active_change_top / self.CP_act)) # [Mg/ha]
		
		self.slow_P_top = ifthenelse(self.tops_depth == 0, 0,\
		max(0, lupy.slow_p[0] + self.C_E_slow_change_top / self.CP_slow)) # [Mg/ha]
		
		self.pass_P_top = ifthenelse(self.tops_depth == 0, 0,\
		max(0, lupy.pass_p[0]  + self.C_E_pass_change_top / self.CP_pass)) # [Mg/ha]

		self.act_C_sub = max(0, lupy.act_c[1] + self.C_E_active_change_sub)	 # [Mg/ha]
		self.slow_C_sub = max(0, lupy.slow_c[1] + self.C_E_slow_change_sub) # [Mg/ha]
		self.pass_C_sub = max(0, lupy.pass_c[1] + self.C_E_passive_change_sub)	# [Mg/ha]

		self.act_N_sub = max(0, lupy.act_n[1] + self.C_E_active_change_sub / self.CN_act) # [Mg/ha]
		self.slow_N_sub = max(0, lupy.slow_n[1] + self.C_E_slow_change_sub / self.CN_slow) # [Mg/ha]
		self.pass_N_sub = max(0, lupy.pass_n[1] + self.C_E_passive_change_sub / self.CN_pass) # [Mg/ha]

		self.act_P_sub = max(0, lupy.act_p[1] + self.C_E_active_change_sub / self.CP_act) # [Mg/ha]
		self.slow_P_sub = max(0, lupy.slow_p[1] + self.C_E_slow_change_sub / self.CP_slow) # [Mg/ha]
		self.pass_P_sub = max(0, lupy.pass_p[1] + self.C_E_passive_change_sub / self.CP_pass)		 

		
		############# Exports to lucia ##########################
		# ------ Soil horizons -----------------------------
		lupy.thickness[0] = self.tops_depth
		lupy.thickness[1] = self.subs_depth		
		lupy.soil_mass[0] = self.top_soil_mass
		lupy.soil_mass[1] = self.sub_soil_mass 
		lupy.sand[0] = self.sand_sl1
		lupy.sand[1] = self.sand_sl2
		lupy.clay[0] = self.clay_sl1
		lupy.clay[1] = self.clay_sl2

		# ------- Erosion and Stream -----------------------
		lupy.streams_map = self.streams_map
		lupy.cov_fac = self.surf_cover_factor
		lupy.beta_erodibility = self.beta_erodibility
		lupy.E_q_dis = E_q_dis
		lupy.manning = manning
		lupy.manning_flux = manning_flux
		lupy.E_flow_velo = E_flow_velo
		lupy.E_water_d = E_water_d
		lupy.E_sed_cap_trans = E_sed_cap_trans
		lupy.E_sed_mass_detach_free_through = self.E_sed_mass_detach_free_through
		lupy.E_sed_mass_detach_can_through = self.E_sed_mass_detach_can_through
		lupy.E_s_mass_det_cum = self.E_s_mass_det_cum
		lupy.E_sed_conc_cap_entrain = E_sed_conc_cap_entrain
		lupy.E_sedload_land = E_sedload_land
		lupy.E_soil_mass_change = self.E_soil_mass_change
		lupy.E_soil_mass_change_cum = self.E_soil_mass_change_cum
		lupy.W_stream = self.W_stream
		lupy.W_stream_m3s = self.W_stream_m3s
		lupy.W_stream_m3 = self.W_stream_m3
		lupy.W_stream_cum_m3 = self.W_stream_cum_m3
		lupy.E_sedload_stream_per_pix = E_sedload_stream_per_pix
		lupy.E_sedload_stream_per_pix_cum = E_sedload_stream_per_pix_cum
		lupy.E_sed_conc_stream = E_sed_conc_stream

		lupy.C_E_surf_l_stream_cum_per_pix = self.C_E_surf_l_stream_cum_per_pix
		lupy.C_E_stream_per_pix = self.C_E_stream_per_pix
		lupy.C_E_stream_per_pix_cum = self.C_E_stream_per_pix_cum
		lupy.C_E_conc_sed_stream = self.C_E_conc_sed_stream
		lupy.N_E_stream_per_pix_cum = self.N_E_stream_per_pix_cum
		lupy.P_E_stream_per_pix_cum = self.P_E_stream_per_pix_cum
		lupy.N_E_wat_conc_stream = N_E_wat_conc_stream
		lupy.N_E_wat_stream_per_pix = N_E_wat_stream_per_pix
		lupy.N_E_wat_stream_per_pix_cum = self.N_E_wat_stream_per_pix_cum
		lupy.P_E_wat_conc_stream = P_E_wat_conc_stream
		lupy.P_E_wat_stream_per_pix = P_E_wat_stream_per_pix
		lupy.P_E_wat_stream_per_pix_cum = self.P_E_wat_stream_per_pix_cum
		lupy.K_E_wat_conc_stream = K_E_wat_conc_stream
		lupy.K_E_wat_stream_per_pix = K_E_wat_stream_per_pix
		lupy.K_E_wat_stream_per_pix_cum = self.K_E_wat_stream_per_pix_cum
		lupy.C_eroded_cum = self.C_eroded_cum

		# Compatibility with outputs from build in LUCIA-erosion module
		lupy.soil_loss_cm = self.E_soil_mass_change_cum			   # [Mg/ha] net balance between loss and deposition
		lupy.soil_loss_pr = self.E_soil_mass_change				   # [Mg/ha] net balance between loss and deposition

		# Temporary test outputs		
		lupy.Test1 = self.SlopeDegrees
		lupy.Test2 = self.C_E_soil_lm_change
		lupy.Test3 = self.C_E_soil_ls_change

		#self.report(self.E_soil_mass_change_cum, "EMCh") # does not work
		#lupy.report(self.E_soil_mass_change_cum, "EMCh")
