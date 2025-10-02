# Media Meter Technical Exam - Task Manager

A Python-based command-line task management application. It supports both JSON file storage and optional MySQL database integration.

---

## Features

- Add tasks with title, description, due date, priority, and status
- List all tasks
- Mark tasks as completed
- Delete tasks
- Supports JSON file storage or MySQL database

---

## Prerequisites

- [Python 3.13.7](https://www.python.org/downloads/) 
- [Anaconda](https://www.anaconda.com/) (optional but recommended since this is what I used)
- [MySQL](https://dev.mysql.com/downloads/) (optional if using database. If not, the tasks are saved to JSON file)

---

## Setup Instructions

### 1. Clone the Repository
```bash
git clone [https://github.com/yourusername/media-meter.git](https://github.com/aerdnali/Task-Management.git)

### 2. Create and Activate Conda Environment
```bash
conda env create -f environment.yml
conda activate de_env

### 3. Configure MySQL
'''bash
set DATABASE_URL=mysql://username:password@host:port/database_name   # Windows PowerShell
export DATABASE_URL=mysql://username:password@host:port/database_name  # Linux/Mac

### 4. Run the code
Adding in progress
conda run --name de_env python task_management.py add "Title" "Description" date(yyyy-mm-dd) Priority_status --status "In Progress"

Add task
conda run --name de_env python "c:/Users/User/Downloads/Media Meter Inc/task_management.py" add Title" "Description" date(yyyy-mm-dd) Priority_status

List task
conda run --name de_env python "Application Path" list

Delete task
conda run --name de_env python "Application Path" delete <id>

Complete 
conda run --name de_env python "Application Path" complete <id>
