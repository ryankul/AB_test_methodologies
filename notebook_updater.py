"""
Appends all missing visualization, calculation, and interactive cells
to bayesian_ab_testing_guide.ipynb.
Run from anywhere; paths are absolute.
"""
import json, pathlib, textwrap

NB_PATH = pathlib.Path(r"C:\Users\erhan\Documents\GitHub\AB_testing_practices\bayesian_ab_testing_guide.ipynb")

# ── helpers ──────────────────────────────────────────────────────────────────
def md(text): return {"id": _uid(), "cell_type": "markdown",
                      "source": [text], "metadata": {}}
def code(text): return {"id": _uid(), "cell_type": "code",
                        "source": [text], "metadata": {},
                        "execution_count": None, "outputs": []}
import random, string
def _uid(): return "".join(random.choices(string.hexdigits[:16], k=8))

# ── new cells ────────────────────────────────────────────────────────────────
new_cells = []

# ─────────────────────────────────────────────────────────────────
# SECTION 0 – imports / global plot style
# ─────────────────────────────────────────────────────────────────
new_cells.append(code(textwrap.dedent("""\
    import matplotlib.pyplot as plt
    import matplotlib.patches as mpatches
    import seaborn as sns
    import numpy as np
    import scipy.stats as stats
    import pandas as pd
    import warnings
    warnings.filterwarnings("ignore")

    # ── global aesthetics ───────────────────────────────────────
    sns.set_theme(style="darkgrid", palette="muted")
    plt.rcParams.update({
        "figure.dpi": 120,
        "axes.titlesize": 13,
        "axes.labelsize": 11,
        "legend.fontsize": 9,
        "figure.facecolor": "#0f1117",
        "axes.facecolor":   "#1a1d27",
        "axes.edgecolor":   "#444",
        "text.color":       "#e0e0e0",
        "axes.labelcolor":  "#e0e0e0",
        "xtick.color":      "#aaa",
        "ytick.color":      "#aaa",
        "grid.color":       "#2a2d3a",
        "legend.facecolor": "#1a1d27",
        "legend.edgecolor": "#444",
    })
    PALETTE = ["#5e81f4", "#ff6b6b", "#ffd166", "#06d6a0", "#a78bfa"]
    print("✅ Plot style configured.")
""")))

# ─────────────────────────────────────────────────────────────────
# SECTION 1 – OLS Regression Baseline
# ─────────────────────────────────────────────────────────────────
new_cells.append(md("""\
---
## 🔵 Section 1 — Frequentist Baseline: OLS Regression

> **ELI5**: You already know this. An A/B test in frequentist land is just OLS
> with a `treatment` dummy column. We run it first so we can compare everything
> Bayesian gives us *on top of* this.
>
> $$y_i = \\beta_0 + \\beta_1 \\cdot \\text{treatment}_i + \\varepsilon_i$$
>
> - $\\beta_1$ = the **treatment effect** (difference in means / conversion rates)
> - p-value: "If there were truly no effect, how likely is this result by chance?"
> - 95% CI: **not** a probability statement about the true value — it is a
>   statement about a *procedure* that covers the true value 95% of the time
>   over infinite repetitions. Bayesian credible intervals fix this.
"""))

new_cells.append(code(textwrap.dedent("""\
    # ── OLS on binary conversion data ─────────────────────────
    print("=" * 65)
    print("FREQUENTIST OLS — BINARY CONVERSION")
    print("=" * 65)
    print(ols_binary.summary())

    print()
    coef = ols_binary.params["treatment"]
    ci   = ols_binary.conf_int().loc["treatment"]
    pval = ols_binary.pvalues["treatment"]
    print(f"Treatment effect (β₁)  : {coef:+.4f}  ({coef*100:+.2f} pp)")
    print(f"95% Confidence Interval: [{ci[0]*100:+.2f}pp, {ci[1]*100:+.2f}pp]")
    print(f"p-value                : {pval:.4f} {'✅ significant @α=0.05' if pval < 0.05 else '❌ not significant @α=0.05'}")
    print()

    # ── OLS on continuous revenue data ─────────────────────────
    print("=" * 65)
    print("FREQUENTIST OLS — CONTINUOUS REVENUE (€)")
    print("=" * 65)
    print(ols_continuous.summary())

    coef_c = ols_continuous.params["treatment"]
    ci_c   = ols_continuous.conf_int().loc["treatment"]
    pval_c = ols_continuous.pvalues["treatment"]
    print(f"Treatment effect (β₁)  : €{coef_c:+.4f} per user")
    print(f"95% Confidence Interval: [€{ci_c[0]:+.4f}, €{ci_c[1]:+.4f}]")
    print(f"p-value                : {pval_c:.4f} {'✅ significant @α=0.05' if pval_c < 0.05 else '❌ not significant @α=0.05'}")
""")))

new_cells.append(code(textwrap.dedent("""\
    # ── Bar chart: mean conversion with 95% CI ────────────────
    fig, axes = plt.subplots(1, 2, figsize=(13, 4.5))
    fig.suptitle("OLS Regression Baseline — What Frequentist Gives You", fontsize=14, y=1.02)

    for ax, df_plot, title, ycol, ylabel in [
        (axes[0], df_binary,    "Binary: Conversion Rate",  "converted", "Conversion Rate"),
        (axes[1], df_continuous,"Continuous: Revenue (€)",  "revenue",   "Mean Revenue (€)"),
    ]:
        groups = df_plot.groupby("treatment")[ycol]
        means  = groups.mean()
        sems   = groups.sem()
        bars   = ax.bar(["Control (A)", "Treatment (B)"], means,
                        color=PALETTE[:2], alpha=0.85, edgecolor="#555", linewidth=1.2)
        ax.errorbar(["Control (A)", "Treatment (B)"], means, yerr=1.96*sems,
                    fmt="none", color="white", capsize=8, linewidth=2)
        ax.set_title(title)
        ax.set_ylabel(ylabel)
        for bar, m in zip(bars, means):
            ax.text(bar.get_x() + bar.get_width()/2, m*0.5,
                    f"{m:.3f}", ha="center", va="center", color="white", fontweight="bold")

    plt.tight_layout()
    plt.savefig("ols_baseline.png", bbox_inches="tight", dpi=130)
    plt.show()
    print("\\n⚠️  Note: Frequentist CI ≠ P(true value in interval). That's what Bayesian fixes.")
""")))

