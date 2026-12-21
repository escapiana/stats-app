import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import streamlit as st
from scipy import stats

TESTS = ["One-way ANOVA", "Factorial ANOVA", "Two-sample t-test", "Paired t-test",
         "Correlation & Regression", "Multiple Regression", "Chi-square", "Control chart"]


def go(page, test=None):
    st.session_state.page = page
    st.session_state.test = test


def fp(p):
    return "<0.01" if p < 0.01 else f"{p:.2f}"


def decision(p, alpha, yes, no):
    if p < alpha:
        st.success(yes)
    else:
        st.info(no)

def word_button(title, items):
    from io import BytesIO
    from docx import Document
    from docx.shared import Inches

    doc = Document()
    doc.add_heading(title, level=1)
    for item in items:
        if isinstance(item, str):
            doc.add_paragraph(item)
        elif isinstance(item, pd.DataFrame):
            t = doc.add_table(rows=1, cols=len(item.columns))
            t.style = "Light Shading"
            for i, col in enumerate(item.columns):
                t.rows[0].cells[i].text = str(col)
            for row in item.to_dict("records"):
                cells = t.add_row().cells
                for i, (col, val) in enumerate(row.items()):
                    if pd.isna(val):
                        continue
                    if col == "p":
                        cells[i].text = fp(val)
                    elif isinstance(val, float):
                        cells[i].text = f"{val:.0f}" if val.is_integer() else f"{val:.3f}"
                    else:
                        cells[i].text = str(val)
            doc.add_paragraph()
        else:
            picture = BytesIO()
            item.savefig(picture, format="png", dpi=200)
            picture.seek(0)
            doc.add_picture(picture, width=Inches(5.5))

    buffer = BytesIO()
    doc.save(buffer)
    st.download_button("📄 Download Word report", buffer.getvalue(),
                       file_name=f"{title}.docx", on_click="ignore")


if "page" not in st.session_state:
    go("welcome")

# ---------- WELCOME PAGE ----------
if st.session_state.page == "welcome":
    st.set_page_config(layout="wide")
    st.title("welcome, jenna")
    st.write("What are you working on?")

    sections = {
        "📚 Research / Thesis": [
            ("Help me choose", "help", "Not sure which test to use? Start here."),
            ("Upload or input data", "analyze", "Run ANOVA, t-test, correlation and more."),
            ("Sample size calculator", "sample", "How many respondents you need."),
            ("Questionnaire reliability", "alpha", "Check if your survey items are consistent."),
        ],
        "💰 Feasibility Study": [
            ("Demand forecasting", "forecast", "Estimate future demand."),
            ("Break-even analysis", "breakeven", "How many units to sell to cover costs."),
            ("NPV, IRR & payback", "npv", "Is the investment worth it?"),
        ],
        "⏱️ IE Work Measurement": [
            ("Time study", "time", "Get the standard time of a task."),
        ],
    }

    columns = st.columns(3)

    for column, (heading, tools) in zip(columns, sections.items()):
            with column:
                st.subheader(heading)
                for label, page, note in tools:
                    st.button(label, on_click=go, args=(page,), use_container_width=True)
                    st.caption(note)
    st.stop()

st.button("← Home", on_click=go, args=("welcome",))

# ---------- HELP ME CHOOSE PAGE ----------
if st.session_state.page == "help":
    st.title("Help me choose")
    goal = st.radio("What do you want to do?", [
        "Compare averages", "See if two numbers are related",
        "See if two categories are related (counts)",
        "Check if a process is stable over time"], index=None)
    pick = None
    if goal == "Compare averages":
        n = st.radio("How many groups?", ["2", "3 or more"], index=None)
        if n == "3 or more":
            pick = "One-way ANOVA"
        elif n == "2":
            same = st.radio("Same people/items measured twice?", ["No", "Yes"], index=None)
            if same:
                pick = "Paired t-test" if same == "Yes" else "Two-sample t-test"
    elif goal == "See if two numbers are related":
        pick = "Correlation & Regression"
    elif goal == "See if two categories are related (counts)":
        pick = "Chi-square"
    elif goal:
        pick = "Control chart"

    if pick:
        st.success(f"Use: {pick}")
        st.button("Use this test →", on_click=go, args=("analyze", pick))
    st.stop()

