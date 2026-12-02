import csv
import io
import os
import uuid
from datetime import datetime, timedelta
import pandas as pd
import pytz
import streamlit as st
from supabase import create_client, Client

IST = pytz.timezone("Asia/Kolkata")

# Fetch credentials with fallbacks (Supports Streamlit Cloud Secrets, OS env, and direct fallback)
SUPABASE_URL = ""
SUPABASE_KEY = ""

try:
    if "supabase" in st.secrets:
        SUPABASE_URL = st.secrets["supabase"].get("url", "")
        SUPABASE_KEY = st.secrets["supabase"].get("key", "")
    elif "SUPABASE_URL" in st.secrets and "SUPABASE_KEY" in st.secrets:
        SUPABASE_URL = st.secrets.get("SUPABASE_URL", "")
        SUPABASE_KEY = st.secrets.get("SUPABASE_KEY", "")
except Exception:
    pass

if not SUPABASE_URL:
    SUPABASE_URL = os.getenv("SUPABASE_URL", "https://ddyeogqnfrlzqerwlqjr.supabase.co")
if not SUPABASE_KEY:
    SUPABASE_KEY = os.getenv(
        "SUPABASE_KEY",
        "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6ImRkeWVvZ3FuZnJsenFlcndscWpyIiwicm9sZSI6InNlcnZpY2Vfcm9sZSIsImlhdCI6MTc5MDk1ODMzOCwiZXhwIjoyMTA2NTM0MzM4fQ.wO2KaJd82bkYbrcDjui_3OdzpBg-gGn9XTFVt38h6rg",
    )

supabase: Client = create_client(SUPABASE_URL, SUPABASE_KEY)

# Group 1: Job Intake (used only for this month's job count and total amount)
# Group 2: Design through CA Audit (used for listing, filtering, and sorting stage jobs)
GROUP2_STAGES = [
    "DESIGN",
    "PAYMENT",
    "PRODUCTION",
    "QC",
    "DISPATCH",
    "BILLING_REVIEW",
    "BILLING",
    "CA_AUDIT",
    "SETTLED",
]

GROUP2_ACTIVE_STAGES = [s for s in GROUP2_STAGES if s != "SETTLED"]


# --- AUDIT & AUTHENTICATION ---

def log_audit(user_id, action, details=""):
    """Logs system events and user actions to audit_logs."""
    try:
        payload = {
            "user_id": int(user_id) if user_id else None,
            "action": action,
            "details": details,
            "created_at": datetime.now(IST).isoformat(),
        }
        supabase.table("audit_logs").insert(payload).execute()
        return True
    except Exception:
        return False


def authenticate_user(username, password):
    """Authenticates staff/admin user against password_hash and validates active status."""
    try:
        res = (
            supabase.table("users")
            .select("*")
            .eq("username", username.strip())
            .eq("password_hash", password.strip())
            .eq("is_active", True)
            .execute()
        )
        users = res.data or []
        if users:
            user = users[0]
            try:
                supabase.table("users").update({
                    "last_login": datetime.now(IST).isoformat()
                }).eq("user_id", user["user_id"]).execute()
            except Exception:
                pass
            return user
        return None
    except Exception as e:
        st.error(f"Supabase Auth Query Error: {e}")
        return None


def update_user_password(user_id, old_password, new_password):
    """Allows an active user to change their password after verifying their old password."""
    try:
        res = (
            supabase.table("users")
            .select("user_id")
            .eq("user_id", int(user_id))
            .eq("password_hash", old_password.strip())
            .execute()
        )
        if not res.data:
            return False, "Current password does not match."

        supabase.table("users").update({
            "password_hash": new_password.strip()
        }).eq("user_id", int(user_id)).execute()

        log_audit(user_id, "PASSWORD_CHANGED", "User successfully changed their password.")
        return True, "Password updated successfully!"
    except Exception as e:
        return False, str(e)


# --- USER & VENDOR MANAGEMENT ---

def get_all_users():
    try:
        res = supabase.table("users").select("*").order("user_id").execute()
        return res.data or []
    except Exception:
        return []


