import React, { useEffect, useState } from 'react';
import { FlaskConical, AlertTriangle, CheckCircle2, GitCommit, Scale, BarChart3, BookOpen, ShieldCheck } from 'lucide-react';

interface StrategySummary {
  eligibleDeals: number;
  passedOut: number;
  partscoreReached: number;
  gameReached: number;
  gameMade: number;
  smallSlamReached: number;
  smallSlamMade: number;
  grandSlamReached: number;
  grandSlamMade: number;
  contractsPlayed: number;
  contractsMade: number;
  contractsDown: number;
  madeRatePct: number | null;
  averageDuplicateScore: number | null;
  medianDuplicateScore: number | null;
}

interface StatSummary {
  mean: number | null;
  stdDev: number | null;
  stdError: number | null;
  ci95Low: number | null;
  ci95High: number | null;
}

interface ExperimentReport {
  population: {
    generatedDeals: number;
    eligibleDeals: number;
    populationPercentage: number | null;
  };
  strategyA: StrategySummary;
  strategyB: StrategySummary;
  comparison: {
    flanneryHigherCount: number;
    flanneryHigherPct: number | null;
    naturalHigherCount: number;
    naturalHigherPct: number | null;
    tieCount: number;
    tiePct: number | null;
    meanScoreDifference: number | null;
    medianScoreDifference: number | null;
    scoreDifferenceStats?: StatSummary;
    impDifferenceStats?: StatSummary;
    pairedSignTest?: {
      nonTieDeals: number;
      zScore: number | null;
      pValueTwoSided: number | null;
    };
  };
  metadata: {
    experimentId: string;
    experimentVersion: string;
    dealer: string;
    vulnerability: string;
    opponentStrategy: { strategyId: string; version: string };
    strategyA: { strategyId: string; strategyName: string; version: string };
    strategyB: { strategyId: string; strategyName: string; version: string };
    rngAlgorithm: string;
    seedStart: number;
    seedEnd: number | null;
    ddsEngine: string;
    ddsVersion: string | null;
    scoringMethod: string;
    gitCommit: string | null;
  };
  diagnostics?: {
    flanneryContractCounts: Record<string, number>;
    naturalContractCounts: Record<string, number>;
    topScoreDiffContractPairs: Array<{ flannery: string; natural: string; count: number }>;
  };
}

function fmtPct(value: number | null | undefined): string {
  if (value === null || value === undefined) return '—';
  return `${value.toFixed(2).replace('.', ',')} %`;
}

function fmtNum(value: number | null | undefined, digits = 2): string {
  if (value === null || value === undefined) return '—';
  const sign = value > 0 ? '+' : '';
  return `${sign}${value.toFixed(digits).replace('.', ',')}`;
}

