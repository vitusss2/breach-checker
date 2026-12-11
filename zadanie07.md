# Laboratorium 07 - zadanie samodzielne

## 1. Skan obrazów produkcyjnych po przebudowaniu

```text
{{TOTAL}}
```

{{PULL}}

## 2. Utwardzenie backendu

Ostatnia linia błędu startu przed dodaniem zapisywalnego /tmp:

```text
{{LOG}}
```

Próby po dodaniu tmpfs i test konfiguracji deweloperskiej:

```text
{{TESTY}}
```

Opcja read_only montuje główny system plików tylko do odczytu, podczas gdy USER appuser określa UID procesu i nadal pozwala zapisywać tam, gdzie pozwalają prawa dostępu. cap_drop: ALL odbiera procesom capabilities, a no-new-privileges blokuje zdobycie dodatkowych uprawnień przy exec, np. przez setuid. Osobny tmpfs udostępnia Gunicornowi zapisywalny /tmp, a montowanie kodu w konfiguracji dev zachowuje własny tryb dostępu.

## 3. Sekret w usuniętym pliku

```text
{{DEMO}}
```

Instrukcja COPY zapisała plik w jednej warstwie, a późniejsze RUN rm ukryło go w końcowym widoku systemu plików. Klucz potrzebny podczas budowania należy przekazać przez BuildKit z --secret i udostępnić tylko w wymaganym kroku przez RUN --mount=type=secret, unikając kopiowania go do obrazu i logowania wartości.
