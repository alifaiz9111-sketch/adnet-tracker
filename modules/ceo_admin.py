from datetime import date
import streamlit as st
from database import (
    supabase,
    get_all_users,
    create_user,
    update_user_status,
    update_user_permissions,
    delete_user,
    extend_job_deadline,
    delete_job_sheet,
    get_all_vendors,
    create_vendor,
    update_vendor_status,
    delete_vendor,
    reject_job_deletion_request,
    get_monthly_revenue,
    get_job_count,
    get_at_risk_jobs,
    get_jobs_by_stage,
    get_jobs_by_employee,
    get_filtered_jobs,
    get_job_items,
    export_jobs_csv,
    export_jobs_excel,
    export_jobs_pdf
)

# Uniform CSS matching Module 2 style
_UNIFORM_MODULE_CSS = """
<style>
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

div[data-testid="stAppViewContainer"] .main button[kind="primary"] p,
div[data-testid="stAppViewContainer"] .main button[kind="primary"] span,
div[data-testid="stDialog"] button[kind="primary"] p,
div[data-testid="stDialog"] button[kind="primary"] span {
    color: #ffffff !important;
    font-size: 13px !important;
    font-weight: 600 !important;
}

.tbl-cell-header {
    font-size: 13px !important;
    font-family: inherit !important;
    font-weight: 700 !important;
    color: #1e293b !important;
    letter-spacing: 0.3px;
    text-transform: uppercase;
}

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
    align-items: center !important;
    display: flex !important;
    height: 38px !important;
    min-height: 38px !important;
    max-height: 38px !important;
    width: 100% !important;
    line-height: 1.4 !important;
    white-space: nowrap !important;
    overflow: hidden !important;
    text-overflow: ellipsis !important;
}

div[data-testid="stHorizontalBlock"] button[kind="tertiary"]:hover {
    color: #E11D48 !important;
    text-decoration: underline !important;
    background: transparent !important;
}

.adnet-table-header {
    background-color: #f8fafc;
    border: 1px solid #e2e8f0;
    border-radius: 8px 8px 0 0;
    padding: 12px 14px;
    font-size: 12px !important;
    font-weight: 700 !important;
    color: #475569 !important;
    letter-spacing: 0.4px;
    text-transform: uppercase;
}

.adnet-pill {
    display: inline-block;
    font-size: 11px;
    font-weight: 600;
    padding: 3px 10px;
    border-radius: 14px;
    text-align: center;
    white-space: nowrap;
}
</style>
"""


def _clear_active_modals():
    st.session_state["ceo_view_jid"] = None