if st.session_state.page == "sample":
    st.title("Sample size calculator")
    kind = st.radio("What's your study?", ["Survey of a population", "Comparing groups"])

    if kind == "Survey of a population":
        N = st.number_input("Population size", min_value=2, value=1000)
        e = st.number_input("Margin of error", min_value=0.01, max_value=0.20, value=0.05)
        n = int(np.ceil(N / (1 + N * e ** 2)))
        st.success(f"Sample size (Slovin's formula): {n}")
    else:
        k = st.number_input("Number of groups", min_value=2, max_value=10, value=3)
        size = st.selectbox("Expected effect size", ["Small", "Medium", "Large"], index=1)
        es = {"Small": 0.10, "Medium": 0.25, "Large": 0.40}[size]

        for n in range(2, 5000):
            df1, df2 = k - 1, k * n - k
            crit = stats.f.ppf(0.95, df1, df2)
            power = stats.ncf.sf(crit, df1, df2, es ** 2 * k * n)
            if power >= 0.80:
                break

        st.success(f"{n} per group ({n * k} total)")
        st.caption("Assumes a one-way ANOVA, alpha = 0.05, power = 0.80, equal group sizes.")
    word_button("Sample size", [f"{kind}: n = {n} (per group, if comparing groups)"])
    st.stop()

if st.session_state.page == "alpha":
    st.title("Cronbach's alpha")
    st.caption("Each column is a question, each row is one respondent.")

    file = st.file_uploader("Upload Excel or CSV (or type below)", type=["xlsx", "csv"], key="alpha_file")
    if file:
        items = pd.read_csv(file) if file.name.lower().endswith(".csv") else pd.read_excel(file)
        items = items.apply(pd.to_numeric, errors="coerce").dropna(axis=1, how="all")
    else:
        k = st.number_input("Number of questions", min_value=2, max_value=50, value=5)
        start = pd.DataFrame({f"Q{i + 1}": pd.Series([None] * 5, dtype="float") for i in range(k)})
        items = st.data_editor(start, num_rows="dynamic")

    if st.button("Compute alpha"):
        items = items.dropna()
        k = items.shape[1]
        if k < 2 or len(items) < 2 or items.sum(axis=1).var() == 0:
            st.error("Need at least 2 questions, 2 complete respondents, and varying totals.")
            st.stop()

        a = k / (k - 1) * (1 - items.var().sum() / items.sum(axis=1).var())
        st.metric("Cronbach's alpha", f"{a:.2f}")
        st.write(f"Based on {k} items and {len(items)} complete respondents.")

        if a >= 0.70:
            st.success("Generally considered acceptable.")
        else:
            st.warning("Below the usual 0.70. Check for unclear or reverse-worded items.")
        word_button("Reliability", [f"Cronbach's alpha = {a:.2f}, {k} items, {len(items)} respondents"])
    st.stop()

if st.session_state.page == "time":
    st.title("Time study")
    st.caption("Each column is a work element, each row is one cycle. Use one time unit, like seconds.")

    k = st.number_input("Number of elements", min_value=1, max_value=20, value=3)
    start = pd.DataFrame({f"Element {i + 1}": pd.Series([None] * 5, dtype="float") for i in range(k)})
    times = st.data_editor(start, num_rows="dynamic")

    ratings = {c: st.number_input(f"Rating % for {c}", value=100, min_value=1) for c in times.columns}
    allowance = st.number_input("Allowance %", value=15, min_value=0)

    if st.button("Compute standard time"):
        rows = []
        for c in times.columns:
            t = times[c].dropna()
            if len(t) < 2 or (t <= 0).any():
                st.error(f"{c} needs at least 2 positive times.")
                st.stop()
            observed = t.mean()
            normal = observed * ratings[c] / 100
            standard = normal * (1 + allowance / 100)
            needed = int(np.ceil((1.96 * t.std() / (0.05 * observed)) ** 2))
            rows.append({"Element": c, "Observed": observed, "Normal": normal,
                         "Standard": standard, "Cycles taken": len(t), "Cycles needed": needed})

        result = pd.DataFrame(rows)
        st.table(result.style.format({c: "{:.2f}" for c in ["Observed", "Normal", "Standard"]}))
        st.metric("Total standard time", f"{result['Standard'].sum():.2f}")
        word_button("Time study", [result])
    st.stop()

