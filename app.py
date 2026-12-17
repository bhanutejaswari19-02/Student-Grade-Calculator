import csv
import json
import math
import sqlite3
import sys
from contextlib import contextmanager
from pathlib import Path

from flask import Flask, jsonify, request, send_file, send_from_directory


subjects = ("Python", "Mathematics", "English", "Physics", "Data Analytics")
app = Flask(__name__)
database_path = Path(app.root_path) / "student_records.db"
seed_path = Path(app.root_path) / "student_records.csv"


def connect_database():
    connection = sqlite3.connect(database_path)
    connection.row_factory = sqlite3.Row
    return connection


@contextmanager
def database_connection():
    connection = connect_database()
    try:
        yield connection
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def initialize_database():
    with database_connection() as connection:
        connection.execute(
            """CREATE TABLE IF NOT EXISTS students (
                roll TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                marks TEXT NOT NULL,
                attendance REAL
            )"""
        )
        count = connection.execute("SELECT COUNT(*) FROM students").fetchone()[0]
        if count == 0 and seed_path.exists():
            with seed_path.open("r", newline="", encoding="utf-8-sig") as file:
                for row in csv.DictReader(file):
                    try:
                        marks = validate_marks([row[subject] for subject in subjects])
                        attendance = row.get("Attendance", "").strip()
                        connection.execute(
                            "INSERT OR IGNORE INTO students (roll, name, marks, attendance) VALUES (?, ?, ?, ?)",
                            (
                                row["Roll Number"].strip(),
                                row["Student Name"].strip(),
                                json.dumps(marks),
                                float(attendance) if attendance else None,
                            ),
                        )
                    except (KeyError, TypeError, ValueError):
                        continue


def calculate_result(marks):
    total = sum(marks)
    average = total / len(subjects)
    if average >= 90:
        grade = "A+"
    elif average >= 80:
        grade = "A"
    elif average >= 70:
        grade = "B"
    elif average >= 60:
        grade = "C"
    elif average >= 50:
        grade = "D"
    else:
        grade = "F"
    result = "PASS" if all(mark >= 40 for mark in marks) else "FAIL"
    return total, average, grade, result


def validate_marks(marks):
    if not isinstance(marks, list) or len(marks) != len(subjects):
        raise ValueError("Enter marks for all five subjects.")
    validated = []
    for mark in marks:
        if isinstance(mark, bool):
            raise ValueError("Marks must be numbers from 0 to 100.")
        try:
            mark = float(mark)
        except (TypeError, ValueError):
            raise ValueError("Marks must be numbers from 0 to 100.")
        if not math.isfinite(mark) or mark < 0 or mark > 100:
            raise ValueError("Marks must be numbers from 0 to 100.")
        validated.append(mark)
    return validated


def validate_name(name):
    name = str(name or "").strip()
    if not name or not any(character.isalpha() for character in name):
        raise ValueError("Enter a name containing at least one letter.")
    return name


def validate_attendance(attendance):
    if isinstance(attendance, bool):
        raise ValueError("Attendance must be a number from 0 to 100.")
    try:
        attendance = float(attendance)
    except (TypeError, ValueError):
        raise ValueError("Attendance must be a number from 0 to 100.")
    if not math.isfinite(attendance) or attendance < 0 or attendance > 100:
        raise ValueError("Attendance must be a number from 0 to 100.")
    return attendance


def format_student(row):
    marks = json.loads(row["marks"])
    total, average, grade, result = calculate_result(marks)
    attendance = row["attendance"]
    return {
        "roll": row["roll"],
        "name": row["name"],
        "marks": marks,
        "total": total,
        "average": average,
        "grade": grade,
        "result": result,
        "highest_mark": max(marks),
        "highest_subjects": [subjects[index] for index, mark in enumerate(marks) if mark == max(marks)],
        "lowest_mark": min(marks),
        "lowest_subjects": [subjects[index] for index, mark in enumerate(marks) if mark == min(marks)],
        "attendance": attendance,
        "eligibility": (
            "Not recorded" if attendance is None
            else "Eligible" if attendance >= 75
            else "Not Eligible – Low Attendance"
        ),
    }


