# Network Device Status Monitor

## 📌 Project Description
The Network Device Status Monitor is a full-stack web application that checks whether
network devices are online or offline using ICMP ping. The system provides a simple,
user-friendly dashboard where users can monitor device availability in real time.
It is designed for educational purposes to demonstrate networking concepts along with
full-stack web development.

---

## 🛠 Technologies Used

### Backend
- Python
- Flask Framework
- SQLite Database
- ICMP Ping (system command)

### Frontend
- HTML
- CSS (Glassmorphism UI)
- JavaScript
- Chart.js (for live status visualization)

---

## ⚙ Installation Steps

1. Install Python (version 3.10 or above)
2. Clone or download this repository
3. Navigate to the project directory
4. Install required dependencies:
   ```bash
   pip install flask werkzeug

▶ How to Run the Project
Open Command Prompt or Terminal
Navigate to the project folder
Run the application:
python app.py

🔐 Default Login Credentials
Email: admin@example.com
Password: admin123

🧪 Example IP Addresses for Testing
Online IPs
8.8.8.8 (Google DNS)
1.1.1.1 (Cloudflare DNS)

Offline IPs
10.255.255.1
192.0.2.1

📊 Features
User authentication (Admin / Viewer)
Add and delete network devices
Real-time online/offline status check
ICMP ping-based monitoring
Status history logging
Doughnut chart visualization
Modern glassmorphism UI

⚠ Limitations
ICMP ping may be blocked by some networks
Does not monitor performance metrics like latency or bandwidth
Manual device entry required

🚀 Future Enhancements
Automatic device discovery
TCP/HTTP-based availability checks
Email alert notifications
Performance monitoring

📚 Conclusion
This project demonstrates practical implementation of computer networking concepts
combined with full-stack web development. It is suitable for academic and learning purposes.