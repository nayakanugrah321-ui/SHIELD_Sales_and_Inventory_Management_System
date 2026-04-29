import customtkinter as ctk
from tkinter import messagebox, filedialog
from PIL import Image
import os
from database import get_connection

# --- Helper function for Admin Authorization ---
def verify_admin(current_user, parent_win, success_callback):
    """Prompts for admin password before allowing sensitive actions."""
    auth_win = ctk.CTkToplevel(parent_win)
    auth_win.title("SECURITY OVERRIDE")
    auth_win.geometry("300x200")
    auth_win.grab_set()

    ctk.CTkLabel(auth_win, text="ENTER ADMIN ENCRYPTION KEY", font=("Arial", 11, "bold"), text_color="#ff4b2b").pack(pady=(20, 10))
    pwd_entry = ctk.CTkEntry(auth_win, show="*")
    pwd_entry.pack(pady=10)

    def check_auth():
        conn = get_connection()
        cur = conn.cursor()
        cur.execute("SELECT password FROM users WHERE username=?", (current_user,))
        real_pwd = cur.fetchone()[0]
        conn.close()

        if pwd_entry.get() == real_pwd:
            auth_win.destroy()
            if messagebox.askyesno("CONFIRMATION", "Authorization accepted. Proceed with database modification?"):
                success_callback()
        else:
            messagebox.showerror("DENIED", "Invalid Key. Access logged.")
            auth_win.destroy()

    ctk.CTkButton(auth_win, text="AUTHORIZE", command=check_auth, fg_color="#1f538d").pack(pady=10)


