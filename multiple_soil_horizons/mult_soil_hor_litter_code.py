Soil = []
n_horizons = # Anzahl der Horizonte aus 1. Spalte lut

# zB:
# with open('data.txt') as f:
    # print sum(1 for _ in f)

LC = []
for LC in range(self.IC_rounds):
	for H in range(self.horizons):
		# Schalter IsTopsoil, der Implikationen auf litter hat und weitergegeben wird, wenn der Oberboden abgetragen ist bzw ein novic aufgesetzt wird.
		if IsTopsoil:
			# Hier muss der gesamte surface litter rein und auch schon mit topsoil litter aufaddiert werden
			self.LeafLitterIn_C[LC] = self.LeafLitterIn_DM[LC] * 0.42	 # [Mg/ha]
			Bisher:
			self.SoilLitterMetab_C_Top[LC] = max(0, self.SoilLitterMetab_C_Top[LC] + ifthenelse(pcrand(self.Plough[LC] != 0,\
			pcror(self.JulianDay == self.PloughDay1[LC], self.JulianDay == self.PloughDay2[LC])), self.SurfLitterMetab_C[LC], 0))
			Neu:
			self.SoilLitterMetab_C[LC][H] = max(0, self.SoilLitterMetab_C[LC][H] + ifthenelse(pcrand(self.Plough[LC] != 0,\
			pcror(self.JulianDay == self.PloughDay1[LC], self.JulianDay == self.PloughDay2[LC])), self.SurfLitterMetab_C[LC], 0))

		# For all horizons, wichtig ist, dass dieser Teil den Topsoil Teil aufnimmt: self.SoilLitterMetab_C[H] = self.SoilLitterMetab_C[H] + ...
		self.SoilLitterMetab_C[H] = max(0, self.SoilLitterMetab_C[H] + self.RootLitterMetabIn_C[H] - self.SoilLitterMetabResp_C[H] - self.SoilLitterMetab2Active_C[H])	 # [Mg/ha]
		
--------------------------------------------------------------------------------------------------------------------------------------------------------		
Alte Ideen:
self.HorizonList = []
PlAvWat_h1 = was auch immer
self.HorizonList.append(PlAvWat_h1)
PlAvWat_h2 = was auch immer
self.HorizonList.append(PlAvWat_h2)
PlAvWat_hN = was auch immer
self.HorizonList.append(PlAvWat_hN)

tmp_list = []
for index in range(0, h_n):
    #checken ob es den Index gibt in der Liste.
    if (index + 1)  < len(self.HorizonList):
        tmp_list.append(self.HorizonList[index])

argorder(*tmp_list)