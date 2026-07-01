import tkinter as tk
from tkinter import ttk, messagebox
import sqlite3
from datetime import datetime
import os

conn = sqlite3.connect("billing.db")
cur = conn.cursor()

cur.execute("""
CREATE TABLE IF NOT EXISTS store_settings(
    id INTEGER PRIMARY KEY,
    name TEXT,
    address TEXT,
    phone TEXT,
    gst TEXT
)
""")

cur.execute("""
CREATE TABLE IF NOT EXISTS products(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT,
    rate REAL
)
""")

cur.execute("""
CREATE TABLE IF NOT EXISTS bills(
    bill_no INTEGER PRIMARY KEY AUTOINCREMENT,
    date TEXT,
    customer TEXT,
    phone TEXT,
    total REAL
)
""")

cur.execute("""
CREATE TABLE IF NOT EXISTS bill_items(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    bill_no INTEGER,
    product TEXT,
    qty INTEGER,
    rate REAL,
    amount REAL
)
""")

cur.execute("INSERT OR IGNORE INTO store_settings VALUES(1,'My Store','Store Address','Phone Number','GST Number')")
conn.commit()

items = []


# ---------- STORE SETTINGS ----------

def load_settings():
    cur.execute("SELECT name,address,phone,gst FROM store_settings WHERE id=1")
    data = cur.fetchone()

    store_name.delete(0, tk.END)
    store_address.delete(0, tk.END)
    store_phone.delete(0, tk.END)
    store_gst.delete(0, tk.END)

    store_name.insert(0, data[0])
    store_address.insert(0, data[1])
    store_phone.insert(0, data[2])
    store_gst.insert(0, data[3])

def save_settings():
    cur.execute("""
    UPDATE store_settings SET name=?, address=?, phone=?, gst=? WHERE id=1
    """, (
        store_name.get(),
        store_address.get(),
        store_phone.get(),
        store_gst.get()
    ))
    conn.commit()
    messagebox.showinfo("Saved", "Store details saved successfully")


# ---------- PRODUCT MANAGEMENT ----------

def add_product():
    name = product_name.get()
    rate = product_rate.get()

    if name == "" or rate == "":
        messagebox.showerror("Error", "Enter product name and rate")
        return

    try:
        rate = float(rate)
    except:
        messagebox.showerror("Error", "Rate must be number")
        return

    cur.execute("INSERT INTO products(name, rate) VALUES(?,?)", (name, rate))
    conn.commit()

    product_name.delete(0, tk.END)
    product_rate.delete(0, tk.END)

    load_products()
    load_product_combo()

def delete_product():
    selected = product_table.focus()
    if selected == "":
        messagebox.showerror("Error", "Select product to delete")
        return

    values = product_table.item(selected, "values")
    cur.execute("DELETE FROM products WHERE id=?", (values[0],))
    conn.commit()

    load_products()
    load_product_combo()

def load_products():
    product_table.delete(*product_table.get_children())
    cur.execute("SELECT * FROM products")
    for row in cur.fetchall():
        product_table.insert("", tk.END, values=row)

def load_product_combo():
    cur.execute("SELECT name FROM products")
    product_combo["values"] = [row[0] for row in cur.fetchall()]


# ---------- BILLING & PRINTING ----------

def get_product_rate(event=None):
    product = product_combo.get()
    cur.execute("SELECT rate FROM products WHERE name=?", (product,))
    data = cur.fetchone()

    if data:
        rate_entry.delete(0, tk.END)
        rate_entry.insert(0, data[0])

def add_bill_item():
    product = product_combo.get()
    qty = qty_entry.get()
    rate = rate_entry.get()

    if product == "" or qty == "" or rate == "":
        messagebox.showerror("Error", "Fill product, quantity and rate")
        return

    try:
        qty = int(qty)
        rate = float(rate)
    except:
        messagebox.showerror("Error", "Quantity and rate must be numbers")
        return

    amount = qty * rate
    items.append((product, qty, rate, amount))

    bill_table.insert("", tk.END, values=(len(items), product, qty, rate, amount))
    update_total()

    product_combo.set("")
    qty_entry.delete(0, tk.END)
    rate_entry.delete(0, tk.END)

def update_total():
    total = sum(i[3] for i in items)
    total_var.set(f"{total:.2f}")

