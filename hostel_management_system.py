"""
HOSTEL MANAGEMENT SYSTEM  (single file - Python + Tkinter + SQLite)

HOW TO RUN (VS Code):
    1. Open this file in VS Code and press the Run (play) button, or in the terminal:
           python hostel_management_system.py
    2. No extra packages needed. The database file hostel.db is created next to this file.
       (Ubuntu/Debian only: sudo apt install python3-tk)

SUGGESTED WORKFLOW:
    ROOM (add rooms) -> STUDENT (register) -> ALLOCATION (assign room)
    -> FEES (record payment) -> COMPLAINTS -> DETAILS (summary report)

FILE LAYOUT:
    1. Database helpers      4. Allocation window     7. Details / summary window
    2. UI helpers            5. Fees window           8. Developer window
    3. Student & Room        6. Complaints window     9. Main menu window
"""

import os
import sqlite3
from datetime import date, datetime
from tkinter import *
from tkinter import ttk, messagebox


# ==========================================================================
# 1. DATABASE HELPERS
# ==========================================================================


DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "hostel.db")

def db_connect():
    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON")
    return conn

def db_fetch(sql, params=()):
    """Run a SELECT and return all rows as a list of tuples."""
    conn = db_connect()
    try:
        return conn.execute(sql, params).fetchall()
    finally:
        conn.close()

def db_scalar(sql, params=()):
    """Run a SELECT that returns one value (e.g. COUNT) and return it."""
    rows = db_fetch(sql, params)
    return rows[0][0] if rows else None

def db_run(sql, params=()):
    """Run INSERT / UPDATE / DELETE and commit. Returns the last row id."""
    conn = db_connect()
    try:
        with conn:
            cur = conn.execute(sql, params)
            return cur.lastrowid
    finally:
        conn.close()