# ─────────────────────────────────────────────────────────────────
# SECTION 2 – Beta Distribution & Priors
# ─────────────────────────────────────────────────────────────────
new_cells.append(md("""\
---
## 🟣 Section 2 — The Beta Distribution: Your Belief Jar

> **ELI5 – The Jar of Marbles**  
> Imagine a jar of marbles. Some are 🔴 red (conversions), others 🔵 blue (no conversion).
> You can't see inside the jar — you can only draw marbles and observe.
>
> The **Beta distribution** is a mathematical model for your *belief* about the
> fraction of red marbles. Its two parameters are:
>
> | Parameter | Meaning | Intuition |
> |-----------|---------|-----------|
> | **α** (alpha) | Virtual red marbles you've already "seen" | Prior conversions |
> | **β** (beta)  | Virtual blue marbles you've already "seen" | Prior non-conversions |
>
> - Mean = α / (α + β)  → your best guess for the conversion rate
> - Weight = α + β → how **confident** you are (more = taller, narrower curve)
>
> Three common prior choices:
>
> | Prior | α | β | Mean | Weight | Use case |
> |-------|---|---|------|--------|----------|
> | Uniform | 1 | 1 | 50% | 2 | "No idea" |
> | Weak informative | 10 | 90 | 10% | 100 | "I think ~10%" |
> | Strong informative | 100 | 900 | 10% | 1000 | "Very sure it's ~10%" |
"""))

new_cells.append(code(textwrap.dedent("""\
    # ── Step-by-step parameter table ──────────────────────────
    priors_table = [
        ("Uniform (no idea)", 1,   1,   "Anything is possible"),
        ("Weak (think ~10%)", 10,  90,  "Like having seen 100 users"),
        ("Strong (~10% sure)",100, 900, "Like having seen 1,000 users"),
        ("Wrong! (think ~50%)", 5,  5,  "Deliberately wrong prior"),
    ]
    print(f"{'Prior':<25} {'α':>5} {'β':>5} {'Mean':>7} {'Weight':>8}  Interpretation")
    print("-" * 75)
    for name, a, b, note in priors_table:
        mean   = a / (a + b)
        weight = a + b
        print(f"{name:<25} {a:>5} {b:>5} {mean:>6.1%} {weight:>8}  {note}")

    # ── Plot: overlaid Beta PDFs ───────────────────────────────
    x = np.linspace(0.001, 0.40, 500)
    fig, ax = plt.subplots(figsize=(11, 5))
    ax.set_title("Beta Distributions — How Prior Confidence Changes the Shape")

    for (name, a, b, _), col in zip(priors_table, PALETTE):
        pdf = stats.beta.pdf(x, a, b)
        ax.plot(x, pdf, label=f"{name}  Beta({a},{b})  mean={a/(a+b):.0%}", color=col, lw=2)
        ax.fill_between(x, pdf, alpha=0.08, color=col)

    ax.set_xlabel("Possible Conversion Rate (p)")
    ax.set_ylabel("Probability Density")
    ax.legend()
    plt.tight_layout()
    plt.savefig("beta_priors.png", bbox_inches="tight", dpi=130)
    plt.show()
    print("👆 Notice: more confidence (higher weight) → taller, narrower peak.")
""")))

# ─────────────────────────────────────────────────────────────────
# SECTION 3 – Prior → Posterior update
# ─────────────────────────────────────────────────────────────────
new_cells.append(md("""\
---
## 🟢 Section 3 — The Bayesian Update: Prior + Data = Posterior

> **The conjugate update rule** (just addition!):
>
> $$\\alpha_{\\text{post}} = \\alpha_{\\text{prior}} + S$$
> $$\\beta_{\\text{post}} = \\beta_{\\text{prior}} + F$$
>
> Where $S$ = observed conversions, $F$ = observed failures.
>
> The posterior mean gets **pulled** toward the data, weighted by how many
> observations you have relative to your prior weight.
"""))

new_cells.append(code(textwrap.dedent("""\
    # ── Concrete step-by-step calculation ─────────────────────
    prior_a, prior_b = 10, 90
    S, N = 120, 1000          # 120 conversions out of 1000 users
    F = N - S

    post_a, post_b = prior_a + S, prior_b + F

    prior_mean = prior_a / (prior_a + prior_b)
    obs_rate   = S / N
    post_mean  = post_a / (post_a + post_b)

    print("📐 STEP-BY-STEP BAYESIAN UPDATE")
    print("=" * 55)
    print(f"Prior        : Beta({prior_a}, {prior_b})  → mean = {prior_mean:.1%}, weight = {prior_a+prior_b}")
    print(f"Data observed: {S} conversions out of {N} users  → obs. rate = {obs_rate:.1%}")
    print()
    print(f"Update rule:")
    print(f"  α_post = {prior_a} + {S}   = {post_a}")
    print(f"  β_post = {prior_b} + {F}  = {post_b}")
    print()
    print(f"Posterior    : Beta({post_a}, {post_b})")
    print(f"  → mean     = {post_a}/({post_a}+{post_b}) = {post_mean:.4%}")
    print(f"  → weight   = {post_a + post_b}  (prior's influence: {(prior_a+prior_b)/(post_a+post_b):.1%})")
    print()
    print(f"📌 The posterior mean ({post_mean:.2%}) sits between the")
    print(f"   prior mean ({prior_mean:.2%}) and the observed rate ({obs_rate:.2%}).")
    print(f"   The data had {N} observations vs prior weight of {prior_a+prior_b} → data dominates.")

    # ── Plot: Prior → Likelihood → Posterior ──────────────────
    x = np.linspace(0.01, 0.30, 600)
    fig, ax = plt.subplots(figsize=(11, 5))
    ax.set_title("Bayesian Update: Prior → Likelihood → Posterior")

    prior_pdf   = stats.beta.pdf(x, prior_a, prior_b)
    post_pdf    = stats.beta.pdf(x, post_a, post_b)
    # Scaled likelihood (Binomial, expressed as Beta-like for display)
    lik_pdf     = stats.beta.pdf(x, S + 1, F + 1)
    lik_pdf     = lik_pdf / lik_pdf.max() * post_pdf.max()   # scale for visibility

    ax.plot(x, prior_pdf, "--", label=f"Prior Beta({prior_a},{prior_b})",  color=PALETTE[0], lw=2)
    ax.plot(x, lik_pdf,   ":",  label=f"Scaled Likelihood (obs. {obs_rate:.0%})", color=PALETTE[2], lw=2)
    ax.plot(x, post_pdf,        label=f"Posterior Beta({post_a},{post_b})", color=PALETTE[1], lw=2.5)
    ax.fill_between(x, post_pdf, alpha=0.15, color=PALETTE[1])

    for val, label, col in [(prior_mean, "Prior mean", PALETTE[0]),
                             (obs_rate,   "Obs. rate",  PALETTE[2]),
                             (post_mean,  "Post. mean", PALETTE[1])]:
        ax.axvline(val, color=col, linestyle="--", alpha=0.7)
        ax.text(val, ax.get_ylim()[1]*0.85, f"  {val:.1%}", color=col, fontsize=9)

    ax.set_xlabel("Conversion Rate (p)")
    ax.set_ylabel("Probability Density")
    ax.legend()
    plt.tight_layout()
    plt.savefig("bayesian_update.png", bbox_inches="tight", dpi=130)
    plt.show()
""")))

