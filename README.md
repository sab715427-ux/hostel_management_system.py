# Hostel Management System

A desktop application built with **Python, Tkinter and SQLite** that helps a hostel warden manage students, rooms, fees and complaints from one place. The whole project is a single file and needs no extra packages or database setup.

## Features

- **Students:** register, update, delete and search students
- **Rooms:** add rooms with type, capacity, monthly fee and facilities
- **Allocation:** assign a student to a room or vacate it (a full room is rejected)
- **Fees:** record monthly payments and list students who have not paid for a month
- **Complaints:** log complaints and track them as Open, In Progress or Resolved
- **Details:** summary of occupancy, fees collected, unpaid students and open complaints, plus who lives in each room

## Technologies Used

- Python 3
- Tkinter (graphical interface, included with Python)
- SQLite (database, included with Python)

## How to Run

1. Install [Python 3.8 or newer](https://www.python.org/downloads/).
2. Clone the repository:

   ```bash
   git clone https://github.com/sab715427-ux/hostel_management_system.py.git
   cd hostel_management_system.py
   ```

3. Run the program:

   ```bash
   python hostel_management_system.py
   ```

The database file `hostel.db` is created automatically the first time you run it.

## Suggested Workflow

1. **ROOM:** add the hostel rooms
2. **STUDENT:** register students
3. **ALLOCATION:** assign students to rooms
4. **FEES:** record monthly payments
5. **COMPLAINTS:** log and resolve issues
6. **DETAILS:** view the summary report

## Database Tables

| Table | Description |
|-------|-------------|
| `rooms` | Room number, type, capacity, fee, facilities |
| `students` | Student details and the room they live in |
| `payments` | Monthly fee payments linked to a student |
| `complaints` | Complaints linked to a student, with status |

## Author

**Haider Ali**
GitHub: [sab715427-ux](https://github.com/sab715427-ux)
