from PyQt5.QtCore import QThread, pyqtSignal

from Helpers import Helpers


class CardWorker(QThread):
	finished = pyqtSignal(dict)

	def __init__(self, system, checkin, checkout, room_no):
		super().__init__()
		self.system = system
		self.checkin = checkin
		self.checkout = checkout
		self.room_no = room_no

	def run(self):
		try:
			# Generate lock ID and format dates
			lock_no = Helpers.generate_lock_no(1, 1, self.room_no)
			date_in = Helpers.convert_to_10_digit_format(self.checkin)
			date_out = Helpers.convert_to_10_digit_format(self.checkout)

			# Execute DLL write
			success, msg = self.system.encoder.issue_card(date_in, date_out, lock_no)
			self.finished.emit({"success": success, "message": msg})
		except Exception as e:
			self.finished.emit({"success": False, "message": str(e)})