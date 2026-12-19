# BridgeLab – Opgavestruktur & Næste Skridt

Dette dokument samler den aktuelle opgavestruktur og rækkefølge for videreudvikling af BridgeLab i overensstemmelse med principperne i [ARCHITECTURE.md](../ARCHITECTURE.md) og [research-methodology.md](research-methodology.md).

---

## Næste opgave lige nu

Fase 2 og Fase 3 er nu implementeret for **Experiment 001** med godkendte og frosne regelsæt (`flannery-exp001` v1.2.0 og `natural-1h-exp001` v1.1.0). Næste oplagte skridt er at køre **EXP-001** på et statistisk stærkt udvalg (fx **100.000 genererede spil → ca. 690 Flannery-spil**, tager kun ~1 minut med `endplay_dds` fordi vi kun løser DDS for de **~0,69 %** eligible deals!) og derefter evt. vise resultaterne i web-UI'et.

### 1. Domænegodkendelse af svar- og fortsættelsesregler for Experiment 001 (`EXP-001`) *(Løst)*
- **Status:** Godkendt og frosset i [001-flannery-rules-v1.2.md](experiments/001-flannery-rules-v1.2.md) og [001-natural-rules-v1.1.md](experiments/001-natural-rules-v1.1.md). Verificeret med **0 uafdækkede tilstande** på 50.000 genererede spil (344 eligible / 0,69 %).

### 2. Python test- og pipeline-miljø lokalt *(Løst)*
- **Status:** Afsluttet — `pipeline/.venv` kører **Python 3.12.10** med installerede afhængigheder fra `pipeline/requirements.txt` (`endplay 0.5.12`, `pytest`, `duckdb`, m.fl.). Alle 52 tests i `pipeline/tests/` består.

---

## Faseoversigt (Vertikal progressionsmodel)

### Fase 1 – Miljø-, test- og datasætverifikation
- [x] **1.1** Opsæt `pipeline/.venv` med Python 3.12/3.13 og alle pakker fra `pipeline/requirements.txt`.
- [x] **1.2** Kør og bestå hele Python-testsuiten (`test_auction.py`, `test_core.py`, `test_duplicate_scoring.py`, `test_experiment.py`, `test_manifest.py`) samt `node pipeline/tests/verify_typescript_rng.js` og `npm --prefix web run build`.
- [ ] **1.3** Generér et verificeret fuldskala-datasæt inkl. `pipeline/output/manifest.json` (`python pipeline/run_pipeline.py 400000`), og bekræft `SUM(deal_count) == 400000` og `dds_source = "endplay_dds"`. *(Delvist verificeret: 1.000 spil kørt og verificeret end-to-end med batchet `endplay_dds` ved ~12,3 spil/s; `SUM(deal_count) == 1000`, `dds_source = "endplay_dds"` og gyldig `manifest.json`. 400.000 spil tager ~8,7 timer på 12 kerner og er derfor ikke kørt endnu.)*

### Fase 2 – Komplet meldemotor for Experiment 001
- [x] **2.1** Opdatér og frys godkendte regelsæt i [001-flannery-rules-v1.2.md](experiments/001-flannery-rules-v1.2.md) og [001-natural-rules-v1.1.md](experiments/001-natural-rules-v1.1.md) med nye versionsnumre.
- [x] **2.2** Implementér Nords svar, Syds genmeldinger og fortsættelser i `pipeline/bidding_strategy.py` (`FlanneryExperimentStrategyV1_2` og `Natural1HExperimentStrategyV1_1`) med fuld `RuleTrace`-sporbarhed og fortsat `UncoveredStrategyState` for udefinerede tilstande.
- [x] **2.3** Udvid `pipeline/experiment_runner.py` med fuld parret meldeforløbs-runner (`run_paired_complete_experiment` / `run_complete_auction` til `Auction.is_complete`), der returnerer `FinalContract` eller Pass-out uden uafklarede tilstande.
- [x] **2.4** Skriv enhedstests i `pipeline/tests/test_experiment.py` for nye svar-, genmeldings- og afslutningsregler samt identiske deal-IDs for begge strategier.

### Fase 3 – DDS-evaluering, duplikatscoring & aggregering
- [x] **3.1** Kobl fulde meldeforløb sammen med `solve_deals_batch` i `pipeline/dds_engine.py` og scoring i `pipeline/duplicate_scoring.py` i `pipeline/evaluation.py` (`CompleteStrategyEvaluation` og `PairedDealEvaluation`).
- [x] **3.2** Implementér aggregering (`aggregate_paired_evaluations`) i henhold til afsnit 24–26 i [001-flannery-vs-natural.md](experiments/001-flannery-vs-natural.md).
- [x] **3.3** Gem eksperimentoutput med fuld reference til kildedatasættets `manifest.json`, strategi-versioner og Git-commit (`run_and_evaluate_experiment`; første smoke-rapport gemt i `pipeline/output/exp001_report_1000.json`).

### Fase 4 – Frontend & produktionsdata (GCS + React UI)
- [ ] **4.1** Upload `manifest.json` (og opdaterede `bridge_olap.parquet` / `sample_deals.parquet` efter behov) til `gs://bridge-dds-explorer-data/v1/`, inkl. verificering i `web/` mod manifestet samt opsætning af 95 GB/md. egress-kvote i GCP Console.
- [ ] **4.2** Verificér at web-appen i `web/src/App.tsx` indlæser fra GCS med kontrolleret fejlvisning (`No verified dataset loaded`) ved manglende datasæt, og at `/flannery`, `/weak-two`, `/multi`, `/precision` og `/explorer` bruger samme filtermotor.
- [x] **4.3** Implementér dedikeret visning af Experiment 001-resultater i web-UI'et (`web/src/pages/Experiment001Page.tsx`, rute `/experiment-001`) i den fastlagte 9-punkts rækkefølge fra [001-flannery-vs-natural.md](experiments/001-flannery-vs-natural.md) afsnit 30, med skarp adskillelse mellem DDS-potentiale, nåede kontrakter og forklarende metode.

### Fase 5 – Senere udvidelser & lav-prioritet (Ikke påbegyndt)
- [ ] **5.1** IMP-konvertering, konfidensintervaller, standardfejl og bootstrap-analyse. *(Delvist implementeret: WBF IMP-konvertering, standardfejl, 95 % konfidensinterval og tosidet parret fortegnstest er nu indbygget i `pipeline/evaluation.py`; bootstrap mangler.)*
- [ ] **5.2** Konkurrencemeldinger (modstanderes indmeldinger/doblinger), zone- og sædevariation.
- [ ] **5.3** Synkronisering af øvrige konventionsgrænser (`Weak Two`, `Precision 1♣`, `Multi 2♦`) med Konventionstrænerens konventionskort.
- [ ] **5.4** *(Lav prioritet)* Flyt selve web-hostingen (`web/`) fra GitHub Pages til Google Cloud (inkl. opdatering af `.github/workflows/deploy.yml`, `base` i `web/vite.config.ts` og routing under `kontraktbridge.dk`).
