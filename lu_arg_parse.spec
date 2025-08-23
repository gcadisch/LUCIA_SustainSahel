# -*- mode: python -*-

block_cipher = None

data_files = [('./libs/*.*', '.')]

a = Analysis(['P:\\Synchronize\\HIWI Uni_Hohenheim\\Lucia_PyQt_v3_clone\\src\\lupy\\lu_arg_parse.py'],
             pathex=['P:\\Synchronize\\HIWI Uni_Hohenheim\\Lucia_PyQt_v3_clone\\src\\lupy'],
             binaries=None,
             datas=data_files,
             hiddenimports=[],
             hookspath=[],
             runtime_hooks=[],
             excludes=[],
             win_no_prefer_redirects=False,
             win_private_assemblies=False,
             cipher=block_cipher)

a.pure = [x for x in a.pure if not x[0].startswith("alabaster")]
a.pure = [x for x in a.pure if not x[0].startswith("babel")]
a.pure = [x for x in a.pure if not x[0].startswith("certifi")]
a.pure = [x for x in a.pure if not x[0].startswith("docutils")]
a.pure = [x for x in a.pure if not x[0].startswith("IPython")]
a.pure = [x for x in a.pure if not x[0].startswith("jsonschema")]
a.pure = [x for x in a.pure if not x[0].startswith("lib2to3")]
a.pure = [x for x in a.pure if not x[0].startswith("OpenGL")]
#a.pure = [x for x in a.pure if not x[0].startswith("pytz")]
a.pure = [x for x in a.pure if not x[0].startswith("qt4_plugins")]
a.pure = [x for x in a.pure if not x[0].startswith("requests")]
a.pure = [x for x in a.pure if not x[0].startswith("sphinx")]
a.pure = [x for x in a.pure if not x[0].startswith("sphinx_rtd_theme")]
a.pure = [x for x in a.pure if not x[0].startswith("zmq")]
a.pure = [x for x in a.pure if not x[0].startswith("PIL")]
a.pure = [x for x in a.pure if not x[0].startswith("numexpr")]
a.pure = [x for x in a.pure if not x[0].startswith("bottleneck")]
a.pure = [x for x in a.pure if not x[0].startswith("cython")]
a.pure = [x for x in a.pure if not x[0].startswith("Cython")]
a.pure = [x for x in a.pure if not x[0].startswith("statsmodel")]
a.pure = [x for x in a.pure if not x[0].startswith("cvxopt")]


a.datas = [x for x in a.datas if not x[0].startswith("alabaster")]
a.datas = [x for x in a.datas if not x[0].startswith("babel")]
a.datas = [x for x in a.datas if not x[0].startswith("certifi")]
a.datas = [x for x in a.datas if not x[0].startswith("docutils")]
a.datas = [x for x in a.datas if not x[0].startswith("IPython")]
a.datas = [x for x in a.datas if not x[0].startswith("jsonschema")]
a.datas = [x for x in a.datas if not x[0].startswith("lib2to3")]
a.datas = [x for x in a.datas if not x[0].startswith("OpenGL")]
#a.datas = [x for x in a.datas if not x[0].startswith("pytz")]
a.datas = [x for x in a.datas if not x[0].startswith("qt4_plugins")]
a.datas = [x for x in a.datas if not x[0].startswith("requests")]
a.datas = [x for x in a.datas if not x[0].startswith("sphinx")]
a.datas = [x for x in a.datas if not x[0].startswith("sphinx_rtd_theme")]
a.datas = [x for x in a.datas if not x[0].startswith("zmq")]

a.binaries = [x for x in a.binaries if not x[0].startswith("libiomp5md.dll")]
a.binaries = [x for x in a.binaries if not x[0].startswith("libifportmd.dll")]
a.binaries = [x for x in a.binaries if not x[0].startswith("libmmd.dll")]
a.binaries = [x for x in a.binaries if not x[0].startswith("libiompstubs5md.dll")]
a.binaries = [x for x in a.binaries if not x[0].startswith("libifcoremd.dll")]
a.binaries = [x for x in a.binaries if not x[0].startswith("_bsddb")]
a.binaries = [x for x in a.binaries if not x[0].startswith("_cffi_backend")]
a.binaries = [x for x in a.binaries if not x[0].startswith("hdf5.dll")]
a.binaries = [x for x in a.binaries if not x[0].startswith("cvxopt")]
a.binaries = [x for x in a.binaries if not x[0].startswith("cython")]
a.binaries = [x for x in a.binaries if not x[0].startswith("Cython")]
a.binaries = [x for x in a.binaries if not x[0].startswith("mldd")]
a.binaries = [x for x in a.binaries if not x[0].startswith("numexpr")]
a.binaries = [x for x in a.binaries if not x[0].startswith("PIL")]
a.binaries = [x for x in a.binaries if not x[0].startswith("statsmodel")]

#print('\na.pure are:\n')
#for data_ in a.pure:
	#print(data_)
	
#print('\na.binaries are:\n')
#for binar in a.binaries:
	#print(binar)
	
#print('\na.datas are:\n')
#for data_ in a.datas:
	#print(data_)

	
pyz = PYZ(a.pure, a.zipped_data,
             cipher=block_cipher)
exe = EXE(pyz,
          a.scripts,
          exclude_binaries=True,
          name='lu_arg_parse',
          debug=False,
          strip=False,
          upx=True,
          console=True )
coll = COLLECT(exe,
               a.binaries,
               a.zipfiles,
               a.datas,
               strip=False,
               upx=True,
               name='lu_arg_parse')
