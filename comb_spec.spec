# -*- mode: python -*-

block_cipher = None

import os
import sys

#sys.path = [x for x in sys.path if not '/usr/' in x[:5]]
sys.path.append('./src/lupy/')
sys.path.append('./pcraster/x86_64-win64-windows/python')
sys.setrecursionlimit(5000)

#data_files = [('./libs/*.*', '.')]
data_files = [('./pcraster/x86_64-win64-windows/lib/*.*','.')]

parse_a = Analysis([os.path.join(os.curdir, 'src/lupy/lu_arg_parse.py')],
             pathex=[os.path.join(os.curdir, 'src/lupy'), 
                     os.path.join(os.curdir, 'src'),
                     os.path.join(os.curdir, 'pcraster/x86_64-win64-windows/python')],
             binaries=None,
             datas=data_files,
             hiddenimports=['pcraster', 'lucia', 'initial_ic_part', 'pathos'],
             hookspath=[],
             runtime_hooks=[],
             excludes=[],
             win_no_prefer_redirects=False,
             win_private_assemblies=False,
             cipher=block_cipher)

pure_removal_list = ["alabaster", "babel", "certifi", "docutils", "IPython", 
                     "jsonschema", "lib2to3", "OpenGL", "requests", "qt4_plugins",
                     "sphinx", "sphinx_rtd_theme", "zmq", "PIL", "numexpr", 
                     "bottleneck", "cython", "Cython", "statsmodel", "cvxopt", "jinja2"]

datas_removal_list = ["alabaster", "babel", "certifi", "docutils", "IPython"
                      "jsonschema", "lib2to3", "OpenGL", "qt4_plugins", "requests"
                      "sphinx", "sphinx_rtd_theme", "zmq", "jinja2"]

binaries_removal_list = ["_bsddb", "_cffi_backend", "hdf5.dll"
                         "cvxopt", "cython", "Cython", "mldd", "numexpr", 
                         "PIL", "statsmodel", "jinja2"]
                         
for _removal in pure_removal_list:
    parse_a.pure = [x for x in parse_a.pure if not x[0].startswith(_removal)]

for _data in datas_removal_list:
    parse_a.datas = [x for x in parse_a.datas if not x[0].startswith(_data)]
    
for _binary in binaries_removal_list:
    parse_a.binaries = [x for x in parse_a.binaries if not x[0].startswith(_binary)]

lucia_a = Analysis(['LUCIA.pyw'],
             pathex=[os.curdir, 
                     os.path.join(os.curdir, 'src'), 
                     os.path.join(os.curdir, 'src/lupy'),
                     os.path.join(os.curdir, 'pcraster/x86_64-win64-windows/python')],
             binaries=None,
             datas=data_files,
             hiddenimports=['pcraster', 'pathos', 'lucia', 'initial_ic_part'],
             hookspath=[],
             runtime_hooks=[],
             excludes=[],
             win_no_prefer_redirects=False,
             win_private_assemblies=False,
             cipher=block_cipher)

for _removal in pure_removal_list:
    lucia_a.pure = [x for x in lucia_a.pure if not x[0].startswith(_removal)]

for _data in datas_removal_list:
    lucia_a.datas = [x for x in lucia_a.datas if not x[0].startswith(_data)]
    
for _binary in binaries_removal_list:
    lucia_a.binaries = [x for x in lucia_a.binaries if not x[0].startswith(_binary)]

if os.name == 'nt':
    ext = '.exe'
elif os.name == 'posix':
    ext = ''
else:
    raise OSError('Lucia not configured to run on os:', os.name)

MERGE((lucia_a, 'LUCIA', os.path.join('LUCIA', 'LUCIA' + ext)),
      (parse_a, 'lu_arg_parse', os.path.join('LUCIA', 'lu_arg_parse' + ext)))

lucia_pyz = PYZ(lucia_a.pure, lucia_a.zipped_data,
             cipher=block_cipher)

parse_pyz = PYZ(parse_a.pure, parse_a.zipped_data,
             cipher=block_cipher)
             
lucia_exe = EXE(lucia_pyz,
          lucia_a.scripts,
          exclude_binaries=True,
          name='LUCIA',
          debug=False,
          strip=False,
          upx=True,
          console=True,
      icon=r"./pictures/logo.ico")

parse_exe = EXE(parse_pyz,
          parse_a.scripts,
          exclude_binaries=True,
          name='lu_arg_parse',
          debug=False,
          strip=False,
          upx=True,
          console=True)
          
lucia_coll = COLLECT(lucia_exe,
               lucia_a.binaries,
               lucia_a.zipfiles,
               lucia_a.datas,
               strip=False,
               upx=True,
               name='LUCIA')

parse_coll = COLLECT(parse_exe,
               parse_a.binaries,
               parse_a.zipfiles,
               parse_a.datas,
               strip=False,
               upx=True,
               name='lu_arg_parse')