# ─────────────────────────────────────────────────────────────────
# SECTION 4 – Credible vs Confidence Intervals
# ─────────────────────────────────────────────────────────────────
new_cells.append(md("""\
---
## 🔴 Section 4 — Credible Interval vs Confidence Interval

> **The single most confusing frequentist → Bayesian translation.**
>
> | | Frequentist 95% CI | Bayesian 95% Credible Interval |
> |--|----|----|
> | Says | "95% of CIs built this way will contain the true value" | "There is a 95% **probability** the true value is in this range" |
> | Intuitive? | ❌ — talks about hypothetical repetitions | ✅ — direct probability statement |
> | Depends on prior? | ❌ | ✅ — but washes out with enough data |
>
> With large samples and weak priors, the two intervals are nearly numerically
> identical — only the **interpretation** differs.
"""))

new_cells.append(code(textwrap.dedent("""\
    # ── Side-by-side computation ───────────────────────────────
    alpha_post = post_a
    beta_post  = post_b

    # Frequentist 95% CI via normal approximation
    p_hat  = S / N
    se     = np.sqrt(p_hat * (1 - p_hat) / N)
    freq_lo, freq_hi = p_hat - 1.96 * se, p_hat + 1.96 * se

    # Bayesian 95% credible interval
    cred_lo, cred_hi = stats.beta.ppf([0.025, 0.975], alpha_post, beta_post)

    print("📊 INTERVAL COMPARISON (same experiment)")
    print("=" * 58)
    print(f"{'Method':<30} {'Lower':>8} {'Upper':>8}  Width")
    print("-" * 58)
    print(f"{'Frequentist 95% CI':<30} {freq_lo:>8.4f} {freq_hi:>8.4f}  {freq_hi-freq_lo:.4f}")
    print(f"{'Bayesian 95% Credible':<30} {cred_lo:>8.4f} {cred_hi:>8.4f}  {cred_hi-cred_lo:.4f}")
    print()
    print("✅ Nearly identical numbers — the interpretation is what changes.")
    print("   Bayesian: 'There is a 95% chance the true rate is in this range.'")
    print("   Frequentist: 'If we ran this 100 times, ~95 CIs would cover the truth.'")

    # ── Plot ───────────────────────────────────────────────────
    x = np.linspace(0.05, 0.22, 500)
    fig, ax = plt.subplots(figsize=(11, 4.5))
    ax.set_title("Bayesian Posterior with 95% Credible Interval vs Frequentist 95% CI")

    pdf = stats.beta.pdf(x, alpha_post, beta_post)
    ax.plot(x, pdf, color=PALETTE[1], lw=2.5, label=f"Posterior Beta({alpha_post},{beta_post})")
    mask = (x >= cred_lo) & (x <= cred_hi)
    ax.fill_between(x, pdf, where=mask, alpha=0.35, color=PALETTE[1], label="95% Bayesian Credible Interval")

    # Frequentist CI as a horizontal bar below
    ax.annotate("", xy=(freq_hi, -0.5), xytext=(freq_lo, -0.5),
                arrowprops=dict(arrowstyle="<->", color=PALETTE[0], lw=2))
    ax.text((freq_lo+freq_hi)/2, -1.2, "Frequentist 95% CI",
            ha="center", color=PALETTE[0], fontsize=9)

    ax.axvline(post_mean, color="white", linestyle="--", alpha=0.6)
    ax.text(post_mean, pdf.max()*0.6, f"  Post. mean\n  {post_mean:.2%}", color="white", fontsize=9)
    ax.set_xlabel("Conversion Rate")
    ax.set_ylabel("Density")
    ax.set_ylim(-3)
    ax.legend()
    plt.tight_layout()
    plt.savefig("credible_vs_confidence.png", bbox_inches="tight", dpi=130)
    plt.show()
""")))

# ─────────────────────────────────────────────────────────────────
# SECTION 5 – Prior Sensitivity
# ─────────────────────────────────────────────────────────────────
new_cells.append(md("""\
---
## 🟡 Section 5 — Prior Sensitivity: Does the Prior Even Matter?

> **Common objection**: "Bayesian is subjective because you pick a prior."
>
> Let's test empirically how much the prior actually matters. Spoiler: with
> enough data, even a **deliberately wrong** prior gets overwhelmed.
"""))

new_cells.append(code(textwrap.dedent("""\
    # ── Four priors, same data ─────────────────────────────────
    test_priors = [
        ("Uniform Beta(1,1)",      1,   1),
        ("Weak Beta(10,90)",       10,  90),
        ("Moderate Beta(50,450)",  50,  450),
        ("WRONG! Beta(5,5)",       5,   5),
    ]
    S_sens, N_sens = 120, 1000
    F_sens = N_sens - S_sens

    print(f"Observed data: {S_sens}/{N_sens} = {S_sens/N_sens:.1%} conversion rate")
    print()
    print(f"{'Prior':<28} {'α_post':>7} {'β_post':>7} {'Post. Mean':>11} {'95% CI'}")
    print("-" * 72)

    x = np.linspace(0.05, 0.22, 600)
    fig, ax = plt.subplots(figsize=(11, 5))
    ax.set_title("Prior Sensitivity — All Priors Converge to the Same Posterior With Enough Data")
    ax.axvline(S_sens/N_sens, color="white", linestyle=":", alpha=0.5, label="Observed rate 12.0%")

    for (name, ap, bp), col in zip(test_priors, PALETTE):
        a_p = ap + S_sens
        b_p = bp + F_sens
        mean_p = a_p / (a_p + b_p)
        lo, hi = stats.beta.ppf([0.025, 0.975], a_p, b_p)
        print(f"{name:<28} {a_p:>7} {b_p:>7} {mean_p:>11.4%} [{lo:.3f}, {hi:.3f}]")
        pdf = stats.beta.pdf(x, a_p, b_p)
        ax.plot(x, pdf, label=f"{name}", color=col, lw=2)
        ax.fill_between(x, pdf, alpha=0.06, color=col)

    ax.set_xlabel("Conversion Rate (p)")
    ax.set_ylabel("Density")
    ax.legend(fontsize=8)
    plt.tight_layout()
    plt.savefig("prior_sensitivity.png", bbox_inches="tight", dpi=130)
    plt.show()
    print("\\n📌 Even the WRONG prior (Beta(5,5) → 50% mean) converges near the correct posterior.")
    print("   Key insight: prior dominates when data is scarce, data dominates when N is large.")
""")))

