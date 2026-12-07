import os
from pathlib import Path

# Grunnmappe for serveren
BASE_DIR = Path(os.environ["LOCALAPPDATA"]) / "Elektra" / "Kontoret System" / "Server"
# Path til mappen som inneholder lydklippene
path_til_lydklipp = str(BASE_DIR / "sanger_kontoret") + os.sep
# Opprett mappen dersom den ikke finnes
os.makedirs(path_til_lydklipp, exist_ok=True)




# Filnavn til appikon
Icon = "ElektraLogo-01.ico"

# Serverporten
serverPort = 12000

# Kommunikasjon med QLC+
QLC_IP = "127.0.0.1"
QLC_port = 7700

# Broadcast port
broadcast_port = 5005

# Standard QLC+ scene
custom_qlc_avsluttning_default = "Fest"