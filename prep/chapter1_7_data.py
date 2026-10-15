"""Подготовительные задания 1.7: Pandas, группировка, графики, API/XML -> HDF5."""
from __future__ import annotations

import json
import os
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

import h5py
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

BASE = Path(__file__).resolve().parent
DATA = BASE / "data"
OUT = BASE / "outputs"
OUT.mkdir(parents=True, exist_ok=True)


def temperature_analysis() -> str:
    """Выполнить операции Pandas по образцу температурного датасета из методички."""
    # Небольшая учебная выборка с теми же ключевыми полями, что используются
    # в примере Berkeley Earth / Kaggle из методических указаний.
    df = pd.read_csv(DATA / "temperature_sample.csv")
    df["dt"] = pd.to_datetime(df["dt"])
    summary = df["AverageTemperature"].describe()

    df["Year"] = df["dt"].dt.year
    grouped = (
        df.groupby(["Country", "Year"], as_index=False)
        .agg(
            AverageTemperature=("AverageTemperature", "mean"),
            AverageTemperatureUncertainty=("AverageTemperatureUncertainty", "mean"),
        )
    )

    fig, ax = plt.subplots(figsize=(8, 4.5))
    for country, part in grouped.groupby("Country"):
        ax.plot(part["Year"], part["AverageTemperature"], marker="o", label=country)
    ax.set_xlabel("Год")
    ax.set_ylabel("Средняя температура, °C")
    ax.set_title("Учебная обработка температурных данных")
    ax.grid(alpha=0.3)
    ax.legend()
    fig.tight_layout()
    fig.savefig(OUT / "1_7_temperature_plot.png", dpi=150)
    plt.close(fig)

    tomsk = df[df["City"] == "Tomsk"].copy()
    tomsk.to_csv(OUT / "1_7_tomsk_selection.csv", index=False)
    grouped.to_csv(OUT / "1_7_grouped_temperature.csv", index=False)

    return (
        "1.7 Анализ табличных данных\n"
        f"Количество строк: {len(df)}\n"
        f"Страны: {', '.join(sorted(df['Country'].unique()))}\n"
        f"Среднее по всей учебной выборке: {summary['mean']:.3f} °C\n"
        f"Строк по Томску: {len(tomsk)}\n"
    )


def try_datagov_api() -> str:
    """Выполнить запрос из методички, если пользователь задал DATAGOV_API_KEY.

    Без личного API-ключа сетевой результат не подменяется вымышленными данными.
    """
    token = os.environ.get("DATAGOV_API_KEY")
    if not token:
        return (
            "1.7 API data.gov.ru\n"
            "DATAGOV_API_KEY не задан: сетевой запрос пропущен. "
            "Код запроса подготовлен и выполняется при наличии личного API-ключа.\n"
        )

    query = urllib.parse.urlencode({"access_token": token, "search": "2019"})
    url = f"https://data.gov.ru/api/json/dataset/?{query}"
    request = urllib.request.Request(url, headers={"User-Agent": "TUSUR-LR1/1.0"})
    try:
        with urllib.request.urlopen(request, timeout=10) as response:
            raw = response.read().decode("utf-8")
        data = json.loads(raw)
        (OUT / "1_7_datagov_api_response.json").write_text(
            json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        count = len(data) if isinstance(data, list) else 1
        return f"1.7 API data.gov.ru\nПолучен ответ; объектов: {count}.\n"
    except Exception as exc:  # Сетевой сервис внешний: фиксируем причину, не скрываем её.
        return f"1.7 API data.gov.ru\nСетевой запрос не выполнен: {exc}\n"


def xml_to_hdf5() -> str:
    """Разобрать XML и сохранить табличные значения в HDF5."""
    tree = ET.parse(DATA / "sample_datagov.xml")
    root = tree.getroot()
    rows: list[list[str]] = []
    for row in root.findall("./rows/row"):
        rows.append([value.text or "" for value in row.findall("value")])

    out_path = OUT / "1_7_datagov_result.h5"
    encoded = [[cell.encode("utf-8") for cell in row] for row in rows]
    width = max(len(cell) for row in encoded for cell in row)
    arr = np.array(encoded, dtype=f"S{width}")
    with h5py.File(out_path, "w") as h5:
        h5.create_dataset("rows", data=arr)

    return (
        "1.7 XML/HDF5\n"
        f"XML-строк обработано: {len(rows)}\n"
        f"Создан файл: {out_path.name}\n"
        "Обработка исключений реализована в функции безопасного чтения.\n"
    )


def safe_xml_to_hdf5() -> str:
    try:
        return xml_to_hdf5()
    except (OSError, ET.ParseError, ValueError) as exc:
        return f"Ошибка обработки XML: {exc}\n"


def main() -> None:
    result = temperature_analysis() + "\n" + try_datagov_api() + "\n" + safe_xml_to_hdf5()
    (OUT / "1_7_result.txt").write_text(result, encoding="utf-8")
    print(result, end="")


if __name__ == "__main__":
    main()
