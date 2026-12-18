"""Сравнение котировок ЦБ для двух групп номиналов."""

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent


def prepare(path):
    frame = pd.read_csv(path, parse_dates=["date"])
    for col in ("nominal", "value"):
        frame[col] = pd.to_numeric(frame[col], errors="coerce")
    frame = frame.dropna().drop_duplicates()
    frame = frame.query("nominal > 0 and value > 0 and code != 'XDR'").copy()
    if frame.code.duplicated().any() or frame.date.nunique() != 1:
        raise ValueError("Нужна одна дата и одна строка на валюту.")
    frame["unit"] = frame.value / frame.nominal
    return frame


def study(frame):
    # Сравниваем именно опубликованные суммы за номинал.
    single = frame.nominal.eq(1)
    values = frame.value.to_numpy()
    n = int(single.sum())
    observed = frame.loc[single, "value"].mean() - frame.loc[~single, "value"].mean()
    rng = np.random.default_rng(42)
    extreme = 0
    for _ in range(10000):
        mixed = rng.permutation(values)
        diff = mixed[:n].mean() - mixed[n:].mean()
        extreme += abs(diff) >= abs(observed) - 1e-12
    return observed, (extreme + 1) / 10001


def plot(frame):
    fig, axes = plt.subplots(1, 2, figsize=(10, 4), layout="constrained")
    counts = frame.groupby("nominal").size()
    labels = [str(x) if x < 1000000 else "1 млн" for x in counts.index]
    bars = axes[0].bar(labels, counts, color="#266787")
    axes[0].bar_label(bars)
    axes[0].set(title="Число валют по номиналу", xlabel="Единиц валюты",
                ylabel="Валют", ylim=(0, counts.max() + 4))
    rng = np.random.default_rng(7)
    for i, mask in enumerate([frame.nominal.eq(1), frame.nominal.gt(1)]):
        group = frame.loc[mask, "value"]
        axes[1].scatter(i + rng.uniform(-0.15, 0.15, len(group)), group,
                        color="#266787", alpha=0.72)
        axes[1].hlines(group.mean(), i - .23, i + .23, color="#bd501e", lw=3,
                       label="Среднее" if i == 0 else None)
    axes[1].set_xticks([0, 1], ["1 единица", "Более 1 единицы"])
    axes[1].set(title="Котировка за номинал", ylabel="Рубли", xlim=(-.5, 1.5))
    axes[1].legend(frameon=False)
    for ax in axes:
        ax.spines[["top", "right"]].set_visible(False)
        ax.grid(axis="y", alpha=.2)
    return fig


if __name__ == "__main__":
    data = prepare(HERE / "cbr_2026-12-10.csv")
    print(data.groupby(data.nominal.eq(1)).value.agg(["size", "mean", "median"]))
    delta, p = study(data)
    print(f"Разность средних: {delta:.4f} руб. Двустороннее p = {p:.4f}")
    plot(data).savefig(HERE / "chart.png", dpi=180)