if st.session_state.page == "breakeven":
    st.title("Break-even analysis")

    fixed = st.number_input("Fixed cost per month (₱)", min_value=0.0, value=None)
    price = st.number_input("Selling price per unit (₱)", min_value=0.01, value=None)
    variable = st.number_input("Variable cost per unit (₱)", min_value=0.0, value=None)

    if fixed is None or price is None or variable is None:
        st.info("Fill in all three boxes to see the results.")
        st.stop()

    if price <= variable:
        st.error("Price must be higher than variable cost, or you'll never break even.")
        st.stop()

    units = int(np.ceil(fixed / (price - variable)))
    st.metric("Break-even units per month", f"{units:,}")
    st.metric("Break-even sales", f"₱{units * price:,.2f}")

    q = np.linspace(0, max(units * 2, 10), 100)
    chart = pd.DataFrame({
        "Units": q,
        "Revenue": price * q,
        "Total cost": fixed + variable * q,
    })
    st.line_chart(chart, x="Units", y=["Revenue", "Total cost"])
    word_button("Break-even", [f"Break-even: {units} units, sales of ₱{units * price:,.2f}"])
    st.stop()    

if st.session_state.page == "forecast":
    st.title("Demand forecasting")
    st.caption("Type past demand in order, oldest first.")

    start = pd.DataFrame({"Demand": pd.Series([None] * 6, dtype="float")})
    y = st.data_editor(start, num_rows="dynamic")["Demand"].dropna().to_numpy()

    if len(y) < 4:
        st.error("Enter at least 4 periods.")
        st.stop()

    w = st.number_input("Moving average periods", min_value=2, max_value=len(y) - 1, value=3)
    ahead = st.number_input("Periods to forecast (trend)", min_value=1, max_value=24, value=3)

    # moving average
    past = np.array([y[i - w:i].mean() for i in range(w, len(y))])
    mad_ma = np.abs(y[w:] - past).mean()

    # trend line
    t = np.arange(1, len(y) + 1)
    res = stats.linregress(t, y)
    mad_trend = np.abs(y - (res.intercept + res.slope * t)).mean()
    future = res.intercept + res.slope * np.arange(len(y) + 1, len(y) + ahead + 1)

    st.write(f"**Moving average**, next period: {y[-w:].mean():.2f} (MAD = {mad_ma:.2f})")
    st.write(f"**Trend line**, Y = {res.intercept:.2f} + ({res.slope:.2f})t (MAD = {mad_trend:.2f})")
    st.table(pd.DataFrame({"Period": range(len(y) + 1, len(y) + ahead + 1),
                           "Trend forecast": [f"{v:.2f}" for v in future]}))
    st.line_chart(pd.DataFrame({"Actual": pd.Series(y, index=t),
                                "Forecast": pd.Series(future, index=range(len(y) + 1, len(y) + ahead + 1))}))
    word_button("Forecast", [pd.DataFrame({"Period": range(len(y) + 1, len(y) + ahead + 1), "Forecast": future})])
    st.stop()    

if st.session_state.page == "npv":
    from scipy.optimize import brentq

    st.title("NPV, IRR & payback")
    invest = st.number_input("Initial investment (₱)", min_value=1.0, value=None)
    rate_percent = st.number_input("Discount rate % per year", min_value=0.0, value=None)

    start = pd.DataFrame({"Net cash flow": pd.Series([None] * 5, index=range(1, 6), dtype="float")})
    start.index.name = "Year"
    entries = st.data_editor(start, num_rows="fixed")["Net cash flow"]

    if invest is None or rate_percent is None or entries.isna().any():
        st.info("Fill in the investment, rate, and all 5 years. Use 0 if there's no cash flow.")
        st.stop()

    rate = rate_percent / 100
    flows = entries.to_numpy()

    cash = np.concatenate([[-invest], flows])

    def npv(r):
        return sum(c / (1 + r) ** i for i, c in enumerate(cash))

    st.metric("NPV", f"₱{npv(rate):,.2f}")

    if npv(-0.99) * npv(10) < 0:
        st.metric("IRR", f"{brentq(npv, -0.99, 10):.2%}")
    else:
        st.write("IRR: no single value found for these cash flows.")

    total = -invest
    payback = None
    for year, c in enumerate(flows, start=1):
        if total + c >= 0:
            payback = year - 1 + (-total / c)
            break
        total += c
    st.metric("Payback period", f"{payback:.2f} years" if payback else "Not recovered in 5 years")

    if npv(rate) > 0:
        st.success("NPV is positive: financially attractive at this discount rate.")
    else:
        st.warning("NPV is not positive: it doesn't beat your discount rate.")
    word_button("NPV", [f"NPV = ₱{npv(rate):,.2f}, payback (years) = {payback if payback else 'not recovered'}"])
    st.stop()

# ---------- ANALYSIS PAGE ----------
st.title("Analyze data")
test = st.selectbox("Which test?", TESTS, index=None, key="test", placeholder="Pick a test")
if test is None:
    st.stop()  # no table until a test is picked

