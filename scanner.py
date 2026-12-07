import os
import ccxt
import requests
import pandas as pd
import yfinance as yf
import urllib3
from datetime import datetime

urllib3.disable_warnings()

# ==========================================
# TEMPEL KEMBALI TOKEN & CHAT ID TELEGRAM ANDA
# ==========================================
TELEGRAM_BOT_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "")
TELEGRAM_CHAT_ID = os.environ.get("TELEGRAM_CHAT_ID", "")

WATCHLIST = [
    "BTC/USDT", "ETH/USDT", "SOL/USDT", "BNB/USDT", "XRP/USDT",
    "ADA/USDT", "AVAX/USDT", "SUI/USDT", "LINK/USDT", "NEAR/USDT",
    "DOT/USDT", "APT/USDT", "ARB/USDT", "OP/USDT", "INJ/USDT", "HYPE/USDT"
]

binance = ccxt.kucoin({'enableRateLimit': True})
futures = ccxt.kucoin({'enableRateLimit': True, 'options': {'defaultType': 'swap'}})

def send_telegram(message: str):
    if "GANTI_DENGAN" in TELEGRAM_BOT_TOKEN:
        print("Telegram belum diisi, melewati pengiriman pesan.")
        return
    url = "https://" + f"api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
    payload = {"chat_id": TELEGRAM_CHAT_ID, "text": message, "parse_mode": "Markdown"}
    try:
        requests.post(url, json=payload, timeout=10, verify=False)
    except Exception as e:
        print(f"Gagal kirim Telegram: {e}")

