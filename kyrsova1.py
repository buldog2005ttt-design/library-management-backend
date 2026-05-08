import tkinter as tk
from tkinter import ttk, messagebox
import sqlite3
import hashlib

current_user = ""

def setup_database():
    conn = sqlite3.connect('kyrsovadb.db')
    cursor = conn.cursor()
    cursor.execute('''CREATE TABLE IF NOT EXISTS products (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        name TEXT NOT NULL,
                        category TEXT,
                        quantity INTEGER NOT NULL,
                        price REAL)''')
    cursor.execute('''CREATE TABLE IF NOT EXISTS users (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        username TEXT UNIQUE NOT NULL,
                        password TEXT NOT NULL)''')
    conn.commit()
    conn.close()

setup_database()

def fetch_data(search_query=""):
    conn = sqlite3.connect('kyrsovadb.db')
    cursor = conn.cursor()
    if search_query:
        cursor.execute("SELECT * FROM products WHERE name LIKE ?", ('%' + search_query + '%',))
    else:
        cursor.execute("SELECT * FROM products")
    rows = cursor.fetchall()
    conn.close()
    return rows

def insert_data(name, category, quantity, price):
    conn = sqlite3.connect('kyrsovadb.db')
    cursor = conn.cursor()
    cursor.execute("INSERT INTO products (name, category, quantity, price) VALUES (?, ?, ?, ?)", 
                   (name, category, quantity, price))
    conn.commit()
    conn.close()

def delete_data(product_ids):
    """Приймає список ID і видаляє їх з бази даних"""
    conn = sqlite3.connect('kyrsovadb.db')
    cursor = conn.cursor()
    for pid in product_ids:
        cursor.execute("DELETE FROM products WHERE id=?", (pid,))
    conn.commit()
    conn.close()

def hash_password(password):
    return hashlib.sha256(password.encode()).hexdigest()

def check_users_exist():
    conn = sqlite3.connect('kyrsovadb.db')
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) FROM users")
    count = cursor.fetchone()[0]
    conn.close()
    return count > 0

def register_user_in_db(username, password):
    conn = sqlite3.connect('kyrsovadb.db')
    cursor = conn.cursor()
    try:
        cursor.execute("INSERT INTO users (username, password) VALUES (?, ?)", 
                       (username, hash_password(password)))
        conn.commit()
        return True
    except sqlite3.IntegrityError:
        return False
    finally:
        conn.close()

def verify_login(username, password):
    conn = sqlite3.connect('kyrsovadb.db')
    cursor = conn.cursor()
    cursor.execute("SELECT password FROM users WHERE username=?", (username,))
    result = cursor.fetchone()
    conn.close()
    if result and result[0] == hash_password(password):
        return True
    return False

def update_credentials(old_username, current_password, new_username, new_password):
    conn = sqlite3.connect('kyrsovadb.db')
    cursor = conn.cursor()
    
    cursor.execute("SELECT password FROM users WHERE username=?", (old_username,))
    res = cursor.fetchone()
    if not res or res[0] != hash_password(current_password):
        conn.close()
        return False, "Невірний поточний пароль!"
        
    if new_username != old_username:
        cursor.execute("SELECT * FROM users WHERE username=?", (new_username,))
        if cursor.fetchone():
            conn.close()
            return False, "Цей логін вже зайнятий іншим користувачем!"
            
    final_password = hash_password(new_password) if new_password else res[0]
    cursor.execute("UPDATE users SET username=?, password=? WHERE username=?", 
                   (new_username, final_password, old_username))
    conn.commit()
    conn.close()
    return True, "Дані успішно оновлено!"

root = tk.Tk()
root.title("Система аудиту товарів")
root.geometry("850x600")
root.withdraw() 

def view_records(search_query=""):
    for item in tree.get_children():
        tree.delete(item)
    rows = fetch_data(search_query)
    total_sum = 0
    for row in rows:
        tree.insert("", tk.END, values=row)
        total_sum += row[3] * row[4]
    lbl_total.config(text=f"Загальна вартість товарів на складі: {total_sum:.2f} грн")

def on_search(): 
    view_records(search_entry.get())

