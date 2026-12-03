import re
from datetime import date, datetime
import streamlit as st
from database import (
    create_job_sheet,
    get_job_items,
    get_next_job_no,
    get_user_created_jobs,
    update_job_sheet_by_management,
    get_all_designers,
    log_audit,
)

# Unified Font, Size & Color across Both Tabs and All Dialogs
_UNIFORM_MODULE_CSS = """
    <style>
    /* Base uniform typography for both tabs and all modals */
    div[data-testid="stAppViewContainer"] .main p,
    div[data-testid="stAppViewContainer"] .main span,
    div[data-testid="stAppViewContainer"] .main label,
    div[data-testid="stAppViewContainer"] .main input,
    div[data-testid="stAppViewContainer"] .main textarea,
    div[data-testid="stAppViewContainer"] .main select,
    div[data-testid="stAppViewContainer"] .main div[data-testid="stCaptionContainer"] p,
    div[data-testid="stAppViewContainer"] .main div[data-testid="stMarkdownContainer"] p,
    div[data-testid="stAppViewContainer"] .main div[data-baseweb="select"] div,
    div[data-testid="stAppViewContainer"] .main div[data-baseweb="input"] input,
    div[data-testid="stDialog"] p,
    div[data-testid="stDialog"] span,
    div[data-testid="stDialog"] label,
    div[data-testid="stDialog"] input,
    div[data-testid="stDialog"] textarea,
    div[data-testid="stDialog"] select,
    div[data-testid="stDialog"] div[data-testid="stCaptionContainer"] p,
    div[data-testid="stDialog"] div[data-testid="stMarkdownContainer"] p,
    div[data-testid="stDialog"] div[data-baseweb="select"] div,
    div[data-testid="stDialog"] div[data-baseweb="input"] input {
        font-family: inherit !important;
        font-size: 13px !important;
        color: #1e293b !important;
    }

    /* Unified Section & Form Subheaders */
    div[data-testid="stAppViewContainer"] .main h3,
    div[data-testid="stAppViewContainer"] .main h4,
    div[data-testid="stAppViewContainer"] .main h5,
    div[data-testid="stDialog"] h3,
    div[data-testid="stDialog"] h4,
    div[data-testid="stDialog"] h5 {
        font-family: inherit !important;
        font-size: 15px !important;
        font-weight: 700 !important;
        color: #1e293b !important;
    }

    /* Keep status pills & primary action buttons readable */
    div[data-testid="stAppViewContainer"] .main button[kind="primary"] p,
    div[data-testid="stAppViewContainer"] .main button[kind="primary"] span,
    div[data-testid="stDialog"] button[kind="primary"] p,
    div[data-testid="stDialog"] button[kind="primary"] span {
        color: #ffffff !important;
        font-size: 13px !important;
        font-weight: 600 !important;
    }

    /* Stepper Rail Styles */
    .stepper-container { display: flex; flex-direction: column; gap: 12px; padding-top: 10px; }
    .stepper-item { display: flex; align-items: center; gap: 12px; font-size: 13px !important; font-weight: 500; color: #1e293b !important; }
    .stepper-item.active { color: #1e293b !important; font-weight: 700; }
    .step-dot { width: 14px; height: 14px; border-radius: 50%; border: 2px solid #475569; background-color: transparent; display: inline-block; }
    .step-dot.active { background-color: #E11D48; border-color: #E11D48; box-shadow: 0 0 10px rgba(225, 29, 72, 0.5); }
    .step-line { width: 2px; height: 32px; background-color: #334155; margin-left: 6px; }
    .step-line.active { background-color: #E11D48; }

    /* Table Header & Cell Styles */
    .tbl-cell-text {
        font-size: 13px !important;
        font-family: inherit !important;
        color: #1e293b !important;
        font-weight: 500 !important;
        line-height: 1.4 !important;
        padding-top: 8px;
        white-space: nowrap;
        overflow: hidden;
        text-overflow: ellipsis;
    }
    .tbl-cell-header {
        font-size: 13px !important;
        font-family: inherit !important;
        font-weight: 700 !important;
        color: #1e293b !important;
        letter-spacing: 0.3px;
        text-transform: uppercase;
    }
    .adnet-progress-circle-red {
        width: 36px;
        height: 36px;
        border-radius: 50%;
        display: flex;
        align-items: center;
        justify-content: center;
        font-size: 11px !important;
        font-weight: 700;
        margin: auto;
    }

    /* Flat clickable text styling in History Table (tertiary only) */
    div[data-testid="stHorizontalBlock"] button[kind="tertiary"] {
        border: none !important;
        background: transparent !important;
        box-shadow: none !important;
        padding: 6px 0 !important;
        font-size: 13px !important;
        font-weight: 600 !important;
        color: #1e293b !important;
        text-align: left !important;
        justify-content: flex-start !important;
        white-space: nowrap !important;
        overflow: hidden !important;
        text-overflow: ellipsis !important;
    }
    div[data-testid="stHorizontalBlock"] button[kind="tertiary"]:hover,
    div[data-testid="stHorizontalBlock"] button[kind="secondary"]:hover {
        color: #E11D48 !important;
        text-decoration: underline !important;
        background: transparent !important;
    }
    </style>
"""


def _sync_commercials(idx, trigger_field):
    """Calculates H x W x Quantity x Rate = Total Amount for new 2D entries."""
    item = st.session_state.sales_items[idx]
    qty = float(st.session_state.get(f"item_qty_{idx}", item["quantity"]))
    rate = float(st.session_state.get(f"item_rate_{idx}", item["rate"]))
    amount = float(st.session_state.get(f"item_amt_{idx}", item["amount"]))

    h_val = item["height"] if item["height"] > 0 else 1.0
    w_val = item["width"] if item["width"] > 0 else 1.0
    dim_factor = h_val * w_val

    if trigger_field in ["qty", "rate"]:
        new_amt = round(dim_factor * qty * rate, 2)
        st.session_state[f"item_amt_{idx}"] = new_amt
        item["quantity"] = qty
        item["rate"] = rate
        item["amount"] = new_amt

    elif trigger_field == "amount":
        item["amount"] = amount
        if qty > 0 and dim_factor > 0:
            new_rate = round(amount / (dim_factor * qty), 2)
            st.session_state[f"item_rate_{idx}"] = new_rate
            item["rate"] = new_rate
            item["quantity"] = qty
        elif rate > 0 and dim_factor > 0:
            new_qty = round(amount / (dim_factor * rate), 2)
            st.session_state[f"item_qty_{idx}"] = new_qty
            item["quantity"] = new_qty
            item["rate"] = rate


def _recalc_on_dim_change(idx):
    item = st.session_state.sales_items[idx]
    item["height"] = float(st.session_state.get(f"item_hgt_{idx}", item["height"]))
    item["width"] = float(st.session_state.get(f"item_wid_{idx}", item["width"]))
    _sync_commercials(idx, "rate")