@st.dialog("Jobsheet Details")
def _show_ceo_job_details_modal(job):
    st.markdown(_UNIFORM_MODULE_CSS, unsafe_allow_html=True)
    jid = job["job_id"]
    job_no = job.get("job_no", str(jid))
    items = get_job_items(jid) or []
    total_val = sum(float(it.get("amount", 0) or 0) for it in items)

    st.markdown(f"### JOB-{job_no} — {job.get('client_name', 'N/A')}")
    st.caption(
        f"**Status:** `{job.get('current_stage', 'DESIGN')}` | "
        f"**Booked Date:** `{str(job.get('created_at', ''))[:10] or 'N/A'}` | "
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
    if not items:
        st.info("No line items logged for this order.")
    else:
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
    if st.button("Close", use_container_width=True, key=f"cls_ceo_view_{jid}"):
        st.session_state["ceo_view_jid"] = None
        st.rerun()

@st.cache_data(ttl=15, show_spinner=False)
def _fetch_overview_kpi_data():
    jobs_res = (
        supabase.table("jobs")
        .select("job_id, current_stage, is_billed, due_date, created_at")
        .execute()
    )
    jobs = jobs_res.data or []
    job_ids = [j["job_id"] for j in jobs if j.get("job_id") is not None]

    totals_map = {}
    if job_ids:
        items_res = (
            supabase.table("job_items")
            .select("job_id, amount")
            .in_("job_id", job_ids)
            .execute()
        )
        for row in (items_res.data or []):
            jid = row["job_id"]
            totals_map[jid] = totals_map.get(jid, 0.0) + float(row.get("amount", 0) or 0)

    advance_total = 0.0
    for tbl, col in [("payments", "amount"), ("job_payments", "amount"), ("advances", "amount")]:
        try:
            p_res = supabase.table(tbl).select(col).execute()
            if p_res.data is not None:
                advance_total = sum(float(r.get(col, 0) or 0) for r in p_res.data)
                break
        except Exception:
            continue

    return jobs, totals_map, advance_total

def render_overview(user):
    st.subheader("👑 Executive Overview & Floor KPI Monitor")
    st.caption("High-level floor throughput, revenue analytics, and active job controls.")

    monthly_rev = get_monthly_revenue()
    remaining_jobs = get_job_count()
    at_risk_list = get_at_risk_jobs()
    stage_counts = get_jobs_by_stage()
    employee_counts = get_jobs_by_employee()

    try:
        kpi_jobs, totals_map, advance_received = _fetch_overview_kpi_data()
    except Exception:
        kpi_jobs, totals_map, advance_received = [], {}, 0.0

    final_billing_stages = {"BILLING_REVIEW", "CA_AUDIT", "SETTLED"}
    today_str = str(date.today())

    open_value = 0.0
    open_orders_count = 0
    overdue_count = 0
    todays_value = 0.0
    todays_orders_count = 0

    for j in kpi_jobs:
        jid = j.get("job_id")
        amt = totals_map.get(jid, 0.0)
        stage = (j.get("current_stage") or "").upper()
        is_billed = bool(j.get("is_billed"))
        is_open = (stage not in final_billing_stages) and not is_billed

        if is_open:
            open_orders_count += 1
            open_value += amt

            due_str = str(j.get("due_date") or "")[:10]
            if due_str and due_str < today_str:
                overdue_count += 1

        created_str = str(j.get("created_at") or "")[:10]
        if created_str == today_str:
            todays_orders_count += 1
            todays_value += amt

    balance_amount = open_value - advance_received

    # --- TOP KPI METRICS ---
    k1, k2, k3, k4 = st.columns(4)
    with k1:
        st.metric(
            "Revenue This Month",
            f"₹ {monthly_rev:,.2f}",
            help="Total revenue recorded for the current month",
        )
    with k2:
        st.metric(
            "Total Jobs Remaining",
            remaining_jobs,
            help="Total active jobs currently on the floor",
        )
    with k3:
        st.metric(
            "At-Risk / Overdue",
            len(at_risk_list),
            delta="Urgent" if len(at_risk_list) > 0 else "Normal",
            delta_color="inverse" if len(at_risk_list) > 0 else "normal",
            help="Jobs flagged as at-risk or approaching deadline",
        )
    with k4:
        st.metric(
            "Active Modules",
            len(stage_counts),
            help="Number of workflow stages with active jobs",
        )

    # --- PIPELINE & DAILY KPI METRICS ---
    p1, p2, p3 = st.columns(3)
    with p1:
        st.metric(
            "Open Value",
            f"₹ {open_value:,.2f}",
            help="Total amount of jobs not yet in Final Billing",
        )
    with p2:
        st.metric(
            "Open Orders",
            open_orders_count,
            help="Total number of jobs not yet in Final Billing",
        )
    with p3:
        st.metric(
            "Over Due",
            overdue_count,
            delta="Action Needed" if overdue_count > 0 else "On Track",
            delta_color="inverse" if overdue_count > 0 else "normal",
            help="Total number of jobs past their due date",
        )

    d1, d2, d3 = st.columns(3)
    with d1:
        st.metric(
            "Today`s Value",
            f"₹ {todays_value:,.2f}",
            help="Total amount of jobs booked today",
        )
    with d2:
        st.metric(
            "Open Orders",
            todays_orders_count,
            help="Job intakes created today",
        )
    with d3:
        st.metric(
            "Balance",
            f"₹ {balance_amount:,.2f}",
            help="Open Value minus Advance Payment received",
        )

    st.markdown("---")

    # --- PENDING BREAKDOWN (MODULES & EMPLOYEES) ---
    b_col1, b_col2 = st.columns(2)
    with b_col1:
        with st.container(border=True):
            st.markdown("##### 📊 Pending Jobs by Module / Stage")
            if stage_counts:
                for stg, cnt in stage_counts.items():
                    st.markdown(f"- **{stg}**: `{cnt} jobs`")
            else:
                st.info("No active module queues.")
    with b_col2:
        with st.container(border=True):
            st.markdown("##### 👥 Pending Jobs by Employee")
            if employee_counts:
                for emp, cnt in employee_counts.items():
                    st.markdown(f"- **{emp}**: `{cnt} jobs`")
            else:
                st.info("No active employee assignments.")

    st.markdown("---")

    # --- FILTERABLE JOB LIST & DOWNLOAD EXPORTS ---
    st.markdown("#### 🔍 Filterable Job List & Exports")

    stage_options = ["All"] + list(stage_counts.keys())
    employee_options = ["All"] + list(employee_counts.keys())

    f_col1, f_col2, f_col3 = st.columns([2, 2, 2])
    with f_col1:
        sel_stage = st.selectbox("Filter by Module / Stage", options=stage_options, key="ceo_filter_stage")
    with f_col2:
        sel_emp = st.selectbox("Filter by Employee", options=employee_options, key="ceo_filter_emp")
    with f_col3:
        export_fmt = st.selectbox("Export Format", options=["CSV", "Excel", "PDF"], key="ceo_export_fmt")

    filtered_jobs = get_filtered_jobs(
        filter_stage=sel_stage if sel_stage != "All" else None,
        filter_employee=sel_emp if sel_emp != "All" else None
    )

    st.caption(f"Showing **{len(filtered_jobs)}** matching job(s)")

    if export_fmt == "CSV":
        csv_data = export_jobs_csv(sel_stage if sel_stage != "All" else None, sel_emp if sel_emp != "All" else None)
        if csv_data:
            st.download_button("📥 Download Filtered Jobs (CSV)", data=csv_data, file_name="adnet_jobs_report.csv", mime="text/csv", use_container_width=True)
    elif export_fmt == "Excel":
        excel_data = export_jobs_excel(sel_stage if sel_stage != "All" else None, sel_emp if sel_emp != "All" else None)
        if excel_data:
            st.download_button("📥 Download Filtered Jobs (Excel)", data=excel_data, file_name="adnet_jobs_report.xlsx", mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", use_container_width=True)
    elif export_fmt == "PDF":
        pdf_data = export_jobs_pdf(sel_stage if sel_stage != "All" else None, sel_emp if sel_emp != "All" else None)
        if pdf_data:
            st.download_button("📥 Download Filtered Jobs (PDF)", data=pdf_data, file_name="adnet_jobs_report.pdf", mime="application/pdf", use_container_width=True)

    # --- TABLE HEADER ---
    st.markdown("""
    <div class="adnet-table-header" style="padding: 10px 14px;">
        <div style="display: grid; grid-template-columns: 0.3fr 1fr 1fr 2fr 1.8fr 1.1fr 1.3fr; align-items: center; gap: 8px;">
            <div class="tbl-cell-header">&nbsp;</div>
            <div class="tbl-cell-header">Job No.</div>
            <div class="tbl-cell-header">Date</div>
            <div class="tbl-cell-header">Client</div>
            <div class="tbl-cell-header">Contact</div>
            <div class="tbl-cell-header">Delivery Date</div>
            <div class="tbl-cell-header">Assigned Designer</div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    def _open_view_modal(target_jid):
        st.session_state["ceo_view_jid"] = target_jid

    # --- TABLE DATA ROWS ---
    if not filtered_jobs:
        st.info("No jobs found matching the selected filters.")
    else:
        for j in filtered_jobs:
            jid = j["job_id"]
            job_no = j.get("job_no", str(jid))
            created_date = str(j.get("created_at", ""))[:10] or "N/A"
            client_name = j.get("client_name") or "N/A"
            contact_p = j.get("contact_person") or "N/A"
            contact_ph = j.get("contact_phone") or "N/A"
            due_date_str = str(j.get("due_date") or "N/A")
            contact_label = f"{contact_p} ({contact_ph})" if contact_ph != "N/A" else contact_p
            designer = j.get("assigned_designer") or "Unassigned"

            r_chk, r_no, r_date, r_client, r_contact, r_due, r_designer = st.columns(
                [0.3, 1, 1, 2, 1.8, 1.1, 1.3],
                vertical_alignment="center",
            )

            with r_chk:
                st.checkbox(" ", key=f"ceo_chk_{jid}", label_visibility="collapsed", on_change=_clear_active_modals)

            with r_no:
                st.button(f"JOB-{job_no}", key=f"ceo_no_{jid}", type="tertiary", help="Click to view job details", on_click=_open_view_modal, args=(jid,))

            with r_date:
                st.button(created_date, key=f"ceo_dt_{jid}", type="tertiary", on_click=_open_view_modal, args=(jid,))

            with r_client:
                st.button(client_name, key=f"ceo_cl_{jid}", type="tertiary", help=client_name, on_click=_open_view_modal, args=(jid,))

            with r_contact:
                st.button(contact_label, key=f"ceo_cp_{jid}", type="tertiary", help=contact_label, on_click=_open_view_modal, args=(jid,))

            with r_due:
                st.button(due_date_str, key=f"ceo_due_{jid}", type="tertiary", on_click=_open_view_modal, args=(jid,))

            with r_designer:
                st.button(designer, key=f"ceo_des_{jid}", type="tertiary", help=designer, on_click=_open_view_modal, args=(jid,))

            st.markdown("<hr style='margin: 4px 0 8px 0; border: none; border-top: 1px solid #edf2f7;' />", unsafe_allow_html=True)

    # Open Details Modal
    view_jid = st.session_state.get("ceo_view_jid")
    if view_jid:
        target_job = next((x for x in filtered_jobs if x["job_id"] == view_jid), None)
        if target_job:
            _show_ceo_job_details_modal(target_job)

    # --- PENDING DELETION REQUESTS ---
    try:
        jobs_res = supabase.table("jobs").select("*").execute()
        all_jobs = jobs_res.data or []
    except Exception:
        all_jobs = []

    del_requested_jobs = [j for j in all_jobs if (j.get("return_reason") or "").startswith("[DELETION_REQ]")]

    if del_requested_jobs:
        st.markdown("---")
        st.error(f"🚨 **{len(del_requested_jobs)} Jobsheet Deletion Request(s) Pending Approval**")
        for dj in del_requested_jobs:
            with st.container(border=True):
                dc1, dc2, dc3 = st.columns([3, 2, 2])
                with dc1:
                    st.markdown(f"**Job #{dj.get('job_no')} — {dj.get('client_name')}**")
                    clean_reason = dj.get("return_reason", "").replace("[DELETION_REQ]", "").strip()
                    st.caption(f"📝 {clean_reason}")
                with dc2:
                    st.caption(f"Stage: `{dj.get('current_stage')}` | Due: `{dj.get('due_date')}`")
                    st.caption(f"Booked by: `{dj.get('order_taken_by', 'N/A')}`")
                with dc3:
                    btn_a, btn_r = st.columns(2)
                    with btn_a:
                        if st.button("🗑️ Approve & Delete", key=f"appr_del_{dj['job_id']}", type="primary", use_container_width=True):
                            delete_job_sheet(dj["job_id"])
                            _fetch_overview_kpi_data.clear()
                            st.success(f"Job #{dj.get('job_no')} deleted permanently.")
                            st.rerun()
                    with btn_r:
                        if st.button("❌ Reject", key=f"rej_del_{dj['job_id']}", use_container_width=True):
                            reject_job_deletion_request(dj["job_id"])
                            _fetch_overview_kpi_data.clear()
                            st.info(f"Deletion request rejected for Job #{dj.get('job_no')}.")
                            st.rerun()

    return


def render_user_management(user):
    st.subheader("👥 Staff & RBAC Administration")
    st.caption("Manage employee identities, workstation permissions, floor stations, and access status.")

    tab_users, tab_add, tab_vendors = st.tabs(["Active Staff Directory", "Add New Staff Member", "Vendor Lists"])

    with tab_users:
        users = get_all_users()
        current_account_type = user.get("account_type")
        display_users = [u for u in users if not (current_account_type == "CEO" and u.get("username") == "admin")]

        if not display_users:
            st.info("No staff members found.")
        else:
            for u in display_users:
                with st.container(border=True):
                    c1, c2, c3 = st.columns([2.5, 2, 1.5])
                    with c1:
                        emp_badge = f"`[{u.get('emp_code')}]` " if u.get("emp_code") else ""
                        st.markdown(f"### {emp_badge}{u.get('full_name')}")
                        st.caption(f"👤 Username: `@{u.get('username')}` | 📱 Mobile: `{u.get('phone', 'N/A')}`")
                        if u.get("email"):
                            st.caption(f"✉️ Email: `{u.get('email')}`")
                        st.caption(f"Role: `{u.get('account_type')}` | Last Login: `{u.get('last_login', 'Never')}`")

                    with c2:
                        st.markdown(f"**Primary Station:** `{u.get('primary_station', 'Unassigned')}`")
                        vendor_badge = "✅ Allowed" if u.get("can_manage_vendors") else "❌ No Access"
                        st.markdown(f"**Manage Vendors:** {vendor_badge}")
                        st.write(f"**Allowed Modules:** {', '.join(u.get('permissions', []) or ['None'])}")

                    with c3:
                        if u.get("username") == "admin":
                            st.info("System Root Account")
                        else:
                            is_active = u.get("is_active", True)
                            status_label = "🟢 Active" if is_active else "🔴 Inactive"
                            st.markdown(f"**Status:** {status_label}")

                            with st.popover("✏️ Edit Role & Modules", use_container_width=True):
                                st.markdown(f"**Modify Access for @{u.get('username')}**")
                                cur_perms = u.get("permissions") or []
                                cur_station = u.get("primary_station") or ""
                                cur_role = u.get("account_type", "STAFF")

                                edit_station = st.text_input("Primary Station", value=cur_station, key=f"e_st_{u['user_id']}")
                                edit_can_vendor = st.checkbox("Can Manage / Assign Vendors?", value=bool(u.get("can_manage_vendors")), key=f"e_v_{u['user_id']}")

                                st.markdown("##### Assigned Workstations & Permissions")
                                e_mod_a = st.checkbox("📝 Sales & Intake (Module 1)", value=("MOD_A" in cur_perms), key=f"e_ma_{u['user_id']}")
                                e_can_edit = st.checkbox("✏️ Allow Editing Existing Jobsheets", value=("CAN_EDIT_JOBS" in cur_perms), key=f"e_cej_{u['user_id']}")
                                e_mod_b = st.checkbox("🎨 Design / Pre-Press (Module 2)", value=("MOD_B" in cur_perms), key=f"e_mb_{u['user_id']}")
                                e_mod_c = st.checkbox("💳 Accounts & Advance (Module 3)", value=("MOD_C" in cur_perms), key=f"e_mc_{u['user_id']}")
                                e_mod_d = st.checkbox("⚙️ Production Floor (Module 4)", value=("MOD_D" in cur_perms), key=f"e_md_{u['user_id']}")
                                e_mod_e = st.checkbox("🔍 Quality Check - QC (Module 5)", value=("MOD_E" in cur_perms), key=f"e_me_{u['user_id']}")
                                e_mod_f = st.checkbox("🚚 Dispatch & Field Delivery (Module 6)", value=("MOD_F" in cur_perms), key=f"e_mf_{u['user_id']}")
                                e_mod_g = st.checkbox("🧾 Final Billing (Module 7)", value=("MOD_G" in cur_perms), key=f"e_mg_{u['user_id']}")
                                e_bill_nongst = st.checkbox(
                                    "Final Billing — Tab 2: Finalized NON-GST Bills",
                                    value=("BILL_NONGST_TAB" in cur_perms),
                                    key=f"e_bng_{u['user_id']}",
                                )
                                e_bill_gst_ca = st.checkbox(
                                    "Final Billing — Tab 3: GST Bills (CA)",
                                    value=("BILL_GST_CA_TAB" in cur_perms),
                                    key=f"e_bgca_{u['user_id']}",
                                )

                                st.markdown("##### Role Elevation")
                                e_is_manager = st.checkbox("👔 Floor Manager Role", value=(cur_role == "MANAGER"), key=f"e_mgr_{u['user_id']}")
                                e_is_admin = st.checkbox("👑 Executive Access", value=(cur_role in ["SUPER_ADMIN", "CEO"]), key=f"e_adm_{u['user_id']}")

                                if st.button("Save Changes", key=f"btn_save_u_{u['user_id']}", type="primary", use_container_width=True):
                                    new_perms = []
                                    if e_mod_a: new_perms.append("MOD_A")
                                    if e_can_edit: new_perms.append("CAN_EDIT_JOBS")
                                    if e_mod_b: new_perms.append("MOD_B")
                                    if e_mod_c: new_perms.append("MOD_C")
                                    if e_mod_d: new_perms.append("MOD_D")
                                    if e_mod_e: new_perms.append("MOD_E")
                                    if e_mod_f: new_perms.append("MOD_F")
                                    if e_mod_g: new_perms.append("MOD_G")
                                    if e_bill_nongst: new_perms.append("BILL_NONGST_TAB")
                                    if e_bill_gst_ca: new_perms.append("BILL_GST_CA_TAB")

                                    if e_is_admin:
                                        target_role = "SUPER_ADMIN" if user.get("account_type") == "SUPER_ADMIN" else "CEO"
                                    elif e_is_manager:
                                        target_role = "MANAGER"
                                    else:
                                        target_role = "STAFF"

                                    ok, msg = update_user_permissions(
                                        user_id=u["user_id"],
                                        account_type=target_role,
                                        permissions=new_perms,
                                        can_manage_vendors=edit_can_vendor,
                                        primary_station=edit_station
                                    )
                                    if ok:
                                        st.success("Updated successfully.")
                                        st.rerun()
                                    else:
                                        st.error(f"Update failed: {msg}")

                            btn_txt = "Deactivate" if is_active else "Reactivate"
                            if st.button(btn_txt, key=f"usr_st_{u['user_id']}", use_container_width=True):
                                update_user_status(u["user_id"], not is_active)
                                st.rerun()

                            with st.popover("🗑️ Delete User"):
                                st.warning(f"Permanently remove @{u.get('username')}?")
                                if st.button("Confirm Delete", key=f"del_u_{u['user_id']}", type="primary", use_container_width=True):
                                    delete_user(u["user_id"])
                                    st.success(f"User @{u.get('username')} deleted.")
                                    st.rerun()

    with tab_add:
        with st.form("add_user_form", clear_on_submit=True):
            st.markdown("#### 1. Basic Identity")
            i1, i2, i3 = st.columns(3)
            with i1:
                new_name = st.text_input("Full Name *", placeholder="e.g. Rahul Sharma").strip()
            with i2:
                new_phone = st.text_input("Mobile / Phone Number *", placeholder="e.g. 9830112233").strip()
            with i3:
                new_email = st.text_input("Email Address (Optional)", placeholder="e.g. rahul@adnet.com").strip()

            st.markdown("#### 2. Login & Security")
            l1, l2, l3 = st.columns(3)
            with l1:
                emp_code = st.text_input("Employee Code / ID *", placeholder="e.g. EMP-104").strip()
            with l2:
                new_username = st.text_input("Username *", placeholder="e.g. rahul104").strip()
            with l3:
                new_password = st.text_input("Temporary Password / PIN *", type="password", placeholder="Initial Password").strip()

            st.markdown("#### 3. Floor Assignment & Vendor Authority")
            f1, f2 = st.columns([2, 1])
            with f1:
                station = st.text_input("Primary Station / Department", placeholder="e.g. Solvent Machine 1, Flatbed Laser, Dispatch Godown").strip()
            with f2:
                st.markdown("<br>", unsafe_allow_html=True)
                can_manage_vendors = st.checkbox("Can Manage / Assign Vendors?", help="Check if this employee can outsource work.")

            st.markdown("#### 4. Assigned Workstation Desks (Checklist)")
            r1, r2 = st.columns(2)
            with r1:
                mod_a = st.checkbox("📝 Sales & Intake (Module 1)")
                can_edit_jobs = st.checkbox("✏️ Allow Editing Existing Jobsheets", help="Allows modifying existing jobsheet info and pricing.")
                mod_b = st.checkbox("🎨 Design / Pre-Press (Module 2)")
                mod_c = st.checkbox("💳 Accounts & Advance Clearance (Module 3)")
                mod_d = st.checkbox("⚙️ Production Floor / Machine Operator (Module 4)", value=True)
            with r2:
                mod_e = st.checkbox("🔍 Quality Check - QC (Module 5)")
                mod_f = st.checkbox("🚚 Dispatch & Field Delivery (Module 6)")
                mod_g = st.checkbox("🧾 Final Billing (Module 7)")
                bill_nongst_tab = st.checkbox("Final Billing — Tab 2: Finalized NON-GST Bills", value=True)
                bill_gst_ca_tab = st.checkbox("Final Billing — Tab 3: GST Bills (CA)")

            st.markdown("---")
            is_manager_role = st.checkbox("👔 Floor Manager Role (Full floor tracking visibility)")
            is_management = st.checkbox("👑 Executive / Management Level Access (Admin)")

            submit = st.form_submit_button("Create Employee Profile", type="primary", use_container_width=True)

            if submit:
                if not (new_name and new_phone and emp_code and new_username and new_password):
                    st.error("Please fill in all mandatory fields.")
                else:
                    permissions = []
                    if mod_a: permissions.append("MOD_A")
                    if can_edit_jobs: permissions.append("CAN_EDIT_JOBS")
                    if mod_b: permissions.append("MOD_B")
                    if mod_c: permissions.append("MOD_C")
                    if mod_d: permissions.append("MOD_D")
                    if mod_e: permissions.append("MOD_E")
                    if mod_f: permissions.append("MOD_F")
                    if mod_g: permissions.append("MOD_G")
                    if bill_nongst_tab: permissions.append("BILL_NONGST_TAB")
                    if bill_gst_ca_tab: permissions.append("BILL_GST_CA_TAB")

                    if is_management:
                        account_type = "SUPER_ADMIN" if user.get("account_type") == "SUPER_ADMIN" else "CEO"
                    elif is_manager_role:
                        account_type = "MANAGER"
                    else:
                        account_type = "STAFF"

                    success, res = create_user(
                        username=new_username,
                        password=new_password,
                        full_name=new_name,
                        account_type=account_type,
                        permissions=permissions,
                        emp_code=emp_code,
                        phone=new_phone,
                        email=new_email,
                        primary_station=station,
                        can_manage_vendors=can_manage_vendors
                    )

                    if success:
                        st.success(f"Employee {new_name} [{emp_code}] created successfully!")
                        st.rerun()
                    else:
                        st.error(f"Failed to create employee: {res}")

    with tab_vendors:
        st.markdown("### 🏢 Vendor Master Directory")
        st.caption("Manage outsourced production vendors, contact details, and active status.")

        with st.expander("➕ Add New Vendor", expanded=False):
            with st.form("add_vendor_form", clear_on_submit=True):
                v_col1, v_col2 = st.columns(2)
                with v_col1:
                    v_name = st.text_input("Vendor / Company Name *", placeholder="e.g. Balaji Offset Printers").strip()
                    v_contact = st.text_input("Contact Person", placeholder="e.g. Ramesh Agarwal").strip()
                    v_phone = st.text_input("Phone / Mobile Number", placeholder="e.g. 9830112233").strip()
                with v_col2:
                    v_category = st.text_input("Specialization / Category", placeholder="e.g. Offset Commercial, Laser Cutting").strip()
                    v_city = st.text_input("City", value="Kolkata").strip()

                if st.form_submit_button("Add Vendor to Directory", type="primary", use_container_width=True):
                    if not v_name:
                        st.error("Vendor Name is mandatory.")
                    else:
                        ok, msg = create_vendor(v_name, v_contact, v_phone, v_category, v_city)
                        if ok:
                            st.success(f"Vendor '{v_name}' added successfully!")
                            st.rerun()
                        else:
                            st.error(f"Failed to add vendor: {msg}")

        st.markdown("---")

        vendors = get_all_vendors()
        if not vendors:
            st.info("No vendors registered in the directory.")
        else:
            for v in vendors:
                with st.container(border=True):
                    c1, c2, c3 = st.columns([2.5, 2, 1.5])
                    with c1:
                        st.markdown(f"### 🏭 {v.get('vendor_name')}")
                        st.caption(f"👤 Contact Person: `{v.get('contact_person') or 'N/A'}` | 📱 Phone: `{v.get('phone') or 'N/A'}`")
                    with c2:
                        st.markdown(f"**Specialization:** `{v.get('category') or 'General Job-Work'}`")
                        st.caption(f"📍 City: `{v.get('city') or 'Kolkata'}`")
                    with c3:
                        is_active = v.get("is_active", True)
                        status_label = "🟢 Active" if is_active else "🔴 Inactive"
                        st.markdown(f"**Status:** {status_label}")

                        btn_txt = "Deactivate" if is_active else "Reactivate"
                        if st.button(btn_txt, key=f"vnd_st_{v['vendor_id']}", use_container_width=True):
                            update_vendor_status(v["vendor_id"], not is_active)
                            st.rerun()

                        with st.popover("🗑️ Delete Vendor"):
                            st.warning(f"Permanently delete '{v.get('vendor_name')}'?")
                            if st.button("Confirm Delete", key=f"del_v_{v['vendor_id']}", type="primary", use_container_width=True):
                                delete_vendor(v["vendor_id"])
                                st.success(f"Vendor '{v.get('vendor_name')}' deleted.")
                                st.rerun()