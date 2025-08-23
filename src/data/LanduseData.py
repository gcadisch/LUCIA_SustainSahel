#!/usr/bin/python2.7
# -*- coding: utf-8 -*-
'''
Created on 11.01.2010

@author: jequit
'''
from __future__ import unicode_literals

from src.core.utils import qt_to_str, qt_to_int
from src.core.utils import ModelValue

#	 Include the const variables from Landuse to select the
#	 variable with LC.CONST_NAME
#	 LC means Landuse Const
from  src.data.ModelAttribute import ModelAttribut
import src.globals.landuse as LC

class LanduseData(object):
	'''
	classdocs
	'''
	def __init__(self, id, name, dictParameter):
		'''
			Constructor
		'''
		self.dictRestoredParameter = dictParameter

		self._parameterList = []

		self.name = ModelAttribut(LC.NAME, "s", "Land cover", "name", name)
		self.landuseID = ModelAttribut(LC.LANDUSE_ID, "i", "Land cover\nID", "id", id)
		self.defaultDropDown = ModelAttribut(LC.DEFAULT_DROPDOWN, "i", "Select default\n land cover", "defaultDropDown", -1)

		# Dimension
		self.initFlags()
		self.initRunSpecStressParameter()
		self.initBurnValues()
		self.initRubberValues()
		self.initParameters()
		self.initAssimilatesValues()
		self.initSuccessionValues()
		self.initLUSOMValues()
		self.initNPKPlantValues()
		self.initPlantQuality()
		self.initPlantImpact()
		self.initFertiliserValues()
		self.initIrrigation()
		self.initLitterInit()
		self.initEstimation()
		self.initPlantation()
		self.initPruning()
		self.initCanopy()
		self.initGrassland()
		self.initWeeds()
		self.initHarvestResidues()

		self.setToolTipsEditorConfig()

		self.setVariationLists()

		all = self.__dict__
		for i in all:
			if isinstance(all[i], ModelAttribut):
				self._parameterList.append(all[i])

#		  sorted(self._parameterList, key=lambda modelattribute: student.age)
		self._parameterList = sorted(self._parameterList, key=ModelAttribut.getIndex)
		
		# # add all parameters except id and name there get
		# # the value from somewhere else
		if not len(self.dictRestoredParameter) <= 0:
			tmpParams = {}
			tmpParams = self.__dict__
			dictTmp = {}
			for i in tmpParams:
				if isinstance(tmpParams[i], ModelAttribut):
					dictTmp[tmpParams[i].getIdentifier()] = tmpParams[i]

			for k, v in self.dictRestoredParameter.items():
				if str(k) in dictTmp:
					dictTmp[str(k)].setValue(v)

		self.allModelAttribut = self.allDict()

	def setVariationLists(self):
	# The following parameters can be modified in the Sensitivity Analysis tab
		#	Management tab:
		self.paraPlantingdayOne.setVariationList(["True", "management.lut", "landcover"])
		self.paraPlantingdayTwo.setVariationList(["True", "management.lut", "landcover"])
		self.rhizosphereRad.setVariationList(["True", "plantation.lut", "landcover"])
		self.plantationRowDistance.setVariationList(["True", "plantation.lut", "landcover"])
		self.plantationInnerRowDistance.setVariationList(["True", "plantation.lut", "landcover"])

		# Land cover tab
		self.paraLAIMAx.setVariationList(["True", "landcover.lut", "landcover"])
		self.paraRootmax.setVariationList(["True", "landcover.lut", "landcover"])
#		self.paraRWDFine.setVariationList(["True", "landcover.lut", "landcover"])
		self.paraLAIrateMax.setVariationList(["True", "landcover.lut", "landcover"])
#		self.paraLAIrateMax.setVariationList(["True", "landcover.lut", "landcover"])
		self.paraNFixation.setVariationList(["True", "landcover.lut", "landcover"])
		self.paraWUE.setVariationList(["True", "landcover.lut", "landcover"])
		self.paraTBase.setVariationList(["True", "landcover.lut", "landcover"])
		self.paraToptlow.setVariationList(["True", "landcover.lut", "landcover"])
		self.paraTMaxOne.setVariationList(["True", "landcover.lut", "landcover"])
		self.paraTMaxTwo.setVariationList(["True", "landcover.lut", "landcover"])
		self.paraDD2Flower.setVariationList(["True", "landcover.lut", "landcover"])
		self.paraDD2Harvest.setVariationList(["True", "landcover.lut", "landcover"])
		self.paraAlbedoMaxPlant.setVariationList(["True", "landcover.lut", "landcover"])
		self.paraMaintRespSteam.setVariationList(["True", "landcover.lut", "landcover"])
		self.paraMaintRespLeaves.setVariationList(["True", "landcover.lut", "landcover"])
		self.paraMaintRespRoots.setVariationList(["True", "landcover.lut", "landcover"])
#		self.paraPlantingDens.setVariationList(["True", "landcover.lut", "landcover"])
		self.paraThousandSeed.setVariationList(["True", "landcover.lut", "landcover"])
#		self.paraRootShape.setVariationList(["True", "landcover.lut", "landcover"])
		self.paraEvergreen.setVariationList(["True", "landcover.lut", "landcover"])
		self.paraKC.setVariationList(["True", "landcover.lut", "landcover"])
		self.paraDroughAdaption.setVariationList(["True", "landcover.lut", "landcover"])
		self.paraLeafTurnoverTime.setVariationList(["True", "landcover.lut", "landcover"])
		self.stem_turnover_time.setVariationList(["True", "landcover.lut", "landcover"])
		self.paraFineRootTurnoverTime.setVariationList(["True", "landcover.lut", "landcover"])
		self.paraRootcoarseProp.setVariationList(["True", "landcover.lut", "landcover"])

		# Plant morphology tab
		self.canopyMaxHeight.setVariationList(["True", "canopystructure.lut", "landcover"])
		self.canopyMaxTrunkDia.setVariationList(["True", "canopystructure.lut", "landcover"])
		self.canopyCrownRadiusMax.setVariationList(["True", "canopystructure.lut", "landcover"])
		self.canopyCrownRadiusInitial.setVariationList(["True", "canopystructure.lut", "landcover"])
		self.canopyLaiStartBranching.setVariationList(["True", "canopystructure.lut", "landcover"])
		self.canopyCrownRadiusHeightRatio.setVariationList(["True", "canopystructure.lut", "landcover"])
		self.canopyTrunkShape.setVariationList(["True", "canopystructure.lut", "landcover"])
		self.canopyWoodSensity.setVariationList(["True", "canopystructure.lut", "landcover"])
		self.canopyAvalueStemAllometry.setVariationList(["True", "canopystructure.lut", "landcover"])
		self.canopyBvalueStemAllometry.setVariationList(["True", "canopystructure.lut", "landcover"])
		self.canopyRootRadiusMax.setVariationList(["True", "canopystructure.lut", "landcover"])

		# Assimilates tab:			 Alle P1 und P2
		self.assimilatesAmdD1.setVariationList(["True", "assimilates.lut", "landcover"])
		self.assimilatesAmdD2.setVariationList(["True", "assimilates.lut", "landcover"])
		self.assimilatesAmdP1.setVariationList(["True", "assimilates.lut", "landcover"])
		self.assimilatesAmdP2.setVariationList(["True", "assimilates.lut", "landcover"])

		self.assimilatesHarvestD1.setVariationList(["True", "assimilates.lut", "landcover"])
		self.assimilatesHarvestD2.setVariationList(["True", "assimilates.lut", "landcover"])
		self.assimilatesHarvestP1.setVariationList(["True", "assimilates.lut", "landcover"])
		self.assimilatesHarvestP2.setVariationList(["True", "assimilates.lut", "landcover"])

		self.assimilatesLeafD1.setVariationList(["True", "assimilates.lut", "landcover"])
		self.assimilatesLeafD2.setVariationList(["True", "assimilates.lut", "landcover"])
		self.assimilatesLeafP1.setVariationList(["True", "assimilates.lut", "landcover"])
		self.assimilatesLeafP2.setVariationList(["True", "assimilates.lut", "landcover"])

		self.assimilatesRootD1.setVariationList(["True", "assimilates.lut", "landcover"])
		self.assimilatesRootD2.setVariationList(["True", "assimilates.lut", "landcover"])
		self.assimilatesRootP1.setVariationList(["True", "assimilates.lut", "landcover"])
		self.assimilatesRootP2.setVariationList(["True", "assimilates.lut", "landcover"])

		self.assimilatesSlaD1.setVariationList(["True", "assimilates.lut", "landcover"])
		self.assimilatesSlaD2.setVariationList(["True", "assimilates.lut", "landcover"])
		self.assimilatesSlaP1.setVariationList(["True", "assimilates.lut", "landcover"])
		self.assimilatesSlaP2.setVariationList(["True", "assimilates.lut", "landcover"])

		# Plant NPK tab:
		self.npkNitrogenLeaf_P1.setVariationList(["True", "npkplant.lut", "landcover"])
		self.npkNitrogenRoot_P1.setVariationList(["True", "npkplant.lut", "landcover"])
		self.npkNitrogenStem_P1.setVariationList(["True", "npkplant.lut", "landcover"])
		self.npkNitrogenFruit_P1.setVariationList(["True", "npkplant.lut", "landcover"])

		self.npkNitrogenLeaf_P2.setVariationList(["True", "npkplant.lut", "landcover"])
		self.npkNitrogenRoot_P2.setVariationList(["True", "npkplant.lut", "landcover"])
		self.npkNitrogenStem_P2.setVariationList(["True", "npkplant.lut", "landcover"])
		self.npkNitrogenFruit_P2.setVariationList(["True", "npkplant.lut", "landcover"])

		self.npkPhosphorusLeaf_P1.setVariationList(["True", "npkplant.lut", "landcover"])
		self.npkPhosphorusRoot_P1.setVariationList(["True", "npkplant.lut", "landcover"])
		self.npkPhosphorusStem_P1.setVariationList(["True", "npkplant.lut", "landcover"])
		self.npkPhosphorusFruit_P1.setVariationList(["True", "npkplant.lut", "landcover"])

		self.npkPhosphorusLeaf_P2.setVariationList(["True", "npkplant.lut", "landcover"])
		self.npkPhosphorusRoot_P2.setVariationList(["True", "npkplant.lut", "landcover"])
		self.npkPhosphorusStem_P2.setVariationList(["True", "npkplant.lut", "landcover"])
		self.npkPhosphorusFruit_P2.setVariationList(["True", "npkplant.lut", "landcover"])

		self.npkPotassiumLeaf_P1.setVariationList(["True", "npkplant.lut", "landcover"])
		self.npkPotassiumRoot_P1.setVariationList(["True", "npkplant.lut", "landcover"])
		self.npkPotassiumStem_P1.setVariationList(["True", "npkplant.lut", "landcover"])
		self.npkPotassiumFruit_P1.setVariationList(["True", "npkplant.lut", "landcover"])

		self.npkPotassiumLeaf_P2.setVariationList(["True", "npkplant.lut", "landcover"])
		self.npkPotassiumRoot_P2.setVariationList(["True", "npkplant.lut", "landcover"])
		self.npkPotassiumStem_P2.setVariationList(["True", "npkplant.lut", "landcover"])
		self.npkPotassiumFruit_P2.setVariationList(["True", "npkplant.lut", "landcover"])

		# Plant quality tab
		self.plantQualityLigninLeaf.setVariationList(["True", "plantquality.lut", "landcover"])
		self.plantQualityLigninStem.setVariationList(["True", "plantquality.lut", "landcover"])
		self.plantQualityLigninRoot.setVariationList(["True", "plantquality.lut", "landcover"])
		
		# LU SOM tab
		self.LUSOMActiveFracSOMTop.setVariationList(["True", "lusomInit.lut", "landcover"])
		self.LUSOMSlowFracSOMTop.setVariationList(["True", "lusomInit.lut", "landcover"])
		self.LUSOMActiveFracSOMSub.setVariationList(["True", "lusomInit.lut", "landcover"])
		self.LUSOMSlowFracSOMSub.setVariationList(["True", "lusomInit.lut", "landcover"])
		self.LUSOMModifier.setVariationList(["True", "lusomInit.lut", "landcover"])

		# Physiological stress tab
		self.runSpecNlimit.setVariationList(["True", "plantstress.lut", "landcover"])
		self.runSpecPlimit.setVariationList(["True", "plantstress.lut", "landcover"])
		self.runSpecKlimit.setVariationList(["True", "plantstress.lut", "landcover"])
		self.runSpecWater.setVariationList(["True", "plantstress.lut", "landcover"])

		# Harvest residues tab
		self.exportLeafInt.setVariationList(["True", "harvestresidues.lut", "landcover"])
		self.exportStemInt.setVariationList(["True", "harvestresidues.lut", "landcover"])
		self.exportFruit_GrainInt.setVariationList(["True", "harvestresidues.lut", "landcover"])

		# Manure tab
		self.fertilManuDayOneAmount.setVariationList(["True", "manure.lut", "landcover"])
		self.fertilManuDayTwoAmount.setVariationList(["True", "manure.lut", "landcover"])
		self.fertilManuDayThreeAmount.setVariationList(["True", "manure.lut", "landcover"])

		# Intercropping tab
		self.rootBranchFactor.setVariationList(["True", "plantation.lut", "landcover"])
		self.interSpeciesDist.setVariationList(["True", "plantation.lut", "landcover"])
		self.rowOrientation.setVariationList(["True", "plantation.lut", "landcover"])
		self.shadeTolerance.setVariationList(["True", "plantation.lut", "landcover"])
		self.rootMassDensFine.setVariationList(["True", "plantation.lut", "landcover"])
		self.rootMassDensCoarse.setVariationList(["True", "plantation.lut", "landcover"])
		self.fineRootRad.setVariationList(["True", "plantation.lut", "landcover"])
		self.rhizosphereRad.setVariationList(["True", "plantation.lut", "landcover"])
		self.fineRootBiomass2Vol.setVariationList(["True", "plantation.lut", "landcover"])

		# Fertiliser tab
		self.fertilDayOneAmount.setVariationList(["True", "fertiliser.lut", "landcover"])
		self.fertilDayTwoAmount.setVariationList(["True", "fertiliser.lut", "landcover"])
		self.fertilDayThreeAmount.setVariationList(["True", "fertiliser.lut", "landcover"])
		self.fertilDayFourAmount.setVariationList(["True", "fertiliser.lut", "landcover"])
		self.fertilDayFiveAmount.setVariationList(["True", "fertiliser.lut", "landcover"])
		self.fertilDaySixAmount.setVariationList(["True", "fertiliser.lut", "landcover"])

		# Pruning tab
		self.prunDayOne.setVariationList(["True", "prune.lut", "landcover"])
		self.prunDayTwo.setVariationList(["True", "prune.lut", "landcover"])
		self.prunRateStem.setVariationList(["True", "prune.lut", "landcover"])
		self.prunRateLeaves.setVariationList(["True", "prune.lut", "landcover"])
		self.prunRateMulStem.setVariationList(["True", "prune.lut", "landcover"])
		self.prunRateMulLeaves.setVariationList(["True", "prune.lut", "landcover"])
		
		# Present vegetation tab
		# self.successionW, self.successionWrt, self.successionWlv, self.successionWst depend on each other and should not be used individually for sensi
		self.crownRadiusCurrent.setVariationList(["True", "succession.lut", "landcover"])
		self.rootSysDepth.setVariationList(["True", "succession.lut", "landcover"])
		
		# Litter quality tab
		self.litterinitSurfLitterDM.setVariationList(["True", "litterinit.lut", "landcover"])
		self.litterinitSurfLitterLignin.setVariationList(["True", "litterinit.lut", "landcover"])
		self.litterinitSurfLitterN.setVariationList(["True", "litterinit.lut", "landcover"])
		self.litterinitSurfLitterP.setVariationList(["True", "litterinit.lut", "landcover"])
		self.litterinitSurfLitterMetabK.setVariationList(["True", "litterinit.lut", "landcover"])
		self.litterinitSoilLitterDMTop.setVariationList(["True", "litterinit.lut", "landcover"])
		self.litterinitSoilLitterLigninTop.setVariationList(["True", "litterinit.lut", "landcover"])
		self.litterinitSoilLitterNTop.setVariationList(["True", "litterinit.lut", "landcover"])
		self.litterinitSoilLitterPTop.setVariationList(["True", "litterinit.lut", "landcover"])
		self.litterinitSoilLitterKTop.setVariationList(["True", "litterinit.lut", "landcover"])
		self.litterinitSoilLitterDMSub.setVariationList(["True", "litterinit.lut", "landcover"])
		self.litterinitSoilLitterLigninSub.setVariationList(["True", "litterinit.lut", "landcover"])
		self.litterinitSoilLitterNSub.setVariationList(["True", "litterinit.lut", "landcover"])
		self.litterinitSoilLitterPSub.setVariationList(["True", "litterinit.lut", "landcover"])
		self.litterinitSoilLitterKSub.setVariationList(["True", "litterinit.lut", "landcover"])

		# Reserves & dormancy tab
		self.root_response.setVariationList(["True", "grassland.lut", "landcover"])
		self.reserve_frac_max.setVariationList(["True", "grassland.lut", "landcover"])
		self.reserve_remob_max.setVariationList(["True", "grassland.lut", "landcover"])
				
######################################################################################################################################################

	def allDict(self):
		myDict = {}
		for key, values in self.__dict__.items():
			if isinstance(values, ModelAttribut):
				myDict[values.getIndex()] = values.getListMember()
		return myDict