def _parse_spec_dimensions(spec_str):
    """
    Detects legacy 3-dimension strings ('Size: L x B x H Unit') vs new 2-dimension strings ('Size: H x W Unit').
    Returns: (is_legacy_3d, dim1, dim2, dim3, unit, clean_spec)
      - If is_legacy_3d is True:  (True,  L, B, H, unit, notes)
      - If is_legacy_3d is False: (False, H, W, 1.0, unit, notes)
    """
    if not spec_str:
        return False, 1.0, 1.0, 1.0, "Inch", ""

    # 1. Check for legacy 3-dimension format: Size: L x B x H Inch/Ft
    pattern_3d = r"Size:\s*([\d.]+)\s*x\s*([\d.]+)\s*x\s*([\d.]+)\s*(Inch|Ft)(?:\s*\|\s*(.*))?"
    m3 = re.match(pattern_3d, spec_str.strip(), re.IGNORECASE)
    if m3:
        try:
            l_val = float(m3.group(1))
            b_val = float(m3.group(2))
            h_val = float(m3.group(3))
            unit_val = "Ft" if m3.group(4).lower() == "ft" else "Inch"
            notes = (m3.group(5) or "").strip()
            return True, l_val, b_val, h_val, unit_val, notes
        except Exception:
            pass

    # 2. Check for new 2-dimension format: Size: H x W Inch/Ft
    pattern_2d = r"Size:\s*([\d.]+)\s*x\s*([\d.]+)\s*(Inch|Ft)(?:\s*\|\s*(.*))?"
    m2 = re.match(pattern_2d, spec_str.strip(), re.IGNORECASE)
    if m2:
        try:
            h_val = float(m2.group(1))
            w_val = float(m2.group(2))
            unit_val = "Ft" if m2.group(3).lower() == "ft" else "Inch"
            notes = (m2.group(4) or "").strip()
            return False, h_val, w_val, 1.0, unit_val, notes
        except Exception:
            pass

    return False, 1.0, 1.0, 1.0, "Inch", spec_str.strip()


def _sync_edit_commercials(jid, item_id, trigger_field, is_legacy_3d=False, def_d1=1.0, def_d2=1.0, def_d3=1.0, def_q=1.0, def_r=0.0):
    if is_legacy_3d:
        l_val = float(st.session_state.get(f"ei_l_{jid}_{item_id}", def_d1))
        b_val = float(st.session_state.get(f"ei_b_{jid}_{item_id}", def_d2))
        h_val = float(st.session_state.get(f"ei_h_{jid}_{item_id}", def_d3))
        dim_factor = (l_val if l_val > 0 else 1.0) * (b_val if b_val > 0 else 1.0) * (h_val if h_val > 0 else 1.0)
    else:
        h_val = float(st.session_state.get(f"ei_h2_{jid}_{item_id}", def_d1))
        w_val = float(st.session_state.get(f"ei_w2_{jid}_{item_id}", def_d2))
        dim_factor = (h_val if h_val > 0 else 1.0) * (w_val if w_val > 0 else 1.0)

    qty = float(st.session_state.get(f"ei_q_{jid}_{item_id}", def_q))
    rate = float(st.session_state.get(f"ei_r_{jid}_{item_id}", def_r))
    amt = float(st.session_state.get(f"ei_amt_{jid}_{item_id}", 0.0))

    if trigger_field in ["dim", "qty", "rate"]:
        new_amt = round(dim_factor * qty * rate, 2)
        st.session_state[f"ei_amt_{jid}_{item_id}"] = new_amt
    elif trigger_field == "amount":
        if qty > 0 and dim_factor > 0:
            st.session_state[f"ei_r_{jid}_{item_id}"] = round(amt / (dim_factor * qty), 2)
        elif rate > 0 and dim_factor > 0:
            st.session_state[f"ei_q_{jid}_{item_id}"] = round(amt / (dim_factor * rate), 2)


def _clear_edit_widget_state(jid):
    prefixes = ("ed_", "ei_")
    for k in list(st.session_state.keys()):
        if k.startswith(prefixes) and f"_{jid}" in k:
            try:
                del st.session_state[k]
            except Exception:
                pass


def _clear_active_modals():
    st.session_state["sales_edit_jid"] = None
    st.session_state["sales_view_jid"] = None


# =========================================================
# DIALOGS: VIEW JOB DETAILS & EDIT JOBSHEET
# =========================================================
@st.dialog("Jobsheet Details")
def _show_sales_job_details_modal(job, floor_names):
    st.markdown(_UNIFORM_MODULE_CSS, unsafe_allow_html=True)
    jid = job["job_id"]
    job_no = job.get("job_no", str(jid))
    items = get_job_items(jid) or []
    total_val = sum(float(it.get("amount", 0) or 0) for it in items)

    st.markdown(f"### JOB-{job_no} — {job.get('client_name', 'N/A')}")
    stg_clean = floor_names.get(job.get("current_stage", "DESIGN"), job.get("current_stage", "DESIGN"))
    st.caption(
        f"**Status:** `{stg_clean}` | **Booked Date:** `{str(job.get('created_at', ''))[:10] or 'N/A'}` | "
        f"**Due Date:** `{job.get('due_date') or 'N/A'}`"
    )

    if job.get("is_returned"):
        st.error(f"Returned by {job.get('returned_by', 'Floor')}: {job.get('return_reason', '')}")

    c1, c2, c3 = st.columns(3)
    with c1:
        st.markdown(f"**Contact Person:**\n{job.get('contact_person') or 'N/A'}")
    with c2:
        st.markdown(f"**Phone:**\n{job.get('contact_phone') or 'N/A'}")
    with c3:
        st.markdown(f"**Billing Mode:**\n{'GST Tax Invoice' if job.get('billing_type') == 'GST' else 'Non-GST Bill'}")

    if job.get("billing_type") == "GST":
        st.caption(f"**GSTIN:** `{job.get('gstin') or 'N/A'}` | **Place of Supply:** `{job.get('place_of_supply') or 'N/A'}`")
    if job.get("billing_address"):
        st.caption(f"**Billing Address:** {job.get('billing_address')}")

    st.markdown("---")
    st.markdown("##### Line Items & Specifications")
    for idx, it in enumerate(items, 1):
        with st.container(border=True):
            ic1, ic2 = st.columns([7, 3])
            with ic1:
                st.markdown(f"**{idx}. {it.get('item_name')}**")
                if it.get("specifications"):
                    st.caption(f"Specs: {it.get('specifications')}")
                if it.get("delivery_address"):
                    st.caption(f"Delivery: {it.get('delivery_address')}")
            with ic2:
                st.markdown(
                    f"<div style='text-align: right; font-size: 13px; color: #1e293b;'>"
                    f"Qty: <b>{it.get('quantity')} {it.get('unit', 'Pcs')}</b><br>"
                    f"Rate: ₹{float(it.get('rate', 0)):,.2f}<br>"
                    f"<b>Total: ₹{float(it.get('amount', 0)):,.2f}</b>"
                    f"</div>",
                    unsafe_allow_html=True,
                )

    st.markdown(f"#### Grand Total: ₹ {total_val:,.2f}")
    if st.button("Close", use_container_width=True, key=f"cls_view_sales_{jid}"):
        st.session_state["sales_view_jid"] = None
        st.rerun()