def get_students():
    with database_connection() as connection:
        rows = connection.execute("SELECT * FROM students ORDER BY roll").fetchall()
    return [format_student(row) for row in rows]


def get_student(roll):
    with database_connection() as connection:
        row = connection.execute("SELECT * FROM students WHERE roll = ?", (roll,)).fetchone()
    return format_student(row) if row else None


def save_student(roll, name, marks, attendance):
    with database_connection() as connection:
        connection.execute(
            """INSERT INTO students (roll, name, marks, attendance) VALUES (?, ?, ?, ?)
               ON CONFLICT(roll) DO UPDATE SET
               name = excluded.name, marks = excluded.marks, attendance = excluded.attendance""",
            (roll, name, json.dumps(marks), attendance),
        )


def class_statistics(records=None):
    records = get_students() if records is None else records
    if not records:
        return {
            "total_students": 0,
            "class_average": 0,
            "highest_average": 0,
            "lowest_average": 0,
            "passed_students": 0,
            "failed_students": 0,
            "pass_percentage": 0,
        }
    averages = [student["average"] for student in records]
    passed = sum(student["result"] == "PASS" for student in records)
    return {
        "total_students": len(records),
        "class_average": round(sum(averages) / len(averages), 2),
        "highest_average": max(averages),
        "lowest_average": min(averages),
        "passed_students": passed,
        "failed_students": len(records) - passed,
        "pass_percentage": round(passed / len(records) * 100, 2),
    }


def failed_subjects(student):
    return [
        {"subject": subject, "index": index, "mark": student["marks"][index]}
        for index, subject in enumerate(subjects)
        if student["marks"][index] < 40
    ]


initialize_database()


@app.route("/")
def index():
    return send_from_directory(app.root_path, "index.html")


@app.route("/api/config")
def config():
    return jsonify({"subjects": subjects})


@app.route("/api/students", methods=["GET", "POST"])
def student_collection():
    if request.method == "GET":
        return jsonify(get_students())

    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({"error": "Invalid request data."}), 400
    roll = str(data.get("roll", "")).strip()
    if not roll:
        return jsonify({"error": "Roll number is required."}), 400
    if get_student(roll):
        return jsonify({"error": "Roll number already exists."}), 409
    try:
        name = validate_name(data.get("name"))
        marks = validate_marks(data.get("marks"))
        attendance = validate_attendance(data.get("attendance"))
    except ValueError as error:
        return jsonify({"error": str(error)}), 400
    save_student(roll, name, marks, attendance)
    return jsonify(get_student(roll)), 201


@app.route("/api/students/<roll>", methods=["GET", "PUT", "DELETE"])
def student_detail(roll):
    student = get_student(roll)
    if not student:
        return jsonify({"error": "Student not found."}), 404
    if request.method == "GET":
        return jsonify(student)
    if request.method == "DELETE":
        with database_connection() as connection:
            connection.execute("DELETE FROM students WHERE roll = ?", (roll,))
        return jsonify({"message": "Student deleted successfully."})

    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({"error": "Invalid request data."}), 400
    try:
        name = validate_name(data.get("name", student["name"]))
        marks = validate_marks(data.get("marks", student["marks"]))
        attendance = (
            student["attendance"]
            if data.get("attendance", None) is None
            else validate_attendance(data["attendance"])
        )
    except ValueError as error:
        return jsonify({"error": str(error)}), 400
    save_student(roll, name, marks, attendance)
    return jsonify(get_student(roll))


@app.route("/api/analysis")
def analysis():
    return jsonify(class_statistics())


@app.route("/api/topper")
def topper():
    records = get_students()
    if not records:
        return jsonify({"toppers": []})
    highest = max(student["average"] for student in records)
    return jsonify({"toppers": [student for student in records if student["average"] == highest]})


@app.route("/api/ranking")
def ranking():
    records = sorted(get_students(), key=lambda student: (-student["average"], student["name"].casefold()))
    previous_average = None
    current_rank = 0
    for position, student in enumerate(records, start=1):
        if previous_average is None or not math.isclose(
            student["average"], previous_average, rel_tol=0, abs_tol=1e-10
        ):
            current_rank = position
        student["rank"] = current_rank
        previous_average = student["average"]
    return jsonify(records)


