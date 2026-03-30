import streamlit as st
import google.generativeai as genai
import streamlit.components.v1 as components
import pandas as pd
import requests
from bs4 import BeautifulSoup
import time
import os
import json
from datetime import datetime
import plotly.graph_objects as go

# ==========================================
# 1. HAFIZA VE VERİ YÖNETİMİ 
# ==========================================
st.set_page_config(page_title="E-Ticaret Komuta Merkezi v2.5", page_icon="🚀", layout="wide")

AYAR_DOSYASI = "sistem_ayarlari.json"
RADAR_DOSYASI = "radar_verileri.json"

def ayarlari_yukle():
    varsayilan = {
        "api_key": "", "sabit_kargo": 70.0, "sabit_hizmet": 5.0, "sabit_stopaj": 0.0,
        "v_ty": 15.0, "v_hb": 14.0, "v_n11": 16.0, "v_amz": 10.0, "v_web": 2.5
    }
    if os.path.exists(AYAR_DOSYASI):
        with open(AYAR_DOSYASI, "r", encoding="utf-8") as f:
            return {**varsayilan, **json.load(f)}
    return varsayilan

def radar_yukle():
    if os.path.exists(RADAR_DOSYASI):
        with open(RADAR_DOSYASI, "r", encoding="utf-8") as f:
            return pd.DataFrame(json.load(f))
    return pd.DataFrame({"Rakip Linki": [""], "Benim Fiyatım": [0.0], "Rakip Fiyatı": ["-"], "Durum": ["-"]})

def radar_kaydet(df):
    with open(RADAR_DOSYASI, "w", encoding="utf-8") as f:
        json.dump(df.to_dict(orient="records"), f, ensure_ascii=False)

if "seo_raw" not in st.session_state: st.session_state.seo_raw = ""
if "seo_res" not in st.session_state: st.session_state.seo_res = {"name": "", "keys": "", "html": ""}
if "f_alis" not in st.session_state: st.session_state.f_alis = 150.0
if "f_hedef" not in st.session_state: st.session_state.f_hedef = 50.0
if "takip_tablosu" not in st.session_state: st.session_state.takip_tablosu = radar_yukle()
if "son_kontrol" not in st.session_state: st.session_state.son_kontrol = time.time()
if "global_uyarilar" not in st.session_state: st.session_state.global_uyarilar = []

ayarlar = ayarlari_yukle()

# ==========================================
# 2. RADAR OTOMASYONU 
# ==========================================
def radar_check():
    su_an = time.time()
    if su_an - st.session_state.son_kontrol > 300: 
        uyarilar = []
        headers = {"User-Agent": "Mozilla/5.0"}
        for i, row in st.session_state.takip_tablosu.iterrows():
            url = str(row.get("Rakip Linki", "")).strip()
            if url.startswith("http"):
                try:
                    res = requests.get(url, headers=headers, timeout=5)
                    soup = BeautifulSoup(res.content, "html.parser")
                    f_el = soup.find("span", class_="discounted")
                    if f_el:
                        rf = float(f_el.text.strip().upper().replace("TL","").replace(" ","").replace(".","").replace(",", "."))
                        if rf < float(row["Benim Fiyatım"]):
                            uyarilar.append(f"🚨 Fiyat Düştü: {url[:20]}...")
                except: pass
        st.session_state.global_uyarilar = uyarilar
        st.session_state.son_kontrol = su_an

radar_check()

# ==========================================
# 3. SOL MENÜ
# ==========================================
st.sidebar.title("💎 Komuta Merkezi v2.5")
if st.session_state.global_uyarilar:
    st.sidebar.error("⚠️ PİYASA ALARMI!")
    for u in st.session_state.global_uyarilar: st.sidebar.warning(u)

menu = st.sidebar.radio("📌 Paneller", ["💰 Fiyatlandırma", "📝 Stratejik Ürün Tasarımı", "🕵️ Rakip Radarı", "⚙️ Ayarlar"])
st.sidebar.markdown("---")
st.sidebar.caption(f"🔄 Son Senkron: {datetime.fromtimestamp(st.session_state.son_kontrol).strftime('%H:%M')}")

