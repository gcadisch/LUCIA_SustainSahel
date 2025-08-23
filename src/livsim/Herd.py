# TODO: decouple feed definition from the herd
#       --> instead create feed object containing amounts, quality parameters and any functionality needed to define diet
# TODO: investigate timesteps smaller than one month
#       --> this should be done both for methodological reasons (practice what you teach) 
#           and to facilitate coupling to other models

import sys
import copy
from numpy import mean, asarray
from numpy.random import random
from scipy.interpolate import interp1d as lininterp

try:
    from . CattleAfrc import CattleAfrc
    from . CattleGfe import CattleGfe
    from . GHG_emissions import Tier2_livestock
except ImportError:
    from CattleAfrc import CattleAfrc
    from CattleGfe import CattleGfe
    from GHG_emissions import Tier2_livestock


class Herd(object):
    """
    This class creates a livsim-object that calls the methods defined on the cows in the herd
    and takes care of reading input data, calving, herd management and feed definition.
    
    @author: Mink Zijlstra
    """
    def __init__(self, simulation):
        
        self.simulation = simulation
        self.model = simulation.model
        self.timer = simulation.timer
        self.sim_month = 0

        # Get feed data from input-object
        self.feed_quantity = self.simulation.parameters.feed_quantity
        self.feed_quality = self.simulation.parameters.feed_quality

        # Set variables pertaining to herd management
        self.herd_vars = self.simulation.parameters.herd_management
        self.sold_animals = []
        self.dead_animals = []
        self.rows = []

        # Breed parameters
        # The breed parameters are organized as follows:
        #   [breed]
        #       [afrc]
        #           [all]
        #           [female]
        #           [male]
        #       [param]
        #           [all]
        #           [female]
        #           [male]
        self.breed_parameters = self.simulation.parameters.breed_parameters


        # Initial herd composition
        self.herd_data = self.simulation.parameters.herd
        self.cattle = self.compose_herd(herd_data=self.herd_data)
        self.herd_size = len(self.cattle)

        # Variables involved in the switch between deterministic and stochastic simulations
        self.deterministic = True
        self.deterministic_conception = 0.17
        self.tally = 1

    def livsim_print(self, message):
        self.simulation.livsim_print(message)
    
    def run(self):
        self.simulation.log("Using model '" + self.model + "'")
        self.simulation.log("Running simulation")
        for year in range(self.timer['simulation_length']):
            for month in range(12):            
                self.run_month(month=month, year=year)
                self.append_monthly_results((year*12)+month)
        self.simulation.log("Simulation finished")

    def append_monthly_results(self, month):
            # this function creates an ongoing log of the entire
            # herd on a month-by-month basis.

            for cattle in self.cattle:

                if len(self.rows) == 0:
                    self.rows_output_columns = cattle.output_columns()
                    # header row
                    self.rows.append(self.rows_output_columns)

                for orig_row in cattle.output_rows:

                    print(orig_row)
                    if not 'id' in orig_row:
                        continue
                    
                    row = orig_row
                    row['month'] = month+1

                    arr = []
                    for key in self.rows_output_columns:
                        if key in row:
                            arr.append(row[key])
                        else:
                            if 'id' in row:
                                arr.append('N/A')
                            else:
                                arr.append('')
                    self.rows.append(arr)


    def run_month(self, month=None, year=None, from_field=None, end_month=None):                
        """
        Run LivSim for one timestep for every animal in the herd.

        month (int)           : number of the current month
        year (int)            : number of the current year
        from_field (object)   : object giving the amount of animal feed per crop grown on the farm
        end_month (int)       : number of the last month in this growing season
        """
        
        # store the current simulation month (zero-based counter)
        self.sim_month = month + (year * 12)


        # If LivSim is used as part of FarmSim crop residues from the fields may be used as cattle feed.
        if from_field is not None:
            months_left_in_season = end_month - month
            # Calculate the amount of feed available this month
            from_field.monthly_ration(months_left = months_left_in_season)


        # perform a one-month life cycle for each animal in the herd
        for animal in self.cattle:

            # get the diet of the animal, depending on feed availability and the status of the animal
            diet, feed = self.feed_definition(cow=animal, month=month, year=year, from_field=from_field)

            # for debugging
            #if animal.id == 1:
            #    self.livsim_print(month)
            #    self.livsim_print(diet)
            #    self.livsim_print(feed)


            # perform a life iteration (for one month)
            animal.life_iteration(herd=self, diet=diet, feed=feed)

            # record data for the month
            self.record_data(animal=animal)
            


    '''
    Methods used to run the model
    - balance_check
    - calving
    - feed_definition
    - herd_management
    - interpolate
    '''

    def compose_herd(self, herd_data=None): 
        # initiate empty list to add cattle to
        cows = []

        duplicate_id_check = set()
        
        for cow_nr in range(len(herd_data['id'])):
            cow_data = {} 
            for key in herd_data.keys():
                cow_data[key] = herd_data[key][cow_nr]

            # if 'pregind' in cow_data:
            #     cow_data['pregind'] = float(round(cow_data['pregind'],0)) / 12.0
            # if 'calvind' in cow_data:
            #     cow_data['calvind'] = float(round(cow_data['calvind'],0)) / 12.0
            # if 'lactind' in cow_data:
            #     cow_data['lactind'] = float(round(cow_data['lactind'],0)) / 12.0
            
            if 'pregind' in cow_data:
                cow_data['pregind'] = float(cow_data['pregind'])
            if 'calvind' in cow_data:
                cow_data['calvind'] = float(cow_data['calvind'])
            if 'lactind' in cow_data:
                cow_data['lactind'] = float(cow_data['lactind'])

            animal = self.create_animal(breed=cow_data['breed'], sex=cow_data['sex'], animal_data=cow_data)

            if animal.id is None:
                self.livsim_print("Unset animal id (=None). Please ensure all animals have a valid id. Simulation aborting.")
                sys.exit(1)
            if str(animal.id) in duplicate_id_check:
                self.livsim_print("Duplicate animal id " + str(animal.id) + ". Please ensure all animals have a unique id. Simulation aborting.")
                sys.exit(1)
            duplicate_id_check.add(str(animal.id))

            cows.append(animal)

        if self.simulation.GHG:
            for cow in cows:
                cow.GHG = Tier2_livestock()

        return cows            
    
    # TODO: Where to place this method? 
    # Might it be better to separate the initialization of animals and the functionality of the herd? 
    def get_breed_values(self, sex=None, breed=None):

        """
        Select the right sets of parameters, model-specific and general, for the
        breed and sex of the current animal.
        """

        if breed not in self.breed_parameters:
            self.livsim_print("Breed " + str(breed) + "and cannot be found in the input parameter file")
            sys.exit(0)

        breed_data = self.breed_parameters[breed]

        if self.model not in breed_data:
            # model settings are not specified in input spreadsheet - use empty dictionary
            model_settings = dict()
        else:
            model_settings = dict(breed_data[self.model]['all'])
            if sex == 1:
                model_settings.update(breed_data[self.model]['female'])
            else:
                model_settings.update(breed_data[self.model]['male'])

        if 'param' not in breed_data:
            # breed parameters are not specified in input spreadsheet - use empty dictionary
            param = dict()
        else:
            param = dict(breed_data['param']['all'])        
            if sex == 1:
                param.update(breed_data['param']['female'])
            elif sex == 0:
                param.update(breed_data['param']['male'])
        
        return model_settings, param


    def create_animal(self, breed=None, sex=None, animal_data=None):
        model_settings, param = self.get_breed_values(sex=sex, breed=breed)
        if self.model == 'afrc':
            return CattleAfrc(simulation=self.simulation, cow_data=animal_data, afrc=model_settings, param=param)
        elif self.model == 'gfe':
            return CattleGfe(simulation=self.simulation, cow_data=animal_data, model=model_settings, param=param)

    def remove_animal_from_herd(self, id):
        idx = 0
        for animal in self.cattle:
            if animal.id == int(id):
                self.cattle.pop(idx)
                return
            idx += 1
        raise Exception('Animal id not found')

    def generate_new_animal_id(self):
        max_id_herd = max([k.id for k in self.cattle])
        max_id_sold = max([k.id for k in self.sold_animals]) if len(self.sold_animals) > 0 else 0
        new_animal_id = max([max_id_herd, max_id_sold]) + 1
        return new_animal_id
    
    def calving(self, cow=None):

        breed = cow.breed
        if self.deterministic:
            sex = self.tally
            self.tally = 0 if self.tally == 1 else 1
        else:
            sex = round(random())  # gender of calves
            

        cow_data = {"sex": sex}
        calf = self.create_animal(breed=breed, sex=sex, animal_data=cow_data)


        new_animal_id = self.generate_new_animal_id()

        calf.id = new_animal_id
        # ------ Change by GC for GC_MilkTesting start
        # calf.age = 0.0833  ## changed to ensure correct counting cow.preg_ind - (cow.param['pregn_length'] / 365.0)  # age new cows
        calf.age = 0
        # ------ Change by GC for GC_MilkTesting start
        self.livsim_print("NEW CALF BORN. AGE = " + str(calf.age) + " cow.preg_ind = " + str(cow.preg_ind) + " pregn_length = " + str(cow.param['pregn_length']))

        calf.born_in_month = self.sim_month
        calf.breed = breed
        calf.dam_id = cow.id
        if self.simulation.GHG:
            calf.GHG = Tier2_livestock()

        # Calculate condition index of the dam at calving
        weight_max = None
        weight_min = None
        if calf.sex == 1:
            weight_max = self.interpolate(calf.param['weight_max_age'], calf.param['weight_max'], calf.age)
            weight_min = self.interpolate(calf.param['weight_min_age'], calf.param['weight_min'], calf.age)
        elif calf.sex == 0:
            weight_max = self.interpolate(calf.param['weight_max_age'], calf.param['weight_max'], calf.age)
            weight_min = self.interpolate(calf.param['weight_min_age'], calf.param['weight_min'], calf.age)
        # TODO: check the code that calculates the weight of the calf --> link with condition index of dam?
        calf.change_in_bw = weight_max - calf.param['calv_birth_weight']  # new potential weight
        calf.bw = mean([weight_max, calf.param['calv_birth_weight']])
        calf.min_bw_age_comb = weight_min

        # Update status of the dam               
        cow.gestating = False
        cow.lactating = True
        cow.calv_ind = calf.age    # calving index
        cow.lact_ind = calf.age    # lactation index
        cow.preg_ind = 0
        cow.need_gest_me = 0
        cow.need_gest_mp = 0
        cow.nb_calves += 1    # cumulative number of calves
        cow.age_last_calving = cow.age
        if cow.nb_calves == 1:
            cow.age_first_calving = cow.age  # age at first calving
        if cow.nb_calves > 0:
            cow.progenitor = 1
        else:
            cow.progenitor = 0

        return calf

    def get_from_array_of_months(self, arr, year, month):
        # arr is a list of values where the index is a zero-based month and year
        # is a zero-based year. For year 0, indexes 0..11 will be used.
        # for year 1, indexes 12..23 will be used. In the case a large year is
        # specified and the value is out of range, indexes 0..11 will be used
        idx = (year*12)+month
        if idx < len(arr):
            return arr[idx]
        else:
            return arr[month]

    # TODO: might this method be better placed in the cattle class?
    def feed_definition(self, cow=None, month=None, year=None, from_field=None):

        # dead animals receive no food
        if cow.death > 0:
            return None, None
        
        # dead animals receive no food
        if cow.replaced > 0:
            return None, None
        
        """
        If there are roughages and/or concentrates in the diet the value for each quality parameter 
        in the diet is the weighted average of the quality parameters for the individual constituents 
        of the diet.
        
        The quantity of feed given to a particular animal depends on the time in the year (month) and
        the status of the animal: 
            - calf:                 animals younger than the weaning age for a particular breed
            - gestating/lactating:  animals that are in gestation and/or lactation
            - default:              animals that do not meet the criteria for the other animal classes

        returns:
        feed: dict
        diet: diet
        """        
        # Create an empty dictionary to hold the feed data
        feed = {}
        diet = {}
        temp_pasture = {}
        temp_forage = {}
        animal_class = None

        # Select the right set of feed input data based on the current animals animal class 
        # (i.e. calf, gestating/lactating, or default).
        if cow.age < cow.param['weaning_age']:
            animal_class = 'calves'
        elif cow.sex == 0:
            animal_class = 'default'
        elif cow.lactating or cow.gestating:
            animal_class = 'gestating_and_or_lactating'
        else:
            animal_class = 'default'        
        
        # Select the right feeding regime from the input data
        feed_quantity_dict = self.feed_quantity[animal_class]

        # Get the appropriate feed data for the current month and convert the amount of
        # feed from DM per day to DM per month (i.e. 30.4 days)

        # -- Concentrates
        concentrate_month = {feed_id: feed_quantity_dict['1'][feed_id][month] * 30.4 for feed_id in feed_quantity_dict['1']}

        # -- Forages
        forage_month = {feed_id: feed_quantity_dict['2'][feed_id][month] * 30.4 for feed_id in feed_quantity_dict['2']}
        external_forage = sum([forage_month[i] for i in forage_month.keys()])

        # -- Pasture grasses
        pasture_month = {feed_id: feed_quantity_dict['3'][feed_id][month] * 30.4 for feed_id in feed_quantity_dict['3']}

        # If there is feed grown on farm, add the different types of feed  
        if from_field is not None:
            for feed_id in from_field.feed_this_month:
                forage_month[feed_id] += from_field.feed_feed(
                    herd_size=self.herd_size, 
                    feed_id=feed_id
                    )

        # Calculate the total amount of roughage and concentrate in the diet.
        past_amount = sum([pasture_month[i] for i in pasture_month.keys()])
        forage_amount = sum([forage_month[i] for i in forage_month.keys()])
        conc_amount = sum([concentrate_month[i] for i in concentrate_month.keys()])

        # The quality parameters in the feed of the animal are the weighted averages of the 
        # quality parameters of the constituents of the diet.
        for_CP = 0

        concentrate_quality = self.feed_quality[str(1)]
        forage_quality = self.feed_quality[str(2)]
        pasture_quality = self.feed_quality[str(3)]
        for key in concentrate_quality[str(1)].keys():

            # In the feed for the animals a distinction is made between roughage (= pasture grasses
            # and forages) and concentrate.
            rough_key = "rough_" + key.lower()
            conc_key = "conc_" + key.lower()

            # The default value for the quality parameters is zero             
            feed[rough_key] = 0
            feed[conc_key] = 0
            temp_pasture[key] = 0
            temp_forage[key] = 0

            # Pastures
            if past_amount > 0:
                for pasture_id in pasture_month.keys():
                    temp_pasture[key] += (pasture_month[pasture_id] / past_amount) * self.get_from_array_of_months(pasture_quality[pasture_id][key], year, month)

            # Forages
            if forage_amount > 0:
                for forage_id in forage_month.keys():
                    temp_forage[key] += (forage_month[forage_id] / forage_amount) * self.get_from_array_of_months(forage_quality[forage_id][key], year, month)
                    if key == 'CP' and external_forage > 0:
                        for_CP += ((forage_month[forage_id] * 30.4) / external_forage) * self.get_from_array_of_months(forage_quality[forage_id][key], year, month)
                       
            # Roughage
            rough_amount = past_amount + forage_amount
            feed[rough_key] = (temp_pasture[key] * past_amount + temp_forage[key] * forage_amount) / rough_amount if rough_amount > 0 else 0

            # Concentrates
            if conc_amount > 0:        
                for conc_id in concentrate_month.keys():
                    feed[conc_key] += (concentrate_month[conc_id] / conc_amount) * self.get_from_array_of_months(concentrate_quality[conc_id][key], year, month)

        # Dictionary with diet data for this animal        
        diet['rough_quantity'] = past_amount + forage_amount
        diet['conc_quantity'] = conc_amount

        # Forage from sources external to the farm expressed as fraction of the total roughage consumption
        cow.frac_ext_for = external_forage / diet['rough_quantity'] if diet['rough_quantity'] > 0 else 0
        cow.ext_for_CP = for_CP

        # The composition of the diet for the current animal
        return diet, feed

    def herd_management(self, calf=None, cow=None):
        # If the current animal is male and has the reached the age at which it is to be sold, sell it.
        if cow.sex == 0 and cow.age >= self.herd_vars['replacement_age_bulls']:
            cow.replaced = 1
        if cow.sex == 1 and cow.age >= self.herd_vars['max_age_cows']:
            cow.replaced = 1
        # If there is a new cow, follow these decision rules
        if calf:
            # Count the number of males in the herd
            counter_bulls = len([a.id for a in self.cattle if a.sex == 0 and a.replaced == 0 and a.death == 0])

            old_female = False
            unproductive_female = False
            index = None
            # Look for the first cow in the herd that needs to be replaced, if any such cow is in the herd
            for i in range(0, len(self.cattle)):
                old_female = self.cattle[i].sex == 1 and self.cattle[i].lact_count >= self.herd_vars['max_lact'] \
                    and not (self.cattle[i].replaced or self.cattle[i].lactating)
                unproductive_female = self.cattle[i].sex == 1 and self.cattle[i].calv_ind >= self.herd_vars['max_open'] \
                    and not self.cattle[i].replaced
                if old_female or unproductive_female:
                    index = i
                    break

            # Check whether the new cow is male or female
            new_female = False
            new_male = False
            if calf.sex == 0:
                new_male = True
            elif calf.sex == 1:
                new_female = True

            # Decision rules for herd management
            #  TODO: make sure that unproductive animals are replaced even when herd size is below target
            if new_male and self.herd_size < self.herd_vars['target_herd'] and counter_bulls < self.herd_vars['max_bulls']:
                self.cattle.append(calf)
                self.herd_size += 1
            elif new_female and self.herd_size < self.herd_vars['target_herd']:
                self.cattle.append(calf)
                self.herd_size += 1
            elif new_female and (old_female or unproductive_female):
                # if calf is female and there is an old or unproductive cow for which there 
                # is no replacement, keep it
                self.cattle.append(calf)
                self.herd_size += 1
                self.cattle[index].replaced = 1
            elif new_male or new_female:
                calf.replaced_in_month = self.sim_month
                calf.replaced = 1
                calf.sold_as_calf = True
                self.sold_animals.append(calf)
            # TODO: add decision rule for bulls that are to be sold after fattening up.
            # TODO: add exception handler for unforeseen cases        

    def record_data(self, animal):
        # if the row array is empty, added padded empty rows up until the month the animal was born
        if len(animal.output_rows) == 0:
            for month in range(self.sim_month):
                animal.output_rows.append({'month': month+1})

        # add the animaldata for the month to the animal object's output data list;
        # add a month property (adding one, because sim_month is zero-based)
        animaldata = vars(animal).copy()
        animaldata['month'] = self.sim_month + 1
        del animaldata['output_rows']
        
        if self.simulation.GHG:
#             self.livsim_print("*" * 80)
#            self.livsim_print("Writing value " + str(animal.GHG.EF))
            animaldata['enteric_CH4'] = animal.GHG.EF
        
        animal.output_rows.append(animaldata)

    @staticmethod
    def interpolate(x, y, x_value):
        """Function to perform linear interpolation and return the result"""
        x = asarray(x).squeeze()
        y = asarray(y).squeeze()
        f = lininterp(x, y)
        res = f(x_value)
        return res

