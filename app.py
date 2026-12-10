import streamlit as st
import sqlite3
import random
import pandas as pd
from datetime import date

DB_NAME = 'lottery_data.db'

st.set_page_config(page_title="BC Lottery Manager", page_icon="🎟️", layout="wide")

def get_conn():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    c = get_conn().cursor()
    c.execute("CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value TEXT)")
    c.execute("INSERT OR IGNORE INTO settings (key, value) VALUES (?, ?)", ('contribution_amount', '3000'))
    c.execute("""CREATE TABLE IF NOT EXISTS members (
        id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL UNIQUE, has_paid BOOLEAN DEFAULT 0)""")
    c.execute("""CREATE TABLE IF NOT EXISTS payments (
        id INTEGER PRIMARY KEY AUTOINCREMENT, member_id INTEGER, payment_date TEXT NOT NULL,
        amount REAL NOT NULL, FOREIGN KEY(member_id) REFERENCES members(id))""")
    c.execute("""CREATE TABLE IF NOT EXISTS sessions (
        id INTEGER PRIMARY KEY AUTOINCREMENT, session_name TEXT NOT NULL, date TEXT NOT NULL,
        winner1_id INTEGER, winner2_id INTEGER, total_amount REAL,
        FOREIGN KEY(winner1_id) REFERENCES members(id),
        FOREIGN KEY(winner2_id) REFERENCES members(id))""")
    c.execute("""CREATE TABLE IF NOT EXISTS lottery_wins (
        id INTEGER PRIMARY KEY AUTOINCREMENT, member_id INTEGER, win_date TEXT NOT NULL,
        FOREIGN KEY(member_id) REFERENCES members(id))""")
    get_conn().commit(); get_conn().close()

def get_amount():
    c = get_conn().cursor()
    c.execute("SELECT value FROM settings WHERE key='contribution_amount'")
    r = c.fetchone(); get_conn().close()
    return int(r[0]) if r else 3000

def set_amount(val):
    try:
        c = get_conn().cursor()
        c.execute("INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)", ('contribution_amount', str(val)))
        get_conn().commit(); get_conn().close()
        return True
    except Exception as e:
        st.error(str(e)); return False

def get_members():
    c = get_conn().cursor()
    rows = c.execute("SELECT * FROM members ORDER BY id").fetchall()
    get_conn().close()
    return [dict(r) for r in rows]

def get_paid_members():
    amt = get_amount()
    c = get_conn().cursor()
    rows = c.execute("""
        SELECT m.* FROM members m
        LEFT JOIN payments p ON m.id=p.member_id
        GROUP BY m.id HAVING COALESCE(SUM(p.amount),0) >= ?
    """, (amt,)).fetchall()
    get_conn().close()
    return [dict(r) for r in rows]

def add_member(name):
    if not name or not name.strip():
        st.toast("❌ Name cannot be empty."); return False
    try:
        c = get_conn().cursor()
        c.execute("INSERT INTO members (name) VALUES (?)", (name.strip(),))
        get_conn().commit(); get_conn().close()
        st.toast(f"✅ '{name.strip()}' added."); return True
    except sqlite3.IntegrityError:
        st.toast(f"❌ '{name.strip()}' already exists."); return False
    except Exception as e:
        st.toast(f"❌ {e}"); return False

def import_csv(file):
    if file is None: return
    try:
        df = pd.read_csv(file)
        if 'name' not in df.columns:
            st.toast("❌ CSV needs a 'name' column."); return
        c = get_conn().cursor(); n=0
        for _, row in df.iterrows():
            nm = str(row['name']).strip()
            try:
                c.execute("INSERT INTO members (name) VALUES (?)", (nm,)); n+=1
            except sqlite3.IntegrityError: pass
        get_conn().commit(); get_conn().close()
        st.toast(f"✅ Imported {n} members.")
    except Exception as e:
        st.toast(f"❌ {e}")