# ─────────────────────────────────────────────────────────────────
# SECTION 6 – Monte Carlo explanation + convergence funnel
# ─────────────────────────────────────────────────────────────────
new_cells.append(md("""\
---
## 🔵 Section 6 — Monte Carlo Simulation: Why & How

> **ELI5**: Monte Carlo is *guessing a lot and counting*.
>
> To find P(B > A), we could solve a hard integral — or we can just draw
> 100,000 random samples from both posteriors and count how often B > A.
>
> | | Pros | Cons |
> |--|------|------|
> | ✅ | Works for **any** distribution | Approximate (not exact) |
> | ✅ | Easy to code: `np.random` + counting | Need to choose N draws |
> | ✅ | Scales to 3+ variants trivially | Slow for extreme precision |
> | ✅ | Gives the full outcome distribution | Random seed → tiny run-to-run variance |
>
> **How many draws?** Precision scales as $\\frac{1}{\\sqrt{N}}$:
>
> | N draws | SE of P2BB estimate | Example 95% range (true P2BB=91%) |
> |---------|---------------------|-----------------------------------|
> | 1,000 | 0.9% | 89.2% – 92.8% |
> | 10,000 | 0.3% | 90.4% – 91.6% |
> | 100,000 | 0.09% | 90.82% – 91.18% |
> | 1,000,000 | 0.03% | 90.94% – 91.06% |
>
> **Sweet spot: 50K–100K draws** — stable to 2 decimal places in milliseconds.
"""))

new_cells.append(code(textwrap.dedent("""\
    # ── Convergence funnel ────────────────────────────────────
    np.random.seed(7)
    A_POST = (alpha_A_bin, beta_A_bin)
    B_POST = (alpha_B_bin, beta_B_bin)

    # Analytical P2BB via scipy (ground truth)
    import scipy.integrate as integrate
    p2bb_true, _ = integrate.quad(
        lambda x: stats.beta.pdf(x, *B_POST) * stats.beta.cdf(x, *A_POST), 0, 1)

    N_values = [100, 500, 1_000, 5_000, 10_000, 50_000, 100_000, 500_000]
    n_reps   = 25
    records  = []
    for n in N_values:
        estimates = []
        for _ in range(n_reps):
            sA = np.random.beta(*A_POST, n)
            sB = np.random.beta(*B_POST, n)
            estimates.append(np.mean(sB > sA))
        records.append({"n": n, "mean": np.mean(estimates),
                        "lo":  np.percentile(estimates, 5),
                        "hi":  np.percentile(estimates, 95)})

    fig, ax = plt.subplots(figsize=(11, 5))
    ax.set_title("Monte Carlo Convergence Funnel — P2BB Estimate vs Number of Draws")
    ns  = [r["n"]   for r in records]
    lo  = [r["lo"]  for r in records]
    hi  = [r["hi"]  for r in records]
    mn  = [r["mean"] for r in records]
    ax.fill_between(ns, lo, hi, alpha=0.25, color=PALETTE[0], label="5th–95th pct range (25 reps)")
    ax.plot(ns, mn, "o-", color=PALETTE[0], lw=2, label="Mean estimate")
    ax.axhline(p2bb_true, color=PALETTE[2], linestyle="--", lw=2, label=f"Analytical truth ({p2bb_true:.4f})")
    ax.set_xscale("log")
    ax.set_xlabel("Number of Monte Carlo Draws (log scale)")
    ax.set_ylabel("P2BB Estimate")
    ax.legend()
    plt.tight_layout()
    plt.savefig("mc_convergence.png", bbox_inches="tight", dpi=130)
    plt.show()
    print(f"Analytical P2BB (scipy): {p2bb_true:.6f}")
    print(f"MC P2BB @100k draws:     {p2bb_binary_mc:.6f}")
    print(f"Difference:              {abs(p2bb_true - p2bb_binary_mc):.6f}")
""")))

# ─────────────────────────────────────────────────────────────────
# SECTION 7 – P2BB & Expected Loss step-by-step + first-10-draws table
# ─────────────────────────────────────────────────────────────────
new_cells.append(md("""\
---
## 🟢 Section 7 — P2BB & Expected Loss: Step-by-Step

> **P2BB** (Probability to be Best) = fraction of MC draws where B > A.
>
> **Expected Loss** = if you pick B and you're wrong, how much do you lose on average?
>
> $$\\mathbb{E}[\\text{Loss}_{\\text{pick B}}] = \\frac{1}{N}\\sum_{i=1}^{N}\\max(0, p_A^{(i)} - p_B^{(i)})$$
>
> For each draw where A was actually higher, you "lose" that gap. For draws
> where B wins, you lose nothing. Average those losses → Expected Loss.
>
> **Why Expected Loss beats P2BB as a stopping rule:**  
> A variant can have 91% P2BB but only 0.001pp Expected Loss → trivially safe to ship.  
> Another can have 91% P2BB but 0.5pp Expected Loss → maybe too risky. P2BB alone misses this.
"""))

new_cells.append(code(textwrap.dedent("""\
    # ── First-10-draws table ───────────────────────────────────
    np.random.seed(42)
    N_DRAWS = 100_000
    sA = np.random.beta(alpha_A_bin, beta_A_bin, N_DRAWS)
    sB = np.random.beta(alpha_B_bin, beta_B_bin, N_DRAWS)

    print("🎲 FIRST 10 MONTE CARLO DRAWS")
    print(f"{'Draw':>5} {'p_A':>10} {'p_B':>10} {'B wins?':>9} {'Loss(pick B)':>14} {'Loss(pick A)':>14}")
    print("-" * 70)
    for i in range(10):
        b_wins    = "✅" if sB[i] > sA[i] else "❌"
        loss_b    = max(0, sA[i] - sB[i])
        loss_a    = max(0, sB[i] - sA[i])
        print(f"{i+1:>5} {sA[i]:>10.6f} {sB[i]:>10.6f} {b_wins:>9} {loss_b:>14.6f} {loss_a:>14.6f}")

    print("  ...")
    print()

    p2bb       = float(np.mean(sB > sA))
    loss_pick_b= float(np.mean(np.maximum(sA - sB, 0)))
    loss_pick_a= float(np.mean(np.maximum(sB - sA, 0)))

    print(f"Results over {N_DRAWS:,} draws:")
    print(f"  P2BB (B is better)         : {p2bb:.4%}")
    print(f"  Expected Loss if we pick B : {loss_pick_b:.6f} ({loss_pick_b*100:.4f} pp)")
    print(f"  Expected Loss if we pick A : {loss_pick_a:.6f} ({loss_pick_a*100:.4f} pp)")

    THRESHOLD = 0.001   # 0.1 percentage point risk tolerance
    decision  = "✅ SHIP B — Expected Loss below threshold" if loss_pick_b < THRESHOLD else "⏳ Keep running — risk too high"
    print()
    print(f"  Risk threshold             : {THRESHOLD} ({THRESHOLD*100:.1f} pp)")
    print(f"  Decision                   : {decision}")
""")))

