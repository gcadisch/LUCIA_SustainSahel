#!/usr/bin/python2.7
# -*- coding: utf-8 -*-
import os
import subprocess

def __init__(self):
    print("nothing")

def execute(cmd):
    print("Run command: " + str(cmd))
    popen = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, universal_newlines=True)
    self.print_out_callback(60 * '+')
    for stdout_line in iter(popen.stdout.readline, ""):
        yield stdout_line
    popen.stdout.close()
    return_code = popen.wait()
           
    if return_code:
        print("An error with a subprocess call has occurred")

def define_map():
    map_path = "H:\Savanna friends\Modelling\Case studies\Savanna_CaseStudy_Borana_large_Test\Baseline\maps\Outputs"
    output_map_stub = os.path.join(map_path, "wSCD0000")
    timestep = 0
    runtime = 12
    for i in range(runtime):
    	timestep += 1
    	map_file = output_map_stub + "." '{:03d}'.format(timestep)
    	map_file_ascii = output_map_stub + str(timestep) + ".txt"
    	map2asc_path = "C:\Program Files (x86)\pcraster-4.0.2_x86-32"
    	command = os.path.join(map2asc_path, "bin", "map2asc.exe")
    	cmd = [command, "-a", "-m", "-1", "-s", " ", map_file, map_file_ascii]
    	# cmd = str(command) + " " + map_file + " " + map_file_ascii
    	execute(cmd)
define_map()
print("Done")