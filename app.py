def page_login():
    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        st.markdown('<div class="login-card">', unsafe_allow_html=True)
        st.markdown("## 🎟️ BC Lottery Manager")
        st.markdown("Sign in to access your lottery pool.")
        username = st.text_input("Username", key="login_username", placeholder="Enter your username")
        password = st.text_input("Password", type="password", key="login_password", placeholder="Enter your password")
        if st.button("Login", key="login_btn", type="primary", use_container_width=True):
            if login_user(username, password):
                st.success("Login successful!")
                st.rerun()
            else:
                st.error("Invalid username or password.")
        st.markdown('</div>', unsafe_allow_html=True)
        st.markdown('<div style="text-align:center; margin-top:1rem; color:#666; font-size:14px;">Default: <strong>admin</strong> / <strong>admin123</strong></div>', unsafe_allow_html=True)

def page_dashboard():
    require_auth()
    st.markdown("### 📊 Dashboard")
    st.markdown("Institute Teachers Lottery Pool")

    members = get_members()
    paid = get_paid_members()
    amt = get_contribution_amount()

    st.markdown('<div class="section-header">Overview</div>', unsafe_allow_html=True)
    c1, c2, c3, c4 = st.columns(4)
    for col, val, lab in [(c1,len(members),"Members"),(c2,len(paid),"Paid"),(c3,len(members)-len(paid),"Unpaid"),(c4,f"₹{len(members)*amt:,}","Pool")]:
        with col:
            st.markdown(f'<div class="stat-card"><div class="stat-value">{val}</div><div class="stat-label">{lab}</div></div>', unsafe_allow_html=True)

    st.markdown('<div class="section-header">Quick Actions</div>', unsafe_allow_html=True)
    qa1, qa2, qa3, qa4 = st.columns(4)
    with qa1:
        if st.button("Add Member", key="dash_q1", use_container_width=True):
            st.session_state['nav'] = "Members"; st.rerun()
    with qa2:
        if st.button("Mark All Paid", key="dash_q2", use_container_width=True):
            mass_mark_paid(); st.rerun()
    with qa3:
        if st.button("Draw Winners", key="dash_q3", use_container_width=True):
            st.session_state['nav'] = "Conduct Lottery"; st.rerun()
    with qa4:
        if st.button("Utilities", key="dash_q4", use_container_width=True):
            st.session_state['nav'] = "Utilities"; st.rerun()

    st.markdown("---")
    if not members:
        st.info("Roster is empty. Add members manually or import from CSV.")
        return
    q = st.text_input("Search members", placeholder="Type a name...", key="dash_search")
    f = st.selectbox("Filter by status", ["All", "Paid", "Unpaid"], key="dash_filter")
    st.markdown('<div class="section-header">Member Roster</div>', unsafe_allow_html=True)
    st.markdown('<div class="card-grid card-grid-2">', unsafe_allow_html=True)
    for m in members:
        det = get_member_details(m['id'])
        total = sum(p['amount'] for p in det['payments'])
        ispaid = total >= get_contribution_amount()
        if not q or q.lower() in m['name'].lower():
            if f=="Paid" and not ispaid: continue
            if f=="Unpaid" and ispaid: continue
            badge = '<span class="badge-paid">Paid</span>' if ispaid else '<span class="badge-unpaid">Unpaid</span>'
            st.markdown(f'<div class="member-card"><div class="member-info"><strong>#{m["id"]} {m["name"]}</strong><br><small>₹{total:,} / ₹{get_contribution_amount():,}</small></div>{badge}</div>', unsafe_allow_html=True)
    st.markdown('</div>', unsafe_allow_html=True)
    csv = pd.DataFrame([{'ID':m['id'],'Name':m['name']} for m in members]).to_csv(index=False).encode()
    st.download_button("Export Roster (CSV)", csv, "lottery_roster.csv", "text/csv", key="dash_export", use_container_width=True)