if "version" not in st.session_state:
    st.session_state.version = 0


def clear():
    st.session_state.version += 1


v = st.session_state.version

if test == "Factorial ANOVA":
    from statsmodels.formula.api import ols
    from statsmodels.stats.anova import anova_lm

    file = st.file_uploader("Upload long-format Excel or CSV", type=["xlsx", "csv"], key=f"fact_file_{v}")
    if not file:
        st.stop()
    raw = pd.read_csv(file) if file.name.lower().endswith(".csv") else pd.read_excel(file)

    score = st.selectbox("Score column", raw.columns, index=len(raw.columns) - 1)
    factors = st.multiselect("Factors (2 or 3)", [c for c in raw.columns if c != score], max_selections=3)
    if len(factors) < 2 or not st.button("Run"):
        st.stop()

    d = raw[factors + [score]].dropna()
    names = [f"f{i}" for i in range(len(factors))]
    d.columns = names + ["y"]
    d["y"] = pd.to_numeric(d["y"], errors="coerce")
    d = d.dropna()
    d[names] = d[names].astype(str)

    cells = d.groupby(names).size()
    if len(cells) < np.prod([d[n].nunique() for n in names]) or cells.min() < 2 or d["y"].nunique() < 2:
        st.error("Every combination of groups needs at least 2 rows, and scores must vary.")
        st.stop()

    model = ols("y ~ " + " * ".join(f"C({n}, Sum)" for n in names), data=d).fit()
    table = anova_lm(model, typ=3).drop("Intercept")
    error = table.loc["Residual", "sum_sq"]
    table["partial η²"] = table["sum_sq"] / (table["sum_sq"] + error)
    table.loc["Residual", "partial η²"] = None

    labels = []
    for term in table.index:
        for n, real in zip(names, factors):
            term = term.replace(f"C({n}, Sum)", str(real))
        labels.append(term.replace(":", " × "))
    table.index = labels
    table = table.rename(columns={"sum_sq": "SS", "F": "F", "PR(>F)": "p"})
    st.table(table.style.format({"SS": "{:.2f}", "df": "{:.0f}", "F": "{:.2f}",
                                 "p": fp, "partial η²": "{:.2f}"}, na_rep=""))

    st.subheader("Interaction plot")
    st.line_chart(d.groupby(names[:2])["y"].mean().unstack())
    st.caption(f"Lines = {factors[1]}, x-axis = {factors[0]}. Non-parallel lines hint at an interaction.")
    st.subheader("Group means and post-hoc (Tukey)")
    df_error = table.loc["Residual", "df"]
    mse = error / df_error

    for n, real in zip(names, factors):
        g = d.groupby(n)["y"].agg(["count", "mean", "std"])
        st.write(f"**{real}**")
        st.table(g.style.format({"mean": "{:.2f}", "std": "{:.2f}"}))

        levels = list(g.index)
        for i in range(len(levels)):
            for j in range(i + 1, len(levels)):
                a, b = g.loc[levels[i]], g.loc[levels[j]]
                diff = a["mean"] - b["mean"]
                se = np.sqrt(mse / 2 * (1 / a["count"] + 1 / b["count"]))
                p = stats.studentized_range.sf(abs(diff) / se, len(levels), df_error)
                st.write(f"{levels[i]} vs {levels[j]}: diff = {diff:.2f}, p = {fp(p)}")
    word_button("Factorial ANOVA", [table.reset_index()])
    st.stop()

file = st.file_uploader("Upload Excel or CSV (or type below)", type=["xlsx", "csv"],  key=f"file_{v}")
if file:
    data = pd.read_csv(file) if file.name.lower().endswith(".csv") else pd.read_excel(file)
    if test == "One-way ANOVA" and st.checkbox("One row per person (long format)"):
        group_col = st.selectbox("Group column", data.columns, index=1)
        value_col = st.selectbox("Score column", data.columns, index=len(data.columns) - 1)
        data = pd.DataFrame({str(g): pd.Series(rows[value_col].to_numpy())
                         for g, rows in data.groupby(group_col)})
    start = data.apply(pd.to_numeric, errors="coerce").dropna(axis=1, how="all")
    start.columns = start.columns.astype(str)
else:
    k = st.number_input("Number of columns", min_value=1, max_value=26, value=3, key=f"k_{v}")
    headers = [st.text_input(f"Name of column {i + 1}", chr(ord("A") + i), key=f"name_{v}_{i}")
               for i in range(k)]
    if len(set(headers)) < k:
        st.error("Column names must be different.")
        st.stop()
    start = pd.DataFrame({h: pd.Series([None] * 5, dtype="float") for h in headers})

