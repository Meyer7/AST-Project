import requests
import sys

AMF_REGISTER_URL = "http://localhost:8001/register"
AMF_CREATE_SESSION_URL = "http://localhost:8001/create-session"
UPF_SEND_DATA_URL = "http://localhost:8004/send-data"

# Zmienna stanu telefonu przechowująca przypisany adres IP
ue_ip = None

def create_pdu_session(imsi: str) -> str | None:
    """
    Wysyła żądanie utworzenia sesji PDU do AMF i zwraca otrzymany adres IP (ue_ip).
    """
    print(f"[UE] Wysyłanie żądania POST na adres {AMF_CREATE_SESSION_URL}...")

    try:
        response = requests.post(
            AMF_CREATE_SESSION_URL,
            json={"imsi": imsi},
            timeout=10
        )
    except requests.exceptions.ConnectionError:
        print("[UE] BŁĄD: Nie udało się połączyć z AMF podczas tworzenia sesji.")
        return None
    except requests.exceptions.Timeout:
        print("[UE] BŁĄD: Przekroczono czas oczekiwania na odpowiedź podczas tworzenia sesji.")
        return None
    except requests.exceptions.RequestException as e:
        print(f"[UE] BŁĄD podczas tworzenia sesji: {e}")
        return None

    if response.status_code == 200:
        try:
            session_data = response.json()
            ip = session_data.get("ue_ip")
            if ip:
                print(f"[UE] 2. Сесію встановлено! Отримано IP: {ip}.")
                return ip
            else:
                print(f"[UE] BŁĄD: Brak pola 'ue_ip' w odpowiedzi: {session_data}")
                return None
        except ValueError:
            print(f"[UE] BŁĄD: Nieprawidłowy JSON w odpowiedzi: {response.text}")
            return None
    else:
        print(f"[UE] BŁĄD tworzenia sesji (HTTP {response.status_code}): {response.text}")
        return None

def send_user_data(ip: str, destination: str = "8.8.8.8", payload: str = "Hello Internet!") -> bool:
    """
    Symuluje wysłanie pakietu danych użytkownika przez UPF.
    """
    print(f"[UE] Wysyłanie pakietu danych POST na adres {UPF_SEND_DATA_URL}...")

    data_payload = {
        "ue_ip": ip,
        "destination": destination,
        "payload": payload
    }

    try:
        response = requests.post(UPF_SEND_DATA_URL, json=data_payload, timeout=10)
    except requests.exceptions.ConnectionError:
        print("[UE] BŁĄD: Nie udało się połączyć z UPF.")
        print("[UE]       Upewnij się, że usługa UPF jest uruchomiona na localhost:8004.")
        return False
    except requests.exceptions.Timeout:
        print("[UE] BŁĄD: Przekroczono czas oczekiwania na odpowiedź od UPF.")
        return False
    except requests.exceptions.RequestException as e:
        print(f"[UE] BŁĄD podczas wysyłania danych do UPF: {e}")
        return False

    print(f"[UE] Otrzymano odpowiedź od UPF (HTTP {response.status_code})")

    try:
        resp_data = response.json()
        print(f"[UE]    Treść odpowiedzi UPF: {resp_data}")
    except ValueError:
        print(f"[UE]    Treść odpowiedzi UPF: {response.text}")

    if response.status_code == 200:
        print("[UE] 3. Перший пакет даних успішно доставлено через UPF!")
        return True
    else:
        print(f"[UE] BŁĄD dostarczania danych przez UPF (HTTP {response.status_code}).")
        return False

def register_ue(imsi: str, key: str) -> bool:
    """
    Symuluje włączenie smartfona (UE) i wysłanie Registration Request do AMF.
    """

    global ue_ip

    print("=" * 55)
    print("[UE] 1. Włączanie telefonu (User Equipment)...")
    print(f"[UE]    Identyfikator IMSI: {imsi}")
    print("[UE] 2. Wyszukiwanie sieci 5G i przygotowanie Registration Request...")

    payload = {
        "imsi": imsi,
        "key": key
    }

    print(f"[UE] 3. Wysyłanie żądania POST na adres {AMF_REGISTER_URL}...")

    try:
        response = requests.post(AMF_REGISTER_URL, json=payload, timeout=10)
    except requests.exceptions.ConnectionError:
        print("[UE] BŁĄD: Nie udało się połączyć z AMF.")
        print("[UE]       Upewnij się, że usługa AMF jest uruchomiona na localhost:8001.")
        return False
    except requests.exceptions.Timeout:
        print("[UE] BŁĄD: Przekroczono czas oczekiwania na odpowiedź od AMF.")
        return False
    except requests.exceptions.RequestException as e:
        print(f"[UE] BŁĄD podczas wysyłania żądania: {e}")
        return False

    print(f"[UE] 4. Otrzymano odpowiedź od AMF (HTTP {response.status_code})")

    # Próba czytelnego wypisania odpowiedzi JSON, jeśli istnieje
    try:
        data = response.json()
        print(f"[UE]    Treść odpowiedzi: {data}")
    except ValueError:
        print(f"[UE]    Treść odpowiedzi: {response.text}")

    if response.status_code == 200:
        print("[UE] 5. SUKCES: Telefon został pomyślnie zarejestrowany w sieci 5G!")
        ue_ip = create_pdu_session(imsi)
        if ue_ip is None:
            print("=" * 55)
            return False
        
        data_sent = send_user_data(ue_ip, destination="8.8.8.8", payload="Hello Internet!")
        print("=" * 55)
        return data_sent
    else:
        print("[UE] 5. ODMOWA: Nie udało się zarejestrować telefonu w sieci 5G.")
        print("=" * 55)
        return False


if __name__ == "__main__":
    # Dane testowe (w razie potrzeby zamień na te, których oczekuje AMF/AUSF)
    test_imsi = "001010000000001"
    test_key = "secret_key_123"

    success = register_ue(test_imsi, test_key)
    sys.exit(0 if success else 1)