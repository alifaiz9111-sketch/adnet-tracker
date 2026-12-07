from datetime import date
import pandas as pd
import streamlit as st
from database import supabase, get_job_items, log_audit

_NOCTURNE_25_CSS = """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');

    :root {
        --n25-bg: #0F172A;
        --n25-panel: #1E293B;
        --n25-card: #111827;
        --n25-border: #334155;
        --n25-text: #E5E7EB;
        --n25-text-strong: #F9FAFB;
        --n25-muted: #94A3B8;
        --n25-label: #CBD5E1;
        --n25-blue: #2563EB;
        --n25-info: #60A5FA;
        --n25-green: #22C55E;
        --n25-amber: #F59E0B;
        --n25-red: #EF4444;
        --n25-radius: 25px;
    }

    .stApp,
    div[data-testid="stAppViewContainer"],
    div[data-testid="stAppViewContainer"] .main,
    div[data-testid="stHeader"] {
        background-color: var(--n25-bg) !important;
        color: var(--n25-text) !important;
        font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif !important;
        font-size: 14px !important;
    }

    section[data-testid="stSidebar"] {
        background-color: var(--n25-panel) !important;
        border-right: 1px solid var(--n25-border) !important;
    }

    div[data-testid="stAppViewContainer"] .main p,
    div[data-testid="stAppViewContainer"] .main span,
    div[data-testid="stAppViewContainer"] .main li,
    div[data-testid="stAppViewContainer"] .main div[data-testid="stMarkdownContainer"] p,
    div[data-testid="stDialog"] p,
    div[data-testid="stDialog"] span,
    div[data-testid="stDialog"] li,
    div[data-testid="stDialog"] div[data-testid="stMarkdownContainer"] p {
        font-family: 'Inter', sans-serif !important;
        font-size: 14px !important;
        line-height: 1.5 !important;
        color: var(--n25-text) !important;
    }

    div[data-testid="stAppViewContainer"] .main label,
    div[data-testid="stDialog"] label {
        font-family: 'Inter', sans-serif !important;
        font-size: 14px !important;
        font-weight: 500 !important;
        color: var(--n25-label) !important;
    }

    div[data-testid="stAppViewContainer"] .main div[data-testid="stCaptionContainer"] p,
    div[data-testid="stDialog"] div[data-testid="stCaptionContainer"] p {
        font-size: 12px !important;
        color: var(--n25-muted) !important;
    }

    div[data-testid="stAppViewContainer"] .main h3,
    div[data-testid="stDialog"] h3 {
        font-size: 22px !important;
        font-weight: 600 !important;
        color: var(--n25-text-strong) !important;
    }

    div[data-testid="stAppViewContainer"] .main h4,
    div[data-testid="stAppViewContainer"] .main h5,
    div[data-testid="stDialog"] h4,
    div[data-testid="stDialog"] h5 {
        font-size: 16px !important;
        font-weight: 600 !important;
        color: var(--n25-text-strong) !important;
    }

    div[data-testid="stDialog"] > div[role="dialog"] {
        width: min(92vw, 920px) !important;
        max-width: 920px !important;
        background-color: var(--n25-card) !important;
        border: 1px solid var(--n25-border) !important;
        border-radius: var(--n25-radius) !important;
        padding: 14px 20px !important;
    }

    div[data-testid="stVerticalBlockBorderWrapper"] > div,
    .n25-table-header {
        background-color: var(--n25-card) !important;
        border: 1px solid var(--n25-border) !important;
        border-radius: var(--n25-radius) !important;
    }

    div[data-baseweb="input"] > div,
    div[data-baseweb="select"] > div,
    textarea {
        background-color: var(--n25-panel) !important;
        border-color: var(--n25-border) !important;
        border-radius: var(--n25-radius) !important;
        color: var(--n25-text-strong) !important;
        font-size: 14px !important;
    }

    div[data-baseweb="input"] input,
    div[data-baseweb="select"] div,
    div[data-baseweb="select"] span {
        color: var(--n25-text-strong) !important;
    }

    .main button,
    div[data-testid="stDialog"] button {
        background-color: var(--n25-panel) !important;
        color: var(--n25-text-strong) !important;
        border: 1px solid var(--n25-border) !important;
        border-radius: var(--n25-radius) !important;
        font-size: 14px !important;
    }

    .main button[kind="primary"],
    div[data-testid="stDialog"] button[kind="primary"] {
        background-color: var(--n25-blue) !important;
        border-color: var(--n25-blue) !important;
    }

    div[data-testid="stAppViewContainer"] .main button[kind="primary"] p,
    div[data-testid="stAppViewContainer"] .main button[kind="primary"] span,
    div[data-testid="stDialog"] button[kind="primary"] p,
    div[data-testid="stDialog"] button[kind="primary"] span {
        color: #ffffff !important;
        font-size: 14px !important;
        font-weight: 600 !important;
    }

    .tbl-cell-header {
        font-size: 14px !important;
        font-family: 'Inter', sans-serif !important;
        font-weight: 600 !important;
        color: var(--n25-muted) !important;
        letter-spacing: 0.3px;
        text-transform: uppercase;
    }

    div[data-testid="stCheckbox"] {
        display: flex;
        align-items: center;
        height: 40px;
        margin: 0 !important;
        padding: 0 !important;
    }
    div[data-testid="stCheckbox"] label {
        margin-bottom: 0 !important;
    }
    div[data-testid="stSelectbox"] {
        margin-top: 0 !important;
        margin-bottom: 0 !important;
    }

    div[data-testid="stHorizontalBlock"] button[kind="tertiary"] {
        border: none !important;
        background: transparent !important;
        box-shadow: none !important;
        padding: 6px 0 !important;
        font-size: 14px !important;
        font-weight: 500 !important;
        font-family: 'Inter', sans-serif !important;
        color: var(--n25-text-strong) !important;
        text-align: left !important;
        justify-content: flex-start !important;
        align-items: center !important;
        display: flex !important;
        height: 40px !important;
        min-height: 40px !important;
        max-height: 40px !important;
        width: 100% !important;
        line-height: 1.45 !important;
        white-space: nowrap !important;
        overflow: hidden !important;
        text-overflow: ellipsis !important;
    }
    div[data-testid="stHorizontalBlock"] button[kind="tertiary"]:hover {
        color: var(--n25-info) !important;
        text-decoration: underline !important;
        background: transparent !important;
    }

    .n25-divider {
        margin: 8px 0 12px 0;
        border: none;
        border-top: 1px solid var(--n25-border);
    }
    </style>
"""


