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

class CattleAfrc(object):
    def __init__(self, simulation=None, cow_data=None, afrc=None, param=None):

        self.simulation = simulation
        self.timer = simulation.timer

        self.output_rows = []

        self.id = None
        self.sex = 0
        self.breed = None
        self.dam_id = None
        self.age = None
        self.bw = None
        self.calf = None    # a cattle object (if a female with calf)

        if cow_data:
            # if data specified, read those attributes
            self.id = cow_data.get('id', None)
            self.sex = cow_data.get('sex', None)
            self.breed = cow_data.get('breed', None)
            self.dam_id = cow_data.get('damid', None)
            self.age = cow_data.get('age', None)
            self.bw = cow_data.get('bw', None)

            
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
        self.need_basal_maint = 0
        self.need_energy_walking = 0
        # Metabolisable protein requirement
        self.need_pot_growth_mp = 0
        self.need_maint_mp = 0
        self.need_growth_mp = 0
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
        self.input_cp = 0
        self.input_me = 0
        self.input_mp = 0
        # Milk input
        self.input_milk_dm = 0
        self.input_milk_me = 0
        self.input_milk_mp = 0
        # Concentrate input
        self.input_conc_dm = 0
        self.input_conc_cp = 0
        self.input_conc_me = 0
        self.input_conc_mp = 0
        # Forage input
        self.input_rough_dm = 0
        self.input_rough_cp = 0
        self.input_rough_me = 0
        self.input_rough_mp = 0
        # Cumulative dry matter and metabolisable energy intake and amount of dry matter offered.            
        self.cum_dm = 0
        self.cum_me = 0
        self.cum_mp = 0
        self.dm_offered = 0
        # Dictionaries with afrc and auxiliary parameters        
        self.afrc = afrc
        self.param = param        

        self.frac_ext_for = 0
        self.ext_for_CP = 0

        # female-specific parameters
        if self.sex == 1:

            self.gestating = False
            self.lactating = False
            self.preg_ind = 0.0
            self.calv_ind = 0.0    
            self.lact_ind = 0.0

            if cow_data:
                # If the new animal is not a new-born calf, its attributes are read from input data.                        
                self.gestating = cow_data.get('gestating', False)
                self.lactating = cow_data.get('lactating', False)

                self.preg_ind = float(cow_data.get('pregind', 0.0))
                self.calv_ind = float(cow_data.get('calvind', 0.0))      
                self.lact_ind = float(cow_data.get('lactind', 0.0))
                
            # These attributes are set to a default value of zero.
            self.dry = False
            self.progenitor = 0
            self.repr_stat = 0
            
            # Metabolisable energy requirement           
            self.need_gest_me = 0
            self.need_lact_me = 0
            # Metabolisable protein requirement
            self.need_gest_mp = 0
            self.need_lact_mp = 0
            # Milk yield, conception and calving
            self.milk_yield = 0
            self.nb_calves = 0
            self.lact_count = 0
            self.cum_milk_yield = 0
            self.cum_day_milk = 0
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

        if self.death < 2 and self.replaced < 2:
            # Calculate probability of death due to natural causes
            self.mortality(deterministic=herd.deterministic)
        
        # If the cow survives random mortality we continue with the rest of the calculations
        if self.death == 0 and self.replaced == 0:

            self.parameters(feed)
            
            # Do all the stuff that needs to be done for every cow in the herd
            # Potential growth of the animal
            self.potential_growth()

            # Condition index of the animal
            self.condition_index()

            # Potential intake of feed
            self.potential_intake(cows=herd.cattle, diet=diet, feed=feed)

            # Female actions
            self.female_actions(herd=herd)

            # Energy expenditure on walking
            self.energy_walking()

            # Calculate nutrient requirements
            self.nutrient_requirements()

            # Actual feed intake
            self.actual_intake(feed)

            # Manure production
            self.manure(feed)

            # Check requirements against actual feed intake
            self.balance_check()

            # Urine production
            self.urine()
            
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



    def balance_check(self):
        balance_pot_me = self.input_me / self.need_pot_growth_me
        balance_pot_mp = self.input_mp / self.need_pot_growth_mp

        if balance_pot_me < 1 or balance_pot_mp < 1:
            balance_act_me = None
            balance_act_mp = None
            
            # To determine whether we should use little_growth or weight_loss at this point
        	# we need to recalculate maintenance requirement based on the current body weight and
	        # see whether the animal has consumed an excess or shortage of energy and/or protein.
            self.average_bw = self.bw
            self.nutrient_requirements()
            if self.sex == 1:
                balance_act_me = self.input_me / (self.need_maint_me + self.need_lact_me + self.need_gest_me)
                balance_act_mp = self.input_mp / (self.need_maint_mp + self.need_lact_mp + self.need_gest_mp)
            elif self.sex == 0:
                balance_act_me = self.input_me / self.need_maint_me
                balance_act_mp = self.input_mp / self.need_maint_mp
            if balance_act_me >= 1 and balance_act_mp >= 1:
                self.little_growth()
            elif balance_act_me < 1 or balance_act_mp < 1:
                self.weight_loss()

        self.need_basal_maint = 0  # basal maintenance set to 0

    def cow_is_dead(self, month=None, dead_animals=None):        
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
    
    def energy_walking(self):  # TODO: check the calculation of the energy expenditure on walking
        """Energy expenditure on walking."""
        self.need_energy_walking = self.param['energy_walking'] / 1000
    
    def condition_index(self):
        """Function that calculates the condition of the animal relative to the maximum body weight
        at the given age."""
        weight_max = self.interpolate(self.param['weight_max_age'], self.param['weight_max'], self.age)
        weight_min = self.interpolate(self.param['weight_min_age'], self.param['weight_min'], self.age)
        self.cond_index = min([1, (self.bw - weight_min) / (weight_max - weight_min)])
        # This is a quick hack to ensure that the condition index does not become negative.
        if self.cond_index < 0:
            self.cond_index = 0 
    
    def manure(self, feed):
        """Manure dry matter , N, P, and K production (kg)."""
        self.faec_dm = (self.input_rough_dm * (1 - feed['rough_dmd'] / 1000)) + (self.input_conc_dm * (1 - feed['conc_dmd'] / 1000))
        faecal_n_forages = \
            0.1 * feed['rough_udprot'] / 6.25 + \
            feed['rough_adin'] / 1000 * self.input_rough_dm + \
            0.25 * feed['rough_mcprot'] / 6.25 + \
            0.15 * feed['rough_dmtprot'] / 6.25
        faecal_n_concentrate = \
            0.1 * feed['conc_udprot'] / 6.25 + \
            feed['conc_adin'] / 1000 * self.input_conc_dm + \
            0.25 * feed['conc_mcprot'] / 6.25 + \
            0.15 * feed['conc_dmtprot'] / 6.25
        self.faec_n = faecal_n_forages + faecal_n_concentrate                                                    
        self.faec_p = self.p_intake * 0.5            # source Efde, 1996 page 131
        self.faec_k = self.k_intake * 0.975 * 0.025  # source Efde, 1996 page 133-4 Table 9.5
    
    def mortality(self, deterministic=None):
        """Random mortality, depends on chance and the mortality rate at a given age."""
        annual_rate = self.interpolate(self.param['mort_rate_age'], self.param['mort_rate'], self.age)
        annual_rate = min(annual_rate, 1)
 
        self.proba_death = 1 - (1 - annual_rate)**(1 / 12)
        if deterministic:
            if self.proba_death == 1:
                self.death = 1
        else:
            self.rand_mort = random()  # Random chance of mortality
            if self.rand_mort <= self.proba_death:
                self.death = 1
    
    def potential_growth(self):
        weight_max = self.interpolate(self.param['weight_max_age'], self.param['weight_max'], self.age)
        weight_min = self.interpolate(self.param['weight_min_age'], self.param['weight_min'], self.age)
        compensatory_gain = self.interpolate(self.afrc['comp_qm'], self.afrc['comp_gr'], self.afrc['qm'])
        pot_weight_diff = weight_max - self.bw
        comp_gain = compensatory_gain * self.timer['month_step']
        potential_growth_per_animal = min([comp_gain, pot_weight_diff]) 
        self.change_in_bw = potential_growth_per_animal  # new potential weight
        self.min_bw_age_comb = weight_min
        self.average_bw = self.bw + 0.5 * self.change_in_bw  
    
    def protein_in_feed(self, feed):
        # mp for forages
        feed['rough_qdprot'] = feed['rough_a'] * self.input_rough_cp  # kg per month   <-Feed$forages$udprot
        feed['rough_sdprot'] = ((feed['rough_b'] * feed['rough_c']) / (feed['rough_c'] + self.afrc['r'])) * self.input_rough_cp    # kg per month  <-SDProt_forages
        feed['rough_erdp'] = 0.8 * feed['rough_qdprot'] + feed['rough_sdprot']  # kg per month
        feed['rough_mcprot'] = ((7 + 6 * (1 - exp(-0.35 * self.afrc['l']))) * feed['rough_fme'] * self.input_rough_dm) / 1000
        if feed['rough_mcprot'] > feed['rough_erdp']:
            feed['rough_mcprot'] = feed['rough_erdp']
        feed['rough_mtprot'] = 0.75 * feed['rough_mcprot']
        feed['rough_dmtprot'] = 0.85 * feed['rough_mtprot']
        feed['rough_udprot'] = self.input_rough_cp - (feed['rough_qdprot'] + feed['rough_sdprot']) #=UDProt_forages
        feed['rough_duprot'] = 0.9 * (feed['rough_udprot'] - 6.25 * (feed['rough_adin'] / 1000) * self.input_rough_dm)
        feed['rough_mprot'] = feed['rough_dmtprot'] + feed['rough_duprot']

        # mp for concentrates        
        feed['conc_qdprot'] = feed['conc_a'] * self.input_conc_cp
        feed['conc_sdprot'] = ((feed['conc_b'] * feed['conc_c']) / (feed['conc_c'] + self.afrc['r'])) * self.input_conc_cp
        feed['conc_erdp'] = 0.8 * feed['conc_qdprot'] + feed['conc_sdprot']
        feed['conc_mcprot'] = ((7 + 6 * (1 - exp(-0.35 * self.afrc['l']))) * feed['conc_fme'] * self.input_conc_dm) / 1000
        if feed['conc_mcprot'] > feed['conc_erdp']:
            feed['conc_mcprot'] = feed['conc_erdp']
        feed['conc_mtprot'] = 0.75 * feed['conc_mcprot']
        feed['conc_dmtprot'] = 0.85 * feed['conc_mtprot']
        feed['conc_udprot'] = self.input_conc_cp - (feed['conc_qdprot'] + feed['conc_sdprot'])
        feed['conc_duprot'] = 0.9 * (feed['conc_udprot'] - 6.25 * (feed['conc_adin'] / 1000) * self.input_conc_dm)
        feed['conc_mprot'] = feed['conc_dmtprot'] + feed['conc_duprot'] 
        
        return feed 

    def nutrient_requirements(self):
        """
        PROTEIN REQUIREMENTS
        MPR <- NPb/knb + NPd/knd + NPl/knl + NPc/knc + NPf/knf + NPg/kng %(g/d)
        Basal endogenous N(b),concepta(c),hair growth(d),accreted in gain(f),accreted or mobilized when lactating(g),
        secreted in milk(l), maintenance(m), Efficiencies (knx).

        The AFRC-calculations yield values in g/d, so the results are multiplied by
        y_len * month_step to convert them to g/month.
        """
        # For growing animals (to target potential growth) express weight gain in kg/day
        growing = (self.bw < self.param['bw_mature']) and (self.change_in_bw > 0)
        
        if growing:
            # Calculate nutrient requirements based on the potential growth of the animal.
            self.growth_requirements()
            self.need_pot_growth_me = self.afrc['cl'] * self.afrc['mmp']  # MJ/timestep
            self.need_pot_growth_mp = (self.afrc['mpm'] + self.afrc['mpf']) / 1000 * self.timer['y_len'] * self.timer['month_step']  # MJ/timestep both maintenance and growth
        else:            
            # Calculate nutrient requirements based on only maintenance requirements of the animal.
            self.maintenance_requirements()
            self.need_pot_growth_me = self.need_maint_me
            self.need_pot_growth_mp = self.need_maint_mp
    
    def growth_requirements(self):
        """
        Calculate the energy and protein requirements for growing animals.

        The AFRC-calculations yield values in g/d, so the results are multiplied by
        y_len * month_step to convert them to g/month.
        """
        # Energy requirements
        self.afrc['f'] = self.afrc['c1'] * (0.53 * (self.average_bw / 1.08)**0.67)          
        self.afrc['a'] = self.afrc['activity'] * self.average_bw + self.need_energy_walking * self.average_bw
        self.afrc['mm'] = (self.afrc['f'] + self.afrc['a']) / self.afrc['km']
        self.afrc['em'] = self.afrc['mm'] * self.afrc['km']
        self.afrc['evg'] = (self.afrc['c2'] * (4.1 + 0.0332 * self.average_bw - 0.000009 * self.average_bw**2)) / \
            (1 - self.afrc['c3'] * 0.1475 * 0.5 * self.change_in_bw / self.timer['t_factor'])
        self.afrc['eg'] = self.afrc['c4'] * 0.5 * self.change_in_bw / self.timer['t_factor'] * self.afrc['evg']
        self.afrc['r'] = self.afrc['eg'] / self.afrc['em']
        self.afrc['mmp'] = ((self.afrc['em'] / self.afrc['kz']) *
                            log(self.afrc['b'] / (self.afrc['b'] - self.afrc['r'] - 1))) * \
                            self.timer['y_len'] * self.timer['month_step']
        self.afrc['l'] = 2     # for growing animals
        self.afrc['cl'] = 1 - 0.018 * (self.afrc['l'] - 1)  # l is multiple of ME maintenance req$
        self.need_maint_me = self.afrc['cl'] * self.afrc['mm'] * self.timer['y_len'] * self.timer['month_step']
        self.need_growth_me = self.afrc['cl'] * self.afrc['mmp'] - self.need_maint_me
        
        # Protein requirements 
        self.afrc['mpm'] = 2.30 * self.average_bw**0.75
        self.afrc['mpf'] = self.afrc['c6'] * (168.07 - 0.16869 * self.average_bw + 0.00016338 * self.average_bw**2) * \
            (1.12 - 0.1223 * 0.5 *  self.change_in_bw / self.timer['t_factor']) * 1.695 * 0.5 * self.change_in_bw / self.timer['t_factor']  # Growth requirements, knf<- 0.59
        self.need_maint_mp = self.afrc['mpm'] / 1000 * self.timer['y_len'] * self.timer['month_step']
        self.need_growth_mp = self.afrc['mpf'] / 1000 * self.timer['y_len'] * self.timer['month_step']
    


        # copied from derived classes
        self.needs_energy = self.need_maint_me + self.need_growth_me
        self.needs_protein = self.need_maint_mp + self.need_growth_mp
    
        # additional growth requirements for females
        if self.sex == 1:
            self.needs_energy += self.need_lact_me + self.need_gest_me
            self.needs_protein += self.need_lact_mp + self.need_gest_mp
        

    def maintenance_requirements(self):
        """
        Calculate the energy and protein requirements for non-growing animals (i.e. maintenance only).

        The AFRC-calculations yield values in g/d, so the results are multiplied by
        y_len * month_step to convert them to g/month.
        """
        # Energy requirements
        self.afrc['f'] = self.afrc['c1'] * (0.53 * (self.average_bw / 1.08)**0.67) # f (MJ/d) is fasting metabolism and a is activity allowance (MJ/d)
        self.afrc['a'] = self.afrc['activity'] * self.average_bw + self.need_energy_walking * self.average_bw  # for dairy cattle
        self.afrc['mm'] = (self.afrc['f'] + self.afrc['a']) / self.afrc['km']  # MJ/day
        self.afrc['l'] = 1                                 # animals fed at maintenance
        self.afrc['cl'] = 1 - 0.018 * (self.afrc['l'] - 1) # l is multiple of ME maintenance req$
        self.need_maint_me = self.afrc['cl'] * (self.afrc['mm'] * self.timer['y_len'] * self.timer['month_step']) # register only maintenance
        self.need_basal_maint = self.afrc['mm']
                
        # Protein requirements         
        self.afrc['mpm'] = 2.30 * (self.average_bw**0.75)  # knm<- 1 --> mpm<-MPb+MPd; (basal + hair);                
        self.need_maint_mp = self.afrc['mpm'] / 1000 * self.timer['y_len'] * self.timer['month_step']       # only maintenance
    

        # copied from derived classes
        self.needs_energy = self.need_maint_me
        self.needs_protein = self.need_maint_mp

        # additional maintenance requirements for females
        if self.sex == 1:
            self.needs_energy += self.need_lact_me + self.need_gest_me
            self.needs_protein += self.need_lact_mp + self.need_gest_mp


    def parameters(self, feed):
        """
        Specify a number of parameters and afrc-related variables. This method will be extended
        in the classes distinguishing between cows and bulls.
        """
        # TODO: most of the parameters here do not vary during the simulation and need to be set only once. Move to constructor?
        # Condition index
        self.param['cond_in'] = array([0, 0.3, 1]) 
        self.param['cond_factor'] = array([0, 1, 1])
        
        # ---------------------------AFRC_initialisation----------------------------
        self.afrc['l']  = 1                                                 # Animals fed at maintenance and L=2; for growing animals
        self.afrc['cl'] = 1 + 0.018 * (self.afrc['l'] - 1)                       # L is multiple of ME maintenance req$ 
        self.afrc['r'] = -0.024 + 0.179 * (1 - exp(-0.278 * self.afrc['l']))  # Outflow rate determined by level of feeding

        # Parameter for calibration
        self.afrc['evlo'] = 19   # MJ / kg  afrc page 31                                                                       
        self.afrc['mpg'] = 138   # g / kg   afrc page 40 
        
        # Degree of maturity as defined in afrc documentation TODO: these parameters should be 
        if self.param['maturing_stage'] == 1:      # early maturing    (e.g. Mashona)
            self.afrc['c2'] = 1.30
            self.afrc['c6'] = 0.8  
        elif self.param['maturing_stage'] == 2:    # mid maturing      (e.g. Africander)
            self.afrc['c2'] = 1.15
            self.afrc['c6'] = 0.9      
        elif self.param['maturing_stage'] == 3:    # late maturing     (e.g. Friesian)
            self.afrc['c2'] = 1.30
            self.afrc['c6'] = 0.8
        
        # TODO: These parameters are feed related and depend on the feed composition
        if feed['rough_me'] > 0 and feed['rough_ge'] > 0:
            self.afrc['qm'] = feed['rough_me'] / feed['rough_ge']          # Metabolisability of GE, dig$ and GE data (Ketelaars and Tolkamp (1992) eq. to predict qm
        else:
            self.afrc['qm'] = 0.2  # <-- lowest value currently defined in the input-data
        
        self.afrc['km'] = 0.35 * self.afrc['qm'] + 0.503                      # Efficiency for maintenance
        self.afrc['kf'] = 0.78 * self.afrc['qm'] + 0.006                      # Growing ruminants
        self.afrc['kz'] = self.afrc['km'] * log(self.afrc['km'] / self.afrc['kf'])
        self.afrc['b'] = self.afrc['km'] / (self.afrc['km'] - self.afrc['kf'])
        


        # copied from derived classes

        
        if self.sex == 0:
            self.param['bw_mature'] = max(self.param['weight_max'])
            self.param['coef_intake'] = 1
            
            self.afrc['c1'] = 1.15  
            self.afrc['c3'] = 1.0 
            self.afrc['c4'] = 1.15  # C6<-1$2; C2<-0$7      # parameters from afrc, 1993
            self.afrc['activity'] = 0.00696
        else:
            self.param['bw_mature'] = max(self.param['weight_max'])
            # Modifier for feed intake, depending on lactation phase
            self.param['coef_intake'] = self.interpolate(self.param['milk_fat_lp'], self.param['int_lact'], self.lact_ind)

            # Set the values of parameters that are specific to cows
            # Pregnancy (year)
            self.param['pregn'] = self.param['pregn_length'] / self.timer['y_len']
            # Lactation lenght (year)
            self.param['lac_len'] = self.param['max_length'] * self.timer['month_step']
            # Lactation without dry period
            self.param['wo_dry_period'] = self.param['pregn'] - 2 * self.timer['month_step']

            # ---------------------------AFRC_initialisation----------------------------
            self.afrc['kl'] = 0.35 * self.afrc['qm'] + 0.420  # Efficiency for lactation
            self.afrc['kc'] = 0.133                      # Efficiency for growth of concepta
            self.afrc['kg'] = 0.95 * self.afrc['kl']  # growing lactating ruminants                                          NOT USED
            self.afrc['kt'] = 0.84                    # Efficiency for utilisation of mobilised body tissue for lactation    NOT USED
                    
            # Parameters values for cows
            self.afrc['c1'] = 1.0   
            self.afrc['c3'] = 1.0 
            self.afrc['c4'] = 1.10
            self.afrc['activity'] = 0.00917






    """
    Potential and actual intake of feed
    """
    def potential_intake(self, cows, diet, feed):
        """
        Calculate the potential intake of feed (milk, roughage and concentrate) as a function
        of age, body weight and lactation phase.
        """
        if self.age < self.param['weaning_age']:            
            calf_mere = self.dam_id > -999 and self.breed == 'mere'
            calf_azawak = self.dam_id > -999 and self.breed == 'azawak'
            dam = None
            if calf_mere or calf_azawak:
                for counter in range(0, len(cows)):
                    # Check which Cow is the mother of the current calf
                    if cows[counter].id == self.dam_id:
                        dam = cows[counter]            
            if not dam == None:
                # The calf gets 66# of its dam's milk, Bengaly and al 1993 for Mere (Mali) - remove for Mexico
                milk_intake = self.param['milk_allowance_dam'] * dam.milk_yield
            else:                
                milk_all_rate_old = self.interpolate(self.param['milk_allowance_age'], self.param['milk_allowance'], self.age) #kg per month
                milk_all_rate = self.interpolate(self.param['milk_allowance_age'], self.param['milk_allowance'], self.age + self.timer['age_step']) 
                milk_intake = mean([milk_all_rate_old, milk_all_rate]) * self.timer['month_step'] #kg per timestep
            
            # Milk intake expressed as the amount of dry matter.
            milk_dm_intake = milk_intake * self.param['milk_dm'] / 1000
            # Metabolisable energy content of the milk is expressed on a dry weight basis
            self.input_milk_me = milk_dm_intake * self.param['milk_me']
            # Protein content of the milk is expressed as a percentage of the fresh weight of the milk.
            self.input_milk_mp = milk_intake * self.param['milk_cp'] / 100 
            self.input_milk_dm = milk_dm_intake
            
        elif self.age >= self.param['weaning_age']:
            # animals after weaning
            self.input_milk_me = 0
            self.input_milk_mp = 0
            self.input_milk_dm = 0             
        
        # Intake of roughage according to Conrad (1964) J. Dairy Sci. 47: 54-60
        roughage_intake = (0.0107 * self.bw / (1 - feed['rough_dmd'] / 1000)) * self.timer['t_factor'] * self.param['coef_intake'] # TODO: coef_intake is only relevant for cows.
  
        feed_available = diet['rough_quantity']
        self.dm_offered = feed_available #* feed['rough_dm'] / 1000
        # Roughage intake
        self.input_rough_dm = min([self.dm_offered, roughage_intake])
        self.input_rough_cp = self.input_rough_dm * feed['rough_cp'] / 1000
        self.input_rough_me = self.input_rough_dm * feed['rough_me']
        self.input_rough_ge = self.input_rough_dm * feed['rough_ge']

        # If the amount of concentrates on offer exceeds the set maximum fraction of total DM
        # intake the intake of concentrates is reduced.
        concentrate_available = diet['conc_quantity']
        if self.input_rough_dm > 0:
            conc_in_feed = concentrate_available / (self.input_rough_dm + concentrate_available) 
        else:
            conc_in_feed = float('Inf')
        if conc_in_feed > self.param['max_conc']:
            self.input_conc_dm = self.input_rough_dm / (1 / self.param['max_conc'] - 1)
        else:
            self.input_conc_dm = diet['conc_quantity']
        self.input_conc_cp = self.input_conc_dm * feed['conc_cp'] / 1000
        self.input_conc_me = self.input_conc_dm * feed['conc_me']
        self.input_conc_ge = self.input_conc_dm * feed['conc_ge']

        # Calculate amount of protein in feed
        feed = self.protein_in_feed(feed)
        self.input_conc_mp = feed['conc_mprot']
        self.input_rough_mp = feed['rough_mprot']

        # Weighted average of the dry matter digestibility of the consumed feed.
        if (self.input_rough_dm + self.input_conc_dm) > 0:
            self.input_dmd = (feed['rough_dmd'] * self.input_rough_dm + feed['conc_dmd'] * self.input_conc_dm) / (self.input_rough_dm + self.input_conc_dm)
        else:
            self.input_dmd = 0
        # Total intake of dm, me and mp
        self.input_dm = self.input_milk_dm + self.input_rough_dm + self.input_conc_dm
        self.input_me = self.input_milk_me + self.input_rough_me + self.input_conc_me
        self.input_ge = self.input_rough_ge + self.input_conc_ge
        self.input_mp = self.input_milk_mp + self.input_rough_mp + self.input_conc_mp
        # Intake of P and K
        self.p_intake = self.input_rough_dm * feed['rough_p'] + self.input_conc_dm * feed['conc_p']
        self.k_intake = self.input_rough_dm * feed['rough_k'] + self.input_conc_dm * feed['conc_k']
    
    def actual_intake(self, feed):
        """
        If the potential feed intake exceeds nutrient requirements, the intake is limited to
        meet the demands. Milk and concentrates are consumed preferentially over roughage, but
        the amount of concentrates is limited to a fraction of the total dry matter intake
        to avoid rumen acidosis.
        """
        self.afrc['l'] = 2
        self.afrc['r'] = -0.024 + 0.179 * (1 - exp(-0.278 * self.afrc['l']))   #L2 is for growing animals!
        
        # ------------------actual intake--------------------------------
        if self.input_me > self.need_pot_growth_me:
            self.input_me = self.need_pot_growth_me     # me supply
            if self.age < self.param['weaning_age']:                
                # milk
                if self.input_milk_me > self.need_pot_growth_me:
                    self.input_milk_me = self.need_pot_growth_me # =Milk_ME;
                    self.input_milk_dm = self.input_milk_me / self.param['milk_me']
                    self.input_milk_mp = (self.input_milk_dm * 1000 / self.param['milk_dm']) * self.param['milk_cp']  #=Mprot_milk;
            else:
                self.input_milk_me = 0      # =Milk_ME;
                self.input_milk_dm = 0
                self.input_milk_mp = 0      # =Mprot_milk;
            
            me_left = self.need_pot_growth_me - self.input_milk_me      # amount of me that still needs to be consumed after milk intake
            frac_for = (1 - self.param['max_conc']) / 0.5
            frac_conc = self.param['max_conc'] / 0.5                          # concentrate intake is limited to avoid rumen acidosis
            dry_matter_intake = me_left / mean([feed['rough_me'] * frac_for, feed['conc_me'] * frac_conc])
            
            # concentrate
            self.input_conc_me = max([0, min([self.input_conc_me, self.param['max_conc'] * dry_matter_intake * feed['conc_me']])])    #MJ per month
            if self.input_conc_dm > 0:
                self.input_conc_dm = self.input_conc_me / feed['conc_me']
                self.input_conc_ge = self.input_conc_dm * feed['conc_ge']
                self.input_conc_cp = self.input_conc_dm * feed['conc_cp'] / 1000
            else:
                self.input_conc_dm = 0
                self.input_conc_cp = 0

            # forages
            self.input_rough_me = max([0, me_left - self.input_conc_me])
            if feed['rough_me'] > 0:
                self.input_rough_dm = self.input_rough_me / feed['rough_me']               #kg dm per month   <-cows(32)
                self.input_rough_ge = self.input_rough_dm * feed['rough_ge']
                self.input_rough_cp = self.input_rough_dm * feed['rough_cp'] / 1000      #=CP_input_forages;
            else:
                self.input_rough_dm = 0
                self.input_rough_cp = 0 
            
            # Calculate amount of protein in feed
            feed = self.protein_in_feed(feed)
            self.input_conc_mp = feed['conc_mprot']
            self.input_rough_mp = feed['rough_mprot']
            
            # Weighted average of the dry matter digestibility of the consumed feed.
            self.input_dmd = (feed['rough_dmd'] * self.input_rough_dm + feed['conc_dmd'] * self.input_conc_dm) / (self.input_rough_dm + self.input_conc_dm)
            # Total intake of dm, me and mp
            self.input_dm = self.input_milk_dm + self.input_rough_dm + self.input_conc_dm
            self.input_me = self.input_milk_me + self.input_rough_me + self.input_conc_me
            self.input_ge = self.input_rough_ge + self.input_conc_ge
            self.input_mp = self.input_milk_mp + self.input_rough_mp + self.input_conc_mp
            # Intake of P and K
            self.p_intake = self.input_rough_dm * feed['rough_p'] + self.input_conc_dm * feed['conc_p']
            self.k_intake = self.input_rough_dm * feed['rough_k'] + self.input_conc_dm * feed['conc_k']

    def little_growth(self):
        growth_max = self.change_in_bw
        growth_min = 0
        self.change_in_bw = mean([growth_max, growth_min])

        finished = False
        attempt = 0
        while not finished and attempt <= 50:
            attempt += 1

            if self.age <= self.timer['month_step']:
                self.average_bw = self.param['calv_birth_weight']
            else:
                self.average_bw = self.bw + 0.5 * self.change_in_bw

            # Recalculate nutrient requirements based on new bodyweight
            self.growth_requirements()

            balance_energy = self.input_me / self.needs_energy
            balance_protein = self.input_mp / self.needs_protein

            tolerance_energy = self.simulation.tolerance * self.needs_energy
            tolerance_protein = self.simulation.tolerance * self.needs_protein

            if balance_energy <= balance_protein:
                finished = abs(self.input_me - self.needs_energy) <= tolerance_energy
                if not finished:
                    if self.needs_energy > self.input_me:
                        growth_max = self.change_in_bw
                        self.change_in_bw = mean([growth_min, self.change_in_bw])
                    else:
                        growth_min = self.change_in_bw
                        self.change_in_bw = mean([growth_max, growth_min])
            elif balance_protein < balance_energy:
                finished = abs(self.input_mp - self.needs_protein) <= tolerance_protein
                if not finished:
                    if self.needs_protein > self.input_mp:
                        growth_max = self.change_in_bw
                        self.change_in_bw = mean([growth_min, self.change_in_bw])
                    else:
                        growth_min = self.change_in_bw
                        self.change_in_bw = mean([growth_max, growth_min])



    def female_actions(self, herd):
        # Female-specific actions only
        if self.sex != 1:
            return

        # Pregnancies to term end in calving
        if self.preg_ind >= self.param['pregn_length'] / 365:
            self.calf = herd.calving(cow=self)
        
        # Calculate conception based on data (bw) of the last season
        self.conception(
            deterministic=herd.deterministic,
            deterministic_conception=herd.deterministic_conception)
        
        # Gestation
        self.gestation()

        # Lactation
        self.lactation(cows=herd.cattle)




    def urine(self):
        if self.sex == 0:
            # males
            ben = 0.35 * (self.bw**0.75) * self.timer['t_factor'] / 1000  # is a proportion of maintenance, expressed in g N/day
            if self.change_in_bw < 0:
                n_weight_loss = 138 / 1000 * abs(self.change_in_bw) / 6.25
            else:
                n_weight_loss = 0        
            self.urinary_n = max(0.01, ((self.input_rough_cp + self.input_conc_cp) / 6.25 + n_weight_loss) - self.faec_n - ben)
            self.urinary_k = self.k_intake * 0.975 * 0.975     # source Efde, 1996 page 133-4 Table 9.5
            self.urinary_p = self.bw * 2.0e-6                 # source Efde, 1996 page 130                 
        else:
            # females
            ben = 0.35 * (self.bw**0.75) * self.timer['t_factor'] / 1000  # is a proportion of maintenance, expressed in g N/day
            if self.change_in_bw < 0:
                n_weight_loss = 138 / 1000 * abs(self.change_in_bw) / 6.25
            else:
                n_weight_loss = 0        
            self.urinary_n = max(0.01, ((self.input_rough_cp + self.input_conc_cp) / 6.25 + n_weight_loss) -
                                self.faec_n - ben - (self.need_lact_mp / 6.25))
            self.urinary_k = self.k_intake * 0.975 * 0.975     # source Efde, 1996 page 133-4 Table 9.5
            self.urinary_p = self.bw * 2.0e-6                 # source Efde, 1996 page 130                 
    
    def weight_loss(self):

        if self.sex == 1:
            # female only
            # The maximum amount of body weight the animal can lose in kg per month before lactation stops        
            max_loss_lact = None
            if self.lactating:
                max_change = self.interpolate(self.param['max_bw_lost_lp'], self.param['max_bw_lost'], self.lact_ind)            
                max_loss_lact = max_change * self.timer['month_step'] 
        
        # The maximum amount of body weight that can be lost differs between male and female
        # animals and is calculated in the weight_loss method of the respective sub-classes.
        loss_min = 0
        loss_max = self.bw - self.min_bw_age_comb
        self.change_in_bw = mean([loss_max, loss_min])
        self.max_allowed_loss = (1 - self.simulation.tolerance) * loss_max

        # If the animal is already below the minimum growth curve before weight loss, it will die. This 
        # situation can occur when an animal is already close to the minimum body weight for its age and
        # continues to lose weight, while the minimum growth curve is still going up.
        if self.change_in_bw < 0:
            self.death = 1
            self.protein_supply_new = 0
            self.energy_supply_new = 0
                
        # The animal loses weight, so growth requirements are set to zero.
        self.need_growth_me = 0 
        self.need_growth_mp = 0
        # Recalculate average_bw and requirements (maintenance only).
        if self.age < self.timer['month_step']:
            self.average_bw = self.param['calv_birth_weight']
        else:
            self.average_bw = self.bw - 0.5 * self.change_in_bw
        self.maintenance_requirements() 

        finished = False
        attempt = 0                    
        
        while not finished and self.change_in_bw <= self.max_allowed_loss and attempt <= 50 and self.death == 0:            
            attempt += 1
            
            if self.age < self.timer['month_step']:
                self.average_bw = self.param['calv_birth_weight']
            else:
                self.average_bw = self.bw - 0.5 * self.change_in_bw
                
            # Calculation of mobilisation of energy and protein from weight loss
            energy_from_weight_loss = self.afrc['evlo'] * self.change_in_bw             #19 MJ/kg released due to weight loss
            self.energy_supply_new = self.input_me + energy_from_weight_loss
            protein_from_weight_loss = self.afrc['mpg'] / 1000 * self.change_in_bw         #g/kg bw loss kng <- 1$0 for cows bw loss NPg <- mpg
            self.protein_supply_new = self.input_mp + protein_from_weight_loss
            
            # Recalculate energy and protein requirements based on new body weight.
            self.maintenance_requirements()
            # New treshold values to determine accuracy of result
            tolerance_energy = self.simulation.tolerance * self.needs_energy
            tolerance_protein = self.simulation.tolerance * self.needs_protein
            
            # Calculate balance between the input of energy and protein and the requirement of both.
            balance_energy = self.input_me / self.needs_energy
            balance_protein = self.input_mp / self.needs_protein
            
            # The most limiting resource determines when the body weight loop will be broken
            if balance_energy <= balance_protein:
                finished = abs(self.energy_supply_new - self.needs_energy) <= tolerance_energy
                if not finished:
                    if self.needs_energy > self.energy_supply_new: 
                        loss_min = self.change_in_bw
                        self.change_in_bw = mean([loss_min, loss_max])
                    else:
                        loss_max = self.change_in_bw
                        self.change_in_bw = mean([loss_max, loss_min])                  
            elif balance_protein < balance_energy:
                finished = abs(self.protein_supply_new - self.needs_protein) <= tolerance_protein
                if not finished:
                    if self.needs_protein > self.protein_supply_new:
                        loss_min = self.change_in_bw
                        self.change_in_bw = mean([loss_min, loss_max])
                    else:
                        loss_max = self.change_in_bw
                        self.change_in_bw = mean([loss_max, loss_min])
                
        # Auxiliary variable that is needed later on.
        self.lost_weight = self.change_in_bw 
        
        # The change in body weight is equal to the loss after the while-loop was exited
        self.change_in_bw *= -1
        
        # New input of protein and energy after weight loss
        self.input_me = self.energy_supply_new
        self.input_mp = self.protein_supply_new
        
        # Cow has lost weight, so it is underfed.
        self.feed_deficit1 += 1        
        


        # copied from derived class
        if self.sex == 0:
            # males
            # If weight loss exceeds the threshold value, the animal dies.
            if self.lost_weight >= self.max_allowed_loss and self.death == 0:
                self.death = 1
        else:
            # females
            if self.death == 0:        
                if self.lost_weight < self.max_allowed_loss:
                    # If body weight loss exceeds a given fraction of the maximum allowed body weight loss
                    # lactation is stopped.
                    if self.lactating and self.lost_weight > max_loss_lact:
                        self.end_lactation()
            
                # If the body weight loss of the animal exceeds the treshold value lactation is limited
                # or stops. After lactation has stopped the amount of energy required is recalculated and
                # if demands can not be satisfied the animal dies.                
                elif self.lost_weight >= self.max_allowed_loss:
                    if self.lactating:
                        energy_for_lactation = self.energy_supply_new - (self.need_maint_me + self.need_gest_me)
                        protein_for_lactation = self.protein_supply_new - (self.need_maint_mp + self.need_gest_mp)
                        # If there is some energy or protein available for limited milk production calculate
                        # this new amount
                        if energy_for_lactation > 0 and protein_for_lactation > 0:
                            # Calculate how much milk can be produced with the available energy and protein.
                            energy_limited_milk = energy_for_lactation * self.afrc['kl'] / self.afrc['evl']
                            protein_limited_milk = protein_for_lactation * 1000 / self.param['milk_cp'] * 13.57
                            # Milk yield limited by either protein or energy availability
                            self.milk_yield = min([energy_limited_milk, protein_limited_milk])
                            # Energy and protein requirement for lactation is recalculated based on the reduced milk yield
                            self.lactation_requirements()
                            # Cow is rather seriously underfed.
                            self.feed_deficit2 += 1    
                        else:                    
                            # Call method to end lactation
                            self.end_lactation()    
                            self.needs_energy -= self.need_lact_me       # recalculate energy requirement after lactation has stopped
                            self.needs_protein -= self.need_lact_mp      # recalculate protein requirement after lactation has stopped
                            if self.energy_supply_new < self.needs_energy or self.protein_supply_new < self.needs_protein:      
                                # if the energy or protein supply is still not enough after lactation has stopped the animal dies.
                                self.death = 1                        
                            else:
                                # Animal survives but is abysmally underfed.
                                self.feed_deficit3 += 1            
                    else:
                        if self.energy_supply_new < self.needs_energy or self.protein_supply_new < self.needs_protein:      
                            # if the energy or protein supply is still not enough after lactation has stopped the animal dies.
                            self.death = 1                        
                        else:
                            # Animal survives but is abysmally underfed.
                            self.feed_deficit3 += 1



    def update_states(self):
        """
        This method performs euler integration to update the state variables that
        are shared by cows and bulls.
        """

        age_step = self.timer['age_step']
        delta_t = self.timer['delta_t']
        y_len = self.timer['y_len']

        self.age += age_step                                    # Age of the animal
        self.bw += self.change_in_bw * delta_t                  # New body weight of the animal
                    
        self.cum_dm += self.input_dm * delta_t    # cumulative dm intake
        self.cum_me += self.input_me * delta_t    # cumulative me intake
        self.cum_mp += self.input_mp * delta_t    # cumulative mp intake

        if self.sex == 1:
            # females
            self.cum_milk_yield += self.milk_yield * delta_t        # Cumulative milk yield

            if self.gestating:
                self.preg_ind += age_step
                self.proba_conception = 0
                self.rand_conception = 0
            
            if self.lactating:
                self.lact_ind += age_step
                
            if self.calv_ind > 0:
                self.calv_ind += age_step
                if self.calv_ind >= self.param['lac_len']:
                    self.end_lactation()            
                
            # Cumulative days in milk               
            if self.milk_yield > 0:
                self.cum_day_milk += y_len * 1/12 * delta_t
            
            # Cumulative days open
            if self.nb_calves >= 1 and not self.gestation:
                self.cum_day_open += y_len * 1/12 * delta_t  



    # --- the following methods are applicable only for females ---

    def end_lactation(self):
        self.lactating = False
        self.lact_ind = 0
        self.milk_yield = 0
        self.need_lact_me = 0
        self.need_lact_mp = 0
        self.lact_count += 1
        self.afrc['ml'] = 0
        self.afrc['mpl'] = 0
    
    def conception(self, deterministic=None, deterministic_conception=None):
       
        if not self.gestating and self.age >= self.param['repr_age'][0]:
            weight_limit = self.interpolate(self.param['repr_age'], self.param['repr_weight'], self.age)  
            if self.bw >= weight_limit:  # use the weight of the last month
                self.repr_stat = 1
            else:
                self.repr_stat = 0
                
        # Probability of conception from Konandreas and Anderson (1982)with free Breeding
        if self.repr_stat == 1 and not self.gestating:
            age_effect_calving_rate = self.interpolate(self.param['calv_rate_age'], self.param['calv_rate'], self.age)
            annual_rate = self.param['calving_rate'] * age_effect_calving_rate
            P = 1 - (1 - annual_rate) ** (1/12)
            # Effect of postpartum from Wagenaar and Kontrohr 1986
            if self.nb_calves == 0:
                mn = 1
            else:
                if 0 < self.calv_ind < 2 * self.timer['month_step']:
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
    
            # Effect of condition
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
                self.preg_ind = self.timer['age_step']
                if self.nb_calves == 0:
                    self.age_first_conception = self.age # age at first conception    
            else:
                self.gestating = False
                self.preg_ind = 0
    
    def gestation(self):
        if self.gestating:          
            t_new = self.preg_ind * self.timer['y_len']     # transform to days
            t_old = (self.preg_ind - self.timer['age_step']) * self.timer['y_len']
            et_actual = 10**(151.665 - 151.64 * exp(-0.0000576 * t_new)) # Energy retention (MJ) in gravid foetus, ... days from conception
            et_old = 10**(151.665 - 151.64 * exp(-0.0000576 * t_old)) 
            mc = (mean([et_actual, et_old]) - et_old) / self.afrc['kc']
          
            if self.preg_ind <= 0.65:
                self.need_gest_me = mc
                self.need_pot_growth_me += mc 
            else:
                self.afrc['l'] = 1  # TODO: is this correct? Should this not be 2 or even 3? See also: AFRC-manual.
                self.afrc['cl'] = 1 + 0.018 * (self.afrc['l'] - 1) # l is multiple of ME maintenance req$
                self.need_gest_me = self.afrc['cl'] * mc
                self.need_pot_growth_me += self.afrc['cl'] * mc          
        
            # MP gestation requirements
            tpt_new = 10**(3.707 - 5.698 * exp(-0.00262 * t_new)) # Tissue protein retention (kg) at time "t_new" 
            tpt_old = 10**(3.707 - 5.698 * exp(-0.00262 * t_old))
            mpc = 1.01 * self.param['calv_birth_weight'] * mean([tpt_new, tpt_old]) * exp(-0.00262 * (t_new - t_old))
            self.need_gest_mp = mpc / 1000 * self.timer['y_len'] * self.timer['month_step']
            self.need_pot_growth_mp += self.need_gest_mp      # kg/timestep
    
    def lactation_requirements(self):
        self.afrc['l'] = 2  # Level of feeding for late pregnancy and lactation
        self.afrc['cl'] = 1 + 0.018 * (self.afrc['l'] - 1)  # l is multiple of ME maintenance req
        actual_milk_fat = self.interpolate(self.param['milk_fat_lp'], self.param['milk_fat'], self.lact_ind)
        self.afrc['evl'] = 0.0406 * actual_milk_fat + 1.509 # MJ/kg energy value of milk
        
        # ME Lactation requirements
        self.afrc['ml'] = self.milk_yield * self.afrc['evl'] / self.afrc['kl']   # MJ/month
        self.need_lact_me = self.afrc['cl'] * self.afrc['ml']
        
        # MP Lactation requirements
        self.afrc['mpl'] = (self.milk_yield * self.param['milk_cp'] * 13.57) / 1000  # where CP is crude protein eq$ for cattle
        self.need_lact_mp = self.afrc['mpl']        
    
    def lactation(self, cows):
        lactating_mere = (len(cows) > 1) and (self.lact_ind > self.timer['month_step']) and (self.breed.lower() == 'mere')
        lactating_azawak = (len(cows) > 1) and (self.lact_ind > self.timer['month_step']) and (self.breed.lower() == 'azawak')
        lactating_boran = (len(cows) > 1) and (self.lact_ind > self.timer['month_step']) and (self.breed.lower() == 'boran')
        lactation_stop = False
        if (lactating_mere or lactating_azawak or lactating_boran) and self.dam_id > 0:
            calf_ids = []
            for cow in range(0, len(cows)):
                if cows[cow].dam_id == self.id:
                    calf_ids.append(cow)
            if len(calf_ids) == 0:
                lactation_stop = True
            else:
                calf = cows[max(calf_ids)]
                # The check.calf variable is used to make sure that the calf that has triggered the current lactation
                # is still in the herd, if this calf has been sold lactation will stop.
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
            if not lactation_stop and not end_of_lactation:  # use calving index to keep tract of lactation
                self.dry = False
                
                # Effect of condition index and age on milk yield
                condition_effect = self.interpolate(self.param['cond_in'], self.param['cond_factor'], self.cond_index)
                effect_age = self.interpolate(self.param['lact_fraction_age'], self.param['lact_fraction'], self.age)
                
                # Potential milk yield as determined by the lactation curve and lactation index (kg per year)
                milk_yield = self.interpolate(self.param['milk_rate_lp'], self.param['milk_rate'], self.lact_ind)
                milk_yield_new = self.interpolate(self.param['milk_rate_lp'], self.param['milk_rate'], self.lact_ind + self.timer['month_step'])
                
                # Depending on the value of the pregnancy index and the calving index we distinguish
                # three scenario's:
                # 1. The cow is lactating and within a user-defined period from parturition and is dried off.
                # 2. The cow is within the first two months of lactation, where milk yield is at its peak.
                # 3. The lactation curve is on its downward slope and milk yield is calculated as the
                #    average between this month and the next one.
                if self.preg_ind > self.param['wo_dry_period']:
                    self.end_lactation()    # Call method to end lactation
                    self.dry = True
                elif self.calv_ind <= 2 * self.timer['month_step']:
                    self.milk_yield = self.timer['month_step'] * milk_yield * effect_age * condition_effect
                else:
                    self.milk_yield = mean([milk_yield_new, milk_yield]) * self.timer['month_step'] * effect_age * condition_effect
                
                print("MILK YIELD " + str(self.milk_yield))
                
                # Calculate energy and protein requirements for lactation
                self.lactation_requirements()                

            elif end_of_lactation or lactation_stop:
                # If the end of the lactation period has been reached or the conditions determine
                # that lactation should end, the method to end the lactation is called.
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
            'calv_ind',
            'cum_day_milk',
            'cum_day_open',
            'cum_dm',
            'cum_me',
            'cum_milk_yield',
            'cum_mp',
            'dm_offered',
            'dry',
            'enteric_CH4',
            'ext_for_CP',
            'faec_dm',
            'faec_k',
            'faec_n',
            'faec_p',
            'feed_deficit1',
            'feed_deficit2',
            'feed_deficit3',
            'frac_ext_for',
            'input_conc_cp',
            'input_conc_dm',
            'input_conc_ge',
            'input_conc_me',
            'input_conc_mp',
            'input_dmd',
            'input_milk_dm',
            'input_milk_me',
            'input_milk_mp',
            'input_rough_cp',
            'input_rough_dm',
            'input_rough_ge',
            'input_rough_me',
            'input_rough_mp',
            'lact_count',
            'lact_ind',
            'milk_yield',
            'nb_calves',
            'need_basal_maint',
            'need_energy_walking',
            'need_gest_me',
            'need_gest_mp',
            'need_growth_me',
            'need_growth_mp',
            'need_lact_me',
            'need_lact_mp',
            'need_maint_me',
            'need_maint_mp',
            'need_pot_growth_me',
            'need_pot_growth_mp',
            'preg_ind',
            'proba_conception',
            'proba_death',
            'progenitor',
            'rand_conception',
            'rand_mort',
            'repr_stat',
            'urinary_k',
            'urinary_n',
            'urinary_p'
        ]





    

if __name__ == '__main__':
    pass

