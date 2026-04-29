import random
import string
import customtkinter as ctk
from tkinter import messagebox
from database import get_connection
from dashboard import dashboard  # Ensure this is updated to handle CTk

# Marvel/SHIELD Theme Configuration
ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")  # "blue" fits the holographic tech vibe


def generate_captcha(length=6):
    """Generate a random CAPTCHA string of letters and digits."""
    characters = string.ascii_uppercase + string.digits  # A-Z and 0-9
    return ''.join(random.choices(characters, k=length))


def login_window():
    root = ctk.CTk()
    root.title("S.H.I.E.L.D. ACCESS PROTOCOL")
    root.geometry("400x620")

    # Layout styling variables
    blue = "#00d2ff"   # Glowing blue
    red = "#ff4b2b"    # Emergency red
    green = "#00ff41"  # Matrix green

    # Generate initial CAPTCHA
    captcha_var = ctk.StringVar(value=generate_captcha())

    def refresh_captcha():
        captcha_var.set(generate_captcha())
        captcha_entry.delete(0, "end")  # Clear user input

    def login_action():
        # --- CAPTCHA CHECK FIRST ---
        user_captcha = captcha_entry.get().strip().upper()
        if user_captcha != captcha_var.get():
            messagebox.showerror("CAPTCHA FAILED", "Human verification failed. Refresh and try again.")
            refresh_captcha()
            return

        # --- DATABASE AUTH ---
        conn = get_connection()
        cur = conn.cursor()
        cur.execute(
            "SELECT role FROM users WHERE username=? AND password=?",
            (user_entry.get(), pwd_entry.get())
        )
        result = cur.fetchone()
        conn.close()

        if result:
            root.withdraw()
            dashboard(root, user_entry.get(), result[0])
            print(f"Access Granted: Welcome Agent {user_entry.get()}")
        else:
            messagebox.showerror("ACCESS DENIED", "Identity not verified. Security alerted.")
            refresh_captcha()

    # --- UI ELEMENTS ---

    # Header Section
    title_label = ctk.CTkLabel(
        root, text="S.H.I.E.L.D.",
        font=("Verdana", 32, "bold"),
        text_color=blue)
    title_label.pack(pady=(40, 5))

    # Input Frame
    input_frame = ctk.CTkFrame(root, fg_color="transparent")
    input_frame.pack(pady=10, padx=40, fill="both")

    # Username
    ctk.CTkLabel(
        input_frame,
        text="AGENT IDENTIFICATION",
        font=("Arial", 11, "bold"),
        text_color=blue
    ).pack(anchor="w", padx=5)

    user_entry = ctk.CTkEntry(
        input_frame,
        placeholder_text="Username",
        height=40)
    user_entry.pack(fill="x", pady=(5, 15))

    # Password
    ctk.CTkLabel(
        input_frame,
        text="ENCRYPTION KEY",
        font=("Arial", 11, "bold"),
        text_color=blue
    ).pack(anchor="w", padx=5)

    pwd_entry = ctk.CTkEntry(
        input_frame,
        placeholder_text="Password",
        show="*",
        height=40)
    pwd_entry.pack(fill="x", pady=(5, 20))

    # --- CAPTCHA SECTION ---
    ctk.CTkLabel(
        input_frame,
        text="HUMAN VERIFICATION",
        font=("Arial", 11, "bold"),
        text_color=blue
    ).pack(anchor="w", padx=5)

    # CAPTCHA display box
    captcha_frame = ctk.CTkFrame(input_frame, fg_color="#0a0a2a", corner_radius=8)
    captcha_frame.pack(fill="x", pady=(5, 5))

    captcha_display = ctk.CTkLabel(
        captcha_frame,
        textvariable=captcha_var,
        font=("Courier New", 26, "bold"),
        text_color=green,
        pady=10
    )
    captcha_display.pack(side="left", padx=20)

    # Refresh CAPTCHA button
    refresh_btn = ctk.CTkButton(
        captcha_frame,
        text="↻",
        width=40,
        height=40,
        command=refresh_captcha,
        fg_color="#1f538d",
        hover_color=blue,
        font=("Arial", 18)
    )
    refresh_btn.pack(side="right", padx=10, pady=5)

    # CAPTCHA input
    captcha_entry = ctk.CTkEntry(
        input_frame,
        placeholder_text="Enter the code above",
        height=40
    )
    captcha_entry.pack(fill="x", pady=(5, 10))

    ctk.CTkLabel(
        input_frame,
        text="* Case-insensitive. Letters and digits only.",
        font=("Arial", 9),
        text_color="gray"
    ).pack(anchor="w", padx=5)

    # Bind Enter key to login_action on all input fields
    user_entry.bind("<Return>", lambda event: login_action())
    pwd_entry.bind("<Return>", lambda event: login_action())
    captcha_entry.bind("<Return>", lambda event: login_action())

    # Auto-refresh CAPTCHA and clear all fields when login window returns (after disconnect)
    def on_return(event):
        user_entry.delete(0, "end")
        pwd_entry.delete(0, "end")
        refresh_captcha()

    root.bind("<Visibility>", on_return)

    # Login Button
    login_btn = ctk.CTkButton(
        root,
        text="AUTHORIZE",
        command=login_action,
        font=("Arial", 14, "bold"),
        height=45,
        fg_color="#1f538d",
        hover_color="#00d2ff"
    )
    login_btn.pack(pady=20, padx=40, fill="x")

    # Footer/Status
    status_label = ctk.CTkLabel(root, text="SECURE LINE ESTABLISHED", font=("Courier", 10), text_color=green)
    status_label.pack(side="bottom", pady=10)

    root.mainloop()
