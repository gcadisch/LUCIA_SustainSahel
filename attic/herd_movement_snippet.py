


	# def __init__(self):
	#	  # whatever class initialization code you need goes here
	#	  IC_Initial.readListInitialisation(self)

	#	  self.grazing_priority_by_herd = {}
	#	  self.lowest_priority_for_grazing = {}
	#	  self.highest_priority_for_grazing = {}
	#	  self.grazed_paddock_by_herd = {}
	#	  self.pasture_demand_by_herd = {}
	#	  self.move_herd = {}
	#	  self.exclude_zeros = {}
	#	  self.max_ed_cp_agb = {}
	#	  self.hi_pri_max_cps = {}
	#	  self.hi_pri_max_cp_bool = {}
	#	  self.unique_hi_pri_max_cp = {}
	#	  self.hi_pri_max_cp = {}
	#	  self.body_weight_by_herd = {}
	#	  # add initialization of additional variables here...

	# def initial(self, lupy):
	#	  for loopIndex in range(lupy.IC_rounds):
	#		  # edfrac... are switches that need to be land use-specific (GUI)
	#		  # they can be used to restrict grazing on specific LU or plant parts
	#		  #===================================================================
	#		  # self.edFrac_lv_L[loopIndex] = scalar(1.0)
	#		  # self.edFrac_st_L[loopIndex] = scalar(1.0)
	#		  # self.edFrac_so_L[loopIndex] = scalar(1.0)
	#		  #===================================================================
	#		  self.grazingLUT = ("grazing.lut")
	#		  self.edFrac_lv_L[loopIndex] = lookupscalar(self.grazingLUT, 1, lupy.LandCoverList[loopIndex])
	#		  self.edFrac_st_L[loopIndex] = lookupscalar(self.grazingLUT, 2, lupy.LandCoverList[loopIndex])
	#		  self.edFrac_so_L[loopIndex] = lookupscalar(self.grazingLUT, 3, lupy.LandCoverList[loopIndex])
			
	#		  # These are for initialisation, in dynamic values come from lut
	#		  lupy.NTar_lv_L[loopIndex] = scalar(0.01)
	#		  lupy.PTar_lv_L[loopIndex] = scalar(0.001)
	#		  lupy.KTar_lv_L[loopIndex] = scalar(0.01)
	#		  lupy.Leaf_Lignin_L[loopIndex] = scalar(0.05)
	#		  lupy.NTar_so_L[loopIndex] = scalar(0.01)
	#		  lupy.PTar_so_L[loopIndex] = scalar(0.001)
	#		  lupy.KTar_so_L[loopIndex] = scalar(0.01)
	#		  lupy.NTar_st_L[loopIndex] = scalar(0.01)
	#		  lupy.PTar_st_L[loopIndex] = scalar(0.001)
	#		  lupy.KTar_st_L[loopIndex] = scalar(0.01)
	#		  lupy.Stem_Lignin_L[loopIndex] = scalar(0.15) 
			
	#		  #===================================================================
	#		  # self.grazed_lv_lignin_L[loopIndex] = scalar(0)
	#		  # self.grazed_so_lignin_L[loopIndex] = scalar(0)
	#		  # self.grazed_st_lignin_L[loopIndex] = scalar(0)
	#		  # self.grazed_so_mass_L[loopIndex] = scalar(0.0)
	#		  # self.grazed_st_mass_L[loopIndex] = scalar(0.0)
	#		  #===================================================================

	#	  self.total_pasture_demand = lupy.RainMap * 0

	#	  # self.pasture_depleted = readmap('H:\Savanna friends\Modelling\Case studies\Savanna_CaseStudy_BanTat -Large_pixels\Baseline\maps\past_depl_ini')
	#	  bool_false_map = lupy.AreaMap * 0
	#	  self.pasture_depleted = bool_false_map
			
	#	  # Need to run this function to get ed_CP_AGB
	#	  self.Grazing(lupy, loopIndex)
	#	  # lupy.report(self.edible_CP_AGB, "edcpagb") # correct
		
	#	  for herd_id in lupy.herd_ids:
	#		  self.move_herd[herd_id] = lupy.RainMap * 0

	#		  # ------- Identify grazed paddock by CP_AGB and MPMAS priority
	#		  # Priority is set to lowest level after pasture depletion, \
	#		  # i.e. every pixel will be grazed only once per MPMAS round
	#		  # lupy.report(lupy.grazing_priority_by_herd[herd_id], "test" + herd_id)
	#		  self.grazing_priority_by_herd[herd_id] = lupy.grazing_priority_by_herd[herd_id]
	#		  # lupy.report(self.grazing_priority_by_herd[herd_id], "gpr" + herd_id + "_")
	#		  self.lowest_priority_for_grazing[herd_id] = mapmaximum(self.grazing_priority_by_herd[herd_id]) * lupy.RainMap
	#		  # lupy.report(self.lowest_priority_for_grazing[herd_id], "lpr" + herd_id + "_")

	#		  self.grazing_priority_by_herd[herd_id] = ifthenelse(self.pasture_depleted == 1, \
	#		  scalar(self.lowest_priority_for_grazing[herd_id]) + 1, \
	#		  scalar(self.grazing_priority_by_herd[herd_id]))
	#		  # lupy.report(self.grazing_priority_by_herd[herd_id], herd_id + "grzpr")
	#		  # lupy.report(self.grazing_priority_by_herd[herd_id], herd_id + "grzpr")

	#		  self.exclude_zeros[herd_id] = ifthenelse(self.grazing_priority_by_herd[herd_id] == 0, \
	#		  mapmaximum(self.grazing_priority_by_herd[herd_id]) + 1, \
	#		  self.grazing_priority_by_herd[herd_id])
	#		  # lupy.report(self.exclude_zeros[herd_id], herd_id + "exzer")
			
	#		  # Boolean map per herd with all pixels of highest priority
	#		  self.highest_priority_for_grazing[herd_id] = \
	#		  ifthenelse(self.exclude_zeros[herd_id] == \
	#		  mapminimum(self.exclude_zeros[herd_id]), \
	#		  boolean(1), 0)
	#		  # lupy.report(self.highest_priority_for_grazing[herd_id], herd_id + "hipri")
			
	#		  # Identify highest ed_cp_agb value per class and assign this value to the entire class
	#		  self.max_ed_cp_agb[herd_id] = areamaximum(self.edible_CP_AGB, self.highest_priority_for_grazing[herd_id])
	#		  # lupy.report(self.max_ed_cp_agb[herd_id], herd_id + "m_ecp")

	#		  # Select all cells of highest priority that have highest ed_cp_agb
	#		  self.hi_pri_max_cps[herd_id] = ifthenelse(self.highest_priority_for_grazing[herd_id] == 1, \
	#		  ifthenelse(self.edible_CP_AGB == self.max_ed_cp_agb[herd_id], self.max_ed_cp_agb[herd_id], 0), 0)
	#		  # lupy.report(self.hi_pri_max_cps[herd_id], herd_id + "pr_cp")
			
	#		  # Select one cell if there are several with same hi_pri_max_cp[herd_id] value
	#		  self.hi_pri_max_cp_bool[herd_id] = ifthenelse(self.hi_pri_max_cps[herd_id] > 0, boolean(1), 0)
	#		  # lupy.report(self.hi_pri_max_cp_bool[herd_id],  herd_id + "hipmb") 
			
	#		  self.unique_hi_pri_max_cp[herd_id] = uniqueid(self.hi_pri_max_cp_bool[herd_id])
	#		  # lupy.report(self.unique_hi_pri_max_cp[herd_id], herd_id + "uhpr")
			
	#		  self.hi_pri_max_cp[herd_id] = ifthenelse(self.unique_hi_pri_max_cp[herd_id] == 1, boolean(1), 0)	# + lupy.RainMap * 0
	#		  # lupy.report(self.hi_pri_max_cp[herd_id], herd_id + "best")

	#		  self.grazed_paddock_by_herd[herd_id] = self.hi_pri_max_cp[herd_id]
	#		  # lupy.report(self.grazed_paddock_by_herd[herd_id], herd_id + "padd")

	#		  # we need to find a better way to communicate variables like grazed_paddock_by_herd
	#		  # with other components that need them; right now we're going to patch it through
	#		  # via lucia.py
	#		  lupy.grazed_paddock_by_herd[herd_id] = self.grazed_paddock_by_herd[herd_id]
	#	  #		# print("HERD MANAGEMENT DEBUG: Initializing grazing priority (to zero) for herd id " + str(herd_id))

	#		  self.pasture_demand_by_herd[herd_id] = ifthenelse(self.grazed_paddock_by_herd[herd_id] == 1, \
	#		  0.025 * 10 / cellarea() * scalar(self.body_weight_by_herd[herd_id]), 0)  # 2.5 % of body weight; Conversion LIVSIM kg/pixel --> LUCIA Mg/ha
	#		  lupy.pasture_demand_by_herd[herd_id] = self.pasture_demand_by_herd[herd_id]
	#		  print("body_weight_by_herd " + str(herd_id) + " is " + str(self.body_weight_by_herd[herd_id]))
	#		  # lupy.report(self.pasture_demand_by_herd[herd_id], herd_id + "pd3c")
	#	  lupy.grazed_agb = scalar(0)
	#	  self.grazing_threshold_wlv = scalar(0.2) * lupy.RainMap  # [Mg/ha]
	#	  self.grazing_threshold_lai = scalar(0.2) * lupy.RainMap  # [m^2/m^2]