table = st.data_editor(start, num_rows="dynamic", key=f"table_{v}")
left, right = st.columns(2)
left.download_button("💾 Save data (CSV)",
                     table.dropna(how="all").to_csv(index=False).encode("utf-8-sig"),
                     file_name="my_data.csv", mime="text/csv",
                     on_click="ignore", use_container_width=True)
right.button("🗑️ Clear data", on_click=clear, use_container_width=True)
names = list(table.columns)

if not names or (test != "Control chart" and len(names) < 2):
    st.warning("Not enough number columns for this test.")
    st.stop()

alpha = 0.05
if test != "Control chart":
    alpha = st.number_input("Alpha", min_value=0.001, max_value=0.5, value=0.05, format="%.2f")

if test == "Chi-square":
    st.caption("Enter counts. Columns = one category, rows = the other.")
    picked = st.multiselect("Columns", names, default=names)
elif test == "Control chart":
    col1 = st.selectbox("Column (values in time order)", names)
elif test == "Multiple Regression":
    y_col = st.selectbox("Dependent variable (Y)", names, index=len(names) - 1)
    x_cols = st.multiselect("Independent variables (X)", [n for n in names if n != y_col])
    new_x = {c: st.number_input(f"Predict using {c} =", value=0.0) for c in x_cols}
elif test != "One-way ANOVA":
    col1 = st.selectbox("First column (X)", names)
    col2 = st.selectbox("Second column (Y)", names, index=1)
if test == "Correlation & Regression":
    x_new = st.number_input("Predict Y when X =", value=15.0)

if not st.button(f"Run {test}", type="primary"):
    st.stop()

