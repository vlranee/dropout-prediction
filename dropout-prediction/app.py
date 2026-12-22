import joblib
import pandas as pd
import streamlit as st
from pathlib import Path

st.set_page_config(page_title="Prediksi Dropout - Jaya Jaya Institut", page_icon="🎓", layout="wide")

COURSES = {
    33: "Biofuel Production Technologies", 171: "Animation and Multimedia Design",
    8014: "Social Service (evening)", 9003: "Agronomy", 9070: "Communication Design",
    9085: "Veterinary Nursing", 9119: "Informatics Engineering", 9130: "Equinculture",
    9147: "Management", 9238: "Social Service", 9254: "Tourism", 9500: "Nursing",
    9556: "Oral Hygiene", 9670: "Advertising and Marketing Management",
    9773: "Journalism and Communication", 9853: "Basic Education", 9991: "Management (evening)",
}
MODES = {
    1: "Fase 1 - kontingen umum", 2: "Ordinansi 612/93", 5: "Fase 1 - kontingen Azores",
    7: "Pemegang gelar pendidikan tinggi lain", 10: "Ordinansi 854-B/99",
    15: "Mahasiswa internasional (sarjana)", 16: "Fase 1 - kontingen Madeira",
    17: "Fase 2 - kontingen umum", 18: "Fase 3 - kontingen umum",
    26: "Ordinansi 533-A/99 (b2)", 27: "Ordinansi 533-A/99 (b3)", 39: "Usia di atas 23 tahun",
    42: "Transfer", 43: "Pindah program studi", 44: "Pemegang diploma spesialisasi teknologi",
    51: "Pindah institusi/program studi", 53: "Pemegang diploma siklus pendek",
    57: "Pindah institusi/program studi (internasional)",
}
FEATURES = [
    "Course", "Application_mode", "Age_at_enrollment", "Gender", "Admission_grade",
    "Tuition_fees_up_to_date", "Debtor", "Scholarship_holder",
    "Curricular_units_1st_sem_enrolled", "Curricular_units_1st_sem_approved", "Curricular_units_1st_sem_grade",
    "Curricular_units_2nd_sem_enrolled", "Curricular_units_2nd_sem_approved", "Curricular_units_2nd_sem_grade",
]


@st.cache_resource
def load_model():
    base = Path(__file__).parent
    return joblib.load(base / "model" / "model.joblib")


def level(p):
    if p >= 0.7:
        return "Tinggi", "🔴"
    if p >= 0.4:
        return "Sedang", "🟠"
    return "Rendah", "🟢"


def reasons(r):
    out = []
    if r["Tuition_fees_up_to_date"] == 0:
        out.append("UKT belum lancar (faktor terkuat: dropout 87% pada kelompok ini)")
    if r["Debtor"] == 1:
        out.append("Memiliki tunggakan/utang")
    if r["Curricular_units_2nd_sem_approved"] <= 2:
        out.append("Mata kuliah lulus semester 2 sangat sedikit (<= 2)")
    elif r["Curricular_units_2nd_sem_approved"] < r["Curricular_units_2nd_sem_enrolled"] / 2:
        out.append("Kurang dari separuh mata kuliah semester 2 yang lulus")
    if r["Curricular_units_1st_sem_approved"] <= 2:
        out.append("Mata kuliah lulus semester 1 sangat sedikit (<= 2)")
    if r["Scholarship_holder"] == 0 and not out:
        out.append("Tidak menerima beasiswa")
    return out


model = load_model()

st.title("🎓 Prediksi Risiko Dropout Mahasiswa")
st.caption("Jaya Jaya Institut - alat bantu untuk mengidentifikasi mahasiswa yang perlu pendampingan lebih awal.")

tab1, tab2 = st.tabs(["Prediksi satu mahasiswa", "Prediksi banyak mahasiswa (CSV)"])