def scan_xauusd():
    now = datetime.now()
    wd = now.weekday()
    hr = now.hour
    is_closed = (wd == 5 and hr >= 5) or (wd == 6) or (wd == 0 and hr < 7)

    try:
        gold_1d = yf.Ticker("GC=F").history(period="1y", interval="1d")
        gold_1h = yf.Ticker("GC=F").history(period="3mo", interval="1h")
        gold_4h = gold_1h.resample("4h").agg({'Open': 'first', 'High': 'max', 'Low': 'min', 'Close': 'last'}).dropna()

        ema50_1d = gold_1d['Close'].ewm(span=50, adjust=False).mean().iloc[-1]
        ema200_1d = gold_1d['Close'].ewm(span=200, adjust=False).mean().iloc[-1]
        close_now = gold_4h['Close'].iloc[-1]

        delta = gold_4h['Close'].diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
        rsi_4h = (100 - (100 / (1 + (gain / loss)))).iloc[-1]

        tr = pd.concat([
            gold_4h['High'] - gold_4h['Low'],
            (gold_4h['High'] - gold_4h['Close'].shift()).abs(),
            (gold_4h['Low'] - gold_4h['Close'].shift()).abs()
        ], axis=1).max(axis=1)
        atr_4h = tr.rolling(window=14).mean().iloc[-1]

        dxy = yf.Ticker("DX-Y.NYB").history(period="5d", interval="1d")['Close']
        dxy_turun = dxy.iloc[-1] < dxy.iloc[-2] if len(dxy) > 1 else False
        dxy_naik = dxy.iloc[-1] > dxy.iloc[-2] if len(dxy) > 1 else False

        buy_score, buy_reasons = 0, []
        if close_now > ema50_1d:
            buy_score += 30
            buy_reasons.append("Tren 1D Bullish (>EMA50)")
        if close_now > ema200_1d:
            buy_score += 20
        if rsi_4h < 45:
            buy_score += 25
            buy_reasons.append(f"RSI 4H Diskon ({rsi_4h:.1f})")
        if dxy_turun:
            buy_score += 25
            buy_reasons.append("DXY Melemah")

        sell_score, sell_reasons = 0, []
        if close_now < ema50_1d:
            sell_score += 30
            sell_reasons.append("Tren 1D Bearish (<EMA50)")
        if close_now < ema200_1d:
            sell_score += 20
        if rsi_4h > 55:
            sell_score += 25
            sell_reasons.append(f"RSI 4H Jenuh Beli ({rsi_4h:.1f})")
        if dxy_naik:
            sell_score += 25
            sell_reasons.append("DXY Menguat")

        if buy_score >= sell_score:
            arah, score, reasons = "BUY", buy_score, buy_reasons
            sl_saran = close_now - (1.5 * atr_4h)
        else:
            arah, score, reasons = "SELL", sell_score, sell_reasons
            sl_saran = close_now + (1.5 * atr_4h)

        if is_closed:
            status = "PASAR TUTUP (LIBUR)"
            catatan = "Buka Senin 07:00 WITA | " + (" + ".join(reasons) if reasons else "Netral")
        else:
            status = f"{arah} - PELUANG TINGGI" if score >= 70 else (f"{arah} - PANTAU" if score >= 50 else f"{arah} - NETRAL")
            catatan = " + ".join(reasons) if reasons else "Menunggu konfluensi DXY/RSI"

        row = {
            "Waktu": now.strftime("%Y-%m-%d %H:%M"),
            "Pair": f"XAUUSD ({arah})",
            "Harga": round(close_now, 2),
            "Skor": 0 if is_closed else score,
            "Status": status,
            "RSI_4H": round(rsi_4h, 1),
            "Funding_%": 0.0,
            "Saran_SL_ATR": round(sl_saran, 2),
            "Catatan": catatan
        }
        alert = None
        if not is_closed and score >= 70:
            ikon = "🟢" if arah == "BUY" else "🔴"
            alert = (
                f"{ikon} *XAUUSD / EMAS [{arah}]* (Skor: {score}/100)\n"
                f"• Harga: `${close_now:,.2f}`\n"
                f"• Saran SL (1.5x ATR): `${sl_saran:,.2f}`\n"
                _jarak_sl = abs(float(harga) - float(sl)) if "harga" in locals() and "sl" in locals() else 0
                if _jarak_sl > 0:
                    _is_sell = "SELL" in str(arah) if "arah" in locals() else (float(sl) > float(harga))
                    _tp1 = float(harga) - (1.5 * _jarak_sl) if _is_sell else float(harga) + (1.5 * _jarak_sl)
                    _tp2 = float(harga) - (2.5 * _jarak_sl) if _is_sell else float(harga) + (2.5 * _jarak_sl)
                    _fmt = "{:,.2f}" if float(harga) >= 10 else "{:,.4f}"
                    pesan_sinyal += f"• Target TP1 (1:1.5): `${_fmt.format(_tp1)}`\n• Target TP2 (1:2.5): `${_fmt.format(_tp2)}`\n"
                _jarak_sl = abs(float(harga) - float(sl)) if "harga" in locals() and "sl" in locals() else 0
                if _jarak_sl > 0:
                    _is_sell = "SELL" in str(arah) if "arah" in locals() else (float(sl) > float(harga))
                    _tp1 = float(harga) - (1.5 * _jarak_sl) if _is_sell else float(harga) + (1.5 * _jarak_sl)
                    _tp2 = float(harga) - (2.5 * _jarak_sl) if _is_sell else float(harga) + (2.5 * _jarak_sl)
                    _fmt = "{:,.2f}" if float(harga) >= 10 else "{:,.4f}"
                    pesan_sinyal += f"• Target TP1 (1:1.5): `${_fmt.format(_tp1)}`\n• Target TP2 (1:2.5): `${_fmt.format(_tp2)}`\n"
                f"• Alasan: {', '.join(reasons)}\n"
            )
        return row, alert
    except Exception as e:
        print(f"Skip XAUUSD: {e}")
        return None, None

