from __future__ import annotations
import pandas as pd
import streamlit as st
from datetime import datetime
from parser import parse_multiple
from logic import (
    docs_to_frames, consolidate_for_review, recalc_from_review,
    compute_summary, earliest_eta
)
from storage import (
    load_single_df, load_pair_df, save_single_df, save_pair_df,
    import_single, import_pair
)
from workbook_builder import build_workbook_bytes

from PIL import Image
import base64

APP_ICON = Image.open("app_icon.png")
st.set_page_config(page_title="ASN Scanner", page_icon=APP_ICON, layout="wide")

st.markdown("""
<style>
.block-container {padding-top: 1.2rem; padding-bottom: 2rem; max-width: 1400px;}
.app-shell {background: linear-gradient(180deg,#1f7aff 0%,#3f8cff 100%); border-radius:28px; padding:24px; color:white; margin-bottom:18px;}
.metric-card {background:white; border-radius:24px; padding:18px; box-shadow:0 10px 30px rgba(23,43,77,.08); border:1px solid #eef2f7;}
.small-title {font-size:12px; color:#6b7280; text-transform:uppercase; letter-spacing:.08em;}
.big-num {font-size:28px; font-weight:700; color:#111827;}
.section-title {font-size:20px; font-weight:700; color:#0f172a; margin:6px 0 14px 0;}
.stTabs [data-baseweb="tab-list"] {gap: 10px;}
.stTabs [data-baseweb="tab"] {height: 46px; border-radius: 999px; background: #f3f6fb; padding-left: 18px; padding-right: 18px;}
.stTabs [aria-selected="true"] {background: #1f7aff !important; color: white !important;}
div[data-testid="stDataFrame"], div[data-testid="stDataEditor"] {border-radius:16px; overflow:hidden; border:1px solid #e5e7eb;}
</style>
""", unsafe_allow_html=True)

if "headers_df" not in st.session_state:
    st.session_state.headers_df = pd.DataFrame()
if "raw_lines_df" not in st.session_state:
    st.session_state.raw_lines_df = pd.DataFrame()
if "review_df" not in st.session_state:
    st.session_state.review_df = pd.DataFrame()

single_df = load_single_df()
pair_df = load_pair_df()
summary = compute_summary(st.session_state.review_df, st.session_state.headers_df)

ICON_B64 = base64.b64encode(open("app_icon.png","rb").read()).decode()

st.markdown(f"""
<div class="app-shell">
  <div style="display:flex; align-items:center; gap:16px;">
    <img src="data:image/png;base64,{ICON_B64}" style="width:72px;height:72px;border-radius:18px;box-shadow:0 8px 24px rgba(0,0,0,.18);" />
    <div>
      <div style="font-size:14px; opacity:.9;">ASN Scanner</div>
      <div style="font-size:32px; font-weight:800; margin-top:4px;">Dashboard</div>
      <div style="margin-top:8px; opacity:.92;">Upload PDF, kiểm tra dữ liệu trên bảng, chỉnh sửa trực tiếp rồi xuất Excel theo form chuẩn.</div>
    </div>
  </div>
</div>
""", unsafe_allow_html=True)

m1, m2, m3, m4 = st.columns(4)
for col, title, val in [
    (m1, "Total ASN", summary["total_asn"]),
    (m2, "CPT", summary["cpt"]),
    (m3, "OP", summary["op"]),
    (m4, "GP", summary["gp"]),
]:
    with col:
        st.markdown(f'<div class="metric-card"><div class="small-title">{title}</div><div class="big-num">{val}</div></div>', unsafe_allow_html=True)

m5, m6, m7, m8 = st.columns(4)
for col, title, val in [
    (m5, "Unique Item + Rev", summary["unique_items"]),
    (m6, "Total Quantity", summary["total_qty"]),
    (m7, "Total Cartons", summary["total_cartons"]),
    (m8, "Missing Packing", summary["missing_packing"]),
]:
    with col:
        st.markdown(f'<div class="metric-card"><div class="small-title">{title}</div><div class="big-num">{val}</div></div>', unsafe_allow_html=True)

tab1, tab2, tab3, tab4 = st.tabs(["📥 Scan & Load", "🧾 Review Table", "📦 Packing Master", "📤 Export Excel"])

