import sys
import subprocess
import os
from PyQt5.QtWidgets import QMessageBox

def list_remove_duplicates(lst):
    seen = set()
    seen_add = seen.add
    return [x for x in lst if not (x in seen or seen_add(x))]

def qt_to_bool(v):
    if v.__class__.__name__ == 'QVariant':
        if v.type() == QVariant.Bool:
            return v.toBool()
        else:
            v = qt_to_str(v)
    if type(v) is bool:
        return v
    elif type(v) is str or v.__class__.__name__ in ('QString', 'unicode'):
        return str(v).upper() in ("TRUE", "T", 1)
    else:
        return bool(v)

def qt_to_str(v):
    if v is None:
        return ''
    elif type(v) is str:
        return v
    elif type(v) is float:
        return '%g'%(v)
    elif v.__class__.__name__ == 'QString':
        return str(v)
    elif v.__class__.__name__ == 'QStringRef':
        return str(v.toString())
    elif v.__class__.__name__ == 'QVariant':
        return str(v.toString())
    elif v.__class__.__name__ == 'QByteArray':
        if sys.version_info < (3, 0):
            return str(v)
        else:
            return str(v, 'utf-8')
    else:
        return str(v)

def qt_to_unicode(v):
    if v is None:
        return ''
    elif type(v) is str:
        return v
    elif type(v) is float:
        return u'%g'%(v)
    elif v.__class__.__name__ == 'QString':
        return str(v)
    elif v.__class__.__name__ == 'QStringRef':
        return str(v.toString())
    elif v.__class__.__name__ == 'QVariant':
        return str(v.toString())
    elif v.__class__.__name__ == 'QByteArray':
        if sys.version_info < (3, 0):
            return unicode(v)
        else:
            return str(v, 'utf-8')
    else:
        if sys.version_info < (3, 0):
            return unicode(v)
        else:
            return str(v)

def qt_to_int(v):
    if type(v) is int:
        return v
    elif v.__class__.__name__ == 'QString':
        return int(str(v))
    elif v.__class__.__name__ == 'QStringRef':
        return int(str(v.toString()))
    elif v.__class__.__name__ == 'QVariant':
        return v.toInt()[0]
    else:
        return int(v)


def qt_to_float(v):
    if type(v) is float:
        return v
    elif v.__class__.__name__ == 'QString':
        return float(str(v))
    elif v.__class__.__name__ == 'QStringRef':
        return float(str(v.toString()))
    elif v.__class__.__name__ == 'QVariant':
        return v.toDouble()[0]
    elif type(v) is str:
        return float(v.replace(',','.'))
    else:
        return float(v)

def get_builtin_pcraster_path():
    import inspect

    arch_str = 'none'

    if os.name == 'posix':
        try:
            f = open('/etc/lsb-release', 'r')
            contents = f.read()
            f.close()
            if '18.04' in contents:
                arch_str = 'x86_64-ubuntu18.04-linux'
            elif '20.04'in contents:
                arch_str = 'x86_64-ubuntu20.04-linux'
        except:
            pass
    elif os.name == 'nt':
        arch_str = 'x86_64-win64-windows'
    
    current_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(inspect.getfile(inspect.currentframe())))))
    pcraster_dir = current_dir + os.path.sep + 'pcraster' + os.path.sep + arch_str
    return pcraster_dir


def open_explorer(path, parent=None):
    if os.name == 'posix':
        try:
            subprocess.Popen(['xdg-open', path])
        except:
            QMessageBox.warning(parent, "Open path", "The path could not be opened. Please try installing xdg-open with the following command: sudo apt install xdg-utils")
    elif os.name == 'nt':
        subprocess.Popen(['explorer.exe', path.replace("/","\\")])


if sys.version_info >= (3, 0):
    def ModelValue(v = None):
        return v
else:
    from PyQt5.QtCore import QVariant
    def ModelValue(v = None):
        return QVariant(v)