with tab1:
    with st.form("form"):
        st.subheader("Data mahasiswa")
        c1, c2, c3 = st.columns(3)
        course = c1.selectbox("Program studi", list(COURSES), format_func=COURSES.get, index=list(COURSES).index(9119))
        mode = c2.selectbox("Jalur masuk", list(MODES), format_func=MODES.get)
        gender = c3.radio("Jenis kelamin", [0, 1], format_func=lambda x: "Perempuan" if x == 0 else "Laki-laki", horizontal=True)
        c1, c2 = st.columns(2)
        age = c1.number_input("Usia saat masuk", 16, 70, 20)
        adm = c2.number_input("Nilai masuk (95-190)", 90.0, 200.0, 126.0, step=0.5)

        st.subheader("Keuangan")
        c1, c2, c3 = st.columns(3)
        fees = c1.radio("UKT lancar?", [1, 0], format_func=lambda x: "Ya" if x else "Tidak", horizontal=True)
        debt = c2.radio("Punya utang/tunggakan?", [0, 1], format_func=lambda x: "Ya" if x else "Tidak", horizontal=True)
        sch = c3.radio("Penerima beasiswa?", [0, 1], format_func=lambda x: "Ya" if x else "Tidak", horizontal=True)

        st.subheader("Akademik")
        a, b = st.columns(2)
        with a:
            st.markdown("**Semester 1**")
            e1 = st.number_input("MK diambil (sem 1)", 0, 30, 6)
            p1 = st.number_input("MK lulus (sem 1)", 0, 30, 5)
            g1 = st.number_input("Rata-rata nilai (sem 1, 0-20)", 0.0, 20.0, 12.0, step=0.1)
        with b:
            st.markdown("**Semester 2**")
            e2 = st.number_input("MK diambil (sem 2)", 0, 30, 6)
            p2 = st.number_input("MK lulus (sem 2)", 0, 30, 5)
            g2 = st.number_input("Rata-rata nilai (sem 2, 0-20)", 0.0, 20.0, 12.0, step=0.1)
        submit = st.form_submit_button("Prediksi", type="primary", use_container_width=True)

    if submit:
        if p1 > e1 or p2 > e2:
            st.error("Jumlah mata kuliah lulus tidak boleh melebihi jumlah yang diambil.")
        else:
            row = pd.DataFrame([[course, mode, age, gender, adm, fees, debt, sch, e1, p1, g1, e2, p2, g2]], columns=FEATURES)
            prob = float(model.predict_proba(row)[0, 1])
            lvl, icon = level(prob)
            m1, m2 = st.columns(2)
            m1.metric("Skor risiko dropout", f"{prob:.0%}")
            m2.metric("Level risiko", f"{icon} {lvl}")
            st.progress(min(prob, 1.0))
            rs = reasons(row.iloc[0])
            if lvl != "Rendah":
                st.warning("Mahasiswa ini disarankan mendapat pendampingan.")
            if rs:
                st.markdown("**Faktor yang perlu diperhatikan:**")
                for x in rs:
                    st.markdown(f"- {x}")
            st.caption("Skor ini dipakai untuk mengurutkan prioritas pendampingan, bukan peluang dropout yang pasti. "
                       "Level: Tinggi >= 70%, Sedang 40-70%, Rendah < 40%.")

with tab2:
    st.write("Unggah CSV dengan kolom: " + ", ".join(FEATURES))
    f = st.file_uploader("File CSV", type="csv")
    if f is not None:
        try:
            data = pd.read_csv(f, sep=None, engine="python", encoding="utf-8-sig")
            missing = [c for c in FEATURES if c not in data.columns]
            if missing:
                st.error("Kolom belum lengkap: " + ", ".join(missing))
            else:
                res = data.copy()
                res["Skor_Risiko"] = model.predict_proba(data[FEATURES])[:, 1].round(3)
                res["Level_Risiko"] = res["Skor_Risiko"].map(lambda p: level(p)[0])
                st.dataframe(res.sort_values("Skor_Risiko", ascending=False), use_container_width=True)
                st.download_button("Unduh hasil (CSV)", res.to_csv(index=False).encode(), "hasil_prediksi.csv", "text/csv")
        except Exception as e:
            st.error(f"File tidak dapat dibaca: {e}")