def create_user(
    username,
    password,
    full_name,
    account_type,
    permissions,
    emp_code="",
    phone="",
    email="",
    primary_station="",
    can_manage_vendors=False,
):
    try:
        payload = {
            "username": username.strip(),
            "password_hash": password.strip(),
            "full_name": full_name.strip(),
            "account_type": account_type,
            "permissions": permissions,
            "emp_code": emp_code.strip(),
            "phone": phone.strip(),
            "email": email.strip(),
            "primary_station": primary_station.strip(),
            "can_manage_vendors": can_manage_vendors,
            "is_active": True,
            "created_at": datetime.now(IST).isoformat(),
        }
        res = supabase.table("users").insert(payload).execute()
        return True, res.data
    except Exception as e:
        return False, str(e)


def update_user_status(user_id, is_active):
    try:
        supabase.table("users").update({"is_active": is_active}).eq("user_id", int(user_id)).execute()
        return True, "Status updated."
    except Exception as e:
        return False, str(e)


def update_user_permissions(user_id, account_type, permissions, can_manage_vendors, primary_station=""):
    try:
        payload = {
            "account_type": account_type,
            "permissions": permissions,
            "can_manage_vendors": can_manage_vendors,
            "primary_station": primary_station.strip(),
        }
        supabase.table("users").update(payload).eq("user_id", int(user_id)).execute()
        return True, "User permissions updated successfully."
    except Exception as e:
        return False, str(e)


def delete_user(user_id):
    try:
        supabase.table("users").delete().eq("user_id", int(user_id)).execute()
        return True, "User deleted."
    except Exception as e:
        return False, str(e)


def get_all_vendors():
    try:
        res = supabase.table("vendors").select("*").order("vendor_id").execute()
        return res.data or []
    except Exception:
        return []


def create_vendor(vendor_name, contact_person="", phone="", category="", city="Kolkata"):
    try:
        payload = {
            "vendor_name": vendor_name.strip(),
            "contact_person": contact_person.strip(),
            "phone": phone.strip(),
            "category": category.strip(),
            "city": city.strip(),
            "is_active": True,
            "created_at": datetime.now(IST).isoformat(),
        }
        supabase.table("vendors").insert(payload).execute()
        return True, "Vendor added."
    except Exception as e:
        return False, str(e)


def update_vendor_status(vendor_id, is_active):
    try:
        supabase.table("vendors").update({"is_active": is_active}).eq("vendor_id", int(vendor_id)).execute()
        return True, "Vendor status updated."
    except Exception as e:
        return False, str(e)


def delete_vendor(vendor_id):
    try:
        supabase.table("vendors").delete().eq("vendor_id", int(vendor_id)).execute()
        return True, "Vendor deleted."
    except Exception as e:
        return False, str(e)


# --- JOB SHEET & ITEM HELPERS ---

def get_next_job_no():
    """Universally fetches the latest job number and generates the next sequential number."""
    try:
        res = supabase.table("jobs").select("job_no, job_id").order("job_id", desc=True).limit(10).execute()
        data = res.data or []

        max_num = 1000
        for row in data:
            val = str(row.get("job_no", ""))
            digits = "".join(filter(str.isdigit, val))
            if digits:
                num = int(digits)
                if num > max_num:
                    max_num = num

        return str(max_num + 1)
    except Exception as e:
        print(f"Error fetching next job number: {e}")
        return "1001"


def create_job_sheet(job_payload, items_data):
    try:
        res = supabase.table("jobs").insert(job_payload).execute()
        if not res.data:
            return False, "Failed to insert job header."

        job_id = res.data[0]["job_id"]
        for idx, item in enumerate(items_data, 1):
            item_payload = {
                "job_id": job_id,
                "item_no": idx,
                "item_name": item["item_name"],
                "specifications": item.get("specifications", ""),
                "description_spec": item.get("specifications", ""),
                "quantity": item["quantity"],
                "unit": item["unit"],
                "rate": item["rate"],
                "amount": item["amount"],
                "delivery_address": item.get("delivery_address", ""),
                "is_delivered": False,
            }
            supabase.table("job_items").insert(item_payload).execute()
        return True, res.data
    except Exception as e:
        return False, str(e)


def get_job_items(job_id):
    try:
        res = supabase.table("job_items").select("*").eq("job_id", int(job_id)).order("item_id").execute()
        return res.data or []
    except Exception:
        return []