def record_payment(mid, amt_val, dstr):
    if amt_val <= 0:
        st.toast("❌ Amount must be positive."); return False
    try:
        c = get_conn().cursor()
        c.execute("INSERT INTO payments (member_id, payment_date, amount) VALUES (?,?,?)", (mid, dstr, amt_val))
        total = c.execute("SELECT COALESCE(SUM(amount),0) FROM payments WHERE member_id=?", (mid,)).fetchone()[0]
        c.execute("UPDATE members SET has_paid=? WHERE id=?", (1 if total>=get_amount() else 0, mid))
        get_conn().commit(); get_conn().close()
        st.toast(f"✅ ₹{amt_val:,} recorded."); return True
    except Exception as e:
        st.toast(f"❌ {e}"); return False

def delete_payment(pid):
    try:
        c = get_conn().cursor()
        mid = c.execute("SELECT member_id FROM payments WHERE id=?", (pid,)).fetchone()[0]
        c.execute("DELETE FROM payments WHERE id=?", (pid,))
        total = c.execute("SELECT COALESCE(SUM(amount),0) FROM payments WHERE member_id=?", (mid,)).fetchone()[0]
        c.execute("UPDATE members SET has_paid=? WHERE id=?", (1 if total>=get_amount() else 0, mid))
        get_conn().commit(); get_conn().close()
        st.toast("✅ Payment deleted.")
    except Exception as e:
        st.toast(f"❌ {e}")

def mass_mark_paid():
    amt = get_amount(); today = str(date.today())
    members = get_members(); count = 0
    try:
        c = get_conn().cursor()
        for m in members:
            existing = c.execute("SELECT id FROM payments WHERE member_id=? AND payment_date=? AND amount=?",
                                 (m['id'], today, amt)).fetchone()
            if not existing:
                c.execute("INSERT INTO payments (member_id, payment_date, amount) VALUES (?,?,?)",
                          (m['id'], today, amt))
                c.execute("UPDATE members SET has_paid=1 WHERE id=?", (m['id'],))
                count += 1
        get_conn().commit(); get_conn().close()
        st.toast(f"✅ Marked {count} members as paid (₹{amt:,} each).")
    except Exception as e:
        st.toast(f"❌ {e}")

def get_member_detail(mid):
    c = get_conn().cursor()
    m = c.execute("SELECT * FROM members WHERE id=?", (mid,)).fetchone()
    p = c.execute("SELECT * FROM payments WHERE member_id=? ORDER BY payment_date DESC", (mid,)).fetchall()
    get_conn().close()
    return {'member': dict(m) if m else None, 'payments': [dict(x) for x in p]}

def draw_winners(ids):
    if len(ids) < 2: return None, None
    w = random.sample(ids, 2); return w[0], w[1]

def get_eligible_for_rotation():
    paid = get_paid_members(); paid_ids = [m['id'] for m in paid]
    if not paid_ids: return []
    c = get_conn().cursor()
    won_ids = [r['member_id'] for r in c.execute("SELECT member_id FROM lottery_wins").fetchall()]
    get_conn().close()
    eligible = [mid for mid in paid_ids if mid not in won_ids]
    if not eligible and paid_ids:
        c = get_conn().cursor(); c.execute("DELETE FROM lottery_wins"); get_conn().commit(); get_conn().close()
        eligible = paid_ids[:]
    return eligible

def record_win(mid):
    try:
        c = get_conn().cursor()
        c.execute("INSERT INTO lottery_wins (member_id, win_date) VALUES (?, ?)", (mid, str(date.today())))
        get_conn().commit(); get_conn().close()
        return True
    except Exception as e:
        st.toast(f"❌ {e}"); return False

def clear_all_wins():
    try:
        c = get_conn().cursor(); c.execute("DELETE FROM lottery_wins"); get_conn().commit(); get_conn().close()
        st.toast("✅ All win records cleared.")
    except Exception as e:
        st.toast(f"❌ {e}")

def get_member_name(mid):
    c = get_conn().cursor(); r = c.execute("SELECT name FROM members WHERE id=?", (mid,)).fetchone(); get_conn().close()
    return r['name'] if r else "Unknown"

