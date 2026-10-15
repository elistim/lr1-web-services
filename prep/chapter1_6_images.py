"""Подготовительные задания раздела 1.6: NumPy/Pillow и обработка изображений."""
from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import gaussian_filter

BASE = Path(__file__).resolve().parent
IMG_DIR = BASE / "images"
OUT = BASE / "outputs"
IMG_DIR.mkdir(parents=True, exist_ok=True)
OUT.mkdir(parents=True, exist_ok=True)


def create_samples() -> list[Path]:
    paths: list[Path] = []
    for idx in range(5):
        w, h = 640, 420
        x = np.linspace(0, 1, w, dtype=np.float32)
        y = np.linspace(0, 1, h, dtype=np.float32)[:, None]
        r = np.broadcast_to((255 * np.clip(x + 0.08 * idx, 0, 1))[None, :], (h, w))
        g = np.broadcast_to((255 * np.clip(y + 0.04 * idx, 0, 1)), (h, w))
        b = 255 * np.clip(1.0 - 0.55 * np.broadcast_to(x[None, :], (h, w)) - 0.35 * np.broadcast_to(y, (h, w)), 0, 1)
        arr = np.dstack([r, g, b]).astype(np.uint8)
        image = Image.fromarray(arr, "RGB")
        draw = ImageDraw.Draw(image)
        draw.ellipse((60 + idx * 12, 70, 250 + idx * 12, 260), outline="white", width=8)
        draw.rectangle((360, 120 + idx * 8, 560, 300 + idx * 8), outline="black", width=8)
        path = IMG_DIR / f"sample_{idx + 1}.jpg"
        image.save(path, quality=95)
        paths.append(path)
    return paths


def fit_with_aspect(image: Image.Image, size: tuple[int, int]) -> Image.Image:
    target_w, target_h = size
    src_w, src_h = image.size
    scale = min(target_w / src_w, target_h / src_h)
    new_size = (max(1, round(src_w * scale)), max(1, round(src_h * scale)))
    resized = image.resize(new_size, Image.Resampling.LANCZOS)
    canvas = Image.new("RGB", size, "black")
    offset = ((target_w - new_size[0]) // 2, (target_h - new_size[1]) // 2)
    canvas.paste(resized, offset)
    return canvas


def main() -> None:
    paths = create_samples()
    images = [Image.open(path).convert("RGB") for path in paths]
    resized = np.array([np.asarray(fit_with_aspect(img, (320, 224)), dtype=np.float32) / 255.0 for img in images])

    base = resized[0].copy()
    gray = np.repeat(base.mean(axis=2, keepdims=True), 3, axis=2)

    edited = base.copy()
    h, w, _ = edited.shape
    # Нижняя левая часть — золотая.
    edited[h // 2 :, : w // 2] = np.array([1.0, 0.84, 0.0])
    # Центральная часть — случайные значения (фиксированный seed для воспроизводимости).
    rng = np.random.default_rng(42)
    y0, y1 = h // 3, 2 * h // 3
    x0, x1 = w // 3, 2 * w // 3
    edited[y0:y1, x0:x1] = rng.random((y1 - y0, x1 - x0, 3))
    # Верхняя полоса — оттенки красного.
    edited[: h // 4, :, 1:] *= 0.20
    # Верхняя правая часть — градиент.
    grad_width = w // 2
    gradient = np.linspace(0.0, 1.0, grad_width, dtype=np.float32)
    edited[: h // 2, w // 2 :, 0] = gradient[None, :]
    edited[: h // 2, w // 2 :, 1] = 0.25
    edited[: h // 2, w // 2 :, 2] = 1.0 - gradient[None, :]

    # Шум и гауссово сглаживание.
    noise = rng.normal(0.0, 0.10, base.shape)
    noisy = np.clip(base + noise, 0.0, 1.0)
    filtered = np.empty_like(noisy)
    for channel in range(3):
        filtered[:, :, channel] = gaussian_filter(noisy[:, :, channel], sigma=1.2)
    filtered = np.clip(filtered, 0.0, 1.0)
    mse_noisy = float(np.mean((base - noisy) ** 2))
    mse_filtered = float(np.mean((base - filtered) ** 2))

    fig, axes = plt.subplots(2, 2, figsize=(10, 7))
    axes[0, 0].imshow(base); axes[0, 0].set_title("Исходное")
    axes[0, 1].imshow(gray); axes[0, 1].set_title("Оттенки серого")
    axes[1, 0].imshow(edited); axes[1, 0].set_title("Срезы, заливки и градиент")
    axes[1, 1].imshow(np.transpose(base, (1, 0, 2))); axes[1, 1].set_title("Транспонирование")
    for ax in axes.ravel():
        ax.axis("off")
    fig.tight_layout()
    fig.savefig(OUT / "1_6_image_operations.png", dpi=150)
    plt.close(fig)

    fig, axes = plt.subplots(1, 3, figsize=(12, 4))
    axes[0].imshow(base); axes[0].set_title("Исходное")
    axes[1].imshow(noisy); axes[1].set_title("Гауссов шум")
    axes[2].imshow(filtered); axes[2].set_title("Гауссов фильтр")
    for ax in axes:
        ax.axis("off")
    fig.tight_layout()
    fig.savefig(OUT / "1_6_noise_filter.png", dpi=150)
    plt.close(fig)

    fit_with_aspect(images[0], (500, 500)).save(OUT / "1_6_aspect_ratio.png")

    result = (
        "1.6 Работа с изображениями\n"
        f"Количество тестовых изображений: {len(images)}\n"
        f"Размер массива после подготовки: {resized.shape}\n"
        f"MSE зашумленного изображения: {mse_noisy:.8f}\n"
        f"MSE после гауссова фильтра: {mse_filtered:.8f}\n"
        f"Фильтрация уменьшила ошибку: {mse_filtered < mse_noisy}\n"
    )
    (OUT / "1_6_result.txt").write_text(result, encoding="utf-8")
    print(result, end="")


if __name__ == "__main__":
    main()
