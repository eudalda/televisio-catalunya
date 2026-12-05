# Televisió Catalunya IPTV

71 canals inicials en 9 grups. Prioritat a català, castellà i anglès selectiu. Només emissions autoritzades en obert.

## Fire TV
- Llista permanent: https://raw.githubusercontent.com/eudalda/televisio-catalunya/main/tv.m3u
- EPG consolidada (disponible després de la primera consolidació correcta): https://raw.githubusercontent.com/eudalda/televisio-catalunya/main/epg.xml.gz
- Fins aleshores, fonts originals: https://www.tdtchannels.com/epg/TV.xml.gz i https://i.mjh.nz/PlutoTV/es.xml.gz

## Operació
GitHub Actions executa el manteniment cada dia a les 06:17 UTC i permet executar-lo manualment. FFprobe detecta pistes, resolució, còdecs i bitrate quan està disponible; FFmpeg intenta descodificar cinc segons. Es comproven també les imatges i les coincidències exactes XMLTV. Les dades del servidor no garanteixen recepció a Espanya. Un error geogràfic no implica baixa del canal.

## Reparació
El catàleg channels.json conserva les fonts actuals. Després de tres errors consecutius, només es pot substituir una font per una URL de approved_alternatives del mateix canal que superi la prova. Inicialment no hi ha alternatives aprovades: cal revisar candidates.json, confirmar identitat, autorització, idioma i qualitat, i afegir-les al catàleg. No s'eliminen canals automàticament. Els canvis queden a history.json i Git.

## Programació
Les guies es consoliden per ID exacte, sense inventar dades. Només es publica la guia pròpia si hi ha programes vigents. Si les fonts fallen, es conserva l'última guia. La cobertura real es mostra a status.json.

## Descobriment i informes
Cada dilluns (i si manca el fitxer) discover.py recupera candidats de TDTChannels i IPTV-org. No s'incorporen sense revisió. El resum diari es publica a Actions, status.json i history.json (90 execucions).

## Tauler
index.html mostra les dades reals, amb cerca, filtres, qualitat, EPG, logos i historial. Per publicar-lo, habilita GitHub Pages des de Settings > Pages, Deploy from a branch, main, / (root). També es pot obrir localment i consultar les dades remotes. No hi ha dades simulades.

## Limitacions
No es redistribueixen vídeos, només referències. Els enllaços i guies poden caducar. Les imatges accessibles no necessàriament són els logos correctes. La primera execució s'ha de verificar a Actions.
