import customtkinter as ctk
import locale
# Set to Indian Lakh/Crore grouping
locale.setlocale(locale.LC_ALL, 'en_IN')
from tkinter import messagebox, ttk
from database import get_connection

# ---------------- VIEW INVENTORY (UPGRADED TO DATA GRID) ----------------
def view_inventory():
    win = ctk.CTkToplevel()
    win.title("S.H.I.E.L.D. ASSET DATABASE")
    win.geometry("600x400")
    win.grab_set()

    # --- Header ---
    ctk.CTkLabel(
        win, text="ARMORY & ASSET LOGS", 
        font=("Verdana", 18, "bold"), text_color="#00d2ff"
    ).pack(pady=(15, 5))

    # --- Treeview Custom Styling ---
    style = ttk.Style()
    style.theme_use("default")
    style.configure(
        "Treeview", 
        background="#2a2d2e", 
        foreground="white", 
        rowheight=30, 
        fieldbackground="#2a2d2e", 
        borderwidth=0
    )
    style.map('Treeview', background=[('selected', '#1f538d')])
    style.configure(
        "Treeview.Heading", 
        background="#1f538d", 
        foreground="white", 
        font=("Arial", 11, "bold"),
        relief="flat"
    )
    style.map("Treeview.Heading", background=[('active', '#00d2ff')])

    # --- Frame for Table and Scrollbars ---
    tree_frame = ctk.CTkFrame(win)
    tree_frame.pack(fill="both", expand=True, padx=20, pady=10)

    # Scrollbars
    scroll_y = ctk.CTkScrollbar(tree_frame, orientation="vertical")
    scroll_y.pack(side="right", fill="y")
    
    scroll_x = ctk.CTkScrollbar(tree_frame, orientation="horizontal")
    scroll_x.pack(side="bottom", fill="x")

    # Table Setup
    cols = ("s.no", "product name", "quantity", "price of item")
    tree = ttk.Treeview(
        tree_frame, columns=cols, show="headings",
        yscrollcommand=scroll_y.set, xscrollcommand=scroll_x.set
    )
    scroll_y.configure(command=tree.yview)
    scroll_x.configure(command=tree.xview)

    # Define Column Headings and Widths
    tree.heading("s.no", text="S.NO (ID)")
    tree.column("s.no", width=80, anchor="center")
    
    tree.heading("product name", text="PRODUCT NAME")
    tree.column("product name", width=200, anchor="w")
    
    tree.heading("quantity", text="QUANTITY")
    tree.column("quantity", width=100, anchor="center")
    
    tree.heading("price of item", text="PRICE (₹)")
    tree.column("price of item", width=120, anchor="e")

    tree.pack(fill="both", expand=True)

    # ----------Add "," for indian currency system
    # --- Fetch Data ---
    try:
        conn = get_connection()
        cur = conn.cursor()
        cur.execute("SELECT id, item_name, quantity, price FROM inventory")
        rows = cur.fetchall()
        conn.close()

        for row in rows:
        # Use locale.currency to get the commas and symbol automatically
        # grouping=True enables the Indian comma placement (e.g., 1,00,000)
            formatted_price = locale.currency(row[3], symbol=True, grouping=True)
        
            formatted_row = (row[0], row[1], row[2], formatted_price)
            tree.insert("", "end", values=formatted_row)
    except Exception as e:
        messagebox.showerror("Database Error", f"Failed to retrieve data: {e}")

# ---------------- ADD INVENTORY ----------------
import customtkinter as ctk
from tkinter import messagebox
from database import get_connection

