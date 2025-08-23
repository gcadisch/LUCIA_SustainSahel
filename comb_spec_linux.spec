# -*- mode: python -*-

block_cipher = None

import os
#import sys

#sys.path = [x for x in sys.path if not '/usr/' in x[:5]]

path_to_pcraster = r'/home/faizan/Downloads/pcraster_4_2_b/python'

data_files = [('./libs_linux/*.*', '.')]

parse_a = Analysis([os.path.join(os.curdir, 'src/lupy/lu_arg_parse.py')],
             pathex=[os.path.join(os.curdir, 'src/lupy'), path_to_pcraster],
             binaries=None,
             datas=data_files,
             hiddenimports=['pcraster'],
             hookspath=[],
             runtime_hooks=[],
             excludes=['glib'],
             win_no_prefer_redirects=False,
             win_private_assemblies=False,
             cipher=block_cipher)


parse_a.pure = [x for x in parse_a.pure if not x[0].startswith("alabaster")]
parse_a.pure = [x for x in parse_a.pure if not x[0].startswith("babel")]
parse_a.pure = [x for x in parse_a.pure if not x[0].startswith("certifi")]
parse_a.pure = [x for x in parse_a.pure if not x[0].startswith("docutils")]
parse_a.pure = [x for x in parse_a.pure if not x[0].startswith("IPython")]
parse_a.pure = [x for x in parse_a.pure if not x[0].startswith("jsonschema")]
parse_a.pure = [x for x in parse_a.pure if not x[0].startswith("lib2to3")]
parse_a.pure = [x for x in parse_a.pure if not x[0].startswith("OpenGL")]
parse_a.pure = [x for x in parse_a.pure if not x[0].startswith("qt4_plugins")]
parse_a.pure = [x for x in parse_a.pure if not x[0].startswith("requests")]
parse_a.pure = [x for x in parse_a.pure if not x[0].startswith("sphinx")]
parse_a.pure = [x for x in parse_a.pure if not x[0].startswith("sphinx_rtd_theme")]
parse_a.pure = [x for x in parse_a.pure if not x[0].startswith("zmq")]
parse_a.pure = [x for x in parse_a.pure if not x[0].startswith("PIL")]
parse_a.pure = [x for x in parse_a.pure if not x[0].startswith("numexpr")]
parse_a.pure = [x for x in parse_a.pure if not x[0].startswith("bottleneck")]
parse_a.pure = [x for x in parse_a.pure if not x[0].startswith("cython")]
parse_a.pure = [x for x in parse_a.pure if not x[0].startswith("Cython")]
parse_a.pure = [x for x in parse_a.pure if not x[0].startswith("statsmodel")]
parse_a.pure = [x for x in parse_a.pure if not x[0].startswith("cvxopt")]

parse_a.datas = [x for x in parse_a.datas if not x[0].startswith("alabaster")]
parse_a.datas = [x for x in parse_a.datas if not x[0].startswith("babel")]
parse_a.datas = [x for x in parse_a.datas if not x[0].startswith("certifi")]
parse_a.datas = [x for x in parse_a.datas if not x[0].startswith("docutils")]
parse_a.datas = [x for x in parse_a.datas if not x[0].startswith("IPython")]
parse_a.datas = [x for x in parse_a.datas if not x[0].startswith("jsonschema")]
parse_a.datas = [x for x in parse_a.datas if not x[0].startswith("lib2to3")]
parse_a.datas = [x for x in parse_a.datas if not x[0].startswith("OpenGL")]
parse_a.datas = [x for x in parse_a.datas if not x[0].startswith("qt4_plugins")]
parse_a.datas = [x for x in parse_a.datas if not x[0].startswith("requests")]
parse_a.datas = [x for x in parse_a.datas if not x[0].startswith("sphinx")]
parse_a.datas = [x for x in parse_a.datas if not x[0].startswith("sphinx_rtd_theme")]
parse_a.datas = [x for x in parse_a.datas if not x[0].startswith("zmq")]

parse_a.binaries = [x for x in parse_a.binaries if not x[0].startswith("libiomp5md.dll")]
parse_a.binaries = [x for x in parse_a.binaries if not x[0].startswith("libifportmd.dll")]
parse_a.binaries = [x for x in parse_a.binaries if not x[0].startswith("libmmd.dll")]
parse_a.binaries = [x for x in parse_a.binaries if not x[0].startswith("libiompstubs5md.dll")]
parse_a.binaries = [x for x in parse_a.binaries if not x[0].startswith("libifcoremd.dll")]
parse_a.binaries = [x for x in parse_a.binaries if not x[0].startswith("_bsddb")]
parse_a.binaries = [x for x in parse_a.binaries if not x[0].startswith("_cffi_backend")]
parse_a.binaries = [x for x in parse_a.binaries if not x[0].startswith("hdf5.dll")]
parse_a.binaries = [x for x in parse_a.binaries if not x[0].startswith("cvxopt")]
parse_a.binaries = [x for x in parse_a.binaries if not x[0].startswith("cython")]
parse_a.binaries = [x for x in parse_a.binaries if not x[0].startswith("Cython")]
parse_a.binaries = [x for x in parse_a.binaries if not x[0].startswith("mldd")]
parse_a.binaries = [x for x in parse_a.binaries if not x[0].startswith("numexpr")]
parse_a.binaries = [x for x in parse_a.binaries if not x[0].startswith("PIL")]
parse_a.binaries = [x for x in parse_a.binaries if not x[0].startswith("statsmodel")]