def log_session(name, d, w1, w2):
    try:
        c = get_conn().cursor()
        c.execute("INSERT INTO sessions (session_name,date,winner1_id,winner2_id,total_amount) VALUES (?,?,?,?,?)",
                  (name, str(d), w1, w2, len(get_members())*get_amount()))
        get_conn().commit(); get_conn().close()
        st.toast("✅ Session logged.")
    except Exception as e:
        st.toast(f"❌ {e}")

def get_sessions():
    c = get_conn().cursor(); rows = c.execute("SELECT * FROM sessions ORDER BY id DESC").fetchall(); get_conn().close()
    return [dict(r) for r in rows]

def delete_member(mid):
    try:
        c = get_conn().cursor()
        c.execute("DELETE FROM payments WHERE member_id=?", (mid,))
        c.execute("DELETE FROM lottery_wins WHERE member_id=?", (mid,))
        c.execute("DELETE FROM members WHERE id=?", (mid,)); get_conn().commit(); get_conn().close()
        st.toast("✅ Member deleted.")
    except Exception as e:
        st.toast(f"❌ {e}")

def edit_member_name(mid, new_name):
    if not new_name or not new_name.strip():
        st.toast("❌ Name cannot be empty."); return False
    try:
        c = get_conn().cursor()
        c.execute("UPDATE members SET name=? WHERE id=?", (new_name.strip(), mid))
        get_conn().commit(); get_conn().close()
        st.toast(f"✅ Renamed to '{new_name.strip()}'."); return True
    except sqlite3.IntegrityError:
        st.toast("❌ Name already exists."); return False
    except Exception as e:
        st.toast(f"❌ {e}"); return False

def reset_all_payments():
    try:
        c = get_conn().cursor(); c.execute("DELETE FROM payments"); c.execute("UPDATE members SET has_paid=0")
        get_conn().commit(); get_conn().close(); st.toast("✅ All payments reset.")
    except Exception as e:
        st.toast(f"❌ {e}")

def export_payments_csv():
    c = get_conn().cursor()
    rows = c.execute("SELECT p.id, m.name, p.payment_date, p.amount FROM payments p JOIN members m ON p.member_id=m.id ORDER BY p.payment_date DESC").fetchall()
    get_conn().close()
    lines = ["Payment ID,Member Name,Date,Amount"]
    for r in rows:
        lines.append(f"{r['id']},{r['name']},{r['payment_date']},₹{r['amount']:,}")
    return "\n".join(lines).encode("utf-8")

def export_sessions_csv():
    c = get_conn().cursor(); rows = c.execute("SELECT * FROM sessions ORDER BY date DESC").fetchall(); get_conn().close()
    lines = ["Session Name,Date,Winner 1,Winner 2,Prize Pool"]
    for r in rows:
        lines.append(f"{r['session_name']},{r['date']},{get_member_name(r['winner1_id']) if r['winner1_id'] else 'N/A'},{get_member_name(r['winner2_id']) if r['winner2_id'] else 'N/A'},₹{r['total_amount']:,}")
    return "\n".join(lines).encode("utf-8")

st.markdown("""
<style>
#MainMenu {visibility: hidden;} footer {visibility: hidden;} header {visibility: hidden;}
.stButton > button { min-height: 48px !important; border-radius: 10px !important; font-size: 16px !important; }
div.stButton > button[kind="primary"] {
    background: linear-gradient(135deg, #6366f1 0%, #4f46e5 100%) !important;
    border: none !important; border-radius: 10px !important; padding: 0.75rem 1.5rem !important;
    font-weight: 600 !important; font-size: 16px !important; color: white !important;
    width: 100% !important; min-height: 52px !important;
}
.card-grid { display: grid; grid-template-columns: 1fr; gap: 1rem; margin-bottom: 1rem; }
@media (min-width: 640px) {
    .card-grid-2 { grid-template-columns: 1fr 1fr; }
    .card-grid-4 { grid-template-columns: 1fr 1fr 1fr 1fr; }
}
.main-card { background: var(--secondary-background-color); border: 1px solid var(--border-color);
    border-radius: 14px; padding: 1rem; box-shadow: 0 1px 3px rgba(0,0,0,0.08); }
.stat-card { background: var(--secondary-background-color); border: 1px solid var(--border-color);
    border-radius: 12px; padding: 0.85rem; text-align: center; box-shadow: 0 1px 3px rgba(0,0,0,0.06); }
.stat-value { font-size: 1.5rem; font-weight: 700; color: var(--text-color); display: block; }
.stat-label { font-size: 0.75rem; color: var(--secondary-text-color); margin-top: 0.15rem; display: block; }
.member-card { background: var(--secondary-background-color); border: 1px solid var(--border-color);
    border-radius: 12px; padding: 0.85rem 1rem; margin-bottom: 0.5rem; display: flex;
    justify-content: space-between; align-items: center; box-shadow: 0 1px 3px rgba(0,0,0,0.04);
    min-height: 56px; }
.badge-paid { background: #dcfce7; color: #166534; padding: 0.3rem 0.8rem; border-radius: 999px;
    font-size: 0.8rem; font-weight: 700; white-space: nowrap; }
.badge-unpaid { background: #fee2e2; color: #991b1b; padding: 0.3rem 0.8rem; border-radius: 999px;
    font-size: 0.8rem; font-weight: 700; white-space: nowrap; }
.section-title { font-size: 1rem; font-weight: 700; margin: 1rem 0 0.5rem 0; color: var(--text-color); }
</style>
""", unsafe_allow_html=True)

