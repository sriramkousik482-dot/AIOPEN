"""Builds reports/Zippto_Night_Owl_Report.pdf (+ one-page CFO_memo.pdf) from the CSV outputs of the other scripts."""
import pandas as pd, numpy as np, matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.units import mm
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image, PageBreak, KeepTogether

R = "reports/"
bb = pd.read_csv(R + "margin_by_band.csv"); bc = pd.read_csv(R + "margin_by_band_city.csv"); wk = pd.read_csv(R + "exp_weekly.csv")
ex = pd.read_csv(R + "exp_results.csv"); bal = pd.read_csv(R + "exp_balance.csv"); sc = pd.read_csv(R + "scenarios_by_city.csv")
halo = pd.read_csv(R + "bonus_day_halo.csv"); fc = pd.read_csv(R + "bonus_forecast.csv")

# ---------------- charts
plt.rcParams.update({"font.size": 9, "axes.spines.top": False, "axes.spines.right": False})
fig, ax = plt.subplots(figsize=(6.4, 2.6))
order = ["Night (0-4)", "Morning (4-11)", "Afternoon (11-17)", "Evening (17-24)"]; b = bb.set_index("hour_band").loc[order]
ax.bar(order, b.margin_total_po, color=["#c0392b", "#2e8b57", "#2e8b57", "#2e8b57"])
for i, v in enumerate(b.margin_total_po): ax.text(i, v + (3 if v > 0 else -9), f"Rs {v:,.1f}", ha="center")
ax.axhline(0, color="k", lw=.8); ax.set_ylabel("Rs per order"); ax.set_title("Contribution margin per order by hour band (since launch)"); fig.tight_layout(); fig.savefig(R + "fig_margin.png", dpi=200); plt.close()
fig, ax = plt.subplots(figsize=(6.4, 2.8))
ax.plot(wk.week, wk.lift_pct, "o-", color="#2c3e90"); ax.fill_between(wk.week, wk.lift_lo_pct, wk.lift_hi_pct, alpha=.2, color="#2c3e90"); ax.axhline(0, color="k", lw=.8, ls=":")
ax.set_xlabel("Week (9 = launch)"); ax.set_ylabel("Lift in night orders / user (%)"); ax.set_title("Free-delivery lift fades to zero (95% CI)"); fig.tight_layout(); fig.savefig(R + "fig_novelty.png", dpi=200); plt.close()
fig, ax = plt.subplots(figsize=(6.4, 2.6))
s = sc[sc.city != "TOTAL"]; x = np.arange(len(s)); ax.bar(x - .2, s.actual_night_profit / 1e3, .4, label="as-is (free delivery for half)", color="#c0392b")
ax.bar(x + .2, s.scenario_fee_kept_profit / 1e3, .4, label="fee restored for all", color="#2c3e90"); ax.set_xticks(x); ax.set_xticklabels(s.city); ax.axhline(0, color="k", lw=.8)
ax.set_ylabel("Night profit, 8 wks (Rs '000)"); ax.legend(frameon=False); ax.set_title("Night contribution after store cost, by city"); fig.tight_layout(); fig.savefig(R + "fig_city.png", dpi=200); plt.close()

# ---------------- styles
ss = getSampleStyleSheet()
H1 = ParagraphStyle("H1", parent=ss["Heading1"], fontSize=15, spaceAfter=4, textColor=colors.HexColor("#1a1a40"))
H2 = ParagraphStyle("H2", parent=ss["Heading2"], fontSize=11.5, spaceBefore=8, spaceAfter=3, textColor=colors.HexColor("#1a1a40"))
B = ParagraphStyle("B", parent=ss["BodyText"], fontSize=8.8, leading=11.6, spaceAfter=3)
SM = ParagraphStyle("SM", parent=B, fontSize=7.4, leading=9.2)
CODE = ParagraphStyle("CODE", parent=SM, fontName="Courier", fontSize=6.6, leading=8)
def P(t, st=B): return Paragraph(t, st)
def tbl(rows, widths, head=True, fs=7.6):
    data = [[P(str(c), ParagraphStyle("c", parent=SM, fontSize=fs, leading=fs + 1.8, textColor=colors.white if (head and i == 0) else colors.black)) for c in r] for i, r in enumerate(rows)]
    t = Table(data, colWidths=[w * mm for w in widths], repeatRows=1)
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1a1a40")), ("GRID", (0, 0), (-1, -1), .3, colors.grey),
                           ("VALIGN", (0, 0), (-1, -1), "TOP"), ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f2f3f8")]),
                           ("LEFTPADDING", (0, 0), (-1, -1), 3), ("RIGHTPADDING", (0, 0), (-1, -1), 3), ("TOPPADDING", (0, 0), (-1, -1), 2), ("BOTTOMPADDING", (0, 0), (-1, -1), 2)]))
    return t