def page_member_mgmt():
    require_auth()
    st.markdown("### ➕ Member Management")
    st.markdown("Add teachers to the lottery roster.")

    col1, col2 = st.columns(2)
    with col1:
        st.markdown('<div class="card">', unsafe_allow_html=True)
        st.markdown("**Add Manually**")
        nm = st.text_input("Teacher's Name", placeholder="e.g. Anita Sharma", key="mg_name")
        if st.button("Add Member", key="mg_add", type="primary", use_container_width=True):
            add_member(nm); st.rerun()
        st.markdown('</div>', unsafe_allow_html=True)
    with col2:
        st.markdown('<div class="card">', unsafe_allow_html=True)
        st.markdown("**Import from CSV**")
        f = st.file_uploader("Upload CSV", type=["csv"], key="mg_csv")
        st.caption("File must have a column named `name`")
        if st.button("Import Members", key="mg_import", type="primary", use_container_width=True):
            import_csv(f); st.rerun()
        st.markdown('</div>', unsafe_allow_html=True)

    st.markdown("---")
    st.markdown('<div class="card">', unsafe_allow_html=True)
    st.markdown("**💰 Mass Payment Assignment**")
    st.caption("Mark all members as paid at once.")
    if st.button("Mark ALL Members as Paid", key="mg_mass_pay", type="primary", use_container_width=True):
        mass_mark_paid(); st.rerun()
    st.markdown('</div>', unsafe_allow_html=True)
    st.markdown("---")
    st.markdown('<div class="section-header">Current Roster</div>', unsafe_allow_html=True)
    members = get_members()
    if not members:
        st.info("No members yet.")
    else:
        st.dataframe(pd.DataFrame([{'ID':m['id'],'Name':m['name']} for m in members]), width='stretch', hide_index=True)

def page_member_detail():
    require_auth()
    st.markdown("### 👤 Member Details")
    st.markdown("View payment history and record payments.")

    members = get_members()
    if not members: st.info("No members found."); return
    opts = {m['name']: m['id'] for m in members}
    sel = st.selectbox("Select a teacher", list(opts.keys()), key="det_select")
    mid = opts[sel]; det = get_member_details(mid); m = det['member']; pays = det['payments']
    amt = get_contribution_amount(); total = sum(p['amount'] for p in pays); ispaid = total >= amt
    st.markdown('<div class="card">', unsafe_allow_html=True)
    st.markdown(f"**#{m['id']} {m['name']}**")
    c1, c2, c3 = st.columns(3)
    with c1:
        st.metric("Status", "Paid" if ispaid else "Unpaid")
    with c2:
        st.metric("Total Paid", f"₹{total:,}")
    with c3:
        st.metric("Remaining", f"₹{max(0, amt-total):,}")
    st.markdown('</div>', unsafe_allow_html=True)
    st.markdown("---")
    st.markdown('<div class="section-header">Payment History</div>', unsafe_allow_html=True)
    if pays:
        rows = [{'Date': p['payment_date'], 'Amount': f"₹{p['amount']:,}", '_id': p['id']} for p in pays]
        st.dataframe(pd.DataFrame(rows).drop(columns=['_id']), width='stretch', hide_index=True, height=min(250, 40*len(pays)+40))
        st.markdown("---")
        st.markdown('<div class="section-header">Remove a Payment</div>', unsafe_allow_html=True)
        pid = st.selectbox("Select payment to delete", [str(p['id']) for p in pays], key="det_del")
        if st.button("Delete Selected Payment", key="det_del_btn", type="secondary", use_container_width=True):
            delete_payment(int(pid)); st.rerun()
    else: st.info("No payments recorded yet.")
    st.markdown("---")
    st.markdown('<div class="section-header">Record New Payment</div>', unsafe_allow_html=True)
    with st.form("det_form", border=True):
        pa = st.number_input("Amount (₹)", min_value=1.0, step=100.0, value=float(get_contribution_amount()), key="det_amt")
        pd_ = st.date_input("Date", value=date.today(), key="det_date")
        if st.form_submit_button("Record Payment", type="primary", use_container_width=True):
            record_payment(mid, pa, str(pd_)); st.rerun()

