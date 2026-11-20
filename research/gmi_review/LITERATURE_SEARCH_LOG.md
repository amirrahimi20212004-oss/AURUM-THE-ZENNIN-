# Literature and Novelty Search Log (OIMSI and EID-01)

**Method.**
* Tool: `WebSearch`, standard mode, 2026-11-20, from this session.
* Each query was run once. 35 searches in total (13 OIMSI, 22 EID-01); EC-11 combines two GNSS searches.
* Results are search-engine summaries plus URLs. **Full texts were not read** unless stated, so claims must be
  verified against the primary source before use in a preregistration.
* Patent coverage is limited to general web search; no patent-database API was available.
* Earlier repository searches are cited where they exist: `research/two_model/OPTIONS_ORDERFLOW_MECHANISM_RESEARCH.md`
  "Sources", accessed 2026-11-08.

## OIMSI (OB-)

| ID | Query (abridged) | Key sources found | Relevance |
|---|---|---|---|
| OB-1 | IV expected move coverage vs realised; VRP | [CFA Institute: How well does the market predict volatility](https://rpc.cfainstitute.org/blogs/enterprising-investor/2024/how-well-does-the-market-predict-volatility); [Cboe: VIX and S&P correlation (68% framing)](https://www.cboe.com/insights/posts/inside-volatility-trading-breaking-down-the-vix-index-and-its-correlation-to-the-s-p-500-index) | VIX > realised by about 4 vol points on average since 1990; no direct coverage study found |
| OB-2 | Baltussen, Da, Lammers & Martens | [JFE 142 (2021) RePEc](https://econpapers.repec.org/RePEc:eee:jfinec:v:142:y:2021:i:1:p:377-403); [working paper](https://www3.nd.edu/~zda/intramom.pdf) | Negative gamma → intraday momentum |
| OB-3 | Barbon & Buraschi gamma fragility | [abarbon.com](https://abarbon.com/papers/gamma-fragility); [Risk.net gamma zero](https://www.risk.net/investing/7954930/gamma-zero-an-overlooked-signal-of-volatility-is-flashing-red) | Gamma × illiquidity |
| OB-4 | Golez & Jackwerth pinning | [JFE 106 (2012) IDEAS](https://ideas.repec.org/a/eee/jfinec/v106y2012i3p566-585.html); [secondary summary of Elms (2026)](https://harbourfrontquant.substack.com/p/from-pinning-to-amplification-evidence) | Pinning 1992–2009; contested 2016–2025 |
| OB-5 | 0DTE gamma (Dim, Eraker & Vilkov) | [Cboe: Evaluating the market impact of SPX 0DTE](https://www.cboe.com/insights/posts/volatility-insights-evaluating-the-market-impact-of-spx-0-dte-options); [Quantpedia summary](https://quantpedia.com/?p=43821) | 0DTE gamma linked to lower intraday RV; balanced flow |
| OB-6 | Ni, Pearson, Poteshman & White | [RFS 34 (2021) IDEAS](https://ideas.repec.org/a/oup/rfinst/v34y2021i4p1952-1986..html) | Net gamma → volatility |
| OB-7 | GEX limitations, dealer-sign assumption | [Glassnode taker-flow GEX](https://research.glassnode.com/gamma-exposure/); [SpotGamma: what is GEX](https://spotgamma.com/what-is-gex-gamma-exposure/) | Sign convention is an assumption; flow-based alternatives |
| OB-8 | Databento CME statistics / OI timestamps | [Databento statistics schema](https://databento.com/docs/schemas/statistics); [GLBX.MDP3](https://databento.com/docs/datasets/glbx-mdp3) | OI publication timing; `ts_event` / `ts_recv` |
| OB-9 | Straddle expected-move levels as reversal levels | [FlashAlpha ES expected move](https://flashalpha.com/articles/es-futures-expected-move-today) (practitioner) | No rigorous public test found |
| OB-10 | Patent: gamma exposure / dealer hedging levels | None returned (vendor and education pages only) | Patent search inconclusive |
| OB-11 | Vendor methodologies (SpotGamma, SqueezeMetrics, MenthorQ) | [SpotGamma tool comparison](https://spotgamma.com/best-gamma-exposure-tool-comparison/); [MenthorQ key gamma levels](https://menthorq.com/guide/key-gamma-levels/) | Proprietary; history provenance unclear |
| OB-12 | CME OI publication timing | [CME Daily Bulletin](https://www.cmegroup.com/market-data/daily-bulletin.html); [CME settlements](https://cmegroup.com/trading/about-settlements.html) | Preliminary ≈ 00:00 CT, final ≈ 10:00 CT next business day |
| OB-13 | OptionMetrics IvyDB Futures | [OptionMetrics futures](https://optionmetrics.com/futures/) | US futures options from 2005 (fields unverified) |

## EID-01 (EC-)

| ID | H | Query (abridged) | Key sources found |
|---|---|---|---|
| EC-1 | H1 | CIP deviations predict FX | [Du, Tepper & Verdelhan, JF 73(3) 2018](https://econpapers.repec.org/RePEc:bla:jfinan:v:73:y:2018:i:3:p:915-957); [NBER w26009](https://www.nber.org/papers/w26009.pdf) |
| EC-2 | H1 | Basis → FX / equity, funding stress | [Dollar Funding Stress (Essex)](https://repository.essex.ac.uk/43819/1/Dollar_Funding_Stress.pdf); [NY Fed SR 361](https://www.newyorkfed.org/research/staff_reports/sr361.pdf) |
| EC-3 | H2 | FX swap quarter-end dislocations | [Ranaldo (ECB conference paper)](https://ecb.europa.eu/press/conferences/shared/pdf/20241107_money_markets/Ranaldo_paper.pdf); [Norges Bank WP 2020/16](https://www.norges-bank.no/contentassets/9a4b6b31903140e6be7a66ae431697c3/wp_2020_16.pdf); [CME year-end FX swap](https://www.cmegroup.com/education/articles-and-reports/understanding-and-analyzing-year-end-effects-in-the-fx-swap-market.html) |
| EC-4 | H3 | SOFR − EFFR as a stress predictor | [CME: SOFR volatility](https://www.cmegroup.com/articles/2025/is-the-sofr-benchmark-becoming-more-volatile.html); [arXiv 2101.04308](https://arxiv.org/pdf/2101.04308) |
| EC-5 | H4 | Fedwire outage market effects | [Kotidis & Schreft](https://www.clevelandfed.org/-/media/project/clevelandfedtenant/clevelandfedsite/events/financial-stability-conferences/papers/antonis-kotidis-paper.pdf); [FEDS 2007-49](https://www.federalreserve.gov/pubs/feds/2007/200749/index.html) |
| EC-6 | H6 | Intraday payment and settlement timing | [Liberty Street: dueling intraday demands](https://libertystreeteconomics.newyorkfed.org/2024/10/the-dueling-intraday-demands-on-reserves) |
| EC-7 | H5 | USD funding shocks, swap lines, equity futures | [NBER w31901 (swap lines; S&P futures +151 bp)](https://nber.org/system/files/working_papers/w31901/revisions/w31901.rev0.pdf); [IMF WP 2020/113](https://imf.org/-/media/Files/Publications/WP/2020/English/wpiea2020113-print-pdf.ashx) |
| EC-8 | H4 | Treasury fails | [NY Fed EPR fails](https://www.newyorkfed.org/medialibrary/media/research/epr/10v16n2/1010garb.html); [TMPG / FICC fails data](https://www.newyorkfed.org/medialibrary/microsites/tmpg/files/tmpg_ficc_031610.pdf) |
| EC-9 | H7 | Grid frequency / imbalance and markets | [arXiv 2602.09645](https://arxiv.org/html/2602.09645); [J. Energy Markets (Risk.net)](https://www.risk.net/journal-of-energy-markets/7958966/assessing-the-potential-profitability-of-automated-power-market-trading-using-event-signals-sourced-from-grid-frequency-data) |
| EC-10 | H7 | Blackouts and stock returns | [Penn State utilities study](https://pure.psu.edu/en/publications/the-response-of-investors-in-publicly-traded-utilities-to-blackou/); [arXiv 2210.16905](https://arxiv.org/abs/2210.16905v1) |
| EC-11 | H8 | GNSS jamming / spoofing and finance | [Di Criscio, MPRA 129300](https://mpra.ub.uni-muenchen.de/129300/); [NPL trusted time](https://www.npl.co.uk/case-studies/trusted-time-ubs-infrastructure-npltime) |
| EC-12 | H9 | Satellite industrial nowcasting and returns | [Banque de France WP 847](https://www.banque-france.fr/system/files/2023-01/wp847.pdf); [JFQA thermal-infrared nowcasting](https://jfqa.org/wp-content/uploads/2025/06/25293-Nowcasting.pdf); [Port container counts (HSSC)](https://www.nature.com/articles/s41599-023-01891-9.pdf); [ECB WP 3198](https://www.ecb.europa.eu/pub/pdf/scpwps/ecb.wp3198~e3858c52a3.en.pdf) |
| EC-13 | H10 | Baltic Dry Index predictor | [CXO summary of Bakshi, Panayotov & Skoulakis](https://www.cxoadvisory.com/economic-indicators/baltic-dry-index-as-return-predictor) |
| EC-14 | H10 | AIS / PortWatch chokepoints | [BIS WP 1378](https://www.bis.org/publications/working-paper-1378-maritime-chokepoints-and-the-global-economy-evidence-strait-hormuz); [Dallas Fed WP 2638](https://www.dallasfed.org/~/media/documents/research/papers/2026/wp2638.pdf) |
| EC-15 | H8 | GPSJam data availability | [GPSJam FAQ](https://gpsjam.org/faq/); [Bellingcat toolkit](https://bellingcat.gitbook.io/toolkit/more/all-tools/gpsjam); [Flightradar24 map](https://www.flightradar24.com/blog/inside-flightradar24/gps-jamming-map/) |
| EC-16 | H7 | ENTSO-E / ERCOT data | [ENTSO-E FAQ](https://transparency.entsoe.eu/content/static_content/Static%20content/faq/FAQ.html); [ERCOT real-time conditions](https://www.ercot.com/content/cdr/html/real_time_system_conditions.html) |
| EC-17 | H3 | NY Fed publication times | [NY Fed reference-rate information](https://www.newyorkfed.org/markets/reference-rates/additional-information-about-reference-rates) |
| EC-18 | H10 / H1 | Shipping and commodity currencies | [Ready, Roussanov & Ward, JME 85 (2017)](https://econpapers.repec.org/RePEc:eee:moneco:v:85:y:2017:i:c:p:69-86); [BDI and FX, FRL 32 (2020)](https://ideas.repec.org/a/eee/finlet/v32y2020ics1544612318307876.html); [Management Science (2024)](https://pubsonline.informs.org/doi/abs/10.1287/mnsc.2024.07249) |
| EC-19 | H9 / H10 | Patents: AIS or grid data trading signals | [CA patent 2728216](https://brevets-patents.ic.gc.ca/opic-cipo/cpd/eng/patent/2728216/summary.html); [US 12339375 (fabricated maritime signals)](https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/12339375); commercial: [S&P Global AIS Platinum](https://ihsmarkit.com/products/ais-platinum.html), [Wood Mackenzie Trading Analytics](https://www.woodmac.com/industry/trading-analytics/) |
| EC-20 | H6 | CLS settlement and FX returns | [IMF GFSR Oct 2025 ch. 2](https://www.imf.org/-/media/files/publications/gfsr/2025/october/english/ch2.pdf.md) |
| EC-21 | H9 | Macro announcement effects | [Andersen, Bollerslev, Diebold & Vega, AER 2003 (NBER w8959)](https://www.nber.org/papers/w8959); [NBER w11312](https://www.nber.org/papers/w11312.pdf) |