# ModelAttribut beschreibt Parameter, übergeben wird ParameterID, integer/boolean/string, Spaltenname, interner Name (entspricht Name vorn), default


	def initHarvestResidues(self):
		self.exportLeafInt = ModelAttribut(LC.EXPORTLEAF , "i", "Export Leaf", "exportLeafInt", 0.00)
		self.exportStemInt = ModelAttribut(LC.EXPORTSTEM , "i", "Export Stem", "exportStemInt", 0.00)
		self.exportFruit_GrainInt = ModelAttribut(LC.EXPORTFRUIT_GRAIN , "i", "Export Fruit/Grain ", "exportFruit_GrainInt", 1.00)

	def initGrassland(self):

		self.root_response = ModelAttribut(LC.GRASSLANDROOTRESPONSE, "i", "Root \nresponse \n to stress", "root_response", 1.)
# move to present vegetation tab
		# self.w_reserves = ModelAttribut(LC.GRASSLANDWRESERVES, "i", "Growth reserve \npool", "w_reserves", 0.1)
		self.reserve_frac_max = ModelAttribut(LC.GRASSLANDRESERVEFRACMAX, "i", "Max \nstorable \nreserves", "reserve_frac_max", 0.5)
		self.reserve_remob_max = ModelAttribut(LC.GRASSLANDRESERVEREMOBMAX, "i", "Max reserve \nremobilisation", "reserve_remob_max", 0.1)
		self.dormancy_count = ModelAttribut(LC.GRASSLANDDORMCOUNT, "i", "Initial \ndormancy \ncount", "dormancy_count", 0)
		self.dormancy_count_max = ModelAttribut(LC.GRASSLANDDORMCOUNTMAX, "i", "Days to \nfull dormancy", "dormancy_count_max", 3.)
		self.theta_crit_dormancy = ModelAttribut(LC.GRASSLANDTHETACRITDORM, "i", "Critical soil\nmoisture for \ndormancy", "theta_crit_dormancy", 1)
		self.dormancy_start = ModelAttribut(LC.GRASSLANDDORMSTART, "i", "Dormancy \nstart", "dormancy_start", 0.)
		self.dormancy_end = ModelAttribut(LC.GRASSLANDDORMEND, "i", "Dormancy \nend", "dormancy_end", 0.)

	def initWeeds(self):

		self.weedLAIRGRmax = ModelAttribut(LC.WEEDLAIRGRMAX, "i", "LAI RGR max", "weedLAIRGRmax", 0.02)
		self.weedFirstWeedingAnnuals = ModelAttribut(LC.WEEDFIRSTWEEDINGANNUALS, "i", "1st weeding annuals", "weedFirstWeedingAnnuals", 14)
		self.weedSecondWeedingAnnuals = ModelAttribut(LC.WEEDSECONDWEEDINGANNUALS, "i", "2nd weeding annuals", "weedSecondWeedingAnnuals", 50)
		self.weedFirstWeedingPerennials = ModelAttribut(LC.WEEDFIRSTWEEDINGPERENNIALS, "i", "1st weeding perennials", "weedFirstWeedingPerennials", 0)
		self.weedSecondWeedingPerennials = ModelAttribut(LC.WEEDSECONDWEEDINGPERENNIALS, "i", "2nd weeding perennials", "weedSecondWeedingPerennials", 0)

	def initPlantation(self):
		self.plantationRowDistance = ModelAttribut(LC.PLANTATIONROWDISTANCE, "i", "Row distance", "plantationRowDistance", 1)
		self.plantationInnerRowDistance = ModelAttribut(LC.PLANTATIONINERROWDISTANCE, "i", "Intrarow distance", "plantationInnerRowDistance", 1)
		self.paraPlantingDens = ModelAttribut(LC.PARA_PLANTINGDENS , "i", "Planting\ndens", "paraPlantingDens", 5)
		self.interCroppedSpecies = ModelAttribut(LC.INTERCROPPEDSPEC, "i", "Species \nintercropped", "interCroppedSpecies", 0)
		self.interSpeciesDist = ModelAttribut(LC.INTSPDIST, "i", "Distance between \nrows of both species", "interSpeciesDist", 0.5)
		# self.rowNoSPB = ModelAttribut(LC.ROWNOSPB, "i", "Interplanted \nrows", "rowNoSPB", 1)
		self.rowOrientation = ModelAttribut(LC.ROWORIENTATION, "i", "Row \norientation", "rowOrientation", 90)
		self.shadeTolerance = ModelAttribut(LC.SHADETOLERANCE, "i", "Shade \ntolerance", "shadeTolerance", 1)
		self.rootMassDensFine = ModelAttribut(LC.ROOTMASSDENSFINE, "i", "Root mass \ndensity (fine)", "rootMassDensFine", 0.002)
		self.rootMassDensCoarse = ModelAttribut(LC.ROOTMASSDENSCOARSE, "i", "Root mass \ndensity (coarse)", "rootMassDensCoarse", 0.006)
		self.fineRootRad = ModelAttribut(LC.FINEROOTRADIUS, "i", "Fine root \nradius", "fineRootRad", 1)
		self.rhizosphereRad = ModelAttribut(LC.RHIZOSPHERERADIUS, "i", "Rhizosphere \nradius", "rhizosphereRad", 5)
		self.fineRootBiomass2Vol = ModelAttribut(LC.FINEROOTBIOMASS2VOL, "i", "Biomass \nto vol.", "fineRootBiomass2Vol", 2000)
		self.rootBranchFactor = ModelAttribut(LC.ROOTBRANCHINGFACTOR, "i", "Root branch \nfactor", "rootBranchFactor", 0.01)

	def initPruning(self):
		self.prunDayOne = ModelAttribut(LC.PRUNDAYONE, "i", "First pruning \nday", "prunDayOne", 0)
		self.prunDayTwo = ModelAttribut(LC.PRUNDAYTWO, "i", "Second pruning \nday", "prunDayTwo", 0)
		self.prunRateStem = ModelAttribut(LC.PRUNRATESTEM, "i", "Stem pruning \nrate", "prunRateStem", 0)
		self.prunRateLeaves = ModelAttribut(LC.PRUNRATELEAVES, "i", "Leaves pruning \nrate", "prunRateLeaves", 0)
		self.prunRateMulStem = ModelAttribut(LC.PRUNRATEMULSTEM, "i", "Mulched stem \npruning rate", "prunRateMulStem", 1)
		self.prunRateMulLeaves = ModelAttribut(LC.PRUNRATEMULLEAVES, "i", "Mulched leaves \npruning rate", "prunRateMulLeaves", 1)
		return

	def initCanopy(self):
		self.is_tree = ModelAttribut(LC.CANOPYISTREE, "i", "Woody \nvegetation?", "is_tree", 0)
		self.canopyMaxHeight = ModelAttribut(LC.CANOPYMAXHEIGHT, "i", "Maximum \ncanopy height", "canopyMaxHeight", 0.5)
		self.canopyMaxTrunkDia = ModelAttribut(LC.CANOPYMAXTRUNKDIA, "i", "Maximum \ntrunk diameter", "canopyMaxTrunkDia", 0.1)
		self.canopyCrownRadiusMax = ModelAttribut(LC.CANOPYCROWNRADIUSMAX, "i", "Crown radius \nmax", "canopyCrownRadiusMax", 0.05)
		self.canopyCrownRadiusInitial = ModelAttribut(LC.CANOPYCROWNRADIUSINITIAL, "i", "Crown radius \ninitial", "canopyCrownRadiusInitial", 0.001)
		self.canopyLaiStartBranching = ModelAttribut(LC.CANOPYLAISTARTBRANCHING, "i", "LAI start \nbranching", "canopyLaiStartBranching", 2)

		self.canopyCrownRadiusHeightRatio = ModelAttribut(LC.CANOPYCROWNRADIUSHEIGHTRATIO, "i", "Crown\nradius/crown\nheight ratio", "canopyCrownRadiusHeightRatio", 0.5)
		self.canopyTrunkShape = ModelAttribut(LC.CANOPYTRUNKSHAPE, "i", "Trunk shape", "canopyTrunkShape", 1)
		self.canopyWoodSensity = ModelAttribut(LC.CANOPYWOODSENSITY, "i", "Wood density", "canopyWoodSensity", 0.6)

		self.canopyAvalueStemAllometry = ModelAttribut(LC.CANOPYAVALUESTEMALLOMETRY, "i", "\'a\' value stem\nallometry", "canopyAvalueStemAllometry", 0.1)
		self.canopyBvalueStemAllometry = ModelAttribut(LC.CANOPYBVALUESTEMALLOMETRY, "i", "\'b\' value stem\nallometry", "canopyBvalueStemAllometry", 2.5)
		self.canopyRootRadiusMax = ModelAttribut(LC.CANOPYROOTRADIUSMAX, "i", "Max root system \nradius", "canopyRootRadiusMax", 5)

	def initFertiliserValues(self):
		self.dictFertiliser = {}
		self.fertilManuDayOneTyp = ModelAttribut(LC.MANUDAYONE_TYP, "i", "Type", "fertilManuDayOneTyp", -1)
		self.fertilManuDayOneAmount = ModelAttribut(LC.MANUDAYONE_AMOUNT, "i", "ManuD1Amount", "fertilManuDayOneAmount", 0)
		self.fertilManuDayOne = ModelAttribut(LC.MANUDAYONE, "s", "Day_1", "fertilManuDayOne", 0)

		self.fertilManuDayOneC = ModelAttribut(LC.MANUDAYONE_C, "i", "Day_1C", "fertilManuDayOneC", 0)
		self.fertilManuDayOneN = ModelAttribut(LC.MANUDAYONE_N, "i", "Day_1N", "fertilManuDayOneN", 0)
		self.fertilManuDayOneP = ModelAttribut(LC.MANUDAYONE_P, "i", "Day_1P", "fertilManuDayOneP", 0)
		self.fertilManuDayOneK = ModelAttribut(LC.MANUDAYONE_K, "i", "Day_1K", "fertilManuDayOneK", 0)
		self.fertilManuDayOneL = ModelAttribut(LC.MANUDAYONE_L, "i", "Day_1L", "fertilManuDayOneL", 0)
		self.fertilManuDayOnePP = ModelAttribut(LC.MANUDAYONE_PP, "i", "Day_1PP", "fertilManuDayOnePP", 0)

		self.fertilManuDayTwoTyp = ModelAttribut(LC.MANUDAYTWO_TYP, "i", "Type", "fertilManuDayTwoTyp", -1)
		self.fertilManuDayTwoAmount = ModelAttribut(LC.MANUDAYTWO_AMOUNT, "i", "ManuD2Amount", "fertilManuDayTwoAmount", 0)
		self.fertilManuDayTwo = ModelAttribut(LC.MANUDAYTWO, "s", "Day_2", "fertilManuDayTwo", "01-01")

		self.fertilManuDayTwoC = ModelAttribut(LC.MANUDAYTWO_C, "i", "Day_1C", "fertilManuDayTwoC", 0)
		self.fertilManuDayTwoN = ModelAttribut(LC.MANUDAYTWO_N, "i", "Day_1N", "fertilManuDayTwoN", 0)
		self.fertilManuDayTwoP = ModelAttribut(LC.MANUDAYTWO_P, "i", "Day_1P", "fertilManuDayTwoP", 0)
		self.fertilManuDayTwoK = ModelAttribut(LC.MANUDAYTWO_K, "i", "Day_1K", "fertilManuDayTwoK", 0)
		self.fertilManuDayTwoL = ModelAttribut(LC.MANUDAYTWO_L, "i", "Day_1L", "fertilManuDayTwoL", 0)
		self.fertilManuDayTwoPP = ModelAttribut(LC.MANUDAYTWO_PP, "i", "Day_1PP", "fertilManuDayTwoPP", 0)

		self.fertilManuDayThreeTyp = ModelAttribut(LC.MANUDAYTHREE_TYP, "i", "Type", "fertilManuDayThreeTyp", -1)
		self.fertilManuDayThreeAmount = ModelAttribut(LC.MANUDAYTHREE_AMOUNT, "i", "ManuD3Amount", "fertilManuDayThreeAmount", 0)
		self.fertilManuDayThree = ModelAttribut(LC.MANUDAYTHREE, "s", "Day_3", "fertilManuDayThree", "01-01")

		self.fertilManuDayThreeC = ModelAttribut(LC.MANUDAYTHREE_C, "i", "Day_1C", "fertilManuDayThreeC", 0)
		self.fertilManuDayThreeN = ModelAttribut(LC.MANUDAYTHREE_N, "i", "Day_1N", "fertilManuDayThreeN", 0)
		self.fertilManuDayThreeP = ModelAttribut(LC.MANUDAYTHREE_P, "i", "Day_1P", "fertilManuDayThreeP", 0)
		self.fertilManuDayThreeK = ModelAttribut(LC.MANUDAYTHREE_K, "i", "Day_1K", "fertilManuDayThreeK", 0)
		self.fertilManuDayThreeL = ModelAttribut(LC.MANUDAYTHREE_L, "i", "Day_1L", "fertilManuDayThreeL", 0)
		self.fertilManuDayThreePP = ModelAttribut(LC.MANUDAYTHREE_PP, "i", "Day_1PP", "fertilManuDayThreePP", 0)

		self.fertilDayOne = ModelAttribut(LC.FERTILDAYONE, "s", "Day 1", "fertilDayOne", "01-01")
		self.fertilDayOneTyp = ModelAttribut(LC.FERTILDAYONE_TYP, "i", "Type", "fertilDayOneTyp", -1)
		self.fertilDayOneAmount = ModelAttribut(LC.FERTILDAYONE_AMOUNT, "i", "FertD1Amount", "fertilDayOneAmount", 0)
		self.fertilDayOneN = ModelAttribut(LC.FERTILDAYONE_N, "i", "N", "fertilDayOneN", 0)
		self.fertilDayOneP = ModelAttribut(LC.FERTILDAYONE_P, "i", "P", "fertilDayOneP", 0)
		self.fertilDayOneK = ModelAttribut(LC.FERTILDAYONE_K, "i", "K", "fertilDayOneK", 0)

		self.fertilDayTwo = ModelAttribut(LC.FERTILDAYTWO, "s", "Day 2", "fertilDayTwo", "01-01")
		self.fertilDayTwoTyp = ModelAttribut(LC.FERTILDAYTWO_TYP, "i", "Type", "fertilDayTwoTyp", -1)
		self.fertilDayTwoAmount = ModelAttribut(LC.FERTILDAYTWO_AMOUNT, "i", "FertD2Amount", "fertilDayTwoAmount", 0)
		self.fertilDayTwoN = ModelAttribut(LC.FERTILDAYTWO_N, "i", "N", "fertilDayTwoN", 0)
		self.fertilDayTwoP = ModelAttribut(LC.FERTILDAYTWO_P, "i", "P", "fertilDayTwoP", 0)
		self.fertilDayTwoK = ModelAttribut(LC.FERTILDAYTWO_K, "i", "K", "fertilDayTwoK", 0)

		self.fertilDayThree = ModelAttribut(LC.FERTILDAYTHREE, "s", "Day 3", "fertilDayThree", "01-01")
		self.fertilDayThreeTyp = ModelAttribut(LC.FERTILDAYTHREE_TYP, "i", "Type", "fertilDayThreeTyp", -1)
		self.fertilDayThreeAmount = ModelAttribut(LC.FERTILDAYTHREE_AMOUNT, "i", "FertD3Amount", "fertilDayThreeAmount", 0)
		self.fertilDayThreeN = ModelAttribut(LC.FERTILDAYTHREE_N, "i", "N", "fertilDayThreeN", 0)
		self.fertilDayThreeP = ModelAttribut(LC.FERTILDAYTHREE_P, "i", "P", "fertilDayThreeP", 0)
		self.fertilDayThreeK = ModelAttribut(LC.FERTILDAYTHREE_K, "i", "K", "fertilDayThreeK", 0)

		# vier
		self.fertilDayFour = ModelAttribut(LC.FERTILDAYFOUR, "s", "Day 4", "fertilDayFour", "01-01")
		self.fertilDayFourTyp = ModelAttribut(LC.FERTILDAYFOUR_TYP, "i", "Type", "fertilDayFourTyp", -1)
		self.fertilDayFourAmount = ModelAttribut(LC.FERTILDAYFOUR_AMOUNT, "i", "FertD4Amount", "fertilDayFourAmount", 0)
		self.fertilDayFourN = ModelAttribut(LC.FERTILDAYFOUR_N, "i", "N", "fertilDayFourN", 0)
		self.fertilDayFourP = ModelAttribut(LC.FERTILDAYFOUR_P, "i", "P", "fertilDayFourP", 0)
		self.fertilDayFourK = ModelAttribut(LC.FERTILDAYFOUR_K, "i", "K", "fertilDayFourK", 0)

		# fuenf
		self.fertilDayFive = ModelAttribut(LC.FERTILDAYFIVE, "s", "Day 5", "fertilDayFive", "01-01")
		self.fertilDayFiveTyp = ModelAttribut(LC.FERTILDAYFIVE_TYP, "i", "Type", "fertilDayFiveTyp", -1)
		self.fertilDayFiveAmount = ModelAttribut(LC.FERTILDAYFIVE_AMOUNT, "i", "FertD5Amount", "fertilDayFiveAmount", 0)
		self.fertilDayFiveN = ModelAttribut(LC.FERTILDAYFIVE_N, "i", "N", "fertilDayFiveN", 0)
		self.fertilDayFiveP = ModelAttribut(LC.FERTILDAYFIVE_P, "i", "P", "fertilDayFiveP", 0)
		self.fertilDayFiveK = ModelAttribut(LC.FERTILDAYFIVE_K, "i", "K", "fertilDayFiveK", 0)

		# sechs
		self.fertilDaySix = ModelAttribut(LC.FERTILDAYSIX, "s", "Day 6", "fertilDaySix", "01-01")
		self.fertilDaySixTyp = ModelAttribut(LC.FERTILDAYSIX_TYP, "i", "Type", "fertilDaySixTyp", -1)
		self.fertilDaySixAmount = ModelAttribut(LC.FERTILDAYSIX_AMOUNT, "i", "FertD6Amount", "fertilDaySixAmount", 0)
		self.fertilDaySixN = ModelAttribut(LC.FERTILDAYSIX_N, "i", "N", "fertilDaySixN", 0)
		self.fertilDaySixP = ModelAttribut(LC.FERTILDAYSIX_P, "i", "P", "fertilDaySixP", 0)
		self.fertilDaySixK = ModelAttribut(LC.FERTILDAYSIX_K, "i", "K", "fertilDaySixK", 0)

		self.dictFertiliser = self.initDict("fertil")

	def initParameters(self):
		self.dictPram = {}
		self.paraPlantingdayOne = ModelAttribut(LC.PARA_PLANTINGDAYONE, "s", "Planting\nday 1", "paraPlantingdayOne", "01-01")
		self.paraPlantingdayTwo = ModelAttribut(LC.PARA_PLANTINGDAYTWO , "s", "Planting\nday 2", "paraPlantingdayTwo", "0")
		self.paraSecondCropID = ModelAttribut(LC.PARA_SECONDCROPID , "i", "Second crop ID", "paraSecondCropID", "0")
		self.paraSlashingDay = ModelAttribut(LC.PARA_CUTTREEDAY, "s", "Slashing\n day", "paraSlashingDay", "01-01")
		self.paraThousandSeed = ModelAttribut(LC.PARA_THOUSANDSEED, "i", "Thousand seed\n weight", "paraThousandSeed", 0.001)
		self.paraLAIMAx = ModelAttribut(LC.PARA_LAIMAX , "i", "LAI\ncrit", "paraLAIMAx", 7)
		self.paraRootmax = ModelAttribut(LC.PARA_ROOTMAX , "i", "Root\nmax", "paraRootmax", 150)
