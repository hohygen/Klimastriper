# Klimastriper for Norge

En statisk nettside med forhåndsgenererte SVG-bilder basert på offisielle regionale temperaturavvik fra Frost. Ingen API-nøkkel sendes til nettleseren. Norge betyr fastlands-Norge (GR0); øvrige valg er METs fem temperaturregioner.

## Generer og se nettsiden

1. Opprett en gratis klient-ID på [frost.met.no](https://frost.met.no/auth/requestCredentials.html).
2. Sett klient-ID-en som miljøvariabel og generer bildene i PowerShell:

   ```powershell
   $env:FROST_CLIENT_ID = "din-klient-id"
   python generate.py
   ```

3. Åpne `index.html` i nettleseren, eller publiser alle filene, inkludert `data.js` og `generated`-mappen, på en statisk webtjener.

Python 3.9 eller nyere er tilstrekkelig; ingen pakker må installeres. Ikke legg klient-ID-en i kildekoden eller på den publiserte nettsiden.

## Oppdatering

Kjør generatoren på nytt for å fornye bildene. Automatiser eventuelt kommandoen månedlig med Windows Oppgaveplanlegging eller en tilsvarende jobb. Planlegg den etter at MET har publisert månedens data: MET oppdaterer vanligvis månedsstatistikken første virkedag, sesongstatistikken andre virkedag og årsstatistikken i løpet av første uke etter årsslutt. Programmet henter alle tre tidsoppløsninger separat og publiserer først en ny bildeliste når alle bildene er generert. Gamle versjonsmapper under `generated` kan slettes manuelt etter publisering; behold mappen som brukes av `data.js`.

## Datagrunnlag

Kilde er [Meteorologisk institutt / Frost](https://frost.met.no/), elementene `region_mean(air_temperature_anomaly P1Y 1991_2020)`, `P1M` og `P3M` for GR0–GR5. Se [METs metode og oppdateringsplan](https://www.met.no/vaer-og-klima/klima-siste-150-ar) og [beskrivelsen av regionene](https://klimaservicesenter.no/kss/vrdata/regionv). Dette er METs regiondata, ikke gjennomsnitt beregnet fra enkeltstasjoner.

Hver stripe er ett år for valgt tidsperiode. Vinter omfatter desember til februar og navngis etter året februar faller i. Bare avsluttede perioder tas med. Manglende år mellom første og siste observasjon vises i grått.

Avvikene for 1961–1990 er beregnet fra Frosts 1991–2020-serier ved å trekke fra gjennomsnittet for 1961–1990, separat for hver region og hver måned, sesong og året. Alle 30 verdier må finnes; ellers avbrytes oppdateringen. Vinteren tilordnes året januar og februar faller i, også i normalperioden. Siden Frost-verdiene er avrundet, kan de beregnede avvikene avvike litt fra verdier beregnet med uavrundede data.

År, måned og sesong får hver sin symmetriske skala, felles for alle regioner og begge normalperioder. Ved generering settes grensen til 95-persentilen av de absolutte avvikene, samlet for begge normalperioder og alle regioner, avrundet opp til nærmeste halve grad. Minste grense er 0,5 °C. Ekstremverdier utenfor skalaen får ytterfargen. Skalaene kan endres ved senere oppdateringer.

Kjør testene med `python -m unittest discover -s tests`.
