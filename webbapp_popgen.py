import os
import streamlit as st
from PIL import Image, ImageDraw, ImageFont
import io

# --- KONFIGURASI HALAMAN ---
st.set_page_config(
    page_title="Arafah POP Generator - Web Edition",
    page_icon="🎯",
    layout="wide"
)

# --- FUNGSI PEMBANTU FONT ---
def load_specific_font(font_family, size, bold=False):
    """Memuat font dengan cerdas (Mendukung font sistem lokal atau fallback ke DejaVu/Default di server Linux)"""
    font_name_lower = font_family.lower().replace(" ", "")
    
    # Mapping nama font umum ke file font standar yang biasanya ada di server Linux (Streamlit Cloud)
    linux_font_map = {
        "arial": "DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf",
        "impact": "DejaVuSansMono-Bold.ttf",
        "times new roman": "DejaVuSerif-Bold.ttf" if bold else "DejaVuSerif.ttf",
        "sans-serif": "DejaVuSans.ttf",
        "monospace": "DejaVuSansMono.ttf"
    }
    
    # Coba load file .ttf lokal terlebih dahulu (jika Anda menaruh file arial.ttf / impact.ttf di folder repository)
    try:
        if bold and font_name_lower == "arial":
            return ImageFont.truetype("arialbd.ttf", size)
        return ImageFont.truetype(f"{font_name_lower}.ttf", size)
    except IOError:
        # Jika gagal, coba mapping ke font Linux standar server
        try:
            fallback_font = linux_font_map.get(font_name_lower, "DejaVuSans.ttf")
            return ImageFont.truetype(fallback_font, size)
        except IOError:
            # Jika semua gagal, gunakan font bawaan Pillow
            return ImageFont.load_default()