#		self.paraRWDFine = ModelAttribut(LC.PARA_RWDFINE , "i", "RWD\nfine", "paraRWDFine", 0.006)
		self.paraLAIrateMax = ModelAttribut(LC.PARA_LAIRATEMAX , "i", "LAI exp\nrate max", "paraLAIrateMax", 1.00)
#		self.paraLAIrateMax = ModelAttribut(LC.PARA_LAIRATEMAX , "i", "LAI exp\nrate max", "paraLAIRateMax", 1.00)
#		self.paraRootShape = ModelAttribut(LC.PARA_ROOTSHAPE , "i", "Root system\nshape", "paraRootShape", 0.5)
		self.paraEvergreen = ModelAttribut(LC.PARA_EVERGREEN , "i", "Evergreen or\nDecidious", "paraEvergreen", 1.0)
		self.paraNFixation = ModelAttribut(LC.PARA_NFIXATION , "i", "N Fix", "paraNFixation", 0)
		self.paraKC = ModelAttribut(LC.PARA_KC , "i", "kC", "paraKC", 1)
		self.paraDroughAdaption = ModelAttribut(LC.PARA_DROUGHTADAPTION , "i", "Drought\nAdaption", "paraDroughAdaption", 3)
		self.paraWUE = ModelAttribut(LC.PARA_WUE , "i", "WUE", "paraWUE", 400)
# END first half
# begin second half
		self.paraTBase = ModelAttribut(LC.PARA_TBASE , "i", "TBase", "paraTBase", 8)
		self.paraTMaxOne = ModelAttribut(LC.PARA_TMAXONE , "i", "TOptHigh", "paraTMaxOne", 40)
		self.paraTMaxTwo = ModelAttribut(LC.PARA_TMAXTWO , "i", "Tmax", "paraTMaxTwo", 42)
		self.paraDD2Flower = ModelAttribut(LC.PARA_DD2FLOWER , "i", "DD2\nFlower", "paraDD2Flower", 1000)
		self.paraDD2Harvest = ModelAttribut(LC.PARA_DD2HARVEST , "i", "DD2\nHarvest", "paraDD2Harvest", 2000)
		self.paraDay1stFlower = ModelAttribut(LC.PARA_DAY1STFLOWER , "i", "Day 1st\nFlower", "paraDay1stFlower", 1)
		self.paraStartFlowPeriod = ModelAttribut(LC.PARA_STARTFLOWPER , "i", "Start\nFlowPer", "paraStartFlowPeriod", 1)
		self.paraEndFlowPeriod = ModelAttribut(LC.PARA_ENDFLOWPER , "i", "End\nFlowPer", "paraEndFlowPeriod", 365)
		self.paraAlbedoMaxPlant = ModelAttribut(LC.PARA_ALBEDOPLANT , "i", "Albedo\nPlant", "paraAlbedoMaxPlant", 0.2)

		self.paraMaintRespSteam = ModelAttribut(LC.PARA_MAINTENANCERESEPTIONSTEAM , "i", "Maint\nResp Stem", "paraMaintResp", 0.001)
		self.paraMaintRespLeaves = ModelAttribut(LC.PARA_MAINTENANCERESEPTIONLEAVS , "i", "Maint\nResp Leaves", "paraMaintRespLeaves", 0.015)
		self.paraMaintRespRoots = ModelAttribut(LC.PARA_MAINTENANCERESPTIONROOTFINE , "i", "Maint Resp\nFine Roots", "paraMaintRespRoots", 0.010)

