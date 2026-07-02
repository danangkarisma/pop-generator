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

# --- ENGINE PEMUATAN FONT FISIK ---
def load_custom_font(font_selection, size):
    """Memuat file font lokal .ttf yang diupload ke github secara presisi"""
    # Mapping dropdown ke nama file font asli yang wajib di-upload ke GitHub
    font_file_map = {
        "Impact Heavy (Rekomendasi Harga)": "impact.ttf",
        "Arial Bold (Standar Tegas)": "arialbd.ttf",
        "Montserrat Black (Modern Tebal)": "Montserrat-Black.ttf",
        "Bebas Neue (Ramping Tinggi)": "BebasNeue-Regular.ttf",
        "Poppins Bold (Populer Bulat)": "Poppins-Bold.ttf"
    }
    
    font_filename = font_file_map.get(font_selection, "arialbd.ttf")
    
    if os.path.exists(font_filename):
        try:
            return ImageFont.truetype(font_filename, size)
        except Exception:
            pass
            
    # Fallback darurat jika user belum upload file font ke GitHub
    return ImageFont.load_default()


def generate_image_core(template_choice, text_promo, product_name, old_price_raw, new_price_raw, period_text,
                        font_main, font_price, color_promo, color_product, color_old, color_new, color_period,
                        sizes, offsets):
    """Fungsi inti dengan kalkulasi bounding box baru agar teks besar tidak pecah"""
    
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

        # Muat Font Kustom dengan Ukuran Asli sesuai GUI
        font_promo_obj = load_custom_font(font_main, sizes['promo'])
        font_product_obj = load_custom_font(font_main, sizes['product'])
        font_old_price_obj = load_custom_font(font_price, sizes['old'])
        font_new_price_obj = load_custom_font(font_price, sizes['new'])
        font_period_obj = load_custom_font(font_main, sizes['period'])

        # 1. Teks PROMO !! 
        if text_promo:
            promo_w = draw.textlength(text_promo, font=font_promo_obj)
            promo_x, promo_y = ((width - promo_w) / 2) + offsets['promo_x'], 120 + offsets['promo_y']
            draw.text((promo_x + 5, promo_y + 5), text_promo, fill="#333333", font=font_promo_obj)
            draw.text((promo_x, promo_y), text_promo, fill=color_promo, font=font_promo_obj)

        # 2. Nama Produk (Multi-line auto wrap)
        if product_name:
            words = product_name.split()
            lines, current_line = [], ""
            max_chars = 12  # Dipersempit agar tulisan besar aman tidak keluar kertas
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
                prod_w = draw.textlength(line, font=font_product_obj)
                prod_x = ((width - prod_w) / 2) + offsets['prod_x']
                draw.text((prod_x, current_y), line, fill=color_product, font=font_product_obj)
                current_y += (sizes['product'] + 15)

        # 3. Otomatisasi Posisi Harga Berdasarkan Tipe Layout
        is_layout_type_1 = any(x in template_choice for x in ["Layout 1", "Layout 3", "Layout 5"])
        
        if is_layout_type_1:
            center_x = 480       
            base_old_y = 560     
            base_new_y = 660     
        else:  
            center_x = 510       
            base_old_y = 570     
            base_new_y = 680     

        final_old_y = base_old_y + offsets['old_y']
        final_new_y = base_new_y + offsets['new_y']
        strike_offset_y = final_old_y + (sizes['old'] // 2) + 5

        # Cetak Harga Lama (Coret)
        if old_price_raw:
            old_price = f"RP. {old_price_raw}"
            old_w = draw.textlength(old_price, font=font_old_price_obj)
            old_x = center_x - (old_w / 2) + offsets['old_x']
            draw.text((old_x, final_old_y), old_price, fill=color_old, font=font_old_price_obj)
            draw.line([(old_x - 10, strike_offset_y), (old_x + old_w + 10, strike_offset_y)], fill=color_old, width=8)

        # Cetak Harga Promo Baru
        if new_price_raw:
            new_price = f"RP. {new_price_raw}"
            new_w = draw.textlength(new_price, font=font_new_price_obj)
            new_x = center_x - (new_w / 2) + offsets['new_x']
            draw.text((new_x, final_new_y), new_price, fill=color_new, font=font_new_price_obj)

        # 4. Cetak Teks Periode Promo (Bawah)
        if period_text:
            period_w = draw.textlength(period_text, font=font_period_obj)
            base_period_y = height - 230  
            period_x = ((width - period_w) / 2) + offsets['period_x']
            period_y = base_period_y + offsets['period_y']
            draw.text((period_x, period_y), period_text, fill=color_period, font=font_period_obj)

        return img, None
    except Exception as e:
        return None, str(e)


# --- INTERFACE UTAMA STREAMLIT ---
st.title("🏪 ARAFAH POP GENERATOR - Web Pro Edition")
st.write("Modifikasi teks, ukuran, warna, dan posisi label cetak harga secara real-time langsung melalui browser.")

col_control, col_preview = st.columns([1.3, 1])

with col_control:
    st.subheader("🛠️ Pengaturan Konten & Tampilan")
    
    font_options = [
        "Arial Bold (Standar Tegas)",
        "Impact Heavy (Rekomendasi Harga)",
        "Montserrat Black (Modern Tebal)",
        "Bebas Neue (Ramping Tinggi)",
        "Poppins Bold (Populer Bulat)"
    ]

    c1, c2, c3 = st.columns(3)
    with c1:
        template_choice = st.selectbox("Template Layout", [
            "Layout 1 (Kuning Garis)", "Layout 2 (Kuning Sunburst)", 
            "Layout 3 (Kuning Polos)", "Layout 4 (Hijau Fresh / Ramadhan)", "Layout 5 (Spesial Kemerdekaan)"
        ])
    with c2:
        font_main = st.selectbox("Font Utama (Teks)", font_options, index=0)
    with c3:
        font_price = st.selectbox("Font Angka (Harga)", font_options, index=1)

    st.divider()

    def render_input_row(label, default_text, default_color, default_size):
        st.markdown(f"**{label}**")
        cx1, cx2, cx3, cx4, cx5 = st.columns([2.5, 1, 1, 1, 1])
        with cx1:
            text = st.text_input(label, default_text, label_visibility="collapsed", key=f"txt_{label}")
        with cx2:
            color = st.color_picker("Warna", default_color, label_visibility="collapsed", key=f"col_{label}")
        with cx3:
            size = st.number_input("Ukuran", min_value=10, max_value=400, value=default_size, step=5, key=f"size_{label}")
        with cx4:
            ox = st.number_input("Geser X", min_value=-500, max_value=500, value=0, key=f"ox_{label}")
        with cx5:
            oy = st.number_input("Geser Y", min_value=-500, max_value=500, value=0, key=f"oy_{label}")
        return text, color, size, ox, oy

    # Render baris kontrol dengan default ukuran font besar bawaan aslinya
    t_promo, c_promo, s_promo, ox_promo, oy_promo = render_input_row("Teks Judul Promo", "PROMO !!", "#CC0000", 115)
    st.write("")
    t_prod, c_prod, s_prod, ox_prod, oy_prod = render_input_row("Nama Produk", "MIE SEDAAP GORENG", "#000000", 65)
    st.write("")
    t_old, c_old, s_old, ox_old, oy_old = render_input_row("Harga Lama (Tanpa Rp)", "3.500", "#999999", 55)
    st.write("")
    t_new, c_new, s_new, ox_new, oy_new = render_input_row("Harga Baru (Tanpa Rp)", "2.900", "#CC0000", 120)
    st.write("")
    t_period, c_period, s_period, ox_period, oy_period = render_input_row("Periode Promo (Bawah)", "PERIODE: 1 - 15 JULI 2026", "#000000", 40)

    sizes = {'promo': s_promo, 'product': s_prod, 'old': s_old, 'new': s_new, 'period': s_period}
    offsets = {
        'promo_x': ox_promo, 'promo_y': oy_promo, 'prod_x': ox_prod, 'prod_y': oy_prod,
        'old_x': ox_old, 'old_y': oy_old, 'new_x': ox_new, 'new_y': oy_new, 'period_x': ox_period, 'period_y': oy_period
    }

with col_preview:
    st.subheader("🖼️ Live Preview & Download")
    
    img_result, error = generate_image_core(
        template_choice, t_promo, t_prod.upper(), t_old.strip().replace(',', '.'), t_new.strip().replace(',', '.'), t_period.upper(),
        font_main, font_price, c_promo, c_prod, c_old, c_new, c_period,
        sizes, offsets
    )
    
    if error:
        st.error(error)
    elif img_result:
        st.image(img_result, caption="Pratinjau Label Promo", use_container_width=True)
        
        buf = io.BytesIO()
        img_result.save(buf, format="PNG")
        byte_im = buf.getvalue()
        
        safe_filename = "".join([c for c in t_prod if c.isalnum() or c.isspace()]).strip().replace(' ', '_')
        st.download_button(
            label="📥 DOWNLOAD GAMBAR HASIL DESAIN (PNG)",
            data=byte_im,
            file_name=f"PROMO_{safe_filename or 'POP'}.png",
            mime="image/png",
            use_container_width=True
        )