def delete_product():
    """Функція масового видалення товарів"""
    selected_items = tree.selection() # Отримуємо кортеж усіх виділених рядків
    
    if not selected_items:
        messagebox.showwarning("Увага", "Виберіть товар(и) для видалення!")
        return
        
    count = len(selected_items)
    # Формуємо текст залежно від кількості виділених елементів
    msg = f"Ви впевнені, що хочете видалити цей товар?" if count == 1 else f"Ви впевнені, що хочете видалити ці {count} товарів?"
    
    if messagebox.askyesno("Підтвердження", msg):
        # Збираємо ID всіх виділених товарів у список
        ids_to_delete = []
        for item in selected_items:
            product_id = tree.item(item)['values'][0]
            ids_to_delete.append(product_id)
            
        delete_data(ids_to_delete)
        view_records()
        messagebox.showinfo("Успіх", f"Успішно видалено {count} товар(ів)!")

def open_add_window():
    add_win = tk.Toplevel(root)
    add_win.title("Додати новий товар")
    add_win.geometry("300x350")
    
    tk.Label(add_win, text="Назва:").pack(pady=5)
    name_e = tk.Entry(add_win); name_e.pack()
    tk.Label(add_win, text="Категорія:").pack(pady=5)
    cat_e = tk.Entry(add_win); cat_e.pack()
    tk.Label(add_win, text="Кількість:").pack(pady=5)
    qty_e = tk.Entry(add_win); qty_e.pack()
    tk.Label(add_win, text="Ціна:").pack(pady=5)
    prc_e = tk.Entry(add_win); prc_e.pack()

    def save():
        try:
            insert_data(name_e.get(), cat_e.get(), int(qty_e.get()), float(prc_e.get()))
            view_records()
            add_win.destroy()
        except ValueError:
            messagebox.showerror("Помилка", "Кількість та ціна мають бути числами.")
    tk.Button(add_win, text="Зберегти", bg="#4CAF50", fg="white", command=save).pack(pady=20)

# --- КАБІНЕТ КОРИСТУВАЧА ---
def open_profile():
    prof_win = tk.Toplevel(root)
    prof_win.title("Мій кабінет")
    prof_win.geometry("300x350")
    
    tk.Label(prof_win, text=f"Поточний користувач:\n{current_user}", font=("Arial", 11, "bold"), fg="blue").pack(pady=10)
    
    tk.Label(prof_win, text="Поточний пароль (обов'язково):").pack(pady=5)
    old_pass_e = tk.Entry(prof_win, show="*")
    old_pass_e.pack()
    
    tk.Label(prof_win, text="Новий логін (залиште старим, якщо не міняєте):").pack(pady=5)
    new_login_e = tk.Entry(prof_win)
    new_login_e.insert(0, current_user)
    new_login_e.pack()
    
    tk.Label(prof_win, text="Новий пароль (залиште пустим, якщо не міняєте):").pack(pady=5)
    new_pass_e = tk.Entry(prof_win, show="*")
    new_pass_e.pack()
    
    def save_profile():
        global current_user
        old_p = old_pass_e.get()
        new_u = new_login_e.get()
        new_p = new_pass_e.get()
        
        if not old_p:
            messagebox.showerror("Помилка", "Введіть поточний пароль для підтвердження!")
            return
        if len(new_u) < 3:
            messagebox.showerror("Помилка", "Новий логін має бути від 3 символів!")
            return
            
        success, msg = update_credentials(current_user, old_p, new_u, new_p)
        if success:
            current_user = new_u
            lbl_user_header.config(text=f"👤 {current_user}")
            messagebox.showinfo("Успіх", msg)
            prof_win.destroy()
        else:
            messagebox.showerror("Помилка", msg)
            
    tk.Button(prof_win, text="💾 Зберегти зміни", bg="#FF9800", fg="white", command=save_profile).pack(pady=20)

# --- БУДУЄМО ГОЛОВНЕ ВІКНО ---

# Шапка з кнопкою кабінету
header_frame = tk.Frame(root, bg="#e0e0e0")
header_frame.pack(fill=tk.X)

lbl_user_header = tk.Label(header_frame, text="👤 Користувач", font=("Arial", 10, "bold"), bg="#e0e0e0")
lbl_user_header.pack(side=tk.LEFT, padx=10, pady=5)

btn_profile = tk.Button(header_frame, text="⚙️ Мій кабінет", command=open_profile)
btn_profile.pack(side=tk.RIGHT, padx=10, pady=5)

