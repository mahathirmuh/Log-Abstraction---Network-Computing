"""Patch robustness untuk Logram (paket logparser3).

Bug upstream: `Logram/src/Common.tokenSpliter` melempar UnboundLocalError
('message' referenced before assignment) ketika sebuah baris log tidak cocok
dengan log_format (match=None) — variabel `message` tidak di-assign di cabang itu,
sehingga satu baris non-format menjatuhkan seluruh proses. Selain itu Logram
mengasumsikan setiap baris menghasilkan token (invarian
`len(allTokenList) == len(allMessageList)` di MatchToken).

Patch ini mengganti `tokenSpliter` agar baris non-format tetap menghasilkan token
(seluruh baris di-tokenize sebagai fallback) alih-alih crash, sekaligus menjaga
invarian tersebut. Untuk baris yang cocok format, perilaku identik dengan aslinya,
sehingga hasil pada dataset bersih (loghub_2k) tidak berubah. Diterapkan saat
runtime tanpa mengubah file paket; cukup `import logram_patch` sebelum Logram dipakai.
"""

import logparser.Logram.src.Common as _common
import logparser.Logram.src.DictionarySetUp as _dsu


def _safe_token_spliter(logLine, regex, specialRegex):
    match = regex.search(logLine.strip())
    message = match.group("Content") if match is not None else logLine.strip()
    line = _common.preprocess(message, specialRegex)
    return line.strip().split(), message


# Ganti binding di modul definisi dan di modul pemakai (yang meng-import by-name).
_common.tokenSpliter = _safe_token_spliter
_dsu.tokenSpliter = _safe_token_spliter
