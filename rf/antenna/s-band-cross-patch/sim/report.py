import marimo

__generated_with = "0.9.0"
app = marimo.App(width="medium")


@app.cell
def _():
    import json
    from pathlib import Path

    import altair as alt
    import marimo as mo
    import numpy as np
    import pandas as pd

    return Path, alt, json, mo, np, pd


@app.cell
def _(Path, mo):
    # This notebook lives in sim/ and reads ../generated/charts/<band>/data/, written by
    # `bac-antenna report antenna.toml` next to the static SVGs.
    root = (mo.notebook_dir() or Path.cwd()) / ".." / "generated" / "charts"
    bands = sorted(p.name for p in root.iterdir() if (p / "data").is_dir())
    mo.stop(not bands, mo.md(f"no `<band>/data/` folders under `{root}` – run report_charts.py first"))
    band = mo.ui.dropdown(bands, value=bands[0] if bands else None, label="band")
    band
    return band, bands, root


@app.cell
def _(band, json, pd, root):
    data = root / band.value / "data"

    def csv(name):
        p = data / name
        return pd.read_csv(p) if p.exists() else None

    s11 = csv("s11_sweep.csv")
    sp = csv("sparams.csv")
    spc = csv("sparams_complex.csv")
    samples = csv("farfield_samples.csv")
    cuts = csv("farfield_cuts.csv")
    sphere = csv("farfield_sphere.csv")
    diag = json.loads((data / "openems_diagnostics.json").read_text()) if (data / "openems_diagnostics.json").exists() else {}
    return csv, cuts, data, diag, s11, samples, sp, spc, sphere


@app.cell
def _(alt, mo, pd, s11, sp):
    mo.stop(sp is None and s11 is None, mo.md("no S-parameter files in this band's data folder"))
    frames = []
    if sp is not None:
        for col, label in (("s11_db", "probe 1 alone (S11)"), ("s22_db", "probe 2 alone (S22)"), ("s21_db", "coupling (S21)")):
            if col in sp:
                frames.append(pd.DataFrame({"f_GHz": sp["frequency_hz"] / 1e9, "dB": sp[col], "trace": label}))
    if s11 is not None:
        frames.append(pd.DataFrame({"f_GHz": s11["frequency_hz"] / 1e9, "dB": s11["s11_db"], "trace": "hybrid input (S11)"}))
    df_s = pd.concat(frames)
    chart_s = (
        alt.Chart(df_s)
        .mark_line()
        .encode(x=alt.X("f_GHz:Q", title="frequency (GHz)"), y=alt.Y("dB:Q", scale=alt.Scale(domain=[-40, 0])), color="trace:N",
                tooltip=["trace", alt.Tooltip("f_GHz", format=".4f"), alt.Tooltip("dB", format=".2f")])
        .properties(title="Reflection and coupling", width=620, height=300)
        .interactive()
    )
    chart_s
    return chart_s, df_s, frames


@app.cell
def _(alt, mo, np, pd, spc):
    mo.stop(spc is None, mo.md("no sparams_complex.csv: reprocess the case with bac-antenna-optimizer >= 0.4.6"))
    g = spc["s11_re"].to_numpy() + 1j * spc["s11_im"].to_numpy()
    f = spc["frequency_hz"].to_numpy()
    sel = (f >= 1.9e9) & (f <= 2.6e9)
    z = (1 + g[sel]) / (1 - g[sel]) * 50
    df_z = pd.DataFrame({"f_GHz": f[sel] / 1e9, "R": z.real, "X": z.imag, "re": g[sel].real, "im": g[sel].imag})
    smith = (
        alt.Chart(df_z)
        .mark_line()
        .encode(x=alt.X("re:Q", scale=alt.Scale(domain=[-1, 1]), title="Re Γ"), y=alt.Y("im:Q", scale=alt.Scale(domain=[-1, 1]), title="Im Γ"),
                order="f_GHz:Q", tooltip=[alt.Tooltip("f_GHz", format=".4f"), alt.Tooltip("R", format=".1f"), alt.Tooltip("X", format=".1f")])
        .properties(title="Probe 1 reflection coefficient, 1.9–2.6 GHz (impedance in the tooltip)", width=400, height=400)
    )
    circle = alt.Chart(pd.DataFrame({"t": np.linspace(0, 2 * np.pi, 200)})).transform_calculate(x="cos(datum.t)", y="sin(datum.t)").mark_line(color="#999").encode(x="x:Q", y="y:Q", order="t:Q")
    circle + smith
    return circle, df_z, f, g, sel, smith, z