@st.dialog("Edit Jobsheet")
def _show_sales_edit_modal(j, user):
    st.markdown(_UNIFORM_MODULE_CSS, unsafe_allow_html=True)
    jid = j["job_id"]
    job_no = j.get("job_no", str(jid))
    st.markdown(f"#### Edit Jobsheet #{job_no}")
    items = get_job_items(jid) or []

    is_currently_gst = j.get("billing_type") == "GST"
    ed_billing_choice = st.radio(
        "Billing Classification *",
        options=["Non-GST Invoice", "GST Invoice"],
        index=1 if is_currently_gst else 0,
        horizontal=True,
        key=f"ed_bchoice_{jid}",
    )
    ed_is_gst = "GST Invoice" in ed_billing_choice

    ed_client = st.text_input("Client / Corporate Entity *", value=j.get("client_name") or "", key=f"ed_cl_{jid}").strip()
    ec1, ec2 = st.columns(2)
    with ec1:
        ed_contact = st.text_input("Contact Person", value=j.get("contact_person") or "", key=f"ed_cp_{jid}").strip()
    with ec2:
        ed_phone = st.text_input("Contact Phone", value=j.get("contact_phone") or "", key=f"ed_ph_{jid}").strip()

    cur_due = date.today()
    if j.get("due_date"):
        try:
            cur_due = datetime.strptime(str(j.get("due_date")), "%Y-%m-%d").date()
        except Exception:
            cur_due = date.today()

    ed1, ed2 = st.columns(2)
    with ed1:
        ed_due = st.date_input("Target Delivery Date *", value=cur_due, key=f"ed_due_{jid}")
    with ed2:
        stage_list = ["DESIGN", "PAYMENT", "PRODUCTION", "QC", "DISPATCH", "BILLING_REVIEW", "SETTLED"]
        cur_st_idx = stage_list.index(j.get("current_stage")) if j.get("current_stage") in stage_list else 0
        ed_stage = st.selectbox("Routing Stage *", stage_list, index=cur_st_idx, key=f"ed_stg_{jid}")

    ed_designer = None
    if ed_stage == "DESIGN":
        designers_all = get_all_designers()
        d_names = ["OPEN_POOL"] + [d["full_name"] for d in designers_all]
        cur_des = j.get("assigned_designer") or "OPEN_POOL"
        d_idx = d_names.index(cur_des) if cur_des in d_names else 0
        ed_designer = st.selectbox("Assigned Designer *", options=d_names, index=d_idx, key=f"ed_des_{jid}")

    ed_gstin = j.get("gstin", "") or ""
    ed_baddr = j.get("billing_address", "") or ""
    ed_pos = j.get("place_of_supply", "19 - West Bengal") or "19 - West Bengal"

    if ed_is_gst:
        eg1, eg2 = st.columns(2)
        with eg1:
            ed_gstin = st.text_input("Client GSTIN *", value=ed_gstin, key=f"ed_gstin_{jid}").strip().upper()
        with eg2:
            pos_opts = ["19 - West Bengal", "10 - Bihar", "20 - Jharkhand", "21 - Odisha", "18 - Assam", "07 - Delhi", "27 - Maharashtra", "Other State"]
            pos_idx = pos_opts.index(ed_pos) if ed_pos in pos_opts else 0
            ed_pos = st.selectbox("Place of Supply *", pos_opts, index=pos_idx, key=f"ed_pos_{jid}")

    ed_baddr = st.text_input(
        "Billing Address" + (" *" if ed_is_gst else " (Optional)"),
        value=ed_baddr,
        key=f"ed_baddr_{jid}",
    ).strip()

    st.markdown("---")
    st.markdown("##### Ordered Line Items & Deliverables")
    edited_items = []
    for idx, it in enumerate(items):
        item_id = it.get("item_id", idx)
        with st.container(border=True):
            st.caption(f"Item #{idx+1}")
            ei_name = st.text_input("Item Name *", value=it.get("item_name", ""), key=f"ei_nm_{jid}_{item_id}")

            is_legacy_3d, def_d1, def_d2, def_d3, def_u, def_notes = _parse_spec_dimensions(it.get("specifications", ""))
            def_q = float(it.get("quantity", 1.0))
            def_r = float(it.get("rate", 0.0))

            if is_legacy_3d:
                # Legacy 3-dimension item (L x B x H) preserved as-is
                st.caption("Sizes / Dimensions (L x B x H):")
                ed_s1, ed_s2, ed_s3, ed_s4 = st.columns(4)
                with ed_s1:
                    ei_l = st.number_input(
                        "Length (L)",
                        min_value=0.0,
                        value=def_d1,
                        step=1.0,
                        key=f"ei_l_{jid}_{item_id}",
                        on_change=_sync_edit_commercials,
                        args=(jid, item_id, "dim", True, def_d1, def_d2, def_d3, def_q, def_r),
                    )
                with ed_s2:
                    ei_b = st.number_input(
                        "Breadth / Width (B)",
                        min_value=0.0,
                        value=def_d2,
                        step=1.0,
                        key=f"ei_b_{jid}_{item_id}",
                        on_change=_sync_edit_commercials,
                        args=(jid, item_id, "dim", True, def_d1, def_d2, def_d3, def_q, def_r),
                    )
                with ed_s3:
                    ei_h = st.number_input(
                        "Height / Depth (H)",
                        min_value=0.0,
                        value=def_d3,
                        step=0.5,
                        key=f"ei_h_{jid}_{item_id}",
                        on_change=_sync_edit_commercials,
                        args=(jid, item_id, "dim", True, def_d1, def_d2, def_d3, def_q, def_r),
                    )
                with ed_s4:
                    unit_opts = ["Inch", "Ft"]
                    u_idx = unit_opts.index(def_u) if def_u in unit_opts else 0
                    ei_unit = st.selectbox("Size Unit", unit_opts, index=u_idx, key=f"ei_u_{jid}_{item_id}")
                size_str = f"Size: {ei_l} x {ei_b} x {ei_h} {ei_unit}"
            else:
                # New 2-dimension item (Height x Width)
                st.caption("Sizes / Dimensions (Height x Width):")
                ed_s1, ed_s2, ed_s3 = st.columns(3)
                with ed_s1:
                    ei_h2 = st.number_input(
                        "Height (H)",
                        min_value=0.0,
                        value=def_d1,
                        step=1.0,
                        key=f"ei_h2_{jid}_{item_id}",
                        on_change=_sync_edit_commercials,
                        args=(jid, item_id, "dim", False, def_d1, def_d2, 1.0, def_q, def_r),
                    )
                with ed_s2:
                    ei_w2 = st.number_input(
                        "Width (W)",
                        min_value=0.0,
                        value=def_d2,
                        step=1.0,
                        key=f"ei_w2_{jid}_{item_id}",
                        on_change=_sync_edit_commercials,
                        args=(jid, item_id, "dim", False, def_d1, def_d2, 1.0, def_q, def_r),
                    )
                with ed_s3:
                    unit_opts = ["Inch", "Ft"]
                    u_idx = unit_opts.index(def_u) if def_u in unit_opts else 0
                    ei_unit = st.selectbox("Size Unit", unit_opts, index=u_idx, key=f"ei_u_{jid}_{item_id}")
                size_str = f"Size: {ei_h2} x {ei_w2} {ei_unit}"

            st.caption("Commercials (Fill any 2 fields to auto-calculate the 3rd):")
            iq1, iq2, iq3 = st.columns(3)
            with iq1:
                ei_qty = st.number_input(
                    "Quantity",
                    value=def_q,
                    min_value=0.0,
                    step=1.0,
                    key=f"ei_q_{jid}_{item_id}",
                    on_change=_sync_edit_commercials,
                    args=(jid, item_id, "qty", is_legacy_3d, def_d1, def_d2, def_d3, def_q, def_r),
                )
            with iq2:
                ei_rate = st.number_input(
                    "Rate (INR)",
                    value=def_r,
                    min_value=0.0,
                    step=10.0,
                    key=f"ei_r_{jid}_{item_id}",
                    on_change=_sync_edit_commercials,
                    args=(jid, item_id, "rate", is_legacy_3d, def_d1, def_d2, def_d3, def_q, def_r),
                )
            with iq3:
                ei_amt = st.number_input(
                    "Total Amount (INR)",
                    value=float(it.get("amount", 0.0)),
                    min_value=0.0,
                    step=50.0,
                    key=f"ei_amt_{jid}_{item_id}",
                    on_change=_sync_edit_commercials,
                    args=(jid, item_id, "amount", is_legacy_3d, def_d1, def_d2, def_d3, def_q, def_r),
                )

            ei_spec_notes = st.text_input(
                "Technical Specifications / Material Notes",
                value=def_notes,
                placeholder="e.g. 5mm Clear Acrylic, 3M vinyl",
                key=f"ei_sp_{jid}_{item_id}",
            )

            ei_addr = st.text_input(
                "Delivery Destination",
                value=it.get("delivery_address", ""),
                key=f"ei_ad_{jid}_{item_id}",
            )

            full_spec = f"{size_str} | {ei_spec_notes.strip()}" if ei_spec_notes.strip() else size_str

            edited_items.append({
                "item_name": ei_name.strip(),
                "specifications": full_spec,
                "quantity": ei_qty,
                "unit": it.get("unit", "Pcs"),
                "rate": ei_rate,
                "amount": ei_amt,
                "delivery_address": ei_addr.strip(),
            })

    b_col1, b_col2 = st.columns([1, 1])
    with b_col1:
        if st.button("Cancel", use_container_width=True, key=f"btn_cancel_edit_{jid}"):
            st.session_state["sales_edit_jid"] = None
            _clear_edit_widget_state(jid)
            st.rerun()
    with b_col2:
        if st.button("Save Changes", key=f"btn_save_edit_{jid}", type="primary", use_container_width=True):
            if not ed_client:
                st.error("Client name is required.")
            elif ed_is_gst and (not ed_gstin or len(ed_gstin) < 15):
                st.error("Please provide a valid 15-character GSTIN for GST Tax Invoices.")
            elif ed_is_gst and not ed_baddr:
                st.error("Registered Billing Address is required for GST Tax Invoices.")
            elif any(not it.get("item_name") for it in edited_items):
                st.error("Every line item must have a valid name.")
            else:
                updated_header = {
                    "client_name": ed_client,
                    "contact_person": ed_contact or "Direct Client",
                    "contact_phone": ed_phone or "N/A",
                    "due_date": str(ed_due),
                    "current_stage": ed_stage,
                    "assigned_designer": ed_designer if ed_stage == "DESIGN" else None,
                    "billing_type": "GST" if ed_is_gst else "NON_GST",
                    "gstin": ed_gstin if ed_is_gst else None,
                    "billing_address": ed_baddr if ed_baddr else None,
                    "place_of_supply": ed_pos if ed_is_gst else None,
                }
                ok, msg = update_job_sheet_by_management(jid, updated_header, edited_items)
                if ok:
                    log_audit(user["user_id"], "JOB_EDITED", f"Updated jobsheet #{job_no}")
                    st.session_state["sales_edit_jid"] = None
                    _clear_edit_widget_state(jid)
                    st.session_state["sales_toast_msg"] = f"Jobsheet #{job_no} updated successfully."
                    st.rerun()
                else:
                    st.error(f"Failed to update jobsheet: {msg}")

