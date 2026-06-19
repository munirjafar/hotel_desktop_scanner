"""
HOTEL LOCK MANAGEMENT SYSTEM
============================
Complete desktop application with:
- Role-based access control (Admin, ICT, Manager, Receptionist)
- Guest check-in with hourly/nightly pricing
- VAT calculation (7.5%)
- Card issuance with E001... format
- Real-time card verification
- Encoder status display
"""

import os
import sys
import logging
from datetime import datetime

from PyQt5.QtGui import QIcon
from PyQt5.QtWidgets import *
from PyQt5.QtCore import *
from PyQt5.QtWebEngineWidgets import QWebEngineView
from PyQt5.QtWebChannel import QWebChannel

from src.BackendBridge import BackendBridge
from src.HotelSystem import HotelSystem
from src.ProRFLEncoder import ProRFLEncoder

logger = logging.getLogger("HotelLockApplication")


# ============================================================
# ENCODER STATUS WIDGET
# ============================================================
class EncoderStatusWidget(QWidget):
    """Widget to display encoder connection status"""

    # FIXED: Accept shared encoder state engine reference to prevent Win32 DLL double-open lockups
    def __init__(self, encoder_instance: ProRFLEncoder, parent=None):
        super().__init__(parent)
        self.encoder = encoder_instance
        self.status_icon = QLabel()
        self.status_text = QLabel()
        self.version_label = QLabel()

        # self.setup_ui()
        # self.update_status()

        # Update status every 10 seconds
        self.timer = QTimer()
        self.timer.timeout.connect(self.update_status)
        self.timer.start(10000)

    # def setup_ui(self):
    #     layout = QHBoxLayout()
    #     layout.setContentsMargins(0, 0, 0, 0)
    #     layout.setSpacing(8)
    #
    #     # Status icon (LED indicator)
    #     self.status_icon.setFixedSize(14, 14)
    #     self.status_icon.setStyleSheet("""
    #         border-radius: 7px;
    #         background-color: #6c757d;
    #     """)
    #     layout.addWidget(self.status_icon)
    #
    #     # Status text
    #     self.status_text.setStyleSheet("font-size: 12px; font-weight: 500;")
    #     layout.addWidget(self.status_text)
    #
    #     # Separator
    #     separator = QLabel("|")
    #     separator.setStyleSheet("color: #6c757d; font-size: 12px;")
    #     layout.addWidget(separator)
    #
    #     # Version
    #     self.version_label.setStyleSheet("font-size: 11px; color: #6c757d;")
    #     layout.addWidget(self.version_label)
    #
    #     # Refresh button
    #     refresh_btn = QPushButton()
    #     refresh_btn.setIcon(QIcon.fromTheme("view-refresh"))
    #     refresh_btn.setToolTip("Refresh encoder status")
    #     refresh_btn.setStyleSheet("""
    #         QPushButton {
    #             border: none;
    #             background: transparent;
    #             padding: 4px;
    #             font-size: 12px;
    #         }
    #         QPushButton:hover {
    #             background: rgba(0,0,0,0.05);
    #             border-radius: 4px;
    #         }
    #     """)
    #     refresh_btn.clicked.connect(self.update_status)
    #     layout.addWidget(refresh_btn)
    #
    #     self.setLayout(layout)
    #
    # def update_status(self):
    #     """Update the encoder status display"""
    #     try:
    #         is_connected = self.encoder.is_dll_loaded()
    #
    #         if is_connected:
    #             try:
    #                 # Thread-safe verification check without full re-init loops
    #                 status = "Connected"
    #                 color = "#28a745"  # Green
    #             except Exception:
    #                 status = "Error"
    #                 color = "#dc3545"  # Red
    #         else:
    #             status = "Disconnected"
    #             color = "#6c757d"  # Gray
    #
    #         # Update status icon
    #         self.status_icon.setStyleSheet(f"""
    #             border-radius: 7px;
    #             background-color: {color};
    #             border: 1px solid rgba(255,255,255,0.2);
    #         """)
    #
    #         # Update status text
    #         self.status_text.setText(f"🔌 Encoder: {status}")
    #         self.status_text.setStyleSheet(f"""
    #             font-size: 12px;
    #             font-weight: 500;
    #             color: {color};
    #         """)
    #
    #         # Get version
    #         version = self.encoder.get_dll_version()
    #         if version and version != "N/A":
    #             self.version_label.setText(f"v{version}")
    #         else:
    #             self.version_label.setText("No DLL")
    #
    #     except Exception as e:
    #         logger.error(f"Status interface parsing failure: {e}")
    #         self.status_icon.setStyleSheet("""
    #             border-radius: 7px;
    #             background-color: #dc3545;
    #         """)
    #         self.status_text.setText("🔌 Encoder: Error")
    #         self.status_text.setStyleSheet("color: #dc3545; font-size: 12px; font-weight: 500;")
    #         self.version_label.setText("Error")