@app.route("/api/subject-analysis")
def subject_analysis():
    records = get_students()
    results = []
    for index, subject in enumerate(subjects):
        if not records:
            results.append({
                "subject": subject, "average": 0, "highest": 0, "lowest": 0,
                "topper_names": [], "passed": 0, "failed": 0,
            })
            continue
        marks = [student["marks"][index] for student in records]
        highest = max(marks)
        results.append({
            "subject": subject,
            "average": round(sum(marks) / len(marks), 2),
            "highest": highest,
            "lowest": min(marks),
            "topper_names": [
                student["name"] for student in records if student["marks"][index] == highest
            ],
            "passed": sum(mark >= 40 for mark in marks),
            "failed": sum(mark < 40 for mark in marks),
        })
    return jsonify(results)


@app.route("/api/scholarships")
def scholarships():
    eligible = [
        student for student in get_students()
        if student["average"] >= 85
        and student["marks"][0] >= 80
        and student["marks"][1] >= 80
        and student["result"] == "PASS"
    ]
    return jsonify({"eligible_students": eligible, "total_eligible": len(eligible)})


@app.route("/api/reexams", methods=["GET", "POST"])
def reexams():
    if request.method == "GET":
        students_with_fails = []
        for student in get_students():
            failed = failed_subjects(student)
            if failed:
                students_with_fails.append({**student, "failed_subjects": failed})
        return jsonify(students_with_fails)

    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({"error": "Invalid request data."}), 400
    roll = str(data.get("roll", "")).strip()
    student = get_student(roll)
    if not student:
        return jsonify({"error": "Student not found."}), 404
    failed = failed_subjects(student)
    if not failed:
        return jsonify({"error": "This student has no failed subjects to update."}), 400
    updates = data.get("marks")
    if not isinstance(updates, dict) or not updates:
        return jsonify({"error": "Enter new marks for at least one failed subject."}), 400
    new_marks = list(student["marks"])
    failed_indexes = {entry["index"] for entry in failed}
    try:
        for raw_index, mark in updates.items():
            index = int(raw_index)
            if index not in failed_indexes:
                raise ValueError("Only failed subject marks can be updated here.")
            new_marks[index] = validate_marks([mark] + [0] * (len(subjects) - 1))[0]
    except (TypeError, ValueError) as error:
        return jsonify({"error": str(error)}), 400
    save_student(roll, student["name"], new_marks, student["attendance"])
    updated = get_student(roll)
    return jsonify({**updated, "failed_subjects": failed_subjects(updated)})


@app.route("/api/compare", methods=["POST"])
def compare_students():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({"error": "Enter two roll numbers."}), 400
    first = get_student(str(data.get("roll1", "")).strip())
    second = get_student(str(data.get("roll2", "")).strip())
    if not first or not second:
        return jsonify({"error": "One or both students were not found."}), 404
    subject_comparison = []
    for index, subject in enumerate(subjects):
        first_mark, second_mark = first["marks"][index], second["marks"][index]
        better = first["name"] if first_mark > second_mark else second["name"] if second_mark > first_mark else "Tie"
        subject_comparison.append({
            "subject": subject, "first_mark": first_mark, "second_mark": second_mark, "better": better,
        })
    overall = (
        first["name"] if first["average"] > second["average"]
        else second["name"] if second["average"] > first["average"]
        else "Tie"
    )
    return jsonify({
        "first": first, "second": second, "subjects": subject_comparison, "overall_better": overall,
    })


@app.route("/api/attendance", methods=["GET", "POST"])
def attendance():
    if request.method == "GET":
        return jsonify(get_students())
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({"error": "Invalid request data."}), 400
    roll = str(data.get("roll", "")).strip()
    student = get_student(roll)
    if not student:
        return jsonify({"error": "Student not found."}), 404
    try:
        percentage = validate_attendance(data.get("attendance"))
    except ValueError as error:
        return jsonify({"error": str(error)}), 400
    save_student(roll, student["name"], student["marks"], percentage)
    return jsonify(get_student(roll))