# ==========================================
# SAYFA: STRATEJİK ÜRÜN TASARIMI (Gemini 2.5 Flash)
# ==========================================
if menu == "📝 Stratejik Ürün Tasarımı":
    st.title("🚀 Stratejik Ürün ve SEO Tasarımcısı")
    st.info("Ürünle ilgili elinizdeki tüm teknik verileri yazın; AI size en iyi ismi ve HTML paketi sunsun.")
    
    if not ayarlar["api_key"]: st.warning("Lütfen Ayarlar'dan API Key girin."); st.stop()

    u_input = st.text_area("📋 Ürün Hakkındaki Ham Veriler:", value=st.session_state.seo_raw, height=150, placeholder="Örn: Hakiki deri, siyah renk, 12 kart gözü, RFID korumalı cüzdan...")
    st.session_state.seo_raw = u_input

    if st.button("✨ Ürün Stratejisini Oluştur (2.5 Flash)", type="primary", use_container_width=True):
        try:
            genai.configure(api_key=ayarlar["api_key"])
            # TAM İSTEDİĞİN GİBİ: GEMINI 2.5 FLASH KULLANILIYOR
            model = genai.GenerativeModel('gemini-2.5-flash') 
            
            prompt = f"""
            Sen kıdemli bir e-ticaret stratejistisin. Şu verilerden: {u_input} 
            1. ÜRÜN ADI: Trendyol/Amazon uyumlu, SEO odaklı profesyonel isim öner.
            2. ANAHTAR KELİMELER: En az 10 stratejik kelime belirle.
            3. HTML AÇIKLAMA: <div class='product-detail'> ile başlayan, şık ve profesyonel bir HTML kodu yaz.
            
            Yanıtı SADECE şu JSON formatında ver: {{"name": "...", "keys": "...", "html": "..."}}
            """
            with st.spinner("Gemini 2.5 Flash ürünü tasarlıyor..."):
                response = model.generate_content(prompt)
                clean_json = response.text.replace("```json", "").replace("```", "").strip()
                res_data = json.loads(clean_json)
                st.session_state.seo_res = res_data
                st.rerun()
                
        except Exception as e: 
            hata_mesaji = str(e)
            # 429 Kota Hatasını Kibarca Yakalıyoruz
            if "429" in hata_mesaji or "Quota exceeded" in hata_mesaji:
                st.error("⚠️ **API Kotası Doldu!** Google'ın size sunduğu ücretsiz dakikalık/günlük limit şu an dolmuş görünüyor. Lütfen 1 dakika bekleyip tekrar deneyin.")
            # 404 Model Hatasını Yakalıyoruz
            elif "404" in hata_mesaji or "not found" in hata_mesaji:
                st.error("❌ **Model Bulunamadı!** Sisteminiz 'gemini-2.5-flash' modelini henüz tanımıyor. SDK'nızı güncellemeli veya API anahtarınızın bu modele yetkisi olup olmadığını kontrol etmelisiniz.")
            else:
                st.error(f"Beklenmeyen bir hata oluştu: {hata_mesaji}")

    if st.session_state.seo_res["name"]:
        st.markdown("---")
        c1, c2 = st.columns([1, 1.5])
        with c1:
            st.success("🎯 Önerilen Ürün İsmi")
            st.subheader(st.session_state.seo_res["name"])
            st.info(f"🔑 Anahtar Kelimeler: \n\n {st.session_state.seo_res['keys']}")
        with c2:
            st.success("📋 Görünüm ve Dosya")
            t1, t2 = st.tabs(["👁️ Önizleme", "💻 Kod"])
            with t1: components.html(st.session_state.seo_res["html"], height=450, scrolling=True)
            with t2: st.code(st.session_state.seo_res["html"], language='html')
            st.download_button("📥 HTML İndir", st.session_state.seo_res["html"], f"{st.session_state.seo_res['name'].replace(' ', '_')}.html")

