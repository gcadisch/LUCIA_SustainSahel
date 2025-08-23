# -*- coding: utf-8 -*-
from __future__ import unicode_literals
INPUT_SPOILS = "Please enter the score of each soil per land cover (range 0 -1). Scores do not need to add up to 1."

INPUT_EXPANSION = "Please enter yearly expansion rates per land cover in decimal percent (i.e. range from 0 to > 1), where 1 = 100% corresponds to the current area under the respective land cover.\n More than one land cover can expand at the same time.\n The simulation will stop automatically once no more suitable land is available." 

INPUT_CROPS = "Please enter land cover index, preference (range 1-n land covers) as well as weighting factors for soil, slope, distance to settlement, and random factor (all in range 0 - 1).\nMax slope, min and max elevation determine suitability and are exclusive, not preferential.\nNote that slope in PCRaster maps is x / z and may exceed 1! Please check your DEM or slope map to see the range.\nIn the remaining cols type 0 if the land cover in the respective row must not be replaced by the land cover indicated in the column header - if it can be replaced, enter the row number (land cover index) as in col 1.\n It is advisable not to allow land covers to replace themselves as this would interfer with given expansion rates.\n Columns Rotation member, Target area and Consecutive years must not be empty but are not implemented in this version of the LUC generator." 

LUC_GEN_TAB = "The LUC generator was developed to create annual land cover change as input for multi-annual LUCIA runs.\nThe change algorithms are based on land suitability and preferences for each potential land use, preferences of soils and yearly expansion rates of single land uses.\nEnter the number of years (maps to be generated) and select the respective input maps from the drop-down menus.\nSettlement should be a boolean map with value 1 for inhabited zones as reference area for distance measurements, but can also be a transport network.\nAfter selecting all maps, proceed to the crop, soil and expansion sub-tabs before hitting the run button.\nGenerated land cover maps can be exported to LUCIA after the run (right button)."



CHOICE_GENERAL = "This tab contains parameters that apply to the entire simulated area, including averages over all households and general socio-economic information."

CHOICE_HOUSEHOLD = "Household-specific parameters include available cash at the beginning of the simulation,mortgage values (i.e. assets that can be used to obtain credit), and fixed (not area-dependent) production costs."

CHOICE_WEIGHTING = "Please enter weighting factors that indicate the relative importance of the resp. parameters for subsistence and choice plots, respectively."

CHOICE_SUIT = "Land suitability thresholds of a location or soil per land use are entered here."

CHOICE_CHOICE = "Please enter data on revenues and costs per land use, as well as risk associated with and knowledge needed for cultivation. Relative importance of these parameters is weighted.\nOnly arable lands can be cultivated, only private lands are available for choice plots, residential area cannot be cropped. Staple crop is the main crop grown for home consumption."