@st.cache_data(ttl=15, show_spinner=False)
def _fetch_all_jobs_cached() -> list:
    res = supabase.table("jobs").select("*").order("job_id", desc=True).execute()
    return res.data or []


@st.cache_data(ttl=15, show_spinner=False)
def _get_job_totals_map(job_ids: tuple) -> dict:
    if not job_ids:
        return {}
    res = (
        supabase.table("job_items")
        .select("job_id, amount")
        .in_("job_id", list(job_ids))
        .execute()
    )
    totals = {}
    for row in (res.data or []):
        jid = row["job_id"]
        totals[jid] = totals.get(jid, 0.0) + float(row.get("amount", 0) or 0)
    return totals


def _invalidate_billing_caches():
    _fetch_all_jobs_cached.clear()
    _get_job_totals_map.clear()
    st.cache_data.clear()


def _clear_active_modals():
    st.session_state["fb_view_job_id"] = None
    st.session_state["fb_view_modal_mode"] = None


def _assign_non_gst_and_finalize(job_id: int, job_no: str, user: dict, inv_link: str = ""):
    payload = {
        "current_stage": "SETTLED",
        "is_billed": True,
        "billing_type": "NON-GST",
        "invoice_file_url": inv_link.strip() if inv_link else None,
        "invoice_uploaded_by": user["full_name"],
    }
    supabase.table("jobs").update(payload).eq("job_id", int(job_id)).execute()
    log_audit(user["user_id"], "NONGST_BILL_FINALIZED", f"Auto-finalized NON-GST bill for JOB-{job_no}")
    _invalidate_billing_caches()


