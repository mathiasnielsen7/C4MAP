# C4MAP – projektbeskrivelse

**C4MAP** hjælper militære ledere uden teknisk baggrund med at forstå militær IT-infrastruktur: cloud, fog og edge, netværk, BMS, C2 og C4 på tværs af niveauer og domæner. Appen er **uklassificeret og generisk** og bygger kun på åbne kilder. Den tager ikke udgangspunkt i et bestemt lands systemer.

- **Live:** https://mathiasnielsen7.github.io/C4MAP/
- **Målplatform:** telefon (portræt). Den virker også på computer.
- **Hosting:** GitHub Pages fra `main`. Hver ny version pushes direkte til `main`.

## Indhold

| Fane | Indhold |
|---|---|
| 3D-kort | Overblik over hele kamppladsen på Grafenwöhr-kortet med "Hvad hvis"-scenarier samt en søgbar menu med 14 emne-illustrationer |
| Lag | 3D-lagmodel fra strøm og køl til beslutning, "Hvor sidder BMS?" og trinene fra C2 til C5ISR |
| Niveauer | Strategisk, operativt, taktisk og tactical edge sammenholdt med cloud, fog og edge, PACE-eksempel, FMN og NATO Digital Backbone |
| Miljø | 7 miljøer, strøm- og kølingsberegner, domæner (land, luft, rum, cyber, spektrum og maritim) |
| Ledelse | Temaer om data (med EFDI som case), software, cyber og robusthed, mennesker, forankring (DAF/MAF) og DIC4E, hver med beslutningskort |
| Ordbog | Cirka 85 begreber og forkortelser fra NATO og det danske forsvar, som man kan søge i |

**Emne-illustrationer:** mesh-netværk (MANET), cloud/fog/edge, DDIL, SATCOM (GEO og LEO), radiolink og relæ, deployerbart datacenter, missionsnetværk (FMN), klassifikationsdomæner, zero trust, virtualisering, fra sensor til beslutning samt PACE og redundans.

Hvert emne har en tekst skrevet til chefer:
- kort fortalt,
- hvorfor det betyder noget for dig som chef,
- spørgsmål du bør stille,
- afvejninger,
- typiske faldgruber.

## Teknik

- **Én side:** `index.html` indeholder al logik og tekst.
- **3D:** WebGL med `three.min.js` (three.js r128, samme version som MOSAIC).
- **Kort:** `grafdata.js` indeholder Grafenwöhr-data fra MOSAIC: højdedata (257×257), luftfoto (2048 px), veje i fire klasser, vandløb, skov, cirka 9.000 bygninger og stednavne. Kortet dækker 21 × 21 km. Én kortenhed er 105 m, og højden er overdrevet tre gange.
- **Terræn:** egen shader med mørk tone, højdekurver, en rød tone for modstanderen øst for frontlinjen og fremhævning af lagene.
- **Overlay:** et 2D-lærred over 3D-visningen viser symboler, navne, zoner, afstandsmål og signal-links.
- **Modeller:** GLB-filer i `models/`, indlæst med en indbygget GLB-indlæser. Hvis en model mangler, vises en enkel indbygget model i stedet.
- **Cache:** `version.txt` og `APPV` i `index.html` skal være ens. Ved start sammenligner appen dem og genindlæser, hvis der er en nyere version. Opdatér begge ved hver udgivelse.

## Designbeslutninger

- Mørkt, taktisk og professionelt udseende inspireret af MOSAIC. Ingen hex-gitter.
- Ingen skibe, fordi kortet ikke har hav eller fjord.
- **Modelfarver:** udstyr på jorden er oliven `#55603a`, bygninger er grå `#6c7176`, og fly, droner og satellitter er luftblå `#5f86a8`.
- **Symboler:** små, afdæmpede taktiske rammer (land, anlæg, luft, rum) med niveauangivelse. Det valgte vises i amber.
- **Signal-links (taktisk C2-overlay):** tynde, skarpe linjer med statiske pile i retningen. Intet bevæger sig.
  - Status: fuld linje er forbindelse, stiplet er forringet, og rød stiplet med kryds er afbrudt.
  - Tryk på et link for at se type, afstand og kapacitet.