new_cells.append(code(textwrap.dedent("""\
    # ── Plot: posterior overlap + P2BB visualization ──────────
    x = np.linspace(0.02, 0.25, 600)
    fig, axes = plt.subplots(1, 2, figsize=(14, 5))

    # Left: posteriors overlaid
    ax = axes[0]
    ax.set_title("Posterior Distributions: A vs B")
    pA = stats.beta.pdf(x, alpha_A_bin, beta_A_bin)
    pB = stats.beta.pdf(x, alpha_B_bin, beta_B_bin)
    ax.plot(x, pA, color=PALETTE[0], lw=2, label=f"Control A  mean={alpha_A_bin/(alpha_A_bin+beta_A_bin):.2%}")
    ax.plot(x, pB, color=PALETTE[1], lw=2, label=f"Treatment B  mean={alpha_B_bin/(alpha_B_bin+beta_B_bin):.2%}")
    ax.fill_between(x, np.minimum(pA, pB), alpha=0.25, color="#aaa", label=f"Overlap (uncertainty)")
    ax.fill_between(x, pB, alpha=0.12, color=PALETTE[1])
    ax.set_xlabel("Conversion Rate")
    ax.set_ylabel("Density")
    ax.legend(fontsize=8)

    # Right: lift distribution
    ax2 = axes[1]
    ax2.set_title(f"Lift Distribution (B − A)\nP2BB = {p2bb:.2%}  |  E[Loss|pick B] = {loss_pick_b:.5f}")
    lift = sB - sA
    ax2.hist(lift, bins=100, density=True, color=PALETTE[1], alpha=0.7, edgecolor="none")
    ax2.axvline(0, color="white", linestyle="--", lw=1.5, label="No difference")
    ax2.axvline(lift.mean(), color=PALETTE[2], linestyle="--", lw=1.5,
                label=f"Mean lift {lift.mean():.4f}")
    neg = lift[lift < 0]
    if len(neg):
        ax2.hist(neg, bins=50, density=True, color=PALETTE[0], alpha=0.5, edgecolor="none",
                 label=f"B worse ({(lift<0).mean():.1%})")
    ax2.set_xlabel("Lift (p_B − p_A)")
    ax2.set_ylabel("Density")
    ax2.legend(fontsize=8)
    plt.tight_layout()
    plt.savefig("p2bb_expected_loss.png", bbox_inches="tight", dpi=130)
    plt.show()
""")))

# ─────────────────────────────────────────────────────────────────
# SECTION 8 – Sequential updating (14 days)
# ─────────────────────────────────────────────────────────────────
new_cells.append(md("""\
---
## 🟠 Section 8 — Sequential Updating: The Peeking Advantage in Code

> Bayesian metrics are **valid at every point in time** — you can peek every day
> without inflating your Type I error rate. The plot below shows exactly how
> the posterior, P2BB, Expected Loss, and the frequentist p-value evolve
> day-by-day over a 14-day simulated experiment.
"""))

new_cells.append(code(textwrap.dedent("""\
    # ── Simulate 14-day experiment ────────────────────────────
    np.random.seed(99)
    TRUE_CR_A, TRUE_CR_B = 0.10, 0.125
    USERS_PER_DAY = 500

    timeline, daily_pvals = [], []
    cum_sA, cum_tA, cum_sB, cum_tB = 0, 0, 0, 0

    print(f"{'Day':>4} {'CumUsersA':>10} {'CumConvA':>9} {'CumUsersB':>10} {'CumConvB':>9} "
          f"{'PostMeanA':>10} {'PostMeanB':>10} {'P2BB':>8} {'E[Loss]':>10} {'p-val':>8}")
    print("-" * 105)

    hist = []
    for day in range(1, 15):
        daily_sA = int(np.random.binomial(USERS_PER_DAY, TRUE_CR_A))
        daily_sB = int(np.random.binomial(USERS_PER_DAY, TRUE_CR_B))
        cum_sA += daily_sA; cum_tA += USERS_PER_DAY
        cum_sB += daily_sB; cum_tB += USERS_PER_DAY

        aA, bA = 1 + cum_sA, 1 + (cum_tA - cum_sA)
        aB, bB = 1 + cum_sB, 1 + (cum_tB - cum_sB)
        postA_mean = aA / (aA + bA)
        postB_mean = aB / (aB + bB)

        p2bb_d, _ = integrate.quad(
            lambda x: stats.beta.pdf(x, aB, bB) * stats.beta.cdf(x, aA, bA), 0, 1)
        el_d = float(np.mean(np.maximum(
            np.random.beta(aA, bA, 30_000) - np.random.beta(aB, bB, 30_000), 0)))

        # Frequentist p-value (two-proportion z-test)
        from statsmodels.stats.proportion import proportions_ztest
        count  = np.array([cum_sA, cum_sB])
        nobs   = np.array([cum_tA, cum_tB])
        _, pval = proportions_ztest(count, nobs)

        hist.append(dict(day=day, postA=postA_mean, postB=postB_mean,
                         p2bb=p2bb_d, el=el_d, pval=pval,
                         aA=aA, bA=bA, aB=aB, bB=bB))
        print(f"{day:>4} {cum_tA:>10} {cum_sA:>9} {cum_tB:>10} {cum_sB:>9} "
              f"{postA_mean:>10.4%} {postB_mean:>10.4%} {p2bb_d:>8.4%} {el_d:>10.6f} {pval:>8.4f}")
""")))