def get_user_created_jobs(user_name, is_management=False):
    try:
        query = supabase.table("jobs").select("*").order("job_id", desc=True)
        if not is_management:
            query = query.ilike("order_taken_by", f"%{user_name.strip()}%")
        res = query.execute()
        return res.data or []
    except Exception:
        return []


def extend_job_deadline(job_id, user_id, new_due_date, reason=""):
    try:
        supabase.table("jobs").update({"due_date": str(new_due_date)}).eq("job_id", int(job_id)).execute()
        log_audit(user_id, "DEADLINE_EXTENDED", f"Job ID {job_id} deadline moved to {new_due_date}. Reason: {reason}")
        return True, "Deadline updated."
    except Exception as e:
        return False, str(e)


def delete_job_sheet(job_id):
    try:
        supabase.table("job_items").delete().eq("job_id", int(job_id)).execute()
        supabase.table("jobs").delete().eq("job_id", int(job_id)).execute()
        return True, "Job sheet deleted."
    except Exception as e:
        return False, str(e)


def update_job_sheet_by_management(job_id, header_payload, line_items):
    """Allows Manager, CEO, and Admin to edit jobsheet header and line items."""
    try:
        supabase.table("jobs").update(header_payload).eq("job_id", int(job_id)).execute()
        supabase.table("job_items").delete().eq("job_id", int(job_id)).execute()
        for it in line_items:
            it["job_id"] = int(job_id)
        if line_items:
            supabase.table("job_items").insert(line_items).execute()
        return True, "Jobsheet updated successfully."
    except Exception as e:
        return False, str(e)


def request_job_deletion(job_id, requested_by, reason):
    """Marks a jobsheet with a deletion request pending CEO/Admin review."""
    try:
        supabase.table("jobs").update({
            "is_returned": True,
            "return_reason": f"[DELETION_REQ] By {requested_by}: {reason.strip()}",
        }).eq("job_id", int(job_id)).execute()
        return True, "Deletion request submitted to CEO & Admin."
    except Exception as e:
        return False, str(e)


def reject_job_deletion_request(job_id):
    """Rejects the deletion request and restores normal job status."""
    try:
        supabase.table("jobs").update({
            "is_returned": False,
            "return_reason": None,
        }).eq("job_id", int(job_id)).execute()
        return True, "Deletion request rejected. Job restored."
    except Exception as e:
        return False, str(e)


def get_all_designers():
    """Fetches ONLY active staff members who are designated designers (have MOD_B permission). Excludes Admin and CEO accounts."""
    try:
        res = (
            supabase.table("users")
            .select("user_id, full_name, username, account_type, permissions")
            .eq("is_active", True)
            .execute()
        )
        users = res.data or []

        designers = []
        for u in users:
            perms = u.get("permissions") or []
            role = u.get("account_type", "")
            username = (u.get("username") or "").lower()

            if role in ["SUPER_ADMIN", "CEO"] or username in ["admin"]:
                continue

            if "MOD_B" in perms:
                designers.append(u)

        return designers
    except Exception:
        return []


def claim_design_job(job_id, designer_name):
    """Allows a designer to claim an unassigned open pool job."""
    try:
        supabase.table("jobs").update({
            "assigned_designer": designer_name
        }).eq("job_id", int(job_id)).execute()
        log_audit(0, "DESIGN_CLAIMED", f"Job #{job_id} claimed by designer {designer_name}")
        return True, "Job successfully claimed!"
    except Exception as e:
        return False, str(e)


def reject_job_to_sales(job_id, designer_name, reason):
    """Flags a specification issue and routes the job back to Sales intake."""
    try:
        supabase.table("jobs").update({
            "current_stage": "DESIGN",
            "is_returned": True,
            "returned_by": f"Designer ({designer_name})",
            "return_reason": f"[SPEC_ISSUE] {reason.strip()}",
        }).eq("job_id", int(job_id)).execute()
        log_audit(0, "SPEC_ISSUE_FLAGGED", f"Job #{job_id} flagged by {designer_name}: {reason.strip()}")
        return True, "Spec issue flagged. Sales notified."
    except Exception as e:
        return False, str(e)