# ---------- RESULTS ----------
if test == "One-way ANOVA":
    groups = {n: table[n].dropna().tolist() for n in names if table[n].notna().any()}
    if len(groups) < 2 or any(len(v) < 2 for v in groups.values()):
        st.error("Enter at least 2 groups with at least 2 values each.")
        st.stop()

    every = [x for v in groups.values() for x in v]
    grand = np.mean(every)
    ssb = sum(len(v) * (np.mean(v) - grand) ** 2 for v in groups.values())
    ssw = sum((x - np.mean(v)) ** 2 for v in groups.values() for x in v)
    if ssw == 0:
        st.error("No variation within groups, so F can't be computed.")
        st.stop()
    dfb, dfw = len(groups) - 1, len(every) - len(groups)
    msb, msw = ssb / dfb, ssw / dfw
    f = msb / msw
    p = stats.f.sf(f, dfb, dfw)

    st.subheader("ANOVA Table")
    anova = pd.DataFrame({
        "Source": ["Between", "Within", "Total"],
        "SS": [ssb, ssw, ssb + ssw],
        "df": [dfb, dfw, dfb + dfw],
        "MS": [msb, msw, None],
        "F": [f, None, None],
        "p": [p, None, None],
    })
    st.table(anova.style.format(
        {"SS": "{:.2f}", "MS": "{:.2f}", "F": "{:.2f}", "p": fp}, na_rep=""))
    st.write(f"F critical: {stats.f.ppf(1 - alpha, dfb, dfw):.2f}")
    decision(p, alpha, "Reject H0: at least one group mean is different.",
             "Fail to reject H0: not enough evidence that the means differ.")

    with st.expander("Explain this"):
        st.write(f"**1. Grand mean** = {grand:.2f}")

        st.write("**2. Sum of squares between**")
        st.latex(r"SS_B = \sum n_i(\bar{x}_i - \bar{x})^2")
        for n, v in groups.items():
            st.write(f"{n}: {len(v)} × ({np.mean(v):.2f} − {grand:.2f})² "
                     f"= {len(v) * (np.mean(v) - grand) ** 2:.2f}")
        st.write(f"SS between = {ssb:.2f}")

        st.write("**3. Sum of squares within**")
        st.latex(r"SS_W = \sum\sum (x_{ij} - \bar{x}_i)^2")
        for n, v in groups.items():
            st.write(f"{n}: {sum((x - np.mean(v)) ** 2 for x in v):.2f}")
        st.write(f"SS within = {ssw:.2f}")

        st.write("**4. Mean squares and F**")
        st.write(f"MS between = {ssb:.2f} ÷ {dfb} = {msb:.2f}")
        st.write(f"MS within = {ssw:.2f} ÷ {dfw} = {msw:.2f}")
        st.write(f"F = {msb:.2f} ÷ {msw:.2f} = {f:.2f}")

    st.subheader("Assumption Check")

    testable = [v for v in groups.values() if len(v) >= 3 and min(v) < max(v)]
    not_normal = any(stats.shapiro(v).pvalue < alpha for v in testable)
    unequal = stats.levene(*groups.values()).pvalue < alpha

    if len(testable) < len(groups):
        st.warning("Normality couldn't be checked for every group.")

    if not_normal:
        h, p_kw = stats.kruskal(*groups.values())
        st.warning("At least one group doesn't look normal. Consider Kruskal-Wallis.")
        st.write(f"Kruskal-Wallis: H = {h:.2f}, p = {fp(p_kw)}")
    elif unequal:
        welch = stats.f_oneway(*groups.values(), equal_var=False)
        st.warning("Variances look unequal. Consider Welch's ANOVA.")
        st.write(f"Welch's ANOVA: F = {welch.statistic:.2f}, p = {fp(welch.pvalue)}")
    else:
        st.success("No clear violation of normality or equal variances found.")
    
    st.subheader("Interpretation")

    eta = ssb / (ssb + ssw)
    p_text = "p < .001" if p < 0.001 else "p = " + f"{p:.3f}".lstrip("0")
    eta_text = f"{eta:.2f}".lstrip("0")
    word = "a" if p < alpha else "no"

    means = "; ".join(
        f"{n} (M = {np.mean(v):.2f}, SD = {np.std(v, ddof=1):.2f})"
        for n, v in groups.items())

    report = (
        f"A one-way ANOVA showed {word} statistically significant difference "
        f"among the group means, F({dfb}, {dfw}) = {f:.2f}, {p_text}, "
        f"η² = {eta_text}. The groups were {means}."
    )

    st.code(report, language=None, wrap_lines=True)
    st.caption(f"Plain words: about {eta:.0%} of the variation in your data is explained by group.")

    tab0, tab1, tab2, tab3 = st.tabs(["Descriptives", "Assumptions", "Tukey", "Graph"])
    with tab0:
        desc = pd.DataFrame([{
            "Group": n, "N": len(v), "Mean": np.mean(v), "Median": np.median(v),
            "SD": np.std(v, ddof=1), "Min": min(v), "Max": max(v)}
            for n, v in groups.items()])
        st.table(desc.style.format(
            {c: "{:.2f}" for c in ["Mean", "Median", "SD", "Min", "Max"]}))
    with tab1:
        for n, v in groups.items():
            if len(v) < 3 or min(v) == max(v):
                st.write(f"{n}: needs at least 3 values that vary")
            else:
                st.write(f"Shapiro-Wilk {n}: p = {fp(stats.shapiro(v)[1])}")
        st.write(f"Levene's: p = {fp(stats.levene(*groups.values())[1])}")
        st.caption("p below alpha means the assumption is violated.")
    with tab2:
        keys = list(groups)
        tukey = stats.tukey_hsd(*groups.values())
        for i in range(len(keys)):
            for j in range(i + 1, len(keys)):
                q = tukey.pvalue[i, j]
                result = "Different" if q < alpha else "No significant difference"
                st.write(f"{keys[i]} vs {keys[j]}: p = {fp(q)} ({result})")
    with tab3:
        fig, ax = plt.subplots()
        for n, v in groups.items():
            mean, sd = np.mean(v), np.std(v, ddof=1)
            if sd > 0:
                x = np.linspace(mean - 4 * sd, mean + 4 * sd, 200)
                ax.plot(x, stats.norm.pdf(x, mean, sd), label=n)
        ax.set_title("Normal Distribution per Group")
        ax.legend()
        st.pyplot(fig)

    from io import BytesIO
    from docx import Document
    from docx.shared import Inches

    doc = Document()
    doc.add_heading("One-way ANOVA Results", level=1)

    for title, df_out in [("Descriptives", desc), ("ANOVA Table", anova)]:
        doc.add_heading(title, level=2)
        t = doc.add_table(rows=1, cols=len(df_out.columns))
        t.style = "Light Shading"

        for i, col in enumerate(df_out.columns):
            t.rows[0].cells[i].text = col

        for row in df_out.to_dict("records"):
            cells = t.add_row().cells
            for i, (col, val) in enumerate(row.items()):
                if pd.isna(val):
                    cells[i].text = ""
                elif col == "p":
                    cells[i].text = fp(val)
                elif isinstance(val, float):
                    cells[i].text = f"{val:.2f}"
                else:
                    cells[i].text = str(val)

    doc.add_heading("Interpretation", level=2)
    doc.add_paragraph(report)

    picture = BytesIO()
    fig.savefig(picture, format="png", dpi=200)
    picture.seek(0)
    doc.add_picture(picture, width=Inches(5.5))

    buffer = BytesIO()
    doc.save(buffer)

    st.download_button("📄 Download Word report", buffer.getvalue(),
                       file_name="anova_report.docx", on_click="ignore")
