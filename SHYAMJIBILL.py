import streamlit as st
from supabase import create_client
from datetime import datetime, timezone, timedelta
import pandas as pd
import json
import time
import io

# ==========================================
# 1. PAGE CONFIG & LOGIN SECURITY
# ==========================================
st.set_page_config(
    page_title="Shyamji Billing Pro",
    layout="wide",
    page_icon="🧾",
    initial_sidebar_state="expanded"
)

VALID_USERS = {"krishna": "admin123", "manager": "shyamji2026"}
if 'logged_in' not in st.session_state:
    st.session_state['logged_in'] = False
    st.session_state['user'] = ""

if not st.session_state['logged_in']:
    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        st.markdown("<br><br><br>", unsafe_allow_html=True)
        with st.form("login"):
            st.markdown("<h2 style='text-align:center; color:#0f172a;'>🔒 Shyamji Billing Login</h2>", unsafe_allow_html=True)
            u = st.text_input("Username").lower()
            p = st.text_input("Password", type="password")
            if st.form_submit_button("LOGIN", type="primary", use_container_width=True):
                if u in VALID_USERS and VALID_USERS[u] == p:
                    st.session_state['logged_in'] = True
                    st.session_state['user'] = u
                    st.rerun()
                else:
                    st.error("Invalid Credentials")
    st.stop()

# ==========================================
# 2. UI STYLING & HEADER
# ==========================================
st.markdown("""
    <style>
    #MainMenu {visibility: hidden;} footer {visibility: hidden;} header {visibility: hidden;}
    .stApp { background-color: #f1f5f9; font-family: 'Segoe UI', sans-serif; }
    .stButton>button {
        width: 100%; border-radius: 8px; background-color: #1e293b; color: white;
        font-weight: 600; border: none; padding: 10px; transition: all 0.2s ease;
    }
    .stButton>button:hover { background-color: #0f172a; box-shadow: 0 4px 10px rgba(15,23,42,0.2); color: white; }
    [data-testid="stMetric"] {
        background-color: white; padding: 15px; border-radius: 10px;
        box-shadow: 0 2px 6px rgba(0,0,0,0.05); border-left: 5px solid #2563eb;
    }
    div[role="radiogroup"] {
        background-color: white; padding: 10px 15px; border-radius: 10px;
        box-shadow: 0 2px 4px rgba(0,0,0,0.05); margin-bottom: 15px;
    }
    </style>
    """, unsafe_allow_html=True)

st.markdown("""
    <div style="background: linear-gradient(135deg, #0f172a 0%, #1e3a8a 100%); padding: 20px; border-radius: 12px; color: white; text-align: center; margin-bottom: 20px; margin-top: -40px; box-shadow: 0 6px 18px rgba(15,23,42,0.25);">
        <h1 style="margin:0; font-size: 30px; font-weight: 800; letter-spacing: 1px; color: white;">🧾 SHRI SHYAMJI AUTO SERVICE CENTER</h1>
        <p style="margin:6px 0 0 0; font-size: 14px; color: #cbd5e1;">Modern GST Billing, HSN Summary & Receipt System | Kichha, Uttarakhand</p>
    </div>
    """, unsafe_allow_html=True)

# ==========================================
# 3. COMPLETE AUTOMOBILE SPARE PARTS HSN/SAC MASTER
# ==========================================
FIXED_GST_RATE = 18.0

AUTO_HSN_MASTER = {
    "8708": "Motor Vehicle Parts & Accessories (General)",
    "870810": "Bumpers & Bumper Parts",
    "870821": "Safety Seat Belts",
    "870829": "Body Parts, Doors, Bonnets & Trims",
    "870830": "Brakes, Brake Pads, Discs & Servo-Brakes",
    "870840": "Gear Boxes & Gearbox Parts",
    "870850": "Drive Axles, Differentials & CV Joints",
    "870870": "Road Wheels, Alloy Wheels & Rims",
    "870880": "Suspension Systems & Shock Absorbers",
    "870891": "Radiators & Cooling System Parts",
    "870892": "Silencers, Mufflers & Exhaust Pipes",
    "870893": "Clutches, Clutch Plates & Parts",
    "870894": "Steering Wheels, Columns & Steering Boxes",
    "870895": "Safety Airbags & Inflator Systems",
    "870899": "Other Motor Vehicle Spare Parts",
    "2710": "Engine Oil, Gear Oil & Petroleum Lubricants",
    "3403": "Synthetic Lubricants, Greases & Additives",
    "3819": "Hydraulic Brake Fluids",
    "3820": "Anti-Freeze & Engine Coolant",
    "4010": "V-Belts, Timing Belts & Fan Belts",
    "4011": "New Pneumatic Tyres (Car / SUV / Commercial)",
    "4012": "Retreaded Tyres & Tyre Flaps",
    "4013": "Inner Tubes of Rubber",
    "4016": "Rubber Bushes, Oil Seals, O-Rings & Mountings",
    "6813": "Brake Linings & Clutch Facings (Friction Material)",
    "7007": "Windshields, Toughened & Laminated Safety Glass",
    "7009": "Rear-View & Side Mirrors",
    "8409": "Engine Parts (Pistons, Rings, Valves, Cylinder Head)",
    "8413": "Fuel Pumps, Water Pumps & Oil Pumps",
    "8414": "AC Compressors, Turbochargers & Cooling Fans",
    "8421": "Oil Filters, Air Filters, Fuel & Cabin Filters",
    "8482": "Ball & Roller Bearings",
    "8483": "Crankshafts, Camshafts, Gears & Pulleys",
    "8484": "Gaskets, Packing Kits & Mechanical Seals",
    "8507": "Automotive Batteries (Lead-Acid / Accumulators)",
    "8511": "Spark Plugs, Ignition Coils, Starters & Alternators",
    "8512": "Headlights, Tail Lamps, Fog Lamps, Horns & Wipers",
    "8536": "Switches, Relays, Fuses & Connectors",
    "8544": "Wiring Harnesses & Ignition Cable Sets",
    "8714": "Two-Wheeler / Motorcycle Spare Parts",
    "998729": "Vehicle Repair, Maintenance & Labour Services (SAC)"
}

HSN_DROPDOWN_OPTIONS = [f"{code} - {desc}" for code, desc in AUTO_HSN_MASTER.items()]

def default_items():
    return [{
        "Type": "Part",
        "Description": "",
        "HSN": HSN_DROPDOWN_OPTIONS[0],
        "Qty": 1.0,
        "Rate": 0.0
    }]

def extract_hsn_code(hsn_value, item_type="Part"):
    raw = str(hsn_value or "").strip()
    code = raw.split(" - ")[0].strip() if " - " in raw else raw
    if not code or code.lower() in ("none", "nan"):
        return "998729" if item_type == "Labor" else "8708"
    return code

def map_to_hsn_option(hsn_value, item_type="Part"):
    code = extract_hsn_code(hsn_value, item_type)
    if code in AUTO_HSN_MASTER:
        return f"{code} - {AUTO_HSN_MASTER[code]}"
    return HSN_DROPDOWN_OPTIONS[-1] if item_type == "Labor" else HSN_DROPDOWN_OPTIONS[0]

# ==========================================
# 4. DATABASE & HELPER FUNCTIONS
# ==========================================
URL = "https://xthuqvzuvsdbtqaxgrlq.supabase.co"
KEY = "sb_publishable_vniJjmRGyI50rLx_Oyctnw_v6gqkw_a"
supabase = create_client(URL, KEY)
IST = timezone(timedelta(hours=5, minutes=30))