new_cells.append(code(textwrap.dedent("""\
    # ── 4-panel evolution plot ────────────────────────────────
    days   = [h["day"]  for h in hist]
    p2bbs  = [h["p2bb"] for h in hist]
    els    = [h["el"]   for h in hist]
    pvals  = [h["pval"] for h in hist]
    pAs    = [h["postA"] for h in hist]
    pBs    = [h["postB"] for h in hist]
    loA    = [stats.beta.ppf(0.025, h["aA"], h["bA"]) for h in hist]
    hiA    = [stats.beta.ppf(0.975, h["aA"], h["bA"]) for h in hist]
    loB    = [stats.beta.ppf(0.025, h["aB"], h["bB"]) for h in hist]
    hiB    = [stats.beta.ppf(0.975, h["aB"], h["bB"]) for h in hist]

    fig, axes = plt.subplots(4, 1, figsize=(12, 14), sharex=True)
    fig.suptitle("14-Day Sequential Experiment: Bayesian Updates + Frequentist p-value", fontsize=13)

    # Panel 1: Posterior means + credible bands
    ax = axes[0]
    ax.plot(days, pAs, color=PALETTE[0], lw=2, label="Control A posterior mean")
    ax.fill_between(days, loA, hiA, alpha=0.15, color=PALETTE[0])
    ax.plot(days, pBs, color=PALETTE[1], lw=2, label="Treatment B posterior mean")
    ax.fill_between(days, loB, hiB, alpha=0.15, color=PALETTE[1])
    ax.axhline(TRUE_CR_A, color=PALETTE[0], linestyle=":", alpha=0.5)
    ax.axhline(TRUE_CR_B, color=PALETTE[1], linestyle=":", alpha=0.5)
    ax.set_ylabel("Posterior Mean CR")
    ax.legend(fontsize=8)

    # Panel 2: P2BB
    ax = axes[1]
    ax.plot(days, p2bbs, color=PALETTE[2], lw=2, marker="o")
    ax.axhline(0.95, color="white", linestyle="--", alpha=0.5, label="95% threshold")
    ax.set_ylabel("P2BB (B is better)")
    ax.set_ylim(0, 1.05)
    ax.legend(fontsize=8)

    # Panel 3: Expected Loss
    ax = axes[2]
    ax.plot(days, els, color=PALETTE[3], lw=2, marker="o")
    ax.axhline(0.001, color="white", linestyle="--", alpha=0.5, label="Risk threshold 0.1pp")
    ax.set_ylabel("Expected Loss (if pick B)")
    ax.legend(fontsize=8)

    # Panel 4: Frequentist p-value
    ax = axes[3]
    ax.plot(days, pvals, color=PALETTE[4], lw=2, marker="o")
    ax.axhline(0.05, color="white", linestyle="--", alpha=0.5, label="α = 0.05")
    ax.set_ylabel("Frequentist p-value")
    ax.set_xlabel("Day of Experiment")
    ax.legend(fontsize=8)

    plt.tight_layout()
    plt.savefig("sequential_updating.png", bbox_inches="tight", dpi=130)
    plt.show()

    print("\\n📌 Notice: p-value bounces around wildly early on.")
    print("   Bayesian metrics (P2BB, E[Loss]) move smoothly and are valid every day.")
""")))

# ─────────────────────────────────────────────────────────────────
# SECTION 9 – ROPE
# ─────────────────────────────────────────────────────────────────
new_cells.append(md("""\
---
## 🟣 Section 9 — ROPE: Region of Practical Equivalence

> **"Is B meaningfully better, or is the difference too small to care about?"**
>
> Define a ROPE = [-δ, +δ] where δ is the **minimum effect size worth shipping**.
> Any lift inside the ROPE is practically equivalent to zero.
>
> | Lift zone | Interpretation | Action |
> |-----------|---------------|--------|
> | > +δ | B is **meaningfully better** | Ship B |
> | [-δ, +δ] | **Practically equivalent** | Keep control |
> | < -δ | B is **meaningfully worse** | Revert |
"""))

new_cells.append(code(textwrap.dedent("""\
    # ── ROPE calculation ──────────────────────────────────────
    ROPE_DELTA = 0.005   # 0.5 percentage point — practical significance threshold

    np.random.seed(42)
    N_MC = 100_000
    sA_r = np.random.beta(alpha_A_bin, beta_A_bin, N_MC)
    sB_r = np.random.beta(alpha_B_bin, beta_B_bin, N_MC)
    lift_r = sB_r - sA_r

    p_better = float(np.mean(lift_r >  ROPE_DELTA))
    p_equiv  = float(np.mean((lift_r >= -ROPE_DELTA) & (lift_r <= ROPE_DELTA)))
    p_worse  = float(np.mean(lift_r < -ROPE_DELTA))

    print(f"ROPE threshold (δ): ±{ROPE_DELTA} ({ROPE_DELTA*100:.1f} pp)")
    print()
    print(f"  P(B meaningfully better)   : {p_better:.2%}  → lift > +δ")
    print(f"  P(practically equivalent)  : {p_equiv:.2%}  → |lift| ≤ δ")
    print(f"  P(B meaningfully worse)    : {p_worse:.2%}  → lift < -δ")
    print()
    if p_better > 0.80:
        decision = "✅ SHIP B — high probability of meaningful improvement"
    elif p_equiv > 0.50:
        decision = "⚠️  INCONCLUSIVE — mostly within ROPE, no meaningful difference"
    else:
        decision = "❌ DO NOT SHIP B — risk of meaningful harm"
    print(f"  Decision: {decision}")

    # ── ROPE histogram ────────────────────────────────────────
    fig, ax = plt.subplots(figsize=(11, 5))
    ax.set_title(f"ROPE Analysis — Lift Distribution with ±{ROPE_DELTA:.3f} ROPE")

    bins = np.linspace(lift_r.min(), lift_r.max(), 120)
    ax.hist(lift_r[lift_r < -ROPE_DELTA], bins=bins, density=True,
            color=PALETTE[0], alpha=0.8, label=f"Worse ({p_worse:.1%})")
    ax.hist(lift_r[(lift_r >= -ROPE_DELTA) & (lift_r <= ROPE_DELTA)], bins=bins, density=True,
            color="#888", alpha=0.8, label=f"ROPE / Equiv. ({p_equiv:.1%})")
    ax.hist(lift_r[lift_r > ROPE_DELTA], bins=bins, density=True,
            color=PALETTE[3], alpha=0.8, label=f"Meaningfully Better ({p_better:.1%})")

    ax.axvline(-ROPE_DELTA, color="white", linestyle="--", lw=1.5)
    ax.axvline( ROPE_DELTA, color="white", linestyle="--", lw=1.5)
    ax.axvline(0, color="yellow", linestyle=":", lw=1.2, alpha=0.6, label="No difference")
    ax.set_xlabel("Lift (p_B − p_A)")
    ax.set_ylabel("Density")
    ax.legend(fontsize=9)
    plt.tight_layout()
    plt.savefig("rope_analysis.png", bbox_inches="tight", dpi=130)
    plt.show()
""")))

# ─────────────────────────────────────────────────────────────────
# SECTION 10 – Revenue: data generation + all three methods
# ─────────────────────────────────────────────────────────────────
new_cells.append(md("""\
---
## 🔴 Section 10 — Revenue Per Customer: The Hard Part

> Binary metrics (converted / not) use the elegant Beta-Binomial model.
> Revenue is harder:
> - Right-skewed (most users spend €0, a few spend a lot)
> - Continuous, not 0/1
>
> Three approaches:
> 1. **Normal-Normal** (CLT assumption — works well with large N)
> 2. **Log-Normal Hurdle Model** (conversion probability × log-normal order value)
> 3. **Non-parametric Bootstrap** (no distributional assumption at all)
>
> We show all three side-by-side on the **same** synthetic Wolt-like dataset
> so you can compare when they agree and when they diverge.
"""))