elif test == "Multiple Regression":
    import statsmodels.api as sm

    data = table[x_cols + [y_col]].dropna()
    if len(x_cols) < 2 or len(data) < len(x_cols) + 2:
        st.error("Pick at least 2 X variables, with at least 2 more rows than X variables.")
        st.stop()
    X = sm.add_constant(data[x_cols], has_constant="add")
    if data[y_col].nunique() < 2 or np.linalg.matrix_rank(X) < X.shape[1]:
        st.error("Y must vary, and no X column can be constant or a copy of others.")
        st.stop()
    m = sm.OLS(data[y_col], X).fit()

    equation = f"y' = {m.params['const']:.3f}"
    for c in x_cols:
        equation += f" {'+' if m.params[c] >= 0 else '−'} {abs(m.params[c]):.3f}({c})"
    st.write(f"**{equation}**")

    st.table(pd.DataFrame({"Coefficient": m.params, "p": m.pvalues}).style.format(
        {"Coefficient": "{:.3f}", "p": fp}))
    st.write(f"R² = {m.rsquared:.3f}, Adjusted R² = {m.rsquared_adj:.3f}")
    st.write(f"F = {m.fvalue:.2f}, p = {fp(m.f_pvalue)}")

    pred = m.params["const"] + sum(m.params[c] * new_x[c] for c in x_cols)
    st.write(f"**Predicted {y_col} = {pred:.2f}**")
    word_button("Multiple Regression", [equation, pd.DataFrame({"Coefficient": m.params, "p": m.pvalues}).reset_index(), f"R² = {m.rsquared:.3f}"])

elif test == "Chi-square":
    counts = table[picked].dropna(how="all")
    if (len(picked) < 2 or len(counts) < 2 or counts.isna().any().any()
            or (counts < 0).any().any() or (counts % 1 != 0).any().any()
            or (counts.sum() == 0).any() or (counts.sum(axis=1) == 0).any()):
        st.error("Need a full table of whole-number counts, at least 2 x 2.")
        st.stop()
    chi2, p, df, expected = stats.chi2_contingency(counts)
    st.write(f"Chi-square = {chi2:.2f}, df = {df}, p = {fp(p)}")
    decision(p, alpha, "The categories are related.", "No significant relationship.")
    if (expected < 5).any():
        st.warning("Some expected counts are below 5, so be careful with this result.")

    n = int(counts.to_numpy().sum())
    v = np.sqrt(chi2 / (n * (min(counts.shape) - 1)))
    p_text = "p < .001" if p < 0.001 else "p = " + f"{p:.3f}".lstrip("0")
    word = "a" if p < alpha else "no"

    report = (
        f"A chi-square test of independence showed {word} statistically significant "
        f"association between the variables, χ²({df}, N = {n}) = {chi2:.2f}, "
        f"{p_text}, Cramér's V = {v:.2f}."
    )

    st.subheader("Interpretation")
    st.code(report, language=None, wrap_lines=True)
    word_button("Chi-square", [counts, report])

elif test == "Control chart":
    y = table[col1].dropna().to_numpy()
    if len(y) < 2:
        st.error("Need at least 2 values.")
        st.stop()
    mean = y.mean()
    mr = np.abs(np.diff(y)).mean()
    ucl, lcl = mean + 2.66 * mr, mean - 2.66 * mr
    st.line_chart(pd.DataFrame({"Value": y, "Mean": mean, "UCL": ucl, "LCL": lcl}))
    st.write(f"Mean = {mean:.2f}, UCL = {ucl:.2f}, LCL = {lcl:.2f}")
    st.write(f"Points outside limits: {int(((y > ucl) | (y < lcl)).sum())}")
    word_button("Control chart", [f"Mean = {mean:.2f}, UCL = {ucl:.2f}, LCL = {lcl:.2f}"])