def page_dashboard():
    st.title("📊 Dashboard")
    members = get_members(); paid = get_paid_members(); amt = get_amount()
    st.markdown('<div class="card-grid card-grid-4">', unsafe_allow_html=True)
    for val, lab in [(len(members),"Members"),(len(paid),"Paid"),(len(members)-len(paid),"Unpaid"),(f"₹{len(members)*amt:,}","Pool")]:
        st.markdown(f'<div class="stat-card"><div class="stat-value">{val}</div><div class="stat-label">{lab}</div></div>', unsafe_allow_html=True)
    st.markdown('</div>', unsafe_allow_html=True)
    st.markdown("---")
    if not members:
        st.info("Roster is empty. Add members first.")
        return
    q = st.text_input("🔍 Search members", placeholder="Type a name...", key="dash_search")
    f = st.selectbox("Filter", ["All", "Paid", "Unpaid"], key="dash_filter")
    st.markdown('<div class="section-title">👥 Members</div>', unsafe_allow_html=True)
    st.markdown('<div class="card-grid card-grid-2">', unsafe_allow_html=True)
    for m in members:
        det = get_member_detail(m['id']); total = sum(p['amount'] for p in det['payments'])
        ispaid = total >= amt
        if not q or q.lower() in m['name'].lower():
            if f=="Paid" and not ispaid: continue
            if f=="Unpaid" and ispaid: continue
            badge = '<span class="badge-paid">✅ Paid</span>' if ispaid else '<span class="badge-unpaid">❌ Unpaid</span>'
            st.markdown(f'<div class="member-card"><div style="flex:1;"><strong>#{m["id"]} {m["name"]}</strong><br><small>₹{total:,} / ₹{amt:,}</small></div><div style="height:56px;display:flex;align-items:center;justify-content:flex-end;">{badge}</div></div>', unsafe_allow_html=True)
    st.markdown('</div>', unsafe_allow_html=True)
    csv = pd.DataFrame([{'ID':m['id'],'Name':m['name']} for m in members]).to_csv(index=False).encode()
    st.download_button("⬇️ Export Roster", csv, "lottery_roster.csv", "text/csv", key="dash_export", use_container_width=True)

