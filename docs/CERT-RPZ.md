# Aktualizator Listy Ostrzeżeń CERT Polska

Integracja z BIND 9 uruchomiona na ośmiu resolverach Fione, FUZ, Cybermax
i Aronet 18 grudnia 2026. Wyniki odbioru oraz kopie opisują
[raport Fione](FIONE-CERT-RPZ-2026-12-18.md) i
[raport FUZ/Cybermax](FUZ-CYBERMAX-CERT-RPZ-2026-12-18.md) oraz
[raport Aronet](ARONET-RPZ-2026-12-18.md).
Szablony stref są dostępne w `bind/dns1/named.conf.cert-rpz` i
`bind/dns2/named.conf.cert-rpz`.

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

## Dołączenie do istniejącej pary resolverów

Zrób kopie `named.conf.local`, `named.conf.options` oraz używanych include RPZ
na obu hostach. Sprawdź obecne strefy i ich seriale przez `rndc zonestatus`.
Na primary przygotuj pliki z repozytorium i nowy klucz:

```sh
test -d /etc/bind/rpz || install -d -o root -g bind -m 2750 /etc/bind/rpz
test -d /etc/bind/keys || install -d -o root -g bind -m 2750 /etc/bind/keys
install -o root -g root -m 0750 scripts/update-cert-rpz /usr/local/sbin/update-cert-rpz
install -o root -g root -m 0644 systemd/cert-rpz.service systemd/cert-rpz.timer /etc/systemd/system/
# Wygeneruj klucz jednorazowo, tylko jeśli jeszcze nie istnieje.
test -e /etc/bind/keys/cert-rpz-xfr.key || (umask 077; set -C; tsig-keygen -a hmac-sha256 cert-rpz-xfr > /etc/bind/keys/cert-rpz-xfr.key)
chown root:bind /etc/bind/keys/cert-rpz-xfr.key
chmod 0640 /etc/bind/keys/cert-rpz-xfr.key
/usr/local/sbin/update-cert-rpz
named-checkzone rpz.cert.pl /etc/bind/rpz/cert.rpz
```

Przenieś klucz bezpiecznie na secondary, z tymi samymi uprawnieniami. Na obu
hostach zainstaluj odpowiedni szablon `named.conf.cert-rpz` jako
`/etc/bind/named.conf.cert-rpz`, root:bind 0640, zastępując `DNS1_IPV4` lub
`DNS2_IPV4` rzeczywistym adresem peer. Na mieszanym resolverze i publicznym serwerze
autorytatywnym (Aronet) dodaj w obu strefach `allow-query { klienci_sieci; };`,
zachowując publiczny dostęp do stref odwrotnych. Na secondary katalog
`/var/cache/bind/rpz` musi należeć do bind:bind. Dodaj do lokalnej konfiguracji
stref include `/etc/bind/named.conf.cert-rpz`. Najpierw sprawdź
`named-checkconf` i wykonaj `rndc reconfig` na primary bez włączania polityki.
Potwierdź gotowość strefy, wykonaj reconfig na secondary i sprawdź transfer
oraz zgodność seriali.

Po pobraniu strefy dopisz `zone "rpz.cert.pl" policy given log yes;`
na końcu istniejącego bloku `response-policy`, za antyhazardem. Potwierdź
`named-checkconf`, przeładuj konfigurację przez `rndc reconfig` na dns2,
wykonaj odbiór DNS z perspektywy klienta, a następnie postępuj tak samo na dns1.
Po odbiorze uruchom timer wyłącznie na primary:

```sh
systemd-analyze verify /etc/systemd/system/cert-rpz.service /etc/systemd/system/cert-rpz.timer
systemctl daemon-reload
systemctl enable --now cert-rpz.timer
systemctl start cert-rpz.service
systemctl list-timers cert-rpz.timer
journalctl -u cert-rpz.service --no-pager -n 10
```

Pełny odbiór obejmuje domenę diagnostyczną `test-rpz.hole.cert.pl`, rzeczywistą
domenę i subdomenę z listy, podpisaną zwykłą domenę, obie wcześniejsze RPZ,
seriale i transfer z właściwym TSIG. Sprawdź wynik pierwszego automatycznego
uruchomienia timera.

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
