"""Entrada para PyInstaller (lgchat-server)."""
import multiprocessing

from lgchat.__main__ import main

if __name__ == "__main__":
    multiprocessing.freeze_support()
    main()
