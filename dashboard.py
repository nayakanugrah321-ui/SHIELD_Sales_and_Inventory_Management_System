import customtkinter as ctk
# Assume these are your existing imports:
from inventory import view_inventory, add_inventory
from sales import view_sales, sell_items
from users import manage_users

def dashboard(root, username, role):
    # Use CTkToplevel instead of tk.Toplevel for CustomTkinter secondary windows
    win = ctk.CTkToplevel(root)
    win.title("S.H.I.E.L.D. COMMAND CENTER")
    win.geometry("450x550")
    
    # Ensures the new window grabs focus and pops to the front
    win.grab_set() 
    win.focus_force()

    # --- THEME VARIABLES ---
    accent_blue = "#00d2ff"
    btn_color = "#1f538d"
    warning_red = "#8b0000"
    warning_hover = "#ff4b2b"

    # --- HEADER ---
    header_frame = ctk.CTkFrame(win, fg_color="transparent")
    header_frame.pack(pady=(30, 20))

    ctk.CTkLabel(
        header_frame,
        text=f"WELCOME AGENT {username.upper()}",
        font=("Verdana", 20, "bold"),
        text_color=accent_blue
    ).pack()

    ctk.CTkLabel(
        header_frame,
        text=f"[ CLEARANCE LEVEL: {role.upper()} ]",
        font=("Courier", 12),
        text_color="gray"
    ).pack(pady=(2, 0))

    # --- BUTTON STYLING ---
    # We use a dictionary to apply the same style to all standard buttons easily
    btn_style = {
        "width": 250,
        "height": 45,
        "font": ("Arial", 14, "bold"),
        "fg_color": btn_color,
        "hover_color": accent_blue
    }

    # --- MENU OPTIONS ---
    ctk.CTkButton(win, text="VIEW INVENTORY", command=view_inventory, **btn_style).pack(pady=10)

    # Admin-only functions
    if role == "admin":
        ctk.CTkButton(win, text="ADD INVENTORY", command=add_inventory, **btn_style).pack(pady=10)
        
        ctk.CTkButton(
            win, text="MANAGE PERSONNEL", 
            command=lambda: manage_users(username), 
            **btn_style
        ).pack(pady=10)

    # Staff-only functions
    if role == "staff":
        ctk.CTkButton(win, text="ISSUE EQUIPMENT", command=lambda: sell_items(username), **btn_style).pack(pady=10)

    # Universal functions
    ctk.CTkButton(win, text="VIEW ASSET LOGS", command=lambda: view_sales(username, role), **btn_style).pack(pady=10)

    # --- DISCONNECT / LOGOUT ---
    ctk.CTkButton(
        win, text="DISCONNECT", 
        width=250, height=45,
        font=("Arial", 14, "bold"),
        fg_color=warning_red, 
        hover_color=warning_hover,
        command=lambda: [win.destroy(), root.deiconify()]
    ).pack(pady=(30, 20))