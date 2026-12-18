# Aktualizator Listy Ostrzeżeń CERT Polska

Integracja z BIND 9 uruchomiona w Fione 18 grudnia 2026. Wyniki odbioru,
konfigurację i kopie opisuje [raport Fione](FIONE-CERT-RPZ-2026-12-18.md).
Szablony stref są dostępne w `bind/dns1/named.conf.cert-rpz` i
`bind/dns2/named.conf.cert-rpz`. Pozostałe pary wymagają osobnego wdrożenia.

## Aktualizacja tylko przy zmianie danych

Co 5 minut dns1 pobiera przez HTTPS aktywne domeny z
https://hole.cert.pl/domains/v2/domains.txt. W trakcie pomiaru 18 grudnia
2026 plik TXT miał około 2,8 MB, a eksport RPZ około 13,5 MB.

1. Oblicza SHA-256 pobranego pliku i porównuje z `Source SHA256` w nagłówku
   aktualnej strefy. Przy zgodności kończy pracę bez budowania strefy.
2. Po zmianie pobranego pliku porządkuje domeny i oblicza `Content SHA256`.
   Zmiana kolejności wpisów, wielkości liter lub końca wiersza nie powoduje
   przeładowania BIND.
3. Przy zmianie zbioru aktywnych domen generuje pełną nową RPZ z rekordami
   CNAME kierującymi domeny i subdomeny do `hole-sinkhole.cert.pl.` oraz
   z oficjalnym wpisem diagnostycznym `test-rpz.hole.cert.pl`.
4. Zwiększa serial SOA, waliduje plik przez `named-checkzone` i podmienia
   `/etc/bind/rpz/cert.rpz` atomowo. Opcja `--reload` przeładowuje tę strefę.

Obie sumy są zapisane bezpośrednio w pliku strefy, razem z odpowiadającą im
zawartością. Przy identycznym zbiorze domen plik, serial i BIND nie zmieniają
się. Błędy pobrania, pusta lub niepoprawna lista i negatywny wynik walidacji
zachowują poprzedni plik. Jeśli przeładowanie nie powiedzie się po podmianie,
następne uruchomienie z `--reload` sprawdza aktualny serial i w razie potrzeby
ponawia przeładowanie przed sprawdzeniem feedu. Znacznik oczekującej operacji
jest usuwany po potwierdzeniu serialu przez `rndc zonestatus`, ponieważ
`rndc reload` może zwrócić sukces już po zakolejkowaniu operacji.
Blokada plikowa zapobiega równoczesnej modyfikacji strefy.

## Test na Debianie z bind9-utils

W katalogu repozytorium, z osobną ścieżką testową:

```sh
python3 scripts/update-cert-rpz --output /tmp/cert-test.rpz --group "$(id -gn)"
stat /tmp/cert-test.rpz
python3 scripts/update-cert-rpz --output /tmp/cert-test.rpz --group "$(id -gn)"
stat /tmp/cert-test.rpz
```

Jeżeli feed się nie zmienił, drugie uruchomienie zgłasza brak zmian, zachowuje
serial oraz mtime. Domyślna ścieżka docelowa na primary to
`/etc/bind/rpz/cert.rpz`, nazwa strefy `rpz.cert.pl`. Jednostki
`cert-rpz.service` i `cert-rpz.timer` przeznaczone są dla primary po odbiorze
integracji strefy BIND. Timer ma harmonogram co 5 minut i `Persistent=true`.
Na primary `ixfr-from-differences yes` z dziennikiem w `/var/cache/bind/`
umożliwia przesłanie do secondary jedynie zmienionych rekordów przez TSIG.

Testy porównania, zmiany/usunięcia domen, błędu źródła, walidacji oraz
ponowienia reloadu:

```sh
python3 -m unittest discover -s installer/tests -p test_cert_rpz.py -v
```

Zalecenia źródłowe: [Lista Ostrzeżeń CERT Polska](https://cert.pl/lista-ostrzezen/)
oraz [specyfikacja API](https://hole.cert.pl/schema/certpl_lista_ostrzezen_api_v2.pdf).
