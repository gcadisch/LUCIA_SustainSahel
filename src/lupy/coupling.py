# preamble to allow importing of modules relative to base folder
import os, sys, inspect
currentdir = os.path.dirname(os.path.abspath(inspect.getfile(inspect.currentframe())))
basedir = os.path.dirname(os.path.dirname(currentdir))
sys.path.insert(0,basedir) 

import sys
import datetime as dt
import calendar
import os
import socket
import time
import math
import json
import copy

from . herd_movement import HerdMovementModule
from . mpmas_tcp_connection import MpmasTcpConnection
import pcraster
from pcraster import (pcr2numpy, numpy2pcr, Scalar, scalar, ifthenelse, cellarea, readmap)
import numpy as np
from . livsim_extended import LivsimExtended

# Replace the previous with the following line to switch to Faizan's version:
# from livsim_extended_orig import LivsimExtended
from . lucia_run_base import LuciaRunBase

unicode = unicode if sys.version_info < (3, 0) else __import__("builtins").str


np.set_printoptions(precision=3,
					threshold=2000,
					linewidth=200000,
					formatter={'float': '{:0.3f}'.format})


# convert_csv_to_list() converts a csv file or string to a list of dictionaries

import csv

#from StringIO import StringIO
from io import StringIO

def convert_csv_to_list(csv_string):
	if csv_string == None:
		return None

	# this line can be removed after python3 port is in production
	# csv_string = unicode(csv_string)

	# remove trailing null that MPMAS puts in its CSV strings
	csv_string = csv_string.rstrip('\0')

	# grab each row and put it in a list; the final data structure
	# will be a list of dictionaries
	result = list()
	reader_list = csv.DictReader(StringIO(csv_string), delimiter=';')
	for row in reader_list:
		result.append(row)
	return result

def my_print_func(str):
	print(str)

def convert_livsims_to_mpmas_herd_csv(list_of_livsims, print_func=None):

	# we're using StringIO to write the herd table in CSV format to a string
	sio = StringIO()
	writer = csv.writer(sio, delimiter=';')

	# write header row
	header_row = ['herd_id','id','breed','sex','age','bw','gestating','lactating','pregind','calvind','lactind','damid','weeks_in_gestation','removed','milk']
	writer.writerow(header_row)

	# for each livsim instance in the list, iterate through all animals
	for livsim in list_of_livsims:

		# old version of LIVSIM uses 'cows'; new version calls it 'cattle'
		animals = getattr(livsim, 'cattle', None)
		if animals is None:
			animals = getattr(livsim, 'cows', None)

		#for animal in livsim.cows:
		for animal in animals:
			row = list()
			
			row.append(livsim.herd_id)
			row.append(animal.id)
			row.append(animal.breed)
			row.append(animal.sex)
			row.append(animal.age)
			row.append(animal.bw)
			row.append(int(animal.gestating) if animal.sex == 1 else 0)
			row.append(int(animal.lactating) if animal.sex == 1 else 0)
			row.append(animal.preg_ind		 if animal.sex == 1 else 0)
			row.append(animal.calv_ind		 if animal.sex == 1 else 0)
			row.append(animal.lact_ind		 if animal.sex == 1 else 0)
			row.append(animal.dam_id)

			if type(animal.weeks_in_gestation) != int:
				print(type(animal.weeks_in_gestation))
				sys.exit(1)

			row.append(animal.weeks_in_gestation)
			row.append('1' if livsim.get_animal_replaced(animal.id) or animal.death != 0 else '0')
			# ------ Change by GC for GC_TestingMilk start
			# row.append('0') # livsim doesn't have milk yet
			row.append(animal.monthly_milk_yield if animal.sex == 1 else 0) # kg/month
			# ------ Change by GC for GC_TestingMilk end

			writer.writerow(row)

	# finish writing and get the CSV string from sio
	writer = None
	csvstr = sio.getvalue()

	# mpmas expects LF-only line endings
	import re
	csvstr = re.sub(r'(\r\n|\r|\n)', '\n', csvstr)

	if print_func is None:
		print_func = my_print_func
	print_func("FINAL HERD TABLE TO MPMAS")
	print_func(csvstr)
	print_func("---")
	
	return csvstr

	



#def dumpit(s, v):
#	 print(s + " " + str(type(v)) + " " + str(v))

