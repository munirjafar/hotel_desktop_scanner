"""
COMPLETE PRO-RFL DRIVER - REFACTORED
=====================================
Clean, production-ready driver for proRFL.dll
"""

import os
import ctypes
from typing import Optional, Dict, Any, Callable


class CompleteProRFLDriver:
    def __init__(self, dll_name: str = "proRFL.dll"):
       # FIXED: Enforce WinDLL signature formatting for stdcall calling convention stability
       self.dll: Optional[ctypes.WinDLL] = None
       self.functions: Dict[str, Optional[Callable]] = {}
       self.dll_name: str = dll_name
       self.load_driver()

    def load_driver(self) -> bool:
       try:
          relative_sdk_dir = os.path.join(os.getcwd(), "sdk")
          absolute_sdk_dir = os.path.abspath(relative_sdk_dir)
          dll_full_path = os.path.join(absolute_sdk_dir, self.dll_name)
          if os.path.exists(absolute_sdk_dir) and hasattr(os, 'add_dll_directory'):
             try:
                os.add_dll_directory(absolute_sdk_dir)
             except Exception as e:
                print(f"⚠️ Warning adding DLL directory: {e}")

          # FIXED: Swapped to WinDLL to match native 32-bit proRFL binary registers
          if os.path.exists(dll_full_path):
             self.dll = ctypes.WinDLL(dll_full_path)
             print(f"✅ DLL loaded from: {dll_full_path}")
          else:
             # Try current directory
             self.dll = ctypes.WinDLL(self.dll_name)
             print(f"✅ DLL loaded from current directory")

          self._map_all_functions()
          return True

       except OSError as e:
          print(f"❌ Failed to load DLL: {e}")
          print("   Please ensure:")
          print("   1. proRFL.dll exists in ./sdk/ or current directory")
          print("   2. You are using 32-bit Python")
          self.dll = None
          return False
       except Exception as e:
          print(f"❌ Unexpected error: {e}")
          self.dll = None
          return False

    def _map_all_functions(self) -> None:
       """Map all DLL functions with their correct signatures."""
       if not self.dll:
          print("⚠️ DLL not loaded, skipping function mapping")
          return

       # Core USB Functions
       self._map_function("initializeUSB", [ctypes.c_ubyte], ctypes.c_int)
       self._map_function("CloseUSB", [ctypes.c_ubyte], ctypes.c_int) # FIXED: Changed from None to c_int
       self._map_function("Buzzer", [ctypes.c_ubyte, ctypes.c_ubyte], ctypes.c_int)
       self._map_function("GetDLLVersion", [ctypes.c_char_p], ctypes.c_int)
       self._map_function("SetReaderMode", [ctypes.c_ubyte, ctypes.c_int], ctypes.c_int)
       self._map_function("ReadCard", [ctypes.c_ubyte, ctypes.c_char_p], ctypes.c_int)

       # Guest Cards (10 parameters)
       card_funcs = ["GuestCard", "GuestCard1", "GuestCard2", "GuestCard255", "GuestCardAnySector"]
       for func in card_funcs:
          self._map_function(func, [
             ctypes.c_ubyte, ctypes.c_int, ctypes.c_ubyte, ctypes.c_ubyte,
             ctypes.c_ubyte, ctypes.c_ubyte, ctypes.c_char_p, ctypes.c_char_p,
             ctypes.c_char_p, ctypes.c_char_p
          ], ctypes.c_int)

       # Master Cards
       self._map_function("MasterCard", [
          ctypes.c_ubyte, ctypes.c_int, ctypes.c_ubyte, ctypes.c_ubyte,
          ctypes.c_ubyte, ctypes.c_ubyte, ctypes.c_char_p, ctypes.c_char_p,
          ctypes.c_char_p, ctypes.c_char_p
       ], ctypes.c_int)
       self._map_function("MasterCardAnySector", [
          ctypes.c_ubyte, ctypes.c_int, ctypes.c_ubyte, ctypes.c_ubyte,
          ctypes.c_ubyte, ctypes.c_ubyte, ctypes.c_char_p, ctypes.c_char_p,
          ctypes.c_char_p, ctypes.c_char_p
       ], ctypes.c_int)

       # Floor Cards
       floor_funcs = ["FloorCard", "FloorCard255", "FloorCardAnySector"]
       for func in floor_funcs:
          self._map_function(func, [
             ctypes.c_ubyte, ctypes.c_int, ctypes.c_ubyte, ctypes.c_ubyte,
             ctypes.c_ubyte, ctypes.c_ubyte, ctypes.c_char_p, ctypes.c_char_p,
             ctypes.c_char_p, ctypes.c_char_p
          ], ctypes.c_int)

       # Building Cards
       building_funcs = ["BuildingCard", "BuildingCard255", "BuildingCardAnySector"]
       for func in building_funcs:
          self._map_function(func, [
             ctypes.c_ubyte, ctypes.c_int, ctypes.c_ubyte, ctypes.c_ubyte,
             ctypes.c_ubyte, ctypes.c_ubyte, ctypes.c_char_p, ctypes.c_char_p,
             ctypes.c_char_p, ctypes.c_char_p
          ], ctypes.c_int)

       # Emergency Cards
       emergency_funcs = ["EmergencyCard", "EmergencyCardAnySector"]
       for func in emergency_funcs:
          self._map_function(func, [
             ctypes.c_ubyte, ctypes.c_int, ctypes.c_ubyte, ctypes.c_ubyte,
             ctypes.c_ubyte, ctypes.c_ubyte, ctypes.c_char_p, ctypes.c_char_p,
             ctypes.c_char_p, ctypes.c_char_p
          ], ctypes.c_int)

       # Group Cards
       group_funcs = ["GroupCard", "GroupCardAnySector", "GroupSetCard", "GroupSetCardAnySector"]
       for func in group_funcs:
          self._map_function(func, [
             ctypes.c_ubyte, ctypes.c_int, ctypes.c_ubyte, ctypes.c_ubyte,
             ctypes.c_ubyte, ctypes.c_ubyte, ctypes.c_char_p, ctypes.c_char_p,
             ctypes.c_char_p, ctypes.c_char_p
          ], ctypes.c_int)

       # Special Cards
       self._map_function("SpecialCard", [
          ctypes.c_ubyte, ctypes.c_int, ctypes.c_ubyte, ctypes.c_ubyte,
          ctypes.c_ubyte, ctypes.c_ubyte, ctypes.c_char_p, ctypes.c_char_p,
          ctypes.c_char_p, ctypes.c_char_p
       ], ctypes.c_int)

       # Initialization Cards
       init_funcs = ["IniCard", "IniCard1", "IniCard2", "IniCard255", "InitCardAnySector", "UnIniCard255"]
       for func in init_funcs:
          self._map_function(func, [
             ctypes.c_ubyte, ctypes.c_int, ctypes.c_ubyte, ctypes.c_ubyte,
             ctypes.c_ubyte, ctypes.c_ubyte, ctypes.c_char_p, ctypes.c_char_p,
             ctypes.c_char_p, ctypes.c_char_p
          ], ctypes.c_int)

       # Room Set Cards
       room_set_funcs = ["RoomSetCard", "RoomSetCard255", "RoomSetCardAnySector"]
       for func in room_set_funcs:
          self._map_function(func, [
             ctypes.c_ubyte, ctypes.c_int, ctypes.c_ubyte, ctypes.c_ubyte,
             ctypes.c_ubyte, ctypes.c_ubyte, ctypes.c_char_p, ctypes.c_char_p,
             ctypes.c_char_p, ctypes.c_char_p
          ], ctypes.c_int)

       # Time Set Cards
       time_funcs = ["TimeSetCard", "TimeSetCardAnySector"]
       for func in time_funcs:
          self._map_function(func, [
             ctypes.c_ubyte, ctypes.c_int, ctypes.c_ubyte, ctypes.c_ubyte,
             ctypes.c_ubyte, ctypes.c_ubyte, ctypes.c_char_p, ctypes.c_char_p,
             ctypes.c_char_p, ctypes.c_char_p
          ], ctypes.c_int)

       # Record Cards
       record_funcs = ["RecordCard", "RecordCardAnySector"]
       for func in record_funcs:
          self._map_function(func, [
             ctypes.c_ubyte, ctypes.c_int, ctypes.c_ubyte, ctypes.c_ubyte,
             ctypes.c_ubyte, ctypes.c_ubyte, ctypes.c_char_p, ctypes.c_char_p,
             ctypes.c_char_p, ctypes.c_char_p
          ], ctypes.c_int)

       # Card Management
       mgmt_funcs = [
          "CardErase", "CardEraseAnySector", "LimitCard", "LimitCardAnySector",
          "LockCard", "ResetCard", "ResetCardAnySector", "CheckOutCard",
          "CheckOutCardAnySector", "CloseCard", "CloseCardAnySector"
       ]
       for func in mgmt_funcs:
          self._map_function(func, [ctypes.c_ubyte, ctypes.c_char_p], ctypes.c_int)

       # Decryption Functions
       self._map_function("GetCardTypeByCardDataStr", [ctypes.c_char_p, ctypes.c_char_p], ctypes.c_int)
       self._map_function("GetGuestLockNoByCardDataStr", [ctypes.c_int, ctypes.c_char_p, ctypes.c_char_p],
                          ctypes.c_int)
       self._map_function("GetGuestETimeByCardDataStr", [ctypes.c_int, ctypes.c_char_p, ctypes.c_char_p], ctypes.c_int)
       self._map_function("GetGuestSTimeByCardDataStr", [ctypes.c_int, ctypes.c_char_p, ctypes.c_char_p], ctypes.c_int)
       self._map_function("GetOpenRecordByDataStr", [ctypes.c_char_p, ctypes.c_char_p], ctypes.c_int)

       # Block Operations
       self._map_function("ReadBlock", [ctypes.c_ubyte, ctypes.c_int, ctypes.c_char_p], ctypes.c_int)
       self._map_function("WriteBlock", [ctypes.c_ubyte, ctypes.c_int, ctypes.c_char_p], ctypes.c_int)
       self._map_function("WriteCard", [ctypes.c_ubyte, ctypes.c_char_p], ctypes.c_int)
       self._map_function("WriteAndCheckCard", [ctypes.c_ubyte, ctypes.c_char_p], ctypes.c_int)

       # Sector Operations
       self._map_function("WriteReadAllSector", [ctypes.c_ubyte, ctypes.c_char_p], ctypes.c_int)
       self._map_function("WriteReadAllSectorA", [ctypes.c_ubyte, ctypes.c_char_p], ctypes.c_int)

       # Utility
       self._map_function("a_hex", [ctypes.c_char_p], ctypes.c_char_p)
       self._map_function("hex_a", [ctypes.c_char_p], ctypes.c_char_p)
       self._map_function("proTest", [], ctypes.c_int)
       self._map_function("SetPassword", [ctypes.c_char_p], ctypes.c_int)

       mapped_count = len([k for k, v in self.functions.items() if v is not None])
       print(f"✅ Securely mapped {mapped_count} functions via WinDLL container")

    def _map_function(self, name: str, argtypes: list, restype: Any) -> None:
       try:
          func = getattr(self.dll, name)
          func.argtypes = argtypes
          func.restype = restype
          self.functions[name] = func
       except AttributeError:
          self.functions[name] = None

    def get_func(self, name: str) -> Optional[Callable]:
       """Get a mapped function by name."""
       return self.functions.get(name)

    def is_loaded(self, name: str) -> bool:
       """Check if a specific function is loaded."""
       return self.functions.get(name) is not None

    def call(self, name: str, *args) -> Any:
       """
       Call a DLL function by name with arguments.
       Returns -404 if function not found, -999 on error.
       """
       func = self.get_func(name)
       if func:
          try:
             return func(*args)
          except Exception as e:
             print(f"❌ Error calling {name}: {e}")
             return -999
       return -404