# Панель пошуку
search_frame = tk.Frame(root)
search_frame.pack(pady=10, fill=tk.X, padx=20)
tk.Label(search_frame, text="Пошук:").grid(row=0, column=0, padx=5)
search_entry = tk.Entry(search_frame, width=40)
search_entry.grid(row=0, column=1, padx=5)
tk.Button(search_frame, text="🔍 Знайти", command=on_search).grid(row=0, column=2, padx=5)
tk.Button(search_frame, text="🔄 Скинути", command=lambda: (search_entry.delete(0, tk.END), view_records())).grid(row=0, column=3, padx=5)

# Таблиця (додано selectmode="extended" для масового виділення)
columns = ("ID", "Назва", "Категорія", "Кількість", "Ціна")
tree = ttk.Treeview(root, columns=columns, show="headings", selectmode="extended")
for col in columns: tree.heading(col, text=col); tree.column(col, width=100)
tree.pack(padx=20, pady=10, fill=tk.BOTH, expand=True)

lbl_total = tk.Label(root, text="Загальна вартість: 0.00 грн", font=("Arial", 11, "bold"))
lbl_total.pack(pady=5)

# Кнопки додавання/видалення
btn_frame = tk.Frame(root)
btn_frame.pack(pady=15)
tk.Button(btn_frame, text="➕ Додати", bg="#2196F3", fg="white", width=15, command=open_add_window).grid(row=0, column=0, padx=10)
tk.Button(btn_frame, text="🗑️ Видалити", bg="#f44336", fg="white", width=15, command=delete_product).grid(row=0, column=1, padx=10)

# ==========================================
# --- 5. ВІКНА АВТОРИЗАЦІЇ ТА РЕЄСТРАЦІЇ ---
# ==========================================
def show_main_app(window_to_close, username):
    global current_user
    current_user = username
    lbl_user_header.config(text=f"👤 {current_user}")
    window_to_close.destroy()
    root.deiconify()
    view_records()

def open_registration():
    reg_win = tk.Toplevel(root)
    reg_win.title("Перша реєстрація Адміністратора")
    reg_win.geometry("300x300")
    reg_win.protocol("WM_DELETE_WINDOW", lambda: root.destroy())
    
    tk.Label(reg_win, text="СТВОРЕННЯ АДМІНІСТРАТОРА", font=("Arial", 11, "bold")).pack(pady=15)
    tk.Label(reg_win, text="Вигадайте Логін:").pack(pady=5)
    login_e = tk.Entry(reg_win)
    login_e.pack()
    tk.Label(reg_win, text="Вигадайте Пароль:").pack(pady=5)
    pass_e = tk.Entry(reg_win, show="*")
    pass_e.pack()
    
    def do_register():
        u = login_e.get()
        p = pass_e.get()
        if len(u) < 3 or len(p) < 4:
            messagebox.showerror("Помилка", "Логін має бути від 3 символів, пароль від 4!")
            return
        if register_user_in_db(u, p):
            messagebox.showinfo("Успіх", "Адміністратора створено!")
            show_main_app(reg_win, u)
        else:
            messagebox.showerror("Помилка", "Помилка при створенні.")
            
    tk.Button(reg_win, text="Зареєструватись", bg="#2196F3", fg="white", command=do_register).pack(pady=20)

def open_login():
    login_win = tk.Toplevel(root)
    login_win.title("Вхід у систему")
    login_win.geometry("300x250")
    login_win.protocol("WM_DELETE_WINDOW", lambda: root.destroy())
    
    tk.Label(login_win, text="АВТОРИЗАЦІЯ", font=("Arial", 14, "bold")).pack(pady=15)
    tk.Label(login_win, text="Логін:").pack(pady=5)
    user_entry = tk.Entry(login_win)
    user_entry.pack()
    tk.Label(login_win, text="Пароль:").pack(pady=5)
    pass_entry = tk.Entry(login_win, show="*")
    pass_entry.pack()

    def check_login():
        u = user_entry.get()
        p = pass_entry.get()
        if verify_login(u, p):
            show_main_app(login_win, u)
        else:
            messagebox.showerror("Помилка", "Невірний логін або пароль!")

    tk.Button(login_win, text="Увійти", bg="#4CAF50", fg="white", command=check_login).pack(pady=20)

# ==========================================
# --- 6. ЗАПУСК ЛОГІКИ ---
# ==========================================
if not check_users_exist():
    open_registration()
else:
    open_login()

root.mainloop()