#		self.paraPlantingDens = ModelAttribut(LC.PARA_PLANTINGDENS , "i", "Planting\ndens", "paraPlantingDens", 5)
		# ##
		# hier die neuen Parameter
		self.paraLeafTurnoverTime = ModelAttribut(LC.PARA_LEAFTURNOVERTIME , "i", "Leaf\nturnover\ntime", "paraLeafTurnoverTime", 730)	# [d] Turnover time of fine roots Range: 1-365 Default: 30
		self.stem_turnover_time = ModelAttribut(LC.PARA_STEMTURNOTIME, "i", "Stem \nturnover time", "stem_turnover_time", 100)
		self.paraFineRootTurnoverTime = ModelAttribut(LC.PARA_FINEROOTTURNOVERTIME , "i", "Fine root\nturnover\ntime", "paraFineRootTurnoverTime", 730)	 # [d] Turnover time of fine roots Range: 1-365 Default: 35
		self.paraRootcoarseProp = ModelAttribut(LC.PARA_ROOTCOARSEPROP , "i", "Rootcoarse\nProp", "paraRootcoarseProp", 0.2)  # [] Proportion of dWrt that becomes structural (coarse) Range: 0.01-0.99 Default: 0.2
		self.paraToptlow = ModelAttribut(LC.PARA_TOPTLOW , "i", "TOptLow", "paraToptlow", 18)  # [°C] Optimal lower Temperature for AMD Range: 5-30 Default: 18
		# ##
		self.dictPram = self.initDict("para")

	def initFlags(self):
		self.dictFlags = {}
		self.flagAnnual = ModelAttribut(LC.FLAGANNUAL , "b", "Annual\nplant?", "flagAnnual")
		self.flagExistingVegetation = ModelAttribut(LC.FLAGEXISTINGVEGETATION, "b", "Present\nvegetation ?", "flagExistingVegetation")
		self.flagBurned = ModelAttribut(LC.FLAGBURNED, "b", "Burn?", "flagBurned")
		self.flagPloughed = ModelAttribut(LC.FLAGPLOUGHED, "b", "Plough?", "flagPloughed")
		self.flagFertiliser = ModelAttribut(LC.FLAGFERTILISED , "b", "Apply\nfertiliser?", "flagFertiliser")
		self.flagManure = ModelAttribut(LC.FLAGMANURED , "b", "Apply\nmanure?", "flagManure")
		self.flagIrrigation = ModelAttribut(LC.FLAGIRRIGATED , "b", "Irrigate?", "flagIrrigation")
		self.flagRubber = ModelAttribut(LC.FLAGRUBBER, "b", "Rubber?", "flagRubber")

		self.flagPrun = ModelAttribut(LC.FLAGPRUNED, "b", "Pruned?", "flagPrun")
		self.flagWeeds = ModelAttribut(LC.FLAG_WEEDS, "b", "Weeds", "flagWeeds")
		self.flagIntercropped = ModelAttribut(LC.FLAGINTERCROP, "b", "Intercropped \nland use?", "intercropped")
		self.flagGrassland = ModelAttribut(LC.FLAGGRASSLAND, "b", "Grassland?", "flagGrassland", 2)
		self.flagTerrestrial = ModelAttribut(LC.FLAGTERRESTRIAL, "b", "Terrestrial?", "flagTerrestrial", 2)
		self.dictFlags = self.initDict("flag")

	def initBurnValues(self):
		self.dictBurn = {}
		self.BurnBurnDay = ModelAttribut(LC.BURN_BURNDAY, "s", "Day of burning", "BurnBurnDay", "01-01")
		self.BurnCollect = ModelAttribut(LC.BURN_COLLECT, "b", "Collect\nwood?", "BurnCollect", 0)
		self.BurnCollectDay = ModelAttribut(LC.BURN_COLLECTDAY, "s", "Collect\nday", "BurnCollectDay", "01-01")
		self.BurnRatioCollected = ModelAttribut(LC.BURN_RATIOCOLLECTED, "i", "Collect\nratio", "BurnRatioCollected", 0)
		self.BurnEfficacy = ModelAttribut(LC.BURN_EFFICACY, "i", "Burn\nefficacy", "BurnEfficacy", 0.5)
		self.dictBurn = self.initDict("Burn")

	def initRubberValues(self):
		self.dictRubber = {}
		self.RubberTappingFrequency = ModelAttribut(LC.RUBBERTAPPINGFREQUENCY, "i", "Tapping\nfrequency", "RubberTappingFrequency", 0.5)
		self.RubberTapSeasonStart = ModelAttribut(LC.RUBBERTAPSEASONSTART, "s", "Start tap \nseason", "RubberTapSeasonStart", "01-01")
		self.RubberTapSeasonEnd = ModelAttribut(LC.RUBBERTAPSEASONEND, "s", "End tap \nseason", "RubberTapSeasonEnd", "01-01")
		self.RubberPotLatexFlow = ModelAttribut(LC.RUBBERPOTLATEXFLOW, "i", "Potential\nlatex flow", "RubberPotLatexFlow", 0.005)
		self.RubberStemFracFactor = ModelAttribut(LC.RUBBERSTEMFRACTIONFACTOR, "i", "Stem \nfraction", "RubberStemFracFactor", 0.5)
		self.RubberDBHstartTapping = ModelAttribut(LC.RUBBERDBHSTARTTAPPING, "i", "DBH start\ntapping", "RubberDBHstartTapping", 16)
		self.RubberTappingPanelMaxLen = ModelAttribut(LC.RUBBERTAPPANMAXLEN, "i", "Tapping panel\nmax. length", "RubberTappingPanelMaxLen", 300)
		self.RubberThicknessAtCutBark = ModelAttribut(LC.RUBBERTHCKCUTBARK, "i", "Thickness of\ncut bar at\neach tapping", "RubberThichnessAtCutBark", 0.15)
		self.dictRubber = self.initDict("Rubber")


	def initRunSpecStressParameter(self):
		self.runSpecNlimit = ModelAttribut(LC.RUNSPEC_NLIMITING , "i", "N\nsupply", "runSpecNlimit")
		self.runSpecPlimit = ModelAttribut(LC.RUNSPEC_PLIMITING , "i", "P\nsupply", "runSpecPlimit")
		self.runSpecKlimit = ModelAttribut(LC.RUNSPEC_KLIMITING , "i", "K\nsupply", "runSpecKlimit")
		self.runSpecWater = ModelAttribut(LC.RUNSPEC_WATERLIMIT , "i", "Water\nsupply", "runSpecWater")


	def initAssimilatesValues(self):
		self.dictAssimilates = {}

		self.assimilatesRootD1 = ModelAttribut(LC.ASSIMILATESROOTD1, "i", "Root\nD1", "assimilatesRootD1", 0)
		self.assimilatesRootD2 = ModelAttribut(LC.ASSIMILATESROOTD2, "i", "Root\nD2", "assimilatesRootD2", 2)
		self.assimilatesRootP1 = ModelAttribut(LC.ASSIMILATESROOTP1, "i", "Root\nP1", "assimilatesRootP1", 0.3)
		self.assimilatesRootP2 = ModelAttribut(LC.ASSIMILATESROOTP2, "i", "Root\nP2", "assimilatesRootP2", 0.2)

		self.assimilatesLeafD1 = ModelAttribut(LC.ASSIMILATESLEAFD1, "i", "Leaf\nD1", "assimilatesLeafD1", 0)
		self.assimilatesLeafD2 = ModelAttribut(LC.ASSIMILATESLEAFD2, "i", "Leaf\nD2", "assimilatesLeafD2", 2)
		self.assimilatesLeafP1 = ModelAttribut(LC.ASSIMILATESLEAFP1, "i", "Leaf\nP1", "assimilatesLeafP1", 0.7)
		self.assimilatesLeafP2 = ModelAttribut(LC.ASSIMILATESLEAFP2, "i", "Leaf\nP2", "assimilatesLeafP2", 0.2)

		self.assimilatesHarvestD1 = ModelAttribut(LC.ASSIMILATESHARVESTD1, "i", "Harv\nD1", "assimilatesHarvestD1", 0)
		self.assimilatesHarvestD2 = ModelAttribut(LC.ASSIMILATESHARVESTD2, "i", "Harv\nD2", "assimilatesHarvestD2", 2)
		self.assimilatesHarvestP1 = ModelAttribut(LC.ASSIMILATESHARVESTP1, "i", "Harv\nP1", "assimilatesHarvestP1", 0)
		self.assimilatesHarvestP2 = ModelAttribut(LC.ASSIMILATESHARVESTP2, "i", "Harv\nP2", "assimilatesHarvestP2", 0.8)

		self.assimilatesAmdD1 = ModelAttribut(LC.ASSIMILATESAMDD1, "i", "AMD\nD1", "assimilatesAmdD1", 0)
		self.assimilatesAmdD2 = ModelAttribut(LC.ASSIMILATESAMDD2, "i", "AMD\nD2", "assimilatesAmdD2", 2)
		self.assimilatesAmdP1 = ModelAttribut(LC.ASSIMILATESAMDP1, "i", "AMD P1", "assimilatesAmdP1", 40)
		self.assimilatesAmdP2 = ModelAttribut(LC.ASSIMILATESAMDP2, "i", "AMD P2", "assimilatesAmdP2", 40)

		self.assimilatesSlaD1 = ModelAttribut(LC.ASSIMILATESSLAD1, "i", "SLA\nD1", "assimilatesSlaD1", 0)
		self.assimilatesSlaD2 = ModelAttribut(LC.ASSIMILATESSLAD2, "i", "SLA\nD2", "assimilatesSlaD2", 2)
		self.assimilatesSlaP1 = ModelAttribut(LC.ASSIMILATESSLAP1, "i", "SLA\nP1", "assimilatesSlaP1", 35)
		self.assimilatesSlaP2 = ModelAttribut(LC.ASSIMILATESSLAP2, "i", "SLA\nP2", "assimilatesSlaP2", 15)

		self.dictAssimilates = self.initDict("assimilates")

	def initSuccessionValues(self):
		self.dictSuccession = {}
		self.successionW = ModelAttribut(LC.SUCCESSIONW, "i", "W", "successionW", 30)
		self.successionWrt = ModelAttribut(LC.SUCCESSIONWRT, "i", "Wrt", "successionWrt", 30)
		self.successionWlv = ModelAttribut(LC.SUCCESSIONWLV, "i", "Wlv", "successionWlv", 3)
		self.successionWst = ModelAttribut(LC.SUCCESSIONWST, "i", "Wst", "successionWst", 35)
		self.w_reserves = ModelAttribut(LC.SUCCESSIONRESERVES, "i", "Growth reserve \npool", "w_reserves", 0.1)
		self.crownRadiusCurrent = ModelAttribut(LC.CROWNRADIUSCURRENT, "i", "Current\ncrown radius", "crownRadiusCurrent", 2.5)
		self.rootSysDepth = ModelAttribut(LC.ROOTDEPTHCURRENT, "i", "Current\n rooting depth", "rootSysDepth", 4)
		self.plantAge = ModelAttribut(LC.PLANTAGECURRENT, "i", "Plant\n age", "plantAge", 0)
		self.dictSuccession = self.initDict("succession")

	def initLUSOMValues(self):
		self.dictLUSOM = {}
		self.LUSOMActiveFracSOMTop = ModelAttribut(LC.LUSOMACTFRACTOP, "i", "Active SOM\ntop", "LUSOMActiveFracSOMTop", 0.05)
		self.LUSOMSlowFracSOMTop = ModelAttribut(LC.LUSOMSLOWFRACTOP, "i", "Slow SOM\ntop", "LUSOMSlowFracSOMTop", 0.55)
		self.LUSOMActiveFracSOMSub = ModelAttribut(LC.LUSOMACTFRACSUB, "i", "Active SOM\nsub", "LUSOMActiveFracSOMSub", 0.03)
		self.LUSOMSlowFracSOMSub = ModelAttribut(LC.LUSOMSLOWFRACSUB, "i", "Slow SOM\nsub", "LUSOMSlowFracSOMSub", 0.6)
		self.LUSOMModifier = ModelAttribut(LC.LUSOMSOMMODIFIER, "i", "SOM\nMultiplier", "LUSOMModifier", 1)
		self.dictLUSOM = self.initDict("LUSOM")

	def initPlantImpact(self):
		self.dictplantImpact = {}
		self.plantImpactCoverEfficiency = ModelAttribut(LC.PLANTIMPACTCOVEREFF, "i", "Cover\nefficiency", "plantImpactCoverEfficiency", 0.002)
		self.plantImpactBDimpact = ModelAttribut(LC.PLANTIMPACTBDIMPACT, "i", "BD impact", "plantImpactBDimpact", 1)
		self.plantImpactNutrientAvailability = ModelAttribut(LC.PLANTIMPACTNUTAVAILABILTY, "i", "Sorbed nutrient\navailability", "plantImpactNutrientAvailability", 0)
		self.plantImpactGermination = ModelAttribut(LC.PLANTIMPACTGERMINATION, "i", "Germination\neq planting day?", "plantImpactGermination", 0)
		self.plantImpactNitrification = ModelAttribut(LC.PLANTIMPACTNITRIFICATION, "i", "Nitrification\nchange", "plantImpactNitrification", 1)
		self.dictplantImpact = self.initDict("plantImpact")


	def initNPKPlantValues(self):
		self.dictNpk = {}
		self.npkNitrogenLeaf_D1 = ModelAttribut(LC.NPKNITROGENLEAF_D1, "i", "N Leaf\nD1", "npkNitrogenLeaf_D1", 0)
		self.npkNitrogenRoot_D1 = ModelAttribut(LC.NPKNITROGENROOT_D1, "i", "N Root\nD1", "npkNitrogenRoot_D1", 0)
		self.npkNitrogenStem_D1 = ModelAttribut(LC.NPKNITROGENSTEM_D1, "i", "N Stem\nD1", "npkNitrogenStem_D1", 0)
		self.npkNitrogenFruit_D1 = ModelAttribut(LC.NPKNITROGENFRUIT_D1, "i", "N Harv\nD1", "npkNitrogenFruit_D1", 0)

		self.npkNitrogenLeaf_P1 = ModelAttribut(LC.NPKNITROGENLEAF_P1, "i", "N Leaf\nP1", "npkNitrogenLeaf_P1", 0.007)
		self.npkNitrogenRoot_P1 = ModelAttribut(LC.NPKNITROGENROOT_P1, "i", "N Root\nP1", "npkNitrogenRoot_P1", 0.007)
		self.npkNitrogenStem_P1 = ModelAttribut(LC.NPKNITROGENSTEM_P1, "i", "N Stem\nP1", "npkNitrogenStem_P1", 0.007)
		self.npkNitrogenFruit_P1 = ModelAttribut(LC.NPKNITROGENFRUIT_P1, "i", "N Harv\nP1", "npkNitrogenFruit_P1", 0.007)

		self.npkNitrogenLeaf_D2 = ModelAttribut(LC.NPKNITROGENLEAF_D2, "i", "N Leaf\nD2", "npkNitrogenLeaf_D2", 2)
		self.npkNitrogenRoot_D2 = ModelAttribut(LC.NPKNITROGENROOT_D2, "i", "N Root\nD2", "npkNitrogenRoot_D2", 2)
		self.npkNitrogenStem_D2 = ModelAttribut(LC.NPKNITROGENSTEM_D2, "i", "N Stem\nD2", "npkNitrogenStem_D2", 2)
		self.npkNitrogenFruit_D2 = ModelAttribut(LC.NPKNITROGENFRUIT_D2, "i", "N Harv\nD2", "npkNitrogenFruit_D2", 2)

		self.npkNitrogenLeaf_P2 = ModelAttribut(LC.NPKNITROGENLEAF_P2, "i", "N Leaf\nP2", "npkNitrogenLeaf_P2", 0.007)
		self.npkNitrogenRoot_P2 = ModelAttribut(LC.NPKNITROGENROOT_P2, "i", "N Root\nP2", "npkNitrogenRoot_P2", 0.007)
		self.npkNitrogenStem_P2 = ModelAttribut(LC.NPKNITROGENSTEM_P2, "i", "N Stem\nP2", "npkNitrogenStem_P2", 0.007)
		self.npkNitrogenFruit_P2 = ModelAttribut(LC.NPKNITROGENFRUIT_P2, "i", "N Harv\nP2", "npkNitrogenFruit_P2", 0.007)

		self.npkPhosphorusLeaf_D1 = ModelAttribut(LC.NPKPHOSPHORUSLEAF_D1, "i", "P Leaf\nD1", "npkPhosphorusLeaf_D1", 0)
		self.npkPhosphorusRoot_D1 = ModelAttribut(LC.NPKPHOSPHORUSROOT_D1, "i", "P Root\nD1", "npkPhosphorusRoot_D1", 0)
		self.npkPhosphorusStem_D1 = ModelAttribut(LC.NPKPHOSPHORUSSTEM_D1, "i", "P Stem\nD1", "npkPhosphorusStem_D1", 0)
		self.npkPhosphorusFruit_D1 = ModelAttribut(LC.NPKPHOSPHORUSFRUIT_D1, "i", "P Harv\nD1", "npkPhosphorusFruit_D1", 0)

		self.npkPhosphorusLeaf_P1 = ModelAttribut(LC.NPKPHOSPHORUSLEAF_P1, "i", "P Leaf\nP1", "npkPhosphorusLeaf_P1", 0.001)
		self.npkPhosphorusRoot_P1 = ModelAttribut(LC.NPKPHOSPHORUSROOT_P1, "i", "P Root\nP1", "npkPhosphorusRoot_P1", 0.001)
		self.npkPhosphorusStem_P1 = ModelAttribut(LC.NPKPHOSPHORUSSTEM_P1, "i", "P Stem\nP1", "npkPhosphorusStem_P1", 0.001)
		self.npkPhosphorusFruit_P1 = ModelAttribut(LC.NPKPHOSPHORUSFRUIT_P1, "i", "P Harv\nP1", "npkPhosphorusFruit_P1", 0.002)


		self.npkPhosphorusLeaf_D2 = ModelAttribut(LC.NPKPHOSPHORUSLEAF_D2, "i", "P Leaf\nD2", "npkPhosphorusLeaf_D2", 2)
		self.npkPhosphorusRoot_D2 = ModelAttribut(LC.NPKPHOSPHORUSROOT_D2, "i", "P Root\nD2", "npkPhosphorusRoot_D2", 2)
		self.npkPhosphorusStem_D2 = ModelAttribut(LC.NPKPHOSPHORUSSTEM_D2, "i", "P Stem\nD2", "npkPhosphorusStem_D2", 2)
		self.npkPhosphorusFruit_D2 = ModelAttribut(LC.NPKPHOSPHORUSFRUIT_D2, "i", "P Harv\nD2", "npkPhosphorusFruit_D2", 2)

		self.npkPhosphorusLeaf_P2 = ModelAttribut(LC.NPKPHOSPHORUSLEAF_P2, "i", "P Leaf\nP2", "npkPhosphorusLeaf_P2", 0.001)
		self.npkPhosphorusRoot_P2 = ModelAttribut(LC.NPKPHOSPHORUSROOT_P2, "i", "P Root\nP2", "npkPhosphorusRoot_P2", 0.001)
		self.npkPhosphorusStem_P2 = ModelAttribut(LC.NPKPHOSPHORUSSTEM_P2, "i", "P Stem\nP2", "npkPhosphorusStem_P2", 0.001)
		self.npkPhosphorusFruit_P2 = ModelAttribut(LC.NPKPHOSPHORUSFRUIT_P2, "i", "P Harv\nP2", "npkPhosphorusFruit_P2", 0.002)


		self.npkPotassiumLeaf_D1 = ModelAttribut(LC.NPKPOTASSIUMLEAF_D1, "i", "K Leaf\nD1", "npkPotassiumLeaf_D1", 0)
		self.npkPotassiumRoot_D1 = ModelAttribut(LC.NPKPOTASSIUMROOT_D1, "i", "K Root\nD1", "npkPotassiumRoot_D1", 0)
		self.npkPotassiumStem_D1 = ModelAttribut(LC.NPKPOTASSIUMSTEM_D1, "i", "K Stem\nD1", "npkPotassiumStem_D1", 0)
		self.npkPotassiumFruit_D1 = ModelAttribut(LC.NPKPOTASSIUMFRUIT_D1, "i", "K Harv\nD1", "npkPotassiumFruit_D1", 0)

		self.npkPotassiumLeaf_P1 = ModelAttribut(LC.NPKPOTASSIUMLEAF_P1, "i", "K Leaf\nP1", "npkPotassiumLeaf_P1", 0.004)
		self.npkPotassiumRoot_P1 = ModelAttribut(LC.NPKPOTASSIUMROOT_P1, "i", "K Root\nP1", "npkPotassiumRoot_P1", 0.004)
		self.npkPotassiumStem_P1 = ModelAttribut(LC.NPKPOTASSIUMSTEM_P1, "i", "K Stem\nP1", "npkPotassiumStem_P1", 0.002)
		self.npkPotassiumFruit_P1 = ModelAttribut(LC.NPKPOTASSIUMFRUIT_P1, "i", "K Harv\nP1", "npkPotassiumFruit_P1", 0.005)

		self.npkPotassiumLeaf_D2 = ModelAttribut(LC.NPKPOTASSIUMLEAF_D2, "i", "K Leaf\nD2", "npkPotassiumLeaf_D2", 2)
		self.npkPotassiumRoot_D2 = ModelAttribut(LC.NPKPOTASSIUMROOT_D2, "i", "K Root\nD2", "npkPotassiumRoot_D2", 2)
		self.npkPotassiumStem_D2 = ModelAttribut(LC.NPKPOTASSIUMSTEM_D2, "i", "K Stem\nD2", "npkPotassiumStem_D2", 2)
		self.npkPotassiumFruit_D2 = ModelAttribut(LC.NPKPOTASSIUMFRUIT_D2, "i", "K Harv\nD2", "npkPotassiumFruit_D2", 2)


		self.npkPotassiumLeaf_P2 = ModelAttribut(LC.NPKPOTASSIUMLEAF_P2, "i", "K Leaf\nP2", "npkPotassiumLeaf_P2", 0.004)
		self.npkPotassiumRoot_P2 = ModelAttribut(LC.NPKPOTASSIUMROOT_P2, "i", "K Root\nP2", "npkPotassiumRoot_P2", 0.004)
		self.npkPotassiumStem_P2 = ModelAttribut(LC.NPKPOTASSIUMSTEM_P2, "i", "K Stem\nP2", "npkPotassiumStem_P2", 0.002)
		self.npkPotassiumFruit_P2 = ModelAttribut(LC.NPKPOTASSIUMFRUIT_P2, "i", "K Harv\nP2", "npkPotassiumFruit_P2", 0.005)
		self.dictNpk = self.initDict("npk")


	def initIrrigation(self):
		self.dictIrrigation = {}
		self.irrigationDeficit = ModelAttribut(LC.IRRIGATION_DEFICIT, "i", "Method", "irrigationDeficit")
		self.irrigationSource = ModelAttribut(LC.IRRIGATION_SOURCE, "i", "Source", "irrigationSource")
		self.irrigationLoss = ModelAttribut(LC.IRRIGATION_LOSS, "i", "Loss", "irrigationLoss")
		self.irrigationDay_1 = ModelAttribut(LC.IRRIGATION_DAY_1, "s", "Date 1", "irrigationDay_1", "01-01")
		self.irrigationDay_1_Quant = ModelAttribut(LC.IRRIGATION_DAY_1_QUANT, "i", "Quantity", "irrigationDay_1_Quant", 0)
		self.irrigationDay_2 = ModelAttribut(LC.IRRIGATION_DAY_2, "s", "Date 2", "irrigationDay_2", "01-01")
		self.irrigationDay_2_Quant = ModelAttribut(LC.IRRIGATION_DAY_2_QUANT, "i", "Quantity", "irrigationDay_2_Quant", 0)
		self.irrigationDay_3 = ModelAttribut(LC.IRRIGATION_DAY_3, "s", "Date 3", "irrigationDay_3", "01-01")
		self.irrigationDay_3_Quant = ModelAttribut(LC.IRRIGATION_DAY_3_QUANT, "i", "Quantity", "irrigationDay_3_Quant", 0)
		self.irrigationDay_4 = ModelAttribut(LC.IRRIGATION_DAY_4, "s", "Date 4", "irrigationDay_4", "01-01")
		self.irrigationDay_4_Quant = ModelAttribut(LC.IRRIGATION_DAY_4_QUANT, "i", "Quantity", "irrigationDay_4_Quant", 0)
		self.irrigationDay_5 = ModelAttribut(LC.IRRIGATION_DAY_5, "s", "Date 5", "irrigationDay_5", "01-01")
		self.irrigationDay_5_Quant = ModelAttribut(LC.IRRIGATION_DAY_5_QUANT, "i", "Quantity", "irrigationDay_5_Quant", 0)
		self.irrigationDay_6 = ModelAttribut(LC.IRRIGATION_DAY_6, "s", "Date 6", "irrigationDay_6", "01-01")
		self.irrigationDay_6_Quant = ModelAttribut(LC.IRRIGATION_DAY_6_QUANT, "i", "Quantity", "irrigationDay_6_Quant", 0)
		self.irrigationDay_7 = ModelAttribut(LC.IRRIGATION_DAY_7, "s", "Date 7", "irrigationDay_7", "01-01")
		self.irrigationDay_7_Quant = ModelAttribut(LC.IRRIGATION_DAY_7_QUANT, "i", "Quantity", "irrigationDay_7_Quant", 0)
		self.irrigationDay_8 = ModelAttribut(LC.IRRIGATION_DAY_8, "s", "Date 8", "irrigationDay_8", "01-01")
		self.irrigationDay_8_Quant = ModelAttribut(LC.IRRIGATION_DAY_8_QUANT, "i", "Quantity", "irrigationDay_8_Quant", 0)
		self.irrigationDay_9 = ModelAttribut(LC.IRRIGATION_DAY_9, "s", "Date 9", "irrigationDay_9", "01-01")
		self.irrigationDay_9_Quant = ModelAttribut(LC.IRRIGATION_DAY_9_QUANT, "i", "Quantity", "irrigationDay_9_Quant", 0)
		self.irrigationDay_10 = ModelAttribut(LC.IRRIGATION_DAY_10, "s", "Date 10", "irrigationDay_10", "01-01")
		self.irrigationDay_10_Quant = ModelAttribut(LC.IRRIGATION_DAY_10_QUANT, "i", "Quantity", "irrigationDay_10_Quant", 0)
		self.dictIrrigation = self.initDict("irrigation")

	def initLitterInit(self):
		self.dictLitterInit = {}
		self.litterinitSurfLitterDM = ModelAttribut(LC.LITTERINIT_SURFLITTER_DM, "i", "Amount \nsurface litter", "litterinitSurfLitterDM", 2)
		self.litterinitSurfLitterLignin = ModelAttribut(LC.LITTERINIT_SURFLITTER_LIGNIN, "i", "Lignin litter\nsurface", "litterinitSurfLitterLignin", 0.15)
		self.litterinitSurfLitterN = ModelAttribut(LC.LITTERINIT_SURFLITTER_N, "i", "N litter\nsurface", "litterinitSurfLitterN", 0.015)
		self.litterinitSurfLitterP = ModelAttribut(LC.LITTERINIT_SURFLITTER_P, "i", "P litter\nsurface", "litterinitSurfLitterP", 0.001)
		self.litterinitSurfLitterMetabK = ModelAttribut(LC.LITTERINIT_SURFLITTERMETAB_K, "i", "K litter\n surface", "litterinitSurfLitterMetabK", 0.005)
		self.litterinitSoilLitterDMTop = ModelAttribut(LC.LITTERINIT_SOILLITTER_DM_TOP, "i", "Amount \nlitter topsoil", "litterinitSoilLitterDMTop", 2)
		self.litterinitSoilLitterLigninTop = ModelAttribut(LC.LITTERINIT_SOILLITTER_LIGNIN_TOP, "i", "Lignin litter\n topsoil", "litterinitSoilLitterLigninTop", 0.15)
		self.litterinitSoilLitterNTop = ModelAttribut(LC.LITTERINIT_SOILLITTER_N_CONC_TOP, "i", "N litter\n topsoil", "litterinitSoilLitterNTop", 0.01)
		self.litterinitSoilLitterPTop = ModelAttribut(LC.LITTERINIT_SOILLITTER_P_TOP, "i", "P litter\n topsoil", "litterinitSoilLitterPTop", 0.001)
		self.litterinitSoilLitterKTop = ModelAttribut(LC.LITTERINIT_SOILLITTERMETAB_K_TOP, "i", "K litter\n topsoil", "litterinitSoilLitterKTop", 0.005)
		self.litterinitSoilLitterDMSub = ModelAttribut(LC.LITTERINIT_SOILLITTER_DM_SUB, "i", "Amount \nlitter subsoil", "litterinitSoilLitterDMSub", 2)
		self.litterinitSoilLitterLigninSub = ModelAttribut(LC.LITTERINIT_SOILLITTER_LIGNIN_SUB, "i", "Lignin litter\n subsoil", "litterinitSoilLitterLigninSub", 0.15)
		self.litterinitSoilLitterNSub = ModelAttribut(LC.LITTERINIT_SOILLITTER_N_CONC_SUB, "i", "N litter\n subsoil", "litterinitSoilLitterNSub", 0.01)
		self.litterinitSoilLitterPSub = ModelAttribut(LC.LITTERINIT_SOILLITTER_P_SUB, "i", "P litter\n subsoil", "litterinitSoilLitterPSub", 0.001)
		self.litterinitSoilLitterKSub = ModelAttribut(LC.LITTERINIT_SOILLITTERMETAB_K_SUB, "i", "K litter\n subsoil", "litterinitSoilLitterKSub", 0.005)
		self.dictLitterInit = self.initDict("litterinit")

	def initEstimation(self):
		self.dictEstimation = {}
		self.estimationDropDown = ModelAttribut(LC.ESTIMATION_DROPDOWN, "i", "Estimation\nmethod", "estimationDropDown", -1)
		self.estimationW = ModelAttribut(LC.ESTIMATION_W, "i", "W", "estimationW", 100)
		self.estimationDbh = ModelAttribut(LC.ESTIMATION_DBH, "i", "Dbh", "estimationDbh", 35)
		self.initCanopy()
		# self.estimationA = self.canopyAvalueStemAllometry
		self.estimationA = ModelAttribut(LC.ESTIMATION_A, "i", "a", "estimationA", 2)
		self.estimationB = ModelAttribut(LC.ESTIMATION_B, "i", "b", "estimationB", 2.2)
		# self.estimationPLantingDens = ModelAttribut(LC.ESTIMATION_PLANTINGDENS, "i", "Plant\ndensity", "estimationPLantingDens",400)
		self.estimationShootRation = ModelAttribut(LC.ESTIMATION_SHOOTRATIO, "i", "Shoot\nratio", "estimationShootRation", 0.6)
		self.estimationMaxBio = ModelAttribut(LC.ESTIMATION_MAXBIO, "i", "Max\nbiomass", "estimationMaxBio", 800)
		self.estimationExpoK = ModelAttribut(LC.ESTIMATION_EXPON_K, "i", "exp\nk", "estimationExpoK", 0.1)
		self.estimationStandAge = ModelAttribut(LC.ESTIMATION_STAND_AGE, "i", "Stand\nage", "estimationStandAge", 30)
		# self.estimationInitalWeight = ModelAttribut(LC.ESTIMATION_INITAL_WEIGHT, "i", "Init\nweight", "estimationInitalWeight",0.1)
		self.estimationMikroZero = ModelAttribut(LC.ESTIMATION_MIKRO_ZERO, "i", u"µ0", "estimationMikroZero", 0.1)
		self.estimationD = ModelAttribut(LC.ESTIMATION_D, "i", "Decay\nrate", "estimationD", 5)
		self.dictEstimation = self.initDict("estimation")

	def initPlantQuality(self):
		self.dictplantQuality = {}
		self.plantQualityLigninLeaf = ModelAttribut(LC.PLANTQUALITYLIGNINLEAF, "i", "Lignin conc\nleaf", "plantQualityLigninLeaf", 0.05)
		self.plantQualityLigninStem = ModelAttribut(LC.PLANTQUALITYLIGNINSTEM, "i", "Lignin conc\nstem", "plantQualityLigninStem", 0.1)
		self.plantQualityLigninRoot = ModelAttribut(LC.PLANTQUALITYLIGNINROOT, "i", "Lignin conc\nroot", "plantQualityLigninRoot", 0.1)
		self.plantQualityPPLeaf = ModelAttribut(LC.PLANTQUALITYPPLEAF, "i", "Polyphenols conc\nleaf", "plantQualityPPLeaf", 0.0)
		self.plantQualityPPStem = ModelAttribut(LC.PLANTQUALITYPPSTEM, "i", "Polyphenols conc\nstem", "plantQualityPPStem", 0.0)
		self.plantQualityPPRoot = ModelAttribut(LC.PLANTQUALITYPPROOT, "i", "Polyphenols conc\nroot", "plantQualityPPRoot", 0.0)
		self.plantQualityRemobilisationEffiN = ModelAttribut(LC.PLANTQUALITYREMOBILISATIONEFFIN, "i", "Remob\nEff N", "plantQualityRemobilisationEffiN", 0.5)
		self.plantQualityRemobilisationEffiP = ModelAttribut(LC.PLANTQUALITYREMOBILISATIONEFFIP, "i", "Remob\nEff P", "plantQualityRemobilisationEffiP", 0.5)
		self.plantQualityRemobilisationEffiK = ModelAttribut(LC.PLANTQUALITYREMOBILISATIONEFFIK, "i", "Remob\nEff K", "plantQualityRemobilisationEffiK", 0.5)
		self.dictplantQuality = self.initDict("plantQuality")

	def initDict(self, name):
		''' this functions needs the name slice of the variable-string
			and returns a dict with the index/id as key and as value
			a list of all other members from the class "ModellAttribue"
		'''
		myDict = {}
		for key, values in self.__dict__.items():
			if qt_to_str(key).startswith(name):
				myDict[values.getIndex()] = values.getListMember()
		return myDict

	def getAllModelAttributes(self):
		return self.allModelAttribut

	def getParaDict(self):
		return self.dictPram

	def getBurnDict(self):
		return self.dictBurn

	def getFlagsDict(self):
		return self.dictFlags

	def getParaList(self):
		return self._parameterList

	def getFertiliserDict(self):
		return self.dictFertiliser

	def getAssimilatesDict(self):
		return self.dictAssimilates

	def getNpkDict(self):
		return self.dictNpk

	def getSuccessionDict(self):
		return self.dictSuccession

	def getLUSOMDict(self):
		return self.dictLUSOM

	def getIrrigationDict(self):
		return self.dictIrrigation

	def getLitterInitDict(self):
		return self.dictLitterInit

	def getEstimationDict(self):
		return self.dictEstimation

	def getPlantQualityDict(self):
		return self.dictplantQuality

	def getId(self):
		return qt_to_int(self.landuseID.getListMember()[2])

	def getName(self):
		return qt_to_str(self.name.getListMember()[2])

	def setToolTipsEditorConfig(self):
		INT = 0
		DOUBLE = 1
											# EditorPrams [DOUBLE/INT, RANGE, DIGITS, STEPS, SUFFIX]
		self.name.setToolTipsEditorConfig("User-defined land cover denomination")

		self.landuseID.setToolTipsEditorConfig("Internal ID of the land cover.\nNot editable")
		self.paraPlantingdayOne.setToolTipsEditorConfig("Planting date", [INT, (1, 365), 0, ModelValue(1), u" [ mm-dd]"])	 # only whole numbers
		self.paraPlantingdayTwo.setToolTipsEditorConfig("2nd planting date in a year, if applicable. Must be > Planting day 1", [INT, (1, 365), 0, ModelValue(1), u" [mm-dd]"])	 # only whole numbers
		self.paraSecondCropID.setToolTipsEditorConfig("Second crop in a rotation, plant only after first crop is harvested", [INT, (0, 100), 0, ModelValue(1), u" []"])	 # only whole numbers
		self.paraSlashingDay.setToolTipsEditorConfig("Date for slashing fallow vegetation, if perennial land cover is replaced", [INT, (1, 365), 0, ModelValue(1), u" [mm-dd]"])	# only whole numbers
		# die beiden folgenden LAIInitial und LAIMAx duerfen NIE Null sein!!!
		self.paraThousandSeed.setToolTipsEditorConfig("Weight of 1000 seeds (or cuttings); relevant for reserve pool", [DOUBLE, (0.0001, 50), 5, ModelValue(0.0001), u" [kg]"])	# 4 digits to display minimumm, not for parametrising
		self.paraLAIMAx.setToolTipsEditorConfig("Maximum leaf area index of a single plant", [DOUBLE, (0.01, 20), 3, ModelValue(0.01), u" [ ]"])	# 2 digits
		self.paraRootmax.setToolTipsEditorConfig("Physiological maximum rooting depth,\nconstrained also by soil depth", [INT, (10, 1000), 0, ModelValue(1), u" [cm]"])	# only whole numbers