new_cells.append(code(textwrap.dedent("""\
    # ── Wolt-like revenue data distribution ───────────────────
    rev_A = df_continuous[df_continuous["treatment"]==0]["revenue"].values
    rev_B = df_continuous[df_continuous["treatment"]==1]["revenue"].values

    fig, axes = plt.subplots(1, 2, figsize=(13, 4.5))
    fig.suptitle("Wolt-Like Revenue Data: Spike at €0 + Log-Normal Orders")

    for ax, rev, label, col in [(axes[0], rev_A, "Control A", PALETTE[0]),
                                 (axes[1], rev_B, "Treatment B", PALETTE[1])]:
        ax.hist(rev[rev == 0], bins=1, color="#444", label="€0 (no order)", alpha=0.9)
        ax.hist(rev[rev >  0], bins=40, color=col, label="Orders (log-normal)", alpha=0.8)
        ax.set_title(f"{label} — n={len(rev)} users")
        ax.set_xlabel("Revenue (€)")
        ax.set_ylabel("Count")
        n_ord = (rev > 0).sum()
        ax.text(0.6, 0.85, f"{n_ord} orderers ({n_ord/len(rev):.1%})\nMean order: €{rev[rev>0].mean():.2f}",
                transform=ax.transAxes, color="white", fontsize=9)
        ax.legend(fontsize=8)

    plt.tight_layout()
    plt.savefig("revenue_distribution.png", bbox_inches="tight", dpi=130)
    plt.show()
""")))

new_cells.append(code(textwrap.dedent("""\
    # ── Step-by-step Normal-Normal update ────────────────────
    PRIOR_MU, PRIOR_VAR = 0.0, 100.0

    n_A, xbar_A, s2_A = len(rev_A), rev_A.mean(), rev_A.var(ddof=1)
    n_B, xbar_B, s2_B = len(rev_B), rev_B.mean(), rev_B.var(ddof=1)

    prec_prior = 1.0 / PRIOR_VAR
    prec_A     = n_A / (s2_A if s2_A > 0 else 1e-9)
    prec_B     = n_B / (s2_B if s2_B > 0 else 1e-9)

    var_post_A = 1.0 / (prec_prior + prec_A)
    mu_post_A  = var_post_A * (PRIOR_MU * prec_prior + xbar_A * prec_A)

    var_post_B = 1.0 / (prec_prior + prec_B)
    mu_post_B  = var_post_B * (PRIOR_MU * prec_prior + xbar_B * prec_B)

    print("📐 NORMAL-NORMAL UPDATE — STEP BY STEP")
    print("=" * 60)
    for arm, n, xbar, s2, prec_d, var_p, mu_p in [
        ("A", n_A, xbar_A, s2_A, prec_A, var_post_A, mu_post_A),
        ("B", n_B, xbar_B, s2_B, prec_B, var_post_B, mu_post_B),
    ]:
        print(f"\\nVariant {arm}:")
        print(f"  Data:            n={n}, x̄=€{xbar:.4f}, s²={s2:.4f}")
        print(f"  Prior precision: 1/{PRIOR_VAR} = {prec_prior:.6f}")
        print(f"  Data precision:  {n}/{s2:.4f} = {prec_d:.4f}")
        print(f"  Post. precision: {prec_prior:.6f} + {prec_d:.4f} = {prec_prior+prec_d:.4f}")
        print(f"  Post. variance:  1/{prec_prior+prec_d:.4f} = €²{var_p:.6f}")
        print(f"  Post. std dev:   €{np.sqrt(var_p):.4f}")
        print(f"  Post. mean:      €{mu_p:.4f}")
""")))

new_cells.append(code(textwrap.dedent("""\
    # ── Side-by-side: all three methods ──────────────────────
    print("\\n📊 ALL THREE METHODS — REVENUE ANALYSIS")
    print("=" * 65)
    print(f"{'Method':<30} {'P2BB':>8} {'E[Loss] (€)':>13}  Interpretation")
    print("-" * 65)
    print(f"{'Normal-Normal (CLT)':<30} {p2bb_normal:>8.4%} {expected_loss_normal:>13.4f}  {'✅' if expected_loss_normal < 0.05 else '⏳'}")
    print(f"{'Log-Normal Hurdle':<30} {p2bb_lognormal:>8.4%} {expected_loss_lognormal:>13.4f}  {'✅' if expected_loss_lognormal < 0.05 else '⏳'}")
    print(f"{'Bootstrap (non-parametric)':<30} {p2bb_bootstrap:>8.4%} {expected_loss_bootstrap:>13.4f}  {'✅' if expected_loss_bootstrap < 0.05 else '⏳'}")

    # ── Posterior comparison plot ─────────────────────────────
    np.random.seed(0)
    N_MC2 = 50_000

    # Normal-Normal samples
    sA_norm = np.random.normal(mu_post_A, np.sqrt(var_post_A), N_MC2)
    sB_norm = np.random.normal(mu_post_B, np.sqrt(var_post_B), N_MC2)

    # Bootstrap samples
    bA = np.mean(np.random.choice(rev_A, (N_MC2, len(rev_A)), replace=True), axis=1)
    bB = np.mean(np.random.choice(rev_B, (N_MC2, len(rev_B)), replace=True), axis=1)

    fig, axes = plt.subplots(1, 2, figsize=(14, 5))
    fig.suptitle("Revenue Posterior Distributions: Normal-Normal vs Bootstrap")

    for ax, sA, sB, method in [
        (axes[0], sA_norm, sB_norm, "Normal-Normal (CLT)"),
        (axes[1], bA,      bB,      "Bootstrap"),
    ]:
        ax.set_title(method)
        ax.hist(sA, bins=80, density=True, color=PALETTE[0], alpha=0.7, label=f"Control A  μ≈€{sA.mean():.2f}")
        ax.hist(sB, bins=80, density=True, color=PALETTE[1], alpha=0.7, label=f"Treatment B  μ≈€{sB.mean():.2f}")
        ax.set_xlabel("Mean Revenue per User (€)")
        ax.set_ylabel("Density")
        ax.legend(fontsize=8)
        p2 = np.mean(sB > sA)
        el = np.mean(np.maximum(sA - sB, 0))
        ax.text(0.05, 0.92, f"P2BB={p2:.2%}  E[Loss]=€{el:.4f}",
                transform=ax.transAxes, color="white", fontsize=9)

    plt.tight_layout()
    plt.savefig("revenue_posteriors.png", bbox_inches="tight", dpi=130)
    plt.show()
""")))

# ─────────────────────────────────────────────────────────────────
# SECTION 11 – Interactive Dashboard
# ─────────────────────────────────────────────────────────────────
new_cells.append(md("""\
---
## ⚡ Section 11 — Interactive Dashboard

> Adjust the sliders, change the metric type, and watch P2BB and Expected Loss
> update live. Use this to build intuition: what happens when:
> - You increase the prior strength?
> - You lower the risk threshold?
> - You switch from binary to continuous?
"""))

