# FUZ i Cybermax — CERT Polska RPZ, 18 grudnia 2026

Wdrożenie wersji aktualizatora z commitu `0196e03` na czterech resolverach.
Debian 13.7, BIND 9.20.30-1~deb13u1. Obie sieci mają identyczny mechanizm
CERT jak Fione, z osobnymi kluczami TSIG dla każdej pary. Zmiany polityki
aktywowane kolejno dns2, odbiór, dns1. Załadowanie strefy primary bez polityki
poprzedziło transfer do secondary. Restart BIND ani systemu nie był potrzebny.

## Konfiguracja

| Sieć | Primary | Secondary | Serial po odbiorze |
|---|---|---|---:|
| FUZ | 109.196.32.251 / 2a0d:6040:0:50::2 | 109.196.32.252 / 2a0d:6040:0:50::3 | 1797597441 |
| Cybermax | 193.192.179.11 / 2001:67c:660::53 | 193.192.179.12 / 2001:67c:660::54 | 1797597527 |

- Na każdym hoście `/etc/bind/named.conf.local` zawiera dodatkowy include
  `/etc/bind/named.conf.cert-rpz` zgodny z szablonem primary/secondary.
- `named.conf.options` zawiera `zone "rpz.cert.pl" policy given log yes;`
  jako trzecią strefę za ThreatFox i antyhazardem MF. W obu sieciach wykryto
  21 domen wspólnych z ThreatFox i jedną z antyhazardem.
- `/etc/bind/keys/cert-rpz-xfr.key` root:bind 0640, osobny dla każdej sieci.
- Primary: `/etc/bind/rpz/cert.rpz`, journal `/var/cache/bind/cert.rpz.jnl`,
  `ixfr-from-differences yes`. Secondary: `/var/cache/bind/rpz/cert.rpz`.
- `cert-rpz.service` i `cert-rpz.timer` tylko na primary; aktualizacja co 5 minut.
- SHA-256 aplikacji na obu primary zgodny z repozytorium:
  `b3641f09111177a0342422f5b513c99aa52eb5275fb4dcef1f015eaa9464800d`.

## Odbiór

| Kontrola | FUZ | Cybermax |
|---|---|---|
| `named-checkconf`, `named-checkzone`, `systemd-analyze verify` | OK | OK |
| Aktywne domeny CERT | 132256 | 132256 |
| AXFR TSIG, pierwsza replikacja | 5899122 B, 1,632 s | 5899122 B, 0,840 s |
| AXFR bez klucza i z kluczem hazardu | odrzucone | odrzucone |
| Sprawdzenie ręczne po włączeniu | bez zmian SHA-256 | bez zmian SHA-256 |
| Automatyczny timer o 13:40 | success, bez zmian | success, bez zmian |
| Koszt automatycznego sprawdzenia | 0,311 s CPU, 14,0 MiB RAM | 0,210 s CPU, 15,3 MiB RAM |
| Rzeczywista domena CERT, subdomena, domena nadrzędna | OK na obu | OK na obu |
| ThreatFox NXDOMAIN i antyhazard MF | OK na obu | OK na obu |
| DNS UDP/TCP, DoT, DoH, DoQ, DNSCrypt UDP/TCP IPv4/IPv6 | 56 zapytań CERT i DNSSEC AD | 84 zapytania CERT, DNSSEC AD i SERVFAIL |
| Limit cache / rekursji / TCP | 2 GiB / 10000 / 1000 | 2 GiB / 10000 / 1000 |

Przebiegi bez zmian potwierdzono porównaniem inode, czasu modyfikacji pliku,
serialu i `last loaded` z `rndc zonestatus`. W obu parach pierwsza aktualizacja
automatyczna zachowała wszystkie te wartości. Mechanizm IXFR został uprzednio
potwierdzony rzeczywistą zmianą feedu na Fione; w FUZ i Cybermax klient
secondary odebrał na razie pełną pierwszą strefę i później feed pozostawał taki sam.
DNSSEC na FUZ: `cloudflare.com` zachował AD we wszystkich transportach.
`dnssec-failed.org` już przed wdrożeniem powodował opóźnienie lub timeout;
po wdrożeniu oba resolvery zwróciły SERVFAIL z EDE 22 (No Reachable Authority).
Ten wynik nie rozstrzyga osobno przyczyny błędu walidacji DNSSEC na FUZ.

Porównanie SHA-256 istniejących aktualizatorów ThreatFox, hazardu, skryptów
odnowienia DNSCrypt, wdrażania TLS dnsdist oraz jednostek RPZ/logrotate
wykazało zgodność z repozytorium. Hook BIND TLS w FUZ jest zgodny z repozytorium,
Cybermax używa swojego wariantu dla nazw plików `dns1.key`/`dns1.pem` i
`dns2.key`/`dns2.pem`. Testy TLS przeszły na obu rodzinach IP. Na obu FUZ
doinstalowano z repozytorium diagnostykę `/usr/local/sbin/check-bind-capacity`
i uruchomiono ją poprawnie. W Cybermax była już identyczna.

## Kopie i rollback

| Host | Katalog z konfiguracją sprzed wdrożenia |
|---|---|
| dns1 FUZ | `/root/fuz-cert-before-eJgoC5kB` |
| dns2 FUZ | `/root/fuz-cert-before-aZmD0xWk` |
| dns1 Cybermax | `/root/cybermax-cert-before-ttn0WBTt` |
| dns2 Cybermax | `/root/cybermax-cert-before-puFz6JYH` |

Na primary zatrzymaj i wyłącz timer CERT oraz upewnij się, że aktualizator
zakończył pracę. Następnie na secondary odtwórz `named.conf.options` i
`named.conf.local` z kopii danego hosta, wykonaj `named-checkconf`, `rndc reconfig`
i odbiór DNS. Przejdź do analogicznych czynności na primary. Dedykowane pliki
CERT można zachować do diagnostyki po usunięciu aktywnego include i polityki.
Klucze TSIG znajdują się wyłącznie na hostach.
