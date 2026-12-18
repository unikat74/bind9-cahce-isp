# Aronet — migracja antyhazardu do RPZ i CERT Polska, 18 grudnia 2026

Aronet świadczy klasyczny DNS IPv4 oraz publiczne reverse DNS na
`dns1.aronet.pl` (178.213.120.11) i `dns2.aronet.pl` (178.213.120.12).
Debian 13, BIND 9.20.26-1~deb13u1. Przed zmianą każdy BIND utrzymywał 61458
stref, w tym 61347 indywidualnych stref hazardBind. Zbiór domen był identyczny
na obu hostach. Procesy zajmowały około 3 GiB RSS przy 4 GiB RAM.

## Migracja

- Primary: zainstalowano curl 8.14.1-2+deb13u7 oraz jego zależności, bez
  aktualizacji pozostałych pakietów, aby obsłużyć pobieranie HTTPS.
- `update-hazard-rpz` pobrał aktualny rejestr MF i wygenerował dokładnie
  61347 domen, 0 odrzuconych. Porównanie ze starym wykazem dało 0 dodanych
  i 0 usuniętych domen. Walidacja pliku tekstowego i skompilowanego pliku raw
  przez `named-checkzone` zakończyła się sukcesem.
- Skompilowany plik raw przekazano przez SSH na secondary, aby możliwa była migracja
  dns2 podczas pracy dns1 ze starą konfiguracją. Wyłączono dotychczasowe crony
  hazardBind, zastąpiono legacy include przez `named.conf.hazard-rpz` i
  dodano politykę RPZ. Każdy BIND został kolejno zrestartowany. Po odbiorze
  dns2 wykonano tę samą zmianę na dns1.
- Rejestr hazardowy: `rpz.hazard.mf.gov.pl`, primary `/etc/bind/rpz/hazard.rpz`,
  journal `/var/cache/bind/hazard.rpz.jnl`, secondary `/var/cache/bind/rpz/hazard.rpz`
  w formacie raw. Własny TSIG `hazard-rpz-xfr`, podpisany NOTIFY i IXFR/AXFR.
  Timer tylko na dns1 o 06:00 i 18:00. Wcześniejszy plik cron zachowano w backupie.
- CERT: aktualizator z commitu `0196e03`, osobny TSIG `cert-rpz-xfr`,
  `ixfr-from-differences yes` na primary, timer `cert-rpz.timer` co 5 minut.
  Strefę i politykę dołączono jak na pozostałych sieciach.
- Obie strefy RPZ mają lokalne `allow-query { klienci_sieci; };`, ponieważ
  publiczny reverse DNS Aronet wymaga globalnego `allow-query { any; };`.
  Rekursja oraz cache są ograniczone istniejącą ACL. Konfiguracje ośmiu
  publicznych stref PTR i ich transfery zachowują własne reguły.
- Cache 1 GiB, `recursive-clients` 1000 i `tcp-clients` 150 są odczytanymi
  parametrami Aronet. Wdrożenie dotyczyło poprawy modelu antyhazardu i CERT.
- Zainstalowano diagnostykę `check-bind-capacity` zgodną z repozytorium.

## Odbiór

| Kontrola | Wynik |
|---|---|
| Liczba stref przed migracją | 61458 na host |
| Po migracji antyhazardu | 112 na host |
| Po dołączeniu CERT | 113 na host |
| Serial antyhazardu | 1797597872 na obu hostach |
| Serial CERT | 1797597991 na obu hostach |
| Aktywne domeny CERT | 132256 |
| Transfer hazard MF z osobnym TSIG | 122697 rekordów, 2435459 B, 0,640 s |
| Transfer CERT z osobnym TSIG | 264516 rekordów, 5899122 B, 1,492 s |
| Przekierowanie hazard MF, NXDOMAIN subdomeny | OK na obu po UDP/TCP |
| Domeny CERT i subdomeny, domena nadrzędna | OK na obu po UDP/TCP |
| DNSSEC cloudflare.com AD, dnssec-failed.org SERVFAIL | OK na obu po UDP/TCP |
| Publiczny reverse, 8 stref na każdy host | SOA 2026080301, AA i NOERROR z Fione po UDP/TCP po zmianie. Przed zmianą sprawdzono jedną strefę z zewnątrz. |
| Rekursja z niedozwolonego źródła | REFUSED na obu |
| Bezpośrednie pytanie o strefę CERT z obcego źródła | REFUSED na obu |
| Transfer antyhazardu bez TSIG | odrzucony |
| Transfer CERT bez TSIG i z kluczem hazardu | oba odrzucone |
| Powtórne uruchomienie hazard-rpz.service | 61347 domen, bez zmian, ten sam inode/mtime/serial |
| Powtórne uruchomienie cert-rpz.service | bez zmian SHA-256, ten sam inode/mtime/serial, 0,161 s CPU, 13,8 MiB RAM |
| Automatyczny timer 13:50 | success, bez zmian SHA-256, niezmieniony inode 524696 i serial 1797597991, 0,178 s CPU, 13,6 MiB RAM |
| Failed units | 0 na obu |

