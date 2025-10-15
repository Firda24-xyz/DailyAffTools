import streamlit as st
from PIL import Image
import io, os, base64, textwrap
# Gemini (Google GenAI) SDK
try:
    from google import genai
except Exception as e:
    genai = None

st.set_page_config(page_title="Dailyafftools", layout="centered", page_icon="🛍️")

# Styles
st.markdown("""
<style>
:root{
  --bg:#0f0f1a;
  --card:#1a1b2e;
  --accent:#7c3aed;
  --muted:#bdbbdc;
}
html, body, .stApp {
  background: var(--bg);
  color: #fff;
  font-family: 'Poppins', sans-serif;
}
.header {
  display:flex;
  align-items:center;
  gap:12px;
}
.logo {
  width:42px;
  height:42px;
  border-radius:8px;
  background: linear-gradient(135deg,#7c3aed,#b07aff);
  display:inline-block;
  box-shadow: 0 6px 18px rgba(124,58,237,0.25);
}
.stButton>button {
  background: var(--accent);
  color: white;
  border-radius: 8px;
  padding: 8px 12px;
  font-weight: 600;
  border: none;
}
.card {
  background: var(--card);
  padding: 18px;
  border-radius: 12px;
  box-shadow: 0 6px 24px rgba(0,0,0,0.4);
  margin-bottom: 16px;
}
.muted { color: var(--muted); font-size:13px; }
.small { font-size:13px; color:var(--muted); }
</style>
""", unsafe_allow_html=True)

# Header with logo
st.markdown('<div class="header"><div class="logo"></div><h2>Dailyafftools</h2></div>', unsafe_allow_html=True)
st.markdown("Buat konten affiliate Shopee: gabungkan foto produk + model, lalu dapatkan caption bahasa Indonesia. 🎯")

# Sidebar
with st.sidebar:
    st.header("Pengaturan")
    aspect = st.selectbox("Rasio output", ["Square (1:1)", "Portrait (9:16)", "Landscape (16:9)"])
    style = st.selectbox("Gaya visual", ["Realistic lifestyle", "3D cute", "Minimalist flatlay"])
    st.markdown("---")
    st.markdown("🔐 **Set GEMINI_API_KEY** (lebih aman di Secrets)")
    gem_key = st.text_input("GEMINI_API_KEY (opsional, for local test)", type="password")
    if gem_key:
        os.environ["GEMINI_API_KEY"] = gem_key

# Uploads
st.markdown("<div class='card'>", unsafe_allow_html=True)
st.subheader("1) Upload Foto")
prod_file = st.file_uploader("Upload foto produk (background polos lebih baik)", type=["png","jpg","jpeg"])
model_file = st.file_uploader("Upload foto model (full/half body)", type=["png","jpg","jpeg"])
st.markdown("<div class='small'>Tip: Foto produk dengan background polos + foto model yang fokus menghadap kamera menghasilkan komposisi terbaik.</div>", unsafe_allow_html=True)
st.markdown("</div>", unsafe_allow_html=True)

# Description
st.markdown("<div class='card'>", unsafe_allow_html=True)
st.subheader("2) Deskripsi Produk (singkat)")
description = st.text_area("Contoh: 'Mini crossbody bag, kulit sintetis, beige — cocok untuk outfit kasual.'", height=80)
st.markdown("</div>", unsafe_allow_html=True)

# Actions
col1, col2 = st.columns([1,1])
with col1:
    generate = st.button("Generate (Gemini)")
with col2:
    download_now = st.button("Download Last Result")

preview = st.empty()
caption_area = st.empty()

# Utils
def load_pil(file):
    if not file:
        return None
    return Image.open(io.BytesIO(file.read())).convert("RGBA")

def save_jpeg_bytes(pil_img, quality=90):
    buf = io.BytesIO()
    pil_img.convert("RGB").save(buf, format="JPEG", quality=quality)
    return buf.getvalue()

# Gemini integration helpers (uses google-genai SDK)
def make_genai_client():
    key = os.getenv("GEMINI_API_KEY")
    if not key:
        return None, "GEMINI_API_KEY environment variable not set. Set it in Streamlit Secrets or use sidebar input."
    if genai is None:
        return None, "google.genai SDK not installed. Add 'google-genai' to requirements.txt."
    try:
        client = genai.Client(api_key=key)
        return client, None
    except Exception as e:
        return None, f"Failed to create GenAI client: {e}"

