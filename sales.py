import customtkinter as ctk
from tkinter import messagebox, ttk
from PIL import Image
import locale
import os
import re
import smtplib
import ssl
import subprocess
import sys
from datetime import datetime, timezone, timedelta
from email.message import EmailMessage

from database import get_connection

# Replace these with the Gmail account that should send receipts.
# Gmail usually requires an App Password here instead of the normal account password.
SENDER_EMAIL = "YOUR_EMAIL@gmail.com"
SENDER_PASSWORD = "YOUR_APP_PASSWORD"
SMTP_SERVER = "smtp.gmail.com"
SMTP_PORT = 587
SMTP_USE_SSL = False


try:
    locale.setlocale(locale.LC_ALL, "en_IN")
except locale.Error:
    locale.setlocale(locale.LC_ALL, "")


IST = timezone(timedelta(hours=5, minutes=30))
EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def format_currency(amount, include_symbol=True):
    try:
        return locale.currency(amount, symbol=include_symbol, grouping=True)
    except Exception:
        prefix = "Rs. " if include_symbol else ""
        return f"{prefix}{amount:,.2f}"


def is_valid_email(email_address):
    return bool(EMAIL_PATTERN.fullmatch(email_address))


def sanitize_filename(value):
    cleaned = re.sub(r"[^A-Za-z0-9_-]+", "_", value).strip("_")
    return cleaned or "Customer"


def build_bill_text(current_user, customer, recipient_email, timestamp, cart):
    grand_total = sum(item["total"] for item in cart)
    lines = [
        "=" * 60,
        "              S.H.I.E.L.D. STRATEGIC ASSET LOG",
        "=" * 60,
        f"DATE:          {timestamp}",
        f"ISSUING AGENT: {current_user.upper()}",
        f"RECIPIENT:     {customer.upper()}",
        f"EMAIL:         {recipient_email}",
        "-" * 60,
        f"{'ITEM':<24} {'QTY':<5} {'PRICE':<12} {'TOTAL':<12}",
        "-" * 60,
    ]

    for item in cart:
        item_price = format_currency(item["price"], include_symbol=False)
        item_total = format_currency(item["total"], include_symbol=False)
        lines.append(
            f"{item['name'][:22]:<24} {item['qty']:<5} {item_price:<12} {item_total:<12}"
        )

    lines.extend(
        [
            "-" * 60,
            f"{'GRAND TOTAL:':<46}{format_currency(grand_total)}",
            "-" * 60,
            "            SECURE DOCUMENT - DO NOT REDISTRIBUTE",
            "=" * 60,
        ]
    )
    return "\n".join(lines) + "\n"


def write_bill_file(customer, bill_text):
    bill_filename = f"Bill_{sanitize_filename(customer)}_{datetime.now().strftime('%H%M%S')}.txt"
    file_path = os.path.abspath(bill_filename)
    with open(file_path, "w", encoding="utf-8") as bill_file:
        bill_file.write(bill_text)
    return file_path


def get_email_settings():
    sender_email = str(SENDER_EMAIL).strip()
    sender_password = str(SENDER_PASSWORD).strip()
    smtp_server = str(SMTP_SERVER).strip() or "smtp.gmail.com"
    smtp_port_value = SMTP_PORT

    if not sender_email or not sender_password:
        raise RuntimeError(
            "Email sender is not configured. Open sales.py and set "
            "SENDER_EMAIL and SENDER_PASSWORD before sending receipts."
        )

    try:
        smtp_port = int(smtp_port_value)
    except ValueError as exc:
        raise RuntimeError("SMTP_PORT in email_config.py must be a number.") from exc

    use_ssl = bool(SMTP_USE_SSL) or smtp_port == 465
    return sender_email, sender_password, smtp_server, smtp_port, use_ssl