def page_member_mgmt():
    st.title("➕ Member Management")
    st.markdown('<div class="card-grid card-grid-2">', unsafe_allow_html=True)
    st.markdown('<div class="main-card">', unsafe_allow_html=True)
    st.markdown("**Add Manually**")
    nm = st.text_input("Teacher's Name", placeholder="e.g. Anita Sharma", key="mg_name")
    if st.button("Add Member", key="mg_add", type="primary", use_container_width=True):
        add_member(nm); st.rerun()
    st.markdown('</div>', unsafe_allow_html=True)
    st.markdown('<div class="main-card">', unsafe_allow_html=True)
    st.markdown("**Import from CSV**")
    f = st.file_uploader("Upload CSV", type=["csv"], key="mg_csv")
    st.caption("File must have a column named `name`")
    if st.button("Import Members", key="mg_import", type="primary", use_container_width=True):
        import_csv(f); st.rerun()
    st.markdown('</div>', unsafe_allow_html=True)
    st.markdown('</div>', unsafe_allow_html=True)
    st.markdown("---")
    st.markdown('<div class="main-card">', unsafe_allow_html=True)
    st.markdown("**💰 Mass Payment Assignment**")
    st.caption("Mark all members as paid at once.")
    if st.button("✅ Mark ALL Members as Paid", key="mg_mass_pay", type="primary", use_container_width=True):
        mass_mark_paid(); st.rerun()
    st.markdown('</div>', unsafe_allow_html=True)
    st.markdown("---")
    st.markdown('<div class="section-title">📋 Current Roster</div>', unsafe_allow_html=True)
    members = get_members()
    if not members: st.info("No members yet.")
    else:
        st.dataframe(pd.DataFrame([{'ID':m['id'],'Name':m['name']} for m in members]), width='stretch', hide_index=True)

def page_member_detail():
    st.title("👤 Member Details")
    members = get_members()
    if not members: st.info("No members found."); return
    opts = {m['name']: m['id'] for m in members}
    sel = st.selectbox("Select a teacher", list(opts.keys()), key="det_select")
    mid = opts[sel]; det = get_member_detail(mid); m = det['member']; pays = det['payments']
    amt = get_amount(); total = sum(p['amount'] for p in pays); ispaid = total >= amt
    st.markdown('<div class="main-card">', unsafe_allow_html=True)
    st.markdown(f"**#{m['id']} {m['name']}**")
    st.metric("Status", "✅ Paid" if ispaid else "❌ Unpaid")
    st.metric("Total Paid", f"₹{total:,}")
    st.metric("Remaining", f"₹{max(0, amt-total):,}")
    st.markdown('</div>', unsafe_allow_html=True)
    st.markdown("---")
    st.markdown('<div class="section-title">💳 Payment History</div>', unsafe_allow_html=True)
    if pays:
        rows = [{'Date': p['payment_date'], 'Amount': f"₹{p['amount']:,}", '_id': p['id']} for p in pays]
        st.dataframe(pd.DataFrame(rows).drop(columns=['_id']), width='stretch', hide_index=True, height=min(250, 40*len(pays)+40))
        st.markdown("---")
        st.markdown('<div class="section-title">🗑️ Remove a Payment</div>', unsafe_allow_html=True)
        pid = st.selectbox("Select payment to delete", [str(p['id']) for p in pays], key="det_del")
        if st.button("Delete Selected Payment", key="det_del_btn", type="secondary", use_container_width=True):
            delete_payment(int(pid)); st.rerun()
    else: st.info("No payments recorded yet.")
    st.markdown("---")
    st.markdown('<div class="section-title">✍️ Record New Payment</div>', unsafe_allow_html=True)
    with st.form("det_form", border=True):
        pa = st.number_input("Amount (₹)", min_value=1.0, step=100.0, value=float(amt), key="det_amt")
        pd_ = st.date_input("Date", value=date.today(), key="det_date")
        if st.form_submit_button("✅ Record Payment", type="primary", use_container_width=True):
            record_payment(mid, pa, str(pd_)); st.rerun()