else:
    if col1 == col2:
        st.error("Pick two different columns.")
        st.stop()
    pairs = table[[col1, col2]].dropna()

    if test == "Correlation & Regression":
        if len(pairs) < 3 or pairs[col1].nunique() < 2 or pairs[col2].nunique() < 2:
            st.error("Need at least 3 pairs, and values that vary.")
            st.stop()
        x, y = pairs[col1], pairs[col2]
        n = len(pairs)
        res = stats.linregress(x, y)
        r, a, b = res.rvalue, res.intercept, res.slope
        y_hat = a + b * x
        se = np.sqrt(((y - y_hat) ** 2).sum() / (n - 2))

        st.subheader("Solution table")
        sol = pd.DataFrame({"x": x, "y": y, "xy": x * y, "x²": x ** 2, "y²": y ** 2,
                            "y'": y_hat, "(y − y')²": (y - y_hat) ** 2})
        sol.loc["Total"] = sol.sum()
        st.dataframe(sol.style.format("{:.2f}"))

        sx, sy, sxy = x.sum(), y.sum(), (x * y).sum()
        sx2, sy2 = (x ** 2).sum(), (y ** 2).sum()

        st.subheader("Correlation coefficient")
        st.latex(rf"r=\frac{{{n}({sxy:.2f})-({sx:.2f})({sy:.2f})}}{{\sqrt{{[{n}({sx2:.2f})-({sx:.2f})^2][{n}({sy2:.2f})-({sy:.2f})^2]}}}}={r:.3f}")
        strength = "strong" if abs(r) >= 0.7 else "moderate" if abs(r) >= 0.4 else "weak"
        direction = "positive" if r > 0 else "negative"
        st.write(f"**{strength.title()} {direction}** linear relationship. p = {fp(res.pvalue)}")
        decision(res.pvalue, alpha, "The correlation is significant.",
                 "The correlation is not significant.")

        st.subheader("Regression line")
        st.latex(rf"a=\frac{{({sy:.2f})({sx2:.2f})-({sx:.2f})({sxy:.2f})}}{{{n}({sx2:.2f})-({sx:.2f})^2}}={a:.3f}")
        st.latex(rf"b=\frac{{{n}({sxy:.2f})-({sx:.2f})({sy:.2f})}}{{{n}({sx2:.2f})-({sx:.2f})^2}}={b:.3f}")
        st.write(f"**y' = {a:.3f} + ({b:.3f})x**")
        st.write(f"Prediction: when x = {x_new:g}, y' = {a + b * x_new:.3f}")
        if x_new < x.min() or x_new > x.max():
            st.warning("This is extrapolation (outside your data), so be careful.")
        st.write(f"**Standard error of estimate** = {se:.2f}")

        fig, ax = plt.subplots()
        ax.scatter(x, y)
        line = np.array([x.min(), x.max()])
        ax.plot(line, a + b * line)
        ax.set_xlabel(col1)
        ax.set_ylabel(col2)
        st.pyplot(fig)
        word_button("Correlation", [sol.reset_index(), f"r = {r:.3f}, p = {fp(res.pvalue)}, y' = {a:.3f} + ({b:.3f})x, standard error = {se:.2f}", fig])

    else:
        if test == "Paired t-test":
            if len(pairs) < 2 or (pairs[col1] - pairs[col2]).nunique() < 2:
                st.error("Need at least 2 pairs with differences that vary.")
                st.stop()
            t, p = stats.ttest_rel(pairs[col1], pairs[col2])
        else:
            a, b = table[col1].dropna(), table[col2].dropna()
            if len(a) < 2 or len(b) < 2:
                st.error("Each column needs at least 2 values.")
                st.stop()
            t, p = stats.ttest_ind(a, b, equal_var=False)
        st.write(f"t = {t:.2f}, p = {fp(p)}")
        decision(p, alpha, "Significant difference.", "No significant difference.")

        if test == "Paired t-test":
            x, y = pairs[col1], pairs[col2]
            res = stats.ttest_rel(x, y)
            d = abs((x - y).mean() / (x - y).std())
            name = "paired-samples t-test"
        else:
            x, y = a, b
            res = stats.ttest_ind(x, y, equal_var=False)
            d = abs(x.mean() - y.mean()) / np.sqrt((x.var() + y.var()) / 2)
            name = "Welch's t-test"

        p_text = "p < .001" if p < 0.001 else "p = " + f"{p:.3f}".lstrip("0")
        word = "a" if p < alpha else "no"

        report = (
            f"A {name} showed {word} statistically significant difference "
            f"between {col1} (M = {x.mean():.2f}, SD = {x.std():.2f}) and "
            f"{col2} (M = {y.mean():.2f}, SD = {y.std():.2f}), "
            f"t({round(res.df, 2):g}) = {t:.2f}, {p_text}, d = {d:.2f}."
        )

        st.subheader("Interpretation")
        st.code(report, language=None, wrap_lines=True)
        word_button("T-test", [report])