def generate_bill_text(bill_no="New"):
    cur.execute("SELECT name,address,phone,gst FROM store_settings WHERE id=1")
    s = cur.fetchone()

    bill_preview.delete("1.0", tk.END)

    bill_preview.insert(tk.END, f"{s[0]}\n")
    bill_preview.insert(tk.END, f"{s[1]}\n")
    bill_preview.insert(tk.END, f"Phone: {s[2]}\n")
    bill_preview.insert(tk.END, f"GST No: {s[3]}\n")
    bill_preview.insert(tk.END, "-" * 50 + "\n")
    bill_preview.insert(tk.END, f"Bill No: {bill_no}\n")
    bill_preview.insert(tk.END, f"Date: {bill_date.get()}\n")
    bill_preview.insert(tk.END, f"Customer: {customer_name.get()}\n")
    bill_preview.insert(tk.END, f"Customer Phone: {customer_phone.get()}\n")
    bill_preview.insert(tk.END, "-" * 50 + "\n")
    bill_preview.insert(tk.END, "Sl  Particulars        Qty   Rate   Amount\n")
    bill_preview.insert(tk.END, "-" * 50 + "\n")

    for index, item in enumerate(items, start=1):
        bill_preview.insert(
            tk.END,
            f"{index:<3} {item[0]:<18} {item[1]:<5} {item[2]:<6.2f} {item[3]:.2f}\n"
        )

    bill_preview.insert(tk.END, "-" * 50 + "\n")
    bill_preview.insert(tk.END, f"Total Amount: Rs. {total_var.get()}\n")
    bill_preview.insert(tk.END, "-" * 50 + "\n")
    bill_preview.insert(tk.END, "PAID & CANCELLED\n")
    bill_preview.insert(tk.END, "Thank You! Visit Again\n")

def save_bill():
    if not items:
        messagebox.showerror("Error", "No items added")
        return

    cur.execute("""
    INSERT INTO bills(date, customer, phone, total)
    VALUES(?,?,?,?)
    """, (
        bill_date.get(),
        customer_name.get(),
        customer_phone.get(),
        float(total_var.get())
    ))

    bill_no = cur.lastrowid

    for item in items:
        cur.execute("""
        INSERT INTO bill_items(bill_no, product, qty, rate, amount)
        VALUES(?,?,?,?,?)
        """, (bill_no, item[0], item[1], item[2], item[3]))

    conn.commit()

    generate_bill_text(bill_no)

    filename = f"Bill_{bill_no}.txt"
    with open(filename, "w") as file:
        file.write(bill_preview.get("1.0", tk.END))

    messagebox.showinfo("Saved", f"Bill saved as {filename}")
    load_sales()

def print_bill():
    if bill_preview.get("1.0", tk.END).strip() == "":
        generate_bill_text()

    filename = "print_bill.txt"
    with open(filename, "w") as file:
        file.write(bill_preview.get("1.0", tk.END))

    try:
        os.startfile(filename, "print")
    except:
        messagebox.showinfo("Print", "Open print_bill.txt and press Ctrl + P")

def new_bill():
    items.clear()
    bill_table.delete(*bill_table.get_children())

    customer_name.delete(0, tk.END)
    customer_phone.delete(0, tk.END)

    product_combo.set("")
    qty_entry.delete(0, tk.END)
    rate_entry.delete(0, tk.END)

    bill_date.delete(0, tk.END)
    bill_date.insert(0, datetime.now().strftime("%d-%m-%Y"))

    bill_preview.delete("1.0", tk.END)
    total_var.set("0.00")


# ---------- SALES HISTORY ----------

def load_sales():
    sales_table.delete(*sales_table.get_children())
    cur.execute("SELECT bill_no,date,customer,phone,total FROM bills ORDER BY bill_no DESC")
    for row in cur.fetchall():
        sales_table.insert("", tk.END, values=row)

def daily_report():
    date = report_date.get()

    cur.execute("SELECT COUNT(*), SUM(total) FROM bills WHERE date=?", (date,))
    count, total = cur.fetchone()

    if total is None:
        total = 0

    messagebox.showinfo(
        "Sales Report",
        f"Date: {date}\nTotal Bills: {count}\nTotal Sales: Rs. {total:.2f}"
    )


# ---------- GUI ----------

root = tk.Tk()
root.title("Store Billing Software")
root.geometry("1050x720")

tk.Label(root, text="STORE BILLING SOFTWARE", font=("Arial", 24, "bold")).pack(pady=5)

notebook = ttk.Notebook(root)
notebook.pack(fill="both", expand=True)


# MODULE 1: STORE SETTINGS

settings_frame = tk.Frame(notebook)
notebook.add(settings_frame, text="Store Settings")

tk.Label(settings_frame, text="Store Name").grid(row=0, column=0, padx=20, pady=15)
store_name = tk.Entry(settings_frame, width=50)
store_name.grid(row=0, column=1)

tk.Label(settings_frame, text="Address").grid(row=1, column=0, padx=20, pady=15)
store_address = tk.Entry(settings_frame, width=50)
store_address.grid(row=1, column=1)

tk.Label(settings_frame, text="Phone").grid(row=2, column=0, padx=20, pady=15)
store_phone = tk.Entry(settings_frame, width=50)
store_phone.grid(row=2, column=1)

tk.Label(settings_frame, text="GST Number").grid(row=3, column=0, padx=20, pady=15)
store_gst = tk.Entry(settings_frame, width=50)
store_gst.grid(row=3, column=1)

tk.Button(settings_frame, text="Save Store Settings", command=save_settings, width=25).grid(row=4, column=1, pady=20)


