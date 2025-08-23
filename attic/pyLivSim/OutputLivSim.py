
#import os
#import sqlite3
from os.path import join
from time import localtime, strftime

from pandas import DataFrame
from openpyxl import Workbook
from openpyxl.utils.dataframe import dataframe_to_rows

# TODO: create an in-memory sqlite database and use this to persist the output variables.
# Should we write the output to the database directly or first create an output-object
# and write the output to the database after the run has finished?


class OutputCow(object):
    """
    This class defines the output-object that stores all information
    we would like to persist after each iteration of the model.
    """

    def __init__(self, nb_timesteps):
        """
        Constructor
        """
        # Defining meta-data of the animals
        self.id = [0] * nb_timesteps
        self.breed = [0] * nb_timesteps
        self.dam_id = [0] * nb_timesteps
        self.sex = [0] * nb_timesteps

        # Defining characteristics of the animals
        self.age = [0] * nb_timesteps
        self.bw = [0] * nb_timesteps
        self.repr_stat = [0] * nb_timesteps
        self.death = [0] * nb_timesteps
        self.replaced = [0] * nb_timesteps
        self.progenitor = [0] * nb_timesteps
        self.died_in_month = [0] * nb_timesteps
        self.replaced_in_month = [0] * nb_timesteps

        # Growth related variables
        self.change_in_bw = [0] * nb_timesteps

        # Indices
        self.preg_ind = [0] * nb_timesteps
        self.calv_ind = [0] * nb_timesteps
        self.lact_ind = [0] * nb_timesteps

        # Probabilities of conception and mortality
        self.proba_conception = [0] * nb_timesteps
        self.rand_conception = [0] * nb_timesteps
        self.proba_death = [0] * nb_timesteps
        self.rand_mort = [0] * nb_timesteps

        # Energy requirements
        self.need_pot_growth_me = [0] * nb_timesteps
        self.need_maint_me = [0] * nb_timesteps
        self.need_growth_me = [0] * nb_timesteps
        self.need_gest_me = [0] * nb_timesteps
        self.need_lact_me = [0] * nb_timesteps
        self.need_basal_maint = [0] * nb_timesteps
        self.need_energy_walking = [0] * nb_timesteps
        # Protein requirements
        self.need_pot_growth_mp = [0] * nb_timesteps
        self.need_maint_mp = [0] * nb_timesteps
        self.need_growth_mp = [0] * nb_timesteps
        self.need_gest_mp = [0] * nb_timesteps
        self.need_lact_mp = [0] * nb_timesteps

        # Milk intake
        self.input_milk_me = [0] * nb_timesteps
        self.input_milk_mp = [0] * nb_timesteps
        self.input_milk_dm = [0] * nb_timesteps
        # Forage intake
        self.input_rough_me = [0] * nb_timesteps
        self.input_rough_ge = [0] * nb_timesteps
        self.input_rough_mp = [0] * nb_timesteps
        self.input_rough_dm = [0] * nb_timesteps
        self.input_rough_cp = [0] * nb_timesteps
        # Concentrate intake
        self.input_conc_dm = [0] * nb_timesteps
        self.input_conc_cp = [0] * nb_timesteps
        self.input_conc_me = [0] * nb_timesteps
        self.input_conc_ge = [0] * nb_timesteps
        self.input_conc_mp = [0] * nb_timesteps
        # Cumulative intake of dm, me and mp
        self.cum_dm = [0] * nb_timesteps
        self.cum_me = [0] * nb_timesteps
        self.cum_mp = [0] * nb_timesteps
        self.dm_offered = [0] * nb_timesteps
        self.input_dmd = [0] * nb_timesteps

        self.frac_ext_for = [0] * nb_timesteps
        self.ext_for_CP = [0] * nb_timesteps

        # Production of faeces and urine
        self.faec_dm = [0] * nb_timesteps
        self.faec_n = [0] * nb_timesteps
        self.faec_p = [0] * nb_timesteps
        self.faec_k = [0] * nb_timesteps
        self.urinary_n = [0] * nb_timesteps
        self.urinary_p = [0] * nb_timesteps
        self.urinary_k = [0] * nb_timesteps

        # Milk yield and calving
        self.milk_yield = [0] * nb_timesteps
        self.cum_milk_yield = [0] * nb_timesteps
        self.dry = [0] * nb_timesteps
        self.nb_calves = [0] * nb_timesteps
        self.nb_lact = [0] * nb_timesteps
        self.cum_day_milk = [0] * nb_timesteps
        self.cum_day_open = [0] * nb_timesteps
        self.age_first_conception = [0] * nb_timesteps
        self.age_first_calving = [0] * nb_timesteps
        self.age_last_calving = [0] * nb_timesteps

        # Indicators of malnutrition
        self.feed_deficit1 = [0] * nb_timesteps
        self.feed_deficit2 = [0] * nb_timesteps
        self.feed_deficit3 = [0] * nb_timesteps

        # Green house gas emissions
        self.enteric_CH4 = [0] * nb_timesteps