def record_payment_and_release(
    job_id,
    user_name,
    advance_received,
    balance_remaining,
    payment_mode,
    ref_no,
    payment_date,
    notes,
    is_credit=False,
):
    """Records advance/credit terms and releases job to PRODUCTION stage."""
    try:
        payment_status = (
            "CREDIT_APPROVED"
            if is_credit
            else ("CLEARED" if balance_remaining <= 0 else "PARTIAL_ADVANCE")
        )

        payload = {
            "current_stage": "PRODUCTION",
            "advance_received": float(advance_received),
            "balance_amount": float(balance_remaining),
            "payment_mode": payment_mode,
            "payment_ref": ref_no.strip() if ref_no else None,
            "payment_date": str(payment_date),
            "payment_remarks": notes.strip() if notes else None,
            "payment_status": payment_status,
            "accounts_cleared_by": user_name,
            "is_returned": False,
            "return_reason": None,
        }

        supabase.table("jobs").update(payload).eq("job_id", int(job_id)).execute()

        audit_note = (
            f"Released to PRODUCTION on Credit terms by {user_name}"
            if is_credit
            else f"Advance ₹{advance_received:,.2f} recorded via {payment_mode}. Balance: ₹{balance_remaining:,.2f} by {user_name}"
        )
        log_audit(0, "PAYMENT_CLEARED", f"Job #{job_id}: {audit_note}")

        return True, "Payment recorded. Job released to Production Floor!"
    except Exception as e:
        return False, str(e)


@st.cache_data(ttl=15, show_spinner=False)
def get_station_pending_counts():
    """Counts pending active jobs in Group 2 stages."""
    counts = {
        "DESIGN": 0,
        "PAYMENT": 0,
        "PRODUCTION": 0,
        "QC": 0,
        "DISPATCH": 0,
        "BILLING_REVIEW": 0,
        "BILLING": 0,
        "CA_AUDIT": 0,
        "DELETION_REQS": 0,
    }
    try:
        res = (
            supabase.table("jobs")
            .select("current_stage, return_reason")
            .in_("current_stage", GROUP2_ACTIVE_STAGES)
            .limit(200)
            .execute()
        )
        jobs = res.data or []
        for j in jobs:
            stg = (j.get("current_stage") or "").upper()
            if (j.get("return_reason") or "").startswith("[DELETION_REQ]"):
                counts["DELETION_REQS"] += 1
            if stg in counts:
                counts[stg] += 1
    except Exception:
        pass
    return counts


def get_custom_presets(preset_type: str) -> list:
    """Fetch all saved custom presets for dynamic dropdowns."""
    try:
        res = supabase.table("custom_presets").select("preset_name").eq("preset_type", preset_type).execute()
        return [r["preset_name"] for r in (res.data or []) if r.get("preset_name")]
    except Exception:
        return []


def add_custom_preset(preset_type: str, preset_name: str) -> bool:
    """Inserts a new item/job/fabrication name so it appears in future dropdowns."""
    p_clean = preset_name.strip()
    if not p_clean or p_clean.upper() == "NEW":
        return False
    try:
        supabase.table("custom_presets").upsert({
            "preset_type": preset_type,
            "preset_name": p_clean,
        }, on_conflict="preset_name").execute()
        return True
    except Exception:
        return False


def upload_dispatch_file(uploaded_file, folder_name: str) -> str:
    """Uploads an in-memory file to Supabase Storage and returns its public URL."""
    if not uploaded_file:
        return None
    try:
        file_ext = uploaded_file.name.split(".")[-1]
        file_name = f"{folder_name}/{uuid.uuid4().hex}.{file_ext}"
        file_bytes = uploaded_file.getvalue()

        supabase.storage.from_("dispatch-media").upload(
            file_name,
            file_bytes,
            {"content-type": uploaded_file.type},
        )

        public_url = supabase.storage.from_("dispatch-media").get_public_url(file_name)
        return public_url
    except Exception as e:
        print(f"Error uploading file: {e}")
        return None


