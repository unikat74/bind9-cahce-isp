# Dokumentacja projektu

**Aktualne założenia FUZ/Fione/Cybermax (18 grudnia 2026): [standard resolverów](RESOLVER-STANDARD.md).**
Starsze raporty i snapshoty opisują historię; nowe wdrożenia zaczynaj od wspólnej polityki.


Dokumenty są ułożone według zadania, które ma wykonać administrator. Nie trzeba
czytać ich wszystkich po kolei.

## Nawigacja

| Potrzeba | Dokument |
|---|---|
| Obowiązujące założenia FUZ/Fione i profile instalatora | [RESOLVER-STANDARD.md](RESOLVER-STANDARD.md) |
| Aktualizacja Cybermax i dowody odbioru | [CYBERMAX-UPDATE-2026-11-15.md](CYBERMAX-UPDATE-2026-11-15.md) |
| Podsumowanie wszystkich zmian i kopie rollback | [OPERATIONS-2026-11-15.md](OPERATIONS-2026-11-15.md) |
| Instalacja dwóch resolverów na czystym Debianie 13 | [`FRESH-DEBIAN-13.md`](FRESH-DEBIAN-13.md) |
| Uzupełnienie świeżej instalacji: Fail2Ban, DoQ, DNSCrypt i ThreatFox | [`DNS-EXTENSIONS-INSTALL.md`](DNS-EXTENSIONS-INSTALL.md) |
| Pełna konfiguracja BIND, TLS, DoT, DoH, RPZ i Fail2Ban | [`INSTALL.md`](INSTALL.md) |
| Instalacja DoQ: firewall, TLS, Fail2Ban, systemd i rollback | [`DOQ-INSTALL.md`](DOQ-INSTALL.md) |
| Instalator DNSCrypt, kontrola rotacji kluczy, aktualizacja i klienci | [`DNSCRYPT-INSTALL.md`](DNSCRYPT-INSTALL.md) |
| DNSCrypt dla klientów na dns1 | [`DNSCRYPT-DNS1-DEPLOYMENT.md`](DNSCRYPT-DNS1-DEPLOYMENT.md) |
| Test alternatywnego DNSCrypt na dns2 i pomiar opóźnień | [`DNSCRYPT-DNS2-TEST.md`](DNSCRYPT-DNS2-TEST.md) |
| Dołożenie DoQ i DNSCrypt przez dnsdist | [`DOQ-DNSCRYPT.md`](DOQ-DNSCRYPT.md) |
| Wdrożone DoQ na dns2 i wyniki odbioru | [`DOQ-DNS2-DEPLOYMENT.md`](DOQ-DNS2-DEPLOYMENT.md) |
| Wdrożone DoQ na dns1 i testy między serwerami | [`DOQ-DNS1-DEPLOYMENT.md`](DOQ-DNS1-DEPLOYMENT.md) |
| Skrócone wdrożenie obu stref RPZ | [`DEPLOYMENT.md`](DEPLOYMENT.md) |
| Aktualizator Listy Ostrzeżeń CERT Polska i porównanie SHA-256 | [CERT-RPZ.md](CERT-RPZ.md) |
| Wdrożenie CERT Polska w Fione i wynik odbioru | [FIONE-CERT-RPZ-2026-12-18.md](FIONE-CERT-RPZ-2026-12-18.md) |
| Wdrożenie CERT Polska w FUZ/Cybermax i wynik odbioru | [FUZ-CYBERMAX-CERT-RPZ-2026-12-18.md](FUZ-CYBERMAX-CERT-RPZ-2026-12-18.md) |
| Aronet: migracja antyhazardu, CERT Polska i publiczny reverse DNS | [ARONET-RPZ-2026-12-18.md](ARONET-RPZ-2026-12-18.md) |
| Wspólny standard logów i rotacji ośmiu resolverów | [DNS-LOG-ROTATION-2026-12-18.md](DNS-LOG-ROTATION-2026-12-18.md) |
| Diagnostyka obciążenia i zwiększanie limitów | [`DIAGNOSTICS-CAPACITY.md`](DIAGNOSTICS-CAPACITY.md) |
| Zgodność klientów, w tym starszy MikroTik | [`CLIENT-COMPATIBILITY.md`](CLIENT-COMPATIBILITY.md) |
| Historia migracji hazardu, IDN i rollback | [`HAZARD-RPZ-MIGRATION.md`](HAZARD-RPZ-MIGRATION.md) |
| Stan produkcji i kryteria zamknięcia projektu | [`PROJECT-STATUS.md`](PROJECT-STATUS.md) |

## Kolejność dla nowego wdrożenia

1. Wykonaj `FRESH-DEBIAN-13.md`.
2. Korzystaj z `INSTALL.md` przy konfigurowaniu kolejnych komponentów.
3. Sprawdź ograniczenia urządzeń w `CLIENT-COMPATIBILITY.md` przed przekazaniem
   klientowi adresów DoT lub DoH.
4. Wykonaj odbiór opisany w `PROJECT-STATUS.md`.
5. Podczas eksploatacji używaj `DIAGNOSTICS-CAPACITY.md`.

## Co jest źródłem konfiguracji

- `bind/` zawiera szablony RPZ primary i secondary używane przez instalator;
- `scripts/` oraz `systemd/` zawierają pliki instalowane na dns1/dns2;
- `dnsdist/`, `nftables/` i `fail2ban/` zawierają szablony rozszerzenia DoQ;
- `servers/` jest zanonimizowanym snapshotem produkcji, a nie katalogiem do
  bezpośredniego skopiowania na inny serwer;
- `installer/inventory.env.example` jest publicznym przykładem; właściwy
  `inventory.env` pozostaje poza Git;
- feedy RPZ, certyfikaty i sekrety nigdy nie są częścią repozytorium.

Jeżeli krótki dokument wdrożeniowy różni się od pełnej instrukcji, źródłem
prawdy jest `INSTALL.md`, a stan faktycznie przyjętej produkcji opisuje
`PROJECT-STATUS.md`.

## Wdrożenie FUZ — 15 listopada 2026

- [dns1](FUZ-DNS1-2026-11-15.md) i [dns2](FUZ-DNS2-2026-11-15.md): baza, ACL i TLS;
- [rozszerzenie](FUZ-EXTENSIONS-2026-11-15.md): cache 2 GiB, DoQ, DNSCrypt,
  forwardery IPv6, testy i rollback;
- [antyhazard](FUZ-HAZARD-2026-11-15.md), [ThreatFox](FUZ-THREATFOX-2026-11-15.md)
  i [NTP](FUZ-NTP-2026-11-15.md).

Adresy, ACL oraz dostępność upstreamów są specyficzne dla FUZ. Raporty
nie są uniwersalnym inventory do skopiowania na inne sieci.
