"""Сравнить просмотры в будни и выходные внутри одной и той же недели."""

from math import comb
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent


def prepare(path):
    frame = pd.read_csv(path, dtype={"date_utc": str}).drop_duplicates()
    frame["date"] = pd.to_datetime(frame["date_utc"], format="%Y%m%d")
    frame["views"] = pd.to_numeric(frame["views"], errors="raise")
    frame = frame.sort_values("date").set_index("date")
    expected = pd.date_range("2026-09-21", "2026-12-13")
    if (not frame.index.equals(expected) or frame.views.isna().any()
            or (frame.views < 0).any()):
        raise ValueError("Ожидается по одному числу просмотров на каждый день.")
    frame["weekend"] = frame.index.dayofweek >= 5
    frame["week"] = frame.index.to_period("W-SUN").start_time
    return frame


def study(frame):
    pairs = frame.groupby(["week", "weekend"]).views.mean().unstack()
    pairs.columns = ["Будни", "Выходные"]
    pairs["Разность"] = pairs["Будни"] - pairs["Выходные"]
    signs = np.sign(pairs["Разность"].to_numpy())
    positive, negative = int((signs > 0).sum()), int((signs < 0).sum())
    n = positive + negative
    # Двусторонний точный критерий знаков. Нулевые разности исключаются.
    tail = sum(comb(n, k) for k in range(min(positive, negative) + 1))
    p = min(1.0, 2 * tail / 2**n)
    return pairs, positive, negative, p


def plot(frame, pairs):
    fig, axes = plt.subplots(2, 1, figsize=(9.4, 5.3), layout="constrained")
    axes[0].plot(frame.index, frame.views, color="#457694", lw=1.4)
    weekend = frame[frame.weekend]
    axes[0].scatter(weekend.index, weekend.views, color="#b6532d", s=17,
                    label="Выходные")
    axes[0].legend(frameon=False)
    axes[0].set(title="Просмотры страницы Note-taking", ylabel="Просмотры в день")
    colors = np.where(pairs["Разность"] >= 0, "#457694", "#b6532d")
    axes[1].bar(pairs.index, pairs["Разность"], width=4, color=colors)
    axes[1].axhline(0, color="#353c43", lw=1)
    axes[1].set(title="Разность средних по неделям", ylabel="Будни − выходные",
                xlabel="Дата начала недели, UTC")
    for ax in axes:
        ax.grid(axis="y", alpha=.2)
        ax.spines[["top", "right"]].set_visible(False)
    return fig


if __name__ == "__main__":
    frame = prepare(HERE / "pageviews.csv")
    pairs, positive, negative, p = study(frame)
    print(f"Дней: {len(frame)}. Недель: {len(pairs)}.")
    print(frame.groupby("weekend").views.agg(["size", "mean"]))
    print(f"Будни выше: {positive}. Выходные выше: {negative}. p = {p:.6f}.")
    plot(frame, pairs).savefig(HERE / "pageviews.png", dpi=170)