def _assign_gst_for_ca(job_id: int, job_no: str, user: dict, inv_link: str = ""):
    payload = {
        "current_stage": "CA_AUDIT",
        "is_billed": False,
        "billing_type": "GST",
        "invoice_file_url": inv_link.strip() if inv_link else None,
        "invoice_uploaded_by": user["full_name"],
    }
    supabase.table("jobs").update(payload).eq("job_id", int(job_id)).execute()
    log_audit(user["user_id"], "GST_BILL_ASSIGNED", f"Assigned JOB-{job_no} to GST / CA desk")
    _invalidate_billing_caches()


def _transfer_bill_classification(job_id: int, job_no: str, target_type: str, user: dict):
    normalized = target_type.upper()
    if normalized == "GST":
        payload = {
            "billing_type": "GST",
            "current_stage": "CA_AUDIT",
            "is_billed": False,
        }
        audit_action = "TRANSFERRED_NONGST_TO_GST"
        toast_msg = f"JOB-{job_no} moved from NON-GST Bills to GST Bills (CA)."
    else:
        payload = {
            "billing_type": "NON-GST",
            "current_stage": "SETTLED",
            "is_billed": True,
            "invoice_uploaded_by": user["full_name"],
        }
        audit_action = "TRANSFERRED_GST_TO_NONGST"
        toast_msg = f"JOB-{job_no} moved from GST Bills to Finalized NON-GST Bills."

    supabase.table("jobs").update(payload).eq("job_id", int(job_id)).execute()
    log_audit(user["user_id"], audit_action, toast_msg)
    _invalidate_billing_caches()
    return toast_msg


@st.dialog("Final Billing Review")
def _show_billing_modal(job, items, user):
    st.markdown(_NOCTURNE_25_CSS, unsafe_allow_html=True)
    jid = job["job_id"]
    job_no = job.get("job_no", str(jid))
    total_val = sum(float(it.get("amount", 0) or 0) for it in items)

    st.markdown(f"### JOB-{job_no} — {job.get('client_name', 'N/A')}")
    st.caption(
        f"**Stage:** `{job.get('current_stage')}` | "
        f"**Type:** `{job.get('billing_type') or 'UNASSIGNED'}` | "
        f"**Challan:** `{job.get('challan_no') or 'N/A'}`"
    )

    for idx, it in enumerate(items, 1):
        with st.container(border=True):
            st.markdown(
                f"**{idx}. {it.get('item_name', 'Item')}** "
                f"({it.get('quantity')} {it.get('unit', 'Pcs')}) — ₹{float(it.get('amount', 0) or 0):,.2f}"
            )
            if it.get("specifications"):
                st.caption(f"Specs: {it.get('specifications')}")

    st.markdown(f"#### Total Value: ₹ {total_val:,.2f}")

    if job.get("current_stage") == "BILLING_REVIEW":
        st.markdown("---")
        inv_link = st.text_input("Invoice Link (Optional)", placeholder="https://...", key=f"fb_dlg_inv_{jid}")
        c_ngst, c_gst = st.columns(2)
        with c_ngst:
            if st.button("NON-GST (Auto Finalize)", key=f"fb_dlg_ngst_{jid}", type="primary", use_container_width=True):
                _assign_non_gst_and_finalize(jid, job_no, user, inv_link)
                st.session_state["fb_view_job_id"] = None
                st.session_state["fb_toast_msg"] = f"JOB-{job_no} marked NON-GST and finalized."
                st.rerun()
        with c_gst:
            if st.button("GST (Send to CA)", key=f"fb_dlg_gst_{jid}", type="secondary", use_container_width=True):
                _assign_gst_for_ca(jid, job_no, user, inv_link)
                st.session_state["fb_view_job_id"] = None
                st.session_state["fb_toast_msg"] = f"JOB-{job_no} assigned as GST for CA."
                st.rerun()

    if job.get("invoice_file_url"):
        st.link_button("View Invoice Document", job["invoice_file_url"], use_container_width=True)

    if st.button("Close View", use_container_width=True, key=f"fb_dlg_close_{jid}"):
        st.session_state["fb_view_job_id"] = None
        st.rerun()


