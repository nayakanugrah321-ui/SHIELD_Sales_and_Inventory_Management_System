📋 How to Run
Clone the Repository:

Bash

git clone [https://github.com/your-username/shield-asset-management.git](https://github.com/your-username/shield-asset-management.git)
cd shield-asset-management
Configure Email (Optional):
If you want the receipt emailing feature to work, open sales.py and update the following variables:

SENDER_EMAIL: Your Gmail address.
SENDER_PASSWORD: Your Gmail App Password (not your regular password).

Launch the System:
Run the main entry point:

Bash
python main.py
🔐 Default Access Keys
Upon the first run, the system initializes with the following demo agents:

Admin Access:

Username: NICK
Password: 1234

Staff Access:

Username: TONY, CAPTAIN, or THOR
Password: 1234

📂 Project Structure
main.py: The entry point of the application.
login.py: Secure login interface with CAPTCHA.
dashboard.py: Central command center based on clearance level.
inventory.py: Armory and asset management logic.
sales.py: Equipment issuance, bill generation, and emailing.
users.py: Personnel roster and admin authorization system.
database.py: SQLite initialization and connection handling.
