---
title: "Tietoturva- ja verkkolaboratorio: palomuurista SIEMiin ja IDS/IPS:ään"
date: 2026-12-14
draft: false
slug: "tietoturvateknologiat-laboratorio"
description: "Mitä rakensin ja testasin JAMKin Tietoturvateknologiat- ja Tietoverkot-laboratorioissa: OPNsense, DMZ, PKI/mTLS, Elastic SIEM, ModSecurity WAF, Suricata IDS/IPS ja VyOS."
summary: "Yhdeksän käytännön tietoturvalabran kokonaisuus: verkon segmentointi OPNsensella, omat CA- ja asiakasvarmenteet, lokien keräys Elastic SIEMiin, ModSecurity WAF ja Suricata IDS/IPS."
readingTime: "6 min luku"
keywords:
  - OPNsense
  - Suricata
  - IDS
  - IPS
  - Elastic SIEM
  - ModSecurity
  - WAF
  - PKI
  - mTLS
  - Wireshark
  - VyOS
  - kyberturvallisuus
---

Teorian lukeminen palomuureista, SIEMistä tai tunkeutumisenestosta ei vielä kerro, miltä liikenne ja lokit näyttävät silloin, kun jotain oikeasti tapahtuu. Syksyn 2026 Tietoturvateknologiat-opintojaksolla (arvosana 5/5) rakensin ja testasin yhdeksän harjoituksen verran puolustavia ja tutkivia ratkaisuja eristetyssä laboratorioympäristössä.

Tämä kirjoitus kokoaa yhteen ympäristön rakenteen ja keskeiset tekniset toteutukset, jotta projektikortin takana on muutakin kuin pelkkä lista lyhenteitä.

## Verkon rakenne ja segmentointi

Harjoitusympäristön ytimenä oli **OPNsense**-palomuuri, joka erotti toisistaan neljä verkkovyöhykettä:

- **WAN** — ulkoinen yhteys
- **LAN** — Windows 11 -työasema (ja WSL)
- **DMZ** — Rocky Linux 9 -palvelin julkaistaville web- ja harjoituspalveluille
- **SIEM** — Elastic SIEM / Kibana lokien keräykseen ja analysointiin

Ensimmäisessä vaiheessa palomuurin peruskonfiguraatio varmuuskopioitiin, DHCP määritettiin LAN- ja DMZ-verkoille ja liikenne rajattiin oletuksena tiukaksi: verkkojen välillä sallittiin vain välttämättömät portit ja NAT-ohjaukset. Tämä sama perusympäristö toimi pohjana kaikille myöhemmille harjoituksille.

## Haavoittuvuuksien kartoitus ja verkon näkyvyys

Ennen suojausten koventamista DMZ-palvelimelle pystytettiin Dockerilla tarkoituksella haavoittuvia harjoituskohteita (Metasploitable2 ja DVWA). Kohteita tutkittiin työaseman WSL-ympäristöstä **Nmapilla** (`-sV`, `--script=vuln`) ja **Niktolla**.

Harjoituksessa näkyi käytännössä, miksi pelkkä porttinumero ei kerro käynnissä olevasta palvelusta: versioskannaus (`-sV`) tunnisti muun muassa epätyypillisissä porteissa pyörivät SSH- ja HTTP-palvelut, ja haavoittuvuustuloksia verrattiin tunnettuihin CVE-tunnisteisiin (esimerkiksi Logjam, POODLE ja CCS Injection). Skannauksen jälkeen skannausliikenne suljettiin jälleen palomuurisäännöillä.

## PKI, TLS-kovennus ja asiakasvarmenteet (mTLS)

Web-palvelun salauksessa edettiin itseallekirjoitetusta varmenteesta oikeaan varmenneketjuun:

