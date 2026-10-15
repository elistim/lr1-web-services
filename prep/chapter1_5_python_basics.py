"""Подготовительные задания раздела 1.5 методических указаний."""
from __future__ import annotations

import math
import time
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

from mod1 import _x_value, y_value

OUT = Path(__file__).resolve().parent / "outputs"
OUT.mkdir(parents=True, exist_ok=True)


def integral_np(x: np.ndarray, f: np.ndarray) -> float:
    return float(((f[:-1] + f[1:]) * (x[1:] - x[:-1]) * 0.5).sum())


def integral_loop(x: np.ndarray, f: np.ndarray) -> float:
    total = 0.0
    for i in range(min(len(x), len(f)) - 1):
        total += (f[i + 1] + f[i]) * (x[i + 1] - x[i]) * 0.5
    return total


def main() -> None:
    lines: list[str] = []
    lines.append("1.5 Первые шаги в Python")
    lines.append(f"type(2 + 2) = {type(2 + 2).__name__}")
    lines.append(f"type('Hello') = {type('Hello').__name__}")
    lines.append(f"type(1 + 2j) = {type(1 + 2j).__name__}")
    lines.append(f"15 // 2 = {15 // 2}")
    lines.append(f"15 / 2 = {15 / 2}")
    lines.append(f"15 % 2 = {15 % 2}")
    lines.append(f"Импорт из mod1: _x_value={_x_value}, y_value={y_value}")
    lines.append(f"Форматированный вывод: {56.12:15.3f}")
    lines.append("f-строка: " + f"pi={math.pi:.5f}")

    n = 400
    x = np.linspace(0.0, math.pi, n)
    y_sin = np.sin(x)
    y_cos = np.cos(x)

    fig, ax = plt.subplots(figsize=(8, 4.5))
    ax.plot(x, y_sin, label="sin(x)")
    ax.plot(x, y_cos, label="cos(x)")
    ax.set_xlabel("x, рад")
    ax.set_ylabel("Значение функции")
    ax.set_title("Графики sin(x) и cos(x)")
    ax.grid(alpha=0.3)
    ax.legend()
    fig.tight_layout()
    fig.savefig(OUT / "1_5_sin_cos.png", dpi=150)
    plt.close(fig)

    n_int = 100_000
    x_int = np.linspace(0.0, math.pi, n_int)
    f_int = np.sin(x_int)

    t0 = time.perf_counter()
    value_np = integral_np(x_int, f_int)
    time_np = time.perf_counter() - t0

    t0 = time.perf_counter()
    value_loop = integral_loop(x_int, f_int)
    time_loop = time.perf_counter() - t0

    lines.append(f"Интеграл sin(x) NumPy = {value_np:.8f}; время = {time_np:.6f} с")
    lines.append(f"Интеграл sin(x) циклом = {value_loop:.8f}; время = {time_loop:.6f} с")

    text = "\n".join(lines) + "\n"
    (OUT / "1_5_result.txt").write_text(text, encoding="utf-8")
    print(text, end="")


if __name__ == "__main__":
    main()