# MODULE 2: PRODUCT MANAGEMENT

product_frame = tk.Frame(notebook)
notebook.add(product_frame, text="Product Management")

tk.Label(product_frame, text="Product Name").grid(row=0, column=0, padx=10, pady=10)
product_name = tk.Entry(product_frame, width=30)
product_name.grid(row=0, column=1)

tk.Label(product_frame, text="Rate").grid(row=0, column=2, padx=10)
product_rate = tk.Entry(product_frame, width=15)
product_rate.grid(row=0, column=3)

tk.Button(product_frame, text="Add Product", command=add_product).grid(row=0, column=4, padx=10)
tk.Button(product_frame, text="Delete Product", command=delete_product).grid(row=0, column=5, padx=10)

product_table = ttk.Treeview(product_frame, columns=("ID", "Name", "Rate"), show="headings")
product_table.heading("ID", text="ID")
product_table.heading("Name", text="Product Name")
product_table.heading("Rate", text="Rate")

product_table.column("ID", width=80)
product_table.column("Name", width=400)
product_table.column("Rate", width=150)

product_table.grid(row=1, column=0, columnspan=6, padx=20, pady=20)


# MODULE 3: BILLING & PRINTING

billing_frame = tk.Frame(notebook)
notebook.add(billing_frame, text="Billing & Printing")

tk.Label(billing_frame, text="Date").grid(row=0, column=0, padx=10, pady=10)
bill_date = tk.Entry(billing_frame, width=20)
bill_date.grid(row=0, column=1)
bill_date.insert(0, datetime.now().strftime("%d-%m-%Y"))

tk.Label(billing_frame, text="Customer Name").grid(row=0, column=2, padx=10)
customer_name = tk.Entry(billing_frame, width=25)
customer_name.grid(row=0, column=3)

tk.Label(billing_frame, text="Customer Phone").grid(row=0, column=4, padx=10)
customer_phone = tk.Entry(billing_frame, width=20)
customer_phone.grid(row=0, column=5)

tk.Label(billing_frame, text="Product").grid(row=1, column=0, padx=10)
product_combo = ttk.Combobox(billing_frame, width=25)
product_combo.grid(row=1, column=1)
product_combo.bind("<<ComboboxSelected>>", get_product_rate)

tk.Label(billing_frame, text="Qty").grid(row=1, column=2)
qty_entry = tk.Entry(billing_frame, width=10)
qty_entry.grid(row=1, column=3)

tk.Label(billing_frame, text="Rate").grid(row=1, column=4)
rate_entry = tk.Entry(billing_frame, width=10)
rate_entry.grid(row=1, column=5)

tk.Button(billing_frame, text="Add Item", command=add_bill_item).grid(row=1, column=6, padx=10)

bill_table = ttk.Treeview(
    billing_frame,
    columns=("Sl", "Product", "Qty", "Rate", "Amount"),
    show="headings"
)

for col in ("Sl", "Product", "Qty", "Rate", "Amount"):
    bill_table.heading(col, text=col)

bill_table.grid(row=2, column=0, columnspan=7, padx=20, pady=15)

total_var = tk.StringVar(value="0.00")

tk.Label(billing_frame, text="Total: Rs.", font=("Arial", 14, "bold")).grid(row=3, column=4)
tk.Label(billing_frame, textvariable=total_var, font=("Arial", 14, "bold")).grid(row=3, column=5)

tk.Button(billing_frame, text="Generate Bill", command=generate_bill_text).grid(row=4, column=1, pady=10)
tk.Button(billing_frame, text="Save Bill", command=save_bill).grid(row=4, column=2)
tk.Button(billing_frame, text="Print Bill", command=print_bill).grid(row=4, column=3)
tk.Button(billing_frame, text="New Bill", command=new_bill).grid(row=4, column=4)

bill_preview = tk.Text(billing_frame, height=16, width=110)
bill_preview.grid(row=5, column=0, columnspan=7, padx=20, pady=10)


# MODULE 4: SALES HISTORY & REPORTS

sales_frame = tk.Frame(notebook)
notebook.add(sales_frame, text="Sales History & Reports")

tk.Label(sales_frame, text="Report Date").pack(pady=5)
report_date = tk.Entry(sales_frame)
report_date.pack()
report_date.insert(0, datetime.now().strftime("%d-%m-%Y"))

tk.Button(sales_frame, text="Daily Report", command=daily_report).pack(pady=5)
tk.Button(sales_frame, text="Refresh Sales History", command=load_sales).pack(pady=5)

sales_table = ttk.Treeview(
    sales_frame,
    columns=("Bill No", "Date", "Customer", "Phone", "Total"),
    show="headings"
)

for col in ("Bill No", "Date", "Customer", "Phone", "Total"):
    sales_table.heading(col, text=col)

sales_table.pack(fill="both", expand=True, padx=20, pady=20)


load_settings()
load_products()
load_product_combo()
load_sales()

root.mainloop()