def page_lottery():
    st.title("✨ Conduct Lottery")
    paid = get_paid_members(); ids = [m['id'] for m in paid]; amt = get_amount()
    if len(ids) < 2:
        st.warning(f"Need at least 2 paid members. Currently {len(ids)} paid.")
        if st.button("💰 Mark All Paid", key="lot_mass", use_container_width=True):
            mass_mark_paid(); st.rerun()
        return
    st.success(f"✅ {len(ids)} paid members eligible.")
    st.markdown('<div class="section-title">1️⃣ Session Details</div>', unsafe_allow_html=True)
    sname = st.text_input("Session name", value="New BC Session", key="lot_name")
    sdate = st.date_input("Draw date", value=date.today(), key="lot_date")
    st.markdown('<div class="section-title">2️⃣ Draw Winners</div>', unsafe_allow_html=True)
    if st.button("🎲 Draw 2 Winners", key="lot_draw", type="primary", use_container_width=True):
        w1, w2 = draw_winners(ids)
        if w1 and w2:
            st.session_state['lot_w'] = (w1, w2, get_member_name(w1), get_member_name(w2)); st.rerun()
    if 'lot_w' in st.session_state:
        w1, w2, n1, n2 = st.session_state['lot_w']
        st.markdown(f'<div class="main-card" style="text-align:center; padding:1.5rem;"><h3 style="margin-top:0;">🎉 Winners Drawn!</h3><div style="font-size:1.25rem; margin:0.75rem 0;"><b>🎯 Winner 1:</b> {n1} &nbsp;|&nbsp; <b>🎯 Winner 2:</b> {n2}</div></div>', unsafe_allow_html=True)
        st.markdown('<div class="section-title">3️⃣ Log Session</div>', unsafe_allow_html=True)
        if st.button("✅ Save This Session", key="lot_log", type="primary", use_container_width=True):
            log_session(sname, sdate, w1, w2); del st.session_state['lot_w']; st.rerun()

def page_rotation_lottery():
    st.title("🎲 Fair Rotation Lottery")
    st.markdown("Draw 2 random winners. Winners don't repeat until everyone has won.")
    eligible = get_eligible_for_rotation()
    if len(eligible) < 2:
        st.warning("Need at least 2 paid eligible members.")
        if st.button("💰 Mark All Paid", key="rot_mass", use_container_width=True):
            mass_mark_paid(); st.rerun()
        return
    c = get_conn().cursor()
    won_rows = c.execute("SELECT m.name, lw.win_date FROM lottery_wins lw JOIN members m ON lw.member_id=m.id ORDER BY lw.win_date DESC").fetchall()
    get_conn().close()
    if won_rows:
        st.markdown('<div class="section-title">🏆 Already Won This Cycle</div>', unsafe_allow_html=True)
        for w in won_rows: st.markdown(f"• {w['name']} — {w['win_date']}")
        st.markdown("---")
    st.info(f"{len(eligible)} eligible: {', '.join(get_member_name(mid) for mid in eligible)}")
    sname = st.text_input("Session name", value="Rotation Draw", key="rot_name")
    sdate = st.date_input("Draw date", value=date.today(), key="rot_date")
    if st.button("🎲 Draw 2 Winners", key="rot_draw", type="primary", use_container_width=True):
        w1, w2 = draw_winners(eligible)
        if w1 and w2:
            record_win(w1); record_win(w2); st.session_state['rot_w'] = (w1, w2, get_member_name(w1), get_member_name(w2)); st.rerun()
    if 'rot_w' in st.session_state:
        w1, w2, n1, n2 = st.session_state['rot_w']
        st.markdown(f'<div class="main-card" style="text-align:center; padding:1.5rem;"><h3 style="margin-top:0;">🎉 Winners Drawn!</h3><div style="font-size:1.25rem; margin:0.75rem 0;"><b>🎯 Winner 1:</b> {n1} &nbsp;|&nbsp; <b>🎯 Winner 2:</b> {n2}</div></div>', unsafe_allow_html=True)
        if st.button("✅ Clear & Draw Again", key="rot_clear", type="secondary", use_container_width=True):
            del st.session_state['rot_w']; st.rerun()

def page_sessions():
    st.title("📜 Past Sessions")
    rows = get_sessions()
    if not rows: st.info("No sessions logged yet."); return
    data = []
    for s in rows:
        data.append({'Session': s['session_name'], 'Date': s['date'], 'Winner 1': get_member_name(s['winner1_id']) if s['winner1_id'] else "N/A", 'Winner 2': get_member_name(s['winner2_id']) if s['winner2_id'] else "N/A", 'Prize Pool': f"₹{s['total_amount']:,}"})
    st.dataframe(pd.DataFrame(data), width='stretch', hide_index=True)