def send_bill_email(current_user, customer, recipient_email, timestamp, bill_text, file_path):
    sender_email, sender_password, smtp_server, smtp_port, use_ssl = get_email_settings()

    message = EmailMessage()
    message["Subject"] = f"S.H.I.E.L.D. Receipt for {customer}"
    message["From"] = sender_email
    message["To"] = recipient_email
    message.set_content(
        f"Hello {customer},\n\n"
        "Your S.H.I.E.L.D. receipt is attached as a text file.\n\n"
        f"Issued by: {current_user.upper()}\n"
        f"Date: {timestamp}\n\n"
        "A copy of the receipt is included below.\n\n"
        f"{bill_text}"
    )

    with open(file_path, "rb") as bill_file:
        message.add_attachment(
            bill_file.read(),
            maintype="text",
            subtype="plain",
            filename=os.path.basename(file_path),
        )

    context = ssl.create_default_context()

    if use_ssl:
        with smtplib.SMTP_SSL(smtp_server, smtp_port, context=context, timeout=20) as server:
            server.login(sender_email, sender_password)
            server.send_message(message)
    else:
        with smtplib.SMTP(smtp_server, smtp_port, timeout=20) as server:
            server.ehlo()
            server.starttls(context=context)
            server.ehlo()
            server.login(sender_email, sender_password)
            server.send_message(message)


def describe_email_error(error):
    error_text = str(error)

    if "BadCredentials" in error_text or "Username and Password not accepted" in error_text:
        return (
            "Gmail rejected the login.\n\n"
            "Use a Gmail App Password in SENDER_PASSWORD, not your normal Gmail password.\n"
            "Also make sure 2-Step Verification is turned on for that Gmail account."
        )

    return error_text


def open_bill_file(file_path):
    if os.name == "nt":
        os.startfile(file_path)
        return

    if sys.platform == "darwin":
        subprocess.call(("open", file_path))
    else:
        subprocess.call(("xdg-open", file_path))


def view_sales(current_user, role):
    win = ctk.CTkToplevel()
    win.title("S.H.I.E.L.D. ASSET LOGS")
    win.geometry("920x460")
    win.grab_set()

    style = ttk.Style()
    style.theme_use("clam")
    style.configure(
        "Treeview",
        background="#1a1c1e",
        foreground="#00d2ff",
        rowheight=30,
        fieldbackground="#1a1c1e",
        borderwidth=0,
    )
    style.configure(
        "Treeview.Heading",
        background="#1f538d",
        foreground="white",
        font=("Arial", 10, "bold"),
        relief="flat",
    )
    style.map("Treeview.Heading", background=[("active", "#00d2ff")])
    style.map("Treeview", background=[("selected", "#00d2ff")], foreground=[("selected", "black")])

    tree_frame = ctk.CTkFrame(win)
    tree_frame.pack(fill="both", expand=True, padx=20, pady=10)

    scroll_y = ctk.CTkScrollbar(tree_frame, orientation="vertical")
    scroll_y.pack(side="right", fill="y")

    cols = ("ID", "Timestamp (IST)", "Agent", "Customer", "Item", "Qty", "Total")
    tree = ttk.Treeview(
        tree_frame,
        columns=cols,
        show="tree headings",
        yscrollcommand=scroll_y.set,
    )
    scroll_y.configure(command=tree.yview)

    tree.tag_configure("parent_row", font=("Arial", 10, "bold"), foreground="#00d2ff")
    tree.tag_configure("child_row", foreground="#ffffff", font=("Arial", 9, "italic"))

    tree.column("#0", width=35, stretch=False)
    widths = {
        "ID": 70,
        "Timestamp (IST)": 180,
        "Agent": 110,
        "Customer": 140,
        "Item": 170,
        "Qty": 70,
        "Total": 110,
    }
    for column in cols:
        tree.heading(column, text=column)
        tree.column(column, width=widths[column], anchor="center" if column in {"ID", "Qty"} else "w")

    tree.pack(fill="both", expand=True)

    try:
        conn = get_connection()
        cur = conn.cursor()
        cur.execute(
            "SELECT id, timestamp, seller, customer, item_name, quantity, total "
            "FROM sales ORDER BY timestamp DESC, id DESC"
        )
        rows = cur.fetchall()
        conn.close()

        if not rows:
            tree.insert("", "end", values=("", "No asset logs found.", "", "", "", "", ""))
            return

        transaction_groups = {}

        for tid, ts, agent, customer, item, qty, total in rows:
            group_key = (ts, agent, customer)

            if group_key not in transaction_groups:
                parent_id = tree.insert(
                    "",
                    "end",
                    values=("LOG", ts, agent.upper(), customer.upper(), "--- PACKAGE ---", "", format_currency(0)),
                    open=False,
                    tags=("parent_row",),
                )
                transaction_groups[group_key] = {"parent_id": parent_id, "total": 0}

            group_data = transaction_groups[group_key]
            group_data["total"] += total
            tree.item(
                group_data["parent_id"],
                values=(
                    "LOG",
                    ts,
                    agent.upper(),
                    customer.upper(),
                    "--- PACKAGE ---",
                    "",
                    format_currency(group_data["total"]),
                ),
            )
            tree.insert(
                group_data["parent_id"],
                "end",
                values=(tid, "", "", "", item, qty, format_currency(total)),
                tags=("child_row",),
            )

    except Exception as exc:
        messagebox.showerror("Database Error", f"Failed to load logs: {exc}")