def page_lottery():
    require_auth()
    st.markdown("### ✨ Conduct Lottery")
    st.markdown("Draw 2 random winners from all members.")

    members = get_members()
    all_ids = [m['id'] for m in members]
    if len(all_ids) < 2:
        st.warning(f"Need at least 2 members. Currently {len(all_ids)} members.")
        return
    st.success(f"✅ {len(all_ids)} members eligible for draw.")
    st.markdown('<div class="section-header">Session Details</div>', unsafe_allow_html=True)
    sname = st.text_input("Session name", value="New BC Session", key="lot_name")
    sdate = st.date_input("Draw date", value=date.today(), key="lot_date")
    st.markdown('<div class="section-header">Draw Winners</div>', unsafe_allow_html=True)
    if st.button("Draw 2 Winners", key="lot_draw", type="primary", use_container_width=True):
        w1, w2 = draw_winners(all_ids)
        if w1 and w2:
            st.session_state['lot_w'] = (w1, w2, get_member_name(w1), get_member_name(w2)); st.rerun()
    if 'lot_w' in st.session_state:
        w1, w2, n1, n2 = st.session_state['lot_w']
        st.markdown(f'<div class="main-card" style="text-align:center; padding:1.5rem;"><h3 style="margin-top:0;">Winners Drawn!</h3><div style="font-size:1.25rem; margin:0.75rem 0;"><b>Winner 1:</b> {n1} &nbsp;|&nbsp; <b>Winner 2:</b> {n2}</div></div>', unsafe_allow_html=True)
        st.markdown('<div class="section-header">Log Session</div>', unsafe_allow_html=True)
        if st.button("Save This Session", key="lot_log", type="primary", use_container_width=True):
            log_session(sname, sdate, w1, w2); del st.session_state['lot_w']; st.rerun()

def page_rotation_lottery():
    require_auth()
    st.markdown("### 🎲 Fair Rotation Lottery")
    st.markdown("Draw 2 random winners from all members. Winners don't repeat until everyone has won.")

    members = get_members()
    all_ids = [m['id'] for m in members]
    if len(all_ids) < 2:
        st.warning(f"Need at least 2 members. Currently {len(all_ids)} members.")
        return
    eligible = get_eligible_for_rotation(all_ids)
    if not eligible:
        eligible = all_ids[:]
    conn = get_conn()
    cursor = conn.cursor()
    won_rows = cursor.execute("SELECT m.name, lw.win_date FROM lottery_wins lw JOIN members m ON lw.member_id = m.id ORDER BY lw.win_date DESC").fetchall()
    conn.close()
    if won_rows:
        st.markdown('<div class="section-header">Already Won This Cycle</div>', unsafe_allow_html=True)
        for w in won_rows: st.markdown(f"• {w['name']} — {w['win_date']}")
        st.markdown("---")
    st.info(f"{len(eligible)} eligible: {', '.join(get_member_name(mid) for mid in eligible)}")
    sname = st.text_input("Session name", value="Rotation Draw", key="rot_name")
    sdate = st.date_input("Draw date", value=date.today(), key="rot_date")
    if st.button("Draw 2 Winners", key="rot_draw", type="primary", use_container_width=True):
        w1, w2 = draw_winners(eligible if len(eligible) >= 2 else all_ids)
        if w1 and w2:
            record_win(w1); record_win(w2); st.session_state['rot_w'] = (w1, w2, get_member_name(w1), get_member_name(w2)); st.rerun()
    if 'rot_w' in st.session_state:
        w1, w2, n1, n2 = st.session_state['rot_w']
        st.markdown(f'<div class="main-card" style="text-align:center; padding:1.5rem;"><h3 style="margin-top:0;">Winners Drawn!</h3><div style="font-size:1.25rem; margin:0.75rem 0;"><b>Winner 1:</b> {n1} &nbsp;|&nbsp; <b>Winner 2:</b> {n2}</div></div>', unsafe_allow_html=True)
        if st.button("Clear & Draw Again", key="rot_clear", type="secondary", use_container_width=True):
            del st.session_state['rot_w']; st.rerun()