- **Linkfarver:**

  | Linktype | Farve |
  |---|---|
  | Fiber | Stålgrå `#9aa9ad` |
  | Lokalt net | `#66767a` |
  | Radiolink (LOS) | Petrol `#3e9fae` |
  | Taktisk radio | Oliven `#7f9c4c` |
  | Mesh | Okker `#c7923a` |
  | SATCOM | Sand `#c9b98a` |
  | Taktisk datalink | Råhvid `#d6dcd8` |

  Rød bruges kun til status. Amber bruges kun til det valgte.
- Afstande mellem niveauerne er komprimeret og står som målelinjer på kortet.

## Sådan tilføjes en ny 3D-model

1. Hent som GLB fra Sketchfab. Helst CC BY, helst under 50.000 trekanter.
2. Optimér og farv modellen:
   ```
   python3 tools/glbopt.py ind.glb models/navn.glb --tris 15000 --tex 512 --colorize '#55603a' [--roty 90] [--rotx -90] [--dropbase 0.02] [--sx 0.45]
   ```
   - `--roty`: drej, så fronten peger mod +X.
   - `--rotx -90`: rejser en model, der ligger ned.
   - `--dropbase`: fjerner bundplader.
   - `--sx` og `--sz`: retter proportioner.
3. Tilføj nøglen i `MODELFILES` i `index.html`, og kald `M.GL('nøgle', x, y, z, skala)` i den model, der skal erstattes.
4. Tilføj krediteringen i noten under kortet og i tabellen nedenfor.

## 3D-modeller og licenser (Sketchfab)

| Brug | Fil | Model og forfatter | Licens |
|---|---|---|---|
| Satellit | satellite.glb | "Satellite" – Daan van Leeuwen | CC BY-NC 4.0 |
| Kampkøretøj | cv90.glb | "CV90 Mk.IV (Armored Warfare)" – KojfDiscord | CC BY 4.0 |
| Lastvogn | truck.glb | "Kamaz_4310" – trystyrobot | CC BY 4.0 |
| Kommandokøretøj | m577.glb | "M577 command vehicle" – 42manako | CC BY-NC 4.0 |
| Drone | drone.glb | "BigRock VR Drone" – andrea.notarstefano | CC BY 4.0 |
| Kampfly | fighter.glb | "F35" – yusuffahriev | CC BY-NC 4.0 |
| AWACS | awacs.glb | "Boeing E-3A Sentry AWACS" – Muhamad Mirza Arrafi | CC BY 4.0 |
| Datacenter | datacenter.glb | "Storage Facility" – SolAir_Solutions | CC BY 4.0 |
| Hovedkvarter | hq.glb | "Futuristic Building" – 3DHaupt | CC BY-NC 4.0 |
| Telt | tent.glb | "Military Tent" – dark-minaz | CC BY 4.0 |
| ISO-container | container.glb | "20-foot shipping container" – Alex human | CC BY 4.0 |
| Radiomast | mast.glb | "Antennae - Halo 3 Remake" – Glitch5970 | CC BY 4.0 |
| Satellitparabol | dish.glb | "Half-Life 2 Beta Satellite Dish" – noiq998 | CC BY 4.0 |
| Serverrack | server.glb | "Server V2 +console" – FlevasGR | CC BY 4.0 |

Modellerne med CC BY-NC må kun bruges ikke-kommercielt.

**Kortdata:** Mapzen Terrarium (AWS Open Data), Esri World Imagery og © OpenStreetMap-bidragydere (ODbL), hentet via MOSAIC.

## Mangler / næste skridt

- Modeller til soldater, generator og køleaggregat samt cyberforsvar (SOC).
- Eventuelt flere emner, fx spektrumstyring og signatur, data og standarder samt cybersikkerhed i felten.
