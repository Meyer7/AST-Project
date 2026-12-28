import requests
import sys

AMF_REGISTER_URL = "http://localhost:8001/register"


def register_ue(imsi: str, key: str) -> bool:
    """
    Symuluje włączenie smartfona (UE) i wysłanie Registration Request do AMF.
    """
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

    if response.ok:
        print("[UE] 5. SUKCES: Telefon został pomyślnie zarejestrowany w sieci 5G!")
        print("=" * 55)
        return True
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