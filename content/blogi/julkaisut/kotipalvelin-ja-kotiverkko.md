---
title: "Kotipalvelin ja kotiverkko: TrueNAS, Flint 2 ja Tailscale"
date: 2026-12-10
draft: false
slug: "kotipalvelin-ja-kotiverkko"
description: "Miten kotipalvelimeni ja kotiverkkoni on rakennettu: GL.iNet Flint 2, Intel N100 TrueNAS Community, Docker-kontit ja WireGuard-salattu etäyhteys Tailscalella."
summary: "Katsaus kotipalvelimeeni ja kotiverkon topologiaan: miksi valitsin TrueNASin Intel N100 -raudalla ja miten etäyhteydet hoituvat Tailscalella ilman avoimia WAN-portteja."
readingTime: "4 min luku"
keywords:
  - kotipalvelin
  - TrueNAS
  - self-hosting
  - Tailscale
  - WireGuard
  - Docker
  - GL.iNet Flint 2
  - kotiverkko
---

Oma kotipalvelin ja kotiverkko ovat minulle sekä arkikäytön alusta että käytännön testilaboratorio. Kun verkkoa, tallennusta ja konttipalveluita ylläpitää itse, törmää väistämättä samoihin asioihin kuin työelämässä: päivityksiin, varmuuskopiointiin, nimenselvitykseen, etäyhteyksiin ja vianmääritykseen.

Etusivun [projektiosiossa](/#portfolio) on kaavio kotiverkon topologiasta. Tässä käyn läpi, miten kokonaisuus on jaettu ja miksi ratkaisuihin on päädytty. IP-osoitteet, sisäiset verkkonimet ja sijaintitiedot on jätetty tarkoituksella pois.

## Laitteisto ja roolit

Kotiverkon rakenne on pidetty tarkoituksella selkeänä:

- **GL.iNet Flint 2** — kotiverkon reititin, joka hoitaa WAN-yhteyden, DHCP:n sekä langattoman verkon (2,4 ja 5 GHz). Kiinteät laitteet on kytketty kaapelilla suoraan lähiverkkoon.
- **TrueNAS-palvelin (Intel N100)** — varsinainen kotipalvelin. Intel N100 pitää virrankulutuksen ja melun matalana ympärivuorokautisessa käytössä, mutta tehoa riittää hyvin levytallennukseen, Samba-jakoihin ja Docker-kontteihin.
- **Raspberry Pi** — kevyt erillinen Linux-solmu rinnakkaiseen kokeiluun ja pieniin taustapalveluihin.
- **Työpöytäkone** — pääasiallinen työasema lähiverkossa.

TrueNASin etuna on se, että tallennuksen hallinta, levyjen kunnon seuranta ja konttipalvelut löytyvät selkeästi yhdestä paikasta, ja palvelin pyörii vakaasti pitkiä jaksoja ilman jatkuvaa käsin paikkaamista.

## Etäyhteys ilman avoimia WAN-portteja

Yksi keskeinen periaate kotiverkossani on, etten avaa hallintaliittymiä tai sisäisiä palveluita suoraan julkiseen internetiin porttiohjauksilla.

Etäyhteydet on toteutettu **Tailscalella**, joka rakentaa laitteiden välille WireGuard-salatun verkon. Samassa Tailscale-verkossa ovat reititin, TrueNAS, Raspberry Pi, työpöytäkone sekä mukana kulkevat etälaitteet (läppäri ja puhelin). Näin kotipalvelimen hallintaan ja tiedostoihin pääsee käsiksi kodin ulkopuolelta ilman, että reitittimen ulkopinnalla tarvitsee pitää avoimia portteja skannattavana.

## Mitä tästä on oppinut

Oman ympäristön pyörittäminen opettaa ennen kaikkea huolellisuutta ja vianmääritystä:

- **Dokumentointi säästää aikaa:** kun jonkin asetuksen joutuu palauttamaan kuukausien päästä, pelkkä muistikuva ei riitä.
- **Eristäminen helpottaa testaamista:** Docker-konttien ansiosta uusia palveluita voi kokeilla ja purkaa sotkematta perusjärjestelmää.
- **Tietoturva kannattaa huomioida heti rakenteessa:** kun etäyhteys kulkee salatun VPN-verkon kautta eikä julkisten porttien läpi, hyökkäyspinta pysyy pienenä ilman monimutkaista ylläpitoa.
