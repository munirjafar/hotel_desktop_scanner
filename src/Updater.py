import os
import sys
import time
import subprocess

def run_swap(old_exe, new_exe):
    # Batch script to safely replace a running binary
    batch_content = f"""
    @echo off
    timeout /t 3 /nobreak >nul
    del "{old_exe}"
    ren "{new_exe}" "{os.path.basename(old_exe)}"
    start "" "{os.path.basename(old_exe)}"
    del "%~f0"
    """
    with open("swap.bat", "w") as f:
        f.write(batch_content)
    subprocess.Popen("swap.bat", shell=True)
    sys.exit()