def page_sessions():
    require_auth()
    st.markdown("### 📜 Past Sessions")
    st.markdown("View all logged lottery draws.")

    rows = get_sessions()
    if not rows: st.info("No sessions logged yet."); return
    data = []
    for s in rows:
        data.append({'Session': s['session_name'], 'Date': s['date'], 'Winner 1': get_member_name(s['winner1_id']) if s['winner1_id'] else "N/A", 'Winner 2': get_member_name(s['winner2_id']) if s['winner2_id'] else "N/A", 'Prize Pool': f"₹{s['total_amount']:,}"})
    st.dataframe(pd.DataFrame(data), width='stretch', hide_index=True)

def page_settings():
    require_auth()
    st.markdown("### ⚙️ Settings")
    st.markdown("Configure lottery rules.")

    st.markdown('<div class="card">', unsafe_allow_html=True)
    st.markdown("**Contribution Amount**")
    cur = get_contribution_amount()
    val = st.number_input("Amount each teacher contributes (₹)", min_value=1, value=cur, step=100, key="st_amt")
    if st.button("Save Amount", key="st_save", type="primary", use_container_width=True):
        set_contribution_amount(val); st.success(f"Contribution set to ₹{val:,}"); st.rerun()
    st.caption("This amount is used to determine who is eligible to win.")
    st.markdown('</div>', unsafe_allow_html=True)

def page_utilities():
    require_auth()
    st.markdown("### 🛠️ Utilities")
    st.markdown("Advanced tools for managing your lottery data.")

    st.markdown('<div class="section-header">Export Data</div>', unsafe_allow_html=True)
    st.download_button("Export Payments (CSV)", export_payments_csv(), "payments.csv", "text/csv", key="exp_pay", use_container_width=True)
    st.download_button("Export Sessions (CSV)", export_sessions_csv(), "sessions.csv", "text/csv", key="exp_ses", use_container_width=True)
    st.markdown("---")
    st.markdown('<div class="section-header">Delete Member</div>', unsafe_allow_html=True)
    members = get_members()
    if members:
        opts = {m['name']: m['id'] for m in members}
        sel = st.selectbox("Select member to delete", list(opts.keys()), key="util_del")
        if st.button("Delete Selected Member", key="util_del_btn", type="secondary", use_container_width=True):
            delete_member(opts[sel]); st.rerun()
    else: st.info("No members.")
    st.markdown("---")
    st.markdown('<div class="section-header">Edit Member Name</div>', unsafe_allow_html=True)
    if members:
        opts = {m['name']: m['id'] for m in members}
        sel = st.selectbox("Select member to rename", list(opts.keys()), key="util_edit")
        new_name = st.text_input("New name", key="util_edit_name")
        if st.button("Rename Member", key="util_edit_btn", use_container_width=True):
            edit_member_name(opts[sel], new_name); st.rerun()
    else: st.info("No members.")
    st.markdown("---")
    st.markdown('<div class="section-header">Reset All Payments</div>', unsafe_allow_html=True)
    st.warning("This will clear all payment records.")
    if st.button("Reset All Payments", key="util_reset", type="secondary", use_container_width=True):
        reset_all_payments(); st.rerun()
    st.markdown("---")
    st.markdown('<div class="section-header">Clear All Win Records</div>', unsafe_allow_html=True)
    st.warning("This will reset the fair rotation lottery.")
    if st.button("Clear All Wins", key="util_clear", type="secondary", use_container_width=True):
        clear_all_wins(); st.rerun()
    st.markdown("---")
    st.markdown('<div class="section-header">Backup / Restore Database</div>', unsafe_allow_html=True)
    try:
        with open(DB_NAME, "rb") as f: st.download_button("Download Database Backup", f.read(), "lottery_data.db", "application/octet-stream", key="util_backup", use_container_width=True)
    except: st.info("No database file yet.")
    rf = st.file_uploader("Upload database to restore", type=["db"], key="util_restore")
    if st.button("Restore Database", key="util_restore_btn", type="secondary", use_container_width=True):
        if rf is not None:
            import shutil; shutil.copy(rf, DB_NAME); st.toast("Restored. Refresh page."); st.rerun()
        else: st.toast("No file selected.")

