# Institutional Student & Guardian Management System (U.E.N. Antonio José de Sucre)

An offline-first web application built with **Flask**, **Flask-SQLAlchemy**, **SQLite**, and **pandas** to manage student records, filter and group students by grade (`Año`) and section (`Sección`), import student rosters in bulk from `.xlsx` spreadsheets, and link guardians (`Representantes`) by ID (`Cédula`).

## Project Status
**In Active Development (Core MVP Implemented)** — Student grouping/filtering, `.xlsx` bulk import with duplicate checking, and guardian creation/linking are working. Additional academic/administrative modules are in progress.

## Key Features
- **Relational Data Model (`Representante` & `Estudiante`):** One-to-many relationship linking guardians to students while preventing duplicate student `cedula` entries and reusing existing guardians by `cedula`.
- **Grade & Section Grouping:** Filter and organize students by `ano` and `seccion`, sorted cleanly by grade, section, and last name.
- **Bulk Excel (`.xlsx`) Import:** Reads spreadsheets via `pandas.read_excel`, validates required fields, skips duplicate IDs, and optionally overrides grade/section values across the batch.
- **Offline-First Local Storage:** Uses SQLite (`colegio.db`) so school staff can run it locally without relying on continuous internet access.

## Tech Stack
- **Backend:** Python, Flask, Flask-SQLAlchemy
- **Database:** SQLite
- **Data Processing:** pandas, openpyxl (`.xlsx` support)
- **Frontend:** Jinja2 HTML templates (`inicio.html`, `estudiantes.html`, `importar.html`, `perfil.html`)

## Setup & Local Run
1. Clone the repository and enter the project directory:
   ```bash
   git clone [https://github.com/Frankill-The-I/](https://github.com/Frankill-The-I/)<repo-name>.git
   cd <repo-name>