def page_settings():
    st.title("⚙️ Settings")
    st.markdown('<div class="main-card">', unsafe_allow_html=True)
    st.markdown("**Contribution Amount**")
    cur = get_amount(); val = st.number_input("Amount each teacher contributes (₹)", min_value=1, value=cur, step=100, key="st_amt")
    if st.button("💾 Save Amount", key="st_save", type="primary", use_container_width=True):
        set_amount(val); st.success(f"Contribution set to ₹{val:,}"); st.rerun()
    st.caption("This amount is used to determine who is eligible to win.")
    st.markdown('</div>', unsafe_allow_html=True)

def page_utilities():
    st.title("🛠️ Utilities")
    st.markdown('<div class="section-title">📤 Export Data</div>', unsafe_allow_html=True)
    st.download_button("⬇️ Export Payments (CSV)", export_payments_csv(), "payments.csv", "text/csv", key="exp_pay", use_container_width=True)
    st.download_button("⬇️ Export Sessions (CSV)", export_sessions_csv(), "sessions.csv", "text/csv", key="exp_ses", use_container_width=True)
    st.markdown("---")
    st.markdown('<div class="section-title">🗑️ Delete Member</div>', unsafe_allow_html=True)
    members = get_members()
    if members:
        opts = {m['name']: m['id'] for m in members}
        sel = st.selectbox("Select member to delete", list(opts.keys()), key="util_del")
        if st.button("🗑️ Delete Selected Member", key="util_del_btn", type="secondary", use_container_width=True):
            delete_member(opts[sel]); st.rerun()
    else: st.info("No members.")
    st.markdown("---")
    st.markdown('<div class="section-title">✏️ Edit Member Name</div>', unsafe_allow_html=True)
    if members:
        opts = {m['name']: m['id'] for m in members}
        sel = st.selectbox("Select member to rename", list(opts.keys()), key="util_edit")
        new_name = st.text_input("New name", key="util_edit_name")
        if st.button("✏️ Rename Member", key="util_edit_btn", use_container_width=True):
            edit_member_name(opts[sel], new_name); st.rerun()
    else: st.info("No members.")
    st.markdown("---")
    st.markdown('<div class="section-title">🔄 Reset All Payments</div>', unsafe_allow_html=True)
    st.warning("This will clear all payment records.")
    if st.button("🔄 Reset All Payments", key="util_reset", type="secondary", use_container_width=True):
        reset_all_payments(); st.rerun()
    st.markdown("---")
    st.markdown('<div class="section-title">🏆 Clear All Win Records</div>', unsafe_allow_html=True)
    st.warning("This will reset the fair rotation lottery.")
    if st.button("🏆 Clear All Wins", key="util_clear", type="secondary", use_container_width=True):
        clear_all_wins(); st.rerun()
    st.markdown("---")
    st.markdown('<div class="section-title">💾 Backup / Restore Database</div>', unsafe_allow_html=True)
    try:
        with open(DB_NAME, "rb") as f: st.download_button("⬇️ Download Database Backup", f.read(), "lottery_data.db", "application/octet-stream", key="util_backup", use_container_width=True)
    except: st.info("No database file yet.")
    rf = st.file_uploader("Upload database to restore", type=["db"], key="util_restore")
    if st.button("📥 Restore Database", key="util_restore_btn", type="secondary", use_container_width=True):
        if rf is not None:
            import shutil; shutil.copy(rf, DB_NAME); st.toast("✅ Restored. Refresh page."); st.rerun()
        else: st.toast("❌ No file selected.")

if __name__ == '__main__':
    init_db()
    with st.sidebar:
        st.markdown("### 🎟️ BC Lottery")
        st.caption("Teachers Pool")
        st.markdown("---")
        pages = {
            "📊 Dashboard": page_dashboard,
            "➕ Members": page_member_mgmt,
            "👤 Member Details": page_member_detail,
            "✨ Conduct Lottery": page_lottery,
            "🎲 Fair Rotation Lottery": page_rotation_lottery,
            "📜 Past Sessions": page_sessions,
            "⚙️ Settings": page_settings,
            "🛠️ Utilities": page_utilities,
        }
        choice = st.selectbox("Go to", list(pages.keys()), key="sidebar_nav")
        st.markdown("---")
        st.caption("Data stored locally in SQLite.")
    pages[choice]()