# ==========================================
# SAYFA: FİYATLANDIRMA 
# ==========================================
elif menu == "💰 Fiyatlandırma":
    st.title("📊 Akıllı Fiyat ve Maliyet Motoru")
    
    with st.container():
        c1, c2, c3 = st.columns([1.5, 1, 1.5])
        with c1:
            alis = st.number_input("📦 Ürün Alış (TL):", min_value=0.0, value=st.session_state.f_alis)
            st.session_state.f_alis = alis
            kdv_s = st.selectbox("Satış KDV %:", [0, 1, 10, 20], index=3)
        with c2:
            kdv_d = st.radio("Alış KDV Durumu:", ["Dahil", "Hariç"], horizontal=True)
        with c3:
            h_t = st.radio("Hedef Türü:", ["TL Kar", "% Marj"], horizontal=True)
            h_v = st.number_input("Hedeflenen Kazanç:", min_value=0.0, value=st.session_state.f_hedef)
            st.session_state.f_hedef = h_v

    st.markdown("#### 🛒 Güncel Komisyon Oranları (%)")
    p1, p2, p3, p4, p5 = st.columns(5)
    ty, hb, n11, amz, web = p1.number_input("Trendyol", ayarlar["v_ty"]), p2.number_input("Hepsiburada", ayarlar["v_hb"]), p3.number_input("N11", ayarlar["v_n11"]), p4.number_input("Amazon", ayarlar["v_amz"]), p5.number_input("Web", ayarlar["v_web"])

    g_alis = alis * (1 + (kdv_s/100)) if kdv_d == "Hariç" else alis
    kdv_c = 1 / (1 + (kdv_s/100))
    sabit_m = g_alis + ayarlar["sabit_kargo"] + ayarlar["sabit_hizmet"] + ayarlar["sabit_stopaj"]
    
    sonuclar = []
    p_liste = {"Trendyol": ty, "Hepsiburada": hb, "N11": n11, "Amazon": amz, "Kendi Sitemiz": web}
    for p, k in p_liste.items():
        ko = k / 100
        if h_t == "% Marj":
            bol = kdv_c - ko - (h_v/100)
            fiyat = sabit_m / bol if bol > 0 else 0
            kar = fiyat * (h_v/100)
        else:
            bol = kdv_c - ko
            fiyat = (sabit_m + h_v) / bol if bol > 0 else 0
            kar = h_v
        sonuclar.append({"Platform": p, "Genel Maliyet": f"{sabit_m:.2f} ₺", "Fiyat": f"{fiyat:.2f} ₺", "Kar": f"{kar:.2f} ₺", "m": sabit_m, "k": fiyat*ko, "v": fiyat-(fiyat*kdv_c), "n": kar})

    st.table(pd.DataFrame(sonuclar)[["Platform", "Genel Maliyet", "Fiyat", "Kar"]])
    
    sel_p = st.selectbox("Detaylı Analiz:", [x["Platform"] for x in sonuclar])
    r = [x for x in sonuclar if x["Platform"] == sel_p][0]
    if float(r["Fiyat"].replace(" ₺","")) > 0:
        fig = go.Figure(data=[go.Pie(labels=['Genel Maliyet', 'Komisyon', 'KDV', 'Net Kar'], values=[r["m"], r["k"], r["v"], r["n"]], hole=.4)])
        fig.update_layout(height=350); st.plotly_chart(fig, use_container_width=True)

# ==========================================
# SAYFA: RAKİP RADARI 
# ==========================================
elif menu == "🕵️ Rakip Radarı":
    st.title("🕵️ Rakip Radarı")
    st.info("Tabloya linklerinizi ekleyin. Arka planda 5 dakikada bir kontrol edilir.")
    
    ed_df = st.data_editor(st.session_state.takip_tablosu, num_rows="dynamic", use_container_width=True)
    if not ed_df.equals(st.session_state.takip_tablosu):
        st.session_state.takip_tablosu = ed_df
        radar_kaydet(ed_df)
    
    if st.button("🔍 Rakipleri Şimdi Tara", type="primary", use_container_width=True):
        for i, row in ed_df.iterrows():
            url = str(row.get("Rakip Linki", "")).strip()
            if url.startswith("http"):
                try:
                    res = requests.get(url, timeout=5)
                    soup = BeautifulSoup(res.content, "html.parser")
                    f_el = soup.find("span", class_="discounted")
                    if f_el:
                        rf = float(f_el.text.strip().upper().replace("TL","").replace(" ","").replace(".","").replace(",", "."))
                        ed_df.at[i, "Rakip Fiyatı"] = f"{rf:.2f} ₺"
                        ed_df.at[i, "Durum"] = "🔴 RAKİP UCUZ" if rf < float(row["Benim Fiyatım"]) else "🟢 GÜVENDESİN"
                except: pass
        st.session_state.takip_tablosu = ed_df
        radar_kaydet(ed_df)
        st.rerun()

# ==========================================
# SAYFA: AYARLAR 
# ==========================================
elif menu == "⚙️ Ayarlar":
    st.title("⚙️ Sistem Ayarları")
    with st.form("settings"):
        col1, col2 = st.columns(2)
        with col1:
            api_v = st.text_input("Gemini API Key:", value=ayarlar["api_key"], type="password")
            k_v = st.number_input("Sabit Kargo (TL):", value=ayarlar["sabit_kargo"])
            h_v = st.number_input("Hizmet Bedeli (TL):", value=ayarlar["sabit_hizmet"])
            s_v = st.number_input("Stopaj (TL):", value=ayarlar["sabit_stopaj"])
        with col2:
            ty_v = st.number_input("Trendyol Varsayılan %:", value=ayarlar["v_ty"])
            hb_v = st.number_input("Hepsiburada Varsayılan %:", value=ayarlar["v_hb"])
            n11_v = st.number_input("N11 Varsayılan %:", value=ayarlar["v_n11"])
            web_v = st.number_input("Web Varsayılan %:", value=ayarlar["v_web"])
        
        if st.form_submit_button("✅ Ayarları Kaydet"):
            ayarlar.update({"api_key": api_v, "sabit_kargo": k_v, "sabit_hizmet": h_v, "sabit_stopaj": s_v, "v_ty": ty_v, "v_hb": hb_v, "v_n11": n11_v, "v_web": web_v})
            with open(AYAR_DOSYASI, "w", encoding="utf-8") as f: json.dump(ayarlar, f)
            st.success("Tüm ayarlar kaydedildi ve mühürlendi!"); st.rerun()