new_cells.append(code(textwrap.dedent("""\
    import ipywidgets as widgets
    from IPython.display import display, clear_output

    out = widgets.Output()

    # ── Widget controls ───────────────────────────────────────
    w_metric    = widgets.Dropdown(options=["binary", "continuous"], value="binary",
                                   description="Metric:", style={"description_width": "120px"})
    w_alpha_a   = widgets.FloatSlider(value=1.0, min=0.5, max=20.0, step=0.5, description="α prior A",
                                      style={"description_width": "120px"}, layout=widgets.Layout(width="400px"))
    w_beta_a    = widgets.FloatSlider(value=1.0, min=0.5, max=200.0, step=1.0, description="β prior A",
                                      style={"description_width": "120px"}, layout=widgets.Layout(width="400px"))
    w_alpha_b   = widgets.FloatSlider(value=1.0, min=0.5, max=20.0, step=0.5, description="α prior B",
                                      style={"description_width": "120px"}, layout=widgets.Layout(width="400px"))
    w_beta_b    = widgets.FloatSlider(value=1.0, min=0.5, max=200.0, step=1.0, description="β prior B",
                                      style={"description_width": "120px"}, layout=widgets.Layout(width="400px"))
    w_threshold = widgets.FloatSlider(value=0.005, min=0.001, max=0.05, step=0.001,
                                      description="Risk Threshold", readout_format=".4f",
                                      style={"description_width": "120px"}, layout=widgets.Layout(width="400px"))
    w_n_mc      = widgets.SelectionSlider(options=[10_000, 50_000, 100_000, 500_000],
                                          value=50_000, description="MC Draws",
                                          style={"description_width": "120px"}, layout=widgets.Layout(width="400px"))

    def on_change(_):
        with out:
            clear_output(wait=True)
            np.random.seed(0)
            metric    = w_metric.value
            threshold = w_threshold.value
            n_mc      = w_n_mc.value

            if metric == "binary":
                # Use current experiment data + selected priors
                aA, bA = beta_posteriors(successes_A_bin, trials_A_bin, w_alpha_a.value, w_beta_a.value)
                aB, bB = beta_posteriors(successes_B_bin, trials_B_bin, w_alpha_b.value, w_beta_b.value)
                sA_d = np.random.beta(aA, bA, n_mc)
                sB_d = np.random.beta(aB, bB, n_mc)
                p2bb_d = float(np.mean(sB_d > sA_d))
                el_d   = float(np.mean(np.maximum(sA_d - sB_d, 0)))
                lift_d = sB_d - sA_d
                x_lbl  = "Conversion Rate"
                unit   = "pp"
                x_range = np.linspace(0.01, 0.30, 500)
                pA_pdf  = stats.beta.pdf(x_range, aA, bA)
                pB_pdf  = stats.beta.pdf(x_range, aB, bB)
            else:
                aA_c, bA_c = beta_posteriors(int((rev_A > 0).sum()), len(rev_A), 1.0, 1.0)
                aB_c, bB_c = beta_posteriors(int((rev_B > 0).sum()), len(rev_B), 1.0, 1.0)
                sA_d  = np.random.normal(mu_post_A, np.sqrt(var_post_A), n_mc)
                sB_d  = np.random.normal(mu_post_B, np.sqrt(var_post_B), n_mc)
                p2bb_d = float(np.mean(sB_d > sA_d))
                el_d   = float(np.mean(np.maximum(sA_d - sB_d, 0)))
                lift_d = sB_d - sA_d
                x_lbl  = "Mean Revenue (€)"
                unit   = "€"
                x_range = np.linspace(sA_d.min(), sA_d.max(), 500)
                pA_pdf  = stats.norm.pdf(x_range, sA_d.mean(), sA_d.std())
                pB_pdf  = stats.norm.pdf(x_range, sB_d.mean(), sB_d.std())

            decision = ("✅  SHIP B — risk within tolerance"
                        if el_d < threshold else "⏳  KEEP RUNNING — risk too high")
            color_d   = "#06d6a0" if el_d < threshold else "#ffd166"

            fig, axes = plt.subplots(1, 2, figsize=(14, 5))
            fig.suptitle(f"Live Dashboard — {metric.title()} Metric | {n_mc:,} MC draws", fontsize=13)

            ax = axes[0]
            ax.plot(x_range, pA_pdf, color=PALETTE[0], lw=2, label="Control A")
            ax.plot(x_range, pB_pdf, color=PALETTE[1], lw=2, label="Treatment B")
            ax.fill_between(x_range, np.minimum(pA_pdf, pB_pdf), alpha=0.2, color="#888")
            ax.set_title("Posterior Distributions")
            ax.set_xlabel(x_lbl)
            ax.set_ylabel("Density")
            ax.legend()

            ax2 = axes[1]
            ax2.hist(lift_d[lift_d < 0],  bins=80, density=True, color=PALETTE[0], alpha=0.8, label="B worse")
            ax2.hist(lift_d[lift_d >= 0], bins=80, density=True, color=PALETTE[3], alpha=0.8, label="B better")
            ax2.axvline(0, color="white", linestyle="--", lw=1.5)
            ax2.set_title(f"Lift  |  P2BB={p2bb_d:.2%}  |  E[Loss]={el_d:.5f} {unit}")
            ax2.set_xlabel(f"Lift (B − A)  [{unit}]")
            ax2.set_ylabel("Density")
            ax2.legend()

            info = (f"P2BB: {p2bb_d:.4%}    E[Loss]: {el_d:.6f} {unit}    "
                    f"Threshold: {threshold}    Decision: {decision}")
            fig.text(0.5, -0.04, info, ha="center", fontsize=11, color=color_d,
                     bbox=dict(boxstyle="round,pad=0.4", facecolor="#1a1d27", edgecolor=color_d))
            plt.tight_layout()
            plt.show()

    for w in [w_metric, w_alpha_a, w_beta_a, w_alpha_b, w_beta_b, w_threshold, w_n_mc]:
        w.observe(on_change, names="value")

    ui = widgets.VBox([
        widgets.HTML("<h3 style='color:#a78bfa'>🎛 Bayesian A/B Dashboard</h3>"),
        widgets.HBox([widgets.VBox([w_metric, w_threshold, w_n_mc]),
                      widgets.VBox([w_alpha_a, w_beta_a, w_alpha_b, w_beta_b])]),
        out
    ])
    display(ui)
    on_change(None)   # render on load
""")))

# ─────────────────────────────────────────────────────────────────
# Append to notebook
# ─────────────────────────────────────────────────────────────────
with open(NB_PATH, "r", encoding="utf-8") as f:
    nb = json.load(f)

nb["cells"].extend(new_cells)

with open(NB_PATH, "w", encoding="utf-8") as f:
    json.dump(nb, f, indent=1, ensure_ascii=False)

print(f"✅  Added {len(new_cells)} new cells to {NB_PATH}")
print(f"   Total cells: {len(nb['cells'])}")