#		self.paraRWDFine.setToolTipsEditorConfig("Fine root density", [DOUBLE, (0.00001, 0.05), 6, ModelValue(0.00001), u" [Mg.m\u00AF\u00B3]"])
		self.paraLAIrateMax.setToolTipsEditorConfig("LAI expansion rate max", [DOUBLE, (0.001, 1.00), 4, ModelValue(0.001), u" [ ]"])
#		self.paraLAIRateMax.setToolTipsEditorConfig("LAI expansion rate max", [DOUBLE, (0.01, 1.00), 3, ModelValue(0.01), u" [ ]"])
#		self.paraRootShape.setToolTipsEditorConfig("Rootstock cylinder radius over depth", [DOUBLE, (0.1, 10), 2, ModelValue(0.1), u" [ ]"])	 # 1 digit
		self.paraEvergreen.setToolTipsEditorConfig("Evergreen=0, fully decidious=1", [DOUBLE, (0.0, 1), 2, ModelValue(0.1), u" [ ]"])	 # 1 digit
		self.paraNFixation.setToolTipsEditorConfig("Biological N fixation as share of N uptake (of the previous day)", [DOUBLE, (0.0, 1), 3, ModelValue(0.01), u" [ ]"])
		self.paraKC.setToolTipsEditorConfig("Empirical single crop coefficient for evapotranspiration", [DOUBLE, (0.5, 2), 3, ModelValue(0.01), u" [ ]"])	 # 2 digits
		self.paraDroughAdaption.setToolTipsEditorConfig("Empirical factor WOFOST: Ability to extract water from the soil 1 (drought-sensitive) - 5 (tolerant)", [INT, (1, 5), 1, ModelValue(1), u" [ ]"])	 # only whole numbers
		self.paraWUE.setToolTipsEditorConfig("Water use efficiency", [INT, (100, 2000), 1, ModelValue(1), u" [l.kgDM\u00AF\u00B9]"])	# whole numbers
# # END first half
# # begin second half
		self.paraTBase.setToolTipsEditorConfig("Minimum air temperature for assimilation", [INT, (-10 , 30), 1, ModelValue(1), u" [°C]"])	 # whole numbers
		self.paraTMaxOne.setToolTipsEditorConfig("Upper threshold temperature for assimilation, reduced growth beyond", [INT, (15, 50), 1, ModelValue(1), u" [°C]"])	# whole numbers
		self.paraTMaxTwo.setToolTipsEditorConfig("Upper threshold temperature for assimilation, no growth beyond", [INT, (20, 70), 1, ModelValue(1), u" [°C]"])	 # whole numbers
		self.paraDD2Flower.setToolTipsEditorConfig("Degreedays until flowering", [INT, (100, 10000), 1, ModelValue(1), u" [degreeday]"])	# whole numbers
		self.paraDD2Harvest.setToolTipsEditorConfig("Degreedays until maturity", [INT, (100, 10000), 1, ModelValue(1), u" [degreeday]"])	# whole numbers
		self.paraDay1stFlower.setToolTipsEditorConfig("First flowering day, if not during first year", [INT, (1, 100000), 1, ModelValue(1), u" [d]"])	 # whole numbers, nur aktiv, wenn in Scenario nicht 'annual' angekreuzt ist
		self.paraStartFlowPeriod.setToolTipsEditorConfig("Phenological first flowering date in the season", [INT, (1, 365), 0, ModelValue(1), u" [mm-dd]"])	 # whole numbers
		self.paraEndFlowPeriod.setToolTipsEditorConfig("Phenological last flowering date in the season", [INT, (1, 365), 0, ModelValue(1), u" [mm-dd]"])	# whole numbers
		self.paraAlbedoMaxPlant.setToolTipsEditorConfig("Proportion of sunlight reflected by plant surface", [DOUBLE, (0, 1), 3, ModelValue(0.01), u" [ ]"])	# 2 digits

		self.paraMaintRespSteam.setToolTipsEditorConfig("Daily maintenance respiration of stem and branches as proportion of stem weight", [DOUBLE, (0.00001, 0.1), 6, ModelValue(0.00001), u" [ ]"])	 # 5 digits
		self.paraMaintRespLeaves.setToolTipsEditorConfig("Daily maintenance respiration of leaves and branches as proportion of leave weight", [DOUBLE, (0.00001, 0.1), 6, ModelValue(0.00001), u" [ ]"])	 # 5 digits
		self.paraMaintRespRoots.setToolTipsEditorConfig("Daily maintenance respiration of fine roots as proportion of fine root weight", [DOUBLE, (0.00001, 0.1), 6, ModelValue(0.00001), u" [ ]"])	 # 5 digits

		self.paraPlantingDens.setToolTipsEditorConfig("Number of individual plants per hectare under sole cropping", [INT, (1, 1000000), 0, ModelValue(1), u" [ha\u00AF\u00B9]"])


		# ##
		# hier die neuen Parameter
		self.paraLeafTurnoverTime.setToolTipsEditorConfig("Turnover time of leaves", [INT, (1, 3650), 1, ModelValue(1), u" [d]"])	 # [d] Turnover time of fine roots Range: 1-365 Default: 30
		self.stem_turnover_time.setToolTipsEditorConfig("Turnover time of stems", [DOUBLE, (1, 7300), 0, ModelValue(1), u"[days]"])
		self.paraFineRootTurnoverTime.setToolTipsEditorConfig("Turnover time of fine roots", [INT, (1, 3650), 1, ModelValue(1), u" [d]"])	 # [d] Turnover time of fine roots Range: 1-365 Default: 35
		self.paraRootcoarseProp.setToolTipsEditorConfig("Proportion of dWrt that becomes coarse (only trees)", [DOUBLE, (0.01, 0.99), 3, ModelValue(0.01), u" []"])	 # [] Proportion of dWrt that becomes structural (coarse) Range: 0.01-0.99 Default: 0.2
		self.paraToptlow.setToolTipsEditorConfig("Optimal lower Temperature for AMD Range", [INT, (5, 30), 1, ModelValue(1), u" [°C]"])	 # [°C] Optimal lower Temperature for AMD Range: 5-30 Default: 18
		# ##
		# EditorPrams [DOUBLE/INT, RANGE, DIGITS, STEPS, SUFFIX]


		###############################################
		self.flagAnnual.setToolTipsEditorConfig("Annual or perennial land cover? Annuals = ticked, perennials = unticked")
		self.flagExistingVegetation.setToolTipsEditorConfig("Tick this box to initialise vegetation present before the simulation run, e.g. natural forest (in succession tab)")
		self.flagBurned.setToolTipsEditorConfig("Is the soil burned before planting? Yes = ticked, no = unticked")
		self.flagPloughed.setToolTipsEditorConfig("Is the soil ploughed before planting? Yes = ticked, no = unticked")
		self.flagFertiliser.setToolTipsEditorConfig("Tick to enter details on fertiliser application in the fertiliser tab")
		self.flagManure.setToolTipsEditorConfig("Tick to enter details on manure application  in the manure tab")
		self.flagRubber.setToolTipsEditorConfig("Tick, if plant is producing latex")
		self.flagWeeds.setToolTipsEditorConfig("Tick box to enable weed growth")
		self.flagIrrigation.setToolTipsEditorConfig("Tick to enter details on irrigation in the irrigation tab")
		self.flagGrassland.setToolTipsEditorConfig("Grassland land cover")
		self.flagTerrestrial.setToolTipsEditorConfig("Terrestrial land cover = ticked (default), aquatic = unticked")
		self.flagIntercropped.setToolTipsEditorConfig("Is this land use intercropped 1 = Yes, 0 = No?")	 # , [INT, (0,1), 0, ModelValue(1), u" []"])
		self.flagPrun.setToolTipsEditorConfig("Is this crop pruned? 1 = Yes, 0 = No?")

#################################################
		self.BurnBurnDay.setToolTipsEditorConfig("Julian day when vegetation is burned", [INT, (1, 365), 0, ModelValue(1), u" [mm-dd]"])
		self.BurnCollect.setToolTipsEditorConfig("Is firewood collected before burning?\nYes = 1 No = 0", [INT, (0, 1), 0, ModelValue(1), u" [ ]"])
		self.BurnCollectDay.setToolTipsEditorConfig("Julian day of firewood collection", [INT, (1, 365), 0, ModelValue(1), u" [mm-dd]"])
		self.BurnRatioCollected.setToolTipsEditorConfig("Proportion of surface litter\ncollected as firewood", [DOUBLE, (0, 0.8), 3, ModelValue(0.05), u" [ ]"])	# 2 digits
		self.BurnEfficacy.setToolTipsEditorConfig("Proportion of surface litter burned during fire", [DOUBLE, (0, 1), 3, ModelValue(0.05), u" [ ]"])	# 2 digits

##################################################
		self.RubberTappingFrequency.setToolTipsEditorConfig("How often are trees tapped.\nE.g. 0.5 =every second day", [DOUBLE, (0.01, 1), 3, ModelValue(0.01), u" [ ]"])
		self.RubberTapSeasonStart.setToolTipsEditorConfig("Starting date of \ntapping season", [INT, (1, 365), 0, ModelValue(1), u" [mm-dd]"])
		self.RubberTapSeasonEnd.setToolTipsEditorConfig("Last date of \ntapping season", [INT, (1, 365), 0, ModelValue(1), u" [mm-dd]"])
		self.RubberPotLatexFlow.setToolTipsEditorConfig("Max. amount of latex \n produced per day", [DOUBLE, (0.002, 0.05), 4, ModelValue(0.001), u" [Mg.ha\u00AF\u00B9.d\u00AF\u00B9]"])
		self.RubberStemFracFactor.setToolTipsEditorConfig("Proportion of daily stem resource allocation being diverted to latex production/tapping ", [DOUBLE, (0.01, 0.8), 4, ModelValue(0.01), u" [ ]"])
		self.RubberDBHstartTapping.setToolTipsEditorConfig("DBH at which tapping normally starts (recommended value 16 cm = 50 cm tree circumference)", [INT, (10, 10000), 1, ModelValue(1), u" [cm]"])
		self.RubberTappingPanelMaxLen.setToolTipsEditorConfig("Tapping panel max. length [cm] considering two times half of stem circumference tapped to bottom, e.g. Default 2 x 150 cm = 300 cm", [INT, (0, 500), 1, ModelValue(1), u" [cm]"])
		self.RubberThicknessAtCutBark.setToolTipsEditorConfig("To be updated", [DOUBLE, (0, 1), 3, ModelValue(0.15), u" [cm]"])