lucia_a = Analysis(['LUCIA.pyw'],
             pathex=[os.curdir, path_to_pcraster],
             binaries=None,
             datas=data_files,
             hiddenimports=['pcraster'],
             hookspath=[],
             runtime_hooks=[],
             excludes=[],
             win_no_prefer_redirects=False,
             win_private_assemblies=False,
             cipher=block_cipher)

lucia_a.pure = [x for x in lucia_a.pure if not x[0].startswith("alabaster")]
lucia_a.pure = [x for x in lucia_a.pure if not x[0].startswith("babel")]
lucia_a.pure = [x for x in lucia_a.pure if not x[0].startswith("certifi")]
lucia_a.pure = [x for x in lucia_a.pure if not x[0].startswith("docutils")]
lucia_a.pure = [x for x in lucia_a.pure if not x[0].startswith("IPython")]
lucia_a.pure = [x for x in lucia_a.pure if not x[0].startswith("jsonschema")]
lucia_a.pure = [x for x in lucia_a.pure if not x[0].startswith("lib2to3")]
lucia_a.pure = [x for x in lucia_a.pure if not x[0].startswith("OpenGL")]
lucia_a.pure = [x for x in lucia_a.pure if not x[0].startswith("qt4_plugins")]
lucia_a.pure = [x for x in lucia_a.pure if not x[0].startswith("requests")]
lucia_a.pure = [x for x in lucia_a.pure if not x[0].startswith("sphinx")]
lucia_a.pure = [x for x in lucia_a.pure if not x[0].startswith("sphinx_rtd_theme")]
lucia_a.pure = [x for x in lucia_a.pure if not x[0].startswith("zmq")]
lucia_a.pure = [x for x in lucia_a.pure if not x[0].startswith("PIL")]
lucia_a.pure = [x for x in lucia_a.pure if not x[0].startswith("numexpr")]
lucia_a.pure = [x for x in lucia_a.pure if not x[0].startswith("bottleneck")]
lucia_a.pure = [x for x in lucia_a.pure if not x[0].startswith("cython")]
lucia_a.pure = [x for x in lucia_a.pure if not x[0].startswith("Cython")]
lucia_a.pure = [x for x in lucia_a.pure if not x[0].startswith("statsmodel")]
lucia_a.pure = [x for x in lucia_a.pure if not x[0].startswith("cvxopt")]

lucia_a.datas = [x for x in lucia_a.datas if not x[0].startswith("alabaster")]
lucia_a.datas = [x for x in lucia_a.datas if not x[0].startswith("babel")]
lucia_a.datas = [x for x in lucia_a.datas if not x[0].startswith("certifi")]
lucia_a.datas = [x for x in lucia_a.datas if not x[0].startswith("docutils")]
lucia_a.datas = [x for x in lucia_a.datas if not x[0].startswith("IPython")]
lucia_a.datas = [x for x in lucia_a.datas if not x[0].startswith("jsonschema")]
lucia_a.datas = [x for x in lucia_a.datas if not x[0].startswith("lib2to3")]
lucia_a.datas = [x for x in lucia_a.datas if not x[0].startswith("OpenGL")]
lucia_a.datas = [x for x in lucia_a.datas if not x[0].startswith("qt4_plugins")]
lucia_a.datas = [x for x in lucia_a.datas if not x[0].startswith("requests")]
lucia_a.datas = [x for x in lucia_a.datas if not x[0].startswith("sphinx")]
lucia_a.datas = [x for x in lucia_a.datas if not x[0].startswith("sphinx_rtd_theme")]
lucia_a.datas = [x for x in lucia_a.datas if not x[0].startswith("zmq")]

lucia_a.binaries = [x for x in lucia_a.binaries if not x[0].startswith("libiomp5md.dll")]
lucia_a.binaries = [x for x in lucia_a.binaries if not x[0].startswith("libifportmd.dll")]
lucia_a.binaries = [x for x in lucia_a.binaries if not x[0].startswith("libmmd.dll")]
lucia_a.binaries = [x for x in lucia_a.binaries if not x[0].startswith("libiompstubs5md.dll")]
lucia_a.binaries = [x for x in lucia_a.binaries if not x[0].startswith("libifcoremd.dll")]
lucia_a.binaries = [x for x in lucia_a.binaries if not x[0].startswith("_bsddb")]
lucia_a.binaries = [x for x in lucia_a.binaries if not x[0].startswith("_cffi_backend")]
lucia_a.binaries = [x for x in lucia_a.binaries if not x[0].startswith("hdf5.dll")]
lucia_a.binaries = [x for x in lucia_a.binaries if not x[0].startswith("cvxopt")]
lucia_a.binaries = [x for x in lucia_a.binaries if not x[0].startswith("cython")]
lucia_a.binaries = [x for x in lucia_a.binaries if not x[0].startswith("Cython")]
lucia_a.binaries = [x for x in lucia_a.binaries if not x[0].startswith("mldd")]
lucia_a.binaries = [x for x in lucia_a.binaries if not x[0].startswith("numexpr")]
lucia_a.binaries = [x for x in lucia_a.binaries if not x[0].startswith("PIL")]
lucia_a.binaries = [x for x in lucia_a.binaries if not x[0].startswith("statsmodel")]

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
