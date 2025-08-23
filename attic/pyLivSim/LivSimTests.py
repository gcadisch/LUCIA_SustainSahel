# -*- coding: utf-8 -*-
"""
Created on Mon Sep  1 15:51:58 2014

@author: Zijls004
"""
from __future__ import division

import unittest
import random

import numpy as np

from InitLivSim import InitLivSim
from Cattle import Cow
from LivSim import Herd

class LivsimTests(unittest.TestCase):

    def setUp(self):
        # Initialize LivSim
        init_livsim = InitLivSim()
        # Initialize herd
        self.herd = Herd(init_livsim=init_livsim, sim_length=1)
        self.cow_data = {
            'id': 0,
            'sex': 1,
            'breed': 'Friesian',
            'damid': -999,
            'age': 4,
            'bw': 200,
            'gestating': False,
            'lactating': False,
            'pregind': 0,
            'lactind': 0,
            'calvind': 0
        }
        feed = {}
        # forages
        feed['rough_dm'] = 1
        feed['rough_me'] = 1
        feed['rough_ge'] = 1
        feed['rough_fme'] = 1
        feed['rough_cp'] = 1
        feed['rough_adin'] = 1
        feed['rough_dmd'] = 500
        feed['rough_a'] = 1
        feed['rough_b'] = 1
        feed['rough_c'] = 1
        feed['rough_ndf'] = 1
        feed['rough_p'] = 1
        feed['rough_k'] = 1
        # concentrates
        feed['conc_dm'] = 1
        feed['conc_me'] = 1
        feed['conc_ge'] = 1
        feed['conc_fme'] = 1
        feed['conc_cp'] = 1
        feed['conc_adin'] = 1
        feed['conc_dmd'] = 500
        feed['conc_a'] = 1
        feed['conc_b'] = 1
        feed['conc_c'] = 1
        feed['conc_ndf'] = 1
        feed['conc_p'] = 1
        feed['conc_k'] = 1
        # mp for forages
        feed['rough_qdprot'] = 1
        feed['rough_sdprot'] = 1
        feed['rough_erdp'] = 1
        feed['rough_mcprot'] = 1
        feed['rough_mcprot'] = 1
        feed['rough_mtprot'] = 1
        feed['rough_dmtprot'] = 1
        feed['rough_udprot'] = 1
        feed['rough_duprot'] = 1
        feed['rough_mprot'] = 1
        # mp for concentrates
        feed['conc_qdprot'] = 1
        feed['conc_sdprot'] = 1
        feed['conc_erdp'] = 1
        feed['conc_mcprot'] = 1
        feed['conc_mcprot'] = 1
        feed['conc_mtprot'] = 1
        feed['conc_dmtprot'] = 1
        feed['conc_udprot'] = 1
        feed['conc_duprot'] = 1
        feed['conc_mprot'] = 1
        self.feed = feed

        # System variables
        sys = {}
        sys['tolly'] = 1E-3
        self.sys = sys

        # Time related variables
        timer = {}
        timer['simulation_length'] = 12                                 # length of simulation in years
        timer['month_step'] = 1/12                                      # month step (years)
        timer['delta_t'] = 1                                            # time step of integration (months)
        timer['y_len'] = 365                                            # length of a year (days)
        timer['t_factor'] = 365 / 12                                    # exact number of days in a month
        timer['age_step'] = timer['month_step'] * timer['delta_t']     # the rate at which a cow ages is a function of the month step and the timestep of integration
        self.timer = timer

    def tearDown(self):
        init_livsim = []
        self.herd = {}
        self.cow_data = {}
        feed = {}
        sys = {}
        timer = {}

    def test_interpolate(self):
        data = np.matrix([[0, 0], [5, 0], [10, 5], [15, 10], [20, 10]])
        #data = np.matrix([[0, 5, 10, 15, 20], [0, 0, 5, 10, 10]])
        x = data[:, 0]
        y = data[:, 1]
        afrc, param = self.herd.assign_breed_values(sex=1, breed='Friesian')
        cow = Cow(cow_data=self.cow_data, afrc=afrc, param=param, nb_timesteps=12)
        res = cow.interpolate(x, y, x_value=12.5)
        self.assertEqual(7.5, res)

    def test_mortality_expect_0(self):
        afrc, param = self.herd.assign_breed_values(sex=1, breed='Friesian')
        cow = Cow(new_born=False, cow_data=self.cow_data, afrc=afrc, param=param, nb_timesteps=12)
        cow.mortality()
        self.assertEqual(0, cow.death)

    def test_mortality_expect_1_old_age(self):
        afrc, param = self.herd.assign_breed_values(sex=1, breed='Friesian')
        cow = Cow(new_born=False, cow_data=self.cow_data, afrc=afrc, param=param, nb_timesteps=12)
        cow.age = 20
        cow.mortality()
        self.assertEqual(1, cow.death)

    def test_mortality_random(self):
        afrc, param = self.herd.assign_breed_values(sex=1, breed='Friesian')
        cow = Cow(new_born=False, cow_data=self.cow_data, afrc=afrc, param=param, nb_timesteps=12)
        cow.age = 17.5
        cow.randnbmort = 0.5
        cow.mortality()
        if cow.rand_mort <= cow.proba_death:
            self.assertEqual(1, cow.death)
        else:
            self.assertEqual(0, cow.death)

    def test_manure(self):
        afrc, param = self.herd.assign_breed_values(sex=1, breed='Friesian')
        cow = Cow(new_born=False, cow_data=self.cow_data, afrc=afrc, param=param, nb_timesteps=12)
        cow.input_rough_dm = 10
        cow.input_conc_dm = 5
        cow.manure(feed=self.feed)
        self.assertEqual(cow.faec_dm, 7.5)
        self.assertEqual(cow.faec_n, 0.175)

    def test_weight_loss_energy(self):
        afrc, param = self.herd.assign_breed_values(sex=1, breed='Friesian')
        cow = Cow(new_born=False, cow_data=self.cow_data, afrc=afrc, param=param, nb_timesteps=12)
        cow.parameters(feed=self.feed, timer=self.timer)
        # Initialize a cow
        cow.age = 3
        cow.bw = 400
        cow.min_bw_age_comb = 138
        cow.average_bw = 334.5
        cow.afrc['km'] = 0.573
        cow.need_energy_walking = 0.0015
        # Too little energy, too much protein
        cow.input_me = 1000
        input_old = cow.input_me
        cow.input_mp = 10
        # Calculate weight loss needed to compensate lack of energy
        cow.weight_loss(sys=self.sys, timer=self.timer)
        # Check the result
        self.assertAlmostEqual(cow.needs_energy-input_old, -cow.change_in_bw*cow.afrc['evlo'], delta=self.sys['tolly']*cow.needs_energy)

    def test_weight_loss_protein(self):
        afrc, param = self.herd.assign_breed_values(sex=1, breed='Friesian')
        cow = Cow(new_born=False, cow_data=self.cow_data, afrc=afrc, param=param, nb_timesteps=12)
        cow.parameters(feed=self.feed, timer=self.timer)
        # Initialize a cow
        cow.age = 3
        cow.bw = 400
        cow.min_bw_age_comb = 138
        cow.average_bw = 334.5
        cow.afrc['km'] = 0.573
        cow.need_energy_walking = 0.0015
        # Too much energy, too little protein
        cow.input_me = 20000
        cow.input_mp = 2.5
        input_old = cow.input_mp
        # Calculate weight loss needed to compensate lack of protein
        cow.weight_loss(sys=self.sys, timer=self.timer)
        # Check the result
        self.assertAlmostEqual(cow.needs_protein-input_old, -cow.change_in_bw*cow.afrc['mpg']/1000, delta=self.sys['tolly']*cow.needs_protein)

    def test_weight_loss_both(self):
        afrc, param = self.herd.assign_breed_values(sex=1, breed='Friesian')
        cow = Cow(new_born=False, cow_data=self.cow_data, afrc=afrc, param=param, nb_timesteps=12)
        cow.parameters(feed=self.feed, timer=self.timer)
        # Initialize a cow
        cow.age = 3
        cow.bw = 400
        cow.min_bw_age_comb = 138
        cow.average_bw = 334.5
        cow.afrc['km'] = 0.573
        cow.need_energy_walking = 0.0015
        # Too little energy, too little protein
        cow.input_me = 1000
        cow.input_mp = 2.5
        cow.maintenance_requirements(timer=self.timer)
        need_me = cow.needs_energy
        need_mp = cow.needs_protein
        input_me_old = cow.input_me
        input_mp_old = cow.input_mp
        # Calculate weight loss needed to compensate lack of energy
        cow.weight_loss(sys=self.sys, timer=self.timer)
        # Check the result
        if input_me_old / need_me < input_mp_old / need_mp:
            self.assertAlmostEqual(cow.needs_energy-input_me_old, -cow.change_in_bw*cow.afrc['evlo'], delta=self.sys['tolly']*cow.needs_energy)
        else:
            self.assertAlmostEqual(cow.needs_protein-input_mp_old, -cow.change_in_bw*cow.afrc['mpg']/1000, delta=self.sys['tolly']*cow.needs_protein)

    # TODO: add weight loss test where animal dies
    # TODO: add weight loss test for lactating animals where milk yield is unaffected
    # TODO: add weight loss test for lactating animals where milk yield is reduced
    # TODO: add weight loss test for lactating animals where milk yield is stopped

    #
    # TODO: add little growth test where energy limits growth
    # TODO: add little growth test where protein limits growth


class FieldTests(unittest.TestCase):
    def setUp(self):
        pass

if __name__ == '__main__':
    unittest.main()