def approve_and_forward_job(job_id: int, user_full_name: str, target_stage: str = None) -> tuple[bool, str, str]:
    try:
        res = supabase.table("jobs").select("job_no, current_stage").eq("job_id", int(job_id)).execute()
        if not res.data:
            return False, "Job not found", ""

        job_data = res.data[0]
        cur_stg = job_data.get("current_stage", "DESIGN")
        job_num = job_data.get("job_no", "")

        workflow_stages = [
            "DESIGN",
            "PAYMENT",
            "PRODUCTION",
            "QC",
            "DISPATCH",
            "BILLING_REVIEW",
            "CA_AUDIT",
            "SETTLED",
        ]

        if target_stage and target_stage in workflow_stages:
            next_stage = target_stage
        else:
            if cur_stg in workflow_stages:
                cur_idx = workflow_stages.index(cur_stg)
                next_stage = workflow_stages[cur_idx + 1] if cur_idx < len(workflow_stages) - 1 else cur_stg
            else:
                next_stage = "DESIGN"

        supabase.table("jobs").update({
            "current_stage": next_stage,
            "is_returned": False,
            "return_reason": None,
            "accounts_cleared_by": user_full_name if next_stage == "PRODUCTION" else None,
        }).eq("job_id", int(job_id)).execute()

        log_audit(0, "STAGE_FORWARDED", f"Job #{job_num} approved by {user_full_name} and routed to {next_stage}")
        return True, f"Approved and sent to {next_stage}", next_stage
    except Exception as e:
        return False, str(e), ""


def bulk_approve_design_jobs(job_ids: list, user_name: str) -> tuple[bool, str]:
    try:
        payload = {
            "current_stage": "PAYMENT",
            "is_returned": False,
            "return_reason": None,
            "returned_by": None,
        }
        for jid in job_ids:
            supabase.table("jobs").update(payload).eq("job_id", int(jid)).execute()
            log_audit(0, "DESIGN_APPROVED", f"Job #{jid} approved by {user_name} and routed to PAYMENT")
        return True, f"{len(job_ids)} job(s) approved and sent to Accounts Clearance."
    except Exception as e:
        return False, str(e)


def bulk_reject_design_jobs(job_ids: list, user_name: str, reason: str) -> tuple[bool, str]:
    try:
        payload = {
            "current_stage": "DESIGN",
            "is_returned": True,
            "returned_by": f"Design Desk ({user_name})",
            "return_reason": f"[SPEC_ISSUE] {reason.strip()}",
        }
        for jid in job_ids:
            supabase.table("jobs").update(payload).eq("job_id", int(jid)).execute()
            log_audit(0, "SPEC_ISSUE_FLAGGED", f"Job #{jid} flagged by {user_name}: {reason.strip()}")
        return True, f"{len(job_ids)} job(s) returned to Sales."
    except Exception as e:
        return False, str(e)


# =========================================================
# GROUP 1 (JOB INTAKE): MONTHLY COUNT & TOTAL AMOUNT ONLY
# =========================================================

def _current_month_bounds():
    now = datetime.now(IST)
    start = datetime(now.year, now.month, 1, tzinfo=IST)
    if now.month == 12:
        end = datetime(now.year + 1, 1, 1, tzinfo=IST) - timedelta(seconds=1)
    else:
        end = datetime(now.year, now.month + 1, 1, tzinfo=IST) - timedelta(seconds=1)
    return start.isoformat(), end.isoformat()


@st.cache_data(ttl=60, show_spinner=False)
def get_monthly_intake_summary():
    """Group 1 only: returns (job_count, total_amount) created in the current calendar month."""
    try:
        start_iso, end_iso = _current_month_bounds()
        jobs_res = (
            supabase.table("jobs")
            .select("job_id")
            .gte("created_at", start_iso)
            .lte("created_at", end_iso)
            .execute()
        )
        job_ids = [row["job_id"] for row in (jobs_res.data or [])]
        if not job_ids:
            return 0, 0.0

        items_res = supabase.table("job_items").select("amount").in_("job_id", job_ids).execute()
        total_amount = sum(float(it.get("amount", 0) or 0) for it in (items_res.data or []))
        return len(job_ids), total_amount
    except Exception:
        return 0, 0.0


@st.cache_data(ttl=60, show_spinner=False)
def get_monthly_revenue():
    """Group 1 only: returns total jobsheet amount for the current calendar month."""
    _, total_amount = get_monthly_intake_summary()
    return total_amount


