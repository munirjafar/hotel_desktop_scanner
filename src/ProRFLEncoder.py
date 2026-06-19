"""
PRO-RFL ENCODER - COMPLETE IMPLEMENTATION
==========================================
Full wrapper for proRFL.dll with all card operations
"""

import ctypes
import os
from datetime import datetime
from typing import Optional, Dict, Any
from src.CompleteProRFLDriver import CompleteProRFLDriver


class ProRFLEncoder:
    def __init__(self):
       # FIXED: Changed default from 1 to 0 to target desktop USB reader peripherals correctly
       self.USB_TYPE = 0
       self.driver = CompleteProRFLDriver()
       self._hotel_id = None

    # ============================================================
    # HARDWARE CONTROL
    # ============================================================

    def initialize(self) -> 'ProRFLEncoder':
       """Initialize the USB encoder hardware."""
       if self.driver and self.driver.dll:
          try:
             self.driver.call('initializeUSB', self.USB_TYPE)
             self.beep(1)
          except Exception as e:
             print(f"[-] Hardware handshake initialization error: {e}")
       return self

    def close(self) -> 'ProRFLEncoder':
       """Close the USB connection."""
       if self.driver and self.driver.dll:
          try:
             self.driver.call('CloseUSB', self.USB_TYPE)
          except Exception:
             pass
       return self

    def beep(self, times: int = 1) -> 'ProRFLEncoder':
       """Make the encoder beep."""
       if self.driver and self.driver.dll:
          try:
             # Map directly to the driver's inner signature mapping for Buzzer
             self.driver.call('Buzzer', self.USB_TYPE, times)
          except Exception:
             pass
       return self

    def get_version(self) -> str:
        """Get the DLL version securely without pointer truncation errors."""
        if not self.driver or not self.driver.dll:
           return "N/A"

        func = self.driver.get_func("GetDLLVersion")
        if func:
           buffer = ctypes.create_string_buffer(64)
           try:
              func.argtypes = [ctypes.c_char_p]
              func.restype = ctypes.c_int
              func(buffer)
              return buffer.value.decode('ascii', errors='ignore').strip()
           except Exception as e:
              print(f"❌ GetDLLVersion bridge invocation fault: {e}")
              return "N/A"
        return "N/A"

    # ============================================================
    # CARD READING
    # ============================================================

    def read_card_raw(self) -> str:
       """Read raw sector hex strings from physical card."""
       if not self.driver or not self.driver.dll:
          return "DEMO_READ_DATA"

       buffer = ctypes.create_string_buffer(512)
       ret = self.driver.call('ReadCard', self.USB_TYPE, buffer)
       if ret != 0:
          raise Exception(f"Read failed. Error: {ret}")
       return buffer.value.decode('ascii', errors='ignore').strip().upper()

    def read_card_with_buffer(self):
       """Read card and return both raw data and buffer."""
       raw_data = self.read_card_raw()
       buffer = ctypes.create_string_buffer(raw_data.encode('ascii'))
       return raw_data, buffer

    # ============================================================
    # GUEST CARDS
    # ============================================================

    def write_guest_card(self, hotel_id: int, room_number: int,
                         checkin_dt: datetime, checkout_dt: datetime,
                         slot: int = 1, ll: int = 0, pdoors: int = 0) -> str:
       """Write a standard guest card."""
       if not self.driver or not self.driver.dll:
          return f"DEMO_GUEST_{hotel_id}_{room_number}_{slot}"

       checkin_str = checkin_dt.strftime("%y%m%d%H%M")
       checkout_str = checkout_dt.strftime("%y%m%d%H%M")
       room_str = f"{int(room_number):08d}" if str(room_number).isdigit() else f"{str(room_number):0>8}"

       output_buffer = ctypes.create_string_buffer(512)

       ret = self.driver.call(
          'GuestCard',
          self.USB_TYPE,
          int(hotel_id),
          int(slot),
          0,  # dai
          ll,
          pdoors,
          checkin_str.encode('ascii'),
          checkout_str.encode('ascii'),
          room_str.encode('ascii'),
          output_buffer
       )

       if ret != 0:
          raise Exception(f"GuestCard failed. Error code: {ret}")

       return output_buffer.value.decode('ascii', errors='ignore').strip()

    def write_guest_card1(self, hotel_id: int, room_number: int,
                          checkin_dt: datetime, checkout_dt: datetime,
                          slot: int = 1) -> str:
       """Write a Guest Card 1 (Passage mode - door stays unlocked)."""
       if not self.driver or not self.driver.dll:
          return f"DEMO_GUEST1_{hotel_id}_{room_number}_{slot}"

       checkin_str = checkin_dt.strftime("%y%m%d%H%M")
       checkout_str = checkout_dt.strftime("%y%m%d%H%M")
       room_str = f"{int(room_number):08d}" if str(room_number).isdigit() else f"{str(room_number):0>8}"

       output_buffer = ctypes.create_string_buffer(512)

       ret = self.driver.call(
          'GuestCard1',
          self.USB_TYPE,
          int(hotel_id),
          int(slot),
          0, 1, 1,  # LLock=1, pdoors=1 for passage mode
          checkin_str.encode('ascii'),
          checkout_str.encode('ascii'),
          room_str.encode('ascii'),
          output_buffer
       )

       if ret != 0:
          raise Exception(f"GuestCard1 failed. Error code: {ret}")

       return output_buffer.value.decode('ascii', errors='ignore').strip()

    def write_guest_card_any_sector(self, hotel_id: int, room_number: int,
                                    checkin_dt: datetime, checkout_dt: datetime,
                                    slot: int = 1) -> str:
       """Write a guest card to any sector (advanced)."""
       if not self.driver or not self.driver.dll:
          return f"DEMO_GUEST_ANY_{hotel_id}_{room_number}_{slot}"

       checkin_str = checkin_dt.strftime("%y%m%d%H%M")
       checkout_str = checkout_dt.strftime("%y%m%d%H%M")
       room_str = f"{int(room_number):08d}" if str(room_number).isdigit() else f"{str(room_number):0>8}"

       output_buffer = ctypes.create_string_buffer(512)

       ret = self.driver.call(
          'GuestCardAnySector',
          self.USB_TYPE,
          int(hotel_id),
          int(slot),
          0, 0, 0,
          checkin_str.encode('ascii'),
          checkout_str.encode('ascii'),
          room_str.encode('ascii'),
          output_buffer
       )

       if ret != 0:
          raise Exception(f"GuestCardAnySector failed. Error code: {ret}")

       return output_buffer.value.decode('ascii', errors='ignore').strip()

    # ============================================================
    # MASTER CARDS
    # ============================================================

    def write_master_card(self, hotel_id: int, checkin_dt: datetime,
                          checkout_dt: datetime, slot: int = 1) -> str:
       """Write a master card (opens ALL doors)."""
       if not self.driver or not self.driver.dll:
          return f"DEMO_MASTER_{hotel_id}_{slot}"

       checkin_str = checkin_dt.strftime("%y%m%d%H%M")
       checkout_str = checkout_dt.strftime("%y%m%d%H%M")

       output_buffer = ctypes.create_string_buffer(512)

       ret = self.driver.call(
          'MasterCard',
          self.USB_TYPE,
          int(hotel_id),
          int(slot),
          0, 1, 1,  # LLock=1, pdoors=1
          checkin_str.encode('ascii'),
          checkout_str.encode('ascii'),
          b"00000000",  # Room 0 = all rooms
          output_buffer
       )

       if ret != 0:
          raise Exception(f"MasterCard failed. Error code: {ret}")

       return output_buffer.value.decode('ascii', errors='ignore').strip()

    def write_master_card_any_sector(self, hotel_id: int, checkin_dt: datetime,
                                     checkout_dt: datetime, slot: int = 1) -> str:
       """Write a master card to any sector."""
       if not self.driver or not self.driver.dll:
          return f"DEMO_MASTER_ANY_{hotel_id}_{slot}"

       checkin_str = checkin_dt.strftime("%y%m%d%H%M")
       checkout_str = checkout_dt.strftime("%y%m%d%H%M")

       output_buffer = ctypes.create_string_buffer(512)

       ret = self.driver.call(
          'MasterCardAnySector',
          self.USB_TYPE,
          int(hotel_id),
          int(slot),
          0, 1, 1,
          checkin_str.encode('ascii'),
          checkout_str.encode('ascii'),
          b"00000000",
          output_buffer
       )

       if ret != 0:
          raise Exception(f"MasterCardAnySector failed. Error code: {ret}")

       return output_buffer.value.decode('ascii', errors='ignore').strip()

    # ============================================================
    # FLOOR CARDS
    # ============================================================

    def write_floor_card(self, hotel_id: int, floor: int,
                         checkin_dt: datetime, checkout_dt: datetime,
                         slot: int = 1) -> str:
       """Write a floor card (opens all doors on a floor)."""
       if not self.driver or not self.driver.dll:
          return f"DEMO_FLOOR_{hotel_id}_{floor}_{slot}"

       checkin_str = checkin_dt.strftime("%y%m%d%H%M")
       checkout_str = checkout_dt.strftime("%y%m%d%H%M")
       room_str = f"{int(floor) * 100:08d}"  # Floor 1 -> Room 100

       output_buffer = ctypes.create_string_buffer(512)

       ret = self.driver.call(
          'FloorCard',
          self.USB_TYPE,
          int(hotel_id),
          int(slot),
          0, 0, 1,  # pdoors=1
          checkin_str.encode('ascii'),
          checkout_str.encode('ascii'),
          room_str.encode('ascii'),
          output_buffer
       )

       if ret != 0:
          raise Exception(f"FloorCard failed. Error code: {ret}")

       return output_buffer.value.decode('ascii', errors='ignore').strip()

    def write_floor_card_any_sector(self, hotel_id: int, floor: int,
                                    checkin_dt: datetime, checkout_dt: datetime,
                                    slot: int = 1) -> str:
       """Write a floor card to any sector."""
       if not self.driver or not self.driver.dll:
          return f"DEMO_FLOOR_ANY_{hotel_id}_{floor}_{slot}"

       checkin_str = checkin_dt.strftime("%y%m%d%H%M")
       checkout_str = checkout_dt.strftime("%y%m%d%H%M")
       room_str = f"{int(floor) * 100:08d}"

       output_buffer = ctypes.create_string_buffer(512)

       ret = self.driver.call(
          'FloorCardAnySector',
          self.USB_TYPE,
          int(hotel_id),
          int(slot),
          0, 0, 1,
          checkin_str.encode('ascii'),
          checkout_str.encode('ascii'),
          room_str.encode('ascii'),
          output_buffer
       )

       if ret != 0:
          raise Exception(f"FloorCardAnySector failed. Error code: {ret}")

       return output_buffer.value.decode('ascii', errors='ignore').strip()

    # ============================================================
    # BUILDING CARDS
    # ============================================================

    def write_building_card(self, hotel_id: int, building: int,
                            checkin_dt: datetime, checkout_dt: datetime,
                            slot: int = 1) -> str:
       """Write a building card (opens all doors in a building)."""
       if not self.driver or not self.driver.dll:
          return f"DEMO_BUILDING_{hotel_id}_{building}_{slot}"

       checkin_str = checkin_dt.strftime("%y%m%d%H%M")
       checkout_str = checkout_dt.strftime("%y%m%d%H%M")
       room_str = f"{int(building) * 1000:08d}"

       output_buffer = ctypes.create_string_buffer(512)

       ret = self.driver.call(
          'BuildingCard',
          self.USB_TYPE,
          int(hotel_id),
          int(slot),
          0, 0, 1,
          checkin_str.encode('ascii'),
          checkout_str.encode('ascii'),
          room_str.encode('ascii'),
          output_buffer
       )

       if ret != 0:
          raise Exception(f"BuildingCard failed. Error code: {ret}")

       return output_buffer.value.decode('ascii', errors='ignore').strip()

    # ============================================================
    # EMERGENCY CARDS
    # ============================================================

    def write_emergency_card(self, hotel_id: int,
                             checkin_dt: datetime, checkout_dt: datetime,
                             slot: int = 1) -> str:
       """Write an emergency card (overrides ALL security)."""
       if not self.driver or not self.driver.dll:
          return f"DEMO_EMERGENCY_{hotel_id}_{slot}"

       checkin_str = checkin_dt.strftime("%y%m%d%H%M")
       checkout_str = checkout_dt.strftime("%y%m%d%H%M")

       output_buffer = ctypes.create_string_buffer(512)

       ret = self.driver.call(
          'EmergencyCard',
          self.USB_TYPE,
          int(hotel_id),
          int(slot),
          0, 1, 1,
          checkin_str.encode('ascii'),
          checkout_str.encode('ascii'),
          b"00000000",
          output_buffer
       )

       if ret != 0:
          raise Exception(f"EmergencyCard failed. Error code: {ret}")

       return output_buffer.value.decode('ascii', errors='ignore').strip()

    # ============================================================
    # GROUP CARDS
    # ============================================================

    def write_group_card(self, hotel_id: int, group_id: int,
                         checkin_dt: datetime, checkout_dt: datetime,
                         slot: int = 1) -> str:
       """Write a group card (access to a group of rooms)."""
       if not self.driver or not self.driver.dll:
          return f"DEMO_GROUP_{hotel_id}_{group_id}_{slot}"

       checkin_str = checkin_dt.strftime("%y%m%d%H%M")
       checkout_str = checkout_dt.strftime("%y%m%d%H%M")
       room_str = f"{int(group_id):08d}"

       output_buffer = ctypes.create_string_buffer(512)

       ret = self.driver.call(
          'GroupCard',
          self.USB_TYPE,
          int(hotel_id),
          int(slot),
          0, 0, 1,
          checkin_str.encode('ascii'),
          checkout_str.encode('ascii'),
          room_str.encode('ascii'),
          output_buffer
       )

       if ret != 0:
          raise Exception(f"GroupCard failed. Error code: {ret}")

       return output_buffer.value.decode('ascii', errors='ignore').strip()

    # ============================================================
    # INITIALIZATION CARDS
    # ============================================================

    def write_ini_card(self, hotel_id: int, checkin_dt: datetime,
                       checkout_dt: datetime, slot: int = 1) -> str:
       """Write an initialization card (IniCard)."""
       if not self.driver or not self.driver.dll:
          return f"DEMO_INI_{hotel_id}_{slot}"

       checkin_str = checkin_dt.strftime("%y%m%d%H%M")
       checkout_str = checkout_dt.strftime("%y%m%d%H%M")

       output_buffer = ctypes.create_string_buffer(512)

       ret = self.driver.call(
          'IniCard',
          self.USB_TYPE,
          int(hotel_id),
          int(slot),
          0, 1, 1,
          checkin_str.encode('ascii'),
          checkout_str.encode('ascii'),
          b"00000000",
          output_buffer
       )

       if ret != 0:
          raise Exception(f"IniCard failed. Error code: {ret}")

       return output_buffer.value.decode('ascii', errors='ignore').strip()

    # ============================================================
    # TIME & ROOM SET CARDS
    # ============================================================

    def write_clock_card(self, hotel_id: int, target_time_str: str) -> str:
       """Write a real-time clock synchronization card."""
       if not self.driver or not self.driver.dll:
          return f"DEMO_TIME_SYNC_{target_time_str}"

       try:
          parsed_dt = datetime.strptime(target_time_str, "%Y-%m-%d %H:%M")
       except ValueError:
          parsed_dt = datetime.now()

       formatted_time_str = parsed_dt.strftime("%y%m%d%H%M")
       output_buffer = ctypes.create_string_buffer(512)

       # FIXED: Changed call signature from legacy 'TimeCard' to documented 'TimeSetCard'
       ret = self.driver.call(
          'TimeSetCard',
          self.USB_TYPE,
          int(hotel_id),
          0, 0, 0, 0, # Card layout sector parameter blocks
          formatted_time_str.encode('ascii'),
          b"", b"", # Optional string registers
          output_buffer
       )
       if ret != 0:
          raise Exception(f"TimeSetCard failed. Native error: {ret}")

       return output_buffer.value.decode('ascii', errors='ignore').strip()

    def write_room_definition_card(self, hotel_id: int, lock_no: Any) -> str:
       """Write a room definition/setting card."""
       if not self.driver or not self.driver.dll:
          return f"DEMO_ROOM_DEF_{lock_no}"

       output_buffer = ctypes.create_string_buffer(512)
       formatted_lock_str = f"{int(lock_no):08d}" if str(lock_no).isdigit() else f"{str(lock_no):0>8}"

       # FIXED: Remapped legacy string call 'RoomCard' to standard signature 'RoomSetCard'
       ret = self.driver.call(
          'RoomSetCard',
          self.USB_TYPE,
          int(hotel_id),
          1, 0, 0, 0,
          b"0000000000", b"0000000000", # Baseline empty validation timestamp structures
          formatted_lock_str.encode('ascii'),
          output_buffer
       )
       if ret != 0:
          raise Exception(f"RoomSetCard failed. Native error: {ret}")

       return output_buffer.value.decode('ascii', errors='ignore').strip()

    def write_room_set_card(self, hotel_id: int, room_number: int,
                            checkin_dt: datetime, checkout_dt: datetime,
                            slot: int = 1) -> str:
       """Write a room set configuration card."""
       if not self.driver or not self.driver.dll:
          return f"DEMO_ROOMSET_{hotel_id}_{room_number}_{slot}"

       checkin_str = checkin_dt.strftime("%y%m%d%H%M")
       checkout_str = checkout_dt.strftime("%y%m%d%H%M")
       room_str = f"{int(room_number):08d}" if str(room_number).isdigit() else f"{str(room_number):0>8}"

       output_buffer = ctypes.create_string_buffer(512)

       ret = self.driver.call(
          'RoomSetCard',
          self.USB_TYPE,
          int(hotel_id),
          int(slot),
          0, 0, 1,
          checkin_str.encode('ascii'),
          checkout_str.encode('ascii'),
          room_str.encode('ascii'),
          output_buffer
       )

       if ret != 0:
          raise Exception(f"RoomSetCard failed. Error code: {ret}")

       return output_buffer.value.decode('ascii', errors='ignore').strip()

    # ============================================================
    # CARD MANAGEMENT
    # ============================================================

    def erase_card(self) -> bool:
       """Erase/clear the current card."""
       if not self.driver or not self.driver.dll:
          return True

       output_buffer = ctypes.create_string_buffer(512)
       ret = self.driver.call('CardErase', self.USB_TYPE, output_buffer)
       return ret == 0

    def reset_card(self) -> bool:
       """Reset the current card."""
       if not self.driver or not self.driver.dll:
          return True

       output_buffer = ctypes.create_string_buffer(512)
       ret = self.driver.call('ResetCard', self.USB_TYPE, output_buffer)
       return ret == 0

    def check_out_card(self) -> bool:
       """Check out the current card (mark as checked out)."""
       if not self.driver or not self.driver.dll:
          return True

       output_buffer = ctypes.create_string_buffer(512)
       ret = self.driver.call('CheckOutCard', self.USB_TYPE, output_buffer)
       return ret == 0

    def limit_card(self, card_data: str) -> bool:
       """Add a card to the blacklist (LimitCard)."""
       if not self.driver or not self.driver.dll:
          return True

       buffer = ctypes.create_string_buffer(card_data.encode('ascii'))
       ret = self.driver.call('LimitCard', self.USB_TYPE, buffer)
       return ret == 0

    # ============================================================
    # DIAGNOSTICS / PARSING
    # ============================================================

    def verify_card(self, hotel_id: int) -> Dict[str, str]:
       """Verify a card by reading and decrypting its data."""
       if not self.driver or not self.driver.dll:
          return {
             'raw_data': 'DEMO_RAW_DATA',
             'card_type': '6',
             'room_raw': '00000104',
             'checkout_raw': '2601010000'
          }

       raw_data = self.read_card_raw()
       raw_buffer = ctypes.create_string_buffer(raw_data.encode('ascii'))

       result = {
          'raw_data': raw_data,
          'hotel_id_used': hotel_id
       }

       # Card Type Extraction
       type_buf = ctypes.create_string_buffer(64)
       ret = self.driver.call('GetCardTypeByCardDataStr', raw_buffer, type_buf)
       result['card_type'] = type_buf.value.decode('ascii', errors='ignore').strip() if ret == 0 else f"Error: {ret}"

       # Room Code Extraction
       lock_buf = ctypes.create_string_buffer(64)
       ret = self.driver.call('GetGuestLockNoByCardDataStr', int(hotel_id), raw_buffer, lock_buf)
       if ret == 0:
          room_raw = lock_buf.value.decode('ascii', errors='ignore').strip()
          result['room_raw'] = room_raw
          if room_raw and room_raw.isdigit():
             room_int = int(room_raw)
             if room_int > 0:
                floor = room_int // 100
                room = room_int % 100
                result['room_display'] = f"{floor}-{room:02d}"
             else:
                result['room_display'] = room_raw
       else:
          result['room_raw'] = f"Error: {ret}"
          result['room_display'] = f"Error: {ret}"
          error_msgs = {
             1: "Invalid card data",
             2: "Not a hotel card",
             3: "Not a guest card"
          }
          result['error'] = error_msgs.get(ret, f"Unknown error: {ret}")

       # Checkout Expiry Extraction
       etime_buf = ctypes.create_string_buffer(64)
       ret = self.driver.call('GetGuestETimeByCardDataStr', int(hotel_id), raw_buffer, etime_buf)
       if ret == 0:
          checkout_raw = etime_buf.value.decode('ascii', errors='ignore').strip()
          result['checkout_raw'] = checkout_raw
          if len(checkout_raw) >= 10 and checkout_raw.isdigit():
             year = 2000 + int(checkout_raw[0:2])
             month = int(checkout_raw[2:4])
             day = int(checkout_raw[4:6])
             hour = int(checkout_raw[6:8])
             minute = int(checkout_raw[8:10])
             result['checkout_display'] = f"{year:04d}-{month:02d}-{day:02d} {hour:02d}:{minute:02d}"
       else:
          result['checkout_raw'] = f"Error: {ret}"
          result['checkout_display'] = f"Error: {ret}"

       if len(raw_data) >= 32:
          result['caud'] = raw_data[24:32]
       else:
          result['caud'] = 'N/A'

       return result

    def get_card_type(self, raw_data: str) -> str:
       """Get card type from raw data."""
       if not raw_data:
          return "N/A"

       raw_buffer = ctypes.create_string_buffer(raw_data.encode('ascii'))
       type_buf = ctypes.create_string_buffer(64)

       ret = self.driver.call('GetCardTypeByCardDataStr', raw_buffer, type_buf)
       if ret == 0:
          return type_buf.value.decode('ascii', errors='ignore').strip()
       return f"Error: {ret}"

    def get_room_number(self, hotel_id: int, raw_data: str) -> str:
       """Decrypt room number from raw data."""
       if not raw_data:
          return "N/A"

       raw_buffer = ctypes.create_string_buffer(raw_data.encode('ascii'))
       lock_buf = ctypes.create_string_buffer(64)

       ret = self.driver.call('GetGuestLockNoByCardDataStr', int(hotel_id), raw_buffer, lock_buf)
       if ret == 0:
          return lock_buf.value.decode('ascii', errors='ignore').strip()
       return f"Error: {ret}"

    def get_checkout_time(self, hotel_id: int, raw_data: str) -> str:
       """Decrypt checkout time from raw data."""
       if not raw_data:
          return "N/A"

       raw_buffer = ctypes.create_string_buffer(raw_data.encode('ascii'))
       etime_buf = ctypes.create_string_buffer(64)

       ret = self.driver.call('GetGuestETimeByCardDataStr', int(hotel_id), raw_buffer, etime_buf)
       if ret == 0:
          return etime_buf.value.decode('ascii', errors='ignore').strip()
       return f"Error: {ret}"

    # ============================================================
    # UTILITY
    # ============================================================

    def get_dll_version(self) -> str:
       """Get the DLL version string safely without pointer truncation."""
       return self.get_version()

    def is_dll_loaded(self) -> bool:
       """Check if the DLL is loaded."""
       return self.driver is not None and self.driver.dll is not None

    def get_available_functions(self) -> list:
       """Get list of available functions."""
       if not self.driver:
          return []
       return [k for k, v in self.driver.functions.items() if v is not None]