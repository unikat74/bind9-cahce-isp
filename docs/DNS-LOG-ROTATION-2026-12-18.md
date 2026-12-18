# Wspólny standard logów i rotacji ośmiu resolverów

18 grudnia 2026 użytkownik wymagał identycznego logowania i rotacji w każdej
sieci. Ujednolicono Fione i Aronet oraz sprawdzono istniejącą konfigurację
FUZ i Cybermax.

## Obowiązująca konfiguracja

| Element | Wartość na każdym resolverze |
|---|---|
| Właściciel i tryb katalogu `/var/log/named` | bind:bind 0750 |
| Log odmów i bezpieczeństwa BIND | `/var/log/named/security.log`, bind:bind 0640 |
| Log zdarzeń wszystkich RPZ | `/var/log/named/rpz.log`, bind:bind 0640 |
| Konfiguracja logowania | `/etc/bind/named.conf.logging` |
| Poziom logów | severity info, print-time yes |
| Konfiguracja rotacji | `/etc/logrotate-isp-dns.conf` |
| Reguły rotacji | daily, maxsize 20M, rotate 7, compress, delaycompress, missingok, notifempty |
| Harmonogram | `isp-dns-logrotate.timer` co godzinę, Persistent=true |
| Stan rotacji | `/var/lib/logrotate/isp-dns.status` |
| Nazwy archiwów | dateext, `-%Y%m%d-%H%M%S` |

Próg `maxsize 20M` jest kontrolowany co godzinę, więc rozmiar pliku może
przejściowo przekroczyć 20 MiB między kontrolami. Po rotacji `rndc reconfig`
przełącza zapis BIND do nowych plików. Opóźniona kompresja daje Fail2Ban
czas na dokończenie odczytu poprzedniego pliku. Zdarzenia CERT, antyhazardu
oraz ThreatFox są zapisywane do tej samej kategorii `rpz`; źródło rozróżnia
nazwa strefy po `via` w wpisie logu. ThreatFox na Aronet oczekuje na klucz API.

## Zweryfikowana zgodność SHA-256 na wszystkich ośmiu hostach

| Plik | SHA-256 |
|---|---|
| `/etc/bind/named.conf.logging` | `595f42ff753a0fac048db8a935566151b8bb7ecdc776819095da632ff3c05ee2` |
| `/etc/logrotate-isp-dns.conf` | `74a52e447c51322a08056b715bbfee8f0b9e1de3d04f31c06e385213129b0aee` |
| `/etc/systemd/system/isp-dns-logrotate.service` | `2b0a904b7b8cf956689ecfcbaae9cee36e9ef9d8516b73044ac03b70ea725360` |
| `/etc/systemd/system/isp-dns-logrotate.timer` | `f01dd0cffff54db47f8e8ebf897b8b7416a1d5fe6a9c9c0fb1111b0df36b3fae` |

Źródła w repozytorium: `installer/resolver_policy.py` (stała `LOGGING`),
`logrotate/isp-dns.conf` i dwie jednostki `systemd/isp-dns-logrotate.*`.
Na wszystkich ośmiu hostach walidacja `named-checkconf`, `logrotate --debug`,
sprawdzenie uprawnień, włączonego timera i działającego Fail2Ban zakończyły się
poprawnie. Brak uszkodzonych jednostek systemd.

## Zmiany i testy

FUZ i Cybermax już odpowiadały standardowi. W Fione przeniesiono dotychczasową
politykę logowania do identycznego pliku include, zmieniono tryb katalogu
z 0755 na 0750. Grupowy dostęp użytkownika `rpz-reader` do `rpz.log` sprawdzono
po zmianie. Siedem starych archiwów security na każdym Fione, z dawnym formatem
daty bez czasu, zachowano w katalogu `legacy-security` w kopii przed zmianą.
Bieżąca retencja obejmuje siedem archiwów we wspólnej konwencji nazw.

Na Aronet zastąpiono natywną rotację `security.log` wspólnym logrotate.
Wykonano wymuszoną rotację obu plików na dns2, odbiór, następnie na dns1.
Potwierdzono ponowny zapis zdarzenia CERT do nowego `rpz.log`, wpis odmowy
rekursji z 127.0.0.2 w nowym `security.log` oraz bieżący odczyt tego pliku
przez istniejący jail Fail2Ban. Na obu hostach log Fail2Ban potwierdził odczyt
tego zdarzenia komunikatem `[named-cache-denied] Ignore 127.0.0.2 by ip`.
Archiwa mają bind:bind 0640. Wszystkie
zmieniane resolvery przeładowano przez `rndc reconfig`.

## Kopie konfiguracji

| Host | Katalog |
|---|---|
| dns1 Fione | `/root/isp-log-unify-before-2QnfqkIr` |
| dns2 Fione | `/root/isp-log-unify-before-fMuyHiXV` |
| dns1 Aronet | `/root/isp-log-unify-before-XvR3vTHR` |
| dns2 Aronet | `/root/isp-log-unify-before-1tWqMKIF` |

W każdej kopii znajdują się poprzedni `named.conf`, logrotate, stan rotacji
oraz uprawnienia sprzed zmiany. Awaryjne odtworzenie poprzedniego inline
logging wymaga przywrócenia tych plików, `named-checkconf`, `rndc reconfig`
i ponownego uruchomienia timera.
