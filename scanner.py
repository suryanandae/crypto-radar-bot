cd /Users/iputusuryananda/CryptoSwingClaude && /Library/Frameworks/Python.framework/Versions/3.15/bin/python3 -c '
import re

with open("scanner.py", "r") as f:
    code = f.read()

# Cari baris yang mencetak Saran SL (1.5x ATR) lalu sisipkan kalkulasi TP1 (1:1.5) & TP2 (1:2.5) otomatis
pattern = r"(.*Saran SL \(1\.5x ATR\).*\n)"
match = re.search(pattern, code)

if match and "Take Profit" not in code:
    old_line = match.group(1)
    # Sisipkan blok perhitungan TP dinamis berdasarkan selisih harga dan SL
    tp_addition = old_line + """                _jarak_sl = abs(float(harga) - float(sl)) if "harga" in locals() and "sl" in locals() else 0
                if _jarak_sl > 0:
                    _is_sell = "SELL" in str(arah) if "arah" in locals() else (float(sl) > float(harga))
                    _tp1 = float(harga) - (1.5 * _jarak_sl) if _is_sell else float(harga) + (1.5 * _jarak_sl)
                    _tp2 = float(harga) - (2.5 * _jarak_sl) if _is_sell else float(harga) + (2.5 * _jarak_sl)
                    _fmt = "{:,.2f}" if float(harga) >= 10 else "{:,.4f}"
                    pesan_sinyal += f"• Target TP1 (1:1.5): `${_fmt.format(_tp1)}`\\n• Target TP2 (1:2.5): `${_fmt.format(_tp2)}`\\n"
"""
    code = code.replace(old_line, tp_addition, 1)
    with open("scanner.py", "w") as f:
        f.write(code)
    print("BERHASIL: Target TP1 & TP2 otomatis ditambahkan dan disalin ke clipboard!")
else:
    print("Baris SL tidak cocok otomatis—tampilkan baris sekitar Saran SL untuk penyesuaian presisi.")
' && pbcopy < scanner.py