def gemini_compose_images(client, model_img: Image.Image, prod_img: Image.Image, prompt_text: str):
    """
    Compose images using Gemini image-edit/multi-image fusion.
    This function calls the genai client to generate composed image.
    """
    # Prepare bytes
    model_buf = io.BytesIO()
    model_img.save(model_buf, format="PNG")
    prod_buf = io.BytesIO()
    prod_img.save(prod_buf, format="PNG")
    try:
        # Example using generate_content API (may vary depending on SDK version)
        contents = [prompt_text, ("image", model_buf.getvalue()), ("image", prod_buf.getvalue())]
        response = client.models.generate_content(model="gemini-2.5-flash-image-preview", contents=contents)
        # Parse response: find image bytes in parts
        for part in response.candidates[0].content.parts:
            if getattr(part, "inline_data", None) and getattr(part.inline_data, "data", None):
                img_bytes = part.inline_data.data
                return Image.open(io.BytesIO(img_bytes))
        return None
    except Exception as e:
        st.error(f"Gemini API error: {e}")
        return None

def gemini_generate_caption(client, description_text: str):
    prompt = f"""Buat caption promosi Shopee Affiliate dalam Bahasa Indonesia berdasarkan deskripsi produk berikut:\n\"{description_text}\"\nFormat:\n- Judul singkat (1 kalimat menarik)\n- Paragraf promosi (2-3 kalimat)\n- Hashtag relevan"""
    try:
        response = client.models.generate_content(model="gemini-1.5", contents=[prompt])
        # Extract text from response parts
        text_parts = []
        for part in response.candidates[0].content.parts:
            if getattr(part, "text", None):
                text_parts.append(part.text)
        return "\\n".join(text_parts).strip()
    except Exception as e:
        return f"(Gagal generate caption via Gemini: {e})"

# Main flow
if generate:
    if not prod_file or not model_file:
        st.warning("Upload kedua file (produk & model) dulu.")
    else:
        with st.spinner("Menghubungkan ke Gemini..."):
            model_pil = load_pil(model_file)
            prod_pil = load_pil(prod_file)
            client, err = make_genai_client()
            if err:
                st.error(err)
            else:
                prompt = f"Gabungkan produk ke tubuh model dengan gaya {style}, rasio {aspect}. Buat hasil realistis, lighting natural, cocok untuk promosi Shopee."
                composed_img = gemini_compose_images(client, model_pil, prod_pil, prompt)
                if composed_img is None:
                    st.warning("Gemini tidak mengembalikan gambar. Menampilkan preview lokal sederhana.")
                    # fallback: simple overlay
                    base = model_pil.copy()
                    prod_resized = prod_pil.resize((int(base.width*0.4), int(prod_pil.height * (base.width*0.4)/prod_pil.width)))
                    pos = (base.width - prod_resized.width - 40, base.height - prod_resized.height - 60)
                    composed = Image.new("RGBA", base.size)
                    composed.paste(base, (0,0))
                    composed.paste(prod_resized, pos, prod_resized)
                    final = composed
                else:
                    final = composed_img.convert("RGBA")
                # show and caption
                preview.image(final, use_column_width=True)
                caption = gemini_generate_caption(client, description or "Produk menarik dari Shopee")
                caption_area.text_area("Caption Shopee (Bahasa Indonesia)", value=caption, height=200)
                # save to session
                st.session_state["last_image"] = save_jpeg_bytes(final)
                st.session_state["last_caption"] = caption

if download_now:
    if "last_image" not in st.session_state:
        st.warning("Belum ada hasil. Tekan Generate dulu.")
    else:
        st.download_button("Download Gambar", data=st.session_state["last_image"], file_name="dailyaff_preview.jpg", mime="image/jpeg")
        st.download_button("Download Caption", data=st.session_state.get("last_caption",""), file_name="caption.txt", mime="text/plain")

# Footer notes
st.markdown("---")
st.markdown(textwrap.dedent("""
Catatan teknis:
- App ini terintegrasi dengan Gemini (Google GenAI). Untuk menggunakan, set GEMINI_API_KEY di Streamlit Secrets (Settings -> Secrets).
- Paket Python yang diperlukan: google-genai, streamlit, pillow
- Model gambar yang dipakai: gemini-2.5-flash-image-preview (contoh). Jika tidak tersedia di akunmu, ganti ke model lain yang aktif.
- Jika kamu butuh aku sesuaikan endpoint model / nama model agar cocok dengan akses API-mu, bilang ya — aku bantu edit kodenya.
"""))
