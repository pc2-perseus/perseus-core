import os
import pathlib


def clear_temp():
    """
    Deletes all temporary files and folders
    """
    for entry in os.listdir(f"{pathlib.Path(__file__).parent.resolve()}/../temp"):
        if entry != ".gitkeep":
            os.remove(f"{pathlib.Path(__file__).parent.resolve()}/../temp/{entry}")
