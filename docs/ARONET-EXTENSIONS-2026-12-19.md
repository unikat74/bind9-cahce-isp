# Aronet – szyfrowane endpointy DNS, 19.12.2026

Wdrożenie kolejno DNS2 (`178.213.120.12`) i DNS1 (`178.213.120.11`), według architektury Fione oraz dokumentów `RESOLVER-STANDARD.md`, `DOQ-INSTALL.md` i `DNSCRYPT-INSTALL.md`. Aronet udostępnia publiczne autorytatywne strefy reverse, dlatego globalne `allow-query { any; };` i dotychczasowe listenery portu 53 pozostają wymagane. Rekursja i cache korzystają z `klienci_sieci`. Oba hosty mają adres IPv4; globalny IPv6 wymaga przydziału i konfiguracji routingu.

## Endpointy

| Usługa | Port | DNS1 | DNS2 |
|---|---|---|---|
| DNS | UDP/TCP 53 | 178.213.120.11 | 178.213.120.12 |
| DoT | TCP 853 | dns1.aronet.pl | dns2.aronet.pl |
| DoH | TCP 443 | https://dns1.aronet.pl/dns-query | https://dns2.aronet.pl/dns-query |
| DoQ | UDP 853 | dns1.aronet.pl | dns2.aronet.pl |
| DNSCrypt | UDP/TCP 8443 | 2.dnscrypt-cert.dns1.aronet.pl | 2.dnscrypt-cert.dns2.aronet.pl |
| NTP | UDP 123 | 178.213.120.11 | 178.213.120.12 |

Panel [Endpointy DNS](https://dns.aronet.local/endpoints) prezentuje adresy, odciski publiczne DNSCrypt i stampy `sdns://` dla każdego hosta.

## Konfiguracja

- BIND 9.20.26: natywny DoT i DoH, TLS/HTTP2 z Let's Encrypt. Cache 2 GiB, `tcp-clients 1000`, `recursive-clients 10000`, jak w standardzie Fione.
- Certbot 4.0.0: osobne certyfikaty `dns1.aronet.pl` i `dns2.aronet.pl` ważne do 19.03.2027, standalone HTTP-01, timer `certbot.timer`, hooki `bind-tls` i `dnsdist-tls`. Certyfikaty i klucze są kopiowane z uprawnieniami root:bind lub root:_dnsdist.
- DoQ: dnsdist 2.1.4-1pdns.debian13 z podpisanego repozytorium PowerDNS 2.1. Backend BIND `127.0.0.1:5300`, PROXYv2 zachowuje IP klienta; lokalny health check `localhost. A`. Pakiet Debiana 2.1.4 nie zawierał DoQ.
- DNSCrypt: `encrypted-dns-server` 0.9.22 z oficjalnego archiwum sprawdzonego według przypiętego SHA-256, osobna instancja `isp-dnscrypt` i stan providera na każdym hoście, upstream `127.0.0.1:53`, cache wyłączony, timer `isp-dnscrypt-health.timer` z kontrolą podpisów i rotacji. Port 8443 chroni nftables. BIND widzi źródło localhost, więc prywatne strefy z ACL adresu klienta korzystają z DNS, DoT, DoH lub DoQ.
- Trzy własne tabele nftables `inet isp_dot_doh`, `inet isp_doq`, `inet isp_dnscrypt` wpuszczają wyłącznie ACL Aronet: `178.213.120.0/21`, `10.0.0.0/8`, `172.16.0.0/12` i loopback. `isp-dot-doh-firewall` uruchamia się przed BIND, pozostałe firewalle przed odpowiednim frontendem. Publiczny port 53 pozostaje dostępny dla autorytatywnego reverse.
- Fail2Ban: dotychczasowy jail `named-cache-denied` obejmuje UDP 53/853/8443; nowy `named-cache-denied-tcp` obsługuje TCP 53/443/853/8443. Zachowano istniejące listy banów DNS i SSH. Test ban/unban `192.0.2.123` potwierdził regułę TCP. NTP Chrony jest ograniczone do ACL rekurencji DNS.
- Prawidłowo zachowano istniejące trzy RPZ (ThreatFox, antyhazard, CERT), TSIG, logi, rotację i strefę `aronet.local` zarządzaną przez DNS Panel.

## Odbiór

Na obu resolverach z drugiego hosta sprawdzono 7 ścieżek (DNS UDP, DNS TCP, DoT, DoH, DoQ, DNSCrypt UDP, DNSCrypt TCP) dla 6 zapytań: zwykły DNS z DNSSEC, `dnssec-failed.org` SERVFAIL, test ThreatFox NXDOMAIN, aktywny wpis antyhazardu przekierowany na 145.237.235.240, aktywny wpis CERT przekierowany na `hole-sinkhole.cert.pl` i `dns.aronet.local` REFUSED poza ACL. Łącznie 84 zapytania. Klient `kdig` weryfikował CA i SNI, klient `dnscrypt-proxy` 2.1.8 używał przypiętego klucza publicznego.

Z hosta panelu dozwolony rekord `dns.aronet.local` odpowiedział `10.100.10.35` przez DoT, DoH i DoQ na obu. Próby szyfrowanych połączeń z dns1 Fione poza ACL kończyły się timeoutami i zwiększeniem liczników DROP na obu Aronet; publiczny PTR nadal zwracał NOERROR.

`certbot renew --dry-run --run-deploy-hooks --non-interactive --no-random-sleep-on-renew` przeszedł na obu wraz z hookami. `named-checkconf`, `dnsdist --check-config`, health DNSCrypt, Fail2Ban oraz `dpkg --audit` poprawne. Brak failed units, DNS Panel healthy, źródła logów bez błędów. Serial strefy lokalnej identyczny na obu. NTP nadal zsynchronizowane.

## Kopie i odtworzenie

Kopie na obu resolverach: `/root/aronet-encrypted-before-20261219/` (options BIND, dnsdist, Fail2Ban i ruleset do inspekcji). Skrypty i szablony użyte przy instalacji znajdują się w `/root/aronet-encrypted-assets/`; publiczne identity pins w `/etc/isp-dnscrypt.provider-key`. Stan prywatny providera znajduje się w `/var/lib/isp-dnscrypt/` i musi być zachowany przy aktualizacjach. Do rollbacku pojedynczego hosta użyj kopii options, zatrzymania własnych frontendów oraz ich jednostek ACL, po czym `named-checkconf` i `rndc reconfig`. Zachowaj certyfikaty, stan DNSCrypt i aktualne bany Fail2Ban. Weryfikuj port 53 i RPZ przed zmianą drugiego hosta.
