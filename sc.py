import ctypes
import os
import time
from ctypes import c_char_p, c_int, create_string_buffer

class ProRFLWrapper:
    def __init__(self, dll_path):
        self.dll = ctypes.WinDLL(dll_path)

    # --- Initialization (Ordinals 74 & 37) ---
    def initialize_usb(self, buffer_size=256):
        """Initializes USB hardware using Ordinal 74 (initializeUSB).
        Returns True on success, False on failure (with error message from DLL).
        """
        try:
            func = self.dll[74]
            func.argtypes = [c_char_p]          # DLL writes error string here
            func.restype = c_int                # 0 = success, non-zero = failure

            error_buffer = create_string_buffer(buffer_size)
            result = func(error_buffer)

            if result == 0:
                return True
            else:
                error_msg = error_buffer.value.decode('utf-8', errors='ignore').strip()
                print(f"initializeUSB failed: {error_msg}")
                return False
        except Exception as e:
            print(f"Exception in initialize_usb: {e}")
            return False

    def init_card(self, buffer_size=256):
        """Initializes card reader using Ordinal 37 (IniCard).
        Returns True on success, False on failure (with error message from DLL).
        """
        try:
            func = self.dll[37]
            func.argtypes = [c_char_p]          # DLL writes error string here
            func.restype = c_int                # 0 = success, non-zero = failure

            error_buffer = create_string_buffer(buffer_size)
            result = func(error_buffer)

            if result == 0:
                return True
            else:
                error_msg = error_buffer.value.decode('utf-8', errors='ignore').strip()
                print(f"init_card failed: {error_msg}")
                return False
        except Exception as e:
            print(f"Exception in init_card: {e}")
            return False

    # --- Hardware Operations ---
    def read_card(self, buffer_size=256):
        read_func = self.dll[47]  # Ordinal 47 = ReadCard
        read_func.argtypes = [c_char_p]
        read_func.restype = c_int
        buffer = create_string_buffer(buffer_size)
        if read_func(buffer) == 0:
            return buffer.value.decode('utf-8', errors='ignore')
        return None

    def beep(self, duration_ms=200):
        try:
            # Ordinal 4 = Buzzer
            self.dll.Buzzer(duration_ms)
        except Exception:
            pass

    # --- Standardized Getter Methods ---
    def _call_string_func(self, func_name, input_str, buffer_size=256):
        func = getattr(self.dll, func_name)
        func.argtypes = [c_char_p, c_char_p]
        func.restype = c_int
        buffer = create_string_buffer(buffer_size)
        result = func(input_str.encode('utf-8'), buffer)
        return buffer.value.decode('utf-8', errors='ignore') if result == 0 else None

    # Getters (names confirmed in export dump)
    def get_card_type(self, data):   return self._call_string_func("GetCardTypeByCardDataStr", data)
    def get_start_time(self, data):  return self._call_string_func("GetGuestSTimeByCardDataStr", data)
    def get_end_time(self, data):    return self._call_string_func("GetGuestETimeByCardDataStr", data)
    def get_lock_no(self, data):     return self._call_string_func("GetGuestLockNoByCardDataStr", data)
    def get_open_record(self, data): return self._call_string_func("GetOpenRecordByDataStr", data)

def monitor_reader():
    dll_path = os.path.abspath("sdk/proRFL.dll")
    rfid = ProRFLWrapper(dll_path)

    # if not rfid.initialize_usb() or not rfid.init_card():
    #     print("Hardware initialization failed.")
    #     return
    #
    # print("Monitoring for cards... (Press Ctrl+C to stop)")
    # try:
    #     while True:
    #         raw_data = rfid.read_card()
    #         if raw_data:
    #             print(f"\n[DATA] {raw_data}")
    #             print(f"Type:  {rfid.get_card_type(raw_data)}")
    #             print(f"Lock:  {rfid.get_lock_no(raw_data)}")
    #             print(f"Start: {rfid.get_start_time(raw_data)}")
    #             print(f"End:   {rfid.get_end_time(raw_data)}")
    #             print(f"Rec:   {rfid.get_open_record(raw_data)}")
    #             rfid.beep(300)
    #         time.sleep(0.3)
    # except KeyboardInterrupt:
    #     print("\nStopped.")

    # hUSB = rfid.initialize_usb()
    # if hUSB == -1 or hUSB == 0:
    #     print("USB init failed")
    # else:
    #     if rfid.init_card(hUSB) == 0:
    #         print("Card reader ready")
    raw = rfid.read_card()
    if raw:
        print("Card read successfully:", raw)
    else:
        print("No card detected (waiting...)")
if __name__ == "__main__":
    monitor_reader()