# ============================================================
# MAIN WINDOW
# ============================================================
class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Hotel Lock Management System")
        self.resize(1400, 900)

        # Initialize Core Controller System Orchestrator
        self.system_core = HotelSystem()

        # FIXED: Link explicitly to core module's active encoder instance to lock thread operations safely
        self.encoder = self.system_core.encoder

        # Setup menu
        self._setup_menu()

        # Create web view
        self.browser = QWebEngineView()
        self.browser.setContextMenuPolicy(Qt.CustomContextMenu)
        self.browser.customContextMenuRequested.connect(self._context_menu)
        self.setCentralWidget(self.browser)

        # Setup QWebChannel Context Pipeline Link
        self.channel = QWebChannel()
        self.backend = BackendBridge(self.system_core)
        self.channel.registerObject("backend", self.backend)
        self.browser.page().setWebChannel(self.channel)

        # FIXED: Standardized target path reference variables to home.html uniformly
        script_dir = os.path.dirname(os.path.abspath(__file__))
        html_path = os.path.join(script_dir, "home.html")

        if os.path.exists(html_path):
            self.browser.setUrl(QUrl.fromLocalFile(html_path))
        else:
            self._create_default_html(html_path)
            self.browser.setUrl(QUrl.fromLocalFile(html_path))

        QTimer.singleShot(1000, self._inject_qwebchannel)

        # Add encoder status to navbar
        # self._setup_navbar_encoder_status()

    def _setup_menu(self):
        menubar = self.menuBar()

        file_menu = menubar.addMenu('&File')
        reload_action = QAction('&Reload Page', self)
        reload_action.triggered.connect(self._reload_page)
        file_menu.addAction(reload_action)
        file_menu.addSeparator()
        exit_action = QAction('E&xit', self)
        exit_action.triggered.connect(self.close)
        file_menu.addAction(exit_action)

        tools_menu = menubar.addMenu('&Tools')
        devtools_action = QAction('&Developer Tools', self)
        devtools_action.triggered.connect(self._open_devtools)
        tools_menu.addAction(devtools_action)

        # Encoder tools submenu
        # encoder_menu = tools_menu.addMenu('Encoder')
        #
        # refresh_encoder_action = QAction('Refresh Encoder Status', self)
        # refresh_encoder_action.triggered.connect(self._refresh_encoder_status)
        # encoder_menu.addAction(refresh_encoder_action)
        #
        # encoder_info_action = QAction('Encoder Information', self)
        # encoder_info_action.triggered.connect(self._show_encoder_info)
        # encoder_menu.addAction(encoder_info_action)

        help_menu = menubar.addMenu('&Help')
        about_action = QAction('&About', self)
        about_action.triggered.connect(self._show_about)
        help_menu.addAction(about_action)

    # def _setup_navbar_encoder_status(self):
    #     """Add encoder status widget to the navbar"""
    #     status_container = QWidget()
    #     layout = QHBoxLayout()
    #     layout.setContentsMargins(0, 0, 10, 0)
    #     layout.setSpacing(0)
    #
    #     # Pass shared context reference to initialization profile
    #     self.encoder_status = EncoderStatusWidget(self.encoder)
    #     layout.addWidget(self.encoder_status)
    #
    #     status_container.setLayout(layout)
    #     self.statusBar().addPermanentWidget(status_container)



    def _context_menu(self, pos):
        menu = QMenu()
        devtools_action = QAction('Open Developer Tools', self)
        devtools_action.triggered.connect(self._open_devtools)
        menu.addAction(devtools_action)

        menu.addSeparator()

        # encoder_status_action = QAction('Refresh Encoder Status', self)
        # encoder_status_action.triggered.connect(self._refresh_encoder_status)
        # menu.addAction(encoder_status_action)

        menu.exec_(self.browser.mapToGlobal(pos))

    def _open_devtools(self):
        """Standard independent window hook to instantiate Developer Tools inspect pipeline cleanly"""
        self.devtools_window = QMainWindow()
        self.devtools_view = QWebEngineView()
        self.devtools_window.setCentralWidget(self.devtools_view)
        self.browser.page().setDevToolsPage(self.devtools_view.page())
        self.devtools_window.setWindowTitle("Developer Tools Console")
        self.devtools_window.resize(900, 600)
        self.devtools_window.show()

    def _reload_page(self):
        self.browser.reload()
        QTimer.singleShot(500, self._inject_qwebchannel)

    def _show_about(self):
        version = self.encoder.get_dll_version()

        QMessageBox.about(self, "About Hotel Lock System",
                          f"""
        <h2>🏨 Hotel Lock Management System</h2>
        <p><b>Version:</b> 3.0</p>
        <p><b>Encoder DLL Version:</b> {version}</p>
        <hr>
        <p><b>Features:</b></p>
        <ul>
            <li>Role-based access control</li>
            <li>Guest check-in with pricing</li>
            <li>Hourly/Nightly rates</li>
            <li>VAT calculation (7.5%)</li>
            <li>Card issuance (E001... format)</li>
            <li>Real-time encoder status</li>
        </ul>
        <p><b>Default Logins:</b></p>
        <ul>
            <li>admin / admin123</li>
            <li>ict / ict123</li>
            <li>manager / manager123</li>
            <li>receptionist / reception123</li>
        </ul>
        <hr>
        <p><small>Copyright &copy; 2026 - All Rights Reserved</small></p>
        """)

    def _create_default_html(self, target_path):
        """Create a minimal fallback core setup layout frame if missing"""
        html_content = '''<!DOCTYPE html>
                <html>
                <head><meta charset="utf-8"><title>Hotel System</title></head>
                    <body style="font-family: sans-serif; text-align: center; padding: 50px; background: #f3f4f6; color: #1f2937;">
                    <h1>🏨 Hotel Lock System</h1>
                    <p>Please place your production UI layout inside <strong>home.html</strong> in the working directory.</p>
                    <p>Click <strong>File -> Reload Page</strong> after building layout assets.</p>
                    <hr>
                    <p style="color: #6c757d; font-size: 12px;">Encoder Status: <span id="encoder-status">Checking...</span></p>
                    </body>
                </html>'''
        with open(target_path, "w", encoding="utf-8") as f:
            f.write(html_content)

    def _inject_qwebchannel(self):
        # FIXED: Removed references to missing get_dll_version bridge call to avoid unhandled JS runtime faults
        js = """
        if (typeof qt !== 'undefined' && qt.webChannelTransport) {
            try {
                new QWebChannel(qt.webChannelTransport, function(channel) {
                    window.backend = channel.objects.backend;
                    window.backendBridgeHostRef = channel.objects.backend;
                    console.log('✅ QWebChannel initialized safely');
                    
                    if (window.backend) {
                        window.backend.is_encoder_ready().then(function(ready) {
                            var statusEl = document.getElementById('encoder-status');
                            if (statusEl) {
                                statusEl.textContent = ready ? '✅ Connected' : '❌ Disconnected';
                                statusEl.style.color = ready ? '#28a745' : '#dc3545';
                            }
                        });
                    }
                });
            } catch(e) {
                console.log('QWebChannel initialization error:', e);
            }
        }
        """
        self.browser.page().runJavaScript(js)


# ============================================================
# RUN APPLICATION
# ============================================================
if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec_())