import os
import sys

if os.name == 'posix':
    from setup_linux import developer_build
elif os.name == 'nt':
    from setup import developer_build
else:
    raise OSError('LUCIA not configured to run on os: ', os.name)

if __name__ == '__main__':
    developer_build()

# https://sourceforge.net/p/py2exe/mailman/message/19914860/
#
# https://docs.python.org/2/tutorial/modules.html#compiled-python-files