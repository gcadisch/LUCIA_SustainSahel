from __future__ import division

# preamble to allow importing of modules relative to base folder
import os, sys, inspect
currentdir = os.path.dirname(os.path.abspath(inspect.getfile(inspect.currentframe())))
basedir = os.path.dirname(os.path.dirname(currentdir))
sys.path.insert(0,basedir) 

import numpy as np
import time
from pcraster import pcr2numpy, numpy2pcr, scalar, cellarea, report, mapmaximum

from src.livsim.Simulation import Simulation
from src.livsim.LivSim import Herd
from src.livsim.CattleGfe import CattleGfe
from src.livsim.OutputLivSim import WriteOutput
from src.livsim.InitLivSimExcel import InitLivSim
from src.livsim.GHG_emissions import Tier2_livestock


def deep_copy(v):
	if isinstance(v, list):
		return [deep_copy(item) for item in v]
	elif isinstance(v, tuple):
		return tuple(deep_copy(item) for item in v)
	elif isinstance(v, dict):
		r = {}
		for key in v:
			r[key] = deep_copy(v[key])
		return r
	else:
		if isinstance(v, CattleGfe):
			newv = CattleGfe(v.simulation, None, v.model, v.param)
			newv.__dict__ = v.__dict__.copy()
			newv.output_rows = deep_copy(v.output_rows)
			return newv
		else:
			return v