@st.cache_data(ttl=60, show_spinner=False)
def get_monthly_job_count():
    """Group 1 only: returns total number of jobs created in the current calendar month."""
    job_count, _ = get_monthly_intake_summary()
    return job_count


# =========================================================
# GROUP 2 (DESIGN TO CA_AUDIT): LIST, FILTER & SORT
# =========================================================

def _sort_group2_jobs(jobs: list, sort_by: str = None) -> list:
    if sort_by == "due_date_asc":
        return sorted(jobs, key=lambda x: str(x.get("due_date") or "9999-12-31"))
    if sort_by == "due_date_desc":
        return sorted(jobs, key=lambda x: str(x.get("due_date") or "0000-01-01"), reverse=True)
    if sort_by == "client_asc":
        return sorted(jobs, key=lambda x: str(x.get("client_name") or "").lower())
    if sort_by == "job_no_asc":
        return sorted(jobs, key=lambda x: int(x.get("job_id") or 0))
    return sorted(jobs, key=lambda x: int(x.get("job_id") or 0), reverse=True)


def get_filtered_jobs(filter_stage=None, filter_employee=None, sort_by=None):
    """Group 2 only: lists, filters, and sorts jobs across stages from DESIGN to CA_AUDIT."""
    try:
        query = (
            supabase.table("jobs")
            .select("*")
            .in_("current_stage", GROUP2_ACTIVE_STAGES)
        )
        if filter_stage and filter_stage != "All":
            query = query.eq("current_stage", filter_stage)
        res = query.execute()
        jobs = res.data or []
        if filter_employee and filter_employee != "All":
            jobs = [
                j for j in jobs
                if j.get("assigned_designer") == filter_employee
                or j.get("accounts_cleared_by") == filter_employee
                or j.get("invoice_uploaded_by") == filter_employee
            ]
        return _sort_group2_jobs(jobs, sort_by=sort_by)
    except Exception:
        return []


@st.cache_data(ttl=60, show_spinner=False)
def get_job_count(filter_stage=None, filter_employee=None):
    """Group 2 only: count of active jobs in Group 2 stages."""
    return len(get_filtered_jobs(filter_stage=filter_stage, filter_employee=filter_employee))


@st.cache_data(ttl=60, show_spinner=False)
def get_jobs_by_stage():
    """Group 2 only: returns job count per stage from DESIGN through CA_AUDIT."""
    counts = {s: 0 for s in GROUP2_ACTIVE_STAGES}
    try:
        res = (
            supabase.table("jobs")
            .select("current_stage")
            .in_("current_stage", GROUP2_ACTIVE_STAGES)
            .execute()
        )
        for j in (res.data or []):
            stage = (j.get("current_stage") or "").upper()
            if stage in counts:
                counts[stage] += 1
        return counts
    except Exception:
        return counts


@st.cache_data(ttl=60, show_spinner=False)
def get_jobs_by_employee():
    """Group 2 only: returns job count per assignee in Group 2 stages."""
    try:
        res = (
            supabase.table("jobs")
            .select("assigned_designer, accounts_cleared_by, invoice_uploaded_by")
            .in_("current_stage", GROUP2_ACTIVE_STAGES)
            .execute()
        )
        counts = {}
        for j in (res.data or []):
            for field in ("assigned_designer", "accounts_cleared_by", "invoice_uploaded_by"):
                emp = j.get(field)
                if emp and emp != "OPEN_POOL":
                    counts[emp] = counts.get(emp, 0) + 1
        return counts
    except Exception:
        return {}


@st.cache_data(ttl=60, show_spinner=False)
def get_at_risk_jobs():
    """Group 2 only: returns active Group 2 jobs due within 2 days or overdue."""
    try:
        today = datetime.now(IST).date()
        jobs = get_filtered_jobs(sort_by="due_date_asc")
        at_risk = []
        for j in jobs:
            due = j.get("due_date")
            if due:
                try:
                    due_date = datetime.strptime(str(due)[:10], "%Y-%m-%d").date()
                    if (due_date - today).days <= 2:
                        at_risk.append(j)
                except Exception:
                    continue
        return at_risk
    except Exception:
        return []