n = lambda x, d=0: f"{x:,.{d}f}"
E = ex.set_index("metric")

# ---------------- CFO memo (one page)
def memo():
    f = []
    f += [P("MEMO: Zippto Night Owl, the decision", H1), P("<b>To:</b> CFO &nbsp;&nbsp; <b>Cc:</b> Head of Growth &nbsp;&nbsp; <b>Date:</b> 22 Dec 2026 &nbsp;&nbsp; <b>Basis:</b> 316,981 cleaned delivered orders, 16 weeks; night = 00:00-04:00 IST; 8 weeks since launch.", SM)]
    f += [P("Decision", H2), P("<b>1) End free night delivery now</b> (restore the Rs 25 night fee for everyone). <b>2) Keep night service only in Bengaluru</b>, put Mumbai on a 4-week probation, and <b>pause the 8 night stores in Gurugram and Hyderabad</b>. "
          "<b>3) Re-run the test</b> in 4 weeks with a minimum-basket or fee-tier design. Both camps are partly right: the CFO is right that night orders lose money; Growth is right that free delivery raises orders, but the lift is temporary and costs more than it earns.")]
    f += [P("Three pieces of evidence", H2)]
    f += [P(f"<b>A. Night loses money; day does not.</b> Contribution margin is <b>Rs -21.5 per night order vs +Rs 97.2 per day order</b> (29,343 night orders; total night loss Rs 6.32 lakh in 8 weeks). "
            f"A night order earns Rs 48.7 after rider (Rs 58) and packaging (Rs 7), but the Rs 2,300 per store-night staffing cost adds Rs 70 per order. Break-even is about <b>47 orders per store-night; we average 32.7</b> and only 1 of 16 stores clears it. "
            f"Hyderabad (Rs -52) and Gurugram (Rs -51) run ~23 orders per store-night; Bengaluru (Rs -1.8, 45 per store-night) is near break-even.")]
    f += [P(f"<b>B. Free delivery buys a short-lived lift and loses margin on every order.</b> In the randomised test, night orders per assigned user rose <b>+14.9%</b> (0.747 vs 0.650; 95% CI +0.067 to +0.126 orders/user) but "
            f"<b>conversion did not change significantly</b> (+0.35 pp, p=0.38): existing users order more, no new night customers. The lift <b>fades from +36.6% in week 9 to 0.0% in week 16</b> (trend -4.3 pts/week, p=0.002). "
            f"Each free-delivery order earns Rs 24.7 less (the waived fee), so night margin <i>before</i> store cost is <b>Rs 12.5 lower per assigned user</b> (CI -14.2 to -10.8) and total margin per user falls Rs 7.5 (CI -13.8 to -1.2). About 2,000 extra orders cost ~Rs 2.6 lakh.")]
    f += [P(f"<b>C. No daytime habit effect.</b> Night customers (21% of users) order the same number of daytime orders as before launch (change vs others -0.007 per week, 95% CI -0.014 to +0.001), and free delivery did not move day orders (+1.0%, p=0.28). "
            f"By week 16 fee-paying and free users order at the same rate, so restoring the fee should not cost volume.")]
    f += [P("Expected impact", H2), P(f"On the 8-week run-rate, night contribution moves from <b>Rs -6.32 lakh</b> to about <b>+Rs 0.64 lakh</b> (Bengaluru +0.73, Mumbai -0.09) if the fee is restored and only Bengaluru and Mumbai stay open, a swing of about <b>Rs 7.0 lakh per 8 weeks</b>. "
            f"Assumes retained cities keep their control-arm demand and closed stores' orders are lost, not moved.")]
    f += [P("Risks and what could prove this wrong", H2)]
    for t in [
        "&bull; <b>Store-cost allocation drives the verdict.</b> Before store cost night is +Rs 48.7/order, so the real lever is cheaper store-nights (fewer or shared stores), not only demand.",
        "&bull; <b>Only 8 weeks.</b> A slower habit effect may not show yet (the control arm's own night orders crept up 6% over the period, not significant).",
        "&bull; <b>Fee restoration is not tested at scale.</b> Week-16 parity is encouraging, but it compares two groups; it is not a rollback.",
        "&bull; <b>Refunds and service.</b> Night refund rate is 2.72% vs 1.81% day; counting refunds as lost margin, night is Rs -34.4/order. Night on-time is better (80.3% vs 66.6%) but promises are 15 min vs 10.",
        "&bull; <b>Closing stores</b> may hurt brand in those cities; the halo test finds no daytime link, but it is observational.",
        "&bull; <b>Randomisation:</b> a 0.026-SD account-age imbalance between arms (p=0.009) is trivial in size and does not change any result."]:
        f += [P(t, B)]
    return f