def add_inventory():
    win = ctk.CTkToplevel()
    win.title("RESTOCK ASSETS")
    win.geometry("350x420") # Slightly increased height for the dropdown
    win.grab_set()

    ctk.CTkLabel(win, text="RESTOCK MENU", font=("Verdana", 16, "bold"), text_color="#00d2ff").pack(pady=15)

    # --- 1. FETCH INVENTORY DATA ---
    try:
        conn = get_connection()
        cur = conn.cursor()
        cur.execute("SELECT id, item_name FROM inventory")
        items = cur.fetchall()
        conn.close()
        
        # Format the list for the dropdown: "ID - Item Name"
        item_list = [f"{row[0]} - {row[1]}" for row in items]
    except Exception as e:
        messagebox.showerror("Database Error", f"Failed to load inventory: {e}")
        item_list = []

    # Fallback if inventory is empty
    if not item_list:
        item_list = ["No assets available"]

    # --- UI SETUP ---
    input_frame = ctk.CTkFrame(win, fg_color="transparent")
    input_frame.pack(pady=10, padx=20, fill="x")

    # Set default value to the first item in the list
    id_var = ctk.StringVar(value=item_list[0]) 
    qty_var = ctk.StringVar()

    ctk.CTkLabel(input_frame, text="SELECT ASSET:", font=("Arial", 11, "bold")).pack(anchor="w")
    
    # --- 2. THE SCROLLABLE DROPDOWN ---
    # CTkComboBox automatically includes a vertical scrollbar when the list exceeds the display limits
    item_dropdown = ctk.CTkComboBox(
        input_frame, 
        values=item_list, 
        variable=id_var, 
        state="readonly", # Prevents the user from typing gibberish
        dropdown_fg_color="#2a2d2e",
        dropdown_hover_color="#1f538d"
    )
    item_dropdown.pack(fill="x", pady=(0, 10))

    ctk.CTkLabel(input_frame, text="QUANTITY TO ADD:", font=("Arial", 11, "bold")).pack(anchor="w")
    ctk.CTkEntry(input_frame, textvariable=qty_var, placeholder_text="Enter quantity").pack(fill="x", pady=(0, 10))

    # --- UPDATE LOGIC ---
    def add_qty():
        selected = id_var.get()
        
        # Safety checks
        if selected == "No assets available":
            messagebox.showerror("Error", "No items to restock.")
            return

        if not qty_var.get().isdigit():
            messagebox.showerror("Error", "Quantity must be numeric.")
            return

        # Extract the ID from our formatted string ("1 - Arc Reactor" -> "1")
        item_id = int(selected.split(" - ")[0])

        conn = get_connection()
        cur = conn.cursor()
        cur.execute(
            "UPDATE inventory SET quantity = quantity + ? WHERE id = ?",
            (int(qty_var.get()), item_id)
        )

        if cur.rowcount == 0:
            messagebox.showerror("Error", "Asset ID not found in system.")
        else:
            messagebox.showinfo("Success", "Armory Updated Successfully.")

        conn.commit()
        conn.close()
        #win.destroy()

    ctk.CTkButton(win, text="CONFIRM RESTOCK", command=add_qty, fg_color="#1f538d", hover_color="#00d2ff").pack(pady=10)

    # Add New Item Section (Kept intact from your previous logic)
    ctk.CTkLabel(win, text="━━━━━━━━━━━━━━━━━━", text_color="gray").pack(pady=5)
    ctk.CTkButton(
        win, text="REGISTER NEW ASSET", 
        command=lambda: add_new_item(win), # Assuming add_new_item is defined below this in your file
        fg_color="transparent", border_width=2, text_color="#00d2ff", hover_color="#1f538d"
    ).pack(pady=10)


# ---------------- ADD NEW ITEM WINDOW ----------------
def add_new_item(parent):
    win = ctk.CTkToplevel(parent)
    win.title("REGISTER ASSET")
    win.geometry("350x400")
    win.grab_set()

    ctk.CTkLabel(win, text="NEW ASSET ENTRY", font=("Verdana", 16, "bold"), text_color="#00d2ff").pack(pady=15)

    form_frame = ctk.CTkFrame(win, fg_color="transparent")
    form_frame.pack(pady=10, padx=30, fill="x")

    name_var = ctk.StringVar()
    price_var = ctk.StringVar()
    qty_var = ctk.StringVar()

    ctk.CTkLabel(form_frame, text="ASSET NAME").pack(anchor="w")
    ctk.CTkEntry(form_frame, textvariable=name_var).pack(fill="x", pady=(0, 10))

    ctk.CTkLabel(form_frame, text="UNIT VALUE (₹)").pack(anchor="w")
    ctk.CTkEntry(form_frame, textvariable=price_var).pack(fill="x", pady=(0, 10))

    ctk.CTkLabel(form_frame, text="INITIAL STOCK").pack(anchor="w")
    ctk.CTkEntry(form_frame, textvariable=qty_var).pack(fill="x", pady=(0, 10))

    def save_item():
        if not name_var.get() or not price_var.get() or not qty_var.get():
            messagebox.showerror("Error", "All fields are required.")
            return

        try:
            conn = get_connection()
            cur = conn.cursor()
            cur.execute(
                "INSERT INTO inventory (item_name, price, quantity) VALUES (?, ?, ?)",
                (name_var.get(), float(price_var.get()), int(qty_var.get()))
            )
            conn.commit()
            conn.close()

            messagebox.showinfo("Success", f"{name_var.get()} added to database.")
            win.destroy()

        except ValueError:
            messagebox.showerror("Error", "Invalid data format. Check price/quantity.")
        except Exception as e:
            messagebox.showerror("Database Error", f"Operation failed: {e}")

    ctk.CTkButton(win, text="SAVE ASSET", command=save_item, fg_color="#1f538d", hover_color="#00d2ff").pack(pady=15)