with tab1:
    st.markdown('<div class="section-title">Upload Delivery Note PDF</div>', unsafe_allow_html=True)
    files = st.file_uploader("Chọn nhiều PDF gốc", type=["pdf"], accept_multiple_files=True, key="pdf_uploader")
    c1, c2 = st.columns([1,1])
    with c1:
        if st.button("Parse PDF", use_container_width=True, type="primary"):
            if not files:
                st.warning("Bạn chưa chọn file PDF.")
            else:
                parsed = parse_multiple([(f.name, f.read()) for f in files])
                headers_df, raw_lines_df = docs_to_frames(parsed)
                st.session_state.headers_df = headers_df
                st.session_state.raw_lines_df = raw_lines_df
                st.session_state.review_df = consolidate_for_review(raw_lines_df, load_single_df(), load_pair_df())
                st.success(f"Đã đọc {len(headers_df)} ASN.")
    with c2:
        if st.button("Reset Session", use_container_width=True):
            st.session_state.headers_df = pd.DataFrame()
            st.session_state.raw_lines_df = pd.DataFrame()
            st.session_state.review_df = pd.DataFrame()
            st.success("Đã xóa dữ liệu phiên hiện tại.")

    if not st.session_state.headers_df.empty:
        st.markdown('<div class="section-title">Danh sách ASN đã đọc</div>', unsafe_allow_html=True)
        st.dataframe(st.session_state.headers_df[["ASN No","Batch","ETA","File Name"]], use_container_width=True, hide_index=True)

with tab2:
    st.markdown('<div class="section-title">Review / Edit Table</div>', unsafe_allow_html=True)
    if st.session_state.review_df.empty:
        st.info("Upload và parse PDF trước để hiện bảng dữ liệu.")
    else:
        st.caption("Bạn có thể sửa bất kỳ nội dung nào. Sau khi sửa, bấm Recalculate để app tính lại Packing / Cartons / Warning.")
        editable_cols = ["ASN No","PO No","Item No","Rev","Quantity","Uom","Net Weight (KG)","SO No","Invoice No","Line No","Packing Size","Note"]
        review_input = st.session_state.review_df.copy()
        edited = st.data_editor(
            review_input[editable_cols + ["Full Cartons","Loose Qty","Total Cartons"]],
            use_container_width=True,
            num_rows="dynamic",
            hide_index=True,
            disabled=["Full Cartons","Loose Qty","Total Cartons"],
            column_config={
                "ASN No": st.column_config.TextColumn(width="medium"),
                "PO No": st.column_config.TextColumn(width="medium"),
                "Item No": st.column_config.TextColumn(width="medium"),
                "Rev": st.column_config.TextColumn(width="small"),
                "Quantity": st.column_config.NumberColumn(format="%d"),
                "Uom": st.column_config.TextColumn(width="small"),
                "Net Weight (KG)": st.column_config.NumberColumn(format="%.4f"),
                "SO No": st.column_config.TextColumn(width="medium"),
                "Invoice No": st.column_config.TextColumn(width="medium"),
                "Line No": st.column_config.TextColumn(width="medium"),
                "Packing Size": st.column_config.NumberColumn(format="%d"),
                "Note": st.column_config.TextColumn(width="medium"),
                "Full Cartons": st.column_config.NumberColumn(format="%d"),
                "Loose Qty": st.column_config.NumberColumn(format="%d"),
                "Total Cartons": st.column_config.NumberColumn(format="%d"),
            },
            key="review_editor",
        )

        c1, c2, c3 = st.columns([1,1,2])
        with c1:
            if st.button("Recalculate", type="primary", use_container_width=True):
                base = edited.copy()
                # merge hidden helper cols back if still aligned
                helper = st.session_state.review_df[["_Line Type","_Calc"]] if {"_Line Type","_Calc"}.issubset(st.session_state.review_df.columns) and len(st.session_state.review_df)==len(base) else pd.DataFrame()
                if not helper.empty:
                    base = pd.concat([base.reset_index(drop=True), helper.reset_index(drop=True)], axis=1)
                st.session_state.review_df = recalc_from_review(base, load_single_df(), load_pair_df())
                st.success("Đã tính lại dữ liệu.")
        with c2:
            if st.button("Apply edited values", use_container_width=True):
                base = edited.copy()
                helper = st.session_state.review_df[["_Line Type","_Calc"]] if {"_Line Type","_Calc"}.issubset(st.session_state.review_df.columns) and len(st.session_state.review_df)==len(base) else pd.DataFrame()
                if not helper.empty:
                    base = pd.concat([base.reset_index(drop=True), helper.reset_index(drop=True)], axis=1)
                st.session_state.review_df = base
                st.success("Đã lưu thay đổi tạm thời.")
        st.dataframe(
            st.session_state.review_df[st.session_state.review_df["Note"].fillna("")=="No Packing"][["ASN No","Item No","Rev","Quantity","Note"]],
            use_container_width=True, hide_index=True
        )

