# Fione — CERT Polska RPZ, 18 grudnia 2026

Wdrożenie na `dns1.fione.pl` (78.31.90.58 / 2a0f:cf00:0:1::2) i
`dns2.fione.pl` (78.31.90.59 / 2a0f:cf00:0:1::3). Debian 13.7,
BIND 9.20.30-1~deb13u1. Oba resolvery przyjęły konfigurację przez `rndc reconfig`.
Najpierw załadowano nową strefę na primary, potem pobrano ją na secondary
przez TSIG. Politykę włączono na dns2 i po odbiorze na dns1.

## Konfiguracja

- `rpz.cert.pl` jako trzecia strefa w `named.conf.rpz-options`,
  `policy given log yes`. Dotychczasowa kolejność ThreatFox (NXDOMAIN),
  antyhazard MF (given), następnie CERT (sinkhole) zachowuje wcześniejsze
  akcje dla domen wspólnych. Początkowa lista zawierała 21 domen wspólnych
  z ThreatFox i jedną z antyhazardem.
- Na obu hostach `/etc/bind/named.conf.rpz` zawiera dodatkowy include
  `/etc/bind/named.conf.cert-rpz`, zgodny z szablonem w repozytorium.
- Osobny klucz TSIG `cert-rpz-xfr` w `/etc/bind/keys/`, root:bind 0640.
- Primary: `/etc/bind/rpz/cert.rpz`, journal `/var/cache/bind/cert.rpz.jnl`,
  `ixfr-from-differences yes`. Secondary: `/var/cache/bind/rpz/cert.rpz`.
- Aktualizator `/usr/local/sbin/update-cert-rpz`, `cert-rpz.service` i
  `cert-rpz.timer` tylko na dns1. Timer co 5 minut, aktywny i enabled.
- Hash aktualizatora po poprawce potwierdzającej serial:
  `b3641f09111177a0342422f5b513c99aa52eb5275fb4dcef1f015eaa9464800d`.

## Odbiór

| Kontrola | Wynik |
|---|---|
| Pierwsza generacja testowa na dns1 | 132314 domen, 2,791 s, 118760 KiB maks. RSS procesu potomnego |
| Druga generacja z tym samym feedem | 0,609 s, zachowany inode, mtime i serial 1797596913 |
| `named-checkzone rpz.cert.pl` | OK |
| `named-checkconf`, `systemd-analyze verify` | OK |
| Pierwsza replikacja AXFR TSIG | 264632 rekordy, 5901479 bajtów, 0,796 s |
| Rzeczywista aktualizacja 13:31 | 58 domen usuniętych, 132256 aktywnych, serial 1797597096 |
| Replikacja IXFR TSIG | 120 rekordów, 2807 bajtów, 0,004 s |
| Transfer bez TSIG i z kluczem hazardu | Oba odrzucone |
| Ponowne sprawdzenie 13:32 | SHA-256 bez zmian, inode 1181262, mtime 1797597096, ten sam serial |
| Koszt sprawdzenia bez zmian | 0,136 s CPU, 13,9 MiB szczytu pamięci według systemd |
| Pierwszy automatyczny timer 13:35 | success, SHA-256 bez zmian, ten sam inode/mtime/serial, 0,127 s CPU, 13,8 MiB RAM. Kolejny 13:40 |
| Test aktualnej domeny, subdomeny i domeny nadrzędnej | OK na obu resolverach |
| Odblokowanie domeny usuniętej przez CERT | OK na obu resolverach, brak przekierowania na sinkhole |
| ThreatFox NXDOMAIN i antyhazard MF | OK na obu resolverach |
| IPv4/IPv6, DNS UDP/TCP, DoT, DoH, DoQ, DNSCrypt UDP/TCP | 84 zapytania testowe ogółem, przekierowanie CERT, DNSSEC AD i SERVFAIL dla błędnego DNSSEC |
| Testy kodu | 41 PASS |

BIND załadował nową strefę na obu serwerach. `rndc reload` produkcyjnie zwrócił
`zone reload queued`, po czym załadowany serial zmienił się po około 2 s.
Aktualizator poprawiono, aby potwierdzał oczekiwany serial przed zakończeniem
operacji. Na obu hostach rzeczywiste RPZ jest testowane zapytaniem do
`test-rpz.hole.cert.pl` i odpowiedzią CNAME `hole-sinkhole.cert.pl.`

RSS BIND przed zmianą: dns1 532084 KiB, dns2 272368 KiB. Bezpośrednio po
włączeniu polityki odczytano odpowiednio 650092 i 463416 KiB. Po aktualizacji
odczyt spadł do 550204 i 351560 KiB. Odczyty zależą też od wykorzystania cache
przez ruch klientów. Wolna pamięć w sensie `MemAvailable` wynosiła około
2,6–2,9 GiB. Systemd raportował szczyt pamięci 173,1 MiB i 2,114 s CPU
podczas rzeczywistej aktualizacji na dns1.

## Kopie i rollback

| Host | Kopia plików konfiguracji sprzed zmiany |
|---|---|
| dns1 | `/root/fione-cert-before-JIzJP7KU` |
| dns2 | `/root/fione-cert-before-Mksl1A9M` |

Testowa strefa i wersje aktualizatora pozostają na dns1 w
`/root/cert-rpz-stage-Ixvn4Uml`. Klucz TSIG pozostaje na hostach.
W razie wycofania najpierw zatrzymaj na dns1 timer `cert-rpz.timer` i poczekaj,
aż aktualizator skończy pracę. Na dns2 przywróć z kopii `named.conf.rpz-options`
i `named.conf.rpz`, sprawdź `named-checkconf`, wykonaj `rndc reconfig` i odbiór
DNS. Następnie wykonaj to samo na dns1. Pliki dedykowane CERT można zachować
do diagnozy, dopóki żaden aktywny include się do nich nie odwołuje.

Dla Cybermax i FUZ użyć osobnych kluczy TSIG, adresów peerów i kopii
przedwdrożeniowych. Pełny wspólny instalator obu ról wymaga jeszcze włączenia
etapu CERT.
