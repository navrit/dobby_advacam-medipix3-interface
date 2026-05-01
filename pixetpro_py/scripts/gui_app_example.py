# -----------------------------------------------------------------------------------
# This script demonstrate usage of pygui module
# -----------------------------------------------------------------------------------
import pygui  # import the gui module
import time
import os


# -----------------------------------------------------------------------------------
#                                 CREATE GUI APPLICATION
# -----------------------------------------------------------------------------------

def main_worker_thread():
    "some to do"

def main(ui_file: str = ""):
            app = pygui.App()
            app.setApplicationName("Test Application")
            app.setKeyboardInterrupt()
            if ui_file:
                window = app.loadFromUiFile(ui_file)
            else:
                window = app.MainWindow()

            window.show()
            rc = app.exec(main_worker_thread)
            print(rc)

if __name__ == "__main__":
    main()