##################################################
		self.runSpecNlimit.setToolTipsEditorConfig("Decimal percent of N supply for scenario testing\n1 is full supply, 0 is supply as given by current soil conditions.", [DOUBLE, (0, 1), 3, ModelValue(0.01), u" [dec %]"])	# 2 digits)
		self.runSpecPlimit.setToolTipsEditorConfig("Decimal percent of P supply for scenario testing\n1 is full supply, 0 is supply as given by current soil conditions.", [DOUBLE, (0, 1), 3, ModelValue(0.01), u" [dec %]"])	# 2 digits)
		self.runSpecKlimit.setToolTipsEditorConfig("Decimal percent of K supply for scenario testing\n1 is full supply, 0 is supply as given by current soil conditions.", [DOUBLE, (0, 1), 3, ModelValue(0.01), u" [dec %]"])	# 2 digits)
		self.runSpecWater.setToolTipsEditorConfig("Decimal percent of water supply for scenario testing\n1 is full supply, 0 is supply as given by current soil conditions.", [DOUBLE, (0, 1), 3, ModelValue(0.01), u" [dec %]"])	 # 2 digits)

##################################################
		self.assimilatesAmdD1.setToolTipsEditorConfig("Development stage 1 for maximum assimilation rate\n Must be < D2", [DOUBLE, (0, 2), 3, ModelValue(0.01), u" [ ]"])	 # 2 digits
		self.assimilatesAmdP1.setToolTipsEditorConfig("Maximum assimilation rate at D1", [INT, (0, 100), 1, ModelValue(1), u" [kgCO2/ha/h]"])	 # whole numbers
		self.assimilatesAmdD2.setToolTipsEditorConfig("Development stage 2 for maximum assimilation rate\n Must be > D1", [DOUBLE, (0, 2), 3, ModelValue(0.01), u" [ ]"])	 # !>AmdD1 # 2 digits
		self.assimilatesAmdP2.setToolTipsEditorConfig("Maximum assimilation rate at D2", [INT, (0, 100), 1, ModelValue(1), u" [kgCO2/ha/h]"])	 # whole numbers
#
		self.assimilatesSlaD1.setToolTipsEditorConfig("Development stage 1 for specific leaf area\n Must be < D2", [DOUBLE, (0, 2), 3, ModelValue(0.01), u" [ ]"])	# 2 digits
		self.assimilatesSlaP1.setToolTipsEditorConfig("Specific leaf area at D1", [INT, (5, 100), 1, ModelValue(1), u" [m\u00B2.kg\u00AF\u00B9]"])	 # whole numbers
		self.assimilatesSlaD2.setToolTipsEditorConfig("Development stage 2 for specific leaf area\n Must be > D1", [DOUBLE, (0, 2), 3, ModelValue(0.01), u" [ ]"])	# !>SLA D1 # 2 digits
		self.assimilatesSlaP2.setToolTipsEditorConfig("Specific leaf area at D2", [INT, (5, 100), 1, ModelValue(1), u" [m\u00B2.kg\u00AF\u00B9]"])	 # whole numbers
#
		self.assimilatesRootD1.setToolTipsEditorConfig("Development stage 1 for assimilate allocation to roots\n Must be < D2", [DOUBLE, (0, 2), 3, ModelValue(0.01), u" [ ]"])	 # 2 digits
		self.assimilatesRootP1.setToolTipsEditorConfig("Proportion of assimilates allocated to roots at D1", [DOUBLE, (0, 0.8), 3, ModelValue(0.01), u" [ ]"])	# 2 digits
		self.assimilatesRootD2.setToolTipsEditorConfig("Development stage 2 for assimilate allocation to roots\n Must be > D1", [DOUBLE, (0, 2), 3, ModelValue(0.01), u" [ ]"])	 # !>Root D1 # 2 digits
		self.assimilatesRootP2.setToolTipsEditorConfig("Proportion of assimilates allocated to roots at D2", [DOUBLE, (0, 0.8), 3, ModelValue(0.01), u" [ ]"])	# 2 digits
#
		self.assimilatesLeafD1.setToolTipsEditorConfig("Development stage 1 for assimilate allocation to leaves\n Must be < D2", [DOUBLE, (0, 2), 3, ModelValue(0.01), u" [ ]"])	# 2 digits
		self.assimilatesLeafP1.setToolTipsEditorConfig("Proportion of assimilates allocated to leaves at D1, total of leaves + harvestables must not exceed 1!", [DOUBLE, (0, 1), 3, ModelValue(0.01), u" [ ]"])	# 2 digits
		self.assimilatesLeafD2.setToolTipsEditorConfig("Development stage 2 for assimilate allocation to leaves\n Must be > D1", [DOUBLE, (0, 2), 3, ModelValue(0.01), u" [ ]"])	# !>Leaf D1 # 2 digits
		self.assimilatesLeafP2.setToolTipsEditorConfig("Proportion of assimilates allocated to leaves at D2, total of leaves + harvestables must not exceed 1!", [DOUBLE, (0, 1), 3, ModelValue(0.01), u" [ ]"])	# 2 digits
#
		self.assimilatesHarvestD1.setToolTipsEditorConfig("Development stage 1 for assimilate allocation to harvestable parts\n Must be < D2", [DOUBLE, (0, 2), 3, ModelValue(0.01), u" [ ]"])	# 2 digits
		self.assimilatesHarvestP1.setToolTipsEditorConfig("Proportion of assimilates allocated to harvestables at D1, total of leaves + harvestables must not exceed 1!", [DOUBLE, (0, 1), 3, ModelValue(0.01), u" [ ]"])	 # 2 digits
		self.assimilatesHarvestD2.setToolTipsEditorConfig("Development stage 2 for assimilate allocation to harvestable parts\n Must be > D1", [DOUBLE, (0, 2), 3, ModelValue(0.01), u" [ ]"])	# #!>Harvest D1 # 2 digits
		self.assimilatesHarvestP2.setToolTipsEditorConfig("Proportion of assimilates allocated to harvestables at D2, total of leaves + harvestables must not exceed 1!", [DOUBLE, (0, 1), 3, ModelValue(0.01), u" [ ]"])	 # 2 digits
#		 # Validierung: Die Summen RootP1+LeavesP1+HarvestP1 sowie RootP2+LeavesP2+HarvestP2 d￼rfen 1 nicht ￼berschreiten!
#################################################
		self.successionW.setToolTipsEditorConfig("Total biomass, dry matter", [DOUBLE, (0, 800), 3, ModelValue(0.1), u" [Mg.ha\u00AF\u00B9]"])	# 2 digits
		self.successionWrt.setToolTipsEditorConfig("Belowground biomass, dry matter", [DOUBLE, (0, 300), 3, ModelValue(0.1), u" [Mg.ha\u00AF\u00B9]"])	# 2 digits
		self.successionWlv.setToolTipsEditorConfig("Leaf biomass, dry matter", [DOUBLE, (0, 15), 3, ModelValue(0.1), u" [Mg.ha\u00AF\u00B9]"])	 # 2 digits
		self.successionWst.setToolTipsEditorConfig("Woody aboveground biomass, dry matter", [DOUBLE, (0, 600), 3, ModelValue(0.1), u" [Mg.ha\u00AF\u00B9]"])	# 2 digits
		self.w_reserves.setToolTipsEditorConfig("Growth reserve biomass, dry matter", [DOUBLE, (0, 200), 3, ModelValue(0.001), u"[Mg/ha]"])
		
		self.crownRadiusCurrent.setToolTipsEditorConfig("Crown radius of present/existing vegetation [m]", [DOUBLE, (0.01, 20), 3, ModelValue(0.01), u" [m]"])
		self.rootSysDepth.setToolTipsEditorConfig("Rooting depth of present/existing vegetation [m]", [DOUBLE, (0.1, 10), 3, ModelValue(0.1), u" [m]"])
		self.plantAge.setToolTipsEditorConfig("Plant age of present/existing vegetation [days], 0 = model estimate", [DOUBLE, (0, 100000), 1, ModelValue(1), u" [days]"])
#################################################
		self.LUSOMActiveFracSOMTop.setToolTipsEditorConfig("Active fraction of SOM in topsoil", [DOUBLE, (0, 1), 3, ModelValue(0.05), u" [ ]"])
		self.LUSOMSlowFracSOMTop.setToolTipsEditorConfig("Slow fraction of SOM in topsoil", [DOUBLE, (0, 1), 3, ModelValue(0.05), u" [ ]"])
		self.LUSOMActiveFracSOMSub.setToolTipsEditorConfig("Active fraction of SOM in subsoil", [DOUBLE, (0, 1), 3, ModelValue(0.05), u" [ ]"])
		self.LUSOMSlowFracSOMSub.setToolTipsEditorConfig("Slow fraction of SOM in subsoil", [DOUBLE, (0, 1), 3, ModelValue(0.05), u" [ ]"])
		self.LUSOMModifier.setToolTipsEditorConfig("Multiplier for land use history effect on organic C and Nt", [DOUBLE, (0.7, 1.3), 3, ModelValue(0.05), u" [ ]"])
###################################################
		self.plantImpactCoverEfficiency.setToolTipsEditorConfig("Efficiency of plant litter in reducing erodibility", [DOUBLE, (0, 1), 4, ModelValue(0.002), u" [ ]"])
		self.plantImpactBDimpact.setToolTipsEditorConfig("Loosening or compacting effect of roots, expressed as multiplier for bulk density", [DOUBLE, (0.7, 1.3), 3, ModelValue(0.01), u" [ ]"])
		self.plantImpactNutrientAvailability.setToolTipsEditorConfig("Efficiency of roots to access sorbed nutrients (fraction of sorbed nutrients)", [DOUBLE, (0.0, 0.8), 3, ModelValue(0.01), u" [ ]"])
		self.plantImpactGermination.setToolTipsEditorConfig("Germination depending on soil moisture = 0, or at planting = 1", [DOUBLE, (0, 1), 0, ModelValue(1), u" [ ]"])
		self.plantImpactNitrification.setToolTipsEditorConfig("Impact of plants on nitrification (multiplier for NO3 in mineral N)", [DOUBLE, (0.5, 1.5), 3, ModelValue(0.01), u" [ ]"])
###################################################
		self.npkNitrogenLeaf_D1.setToolTipsEditorConfig("Development stage 1 for target N concentration in leaves\n Must be < D2", [DOUBLE, (0, 2), 3, ModelValue(0.01), u" [ ]"])
		self.npkNitrogenRoot_D1.setToolTipsEditorConfig("Development stage 1 for target N concentration in roots\n Must be < D2", [DOUBLE, (0, 2), 3, ModelValue(0.01), u" [ ]"])
		self.npkNitrogenStem_D1.setToolTipsEditorConfig("Development stage 1 for target N concentration in stems\n Must be < D2", [DOUBLE, (0, 2), 3, ModelValue(0.01), u" [ ]"])
		self.npkNitrogenFruit_D1.setToolTipsEditorConfig("Development stage 1 for target N concentration in harvestables\n Must be < D2", [DOUBLE, (0, 2), 3, ModelValue(0.01), u" [ ]"])

		# hier
		self.npkNitrogenLeaf_P1.setToolTipsEditorConfig("Target N concentration leaves at development stage D1", [DOUBLE, (0.001, 0.04), 5, ModelValue(0.0001), u" [ ]"])
		# hier
		self.npkNitrogenRoot_P1.setToolTipsEditorConfig("Target N concentration roots at development stage D1", [DOUBLE, (0.001, 0.04), 5, ModelValue(0.0001), u" [ ]"])
		# hier
		self.npkNitrogenStem_P1.setToolTipsEditorConfig("Target N concentration stems at development stage D1", [DOUBLE, (0.001, 0.04), 5, ModelValue(0.0001), u" [ ]"])
		self.npkNitrogenFruit_P1.setToolTipsEditorConfig("Target N concentration harvestables at development stage D1", [DOUBLE, (0.001, 0.05), 5, ModelValue(0.0001), u" [ ]"])

		self.npkNitrogenLeaf_D2.setToolTipsEditorConfig("Development stage 2 for target N concentration in leaves\n Must be > D1", [DOUBLE, (0, 2), 3, ModelValue(0.01), u" [ ]"])
		self.npkNitrogenRoot_D2.setToolTipsEditorConfig("Development stage 2 for target N concentration in roots\n Must be > D1", [DOUBLE, (0, 2), 3, ModelValue(0.01), u" [	]"])
		self.npkNitrogenStem_D2.setToolTipsEditorConfig("Development stage 2 for target N concentration in stems\n Must be > D1", [DOUBLE, (0, 2), 3, ModelValue(0.01), u" [ ]"])
		self.npkNitrogenFruit_D2.setToolTipsEditorConfig("Development stage 2 for target N concentration in harvestables\n Must be > D1", [DOUBLE, (0, 2), 3, ModelValue(0.01), u" [ ]"])

		# hier
		self.npkNitrogenLeaf_P2.setToolTipsEditorConfig("Target N concentration leaves at development stage D2", [DOUBLE, (0.001, 0.04), 5, ModelValue(0.0001), u" [ ]"])
		# hier
		self.npkNitrogenRoot_P2.setToolTipsEditorConfig("Target N concentration roots at development stage D2", [DOUBLE, (0.001, 0.04), 5, ModelValue(0.0001), u" [ ]"])
		# hier
		self.npkNitrogenStem_P2.setToolTipsEditorConfig("Target N concentration stems at development stage D2", [DOUBLE, (0.001, 0.04), 5, ModelValue(0.0001), u" [ ]"])
		self.npkNitrogenFruit_P2.setToolTipsEditorConfig("Target N concentration harvestables at development stage D2", [DOUBLE, (0.001, 0.05), 5, ModelValue(0.0001), u" [ ]"])
##################
		self.npkPhosphorusLeaf_D1.setToolTipsEditorConfig("Development stage 1 for target P concentration in leaves\n Must be < D2", [DOUBLE, (0, 2), 3, ModelValue(0.01), u" [ ]"])
		self.npkPhosphorusRoot_D1.setToolTipsEditorConfig("Development stage 1 for target P concentration in roots\n Must be < D2", [DOUBLE, (0, 2), 3, ModelValue(0.01), u" [ ]"])
		self.npkPhosphorusStem_D1.setToolTipsEditorConfig("Development stage 1 for target P concentration in stems\n Must be < D2", [DOUBLE, (0, 2), 3, ModelValue(0.01), u" [ ]"])
		self.npkPhosphorusFruit_D1.setToolTipsEditorConfig("Development stage 1 for target P concentration in harvestables\n Must be < D2", [DOUBLE, (0, 2), 3, ModelValue(0.01), u" [ ]"])

		self.npkPhosphorusLeaf_P1.setToolTipsEditorConfig("Target P concentration leaves at development stage D1", [DOUBLE, (0.0001, 0.05), 5, ModelValue(0.0001), u" [ ]"])
		self.npkPhosphorusRoot_P1.setToolTipsEditorConfig("Target P concentration roots at development stage D1", [DOUBLE, (0.0001, 0.05), 5, ModelValue(0.0001), u" [ ]"])
		self.npkPhosphorusStem_P1.setToolTipsEditorConfig("Target P concentration stems at development stage D1", [DOUBLE, (0.0001, 0.05), 5, ModelValue(0.0001), u" [ ]"])
		self.npkPhosphorusFruit_P1.setToolTipsEditorConfig("Target P concentration harvestables at development stage D1", [DOUBLE, (0.0001, 0.05), 5, ModelValue(0.0001), u" [ ]"])


		self.npkPhosphorusLeaf_D2.setToolTipsEditorConfig("Development stage 2 for target P concentration in leaves\n Must be > D1", [DOUBLE, (0, 2), 3, ModelValue(0.01), u" [ ]"])
		self.npkPhosphorusRoot_D2.setToolTipsEditorConfig("Development stage 2 for target P concentration in roots\n Must be > D1", [DOUBLE, (0, 2), 3, ModelValue(0.01), u" [ ]"])
		self.npkPhosphorusStem_D2.setToolTipsEditorConfig("Development stage 2 for target P concentration in stems\n Must be > D1", [DOUBLE, (0, 2), 3, ModelValue(0.01), u" [ ]"])
		self.npkPhosphorusFruit_D2.setToolTipsEditorConfig("Development stage 2 for target P concentration in harvestables\n Must be > D1", [DOUBLE, (0, 2), 3, ModelValue(0.01), u" [ ]"])

		self.npkPhosphorusLeaf_P2.setToolTipsEditorConfig("Target P concentration leaves at development stage D2", [DOUBLE, (0.0001, 0.05), 5, ModelValue(0.0001), u" [ ]"])
		self.npkPhosphorusRoot_P2.setToolTipsEditorConfig("Target P concentration roots at development stage D2", [DOUBLE, (0.0001, 0.05), 5, ModelValue(0.0001), u" [ ]"])
		self.npkPhosphorusStem_P2.setToolTipsEditorConfig("Target P concentration stems at development stage D2", [DOUBLE, (0.0001, 0.05), 5, ModelValue(0.0001), u" [ ]"])
		self.npkPhosphorusFruit_P2.setToolTipsEditorConfig("Target P concentration harvestables at development stage D2", [DOUBLE, (0.0001, 0.05), 5, ModelValue(0.0001), u" [ ]"])