export const Experiment001Page: React.FC = () => {
  const [report, setReport] = useState<ExperimentReport | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const loadReport = async () => {
      try {
        const basePath = import.meta.env.BASE_URL.replace(/\/$/, '');
        const res = await fetch(`${basePath}/data/exp001_report.json`);
        if (!res.ok) {
          throw new Error(`HTTP ${res.status}`);
        }
        const data = (await res.json()) as ExperimentReport;
        if (!data?.population || !data?.strategyA || !data?.strategyB || !data?.comparison || !data?.metadata) {
          throw new Error('Ugyldigt rapportformat');
        }
        setReport(data);
        setError(null);
      } catch (err) {
        console.warn('[EXP-001] Could not load report:', err);
        setError('Ingen verificeret EXP-001-rapport indlæst. Kør pipeline/run_experiment.py for at generere resultater.');
        setReport(null);
      } finally {
        setLoading(false);
      }
    };
    loadReport();
  }, []);

  if (loading) {
    return (
      <div className="rounded-2xl border border-slate-800 bg-slate-900/60 p-8 text-center text-slate-400">
        Indlæser verificeret EXP-001-rapport...
      </div>
    );
  }

  if (error || !report) {
    return (
      <div role="alert" className="rounded-2xl border border-amber-700/60 bg-amber-950/30 p-6 flex items-start gap-3 text-amber-200">
        <AlertTriangle className="w-5 h-5 mt-0.5 shrink-0" />
        <div>
          <h1 className="font-semibold text-base">Experiment 001: Ingen data</h1>
          <p className="text-sm text-amber-200/90 mt-1">{error}</p>
        </div>
      </div>
    );
  }

  const { population, strategyA, strategyB, comparison, metadata, diagnostics } = report;

  // Derived contract distribution union for visual comparison
  const contractOrder = ['1H', '1NT', '2H', '2S', '2NT', '3C', '3D', '3H', '3S', '3NT', '4C', '4D', '4H', '4S'];
  const flanCounts = diagnostics?.flanneryContractCounts ?? {};
  const natCounts = diagnostics?.naturalContractCounts ?? {};
  const allContracts = Array.from(new Set([...contractOrder, ...Object.keys(flanCounts), ...Object.keys(natCounts)])).filter(
    (c) => (flanCounts[c] ?? 0) > 0 || (natCounts[c] ?? 0) > 0
  );
  const maxContractCount = Math.max(
    1,
    ...allContracts.map((c) => Math.max(flanCounts[c] ?? 0, natCounts[c] ?? 0))
  );

  // Two-sided paired sign test computed directly if absent from older report JSON
  const nonTie = comparison.flanneryHigherCount + comparison.naturalHigherCount;
  const signZ = comparison.pairedSignTest?.zScore ?? (nonTie > 0 ? (comparison.flanneryHigherCount - 0.5 * nonTie) / Math.sqrt(nonTie * 0.25) : null);

  return (
    <div className="space-y-8">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4 border-b border-slate-800 pb-6">
        <div>
          <div className="inline-flex items-center gap-2 px-2.5 py-1 rounded-full bg-cyan-950/70 border border-cyan-800/60 text-cyan-300 text-xs font-medium mb-3">
            <FlaskConical className="w-3.5 h-3.5" />
            <span>{metadata.experimentId} · v{metadata.experimentVersion}</span>
          </div>
          <h1 className="text-2xl sm:text-3xl font-bold text-white tracking-tight">
            Flannery 2♦ vs. Natural 1♥
          </h1>
          <p className="text-sm text-slate-400 mt-1">
            Parret sammenligning på identiske spil med ægte <code className="text-cyan-300">endplay_dds</code>-evaluering
          </p>
        </div>
        <div className="flex items-center gap-2 text-xs text-emerald-300 bg-emerald-950/40 border border-emerald-800/50 rounded-xl px-3 py-2 self-start">
          <CheckCircle2 className="w-4 h-4 shrink-0" />
          <span>Verificeret DDS-rapport indlæst</span>
        </div>
      </div>

      {/* 1. Research question */}
      <section className="rounded-2xl border border-slate-800 bg-slate-900/60 p-6">
        <h2 className="text-xs uppercase tracking-wider font-semibold text-cyan-400 mb-2">1. Forskningsspørgsmål</h2>
        <p className="text-slate-100 text-base leading-relaxed">
          Blandt tilfældigt genererede spil hvor Syd har <strong>11–15 HP, præcis 5 hjerter og præcis 4 spar</strong>,
          hvordan adskiller de definerede og frosne strategier{' '}
          <strong className="text-cyan-300">{metadata.strategyA.strategyId} v{metadata.strategyA.version}</strong> og{' '}
          <strong className="text-indigo-300">{metadata.strategyB.strategyId} v{metadata.strategyB.version}</strong> sig i
          nåede kontrakter og duplikatscore med Syd som giver, ingen i zone og Øst/Vest altid passer?
        </p>
      </section>

      {/* 2. Number of eligible deals */}
      <section className="grid grid-cols-1 sm:grid-cols-3 gap-4">
        <div className="rounded-2xl border border-slate-800 bg-slate-900/60 p-5">
          <div className="text-xs uppercase tracking-wider font-semibold text-slate-400">2. Genererede spil</div>
          <div className="text-3xl font-bold text-white mt-2">{population.generatedDeals.toLocaleString('da-DK')}</div>
          <div className="text-xs text-slate-500 mt-1">
            Seeds {metadata.seedStart.toLocaleString('da-DK')}–{(metadata.seedEnd ?? 0).toLocaleString('da-DK')}
          </div>
        </div>
        <div className="rounded-2xl border border-cyan-800/50 bg-cyan-950/20 p-5">
          <div className="text-xs uppercase tracking-wider font-semibold text-cyan-300">Eligible Flannery-spil</div>
          <div className="text-3xl font-bold text-white mt-2">{population.eligibleDeals.toLocaleString('da-DK')}</div>
          <div className="text-xs text-cyan-300/80 mt-1">Identisk population for begge strategier</div>
        </div>
        <div className="rounded-2xl border border-slate-800 bg-slate-900/60 p-5">
          <div className="text-xs uppercase tracking-wider font-semibold text-slate-400">Andel af alle spil</div>
          <div className="text-3xl font-bold text-white mt-2">{fmtPct(population.populationPercentage)}</div>
          <div className="text-xs text-slate-500 mt-1">Ingen forfiltrering på Nord eller ØV</div>
        </div>
      </section>

      {/* 3. Headline comparison */}
      <section className="rounded-2xl border border-slate-800 bg-slate-900/60 p-6 space-y-5">
        <div className="flex items-center justify-between flex-wrap gap-2">
          <h2 className="text-lg font-semibold text-white flex items-center gap-2">
            <Scale className="w-5 h-5 text-cyan-400" />
            <span>3. Overordnet sammenligning (parrede spil)</span>
          </h2>
          {signZ !== null && (
            <span className="text-xs px-2.5 py-1 rounded-full bg-slate-800 border border-slate-700 text-slate-300">
              Parret fortegnstest: z = {signZ.toFixed(2).replace('.', ',')} (n = {nonTie.toLocaleString('da-DK')} ikke-uafgjorte)
            </span>
          )}
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
          <div className="rounded-xl border border-cyan-800/40 bg-cyan-950/20 p-4">
            <div className="text-xs text-cyan-300 font-medium">Flannery højere score</div>
            <div className="text-2xl font-bold text-white mt-1">{comparison.flanneryHigherCount.toLocaleString('da-DK')}</div>
            <div className="text-xs text-cyan-300/80">{fmtPct(comparison.flanneryHigherPct)}</div>
          </div>
          <div className="rounded-xl border border-slate-700/60 bg-slate-800/40 p-4">
            <div className="text-xs text-slate-300 font-medium">Uafgjort (identisk score)</div>
            <div className="text-2xl font-bold text-white mt-1">{comparison.tieCount.toLocaleString('da-DK')}</div>
            <div className="text-xs text-slate-400">{fmtPct(comparison.tiePct)}</div>
          </div>
          <div className="rounded-xl border border-indigo-800/40 bg-indigo-950/20 p-4">
            <div className="text-xs text-indigo-300 font-medium">Natural 1♥ højere score</div>
            <div className="text-2xl font-bold text-white mt-1">{comparison.naturalHigherCount.toLocaleString('da-DK')}</div>
            <div className="text-xs text-indigo-300/80">{fmtPct(comparison.naturalHigherPct)}</div>
          </div>
        </div>

        <div className="h-4 w-full rounded-full overflow-hidden flex bg-slate-800 border border-slate-700/80">
          <div
            className="bg-cyan-500 h-full transition-all"
            style={{ width: `${comparison.flanneryHigherPct ?? 0}%` }}
            title={`Flannery højere: ${fmtPct(comparison.flanneryHigherPct)}`}
          />
          <div
            className="bg-slate-600 h-full transition-all"
            style={{ width: `${comparison.tiePct ?? 0}%` }}
            title={`Uafgjort: ${fmtPct(comparison.tiePct)}`}
          />
          <div
            className="bg-indigo-500 h-full transition-all"
            style={{ width: `${comparison.naturalHigherPct ?? 0}%` }}
            title={`Natural højere: ${fmtPct(comparison.naturalHigherPct)}`}
          />
        </div>
      </section>

      {/* 4. Contract outcomes */}
      <section className="rounded-2xl border border-slate-800 bg-slate-900/60 p-6 overflow-x-auto">
        <h2 className="text-lg font-semibold text-white mb-1">4. Kontraktudfald (nået vs. vundet)</h2>
        <p className="text-xs text-slate-400 mb-4">
          “Nået” afgøres udelukkende af meldeforløbets slutkontrakt; “vundet” afgøres af den slutkontrakts DDS-stik.
        </p>
        <table className="w-full text-sm text-left">
          <thead className="text-xs uppercase text-slate-400 border-b border-slate-800">
            <tr>
              <th className="py-2 pr-4">Målepunkt</th>
              <th className="py-2 px-4 text-cyan-300">Flannery v{metadata.strategyA.version}</th>
              <th className="py-2 pl-4 text-indigo-300">Natural 1♥ v{metadata.strategyB.version}</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-800/70 text-slate-200">
            <tr><td className="py-2.5 pr-4">Passet ud</td><td className="py-2.5 px-4">{strategyA.passedOut}</td><td className="py-2.5 pl-4">{strategyB.passedOut}</td></tr>
            <tr><td className="py-2.5 pr-4">Delkontrakt nået</td><td className="py-2.5 px-4">{strategyA.partscoreReached.toLocaleString('da-DK')}</td><td className="py-2.5 pl-4">{strategyB.partscoreReached.toLocaleString('da-DK')}</td></tr>
            <tr><td className="py-2.5 pr-4">Udgang nået</td><td className="py-2.5 px-4">{strategyA.gameReached.toLocaleString('da-DK')}</td><td className="py-2.5 pl-4">{strategyB.gameReached.toLocaleString('da-DK')}</td></tr>
            <tr><td className="py-2.5 pr-4">Udgang vundet</td><td className="py-2.5 px-4">{strategyA.gameMade.toLocaleString('da-DK')}</td><td className="py-2.5 pl-4">{strategyB.gameMade.toLocaleString('da-DK')}</td></tr>
            <tr><td className="py-2.5 pr-4">Lilleslem nået / vundet</td><td className="py-2.5 px-4">{strategyA.smallSlamReached} / {strategyA.smallSlamMade}</td><td className="py-2.5 pl-4">{strategyB.smallSlamReached} / {strategyB.smallSlamMade}</td></tr>
            <tr><td className="py-2.5 pr-4">Storeslem nået / vundet</td><td className="py-2.5 px-4">{strategyA.grandSlamReached} / {strategyA.grandSlamMade}</td><td className="py-2.5 pl-4">{strategyB.grandSlamReached} / {strategyB.grandSlamMade}</td></tr>
            <tr><td className="py-2.5 pr-4">Spillede kontrakter vundet / bet</td><td className="py-2.5 px-4">{strategyA.contractsMade.toLocaleString('da-DK')} / {strategyA.contractsDown.toLocaleString('da-DK')}</td><td className="py-2.5 pl-4">{strategyB.contractsMade.toLocaleString('da-DK')} / {strategyB.contractsDown.toLocaleString('da-DK')}</td></tr>
            <tr className="font-semibold text-white"><td className="py-2.5 pr-4">Vundet andel (af spillede)</td><td className="py-2.5 px-4 text-cyan-300">{fmtPct(strategyA.madeRatePct)}</td><td className="py-2.5 pl-4 text-indigo-300">{fmtPct(strategyB.madeRatePct)}</td></tr>
          </tbody>
        </table>
      </section>

      {/* 5. Score comparison */}
      <section className="rounded-2xl border border-slate-800 bg-slate-900/60 p-6 space-y-4">
        <h2 className="text-lg font-semibold text-white">5. Scoresammenligning (NS-perspektiv, ingen i zone)</h2>
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          <div className="rounded-xl border border-slate-800 bg-slate-950/50 p-4">
            <div className="text-xs text-slate-400">Gns. score (Flannery)</div>
            <div className="text-2xl font-bold text-cyan-300 mt-1">{fmtNum(strategyA.averageDuplicateScore)}</div>
            <div className="text-xs text-slate-500">Median: {fmtNum(strategyA.medianDuplicateScore, 0)}</div>
          </div>
          <div className="rounded-xl border border-slate-800 bg-slate-950/50 p-4">
            <div className="text-xs text-slate-400">Gns. score (Natural 1♥)</div>
            <div className="text-2xl font-bold text-indigo-300 mt-1">{fmtNum(strategyB.averageDuplicateScore)}</div>
            <div className="text-xs text-slate-500">Median: {fmtNum(strategyB.medianDuplicateScore, 0)}</div>
          </div>
          <div className="rounded-xl border border-slate-800 bg-slate-950/50 p-4">
            <div className="text-xs text-slate-400">Gns. forskel (Flannery − Natural)</div>
            <div className="text-2xl font-bold text-white mt-1">{fmtNum(comparison.meanScoreDifference)}</div>
            <div className="text-xs text-slate-500">Median: {fmtNum(comparison.medianScoreDifference, 0)}</div>
          </div>
          <div className="rounded-xl border border-slate-800 bg-slate-950/50 p-4">
            <div className="text-xs text-slate-400">95 % CI / IMP</div>
            <div className="text-sm font-semibold text-slate-200 mt-2">
              {comparison.scoreDifferenceStats?.ci95Low !== undefined && comparison.scoreDifferenceStats?.ci95Low !== null
                ? `[${fmtNum(comparison.scoreDifferenceStats.ci95Low)}, ${fmtNum(comparison.scoreDifferenceStats.ci95High)}]`
                : 'Ikke beregnet i denne rapportfil'}
            </div>
            <div className="text-xs text-slate-500 mt-1">
              {comparison.impDifferenceStats?.mean !== undefined && comparison.impDifferenceStats?.mean !== null
                ? `IMP gns.: ${fmtNum(comparison.impDifferenceStats.mean, 3)}`
                : 'Fortegnstest er tilgængelig ovenfor'}
            </div>
          </div>
        </div>
      </section>

      {/* 6. Distribution */}
      <section className="rounded-2xl border border-slate-800 bg-slate-900/60 p-6 space-y-6">
        <h2 className="text-lg font-semibold text-white flex items-center gap-2">
          <BarChart3 className="w-5 h-5 text-cyan-400" />
          <span>6. Kontraktfordeling</span>
        </h2>

        {allContracts.length > 0 ? (
          <div className="space-y-3">
            {allContracts.map((contract) => {
              const fc = flanCounts[contract] ?? 0;
              const nc = natCounts[contract] ?? 0;
              return (
                <div key={contract} className="grid grid-cols-[52px_1fr] items-center gap-3 text-xs">
                  <span className="font-mono font-semibold text-slate-200">{contract}</span>
                  <div className="space-y-1">
                    <div className="flex items-center gap-2">
                      <div className="h-2.5 rounded bg-cyan-500/80" style={{ width: `${(fc / maxContractCount) * 100}%`, minWidth: fc > 0 ? 4 : 0 }} />
                      <span className="text-cyan-300 tabular-nums">{fc}</span>
                    </div>
                    <div className="flex items-center gap-2">
                      <div className="h-2.5 rounded bg-indigo-500/80" style={{ width: `${(nc / maxContractCount) * 100}%`, minWidth: nc > 0 ? 4 : 0 }} />
                      <span className="text-indigo-300 tabular-nums">{nc}</span>
                    </div>
                  </div>
                </div>
              );
            })}
            <div className="flex items-center gap-4 text-xs text-slate-400 pt-2">
              <span className="flex items-center gap-1.5"><span className="w-3 h-2.5 rounded bg-cyan-500/80 inline-block" /> Flannery</span>
              <span className="flex items-center gap-1.5"><span className="w-3 h-2.5 rounded bg-indigo-500/80 inline-block" /> Natural 1♥</span>
            </div>
          </div>
        ) : (
          <p className="text-sm text-slate-400">Ingen kontraktfordeling tilgængelig i rapporten.</p>
        )}

        {diagnostics?.topScoreDiffContractPairs && diagnostics.topScoreDiffContractPairs.length > 0 && (
          <div className="pt-4 border-t border-slate-800">
            <h3 className="text-sm font-semibold text-slate-200 mb-3">Hyppigste kontraktpar med forskellig score</h3>
            <div className="grid grid-cols-2 sm:grid-cols-4 gap-2 text-xs">
              {diagnostics.topScoreDiffContractPairs.map((pair) => (
                <div key={`${pair.flannery}-${pair.natural}`} className="rounded-lg border border-slate-800 bg-slate-950/60 px-3 py-2 flex items-center justify-between">
                  <span>
                    <strong className="text-cyan-300">{pair.flannery}</strong>
                    <span className="text-slate-500 mx-1">vs</span>
                    <strong className="text-indigo-300">{pair.natural}</strong>
                  </span>
                  <span className="text-slate-400 tabular-nums">{pair.count}</span>
                </div>
              ))}
            </div>
          </div>
        )}
      </section>

      {/* 7. Methodology */}
      <section className="rounded-2xl border border-slate-800 bg-slate-900/60 p-6 space-y-2 text-sm text-slate-300">
        <h2 className="text-lg font-semibold text-white flex items-center gap-2 mb-2">
          <BookOpen className="w-5 h-5 text-cyan-400" />
          <span>7. Metode &amp; forbehold</span>
        </h2>
        <p>
          Dette afsnit er forklarende metodebeskrivelse — adskilt fra de beregnede resultater ovenfor. Begge strategier får
          præcis de samme spil-ID&apos;er, fire hænder, Syd som giver, ingen i zone og Øst/Vest med <code className="text-slate-200">always-pass</code>.
        </p>
        <p>
          Hvert sæde ser kun sine egne 13 kort og det hidtidige meldeforløb. DDS-beregningen (<code className="text-slate-200">endplay.dds.calc_all_tables</code>)
          køres udelukkende <strong>efter</strong> at alle meldeforløb er afsluttet og kun for slutkontraktens spilfører og trumffarve.
        </p>
        <p className="text-slate-400">
          Forbehold: Resultaterne gælder kun disse specifikke, frosne regelsæt uden modstandernes meldinger, uden slemkonventioner og uden zonevariation.
        </p>
      </section>

      {/* 8. Strategy definitions */}
      <section className="rounded-2xl border border-slate-800 bg-slate-900/60 p-6 grid grid-cols-1 md:grid-cols-2 gap-4 text-sm">
        <div className="md:col-span-2">
          <h2 className="text-lg font-semibold text-white">8. Strategidefinitioner</h2>
        </div>
        <div className="rounded-xl border border-cyan-800/40 bg-cyan-950/10 p-4 space-y-1">
          <div className="font-semibold text-cyan-300">{metadata.strategyA.strategyName}</div>
          <div className="text-xs text-slate-400 font-mono">{metadata.strategyA.strategyId} · v{metadata.strategyA.version}</div>
          <p className="text-slate-300 text-xs pt-1">
            Syd åbner 2♦ (11–15 HP, 4♠, 5♥). Nord svarer 2NT (12+ HP / balanceret 10–11), 3♥/3♠ (10–11 med fit) eller 2♥/2♠/3♣/3♦ (0–9 sign-off).
            4-5-2-2 med 14–15 HP behandles som maksimum.
          </p>
        </div>
        <div className="rounded-xl border border-indigo-800/40 bg-indigo-950/10 p-4 space-y-1">
          <div className="font-semibold text-indigo-300">{metadata.strategyB.strategyName}</div>
          <div className="text-xs text-slate-400 font-mono">{metadata.strategyB.strategyId} · v{metadata.strategyB.version}</div>
          <p className="text-slate-300 text-xs pt-1">
            Syd åbner 1♥. Nord passer på 0–5 HP, bruger samme 6–9 / 10–11 / 12+ HP-grænser som Flannery (1♠, 2♥/3♥/4♥, 1NT/2NT/3NT).
            ØV bruger {metadata.opponentStrategy.strategyId} v{metadata.opponentStrategy.version}.
          </p>
        </div>
      </section>

      {/* 9. Reproducibility metadata */}
      <section className="rounded-2xl border border-slate-800 bg-slate-900/60 p-6">
        <h2 className="text-lg font-semibold text-white flex items-center gap-2 mb-3">
          <ShieldCheck className="w-5 h-5 text-emerald-400" />
          <span>9. Reproducerbarhedsmetadata</span>
        </h2>
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3 text-xs">
          <div className="rounded-lg bg-slate-950/60 border border-slate-800 p-3"><span className="text-slate-400 block">Eksperiment</span><span className="font-mono text-slate-200">{metadata.experimentId} v{metadata.experimentVersion}</span></div>
          <div className="rounded-lg bg-slate-950/60 border border-slate-800 p-3"><span className="text-slate-400 block">RNG-algoritme</span><span className="font-mono text-slate-200">{metadata.rngAlgorithm}</span></div>
          <div className="rounded-lg bg-slate-950/60 border border-slate-800 p-3"><span className="text-slate-400 block">DDS-motor</span><span className="font-mono text-slate-200">{metadata.ddsEngine} {metadata.ddsVersion ?? ''}</span></div>
          <div className="rounded-lg bg-slate-950/60 border border-slate-800 p-3"><span className="text-slate-400 block">Giver / Zone</span><span className="font-mono text-slate-200">{metadata.dealer} / {metadata.vulnerability}</span></div>
          <div className="rounded-lg bg-slate-950/60 border border-slate-800 p-3"><span className="text-slate-400 block">Scoring</span><span className="font-mono text-slate-200">{metadata.scoringMethod}</span></div>
          <div className="rounded-lg bg-slate-950/60 border border-slate-800 p-3 flex items-center gap-2">
            <GitCommit className="w-4 h-4 text-slate-500 shrink-0" />
            <div className="min-w-0">
              <span className="text-slate-400 block">Git commit</span>
              <span className="font-mono text-slate-200 truncate block">{metadata.gitCommit ? metadata.gitCommit.slice(0, 12) : 'N/A'}</span>
            </div>
          </div>
        </div>
      </section>
    </div>
  );
};