@st.dialog("CA GST Tax Breakdown")
def _show_ca_gst_modal(job, items):
    st.markdown(_NOCTURNE_25_CSS, unsafe_allow_html=True)
    jid = job["job_id"]
    job_no = job.get("job_no", str(jid))
    taxable_amt = sum(float(it.get("amount", 0) or 0) for it in items)
    pos = str(job.get("place_of_supply") or "19 - West Bengal")
    is_interstate = not pos.startswith("19")
    tax_amt = round(taxable_amt * 0.18, 2)
    gross_amt = taxable_amt + tax_amt

    st.markdown(f"### GST Audit Sheet: JOB-{job_no}")
    st.caption(
        f"**Client:** {job.get('client_name')} | "
        f"**GSTIN:** `{job.get('gstin') or 'NOT SPECIFIED'}` | "
        f"**Place of Supply:** `{pos}`"
    )

    rows = []
    for it in items:
        amt = float(it.get("amount", 0) or 0)
        item_tax = round(amt * 0.18, 2)
        rows.append({
            "Item": it.get("item_name"),
            "Qty": f"{it.get('quantity')} {it.get('unit', 'Pcs')}",
            "Taxable": f"{amt:,.2f}",
            "CGST (9%)": "-" if is_interstate else f"{round(item_tax / 2, 2):,.2f}",
            "SGST (9%)": "-" if is_interstate else f"{round(item_tax / 2, 2):,.2f}",
            "IGST (18%)": f"{item_tax:,.2f}" if is_interstate else "-",
            "Total": f"{amt + item_tax:,.2f}",
        })

    if rows:
        st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)

    st.markdown(
        f"**Taxable:** `₹ {taxable_amt:,.2f}` | "
        f"**GST (18%):** `₹ {tax_amt:,.2f}` | "
        f"**Gross:** `₹ {gross_amt:,.2f}`"
    )

    if st.button("Close View", use_container_width=True, key=f"fb_ca_close_{jid}"):
        st.session_state["fb_view_job_id"] = None
        st.rerun()


def _has_tab_permission(user: dict, perm_code: str) -> bool:
    role = (user.get("account_type") or "").upper()
    if role in {"SUPER_ADMIN", "CEO", "MANAGER"}:
        return True
    perms = user.get("permissions") or []
    return perm_code in perms