@app.route("/api/export")
def export_results():
    records = get_students()
    export_path = Path(app.root_path) / "student_results.csv"
    headers = [
        "Roll Number", "Student Name", *[subject + " Marks" for subject in subjects],
        "Total Marks", "Average", "Grade", "Result", "Attendance", "Examination Eligibility",
    ]
    with export_path.open("w", newline="", encoding="utf-8-sig") as file:
        writer = csv.DictWriter(file, fieldnames=headers)
        writer.writeheader()
        for student in records:
            row = {
                "Roll Number": student["roll"],
                "Student Name": student["name"],
                "Total Marks": student["total"],
                "Average": round(student["average"], 2),
                "Grade": student["grade"],
                "Result": student["result"],
                "Attendance": "" if student["attendance"] is None else student["attendance"],
                "Examination Eligibility": student["eligibility"],
            }
            row.update({
                subject + " Marks": student["marks"][index]
                for index, subject in enumerate(subjects)
            })
            writer.writerow(row)
    return send_file(export_path, as_attachment=True, download_name="student_results.csv", mimetype="text/csv")


def read_marks(prompt="Enter"):
    marks = []
    for subject in subjects:
        while True:
            try:
                mark = float(input(prompt + " " + subject + " Marks: "))
                if not math.isfinite(mark) or not 0 <= mark <= 100:
                    raise ValueError
                marks.append(mark)
                break
            except ValueError:
                print("Please enter a number from 0 to 100.")
    return marks


def run_cli():
    while True:
        print(
            "\n===== STUDENT GRADE CALCULATOR =====\n"
            "1. Add Student\n2. Display Student Result\n3. Display All Students\n"
            "4. Update Student Marks\n5. Delete Student\n6. Class Analysis\n"
            "7. Find Topper\n8. Exit"
        )
        choice = input("\nEnter your choice: ").strip()
        if choice == "1":
            roll = input("Enter Roll Number: ").strip()
            if not roll or get_student(roll):
                print("Roll number is empty or already exists.")
                continue
            try:
                name = validate_name(input("Enter Student Name: "))
                attendance_value = validate_attendance(input("Enter Attendance Percentage: "))
            except ValueError as error:
                print(error)
                continue
            save_student(roll, name, read_marks(), attendance_value)
            print("Student Added Successfully!")
        elif choice == "2":
            student = get_student(input("Enter Roll Number: ").strip())
            if not student:
                print("Student Not Found!")
                continue
            print("\n===== STUDENT RESULT =====")
            print("Roll Number:", student["roll"])
            print("Name:", student["name"])
            for index, subject in enumerate(subjects):
                print(subject + ":", student["marks"][index])
            print("Total:", student["total"], "/", len(subjects) * 100)
            print("Average:", round(student["average"], 2))
            print("Highest:", student["highest_mark"])
            print("Lowest:", student["lowest_mark"])
            print("Grade:", student["grade"])
            print("Academic Result:", student["result"])
            print("Attendance:", student["attendance"])
            print("Examination Eligibility:", student["eligibility"])
        elif choice == "3":
            for student in get_students():
                print(
                    student["roll"], student["name"],
                    "Average:", round(student["average"], 2),
                    "Grade:", student["grade"], "Result:", student["result"],
                )
        elif choice == "4":
            roll = input("Enter Roll Number: ").strip()
            student = get_student(roll)
            if not student:
                print("Student Not Found!")
                continue
            save_student(roll, student["name"], read_marks("Enter New"), student["attendance"])
            print("Marks Updated Successfully!")
        elif choice == "5":
            roll = input("Enter Roll Number: ").strip()
            with database_connection() as connection:
                deleted = connection.execute("DELETE FROM students WHERE roll = ?", (roll,)).rowcount
            print("Student Deleted Successfully!" if deleted else "Student Not Found!")
        elif choice == "6":
            for label, value in class_statistics().items():
                print(label.replace("_", " ").title() + ":", value)
        elif choice == "7":
            result = topper().get_json()
            if result["toppers"]:
                for student in result["toppers"]:
                    print(student["name"], student["roll"], "Average:", round(student["average"], 2))
            else:
                print("No Student Records Found!")
        elif choice == "8":
            print("Thank You!")
            break
        else:
            print("Invalid Choice! Please Try Again.")


if __name__ == "__main__":
    if "--cli" in sys.argv:
        run_cli()
    else:
        app.run(debug=False)