def export_jobs_csv(filter_stage=None, filter_employee=None, sort_by=None):
    """Generates a CSV string of Group 2 filtered/sorted jobs."""
    jobs = get_filtered_jobs(filter_stage, filter_employee, sort_by=sort_by)
    if not jobs:
        return ""
    rows = [
        {
            "Job ID": j.get("job_id"),
            "Job No": j.get("job_no"),
            "Client Name": j.get("client_name"),
            "Current Stage": j.get("current_stage"),
            "Assigned Designer": j.get("assigned_designer"),
            "Due Date": j.get("due_date"),
            "Created At": str(j.get("created_at", ""))[:10],
        }
        for j in jobs
    ]
    output = io.StringIO()
    writer = csv.DictWriter(output, fieldnames=rows[0].keys())
    writer.writeheader()
    writer.writerows(rows)
    return output.getvalue()


def export_jobs_excel(filter_stage=None, filter_employee=None, sort_by=None):
    """Generates an Excel file bytes stream of Group 2 filtered/sorted jobs."""
    jobs = get_filtered_jobs(filter_stage, filter_employee, sort_by=sort_by)
    cols = ["Job ID", "Job No", "Client Name", "Current Stage", "Assigned Designer", "Due Date", "Created At"]
    if not jobs:
        df = pd.DataFrame(columns=cols)
    else:
        df = pd.DataFrame([
            {
                "Job ID": j.get("job_id"),
                "Job No": j.get("job_no"),
                "Client Name": j.get("client_name"),
                "Current Stage": j.get("current_stage"),
                "Assigned Designer": j.get("assigned_designer"),
                "Due Date": j.get("due_date"),
                "Created At": str(j.get("created_at", ""))[:10],
            }
            for j in jobs
        ])
    output = io.BytesIO()
    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        df.to_excel(writer, index=False, sheet_name="Jobs Report")
    return output.getvalue()


def export_jobs_pdf(filter_stage=None, filter_employee=None, sort_by=None):
    """Generates a PDF file bytes stream of Group 2 filtered/sorted jobs."""
    jobs = get_filtered_jobs(filter_stage, filter_employee, sort_by=sort_by)
    try:
        from reportlab.lib import colors
        from reportlab.lib.pagesizes import landscape, letter
        from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
        from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

        buffer = io.BytesIO()
        doc = SimpleDocTemplate(
            buffer,
            pagesize=landscape(letter),
            rightMargin=30,
            leftMargin=30,
            topMargin=30,
            bottomMargin=30,
        )
        elements = []

        styles = getSampleStyleSheet()
        title_style = ParagraphStyle(
            "TitleStyle",
            parent=styles["Heading1"],
            fontSize=16,
            textColor=colors.HexColor("#1e293b"),
            spaceAfter=15,
        )
        elements.append(Paragraph("AdNet Operations - Executive Job Report", title_style))
        elements.append(Spacer(1, 10))

        data = [["Job No", "Client Name", "Stage", "Assigned Designer", "Due Date", "Created Date"]]
        for j in jobs:
            data.append([
                str(j.get("job_no", "")),
                str(j.get("client_name", "")),
                str(j.get("current_stage", "")),
                str(j.get("assigned_designer") or "N/A"),
                str(j.get("due_date", "")),
                str(j.get("created_at", ""))[:10],
            ])

        t = Table(data, colWidths=[80, 170, 110, 130, 90, 90])
        t.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0284c7")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.whitesmoke),
            ("ALIGN", (0, 0), (-1, -1), "LEFT"),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, 0), 10),
            ("BOTTOMPADDING", (0, 0), (-1, 0), 8),
            ("TOPPADDING", (0, 0), (-1, 0), 8),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f8fafc")]),
            ("FONTNAME", (0, 1), (-1, -1), "Helvetica"),
            ("FONTSIZE", (0, 1), (-1, -1), 9),
        ]))
        elements.append(t)
        doc.build(elements)
        return buffer.getvalue()
    except Exception as e:
        txt = f"AdNet Job Report\nTotal Jobs: {len(jobs)}\nGenerated via fallback due to: {e}"
        return txt.encode("utf-8")