CONST_YEAR = 365
class CoupledRun(LuciaRunBase):

	COUPLING_NONE = 0
	COUPLING_MPMAS = 1
	COUPLING_LIVSIM = 2
	COUPLING_MPMAS_LIVSIM = 3

	def __init__(self):
		super(CoupledRun, self).__init__()

		self.coupling = self.COUPLING_MPMAS_LIVSIM	
		self.luciaModel = None	 
		self.livsimInstanceList = []

		# table from MPMAS
		self.mpmas_herd_management_table = None
		self.mpmas_herd_table = None 
		self.mpmas_feeding_table = None
		self.mpmas_scenario_name = ""

		self.highest_animal_id_seen = 0
		return
	
	def set_coupling_type(self, coupling):
		self.coupling = coupling
	
	def set_mpmas_scenario_name(self, mpmas_scenario_name):
		self.mpmas_scenario_name = mpmas_scenario_name

	def animal_id_generator_callback(self):
		max_animal_id = 0

		for livsim_model in self.livsimInstanceList:
			# max_id_herd = max([k.id for k in livsim_model.cattle])
			# max_id_herd_amax = np.amax([k.id for k in livsim_model.cattle])
			max_id_herd = np.nanmax([k.id for k in livsim_model.cattle])
			max_id_sold = max([k.id for k in livsim_model.sold_animals]) if len(livsim_model.sold_animals) > 0 else 0
			# max_animal_id =  int(max([max_animal_id, max_id_herd, max_id_sold]))
			max_animal_id =	 int(np.nanmax([max_animal_id, max_id_herd, max_id_sold]))

		max_animal_id = max([max_animal_id, self.highest_animal_id_seen])
		new_animal_id = max_animal_id + 1

		msg = "Allocating new animal ID " + str(new_animal_id)
		if self.highest_animal_id_seen > 0:
			msg += "; highest animal ID seen so far was " + str(self.highest_animal_id_seen)
		self.print_out_callback(msg)

		self.highest_animal_id_seen = new_animal_id
		return new_animal_id

	# init_coupling() initializes the coupled modules (mpmas, livsim, or both);
	# it is invoked before the first time step		 

	def init_coupling(self, nrTimeSteps, SecondCrop, waitForMap=True):
		self.luciaModel.pasture_demand_by_herd = {}
		self.luciaModel.faeces_dm_by_herd = {}
		self.luciaModel.grazing_priority_by_herd = {}
		
		# if we are running LIVSIM, we'll need the herd movement module
		if self.coupling == self.COUPLING_MPMAS or self.coupling == self.COUPLING_LIVSIM or self.coupling == self.COUPLING_MPMAS_LIVSIM:
			herd_movement_module = HerdMovementModule()
			self.luciaModel.add_module('herd_movement', herd_movement_module)
			self.herd_movement = self.luciaModel.get_module('herd_movement')
		
		if self.coupling == self.COUPLING_MPMAS or self.coupling == self.COUPLING_MPMAS_LIVSIM:
			self.init_mpmas(nrTimeSteps, SecondCrop, waitForMap) # MPMAS will send first data in here
			self.get_all_tables_from_mpmas()
			self.update_herd_body_weight_from_mpmas()
  
			# set mpmas herd table on lupy engine so that it is available to modules for custom processing (also see below)
			self.luciaModel.mpmas_herd_table = self.mpmas_herd_table
			self.luciaModel.herd_ids = set([herd.get('herd_id') for herd in self.mpmas_herd_table])
			self.luciaModel.grazing_priority_by_herd = self.create_priority_maps(self.mpmas_grazing_table)

		if self.coupling == self.COUPLING_LIVSIM:
			self.init_livsim_without_mpmas()
			self.update_herd_body_weight_from_livsim()
		elif self.coupling == self.COUPLING_MPMAS_LIVSIM:
			self.merge_mpmas_herd_table_into_livsim()

	def parse_stringified_list_of_strings(self, list_string):
		list_string = list_string.replace('[', '')
		list_string = list_string.replace(']', '')
		list_string = list_string.replace("'", '')
		list_string = list_string.replace('"', '')
		res = list_string.split(',')
		res = [x.strip(' ') for x in res]
		return res

	def init_livsim_without_mpmas(self):

		self.print_out_callback("Initializing LIVSIM without MPMAS")
		self.pylivsim_input_path = os.path.join(self.arg_LuPy['map_path'], 'input_pyLivSim.xlsx')
		self.grazing_priority_map_list = self.parse_stringified_list_of_strings(self.arg_LuPy['GrazingPriorityMapList='])
		#self.grazing_priority_map_list = [x.replace(".map", "") for x in self.grazing_priority_map_list]

		nrTimeSteps = int(self.arg_LuPy["End="])
		livsim_length_years = (nrTimeSteps // 365)
		if (nrTimeSteps % 365) != 0:
			livsim_length_years = livsim_length_years + 1

		print("nrTimeSteps " + str(nrTimeSteps) + "	 livsim_length_years " + str(livsim_length_years))

		self.print_out_callback(80*'+')

		# in LUCIA-LIVSIM-only coupling, a single herd is created with fixed id of 101

		herd_id = '101'
		self.luciaModel.herd_ids = set([herd_id])
		self.print_out_callback("Setting up LivsimExtended object for herd id " + str(herd_id))


		if len(self.grazing_priority_map_list) < 1:
			self.print_out_callback("At least one grazing priority map must be specified. This can be done in the Grazing Priority tab.")
			sys.exit(1)

		curr_month = 1
		prio_map_file_for_this_month = self.grazing_priority_map_list[(curr_month-1) % len(self.grazing_priority_map_list)]
		self.luciaModel.grazing_priority_by_herd = {}
		for herd_id in self.luciaModel.herd_ids:
			self.luciaModel.grazing_priority_by_herd[herd_id] = scalar(readmap(str(os.path.join(self.arg_LuPy['map_path'], prio_map_file_for_this_month))))

		herd = LivsimExtended(self.pylivsim_input_path, 
								sim_length=livsim_length_years,
								GHG=True,
								herd_management_table=None,
								animal_id_generator_callback=self.animal_id_generator_callback,
								print_callback=self.print_out_callback,
								herd_from_extern=None,
								herd_id=herd_id)

		self.livsimInstanceList.append(herd)

		self.print_out_callback(80*'+')
		self.print_out_callback("LIVSIM input path " + self.pylivsim_input_path)

	def init_mpmas(self, timeStepCount, SecondCrop, waitForMap=True):
		self.print_out_callback("Initializing MPMAS")
		
		address = 'localhost'
		port = 50505

		if "server_address" in self.arg_LuPy:
			address = self.arg_LuPy["server_address"]
		if "server_port" in self.arg_LuPy:
			port = int(self.arg_LuPy["server_port"])

		self.print_out_callback("Connecting to MPMAS on " + str(address) + " port " + str(port))

		self.init_coupling_period(timeStepCount)
		try:
			if "client" in self.arg_LuPy:
				if self.arg_LuPy["client"] == "True":
					startTime = time.time()
					self.print_out_callback("I'm a client and try to connect now...")
					count = 1
					while ((time.time() - startTime) < 5 * 60) and (not self.breakConnection):
						count = 2
						try:
							self.mpmas_client = MpmasTcpConnection	(address, port, 0, self.print_out_callback)
							break
						except socket.error as e:

							if (os.name == 'nt' and e.errno == socket.errno.WSAECONNREFUSED) or (os.name != 'nt' and e.errno == socket.errno.ECONNREFUSED):
								self.print_out_callback("Waiting for server. Next try in {0} seconds...".format(count))
							else:
								self.print_out_callback("ERROR Nr. {0}. Next try in {1} seconds...".format(e.errno, count))
							time.sleep(count)
						except NameError:
							raise NameError

					if not self.mpmas_client:
						self.print_out_callback("No server found... Stop now")
					else:
						self.mpmas_client.sendMessage("HELLO");
						self.mpmas_client.expectMessage("EXPECTING_SCENARIO")
						self.mpmas_client.sendMessage(self.mpmas_scenario_name);
						self.mpmas_client.expectMessage("SCENARIO_OK")
						self.mpmas_client.sendMessage("EXPECTING_PERIODS")
						periods = self.mpmas_client.waitForMessage()
						periods = int(periods.replace('\x00', ""))
						self.print_out_callback("MPMAS number of run iterations: {} months / {} days".format(periods,periods*30))

						nrTimeSteps = int(self.arg_LuPy["End="])
						if (nrTimeSteps / 30) > periods:
							self.mpmas_client.sendMessage("PERIODS_NOT_OK")
							errstr = "LUCIA is configured to run " + str(nrTimeSteps) + " timesteps (days), which exceeds MPMAS' configured run length of " + str(periods) + " months (" + str(periods*30) + " days)"
							self.print_out_callback(errstr)
							raise NameError(errstr)

						self.mpmas_client.sendMessage("PERIODS_OK")
						#time.sleep(1)
						# commented out -- see below (search for "secondCrop == 1")
						# self.yieldMaps = 1
						# if SecondCrop == 1:
						#	  self.yieldMaps = 2
						self.yieldMaps = 2
						self.mpmas_client.sendMessage("EXPECTING_NUMBER_YIELD_MAPS")
						numYieldsFromServer = self.mpmas_client.waitForMessage()
						numYieldsFromServer = str(numYieldsFromServer).replace('\x00', '')
						self.print_out_callback("MPMAS expects {} maps per exchange; sending {}".format(numYieldsFromServer, self.yieldMaps))
						if (int(numYieldsFromServer) == self.yieldMaps):
							self.mpmas_client.sendMessage("NUMBER_YIELD_MAPS_OK")
						else:
							self.mpmas_client.sendMessage("NUMBER_YIELD_MAPS_NOT_OK")
							raise NameError("Yield map expected from server {}: from client {}. Must be equal".format(numYieldsFromServer, self.yieldMaps))
						
						
						self.mpmas_client.sendMessage("EXPECTING_HERD_MANAGEMENT_TABLE")
						myTable = self.mpmas_client.receiveTable()
						if myTable:
							self.print_out_callback(myTable)
							self.mpmas_client.sendMessage("HERD_MANAGEMENT_TABLE_OK")
							self.mpmas_herd_management_table = convert_csv_to_list(myTable)

						self.mpmas_client.sendMessage("STARTED");
						if waitForMap:
							self.print_out_callback("Waiting for map from MPMAS...")
							self.my_sleep(1)
							inMap_file = self.mpmas_client.receiveAsciiMap()
#							  old name
#							  ascii_map_name = "receivedMap_Client{0}.txt".format(1)
							
							ascii_map_name =  self.arg_LuPy["LandCoverMPMAS="].replace( 'map', 'txt')
							self.print_out_callback("Map received from MPMAS")
							with open(ascii_map_name, 'w') as inMap:
								inMap.write(inMap_file)
							
							#fix_floats_in_ASCII_to_mapy(os.getcwd(), ascii_map_name)
							self.convert_ascii_to_map(os.getcwd(), ascii_map_name)
							self.luciaModel.setCouplingMapNameFromMPMAS(ascii_map_name.replace('txt', 'map'))
		
		except socket.error as e:
			self.print_out_callback("Socket error occurred\n{0}".format(e))
			self.stopModel()
		except NameError as e:
			self.print_out_callback("Name error occurred \n{0}".format(e))
			self.stopModel()
		return

	def my_sleep(self, sec):
		self.print_out_callback("Waiting " + str(sec) + " seconds...")
		for i in range(sec):
			self.print_out_callback("[{}] {}".format(sec, sec-i))
			time.sleep(i)
		
	def call_back_current_timestep(self,
								   timeStep=None,
								   nrTimeSteps=None,
								   SecondCrop=None,
								   dataExchangeDay=None,
								   luciaModel=None,
								   choiceModel=None):
		(curr_day, curr_month, curr_year, start_year) = self.get_current_date(timeStep)
		print("TIMESTEP: {0} of {1} - YEAR {2} MONTH {3} DAY {4}".format(timeStep, nrTimeSteps, curr_year, curr_month, curr_day))
		if luciaModel != None:
			self.luciaModel = luciaModel
		
		if timeStep < 0:
			self.init_coupling(nrTimeSteps, SecondCrop, waitForMap=True)
		else:
			self.dynamic_coupling(timeStep, nrTimeSteps, SecondCrop, dataExchangeDay)
		return
	

	def get_current_date(self, current_timestep):
		start_year = 1999
		doy_time_delta = dt.timedelta(days=((current_timestep - 1) % 365))
		curr_date = dt.date(start_year, 1, 1) + doy_time_delta
		curr_month = curr_date.month
		curr_day = curr_date.day
		curr_year = curr_date.year + int((current_timestep - 1)/CONST_YEAR)
		
		return (curr_day, curr_month, curr_year, start_year)


	# dynamic_coupling is invoked once per day		   
	def dynamic_coupling(self, timeStep, nrTimeSteps, SecondCrop, dataExchangeDay):
#		  if len(self.coupling_period) == 0:
#			  if timeStep == 1:
#				  self.print_out_callback("not coupled")
#			  return

		lupy = self.luciaModel


		(curr_day, curr_month, curr_year, start_year) = self.get_current_date(timeStep)
		self.curr_day_in_month = curr_day

		if curr_day == 1:
			# on day one of each month, clear out the total_grazed_agb
			for livsim_model in self.livsimInstanceList:
				livsim_model.total_grazed_agb_val = 0.0

			if self.coupling == self.COUPLING_LIVSIM:
				prio_map_file_for_this_month = self.grazing_priority_map_list[(curr_month-1) % len(self.grazing_priority_map_list)]
				self.print_out_callback("LUCIA-LIVSIM coupling: New month; loading priority map " + prio_map_file_for_this_month)
				self.luciaModel.grazing_priority_by_herd = {}
				for herd_id in self.luciaModel.herd_ids:
					self.luciaModel.grazing_priority_by_herd[herd_id] = scalar(readmap(str(os.path.join(self.arg_LuPy['map_path'], prio_map_file_for_this_month))))

		total_bw_per_pixel = {}	 # map using key "col_row" using _ separator
		total_bw_by_herd = {}



		# find new herds and make roughage intake estimate
		# for livsim in self.livsimInstanceList:
			# if livsim.is_new:
				# livsim.is_new = False
				# any initialization operations for new herds can be performed here (currently a placeholder)

		# the first step is to figure out the total weight of all animals on
		# a given pixel; this will be used to determine the proportion of
		# agb each herd receives
		
		for livsim_model in self.livsimInstanceList:

			grazed_paddock = lupy.grazed_paddock_by_herd[livsim_model.herd_id]
			agb_arr = pcr2numpy(grazed_paddock, np.nan)
			n_cols = agb_arr.shape[1]
			max_val_arg = np.nanargmax(agb_arr)
			update_col = max_val_arg % n_cols
			update_row = max_val_arg // n_cols

			location_key = str(update_col) + ',' + str(update_row)

			for animal in livsim_model.cattle:
				if location_key in total_bw_per_pixel:
					total_bw_per_pixel[location_key] += animal.bw
				else:
					total_bw_per_pixel[location_key] = animal.bw

				if livsim_model.herd_id in total_bw_by_herd:
					total_bw_by_herd[livsim_model.herd_id] += animal.bw
				else:
					total_bw_by_herd[livsim_model.herd_id] = animal.bw



		# now determine the amount of AGB that each herd will receive;
		# this is a total for each day of the month;
		# if there is only one herd on a given pixel, it will receive
		# 100% of the AGB; otherwise, it will receive a proportion based
		# on the total herd body weight; For example: if herd A has 6000 kg of
		# body mass on a given pixel, and herd B has 4000 kg on the same pixel,
		# herd A will receive 60% and herd B 40% of the available pasture

		for livsim_model in self.livsimInstanceList:

			grazed_paddock = lupy.grazed_paddock_by_herd[livsim_model.herd_id]
			agb_arr = pcr2numpy(grazed_paddock, np.nan)
			n_cols = agb_arr.shape[1]
			max_val_arg = np.nanargmax(agb_arr)
			update_col = max_val_arg % n_cols
			update_row = max_val_arg // n_cols

			location_key = str(update_col) + ',' + str(update_row)

			m = pcr2numpy(lupy.grazed_agb_4_livsim, np.nan)	 # [kg / pixel]
			grazed_agb_val = m[update_row, update_col]

			if grazed_agb_val != grazed_agb_val:

				if update_col == 0 and update_row == 0:
					# desert scenario -- no grazing location
					self.print_out_callback("Warning: desert situation encountered -- no grazing location available")
					grazed_agb_val = 0
				else:
					np.set_printoptions(threshold=sys.maxsize)
					msg = "grazed_agb_val is NaN! row/col " + str(update_row) + " " + str(update_col)
					self.print_out_callback(msg)
					print(msg)
					self.print_out_callback("Terminating simulation")
					print(m)
					exit(1)
					
			total_herd_weight = total_bw_by_herd[livsim_model.herd_id]
			total_weight_at_location = total_bw_per_pixel[location_key]


			if total_weight_at_location != 0:
				todays_total_pasture_for_this_herd = ((grazed_agb_val * total_herd_weight) / total_weight_at_location)
				pct_of_pasture_consumed = (100 * total_herd_weight/total_weight_at_location)  # only used for printing -- see lines below
			else:
				todays_total_pasture_for_this_herd = 0
				pct_of_pasture_consumed = 0													# only used for printing -- see lines below

			livsim_model.total_grazed_agb_val += todays_total_pasture_for_this_herd

			self.print_out_callback("grazed_agb_val at col,row " + location_key + " is " + str(grazed_agb_val))
			self.print_out_callback("Herd " + str(livsim_model.herd_id) + " (weight " + str(total_herd_weight) + " kg) is at col,row " + location_key + " our herd gets to consume " + str(todays_total_pasture_for_this_herd))
			self.print_out_callback("Herd " + str(livsim_model.herd_id) + " has grazed a total of " + str(livsim_model.total_grazed_agb_val) + " kg / pixel this month so far; avg/day " + str(livsim_model.total_grazed_agb_val/curr_day))



		self.print_out_callback("dynamic coupling MPMAS LUCIA LIVSIM {} [{}]".format(timeStep,dataExchangeDay))

		#every season beginning we get some initial tables from MPMAS
		if self.check_for_mpmas_run(timeStep):
			self.print_out_callback("##########################")
			self.print_out_callback("##########################")
			self.print_out_callback("RUNNING MPMAS NOW")
			self.print_out_callback("##########################")
			self.print_out_callback("##########################")
			self.run_mpmas(SecondCrop, timeStep, nrTimeSteps)


			old_herd_ids = set([herd.get('herd_id') for herd in self.mpmas_herd_table])


			# this will get the herd, grazing, and feeding tables from MPMAS
			# and store them as self.mpmas_herd_table, self.mpmas_grazing_table, and self.mpmas_feeding_table
			self.get_all_tables_from_mpmas()

			# set mpmas herd table on lupy engine so that it is available to modules for custom processing

			self.luciaModel.mpmas_herd_table = self.mpmas_herd_table
			self.luciaModel.herd_ids = set([herd.get('herd_id') for herd in self.mpmas_herd_table])


			self.update_herd_body_weight_from_mpmas()
			self.merge_mpmas_herd_table_into_livsim()

			self.luciaModel.grazing_priority_by_herd = self.create_priority_maps(self.mpmas_grazing_table)
			
			# for herd_id in self.luciaModel.grazing_priority_by_herd.keys():
			#	  print("PRIO MAP FOR HERD_ID " + herd_id + " ------------------------------- ")
			#	  self.luciaModel.report(self.luciaModel.grazing_priority_by_herd[herd_id], "gpri"+herd_id)
			#	  print(pcr2numpy(self.luciaModel.grazing_priority_by_herd[herd_id], np.nan))
			
			if self.luciaModel.herd_ids != old_herd_ids:
				new_herds = self.luciaModel.herd_ids - old_herd_ids

				for livsim_model in self.livsimInstanceList:

					herd_id = livsim_model.herd_id

					self.herd_movement.calculate_initial_pasture_demand(herd_id, self.luciaModel)
					# self.luciaModel.report(grazed_paddock, livsim_model.herd_id + "gr1p")

					if str(herd_id) in new_herds:

						self.print_out_callback("Herd " + str(livsim_model.herd_id) + " is new; running draft run")
##### THIS IS FOR TESTING ONLY
						self.herd_movement.calculate_initial_pasture_demand(herd_id, self.luciaModel)
#####
						grazed_paddock = lupy.grazed_paddock_by_herd[livsim_model.herd_id]
						# self.luciaModel.report(grazed_paddock, livsim_model.herd_id + "grpd")

						agb_arr = pcr2numpy(grazed_paddock, np.nan)
						n_cols = agb_arr.shape[1]
						max_val_arg = np.nanargmax(agb_arr)
						herd_col = max_val_arg % n_cols
						herd_row = max_val_arg // n_cols
						# print("this is herd_col of the grazed paddock: " + str(herd_col))	 # correct
						# print("this is herd_row of the grazed paddock: " + str(herd_row))	 # correct
##### THIS IS FOR TESTING ONLY (seems to fix the issue of grazed_agb_val = 0 after herd switch)
						self.herd_movement.Grazing(self.luciaModel, lupy)
#####
						m = pcr2numpy(lupy.grazed_agb_4_livsim, np.nan)	 # [kg / pixel]
						print(m)
						grazed_agb_val = m[herd_row, herd_col]
						# self.luciaModel.report(lupy.grazed_agb_4_livsim, livsim_model.herd_id + "grab")
						print(grazed_agb_val)
						if grazed_agb_val != grazed_agb_val:

##### THIS IS FOR TESTING ONLY
							if herd_col == 0 and herd_row == 0:
								# desert scenario -- no grazing location
								self.print_out_callback("Warning: desert situation encountered -- no grazing location available for new herd")
								grazed_agb_val = 0
							else:
								np.set_printoptions(threshold='nan')
								msg = "grazed_agb_val is NaN! row/col " + str(herd_row) + " " + str(herd_col)
								self.print_out_callback(msg)
								print(msg)
								self.print_out_callback("Terminating simulation")
								print(m)
								exit(1)

							# np.set_printoptions(threshold='nan')
							# msg = "grazed_agb_val is NaN! row/col " + str(herd_row) + " " + str(herd_col)


							# self.print_out_callback(msg)
							# print(msg)
							# self.print_out_callback("Terminating simulation")
							# print(m)
							# exit(1)
#####

						livsim_model.total_grazed_agb_val = grazed_agb_val
						self.print_out_callback("For the new herd (location row,col="+str(herd_row)+","+str(herd_col)+"), the estimated grazed_agb_val is " + str(grazed_agb_val) + " on day " + str(self.curr_day_in_month) + " of the current month")
						model_copy = livsim_model.copy()

						dict_livsim_output = model_copy.run_time_step(
													coupling=self,
													lupy=self.luciaModel,
													curr_month=curr_month, 
													curr_year=curr_year, 
													start_year=start_year)

						self.process_livsim_output(model_copy, dict_livsim_output)


#		loopIndex = 0
		LC = 0


#		if self.check_for_livsim_draft_run(timeStep, nrTimeSteps, loopIndex):
		if self.check_for_livsim_draft_run(timeStep, nrTimeSteps, LC):

			if self.coupling == self.COUPLING_LIVSIM:
				self.update_herd_body_weight_from_livsim()

			self.print_out_callback("************")
			self.print_out_callback("************")
			self.print_out_callback("RUNNING LIVSIM DRAFT NOW")
			self.print_out_callback("************")
			self.print_out_callback("************")


			# self.luciaModel.pasture_demand_by_herd = {}
			self.luciaModel.faeces_dm_by_herd = {}
			self.luciaModel.faeces_c_by_herd = {}
			self.luciaModel.faeces_n_by_herd = {}
			self.luciaModel.faeces_p_by_herd = {}
			self.luciaModel.faeces_k_by_herd = {}
			self.luciaModel.faeces_metab_share = {}
			self.luciaModel.faeces_metab_c_by_herd = {}
			self.luciaModel.faeces_struc_c_by_herd = {}
			self.luciaModel.faeces_metab_n_by_herd = {}
			self.luciaModel.faeces_struc_n_by_herd = {}
			self.luciaModel.faeces_metab_p_by_herd = {}
			self.luciaModel.faeces_struc_p_by_herd = {}
			self.luciaModel.urine_n_by_herd = {}
			self.luciaModel.urine_p_by_herd = {}
			self.luciaModel.urine_k_by_herd = {}
			
			for livsim_model in self.livsimInstanceList:

				herd_id = livsim_model.herd_id

				model_copy = livsim_model.copy()

				dict_livsim_output = model_copy.run_time_step(
											   coupling=self,
											   lupy=self.luciaModel,
											   curr_month=curr_month, 
											   curr_year=curr_year, 
											   start_year=start_year)

				self.process_livsim_output(model_copy, dict_livsim_output)


			# calculate total pasture demand
			
			self.luciaModel.total_pasture_demand = self.luciaModel.RainMap * 0

			for livsim_model in self.livsimInstanceList:
				herd_id = livsim_model.herd_id
				self.print_out_callback("For herd " + str(herd_id) + ", LIVSIM reports a pasture demand of " + str(pcr2numpy(self.luciaModel.pasture_demand_by_herd[herd_id], np.nan)))
				self.luciaModel.total_pasture_demand = self.luciaModel.total_pasture_demand + self.luciaModel.pasture_demand_by_herd[herd_id]
				# np.set_printoptions(threshold=sys.maxsize)
				self.print_out_callback("LIVSIM reports a total pasture demand of " + str(pcr2numpy(self.luciaModel.total_pasture_demand, np.nan)))


# 		if self.check_for_livsim_run(timeStep, nrTimeSteps, loopIndex):
		if self.check_for_livsim_run(timeStep, nrTimeSteps, LC):

			if self.coupling == self.COUPLING_LIVSIM:
				self.update_herd_body_weight_from_livsim()

			self.print_out_callback("************")
			self.print_out_callback("************")
			self.print_out_callback("RUNNING LIVSIM NOW")
			self.print_out_callback("************")
			self.print_out_callback("************")


			# self.luciaModel.pasture_demand_by_herd = {}
			self.luciaModel.faeces_dm_by_herd = {}
			self.luciaModel.faeces_c_by_herd = {}
			self.luciaModel.faeces_n_by_herd = {}
			self.luciaModel.faeces_p_by_herd = {}
			self.luciaModel.faeces_k_by_herd = {}
			self.luciaModel.faeces_metab_share = {}
			self.luciaModel.faeces_metab_c_by_herd = {}
			self.luciaModel.faeces_struc_c_by_herd = {}
			self.luciaModel.faeces_metab_n_by_herd = {}
			self.luciaModel.faeces_struc_n_by_herd = {}
			self.luciaModel.faeces_metab_p_by_herd = {}
			self.luciaModel.faeces_struc_p_by_herd = {}
			self.luciaModel.urine_n_by_herd = {}
			self.luciaModel.urine_p_by_herd = {}
			self.luciaModel.urine_k_by_herd = {}
			
			for livsim_model in self.livsimInstanceList:

				herd_id = livsim_model.herd_id

				dict_livsim_output = livsim_model.run_time_step(
											   coupling=self,
											   lupy=self.luciaModel,
											   curr_month=curr_month, 
											   curr_year=curr_year, 
											   start_year=start_year)

				livsim_output = os.path.join(self.luciaModel.getCurrentOutputPath(), '1', 'livsim-output-herd' + str(livsim_model.herd_id) + "-timestep" + str(self.luciaModel.currentTimeStep()) + ".xlsx")
				livsim_model.write_output(file_name=livsim_output)

				self.process_livsim_output(livsim_model, dict_livsim_output)


			# provisional CSV outputter

			rows = None
			for herd in self.livsimInstanceList:
				for cattle in herd.cattle:

					if rows is None:
						rows = []
						output_columns = cattle.output_columns()
						output_columns.insert(0, 'herd_id')
						# header row
						rows.append(output_columns)

					month = 1
					for orig_row in cattle.output_rows:

						row = orig_row
						row['herd_id'] = herd.herd_id
						row['month'] = str(month)
						month = month + 1

						arr = []
						for key in output_columns:
							if key in row:
								arr.append(row[key])
							else:
								if 'id' in row:
									arr.append('N/A')
								else:
									arr.append('')
						rows.append(arr)

			livsim_csv_output = os.path.join(self.luciaModel.getCurrentOutputPath(), 'livsim-dump-timestep' + str(self.luciaModel.currentTimeStep()) + ".csv")

			if rows is None:
				rows = []
			
			import csv
			with open(livsim_csv_output, 'wt') as myfile:
				wr = csv.writer(myfile, quoting=csv.QUOTE_ALL)
				for row in rows:
					wr.writerow(row)


			# calculate total pasture demand
			
			self.luciaModel.total_pasture_demand = self.luciaModel.RainMap * 0

			for livsim_model in self.livsimInstanceList:
				herd_id = livsim_model.herd_id
				self.luciaModel.total_pasture_demand = self.luciaModel.total_pasture_demand + self.luciaModel.pasture_demand_by_herd[herd_id]
				# np.set_printoptions(threshold=sys.maxsize)
				self.print_out_callback("LIVSIM dynamic reports a total pasture demand of " + str(pcr2numpy(self.luciaModel.total_pasture_demand, np.nan)))
	
		return
		
	def send_herd_table(self):
		self.print_out_callback("send herd table from LIVSIM to MPMAS")
		csv_mpmas = convert_livsims_to_mpmas_herd_csv(self.livsimInstanceList, self.print_out_callback)
		self.print_out_callback("LIVSIM TO MPMAS FINAL")
		self.print_out_callback(csv_mpmas)
		self.print_out_callback("LIVSIM TO MPMAS FINAL END")
		self.mpmas_client.sendTable(csv_mpmas)
		self.print_out_callback("send herd table from LIVSIM OK")



	def process_livsim_output(self, livsim_model, dict_livsim_output):

		herd_id = livsim_model.herd_id

		self.print_out_callback("Processing LIVSIM output for herd " + herd_id)
		
		#self.livsim_herd = dict_livsim_output['livsim_herd']
				
		roughage_intake = dict_livsim_output['roughage_intake']
		
		faec_dm = dict_livsim_output['faec_dm']
		faec_n = dict_livsim_output['faec_n']
		faec_p = dict_livsim_output['faec_p']
		faec_k = dict_livsim_output['faec_k']

		# Revision 151: Correct calc faeces_metab_share
		# self.luciaModel.faeces_conc_lig = self.luciaModel.RainMap * scalar(0.15)
		self.luciaModel.faeces_conc_lig = self.luciaModel.RainMap * scalar(0.20)
		
		urinary_n = dict_livsim_output['urinary_n']
		urinary_p = dict_livsim_output['urinary_p']
		urinary_k = dict_livsim_output['urinary_k']
		
		update_row = dict_livsim_output['update_row']  # might be nan
		update_col = dict_livsim_output['update_col']  # might be nan
		
		map_shape = dict_livsim_output['map_shape']

		if np.isnan(update_row):
			self.print_out_callback('update row and col were NaNs')
			return

		# Create all-zero maps
		faeces_dm_map = np.zeros(map_shape)
		faeces_n_map = np.zeros(map_shape)
		faeces_p_map = np.zeros(map_shape)
		faeces_k_map = np.zeros(map_shape)

		# Overwrite update pixel with LIVSIM outputs
		faeces_dm_map[update_row, update_col] = faec_dm
		faeces_n_map[update_row, update_col] = faec_n
		faeces_p_map[update_row, update_col] = faec_p
		faeces_k_map[update_row, update_col] = faec_k
		
		# Converting from kg/pixel/month to Mg/ha/month (should be per day: /30.4)
		# self.luciaModel.Faeces_DM = numpy2pcr(Scalar, Faeces_DM, np.nan) * 10 / cellarea() / 30.4
		self.luciaModel.faeces_dm_by_herd[herd_id] = numpy2pcr(Scalar, faeces_dm_map, np.nan) * 10 / cellarea() / 30.4
		# self.luciaModel.report(self.luciaModel.faeces_dm_by_herd[herd_id], herd_id + "fadm")
		self.luciaModel.faeces_c_by_herd[herd_id] = self.luciaModel.faeces_dm_by_herd[herd_id] * 0.4
		self.luciaModel.faeces_n_by_herd[herd_id] = numpy2pcr(Scalar, faeces_n_map, np.nan) * 10 / cellarea() / 30.4
		self.luciaModel.faeces_p_by_herd[herd_id] = numpy2pcr(Scalar, faeces_p_map, np.nan) * 10 / cellarea() / 30.4
		self.luciaModel.faeces_k_by_herd[herd_id] = numpy2pcr(Scalar, faeces_k_map, np.nan) * 10 / cellarea() / 30.4
			
		# This is the CENTURY approach - there may be sth more specific for faeces
		self.luciaModel.faeces_metab_share[herd_id] = \
		ifthenelse(self.luciaModel.faeces_n_by_herd[herd_id] == 0,
		0, pcraster.max(0, pcraster.min(1, 0.85 - 0.018 * self.luciaModel.faeces_conc_lig / 
		# Revision 151: Correct calc faeces_metab_share
		# self.luciaModel.faeces_n_by_herd[herd_id])))  # []
		(self.luciaModel.faeces_n_by_herd[herd_id] / self.luciaModel.faeces_dm_by_herd[herd_id]))))  # []

		self.luciaModel.faeces_metab_c_by_herd[herd_id] = self.luciaModel.faeces_c_by_herd[herd_id] * self.luciaModel.faeces_metab_share[herd_id]
		self.luciaModel.faeces_struc_c_by_herd[herd_id] = self.luciaModel.faeces_c_by_herd[herd_id] - self.luciaModel.faeces_metab_c_by_herd[herd_id]
		# self.luciaModel.faeces_struc_n_by_herd[herd_id] = self.luciaModel.faeces_struc_c_by_herd[herd_id] / self.luciaModel.CN_Struc
		self.luciaModel.faeces_struc_n_by_herd[herd_id] = self.luciaModel.faeces_struc_c_by_herd[herd_id] / self.luciaModel.lit_struc_cn
		self.luciaModel.faeces_metab_n_by_herd[herd_id] = self.luciaModel.faeces_n_by_herd[herd_id] - self.luciaModel.faeces_struc_n_by_herd[herd_id]
		# self.luciaModel.faeces_struc_p_by_herd[herd_id] = self.luciaModel.faeces_struc_c_by_herd[herd_id] / self.luciaModel.CP_Struc
		self.luciaModel.faeces_struc_p_by_herd[herd_id] = self.luciaModel.faeces_struc_c_by_herd[herd_id] / self.luciaModel.lit_struc_cp
		self.luciaModel.faeces_metab_p_by_herd[herd_id] = self.luciaModel.faeces_p_by_herd[herd_id] - self.luciaModel.faeces_struc_p_by_herd[herd_id]
	
	# ------ Urine inputs, plant available	----------------------------------------------
	
		urine_n_map = np.zeros(map_shape)
		urine_p_map = np.zeros(map_shape)
		urine_k_map = np.zeros(map_shape)
		
		urine_n_map[update_row, update_col] = urinary_n
		urine_p_map[update_row, update_col] = urinary_p
		urine_k_map[update_row, update_col] = urinary_k
		
		self.luciaModel.urine_n_by_herd[herd_id] = numpy2pcr(Scalar, urine_n_map, np.nan) * 10 / cellarea() / 30.4
		self.luciaModel.urine_p_by_herd[herd_id] = numpy2pcr(Scalar, urine_p_map, np.nan) * 10 / cellarea() / 30.4
		self.luciaModel.urine_k_by_herd[herd_id] = numpy2pcr(Scalar, urine_k_map, np.nan) * 10 / cellarea() / 30.4

		past_con_map = np.zeros(map_shape)
		print("rough_in = " + str(roughage_intake))
		past_con_map[update_row, update_col] = roughage_intake	# kg / herd / month # ?? this is not where the herd will be next.
		# self.luciaModel.PastureConsumption = numpy2pcr(Scalar, past_con_map, np.nan) * 10 / cellarea() / 30.4
		# 10 / cellarea() / 30.4 converts nonspatial kg/month to [Mg / ha / day]
		# SC = 0



		# self.luciaModel.total_pasture_demand = self.luciaModel.RainMap * 0
		# # print(self.luciaModel.mpmas_herd_table)
		# all_herd_ids = set([herd.get('herd_id') for herd in self.luciaModel.mpmas_herd_table])
		# for herd_id in all_herd_ids:
		#	  self.luciaModel.pasture_demand_by_herd[herd_id] = \
		#	  numpy2pcr(Scalar, past_con_map, np.nan) * 10 / cellarea() / 30.4
		#	  self.luciaModel.report(self.luciaModel.pasture_demand_by_herd[herd_id], "pbdem" + herd_id)

		#	  self.luciaModel.total_pasture_demand = self.luciaModel.total_pasture_demand + self.luciaModel.pasture_demand_by_herd[herd_id]
		#	  self.luciaModel.report(self.luciaModel.total_pasture_demand, "pbdem")


		# print(self.luciaModel.mpmas_herd_table)
		self.luciaModel.pasture_demand_by_herd[herd_id] = numpy2pcr(Scalar, past_con_map, np.nan) * 10 / cellarea() # * 10 / cellarea converts kg / pixel to Mg / ha 
		# self.luciaModel.report(self.luciaModel.pasture_demand_by_herd[herd_id], herd_id + "pd2c")
		return

	def update_pasture_demand_map(self, livsim, roughage_intake_kg):
		herd_id = livsim.herd_id

		grazed_paddock = self.luciaModel.grazed_paddock_by_herd[livsim.herd_id]
		agb_arr = pcr2numpy(grazed_paddock, np.nan)

		n_cols = agb_arr.shape[1]
		max_val_arg = np.nanargmax(agb_arr)
		update_col = max_val_arg % n_cols
		update_row = max_val_arg // n_cols

		map_shape = agb_arr.shape
		past_con_map = np.zeros(map_shape)
		past_con_map[update_row, update_col] = roughage_intake_kg
		self.luciaModel.pasture_demand_by_herd[herd_id] = numpy2pcr(Scalar, past_con_map, np.nan) * 10 / cellarea() # * 10 / cellarea converts kg / pixel to Mg / ha 

	#
	# get_all_tables_from_mpmas() gets the herd, grazing, and feeding tables from MPMAS
	# and stores them as self.mpmas_herd_table, self.mpmas_grazing_table, and self.mpmas_feeding_table
	#

	def get_all_tables_from_mpmas(self):

		self.print_out_callback("Receiving tables from MPMAS")
		myTable = self.mpmas_client.receiveTable()
		if myTable:
			# Herd table from MPMAS
			self.print_out_callback("Herd Table From MPMAS -------")
			self.mpmas_herd_table = convert_csv_to_list(myTable)
			self.print_out_callback(str(myTable))
			#self.print_out_callback(str(self.mpmas_herd_table))
			
		myTable = self.mpmas_client.receiveTable()
		if myTable:
			# MPMAPS an LUCIA (Pixel auf dem die Herde steht
			self.print_out_callback("Grazing Table From MPMAS -------")
			self.mpmas_grazing_table = convert_csv_to_list(myTable)
			self.print_out_callback(str(myTable))
			#self.print_out_callback(str(self.mpmas_grazing_table))
		myTable = self.mpmas_client.receiveTable()
		if myTable:
			# Feed_Quality Sheet aus dem EXCEL
			self.print_out_callback("Feeding Table from MPMAS -------")
			self.mpmas_feeding_table = convert_csv_to_list(myTable)
			self.print_out_callback(str(myTable))
			#self.print_out_callback(str(self.mpmas_feeding_table)) 
			
		self.print_out_callback("Completed table transfer from MPMAS")
			
	def update_herd_body_weight_from_mpmas(self):

		body_weight_by_herd = {}
		for animal in self.mpmas_herd_table:
			herd_id = animal['herd_id']
			bw = float(animal['bw'])			
			if herd_id not in body_weight_by_herd:
				body_weight_by_herd[herd_id] = 0
			body_weight_by_herd[herd_id] += bw

		self.print_out_callback("BODY WEIGHTS BY HERD (VIA MPMAS)")
		self.print_out_callback(str(body_weight_by_herd))
		self.herd_movement.update_body_weight_by_herd(body_weight_by_herd)

	def update_herd_body_weight_from_livsim(self):
		# this is only used in a coupling scenario which doesn't include MPMAS
		body_weight_by_herd = {}


		for livsim in self.livsimInstanceList:

			# old version of LIVSIM uses 'cows'; new version calls it 'cattle'
			animals = getattr(livsim, 'cattle', None)
			if animals is None:
				animals = getattr(livsim, 'cows', None)

			bw = 0
			for animal in animals:
				bw = bw + animal.bw
			
			body_weight_by_herd[livsim.herd_id] = bw

		self.print_out_callback("BODY WEIGHTS BY HERD (VIA LIVSIM)")
		self.print_out_callback(str(body_weight_by_herd))
		self.herd_movement.update_body_weight_by_herd(body_weight_by_herd)


	def cast_to_bool(self, val):
		return val in [True, '1', 1]
	

	def create_livsim_herd(self, herd_id):

		self.print_out_callback("Initializing LIVSIM")
		self.pylivsim_input_path = os.path.join(self.arg_LuPy['map_path'], 'input_pyLivSim.xlsx')

		nrTimeSteps = int(self.arg_LuPy["End="])
		livsim_length_years = (nrTimeSteps // 365)
		if (nrTimeSteps % 365) != 0:
			livsim_length_years = livsim_length_years + 1

		initial_herd_management_table = {
			'max_age_cows':			 int(self.mpmas_herd_management_table[0]['max_age_cows']),
			'target_herd':			 int(self.mpmas_herd_management_table[0]['target_herd']),
			'max_bulls':			 int(self.mpmas_herd_management_table[0]['max_bulls']),
			'max_lact':				 int(self.mpmas_herd_management_table[0]['max_lact']),
			'max_open':				 int(self.mpmas_herd_management_table[0]['max_open']),
			'replacement_age_bulls': int(self.mpmas_herd_management_table[0]['replacement_age_bulls'])
		}

		herd = LivsimExtended(self.pylivsim_input_path, 
								sim_length=livsim_length_years,
								GHG=True,
								herd_management_table=initial_herd_management_table,
								animal_id_generator_callback=self.animal_id_generator_callback,
								print_callback=self.print_out_callback,
								herd_from_extern=self.mpmas_herd_table,
								herd_id=str(herd_id))
		herd.is_new = True
		return herd

	def merge_mpmas_herd_table_into_livsim(self):
		if self.coupling != self.COUPLING_MPMAS_LIVSIM:
			return

		# step 1 - create herds objects that are not already existent
		new_herd_ids = set()

		# determine which herds MPMAS is reporting
		for animal in self.mpmas_herd_table:
			herd_id = int(animal['herd_id'])
			new_herd_ids.add(herd_id)

		# figure out which herds need to be added
		for livsim in self.livsimInstanceList:
			herd_id = int(livsim.herd_id)
			if herd_id in new_herd_ids:
				new_herd_ids.remove(herd_id)

		for herd_id in list(new_herd_ids):
			self.print_out_callback("Setting up new LIVSIM herd object with herd id " + str(herd_id))
			herd = self.create_livsim_herd(herd_id)
			self.livsimInstanceList.append(herd)

		# determine highest MPMAS animal id we've seen
		# this will be used in the new animal id generator
		for animal in self.mpmas_herd_table:
			animal_id = int(animal['id'])
			self.highest_animal_id_seen = max([self.highest_animal_id_seen, animal_id])

		# step 2 - add/remove/update animals
		animals_handled = set()

		for animal in self.mpmas_herd_table:

			self.print_out_callback("Merging animal " + str(animal['id']) + " into LIVSIM")

			animal_id = int(animal['id'])
			animal_herd_id = int(animal['herd_id'])

			animals_handled.add(animal_id)

			# find the herd that the animal is currently in
			current_herd = None
			for livsim in self.livsimInstanceList:
				if livsim.herd_contains_animal(animal_id):
					current_herd = livsim
					break
			
			# if the animal doesn't exist yet in LIVSIM, add it
			if current_herd is None:
				# animal doesn't exist yet in LIVSIM
				for livsim in self.livsimInstanceList:
					if int(livsim.herd_id) == animal_herd_id:
						self.print_out_callback("Haven't seen this animal before...adding it to herd id " + str(livsim.herd_id))
						livsim.add_animal(	id=int(animal['id']),
											breed=animal['breed'],
											sex=int(animal['sex']),
											age=float(animal['age']),
											bw=float(animal['bw']),
											gestating=self.cast_to_bool(animal['gestating']),
											lactating=self.cast_to_bool(animal['lactating']),
											pregind=float(animal['pregind']),
											calvind=float(animal['calvind']),
											lactind=float(animal['lactind']),
											weeks_in_gestation=int(animal['weeks_in_gestation']),
											damid=int(animal['damid']))
						if int(animal['removed']) == 1:
							livsim.set_animal_as_replaced(int(animal['id']))
							self.print_out_callback("Animal is set as 'removed'")
						break
			else:
				# animal exists in LIVSIM; is it in the right herd already?
				if animal_herd_id == int(current_herd.herd_id):
					self.print_out_callback("Updating animal " + str(animal['id']) + ", which is in herd " + str(current_herd.herd_id))
					# yes, just update it
					current_herd.update_animal( id=int(animal['id']),
										breed=animal['breed'],
										sex=int(animal['sex']),
										age=float(animal['age']),
										bw=float(animal['bw']),
										gestating=self.cast_to_bool(animal['gestating']),
										lactating=self.cast_to_bool(animal['lactating']),
										pregind=float(animal['pregind']),
										calvind=float(animal['calvind']),
										lactind=float(animal['lactind']),
										weeks_in_gestation=int(animal['weeks_in_gestation']),
										damid=int(animal['damid']),
										replace=int(animal['removed']))
					if int(animal['removed']) == 1:
						current_herd.set_animal_as_replaced(int(animal['id']))
						self.print_out_callback("Animal is set as 'removed'")
				else:
					# no, the animal moved from one herd to another;

					# first, remove it from the old herd
					current_herd.remove_animal_from_herd(animal_id)

					# then add it to the new herd
					for livsim in self.livsimInstanceList:
						if int(livsim.herd_id) == animal_herd_id:
							self.print_out_callback("Moving animal " + str(animal['id']) + " from herd " + str(current_herd.herd_id) + " to " + str(animal_herd_id))

							livsim.add_animal(	id=int(animal['id']),
												breed=animal['breed'],
												sex=int(animal['sex']),
												age=float(animal['age']),
												bw=float(animal['bw']),
												gestating=self.cast_to_bool(animal['gestating']),
												lactating=self.cast_to_bool(animal['lactating']),
												pregind=float(animal['pregind']),
												calvind=float(animal['calvind']),
												lactind=float(animal['lactind']),
												weeks_in_gestation=int(animal['weeks_in_gestation']),
												damid=int(animal['damid']))
							if int(animal['removed']) == 1:
								livsim.set_animal_as_replaced(int(animal['id']))
								self.print_out_callback("Animal is set as 'removed'")
							break

		# next, remove any animals from the LIVSIM models which MPMAS does not mention to us
		for livsim in self.livsimInstanceList:
			# old version of LIVSIM uses 'cows'; new version calls it 'cattle'
			animals = getattr(livsim, 'cattle', None)
			if animals is None:
				animals = getattr(livsim, 'cows', None)

			animals_to_remove = []

			for animal in animals:
				animal_id = int(animal.id)

				if animal_id in animals_handled:
					pass
				else:
					animals_to_remove.append(animal_id)

			for animal_id in animals_to_remove:
				self.print_out_callback("Removing animal " + str(animal_id) + " from herd " + str(livsim.herd_id) + " because it was no longer mentioned by MPMAS")
				livsim.remove_animal_from_herd(animal_id)


		# finally, remove any herd objects that MPMAS no longer mentions
		mpmas_herd_ids = set()

		# determine which herds MPMAS is reporting
		for animal in self.mpmas_herd_table:
			herd_id = int(animal['herd_id'])
			mpmas_herd_ids.add(herd_id)

		# figure out which herds need to be removed
		herds_to_remove = set()
		for livsim in self.livsimInstanceList:
			herd_id = int(livsim.herd_id)
			if herd_id in mpmas_herd_ids:
				pass
			else:
				herds_to_remove.add(herd_id)

		for herd_id in list(herds_to_remove):
			self.print_out_callback("Removing LIVSIM herd object with herd id " + str(herd_id) + " because it was no longer mentioned by MPMAS")
			
			idx = 0
			for livsim in self.livsimInstanceList:
				if int(livsim.herd_id) == herd_id:
					self.livsimInstanceList.pop(idx)
					self.print_out_callback("Removed herd id " + str(herd_id))
					break
				idx = idx + 1



	#
	# create_priority_maps() scans the row/col structure passed as mpmas_grazing_table
	# and creates a dictionary priority maps, keyed by herd_id
	#
	# the return value is a dictionary of pcraster maps, one per each herd

	def create_priority_maps(self, mpmas_grazing_table):

		# create priority map from MPMAS grazing table

		#empty_map = self.luciaModel.RainMap * 0
		empty_map = scalar(self.luciaModel.AreaMap) * 0
		empty_arr = pcr2numpy(empty_map, np.nan)
		# print(empty_arr)

		prio_by_herd = {}
		self.luciaModel.grazing_priority_by_herd = {}
		for row in mpmas_grazing_table:
			herd_id = row['herd_id']

			x = int(row['pixel_x']) # both numpy and mpmas use zero-based offsets
			y = int(row['pixel_y']) # both numpy and mpmas use zero-based offsets
			priority = int(row['priority'])
			# print("this is row " + str(row) + ", x is " + str(x) + ", y is " + str(y) + ", priority is " + str(priority))	 

			# if an entry for this herd_id is not yet in our
			# prio_by_herd dictionary, add it

			if herd_id not in prio_by_herd:
				prio_by_herd[herd_id] = empty_arr.copy()
			
			# add the priority value
			row_count = len(prio_by_herd[herd_id])
			prio_by_herd[herd_id][row_count-y-1,x] = priority

		# convert numpy to pcr
		for herd_id in prio_by_herd.keys():
			prio_by_herd[herd_id] = numpy2pcr(Scalar, prio_by_herd[herd_id], np.nan)
			prio_by_herd[herd_id] = prio_by_herd[herd_id] + empty_map	# is the + empty_map needed?
			self.luciaModel.report(prio_by_herd[herd_id], herd_id + "p")

			# # print(prio_by_herd[herd_id])
			#prio_by_herd[herd_id] = numpy2pcr(Scalar, prio_by_herd[herd_id], np.nan)
			#self.luciaModel.prio_by_herd[herd_id] = prio_by_herd[herd_id] + empty_map

		return prio_by_herd

	def send_grassland_status_map(self, dataExchangeDay):
		self.print_out_callback("send grassland status map")
		# self.print_out_callback("HACK 2 HACK 2 HACK 2")
		# hard coded? miss match of names is causing problems
		# maps_list = ['cCovSCD']
		# maps_list = ['agbMAS']
		maps_list = ['edWMAS']
		# maps_list = ['edCPagb']

		for map_name in maps_list:
			try:
				map_file = self.get_mpmas_client_map_name(dataExchangeDay, map_name)
				path = os.path.join(os.getcwd(), "1")
				theMap = self.convert_map_to_ascii(path, map_file)
				self.mpmas_client.sendAsciiMap(os.path.join(path, theMap))
				self.my_sleep(3)
			except (IOError):
				self.print_out_callback("Failed to load map {}".format(os.path.join(path, map_file)))
				# This will not be needed as the map series will be auto-created once MLL == True
				# self.print_out_callback("Have you selected to create this MAP in the LUCIA GUI Outputs TAB ?")
				self.stopModel()
				time.sleep(3)
				return 

	def run_mpmas(self, secondCrop, timeStep, nrTimeSteps ):
		self.print_out_callback("RUN MPMAS......")
		try:
			if self.mpmas_client:
				# Those maps will be generated inside LUCIMasterIC
				maps_list = ['monYSC', 'monYIC']
# the following 4 lines need to be replaced with the one above - with all consequences for MPMAS
				# if secondCrop == 1:
				#	  maps_list = ['firYMAS', 'secYMAS']
				# if secondCrop == 0:
				#	  maps_list = ['yCSCD']
				for map_name in maps_list:
					try:
						map_file = self.get_mpmas_client_map_name(timeStep, map_name)
						path = os.path.join(os.getcwd(), "1")
						theMap = self.convert_map_to_ascii(path, map_file)
						self.mpmas_client.sendAsciiMap(os.path.join(path, theMap))
						self.my_sleep(3)
					except (IOError):
						self.print_out_callback("Failed to load map {}".format(os.path.join(path, map_file)))
						# This will not be needed as the map series will be auto-created once MLL == True
						# self.print_out_callback("Have you selected to create this MAP in the LUCIA GUI Outputs TAB ?")
						self.stopModel()
						time.sleep(3)
						return
				
				self.send_herd_table()
  
				self.send_grassland_status_map(timeStep)
				
				if timeStep < nrTimeSteps:
					time.sleep(1)
					self.mpmas_client.sendMessage("STARTED");
					self.print_out_callback(" client wait for map")
					inMap_file = self.mpmas_client.receiveAsciiMap()
					#we need to check the future. 
					#we always run this at the end of a LUCIA day
					#the map we get from MPMAS must be named for the next day
					#example: ExchangeDay is the 3. Then MPMAS must run at the End of day 3 before day 4 and
					#produce a map for the 4rd time step ...
					#this is way I add 1 here
					ascii_map_name = "mpmas_LU{0}.txt".format(timeStep + 1)
					with open(ascii_map_name, 'w') as inMap:
						inMap.write(inMap_file)
					
#					  fix_floats_in_ASCII_to_mapy(os.getcwd(), ascii_map_name)
					self.convert_ascii_to_map(os.getcwd(), ascii_map_name)
					
					self.luciaModel.setCouplingMapNameFromMPMAS(ascii_map_name.replace('txt', 'map'))
			else:
				pass  # this model should run another timestep

		except (socket.error) as e:
			self.print_out_callback("{}".format(e))
			self.stopModel()
	
	def check_for_mpmas_run(self, timeStep):
		if self.coupling == self.COUPLING_MPMAS or self.coupling == self.COUPLING_MPMAS_LIVSIM:
			(curr_day, curr_month, curr_year, start_year) = self.get_current_date(timeStep)	 
			if curr_day == 1 and timeStep > 1:
				return True
			else:
				return False
		else:
			return False

# 	def check_for_livsim_draft_run(self, timeStep, nrTimeSteps, loopIndex):
	def check_for_livsim_draft_run(self, timeStep, nrTimeSteps, LC):
		(curr_day, curr_month, curr_year, start_year) = self.get_current_date(timeStep)
		# exchange or first LIVSIM run should be 
		
		if curr_day == 1 and timeStep == 1:
			return True
		else:
			return False

			   
#	def check_for_livsim_run(self, timeStep, nrTimeSteps, loopIndex):
	def check_for_livsim_run(self, timeStep, nrTimeSteps, LC):

		(curr_day, curr_month, curr_year, start_year) = self.get_current_date(timeStep)
		# exchange or first LIVSIM run should be 
			
		if curr_day == 28:
			return True
		else:
			return False