@app.cell
def _(alt, mo, pd, samples):
    mo.stop(samples is None, mo.md("no farfield_samples.csv"))
    df_g = pd.DataFrame({"f_GHz": samples["frequency_hz"] / 1e9, "gain_dBic": samples["gain_co_dbic"], "AR_dB": samples["ar_db"]})
    base = alt.Chart(df_g).encode(x=alt.X("f_GHz:Q", title="frequency (GHz)"))
    gain = base.mark_line(point=True, color="#1f77b4").encode(y=alt.Y("gain_dBic:Q", title="realized RHCP gain (dBic)"))
    ar = base.mark_line(point=True, color="#d62728", strokeDash=[4, 3]).encode(y=alt.Y("AR_dB:Q", title="axial ratio (dB)"))
    alt.layer(gain, ar).resolve_scale(y="independent").properties(title="Broadside gain and axial ratio", width=620, height=300)
    return ar, base, df_g, gain


@app.cell
def _(cuts, mo):
    mo.stop(cuts is None, mo.md("no farfield_cuts.csv"))
    freqs = sorted(cuts["frequency_hz"].unique())
    fsel = mo.ui.dropdown([f"{x / 1e9:.3f} GHz" for x in freqs], value=f"{freqs[len(freqs) // 2] / 1e9:.3f} GHz", label="frequency")
    quantity = mo.ui.dropdown(["gain_co_dbic", "gain_cross_dbic", "gain_total_dbi", "ar_db"], value="gain_co_dbic", label="quantity")
    mo.hstack([fsel, quantity])
    return freqs, fsel, quantity


@app.cell
def _(alt, cuts, freqs, fsel, np, pd, quantity):
    fval = freqs[[f"{x / 1e9:.3f} GHz" for x in freqs].index(fsel.value)]
    c = cuts[np.isclose(cuts["frequency_hz"], fval)]
    rows = []
    for plane in (0.0, 45.0, 90.0, 135.0):
        pos = c[np.isclose(c["phi_deg"], plane)].sort_values("theta_deg")
        neg = c[np.isclose(c["phi_deg"], (plane + 180) % 360)].sort_values("theta_deg")
        rows.append(pd.DataFrame({"theta": -neg["theta_deg"].to_numpy()[::-1], "value": neg[quantity.value].to_numpy()[::-1], "plane": f"phi = {plane:g}"}))
        rows.append(pd.DataFrame({"theta": pos["theta_deg"].to_numpy()[1:], "value": pos[quantity.value].to_numpy()[1:], "plane": f"phi = {plane:g}"}))
    df_c = pd.concat(rows)
    ylim = [0, 12] if quantity.value == "ar_db" else [-25, 12]
    (
        alt.Chart(df_c)
        .mark_line()
        .encode(x=alt.X("theta:Q", title="theta (deg), signed along the plane", scale=alt.Scale(domain=[-180, 180])),
                y=alt.Y("value:Q", title=quantity.value, scale=alt.Scale(domain=ylim, clamp=True)), color="plane:N",
                tooltip=["plane", "theta", alt.Tooltip("value", format=".2f")])
        .properties(title=f"Pattern cuts at {fsel.value}", width=620, height=320)
        .interactive()
    )
    return c, df_c, fval, neg, plane, pos, rows, ylim


@app.cell
def _(mo, np, sphere):
    mo.stop(sphere is None, mo.md("no farfield_sphere.csv: reprocess the case with bac-antenna-optimizer >= 0.4.6"))
    import plotly.graph_objects as go

    th = np.sort(sphere["theta_deg"].unique())
    ph = np.sort(sphere["phi_deg"].unique())
    G = sphere.pivot(index="theta_deg", columns="phi_deg", values="gain_co_dbic").loc[th, ph].to_numpy()
    ph2 = np.append(ph, ph[0] + 360)
    G2 = np.concatenate([G, G[:, :1]], axis=1)
    floor = -15.0
    R = np.clip(G2 - floor, 0, None)
    T, P = np.meshgrid(np.radians(th), np.radians(ph2), indexing="ij")
    fig = go.Figure(go.Surface(x=R * np.sin(T) * np.cos(P), y=R * np.sin(T) * np.sin(P), z=R * np.cos(T), surfacecolor=G2,
                               colorscale="Viridis", colorbar={"title": "dBic"}))
    fig.update_layout(title="Realized RHCP gain at band centre (radius = gain above -15 dBic)", scene={"aspectmode": "data"}, height=560)
    fig
    return G, G2, P, R, T, fig, floor, go, ph, ph2, th


@app.cell
def _(diag, mo):
    w = (diag.get("pattern") or {}).get("worst", {})
    mo.md(
        f"""**Summary from the diagnostics** – probe minimum {diag.get('probe_resonance_hz', 0) / 1e9:.4f} GHz,
hybrid load {100 * diag.get('hybrid_load_fraction_at_primary_centre', 0):.1f} %,
gain at 45° / 60°: {w.get('gain_co_min_45', float('nan')):.1f} / {w.get('gain_co_min_60', float('nan')):.1f} dBic,
front-to-back {w.get('front_to_back_db', float('nan')):.1f} dB, rear hemisphere {100 * w.get('back_fraction', float('nan')):.0f} %."""
        if diag else "no openems_diagnostics.json"
    )
    return (w,)


if __name__ == "__main__":
    app.run()
