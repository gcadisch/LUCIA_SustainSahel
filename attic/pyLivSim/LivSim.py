from __future__ import division

from numpy import mean, asarray
from numpy.random import random
#from scipy.interpolate import interp1d as lininterp
from numpy import interp as lininterp

from Cattle import Cow, Bull
from InitLivSimExcel import InitLivSim
from OutputLivSim import OutputCow, OutputBull, WriteOutput
from GHG_emissions import Tier2_livestock


class Herd(object):
    """
    This class creates a livsim-object that calls the methods defined on the cows in the herd
    and takes care of reading input data, calving, herd management and feed definition.

    @author: Mink Zijlstra
    """

    def __init__(self, init_livsim, sim_length, GHG=False):

        # Get feed data from input-object
        self.feed_quantity = init_livsim.feed_quantity
        self.feed_quality = init_livsim.feed_quality

        #print("INPUT FEED QUALITY")
        #print(self.feed_quality[str(3)])

        """
        TODO: deprecated --> remove
        feed_vars = [i for i in vars(init_livsim) if match("forage_quantity", i)]
        feed_vars.extend([i for i in vars(init_livsim) if match("concentrate_quantity", i)])
        feed_vars.extend([i for i in vars(init_livsim) if match("pasture_quantity", i)])
        for var in feed_vars:
            setattr(self, var, getattr(init_livsim, var))
        self.forage_quality = init_livsim.forage_quality
        self.concentrate_quality = init_livsim.concentrate_quality
        self.pasture_quality = init_livsim.pasture_quality # TODO: make sure these data are added
        """

        # System variables
        sys = {'tolly': 1E-3}
        self.sys = sys
        self.GHG = GHG

        # Set variables pertaining to herd management
        self.herd_vars = init_livsim.herd_management
        self.sold_animals = []
        self.dead_animals = []
        self.new_calf = False

        # Time related variables
        month_step = 1 / 12
        delta_t = 1
        timer = dict(simulation_length=sim_length, month_step=month_step, delta_t=delta_t,
                     y_len=365, t_factor=365 / 12, age_step=month_step * delta_t)
        self.timer = timer
        self.number_of_months = self.timer['simulation_length'] * 12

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
        self.breed_parameters = init_livsim.breed_parameters

        """
        TODO: deprecated --> remove
        afrc_vars = [i for i in vars(init_livsim) if i.endswith('_afrc')]
        for var in afrc_vars:
            setattr(self, var, getattr(init_livsim, var))
        param_vars = [i for i in vars(init_livsim) if i.endswith('_param')]
        for var in param_vars:
            setattr(self, var, getattr(init_livsim, var))
        """

        # Initial herd composition
        self.herd_data = init_livsim.herd
        self.cows = self.compose_herd(herd_data=self.herd_data)
        self.herd_size = len(self.cows)

        # Variables involved in the switch between deterministic and stochastic
        # simulations
        self.deterministic = True
        self.deterministic_conception = 0.17
        self.tally = 1

    def run_herd(self, month=None, year=None, output_cows=None, from_field=None, end_month=None):
        # TODO: each animal in the herd has its own output-object, the list
        # output_cows is no longer needed.
        """
        Run LivSim for one timestep for every animal in the herd.

        month (int)         : number of the current month
        year (int)          : number of the current year
        output_cows (list)  : list containing the output-objects per cow
        from_field (object) : object giving the amount of animal feed per crop grown on the farm
        end_month (int)     : number of the last month in this growing season
        """
        sim_month = month + year * 12

        # If LivSim is used as part of FarmSim crop residues from the fields
        # may be used as cattle feed.
        if from_field is not None:
            months_left_in_season = end_month - month
            # Calculate the amount of feed available this month
            from_field.monthly_ration(months_left=months_left_in_season)

        # For all animals in the herd call the methods that make up a month in the life of a
        # LivSim-cow.
        # TODO: If we want to include shoats in this model as well it might be
        # a better idea to define a method on the animal classes that takes
        # care of the everyday routine of the animals.
        for cow_nr in range(len(self.cows)):
            cow = self.cows[cow_nr]
            calf = None

            if cow.death < 2 and cow.replaced < 2:
                # Calculate probability of death due to natural causes
                cow.mortality(deterministic=self.deterministic)
            # If the cow survives random mortality we continue with the rest of
            # the calculations
            if cow.death == 0 and cow.replaced == 0:
                # Define the diet of the animal, depending on feed availability and the
                # status of the animal.
                """
                DEPRECATED --> TODO: remove
                diet, feed = self.feed_definition(
                    cow=cow,
                    month=month,
                    from_field=from_field,
                    feed_per_animal=feed_per_animal
                    )
                """
                diet, feed = self.feed_definition(
                    cow=cow,
                    month=month,
                    from_field=from_field
                )

                print("DEBUG: LIVSIM FEED " + str(feed))
                
                cow.parameters(feed, self.timer)

                # Do all the stuff that needs to be done for every cow in the herd
                # Potential growth of the animal
                cow.potential_growth(self.timer)
                # Condition index of the animal
                cow.condition_index()
                # Potential intake of feed
                cow.potential_intake(
                    cows=self.cows, diet=diet, feed=feed, timer=self.timer)

                # Girly things
                if cow.sex == 1:
                    # Pregnancies to term end in calving
                    if cow.preg_ind >= cow.param['pregn_length'] / 365:
                        calf = self.calving(cow=cow, month=sim_month)
                    # Calculate conception based on data (bw) of the last
                    # season
                    cow.conception(
                        timer=self.timer,
                        deterministic=self.deterministic,
                        deterministic_conception=self.deterministic_conception)
                    # Gestation
                    cow.gestation(timer=self.timer)
                    # Lactation
                    cow.lactation(cows=self.cows, timer=self.timer)

                # Energy expenditure on walking
                cow.energy_walking()
                # Calculate nutrient requirements
                cow.nutritive_requirements(timer=self.timer)
                # Actual feed intake
                cow.actual_intake(feed)
                # Manure production
                cow.manure(feed)
                # Check requirements against actual feed intake
                self.balance_check(cow=cow, sys=self.sys, timer=self.timer)
                # Urine production
                cow.urine(timer=self.timer)

                # Green house gas emissions
                if self.GHG:
                    cow.GHG.enteric_CH4(cow=cow)

                # Update characteristics of the cow
                
                cow.update_states(
                    age_step=self.timer['age_step'],
                    delta_t=self.timer['delta_t'],
                    y_len=self.timer['y_len']
                )

                # Update the status of the herd
                self.herd_management(
                    calf=calf,
                    cow=cow,
                    sim_month=sim_month
                )

                if self.new_calf:
                    if calf.sex == 1:
                        output_cows.append(
                            OutputCow(nb_timesteps=self.number_of_months))
                    elif calf.sex == 0:
                        output_cows.append(OutputBull(
                            nb_timesteps=self.number_of_months))
                    self.new_calf = False

            elif cow.death == 1:
                cow.cow_is_dead(month=sim_month,
                                dead_animals=self.dead_animals)
                self.herd_size -= 1
            elif cow.replaced == 1:
                cow.cow_is_replaced(
                    month=sim_month, sold_animals=self.sold_animals)
                self.herd_size -= 1
                # TOO: add replaced animals to the list of sold_animals.
                # When the run is finished we want to use this information to determine how many calfs and replaced
                # animals have been sold. --> alternative make lists
                # calves_sold and cows_sold

            # Write selection of attributes to output objects
            for key in vars(cow.output):
                if key in vars(cow):
                    # Get reference to the output-attribute of the current cow
                    # and variable
                    out_cow = getattr(cow, 'output')
                    out_var = getattr(out_cow, key)
                    # Get variable to store and assign using the reference to
                    # the attribute of the output-object
                    var = getattr(cow, key)
                    out_var[sim_month] = var
                    # Set the attribute on the output-object
                    setattr(out_cow, key, out_var)
            if self.GHG:
                cow.output.enteric_CH4[sim_month] = cow.GHG.EF

            # The reference to cow used in the for-loop is deleted to make sure that no unintended
            # changes are made to any of the cows in the herd.
            del cow

    '''
    Methods used to run the model
    - balance_check
    - calving
    - feed_definition
    - herd_management
    - interpolate
    '''

    def compose_herd(self, herd_data=None):
        # initiate empty list to add cows to
        cows = []

        for cow_nr in range(len(herd_data['id'])):
            cow_data = {}
            for key in herd_data.keys():
                cow_data[key] = herd_data[key][cow_nr]
            sex = cow_data['sex']
            breed = cow_data['breed']
            # Call method to select the right sets of parameters for the
            # current animal
            afrc, param = self.assign_breed_values(sex=sex, breed=breed)
            if sex == 1:
                cows.append(Cow(new_born=False, cow_data=cow_data, afrc=afrc,
                                param=param, nb_timesteps=self.number_of_months))
            elif sex == 0:
                cows.append(Bull(new_born=False, cow_data=cow_data, afrc=afrc,
                                 param=param, nb_timesteps=self.number_of_months))

        if self.GHG:
            for cow in cows:
                cow.GHG = Tier2_livestock()

        return cows

    """
    TODO: deprecated --> remove
    def assign_breed_values(self, sex=None, breed=None):
        # Get the right sets of breed parameters from the object-attributes
        all_breed_data = [i for i in vars(self) if match(breed, i)]
        data_afrc = [i for i in all_breed_data if i.endswith('_afrc')]
        data_param = [i for i in all_breed_data if i.endswith('_param')]

        # Split the lists containing the generic and sex-specific parameters
        afrc_all = [i for i in data_afrc if search('_all_', i)]
        param_all = [i for i in data_param if search('_all_', i)]
        if sex == 1:
            afrc_sex = [i for i in data_afrc if search('_female_', i)]
            param_sex = [i for i in data_param if search('_female_', i)]
        elif sex == 0:
            afrc_sex = [i for i in data_afrc if search('_male_', i)]
            param_sex = [i for i in data_param if search('_male_', i)]
        # Compose the afrc and param dictionaries from the generic and sex-specific bits
        new_afrc = copy.copy(getattr(self, afrc_all[0]))
        new_afrc.update(getattr(self, afrc_sex[0]))
        new_param = copy.copy(getattr(self, param_all[0]))
        new_param.update(getattr(self, param_sex[0]))

        return new_afrc, new_param
    """

    # TODO: Where to place this method?
    # Might it be better to separate the initialization of animals and the
    # functionality of the herd?
    def assign_breed_values(self, sex=None, breed=None):
        """
        Select the right sets of parameters, afrc-specific and general, for the
        breed and sex of the current animal.
        """
        breed_data = self.breed_parameters[breed]
        afrc = dict(breed_data['afrc']['all'])
        param = dict(breed_data['param']['all'])
        if sex == 1:
            afrc.update(breed_data['afrc']['female'])
            param.update(breed_data['param']['female'])
        elif sex == 0:
            afrc.update(breed_data['afrc']['male'])
            param.update(breed_data['param']['male'])

        return afrc, param

    # TODO: move to cattle class?
    def balance_check(self, cow=None, sys=None, timer=None):
        balance_pot_me = cow.input_me / cow.need_pot_growth_me

        balance_pot_mp = cow.input_mp / cow.need_pot_growth_mp

        if balance_pot_me < 1 or balance_pot_mp < 1:
            balance_act_me = None
            balance_act_mp = None

            # To determine whether we should use little_growth or weight_loss at this point
       	    # we need to recalculate maintenance requirement based on the current body weight and
            # see whether the animal has consumed an excess or shortage of energy
            # and/or protein.
            cow.average_bw = cow.bw
            cow.nutritive_requirements(timer=self.timer)
            if cow.sex == 1:
                balance_act_mp = cow.input_mp / \
                    (cow.need_maint_mp + cow.need_lact_mp + cow.need_gest_mp)

                balance_act_me = cow.input_me / \
                    (cow.need_maint_me + cow.need_lact_me + cow.need_gest_me)

            elif cow.sex == 0:
                balance_act_me = cow.input_me / cow.need_maint_me

                balance_act_mp = cow.input_mp / cow.need_maint_mp

            if balance_act_me >= 1 and balance_act_mp >= 1:
                cow.little_growth(sys, timer)
            elif balance_act_me < 1 or balance_act_mp < 1:
                cow.weight_loss(sys, timer)

        cow.need_basal_maint = 0  # basal maintenance set to 0

    def calving(self, cow=None, month=None):
        # Jauchzet, frohlocket!
        self.new_calf = True
        # The newborn calf is defined
        breed = cow.breed
        if self.deterministic:
            sex = self.tally
            self.tally = 0 if self.tally == 1 else 1
        else:
            sex = round(random())  # gender of calves

        # Call method to select the right sets of parameters for the current
        # animal
        new_afrc, new_param = self.assign_breed_values(sex=sex, breed=breed)

        # Depending on the randomly selected sex of the calf the right
        # constructor is called.
        calf = None
        if sex == 1:
            calf = Cow(afrc=new_afrc, param=new_param,
                       nb_timesteps=self.number_of_months)
        elif sex == 0:
            calf = Bull(afrc=new_afrc, param=new_param,
                        nb_timesteps=self.number_of_months)
        max_id_herd = max([k.id for k in self.cows])
        max_id_sold = max([k.id for k in self.sold_animals]
                          ) if len(self.sold_animals) > 0 else 0
        calf.id = max([max_id_herd, max_id_sold]) + 1
        calf.age = cow.preg_ind - \
            cow.param['pregn_length'] / 365  # age new cows
        calf.born_in_month = month
        calf.breed = breed
        calf.dam_id = cow.id
        if self.GHG:
            calf.GHG = Tier2_livestock()

        # Calculate condition index of the dam at calving
        weight_max = None
        weight_min = None
        if calf.sex == 1:
            weight_max = self.interpolate(
                calf.param['weight_max_age'], calf.param['weight_max'], calf.age)
            weight_min = self.interpolate(
                calf.param['weight_min_age'], calf.param['weight_min'], calf.age)
        elif calf.sex == 0:
            weight_max = self.interpolate(
                calf.param['weight_max_age'], calf.param['weight_max'], calf.age)
            weight_min = self.interpolate(
                calf.param['weight_min_age'], calf.param['weight_min'], calf.age)
        # TODO: check the code that calculates the weight of the calf --> link
        # with condition index of dam?
        calf.change_in_bw = weight_max - \
            calf.param['calv_birth_weight']  # new potential weight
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

    # TODO: might this method be better placed in the cattle class?
    def feed_definition(self, cow=None, month=None, from_field=None):
        """
        If there are roughages and/or concentrates in the diet the value for each quality parameter
        in the diet is the weighted average of the quality parameters for the individual constituents
        of the diet.

        The quantity of feed given to a particalur animal depends on the time in the year (month) and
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
        temp_past = {}
        temp_for = {}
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
        feed_dict = self.feed_quantity[animal_class]

        # Get the appropriate feed data for the current month and convert the amount of
        # feed from DM per day to DM per month (i.e. 30.4 days)
        # -- Concentrates
        concentrate_month = {
            key: feed_dict['1'][key][month] * 30.4 for key in feed_dict['1']}
        # -- Forages
        forage_month = {key: feed_dict['2'][key]
                        [month] * 30.4 for key in feed_dict['2']}

        external_forage = sum([forage_month[i] for i in forage_month.keys()])
        # -- Pasture grasses
        pasture_month = {key: feed_dict['3'][key]
                         [month] * 30.4 for key in feed_dict['3']}

        # If there is feed grown on farm, add the different types of feed
        if from_field is not None:
            for feed_id in from_field.feed_this_month:
                forage_month[feed_id] += from_field.feed_feed(
                    herd_size=self.herd_size,
                    feed_id=feed_id
                )

        # Calculate the total amount of roughage and concentrate in the diet.
        past_amount = sum([pasture_month[i] for i in pasture_month.keys()])
        for_amount = sum([forage_month[i] for i in forage_month.keys()])
        conc_amount = sum([concentrate_month[i]
                           for i in concentrate_month.keys()])

        # The quality parameters in the feed of the animal are the weighted averages of the
        # quality parameters of the constituents of the diet.
        for_CP = 0

        concentrate_quality = self.feed_quality[str(1)]
        forage_quality = self.feed_quality[str(2)]
        pasture_quality = self.feed_quality[str(3)]

        print("DEBUG: PASTURE QUALITY")
        print(pasture_quality)

        for key in concentrate_quality[str(1)].keys():
            # In the feed for the animals a distinction is made between roughage (= pasture grasses
            # and forages) and concentrate.
            rough_key = "rough_" + key.lower()
            conc_key = "conc_" + key.lower()
            # The default value for the quality parameters is zero
            feed[rough_key] = 0
            feed[conc_key] = 0
            temp_past[key] = 0
            temp_for[key] = 0

            # Pastures
            if past_amount > 0:
                for past_id in pasture_month.keys():
                    temp_past[key] += (pasture_month[past_id] / past_amount) * \
                        pasture_quality[past_id][key][month]

            # Forages
            if for_amount > 0:
                for for_id in forage_month.keys():
                    temp_for[key] += (forage_month[for_id] / for_amount) * \
                        forage_quality[for_id][key][month]
                    if key == 'CP' and external_forage > 0:
                        for_CP += ((forage_month[for_id] * 30.4) /
                                   external_forage) * forage_quality[for_id][key][month]

            # Roughage
            rough_amount = past_amount + for_amount
            feed[rough_key] = (temp_past[key] * past_amount + temp_for[key]
                               * for_amount) / rough_amount if rough_amount > 0 else 0

            # if feed[rough_key] != feed[rough_key]:
            #     import sys
            #     print("DEBUG: ROUGH_KEY " + str(rough_key) + " IS NAN -------------------------")
            #     print(temp_past[key])
            #     print(past_amount)
            #     print(temp_for[key])
            #     print(for_amount)
            #     print(rough_amount)
            #     print("DEBUG: EXITING -------------------------")
            #     sys.exit()

            # Concentrates
            if conc_amount > 0:
                for conc_id in concentrate_month.keys():
                    feed[conc_key] += (concentrate_month[conc_id] / conc_amount) * \
                        concentrate_quality[conc_id][key][month]

        # Dictionary with diet data for this animal
        diet['rough_quantity'] = past_amount + for_amount
        diet['conc_quantity'] = conc_amount
        # Forage from sources external to the farm expressed as fraction of the
        # total roughage consumption
        cow.frac_ext_for = external_forage / \
            diet['rough_quantity'] if diet['rough_quantity'] > 0 else 0
        cow.ext_for_CP = for_CP

        # The composition of the diet for the current animal
        return diet, feed

    def herd_management(self, calf=None, cow=None, sim_month=None):
        # If the current animal is male and has the reached the age at which it
        # is to be sold, sell it.
        if cow.sex == 0 and cow.age >= self.herd_vars['replacement_age_bulls']:
            cow.replaced = 1

        # If there is a new cow, follow these decision rules
        if self.new_calf:
            # Count the number of males in the herd
            counter_bulls = len(
                [a.id for a in self.cows if a.sex == 0 and a.replaced == 0 and a.death == 0])

            old_female = False
            unproductive_female = False
            index = None
            # Look for the first cow in the herd that needs to be replaced, if
            # any such cow is in the herd
            for i in range(0, len(self.cows)):
                old_female = self.cows[i].sex == 1 and self.cows[i].nb_lact >= self.herd_vars['max_lact'] \
                    and not (self.cows[i].replaced or self.cows[i].lactating)
                unproductive_female = self.cows[i].sex == 1 and self.cows[i].calv_ind >= self.herd_vars['max_open'] \
                    and not self.cows[i].replaced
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
            # TODO: make sure that unproductive animals are replaced even when
            # herd size is below target
            if new_male and self.herd_size < self.herd_vars['target_herd'] and counter_bulls < self.herd_vars['max_bulls']:
                self.cows.append(calf)
                self.herd_size += 1
            elif new_female and self.herd_size < self.herd_vars['target_herd']:
                self.cows.append(calf)
                self.herd_size += 1
            elif new_female and (old_female or unproductive_female):
                # if calf is female and there is an old or unproductive cow for which there
                # is no replacement, keep it
                self.cows.append(calf)
                self.herd_size += 1
                self.cows[index].replaced = 1
            elif new_male or new_female:
                calf.replaced_in_month = sim_month
                calf.replaced = 1
                calf.sold_as_calf = True
                self.sold_animals.append(calf)
                # If the new-born calf is not kept in the herd the output-object does not have to be expanded,
                # the boolean new_calf is therefore set to False to indicate
                # that there is no new animal in the herd
                self.new_calf = False
            # TODO: add decision rule for bulls that are to be sold after fattening up.
            # TODO: add exception handler for unforeseen cases

    def run_LivSim(self):

        for year in range(self.timer['simulation_length']):

            for month in range(12):

                self.run_herd(month=month, year=year,
                              output_cows=self.output_cows)

    @staticmethod
    def interpolate(x, y, x_value):
        """Function to perform linear interpolation and return the result"""
        x = asarray(x, dtype=float).squeeze()
        y = asarray(y, dtype=float).squeeze()
        x_value = float(x_value)
        res = lininterp(x_value, x, y)
#        res = f(x_value)
        return res
    
    
if __name__ == '__main__':
    #start = time.perf_counter()
    #     pass
    path = r'P:\Synchronize\HIWI Uni_Hohenheim\Lucia114_KalmanTestDataset\TrestLDDpits\maps\input_pyLivSim.xlsx'
    path = r'P:\Savanna_CaseStudy_BanTat\Baseline\maps\input_pyLivSim.xlsx'
    init_livsim = InitLivSim(path)
    herd = Herd(init_livsim=init_livsim, sim_length=15, GHG=True)
    herd.output_cows = [OutputCow(nb_timesteps=herd.number_of_months) if herd.cows[i].sex == 1 else
                        OutputBull(nb_timesteps=herd.number_of_months) for i in range(herd.herd_size)]
    
    
    herd.run_LivSim()
    
    write_output = WriteOutput()
    write_output.write_output_full_livsim(herd=herd)
    output = herd.output_cows
    print("DONE")
