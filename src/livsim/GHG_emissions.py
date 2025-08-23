from __future__ import division


class GHG_emissions(object):
    """description of class"""
    def __init__(self, **kwargs):
        self.EF = 0.01  # TODO: beware hard-coding!
        self.direct_N2O_emission = 0
        self.indirect_N2O_emission = 0
        self.total_N2O_emission = 0

class Tier1_soil(GHG_emissions):
    def __init__(self, **kwargs):
        super(Tier1_soil, self).__init__(**kwargs)

    def direct_emissions(self, field, season_nr):

        mineral_N = field.mineral['N'][season_nr]
        soil_N = field.mineral_from_soil['N'] * (1 - field.loss_fractions['frac_lost_soil_N'])
        total_soil_N = mineral_N + soil_N

        return(total_soil_N * self.EF)

    def indirect_emissions(self, field):

        lost_soil_N = field.mineral_from_soil['N'] * field.loss_fractions['frac_lost_soil_N']

        return(lost_soil_N * self.EF)

    def total_emissions(self, field, season_nr):
        direct = self.direct_emissions(field, season_nr)
        indirect = self.indirect_emissions(field)

        self.direct_N2O_emission = direct
        self.indirect_N2O_emission = indirect
        self.total_N2O_emission = (direct + indirect)

class Tier2_soil(GHG_emissions):
    def __init__(self, **kwargs):
        super(Tier2_soil, self).__init__(**kwargs)

    def some_other_methods(self):
        pass

class Tier1_livestock(GHG_emissions):
    def __init__(self, **kwargs):
        super(Tier1_livestock, self).__init__(**kwargs)
        self.EF_dairy = 46
        self.EF_other = 31


class Tier2_livestock(GHG_emissions):
    def __init__(self, **kwargs):
        super(Tier2_livestock, self).__init__(**kwargs)
        self.EF = 0

    def enteric_CH4(self, cow):
        # Source: FAO, 2010
        Ym = 9.75 - 0.05 * (cow.input_dmd / 10)  # conversion of dmd to %
        # Methane emission in kg CH4 per year
        self.EF = (cow.input_ge * (Ym / 100)) / 55.65

class Tier2_manure_management(GHG_emissions):
    def __init__(self, **kwargs):
        super(Tier2_manure_management, self).__init__(**kwargs)
        self.B0 = 0.13
        self.MCF = 4
        self.MS = 1
        self.BD_CH4 = 0.67
        self.EF_CH4 = None
        self.EF_N2O = 0.005  # Solid storage EF
        self.MW_N2O = 44/28  # Molecular weight
        self.Frac_volat = 30  # % of N lost by volatilization (IPCC, 2006)
        self.EF_N2O_volat = 0.01
        self.Frac_leach = 10  # % of N lost by leaching (IPCC, 2006)
        self.EF_N2O_leach = 0.0075
        self.N2O_direct_MMS = None  # Manure management system (MMS)
        self.N2O_indirect_MMS = None
        self.N2O_total_MMS = None

    def CH4_emission(self, cows):
        volatile_solids = sum([cow.faec_dm for cow in cows])

        self.EF_CH4 = volatile_solids * self.MS * self.B0 * self.BD_CH4 * (self.MCF / 100)

    def N2O_emissions(self, cows):
        # N collected from livestock excreta
        N_excreta_faec = sum([cow.faec_n for cow in cows])
        N_excreta_urin = sum([cow.urinary_n for cow in cows])
        N_excreta = N_excreta_faec + N_excreta_urin
        N_collected = N_excreta * self.MS

        #Direct N2O emissions from manure management
        self.N2O_direct_MMS = N_collected * self.EF_N2O * self.MW_N2O

        #Indirect N2O emissions from manure management
        N_lost_volatilization = N_collected * (self.Frac_volat / 100) * self.EF_N2O_volat
        N_lost_leaching = N_collected * (self.Frac_leach / 100) * self.EF_N2O_leach
        self.N2O_indirect_MMS = N_lost_volatilization + N_lost_leaching

        #Total N2O emissions from manure management
        self.N2O_total_MMS = self.N2O_direct_MMS + self.N2O_indirect_MMS


