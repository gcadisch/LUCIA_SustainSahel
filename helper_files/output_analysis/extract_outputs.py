from pcraster.numpy_operations import pcr2numpy
from python.pcraster.multicore._operations import ifthen


initial # of herd_movement
self.grazing_freq_by_herd_cum[herd_id] = 0
dynamic
self.grazing_freq_by_herd[herd_id] = ifthenelse(self.grazed_paddock_by_herd[herd_id] == 1, scalar(1), 0)
self.grazing_freq_by_herd_cum[herd_id] = self.grazing_freq_by_herd_cum[herd_id] + self.grazing_freq_by_herd[herd_id]
if self.isLIVSIM() or self.isMLL():
    if curr_day == 28:
        self.report(self.grazing_freq_by_herd_cum[herd_id], herd_id + "grfr")
        # convert to text file
        grfr[herd_id] = pcr2numpy(self.grazing_freq_by_herd_cum[herd_id], 1e31)
        # write to disk incl herd id and month in file name
        save(herd_id + "cum_grazed_month" + curr_month + ".csv", grfr[herd_id])
        # reset grazing frequency for next month 
        self.grazing_freq_by_herd_cum[herd_id] = 0
        
        # The following outputs refer only to day 28 of a month, before transfer to MPMAS
        # Note that values may be smaller if several herds graze the same area
        # Edible CP of AGB on the pixel where the herd is currently grazing
        self.edible_CP_AGB_padd_ha[herd_id] = ifthenelse(self.grazed_paddock_by_herd[herd_id] == 1, self.edible_CP_AGB, 0) # [Mg/ha]
        feed_padd_ha[herd_id] = pcr2numpy(self.edible_CP_AGB_padd_ha[herd_id], 1e31)
        save(herd_id + "feed_padd_ha" + curr_month + ".csv", feed_padd_ha[herd_id])

        self.edible_CP_AGB_padd_abs[herd_id] = self.edible_CP_AGB_padd_ha * self.pixelsize / 10000 # [Mg/pixel]
        feed_padd_abs[herd_id] = pcr2numpy(self.edible_CP_AGB_padd_ha[herd_id], 1e31)
        save(herd_id + "feed_padd_abs" + curr_month + ".csv", feed_padd_abs[herd_id])
        
        # sum up ed_CP_agb for all pixels per herd under managed grazing
        area_mangraz[herd_id] = ifthenelse(self.highest_priority_for_grazing[herd_id] == 1, boolean(1), 0)
        # this is per pixel not per ha
        self.ed_cp_agb_mangraz_abs[herd_id] = ifthenelse(self.area_mangraz[herd_id] == 1, self.edible_CP_AGB * self.pixelsize / 10000, 0) # [Mg / pixel]
        self.edible_CP_AGB_mangraz_abs_tot[herd_id] = maptotal(self.ed_cp_agb_mangraz_abs[herd_id])  # [Mg/managed grazing area]
        feed_man_abs[herd_id] = pcr2numpy(self.edible_CP_AGB_mangraz_abs_tot[herd_id], 1e31)
        save(herd_id + "fmab" + curr_month + ".csv", feed_man_abs[herd_id])

        self.mangraz_areas[herd_id] = areaarea(self.area_mangraz[herd_id])
# --> selecting the boolean area may be needed
        self.edible_CP_AGB_mangraz_ha[herd_id] = self.edible_CP_AGB_mangraz_abs_tot[herd_id] / self.mangraz_areas[herd_id] # [Mg/ha]
        feed_man_ha[herd_id] = pcr2numpy(self.edible_CP_AGB_mangraz_ha[herd_id], 1e31)
        save(herd_id + "fmha" + curr_month + ".csv", feed_man_ha[herd_id])
       
        # sum up ed_CP_agb for all pixels per herd under free grazing
        self.area_freegraz[herd_id] = ifthenelse(self.grazing_priority_by_herd[herd_id] > 0, boolean(1), 0)
        self.ed_cp_agb_freegraz_abs[herd_id] = ifthenelse(self.area_freegraz[herd_id] == 1, self.edible_CP_AGB * self.pixelsize / 10000, 0) # [Mg / pixel]
        self.edible_CP_AGB_freegraz_abs_tot[herd_id] = maptotal(self.ed_cp_agb_freegraz_abs[herd_id])  # [Mg/managed grazing area]
        self.freegraz_areas[herd_id] = areaarea(self.area_freegraz[herd_id])
# --> selecting the boolean area may be needed
        self.edible_CP_AGB_freegraz_ha[herd_id] = self.edible_CP_AGB_freegraz_abs_tot[herd_id] / self.freegraz_areas[herd_id] # [Mg/ha]
       
        