def generate_image_core(template_choice, text_promo, product_name, old_price_raw, new_price_raw, period_text,
                        font_main, font_price, color_promo, color_product, color_old, color_new, color_period,
                        sizes, offsets):
    """Fungsi inti untuk memproses gambar berdasarkan input dari UI Streamlit"""
    
    template_map = {
        "Layout 1 (Kuning Garis)": "DESIGN-1.png",
        "Layout 2 (Kuning Sunburst)": "DESIGN-2.png",
        "Layout 3 (Kuning Polos)": "DESIGN-3.png",
        "Layout 4 (Hijau Fresh / Ramadhan)": "DESIGN-4.png",
        "Layout 5 (Spesial Kemerdekaan)": "DESIGN-5.png",
    }
    
    filename = template_map.get(template_choice, "DESIGN-1.png")
    
    if not os.path.exists(filename):
        return None, f"File template '{filename}' tidak ditemukan di server! Pastikan file gambar ini sudah di-upload ke GitHub Anda."

    try:
        img = Image.open(filename)
        width, height = img.size
        draw = ImageDraw.Draw(img)

        # Load Fonts
        font_promo = load_specific_font(font_main, sizes['promo'], bold=True)
        font_product = load_specific_font(font_main, sizes['product'], bold=True)
        font_old_price = load_specific_font(font_price, sizes['old'], bold=True)
        font_new_price = load_specific_font(font_price, sizes['new'], bold=True)
        font_period = load_specific_font(font_main, sizes['period'], bold=True)

        # 1. Teks PROMO !! 
        if text_promo:
            promo_w = draw.textlength(text_promo, font=font_promo)
            promo_x, promo_y = ((width - promo_w) / 2) + offsets['promo_x'], 120 + offsets['promo_y']
            draw.text((promo_x + 5, promo_y + 5), text_promo, fill="#333333", font=font_promo)
            draw.text((promo_x, promo_y), text_promo, fill=color_promo, font=font_promo)

        # 2. Nama Produk
        if product_name:
            words = product_name.split()
            lines, current_line = [], ""
            max_chars = 15  
            for word in words:
                if len(current_line + " " + word) <= max_chars:
                    current_line += (" " if current_line else "") + word
                else:
                    lines.append(current_line)
                    current_line = word
            lines.append(current_line)

            base_y = 330 if "Garis" in template_choice or "Polos" in template_choice or "Kemerdekaan" in template_choice else 340
            current_y = base_y + offsets['prod_y']
            for line in lines:
                prod_x = ((width - draw.textlength(line, font=font_product)) / 2) + offsets['prod_x']
                draw.text((prod_x, current_y), line, fill=color_product, font=font_product)
                current_y += (sizes['product'] + 15)

        # 3. Otomatisasi Posisi Harga Berdasarkan Tipe Layout
        is_layout_type_1 = any(x in template_choice for x in ["Layout 1", "Layout 3", "Layout 5"])
        
        if is_layout_type_1:
            center_x = 480       
            base_old_y = 560     
            base_new_y = 640     
        else:  
            center_x = 510       
            base_old_y = 570     
            base_new_y = 660     

        final_old_y = base_old_y + offsets['old_y']
        final_new_y = base_new_y + offsets['new_y']
        strike_offset_y = final_old_y + (sizes['old'] // 2) + 5

        # Cetak Harga Lama (Coret)
        if old_price_raw:
            old_price = f"RP. {old_price_raw}"
            old_w = draw.textlength(old_price, font=font_old_price)
            old_x = center_x - (old_w / 2) + offsets['old_x']
            draw.text((old_x, final_old_y), old_price, fill=color_old, font=font_old_price)
            draw.line([(old_x - 8, strike_offset_y), (old_x + old_w + 8, strike_offset_y)], fill=color_old, width=6)

        # Cetak Harga Promo Baru
        if new_price_raw:
            new_price = f"RP. {new_price_raw}"
            new_w = draw.textlength(new_price, font=font_new_price)
            new_x = center_x - (new_w / 2) + offsets['new_x']
            draw.text((new_x, final_new_y), new_price, fill=color_new, font=font_new_price)

        # 4. Cetak Teks Periode Promo (Bawah)
        if period_text:
            period_w = draw.textlength(period_text, font=font_period)
            base_period_y = height - 230  
            period_x = ((width - period_w) / 2) + offsets['period_x']
            period_y = base_period_y + offsets['period_y']
            draw.text((period_x, period_y), period_text, fill=color_period, font=font_period)

        return img, None
    except Exception as e:
        return None, str(e)


# --- INTERFACE UTAMA STREAMLIT ---
st.title("🏪 ARAFAH POP GENERATOR - Web Pro Edition")
st.write("Modifikasi teks, ukuran, warna, dan posisi label cetak harga secara real-time langsung melalui browser.")

# Pembuatan layout 2 kolom (Kiri Panel Kontrol, Kanan Live Preview)
col_control, col_preview = st.columns([1.3, 1])

with col_control:
    st.subheader("🛠️ Pengaturan Konten & Tampilan")
    
    # Dropdowns Pengaturan Awal
    c1, c2, c3 = st.columns(3)
    with c1:
        template_choice = st.selectbox("Template Layout", [
            "Layout 1 (Kuning Garis)", 
            "Layout 2 (Kuning Sunburst)", 
            "Layout 3 (Kuning Polos)", 
            "Layout 4 (Hijau Fresh / Ramadhan)", 
            "Layout 5 (Spesial Kemerdekaan)"
        ])
    with c2:
        font_main = st.selectbox("Font Utama", ["Arial", "Times New Roman", "Sans-Serif"])
    with c3:
        font_price = st.selectbox("Font Harga", ["Impact", "Arial", "Monospace"])

    st.divider()

    # Fungsi makro generator baris input kontrol agar hemat space
    def render_input_row(label, default_text, default_color, default_size):
        st.markdown(f"**{label}**")
        cx1, cx2, cx3, cx4, cx5 = st.columns([2.5, 1, 1, 1, 1])
        with cx1:
            text = st.text_input(label, default_text, label_visibility="collapsed", key=f"txt_{label}")
        with cx2:
            color = st.color_picker("Warna", default_color, label_visibility="collapsed", key=f"col_{label}")
        with cx3:
            size = st.number_input("Ukuran", min_value=10, max_value=300, value=default_size, key=f"size_{label}")
        with cx4:
            ox = st.number_input("Geser X", min_value=-500, max_value=500, value=0, key=f"ox_{label}")
        with cx5:
            oy = st.number_input("Geser Y", min_value=-500, max_value=500, value=0, key=f"oy_{label}")
        return text, color, size, ox, oy

    # Render kontrol per baris data teks
    t_promo, c_promo, s_promo, ox_promo, oy_promo = render_input_row("Teks Judul Promo", "PROMO !!", "#CC0000", 115)
    st.write("")
    t_prod, c_prod, s_prod, ox_prod, oy_prod = render_input_row("Nama Produk", "MIE SEDAAP", "#000000", 65)
    st.write("")
    t_old, c_old, s_old, ox_old, oy_old = render_input_row("Harga Lama (Tanpa Rp)", "3333", "#FFFFFF", 55)
    st.write("")
    t_new, c_new, s_new, ox_new, oy_new = render_input_row("Harga Baru (Tanpa Rp)", "2222", "#FFD700", 105)
    st.write("")
    t_period, c_period, s_period, ox_period, oy_period = render_input_row("Periode Promo (Bawah)", "PERIODE: 1 - 15 JULI 2026", "#000000", 40)

    # Mempersiapkan bungkusan data parameter
    sizes = {'promo': s_promo, 'product': s_prod, 'old': s_old, 'new': s_new, 'period': s_period}
    offsets = {
        'promo_x': ox_promo, 'promo_y': oy_promo, 'prod_x': ox_prod, 'prod_y': oy_prod,
        'old_x': ox_old, 'old_y': oy_old, 'new_x': ox_new, 'new_y': oy_new, 'period_x': ox_period, 'period_y': oy_period
    }

with col_preview:
    st.subheader("🖼️ Live Preview & Download")
    
    # Jalankan core engine gambar secara real-time
    img_result, error = generate_image_core(
        template_choice, t_promo, t_prod.upper(), t_old.strip().replace(',', '.'), t_new.strip().replace(',', '.'), t_period.upper(),
        font_main, font_price, c_promo, c_prod, c_old, c_new, c_period,
        sizes, offsets
    )
    
    if error:
        st.error(error)
    elif img_result:
        # Tampilkan preview gambar hasil render di web
        st.image(img_result, caption="Pratinjau Label Promo", use_container_width=True)
        
        # Konversi objek PIL Image ke file byte buffer di memori RAM agar bisa didownload via browser
        buf = io.BytesIO()
        img_result.save(buf, format="PNG")
        byte_im = buf.getvalue()
        
        # Bersihkan nama file dari karakter aneh
        safe_filename = "".join([c for c in t_prod if c.isalnum() or c.isspace()]).strip().replace(' ', '_')
        
        # Tombol Download Streamlit
        st.download_button(
            label="📥 DOWNLOAD GAMBAR HASIL DESAIN (PNG)",
            data=byte_im,
            file_name=f"PROMO_{safe_filename or 'POP'}.png",
            mime="image/png",
            use_container_width=True
        )