class OutputBull(object):

    def __init__(self, nb_timesteps):
        # TODO: with the new way of writing data to the output objects this
        # separate class is probably no longer needed
        """
        Constructor
        """
        # Defining meta-data of the animals
        self.id = [0] * nb_timesteps
        self.breed = [0] * nb_timesteps
        self.dam_id = [0] * nb_timesteps
        self.sex = [0] * nb_timesteps

        # Defining characteristics of the animals
        self.age = [0] * nb_timesteps
        self.bw = [0] * nb_timesteps
        self.death = [0] * nb_timesteps
        self.replaced = [0] * nb_timesteps
        self.died_in_month = [0] * nb_timesteps
        self.replaced_in_month = [0] * nb_timesteps

        # Growth related variables
        self.change_in_bw = [0] * nb_timesteps

        # Probabilities of conception and mortality
        self.proba_death = [0] * nb_timesteps
        self.rand_mort = [0] * nb_timesteps

        # Energy requirements
        self.need_pot_growth_me = [0] * nb_timesteps
        self.need_maint_me = [0] * nb_timesteps
        self.need_growth_me = [0] * nb_timesteps
        self.need_basal_maint = [0] * nb_timesteps
        self.need_energy_walking = [0] * nb_timesteps
        # Protein requirements
        self.need_pot_growth_mp = [0] * nb_timesteps
        self.need_maint_mp = [0] * nb_timesteps
        self.need_growth_mp = [0] * nb_timesteps

        # Milk intake
        self.input_milk_me = [0] * nb_timesteps
        self.input_milk_mp = [0] * nb_timesteps
        self.input_milk_dm = [0] * nb_timesteps
        # Forage intake
        self.input_rough_me = [0] * nb_timesteps
        self.input_rough_ge = [0] * nb_timesteps
        self.input_rough_mp = [0] * nb_timesteps
        self.input_rough_dm = [0] * nb_timesteps
        self.input_rough_cp = [0] * nb_timesteps
        # Concentrate intake
        self.input_conc_dm = [0] * nb_timesteps
        self.input_conc_cp = [0] * nb_timesteps
        self.input_conc_me = [0] * nb_timesteps
        self.input_conc_ge = [0] * nb_timesteps
        self.input_conc_mp = [0] * nb_timesteps
        # Cumulative intake of dm, me and mp
        self.cum_dm = [0] * nb_timesteps
        self.cum_me = [0] * nb_timesteps
        self.cum_mp = [0] * nb_timesteps
        self.dm_offered = [0] * nb_timesteps
        self.input_dmd = [0] * nb_timesteps

        self.frac_ext_for = [0] * nb_timesteps
        self.ext_for_CP = [0] * nb_timesteps

        # Production of faeces and urine
        self.faec_dm = [0] * nb_timesteps
        self.faec_n = [0] * nb_timesteps
        self.faec_p = [0] * nb_timesteps
        self.faec_k = [0] * nb_timesteps
        self.urinary_n = [0] * nb_timesteps
        self.urinary_p = [0] * nb_timesteps
        self.urinary_k = [0] * nb_timesteps

        # Indicators of malnutrition
        self.feed_deficit1 = [0] * nb_timesteps

        # Green house gas emissions
        self.enteric_CH4 = [0] * nb_timesteps

class WriteOutput(object):

    def write_output_full_livsim(self, herd):
        # Create the output Excel-file
        add_on = strftime("%Y_%m_%d %H_%M_%S", localtime())
        file_base = 'output_livsim'
        file_name = join(file_base + ' - ' + add_on + '.xlsx')
        file_name = join(file_base + '.xlsx')
        workbook = Workbook()

        for cow in herd.cows:
            sheet_name = "Cow" + str(cow.id)
            # Create worksheet and make a reference to the worksheet
            workbook.create_sheet(sheet_name)
            worksheet = workbook[sheet_name]

            # Create a, mostly alphabetically ordered, list containing the
            # variables to be written to the output.
            cow_vars = [i for i in vars(cow.output)]
            cow_vars.sort()
            ordered_vars = ['month']
            ordered_vars.extend(cow_vars)

            # Create a table to store the output in:
            cow_data = DataFrame(
                data=-999, index=range(1, herd.number_of_months + 1), columns=ordered_vars)
            cow_data['month'] = range(1, herd.number_of_months + 1)
            for var in ordered_vars:
                if var != 'month':
                    cow_data[var] = getattr(cow.output, var)

            for row in dataframe_to_rows(cow_data, header=True, index=False):
                worksheet.append(row)

        # Order the worksheets and close the workbook
        #workbook.worksheets_objs.sort(key=lambda x: x.name)
        default_sheet = workbook['Sheet']
        workbook.remove(default_sheet)
        workbook.save(file_name)