def page_admin():
    require_admin()
    st.markdown("### Admin Panel")
    st.markdown("Manage users and system settings.")

    st.markdown('<div class="section-header">User Management</div>', unsafe_allow_html=True)
    users = get_all_users()
    if users:
        st.dataframe(pd.DataFrame(users), width='stretch', hide_index=True)
    else:
        st.info("No users found.")
    st.markdown("---")
    st.markdown('<div class="section-header">Add New User</div>', unsafe_allow_html=True)
    au1, au2, au3 = st.columns(3)
    with au1:
        new_user = st.text_input("Username", key="admin_new_user")
    with au2:
        new_pass = st.text_input("Password", type="password", key="admin_new_pass")
    with au3:
        new_role = st.selectbox("Role", ["teacher", "admin"], key="admin_new_role")
    if st.button("Create User", key="admin_create_user", type="primary", use_container_width=True):
        if create_user(new_user, new_pass, new_role):
            st.success(f"User '{new_user}' created!"); st.rerun()
        else:
            st.error("User already exists.")
    st.markdown("---")
    st.markdown('<div class="section-header">User Actions</div>', unsafe_allow_html=True)
    if users:
        action_user = st.selectbox("Select user", [u['username'] for u in users], key="admin_action_user")
        action_user_id = [u['id'] for u in users if u['username'] == action_user][0]
        aa1, aa2, aa3 = st.columns(3)
        with aa1:
            new_role = st.selectbox("New role", ["teacher", "admin"], key="admin_change_role")
            if st.button("Update Role", key="admin_update_role"):
                update_user_role(action_user_id, new_role); st.success("Role updated!"); st.rerun()
        with aa2:
            is_active = st.selectbox("Status", ["Active", "Inactive"], key="admin_change_status")
            if st.button("Update Status", key="admin_update_status"):
                toggle_user_active(action_user_id, is_active == "Active"); st.success("Status updated!"); st.rerun()
        with aa3:
            if st.button("Delete User", key="admin_delete_user", type="secondary"):
                delete_user(action_user_id); st.success("User deleted!"); st.rerun()

if __name__ == '__main__':
    init_db()

    if not st.session_state.get('authenticated', False):
        page_login()
    else:
        with st.sidebar:
            st.markdown("### 🎟️ BC Lottery")
            st.caption("Teachers Pool")
            st.markdown("---")
            user = st.session_state.get('user', {})
            st.markdown(f"**{user.get('username', 'User')}** ({user.get('role', 'teacher')})")
            st.markdown("---")
            pages = {
                "Dashboard": page_dashboard,
                "Members": page_member_mgmt,
                "Member Details": page_member_detail,
                "Conduct Lottery": page_lottery,
                "Fair Rotation Lottery": page_rotation_lottery,
                "Past Sessions": page_sessions,
                "Settings": page_settings,
                "Utilities": page_utilities,
            }
            if user.get('role') == 'admin':
                pages["Admin Panel"] = page_admin
            choice = st.selectbox("Go to", list(pages.keys()), key="sidebar_nav")
            st.markdown("---")
            if st.button("Logout", key="logout_btn", use_container_width=True):
                logout_user()
            st.caption("Data stored locally in SQLite.")
        pages[choice]()