Pamięć procesu BIND w KiB przed wdrożeniem: dns1 3015816, dns2 3154004.
Po migracji antyhazardu i kontrolowanym restarcie odczytano odpowiednio
139984 i 129996 KiB. Po aktywacji CERT i kilku minutach ruchu odczytano
309064 i 317324 KiB, z `MemAvailable` około 3 GiB na każdym hoście. Pomiary
obejmują wpływ kontrolowanego restartu, aktualnych stref i nowego cache.

## Logowanie RPZ, 18 grudnia 2026, 13:53 (etap historyczny)

Do istniejącego bloku `logging` na obu hostach dołączono `rpz_file` z
`file "/var/log/named/rpz.log" size unlimited`, `severity info`, `print-time yes`
oraz `category rpz { rpz_file; };`. Wpisy CERT mają akcję `Local-Data rewrite`
i końcówkę `rpz.cert.pl`, wpisy antyhazardu mają `rpz.hazard.mf.gov.pl`.
Skonfigurowano rotację godzinową ze sprawdzaniem `daily/maxsize 20M`, siedmioma
archiwami oraz kompresją z opóźnieniem. Aronet używa wariantu wspólnej konfiguracji
logrotate z samym `/var/log/named/rpz.log`, ponieważ `security.log` ma natywną
rotację BIND i jest odczytywany przez istniejący jail Fail2Ban.

Plik `/etc/logrotate-isp-dns.conf` przygotowano z repozytorium poleceniem:

```sh
sed '1s|/var/log/named/security.log ||' logrotate/isp-dns.conf
```

Jednostki `isp-dns-logrotate.service` i `isp-dns-logrotate.timer` zgodne ze
wspólnym standardem. Log ma bind:bind 0640. Potwierdzono rzeczywisty zapis
zdarzenia CERT przed i po wymuszonej rotacji oraz nowy wpis antyhazardu.
Fail2Ban monitorował nadal `/var/log/named/security.log`. Publiczny reverse
DNS odpowiadał po UDP/TCP z Fione.

O 13:56 konfigurację zastąpiono pełnym wspólnym standardem obu logów.
Wyłączono rotację natywną security.log, a logrotate obejmuje teraz security.log
oraz rpz.log. Test obu nowych plików po rotacji i kopie opisuje
[raport wspólny dla ośmiu resolverów](DNS-LOG-ROTATION-2026-12-18.md).

Kopie `named.conf` sprzed dołączenia logowania RPZ:

- dns1 `/root/aronet-rpz-log-before-em7cmxVG`
- dns2 `/root/aronet-rpz-log-before-niP1Psj0`

## ThreatFox

Na obu hostach przygotowano osobny TSIG `threatfox-rpz-xfr`, a na dns1
aktualizator z repozytorium, usługę i timer. Pusty plik z komentarzem
`/etc/threatfox.env` ma root:root 0600. Do aktywacji wymagany jest Auth-Key
Aronet w zmiennej `THREATFOX_AUTH_KEY`. Stan na 13:50: timer disabled,
strefa nieaktywna. Po uzyskaniu klucza pobrać i zwalidować feed, załadować
strefę primary z `allow-query { klienci_sieci; };`, potwierdzić transfer
secondary z tym samym ograniczeniem zapytań i dopisać strefę ThreatFox
na początku `response-policy`. Włączyć timer na dns1 dopiero po odbiorze.

## Kopie i rollback

| Host | Przed migracją antyhazardu | Przed dodaniem CERT |
|---|---|---|
| dns1 | `/root/aronet-rpz-before-Lm5KKqWh` | `/root/aronet-cert-before-XiaUZoho` |
| dns2 | `/root/aronet-rpz-before-bKrUji5v` | `/root/aronet-cert-before-xnYMtgSX` |

Kopie antyhazardu obejmują `named.conf`, `named.conf.options`,
`named.conf.local`, `named.conf.rev`, stary wykaz stref z plikiem redirect,
cron i poprzedni skrypt. Zachowano też pliki legacy w dotychczasowych
ścieżkach na hostach. Rollback CERT: wyłączyć jego timer na dns1, przywrócić
`named.conf.local` i `named.conf.options` z kopii CERT na dns2, sprawdzić
konfigurację i reconfig, potem dns1. Rollback migracji hazardu: wyłączyć
timer hazard i CERT na dns1, przywrócić bazowe `named.conf`,
`named.conf.options`, `named.conf.local` oraz cron z kopii antyhazardu.
Po kontroli `named-checkconf` restartować pojedynczy host kolejno dns2,
odbiór, dns1. Używać tej procedury w razie awarii, ponieważ przywraca 61347
ciężkich stref. Sprawdzić reverse DNS z obcej sieci na każdym etapie.