def render(user):
    st.markdown(_NOCTURNE_25_CSS, unsafe_allow_html=True)

    if st.session_state.get("fb_toast_msg"):
        st.toast(st.session_state.pop("fb_toast_msg"))
    if st.session_state.get("fb_err_msg"):
        st.error(st.session_state.pop("fb_err_msg"))

    st.subheader("Final Billing")
    st.caption(f"Billing & Audit Desk | User: **{user['full_name']}** | Role: `{user.get('account_type')}`")

    can_view_nongst = _has_tab_permission(user, "BILL_NONGST_TAB")
    can_view_gst_ca = _has_tab_permission(user, "BILL_GST_CA_TAB")

    tab_labels = ["Unsettled Bills"]
    if can_view_nongst:
        tab_labels.append("NON-GST Bills")
    if can_view_gst_ca:
        tab_labels.append("GST Bills")

    tabs = st.tabs(tab_labels)
    tab_dispatch = tabs[0]
    idx_next = 1
    tab_nongst = tabs[idx_next] if can_view_nongst else None
    if can_view_nongst:
        idx_next += 1
    tab_gst_ca = tabs[idx_next] if can_view_gst_ca else None

    try:
        all_jobs = _fetch_all_jobs_cached()
    except Exception as e:
        st.error(f"Error loading jobs: {e}")
        return

    totals_map = _get_job_totals_map(tuple(j["job_id"] for j in all_jobs if j.get("job_id") is not None))

    # --- TAB 1: ALL BILLS FROM MOD_F_DISPATCH ---
    with tab_dispatch:
        dispatch_bills = [j for j in all_jobs if j.get("current_stage") == "BILLING_REVIEW"]

        search_d = st.text_input(
            "Search Dispatch Bills",
            placeholder="Search Job No, Client, Contact...",
            key="fb_search_d",
            on_change=_clear_active_modals,
        ).strip().lower()

        filtered_d = [
            j for j in dispatch_bills
            if not search_d
            or search_d in f"{j.get('job_no', '')} {j.get('client_name', '')} {j.get('contact_person', '')} {j.get('contact_phone', '')}".lower()
        ]

        selected_d_ids = [
            j["job_id"] for j in filtered_d
            if st.session_state.get(f"fb_d_chk_{j['job_id']}", False)
        ]

        if selected_d_ids:
            b1, b2 = st.columns(2)
            with b1:
                if st.button(
                    f"Mark NON-GST & Finalize ({len(selected_d_ids)})",
                    key="fb_bulk_nongst",
                    type="primary",
                    use_container_width=True,
                ):
                    try:
                        for jid_sel in selected_d_ids:
                            row_match = next((x for x in filtered_d if x["job_id"] == jid_sel), {})
                            _assign_non_gst_and_finalize(jid_sel, str(row_match.get("job_no", jid_sel)), user)
                            st.session_state.pop(f"fb_d_chk_{jid_sel}", None)
                        st.session_state["fb_d_sel_all"] = False
                        st.session_state["fb_toast_msg"] = f"{len(selected_d_ids)} bill(s) set to NON-GST and finalized."
                        st.rerun()
                    except Exception as e:
                        st.error(f"Failed bulk NON-GST assignment: {e}")
            with b2:
                if st.button(
                    f"Assign GST for CA ({len(selected_d_ids)})",
                    key="fb_bulk_gst",
                    type="secondary",
                    use_container_width=True,
                ):
                    try:
                        for jid_sel in selected_d_ids:
                            row_match = next((x for x in filtered_d if x["job_id"] == jid_sel), {})
                            _assign_gst_for_ca(jid_sel, str(row_match.get("job_no", jid_sel)), user)
                            st.session_state.pop(f"fb_d_chk_{jid_sel}", None)
                        st.session_state["fb_d_sel_all"] = False
                        st.session_state["fb_toast_msg"] = f"{len(selected_d_ids)} bill(s) assigned as GST for CA."
                        st.rerun()
                    except Exception as e:
                        st.error(f"Failed bulk GST assignment: {e}")

        if not filtered_d:
            st.info("No bills from Dispatch awaiting billing classification.")
        else:
            d_jids = [j["job_id"] for j in filtered_d]
            st.session_state["fb_d_sel_all"] = bool(d_jids) and all(
                st.session_state.get(f"fb_d_chk_{x}", False) for x in d_jids
            )

            def _on_d_sel_all(ids=d_jids):
                _clear_active_modals()
                val = bool(st.session_state.get("fb_d_sel_all", False))
                for x in ids:
                    st.session_state[f"fb_d_chk_{x}"] = val

            with st.container(border=True):
                hc, hn, hd, hcl, hv, ha = st.columns([0.4, 1.1, 1.0, 2.2, 1.3, 2.2], vertical_alignment="center")
                with hc:
                    st.checkbox("Select All", key="fb_d_sel_all", label_visibility="collapsed", on_change=_on_d_sel_all, args=(d_jids,))
                with hn:
                    st.markdown('<div class="tbl-cell-header">Job No.</div>', unsafe_allow_html=True)
                with hd:
                    st.markdown('<div class="tbl-cell-header">Date</div>', unsafe_allow_html=True)
                with hcl:
                    st.markdown('<div class="tbl-cell-header">Client</div>', unsafe_allow_html=True)
                with hv:
                    st.markdown('<div class="tbl-cell-header" style="text-align: right;">Amount</div>', unsafe_allow_html=True)
                with ha:
                    st.markdown('<div class="tbl-cell-header" style="text-align: center;">Billing Type</div>', unsafe_allow_html=True)

            def _open_fb_view(target_id):
                st.session_state["fb_view_job_id"] = target_id
                st.session_state["fb_view_modal_mode"] = "billing"

            for j in filtered_d:
                jid = j["job_id"]
                job_no = j.get("job_no", str(jid))
                cdate = str(j.get("created_at", ""))[:10] or "N/A"
                cname = j.get("client_name") or "N/A"
                amt = totals_map.get(jid, 0.0)

                rc, rn, rd, rcl, rv, ra = st.columns([0.4, 1.1, 1.0, 2.2, 1.3, 2.2], vertical_alignment="center")
                with rc:
                    st.checkbox(" ", key=f"fb_d_chk_{jid}", label_visibility="collapsed", on_change=_clear_active_modals)
                with rn:
                    st.button(f"JOB-{job_no}", key=f"fb_d_no_{jid}", type="tertiary", on_click=_open_fb_view, args=(jid,))
                with rd:
                    st.button(cdate, key=f"fb_d_dt_{jid}", type="tertiary", on_click=_open_fb_view, args=(jid,))
                with rcl:
                    st.button(cname, key=f"fb_d_cl_{jid}", type="tertiary", on_click=_open_fb_view, args=(jid,))
                with rv:
                    st.button(f"₹ {amt:,.2f}", key=f"fb_d_val_{jid}", type="tertiary", on_click=_open_fb_view, args=(jid,))
                with ra:
                    def _on_type_pick(row=j):
                        tid = row["job_id"]
                        tno = str(row.get("job_no", tid))
                        pick = st.session_state.get(f"fb_type_sel_{tid}")
                        if pick == "NON-GST":
                            _assign_non_gst_and_finalize(tid, tno, user)
                            st.session_state["fb_toast_msg"] = f"JOB-{tno} set to NON-GST and finalized."
                        elif pick == "GST":
                            _assign_gst_for_ca(tid, tno, user)
                            st.session_state["fb_toast_msg"] = f"JOB-{tno} set to GST for CA."
                        st.session_state[f"fb_type_sel_{tid}"] = "Select Type"

                    st.selectbox(
                        "Billing Type",
                        options=["Select Type", "NON-GST", "GST"],
                        index=0,
                        key=f"fb_type_sel_{jid}",
                        label_visibility="collapsed",
                        on_change=_on_type_pick,
                        args=(j,),
                    )

                st.markdown("<hr class='n25-divider' />", unsafe_allow_html=True)

    # --- TAB 2: FINALIZED NON-GST BILLS ---
    if tab_nongst is not None:
        with tab_nongst:
            nongst_bills = [
                j for j in all_jobs
                if (j.get("billing_type") or "").upper() == "NON-GST"
                and (j.get("current_stage") == "SETTLED" or bool(j.get("is_billed")))
            ]

            search_ng = st.text_input(
                "Search Finalized NON-GST Bills",
                placeholder="Search Job No, Client...",
                key="fb_search_ng",
                on_change=_clear_active_modals,
            ).strip().lower()

            filtered_ng = [
                j for j in nongst_bills
                if not search_ng
                or search_ng in f"{j.get('job_no', '')} {j.get('client_name', '')}".lower()
            ]

            if not filtered_ng:
                st.info("No finalized NON-GST bills yet.")
            else:
                for j in filtered_ng:
                    jid = j["job_id"]
                    job_no = j.get("job_no", str(jid))
                    cname = j.get("client_name") or "N/A"
                    amt = totals_map.get(jid, 0.0)
                    with st.container(border=True):
                        c1, c2, c3, c4, c5 = st.columns([1.4, 2.5, 1.4, 1.5, 1.7], vertical_alignment="center")
                        with c1:
                            st.markdown(f"**JOB-{job_no}**")
                        with c2:
                            st.markdown(cname)
                        with c3:
                            st.markdown(f"**₹ {amt:,.2f}**")
                        with c4:
                            st.caption("Finalized • NON-GST")
                        with c5:
                            if st.button("Move to GST Bills", key=f"fb_ng_to_gst_{jid}", type="secondary", use_container_width=True):
                                try:
                                    msg = _transfer_bill_classification(jid, job_no, "GST", user)
                                    st.session_state["fb_toast_msg"] = msg
                                    st.rerun()
                                except Exception as e:
                                    st.error(f"Transfer failed: {e}")

    # --- TAB 3: GST BILLS (CA) ---
    if tab_gst_ca is not None:
        with tab_gst_ca:
            gst_bills = [
                j for j in all_jobs
                if (j.get("billing_type") or "").upper() == "GST"
            ]

            if not gst_bills:
                st.info("No GST bills assigned for CA.")
            else:
                export_rows = []
                for j in gst_bills:
                    taxable_amt = totals_map.get(j["job_id"], 0.0)
                    pos = str(j.get("place_of_supply") or "19 - West Bengal")
                    is_interstate = not pos.startswith("19")
                    tax_amt = round(taxable_amt * 0.18, 2)
                    export_rows.append({
                        "Job #": j.get("job_no"),
                        "Client Name": j.get("client_name"),
                        "GSTIN": j.get("gstin") or "N/A",
                        "Place of Supply": pos,
                        "Taxable Amount": taxable_amt,
                        "CGST (9%)": 0.0 if is_interstate else round(tax_amt / 2, 2),
                        "SGST (9%)": 0.0 if is_interstate else round(tax_amt / 2, 2),
                        "IGST (18%)": tax_amt if is_interstate else 0.0,
                        "Total Invoice Value": taxable_amt + tax_amt,
                        "Status": "Completed" if j.get("is_billed") else "Pending CA Audit",
                    })

                csv_gst = pd.DataFrame(export_rows).to_csv(index=False).encode("utf-8")
                st.download_button(
                    "Export GST Bills",
                    data=csv_gst,
                    file_name=f"GST_CA_Report_{date.today()}.csv",
                    mime="text/csv",
                    use_container_width=True,
                )

                for j in gst_bills:
                    jid = j["job_id"]
                    job_no = j.get("job_no", str(jid))
                    cname = j.get("client_name") or "N/A"
                    gstin = j.get("gstin") or "N/A"
                    amt = totals_map.get(jid, 0.0)
                    is_done = bool(j.get("is_billed"))

                    with st.container(border=True):
                        c1, c2, c3, c4, c5 = st.columns([1.3, 2.2, 1.7, 1.3, 2.5], vertical_alignment="center")
                        with c1:
                            if st.button(f"JOB-{job_no}", key=f"fb_ca_no_{jid}", type="tertiary"):
                                st.session_state["fb_view_job_id"] = jid
                                st.session_state["fb_view_modal_mode"] = "ca"
                                st.rerun()
                        with c2:
                            st.markdown(cname)
                        with c3:
                            st.caption(f"GSTIN: `{gstin}`")
                        with c4:
                            st.markdown(f"**₹ {amt:,.2f}**")
                        with c5:
                            act_l, act_r = st.columns(2)
                            with act_l:
                                if st.button("Move to NON-GST", key=f"fb_gst_to_ng_{jid}", type="secondary", use_container_width=True):
                                    try:
                                        msg = _transfer_bill_classification(jid, job_no, "NON-GST", user)
                                        st.session_state["fb_toast_msg"] = msg
                                        st.rerun()
                                    except Exception as e:
                                        st.error(f"Transfer failed: {e}")
                            with act_r:
                                if is_done:
                                    st.caption("Invoice Done")
                                else:
                                    if st.button("Mark Invoice Done", key=f"fb_ca_done_{jid}", type="primary", use_container_width=True):
                                        supabase.table("jobs").update({
                                            "current_stage": "SETTLED",
                                            "is_billed": True,
                                        }).eq("job_id", int(jid)).execute()
                                        log_audit(user["user_id"], "CA_AUDIT_COMPLETED", f"Completed CA audit for JOB-{job_no}")
                                        _invalidate_billing_caches()
                                        st.session_state["fb_toast_msg"] = f"JOB-{job_no} marked as Invoice Done."
                                        st.rerun()

    # --- SHARED MODAL ---
    view_jid = st.session_state.get("fb_view_job_id")
    if view_jid:
        target_job = next((x for x in all_jobs if x["job_id"] == view_jid), None)
        if target_job:
            target_items = get_job_items(view_jid) or []
            if st.session_state.get("fb_view_modal_mode") == "ca":
                _show_ca_gst_modal(target_job, target_items)
            else:
                _show_billing_modal(target_job, target_items, user)