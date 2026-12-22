#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Jednoduchý generátor čisté ICP pulzní vlny (P1–P2–P3) bez trendu, respirace a artefaktů.

- Používá tři Gamma PDF (P1, P2, P3) na každou srdeční periodu.
- Beaty jsou řazeny za sebe podle zadané tepové frekvence (HR).
- P2 a P3 mají nastavitelné váhy (w_two, w_three).
- P1, P2 a P3 mají nastavitelné parametry tvaru (shape), měřítka (scale) a posunu (shift).
- amp_scale škáluje celkovou amplitudu pulzu (aby vlny nebyly moc vysoké).

Výchozí vzorkovací frekvence: fs = 100 Hz
"""

import numpy as np
import matplotlib.pyplot as plt
from scipy.stats import gamma as gamma_dist


def generate_icp_pulsatile(
    duration_s: float = 10.0,
    fs: float = 100.0,
    mean_icp: float = 10.0,
    hr_bpm: float = 70.0,
    # váhy P2/P3
    w_two: float = 0.6,
    w_three: float = 0.35,
    # tvar P1
    p1_shape: float = 3.0,
    p1_scale: float = 0.3,
    p1_shift: float = 0.0,
    # tvar P2
    p2_shape: float = 6.0,
    p2_scale: float = 0.2,
    p2_shift: float = 1.0,
    # tvar P3
    p3_shape: float = 8.0,
    p3_scale: float = 0.3,
    p3_shift: float = 2.0,
    # celkový gain pulzu
    amp_scale: float = 0.3,
):
    """
    Vygeneruje čistou pulsní ICP vlnu (bez baseline, bez trendu).

    Parametry
    ---------
    duration_s : float
        Délka signálu v sekundách.
    fs : float
        Vzorkovací frekvence [Hz]. Výchozí 100 Hz.
    mean_icp : float
        Průměrná ICP hodnota (jen pro ovlivnění amplitudy pulzu).
    hr_bpm : float
        Tepová frekvence [beats per minute].
    w_two, w_three : float
        Relativní váhy P2 a P3 vůči P1.
    p*_shape, p*_scale, p*_shift :
        Parametry gamma rozdělení pro P1, P2 a P3.
    amp_scale : float
        Globální škálování amplitudy pulzu (0.3 = jemnější pulzy).

    Returns
    -------
    t : np.ndarray
        Časový vektor [s].
    icp_pulse : np.ndarray
        Pulsní ICP komponenta (střed ~0; můžeš k ní přičíst baseline = mean_icp).
    """
    # Časový vektor
    t = np.arange(0.0, duration_s, 1.0 / fs)
    n = t.size

    # Interbeat interval v počtu vzorků (HR -> IBI)
    ibi_samples = int(round(fs * 60.0 / hr_bpm))
    if ibi_samples <= 1:
        raise ValueError("IBI v samplech vychází <= 1 – zkontroluj fs a hr_bpm.")

    # Výstupní signál
    icp_pulse = np.zeros(n, dtype=float)

    # Základní amplitude-vazba na mean_icp (původní model) + globální scale
    base_amp = 30.0 * np.exp(mean_icp / 80.0) / np.exp(1.0)
    amp = amp_scale * base_amp

    # Časová osa pro Gamma PDF (v "relativním čase" pulzu)
    x = np.arange(0.0, 5.0 + 0.1, 0.1)

    # Parametry tří Gamma komponent (P1, P2, P3)
    # P1
    a_one, b_one, s_one = p1_shape, p1_scale, p1_shift
    # P2
    a_two, b_two, s_two = p2_shape, p2_scale, p2_shift
    # P3
    a_three, b_three, s_three = p3_shape, p3_scale, p3_shift

    # Předpočítáme tvar jednoho "ideálního" pulzu
    pulse_one = gamma_dist.pdf(x - s_one, a_one, scale=b_one)
    pulse_two = w_two * gamma_dist.pdf(x - s_two, a_two, scale=b_two)
    pulse_three = w_three * gamma_dist.pdf(x - s_three, a_three, scale=b_three)

    # mimo definici (x < shift) budou NaN -> nahradíme nulou
    pulse_one = np.nan_to_num(pulse_one, nan=0.0, neginf=0.0, posinf=0.0)
    pulse_two = np.nan_to_num(pulse_two, nan=0.0, neginf=0.0, posinf=0.0)
    pulse_three = np.nan_to_num(pulse_three, nan=0.0, neginf=0.0, posinf=0.0)

    pulse_gamma = pulse_one + pulse_two + pulse_three

    # Normalizace a škálování na požadovanou amplitudu
    max_val = np.max(pulse_gamma)
    if max_val <= 0:
        raise RuntimeError("Gamma pulz má nulové maximum – zkontroluj parametry.")

    pulse_template = pulse_gamma / max_val
    pulse_template *= amp

    # Skládání pulsů za sebe podle IBI
    start_idx = 0

    while start_idx + ibi_samples <= n:
        end_idx = start_idx + ibi_samples
        window = slice(start_idx, end_idx)

        # Přizpůsobení délky pulzu na IBI vzorků
        x_old = np.linspace(0.0, 1.0, pulse_template.size, endpoint=False)
        x_new = np.linspace(0.0, 1.0, ibi_samples, endpoint=False)
        pulse_resampled = np.interp(x_new, x_old, pulse_template)

        # Lehké "zploštění" začátku a konce kvůli plynulému navázání beatů
        if ibi_samples < 50:
            edge_len = min(10, ibi_samples // 2)
            win = np.linspace(0.9, 0.0, edge_len)
            pulse_resampled[:edge_len] *= win[::-1]
            pulse_resampled[-edge_len:] *= win
        else:
            edge_len = min(19, ibi_samples // 2)
            win = np.linspace(0.9, 0.0, edge_len)
            pulse_resampled[:edge_len] *= win[::-1]
            pulse_resampled[-edge_len:] *= win

        # Odstraníme DC složku pulzu (aby šlo snadno přičíst baseline)
        pulse_resampled -= np.mean(pulse_resampled)

        # Zapisujeme do výstupního signálu
        icp_pulse[window] = pulse_resampled

        start_idx = end_idx

    return t, icp_pulse


if __name__ == "__main__":
    # ZÁKLADNÍ NASTAVENÍ – "zdravější" průběh, mírnější amplituda
    duration_s = 0.80
    fs = 100.0
    mean_icp = 1.0
    hr_bpm = 80.0

    t, icp_p = generate_icp_pulsatile(
        duration_s=duration_s,
        fs=fs,
        mean_icp=mean_icp,
        hr_bpm=hr_bpm,
        # zdravější vlny: P1 dominantní, P2/P3 slabší
        w_two=0.3,
        w_three=0.2,
        p1_shape=2.5,
        p1_scale=0.3,
        p1_shift=0.0,
        p2_shape=6.0,
        p2_scale=0.2,
        p2_shift=1.0,
        p3_shape=8.0,
        p3_scale=0.3,
        p3_shift=2.0,
        # hlavní gain – tady si hraješ, jestli jsou pulzy moc vysoké:
        amp_scale=0.1,
    )

    icp_with_baseline = icp_p + mean_icp

    plt.figure(figsize=(10, 4))
    plt.plot(t, icp_with_baseline, label="ICP pulz (baseline + pulsy)")
    plt.xlabel("Time [s]")
    plt.ylabel("ICP [mmHg]")
    plt.title("Čistá ICP pulzní vlna (P1–P2–P3), fs = 100 Hz")
    plt.grid(True)
    plt.legend()
    plt.tight_layout()
    plt.show()