def db_init_db():
    conn = db_connect()
    with conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS rooms (
                id         INTEGER PRIMARY KEY AUTOINCREMENT,
                room_no    TEXT UNIQUE NOT NULL,
                room_type  TEXT NOT NULL,
                capacity   INTEGER NOT NULL CHECK (capacity > 0),
                fee        REAL NOT NULL CHECK (fee >= 0),
                facilities TEXT
            );

            CREATE TABLE IF NOT EXISTS students (
                id           INTEGER PRIMARY KEY AUTOINCREMENT,
                name         TEXT NOT NULL,
                gender       TEXT,
                mobile       TEXT NOT NULL,
                email        TEXT,
                department   TEXT,
                id_number    TEXT,
                guardian     TEXT,
                address      TEXT,
                room_id      INTEGER,
                allocated_on TEXT,
                FOREIGN KEY (room_id) REFERENCES rooms(id) ON DELETE SET NULL
            );

            CREATE TABLE IF NOT EXISTS payments (
                id         INTEGER PRIMARY KEY AUTOINCREMENT,
                student_id INTEGER NOT NULL,
                month      TEXT NOT NULL,
                amount     REAL NOT NULL,
                mode       TEXT,
                paid_on    TEXT NOT NULL,
                FOREIGN KEY (student_id) REFERENCES students(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS complaints (
                id         INTEGER PRIMARY KEY AUTOINCREMENT,
                student_id INTEGER NOT NULL,
                category   TEXT,
                details    TEXT NOT NULL,
                status     TEXT NOT NULL DEFAULT 'Open',
                created_on TEXT NOT NULL,
                FOREIGN KEY (student_id) REFERENCES students(id) ON DELETE CASCADE
            );
            """
        )
    conn.close()


# ==========================================================================
# 2. UI HELPERS (shared look)
# ==========================================================================

ui_BG = "#708090"        # slate grey (title bars)
ui_FG = "#0C090A"
ui_BTN_BG = "black"
ui_BTN_FG = "gold"
ui_WINDOW_SIZE = "1125x520+232+120"
ui_WINDOW_W = 1125

def ui_title_bar(root, text, width=ui_WINDOW_W, height=50, size=18):
    lbl = Label(root, text=text, font=("times new roman", size, "bold"),
                bg=ui_BG, fg=ui_FG, bd=4, relief=RIDGE)
    lbl.place(x=0, y=0, width=width, height=height)
    return lbl

def ui_left_frame(root, text, width=425, height=460):
    frame = LabelFrame(root, bd=2, relief=RIDGE, text=text,
                       font=("times new roman", 12, "bold"), padx=2)
    frame.place(x=5, y=50, width=width, height=height)
    return frame

def ui_right_frame(root, text, x=435, width=685, height=460):
    frame = LabelFrame(root, bd=2, relief=RIDGE, text=text,
                       font=("times new roman", 12, "bold"), padx=2)
    frame.place(x=x, y=50, width=width, height=height)
    return frame

def ui_add_field(parent, row, text, var, kind="entry", values=None, width=26):
    """Add 'Label + input' on one grid row. kind: entry | readonly | combo"""
    Label(parent, text=text, font=("arial", 12, "bold"), padx=2, pady=6).grid(
        row=row, column=0, sticky=W)
    if kind == "combo":
        widget = ttk.Combobox(parent, textvariable=var, width=width,
                              font=("arial", 12, "bold"), state="readonly")
        widget["values"] = values or ()
    elif kind == "readonly":
        widget = ttk.Entry(parent, textvariable=var, width=width,
                           state="readonly", font=("arial", 13, "bold"))
    else:
        widget = ttk.Entry(parent, textvariable=var, width=width,
                           font=("arial", 13, "bold"))
    widget.grid(row=row, column=1)
    return widget

def ui_button_row(parent, specs, y, width=414, height=40):
    """specs = [("Add", self.add), ("Update", self.update), ...]"""
    frame = Frame(parent, bd=2, relief=RIDGE)
    frame.place(x=0, y=y, width=width, height=height)
    for i, (text, cmd) in enumerate(specs):
        Button(frame, text=text, command=cmd, font=("arial", 12, "bold"),
               bg=ui_BTN_BG, fg=ui_BTN_FG, width=10).grid(row=0, column=i, padx=1)
    return frame

def ui_search_bar(parent, options, search_cmd, show_all_cmd):
    """Search row (combo + entry + 2 buttons). Returns (var_by, var_text)."""
    var_by, var_text = StringVar(), StringVar()
    bar = Frame(parent)
    bar.place(x=0, y=0, width=670, height=40)
    Label(bar, text="Search By", font=("arial", 12, "bold"), bg=ui_BG, fg="white",
          padx=4).grid(row=0, column=0, padx=2, pady=4)
    combo = ttk.Combobox(bar, textvariable=var_by, width=14,
                         font=("arial", 12, "bold"), state="readonly")
    combo["values"] = options
    combo.current(0)
    combo.grid(row=0, column=1, padx=2)
    ttk.Entry(bar, textvariable=var_text, width=18,
              font=("arial", 13, "bold")).grid(row=0, column=2, padx=2)
    Button(bar, text="Search", command=search_cmd, font=("arial", 11, "bold"),
           bg=ui_BTN_BG, fg=ui_BTN_FG, width=8).grid(row=0, column=3, padx=2)
    Button(bar, text="Show All", command=show_all_cmd, font=("arial", 11, "bold"),
           bg=ui_BTN_BG, fg=ui_BTN_FG, width=8).grid(row=0, column=4, padx=2)
    return var_by, var_text

def ui_make_table(parent, columns, widths, y=45, width=670, height=385):
    """Scrollable table (Treeview). Returns the tree."""
    frame = Frame(parent, bd=2, relief=RIDGE)
    frame.place(x=0, y=y, width=width, height=height)
    sx = ttk.Scrollbar(frame, orient=HORIZONTAL)
    sy = ttk.Scrollbar(frame, orient=VERTICAL)
    tree = ttk.Treeview(frame, columns=columns, show="headings",
                        xscrollcommand=sx.set, yscrollcommand=sy.set)
    sx.pack(side=BOTTOM, fill=X)
    sy.pack(side=RIGHT, fill=Y)
    sx.config(command=tree.xview)
    sy.config(command=tree.yview)
    tree.pack(fill=BOTH, expand=1)
    for col, w in zip(columns, widths):
        tree.heading(col, text=col)
        tree.column(col, width=w, anchor=W)
    return tree

def ui_fill_table(tree, rows):
    tree.delete(*tree.get_children())
    for row in rows:
        tree.insert("", END, values=row)

def ui_selected_id(tree):
    """ID (first column) of the highlighted row, or None."""
    focus = tree.focus()
    if not focus:
        return None
    return tree.item(focus)["values"][0]


# ==========================================================================
# 3a. STUDENT WINDOW
# ==========================================================================

STUDENT_SEARCH = {
    "Name": "s.name",
    "Mobile": "s.mobile",
    "Department": "s.department",
    "Student ID": "CAST(s.id AS TEXT)",
}

class StudentWindow:
    def __init__(self, root):
        self.root = root
        self.root.title("Student Details")
        self.root.geometry(ui_WINDOW_SIZE)

        # ---------------------- variables ----------------------
        self.var_id = StringVar()
        self.var_name = StringVar()
        self.var_gender = StringVar()
        self.var_mobile = StringVar()
        self.var_email = StringVar()
        self.var_dept = StringVar()
        self.var_idnum = StringVar()
        self.var_guardian = StringVar()
        self.var_address = StringVar()

        ui_title_bar(self.root, "STUDENT DETAILS")

        # ---------------------- left form ----------------------
        left = ui_left_frame(self.root, "Add / Edit Student")
        ui_add_field(left, 0, "Student ID", self.var_id, "readonly")
        ui_add_field(left, 1, "Full Name", self.var_name)
        ui_add_field(left, 2, "Gender", self.var_gender, "combo", ("Male", "Female", "Other"))
        ui_add_field(left, 3, "Mobile Number", self.var_mobile)
        ui_add_field(left, 4, "Email", self.var_email)
        ui_add_field(left, 5, "Department", self.var_dept)
        ui_add_field(left, 6, "CNIC / ID Number", self.var_idnum)
        ui_add_field(left, 7, "Guardian Name", self.var_guardian)
        ui_add_field(left, 8, "Address", self.var_address)
        ui_button_row(left, [("Add", self.add_data), ("Update", self.update),
                             ("Delete", self.delete), ("Reset", self.reset)], y=385)

        # ---------------------- right table ----------------------
        right = ui_right_frame(self.root, "View Details & Search")
        self.var_by, self.var_search = ui_search_bar(
            right, list(STUDENT_SEARCH), self.search, self.fetch_data)
        self.tree = ui_make_table(
            right,
            ("ID", "Name", "Gender", "Mobile", "Department", "Guardian", "Room"),
            (45, 140, 65, 100, 110, 120, 70))
        self.tree.bind("<ButtonRelease-1>", self.get_cursor)

        self.reset()
        self.fetch_data()

    # ------------------------------------------------------------
    def validate(self):
        if not self.var_name.get().strip():
            messagebox.showerror("Error", "Full name is required", parent=self.root)
            return False
        mobile = self.var_mobile.get().strip()
        if not mobile.isdigit() or not 10 <= len(mobile) <= 13:
            messagebox.showerror("Error", "Enter a valid mobile number (10-13 digits)",
                                 parent=self.root)
            return False
        return True

    def values(self):
        return (self.var_name.get().strip(), self.var_gender.get(),
                self.var_mobile.get().strip(), self.var_email.get().strip(),
                self.var_dept.get().strip(), self.var_idnum.get().strip(),
                self.var_guardian.get().strip(), self.var_address.get().strip())

    def add_data(self):
        if not self.validate():
            return
        db_run("""INSERT INTO students
                  (name, gender, mobile, email, department, id_number, guardian, address)
                  VALUES (?,?,?,?,?,?,?,?)""", self.values())
        self.fetch_data()
        self.reset()
        messagebox.showinfo("Success", "Student has been added", parent=self.root)

    def update(self):
        if not self.var_id.get():
            messagebox.showerror("Error", "Select a student from the table first",
                                 parent=self.root)
            return
        if not self.validate():
            return
        db_run("""UPDATE students SET name=?, gender=?, mobile=?, email=?, department=?,
                  id_number=?, guardian=?, address=? WHERE id=?""",
               self.values() + (int(self.var_id.get()),))
        self.fetch_data()
        messagebox.showinfo("Update", "Student details updated", parent=self.root)

    def delete(self):
        if not self.var_id.get():
            messagebox.showerror("Error", "Select a student from the table first",
                                 parent=self.root)
            return
        if messagebox.askyesno("Hostel Management",
                               "Delete this student?\nTheir payments and complaints "
                               "will be deleted too.", parent=self.root):
            db_run("DELETE FROM students WHERE id=?", (int(self.var_id.get()),))
            self.fetch_data()
            self.reset()

    def reset(self):
        for var in (self.var_id, self.var_name, self.var_mobile, self.var_email,
                    self.var_dept, self.var_idnum, self.var_guardian, self.var_address):
            var.set("")
        self.var_gender.set("Male")

    def fetch_data(self):
        self.var_search.set("")
        self.load("")

    def search(self):
        self.load(self.var_search.get().strip())

    def load(self, keyword):
        sql = """SELECT s.id, s.name, s.gender, s.mobile, s.department, s.guardian,
                        IFNULL(r.room_no, '-')
                 FROM students s LEFT JOIN rooms r ON r.id = s.room_id"""
        params = ()
        if keyword:
            sql += f" WHERE {STUDENT_SEARCH[self.var_by.get()]} LIKE ?"
            params = (f"%{keyword}%",)
        sql += " ORDER BY s.id DESC"
        ui_fill_table(self.tree, db_fetch(sql, params))

    def get_cursor(self, event=""):
        sid = ui_selected_id(self.tree)
        if sid is None:
            return
        # Read from the database (not the table) so values like 0300... keep their zero
        row = db_fetch("""SELECT id, name, gender, mobile, email, department, id_number,
                          guardian, address FROM students WHERE id=?""", (sid,))
        if row:
            r = ["" if v is None else str(v) for v in row[0]]
            self.var_id.set(r[0]); self.var_name.set(r[1]); self.var_gender.set(r[2])
            self.var_mobile.set(r[3]); self.var_email.set(r[4]); self.var_dept.set(r[5])
            self.var_idnum.set(r[6]); self.var_guardian.set(r[7]); self.var_address.set(r[8])


# ==========================================================================
# 3b. ROOM WINDOW
# ==========================================================================

ROOM_SEARCH = {
    "Room No": "r.room_no",
    "Room Type": "r.room_type",
    "Room ID": "CAST(r.id AS TEXT)",
}

class RoomWindow:
    def __init__(self, root):
        self.root = root
        self.root.title("Room Details")
        self.root.geometry(ui_WINDOW_SIZE)

        self.var_id = StringVar()
        self.var_room_no = StringVar()
        self.var_type = StringVar()
        self.var_capacity = StringVar()
        self.var_fee = StringVar()
        self.var_facilities = StringVar()

        ui_title_bar(self.root, "ROOM DETAILS")

        left = ui_left_frame(self.root, "Add / Edit Room")
        ui_add_field(left, 0, "Room ID", self.var_id, "readonly")
        ui_add_field(left, 1, "Room Number", self.var_room_no)
        ui_add_field(left, 2, "Room Type", self.var_type, "combo",
                     ("Single", "Double", "Triple", "Dormitory"))
        ui_add_field(left, 3, "Capacity (Beds)", self.var_capacity)
        ui_add_field(left, 4, "Monthly Fee", self.var_fee)
        ui_add_field(left, 5, "Facilities", self.var_facilities, "combo",
                     ("Basic", "Attached Bath", "AC", "AC + Attached Bath"))
        ui_button_row(left, [("Add", self.add_data), ("Update", self.update),
                             ("Delete", self.delete), ("Reset", self.reset)], y=250)

        right = ui_right_frame(self.root, "View Rooms & Search")
        self.var_by, self.var_search = ui_search_bar(
            right, list(ROOM_SEARCH), self.search, self.fetch_data)
        self.tree = ui_make_table(
            right,
            ("ID", "Room No", "Type", "Capacity", "Occupied", "Vacant", "Fee", "Facilities"),
            (40, 75, 80, 70, 70, 60, 70, 140))
        self.tree.bind("<ButtonRelease-1>", self.get_cursor)

        self.reset()
        self.fetch_data()

    # ------------------------------------------------------------
    def validate(self):
        if not self.var_room_no.get().strip():
            messagebox.showerror("Error", "Room number is required", parent=self.root)
            return None
        try:
            capacity = int(self.var_capacity.get())
            fee = float(self.var_fee.get())
            if capacity < 1 or fee < 0:
                raise ValueError
        except ValueError:
            messagebox.showerror("Error", "Capacity must be a whole number (1 or more)\n"
                                 "and fee must be a valid amount", parent=self.root)
            return None
        return capacity, fee

    def add_data(self):
        result = self.validate()
        if not result:
            return
        capacity, fee = result
        try:
            db_run("""INSERT INTO rooms (room_no, room_type, capacity, fee, facilities)
                      VALUES (?,?,?,?,?)""",
                   (self.var_room_no.get().strip(), self.var_type.get(), capacity, fee,
                    self.var_facilities.get()))
        except sqlite3.IntegrityError:
            messagebox.showerror("Error", "That room number already exists", parent=self.root)
            return
        self.fetch_data()
        self.reset()
        messagebox.showinfo("Success", "Room has been added", parent=self.root)

    def update(self):
        if not self.var_id.get():
            messagebox.showerror("Error", "Select a room from the table first",
                                 parent=self.root)
            return
        result = self.validate()
        if not result:
            return
        capacity, fee = result
        rid = int(self.var_id.get())
        occupied = db_scalar("SELECT COUNT(*) FROM students WHERE room_id=?", (rid,))
        if capacity < occupied:
            messagebox.showerror("Error", f"{occupied} students already live in this room.\n"
                                 "Capacity cannot be lower than that.", parent=self.root)
            return
        try:
            db_run("""UPDATE rooms SET room_no=?, room_type=?, capacity=?, fee=?, facilities=?
                      WHERE id=?""",
                   (self.var_room_no.get().strip(), self.var_type.get(), capacity, fee,
                    self.var_facilities.get(), rid))
        except sqlite3.IntegrityError:
            messagebox.showerror("Error", "That room number already exists", parent=self.root)
            return
        self.fetch_data()
        messagebox.showinfo("Update", "Room details updated", parent=self.root)

    def delete(self):
        if not self.var_id.get():
            messagebox.showerror("Error", "Select a room from the table first",
                                 parent=self.root)
            return
        rid = int(self.var_id.get())
        if db_scalar("SELECT COUNT(*) FROM students WHERE room_id=?", (rid,)):
            messagebox.showerror("Error", "Students still live in this room.\n"
                                 "Vacate them first.", parent=self.root)
            return
        if messagebox.askyesno("Hostel Management", "Delete this room?", parent=self.root):
            db_run("DELETE FROM rooms WHERE id=?", (rid,))
            self.fetch_data()
            self.reset()

    def reset(self):
        for var in (self.var_id, self.var_room_no, self.var_capacity, self.var_fee):
            var.set("")
        self.var_type.set("Double")
        self.var_facilities.set("Basic")

    def fetch_data(self):
        self.var_search.set("")
        self.load("")

    def search(self):
        self.load(self.var_search.get().strip())

    def load(self, keyword):
        sql = """SELECT r.id, r.room_no, r.room_type, r.capacity, COUNT(s.id),
                        r.capacity - COUNT(s.id), r.fee, r.facilities
                 FROM rooms r LEFT JOIN students s ON s.room_id = r.id"""
        params = ()
        if keyword:
            sql += f" WHERE {ROOM_SEARCH[self.var_by.get()]} LIKE ?"
            params = (f"%{keyword}%",)
        sql += " GROUP BY r.id ORDER BY r.room_no"
        ui_fill_table(self.tree, db_fetch(sql, params))

    def get_cursor(self, event=""):
        rid = ui_selected_id(self.tree)
        if rid is None:
            return
        row = db_fetch("""SELECT id, room_no, room_type, capacity, fee, facilities
                          FROM rooms WHERE id=?""", (rid,))
        if row:
            r = ["" if v is None else str(v) for v in row[0]]
            self.var_id.set(r[0]); self.var_room_no.set(r[1]); self.var_type.set(r[2])
            self.var_capacity.set(r[3]); self.var_fee.set(r[4]); self.var_facilities.set(r[5])


# ==========================================================================
# 4. ALLOCATION WINDOW
# ==========================================================================

class AllocationWindow:
    def __init__(self, root):
        self.root = root
        self.root.title("Room Allocation")
        self.root.geometry(ui_WINDOW_SIZE)

        self.var_student = StringVar()
        self.var_current = StringVar()
        self.var_room = StringVar()
        self.var_fee = StringVar()
        self.student_map = {}
        self.room_map = {}

        ui_title_bar(self.root, "ROOM ALLOCATION")

        left = ui_left_frame(self.root, "Allocate / Vacate Room")
        self.combo_student = ui_add_field(left, 0, "Select Student", self.var_student, "combo")
        self.combo_student.bind("<<ComboboxSelected>>", self.on_student_selected)
        ui_add_field(left, 1, "Current Room", self.var_current, "readonly")
        self.combo_room = ui_add_field(left, 2, "Available Room", self.var_room, "combo")
        self.combo_room.bind("<<ComboboxSelected>>", self.on_room_selected)
        ui_add_field(left, 3, "Monthly Fee", self.var_fee, "readonly")
        ui_button_row(left, [("Allocate", self.allocate), ("Vacate", self.vacate),
                             ("Reset", self.reset)], y=200)

        right = ui_right_frame(self.root, "Current Allocations")
        self.tree = ui_make_table(
            right, ("ID", "Student", "Room", "Type", "Fee", "Allocated On"),
            (45, 170, 80, 90, 90, 110), y=5, height=420)
        self.tree.bind("<ButtonRelease-1>", self.get_cursor)

        self.reload()

    # ------------------------------------------------------------
    def reload(self):
        students = db_fetch("SELECT id, name FROM students ORDER BY name")
        self.student_map = {f"{r[0]} - {r[1]}": r[0] for r in students}
        self.combo_student["values"] = list(self.student_map)

        rooms = db_fetch("""SELECT r.id, r.room_no, r.capacity - COUNT(s.id) AS vacant, r.fee
                            FROM rooms r LEFT JOIN students s ON s.room_id = r.id
                            GROUP BY r.id HAVING vacant > 0 ORDER BY r.room_no""")
        self.room_map = {f"Room {r[1]} ({r[2]} vacant)": (r[0], r[3]) for r in rooms}
        self.combo_room["values"] = list(self.room_map)

        ui_fill_table(self.tree, db_fetch("""
            SELECT s.id, s.name, r.room_no, r.room_type, r.fee, IFNULL(s.allocated_on, '-')
            FROM students s JOIN rooms r ON r.id = s.room_id ORDER BY r.room_no, s.name"""))

    def on_student_selected(self, event=None):
        sid = self.student_map.get(self.var_student.get())
        room = db_fetch("""SELECT r.room_no FROM students s JOIN rooms r ON r.id = s.room_id
                           WHERE s.id=?""", (sid,))
        self.var_current.set(room[0][0] if room else "Not allocated")

    def on_room_selected(self, event=None):
        info = self.room_map.get(self.var_room.get())
        self.var_fee.set(f"{info[1]:.2f}" if info else "")

    def allocate(self):
        sid = self.student_map.get(self.var_student.get())
        info = self.room_map.get(self.var_room.get())
        if not sid or not info:
            messagebox.showerror("Error", "Select a student and an available room",
                                 parent=self.root)
            return
        room_id = info[0]
        if db_scalar("SELECT room_id FROM students WHERE id=?", (sid,)):
            messagebox.showerror("Error", "This student already has a room.\n"
                                 "Vacate the room first.", parent=self.root)
            return
        occupied = db_scalar("SELECT COUNT(*) FROM students WHERE room_id=?", (room_id,))
        capacity = db_scalar("SELECT capacity FROM rooms WHERE id=?", (room_id,))
        if occupied >= capacity:
            messagebox.showerror("Error", "That room is full", parent=self.root)
            self.reload()
            return
        db_run("UPDATE students SET room_id=?, allocated_on=? WHERE id=?",
               (room_id, date.today().isoformat(), sid))
        messagebox.showinfo("Success", "Room allocated successfully", parent=self.root)
        self.reset()

    def vacate(self):
        sid = self.student_map.get(self.var_student.get())
        if not sid:
            messagebox.showerror("Error", "Select a student first", parent=self.root)
            return
        if not db_scalar("SELECT room_id FROM students WHERE id=?", (sid,)):
            messagebox.showerror("Error", "This student has no room", parent=self.root)
            return
        if messagebox.askyesno("Hostel Management", "Vacate this student's room?",
                               parent=self.root):
            db_run("UPDATE students SET room_id=NULL, allocated_on=NULL WHERE id=?", (sid,))
            self.reset()

    def reset(self):
        self.var_student.set("")
        self.var_current.set("")
        self.var_room.set("")
        self.var_fee.set("")
        self.reload()

    def get_cursor(self, event=""):
        sid = ui_selected_id(self.tree)
        if sid is None:
            return
        for label, value in self.student_map.items():
            if value == sid:
                self.var_student.set(label)
                self.on_student_selected()
                break


# ==========================================================================
# 5. FEES WINDOW
# ==========================================================================

class FeeWindow:
    def __init__(self, root):
        self.root = root
        self.root.title("Fee Payments")
        self.root.geometry(ui_WINDOW_SIZE)

        self.var_student = StringVar()
        self.var_room = StringVar()
        self.var_month = StringVar()
        self.var_amount = StringVar()
        self.var_mode = StringVar()
        self.student_map = {}
        self.student_fee = {}

        ui_title_bar(self.root, "FEE PAYMENTS")

        left = ui_left_frame(self.root, "Record Payment")
        self.combo_student = ui_add_field(left, 0, "Select Student", self.var_student, "combo")
        self.combo_student.bind("<<ComboboxSelected>>", self.on_student_selected)
        ui_add_field(left, 1, "Room", self.var_room, "readonly")
        ui_add_field(left, 2, "Month (YYYY-MM)", self.var_month)
        ui_add_field(left, 3, "Amount", self.var_amount)
        ui_add_field(left, 4, "Payment Mode", self.var_mode, "combo",
                     ("Cash", "Bank Transfer", "Easypaisa / JazzCash", "Card"))
        ui_button_row(left, [("Pay", self.pay), ("Delete", self.delete),
                             ("Reset", self.reset)], y=250)

        right = ui_right_frame(self.root, "Payments")
        bar = Frame(right)
        bar.place(x=0, y=0, width=670, height=40)
        Button(bar, text="All Payments", command=self.show_all, font=("arial", 11, "bold"),
               bg=ui_BTN_BG, fg=ui_BTN_FG, width=14).grid(row=0, column=0, padx=3, pady=4)
        Button(bar, text="Unpaid for Month", command=self.show_unpaid,
               font=("arial", 11, "bold"), bg=ui_BTN_BG, fg=ui_BTN_FG,
               width=16).grid(row=0, column=1, padx=3, pady=4)
        Label(bar, text="(uses the month typed on the left)",
              font=("arial", 10, "italic")).grid(row=0, column=2, padx=6)
        self.tree = ui_make_table(
            right, ("Pay ID", "Student", "Room", "Month", "Amount", "Paid On", "Status"),
            (55, 150, 70, 80, 90, 100, 80))
        self.tree.bind("<ButtonRelease-1>", self.get_cursor)

        self.reset()

    # ------------------------------------------------------------
    def reload_students(self):
        rows = db_fetch("""SELECT s.id, s.name, IFNULL(r.room_no, '-'), IFNULL(r.fee, 0)
                           FROM students s LEFT JOIN rooms r ON r.id = s.room_id
                           ORDER BY s.name""")
        self.student_map = {f"{r[0]} - {r[1]}": r[0] for r in rows}
        self.student_fee = {r[0]: (r[2], r[3]) for r in rows}
        self.combo_student["values"] = list(self.student_map)

    def on_student_selected(self, event=None):
        sid = self.student_map.get(self.var_student.get())
        room, fee = self.student_fee.get(sid, ("-", 0))
        self.var_room.set(room)
        self.var_amount.set(f"{fee:.2f}")

    def month_ok(self):
        try:
            datetime.strptime(self.var_month.get().strip(), "%Y-%m")
            return True
        except ValueError:
            messagebox.showerror("Error", "Month must look like 2026-12", parent=self.root)
            return False

    def pay(self):
        sid = self.student_map.get(self.var_student.get())
        if not sid:
            messagebox.showerror("Error", "Select a student first", parent=self.root)
            return
        if not self.month_ok():
            return
        month = self.var_month.get().strip()
        try:
            amount = float(self.var_amount.get())
            if amount <= 0:
                raise ValueError
        except ValueError:
            messagebox.showerror("Error", "Enter a valid amount", parent=self.root)
            return
        if db_scalar("SELECT COUNT(*) FROM payments WHERE student_id=? AND month=?",
                     (sid, month)):
            messagebox.showerror("Error", f"Fee for {month} is already paid", parent=self.root)
            return
        db_run("""INSERT INTO payments (student_id, month, amount, mode, paid_on)
                  VALUES (?,?,?,?,?)""",
               (sid, month, amount, self.var_mode.get(), date.today().isoformat()))
        messagebox.showinfo("Success", "Payment recorded", parent=self.root)
        self.show_all()

    def delete(self):
        focus = self.tree.focus()
        if not focus:
            messagebox.showerror("Error", "Select a payment from the table", parent=self.root)
            return
        values = self.tree.item(focus)["values"]
        if values[6] != "PAID":
            messagebox.showerror("Error", "Only paid records can be deleted", parent=self.root)
            return
        if messagebox.askyesno("Hostel Management", "Delete this payment record?",
                               parent=self.root):
            db_run("DELETE FROM payments WHERE id=?", (values[0],))
            self.show_all()

    def reset(self):
        self.reload_students()
        self.var_student.set("")
        self.var_room.set("")
        self.var_amount.set("")
        self.var_mode.set("Cash")
        self.var_month.set(date.today().strftime("%Y-%m"))
        self.show_all()

    def show_all(self):
        ui_fill_table(self.tree, db_fetch("""
            SELECT p.id, s.name, IFNULL(r.room_no, '-'), p.month, p.amount, p.paid_on, 'PAID'
            FROM payments p JOIN students s ON s.id = p.student_id
            LEFT JOIN rooms r ON r.id = s.room_id ORDER BY p.id DESC"""))

    def show_unpaid(self):
        if not self.month_ok():
            return
        month = self.var_month.get().strip()
        ui_fill_table(self.tree, db_fetch("""
            SELECT '-', s.name, r.room_no, ?, r.fee, '-', 'UNPAID'
            FROM students s JOIN rooms r ON r.id = s.room_id
            WHERE s.id NOT IN (SELECT student_id FROM payments WHERE month = ?)
            ORDER BY s.name""", (month, month)))

    def get_cursor(self, event=""):
        focus = self.tree.focus()
        if not focus:
            return
        name = self.tree.item(focus)["values"][1]
        for label in self.student_map:
            if label.split(" - ", 1)[1] == str(name):
                self.var_student.set(label)
                self.on_student_selected()
                break


# ==========================================================================
# 6. COMPLAINTS WINDOW
# ==========================================================================

COMPLAINT_SEARCH = {
    "Student": "s.name",
    "Category": "c.category",
    "Status": "c.status",
}

class ComplaintWindow:
    def __init__(self, root):
        self.root = root
        self.root.title("Complaints")
        self.root.geometry(ui_WINDOW_SIZE)

        self.var_id = StringVar()
        self.var_student = StringVar()
        self.var_category = StringVar()
        self.var_details = StringVar()
        self.var_status = StringVar()
        self.student_map = {}

        ui_title_bar(self.root, "COMPLAINTS")

        left = ui_left_frame(self.root, "Log / Update Complaint")
        ui_add_field(left, 0, "Complaint ID", self.var_id, "readonly")
        self.combo_student = ui_add_field(left, 1, "Select Student", self.var_student, "combo")
        ui_add_field(left, 2, "Category", self.var_category, "combo",
                     ("Water", "Electricity", "Cleaning", "Furniture", "Internet",
                      "Food / Mess", "Security", "Other"))
        ui_add_field(left, 3, "Details", self.var_details)
        ui_add_field(left, 4, "Status", self.var_status, "combo",
                     ("Open", "In Progress", "Resolved"))
        ui_button_row(left, [("Add", self.add_data), ("Update", self.update),
                             ("Delete", self.delete), ("Reset", self.reset)], y=250)

        right = ui_right_frame(self.root, "View Complaints & Search")
        self.var_by, self.var_search = ui_search_bar(
            right, list(COMPLAINT_SEARCH), self.search, self.fetch_data)
        self.tree = ui_make_table(
            right, ("ID", "Student", "Category", "Details", "Status", "Date"),
            (40, 120, 90, 200, 90, 90))
        self.tree.bind("<ButtonRelease-1>", self.get_cursor)

        self.reset()

    # ------------------------------------------------------------
    def reload_students(self):
        rows = db_fetch("SELECT id, name FROM students ORDER BY name")
        self.student_map = {f"{r[0]} - {r[1]}": r[0] for r in rows}
        self.combo_student["values"] = list(self.student_map)

    def add_data(self):
        sid = self.student_map.get(self.var_student.get())
        if not sid or not self.var_details.get().strip():
            messagebox.showerror("Error", "Select a student and enter the details",
                                 parent=self.root)
            return
        db_run("""INSERT INTO complaints (student_id, category, details, status, created_on)
                  VALUES (?,?,?,?,?)""",
               (sid, self.var_category.get(), self.var_details.get().strip(),
                self.var_status.get(), date.today().isoformat()))
        self.fetch_data()
        self.reset()
        messagebox.showinfo("Success", "Complaint logged", parent=self.root)

    def update(self):
        if not self.var_id.get():
            messagebox.showerror("Error", "Select a complaint from the table first",
                                 parent=self.root)
            return
        db_run("UPDATE complaints SET category=?, details=?, status=? WHERE id=?",
               (self.var_category.get(), self.var_details.get().strip(),
                self.var_status.get(), int(self.var_id.get())))
        self.fetch_data()
        messagebox.showinfo("Update", "Complaint updated", parent=self.root)

    def delete(self):
        if not self.var_id.get():
            messagebox.showerror("Error", "Select a complaint from the table first",
                                 parent=self.root)
            return
        if messagebox.askyesno("Hostel Management", "Delete this complaint?", parent=self.root):
            db_run("DELETE FROM complaints WHERE id=?", (int(self.var_id.get()),))
            self.fetch_data()
            self.reset()

    def reset(self):
        self.reload_students()
        for var in (self.var_id, self.var_student, self.var_details):
            var.set("")
        self.var_category.set("Water")
        self.var_status.set("Open")
        self.fetch_data()

    def fetch_data(self):
        self.var_search.set("")
        self.load("")

    def search(self):
        self.load(self.var_search.get().strip())

    def load(self, keyword):
        sql = """SELECT c.id, s.name, c.category, c.details, c.status, c.created_on
                 FROM complaints c JOIN students s ON s.id = c.student_id"""
        params = ()
        if keyword:
            sql += f" WHERE {COMPLAINT_SEARCH[self.var_by.get()]} LIKE ?"
            params = (f"%{keyword}%",)
        sql += " ORDER BY c.id DESC"
        ui_fill_table(self.tree, db_fetch(sql, params))

    def get_cursor(self, event=""):
        cid = ui_selected_id(self.tree)
        if cid is None:
            return
        row = db_fetch("""SELECT c.id, s.id, s.name, c.category, c.details, c.status
                          FROM complaints c JOIN students s ON s.id = c.student_id
                          WHERE c.id=?""", (cid,))
        if row:
            r = row[0]
            self.var_id.set(str(r[0]))
            self.var_student.set(f"{r[1]} - {r[2]}")
            self.var_category.set(r[3] or "")
            self.var_details.set(r[4])
            self.var_status.set(r[5])


# ==========================================================================
# 7. DETAILS / SUMMARY WINDOW
# ==========================================================================

class DetailsWindow:
    """Hostel summary (left) and room-wise residents (right)."""

    def __init__(self, root):
        self.root = root
        self.root.title("Hostel Details")
        self.root.geometry(ui_WINDOW_SIZE)

        ui_title_bar(self.root, "HOSTEL SUMMARY & DETAILS")

        left = ui_left_frame(self.root, "Summary")
        self.stat_vars = {}
        labels = ["Total Rooms", "Total Beds", "Registered Students", "Students With Room",
                  "Vacant Beds", "Occupancy", "Fees Collected (All Time)",
                  "Fees Collected (This Month)", "Unpaid Students (This Month)",
                  "Open Complaints"]
        for i, text in enumerate(labels):
            var = StringVar()
            self.stat_vars[text] = var
            Label(left, text=text, font=("arial", 12, "bold"), padx=2, pady=5).grid(
                row=i, column=0, sticky=W)
            Label(left, textvariable=var, font=("arial", 12, "bold"), fg="#8b0000",
                  width=12, anchor=E).grid(row=i, column=1, sticky=E, padx=8)
        Button(left, text="Refresh", command=self.refresh, font=("arial", 12, "bold"),
               bg=ui_BTN_BG, fg=ui_BTN_FG, width=12).place(x=120, y=395)

        right = ui_right_frame(self.root, "Room-wise Residents")
        self.tree = ui_make_table(
            right, ("Room", "Type", "Capacity", "Occupied", "Residents"),
            (70, 80, 70, 70, 360), y=5, height=420)

        self.refresh()

    def refresh(self):
        month = date.today().strftime("%Y-%m")
        rooms = db_scalar("SELECT COUNT(*) FROM rooms")
        beds = db_scalar("SELECT IFNULL(SUM(capacity), 0) FROM rooms")
        students = db_scalar("SELECT COUNT(*) FROM students")
        housed = db_scalar("SELECT COUNT(*) FROM students WHERE room_id IS NOT NULL")
        total_fees = db_scalar("SELECT IFNULL(SUM(amount), 0) FROM payments")
        month_fees = db_scalar("SELECT IFNULL(SUM(amount), 0) FROM payments WHERE month=?",
                               (month,))
        unpaid = db_scalar("""SELECT COUNT(*) FROM students WHERE room_id IS NOT NULL AND id NOT IN
                              (SELECT student_id FROM payments WHERE month=?)""", (month,))
        open_c = db_scalar("SELECT COUNT(*) FROM complaints WHERE status != 'Resolved'")
        occupancy = (housed / beds * 100) if beds else 0

        values = [rooms, beds, students, housed, beds - housed, f"{occupancy:.1f}%",
                  f"{total_fees:,.2f}", f"{month_fees:,.2f}", unpaid, open_c]
        for key, value in zip(self.stat_vars, values):
            self.stat_vars[key].set(str(value))

        ui_fill_table(self.tree, db_fetch("""
            SELECT r.room_no, r.room_type, r.capacity, COUNT(s.id),
                   IFNULL(GROUP_CONCAT(s.name, ', '), '-')
            FROM rooms r LEFT JOIN students s ON s.room_id = r.id
            GROUP BY r.id ORDER BY r.room_no"""))


# ==========================================================================
# 8. DEVELOPER WINDOW
# ==========================================================================

class Developer:
    def __init__(self, root):
        self.root = root
        self.root.title("Developer Details")
        self.root.geometry(ui_WINDOW_SIZE)

        ui_title_bar(self.root, "ABOUT DEVELOPER")

        left = ui_left_frame(self.root, "ABOUT ME", width=500, height=400)
        info = [
            ("Name : YOUR NAME HERE", 20),
            ("Roll No : YOUR ROLL NO", 14),
            ("Email : your.email@example.com", 14),
            ("Project : Hostel Management System", 14),
            ("Language : Python 3 (Tkinter + SQLite)", 14),
        ]
        for i, (text, size) in enumerate(info):
            Label(left, text=text, font=("arial", size, "bold"), pady=10).grid(
                row=i, column=0, sticky=W)

        right = ui_right_frame(self.root, "ABOUT THE PROJECT", x=515, width=600, height=400)
        about = (
            "This application helps a hostel warden manage:\n\n"
            "  - Student registration\n"
            "  - Room creation and capacity\n"
            "  - Room allocation / vacating\n"
            "  - Monthly fee payments and unpaid list\n"
            "  - Complaints and their status\n"
            "  - Summary report of the whole hostel\n\n"
            "Edit developer.py to put your own name here."
        )
        Label(right, text=about, font=("arial", 13), justify=LEFT, padx=10, pady=10).pack(
            anchor=W)


# ==========================================================================
# 9. MAIN MENU WINDOW (start here)
# ==========================================================================

SLATE = "#708090"
INK = "#0C090A"

class HostelManagementSystem:
    def __init__(self, root):
        self.root = root
        self.root.title("Hostel Management System")
        self.root.geometry("1280x720+0+0")

        # ------------------------- TITLE -------------------------
        lbl_title = Label(self.root, text="HOSTEL MANAGEMENT SYSTEM",
                          font=("times new roman", 38, "bold"),
                          bg=SLATE, fg=INK, bd=4, relief=RIDGE)
        lbl_title.place(x=0, y=0, width=1280, height=80)

        # ------------------------- MAIN FRAME -------------------------
        main_frame = Frame(self.root, bd=4, relief=RIDGE)
        main_frame.place(x=0, y=80, width=1280, height=640)

        # ------------------------- MENU -------------------------
        lbl_menu = Label(main_frame, text="MENU", font=("times new roman", 20, "bold"),
                         bg=SLATE, fg=INK, bd=4, relief=RIDGE)
        lbl_menu.place(x=0, y=0, width=230)

        btn_frame = Frame(main_frame, bd=4, relief=RIDGE)
        btn_frame.place(x=0, y=35, width=228, height=330)

        buttons = [
            ("STUDENT", self.student_window),
            ("ROOM", self.room_window),
            ("ALLOCATION", self.allocation_window),
            ("FEES", self.fee_window),
            ("COMPLAINTS", self.complaint_window),
            ("DETAILS", self.details_window),
            ("DEVELOPER", self.developer_window),
            ("EXIT", self.exit_app),
        ]
        for i, (text, cmd) in enumerate(buttons):
            Button(btn_frame, text=text, command=cmd, width=22,
                   font=("times new roman", 14, "bold"), bg=SLATE, fg=INK,
                   bd=0, cursor="hand2").grid(row=i, column=0, pady=1)

        self.draw_banner(main_frame)

    # ------------------------- Banner picture (drawn, no image files) -------------------------
    def draw_banner(self, parent):
        c = Canvas(parent, bg="#dbe9f4", highlightthickness=0)
        c.place(x=230, y=0, width=1040, height=630)

        c.create_oval(900, 40, 980, 120, fill="#ffd54f", outline="")            # sun
        c.create_rectangle(0, 530, 1040, 630, fill="#7fb069", outline="")       # grass
        c.create_text(520, 55, text="Welcome, Warden", fill="#2b3a48",
                      font=("times new roman", 34, "bold"))
        c.create_text(520, 100, text="Manage students, rooms, fees and complaints in one place",
                      fill="#2b3a48", font=("arial", 15))

        c.create_polygon(250, 230, 520, 150, 790, 230, fill="#6d4c41", outline="#3e2723")  # roof
        c.create_rectangle(270, 230, 770, 530, fill="#c9a27e", outline="#3e2723", width=2)  # body
        for row_y in (260, 340, 420):                                           # windows
            for col in range(5):
                x = 310 + col * 90
                c.create_rectangle(x, row_y, x + 50, row_y + 50,
                                   fill="#fff3b0", outline="#3e2723", width=2)
                c.create_line(x + 25, row_y, x + 25, row_y + 50, fill="#3e2723")
                c.create_line(x, row_y + 25, x + 50, row_y + 25, fill="#3e2723")
        c.create_rectangle(495, 465, 545, 530, fill="#5d4037", outline="#3e2723", width=2)  # door
        c.create_text(520, 205, text="HOSTEL", fill="white", font=("arial", 20, "bold"))

    # ------------------------- Open windows -------------------------
    def student_window(self):
        StudentWindow(Toplevel(self.root))

    def room_window(self):
        RoomWindow(Toplevel(self.root))

    def allocation_window(self):
        AllocationWindow(Toplevel(self.root))

    def fee_window(self):
        FeeWindow(Toplevel(self.root))

    def complaint_window(self):
        ComplaintWindow(Toplevel(self.root))

    def details_window(self):
        DetailsWindow(Toplevel(self.root))

    def developer_window(self):
        Developer(Toplevel(self.root))

    def exit_app(self):
        if messagebox.askyesno("Hostel Management", "Do you want to exit?"):
            self.root.destroy()

# call object in main function
if __name__ == "__main__":
    db_init_db()
    root = Tk()
    obj = HostelManagementSystem(root)
    root.mainloop()