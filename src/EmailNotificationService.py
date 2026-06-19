from jinja2 import Environment, FileSystemLoader
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime
import os


class EmailNotificationService:
	def __init__(self, sender_email, sender_password):
		self.sender_email = sender_email
		self.sender_password = sender_password
		self.template_dir = '../templates'  # Folder where templates are stored
		self.env = Environment(loader=FileSystemLoader(self.template_dir))

	def send_congratulation_email(self, recipient_email:str, staff_id:str, username:str, password, fullname:str):
		"""Send congratulation email with credentials"""
		template = self.env.get_template('congratulations_template.html')

		# Prepare data
		data = {
			'staff_id': staff_id,
			'username': username,
			'password': password,
			# 'login_url': login_url
		}

		# Render HTML
		html_content = template.render(**data)

		# Send email
		return self._send_email(
			recipient_email,
			f'🎉 Welcome to the Team! - {username}',
			html_content
		)

	# def notification(self, recipient_email: str,fullname: str ,staff_id: str, username: str, role:str , date, status: str, **kwargs):
	# 	"""Send check-in or check-out notification"""
	# 	template = self.env.get_template('attendance_notification_template.html')
	#
	# 	# Prepare data
	# 	data = {
	# 		'Staff_id': staff_id,
	# 		'Username': username,
	# 		'Role': role,  # 'checkin' or 'checkout'
	# 		'Rgistered On': date,
	# 		'Status': status,
	# 	}
	#
	# 	subject = f'✅ CongratCheck-in Confirmation - {fullname}'
	# 	# Render HTML
	# 	html_content = template.render(**data)
	#
	# 	# Send email
	# 	return self._send_email(recipient_email, subject, html_content)

	def _send_email(self, recipient_email, subject, html_content):
		"""Helper method to send email"""
		try:
			msg = MIMEMultipart()
			msg['From'] = self.sender_email
			msg['To'] = recipient_email
			msg['Subject'] = subject

			msg.attach(MIMEText(html_content, 'html'))

			# SMTP setup (using Gmail as example)
			server = smtplib.SMTP('smtp.gmail.com', 587)
			server.starttls()
			server.login(self.sender_email, self.sender_password)
			server.send_message(msg)
			server.quit()

			print(f"✅ Email sent successfully to {recipient_email}")
			return True

		except Exception as e:
			print(f"❌ Failed to send email: {e}")
			return False


# ================== USAGE EXAMPLES ==================
