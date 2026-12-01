UUDS QMS Portal — Office launcher (like your other KMB systems)
================================================================

WHAT THIS IS
------------
Same idea as run_kmb_system.bat:
  - Starts a real-ish server (Waitress), not the Django test warning style for daily use
  - Listens on the network so other PCs open by IP
  - Can start with NO black shell window (use the .vbs)

FILES
-----
  run_qms_portal_hidden.vbs   <-- double-click this daily (no CMD window)
  run_qms_portal.bat          <-- actual start logic (Waitress + browser)
  stop_qms_portal.bat         <-- stop the server
  README_QMS_LAUNCHER.txt     <-- this file

ONE-TIME SETUP ON QUALITY LAPTOP
--------------------------------
1. Copy project to:
     C:\Project\UUDS_QMS_Portal

2. Create venv and install packages:
     cd C:\Project\UUDS_QMS_Portal
     python -m venv venv
     venv\Scripts\activate
     pip install -r requirements.txt
     pip install waitress
     python manage.py migrate

3. Create users for the 4 people (or tell me roles and we script it):
     python manage.py createsuperuser

4. Edit run_qms_portal.bat if your folder path is different:
     set PROJECT_DIR=C:\Project\UUDS_QMS_Portal
     set PORT=8008

5. Copy these launcher files into:
     C:\Project\UUDS_QMS_Portal\
   or any folder you like (paths inside .bat must still point to project).

6. Optional: create Desktop shortcut to run_qms_portal_hidden.vbs
     Name: UUDS QMS Portal

DAILY USE
---------
  Quality PC: double-click "UUDS QMS Portal" shortcut (the .vbs)
  Team (3 others): open browser
      http://QUALITY-PC-IP:8008
  Example: http://192.168.1.50:8008

  Login with their own username/password.

STOP
----
  Double-click stop_qms_portal.bat
  or restart PC.

NOTE ABOUT "development server" WARNING
---------------------------------------
  This launcher uses Waitress (same style as your Tools ERP / Material apps).
  You should NOT see the Django runserver warning when using this method.

PORTS USED BY YOUR OTHER SYSTEMS (do not collide)
-------------------------------------------------
  8000 Tools ERP
  8001 SpareParts
  8002 Monitoring
  8003 Material
  8004 RepairParts
  8008 QMS Portal  (this one)
