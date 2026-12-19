# BridgeLab – Opgavestruktur & Næste Skridt

Dette dokument samler den aktuelle opgavestruktur og rækkefølge for videreudvikling af BridgeLab i overensstemmelse med principperne i [ARCHITECTURE.md](../ARCHITECTURE.md) og [research-methodology.md](research-methodology.md).

---

## Næste opgave lige nu (Blokerende første skridt)

Projektet er bevidst stoppet ved **Nords svartilstand i Experiment 001** (se [001-flannery-vs-natural.md](experiments/001-flannery-vs-natural.md) afsnit 35). Før der skrives yderligere meldelogik eller produceres statistik, skal følgende to opgaver løses:

### 1. Domænegodkendelse af svar- og fortsættelsesregler for Experiment 001 (`EXP-001`)
- **Status:** Afventer bridgedomæne-beslutning (`UNDEFINED - DOMAIN DECISION REQUIRED`).
- **Hvad der mangler for Flannery (`flannery-exp001`):**
  - Fastsætte eksakte HP-tærskler og prioritetsregler for Nords svar efter `2D - Pass` (bl.a. hvornår Nord vælger `2NT`, `2H`, `2S`, `3C`, `3D`, `4H`, `4S` eller `Pass`).
  - Afklare den uafdækkede grænse for `4-5-2-2` med præcis `14 HCP` (i [001-flannery-rules-v1.1.md](experiments/001-flannery-rules-v1.1.md) dækker minimum `11–13 HCP` og maksimum `15 HCP`, så `14 HCP` er p.t. `UncoveredStrategyState`).
  - Fastsætte Nords fortsættelser efter Syds genmelding (fx efter `2D - Pass - 2NT - Pass - 3C/3D/3H/3S/3NT/4C/4D`).
- **Hvad der mangler for Natural 1H (`natural-1h-exp001`):**
  - Godkende komplette svar-, genmeldings-, invitations-, udgangs- og sign-off-regler i [001-natural-rules.md](experiments/001-natural-rules.md).
- **Krav:** Ingen uafklaret tilstand må falde tilbage til `Pass` uden eksplicit regel.

### 2. Python test- og pipeline-miljø lokalt *(Løst)*
- **Status:** Afsluttet — `pipeline/.venv` kører **Python 3.12.10** med installerede afhængigheder fra `pipeline/requirements.txt` (`endplay 0.5.12`, `pytest`, `duckdb`, m.fl.). Alle 52 tests i `pipeline/tests/` består.

---

## Faseoversigt (Vertikal progressionsmodel)

### Fase 1 – Miljø-, test- og datasætverifikation
- [x] **1.1** Opsæt `pipeline/.venv` med Python 3.12/3.13 og alle pakker fra `pipeline/requirements.txt`.
- [x] **1.2** Kør og bestå hele Python-testsuiten (`test_auction.py`, `test_core.py`, `test_duplicate_scoring.py`, `test_experiment.py`, `test_manifest.py`) samt `node pipeline/tests/verify_typescript_rng.js` og `npm --prefix web run build`.
- [ ] **1.3** Generér et verificeret fuldskala-datasæt inkl. `pipeline/output/manifest.json` (`python pipeline/run_pipeline.py 400000`), og bekræft `SUM(deal_count) == 400000` og `dds_source = "endplay_dds"`. *(Delvist verificeret: 1.000 spil kørt og verificeret end-to-end med batchet `endplay_dds` ved ~12,3 spil/s; `SUM(deal_count) == 1000`, `dds_source = "endplay_dds"` og gyldig `manifest.json`. 400.000 spil tager ~8,7 timer på 12 kerner og er derfor ikke kørt endnu.)*

### Fase 2 – Komplet meldemotor for Experiment 001
- [ ] **2.1** Opdatér og frys godkendte regelsæt i `docs/experiments/001-flannery-rules*.md` og `docs/experiments/001-natural-rules.md` med nye versionsnumre.
- [ ] **2.2** Implementér Nords svar, Syds genmeldinger og fortsættelser i `pipeline/bidding_strategy.py` med fuld `RuleTrace`-sporbarhed og fortsat `UncoveredStrategyState` for udefinerede tilstande.
- [ ] **2.3** Udvid `pipeline/experiment_runner.py` fra `run_paired_opening_experiment` til en fuld parret meldeforløbs-runner (`Auction.is_complete()`), der returnerer `FinalContract` eller Pass-out uden uafklarede tilstande.
- [ ] **2.4** Skriv enhedstests i `pipeline/tests/test_experiment.py` for alle nye svar-, genmeldings- og afslutningsregler samt identiske deal-IDs for begge strategier.

### Fase 3 – DDS-evaluering, duplikatscoring & aggregering
- [ ] **3.1** Kobl fulde meldeforløb sammen med `solve_deal` i `pipeline/dds_engine.py` og scoring i `pipeline/duplicate_scoring.py` til `StrategyEvaluation` og `DealEvaluation` (`pipeline/evaluation.py`).
- [ ] **3.2** Implementér aggregering i henhold til afsnit 24–26 i [001-flannery-vs-natural.md](experiments/001-flannery-vs-natural.md):
  - Population (`generated_deals`, `eligible_deals`, procentdel)
  - Kontraktniveauer pr. strategi (`passed out`, `partscore`, `game`, `small slam`, `grand slam`)
  - Præstation pr. strategi (`made`, `down`, gennemsnitlig og median duplikatscore)
  - Parret sammenligning (højeste score pr. strategi, uafgjort, gennemsnitlig/median scoreforskel)
- [ ] **3.3** Gem eksperimentoutput med fuld reference til kildedatasættets `manifest.json`, strategi-versioner og Git-commit (afsnit 28–29).

### Fase 4 – Frontend & produktionsdata (GCS + React UI)
- [ ] **4.1** Upload `manifest.json` (og opdaterede `bridge_olap.parquet` / `sample_deals.parquet` efter behov) til `gs://bridge-dds-explorer-data/v1/`, inkl. verificering i `web/` mod manifestet samt opsætning af 95 GB/md. egress-kvote i GCP Console.
- [ ] **4.2** Verificér at web-appen i `web/src/App.tsx` indlæser fra GCS med kontrolleret fejlvisning (`No verified dataset loaded`) ved manglende datasæt, og at `/flannery`, `/weak-two`, `/multi`, `/precision` og `/explorer` bruger samme filtermotor.
- [ ] **4.3** Implementér evt. dedikeret visning af Experiment 001-resultater i web-UI'et i den fastlagte rækkefølge fra [001-flannery-vs-natural.md](experiments/001-flannery-vs-natural.md) afsnit 30, med skarp adskillelse mellem DDS-potentiale og nåede kontrakter.

### Fase 5 – Senere udvidelser & lav-prioritet (Ikke påbegyndt)
- [ ] **5.1** IMP-konvertering, konfidensintervaller, standardfejl og bootstrap-analyse.
- [ ] **5.2** Konkurrencemeldinger (modstanderes indmeldinger/doblinger), zone- og sædevariation.
- [ ] **5.3** Synkronisering af øvrige konventionsgrænser (`Weak Two`, `Precision 1♣`, `Multi 2♦`) med Konventionstrænerens konventionskort.
- [ ] **5.4** *(Lav prioritet)* Flyt selve web-hostingen (`web/`) fra GitHub Pages til Google Cloud (inkl. opdatering af `.github/workflows/deploy.yml`, `base` i `web/vite.config.ts` og routing under `kontraktbridge.dk`).
