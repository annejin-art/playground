"""Shared braking-event extraction, identical for combine drills and game snaps.
Input: speed trace s (yd/s) at 10 Hz. Signed accel is derived from s, because the
provided `a` column is an unsigned magnitude."""
import numpy as np

def smooth(s, k=3):
    if len(s) < k: return s
    return np.convolve(np.pad(s, (k//2, k//2), mode="edge"), np.ones(k)/k, mode="valid")

def brake_event(s, min_entry=3.0, drop_frac=0.4):
    """First major brake: speed falls >= drop_frac below its running max (max >= min_entry).
    Returns dict or None."""
    s = smooth(np.asarray(s, float))
    if len(s) < 6: return None
    runmax, imax = -1, 0
    for i, v in enumerate(s):
        if v > runmax: runmax, imax = v, i
        if runmax >= min_entry and v <= runmax * (1 - drop_frac):
            j = i
            while j + 1 < len(s) and s[j+1] < s[j]: j += 1      # ride to the local min
            k = imax                                              # brake onset: last frame decel starts
            dv = np.diff(s) / 0.1
            seg = dv[imax:j]
            v_entry, v_min = s[imax], s[j]
            T = (j - imax) * 0.1
            if T <= 0: return None
            dist = float(np.sum(s[imax:j+1]) * 0.1)
            return dict(v_entry=v_entry, v_min=v_min, brake_time=T, brake_dist=dist,
                        mean_decel=(v_entry - v_min) / T, peak_decel=float(-seg.min()),
                        speed_shed=(v_entry - v_min) / v_entry, onset_idx=imax, min_idx=j)
    return None