# ---------------- main report
def main():
    f = []
    f += [P("Zippto Night Owl: are late-night orders making or losing money?", H1),
          P("Data Analyst (Gen AI) Round 2. Report for M1-M7 (+ bonus). Code: SQL + Python in this repo; every number here is reproduced by <font face='Courier'>make run</font> (see README). All times IST. Rs = Indian rupees.", SM)]
    f += [P("Executive summary", H2),
          P("<b>Night orders lose Rs 21.5 each; day orders earn Rs 97.2.</b> The loss comes from the fixed Rs 2,300 night store cost spread over too few orders (32.7 per store-night vs ~47 to break even), not from the order economics themselves (Rs +48.7 before store cost). "
            "Free delivery raised night orders per user by 14.9%, but the lift decays from 36.6% to 0% across eight weeks and each order loses the Rs 25 fee. It is a novelty effect, not a habit. "
            "<b>Recommendation: restore the night fee, keep night in Bengaluru (Mumbai on probation), pause Gurugram and Hyderabad, and retest.</b> The one-page CFO memo follows the experiment section (also saved as CFO_memo.pdf).")]

    # M1
    f += [P("M1. Data quality: what was wrong, how many rows, what I did", H2)]
    dq = [["Issue", "Rows affected", "Before -> after", "Fix and reasoning"],
          ["Mixed UTC / IST timestamps", "102,224 (30.0%): every <i>legacy_pos</i> row ends in 'Z'", "all 340,249 -> IST", "Verified <i>legacy_pos</i> == 'Z' == UTC (assert). Added +5:30. Reading the raw clock as IST would put 17,710 rows in the wrong night/day bucket, and shift dates (a 02:00 IST order is 20:30 UTC the day before)."],
          ["Duplicate order rows", "3,702 (3,579 orders + 123 refund rows)", "340,249 -> 336,547", "Same order logged by both systems. Only 1,133 are byte-identical; the rest differ by the 5:30 offset, so de-duplicating <i>before</i> the timezone fix would have left 2,569 double counts. After conversion every duplicate is identical on id, customer, store, GMV, status, time, so keep-first is safe."],
          ["Test orders", "900 after de-dup (917 raw; 17 were also duplicates)", "336,547 -> 335,647", "is_test = T-prefix ids = customer C_TEST_QA (all three identical, asserted). Rs 1 GMV."],
          ["Refunds as negative rows", "10,005 rows (10,128 raw)", "335,647 -> 325,642 (moved to a refund column)", "ids end '-R'; each links to exactly one delivered original. Sign flipped and attached as refunded_gmv (Rs 3.37M total). Refund rows are stamped <b>6 hours after</b> the order, so joining on time would move a 02:00 refund into the morning band; I attribute every refund to the original order's hour band."],
          ["City spelling variants", "102,359 rows", "13 spellings -> 4 cities", "trim + lower-case + map: Bangalore/BLR/bengaluru-> Bengaluru; Bombay-> Mumbai; Gurgaon-> Gurugram; Hyd-> Hyderabad. Order city matches store city for 100% of rows."],
          ["Cancelled orders", "8,661", "325,642 -> 316,981", "no delivery, no revenue; excluded (questions.md: delivered only)."],
          ["<b>Final</b>", "23,268 removed in total", "<b>340,249 -> 316,981 delivered orders</b>", "340,249 - 3,702 - 900 - 10,005 - 8,661 = 316,981 (reconciles exactly)."]]
    f += [tbl(dq, [30, 36, 30, 84])]

    # M2
    f += [P("M2. Unit economics (delivered, since 28 Sep 2026)", H2),
          P("<b>Build-up per order:</b> GMV, less discount; net revenue = 22% x (GMV - discount) + delivery fee (cost_sheet.json); less rider cost by IST order hour (Rs 58 at 00-04, 42 at 04-06 and 22-24, 34 otherwise), less Rs 7 packaging, less night store cost. "
            "<b>Night store cost allocation:</b> 16 night-enabled stores x 56 nights x Rs 2,300 = Rs 20.6 lakh, charged in full to night orders (every store-night, including any with no orders; here all 896 store-nights had orders), pooled per city so each city carries only its own stores. "
            "Spreading it per <i>order</i> instead of per <i>store-night</i> would hide the problem: that is how a low-volume night looks cheap.")]
    rows = [["Hour band", "Orders", "GMV/order", "Discount", "Net revenue", "Rider", "Pack.", "Store", "<b>Margin/order</b>", "After refunds*"]]
    for h in order:
        r = bb.set_index("hour_band").loc[h]; rows.append([h, n(r.orders), n(r.gmv_po, 1), n(r.discount_po, 1), n(r.net_revenue_po, 1), n(r.rider_po, 1), n(r.packaging_po, 1), n(r.store_cost_po, 1), f"<b>{n(r.margin_total_po, 2)}</b>", n(r.margin_after_refunds_po, 1)])
    f += [tbl(rows, [26, 14, 17, 15, 18, 14, 12, 14, 22, 20]), P("*Sensitivity: also deducting refunded GMV in full (conservative). The headline definition follows questions.md and excludes refunds from margin.", SM), Image(R + "fig_margin.png", 150 * mm, 61 * mm)]
    rows = [["City (night band)", "Night orders", "Orders / store-night", "Net rev/order", "Store cost/order", "<b>Margin/order</b>", "Day-band margin/order"]]
    for c in ["Bengaluru", "Mumbai", "Gurugram", "Hyderabad"]:
        nb = bc[(bc.city == c) & bc.hour_band.str.startswith("Night")].iloc[0]; d = bc[(bc.city == c) & ~bc.hour_band.str.startswith("Night")]
        rows.append([c, n(nb.orders), n(nb.orders / (4 * 56), 1), n(nb.net_revenue_per_order, 1), n(nb.store_cost_per_order, 1), f"<b>{n(nb.margin_total_per_order, 2)}</b>", n((d.margin_total).sum() / d.orders.sum(), 1)])
    f += [tbl(rows, [30, 20, 28, 24, 26, 26, 30]), Spacer(1, 3),
          P("<b>Answer: night orders are margin-negative (Rs -21.5) in aggregate and in every city.</b> Even before refunds, only Bengaluru is close to break-even. Night orders also have a lower AOV (Rs 475 vs 575) and an extra Rs 24 of rider cost, so they earn Rs 25 less net revenue and cost Rs 24 more to serve.")]

    # M3
    ans = pd.read_csv(R + "answers_table.csv")
    f += [PageBreak(), P("M3. The 12 questions (answers and queries)", H2),
          P("Queries are in <font face='Courier'>sql/queries.sql</font> (DuckDB over the cleaned parquet) and run by <font face='Courier'>src/answers.py</font>; abbreviated here.", SM)]
    f += [tbl([["#", "Question", "Answer", "Query (abridged)"]] + ans.values.tolist(), [7, 40, 62, 71], fs=7)]

    # M4
    f += [PageBreak(), P("M4. Experiment readout: free night delivery vs control", H2),
          P("<b>Design.</b> 42,000 customers, 21,098 free-delivery and 20,902 control, assigned on 28 Sep. Unit = assigned user, intention-to-treat, including users with zero orders; window since launch. Conversion: two-proportion z-test; per-user counts and margin: Welch t-test, 95% CI; per-order metrics (AOV, margin/order): cluster bootstrap over users (2,000 draws), because orders from one user are not independent.")]
    f += [P("<b>Randomisation check.</b> City mix balanced (chi-square p=0.49); pre-launch orders per user 3.408 vs 3.414 (p=0.83, SMD -0.002), pre-launch GMV per user (p=0.53). "
            "Account age at launch is 253.6 vs 256.6 days, p=0.009, but the standardised difference is only -0.026 (1 of 4 tests, no multiplicity adjustment, immaterial size). <b>Conclusion: randomisation holds.</b>")]
    rows = [["Metric (since launch)", "Free", "Control", "Diff", "Lift", "95% CI of diff", "p"]]
    keep = ["Night conversion (% users with >=1 night order)", "Night orders per assigned user (frequency)", "Night orders per ordering user", "Night AOV (GMV per order)", "Night net revenue per order (Rs)",
            "Night margin per order before store cost (Rs)", "Night margin per ASSIGNED user before store cost (Rs)", "GUARDRAIL: day orders per assigned user", "Total margin per assigned user (night+day) before store cost (Rs)"]
    for k in keep:
        r = ex[ex.metric.str.startswith(k[:25])].iloc[0]; rows.append([r.metric, n(r.free, 3), n(r.control, 3), n(r["diff"], 3), f"{r.rel_lift_pct:+.1f}%", f"[{n(r.ci_lo, 3)}, {n(r.ci_hi, 3)}]", "<0.001" if r.p < .001 else n(r.p, 3)])
    f += [tbl(rows, [62, 15, 15, 15, 14, 35, 12])]
    f += [Spacer(1, 3), P("<b>Reading.</b> Free delivery makes existing night users order more (3.47 vs 3.07 orders per ordering user) but does not recruit new ones (conversion +0.35 pp, CI -0.43 to +1.14, p=0.38). AOV is unchanged (+0.2%, p=0.72). "
                          "Because the waived fee is the only change, margin per order falls by Rs 24.7 (-19.5% of net revenue). About 2,000 extra orders (15,754 observed vs ~13,716 control-scaled) bring Rs -2.63 lakh of pre-store margin. <b>Both claims are true: orders go up and money is lost.</b>"),
          Image(R + "fig_novelty.png", 150 * mm, 65 * mm)]
    rows = [["Week", "Free orders/user", "Control orders/user", "Lift", "95% CI", "p"]] + [[int(r.week), n(r.free_orders_per_user, 4), n(r.control_orders_per_user, 4), f"{r.lift_pct:+.1f}%", f"[{r.lift_lo_pct:+.1f}, {r.lift_hi_pct:+.1f}]", "<0.001" if r.p < .001 else n(r.p, 3)] for r in wk.itertuples()]
    f += [tbl(rows, [14, 30, 34, 20, 38, 18]), Spacer(1, 3),
          P("<b>Novelty.</b> The lift falls from +36.6% (week 9) to +7.5% (week 15) to 0.0% (week 16, CI -7.5% to +7.4%). User-clustered regression of weekly orders on treatment x week: interaction -0.0034 orders/user/week (p<0.001); the control arm itself is flat to slightly rising (+0.0005/week, p=0.12). The free group declines, the control does not: a decaying treatment effect, not a general slump. "
            "By city the lift is +10.5% (Hyderabad, p=0.056) to +21.9% (Gurugram), all with the same fade."),
          P("<b>Could this result be wrong?</b> (1) <b>Horizon:</b> eight weeks; a lift could rebound or a habit could emerge later, though week 16 shows parity. (2) <b>Cannibalisation:</b> day orders are flat (+1.0%, p=0.28) so no sign that night steals day demand, but the test cannot see non-experiment channels. "
            "(3) <b>Imbalance:</b> checked; only age at launch differs and trivially. (4) <b>Spillover/interference:</b> store capacity is shared, so a busier free group could slow control users; night on-time is 80% overall, no evidence of strain. (5) <b>Fee is the only treatment</b>, so 'free delivery' and 'cheaper night' are the same lever here, and the result says nothing about other night incentives. "
            "(6) <b>Margin excludes the fixed store cost</b> because it does not vary by arm; store economics are in M2.")]

    # bonus
    f += [P("Bonus. Do night users order more in the day? 4-week forecast", H2),
          P(f"<b>No.</b> The 21.4% of users who ordered at night placed {halo.day_orders_pw_post[1]:.3f} day orders per week after launch, vs {halo.day_orders_pw_pre[1]:.3f} before; other users {halo.day_orders_pw_post[0]:.3f} vs {halo.day_orders_pw_pre[0]:.3f}. Difference-in-differences -0.007 per user-week, CI [-0.014, +0.001], p=0.09. "
            "Night users were already ordinary day users (ratio 1.02 pre, 1.00 post), and the randomised arm shows free delivery did not raise day orders. This is observational, so treat it as 'no evidence of halo', not proof.")]
    fa = fc[fc.scenario.str.startswith("as-is")]; fb = fc[fc.scenario.str.startswith("fee")]
    f += [P("<b>Forecast (night orders per week, weeks 17-20, 80% prediction interval).</b> Linear trend on weeks 11-16 (after the launch spike): as-is ~" + ", ".join(f"{v:,.0f}" for v in fa.forecast) + "; with the fee restored for all (control-arm run-rate scaled to all users) ~" + ", ".join(f"{v:,.0f}" for v in fb.forecast)
            + ". The two scenarios are statistically indistinguishable (intervals +/- ~200 to 300), supporting the claim that restoring the fee will not cut volume. Eight data points per series, so treat as a run-rate, not a precise forecast.")]
    f += [Image(R + "fig_city.png", 150 * mm, 61 * mm), P("City scenario: restoring the fee, Bengaluru turns positive (+Rs 0.73 lakh per 8 weeks), Mumbai is about break-even (-0.09), Gurugram and Hyderabad stay at about -2.1 to -2.2 lakh each even with the fee; their orders per store-night (~21 to 22) are far below the 36-38 needed.", SM)]

    # memo
    f += [PageBreak()] + memo()

    # M7
    f += [PageBreak(), P("M7. AI judgment: where AI helped, how I checked it, where it was wrong", H2),
          P("<b>Tools.</b> Claude (chat) for planning, drafting the pandas/DuckDB/Streamlit code and this report. All code was run on the real data and the outputs read before use.", B),
          P("<b>Where AI helped.</b> (a) Profiling every table quickly and surfacing the traps that decide the answers: legacy_pos == 'Z' == UTC, duplicates that only match after the timezone fix, refund rows stamped 6 hours after the order. (b) Experiment code: cluster bootstrap for per-order metrics, user x week regression. (c) Turning questions.md into reproducible SQL.", B),
          P("<b>How I checked it.</b> Asserts in the code (source_system and 'Z' coincide; test flags identical; every refund maps to exactly one delivered order; every duplicate matches on all key fields after tz conversion; 0 test rows left; order city = store city). Reconciled 340,249 - 3,702 - 900 - 10,005 - 8,661 = 316,981. "
            "Computed night margin in three places (SQL Q6, margin.py, dashboard filtered to weeks 9-16 and night): all Rs -21.5; repeat rate matches too (85.7%). Checked that the experiment's night net revenue gap (Rs 24.7) is about the Rs 25 waived fee. "
            "I also tested the naive alternative: a whole-row drop_duplicates() would have removed only 1,133 of 3,702 duplicates, because copies differ by 5:30 until converted.", B),
          P("<b>Where AI was wrong (specific).</b> "
            "<b>1) It guessed the schema before seeing the data.</b> The first solution sketch used columns that do not exist (<font face='Courier'>tz</font>, <font face='Courier'>total</font>, a timezone flag) and filtered refunds with <font face='Courier'>total &lt; 0</font>. The real data marks UTC only by a trailing 'Z' (aligned with source_system) and refunds by status REFUNDED, negative gmv and an '-R' id suffix. Code written from that sketch would have treated every timestamp as one zone and mis-bucketed night orders. I rewrote the cleaning against the real columns. "
            "<b>2) A naming bug.</b> In the experiment script it named the treatment column <font face='Courier'>T</font>. In pandas <font face='Courier'>df.T</font> is the transpose, so the first run crashed; a quick find-and-replace then missed single-quoted occurrences and a formula string, which failed again. Renamed to <font face='Courier'>treat</font> everywhere and re-ran.", B)]
    return f

def build(path, story):
    SimpleDocTemplate(path, pagesize=A4, leftMargin=16 * mm, rightMargin=16 * mm, topMargin=14 * mm, bottomMargin=14 * mm, title="Zippto Night Owl").build(story)
build(R + "CFO_memo.pdf", memo()); build(R + "Zippto_Night_Owl_Report.pdf", main())
print("built")
