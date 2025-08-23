from __future__ import division
"""
Created on Sat Aug 30 15:02:58 2014

@author: Zijls004
"""
from copy import copy

from scipy.interpolate import interp1d as lininterp
import numpy as np
from numpy.random import random
from numpy import mean, exp, log, abs, array, asarray

class CattleGfe(object):
    def __init__(self, simulation=None, cow_data=None, model=None, param=None):

        self.simulation=simulation
        self.timer = simulation.timer
        
        self.output_rows = []
        self.iteration = 0

        self.id = None
        self.sex = 0
        self.breed = None
        self.dam_id = None
        self.age = None
        self.bw = None
        self.weeks_in_gestation = 0
        self.calf = None    # a cattle object (if a female with calf)

        if cow_data:
            # if data specified, read those attributes
            self.id = cow_data.get('id', None)
            self.sex = cow_data.get('sex', None)
            self.breed = cow_data.get('breed', None)
            self.dam_id = cow_data.get('damid', None)
            self.age = cow_data.get('age', None)
            self.bw = cow_data.get('bw', None)
            self.weeks_in_gestation = cow_data.get('weeks_in_gestation', 0)


            if self.id is not None:
                self.id = int(self.id)
            if self.dam_id is not None:
                self.dam_id = int(self.dam_id)
            if self.age is not None:
                self.age = float(self.age)

        self.last_iteration_bw = 0

        # These attributes are set to a default value of zero.
        self.death = 0
        self.born_in_month = None
        self.died_in_month = None
        self.replaced_in_month = None
        self.sold_as_calf = False
        self.replaced = 0
        self.average_bw = 0
        self.min_bw_age_comb = 0
        self.change_in_bw = 0
        self.daily_change_in_bw_variable = 0
        self.max_allowed_loss = 0
        self.lost_weight = 0
        self.cond_index = 0
        # Energy and protein supply through weight loss
        self.energy_supply_new = 0
        self.protein_supply_new = 0
        # Calculated and random chance of mortality
        self.proba_death = 0
        self.rand_mort = 0
        # Malnutrition indicator: increases for every month the animal loses weight
        self.feed_deficit1 = 0
        # Metabolisable energy requirement
        self.need_pot_growth_me = 0
        self.need_maint_me = 0
        self.need_growth_me = 0
        self.need_energy_walking = 0
        # Metabolisable protein requirement
        self.need_pot_growth_ucp = 0
        self.need_maint_ucp = 0
        self.need_growth_ucp = 0
        self.needs_protein = 0
        self.needs_energy = 0                        
        # Faeces production
        self.faec_dm = 0            
        self.faec_n = 0
        self.faec_p = 0
        self.faec_k = 0
        # Urine production
        self.urinary_n = 0
        self.urinary_p = 0
        self.urinary_k = 0
        # P and K intake            
        self.p_intake = 0
        self.k_intake = 0
        # Total intake
        self.input_dm = 0
        self.monthly_dm_intake = 0            
        self.input_cp = 0
        self.input_me = 0
        self.input_ucp = 0
        # Milk input
        self.input_milk_dm = 0
        self.input_milk_me = 0
        self.input_milk_ucp = 0
        # Concentrate input
        self.input_conc_dm = 0
        self.input_conc_cp = 0
        self.input_conc_me = 0
        self.input_conc_ucp = 0
        # Forage input
        self.daily_potential_roughage = 0
        self.input_rough_dm = 0
        self.input_rough_cp = 0
        self.input_rough_me = 0
        self.input_rough_ucp = 0
        # Cumulative dry matter and metabolisable energy intake and amount of dry matter offered.            
        self.cum_dm = 0
        self.cum_me = 0
        self.cum_ucp = 0
        self.dm_offered = 0
        # Dictionaries with model and auxiliary parameters        
        self.model = model
        self.param = param        

        self.frac_ext_for = 0
        self.ext_for_CP = 0


        # added 3/30 just to initialize to zero
        self.input_dmd = 0
        self.input_ge = 0

        #self.GHG = None
        self.gestating = False
        self.lactating = False
        # female-specific parameters
        if self.sex == 1:
            self.gestating = True if self.weeks_in_gestation > 0 else False
            self.lactating = False
            self.preg_ind = 0
            self.calv_ind = 0       
            self.lact_ind = 0

            if cow_data:
                # If the new animal is not a new-born calf, its attributes are read from input data.                        
                self.gestating = cow_data.get('gestating', False)
                self.lactating = cow_data.get('lactating', False)
                # The indices are specified in months in the excel interface and are here converted to years
                self.preg_ind = round(cow_data.get('pregind', 0)) / 12
                self.calv_ind = round(cow_data.get('calvind', 0)) / 12        
                self.lact_ind = round(cow_data.get('lactind', 0)) / 12
                #print("Animal id: " + str(self.id) + " Iteration: " + str(self.iteration)  + " Preg index: " + str(self.preg_ind) 
                    #+ " Calv ind: "  + str(self.calv_ind) + " Lact index: " + str(self.lact_ind))
                
            # These attributes are set to a default value of zero.
            self.dry = False
            self.progenitor = 0
            self.repr_stat = 0
            
            # Metabolisable energy requirement           
            self.need_gest_me = 0
            self.need_lact_me = 0
            # Metabolisable protein requirement
            self.need_gest_ucp = 0
            self.need_lact_ucp = 0
            # Milk yield, conception and calving
            self.monthly_milk_yield = 0
            self.nb_calves = 0
            self.lact_count = 0
            self.cum_milk_yield = 0
            self.daily_milk_yield = 0
            self.cum_day_open = 0           
            self.proba_conception = 0
            self.rand_conception = 0
            self.age_first_conception = 0            
            self.age_last_calving = 0
            self.age_first_calving = 0
            # Malnutrition - from mild (1) to severe (3)        
            self.feed_deficit2 = 0
            self.feed_deficit3 = 0
            
            self.max_loss_lact = 0

    @staticmethod
    def interpolate(x, y, x_value):
        """Function to perform linear interpolation and return the result"""
        x = asarray(x).squeeze()
        y = asarray(y).squeeze()
        f = lininterp(x, y)
        res = f(x_value)
        return res         
    

    def life_iteration(self, herd, feed, diet):

        self.iteration = self.iteration + 1

        self.herd = herd
        self.feed = feed
        self.diet = diet

        if self.death < 2 and self.replaced < 2:
            # Calculate probability of death due to natural causes
            self.mortality(deterministic=herd.deterministic)
        
        # If the cow survives random mortality we continue with the rest of the calculations
        if self.death == 0 and self.replaced == 0:

            self.parameters(feed)
            
            self.growth()

            # Condition index of the animal
            self.condition_index()

            # Potential intake of feed
            self.potential_intake(cows=herd.cattle, diet=diet, feed=feed)

            # Female actions
            self.female_actions(herd=herd)

            # Calculate nutrient requirements
            #self.nutrient_requirements()

            # Actual feed intake
            #self.actual_intake(feed)

            # Manure production
            self.manure(feed)

            # Check requirements against actual feed intake
            #self.balance_check()

            # Urine production
            self.urine(feed)
            
            # Green house gas emissions                
            if herd.simulation.GHG:
                self.GHG.enteric_CH4(cow=self)

            # Update characteristics of the cow
            self.update_states()
            
            # Update the status of the herd
            herd.herd_management(
                calf=self.calf, 
                cow=self)
            
            self.calf = None
                        
        elif self.death == 1:
            self.cow_is_dead(month=herd.sim_month, dead_animals=herd.dead_animals)
            herd.herd_size -= 1
        elif self.replaced == 1:
            self.cow_is_replaced(month=herd.sim_month, sold_animals=herd.sold_animals)
            herd.herd_size -= 1
            # TOO: add replaced animals to the list of sold_animals. 
            # When the run is finished we want to use this information to determine how many calfs and replaced
            # animals have been sold. --> alternative make lists calves_sold and cows_sold 


        self.herd = None
        self.feed = None
        self.diet = None




    def parameters(self, feed):

       if self.sex == 0:
            self.param['coef_intake'] = 1
       else:
            self.param['coef_intake'] = self.interpolate(self.param['milk_fat_lp'], self.param['int_lact'], self.lact_ind)
            # Set the values of parameters that are specific to cows
            # Pregnancy (year)
            pregn = self.param['pregn_length'] / self.timer['y_len']

            # Lactation length (year)
            self.param['lac_len'] = self.param['max_length'] * self.timer['month_step']

            #print("Animal id: " + str(self.id) + " Iteration: " + str(self.iteration) + " SETTING lac_len to " + str(self.param['lac_len']) + " max_length: " + str(self.param['max_length']) +
                   #" month step: " + str(self.timer['month_step']) + " Intake coeff: " + str(self.param['coef_intake']))

            # Lactation without dry period
            self.param['wo_dry_period'] = pregn - (2 * self.timer['month_step'])

       # Christian will have to replace this alongside afrc reqs in compensatory growth
       # self.model['qm'] = 0.2  # <-- lowest value currently defined in the input-data

    
    def condition_index(self):
        # calculates the condition of the animal relative to the maximum body weight at the given age
        weight_max = self.interpolate(self.param['weight_max_age'], self.param['weight_max'], self.age) ## (kg)
        weight_min = self.interpolate(self.param['weight_min_age'], self.param['weight_min'], self.age) ## (kg)
        self.cond_index = min([1, (self.bw - weight_min) / (weight_max - weight_min)])
        
        # quick hack to ensure that the condition index does not become negative.
        if self.cond_index < 0:
            self.cond_index = 0 
        
    def female_actions(self, herd):
        # Female-specific actions only
        if self.sex != 1:
            return

        # Pregnancies to term end in calving
        if self.preg_ind >= self.param['pregn_length'] / 365.0:

            self.calf = herd.calving(cow=self)
            self.lact_ind = self.timer['age_step']
            self.calv_ind = self.timer['age_step']
        
        # Calculate conception based on data (bw) of the last season
        self.conception(
            deterministic=herd.deterministic,
            deterministic_conception=herd.deterministic_conception)
        
        # Gestation
        #self.gestation()

        # Lactation
        self.lactation(cows=herd.cattle)

        # record data
        self.daily_milk_yield = self.daily_actual_milk_yield() ## (kg/day)
        self.cum_milk_yield += self.daily_milk_yield * 30.4    ## I am adding the 30.4 time step here to express on cummulative monthly yields
    
        
    def conception(self, deterministic=None, deterministic_conception=None):
       
        #if self.gestating:
            #self.weeks_in_gestation += 4

        if self.weeks_in_gestation > self.param['pregn_length']/7.0:
            self.weeks_in_gestation = 0
            self.gestating = False
            return

        if not self.gestating and self.age >= self.param['repr_age'][0]:
            weight_limit = self.interpolate(self.param['repr_age'], self.param['repr_weight'], self.age)  
            if self.bw >= weight_limit:  # use the weight of the last month
                self.repr_stat = 1
            else:
                self.repr_stat = 0
                
        # Probability of conception from Konandreas and Anderson (1982) with free Breeding
        if self.repr_stat == 1 and not self.gestating:
            age_effect_calving_rate = self.interpolate(self.param['calv_rate_age'], self.param['calv_rate'], self.age)
            annual_rate = self.param['calving_rate'] * age_effect_calving_rate
            P = 1 - (1 - annual_rate) ** (1/12)
            # Effect of postpartum from Wagenaar and Kontrohr 1986
            if self.nb_calves == 0:
                # first calf, chances are calving not reduced due to previous calving
                mn = 1
            else:
                if 0 < self.calv_ind < 2 * self.timer['month_step']:
                    # between zero and two months after last calving,
                    # chances are zero for a new calf
                    mn = 0
                else:
                    postpartum_length = [2/12, 7/12, 1440/12] 
                    mn_estimated = [0.5, 1.0, 1.0]
                    mn = self.interpolate(postpartum_length, mn_estimated, self.calv_ind)               

            # TODO: is this ridiculous contraption necessary?
            # Presence of bull
            presence_bull = 1
            if presence_bull == 1:
                mb = 1
            else:
                mb = 0
    
            # Effect of body condition
            # Adapted from Wagenaar and Kontrohr (1986)
            mc = None
            if self.cond_index <= 0.2:
                mc = 0
            elif 0.2 < self.cond_index <= 0.5:
                mc = 3.33 * self.cond_index - 0.67
            elif 0.5 < self.cond_index <= 0.9:
                mc = 1.125 * self.cond_index + 0.4375
            elif 0.9 < self.cond_index <= 1:
                mc = 6.4 - 5.5 * self.cond_index
    
            # Calculation of monthly probability
            # Probability of conception determined by calving rate, post-partum length, presence of a bull
            # and body condition
            self.proba_conception = P * mn * mb * mc
            if deterministic:
                self.rand_conception = deterministic_conception
            else:
                # Random number to simulate stochastic conception
                self.rand_conception = random()
            if self.rand_conception <= self.proba_conception:
                self.gestating = True
                # Ben added the following line to initialize 'weeks in gestation', because gestation has just started
                self.weeks_in_gestation = 0
                #self.preg_ind = self.timer['age_step']