class LivsimExtended(Herd):
	def __init__(self, 
				 parameters_file=None, 
				 sim_length=None, 
				 GHG=False, 
				 herd_management_table=None,
				 herd_from_extern=False, 
				 animal_id_generator_callback=None,
				 print_callback=None,
				 herd_id=0):
		
		# To switch between GFE and AFRC version:
		livsim_model = 'gfe'
		# livsim_model = 'afrc'

		self.herd_id = herd_id	

		self.animal_id_generator_callback= animal_id_generator_callback

		if print_callback != None:
			self.print_out = print_callback
		else:
			self.print_out = self.local_print_out_callback
		
		if parameters_file is None:
			return
		
		init_livsim = InitLivSim(parameters_file)

		if herd_management_table:
			init_livsim.herd_management = herd_management_table

		simulation = Simulation(model=livsim_model, sim_length=sim_length, tolerance=1E-3, GHG=GHG)
		simulation.set_parameters(init_livsim)
		simulation.set_print_function(self.print_out)


		# sanity check to look for gfe-compatible parameter file
		if livsim_model == 'gfe':
			for key in init_livsim.breed_parameters:
				breed = init_livsim.breed_parameters[key]
				if 'walking_horizontal' not in breed['param']['all'] or 'walking_vertical' not in breed['param']['all']:
					self.print_out("*"*80)
					self.print_out("Incompatible LIVSIM parameter file detected. Please use a GFE-compatible parameter file. Path: " + parameters_file)
					self.print_out("*"*80)
					sys.exit(1)

		# we will add our own animals, instead of the ones from input_pyLivSim.xlsx
		if herd_from_extern is not None:
			init_livsim.herd = {'id': []}
		super(LivsimExtended, self).__init__(simulation)

		self.print_out("LivsimExtended INIT end")
	
	def copy(self):
		c = LivsimExtended()
		c.simulation = self.simulation
		c.model = self.model
		c.print_out = self.print_out
		c.animal_id_generator_callback = self.animal_id_generator_callback
		c.herd_id = self.herd_id
		c.feed_quantity = deep_copy(self.feed_quantity)
		c.feed_quality = deep_copy(self.feed_quality)
		c.sold_animals = deep_copy(self.sold_animals)
		c.dead_animals = deep_copy(self.dead_animals)
		c.herd_data = deep_copy(self.herd_data)
		c.cattle = deep_copy(self.cattle)
		c.herd_size = self.herd_size
		c.herd_vars = self.herd_vars
		c.deterministic = self.deterministic
		c.deterministic_conception = self.deterministic_conception
		c.tally = self.tally
		c.breed_parameters = self.breed_parameters
		if hasattr(self, 'total_grazed_agb_val'):
			c.total_grazed_agb_val = self.total_grazed_agb_val
		return c



	# just a default if there is no external print out callback 
	def local_print_out_callback(self, printout):
		print(printout)
	
	def get_animal_ids(self):
		return [cow.id for cow in self.cattle]
	
	def herd_contains_animal(self, a_id):
		return a_id in self.get_animal_ids()

	def get_animal_replaced(self, id):
		_id = int(id)
		for cow in self.cattle:
			if (int(cow.id) == _id):
				return cow.replaced
		return 0

	def set_animal_as_replaced(self, id):
		id = int(id)
		replace_succ = False

		for cow in self.cattle:
			if (int(cow.id) == id) and (int(cow.replaced) == 0):
				cow.replaced = 1
				self.herd_size -= 1
				replace_succ = True
				break

		return replace_succ

	def update_animal(self, id, breed, sex, age, bw, gestating, lactating,
					  pregind, calvind, lactind, damid, weeks_in_gestation, replace):
		for animal in self.cattle:
			if (int(animal.id) == id):
				# I'm not sure if we need to reduce the herd_size 
				#  I will take it out for now...
				if int(animal.replaced) == 0 and replace == 1:
					#self.herd_size -= 1
					pass
				
				self.livsim_print("UPDATING ANIMAL " + str(id) + " AGE WAS " + str(animal.age) + " NEW AGE IS " + str(age))
				
				animal.replaced = replace
				animal.id = id
				animal.sex = sex
				animal.breed = breed
				animal.dam_id = damid
				animal.age = age
				animal.bw = bw


				if animal.sex == 1:
					# animal is a female
					animal.gestating = gestating
					animal.lactating = lactating
					animal.weeks_in_gestation = weeks_in_gestation

					animal.preg_ind = pregind
					animal.calv_ind = calvind
					animal.lact_ind = lactind
				else:
					# animal is a male; no female actions needed
					pass

	def add_animal(self, id, breed, sex, age, bw, gestating, lactating,
				   pregind, calvind, lactind, damid, weeks_in_gestation):
		'''Add a new animal based on input_pyLivSim.xlsx
		A modification of the Herd.compose_herd method
		'''

		id = int(id)
		sex = int(sex)

		animal_data = {}
		animal_data['id'] = id
		animal_data['breed'] = breed
		animal_data['sex'] = sex
		animal_data['age'] = age
		animal_data['bw'] = bw
		animal_data['gestating'] = gestating
		animal_data['lactating'] = lactating
		animal_data['pregind'] = pregind
		animal_data['calvind'] = calvind
		animal_data['lactind'] = lactind
		animal_data['weeks_in_gestation'] = weeks_in_gestation
		animal_data['damid'] = damid

		animal = self.create_animal(breed, sex, animal_data)
		if self.simulation.GHG:
			animal.GHG = Tier2_livestock()
		self.cattle.append(animal)
		self.herd_size = len(self.cattle)
		return

	def generate_new_animal_id(self):
		if self.animal_id_generator_callback is not None:
			return self.animal_id_generator_callback()
		else:
			max_id_herd = max([k.id for k in self.cattle])
			max_id_sold = max([k.id for k in self.sold_animals]) if len(self.sold_animals) > 0 else 0
			new_animal_id = max([max_id_herd, max_id_sold]) + 1
			return new_animal_id

	def cast_to_bool(self, val):
		return val in [True, '1', 1]

	def merge_feeding_table_into_livsim(self, livsim_dict, mpmas_feeding_table):
		# livsim_dict is a dictionary of dictionaries. The outer key is the feed type. The inner key is the feed id.
		#	  feed type 1 = Concentrate, feed type 2 = Forage, feed type 3 = Pasture
		# here's an example of what it looks like:
		# {'1': {'1': [100L, 100L, 100L, 100L, 100L, 100L, 100L, 100L, 100L, 100L, 100L, 100L],
		#		 '2': [0L, 0L, 0L, 0L, 0L, 0L, 0L, 0L, 0L, 0L, 0L, 0L],
		#		 '3': [0L, 0L, 0L, 0L, 0L, 0L, 0L, 0L, 0L, 0L, 0L, 0L]},
		#  '2': {'1': [1500L, 1500L, 1500L, 1500L, 1500L, 1500L, 1500L, 1500L, 1500L, 1500L, 1500L, 1500L],
		#		 '2': [0L, 0L, 0L, 0L, 0L, 0L, 0L, 0L, 0L, 0L, 0L, 0L],
		#		 '3': [0L, 0L, 0L, 0L, 0L, 0L, 0L, 0L, 0L, 0L, 0L, 0L],
		#		 '4': [0L, 0L, 0L, 0L, 0L, 0L, 0L, 0L, 0L, 0L, 0L, 0L]}
		#  '3': {'1': [2000L, 2000L, 2000L, 2000L, 2000L, 2000L, 2000L, 2000L, 2000L, 2000L, 2000L, 2000L],
		#		 '2': [0L, 0L, 0L, 0L, 0L, 0L, 0L, 0L, 0L, 0L, 0L, 0L]}}
		
		for feed_entry in mpmas_feeding_table:
			months = ['jan','feb','mar','apr','may','jun','jul','aug','sep','oct','nov','dec']
			if feed_entry['herd_id'] == self.herd_id:
				# feed_type 3 is pasture and must come from LUCIA and not MPMAS so we ignore it here
				if feed_entry['feed_type'] != '3' and feed_entry['feed_type'] in livsim_dict:
					livsim_feed_type = livsim_dict[feed_entry['feed_type']]
					if feed_entry['feed_id'] in livsim_feed_type:
						livsim_feed_id = livsim_feed_type[feed_entry['feed_id']]
						idx = 0
						for month in months:
							livsim_feed_id[idx] = int(float(feed_entry[month]))
							idx = idx + 1

	def run_time_step(self, coupling, lupy, curr_month, curr_year, start_year, feeding_table_extern=None, grazed_paddock=None):
		self.print_out( "Call LIVSIM run_time_step for Herd ID {} Month {} in Year {} [Start Year: {}]".format(self.herd_id, curr_month, curr_year, start_year))

		val_exist_cond = False

		# agb_arr = pcr2numpy(dict_livsim_input['AGB'], np.nan)
		# print("OLD AGB_ARR")
		# print(agb_arr)

		grazed_paddock = lupy.grazed_paddock_by_herd[self.herd_id]

		agb_arr = pcr2numpy(grazed_paddock, np.nan)
		#print("NEW GRAZED_PADDOCK FOR HERD " + self.herd_id)
		#print(agb_arr)
		
		try:
			n_cols = agb_arr.shape[1]
			max_val_arg = np.nanargmax(agb_arr)

			update_col = max_val_arg % n_cols
			update_row = max_val_arg // n_cols

			#print("update_col in LIVSIMExtended " + str(update_col))
			#print("update_row in LIVSIMExtended " + str(update_row))

			val_exist_cond = True
		except ValueError as msg:
			self.print_out('Error while getting update_col/update_row in LIVSIMExtended ' + str(msg))
			sys.exit(1)
	
		grazed_agb_val = self.total_grazed_agb_val / coupling.curr_day_in_month

		self.print_out("From LUCIA: grazed_agb_val [kg / pixel]: " + str(grazed_agb_val))
		if grazed_agb_val != grazed_agb_val:
			np.set_printoptions(threshold='nan')
			print("GRAZED_AGB_VAL IS NAN")
			# print(m)
			print("updated row/col " + str(update_row) + " " + str(update_col))
			exit(1)

		
		m = pcr2numpy(lupy.grazed_agb_cp_conc, np.nan)
		grazed_agb_cp_val = m[update_row, update_col]	# [kg/kg]
		self.print_out("From LUCIA: grazed_agb_cp_val [kg/kg]: " + str(grazed_agb_cp_val))
	   
		m = pcr2numpy(lupy.grazed_agb_p_conc, np.nan)
		grazed_agb_p_val = m[update_row, update_col]   # [kg/kg]
		self.print_out("From LUCIA: grazed_agb_p_val [kg/kg]: " + str(grazed_agb_p_val))
	   
		m = pcr2numpy(lupy.grazed_agb_k_conc, np.nan)
		grazed_agb_k_val = m[update_row, update_col]   # [kg/kg]
		self.print_out("From LUCIA: grazed_agb_k_val [kg/kg]: " + str(grazed_agb_k_val))
	   
		m = pcr2numpy(lupy.grazed_agb_lignin_conc, np.nan)
		grazed_agb_lignin_val = m[update_row, update_col]	# [kg/kg]
		self.print_out("From LUCIA: grazed_agb_lignin_val [kg/kg]: " + str(grazed_agb_lignin_val))
	   
		animal_classes = list(self.feed_quantity.keys())

		calf_bw_total = 0.0
		gest_bw_total = 0.0
		default_bw_total = 0.0
		numb_of_calves = 0.0
		numb_of_default = 0.0
		numb_of_gest_lact = 0.0
		tot_herd_bw = 0.0
		dead_animals = 0.0
		sold_animals = 0.0
		
		for cow in self.cattle:
			if cow.death != 0 or cow.replaced != 0:
			# skip dead and replaced animals
				continue
			tot_herd_bw += cow.bw
			if cow.is_calf():
				calf_bw_total += cow.bw
				numb_of_calves += 1
			elif cow.is_gestating_or_lactating():
				gest_bw_total += cow.bw
				numb_of_gest_lact += 1
			else:
				default_bw_total += cow.bw
				numb_of_default += 1
		self.print_out('Number of calves: ' + str(numb_of_calves) + ' Number of gest_lact: ' + str(numb_of_gest_lact) + ' Number of default: ' + str(numb_of_default))
		dead_animals = len(self.dead_animals)
		sold_animals = len(self.sold_animals)
		self.print_out("Number of dead animals " + str(dead_animals) + "  Number of replaced animals " + str(sold_animals))
		self.print_out("Herd size_ " + str(self.herd_size))
		self.print_out('Tot BW of calves: ' + str(calf_bw_total) + ' Tot BW of gest_lact: ' + str(gest_bw_total) + ' Tot BW of default: ' + str(default_bw_total))
		self.print_out("grazed_agb_val: " + str(grazed_agb_val))

		grazed_agb_by_animal_class = {}
		if tot_herd_bw == 0:
			grazed_agb_by_animal_class['calves'] = 0
			grazed_agb_by_animal_class['gestating_and_or_lactating'] = 0
			grazed_agb_by_animal_class['default'] = 0
		else:
			if numb_of_calves > 0 and calf_bw_total > 0:
				grazed_agb_by_animal_class['calves'] = (grazed_agb_val * calf_bw_total / tot_herd_bw) / numb_of_calves
			else:
				grazed_agb_by_animal_class['calves'] = 0
			if numb_of_gest_lact > 0 and tot_herd_bw > 0:
				grazed_agb_by_animal_class['gestating_and_or_lactating'] = (grazed_agb_val * gest_bw_total / tot_herd_bw) / numb_of_gest_lact
			else:
				grazed_agb_by_animal_class['gestating_and_or_lactating'] = 0

			if numb_of_default > 0 and tot_herd_bw > 0:
				grazed_agb_by_animal_class['default'] = (grazed_agb_val * default_bw_total / tot_herd_bw) / numb_of_default
			else:
				grazed_agb_by_animal_class['default'] = 0


		# merge in feed quantity for concentrate and forage feed types
		# from MPMAS. If MPMAS is not coupled, the values from LIVSIM's
		# input Excel file will be regarded
		if coupling.mpmas_feeding_table:
			for animal_class in animal_classes:
				feed_dict = self.feed_quantity[animal_class]
				self.merge_feeding_table_into_livsim(feed_dict, coupling.mpmas_feeding_table)

		# merge in pasture quantity from LUCIA
		for animal_class in animal_classes:
			feed_dict = self.feed_quantity[animal_class]
			pasture_quantity_dict = feed_dict['3']['1']
			pasture_quantity_dict[(curr_month - 1)] = grazed_agb_by_animal_class[animal_class]



		# first dictionary level is feed type: concentrate = '1', forage = '2', pasture = '3'
		# second dictionary level is feed id, of which we only use the first presently (= '1')
		concentrate_quality_dict = self.feed_quality['1']['1']
		forage_quality_dict = self.feed_quality['2']['1']
		pasture_quality_dict = self.feed_quality['3']['1']

		pasture_quality_dict['P'][(curr_month - 1)] = grazed_agb_p_val		   * 1000	# converting from LUCIA's kg/kg to LIVSIM's g/kg
		pasture_quality_dict['K'][(curr_month - 1)] = grazed_agb_k_val		   * 1000	# converting from LUCIA's kg/kg to LIVSIM's g/kg
		pasture_quality_dict['CP'][(curr_month - 1)] = grazed_agb_cp_val	   * 1000	# converting from LUCIA's kg/kg to LIVSIM's g/kg; CP = Crude Protein
		pasture_quality_dict['ADL'][(curr_month - 1)] = grazed_agb_lignin_val  * 1000	# converting from LUCIA's kg/kg to LIVSIM's g/kg; ADL = Acid Detergent Lignin



		## Added to link feed quality from LUCIA to LIVSIM by Christian
		pasture_quality_dict['DM'][(curr_month - 1)] = (-3.12 * pasture_quality_dict['CP'][(curr_month - 1)]) + 693.1	# Value for DM of pastures, a similar value is need for other types, (R2 = 0.62), g/kg
		pasture_quality_dict['NDF'][(curr_month - 1)] = 869.48 + (-1.9914 * pasture_quality_dict['CP'][(curr_month - 1)]) ## predicting NDF content of feed based on CP (R2 = 0.819)
		# pasture_quality_dict['NDF'][(curr_month - 1)] = 390.86 + (2.2135 * pasture_quality_dict['CP'][(curr_month - 1)]) ## predicting NDF content of feed based on CP
		#dOM = 434.0012 + (0.5615 * pasture_quality_dict['CP'][(curr_month - 1)]) - (1.0786 * pasture_quality_dict['ADL'][(curr_month - 1)]) ## estimates organic matter
		dOM = 931.13 - (0.688 * pasture_quality_dict['CP'][(curr_month - 1)]) - (1.689 *  pasture_quality_dict['ADL'][(curr_month - 1)]) - (0.477 * pasture_quality_dict['NDF'][(curr_month - 1)])
		# digestibility in g/kg DM which would be used to estimate the ME concentration of the feed
		pasture_quality_dict['ME'][(curr_month - 1)] = 0.016 * dOM	##0.203 * (dOM/10) - 3.001 ## estimates the ME concentration in 1 kg of DM of a feed
		pasture_quality_dict['GE'][(curr_month - 1)] = pasture_quality_dict['ME'][(curr_month - 1)]/0.6	 ## Should be tested for all feed types



		# define UDCP content of crude protein
		pasture_quality_dict['UDCP'][(curr_month - 1)] = 0.3 * pasture_quality_dict['CP'][(curr_month - 1)]
		forage_quality_dict['UDCP'][(curr_month - 1)] = 0.28 * forage_quality_dict['CP'][(curr_month - 1)]
		concentrate_quality_dict['UDCP'][(curr_month - 1)] = 0.25 * concentrate_quality_dict['CP'][(curr_month - 1)]

		# ------ Change by GC for GC_TestingMilk start
		pasture_quality_dict['DMD'][(curr_month - 1)] = 1.4827 * pasture_quality_dict['CP'][(curr_month - 1)] + 407.59		# (R2 = 0.88)
		forage_quality_dict['DMD'][(curr_month - 1)] = 1.4827* forage_quality_dict['CP'][(curr_month - 1)] + 407.59		# (R2 = 0.88)
		concentrate_quality_dict['DMD'][(curr_month - 1)] = 1.4827 * concentrate_quality_dict['CP'][(curr_month - 1)] + 407.59		# (R2 = 0.88)

		#print("INFORMATION FOR HERD " + str(self.herd_id))
		#print("---")
		#print("FEED QUANTITY")
		#print(self.feed_quantity)

		self.print_out("--- INPUT PASSED TO LIVSIM HERD " + str(self.herd_id))
		self.print_out("pasture quantity: " + str(pasture_quantity_dict[(curr_month - 1)]))
		self.print_out('feed offered to herd in kg DM: ' + str(grazed_agb_val))
		self.print_out('feed offered to calves in kg DM: ' + str(grazed_agb_by_animal_class['calves']))
		self.print_out('feed offered to gestating or lactating in kg DM: ' + str(grazed_agb_by_animal_class['gestating_and_or_lactating']))
		self.print_out('feed offered to default in kg DM: ' + str(grazed_agb_by_animal_class['default']))
		self.print_out('pasture quality - P conc [g/kg] in AGB: ' + str(pasture_quality_dict['P'][(curr_month - 1)]))
		self.print_out('pasture quality - K conc [g/kg] in AGB: ' + str(pasture_quality_dict['K'][(curr_month - 1)]))
		self.print_out('pasture quality - CP conc [g/kg] in AGB: ' + str(pasture_quality_dict['CP'][(curr_month - 1)]))
		self.print_out('pasture quality - UDCP conc [g/kg] in AGB: ' + str(pasture_quality_dict['UDCP'][(curr_month - 1)]))
		self.print_out('pasture quality - DMD conc [g/kg] in AGB: ' + str(pasture_quality_dict['DMD'][(curr_month - 1)]))
		self.print_out('pasture quality - NDF conc in AGB: ' + str(pasture_quality_dict['NDF'][(curr_month - 1)])) ### Christian added this line
		self.print_out('pasture quality - dOM of AGB: ' + str(dOM))	  ### Christian added this line
		self.print_out('pasture quality - ME conc in AGB: ' + str(pasture_quality_dict['ME'][(curr_month - 1)])) ### Christian added this line
		self.print_out("---")



		#############################################################################################
		# run LIVSIM for one month
		
		# self.run_herd(month=(curr_month - 1),
		#				year=(curr_year - start_year),
		#				output_cows=self.output_cows)

		initial_bw = 0.0
		for animal in self.cattle:
			initial_bw += animal.bw

		self.run_month(month=(curr_month - 1), year=(curr_year - start_year))


		###############################################################################################


		#http://openpyxl.readthedocs.io/en/stable/charts/line.html	
		#write_output = WriteOutput()
		#write_output.write_output_full_livsim(herd=self)
	
		# get manure from each cow and add it to faec;
		# these can be several variables
		# The following are all in kg / month
		faec_dm = 0.0
		faec_n = 0.0
		faec_p = 0.0
		faec_k = 0.0
		
		urinary_n = 0.0
		urinary_p = 0.0
		urinary_k = 0.0
		roughage_intake = 0.0
		final_bw = 0.0
		
		self.print_out('LIVSIM output for herd ' + str(self.herd_id))

		# Add up for all animals in the herd
		for animal in self.cattle:
			faec_dm += animal.faec_dm
			faec_n += animal.faec_n
			faec_p += animal.faec_p
			faec_k += animal.faec_k
	
			urinary_n += animal.urinary_n
			urinary_p += animal.urinary_p
			urinary_k += animal.urinary_k
			#roughage_intake += animal.input_rough_dm
			roughage_intake += animal.daily_potential_roughage
			final_bw += animal.bw

			self.print_out('herd ' + str(self.herd_id) + " animal " + str(animal.id) + " final bw " + str(animal.bw) + " daily_potential_roughage " + str(animal.daily_potential_roughage))

		

	
		self.print_out('totals initial_bw %f, final_bw %f, roughage_intake %f, faec dm %f, N %f, P %f, K %f, urine N %f, P %f, K %f [kg/herd/month]: ' %
							(initial_bw,
							 final_bw,
							 roughage_intake,
							 faec_dm,
							 faec_n,
							 faec_p,
							 faec_k,
							 urinary_n,
							 urinary_p,
							 urinary_k))
	
		# if faec_n != faec_n:
		#	  print("DEBUG FAEC_N NAN!!!!!!!!!!!!!!!!!!!!!")
		#	  import sys
		#	  sys.exit()

		self.print_out('body weight [kg/herd]: %f' % final_bw)
		self.print_out('update_row: %s' % str(update_row))
		self.print_out('update_col: %s' % str(update_col))
				
		dict_livsim_output = {}
		dict_livsim_output['livsim_herd'] = self
	
		dict_livsim_output['faec_dm'] = faec_dm
		dict_livsim_output['faec_n'] = faec_n
		dict_livsim_output['faec_p'] = faec_p
		dict_livsim_output['faec_k'] = faec_k
	
		dict_livsim_output['urinary_n'] = urinary_n
		dict_livsim_output['urinary_p'] = urinary_p
		dict_livsim_output['urinary_k'] = urinary_k
		dict_livsim_output['roughage_intake'] = roughage_intake
		
		dict_livsim_output['map_shape'] = agb_arr.shape
		
		dict_livsim_output['update_row'] = update_row
		dict_livsim_output['update_col'] = update_col

		return dict_livsim_output

	def write_output(self, file_name):

		write_output = WriteOutput()
		write_output.write_output_full_livsim(herd=self, file_name=file_name)