##############
		self.npkPotassiumLeaf_D1.setToolTipsEditorConfig("Development stage 1 for target K concentration in leaves\n Must be < D2", [DOUBLE, (0, 2), 3, ModelValue(0.01), u" [ ]"])
		self.npkPotassiumRoot_D1.setToolTipsEditorConfig("Development stage 1 for target K concentration in roots\n Must be < D2", [DOUBLE, (0, 2), 3, ModelValue(0.01), u" [ ]"])
		self.npkPotassiumStem_D1.setToolTipsEditorConfig("Development stage 1 for target K concentration in stems\n Must be < D2", [DOUBLE, (0, 2), 3, ModelValue(0.01), u" [ ]"])
		self.npkPotassiumFruit_D1.setToolTipsEditorConfig("Development stage 1 for target K concentration in harvestables\n Must be < D2", [DOUBLE, (0, 2), 3, ModelValue(0.01), u" [ ]"])

		# hier
		self.npkPotassiumLeaf_P1.setToolTipsEditorConfig("Target K concentration leaves at development stage D1", [DOUBLE, (0.001, 0.04), 5, ModelValue(0.0001), u" [ ]"])
		# hier
		self.npkPotassiumRoot_P1.setToolTipsEditorConfig("Target K concentration roots at development stage D1", [DOUBLE, (0.001, 0.04), 5, ModelValue(0.0001), u" [ ]"])
		# hier
		self.npkPotassiumStem_P1.setToolTipsEditorConfig("Target K concentration stems at development stage D1", [DOUBLE, (0.001, 0.04), 5, ModelValue(0.0001), u" [ ]"])
		self.npkPotassiumFruit_P1.setToolTipsEditorConfig("Target K concentration harvestables at development stage D1", [DOUBLE, (0.001, 0.05), 5, ModelValue(0.0001), u" [ ]"])

		self.npkPotassiumLeaf_D2.setToolTipsEditorConfig("Development stage 2 for target K concentration in leaves\n Must be > D1", [DOUBLE, (0, 2), 3, ModelValue(0.01), u" [ ]"])
		self.npkPotassiumRoot_D2.setToolTipsEditorConfig("Development stage 2 for target K concentration in roots\n Must be > D1", [DOUBLE, (0, 2), 3, ModelValue(0.01), u" [ ]"])
		self.npkPotassiumStem_D2.setToolTipsEditorConfig("Development stage 2 for target K concentration in stems\n Must be > D1", [DOUBLE, (0, 2), 3, ModelValue(0.01), u" [ ]"])
		self.npkPotassiumFruit_D2.setToolTipsEditorConfig("Development stage 2 for target K concentration in harvestables\n Must be > D1", [DOUBLE, (0, 2), 3, ModelValue(0.01), u" [ ]"])

		# hier
		self.npkPotassiumLeaf_P2.setToolTipsEditorConfig("Target K concentration leaves at development stage D2", [DOUBLE, (0.001, 0.04), 5, ModelValue(0.0001), u" [ ]"])
		# hier
		self.npkPotassiumRoot_P2.setToolTipsEditorConfig("Target K concentration roots at development stage D2", [DOUBLE, (0.001, 0.04), 5, ModelValue(0.0001), u" [ ]"])
		# hier
		self.npkPotassiumStem_P2.setToolTipsEditorConfig("Target K concentration stems at development stage D2", [DOUBLE, (0.001, 0.04), 5, ModelValue(0.0001), u" [ ]"])
		self.npkPotassiumFruit_P2.setToolTipsEditorConfig("Target K concentration harvestables at development stage D2", [DOUBLE, (0.001, 0.05), 5, ModelValue(0.0001), u" [ ]"])

######################################################
#		 self.irrigationDeficit.setToolTipsEditorConfig("","",u" ")# wird ge￤ndert - drop down
#		 self.irrigationSource.setToolTipsEditorConfig("","",u" ")# wird ge￤ndert - drop down
		self.irrigationLoss.setToolTipsEditorConfig("Proportion of irrigation water lost", [DOUBLE, (0, 1), 3, ModelValue(0.01), u" [ ]"])	# 2 digits
		self.irrigationDay_1.setToolTipsEditorConfig("Irrigation date 1", [INT, (1, 365), 1, ModelValue(1), u" [mm-dd]"])	 # rest here only whole numbers
		self.irrigationDay_1_Quant.setToolTipsEditorConfig("Amount of irrigation water applied at date 1", [INT, (0, 1000), 1, ModelValue(1), u" [mm]"])
		self.irrigationDay_2.setToolTipsEditorConfig("Irrigation date 2", [INT, (1, 365), 1, ModelValue(1), u" [mm-dd]"])	 # !>irrigationDay_1
		self.irrigationDay_2_Quant.setToolTipsEditorConfig("Amount of irrigation water applied at date 2", [INT, (0, 1000), 1, ModelValue(1), u" [mm]"])
		self.irrigationDay_3.setToolTipsEditorConfig("Irrigation date 3", [INT, (1, 365), 1, ModelValue(1), u" [mm-dd]"])	 # !>irrigationDay_2
		self.irrigationDay_3_Quant.setToolTipsEditorConfig("Amount of irrigation water applied at date 3", [INT, (0, 1000), 1, ModelValue(1), u" [mm]"])
		self.irrigationDay_4.setToolTipsEditorConfig("Irrigation date 4", [INT, (1, 365), 1, ModelValue(1), u" [mm-dd]"])	 # !>irrigationDay_3
		self.irrigationDay_4_Quant.setToolTipsEditorConfig("Amount of irrigation water applied at date 4", [INT, (0, 1000), 1, ModelValue(1), u" [mm]"])
		self.irrigationDay_5.setToolTipsEditorConfig("Irrigation date 5", [INT, (1, 365), 1, ModelValue(1), u" [mm-dd]"])	 # !>irrigationDay_4
		self.irrigationDay_5_Quant.setToolTipsEditorConfig("Amount of irrigation water applied at date 5", [INT, (0, 1000), 1, ModelValue(1), u" [mm]"])
		self.irrigationDay_6.setToolTipsEditorConfig("Irrigation date 6", [INT, (1, 365), 1, ModelValue(1), u" [mm-dd]"])	 # !>irrigationDay_5
		self.irrigationDay_6_Quant.setToolTipsEditorConfig("Amount of irrigation water applied at date 6", [INT, (0, 1000), 1, ModelValue(1), u" [mm]"])
		self.irrigationDay_7.setToolTipsEditorConfig("Irrigation date 7", [INT, (1, 365), 1, ModelValue(1), u" [mm-dd]"])	 # !>irrigationDay_6
		self.irrigationDay_7_Quant.setToolTipsEditorConfig("Amount of irrigation water applied at date 7", [INT, (0, 1000), 1, ModelValue(1), u" [mm]"])
		self.irrigationDay_8.setToolTipsEditorConfig("Irrigation date 8", [INT, (1, 365), 1, ModelValue(1), u"mm-dd"])	# !>irrigationDay_7
		self.irrigationDay_8_Quant.setToolTipsEditorConfig("Amount of irrigation water applied at date 8", [INT, (0, 1000), 1, ModelValue(1), u" [mm]"])
		self.irrigationDay_9.setToolTipsEditorConfig("Irrigation date 9", [INT, (1, 365), 1, ModelValue(1), u"mm-dd"])	# !>irrigationDay_8
		self.irrigationDay_9_Quant.setToolTipsEditorConfig("Amount of irrigation water applied at date 9", [INT, (0, 1000), 1, ModelValue(1), u" [mm]"])
		self.irrigationDay_10.setToolTipsEditorConfig("Irrigation date 10", [INT, (1, 365), 1, ModelValue(1), u"mm-dd"])	# !>irrigationDay_9
		self.irrigationDay_10_Quant.setToolTipsEditorConfig("Amount of irrigation water applied at date 10", [INT, (0, 1000), 1, ModelValue(1), u" [mm]"])
################################################
		self.litterinitSurfLitterDM.setToolTipsEditorConfig("Amount of surface litter (DM) on the soil", [DOUBLE, (0, 20), 4, ModelValue(0.1), u" [Mg/ha]"])
		self.litterinitSurfLitterLignin.setToolTipsEditorConfig("Proportion of lignin in surface litter", [DOUBLE, (0, 0.5), 3, ModelValue(0.01), u" [ ]"])
		self.litterinitSurfLitterN.setToolTipsEditorConfig("Concentration of N in surface litter", [DOUBLE, (0, 0.1), 4, ModelValue(0.001), u" [ ]"])
		self.litterinitSurfLitterP.setToolTipsEditorConfig("Concentration of P in surface litter)", [DOUBLE, (0, 0.05), 5, ModelValue(0.0001), u" [ ]"])	# 4 digits
		self.litterinitSurfLitterMetabK.setToolTipsEditorConfig("Concentration of K in surface litter", [DOUBLE, (0, 0.2), 4, ModelValue(0.001), u" [ ]"])
		self.litterinitSoilLitterDMTop.setToolTipsEditorConfig("Amount of litter (DM) in the topsoil", [DOUBLE, (0, 20), 4, ModelValue(0.1), u" [Mg/ha]"])
		self.litterinitSoilLitterLigninTop.setToolTipsEditorConfig("Proportion of lignin in topsoil litter", [DOUBLE, (0, 0.5), 3, ModelValue(0.01), u" [ ]"])
		self.litterinitSoilLitterNTop.setToolTipsEditorConfig("Concentration of N in topsoil litter", [DOUBLE, (0, 0.1), 4, ModelValue(0.001), u" [ ]"])
		self.litterinitSoilLitterPTop.setToolTipsEditorConfig("Concentration of P in topsoil litter", [DOUBLE, (0, 0.05), 5, ModelValue(0.0001), u" [ ]"])
		self.litterinitSoilLitterKTop.setToolTipsEditorConfig("Concentration of K in topsoil litter", [DOUBLE, (0, 0.2), 4, ModelValue(0.001), u" [ ]"])
		self.litterinitSoilLitterDMSub.setToolTipsEditorConfig("Amount of litter (DM) in the subsoil", [DOUBLE, (0, 20), 4, ModelValue(0.1), u" [Mg/ha]"])
		self.litterinitSoilLitterLigninSub.setToolTipsEditorConfig("Proportion of lignin in subsoil litter", [DOUBLE, (0, 0.5), 3, ModelValue(0.01), u" [ ]"])
		self.litterinitSoilLitterNSub.setToolTipsEditorConfig("Concentration of N in subsoil litter", [DOUBLE, (0, 0.1), 4, ModelValue(0.001), u" [ ]"])
		self.litterinitSoilLitterPSub.setToolTipsEditorConfig("Concentration of P in subsoil litter", [DOUBLE, (0, 0.05), 5, ModelValue(0.0001), u" [ ]"])
		self.litterinitSoilLitterKSub.setToolTipsEditorConfig("Concentration of K in subsoil litter", [DOUBLE, (0, 0.2), 4, ModelValue(0.001), u" [ ]"])
		##################################
		self.estimationDropDown.setToolTip(u"Please choose a biomass estimation method and fill the highlighted cells\nDestructive measurement\nAllometric equation W=a*dbh**b\nPlateau function W=Wmax*(1-exp(-k*StandAge))\nGompertz curve W=W0*exp(µ0/D*(1-exp(-D)))")
		self.estimationW.setToolTipsEditorConfig("Total biomass estimate by destructive measurement", [DOUBLE, (0.1, 400), 3, ModelValue(1), u" [Mg.ha\u00AF\u00B9]"])	# 2 digits
		self.estimationDbh.setToolTipsEditorConfig("Diameter at breast height\nAllometric equation W=a*dbh**b", [DOUBLE, (1, 100), 3, ModelValue(0.1), u" [cm]"])	 # 1 digit
		self.estimationA.setToolTipsEditorConfig("Empirical coefficient for allometric equation\nAllometric equation W=a*dbh**b", [DOUBLE, (0, 20), 3, ModelValue(0.01), u" [ ]"])	# 2 digits
		self.estimationB.setToolTipsEditorConfig("Empirical exponent for allometric equation\nAllometric equation W=a*dbh**b", [DOUBLE, (0, 4), 3, ModelValue(0.01), u" [ ]"])	# 2 digits
		# self.estimationPLantingDens.setToolTipsEditorConfig("Density of individual plants per hectare",[INT, (1,1000000),1, ModelValue(1),u" [ha\u00AF\u00B9]"])# whole numbers only. Darf nie 0 sein!
		self.estimationShootRation.setToolTipsEditorConfig("Share of aboveground over total biomass", [DOUBLE, (0, 0.9), 3, ModelValue(0.01), u" [ ]"])	 # 2 digits
		self.estimationMaxBio.setToolTipsEditorConfig("Maximum biomass for plateau function\nPlateau function W=Wmax*(1-exp(-k*StandAge)) and Gompertz curve: W=W_max*exp(-D*exp(-µ*StandAge))", [INT, (1, 800), 1, ModelValue(1), u" [Mg.ha\u00AF\u00B9]"])	# whole numbers
		self.estimationExpoK.setToolTipsEditorConfig("Exponent for plateau function\nPlateau function W=Wmax*(1-exp(-k*StandAge))", [DOUBLE, (0.02, 0.5), 3, ModelValue(0.01), u" [ ]"])	# 2 digits
		self.estimationStandAge.setToolTipsEditorConfig("Age of vegetation", [INT, (1, 200), 3, ModelValue(1), u" [a]"])	# whole numbers
		# self.estimationInitalWeight.setToolTipsEditorConfig(u"Initial weight at planting for Gompertz curve\nGompertz function: W=W_max*exp(-D*exp(-µ*StandAge))",[DOUBLE, (0.01,0.7), 2, ModelValue(0.01),u" [Mg.ha\u00AF\u00B9]"])# 2 digits
		self.estimationMikroZero.setToolTipsEditorConfig(u"Empirical growth factor for Gompertz curve\nGompertz function: W=W_max*exp(-D*exp(-µ*StandAge))", [DOUBLE, (0.02, 0.65), 3, ModelValue(0.01), u" [ ]"])	# 2 digits
		self.estimationD.setToolTipsEditorConfig(u"Decay factor for Gompertz curve\nGompertz function: W=W_max*exp(-D*exp(-µ*StandAge))", [DOUBLE, (3, 8), 3, ModelValue(0.1), u" [ ]"])	# 2 digits

#####################
		self.plantQualityLigninLeaf.setToolTipsEditorConfig("Lignin concentration in leaves", [DOUBLE, (0, 0.5), 3, ModelValue(0.01), u" [ ]"])
		self.plantQualityLigninStem.setToolTipsEditorConfig("Lignin concentration in stems", [DOUBLE, (0, 0.7), 3, ModelValue(0.01), u" [ ]"])
		self.plantQualityLigninRoot.setToolTipsEditorConfig("Lignin concentration in roots", [DOUBLE, (0, 0.7), 3, ModelValue(0.01), u" [ ]"])
		#self.plantQualityPPLeaf.setToolTipsEditorConfig("Polyphenol concentration in leaves", [DOUBLE, (0, 0.5), 3, ModelValue(0.01), u" [ ]"])
		#self.plantQualityPPStem.setToolTipsEditorConfig("Polyphenol concentration in stems", [DOUBLE, (0, 0.5), 3, ModelValue(0.01), u" [ ]"])
		#self.plantQualityPPRoot.setToolTipsEditorConfig("Polyphenol concentration in roots", [DOUBLE, (0, 0.5), 3, ModelValue(0.01), u" [ ]"])
		self.plantQualityPPLeaf.setToolTipsEditorConfig("Condensed polyphenol concentration in leaves", [DOUBLE, (0, 0.2), 3, ModelValue(0.01), u" [ ]"])
		self.plantQualityPPStem.setToolTipsEditorConfig("Condensed polyphenol concentration in stems", [DOUBLE, (0, 0.2), 3, ModelValue(0.01), u" [ ]"])
		self.plantQualityPPRoot.setToolTipsEditorConfig("Condensed polyphenol concentration in roots/storage", [DOUBLE, (0, 0.2), 3, ModelValue(0.01), u" [ ]"])
		self.plantQualityRemobilisationEffiN.setToolTipsEditorConfig("Remobilisation efficiency for N before abscission", [DOUBLE, (0, 1), 3, ModelValue(0.01), u" [ ]"])	 # 2 digits
		self.plantQualityRemobilisationEffiP.setToolTipsEditorConfig("Remobilisation efficiency for P before abscission", [DOUBLE, (0, 1), 3, ModelValue(0.01), u" [ ]"])	 # 2 digits
		self.plantQualityRemobilisationEffiK.setToolTipsEditorConfig("Remobilisation efficiency for K before abscission", [DOUBLE, (0, 1), 3, ModelValue(0.01), u" [ ]"])	 # 2 digits
