"""Unit tests cho tools/seg7_codec.py và testbench/sim_tools/screen.py."""
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
for _p in (os.path.join(ROOT, "tools"), HERE):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import screen  # noqa: E402
import seg7_codec  # noqa: E402

PAT = {ch: pat for pat, ch in seg7_codec.seg_table().items()}


def _enc(chars, dps=()):
    return [PAT[ch] | (0x80 if i in dps else 0) for i, ch in enumerate(chars)]


def test_char_g_matches_seg7_vector():
    assert seg7_codec._CHAR_PATS[29] == 0x7D


def test_chess_mmss_and_sscc_no_trailing_dot():
    # 05:00 | 05:00 (dp at 1, 5)
    f_mmss = _enc("05000500", dps=(1, 5))
    assert screen.text(f_mmss) == "05:00 | 05:00"
    assert "|" in screen.big(f_mmss)

    # 02.00 | 02.00 (SS.cc sets dp at 1, 3 and 5, 7 -> no trailing dot in text)
    f_sscc = _enc("02000200", dps=(1, 3, 5, 7))
    assert screen.text(f_sscc) == "02.00 | 02.00"
    assert screen.text(f_sscc) == seg7_codec.text(f_sscc)
    assert screen.big(f_sscc) == seg7_codec.big(f_sscc)


def test_99l_split_not_misclassified_as_chess():
    # [01] 00:00.09 -> dp at 3 and 5 only (dp[1] = 0)
    f_99l = _enc("01000009", dps=(3, 5))
    assert screen.text(f_99l) == "[01] 00:00.09"
    assert seg7_codec.text(f_99l) == "[01] 00:00.09"
    assert "   |   " not in screen.big(f_99l)


def test_speed_zero_rejected(tmp_path):
    log = tmp_path / "s.log"
    log.write_text("10 3f 3f 3f 3f 3f 3f 3f 3f ff\n", encoding="utf-8")
    r = subprocess.run(
        [sys.executable, os.path.join(HERE, "screen.py"), str(log), "--speed", "0"],
        capture_output=True, text=True,
    )
    assert r.returncode != 0
