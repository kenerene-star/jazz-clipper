import os, json, subprocess, textwrap, tempfile
import streamlit as st
from google import genai

st.set_page_config(page_title="JAZZ CHRISTMAS CLIPPER", page_icon="🎄", layout="wide")
st.title("🎄🎷 AI CLIPPER - JAZZ CHRISTMAS ONLINE")
st.caption("Upload video panjang -> Gemini nonton -> Jadi 5 Shorts + SRT + Judul + Hook. Hook TIDAK nempel, biar kamu edit sendiri.")

# --- SIDEBAR ---
with st.sidebar:
    st.header("⚙️ Setting")
    api_key = st.text_input("Gemini API Key", type="password", help="Dapet di aistudio.google.com/apikey")
    jumlah = st.number_input("Jumlah Clip", min_value=1, max_value=10, value=5)
    durasi = st.slider("Durasi tiap clip (detik)", 20, 45, 30)
    st.markdown("---")
    st.info("Hook TIDAK dibakar ke video. Edit sendiri di CapCut / Filmora biar bisa ganti font.")

uploaded = st.file_uploader("📁 Upload Video Panjang (max 200MB)", type=["mp4","mov","mkv","webm"])

if uploaded and api_key:
    if st.button("🚀 MULAI ANALISIS & POTONG", type="primary", use_container_width=True):
        with st.spinner("⏳ Gemini lagi nonton video kamu..."):
            # Simpan video sementara
            tmp = tempfile.NamedTemporaryFile(delete=False, suffix=".mp4")
            tmp.write(uploaded.read())
            tmp.close()
            video_path = tmp.name

            try:
                client = genai.Client(api_key=api_key)
                video_file = client.files.upload(file=video_path)

                prompt = f"""
                Kamu adalah AI Clipper Profesional untuk YouTube Shorts.
                Tonton video ini sampai habis. Cari {jumlah} momen PALING VIRAL.
                Kriteria: Hook kuat 3 detik, emosi tinggi, loopable, bisa dipahami tanpa nonton full.
                Untuk musik/ambience: cari piano paling indah, api paling jelas, transisi paling enak.
                Output HANYA JSON:
                [{{ "start": "00:05:12", "end": "00:05:42", "score": 95,
                "title": "Judul Shorts Clickbait Tapi Jujur Max 60 Karakter",
                "description": "Deskripsi 2 kalimat + ajakan nonton full video",
                "hashtags": "#christmasjazz #cozy #shorts",
                "hook_text": "PIANO INI MERINDING",
                "subtitle": "3 baris subtitle yang diucapkan / suasana di clip ini",
                "reason": "Kenapa viral 1 kalimat" }}]
                Durasi tiap clip sekitar {durasi} detik. Jangan potong di tengah nada/kalimat.
                """
                response = client.models.generate_content(
                    model="gemini-3.5-flash-lite",
                    contents=[video_file, prompt]
                )
                clean = response.text.replace("```json","").replace("```","").strip()
                clips = json.loads(clean)

                # Simpan clips.json biar bisa lanjutin kapan aja
                st.session_state["clips"] = clips
                st.session_state["video_path"] = video_path
                st.success(f"✅ Dapet {len(clips)} clip!")
                st.json(clips)

            except Exception as e:
                st.error(f"❌ Error: {e}")

# --- BAGIAN POTONG (LANJUTIN) ---
if "clips" in st.session_state:
    st.divider()
    st.header("✂️ Hasil Clip - Download")
    clips = st.session_state["clips"]
    video_path = st.session_state["video_path"]
    os.makedirs("hasil_clips", exist_ok=True)

    for i, c in enumerate(clips, 1):
        with st.expander(f"🔥 Clip {i} | Skor {c['score']} | {c['title']}", expanded=True):
            col1, col2 = st.columns(2)
            with col1:
                st.write(f"**Jam:** {c['start']} - {c['end']}")
                st.write(f"**Hook (edit sendiri):** `{c['hook_text']}`")
                st.write(f"**Hashtag:** {c['hashtags']}")
                st.write(f"**Alasan Viral:** {c['reason']}")
                st.text_area("Judul + Deskripsi (copy)", f"{c['title']}\n\n{c['description']}\n\n{c['hashtags']}", key=f"txt_{i}")
            with col2:
                # Bikin SRT
                srt_path = f"hasil_clips/clip_{i}.srt"
                lines = textwrap.wrap(c['subtitle'], width=35)
                with open(srt_path, "w", encoding="utf-8") as f:
                    for idx, line in enumerate(lines):
                        s = idx*3
                        f.write(f"{idx+1}\n00:00:{s:02d},000 --> 00:00:{s+3:02d},000\n{line}\n\n")
                with open(srt_path, "rb") as f:
                    st.download_button(f"⬇️ Download SRT Clip {i}", f, file_name=f"clip_{i}.srt", key=f"srt_{i}")

                # Potong Video BERSIH (tanpa hook nempel)
                out = f"hasil_clips/clip_{i}_BERSIH.mp4"
                if st.button(f"✂️ Potong Video Clip {i} (9:16 + SRT)", key=f"cut_{i}"):
                    with st.spinner("Motong..."):
                        vf = f"crop=ih*9/16:ih,scale=1080:1920,subtitles='{srt_path}'"
                        cmd = ["ffmpeg","-y","-ss",c['start'],"-to",c['end'],"-i",video_path,"-vf",vf,"-c:a","aac",out]
                        r = subprocess.run(cmd, capture_output=True, text=True)
                        if r.returncode==0:
                            st.success(f"Jadi: {out}")
                            st.video(out)
                            with open(out,"rb") as f:
                                st.download_button(f"⬇️ Download Video Clip {i}", f, file_name=f"clip_{i}_BERSIH.mp4", key=f"dl_{i}")
                        else:
                            st.error(r.stderr[-1000:])