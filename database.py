import sqlite3
import threading
import time

# For å legge til kort i databasen, bruk funksjonen: save_card(Database, KortID, KortNavn, Sang, StartToggle)
# For å slette kort fra databasen, bruk funksjonen: delete_card(Database, KortID, KortNavn)
# For å avlese hele databasen, bruk funksjonen: Hent_tabell(Database)

behandle_database_lock = threading.Lock()

import os
from pathlib import Path

DATA_DIR = (
    Path(os.environ["LOCALAPPDATA"])
    / "Elektra"
    / "Kontoret System"
    / "Server"
)

DATA_DIR.mkdir(parents=True, exist_ok=True)

def connect_database(Database):
    database_path = DATA_DIR / Path(Database).name
    return sqlite3.connect(database_path)


def Make_a_table(Database):
    conn = connect_database(Database)
    cursor = conn.cursor()

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS kort (
            id INTEGER PRIMARY KEY,
            KortID TEXT,
            KortNavn TEXT,
            Sang TEXT,
            Start BOOL,
            volum REAL,
            Stopp_spotify BOOL,
            Scene TEXT,
            Broadcast TEXT DEFAULT ''
        )
    ''')

    # Sjekk om Broadcast finnes i eksisterende database
    cursor.execute("PRAGMA table_info(kort)")
    kolonner = [rad[1] for rad in cursor.fetchall()]

    # Legg til Broadcast dersom kolonnen mangler
    if "Broadcast" not in kolonner:
        cursor.execute(
            "ALTER TABLE kort ADD COLUMN Broadcast TEXT DEFAULT ''"
        )

    conn.commit()
    conn.close()

def ToLower(tekst):
    return tekst.lower()

def Append_database(Database, KortID, KortNavn, Sang, Start,
                    volum, stopp_spotify, Scene, Broadcast):

    Make_a_table(Database)

    conn = connect_database(Database)
    cursor = conn.cursor()

    cursor.execute('''
        INSERT INTO kort (
            KortID,
            KortNavn,
            Sang,
            Start,
            volum,
            stopp_spotify,
            Scene,
            Broadcast
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    ''', (
        KortID, KortNavn, Sang, Start,
        volum, stopp_spotify, Scene, Broadcast
    ))

    conn.commit()
    conn.close()


def Skriv_ut_tabell(Database):
    conn = connect_database(Database)
    cursor = conn.cursor()

    # Hent alle rader fra tabellen
    cursor.execute('SELECT * FROM kort')
    rader = cursor.fetchall()

    # Skriv ut med kolonnenavn og pene rader
    print("ID | KortID   | KortNavn | Sang      | Start")
    print("---|----------|----------|-----------|------")
    for rad in rader:
        print(f"{rad[0]:<3}| {rad[1]:<9}| {rad[2]:<9}| {rad[3]:<10}| {rad[4]}")

    conn.close()


def hent_sang_fra_kortid(Database, kortID):
    Make_a_table(Database)

    conn = connect_database(Database)
    cursor = conn.cursor()

    cursor.execute('''
        SELECT Sang, Start, volum, Stopp_spotify, Scene, Broadcast
        FROM kort
        WHERE KortID = ?
    ''', (kortID,))

    rad = cursor.fetchone()

    conn.close()

    if rad:
        return rad[0], rad[1], rad[2], rad[3], rad[4], rad[5]
    else:
        return None

def Sjekk_KortID_database(Database, KortID):
    # Lag (eller koble til) en database
    conn = connect_database(Database)
    cursor = conn.cursor()

    # Sjekk om personen allerede finnes
    cursor.execute('SELECT * FROM kort WHERE KortID = ?', (KortID,))
    resultat = cursor.fetchone()

    if resultat:
        cursor.close()
        return True, resultat[0]
    else:
        cursor.close()
        return False, None

def Sjekk_KortNavn_database(Database, KortNavn):
    # Lag (eller koble til) en database
    conn = connect_database(Database)
    cursor = conn.cursor()

    # Sjekk om personen allerede finnes
    cursor.execute('SELECT * FROM kort WHERE KortNavn = ?', (KortNavn,))
    resultat = cursor.fetchone()

    if resultat:
        cursor.close()
        return True, resultat[0]
    else:
        cursor.close()
        return False, None


def update_Database(rad, Database, KortID, KortNavn, Sang,
                    Start, volum, stopp_spotify, Scene, Broadcast):

    conn = connect_database(Database)
    cursor = conn.cursor()

    cursor.execute('''
        UPDATE kort
        SET KortID = ?,
            KortNavn = ?,
            Sang = ?,
            Start = ?,
            volum = ?,
            stopp_spotify = ?,
            Scene = ?,
            Broadcast = ?
        WHERE id = ?
    ''', (
        KortID, KortNavn, Sang, Start,
        volum, stopp_spotify, Scene, Broadcast, rad
    ))

    conn.commit()
    conn.close()

def Add_to_Database(Database, KortID, KortNavn, Sang,
                    Start, volum, stopp_spotify, Scene, Broadcast):

    with behandle_database_lock:
        Make_a_table(Database)

        if Sjekk_KortID_database(Database, KortID)[0]:
            update_Database(
                Sjekk_KortID_database(Database, KortID)[1],
                Database, KortID, KortNavn, Sang,
                Start, volum, stopp_spotify, Scene, Broadcast
            )

        else:
            Append_database(
                Database, KortID, KortNavn, Sang,
                Start, volum, stopp_spotify, Scene, Broadcast
            )

def save_card(Database, KortID, KortNavn, Sang, Start,
              volum, stopp_spotify, Scene, Broadcast=""):

    Make_a_table(Database)
    KortNavn = ToLower(KortNavn)

    if Sjekk_KortID_database(Database, KortID)[0]:
        Add_to_Database(
            Database, KortID, KortNavn, Sang,
            Start, volum, stopp_spotify, Scene, Broadcast
        )

        return "Kort-ID finnes allerede, verdier oppdatert"

    elif Sjekk_KortNavn_database(Database, KortNavn)[0]:
        return "Dette navnet er allerede tatt, kort ikke lagret"

    Add_to_Database(
        Database, KortID, KortNavn, Sang,
        Start, volum, stopp_spotify, Scene, Broadcast
    )

    if Sjekk_KortID_database(Database, KortID)[0]:
        return f"Kortet: [{KortID}, {KortNavn}] ble lagt til i databasen"
    else:
        return "Kortet ble ikke lagt til i databasen"


def slett_KortID(Database, KortID):
    with behandle_database_lock:
        conn = connect_database(Database)
        cursor = conn.cursor()

        cursor.execute("DELETE FROM kort WHERE KortID = ?", (KortID,))

        conn.commit()
        conn.close()

def delete_card_by_id(Database, KortID):
    #print("sletter kort")
    if (Sjekk_KortID_database(Database, KortID)[0] == False):
        slett_KortID(Database, KortID)
        return "Kortet finnes ikke i databasen"
        
    slett_KortID(Database, KortID)
    #print(Sjekk_KortID_database(Database, KortID)[0])

    if (Sjekk_KortID_database(Database, KortID)[0] == False):
        return "kortet ble slettet fra databasen"
    else:
        return "kortet ble ikke slettet fra databasen"


def slett_KortNavn(Database, KortNavn):
    with behandle_database_lock:
        conn = connect_database(Database)
        cursor = conn.cursor()

        cursor.execute("DELETE FROM kort WHERE KortNavn = ?", (KortNavn,))

        conn.commit()
        conn.close()

def delete_card_by_name(Database, KortNavn):
    #print("sletter kort")
    if (Sjekk_KortNavn_database(Database, KortNavn)[0] == False):
        slett_KortNavn(Database, KortNavn)
        return "Kortet finnes ikke i databasen"
    
    slett_KortNavn(Database, KortNavn)
    #print(Sjekk_KortNavn_database(Database, KortNavn)[0])

    if (Sjekk_KortNavn_database(Database, KortNavn)[0] == False):
        return "Kortet ble slettet fra databasen"
    else:
        return "Kortet ble ikke slettet fra databasen"


def delete_card(Database, KortID, KortNavn):
    KortNavn = ToLower(KortNavn)
    if Sjekk_KortID_database(Database, KortID)[0]:
        slett_KortID(Database, KortID)    
        return f"Slettet kort med ID: {KortID}"
    if Sjekk_KortNavn_database(Database, KortNavn)[0]:
        slett_KortNavn(Database, KortNavn)
        return f"Slettet kort med Navn: {KortNavn}"
    return f"Forsøkte å slette: [{KortID}, {KortNavn}], men kortet finnes ikke"



def Hent_tabell(Database):
    conn = connect_database(Database)
    cursor = conn.cursor()

    Make_a_table(Database)

    cursor.execute('SELECT * FROM kort')
    rader = cursor.fetchall()

    conn.close()
    return rader  # Ikke tekst, men en liste av tuples


#Add_to_Database('min_database.db', '1237', 'Trond', 'Humble', True)
#slett_KortNavn('min_database.db', 'Noah')
#delete_card_by_name('min_database.db', 'Noah')

#Skriv_ut_tabell('min_database.db')
