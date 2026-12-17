# STUDENT GRADE CALCULATOR

import sys

from flask import Flask, jsonify, request, send_from_directory


subjects = ("Python", "Mathematics", "English", "Physics", "Data Analytics")
students = {}

app = Flask(__name__)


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
        if mark < 0 or mark > 100:
            raise ValueError("Marks must be numbers from 0 to 100.")
        validated.append(mark)
    return validated


def build_student(name, marks):
    total, average, grade, result = calculate_result(marks)
    return {
        "name": name,
        "marks": marks,
        "total": total,
        "average": average,
        "grade": grade,
        "result": result,
    }


@app.route("/")
def index():
    return send_from_directory(app.root_path, "index.html")


@app.route("/api/students", methods=["GET", "POST"])
def student_collection():
    if request.method == "GET":
        records = [{"roll": roll, **student} for roll, student in students.items()]
        return jsonify(records)

    data = request.get_json(silent=True)
    if not data:
        return jsonify({"error": "Invalid request data."}), 400

    roll = str(data.get("roll", "")).strip()
    name = str(data.get("name", "")).strip()
    if not roll:
        return jsonify({"error": "Roll number is required."}), 400
    if not name:
        return jsonify({"error": "Student name is required."}), 400
    if roll in students:
        return jsonify({"error": "Roll number already exists."}), 409

    try:
        marks = validate_marks(data.get("marks"))
    except ValueError as error:
        return jsonify({"error": str(error)}), 400

    students[roll] = build_student(name, marks)
    return jsonify({"roll": roll, **students[roll]}), 201


@app.route("/api/students/<roll>", methods=["GET", "PUT", "DELETE"])
def student_detail(roll):
    if roll not in students:
        return jsonify({"error": "Student not found."}), 404

    if request.method == "GET":
        return jsonify({"roll": roll, **students[roll]})

    if request.method == "DELETE":
        del students[roll]
        return jsonify({"message": "Student deleted successfully."})

    data = request.get_json(silent=True)
    if not data:
        return jsonify({"error": "Invalid request data."}), 400

    name = str(data.get("name", students[roll]["name"])).strip()
    if not name:
        return jsonify({"error": "Student name is required."}), 400

    try:
        marks = validate_marks(data.get("marks"))
    except ValueError as error:
        return jsonify({"error": str(error)}), 400

    students[roll] = build_student(name, marks)
    return jsonify({"roll": roll, **students[roll]})


@app.route("/api/analysis")
def class_analysis():
    if not students:
        return jsonify({
            "total_students": 0,
            "class_average": 0,
            "passed_students": 0,
            "failed_students": 0,
        })

    averages = [student["average"] for student in students.values()]
    passed = sum(student["result"] == "PASS" for student in students.values())
    return jsonify({
        "total_students": len(students),
        "class_average": round(sum(averages) / len(averages), 2),
        "passed_students": passed,
        "failed_students": len(students) - passed,
    })


@app.route("/api/topper")
def topper():
    if not students:
        return jsonify({"error": "No records available."}), 404

    roll = max(students, key=lambda student_roll: students[student_roll]["average"])
    return jsonify({"roll": roll, **students[roll]})


def read_marks(prompt):
    marks = []
    for subject in subjects:
        while True:
            try:
                mark = float(input("Enter " + prompt + subject + " Marks: "))
                if mark < 0 or mark > 100:
                    raise ValueError
                marks.append(mark)
                break
            except ValueError:
                print("Please enter a number from 0 to 100.")
    return marks


def run_cli():
    while True:
        print("\n===== STUDENT GRADE CALCULATOR =====")
        print("1. Add Student")
        print("2. Display Student Result")
        print("3. Display All Students")
        print("4. Update Student Marks")
        print("5. Delete Student")
        print("6. Class Analysis")
        print("7. Find Topper")
        print("8. Exit")

        choice = input("\nEnter your choice: ").strip()

        if choice == "1":
            roll = input("Enter Roll Number: ").strip()
            if roll in students:
                print("Roll Number already exists!")
                continue
            name = input("Enter Student Name: ").strip()
            if not roll or not name:
                print("Roll number and student name are required!")
                continue
            marks = read_marks("")
            students[roll] = build_student(name, marks)
            print("Student Added Successfully!")

        elif choice == "2":
            roll = input("Enter Roll Number: ").strip()
            if roll not in students:
                print("Student Not Found!")
                continue
            student = students[roll]
            print("\nStudent Name:", student["name"])
            for index, subject in enumerate(subjects):
                print(subject + ":", student["marks"][index])
            print("Total:", student["total"])
            print("Average:", student["average"])
            print("Grade:", student["grade"])
            print("Result:", student["result"])

        elif choice == "3":
            if not students:
                print("No Student Records Found!")
            else:
                for roll, student in students.items():
                    print("\nRoll Number:", roll)
                    print("Name:", student["name"])
                    print("Total:", student["total"])
                    print("Average:", student["average"])
                    print("Grade:", student["grade"])
                    print("Result:", student["result"])

        elif choice == "4":
            roll = input("Enter Roll Number: ").strip()
            if roll not in students:
                print("Student Not Found!")
                continue
            marks = read_marks("New ")
            name = students[roll]["name"]
            students[roll] = build_student(name, marks)
            print("Marks Updated Successfully!")

        elif choice == "5":
            roll = input("Enter Roll Number: ").strip()
            if roll in students:
                del students[roll]
                print("Student Deleted Successfully!")
            else:
                print("Student Not Found!")

        elif choice == "6":
            if not students:
                print("No Records Available!")
            else:
                averages = [student["average"] for student in students.values()]
                passed = sum(student["result"] == "PASS" for student in students.values())
                print("\n===== CLASS ANALYSIS =====")
                print("Total Students:", len(students))
                print("Class Average:", round(sum(averages) / len(averages), 2))
                print("Passed Students:", passed)
                print("Failed Students:", len(students) - passed)

        elif choice == "7":
            if not students:
                print("No Records Available!")
            else:
                topper_roll = max(students, key=lambda roll: students[roll]["average"])
                print("\n===== CLASS TOPPER =====")
                print("Name:", students[topper_roll]["name"])
                print("Roll Number:", topper_roll)
                print("Average:", students[topper_roll]["average"])

        elif choice == "8":
            print("Thank You!")
            break

        else:
            print("Invalid Choice! Please Try Again.")


if __name__ == "__main__":
    if "--cli" in sys.argv:
        run_cli()
    else:
        app.run(debug=True)