def manage_users(current_user):
    win = ctk.CTkToplevel()
    win.title("S.H.I.E.L.D. PERSONNEL ROSTER")
    win.geometry("950x650")
    win.grab_set()

    # Split screen: Left for Roster, Right for Registration
    left_frame = ctk.CTkFrame(win, fg_color="transparent")
    left_frame.pack(side="left", fill="both", expand=True, padx=20, pady=20)

    right_frame = ctk.CTkFrame(win, width=350)
    right_frame.pack(side="right", fill="y", padx=20, pady=20)

    # ==========================================
    # EDIT RECORD WINDOW LOGIC
    # ==========================================
    def open_edit_window(user_data):
        u_id, name, role, staff_id, dob, doj, phone, pos, pwd, photo_path = user_data
        
        edit_win = ctk.CTkToplevel(win)
        edit_win.title(f"EDIT RECORD: {name}")
        edit_win.geometry("350x550")
        edit_win.grab_set()

        ctk.CTkLabel(edit_win, text=f"MODIFY {name.upper()}", font=("Verdana", 14, "bold"), text_color="#00d2ff").pack(pady=(20, 15))

        scroll_frame = ctk.CTkScrollableFrame(edit_win, fg_color="transparent")
        scroll_frame.pack(fill="both", expand=True, padx=10)

        # Pre-fill variables with existing data
        edit_vars = {
            "Name": ctk.StringVar(value=name), 
            "Staff ID": ctk.StringVar(value=staff_id or ""), 
            "D.O.B (YYYY-MM-DD)": ctk.StringVar(value=dob or ""), 
            "Password": ctk.StringVar(value=pwd),
            "Date of Joining": ctk.StringVar(value=doj or ""), 
            "Phone": ctk.StringVar(value=phone or ""),
            "Position": ctk.StringVar(value=pos or "")
        }
        edit_role_var = ctk.StringVar(value=role)
        edit_photo_path_var = ctk.StringVar(value=photo_path or "")

        for label, var in edit_vars.items():
            ctk.CTkLabel(scroll_frame, text=label, font=("Arial", 10, "bold")).pack(anchor="w")
            is_pwd = True if label == "Password" else False
            ctk.CTkEntry(scroll_frame, textvariable=var, show="*" if is_pwd else "").pack(fill="x", pady=(0, 10))

        ctk.CTkLabel(scroll_frame, text="Clearance Level", font=("Arial", 10, "bold")).pack(anchor="w")
        ctk.CTkOptionMenu(scroll_frame, variable=edit_role_var, values=["admin", "staff"], fg_color="#1f538d").pack(fill="x", pady=(0, 10))

        def import_edit_photo():
            path = filedialog.askopenfilename(title="Select Personnel Photo", filetypes=[("Image Files", "*.jpg *.png *.jpeg")])
            if path:
                edit_photo_path_var.set(path)
                edit_photo_btn.configure(text="PHOTO IMPORTED ✔️", fg_color="green")

        btn_text = "UPDATE FACIAL SCAN" if not photo_path else "CHANGE FACIAL SCAN"
        edit_photo_btn = ctk.CTkButton(scroll_frame, text=btn_text, border_width=1, fg_color="transparent", command=import_edit_photo)
        edit_photo_btn.pack(fill="x", pady=(5, 15))

        def save_edits():
            if not edit_vars["Name"].get() or not edit_vars["Password"].get():
                messagebox.showerror("Error", "Name and Password are strictly required.")
                return
            
            def exec_update():
                try:
                    conn = get_connection()
                    cur = conn.cursor()
                    cur.execute(
                        """UPDATE users SET 
                           username=?, staff_id=?, dob=?, password=?, doj=?, phone=?, position=?, role=?, photo_path=?
                           WHERE id=?""",
                        (edit_vars["Name"].get(), edit_vars["Staff ID"].get(), edit_vars["D.O.B (YYYY-MM-DD)"].get(),
                         edit_vars["Password"].get(), edit_vars["Date of Joining"].get(), edit_vars["Phone"].get(),
                         edit_vars["Position"].get(), edit_role_var.get(), edit_photo_path_var.get(), u_id)
                    )
                    conn.commit()
                    conn.close()
                    
                    edit_win.destroy()
                    load_users() # Refresh the roster
                    messagebox.showinfo("Success", "Agent record updated successfully.")
                except Exception as e:
                    messagebox.showerror("Database Error", f"Operation failed: {e}")

            # Trigger Admin authorization before committing changes
            verify_admin(current_user, edit_win, exec_update)

        ctk.CTkButton(
            edit_win, text="CONFIRM MODIFICATIONS", height=40, font=("Arial", 12, "bold"), 
            command=save_edits, fg_color="#bda200", hover_color="#8f7a00"
        ).pack(pady=10, padx=20, fill="x")


    # ==========================================
    # LEFT PANEL: PERSONNEL ROSTER (ACCORDION)
    # ==========================================
    ctk.CTkLabel(left_frame, text="ACTIVE PERSONNEL", font=("Verdana", 18, "bold"), text_color="#00d2ff").pack(anchor="w", pady=(0, 10))
    
    roster_scroll = ctk.CTkScrollableFrame(left_frame, fg_color="#2a2d2e")
    roster_scroll.pack(fill="both", expand=True)

    def load_users():
        # Clear existing roster
        for widget in roster_scroll.winfo_children():
            widget.destroy()

        conn = get_connection()
        cur = conn.cursor()
        cur.execute("SELECT id, username, role, staff_id, dob, doj, phone, position, password, photo_path FROM users")
        users = cur.fetchall()
        conn.close()

        for u in users:
            create_user_card(u)

    def create_user_card(user_data):
        u_id, name, role, staff_id, dob, doj, phone, pos, pwd, photo_path = user_data
        
        card = ctk.CTkFrame(roster_scroll, fg_color="#1e1e1e", corner_radius=10)
        card.pack(fill="x", pady=5, padx=5)

        # --- Summary Row ---
        summary_frame = ctk.CTkFrame(card, fg_color="transparent")
        summary_frame.pack(fill="x", padx=10, pady=10)

        info_text = f"{name.upper()} : {role.upper()}"
        ctk.CTkLabel(summary_frame, text=info_text, font=("Arial", 14, "bold")).pack(side="left")

        # Details Frame (Hidden by default)
        details_frame = ctk.CTkFrame(card, fg_color="transparent")

        # Toggle Logic
        def toggle_details():
            if details_frame.winfo_ismapped():
                details_frame.pack_forget()
                dropdown_btn.configure(text="▼")
            else:
                details_frame.pack(fill="x", padx=10, pady=(0, 10))
                dropdown_btn.configure(text="▲")

        dropdown_btn = ctk.CTkButton(summary_frame, text="▼", width=30, fg_color="transparent", hover_color="#1f538d", command=toggle_details)
        dropdown_btn.pack(side="right")

        # --- Expanded Details ---
        # 1. Photo
        photo_frame = ctk.CTkFrame(details_frame, width=80, height=80)
        photo_frame.pack(side="left", padx=(0, 15))
        
        try:
            if photo_path and os.path.exists(photo_path):
                img = ctk.CTkImage(Image.open(photo_path), size=(80, 80))
            else:
                img = ctk.CTkImage(Image.new("RGB", (80, 80), color="#333333"), size=(80, 80))
            ctk.CTkLabel(photo_frame, image=img, text="").pack()
        except:
            ctk.CTkLabel(photo_frame, text="NO VISUAL", text_color="red").pack(expand=True)

        # 2. Data Text
        data_text = (
            f"Staff ID: {staff_id or 'N/A'}  |  Position: {pos or 'N/A'}\n"
            f"D.O.B: {dob or 'N/A'}  |  Joined: {doj or 'N/A'}\n"
            f"Phone: {phone or 'N/A'}  |  Password: {pwd}"
        )
        ctk.CTkLabel(details_frame, text=data_text, justify="left", font=("Courier", 11)).pack(side="left")

        # 3. Actions
        action_frame = ctk.CTkFrame(details_frame, fg_color="transparent")
        action_frame.pack(side="right")

        def initiate_edit():
            open_edit_window(user_data)

        def initiate_delete():
            if name == current_user:
                messagebox.showerror("Error", "Cannot revoke own access.")
                return
            
            def exec_delete():
                conn = get_connection()
                cur = conn.cursor()
                cur.execute("DELETE FROM users WHERE id=?", (u_id,))
                conn.commit()
                conn.close()
                load_users()
                messagebox.showinfo("Success", f"Agent {name} purged from system.")
                
            verify_admin(current_user, win, exec_delete)

        # ⭐ NEW: Added the Edit button next to the Delete button
        ctk.CTkButton(action_frame, text="UPDATE SECURE FILE", width=120, fg_color="#bda200", hover_color="#8f7a00", command=initiate_edit).pack(side="left", padx=(0, 10), pady=5)
        ctk.CTkButton(action_frame, text="REVOKE ACCESS", width=100, fg_color="#ff4b2b", hover_color="#8b0000", command=initiate_delete).pack(side="left", pady=5)

    # ==========================================
    # RIGHT PANEL: ADD NEW PERSONNEL
    # ==========================================
    ctk.CTkLabel(right_frame, text="REGISTER PERSONNEL", font=("Verdana", 14, "bold"), text_color="#00d2ff").pack(pady=(20, 15))

    form_frame = ctk.CTkScrollableFrame(right_frame, fg_color="transparent", height=450)
    form_frame.pack(fill="both", expand=True, padx=10)

    # Variables
    vars_dict = {
        "Name": ctk.StringVar(), "Staff ID": ctk.StringVar(), 
        "D.O.B (YYYY-MM-DD)": ctk.StringVar(), "Password": ctk.StringVar(),
        "Date of Joining": ctk.StringVar(), "Phone": ctk.StringVar(),
        "Position": ctk.StringVar()
    }
    role_var = ctk.StringVar(value="staff")
    photo_path_var = ctk.StringVar()

    # Dynamically create entries
    for label, var in vars_dict.items():
        ctk.CTkLabel(form_frame, text=label, font=("Arial", 10, "bold")).pack(anchor="w")
        is_pwd = True if label == "Password" else False
        ctk.CTkEntry(form_frame, textvariable=var, show="*" if is_pwd else "").pack(fill="x", pady=(0, 10))

    ctk.CTkLabel(form_frame, text="Clearance Level", font=("Arial", 10, "bold")).pack(anchor="w")
    ctk.CTkOptionMenu(form_frame, variable=role_var, values=["admin", "staff"], fg_color="#1f538d").pack(fill="x", pady=(0, 10))

    # Photo Import
    def import_photo():
        path = filedialog.askopenfilename(title="Select Personnel Photo", filetypes=[("Image Files", "*.jpg *.png *.jpeg")])
        if path:
            photo_path_var.set(path)
            photo_btn.configure(text="PHOTO IMPORTED ✔️", fg_color="green")

    photo_btn = ctk.CTkButton(form_frame, text="IMPORT FACIAL SCAN", border_width=1, fg_color="transparent", command=import_photo)
    photo_btn.pack(fill="x", pady=(5, 15))

    def add_user():
        # Basic validation
        if not vars_dict["Name"].get() or not vars_dict["Password"].get():
            messagebox.showerror("Error", "Name and Password are strictly required.")
            return

        def exec_add():
            try:
                conn = get_connection()
                cur = conn.cursor()
                cur.execute(
                    """INSERT INTO users (username, staff_id, dob, password, doj, phone, position, role, photo_path) 
                       VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                    (vars_dict["Name"].get(), vars_dict["Staff ID"].get(), vars_dict["D.O.B (YYYY-MM-DD)"].get(),
                     vars_dict["Password"].get(), vars_dict["Date of Joining"].get(), vars_dict["Phone"].get(),
                     vars_dict["Position"].get(), role_var.get(), photo_path_var.get())
                )
                conn.commit()
                conn.close()
                load_users()
                
                # Clear form
                for var in vars_dict.values(): var.set("")
                photo_path_var.set("")
                photo_btn.configure(text="IMPORT FACIAL SCAN", fg_color="transparent")
                
                messagebox.showinfo("Success", "New Agent Registered.")
            except Exception as e:
                messagebox.showerror("Error", f"Database error: {e}")

        # Require admin auth to add new users
        verify_admin(current_user, win, exec_add)

    ctk.CTkButton(right_frame, text="AUTHORIZE NEW REGISTRATION", height=40, font=("Arial", 12, "bold"), command=add_user).pack(pady=20, padx=20, fill="x")

    # Initial Load
    load_users()