#                 self.preg_ind = 0
                if self.nb_calves == 0:
                    self.age_first_conception = self.age # age at first conception    
            else:
                self.gestating = False
                self.weeks_in_gestation = 0
                self.preg_ind = 0.0
    
    def lactation(self, cows):

        lactation_stop = True ### changed it to true from False as it seems lactation never stops

        lactating_mere = (len(cows) > 1) and (self.lact_ind > self.timer['month_step']) and (self.breed.lower() == 'mere')
        lactating_azawak = (len(cows) > 1) and (self.lact_ind > self.timer['month_step']) and (self.breed.lower() == 'azawak')
        lactating_boran = (len(cows) > 1) and (self.lact_ind > self.timer['month_step']) and (self.breed.lower() == 'boran')
        lactating_friesianxzebu = (len(cows) > 1) and (self.lact_ind > self.timer['month_step']) and (self.breed.lower() == 'friesianxzebu')
        lactating_friesian = (len(cows) > 1) and (self.lact_ind > self.timer['month_step']) and (self.breed.lower() == 'friesian')

        if (lactating_mere or lactating_azawak or lactating_boran or lactating_friesianxzebu or lactating_friesian) and self.dam_id > 0:
            # list of all of this cow's calves
            calf_ids = []
            for cow in range(0, len(cows)):
                if cows[cow].dam_id == self.id:
                    calf_ids.append(cow)
            if len(calf_ids) == 0:
                lactation_stop = True
            else:
                calf = cows[max(calf_ids)]
                # The check.calf variable is used to make sure that the calf that has triggered the current lactation
                # is still in the herd; if this calf has been sold lactation will stop.

                # N.B. Christian will check this

                check_calf = calf.age + self.timer['month_step'] - self.lact_ind
                calf_has_died = calf.age <= self.param['lac_len'] and calf.death > 0
                calf_still_alive = calf.age <= self.param['lac_len'] and calf.death == 0
                if calf_has_died or check_calf > self.timer['month_step']:
                    lactation_stop = True
                elif calf_still_alive:
                    lactation_stop = False
        else:
            lactation_stop = False
         
        end_of_lactation = self.lact_ind > self.param['lac_len']

        if self.lactating:
            if end_of_lactation or lactation_stop:
                # cow was lactating, but now it's done
                print("animal " + str(self.id) + " calling end_lactation because end_of_lactation or lactation_stop")
                self.end_lactation()
            else:
                # cow is still lactating
                self.dry = False
                
                if self.preg_ind > self.param['wo_dry_period']:
                    print("animal " + str(self.id) + " calling end_lactation because preg_ind > wo_dry_period")
                    self.end_lactation()    # Call method to end lactation
                    self.dry = True
                else:
                    self.monthly_milk_yield = self.daily_actual_milk_yield() * 30.4


        
    def daily_pot_milk_yield(self):  #### we could consider this as potential milk yield and then have an actual milk yield based on me_intake
        # males have no lactation requirements
        if self.sex == 0:
            return 0

        # if we are not lactating, return zero
        if not self.lactating: 
            return 0

        #### new equation according to Mulindwa et al. Ecological Modelling 222(2011) 3692 - 3700
        
        n = self.lact_ind/self.timer['month_step']
        k = 1.0 / self.param['peak_milk_yield_month']
        a = (1.0 / self.param['peak_milk_yield']) * k * exp(1)

        pot_milk_yield = n/(a*exp(k*n))   ## kg/day

        #print("Animal id: " + str(self.id) + " Iteration: " + str(self.iteration) + " Month step: " + str(self.timer['month_step'])
             #+ " N factor: " + str(n) + " Pot milk yield: " + str(pot_milk_yield ))

        if self.preg_ind > self.param['wo_dry_period']:
            # cow is dry
            pot_milk_yield = 0

        return pot_milk_yield

    def daily_actual_milk_yield(self):  #### we could consider this as potential milk yield and then have an actual milk yield based on me_intake
        # males have no lactation requirements
        if self.sex == 0:
            return 0

        # TODO Is this correct? Added by Ben
        if not self.lactating: 
            return 0

        daily_pot_milk_yield = self.daily_pot_milk_yield()  ## daily_pot_milk_yield (kg/day)
        actual_milk_fat = self.param['milk_fat_content']  ## milk fat (percentage)
        daily_me_requirement = self.daily_maint_me() + self.daily_activity_me() + self.daily_conception_me() ## daily_me_requirement (MJ/day)

        if self.iteration == 1:
            me_daily_intake_diet = self.daily_me_in_feed() * (0.025*self.bw) ## me_daily_intake_diet (MJ/day)

        else:
            me_daily_intake_diet = self.daily_me_in_feed() * self.input_dm  ## me_daily_intake_diet (MJ/day)

        # if the intake is less than the daily requirement, no milk is produced
        if me_daily_intake_diet < daily_me_requirement:
            return 0  

        else:
            me_available_milk_yield = me_daily_intake_diet - daily_me_requirement ## me_available_milk_yield (MJ/day)
            ## details of partitioning derived from Oldenbroek, J.k:, 1988 Feed intake and energy utilization in dairy cows of different breeds (data extracted and averages are used here)
            if self.input_conc_dm <= 0:  ## concentrate diets had different partitioning than roughage diets
                if self.lact_ind <= 0.25: ## for 1st 3 months (early lact) all ME goes for milk
                    milk_yield_me_intake = (me_available_milk_yield)/((0.95 + (0.38 * actual_milk_fat) + (0.21 * self.param['milk_cp']))/0.6)  ## all ME for milk production

                elif self.lact_ind > 0.25 and self.lact_ind <= 0.5: ## (mid lact)
                    milk_yield_me_intake = (me_available_milk_yield * 0.88)/((0.95 + (0.38 * actual_milk_fat) + (0.21 * self.param['milk_cp']))/0.6) 
               
                else: ## (late lactation)
                    milk_yield_me_intake = (me_available_milk_yield * 0.80)/((0.95 + (0.38 * actual_milk_fat) + (0.21 * self.param['milk_cp']))/0.6) ## growth is little due to age or good condition of animal
                    
            else:
                if self.lact_ind <= 0.25: ## for 1st 3 months (early lact) all ME goes for milk
                    milk_yield_me_intake = (me_available_milk_yield)/((0.95 + (0.38 * actual_milk_fat) + (0.21 * self.param['milk_cp']))/0.6)  ## all ME for milk production

                elif self.lact_ind > 0.25 and self.lact_ind <= 0.5: ## (mid lact)
                    milk_yield_me_intake = (me_available_milk_yield * 0.85)/((0.95 + (0.38 * actual_milk_fat) + (0.21 * self.param['milk_cp']))/0.6) 
               
                else: ## (late lactation)
                    milk_yield_me_intake = (me_available_milk_yield * 0.74)/((0.95 + (0.38 * actual_milk_fat) + (0.21 * self.param['milk_cp']))/0.6) ## growth is little due to age or good condition of animal
            
        print("Animal id: " + str(self.id) + " Iteration: " + str(self.iteration) + " Daily ME intake: " + str(me_daily_intake_diet ) + " ME for MY: " + str(milk_yield_me_intake))   

        if milk_yield_me_intake >= daily_pot_milk_yield:
            return daily_pot_milk_yield
        else:
            return milk_yield_me_intake


    def end_lactation(self):
        self.lactating = False
        self.lact_ind = 0
        self.monthly_milk_yield = 0
        self.need_lact_me = 0
        self.need_lact_ucp = 0
        self.lact_count += 1

    
    ## Estimating the energy requirements of the animals
    def daily_maint_me(self):
        
        if self.sex == 1:
            if self.age <= 1 and self.bw < 100:     ### maybe I should add a line for calf nutrition. Please see later
                maint_me = ((0.086*(self.bw**0.75))/0.75)* 4.184   ### used for calves below 100kg: adopted from table 10.4, pg 218 NRC 2001 and converted to MJ.   
            else:
                maint_me = 0.631*(self.bw**0.75)
        else:
            if self.age <= 1 and self.bw < 100:     ### maybe I should add a line for calf nutrition. Please see later
                maint_me = ((0.086*(self.bw**0.75))/0.75)* 4.184   ### used for calves below 100kg: adopted from table 10.4, pg 218 NRC 2001 and converted to MJ.
            else:
                maint_me = 0.631*(self.bw**0.75)

        return maint_me    #### maint_me (MJ/day)

    
    def daily_activity_me(self):

        if self.age < self.param['weaning_age']:
            activity_me = 0.0
        else:

            v1 = (2.01 * self.bw * self.param['walking_horizontal']) / 10**6
            v2 = (28   * self.bw * self.param['walking_vertical']) / 10**6
            
            activity_me = (v1+v2)/0.7

        # return daily value
        return activity_me  ## activity_me (MJ/day)
    

    def daily_conception_me(self):
        
        if self.sex == 0:
           conception_me = 0

        elif not self.gestating:
            conception_me = 0

        else:
            days_in_gestation = self.weeks_in_gestation * 7

            if days_in_gestation < 238:
                conception_me = 0
            else:
                conception_me = (0.044 * exp(0.0165 * days_in_gestation)) / 0.2

        return conception_me  ### conception_me (MJ/day)

    
    def daily_pot_lact_me(self):
        
        if self.sex == 0:
            pot_lact_me_req =  0

        elif not self.lactating:
            pot_lact_me_req =  0

        else:
            actual_milk_fat = self.param['milk_fat_content']  ## milk fat (percentage)

            me_content_milk = ((0.95 + (0.38 * actual_milk_fat) + (0.21 * self.param['milk_cp']))/0.6)
            pot_lact_me_req = ((0.95 + (0.38 * actual_milk_fat) + (0.21 * self.param['milk_cp']))/0.6) * self.daily_pot_milk_yield() ## added efficiency factor

            print(" Animal id: " + str(self.id) + " Iteration: " + str(self.iteration) + " Tot ME kg milk: " + str(pot_lact_me_req) + " ME per kg milk: " + str(me_content_milk))

        return pot_lact_me_req ## (MJ/kg)

    def daily_actual_lact_me(self):
        
        if self.sex == 0:
            actual_lact_me = 0

        else: 
            actual_milk_fat = self.param['milk_fat_content']  ## milk fat (percentage)
            actual_lact_me = ((0.95 + (0.38 * actual_milk_fat) + (0.21 * self.param['milk_cp']))/0.6) * self.daily_actual_milk_yield() ## added efficiency factor

        return actual_lact_me ## (MJ/kg)


    def required_me_per_kg_bw_gain(self): ## units are in MJ/kg of bw gain

        if self.age <= 1:
            me_per_kg_gain = ((((0.84 * self.bw**0.355 * 0.69)/0.57) * 4.184))  ## ME required for 1kg liveweight gain in calves using a mean LWG NRC 2001, Tab 10.4
        else:
            me_per_kg_gain = 24.3 
        
        return me_per_kg_gain


    def shrunk_bw(self):
        ## Gionbelli, M. P., de Campos Valadares Filho, S., & Detmann, E. Adjusting cattle body weight to physiological and feeding conditions. Nutrient Requirements of Zebu and Crossbred Cattle, 1.
        
        if self.breed.lower() == 'boran':
            sbw = 0.8800 * self.bw**1.0175  ## shrunk body weight kg
        else:
            sbw = 0.9664 * self.bw**1.0017

        return sbw


    def daily_pot_growth_rate(self): ## According to Gomperzt
        #weight_max = self.interpolate(self.param['weight_max_age'], self.param['weight_max'], self.age)
        mat_wgt = self.interpolate(self.param['weight_max_age'], self.param['weight_max'], 12)  ## mat_wgt, mature weight from excel file and 12 is used to obtain max weight for both breeds
        brt_wgt = self.param['calv_birth_weight']  ## brt_wgt is the calf birth weight

        ebw = 0.8507 * self.shrunk_bw()**1.002  ## empty body weight in kg for animals kept on pastures

        #d_param = 0.015/np.log(mat_wgt/brt_wgt)   ### 0.015 is the daily growth parameter adopted from Johnson, I. R. (2008). at: www. imj. com. au/consultancy/wfsat/wfsat. html. pg 7.11
        # dt = d_param * age
        pot_growth_rate_t = 0.012 * ebw * ((np.log(mat_wgt/ebw)/(np.log(mat_wgt/brt_wgt))))
        # pot_growth_rate_t = d_param * ebw * np.log(mat_wgt/self.bw) 
        pot_growth_rate = pot_growth_rate_t

        if pot_growth_rate_t > 1.2:  ## think of expressing in terms of %BW rather than a fixed number open for discussion with Uta
            pot_growth_rate = 1.2
        if pot_growth_rate_t < -1.2:
            pot_growth_rate = -1.2

        if pot_growth_rate_t > 0 and self.bw > mat_wgt:
            pot_growth_rate = 0

        print("Animal id: " + str(self.id) + " Iteration: " + str(self.iteration) + " Mature weight: " + str(mat_wgt) + " Calf birth weight: " + str(brt_wgt) + " True pot growth: " + str(pot_growth_rate_t) + " Capped pot growth: " + str(pot_growth_rate)) 

        return pot_growth_rate 


    def daily_change_in_bw(self):

        daily_me_requirement = self.daily_maint_me() + self.daily_activity_me() + self.daily_conception_me() + self.daily_actual_lact_me() ## (MJ/day)
        daily_me_survival_requirement = self.daily_maint_me() + self.daily_activity_me() + self.daily_conception_me() ## (MJ/day)
        me_req_kg_gain = self.required_me_per_kg_bw_gain()  ## (MJ/kg bw gain)
        #me_req_kg_gain_old = 39.3 ## ME content in MJ/kg of fat 

        print("BW Animal: " + str(self.id) + " Iteration: " + str(self.iteration) +
              " daily_maint_me() " + str(self.daily_maint_me()) + 
              " daily_activity_me() " + str(self.daily_activity_me()) + 
              " daily_conception_me() " + str(self.daily_conception_me()) + 
              " daily_pot_lact_me() " + str(self.daily_pot_lact_me()) +
              " daily_actual_lact_me() " + str(self.daily_actual_lact_me()) +
              " daily_actual_milk_yield() " + str(self.daily_actual_milk_yield())+
              " daily_pot_milk_yield() " + str(self.daily_pot_milk_yield()))

        if self.iteration == 1:
            me_intake_diet = self.daily_me_in_feed() * (0.025*self.bw)  ## (MJ/day)
        else:
            me_intake_diet = self.daily_me_in_feed() * self.input_dm  ## (MJ/day)

            print("Animal id: " + str(self.id) + " Iteration: " + str(self.iteration) + " ME for gain: " + str(me_intake_diet - daily_me_survival_requirement))


        if  me_intake_diet < daily_me_requirement and me_intake_diet < daily_me_survival_requirement:
            #if self.age <= 4.5:
                bw_gain = -(daily_me_survival_requirement - me_intake_diet) / ((me_req_kg_gain * 0.4)/0.9)  ## bw_gain (kg/day), 0.9 if the Energy efficiency of protein degradation 
            # else: think of more E released from older Animals
            #     bw_gain = -(daily_me_survival_requirement - me_intake_diet) / ((me_req_kg_gain * 0.4)/0.9)
        else:
            if not self.lactating:
                if self.age <= 4.5:
                    bw_gain = ((me_intake_diet - daily_me_survival_requirement)) / me_req_kg_gain ## bw_gain (kg/day), all energy goes for growth and body reserves as animal are young

                else:
                    bw_gain = ((me_intake_diet - daily_me_survival_requirement)) / ((me_req_kg_gain * 0.4)/0.2)## bw_gain (kg/day), 0.4 & 0.2 are meant to decrease effeciency of ME use for gain in mature animals

            else:
                if self.input_conc_dm <= 0 and self.lactating:
                    if self.age <= 4.5:
                        if self.lact_ind <= 0.25: ## for 1st 3 months (early lact) all ME goes for milk
                            bw_gain = 0 ## (kg/day)

                        elif self.lact_ind > 0.25 and self.lact_ind <= 0.5: ## (mid lact)
                            bw_gain = ((me_intake_diet - daily_me_survival_requirement) * 0.12) / me_req_kg_gain ## bw_gain (kg/day), ## 12% retained ME goes for gain while rest is for milk production

                        else: ## (late lactation)
                             bw_gain = ((me_intake_diet - daily_me_survival_requirement) * 0.2) / me_req_kg_gain ## bw_gain (kg/day), ## 20% retained ME goes for gain while rest is for milk production

                    else:
                        if self.lact_ind <= 0.25: ## for 1st 3 months (early lact) all ME goes for milk
                            bw_gain = 0 ## (kg/day)

                        elif self.lact_ind > 0.25 and self.lact_ind <= 0.5: ## (mid lact)
                            bw_gain = ((me_intake_diet - daily_me_survival_requirement) * 0.12) /((me_req_kg_gain * 0.4)/0.2) ## bw_gain (kg/day), ## 12% retained ME goes for gain while rest is for milk production

                        else: ## (late lactation)
                             bw_gain = ((me_intake_diet - daily_me_survival_requirement) * 0.2) / ((me_req_kg_gain * 0.4)/0.2) ## bw_gain (kg/day), ## 20% retained ME goes for gain while rest is for milk production

                elif self.input_conc_dm > 0 and self.lactating:  ## change in ME partitioning when diets containing concentrates are used
                    if self.age <= 4.5:
                        if self.lact_ind <= 0.25: ## for 1st 3 months (early lact) all ME goes for milk
                            bw_gain = 0 ## (kg/day)

                        elif self.lact_ind > 0.25 and self.lact_ind <= 0.5: ## (mid lact)
                            bw_gain = ((me_intake_diet - daily_me_survival_requirement) * 0.15) / me_req_kg_gain ## bw_gain (kg/day), ## 15% retained ME goes for gain while rest is for milk production

                        else: ## (late lactation)
                             bw_gain = ((me_intake_diet - daily_me_survival_requirement) * 0.26) / me_req_kg_gain ## bw_gain (kg/day), ## 26% retained ME goes for gain while rest is for milk production

                    else:
                        if self.lact_ind <= 0.25: ## for 1st 3 months (early lact) all ME goes for milk
                            bw_gain = 0 ## (kg/day)

                        elif self.lact_ind > 0.25 and self.lact_ind <= 0.5: ## (mid lact)
                            bw_gain = ((me_intake_diet - daily_me_survival_requirement) * 0.15) /((me_req_kg_gain * 0.4)/0.2) ## bw_gain (kg/day), ## 15% retained ME goes for gain while rest is for milk production

                        else: ## (late lactation)
                             bw_gain = ((me_intake_diet - daily_me_survival_requirement) * 0.26) / ((me_req_kg_gain * 0.4)/0.2) ## bw_gain (kg/day), ## 26% retained ME goes for gain while rest is for milk production

                    
        return bw_gain


    def daily_pot_growth_me(self): ## (MJ/kg)

        daily_change_in_bw = self.daily_pot_growth_rate() ## called as variable because of clash with function name
        
        if self.age <= 1:
            pot_growth_me = ((((0.84 * self.bw**0.355 * 0.69)/0.57) * 4.184)) * self.daily_pot_growth_rate()

        else:
            pot_growth_me = 24.3 * daily_change_in_bw 

        return pot_growth_me

    
    def daily_actual_growth_me(self): ## (MJ/kg)

        daily_change_in_bw = self.daily_change_in_bw() ## called as variable because of clash with function name
        
        if self.age <= 1:
            me_req_kg_gain_calves = ((((0.84 * self.bw**0.355 * 0.69)/0.57) * 4.184))
            growth_me = me_req_kg_gain_calves * daily_change_in_bw

        else:
            growth_me = 24.3 * daily_change_in_bw

        return growth_me

    def daily_compensatory_growth(self):
        weight_max = self.interpolate(self.param['weight_max_age'], self.param['weight_max'], self.age)
        pot_weight_diff = weight_max - self.bw
     
        if self.age <= 3.2 and pot_weight_diff > 0:  ## 3.2 age limit added to mimic comp growth more in younger animals. Read more and improve
            comp_gain = (weight_max - self.bw)/45.0  ## new equation that replaces old one
        else:
            comp_gain = 0.0
        
        return 0 if comp_gain < 0 else comp_gain
    

    def growth(self):

        bw_gain = self.daily_change_in_bw()

        print("Animal id: " + str(self.id) + " Iteration: " + str(self.iteration) + " Gain for growth: " + str(bw_gain ))

        weight_max = self.interpolate(self.param['weight_max_age'], self.param['weight_max'], self.age)  ## (kg)
        # body weight cannot increase or decrease by more than 1.2 kg per day
        if bw_gain > 1.2:  ## think of expressing in terms of %BW rather than a fixed number open for discussion with Uta
            bw_gain = 1.2
        if bw_gain < -1.2:
            bw_gain = -1.2
        
        if bw_gain > 0 and self.bw > weight_max:
            bw_gain = 0

        self.change_in_bw = bw_gain * 30.4  ## (kg/month)

        return self.change_in_bw ## (kg/month)


    def daily_pot_total_me(self):  ## (MJ/day)
       
        tot_pot_me_req = self.daily_maint_me() + self.daily_pot_lact_me() + self.daily_activity_me() + self.daily_conception_me() + self.daily_pot_growth_me() ## + self.daily_compensatory_growth_me()
        
        return tot_pot_me_req
    
    
    def daily_actual_total_me(self): ## (MJ/day)         
        
        tot_me_req = self.daily_maint_me() + self.daily_actual_lact_me() + self.daily_activity_me() + self.daily_conception_me() + self.daily_actual_growth_me() ## + self.daily_compensatory_growth_me()
        
        return tot_me_req

        
    def monthly_total_me(self): ## (MJ/month)

        return self.daily_actual_total_me() * self.timer['y_len'] * self.timer['month_step']

        
    ## Estimating the protein requirements in terms of uCP

    def daily_maint_ucp(self):
        daily_maint_ucp = ((2.2 * self.input_dm)  + ((5.9206 * log(self.bw)) - 6.76) + (0.018 * (self.bw**0.75))) * 2.1
        return daily_maint_ucp  ## (g uCP/day)

    def daily_lact_ucp(self):
        if self.sex == 0:
            # males have no lactation ucp requirements
            return 0
        else:
            daily_lact_ucp = self.daily_actual_milk_yield() * self.param['milk_cp'] * 2.1
            return daily_lact_ucp  ## (g uCP/day)

    def prot_content_in_gain(self):

        # daily_change_in_bw is the daily change in body weight (kg)
        # bw is current weight of animal (kg)

        # avg  kg->    150    200  250  300  350 400 450 500 550     
        # 0.4      [ 139.5, 139.5,  66,  65,  64, 62, 61, 58, 56 ]
        # 0.5      [    80,    80,  80,  78,  76, 74, 71, 67, 63 ]
        # 0.6      [    95,    95,  93,  91,  87, 83, 78, 73, 68 ]
        # 0.7      [   110,   108, 106, 102,  97, 91, 85, 77, 70 ]
        # 0.8      [   126,   121, 117, 112, 106, 98, 89, 79, 70 ]  

        # default value
        deflt = 139.5

        data = [
            [ deflt, deflt,  66,  65,  64, 62, 61, 58, 56 ],
            [    80,    80,  80,  78,  76, 74, 71, 67, 63 ],
            [    95,    95,  93,  91,  87, 83, 78, 73, 68 ],
            [   110,   108, 106, 102,  97, 91, 85, 77, 70 ],
            [   126,   121, 117, 112, 106, 98, 89, 79, 70 ]
        ]

        y = int(round(self.daily_change_in_bw()*10))-4
        if y < 0 or y >= len(data):
            return deflt  ## (g protein/kg bw)
        
        #v = int(50 * round(float(self.bw)/50))
        remainder = (self.bw % 50)
        v1 = int((self.bw // 50) - 3)
        v2 = v1 + 1

        if v1 >= len(data[y]):
            v1 = len(data[y])-1
        if v2 >= len(data[y]):
            v2 = len(data[y])-1

        if v1 < 0:
            v1 = deflt
        else:
            v1 = data[y][v1]

        if v2 < 0:
            v2 = deflt
        else:
            v2 = data[y][v2]

        final = v1 + ((v2-v1)/50)*remainder
        #print("v1 = " + str(v1) + " v2 = " + str(v2) + " remainder = " + str(remainder) + " final = " + str(final))
        return final  ## (g protein/kg bw)

        
    def daily_growth_ucp(self):
        daily_growth_ucp = self.prot_content_in_gain() * self.daily_change_in_bw() * 2.3
        return daily_growth_ucp   ## (g uCP/day)

    def daily_conception_ucp(self):
        if self.sex == 0:
            # males have no conception ucp requirements
            return 0
        else:

            # TODO Check this...added by Ben
            if self.weeks_in_gestation == None:
                return 0

            days_in_gestation = (self.weeks_in_gestation * 7)
            if self.weeks_in_gestation <= 32:
                daily_concep_ucp = 0
            else:
                daily_concep_ucp = 1.9385 * exp(0.0108 * days_in_gestation) * 2.3

            return daily_concep_ucp  ## (g uCP/day)

    def daily_total_ucp(self):  ## (g uCP/day)
        return self.daily_maint_ucp() + self.daily_lact_ucp() + self.daily_growth_ucp() + self.daily_conception_ucp()

    def monthly_total_ucp(self):  ## (g uCP/month)
        return self.daily_total_ucp() * self.timer['y_len'] * self.timer['month_step']

    ## Nutrients supply
    # Potential and actual intake of feed

    def potential_intake(self, cows, diet, feed):

        """
        Calculate the potential intake of feed (milk, roughage and concentrate) as a function
        of age, body weight and lactation phase.
        """
        if self.age < self.param['weaning_age']:            
            calf_mere = self.dam_id > -999 and self.breed.lower() == 'mere'
            calf_azawak = self.dam_id > -999 and self.breed.lower() == 'azawak'
            calf_boran = self.dam_id > -999 and self.breed.lower() == 'boran'
            calf_friesianxzebu = self.dam_id > -999 and self.breed.lower() == 'friesianxzebu'
            calf_friesian = self.dam_id > -999 and self.breed.lower() == 'friesian'
            dam = None
            if calf_mere or calf_azawak or calf_boran or calf_friesianxzebu or calf_friesian:
                for counter in range(0, len(cows)):
                    # Check which Cow is the mother of the current calf
                    if cows[counter].id == self.dam_id:
                        dam = cows[counter] 

            if not dam == None:
                print("Animal: " + str(self.id) + " dam: " + str(dam) + " dam id: " + str(self.dam_id) + " dam breed: " + str(self.breed) + " dam milk yield: " + str(dam.daily_milk_yield)) 

            if not dam == None:
                # The calf gets 66# of its dam's milk, Bengaly and al 1993 for Mere (Mali) - remove for Mexico
                milk_intake = self.param['milk_allowance_dam'] * dam.daily_milk_yield ##

                
            else:                
                milk_all_rate_old = self.interpolate(self.param['milk_allowance_age'], self.param['milk_allowance'], self.age) #kg per month
                milk_all_rate = self.interpolate(self.param['milk_allowance_age'], self.param['milk_allowance'], self.age + self.timer['age_step']) 
                milk_intake = mean([milk_all_rate_old, milk_all_rate]) * self.timer['month_step'] #kg per month
            
            # Milk intake expressed as the amount of dry matter.
            milk_dm_intake = milk_intake * self.param['milk_dm'] / 1000   ## (kg DM/month)
            # Metabolisable energy content of the milk is expressed on a dry weight basis
            self.input_milk_me = (milk_dm_intake * self.param['milk_me'])  ## (MJ/day)

            # Protein content of the milk is expressed as a percentage of the fresh weight of the milk.
            self.input_milk_ucp = (milk_intake * (self.param['milk_cp'] * 10)) ### here I assummme the calf's protein digestion is like in mongastrics and not as suggested above, (g uCP/day)
            self.input_milk_dm = milk_dm_intake  ##  (kg DM/day)
            
        elif self.age >= self.param['weaning_age']:
            # animals after weaning
            self.input_milk_me = 0      ## (MJ/day)
            self.input_milk_ucp = 0     ##  (g uCP/day)
            self.input_milk_dm = 0      ##  (kg DM/day)  

        if self.iteration == 1:
            self.input_conc_dm = diet['conc_quantity'] / 30.4  ## (kg/day) added to stop introduction of concentrate even when unwanted and to limit to supply
            daily_roughage_intake = 0.025 * self.bw            ## (kg DM/day)
            daily_pot_roughage_intake = 0   # can be removed after print statement below is removed

        else:
            me_intake_concentrate_daily = (feed['conc_me'] * diet['conc_quantity']) / 30.4             ## (MJ/day)
            ndf_intake_concentrate_daily = ((feed['conc_ndf'] * diet['conc_quantity']) / 1000) / 30.4  ## (kg NDF/day)

            me_content_roughage = feed['rough_me']           # (MJ/kg DM) reading the energy content of the roughage (weighted average of forage and pasture) 
            ndf_content_roughage = feed['rough_ndf'] / 1000  # (kg NDF/kg DM) reading the ndf content of the roughage (weighted average of forage and pasture)

            if me_content_roughage == 0 or ndf_content_roughage == 0:
                # prevent division by zero
                daily_pot_roughage_intake = 0
            else:
                daily_pot_roughage_intake = ((self.daily_pot_total_me() - me_intake_concentrate_daily) / me_content_roughage) \
                + (((0.0135 * self.bw) - ndf_intake_concentrate_daily) / ndf_content_roughage)

            print("Animal: " + str(self.id) + " Iteration: " + str(self.iteration) + " Total pot ME req: " + str(self.daily_pot_total_me()) + " Total actual ME req: " + str(self.daily_actual_total_me()) +
             " ME content rough: " + str(me_content_roughage) + " NDF content rough: " + str(ndf_content_roughage) + " BW: " + str(self.bw))
        
            # TODO: add comment about mean/avg
            daily_roughage_intake = (daily_pot_roughage_intake / 2) ## (kg DM/day), 2 is supposed to be part of the formula just above

        total_dmi_daily = diet['conc_quantity'] / 30.4 + daily_roughage_intake  ## (kg DM/day) this intake is total daily pot intake ## 30.4 added to express on daily as conc in read on monthly

        
        print("Animal: " + str(self.id) + " Iteration: " + str(self.iteration) + " daily_pot_roughage_intake: " + str(daily_pot_roughage_intake) +
           " VDMI: " + str(total_dmi_daily) + " Daily Input Conc Quantity: " + str(diet['conc_quantity']/30.4))

        daily_feed_roughage_available = diet['rough_quantity'] / 30.4    ## (kg/day)

        self.daily_potential_roughage = daily_roughage_intake
        self.input_rough_dm = min([daily_feed_roughage_available, daily_roughage_intake])  ## (kg DM/day)

        self.input_rough_cp = self.input_rough_dm * feed['rough_cp']  ## (g/day)
        self.input_rough_me = self.input_rough_dm * feed['rough_me']  ## (MJ/day)
        self.input_rough_ge = self.input_rough_dm * feed['rough_ge']  ## (MJ/day)

        self.input_conc_dm = diet['conc_quantity']/30.4   #### (kg/day) I uncommented above blocks as it increase the quantity of conc intake. Must clarify to have limits
        self.input_conc_cp = self.input_conc_dm * feed['conc_cp']   ## (g/day)
        self.input_conc_me = self.input_conc_dm * feed['conc_me']   ## (MJ/day)
        self.input_conc_ge = self.input_conc_dm * feed['conc_ge']   ## (MJ/day)

        # Calculate amount of protein in feed
        feed = self.protein_in_feed(feed)
        self.input_conc_ucp = feed['conc_ucp'] * self.input_conc_dm      ## (g uCP/kg DM)
        self.input_rough_ucp = feed['rough_ucp'] * self.input_rough_dm   ## (g uCP/kg DM)

        # set dm_offered in output table ('daily' value)
        self.dm_offered = (diet['rough_quantity']/30.4) + (diet['conc_quantity']/30.4)  ## (kg/day)

        #self.input_conc_dm = diet['conc_quantity'] ### converts feed qty available to daily. This is a 'daily' value

        # Total intake of dm, me and ucp all on daily basis?? need to check milk though
        self.input_dm = self.input_milk_dm + self.input_rough_dm + self.input_conc_dm      ## (kg DM/day)
        self.input_me = self.input_milk_me + self.input_rough_me + self.input_conc_me      ## (MJ/day)
        self.input_ucp = self.input_milk_ucp + self.input_rough_ucp + self.input_conc_ucp  ## (g uCP/day)
        self.input_ge = self.input_rough_ge + self.input_conc_ge                           ## (MJ/day) 
        self.monthly_dm_intake = self.input_dm * 30.4                                      ## (kg DM/month)
        
        # Intake of P and K        
        self.p_intake = (self.input_rough_dm * feed['rough_p'] + self.input_conc_dm * feed['conc_p'])/1000  ## (kg/day)
        self.k_intake = (self.input_rough_dm * feed['rough_k'] + self.input_conc_dm * feed['conc_k'])/1000  ## (kg/day)


    ## Energy and protein content of feed

    def daily_me_in_feed(self):

        me_req = self.daily_pot_total_me() ## added growth me as it should be in total req
        
        monthly_conc_dmi = self.diet['conc_quantity']  ## (kg/month) reading the total amount of concentrate available per month
        daily_conc_dmi = monthly_conc_dmi / 30.4       ## (kg/day)  expressing concentrate available on a daily basis

        me_intake_conc_daily = daily_conc_dmi * self.feed['conc_me']             ## (MJ/day) total intake of me from concentrate
        ndf_intake_conc_daily = ((daily_conc_dmi * self.feed['conc_ndf'])/1000)  ## (kg NDF/day) total intake of ndf from concentrate

        me_content_roughage = self.feed['rough_me']  ## (MJ/kg DM) reading the energy content of the roughage (weighted average of forage and pasture) 
        ndf_content_roughage = ((self.feed['rough_ndf'])/1000) #(kg NDF/kg DM) reading the ndf content of the roughage (weighted average of forage and pasture)

        if me_content_roughage == 0:
            # prevent division by zero
            me_daily_rough_dmi = 0
        else:
            me_daily_rough_dmi = (me_req - me_intake_conc_daily) / me_content_roughage ## (kg DM/day) amount of roughage dmi required to meet me requirements after concentrate considered

        ndf_daily_rough_dmi = ((0.0135*self.bw) - (ndf_intake_conc_daily) ) - (ndf_content_roughage) ## (kg DM/day) amount of roughage dmi required to meet ndf requirements after concentrate considered

        tot_dmi = daily_conc_dmi + mean([me_daily_rough_dmi, ndf_daily_rough_dmi]) ## (kg DM/day) total daily intake of feed (concentrate plus roughage)
        
        if tot_dmi == 0:
            # prevent division by zero
            daily_me_in_feed = 0
        else:
            daily_me_in_feed = ((daily_conc_dmi/tot_dmi) * self.feed['conc_me']) + ((mean([me_daily_rough_dmi, ndf_daily_rough_dmi])/ tot_dmi) * self.feed['rough_me'])  
            ## daily_me_in_feed (MJ/kg DM)

        return daily_me_in_feed


    def protein_in_feed(self, feed):
        ## for protein_in_feed
        # i want to change forage qlity name to fodder qlity in input file too

        udcp_conc = feed["conc_udcp"] * feed['conc_cp']       ## (g udcp/kg DM)
        udcp_rough = 0.3 * feed['rough_cp']    ## (g udcp/kg DM)

        feed['rough_ucp'] = (feed["rough_me"] * 10.1) + udcp_rough   ## (g uCP/kg DM)
        feed['conc_ucp'] = (feed["conc_me"] * 10.1) + udcp_conc      ## (g uCP/kg DM)

        return feed


    ## Nutrient excretion
    def manure(self, feed):

        # TODO Ben - make functional?
        self.protein_in_feed(feed)

        ucp_tot = (self.input_rough_dm * feed['rough_ucp']) + (self.input_conc_dm * feed['conc_ucp'])     ## (g uCP/day)
        
        """Manure dry matter , N, P, and K production (kg)."""
        self.faec_dm = ((self.input_rough_dm * (1 - (feed['rough_dmd'] / 1000))) + (self.input_conc_dm * (1 - (feed['conc_dmd'] / 1000)))) * 30.4 ## self.faec_dm (kg DM/month)
        self.faec_n = (((0.15 * (ucp_tot/6.25)) + (2.2 * self.input_dm))/1000) * 30.4  ## (kg/month), replaced self.input_dm for intake, convert ucp to nitrogen // changed to 6.25 as 2.1 not valid here                                            
        self.faec_p = ((self.p_intake) + (0.00001 * self.bw) - ((self.p_intake) * 0.5)) * 30.4    ## (kg/month) source Efde, 1996 page 131, 0.00001 is the min endogenous P (fraction of BW)
        self.faec_k = (self.k_intake * 0.024375) * 30.4   ## (kg/month) source Efde (dis WUR), 1996 page 133-4 Table 9.5. of 97.5% K exceted, 2.5% is excreted via faeces

    def urine(self, feed):
        self.protein_in_feed(feed)

        ucp_tot = (self.input_rough_dm * feed['rough_ucp']) + (self.input_conc_dm * feed['conc_ucp'])     ## (g uCP/day)
        daily_change_in_bw = self.daily_change_in_bw()  ## (kg/day)

        if self.sex == 0:
            # males
            if daily_change_in_bw < 0:
                n_weight_loss = (3.26/100) * abs(daily_change_in_bw)  ## (g N/day)
            else:
                n_weight_loss = 0  
            self.urinary_n = max(0.01, ((((ucp_tot / 6.25) + n_weight_loss)/1000) - ((self.faec_n/30.4) + ((0.018 * self.bw**0.75)/1000) \
                                        + ((self.daily_growth_ucp())/6.25)/1000))) * 30.4   ## (kg/month)

            self.urinary_p = (self.bw * 2.0e-6) * 30.4             ## (kg/month)source Efde, 1996 page 130  (Phd dis WUR) 2 mg excretion per kg BW                          
            self.urinary_k = (self.k_intake * 0.950625) * 30.4     ## (kg/month) source Efde (dis WUR), 1996 page 133-4 Table 9.5. 
                           
        else:
            # females
            if daily_change_in_bw < 0:
                n_weight_loss = (3.26/100) * abs(daily_change_in_bw)  ## (g N/day)
            else:
                n_weight_loss = 0        
            self.urinary_n = max(0.01, ((((ucp_tot / 6.25) + n_weight_loss)/1000) - ((self.faec_n/30.4) + (0.018 * self.bw**0.75))/1000) \
             + ((self.daily_lact_ucp() + self.daily_growth_ucp() + self.daily_conception_ucp())/6.25)/1000) * 30.4  ## (kg/month)
            self.urinary_k = (self.k_intake * 0.950625) * 30.4         ## (kg/month) source Efde, 1996 page 133-4 Table 9.5
            self.urinary_p = (self.bw * 2.0e-6)  * 30.4                ## (kg/month) source Efde, 1996 page 130       
                

    def mortality(self, deterministic=None):
        # random mortality; depends on chance and the mortality rate at a given age
        annual_rate = self.interpolate(self.param['mort_rate_age'], self.param['mort_rate'], self.age)
        annual_rate = min(annual_rate, 1)
        self.proba_death = 1 - (1 - annual_rate)**(1 / 12)
        if deterministic:
            if self.proba_death == 1:
                self.death = 1
                print("DIED")
        else:
            self.rand_mort = random()  # Random chance of mortality
            if self.rand_mort <= self.proba_death:
                self.death = 1
                print("DIED")


    def cow_is_dead(self, month=None, dead_animals=None):
        # house keeping for when the animal dies       
        self.died_in_month = month
        dead_animals.append(copy(self))
        keep_values = ['id', 'breed', 'sex', 'death', 'replaced', 'born_in_month', 'died_in_month', 'GHG', 'output_rows', 'param']
        for key in vars(self):
            if key in keep_values:
                setattr(self, key, getattr(self, key))
            else:
                setattr(self, key, 0)
            if key == 'death':
                val = getattr(self, key)
                val += 1
                setattr(self, key, val)
        # Set the emission factor to zero    
        self.GHG.EF = 0

    
    def cow_is_replaced(self, month=None, sold_animals=None):
        # house keeping for when animal is replaced    
        self.replaced_in_month = month
        sold_animals.append(copy(self))
        keep_values = ['id', 'breed', 'sex', 'death', 'replaced', 'born_in_month', 'replaced_in_month', 'GHG', 'output_rows', 'param']
        for key in vars(self):
            if key in keep_values:
                setattr(self, key, getattr(self, key))
            else:
                setattr(self, key, 0)
            if key == 'replaced':
                val = getattr(self, key)
                val += 1
                setattr(self, key, val)
        # Set the emission factor to zero    
        self.GHG.EF = 0

    def update_states(self):

        self.last_iteration_bw = self.bw
        self.cum_dm += self.input_dm * 30.4            ## (kg DM upto current time ste) cumulative dm intake
        self.cum_me += self.input_me * 30.4            ## (MJ upto current time ste) cumulative me intake
        self.cum_ucp += self.input_ucp * 30.4          ## (g uCP upto current time step) cumulative ucp intake


        self.need_energy_walking = self.daily_activity_me() * 30.4
        self.need_gest_me = self.daily_conception_me() * 30.4
        self.need_gest_ucp = self.daily_conception_ucp() * 30.4
        self.need_growth_me = self.daily_actual_growth_me() * 30.4
        self.need_growth_ucp = self.daily_growth_ucp() * 30.4
        self.need_lact_me = self.daily_actual_lact_me() * 30.4              # uses potential milk intake
        self.need_lact_ucp = self.daily_lact_ucp() * 30.4            # uses potential milk intake
        self.need_maint_me = self.daily_maint_me() * 30.4
        self.need_maint_ucp = self.daily_maint_ucp() * 30.4
        
        age_step = self.timer['age_step']
        self.bw += self.change_in_bw
        self.age += age_step            

        # if the animal is below it's minimum body weight for its age, it dies
        # TODO: Christian -- check: what are the correct coditions for animal death?
        
        weight_min = self.interpolate(self.param['weight_min_age'], self.param['weight_min'], self.age)
        if self.age> age_step*2 and self.bw < weight_min:
            self.death = 1

        if self.sex == 1:
            if self.gestating:
                self.preg_ind += age_step
                self.proba_conception = 0
                self.rand_conception = 0
                self.weeks_in_gestation += 4

            if self.lactating:
                print("UPDATING STATES " + str(self.sex) + " " + str(self.lactating) + " " + str(self.lact_ind))
                self.lact_ind += age_step

            if self.calv_ind > 0:
                self.calv_ind += age_step
                if self.calv_ind >= self.param['lac_len']:
                    print("animal " + str(self.id) + " calling end_lactation because calv_ind >= lac_len;  calv_ind = " + str(self.calv_ind) + " lac_len = " + str(self.param['lac_len']))
                    self.end_lactation()    


    def output_columns(self):
        # these are the columns that will be produced in the output file (in the order specified)
        return [
            'month',
            'id',
            'breed',
            'dam_id',
            'sex',
            'age',
            'bw',
            'change_in_bw',
            'death',
            'replaced',
            'died_in_month',
            'replaced_in_month',
            'age_first_calving',
            'age_first_conception',
            'age_last_calving',
            'preg_ind',
            'calv_ind',
            'lact_ind',
            'daily_milk_yield', 
            'monthly_milk_yield',
            'cum_milk_yield',
            'cum_day_open',
            'dm_offered',
            'monthly_dm_intake',
            'cum_dm',
            'cum_me',
            'cum_ucp',
            'dry',
            'enteric_CH4',
            'ext_for_CP',
            'faec_dm',
            'faec_n',
            'faec_k',
            'faec_p',
            'urinary_n',
            'urinary_p',
            'urinary_k',
            'feed_deficit1',
            'feed_deficit2',
            'feed_deficit3',
            'frac_ext_for',
            'input_conc_cp',
            'input_conc_dm',
            'input_conc_ge',
            'input_conc_me',
            'input_conc_ucp',
            'input_dmd',
            'input_milk_dm',
            'input_milk_me',
            'input_milk_ucp',
            'input_rough_cp',
            'input_rough_dm',
            'input_rough_ge',
            'input_rough_me',
            'input_rough_ucp',
            'lact_count',
            'lact_ind',
            'nb_calves',
            'need_energy_walking',
            'need_gest_me',
            'need_gest_ucp',
            'need_growth_me',
            'need_growth_ucp',
            'need_lact_me',
            'need_lact_ucp',
            'need_maint_me',
            'need_maint_ucp',
            # removed for now -- not referenced anywhere
            #'need_pot_growth_me',
            #'need_pot_growth_ucp',
            'preg_ind',
            'proba_conception',
            'proba_death',
            'progenitor',
            'rand_conception',
            'rand_mort',
            'repr_stat',
            
        ]


    




if __name__ == '__main__':
    pass






# def float_compare(self, a, b):
#     if abs(a-b) < 0.00000001:
#         return 0
#     if a < b:
#         return -1
#     else:
#         return 1