#####################


		self.fertilDayOne.setToolTipsEditorConfig("Date of 1st fertiliser application, converted into Julian day", [INT, (1, 365), 1, ModelValue(1), u"mm-dd"])	 # this section only whole numbers
		self.fertilDayOneAmount.setToolTipsEditorConfig("Amount of fertiliser applied at date 1", [INT, (0, 1000), 1, ModelValue(1), u" [kg/ha\u00AF\u00B9]"])
		self.fertilDayOneTyp.setToolTipsEditorConfig("Fertiliser type used date 1", [INT, (0, 0), 0, ModelValue(0), u" [ ]"])
		self.fertilDayOneN.setToolTipsEditorConfig(u"N", [DOUBLE, (0, 0), 4, ModelValue(0), u" [kg/ha\u00AF\u00B9]"])
		self.fertilDayOneP.setToolTipsEditorConfig(u"P", [DOUBLE, (0, 0), 4, ModelValue(0), u" [kg/ha\u00AF\u00B9]"])
		self.fertilDayOneK.setToolTipsEditorConfig(u"K", [DOUBLE, (0, 0), 4, ModelValue(0), u" [kg/ha\u00AF\u00B9]"])

		self.fertilDayTwo.setToolTipsEditorConfig("Date of 2nd fertiliser application, converted into Julian day", [INT, (1, 365), 1, ModelValue(1), u"mm-dd"])	 # !>fertiliser_1_Julian
		self.fertilDayTwoAmount.setToolTipsEditorConfig("Amount of fertiliser applied at date 2", [INT, (0, 1000), 1, ModelValue(1), u" [kg/ha\u00AF\u00B9]"])
		self.fertilDayTwoTyp.setToolTipsEditorConfig("Fertiliser type used date 2", [INT, (0, 0), 0, ModelValue(0), u" [ ]"])
		self.fertilDayTwoN.setToolTipsEditorConfig(u"N", [DOUBLE, (0, 0), 4, ModelValue(0), u" [kg/ha\u00AF\u00B9]"])
		self.fertilDayTwoP.setToolTipsEditorConfig(u"P", [DOUBLE, (0, 0), 4, ModelValue(0), u" [kg/ha\u00AF\u00B9]"])
		self.fertilDayTwoK.setToolTipsEditorConfig(u"K", [DOUBLE, (0, 0), 4, ModelValue(0), u" [kg/ha\u00AF\u00B9]"])

		self.fertilDayThree.setToolTipsEditorConfig("Date of 3rd fertiliser application, converted into Julian day", [INT, (1, 365), 1, ModelValue(1), u"mm-dd"])	 # !>fertiliser_2_Julian
		self.fertilDayThreeAmount.setToolTipsEditorConfig("Amount of fertiliser applied at date 3", [INT, (0, 1000), 1, ModelValue(1), u" [kg/ha\u00AF\u00B9]"])
		self.fertilDayThreeTyp.setToolTipsEditorConfig("Fertiliser type used date 3", [INT, (0, 0), 0, ModelValue(0), u" [ ]"])
		self.fertilDayThreeN.setToolTipsEditorConfig(u"N", [DOUBLE, (0, 0), 4, ModelValue(0), u" [kg/ha\u00AF\u00B9]"])
		self.fertilDayThreeP.setToolTipsEditorConfig(u"P", [DOUBLE, (0, 0), 4, ModelValue(0), u" [kg/ha\u00AF\u00B9]"])
		self.fertilDayThreeK.setToolTipsEditorConfig(u"K", [DOUBLE, (0, 0), 4, ModelValue(0), u" [kg/ha\u00AF\u00B9]"])

# four
		self.fertilDayFour.setToolTipsEditorConfig("Date of 4th fertiliser application, converted into Julian day", [INT, (1, 365), 1, ModelValue(1), u"mm-dd"])	# !>fertiliser_2_Julian
		self.fertilDayFourAmount.setToolTipsEditorConfig("Amount of fertiliser applied at date 4", [INT, (0, 1000), 1, ModelValue(1), u" [kg/ha\u00AF\u00B9]"])
		self.fertilDayFourTyp.setToolTipsEditorConfig("Fertiliser type used date 4", [INT, (0, 0), 0, ModelValue(0), u" [ ]"])
		self.fertilDayFourN.setToolTipsEditorConfig(u"N", [DOUBLE, (0, 0), 4, ModelValue(0), u" [kg/ha\u00AF\u00B9]"])
		self.fertilDayFourP.setToolTipsEditorConfig(u"P", [DOUBLE, (0, 0), 4, ModelValue(0), u" [kg/ha\u00AF\u00B9]"])
		self.fertilDayFourK.setToolTipsEditorConfig(u"K", [DOUBLE, (0, 0), 4, ModelValue(0), u" [kg/ha\u00AF\u00B9]"])

# five
		self.fertilDayFive.setToolTipsEditorConfig("Date of 5th fertiliser application, converted into Julian day", [INT, (1, 365), 1, ModelValue(1), u"mm-dd"])	# !>fertiliser_2_Julian
		self.fertilDayFiveAmount.setToolTipsEditorConfig("Amount of fertiliser applied at date 5", [INT, (0, 1000), 1, ModelValue(1), u" [kg/ha\u00AF\u00B9]"])
		self.fertilDayFiveTyp.setToolTipsEditorConfig("Fertiliser type used date 5", [INT, (0, 0), 0, ModelValue(0), u" [ ]"])
		self.fertilDayFiveN.setToolTipsEditorConfig(u"N", [DOUBLE, (0, 0), 4, ModelValue(0), u" [kg/ha\u00AF\u00B9]"])
		self.fertilDayFiveP.setToolTipsEditorConfig(u"P", [DOUBLE, (0, 0), 4, ModelValue(0), u" [kg/ha\u00AF\u00B9]"])
		self.fertilDayFiveK.setToolTipsEditorConfig(u"K", [DOUBLE, (0, 0), 4, ModelValue(0), u" [kg/ha\u00AF\u00B9]"])

# six
		self.fertilDaySix.setToolTipsEditorConfig("Date of 6th fertiliser application, converted into Julian day", [INT, (1, 365), 1, ModelValue(1), u"mm-dd"])	 # !>fertiliser_2_Julian
		self.fertilDaySixAmount.setToolTipsEditorConfig("Amount of fertiliser applied at date 6", [INT, (0, 1000), 1, ModelValue(1), u" [kg/ha\u00AF\u00B9]"])
		self.fertilDaySixTyp.setToolTipsEditorConfig("Fertiliser type used date 6", [INT, (0, 0), 0, ModelValue(0), u" [ ]"])
		self.fertilDaySixN.setToolTipsEditorConfig(u"N", [DOUBLE, (0, 0), 4, ModelValue(0), u" [kg/ha\u00AF\u00B9]"])
		self.fertilDaySixP.setToolTipsEditorConfig(u"P", [DOUBLE, (0, 0), 4, ModelValue(0), u" [kg/ha\u00AF\u00B9]"])
		self.fertilDaySixK.setToolTipsEditorConfig(u"K", [DOUBLE, (0, 0), 4, ModelValue(0), u" [kg/ha\u00AF\u00B9]"])

		self.fertilManuDayOne.setToolTipsEditorConfig("Date of manure application 1, converted into Julian day", [INT, (1, 365), 1, ModelValue(1), u"mm-dd"])
		self.fertilManuDayOneAmount.setToolTipsEditorConfig("Amount of manure applied on date 1", [INT, (0, 50000), 1, ModelValue(1), u" [kg/ha\u00AF\u00B9]"])
		self.fertilManuDayOneTyp.setToolTipsEditorConfig("Manure type used date 1", [INT, (0, 0), 0, ModelValue(0), u" [ ]"])



		self.fertilManuDayTwo.setToolTipsEditorConfig("Date of manure application 2, converted into Julian day", [INT, (1, 365), 1, ModelValue(1), u"mm-dd"])
		self.fertilManuDayTwoAmount.setToolTipsEditorConfig("Amount of manure applied on date 2", [INT, (0, 50000), 1, ModelValue(1), u" [kg/ha\u00AF\u00B9]"])
		self.fertilManuDayTwoTyp.setToolTipsEditorConfig("Manure type used date 1", [INT, (0, 0), 0, ModelValue(0), u" [ ]"])

		self.fertilManuDayThree.setToolTipsEditorConfig("Date of manure application 3, converted into Julian day", [INT, (1, 365), 1, ModelValue(1), u"mm-dd"])
		self.fertilManuDayThreeAmount.setToolTipsEditorConfig("Amount of manure applied on date 3", [INT, (0, 50000), 1, ModelValue(1), u" [kg/ha\u00AF\u00B9]"])
		self.fertilManuDayThreeTyp.setToolTipsEditorConfig("Manure type used date 1", [INT, (0, 0), 0, ModelValue(0), u" [ ]"])


####################################################################################################################################################################################

		self.plantationRowDistance.setToolTipsEditorConfig("Distance between plant rows", [DOUBLE, (0.05, 100), 3, ModelValue(0.01), u"	 [m]"])
		self.plantationInnerRowDistance.setToolTipsEditorConfig("Planting distance within rows", [DOUBLE, (0.05, 100), 3, ModelValue(0.01), u"	[m]"])
		self.rowOrientation.setToolTipsEditorConfig("Row orientation, 0 = East-West (min shading); max shading at 90°", [DOUBLE, (0, 90), 1, ModelValue(0.1), u"	[deg]"])
		self.interCroppedSpecies.setToolTipsEditorConfig("ID of intercropped species", [INT, (0, 100), 3, ModelValue(1), u" []"])
		# self.interSpeciesDist = ModelAttribut(LC.INTSPDIST, "i", "Distance between rows of both species", "interSpeciesDist", 0.5)
		self.interSpeciesDist.setToolTipsEditorConfig("Distance between rows of both species", [DOUBLE, (0.01, 10), 3, ModelValue(0.01), u"	 [m]"])
		# self.rowNoSPB.setToolTipsEditorConfig("Number of rows of intercropped species", [INT, (1, 30), 0, ModelValue(0.01), u"	[m]"])
		self.shadeTolerance.setToolTipsEditorConfig("Canopy elongation under shade, 1 = no effect", [DOUBLE, (0, 1), 3, ModelValue(0.01), u" []"])
		self.rootMassDensFine.setToolTipsEditorConfig("Mass density of fine roots", [DOUBLE, (0.00001, 0.15), 6, ModelValue(0.00001), u"	[Mg.m\u00AF\u00B3]"])
		self.rootMassDensCoarse.setToolTipsEditorConfig("Mass density of coarse roots", [DOUBLE, (0.00001, 0.3), 6, ModelValue(0.00001), u"	 [Mg.m\u00AF\u00B3]"])
		self.fineRootRad.setToolTipsEditorConfig("Radius of fine roots", [INT, (1, 10), 0, ModelValue(1), u" [mm]"])
		self.rhizosphereRad.setToolTipsEditorConfig("Radius of rhizosphere", [INT, (1, 30), 0, ModelValue(1), u" [mm]"])
		self.fineRootBiomass2Vol.setToolTipsEditorConfig("Conversion from biomass to root system volume, inverse of RWD (land cover tab)", [INT, (100, 5000), 0, ModelValue(1), u" [m3.Mg\u00AF\u00B9]"])
		self.rootBranchFactor.setToolTipsEditorConfig("Factor for root branching", [DOUBLE, (0.001, 0.1), 4, ModelValue(0.001), u" []"])

		self.prunDayOne.setToolTipsEditorConfig("First pruning day", [INT, (0, 365), 1, ModelValue(1), "[day]"])
		self.prunDayTwo.setToolTipsEditorConfig("Second pruning day", [INT, (0, 365), 1, ModelValue(1), "[day]"])
		self.prunRateStem.setToolTipsEditorConfig("Stem pruning rate", [DOUBLE, (0.0, 1.0), 3, ModelValue(0.01), "[dec %]"])
		self.prunRateLeaves.setToolTipsEditorConfig("Leaves pruning rate", [DOUBLE, (0.0, 1.0), 3, ModelValue(0.01), "[dec %]"])
		self.prunRateMulStem.setToolTipsEditorConfig("Pruned stems mulched", [DOUBLE, (0.0, 1.0), 3, ModelValue(0.01), "[dec %]"])
		self.prunRateMulLeaves.setToolTipsEditorConfig("Pruned leaves mulched", [DOUBLE, (0.0, 1.0), 3, ModelValue(0.01), "[dec %]"])

####################################################################################################################################################################################
		self.is_tree.setToolTipsEditorConfig("Switch, 1 stands for woody, 0 for herbaceous plants", [INT, (0, 1), 0, ModelValue(1), u"[ ]"])
		self.canopyMaxHeight.setToolTipsEditorConfig("Species-specific max height", [DOUBLE, (0.01, 20), 3, ModelValue(0.01), u"	[m]"])
		self.canopyMaxTrunkDia.setToolTipsEditorConfig("Species-specific max trunk diameter", [DOUBLE, (0.01, 20), 3, ModelValue(0.01), u"	[m]"])

		self.canopyCrownRadiusMax.setToolTipsEditorConfig("Species-specific max crown radius", [DOUBLE, (0.01, 20), 3, ModelValue(0.01), u"	 [m]"])
		self.canopyCrownRadiusInitial.setToolTipsEditorConfig("Radius after emerging (leaf length), transplanting or present/existing vegetation", [DOUBLE, (0.001, 20), 4, ModelValue(0.001), u"	 [m]"])
		self.canopyLaiStartBranching.setToolTipsEditorConfig("LAI at which canopy (leaves or branches) starts to expand laterally", [DOUBLE, (0.15, 20), 3, ModelValue(0.1), u"	[ ]"])

		# self.canopyCrownRadiusHeightRatio.setToolTipsEditorConfig("Input to calculate leaved canopy height without stem", [DOUBLE, (0.01, 15), 3, ModelValue(0.01), u" "])
		# GC== allow '0' for non-tree vegetation, and only 2 decimals
		self.canopyCrownRadiusHeightRatio.setToolTipsEditorConfig("Input to calculate leaved canopy height without stem", [DOUBLE, (0.0, 15), 2, ModelValue(0.01), u" "])
		self.canopyTrunkShape.setToolTipsEditorConfig("Trunk shape = Diam. top of tree trunk / DBH []", [DOUBLE, (0.1, 1.1), 3, ModelValue(0.1), u"	 [ ]"])
		self.canopyWoodSensity.setToolTipsEditorConfig("Dummy", [DOUBLE, (0.1, 1.2), 3, ModelValue(0.1), u"	 [g/cm3]"])

		self.canopyAvalueStemAllometry.setToolTipsEditorConfig("\'a\' value in allometric equation of DBH vs stemweight, y= a*DBH^b", [DOUBLE, (0.01, 10), 3, ModelValue(0.01), u"	 [ ]"])
		self.canopyBvalueStemAllometry.setToolTipsEditorConfig("\'b\' value in allometric equation of DBH vs stemweight, y= a*DBH^b", [DOUBLE, (0.01, 5), 3, ModelValue(0.01), u"	 [ ]"])
		self.canopyRootRadiusMax.setToolTipsEditorConfig("Max root system radius under unconstrained conditions", [DOUBLE, (0.1, 30), 3, ModelValue(0.1), u"	[m]"])
####################################################################################################################################################################################

		self.weedLAIRGRmax.setToolTipsEditorConfig("Maximum relative increase in LAI", [DOUBLE, (0.001, 0.05), 4, ModelValue(0.001), u"	 [ha/ha/d]"])
		self.weedFirstWeedingAnnuals.setToolTipsEditorConfig("First weeding after planting of annual crops. \'0\' means no weeding", [INT, (0, 365), 1, ModelValue(1), u"[days after planting]"])
		self.weedSecondWeedingAnnuals.setToolTipsEditorConfig("Second weeding after planting of annual crops. \'0\' means no weeding ", [INT, (0, 365), 1, ModelValue(1), u"[days after planting]"])
		self.weedFirstWeedingPerennials.setToolTipsEditorConfig("First yearly weeding in perennials. \'0\' means no weeding ", [INT, (0, 365), 1, ModelValue(1), u"[Julian Day]"])
		self.weedSecondWeedingPerennials.setToolTipsEditorConfig("Second yearly weeding in perennials. \'0\' means no weeding ", [INT, (0, 365), 1, ModelValue(1), u"[Julian Day]"])

##############################################################################################################################################################################################
																																	# [DOUBLE, (0,1), 2, ModelValue(0.05),u" [ ]"])# 2 digits
		self.exportLeafInt.setToolTipsEditorConfig("Proportion of plant leaves exported from field (e.g for fodder, compost, etc.)", [DOUBLE, (0, 1), 3, ModelValue(0.01), u"[ ]"])
		self.exportStemInt.setToolTipsEditorConfig("Proportion of stems (incl. branches) exported from field (e.g for timber, construction material, etc.)", [DOUBLE, (0, 1), 3, ModelValue(0.01), u"[ ]"])
		self.exportFruit_GrainInt.setToolTipsEditorConfig("Proportion of fruits or grain exported from field (e.g fruits in tree plantation/forest might be left on the field)", [DOUBLE, (0, 1), 3, ModelValue(0.01), u"[ ]"])

##############################################################################################################################################################################################

		self.root_response.setToolTipsEditorConfig("Root growth response to water and nutrient stress; 5 = strong reaction", [DOUBLE, (0.0, 5.), 1, ModelValue(0.1), u"[]"])
		self.reserve_frac_max.setToolTipsEditorConfig("Maximum storable reserves as reserve-root ratio", [DOUBLE, (0, 1), 4, ModelValue(0.01), u"[ ]"])
		self.reserve_remob_max.setToolTipsEditorConfig("Maximum daily remobilisation as a fraction of reserve pool", [DOUBLE, (0, 1), 4, ModelValue(0.001), u"[ ]"])
		self.dormancy_count.setToolTipsEditorConfig("Gradually decreases or increases growth processes", [INT, (0, 30), 0, ModelValue(1), u"[days]"])
		self.dormancy_count_max.setToolTipsEditorConfig("Days until plant is completely dormant or dormancy is broken", [INT, (1, 30), 0, ModelValue(1), u"[days]"])
		self.theta_crit_dormancy.setToolTipsEditorConfig("Plant available water of the entire profile to initiate or break dormancy", [DOUBLE, (0, 5000), 1, ModelValue(0.1), u"[mm]"])
		self.dormancy_start.setToolTipsEditorConfig("Fixed day of year when dormancy starts", [INT, (0, 365), 0, ModelValue(1), u"[day of year]"])
		self.dormancy_end.setToolTipsEditorConfig("Fixed day of year when dormancy ends", [INT, (0, 365), 0, ModelValue(1), u"[day of year]"])

		# EditorPrams [DOUBLE/INT, RANGE, DIGITS, STEPS, SUFFIX]