def sell_items(current_user):
    win = ctk.CTkToplevel()
    win.title("ISSUE S.H.I.E.L.D. EQUIPMENT")
    win.geometry("900x700")
    win.grab_set()

    cart = []

    top_frame = ctk.CTkFrame(win, fg_color="#1e1e1e", corner_radius=10)
    top_frame.pack(fill="x", padx=20, pady=10)

    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT staff_id, position, photo_path FROM users WHERE username=?", (current_user,))
    user_data = cur.fetchone()
    conn.close()

    staff_id = user_data[0] if user_data and user_data[0] else "UNKNOWN"
    position = user_data[1] if user_data and user_data[1] else "Agent"
    photo_path = user_data[2] if user_data else ""

    photo_frame = ctk.CTkFrame(top_frame, width=60, height=60, fg_color="transparent")
    photo_frame.pack(side="left", padx=10, pady=10)
    try:
        if photo_path and os.path.exists(photo_path):
            profile_image = ctk.CTkImage(Image.open(photo_path), size=(60, 60))
        else:
            profile_image = ctk.CTkImage(Image.new("RGB", (60, 60), color="#333333"), size=(60, 60))
        ctk.CTkLabel(photo_frame, image=profile_image, text="").pack()
    except Exception:
        ctk.CTkLabel(photo_frame, text="NO VISUAL").pack()

    details_text = f"AGENT: {current_user.upper()}\nID: {staff_id}\nPOS: {position.upper()}"
    ctk.CTkLabel(
        top_frame,
        text=details_text,
        justify="left",
        font=("Courier", 12, "bold"),
        text_color="#00d2ff",
    ).pack(side="left", padx=10)

    clock_label = ctk.CTkLabel(top_frame, text="", font=("Courier", 16, "bold"), text_color="#00ff41")
    clock_label.pack(side="right", padx=20)

    def update_clock():
        if win.winfo_exists():
            clock_label.configure(text=datetime.now(IST).strftime("%Y-%m-%d | %I:%M:%S %p IST"))
            win.after(1000, update_clock)

    update_clock()

    main_frame = ctk.CTkFrame(win, fg_color="transparent")
    main_frame.pack(fill="both", expand=True, padx=20, pady=10)

    left_panel = ctk.CTkFrame(main_frame, width=350)
    left_panel.pack(side="left", fill="y", padx=(0, 10))

    right_panel = ctk.CTkFrame(main_frame)
    right_panel.pack(side="right", fill="both", expand=True)

    ctk.CTkLabel(
        left_panel,
        text="ASSET REQUISITION",
        font=("Verdana", 14, "bold"),
        text_color="#00d2ff",
    ).pack(pady=10)

    cust_var = ctk.StringVar()
    email_var = ctk.StringVar()
    qty_var = ctk.StringVar()
    search_var = ctk.StringVar()

    ctk.CTkLabel(left_panel, text="Recipient / Customer Name:", font=("Arial", 11, "bold")).pack(
        anchor="w", padx=20
    )
    ctk.CTkEntry(left_panel, textvariable=cust_var, placeholder_text="Enter Name").pack(
        fill="x", padx=20, pady=(0, 12)
    )

    ctk.CTkLabel(left_panel, text="Recipient Email:", font=("Arial", 11, "bold")).pack(anchor="w", padx=20)
    ctk.CTkEntry(left_panel, textvariable=email_var, placeholder_text="Enter Email Address").pack(
        fill="x", padx=20, pady=(0, 15)
    )

    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT id, item_name, quantity, price FROM inventory WHERE quantity > 0")
    inventory_data = cur.fetchall()
    conn.close()

    all_items_formatted = [
        f"{row[0]} - {row[1]} (Stock: {row[2]} | {format_currency(row[3])})"
        for row in inventory_data
    ]
    if not all_items_formatted:
        all_items_formatted = ["No stock available"]

    ctk.CTkLabel(left_panel, text="Search Database:", font=("Arial", 11, "bold")).pack(anchor="w", padx=20)
    ctk.CTkEntry(left_panel, textvariable=search_var, placeholder_text="Type to filter...").pack(
        fill="x", padx=20, pady=(0, 5)
    )

    selected_item_var = ctk.StringVar(value=all_items_formatted[0])
    item_dropdown = ctk.CTkComboBox(
        left_panel,
        variable=selected_item_var,
        values=all_items_formatted,
        state="readonly",
    )
    item_dropdown.pack(fill="x", padx=20, pady=(0, 15))

    def filter_items(*args):
        search_term = search_var.get().lower()
        filtered_items = [item for item in all_items_formatted if search_term in item.lower()]
        if not filtered_items:
            filtered_items = ["No matches found"]
        item_dropdown.configure(values=filtered_items)
        item_dropdown.set(filtered_items[0])

    search_var.trace_add("write", filter_items)

    ctk.CTkLabel(left_panel, text="Quantity:", font=("Arial", 11, "bold")).pack(anchor="w", padx=20)
    ctk.CTkEntry(left_panel, textvariable=qty_var, placeholder_text="1").pack(
        fill="x", padx=20, pady=(0, 20)
    )

    ctk.CTkLabel(
        right_panel,
        text="CURRENT MANIFEST (BILL)",
        font=("Verdana", 14, "bold"),
        text_color="#00d2ff",
    ).pack(pady=10)

    cart_frame = ctk.CTkScrollableFrame(right_panel, fg_color="#2a2d2e")
    cart_frame.pack(fill="both", expand=True, padx=10, pady=5)

    total_label = ctk.CTkLabel(
        right_panel,
        text="TOTAL DUE: Rs. 0.00",
        font=("Verdana", 16, "bold"),
        text_color="#00ff41",
    )
    total_label.pack(pady=10, anchor="e", padx=20)

    def update_cart_ui():
        for widget in cart_frame.winfo_children():
            widget.destroy()

        total_amount = 0
        for index, item in enumerate(cart):
            row_frame = ctk.CTkFrame(cart_frame, fg_color="transparent")
            row_frame.pack(fill="x", pady=2)

            ctk.CTkLabel(
                row_frame,
                text=f"{item['name']} (x{item['qty']})",
                width=200,
                anchor="w",
            ).pack(side="left")
            ctk.CTkLabel(
                row_frame,
                text=format_currency(item["total"]),
                width=100,
                anchor="e",
            ).pack(side="left", padx=10)
            ctk.CTkButton(
                row_frame,
                text="X",
                width=30,
                fg_color="#ff4b2b",
                hover_color="#8b0000",
                command=lambda row_index=index: remove_from_cart(row_index),
            ).pack(side="right")
            total_amount += item["total"]

        total_label.configure(text=f"TOTAL DUE: {format_currency(total_amount)}")

    def remove_from_cart(index):
        cart.pop(index)
        update_cart_ui()

    def add_to_cart():
        selection = selected_item_var.get()
        if "No stock" in selection or "No matches" in selection:
            return

        if not qty_var.get().isdigit() or int(qty_var.get()) <= 0:
            messagebox.showerror("Error", "Enter a valid positive quantity.")
            return

        quantity = int(qty_var.get())
        item_id = int(selection.split(" - ")[0])
        target_item = next((item for item in inventory_data if item[0] == item_id), None)
        if not target_item:
            return

        cart_quantity = sum(item["qty"] for item in cart if item["id"] == item_id)
        if cart_quantity + quantity > target_item[2]:
            messagebox.showerror(
                "Stock Error",
                f"Cannot issue {quantity}. Only {target_item[2] - cart_quantity} remaining.",
            )
            return

        cart.append(
            {
                "id": target_item[0],
                "name": target_item[1],
                "price": target_item[3],
                "qty": quantity,
                "total": quantity * target_item[3],
            }
        )
        qty_var.set("")
        update_cart_ui()

    ctk.CTkButton(
        left_panel,
        text="ADD TO MANIFEST",
        command=add_to_cart,
        fg_color="#1f538d",
        hover_color="#00d2ff",
        font=("Arial", 12, "bold"),
    ).pack(padx=20, pady=10, fill="x")

    def generate_bill():
        customer = cust_var.get().strip()
        recipient_email = email_var.get().strip()

        if not customer:
            messagebox.showerror("Error", "Recipient/Customer Name is required.")
            return
        if not recipient_email:
            messagebox.showerror("Error", "Recipient Email is required.")
            return
        if not is_valid_email(recipient_email):
            messagebox.showerror("Error", "Enter a valid email address.")
            return
        if not cart:
            messagebox.showerror("Error", "Manifest is empty.")
            return

        timestamp = datetime.now(IST).strftime("%Y-%m-%d %I:%M:%S %p")
        bill_text = build_bill_text(current_user, customer, recipient_email, timestamp, cart)

        try:
            with get_connection() as conn:
                cur = conn.cursor()
                for item in cart:
                    cur.execute("UPDATE inventory SET quantity = quantity - ? WHERE id = ?", (item["qty"], item["id"]))
                    cur.execute(
                        "INSERT INTO sales (seller, customer, item_name, quantity, total, timestamp) "
                        "VALUES (?, ?, ?, ?, ?, ?)",
                        (current_user, customer, item["name"], item["qty"], item["total"], timestamp),
                    )

            file_path = write_bill_file(customer, bill_text)

            email_error = None
            try:
                send_bill_email(current_user, customer, recipient_email, timestamp, bill_text, file_path)
            except Exception as exc:
                email_error = describe_email_error(exc)

            opened_bill = True
            try:
                open_bill_file(file_path)
            except Exception:
                opened_bill = False

            if email_error:
                messagebox.showwarning(
                    "Partial Success",
                    f"Bill saved at:\n{file_path}\n\nEmail could not be sent to {recipient_email}.\n{email_error}",
                )
            elif opened_bill:
                messagebox.showinfo(
                    "Success",
                    f"Manifest generated, opened, and emailed to {recipient_email}.",
                )
            else:
                messagebox.showinfo(
                    "Success",
                    f"Bill saved at:\n{file_path}\n\nReceipt emailed to {recipient_email}.",
                )

            win.destroy()

        except Exception as exc:
            messagebox.showerror("Database Error", str(exc))

    ctk.CTkButton(
        right_panel,
        text="GENERATE SECURE BILL",
        height=45,
        fg_color="#bda200",
        hover_color="#8f7a00",
        font=("Arial", 14, "bold"),
        command=generate_bill,
    ).pack(padx=20, pady=10, fill="x")