1. OPNsenseen luotiin oma juurivarmenneviranomainen (CA).
2. DMZ-palvelimella (Rocky Linux / Apache) luotiin varmennepyyntö (CSR), joka allekirjoitettiin OPNsensen CA:lla.
3. CA-varmenne vietiin luotetuksi Windowsiin ja Firefoxiin, ja Apachen TLS-konfiguraatiota kovennettiin.
4. Lopuksi luotiin asiakasvarmenne ja määritettiin Apache vaatimaan **mTLS-tunnistautumista**, jolloin pääsy palveluun onnistui vain voimassa olevalla asiakasvarmenteella.

Myöhemmin liikenteen monitorointiharjoituksessa tutkittiin myös salattua verkkoliikennettä **Wiresharkilla**: kun salausavain oli saatavilla, TLS-liikenne purettiin ja HTTP-virroista kaivettiin esiin siirretyt tiedostot ja kirjautumistiedot.

## Lokitus, auditointi ja Elastic SIEM

Yksi tärkeimmistä kokonaisuuksista oli näkyvyyden rakentaminen sekä päätelaitteisiin että keskitettyyn lokianalyysiin:

- **Windows 11:** otettiin käyttöön *Audit Process Creation* ja tiedostojärjestelmän auditointi (`secpol.msc`), jolloin prosessien käynnistykset ja tiedostomuutokset näkyivät Windowsin Security-lokissa tapahtumatunnuksineen.
- **Rocky Linux 9:** tutkittiin Apachen `access_log`- ja `error_log`-lokeja sekä määritettiin **`auditd`**-sääntöjä (`auditctl`, `ausearch`) yksittäisten komentojen ja tiedostojen käytön seurantaan.
- **Elastic SIEM:** tapahtumat kerättiin keskitetysti Elastic-ympäristöön, jossa tutkittiin prosessikäynnistyksiä, käyttäjien luontia (`net.exe`), rekisterin pysyvyysavaimia (`Run`) ja ulospäin suuntautuvia yhteyksiä Discover-näkymässä ja hälytyksissä.

## Proxy, ModSecurity WAF, Honeypot ja Suricata IDS/IPS

Loppupään harjoituksissa verkon reunaan ja sovellustasolle lisättiin kerroksellista suojausta:

- **Squid forward proxy:** asennettiin OPNsenseen läpinäkyvällä NAT-ohjauksella ja testattiin HTTP/HTTPS-liikenteen lokitusta ja sivustojen estoa.
- **ModSecurity WAF (OWASP CRS):** ajettiin Docker Composella käänteisvälityspalvelimena DMZ:ssa. Ensin varmistettiin SQL-injektion onnistuminen ilman estoa ja tunnistettiin lokista osuva sääntötiedosto (`...SQLI.conf`), minkä jälkeen estotaso (`BLOCKING_PARANOIA`) nostettiin ja testattiin SQL-injektion sekä komentoinjektion estyminen HTTPS-varmenteiden kera.
- **SSH-honeypot:** julkaistiin DMZ:ssa porttiohjauksella ja tutkittiin hyökkääjän istuntotallenteita (`playlog`) ja kirjautumisyrityksiä.
- **Suricata IDS/IPS:** otettiin käyttöön OPNsensessa ET Open -sääntöjoukoilla ja omilla mukautetuilla säännöillä — ensin pelkässä havaitsevassa (IDS) tilassa ja sen jälkeen haitallista liikennettä estävässä (IPS) tilassa.

## Pohjana reitityksen ja kytkennän perusteet

Tietoturvateknologioiden rinnalla keväällä 2026 suoritettu Tietoverkot-opintojakso (17/17 harjoitusta, arvosana 5/5) rakensi pohjan verkon alemmille kerroksille: **VyOS**-reitittimet ja virtuaalikytkimet, **VLAN (802.1Q)**, **Spanning Tree (STP)**, IPv4-aliverkotus, staattinen reititys, **OSPF**, **NAT**, DNS/DHCP sekä **IPv6 Dual-Stack**.

Yhdessä nämä kaksi kokonaisuutta antavat hyvän käsityksen siitä, miten liikenne kulkee kytkimeltä ja reitittimeltä palomuurin, proxyn ja WAF:n läpi aina lokien analysointiin asti.