with tab3:
    st.markdown('<div class="section-title">Packing Master</div>', unsafe_allow_html=True)
    sub1, sub2 = st.tabs(["Single Packing", "Pair Packing"])

    with sub1:
        st.caption("Packing đơn: Item | Rev | Qty")
        u1 = st.file_uploader("Import Excel/CSV single packing", type=["xlsx","csv"], key="single_import")
        ic1, ic2 = st.columns(2)
        with ic1:
            if st.button("Append Single Import", use_container_width=True):
                if u1:
                    single_df = import_single(u1.read(), u1.name, mode="append")
                    st.success("Đã import thêm Single Packing.")
                    if not st.session_state.review_df.empty:
                        st.session_state.review_df = recalc_from_review(st.session_state.review_df, single_df, load_pair_df())
                else:
                    st.warning("Chưa chọn file import.")
        with ic2:
            if st.button("Replace Single Master", use_container_width=True):
                if u1:
                    single_df = import_single(u1.read(), u1.name, mode="replace")
                    st.success("Đã thay thế toàn bộ Single Packing Master.")
                    if not st.session_state.review_df.empty:
                        st.session_state.review_df = recalc_from_review(st.session_state.review_df, single_df, load_pair_df())
                else:
                    st.warning("Chưa chọn file import.")
        single_edit = st.data_editor(load_single_df(), use_container_width=True, num_rows="dynamic", hide_index=True, key="single_master_editor")
        if st.button("Save Single Master", use_container_width=True):
            save_single_df(single_edit)
            st.success("Đã lưu Single Packing Master.")
            if not st.session_state.review_df.empty:
                st.session_state.review_df = recalc_from_review(st.session_state.review_df, load_single_df(), load_pair_df())

    with sub2:
        st.caption("Packing mã đôi: Item A | Rev A | Item B | Rev B | Qty")
        u2 = st.file_uploader("Import Excel/CSV pair packing", type=["xlsx","csv"], key="pair_import")
        pc1, pc2 = st.columns(2)
        with pc1:
            if st.button("Append Pair Import", use_container_width=True):
                if u2:
                    pair_df = import_pair(u2.read(), u2.name, mode="append")
                    st.success("Đã import thêm Pair Packing.")
                    if not st.session_state.review_df.empty:
                        st.session_state.review_df = recalc_from_review(st.session_state.review_df, load_single_df(), pair_df)
                else:
                    st.warning("Chưa chọn file import.")
        with pc2:
            if st.button("Replace Pair Master", use_container_width=True):
                if u2:
                    pair_df = import_pair(u2.read(), u2.name, mode="replace")
                    st.success("Đã thay thế toàn bộ Pair Packing Master.")
                    if not st.session_state.review_df.empty:
                        st.session_state.review_df = recalc_from_review(st.session_state.review_df, load_single_df(), pair_df)
                else:
                    st.warning("Chưa chọn file import.")
        pair_edit = st.data_editor(load_pair_df(), use_container_width=True, num_rows="dynamic", hide_index=True, key="pair_master_editor")
        if st.button("Save Pair Master", use_container_width=True):
            save_pair_df(pair_edit)
            st.success("Đã lưu Pair Packing Master.")
            if not st.session_state.review_df.empty:
                st.session_state.review_df = recalc_from_review(st.session_state.review_df, load_single_df(), load_pair_df())

with tab4:
    st.markdown('<div class="section-title">Export Excel</div>', unsafe_allow_html=True)
    if st.session_state.headers_df.empty or st.session_state.review_df.empty:
        st.info("Chưa có dữ liệu để export.")
    else:
        eta = earliest_eta(st.session_state.headers_df)
        file_name = f"ASN_{eta[:10]}.xlsx" if eta else f"ASN_{datetime.now().strftime('%Y-%m-%d')}.xlsx"
        st.write(f"ETA sớm nhất: **{eta or 'N/A'}**")
        out_bytes = build_workbook_bytes(
            st.session_state.headers_df,
            st.session_state.raw_lines_df,
            st.session_state.review_df
        )
        st.download_button(
            "Export Excel",
            data=out_bytes,
            file_name=file_name,
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            use_container_width=True,
            type="primary",
        )
