
if __name__ == "__main__":
    import epydoc

    from PyQt4.QtCore import QProcess
 
    p = QProcess()
    p.startDetached("epydoc", [ "--config", "./documentation/epydoc/lucia_epydoc.conf" ])
    print("End epydoc")