@st.cache_data(ttl=60, show_spinner=False)
def _get_previous_clients():
    """Returns unique past client profiles ordered from newest to oldest."""
    try:
        from database import supabase
        res = (
            supabase.table("jobs")
            .select("client_name, contact_person, contact_phone, billing_type, gstin, billing_address, place_of_supply, job_id")
            .order("job_id", desc=True)
            .limit(500)
            .execute()
        )
        seen = set()
        clients = []
        for row in (res.data or []):
            cname = (row.get("client_name") or "").strip()
            if not cname:
                continue
            key = cname.lower()
            if key in seen:
                continue
            seen.add(key)
            clients.append({
                "client_name": cname,
                "contact_person": (row.get("contact_person") or "").strip(),
                "contact_phone": (row.get("contact_phone") or "").strip(),
                "billing_type": row.get("billing_type") or "NON_GST",
                "gstin": (row.get("gstin") or "").strip(),
                "billing_address": (row.get("billing_address") or "").strip(),
                "place_of_supply": row.get("place_of_supply") or "19 - West Bengal",
            })
        return clients
    except Exception:
        return []

def render(user):
    st.markdown(_UNIFORM_MODULE_CSS, unsafe_allow_html=True)

    # Render any queued notifications safely outside widget callbacks
    if st.session_state.get("sales_toast_msg"):
        st.toast(st.session_state.pop("sales_toast_msg"))
    if st.session_state.get("sales_err_msg"):
        st.error(st.session_state.pop("sales_err_msg"))

    st.subheader("Module 1: Order Intake & Commercial Jobsheet Creation")
    st.caption(
        f"Sales Representative: **{user['full_name']}** | Code: `{user.get('emp_code', 'N/A')}` | Role: `{user.get('account_type')}`"
    )

    is_management = user.get("account_type") in ["SUPER_ADMIN", "CEO", "MANAGER"]
    t_create, t_history = st.tabs(["Create New Jobsheet", "Order History & Modifications"])

    # =========================================================
    # TAB 1: CREATE NEW JOBSHEET (2D: HEIGHT x WIDTH ONLY)
    # =========================================================
    with t_create:
        suggested_no = get_next_job_no()
        if "s_manual_job_no" not in st.session_state:
            st.session_state["s_manual_job_no"] = str(suggested_no)

        if "sales_items" not in st.session_state:
            st.session_state.sales_items = [{
                "item_name": "",
                "height": 1.0,
                "width": 1.0,
                "dim_unit": "Inch",
                "quantity": 0.0,
                "rate": 0.0,
                "amount": 0.0,
                "specifications": "",
                "delivery_address": "",
            }]
        else:
            for itm in st.session_state.sales_items:
                if "height" not in itm:
                    itm["height"] = 1.0
                if "width" not in itm:
                    itm["width"] = 1.0
                if itm.get("dim_unit") not in ["Inch", "Ft"]:
                    itm["dim_unit"] = "Inch"

        st.markdown("### Jobsheet Creation Form")
        rail_col, form_col = st.columns([1.5, 8.5])

        with rail_col:
            st.markdown("""
                <div class="stepper-container">
                    <div class="stepper-item active"><span class="step-dot active"></span><span>1. Client Details</span></div>
                    <div class="step-line active"></div>
                    <div class="stepper-item"><span class="step-dot"></span><span>2. Item & Specifications</span></div>
                    <div class="step-line"></div>
                    <div class="stepper-item"><span class="step-dot"></span><span>3. Commercials</span></div>
                </div>
            """, unsafe_allow_html=True)

        with form_col:
            with st.container(border=True):
                st.markdown("#### 1. Client & Commercial Header")

                r1_c1, r1_c2 = st.columns([6, 4])
                with r1_c1:
                    billing_choice = st.radio(
                        "Billing Classification *",
                        options=["Non-GST Invoice", "GST Invoice"],
                        index=0,
                        horizontal=True,
                        key="s_billing_mode",
                    )
                    is_gst = "GST Invoice" in billing_choice
                with r1_c2:
                    st.text_input("Jobsheet Number *", key="s_manual_job_no", placeholder="e.g. 1081")

                r2_c1, r2_c2, r2_c3 = st.columns([6, 2, 2])
                with r2_c1:
                    billing_address = st.text_input(
                        "Billing Address" + (" *" if is_gst else " (Optional)"),
                        placeholder="e.g. 12/A Park Street, Kolkata - 700016",
                        key="s_baddr",
                    ).strip()
                with r2_c2:
                    due_date = st.date_input("Target Date *", min_value=date.today(), key="s_due")
                with r2_c3:
                    routed_desk = st.selectbox(
                        "Target Floor*",
                        options=["DESIGN", "PAYMENT", "PRODUCTION", "DISPATCH"],
                        format_func=lambda x: {
                            "DESIGN": "Design Floor",
                            "PAYMENT": "Accounts Floor",
                            "PRODUCTION": "Production Floor",
                            "DISPATCH": "Dispatch Floor",
                        }.get(x, x),
                        key="s_route",
                    )

                target_designer = None
                is_client_design = False
                if routed_desk == "DESIGN":
                    r3_c1, r3_c2, r3_c3, r3_c4 = st.columns([2.5, 2.5, 2.5, 2.5])
                else:
                    r3_c1, r3_c2, r3_c3 = st.columns([3.3, 3.3, 3.4])

                past_clients = _get_previous_clients()
                client_lookup = {c["client_name"]: c for c in past_clients}

                def _apply_selected_client():
                    picked = st.session_state.get("s_client_suggest", "")
                    if picked and picked != "-- Select matching client --" and picked in client_lookup:
                        prof = client_lookup[picked]
                        st.session_state["s_client"] = prof["client_name"]
                        if prof["contact_person"]:
                            st.session_state["s_contact"] = prof["contact_person"]
                        if prof["contact_phone"] and prof["contact_phone"] != "N/A":
                            st.session_state["s_phone"] = prof["contact_phone"]
                        if prof["billing_address"]:
                            st.session_state["s_baddr"] = prof["billing_address"]
                        if prof["billing_type"] == "GST":
                            st.session_state["s_billing_mode"] = "GST Invoice (B2B Tax Invoice)"
                            if prof["gstin"]:
                                st.session_state["s_gstin"] = prof["gstin"]
                            if prof["place_of_supply"]:
                                st.session_state["s_pos"] = prof["place_of_supply"]
                        st.session_state["s_client_suggest"] = "-- Select matching client --"

                with r3_c1:
                    client_name = st.text_input(
                        "Client / Corporate Entity *",
                        placeholder="Type 2-3 letters or enter new client...",
                        key="s_client",
                    ).strip()
                    if len(client_name) >= 2:
                        matches = [
                            c["client_name"]
                            for c in past_clients
                            if client_name.lower() in c["client_name"].lower()
                            and c["client_name"].lower() != client_name.lower()
                        ]
                        if matches:
                            st.selectbox(
                                "Matching Past Clients",
                                options=["-- Select matching client --"] + matches[:15],
                                key="s_client_suggest",
                                label_visibility="collapsed",
                                on_change=_apply_selected_client,
                            )
                with r3_c2:
                    contact_person = st.text_input("Contact Person", placeholder="e.g. Amitava Ghosh", key="s_contact").strip()
                with r3_c3:
                    contact_phone = st.text_input("Mobile / Contact Number", placeholder="e.g. 9830112233", key="s_phone").strip()

                is_client_design = False
                if routed_desk == "DESIGN":
                    with r3_c4:
                        target_designer = "OPEN_POOL"
                        designers_list = get_all_designers()
                        des_options = [
                            "Broadcast to All Designers (Open Claim)",
                            "Client-Provided Design (Self-Made)",
                        ] + [
                            f"{d['full_name']} (@{d['username']})" for d in designers_list
                        ]
                        chosen = st.selectbox("Assign Designer *", options=des_options, key="s_des_choice")
                        if chosen == "Client-Provided Design (Self-Made)":
                            is_client_design = True
                            target_designer = "Client-Provided Design (Self-Made)"
                        elif "Broadcast" not in chosen:
                            target_designer = chosen.split(" (@")[0].strip()

                gstin = ""
                place_of_supply = "19 - West Bengal"

                if is_gst:
                    st.markdown("##### GST Compliance Information")
                    gc1, gc2 = st.columns([1, 1])
                    with gc1:
                        gstin = st.text_input("Client GSTIN *", placeholder="e.g. 19AAAAA0000A1Z5", key="s_gstin").strip().upper()
                    with gc2:
                        place_of_supply = st.selectbox(
                            "Place of Supply (State) *",
                            options=[
                                "19 - West Bengal",
                                "10 - Bihar",
                                "20 - Jharkhand",
                                "21 - Odisha",
                                "18 - Assam",
                                "07 - Delhi",
                                "27 - Maharashtra",
                                "Other State",
                            ],
                            key="s_pos",
                        )

            with st.container(border=True):
                head_c1, head_c2 = st.columns([7, 3])
                with head_c1:
                    st.markdown("#### 2. Commercial Line Items & Specs")
                with head_c2:
                    if st.button("+ Add Item Row", key="btn_add_item_top", use_container_width=True):
                        st.session_state.sales_items.append({
                            "item_name": "",
                            "height": 1.0,
                            "width": 1.0,
                            "dim_unit": "Inch",
                            "quantity": 0.0,
                            "rate": 0.0,
                            "amount": 0.0,
                            "specifications": "",
                            "delivery_address": "",
                        })
                        st.rerun()

                rows_to_remove = []
                for idx, item in enumerate(st.session_state.sales_items):
                    with st.container(border=True):
                        top_c1, top_c2 = st.columns([9.2, 0.8])
                        with top_c1:
                            item["item_name"] = st.text_input(
                                f"Item Name #{idx+1} *",
                                value=item.get("item_name", ""),
                                placeholder="e.g. Backlit Flex Signboard",
                                key=f"item_name_{idx}",
                            )
                        with top_c2:
                            if len(st.session_state.sales_items) > 1:
                                st.markdown("<div style='height: 28px;'></div>", unsafe_allow_html=True)
                                if st.button("X", key=f"del_row_{idx}", help="Remove Item"):
                                    rows_to_remove.append(idx)

                        st.caption("Sizes / Dimensions (Height x Width — Default: 1 x 1):")
                        s_c1, s_c2, s_c3 = st.columns(3)
                        with s_c1:
                            item["height"] = st.number_input(
                                "Height (H)",
                                min_value=0.0,
                                value=float(item.get("height", 1.0)),
                                step=1.0,
                                key=f"item_hgt_{idx}",
                                on_change=_recalc_on_dim_change,
                                args=(idx,),
                            )
                        with s_c2:
                            item["width"] = st.number_input(
                                "Width (W)",
                                min_value=0.0,
                                value=float(item.get("width", 1.0)),
                                step=1.0,
                                key=f"item_wid_{idx}",
                                on_change=_recalc_on_dim_change,
                                args=(idx,),
                            )
                        with s_c3:
                            unit_options = ["Inch", "Ft"]
                            cur_u = item.get("dim_unit", "Inch")
                            u_idx = unit_options.index(cur_u) if cur_u in unit_options else 0
                            item["dim_unit"] = st.selectbox("Size Unit", unit_options, index=u_idx, key=f"item_dunit_{idx}")

                        st.caption("Commercials (Fill any 2 fields to auto-calculate the 3rd):")
                        r_c1, r_c2, r_c3 = st.columns(3)
                        with r_c1:
                            item["quantity"] = st.number_input(
                                "Quantity",
                                min_value=0.0,
                                value=float(item.get("quantity", 0.0)),
                                step=1.0,
                                key=f"item_qty_{idx}",
                                on_change=_sync_commercials,
                                args=(idx, "qty"),
                            )
                        with r_c2:
                            item["rate"] = st.number_input(
                                "Rate (INR)",
                                min_value=0.0,
                                value=float(item.get("rate", 0.0)),
                                step=10.0,
                                key=f"item_rate_{idx}",
                                on_change=_sync_commercials,
                                args=(idx, "rate"),
                            )
                        with r_c3:
                            item["amount"] = st.number_input(
                                "Total Amount (INR)",
                                min_value=0.0,
                                value=float(item.get("amount", 0.0)),
                                step=50.0,
                                key=f"item_amt_{idx}",
                                on_change=_sync_commercials,
                                args=(idx, "amount"),
                            )

                        d_c1, d_c2 = st.columns(2)
                        with d_c1:
                            item["specifications"] = st.text_input(
                                "Technical Specifications / Material Notes",
                                value=item.get("specifications", ""),
                                placeholder="e.g. 5mm Clear Acrylic, 3M vinyl, LED modules",
                                key=f"item_spec_{idx}",
                            )
                        with d_c2:
                            item["delivery_address"] = st.text_input(
                                "Delivery Address / Branch Location",
                                value=item.get("delivery_address", ""),
                                placeholder="e.g. Salt Lake Sector V Office",
                                key=f"item_addr_{idx}",
                            )

                if rows_to_remove:
                    for r_idx in sorted(rows_to_remove, reverse=True):
                        st.session_state.sales_items.pop(r_idx)
                    st.rerun()

            grand_total = sum(float(it.get("amount", 0.0)) for it in st.session_state.sales_items)

            with st.container(border=True):
                sub_col1, sub_col2 = st.columns([7, 3])
                with sub_col1:
                    st.markdown(
                        f"<div style='font-size: 15px; font-weight: 700; color: #1e293b; padding-top: 6px;'>"
                        f"Grand Total Order Value: <span style='color: #1e293b;'>INR {grand_total:,.2f}</span>"
                        f"</div>",
                        unsafe_allow_html=True,
                    )
                with sub_col2:
                    submit_clicked = st.button("Submit & Dispatch Jobsheet", type="primary", use_container_width=True)

            if submit_clicked:
                raw_input = st.session_state.get("s_manual_job_no", "").strip()
                clean_job_no = raw_input.lstrip("#").strip() if raw_input else str(get_next_job_no())
                c_name = str(client_name).strip() if client_name else ""
                c_person = str(contact_person).strip() if contact_person else "Direct Client"
                c_phone = str(contact_phone).strip() if contact_phone else "N/A"

                if not clean_job_no:
                    st.error("Please provide a valid Jobsheet Number.")
                elif not c_name:
                    st.error("Please fill in mandatory field: Client / Corporate Entity")
                elif is_gst and (not gstin or len(gstin) < 15):
                    st.error("Please provide a valid 15-character GSTIN for GST Tax Invoices.")
                elif is_gst and not billing_address:
                    st.error("Registered Billing Address is required for GST Tax Invoices.")
                elif any(not it.get("item_name", "").strip() for it in st.session_state.sales_items):
                    st.error("Please ensure every added line item has a valid name.")
                else:
                    final_stage = "PRODUCTION" if (routed_desk == "DESIGN" and is_client_design) else routed_desk
                    final_designer = None if (routed_desk == "DESIGN" and is_client_design) else (target_designer if routed_desk == "DESIGN" else None)

                    header_payload = {
                        "job_no": clean_job_no,
                        "client_name": c_name,
                        "contact_person": c_person,
                        "contact_phone": c_phone,
                        "due_date": str(due_date),
                        "order_taken_by": user["full_name"],
                        "current_stage": final_stage,
                        "assigned_designer": final_designer,
                        "is_returned": False,
                        "billing_type": "GST" if is_gst else "NON_GST",
                        "gstin": gstin if is_gst else None,
                        "billing_address": billing_address if billing_address else None,
                        "place_of_supply": place_of_supply if is_gst else None,
                        "is_billed": False,
                    }

                    prepared_items = []
                    for it in st.session_state.sales_items:
                        size_str = f"Size: {it.get('height', 1.0)} x {it.get('width', 1.0)} {it.get('dim_unit', 'Inch')}"
                        full_spec = it.get("specifications", "").strip()
                        if size_str:
                            full_spec = f"{size_str} | {full_spec}" if full_spec else size_str

                        prepared_items.append({
                            "item_name": it["item_name"].strip(),
                            "specifications": full_spec,
                            "quantity": it["quantity"],
                            "unit": "Pcs",
                            "rate": it["rate"],
                            "amount": it["amount"],
                            "delivery_address": it.get("delivery_address", "").strip(),
                        })

                    ok, msg = create_job_sheet(header_payload, prepared_items)
                    if ok:
                        try:
                            from email_service import send_new_jobsheet_alert
                            send_new_jobsheet_alert(header_payload, prepared_items)
                        except Exception:
                            pass

                        des_msg = (
                            " (Client-Provided Design — skipped Design)"
                            if (routed_desk == "DESIGN" and is_client_design)
                            else (f" (Assigned to: `{final_designer}`)" if routed_desk == "DESIGN" else "")
                        )
                        st.success(f"Job Sheet #{clean_job_no} created successfully and routed to `{final_stage}`{des_msg}!")
                        st.session_state.sales_items = [{
                            "item_name": "",
                            "height": 1.0,
                            "width": 1.0,
                            "dim_unit": "Inch",
                            "quantity": 0.0,
                            "rate": 0.0,
                            "amount": 0.0,
                            "specifications": "",
                            "delivery_address": "",
                        }]
                        if "s_manual_job_no" in st.session_state:
                            del st.session_state["s_manual_job_no"]
                        st.rerun()
                    else:
                        st.error(f"Failed to create jobsheet: {msg}")

    # =========================================================
    # TAB 2: ORDER HISTORY & MODIFICATIONS
    # =========================================================
    with t_history:
        my_jobs = get_user_created_jobs(user["full_name"], is_management=is_management) or []

        # Track jobs queued for Admin/CEO deletion approval so they hide immediately from the list
        if "sales_pending_delete_ids" not in st.session_state:
            st.session_state["sales_pending_delete_ids"] = set()

        def _submit_delete_request_to_admin(job_obj):
            jid_val = job_obj["job_id"]
            jno_val = job_obj.get("job_no", str(jid_val))
            try:
                from database import supabase
                supabase.table("jobs").update({
                    "is_returned": True,
                    "returned_by": f"{user['full_name']} (Delete Request)",
                    "return_reason": f"DELETE_REQUEST: Sales requested deletion of Job #{jno_val} — awaiting Admin/CEO approval."
                }).eq("job_id", int(jid_val)).execute()

                st.session_state["sales_pending_delete_ids"].add(jid_val)
                log_audit(
                    user["user_id"],
                    "DELETE_REQUEST_ADMIN_CEO",
                    f"Sales rep {user['full_name']} requested deletion of Job #{jno_val} (ID: {jid_val}) for Admin/CEO approval"
                )
                return True
            except Exception as e:
                st.session_state["sales_err_msg"] = f"Failed to submit delete request for JOB-{jno_val}: {e}"
                return False

        floor_names = {
            "DESIGN": "Design Desk",
            "PAYMENT": "Accounts Desk",
            "PRODUCTION": "Production Floor",
            "QC": "Quality Check",
            "DISPATCH": "Dispatch Desk",
            "BILLING_REVIEW": "Billing Review",
            "BILLING": "Billing Desk",
            "SETTLED": "Settled & Closed",
        }

        stage_progress = {
            "DESIGN": 15,
            "PAYMENT": 30,
            "PRODUCTION": 45,
            "QC": 60,
            "DISPATCH": 65,
            "BILLING_REVIEW": 70,
            "BILLING": 85,
            "SETTLED": 100,
        }

        pill_classes = {
            "DESIGN": "pill-design",
            "PAYMENT": "pill-payment",
            "PRODUCTION": "pill-production",
            "QC": "pill-qc",
            "DISPATCH": "pill-dispatch",
            "BILLING_REVIEW": "pill-billing",
            "BILLING": "pill-billing",
            "SETTLED": "pill-settled",
        }

        def _reset_sales_filters():
            _clear_active_modals()
            st.session_state["sales_search_kw"] = ""
            st.session_state["sales_floor_filter"] = "All Statuses"
            st.session_state["sales_sort_filter"] = "Recent Jobs (Newest First)"
            st.session_state["sales_page_num"] = 1

        with st.container(border=True):
            f1, f2, f3, f4 = st.columns([2.5, 2.5, 2.5, 1.5])
            with f1:
                search_kw = st.text_input(
                    "Search Orders",
                    placeholder="Search Job No, Client, Contact...",
                    key="sales_search_kw",
                    on_change=_clear_active_modals,
                ).strip().lower()
            with f2:
                status_choices = ["All Statuses"] + list(floor_names.values())
                sel_floor = st.selectbox(
                    "Floor Status",
                    options=status_choices,
                    key="sales_floor_filter",
                    on_change=_clear_active_modals,
                )
            with f3:
                sort_order = st.selectbox(
                    "Sort By",
                    options=["Recent Jobs (Newest First)", "Oldest Jobs", "Delivery Due Soonest"],
                    key="sales_sort_filter",
                    on_change=_clear_active_modals,
                )
            with f4:
                st.markdown("<div style='height: 28px;'></div>", unsafe_allow_html=True)
                st.button("Reset Filters", type="secondary", use_container_width=True, key="sales_reset_btn", on_click=_reset_sales_filters)

        filtered_jobs = []
        for j in my_jobs:
            # Exclude jobs already requested for deletion by the user
            if j["job_id"] in st.session_state["sales_pending_delete_ids"]:
                continue
            if str(j.get("return_reason") or "").startswith("DELETE_REQUEST:"):
                continue

            stg = j.get("current_stage", "DESIGN")
            stg_clean = floor_names.get(stg, stg)
            if sel_floor != "All Statuses" and stg_clean != sel_floor:
                continue
            if search_kw:
                comb_text = f"{j.get('job_no', '')} {j.get('client_name', '')} {j.get('contact_person', '')} {j.get('contact_phone', '')}".lower()
                if search_kw not in comb_text:
                    continue
            filtered_jobs.append(j)

        if sort_order == "Recent Jobs (Newest First)":
            filtered_jobs.sort(key=lambda x: x.get("job_id", 0), reverse=True)
        elif sort_order == "Oldest Jobs":
            filtered_jobs.sort(key=lambda x: x.get("job_id", 0))
        elif sort_order == "Delivery Due Soonest":
            filtered_jobs.sort(key=lambda x: str(x.get("due_date", "9999-99-99")))

        ROWS_PER_PAGE = 15
        total_records = len(filtered_jobs)
        total_pages = max(1, (total_records + ROWS_PER_PAGE - 1) // ROWS_PER_PAGE)

        if "sales_page_num" not in st.session_state:
            st.session_state.sales_page_num = 1
        if st.session_state.sales_page_num > total_pages:
            st.session_state.sales_page_num = total_pages

        curr_page = st.session_state.sales_page_num
        start_idx = (curr_page - 1) * ROWS_PER_PAGE
        end_idx = min(start_idx + ROWS_PER_PAGE, total_records)
        page_records = filtered_jobs[start_idx:end_idx]

        selected_job_ids = [
            j["job_id"] for j in page_records if st.session_state.get(f"tbl_chk_{j['job_id']}", False)
        ]

        bar_col1, bar_col2 = st.columns([7, 3])
        with bar_col1:
            st.caption(f"Showing **{start_idx + 1 if total_records else 0} to {end_idx}** of **{total_records}** records")
        with bar_col2:
            if selected_job_ids:
                if st.button(f"Request Delete ({len(selected_job_ids)})", type="primary", use_container_width=True, key="btn_bulk_del_req"):
                    _clear_active_modals()
                    sent_count = 0
                    for del_jid in selected_job_ids:
                        job_obj = next((x for x in page_records if x["job_id"] == del_jid), None)
                        if job_obj and _submit_delete_request_to_admin(job_obj):
                            sent_count += 1
                        if f"tbl_chk_{del_jid}" in st.session_state:
                            del st.session_state[f"tbl_chk_{del_jid}"]
                    if sent_count:
                        st.session_state["sales_toast_msg"] = f"Deletion request for {sent_count} job(s) sent to Admin/CEO."
                    st.rerun()

        if not page_records:
            st.info("No matching job orders found.")
        else:
            st.markdown("""
                <div class="adnet-table-header" style="padding: 10px 14px;">
                    <div style="display: grid; grid-template-columns: 0.3fr 1fr 1fr 1.8fr 1.6fr 1.1fr 0.9fr 1.3fr 1.6fr; align-items: center; gap: 8px;">
                        <div class="tbl-cell-header">&nbsp;</div>
                        <div class="tbl-cell-header">Job No.</div>
                        <div class="tbl-cell-header">Date</div>
                        <div class="tbl-cell-header">Client</div>
                        <div class="tbl-cell-header">Contact</div>
                        <div class="tbl-cell-header">Delivery Date</div>
                        <div class="tbl-cell-header" style="text-align: center;">Progress</div>
                        <div class="tbl-cell-header" style="text-align: center;">Status</div>
                        <div class="tbl-cell-header" style="text-align: center;">Action</div>
                    </div>
                </div>
            """, unsafe_allow_html=True)

            def _open_view_modal(target_jid):
                st.session_state["sales_edit_jid"] = None
                st.session_state["sales_view_jid"] = target_jid

            for j in page_records:
                jid = j["job_id"]
                job_no = j.get("job_no", str(jid))
                created_date = str(j.get("created_at", ""))[:10] or "N/A"
                client_name = j.get("client_name") or "N/A"
                contact_p = j.get("contact_person") or "N/A"
                contact_ph = j.get("contact_phone") or "N/A"
                due_date_str = str(j.get("due_date") or "N/A")
                stg = j.get("current_stage", "DESIGN")
                stg_display = floor_names.get(stg, stg)
                pill_style = pill_classes.get(stg, "pill-design")
                pct = stage_progress.get(stg, 15)

                r_chk, r_no, r_date, r_client, r_contact, r_due, r_prog, r_stat, r_act = st.columns(
                    [0.3, 1, 1, 1.8, 1.6, 1.1, 0.9, 1.3, 1.6]
                )

                with r_chk:
                    st.checkbox(
                        " ",
                        key=f"tbl_chk_{jid}",
                        label_visibility="collapsed",
                        on_change=_clear_active_modals,
                    )

                with r_no:
                    st.button(f"JOB-{job_no}", key=f"lnk_no_{jid}", type="tertiary", help="Click to view job details", on_click=_open_view_modal, args=(jid,))

                with r_date:
                    st.button(created_date, key=f"lnk_dt_{jid}", type="tertiary", on_click=_open_view_modal, args=(jid,))

                with r_client:
                    st.button(client_name, key=f"lnk_cl_{jid}", type="tertiary", help=client_name, on_click=_open_view_modal, args=(jid,))

                with r_contact:
                    st.button(f"{contact_p} ({contact_ph})", key=f"lnk_ct_{jid}", type="tertiary", on_click=_open_view_modal, args=(jid,))

                with r_due:
                    st.button(due_date_str, key=f"lnk_due_{jid}", type="tertiary", on_click=_open_view_modal, args=(jid,))

                with r_prog:
                    st.markdown(
                        f"<div class='adnet-progress-circle-red' style='background: conic-gradient(#E11D48 {pct}%, #e2e8f0 0); border: 2px solid #ffffff;'>"
                        f"<div style='background: #ffffff; width: 26px; height: 26px; border-radius: 50%; display: flex; align-items: center; justify-content: center; color: #1e293b; font-size: 10px; font-weight: 700;'>"
                        f"{pct}%</div></div>",
                        unsafe_allow_html=True,
                    )

                with r_stat:
                    st.markdown(
                        f"<div style='text-align: center; padding-top: 6px;'>"
                        f"<span class='adnet-pill {pill_style}'>{stg_display}</span>"
                        f"</div>",
                        unsafe_allow_html=True,
                    )

                with r_act:
                    def _on_sales_action_change(target_job=j):
                        t_jid = target_job["job_id"]
                        choice = st.session_state.get(f"act_drp_{t_jid}")
                        st.session_state["sales_view_jid"] = None
                        if choice == "Edit":
                            _clear_edit_widget_state(t_jid)
                            st.session_state["sales_edit_jid"] = t_jid
                        elif choice == "Delete":
                            st.session_state["sales_edit_jid"] = None
                            if _submit_delete_request_to_admin(target_job):
                                st.session_state["sales_toast_msg"] = f"Delete request for JOB-{target_job.get('job_no', t_jid)} sent to Admin/CEO."
                        st.session_state[f"act_drp_{t_jid}"] = "Select Action"

                    st.selectbox(
                        "Action",
                        options=["Select Action", "Edit", "Delete"],
                        index=0,
                        key=f"act_drp_{jid}",
                        label_visibility="collapsed",
                        on_change=_on_sales_action_change,
                        args=(j,),
                    )

            # Open Edit Modal directly when "Edit" is selected
            edit_jid = st.session_state.get("sales_edit_jid")
            view_jid = st.session_state.get("sales_view_jid")

            if edit_jid:
                target_job = next((x for x in my_jobs if x["job_id"] == edit_jid), None)
                if target_job:
                    _show_sales_edit_modal(target_job, user)
            elif view_jid:
                target_job = next((x for x in my_jobs if x["job_id"] == view_jid), None)
                if target_job:
                    _show_sales_job_details_modal(target_job, floor_names)

            # Bottom Pagination Bar
            if total_pages > 1:
                st.markdown("<br>", unsafe_allow_html=True)
                p_c1, p_c2, p_c3, p_c4, p_c5 = st.columns([2, 1, 2, 1, 2])
                with p_c2:
                    if st.button("◀ Previous", disabled=(curr_page <= 1), use_container_width=True, key="sales_pg_prev"):
                        _clear_active_modals()
                        st.session_state.sales_page_num = max(1, curr_page - 1)
                        st.rerun()
                with p_c3:
                    st.markdown(
                        f"<div style='text-align: center; padding-top: 6px; font-size: 13px; font-weight: 600; color: #1e293b;'>"
                        f"Page {curr_page} of {total_pages}"
                        f"</div>",
                        unsafe_allow_html=True,
                    )
                with p_c4:
                    if st.button("Next ▶", disabled=(curr_page >= total_pages), use_container_width=True, key="sales_pg_next"):
                        _clear_active_modals()
                        st.session_state.sales_page_num = min(total_pages, curr_page + 1)
                        st.rerun()