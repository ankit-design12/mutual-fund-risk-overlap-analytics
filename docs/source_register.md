# Source Register — Project 3 (Mutual Fund Risk & Overlap Analytics)

| Fund / Data Series | Primary Source & AMFI / ISIN Code | As-Of / Window | Notes |
|---|---|---|---|
| ICICI Prudential Large Cap Direct Growth | ICICI Pru Statutory Oct 2026 ZIP (`AMFI 120586`, `INF109K016L0`) | Portfolio `2026-10-31`; NAV `2021-12-01`–`2026-12-09` | 86 listed equity ISINs (`95.80%` equity / `4.20%` cash & other) |
| SBI Large Cap Direct Growth | SBI MF Statutory Oct 2026 XLSX (`AMFI 119598`, `INF200K01QX4`) | Portfolio `2026-10-31`; NAV `2021-12-01`–`2026-12-09` | 54 listed equity ISINs (`97.73%` equity / `2.27%` cash & other) |
| Nippon India Large Cap Direct Growth | Nippon India Statutory Oct 2026 Workbook (`AMFI 118632`, `INF204K01XI3`) | Portfolio `2026-10-31`; NAV `2021-12-01`–`2026-12-09` | 68 listed equity ISINs (`97.78%` equity / `2.22%` cash & other) |
| ABSL Large Cap Direct Growth | ABSL MF Statutory Oct 2026 XLS (`AMFI 119528`, `INF209K01YY7`) | Portfolio `2026-10-31`; NAV `2021-12-01`–`2026-12-09` | 70 listed equity ISINs (`98.37%` equity / `1.63%` cash & other) |
| Kotak Large Cap Direct Growth | Kotak MF Statutory Oct 2026 XLSX (`AMFI 120152`, `INF174K01KW6`) | Portfolio `2026-10-31`; NAV `2021-12-01`–`2026-12-09` | 60 listed equity ISINs (`95.30%` equity / `4.70%` cash & other) |
| Daily NAV & Metadata | AMFI (`api.mfapi.in`) & Kuvera (`mf.captnemo.in/kuvera/{ISIN}`) | 1,230 common aligned trading days | 8 dates dropped on benchmark inner join (no forward-fill) |
| Benchmark Proxies & Risk-Free Rate | Yahoo Finance (`^CNX100`, `^NSEI`) & RBI 91D/364D T-Bill (`6.50%`) | `2021-12-01`–`2026-12-09` | Indices are Price Return; NAVs reflect Total Return net of TER |
