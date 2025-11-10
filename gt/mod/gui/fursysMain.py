#!/usr/bin/env python3

import PyQt5.QtCore as qt_core
import PyQt5.QtWidgets as qt_widgets

from . import fursys_main_ui

##############################################################################
# Helpers
##############################################################################


class fursysMain(qt_widgets.QMainWindow):

    request_shutdown = qt_core.pyqtSignal(name="requestShutdown")

    def __init__(self):
        super().__init__()
        self.ui = fursys_main_ui.Ui_MainWindow()
        self.ui.setupUi(self)
        self.ui.system_shutdown_enalbled.connect(self.shutdownEvent)
        

    def closeEvent(self, unused_event):        
        print("closeEvent fursysMain")
        self.request_shutdown.emit()

    def shutdownEvent(self, bool_envt):
        print("shutdown event fursysMain")
        self.request_shutdown.emit()