def get_crypto_indicators(symbol: str, timeframe: str):
    try:
        ohlcv = binance.fetch_ohlcv(symbol, timeframe=timeframe, limit=210)
    except Exception:
        ohlcv = futures.fetch_ohlcv(symbol, timeframe=timeframe, limit=210)
    df = pd.DataFrame(ohlcv, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
    df['EMA_20'] = df['close'].ewm(span=20, adjust=False).mean()
    df['EMA_50'] = df['close'].ewm(span=50, adjust=False).mean()
    df['EMA_200'] = df['close'].ewm(span=200, adjust=False).mean()

    delta = df['close'].diff()
    gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
    loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
    df['RSI_14'] = 100 - (100 / (1 + (gain / loss)))

    ema12 = df['close'].ewm(span=12, adjust=False).mean()
    ema26 = df['close'].ewm(span=26, adjust=False).mean()
    df['MACD'] = ema12 - ema26
    df['MACD_Signal'] = df['MACD'].ewm(span=9, adjust=False).mean()

    tr = pd.concat([
        df['high'] - df['low'],
        (df['high'] - df['close'].shift()).abs(),
        (df['low'] - df['close'].shift()).abs()
    ], axis=1).max(axis=1)
    df['ATR_14'] = tr.rolling(window=14).mean()
    return df.iloc[-1]

def run_scanner():
    print(f"[{datetime.now().strftime('%Y-%m-%d %H:%M')}] Memulai pemindaian XAUUSD + Crypto...")
    results = []
    alerts = []

    # 1. Pindai XAUUSD (Emas)
    gold_row, gold_alert = scan_xauusd()
    if gold_row:
        results.append(gold_row)
    if gold_alert:
        alerts.append(gold_alert)

    # 2. Pindai 15 Koin Crypto
    for symbol in WATCHLIST:
        try:
            d1 = get_crypto_indicators(symbol, "1d")
            h4 = get_crypto_indicators(symbol, "4h")

            try:
                f_rate = futures.fetch_funding_rate(symbol)['fundingRate'] * 100
            except:
                f_rate = 0.0

            score = 0
            reasons = []
            if d1['close'] > d1['EMA_50']:
                score += 30
                reasons.append("Tren 1D Bullish (>EMA50)")
            if d1['close'] > d1['EMA_200']:
                score += 20
            if h4['RSI_14'] < 45:
                score += 25
                reasons.append(f"RSI 4H Diskon ({h4['RSI_14']:.1f})")
            if h4['MACD'] > h4['MACD_Signal']:
                score += 15
                reasons.append("MACD 4H Cross Up")
            if f_rate < 0.02:
                score += 10

            status = "PELUANG TINGGI" if score >= 70 else ("PANTAU" if score >= 50 else "NETRAL")
            sl_saran = h4['close'] - (1.5 * h4['ATR_14'])

            results.append({
                "Waktu": datetime.now().strftime("%Y-%m-%d %H:%M"),
                "Pair": symbol,
                "Harga": round(h4['close'], 4),
                "Skor": score,
                "Status": status,
                "RSI_4H": round(h4['RSI_14'], 1),
                "Funding_%": round(f_rate, 4),
                "Saran_SL_ATR": round(sl_saran, 4),
                "Catatan": " + ".join(reasons) if reasons else "Belum ada konfluensi"
            })

            if score >= 70:
                alerts.append(
                    f"🚀 *{symbol}* (Skor: {score}/100)\n"
                    f"• Harga: `${h4['close']:.4f}`\n"
                    f"• Saran SL (1.5x ATR): `${sl_saran:.4f}`\n"
                    f"• Alasan: {', '.join(reasons)}\n"
                )
        except Exception as e:
            print(f"Skip {symbol}: {e}")

    df_out = pd.DataFrame(results).sort_values(by="Skor", ascending=False)
    df_out.to_csv("ringkasan_pasar.csv", index=False)
    print("Ringkasan XAUUSD + Crypto disimpan ke ringkasan_pasar.csv")

    if alerts:
        pesan = "📊 *RADAR PROP FIRM (XAUUSD & CRYPTO)*\n\n" + "\n".join(alerts) + "\n_Buka Claude Desktop & minta kalkulasi Lot / Position Size sebelum entry._"
        send_telegram(pesan)
        print(f"Terkirim {len(alerts)} notifikasi ke Telegram!")
    else:
        print("Belum ada aset yang mencapai skor >= 70 saat ini.")

if __name__ == "__main__":
    run_scanner()








# === LAPORAN RINGKASAN TOP 3 OTOMATIS KE TELEGRAM ===
try:
    import pandas as _pd
    _df = _pd.read_csv("ringkasan_pasar.csv")
    if not _df.empty:
        num_cols = _df.select_dtypes(include=["number"]).columns.tolist()
        score_col = [c for c in num_cols if "skor" in c.lower() or "score" in c.lower()]
        score_col = score_col[0] if score_col else (num_cols[-1] if num_cols else _df.columns[3])
        
        top3 = _df.sort_values(by=score_col, ascending=False).head(3)
        pesan = "📊 *RADAR HARIAN — TOP 3 SKOR TERTINGGI*\n\n"
        for i, (_, r) in enumerate(top3.iterrows(), 1):
            aset = r.iloc[1] if len(r) > 1 else r.iloc[0]
            harga = r.iloc[2] if len(r) > 2 else "-"
            pesan += f"{i}. *{aset}* | Skor: *{r[score_col]}* | Harga: `{harga}`\n"
        pesan += "\n✅ _Bot Radar 24/7 Aktif (XAU + 15 Crypto)_"
        send_telegram(pesan)
        print("Ringkasan Top 3 rapi terkirim ke Telegram!")
except Exception as _e:
    print(f"Gagal kirim ringkasan Top 3: {_e}")