def safe_float(value, default=0.0):
    try:
        return float(value) if value is not None and str(value).strip() != "" else default
    except:
        return default

def get_ist(utc_time_str):
    if not utc_time_str:
        return "N/A", "N/A"
    try:
        dt_utc = datetime.fromisoformat(utc_time_str.replace('Z', '+00:00'))
        dt_ist = dt_utc.astimezone(IST)
        return dt_ist.strftime('%d-%m-%Y'), dt_ist.strftime('%I:%M %p')
    except:
        return str(utc_time_str)[:10], ""

def to_excel(df):
    output = io.BytesIO()
    with pd.ExcelWriter(output, engine='xlsxwriter') as writer:
        df.to_excel(writer, index=False, sheet_name='Billing_Ledger')
    return output.getvalue()

def number_to_words_indian(n):
    n = int(round(n))
    if n == 0:
        return "Rupees Zero Only"
    words = {
        1: 'One', 2: 'Two', 3: 'Three', 4: 'Four', 5: 'Five', 6: 'Six', 7: 'Seven', 8: 'Eight', 9: 'Nine', 10: 'Ten',
        11: 'Eleven', 12: 'Twelve', 13: 'Thirteen', 14: 'Fourteen', 15: 'Fifteen', 16: 'Sixteen', 17: 'Seventeen',
        18: 'Eighteen', 19: 'Nineteen', 20: 'Twenty', 30: 'Thirty', 40: 'Forty', 50: 'Fifty', 60: 'Sixty',
        70: 'Seventy', 80: 'Eighty', 90: 'Ninety'
    }
    def num_to_words(num):
        if num == 0: return ""
        elif num < 20: return words[num] + " "
        elif num < 100: return words[(num // 10) * 10] + " " + num_to_words(num % 10)
        elif num < 1000: return words[num // 100] + " Hundred " + num_to_words(num % 100)
        elif num < 100000: return num_to_words(num // 1000) + " Thousand " + num_to_words(num % 1000)
        elif num < 10000000: return num_to_words(num // 100000) + " Lakh " + num_to_words(num % 100000)
        else: return num_to_words(num // 10000000) + " Crore " + num_to_words(num % 10000000)
    return "Rupees " + num_to_words(n).strip() + " Only"

def get_next_invoice_number(b_type, bills_list):
    now = datetime.now(IST)
    fy_str = f"{str(now.year - 1)[-2:]}/{str(now.year)[-2:]}" if now.month < 4 else f"{str(now.year)[-2:]}/{str(now.year + 1)[-2:]}"
    base_prefix = "SS" if b_type == "Tax Invoice" else ("EST" if b_type == "Estimate" else "PRE")
    full_prefix = f"{base_prefix}{fy_str}-A"
    existing_nums = []
    for b in bills_list:
        inv = b.get('invoice_number', '')
        if inv.startswith(full_prefix):
            try:
                existing_nums.append(int(inv.split('-A')[-1]))
            except:
                pass
    next_num = max(existing_nums) + 1 if existing_nums else 1
    return f"{full_prefix}{str(next_num).zfill(4)}"

# ==========================================
# 5. BRAND-NEW MODERN INVOICE & RECEIPT GENERATORS
# ==========================================
def generate_modern_invoice_html(
    inv_no, inv_date, veh, items_list,
    shop_gst="05AHYPG3732A1ZK", customer_name="", customer_gst="",
    customer_address="", customer_phone="", doc_type="Tax Invoice",
    amount_paid=0.0, is_cancelled=False
):
    is_estimate = doc_type.upper() == "ESTIMATE" or str(inv_no).startswith("EST")
    is_counter = (not str(veh).strip()) or (str(veh).strip().upper() == "COUNTER SALE")

    if is_cancelled:
        badge_text = "CANCELLED INVOICE"
    elif is_estimate:
        badge_text = "ESTIMATE / QUOTATION"
    elif str(inv_no).startswith("PRE") or doc_type == "Pre-Invoice":
        badge_text = "PRE-INVOICE"
    else:
        badge_text = "TAX INVOICE"

    parts_rows, labor_rows = "", ""
    parts_taxable, labor_taxable = 0.0, 0.0
    total_cgst, total_sgst = 0.0, 0.0
    total_qty = 0.0
    hsn_summary = {}

    p_idx, l_idx = 1, 1
    if items_list:
        for item in items_list:
            i_type = item.get("Type", "Part")
            desc = str(item.get("Description") or "").replace("None", "").replace("nan", "").strip()
            if not desc and safe_float(item.get("Rate", 0)) == 0:
                continue

            hsn_code = extract_hsn_code(item.get("HSN"), i_type)
            qty = safe_float(item.get("Qty", 1.0), 1.0)
            rate = safe_float(item.get("Rate", 0.0), 0.0)
            gst_rate = FIXED_GST_RATE

            taxable = qty * rate
            gst_amt = taxable * (gst_rate / 100.0)
            cgst_amt = gst_amt / 2.0
            sgst_amt = gst_amt / 2.0
            line_total = taxable + gst_amt

            total_qty += qty
            total_cgst += cgst_amt
            total_sgst += sgst_amt

            hsn_key = (hsn_code, gst_rate)
            if hsn_key not in hsn_summary:
                hsn_summary[hsn_key] = {"taxable": 0.0, "cgst": 0.0, "sgst": 0.0, "total_tax": 0.0}
            hsn_summary[hsn_key]["taxable"] += taxable
            hsn_summary[hsn_key]["cgst"] += cgst_amt
            hsn_summary[hsn_key]["sgst"] += sgst_amt
            hsn_summary[hsn_key]["total_tax"] += gst_amt

            if i_type == "Part":
                parts_taxable += taxable
                parts_rows += f"""
                <tr>
                    <td class="tc">{p_idx}</td>
                    <td class="tl fw-500">{desc}</td>
                    <td class="tc"><span class="hsn-pill">{hsn_code}</span></td>
                    <td class="tc">{qty:g}</td>
                    <td class="tr">₹{rate:,.2f}</td>
                    <td class="tr">₹{taxable:,.2f}</td>
                    <td class="tc">{gst_rate:g}%</td>
                    <td class="tr">₹{gst_amt:,.2f}</td>
                    <td class="tr fw-600">₹{line_total:,.2f}</td>
                </tr>"""
                p_idx += 1
            else:
                labor_taxable += taxable
                labor_rows += f"""
                <tr>
                    <td class="tc">{l_idx}</td>
                    <td class="tl fw-500">{desc}</td>
                    <td class="tc"><span class="hsn-pill sac-pill">{hsn_code}</span></td>
                    <td class="tc">{qty:g}</td>
                    <td class="tr">₹{rate:,.2f}</td>
                    <td class="tr">₹{taxable:,.2f}</td>
                    <td class="tc">{gst_rate:g}%</td>
                    <td class="tr">₹{gst_amt:,.2f}</td>
                    <td class="tr fw-600">₹{line_total:,.2f}</td>
                </tr>"""
                l_idx += 1

    total_taxable = parts_taxable + labor_taxable
    total_tax = total_cgst + total_sgst
    exact_grand = total_taxable + total_tax
    net_total = round(exact_grand)
    round_off = net_total - exact_grand
    balance_due = max(net_total - safe_float(amount_paid, 0.0), 0.0)
    amount_words = number_to_words_indian(net_total)

    items_body_html = ""
    if parts_rows:
        items_body_html += f"""
        <tr class="section-row"><td colspan="9">SPARE PARTS &amp; CONSUMABLES</td></tr>
        {parts_rows}
        """
    if labor_rows:
        items_body_html += f"""
        <tr class="section-row labor-sec"><td colspan="9">LABOUR &amp; WORKSHOP SERVICES</td></tr>
        {labor_rows}
        """
    if not items_body_html:
        items_body_html = '<tr><td colspan="9" class="tc" style="padding:18px; color:#64748b;">No items added.</td></tr>'

    hsn_rows_html = ""
    for (h_code, g_rate), vals in sorted(hsn_summary.items()):
        half_rate = g_rate / 2.0
        hsn_rows_html += f"""
        <tr>
            <td class="tc fw-600">{h_code}</td>
            <td class="tr">₹{vals['taxable']:,.2f}</td>
            <td class="tc">{half_rate:g}%</td>
            <td class="tr">₹{vals['cgst']:,.2f}</td>
            <td class="tc">{half_rate:g}%</td>
            <td class="tr">₹{vals['sgst']:,.2f}</td>
            <td class="tr fw-600">₹{vals['total_tax']:,.2f}</td>
        </tr>"""

    hsn_section_html = ""
    if hsn_rows_html:
        hsn_section_html = f"""
        <div class="hsn-block">
            <div class="block-title">HSN / SAC Tax Summary</div>
            <table class="hsn-table">
                <thead>
                    <tr>
                        <th>HSN / SAC</th>
                        <th class="tr">Taxable Value</th>
                        <th>CGST Rate</th>
                        <th class="tr">CGST Amount</th>
                        <th>SGST Rate</th>
                        <th class="tr">SGST Amount</th>
                        <th class="tr">Total Tax</th>
                    </tr>
                </thead>
                <tbody>
                    {hsn_rows_html}
                </tbody>
                <tfoot>
                    <tr>
                        <td class="tc fw-700">TOTAL</td>
                        <td class="tr fw-700">₹{total_taxable:,.2f}</td>
                        <td class="tc">-</td>
                        <td class="tr fw-700">₹{total_cgst:,.2f}</td>
                        <td class="tc">-</td>
                        <td class="tr fw-700">₹{total_sgst:,.2f}</td>
                        <td class="tr fw-700">₹{total_tax:,.2f}</td>
                    </tr>
                </tfoot>
            </table>
        </div>
        """

    watermark_html = '<div class="cancel-watermark">CANCELLED</div>' if is_cancelled else ''

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>{inv_no} - Shri Shyamji Auto Service Center</title>
<style>
    * {{ box-sizing: border-box; margin: 0; padding: 0; }}
    body {{
        font-family: 'Segoe UI', -apple-system, BlinkMacSystemFont, Arial, sans-serif;
        background: #e2e8f0; color: #0f172a; font-size: 12px; line-height: 1.45;
        padding: 20px;
    }}
    .print-bar {{ max-width: 820px; margin: 0 auto 14px auto; text-align: right; }}
    .print-btn {{
        background: #1e3a8a; color: #fff; border: none; padding: 9px 18px;
        border-radius: 6px; font-weight: 600; cursor: pointer; font-size: 13px;
        box-shadow: 0 2px 6px rgba(30,58,138,0.3);
    }}
    .print-btn:hover {{ background: #0f172a; }}
    .invoice-sheet {{
        position: relative; max-width: 820px; margin: 0 auto; background: #ffffff;
        border-radius: 10px; overflow: hidden;
        box-shadow: 0 10px 30px rgba(15,23,42,0.12);
        border: 1px solid #cbd5e1;
    }}
    .cancel-watermark {{
        position: absolute; top: 45%; left: 50%;
        transform: translate(-50%, -50%) rotate(-30deg);
        font-size: 96px; font-weight: 900; letter-spacing: 8px;
        color: rgba(220, 38, 38, 0.16); border: 8px solid rgba(220, 38, 38, 0.20);
        padding: 10px 35px; border-radius: 14px; pointer-events: none; z-index: 10;
    }}
    .top-banner {{
        background: linear-gradient(135deg, #0f172a 0%, #1e3a8a 100%);
        color: #ffffff; padding: 22px 26px; display: flex;
        justify-content: space-between; align-items: flex-start;
    }}
    .brand-name {{ font-size: 21px; font-weight: 800; letter-spacing: 0.5px; }}
    .brand-sub {{ font-size: 11px; color: #cbd5e1; margin-top: 4px; }}
    .brand-gst {{
        display: inline-block; margin-top: 6px; background: rgba(255,255,255,0.14);
        padding: 3px 9px; border-radius: 4px; font-size: 11px; font-weight: 600;
    }}
    .doc-badge-wrap {{ text-align: right; }}
    .doc-badge {{
        display: inline-block; background: {'#dc2626' if is_cancelled else '#ef4444'}; color: #fff;
        font-weight: 800; font-size: 12px; padding: 5px 14px;
        border-radius: 20px; letter-spacing: 0.8px;
    }}
    .copy-tag {{ font-size: 9.5px; color: #cbd5e1; margin-top: 6px; }}
    .content {{ padding: 20px 26px 24px 26px; position: relative; z-index: 2; }}

    .meta-grid {{ display: flex; gap: 16px; margin-bottom: 18px; }}
    .meta-card {{
        flex: 1; background: #f8fafc; border: 1px solid #e2e8f0;
        border-radius: 8px; padding: 12px 14px;
    }}
    .meta-title {{
        font-size: 10px; font-weight: 700; text-transform: uppercase;
        color: #1e3a8a; letter-spacing: 0.6px; margin-bottom: 6px;
        border-bottom: 1px solid #e2e8f0; padding-bottom: 4px;
    }}
    .meta-row {{ display: flex; justify-content: space-between; margin-bottom: 3px; font-size: 11.5px; }}
    .meta-lbl {{ color: #64748b; }}
    .meta-val {{ font-weight: 600; color: #0f172a; text-align: right; }}

    table.items-table {{ width: 100%; border-collapse: collapse; margin-bottom: 16px; font-size: 11px; }}
    table.items-table thead th {{
        background: #0f172a; color: #ffffff; padding: 8px 6px;
        font-weight: 600; font-size: 10.5px; text-transform: uppercase;
        letter-spacing: 0.3px; border: 1px solid #0f172a;
    }}
    table.items-table tbody td {{
        padding: 7px 6px; border-bottom: 1px solid #e2e8f0;
        border-left: 1px solid #f1f5f9; border-right: 1px solid #f1f5f9;
    }}
    table.items-table tbody tr:nth-child(even) {{ background: #fafcff; }}
    tr.section-row td {{
        background: #eff6ff !important; color: #1e3a8a; font-weight: 700;
        font-size: 10.5px; letter-spacing: 0.5px; padding: 6px 8px;
        border-top: 1px solid #bfdbfe; border-bottom: 1px solid #bfdbfe;
    }}
    tr.labor-sec td {{ background: #fef2f2 !important; color: #991b1b; border-color: #fecaca; }}
    .hsn-pill {{
        background: #e2e8f0; color: #1e293b; padding: 2px 6px;
        border-radius: 4px; font-weight: 600; font-size: 10px;
    }}
    .sac-pill {{ background: #fee2e2; color: #991b1b; }}

    .summary-grid {{ display: flex; gap: 18px; align-items: flex-start; margin-bottom: 18px; }}
    .words-box {{
        flex: 1.25; background: #f8fafc; border: 1px solid #e2e8f0;
        border-radius: 8px; padding: 12px 14px;
    }}
    .words-label {{ font-size: 10px; text-transform: uppercase; color: #64748b; font-weight: 700; }}
    .words-val {{ font-size: 12.5px; font-weight: 700; color: #0f172a; margin-top: 3px; }}
    .pay-status {{
        margin-top: 10px; padding-top: 8px; border-top: 1px dashed #cbd5e1;
        display: flex; justify-content: space-between; font-size: 11.5px;
    }}
    .totals-box {{ flex: 1; border: 1px solid #cbd5e1; border-radius: 8px; overflow: hidden; }}
    .tot-row {{
        display: flex; justify-content: space-between; padding: 6px 12px;
        border-bottom: 1px solid #e2e8f0; font-size: 11.5px; background: #fff;
    }}
    .tot-grand {{
        background: #0f172a; color: #fff; font-size: 14px; font-weight: 800;
        padding: 9px 12px; display: flex; justify-content: space-between;
    }}

    .hsn-block {{ margin-top: 4px; margin-bottom: 18px; }}
    .block-title {{
        font-size: 11px; font-weight: 700; text-transform: uppercase;
        color: #1e3a8a; letter-spacing: 0.5px; margin-bottom: 6px;
    }}
    table.hsn-table {{ width: 100%; border-collapse: collapse; font-size: 10.5px; border: 1px solid #cbd5e1; }}
    table.hsn-table th {{ background: #f1f5f9; color: #334155; padding: 6px 8px; border: 1px solid #cbd5e1; font-weight: 700; }}
    table.hsn-table td {{ padding: 5px 8px; border: 1px solid #e2e8f0; }}
    table.hsn-table tfoot td {{ background: #f8fafc; border-top: 1.5px solid #94a3b8; }}

    .footer-grid {{
        display: flex; justify-content: space-between; align-items: flex-end;
        margin-top: 14px; padding-top: 14px; border-top: 1px solid #e2e8f0;
    }}
    .terms {{ width: 52%; font-size: 10px; color: #475569; }}
    .terms ul {{ margin-left: 14px; margin-top: 4px; }}
    .sig-area {{ width: 42%; text-align: right; }}
    .sig-company {{ font-weight: 700; font-size: 11.5px; color: #0f172a; }}
    .sig-line {{
        margin-top: 38px; border-top: 1px solid #64748b; display: inline-block;
        padding-top: 4px; min-width: 180px; text-align: center;
        font-size: 10.5px; color: #334155; font-weight: 600;
    }}

    .tc {{ text-align: center; }} .tl {{ text-align: left; }} .tr {{ text-align: right; }}
    .fw-500 {{ font-weight: 500; }} .fw-600 {{ font-weight: 600; }} .fw-700 {{ font-weight: 700; }}

    @media print {{
        body {{ background: #fff; padding: 0; }}
        .print-bar {{ display: none; }}
        .invoice-sheet {{ box-shadow: none; border: none; border-radius: 0; max-width: 100%; }}
        .top-banner, table.items-table thead th, .tot-grand, .doc-badge, tr.section-row td, .cancel-watermark {{
            -webkit-print-color-adjust: exact; print-color-adjust: exact;
        }}
    }}
</style>
</head>
<body>
    <div class="print-bar">
        <button class="print-btn" onclick="window.print()">🖨️ Print / Save as PDF</button>
    </div>

    <div class="invoice-sheet">
        {watermark_html}
        <div class="top-banner">
            <div>
                <div class="brand-name">SHRI SHYAMJI AUTO SERVICE CENTER</div>
                <div class="brand-sub">Near Ambedkar Chowk, Bareilly Road, Kichha, Udham Singh Nagar, Uttarakhand - 263148</div>
                <div class="brand-sub">Ph: 9837133377, 9837833377 | Multi-Brand Car Repair &amp; Spare Parts</div>
                <div class="brand-gst">GSTIN: {shop_gst} &nbsp;|&nbsp; State: 05-Uttarakhand</div>
            </div>
            <div class="doc-badge-wrap">
                <div class="doc-badge">{badge_text}</div>
                <div class="copy-tag">Original for Recipient</div>
            </div>
        </div>

        <div class="content">
            <div class="meta-grid">
                <div class="meta-card">
                    <div class="meta-title">Billed To (Customer Details)</div>
                    <div style="font-size:13.5px; font-weight:700; color:#0f172a; margin-bottom:3px;">
                        {customer_name if customer_name else 'Walk-In Customer'}
                    </div>
                    <div style="font-size:11px; color:#475569; margin-bottom:5px;">
                        {customer_address if customer_address else 'Kichha, Uttarakhand'}
                    </div>
                    {f'<div class="meta-row"><span class="meta-lbl">Phone:</span><span class="meta-val">{customer_phone}</span></div>' if customer_phone else ''}
                    <div class="meta-row"><span class="meta-lbl">Customer GSTIN:</span><span class="meta-val">{customer_gst if customer_gst else 'Unregistered'}</span></div>
                    <div class="meta-row"><span class="meta-lbl">Place of Supply:</span><span class="meta-val">05 - Uttarakhand</span></div>
                </div>

                <div class="meta-card">
                    <div class="meta-title">Invoice &amp; Vehicle Details</div>
                    <div class="meta-row"><span class="meta-lbl">Invoice No:</span><span class="meta-val" style="color:#1e3a8a;">{inv_no}</span></div>
                    <div class="meta-row"><span class="meta-lbl">Invoice Date:</span><span class="meta-val">{inv_date}</span></div>
                    <div class="meta-row"><span class="meta-lbl">Sale Mode:</span><span class="meta-val">{'Counter Sale' if is_counter else 'Workshop Job Card'}</span></div>
                    <div class="meta-row"><span class="meta-lbl">Vehicle Reg. No:</span><span class="meta-val" style="color:#b91c1c; font-size:12.5px;">{'COUNTER SALE' if is_counter else veh}</span></div>
                    <div class="meta-row"><span class="meta-lbl">Total Qty:</span><span class="meta-val">{total_qty:g}</span></div>
                </div>
            </div>

            <table class="items-table">
                <thead>
                    <tr>
                        <th style="width:5%;">S.No</th>
                        <th style="width:31%;" class="tl">Description of Goods / Services</th>
                        <th style="width:10%;">HSN/SAC</th>
                        <th style="width:7%;">Qty</th>
                        <th style="width:11%;" class="tr">Rate</th>
                        <th style="width:12%;" class="tr">Taxable</th>
                        <th style="width:6%;">GST</th>
                        <th style="width:8%;" class="tr">Tax Amt</th>
                        <th style="width:10%;" class="tr">Total</th>
                    </tr>
                </thead>
                <tbody>
                    {items_body_html}
                </tbody>
            </table>

            <div class="summary-grid">
                <div class="words-box">
                    <div class="words-label">Amount Chargeable (In Words)</div>
                    <div class="words-val">{amount_words}</div>
                    <div class="pay-status">
                        <span>Amount Paid: <strong style="color:#15803d;">₹{safe_float(amount_paid):,.2f}</strong></span>
                        <span>Balance Due: <strong style="color:#b91c1c;">₹{balance_due:,.2f}</strong></span>
                    </div>
                </div>

                <div class="totals-box">
                    <div class="tot-row"><span>Parts Taxable Value</span><span class="fw-600">₹{parts_taxable:,.2f}</span></div>
                    <div class="tot-row"><span>Labour Taxable Value</span><span class="fw-600">₹{labor_taxable:,.2f}</span></div>
                    <div class="tot-row"><span>CGST @ 9%</span><span class="fw-600">₹{total_cgst:,.2f}</span></div>
                    <div class="tot-row"><span>SGST @ 9%</span><span class="fw-600">₹{total_sgst:,.2f}</span></div>
                    <div class="tot-row"><span>Round Off</span><span class="fw-600">{round_off:+.2f}</span></div>
                    <div class="tot-grand"><span>NET PAYABLE</span><span>₹{net_total:,.2f}</span></div>
                </div>
            </div>

            {hsn_section_html}

            <div class="footer-grid">
                <div class="terms">
                    <div class="fw-700" style="color:#0f172a;">Terms &amp; Conditions:</div>
                    <ul>
                        <li>Goods once sold will not be taken back or exchanged.</li>
                        <li>Electrical parts &amp; rubber items carry no warranty unless specified by manufacturer.</li>
                        <li>All disputes are subject to Kichha / Udham Singh Nagar jurisdiction only.</li>
                    </ul>
                </div>
                <div class="sig-area">
                    <div class="sig-company">For SHRI SHYAMJI AUTO SERVICE CENTER</div>
                    <div class="sig-line">Authorised Signatory</div>
                </div>
            </div>
        </div>
    </div>
</body>
</html>"""

def generate_receipt_html(receipt_date, inv_no, veh, customer_name, total_amount, paid_amount, shop_gst="05AHYPG3732A1ZK", p_mode="Cash"):
    balance = max(total_amount - paid_amount, 0.0)
    return f"""<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <style>
        body {{ font-family: 'Segoe UI', sans-serif; color: #1e293b; margin: 0; padding: 20px; background: #f1f5f9; font-size: 14px; }}
        .receipt-box {{ max-width: 600px; margin: auto; padding: 30px; background: #fff; border: 2px solid #1e3a8a; border-radius: 10px; }}
        .header {{ text-align: center; margin-bottom: 20px; border-bottom: 1px solid #cbd5e1; padding-bottom: 15px; }}
        .title {{ font-size: 22px; font-weight: 800; color: #0f172a; letter-spacing: 0.5px; margin-bottom: 5px; }}
        .subtitle {{ font-size: 15px; font-weight: 700; margin-top: 12px; text-transform: uppercase; color: #1e3a8a; background: #eff6ff; display: inline-block; padding: 5px 16px; border-radius: 20px; border: 1px solid #bfdbfe; }}
        .details-table {{ width: 100%; border-collapse: collapse; margin-top: 18px; }}
        .details-table td {{ padding: 11px 8px; border-bottom: 1px dashed #cbd5e1; }}
        .label {{ font-weight: 600; color: #64748b; width: 45%; }}
        .value {{ font-weight: 700; color: #0f172a; text-align: right; }}
        .amount-box {{ background: #f0fdf4; border: 1px solid #86efac; padding: 18px; text-align: center; margin-top: 22px; border-radius: 8px; }}
        .amount-text {{ font-size: 28px; font-weight: 800; color: #166534; }}
    </style>
</head>
<body>
    <div class="receipt-box">
        <div class="header">
            <div class="title">SHRI SHYAMJI AUTO SERVICE CENTER</div>
            <div style="font-size: 12px; color: #475569;">Near Ambedkar Chowk, Bareilly Road, Kichha, Uttarakhand<br>GSTIN: {shop_gst}</div>
            <div class="subtitle">Payment Receipt</div>
        </div>
        <table class="details-table">
            <tr><td class="label">Receipt Date:</td><td class="value">{receipt_date}</td></tr>
            <tr><td class="label">Invoice No:</td><td class="value">{inv_no}</td></tr>
            <tr><td class="label">Customer Name:</td><td class="value">{customer_name if customer_name else 'Walk-In Customer'}</td></tr>
            <tr><td class="label">Vehicle No:</td><td class="value" style="color: #1e3a8a;">{veh if veh and veh != 'COUNTER SALE' else 'Counter Sale'}</td></tr>
            <tr><td class="label">Total Invoice Amount:</td><td class="value">₹{total_amount:,.2f}</td></tr>
            <tr><td class="label">Balance Due:</td><td class="value" style="color: #b91c1c;">₹{balance:,.2f}</td></tr>
            <tr><td class="label">Payment Mode:</td><td class="value">{p_mode}</td></tr>
        </table>
        <div class="amount-box">
            <div style="font-size: 12px; color: #166534; margin-bottom: 4px; font-weight: 700; text-transform: uppercase;">Amount Received</div>
            <div class="amount-text">₹{paid_amount:,.2f}</div>
        </div>
        <div style="margin-top: 55px; display: flex; justify-content: space-between;">
            <div style="border-top: 1px solid #64748b; padding-top: 8px; width: 40%; text-align: center; font-size: 12px; font-weight: 600; color: #475569;">Customer Signature</div>
            <div style="border-top: 1px solid #64748b; padding-top: 8px; width: 42%; text-align: center; font-size: 12px; font-weight: 600; color: #475569;">Authorised Signatory</div>
        </div>
    </div>
</body>
</html>"""

@st.cache_data(ttl=2)
def fetch_bills():
    try:
        return supabase.table("workshop_billing").select("*").order("created_at", desc=True).execute().data
    except Exception as e:
        st.error(f"⚠️ Error fetching billing data: {e}")
        return []

bills_data = fetch_bills()

# ==========================================
# 6. SIDEBAR SUMMARY
# ==========================================
with st.sidebar:
    st.success(f"👤 Logged in as: **{st.session_state['user'].capitalize()}**")
    today_str = datetime.now(IST).strftime('%d-%m-%Y')
    st.info(f"📅 **Date:** {today_str}\n\n🕒 **Time:** {datetime.now(IST).strftime('%I:%M %p')}")
    st.divider()

    today_rev = sum(
        safe_float(b.get('amount_paid', 0))
        for b in bills_data
        if get_ist(b.get('created_at'))[0] == today_str and b.get('payment_status') != 'Cancelled'
    )
    total_due = sum(
        max(safe_float(b.get('total_amount', 0)) - safe_float(b.get('amount_paid', 0)), 0)
        for b in bills_data
        if b.get('payment_status') != 'Cancelled' and not str(b.get('invoice_number', '')).startswith('EST')
    )
    cancelled_count = sum(1 for b in bills_data if b.get('payment_status') == 'Cancelled')

    st.metric("💰 Today's Collection", f"₹{today_rev:,.0f}")
    st.metric("⏳ Total Pending Dues", f"₹{total_due:,.0f}")
    st.metric("🚫 Cancelled Bills", f"{cancelled_count}")
    st.divider()

    c_btn1, c_btn2 = st.columns(2)
    if c_btn1.button("🔄 Refresh", use_container_width=True):
        st.cache_data.clear()
        st.rerun()
    if c_btn2.button("🚪 Logout", use_container_width=True):
        st.session_state['logged_in'] = False
        st.rerun()

# ==========================================
# 7. NAVIGATION & SESSION STATE
# ==========================================
PAGES = ["⚙️ Create / Edit Invoice", "🔍 Search, Print & Receipts", "📊 Billing Ledger & HSN Report"]

if "active_page" not in st.session_state:
    st.session_state["active_page"] = PAGES[0]
if "next_page" in st.session_state:
    st.session_state["active_page"] = st.session_state.pop("next_page")
if "bill_items_df" not in st.session_state:
    st.session_state["bill_items_df"] = default_items()
if "edit_mode" not in st.session_state:
    st.session_state["edit_mode"] = False
if "target_db_id" not in st.session_state:
    st.session_state["target_db_id"] = None
if "current_inv_no" not in st.session_state:
    st.session_state["current_inv_no"] = ""
if "bill_doc_type" not in st.session_state:
    st.session_state["bill_doc_type"] = "Tax Invoice"
if "bill_is_cancelled" not in st.session_state:
    st.session_state["bill_is_cancelled"] = False
if "editor_key" not in st.session_state:
    st.session_state["editor_key"] = 0

page = st.radio("Navigation", PAGES, horizontal=True, label_visibility="collapsed", key="active_page")

# ==========================================
# PAGE 1: CREATE / EDIT INVOICE
# ==========================================
if page == PAGES[0]:
    if st.session_state["edit_mode"]:
        st.warning(f"⚠️ **EDIT MODE ACTIVE:** Modifying Invoice **{st.session_state['current_inv_no']}**")
        ce1, ce2 = st.columns([2, 1])
        if ce1.button("❌ Cancel Edit & Start Fresh"):
            st.session_state["edit_mode"] = False
            st.session_state["target_db_id"] = None
            st.session_state["current_inv_no"] = ""
            st.session_state["bill_vnum"] = ""
            st.session_state["bill_cname"] = ""
            st.session_state["bill_cgst"] = ""
            st.session_state["bill_caddr"] = ""
            st.session_state["bill_cphone"] = ""
            st.session_state["bill_doc_type"] = "Tax Invoice"
            st.session_state["bill_is_cancelled"] = False
            st.session_state["p_recv"] = 0.0
            st.session_state["bill_items_df"] = default_items()
            st.session_state["editor_key"] += 1
            st.rerun()
        edit_cancelled_sw = ce2.toggle(
            "🚫 Mark Invoice as Cancelled",
            value=st.session_state.get("bill_is_cancelled", False)
        )
    else:
        edit_cancelled_sw = False

    c1, c2, c_dt = st.columns(3)
    b_veh = c1.text_input("Vehicle Number (Leave blank for Counter Sale)", value=st.session_state.get("bill_vnum", "")).upper()

    doc_types = ["Tax Invoice", "Estimate", "Pre-Invoice"]
    saved_doc = st.session_state.get("bill_doc_type", "Tax Invoice")
    b_type = c2.selectbox("Document Type", doc_types, index=doc_types.index(saved_doc) if saved_doc in doc_types else 0)
    b_date_override = c_dt.date_input("Invoice Date", datetime.now(IST))

    c3, c4, c5 = st.columns(3)
    c_name = c3.text_input("Customer Name", value=st.session_state.get("bill_cname", ""))
    c_phone = c4.text_input("Customer Phone", value=st.session_state.get("bill_cphone", ""))
    c_gst = c5.text_input("Customer GSTIN (Optional)", value=st.session_state.get("bill_cgst", "")).upper()

    c6, c7 = st.columns(2)
    c_addr = c6.text_input("Customer Address", value=st.session_state.get("bill_caddr", ""))
    w_gst = c7.text_input("Workshop GSTIN", value="05AHYPG3732A1ZK")

    st.markdown("---")
    st.write("#### 🛒 Itemized Parts & Labour (Fixed 18% GST on All Items)")

    with st.expander("📖 Quick Reference: All Automobile Spare Parts HSN / SAC Codes"):
        hsn_ref_df = pd.DataFrame([{"HSN / SAC": k, "Category / Description": v} for k, v in AUTO_HSN_MASTER.items()])
        st.dataframe(hsn_ref_df, use_container_width=True, hide_index=True, height=220)

    edited_items = st.data_editor(
        st.session_state["bill_items_df"],
        num_rows="dynamic",
        use_container_width=True,
        key=f"billing_editor_{st.session_state['editor_key']}",
        column_config={
            "Type": st.column_config.SelectboxColumn("Type", options=["Part", "Labor"], default="Part", required=True),
            "Description": st.column_config.TextColumn("Item / Service Description", width="large"),
            "HSN": st.column_config.SelectboxColumn(
                "HSN / SAC Code",
                options=HSN_DROPDOWN_OPTIONS,
                default=HSN_DROPDOWN_OPTIONS[0],
                width="large"
            ),
            "Qty": st.column_config.NumberColumn("Qty", min_value=0.1, default=1.0),
            "Rate": st.column_config.NumberColumn("Rate (₹)", format="%.2f", default=0.0)
        }
    )

    current_items = edited_items.to_dict('records') if isinstance(edited_items, pd.DataFrame) else edited_items

    # Live Totals & Live HSN Summary Preview (Fixed 18% GST on all)
    parts_sub, labor_sub, total_gst_amt = 0.0, 0.0, 0.0
    live_hsn_map = {}

    for r in current_items:
        qty = safe_float(r.get("Qty", 1.0), 1.0)
        rate = safe_float(r.get("Rate", 0.0), 0.0)
        taxable = qty * rate
        g_rate = FIXED_GST_RATE
        g_amt = taxable * (g_rate / 100.0)

        if r.get("Type") == "Part":
            parts_sub += taxable
        else:
            labor_sub += taxable
        total_gst_amt += g_amt

        if taxable > 0:
            code = extract_hsn_code(r.get("HSN"), r.get("Type", "Part"))
            key = (code, g_rate)
            if key not in live_hsn_map:
                live_hsn_map[key] = {
                    "HSN/SAC": code,
                    "Taxable (₹)": 0.0,
                    "GST %": g_rate,
                    "CGST (₹)": 0.0,
                    "SGST (₹)": 0.0,
                    "Total Tax (₹)": 0.0
                }
            live_hsn_map[key]["Taxable (₹)"] += taxable
            live_hsn_map[key]["CGST (₹)"] += g_amt / 2.0
            live_hsn_map[key]["SGST (₹)"] += g_amt / 2.0
            live_hsn_map[key]["Total Tax (₹)"] += g_amt

    grand_total = round(parts_sub + labor_sub + total_gst_amt)

    st.markdown("---")
    t1, t2, t3, t4 = st.columns(4)
    t1.metric("Parts Taxable", f"₹{parts_sub:,.2f}")
    t2.metric("Labour Taxable", f"₹{labor_sub:,.2f}")
    t3.metric("Total GST (18%)", f"₹{total_gst_amt:,.2f}")
    t4.metric("Net Payable (Rounded)", f"₹{grand_total:,.2f}")

    if live_hsn_map:
        st.write("##### 📋 Live HSN / SAC Summary Preview")
        st.dataframe(pd.DataFrame(live_hsn_map.values()), use_container_width=True, hide_index=True)

    p_recv = st.number_input("Amount Received Now (₹)", min_value=0.0, value=float(st.session_state.get("p_recv", 0.0)))

    is_converting = (
        st.session_state["edit_mode"]
        and b_type == "Tax Invoice"
        and not str(st.session_state["current_inv_no"]).startswith("SS")
    )
    btn_label = (
        "🔄 CONVERT TO TAX INVOICE" if is_converting
        else ("💾 UPDATE INVOICE" if st.session_state["edit_mode"] else "🚀 GENERATE & SAVE INVOICE")
    )

    if st.button(btn_label, type="primary", use_container_width=True):
        if st.session_state["edit_mode"]:
            inv_no = get_next_invoice_number("Tax Invoice", bills_data) if is_converting else st.session_state["current_inv_no"]
        else:
            inv_no = get_next_invoice_number(b_type, bills_data)

        cleaned_items = []
        for r in current_items:
            desc = str(r.get("Description") or "").strip()
            rate = safe_float(r.get("Rate", 0.0))
            if not desc and rate == 0:
                continue
            i_type = r.get("Type", "Part")
            cleaned_items.append({
                "Type": i_type,
                "Description": desc,
                "HSN": extract_hsn_code(r.get("HSN"), i_type),
                "Qty": safe_float(r.get("Qty", 1.0), 1.0),
                "Rate": rate,
                "GST": 18
            })

        final_veh = b_veh if b_veh.strip() else "COUNTER SALE"
        details_to_save = {
            "items": cleaned_items,
            "customer_phone": c_phone,
            "doc_type": b_type,
            "shop_gst": w_gst
        }

        payload = {
            "invoice_number": inv_no,
            "vehicle_number": final_veh,
            "customer_name": c_name,
            "customer_gst": c_gst,
            "customer_address": c_addr,
            "total_amount": grand_total,
            "amount_paid": p_recv,
            "invoice_details": json.dumps(details_to_save),
            "payment_status": "Cancelled" if edit_cancelled_sw else "Active",
            "invoice_date": b_date_override.strftime('%d-%m-%Y')
        }

        if st.session_state["edit_mode"]:
            supabase.table("workshop_billing").update(payload).eq("id", st.session_state["target_db_id"]).execute()
            st.success(f"✅ {'Converted to Tax Invoice' if is_converting else 'Updated'}: {inv_no}")
            st.session_state["edit_mode"] = False
            st.session_state["bill_is_cancelled"] = False
        else:
            supabase.table("workshop_billing").insert(payload).execute()
            st.success(f"✅ Invoice {inv_no} generated successfully!")

        st.session_state["last_saved_invoice"] = payload
        st.cache_data.clear()
        time.sleep(0.5)
        st.rerun()

    if "last_saved_invoice" in st.session_state:
        ls = st.session_state["last_saved_invoice"]
        ls_parsed = json.loads(ls["invoice_details"])
        ls_html = generate_modern_invoice_html(
            inv_no=ls["invoice_number"],
            inv_date=ls["invoice_date"],
            veh=ls["vehicle_number"],
            items_list=ls_parsed.get("items", []),
            shop_gst=ls_parsed.get("shop_gst", "05AHYPG3732A1ZK"),
            customer_name=ls["customer_name"],
            customer_gst=ls["customer_gst"],
            customer_address=ls["customer_address"],
            customer_phone=ls_parsed.get("customer_phone", ""),
            doc_type=ls_parsed.get("doc_type", "Tax Invoice"),
            amount_paid=ls["amount_paid"],
            is_cancelled=(ls.get("payment_status") == "Cancelled")
        )
        st.download_button(
            f"🖨️ DOWNLOAD LATEST BILL ({ls['invoice_number']}.html)",
            data=ls_html,
            file_name=f"{ls['invoice_number']}.html",
            mime="text/html",
            use_container_width=True
        )

# ==========================================
# PAGE 2: SEARCH, PRINT & RECEIPTS
# ==========================================
elif page == PAGES[1]:
    st.write("#### 🔎 Search Past Invoices")
    s1, s2 = st.columns([3, 1])
    search_inv = s1.text_input("Enter Invoice Number (e.g., SS26/27-A0001 or PRE26/27-A0001):").strip().upper()
    if s2.button("🔍 FETCH", use_container_width=True):
        match = next((b for b in bills_data if b['invoice_number'] == search_inv), None)
        if match:
            st.session_state["fetched_invoice"] = match
            st.success(f"Invoice {search_inv} loaded!")
        else:
            st.error("Invoice not found.")

    if "fetched_invoice" in st.session_state:
        match = st.session_state["fetched_invoice"]
        is_cancelled = (match.get('payment_status') == 'Cancelled')

        if is_cancelled:
            st.error(f"🚫 **CANCELLED INVOICE:** {match['invoice_number']} — Excluded from Revenue, Dues & HSN Reports.")
        else:
            st.info(
                f"**Invoice:** {match['invoice_number']} | **Customer:** {match.get('customer_name', '')} | "
                f"**Vehicle:** {match.get('vehicle_number', '')} | **Total:** ₹{safe_float(match.get('total_amount')):,.2f} | "
                f"**Paid:** ₹{safe_float(match.get('amount_paid')):,.2f}"
            )

        # --- CANCELLED INVOICE SWITCH ---
        cancel_switch = st.toggle(
            "🚫 Mark Invoice as Cancelled (Switch ON to Cancel / OFF to Restore Active)",
            value=is_cancelled,
            key=f"cancel_toggle_{match['id']}"
        )
        if cancel_switch != is_cancelled:
            new_status = "Cancelled" if cancel_switch else "Active"
            supabase.table("workshop_billing").update({"payment_status": new_status}).eq("id", match["id"]).execute()
            match["payment_status"] = new_status
            st.session_state["fetched_invoice"] = match
            st.cache_data.clear()
            st.toast(f"Invoice {match['invoice_number']} marked as {new_status}!")
            st.rerun()

        parsed_json = json.loads(match.get('invoice_details', '[]'))
        if isinstance(parsed_json, dict) and "items" in parsed_json:
            items_list_for_print = parsed_json["items"]
            c_phone_print = parsed_json.get("customer_phone", "")
            doc_type_print = parsed_json.get("doc_type", "Tax Invoice")
            shop_gst_print = parsed_json.get("shop_gst", "05AHYPG3732A1ZK")
        else:
            items_list_for_print = parsed_json if isinstance(parsed_json, list) else []
            c_phone_print = ""
            inv_str = str(match['invoice_number'])
            doc_type_print = "Estimate" if inv_str.startswith("EST") else ("Pre-Invoice" if inv_str.startswith("PRE") else "Tax Invoice")
            shop_gst_print = "05AHYPG3732A1ZK"

        # --- 1-CLICK PRE-INVOICE / ESTIMATE TO TAX INVOICE CONVERSION ---
        if not is_cancelled and str(match['invoice_number']).startswith(("PRE", "EST")):
            if st.button("🔄 CONVERT THIS TO TAX INVOICE (1-CLICK)", type="primary", use_container_width=True):
                new_ss_no = get_next_invoice_number("Tax Invoice", bills_data)
                new_items = []
                new_grand = 0.0
                for it in items_list_for_print:
                    qty = safe_float(it.get("Qty", 1.0), 1.0)
                    rate = safe_float(it.get("Rate", 0.0), 0.0)
                    new_grand += (qty * rate) * (1 + FIXED_GST_RATE / 100.0)
                    new_items.append({
                        "Type": it.get("Type", "Part"),
                        "Description": str(it.get("Description") or ""),
                        "HSN": extract_hsn_code(it.get("HSN"), it.get("Type", "Part")),
                        "Qty": qty,
                        "Rate": rate,
                        "GST": 18
                    })

                updated_details = {
                    "items": new_items,
                    "customer_phone": c_phone_print,
                    "doc_type": "Tax Invoice",
                    "shop_gst": shop_gst_print
                }
                update_payload = {
                    "invoice_number": new_ss_no,
                    "total_amount": round(new_grand),
                    "invoice_details": json.dumps(updated_details),
                    "invoice_date": datetime.now(IST).strftime('%d-%m-%Y')
                }
                supabase.table("workshop_billing").update(update_payload).eq("id", match["id"]).execute()
                match.update(update_payload)
                st.session_state["fetched_invoice"] = match
                st.cache_data.clear()
                st.success(f"✅ Converted to Tax Invoice: {new_ss_no}")
                time.sleep(0.5)
                st.rerun()

        c_ed, c_pr = st.columns(2)
        if c_ed.button("✏️ LOAD FOR EDITING", use_container_width=True):
            st.session_state["edit_mode"] = True
            st.session_state["target_db_id"] = match['id']
            st.session_state["current_inv_no"] = match['invoice_number']
            saved_veh = match.get('vehicle_number', '')
            st.session_state["bill_vnum"] = "" if saved_veh == "COUNTER SALE" else saved_veh
            st.session_state["bill_cname"] = match.get('customer_name', '')
            st.session_state["bill_cgst"] = match.get('customer_gst', '')
            st.session_state["bill_caddr"] = match.get('customer_address', '')
            st.session_state["bill_cphone"] = c_phone_print
            st.session_state["bill_doc_type"] = doc_type_print
            st.session_state["bill_is_cancelled"] = is_cancelled
            st.session_state["p_recv"] = safe_float(match.get('amount_paid', 0.0))

            editor_rows = []
            for it in items_list_for_print:
                i_type = it.get("Type", "Part")
                editor_rows.append({
                    "Type": i_type,
                    "Description": str(it.get("Description") or ""),
                    "HSN": map_to_hsn_option(it.get("HSN"), i_type),
                    "Qty": safe_float(it.get("Qty", 1.0), 1.0),
                    "Rate": safe_float(it.get("Rate", 0.0), 0.0)
                })
            st.session_state["bill_items_df"] = editor_rows if editor_rows else default_items()
            st.session_state["editor_key"] += 1
            st.session_state["next_page"] = PAGES[0]
            st.rerun()

        p_date = match.get('invoice_date', str(match.get('created_at', ''))[:10])
        inv_html = generate_modern_invoice_html(
            inv_no=match['invoice_number'],
            inv_date=p_date,
            veh=match.get('vehicle_number', ''),
            items_list=items_list_for_print,
            shop_gst=shop_gst_print,
            customer_name=match.get('customer_name', ''),
            customer_gst=match.get('customer_gst', ''),
            customer_address=match.get('customer_address', ''),
            customer_phone=c_phone_print,
            doc_type=doc_type_print,
            amount_paid=safe_float(match.get('amount_paid', 0.0)),
            is_cancelled=is_cancelled
        )
        c_pr.download_button(
            "🖨️ DOWNLOAD INVOICE (HTML/PDF)",
            data=inv_html,
            file_name=f"{match['invoice_number']}.html",
            mime="text/html",
            use_container_width=True
        )

        st.markdown("---")
        st.write("#### 🧾 Payment Receipt")
        rcpt_mode = st.selectbox("Payment Mode", ["Cash", "UPI / Online", "Card", "Bank Transfer"])
        rcpt_html = generate_receipt_html(
            receipt_date=datetime.now(IST).strftime('%d-%m-%Y'),
            inv_no=match['invoice_number'],
            veh=match.get('vehicle_number', ''),
            customer_name=match.get('customer_name', ''),
            total_amount=safe_float(match.get('total_amount')),
            paid_amount=safe_float(match.get('amount_paid')),
            p_mode=rcpt_mode
        )
        st.download_button(
            "🧾 DOWNLOAD PAYMENT RECEIPT",
            data=rcpt_html,
            file_name=f"Receipt_{match['invoice_number']}.html",
            mime="text/html",
            use_container_width=True
        )

# ==========================================
# PAGE 3: BILLING LEDGER & HSN SUMMARY EXPORT
# ==========================================
elif page == PAGES[2]:
    st.write("#### 📊 All Generated Bills")
    if bills_data:
        df_bills = pd.DataFrame(bills_data)
        hide_cancelled = st.toggle("Hide Cancelled Invoices", value=False)
        if hide_cancelled and 'payment_status' in df_bills.columns:
            df_bills = df_bills[df_bills['payment_status'] != 'Cancelled']

        display_cols = [
            c for c in ['invoice_number', 'invoice_date', 'vehicle_number', 'customer_name', 'total_amount', 'amount_paid', 'payment_status']
            if c in df_bills.columns
        ]
        st.dataframe(df_bills[display_cols], use_container_width=True, hide_index=True)
        st.download_button(
            "📥 DOWNLOAD BILLING LEDGER (EXCEL)",
            data=to_excel(df_bills[display_cols]),
            file_name="Shyamji_Billing_Ledger.xlsx",
            use_container_width=True
        )

        st.markdown("---")
        st.write("#### 📑 Consolidated HSN / SAC Summary (Active Tax Invoices Only)")
        hsn_totals = {}
        for b in bills_data:
            inv_no = str(b.get('invoice_number', ''))
            if b.get('payment_status') == 'Cancelled' or inv_no.startswith(('EST', 'PRE')):
                continue
            try:
                parsed = json.loads(b.get('invoice_details', '[]'))
                items = parsed["items"] if isinstance(parsed, dict) and "items" in parsed else parsed
                for it in items:
                    i_type = it.get("Type", "Part")
                    code = extract_hsn_code(it.get("HSN"), i_type)
                    qty = safe_float(it.get("Qty", 1.0), 1.0)
                    rate = safe_float(it.get("Rate", 0.0), 0.0)
                    g_rate = FIXED_GST_RATE
                    taxable = qty * rate
                    gst_amt = taxable * (g_rate / 100.0)
                    key = (code, g_rate)
                    if key not in hsn_totals:
                        hsn_totals[key] = {
                            "HSN / SAC": code,
                            "Description": AUTO_HSN_MASTER.get(code, "Automobile Part / Service"),
                            "GST %": g_rate,
                            "Total Qty": 0.0,
                            "Taxable Value (₹)": 0.0,
                            "CGST (₹)": 0.0,
                            "SGST (₹)": 0.0,
                            "Total Tax (₹)": 0.0
                        }
                    hsn_totals[key]["Total Qty"] += qty
                    hsn_totals[key]["Taxable Value (₹)"] += taxable
                    hsn_totals[key]["CGST (₹)"] += gst_amt / 2.0
                    hsn_totals[key]["SGST (₹)"] += gst_amt / 2.0
                    hsn_totals[key]["Total Tax (₹)"] += gst_amt
            except:
                pass

        if hsn_totals:
            df_hsn = pd.DataFrame(hsn_totals.values()).sort_values("HSN / SAC")
            st.dataframe(df_hsn, use_container_width=True, hide_index=True)
            st.download_button(
                "📥 DOWNLOAD HSN SUMMARY REPORT (EXCEL)",
                data=to_excel(df_hsn),
                file_name="Shyamji_HSN_Summary.xlsx",
                use_container_width=True
            )
        else:
            st.info("No active GST tax invoice items available for HSN summary yet.")
    else:
        st.info("No invoices found yet.")
 
