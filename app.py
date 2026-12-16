# STUDENT GRADE CALCULATOR

subjects = ("Python", "Mathematics", "English", "Physics", "Data Analytics")

students = {}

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

    choice = input("\nEnter your choice: ")

    # 1. Add Student
    if choice == "1":

        roll = input("Enter Roll Number: ")

        if roll in students:
            print("Roll Number already exists!")
            continue

        name = input("Enter Student Name: ")
        marks = []

        for subject in subjects:
            mark = int(input("Enter " + subject + " Marks: "))
            marks.append(mark)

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

        if all(mark >= 40 for mark in marks):
            result = "PASS"
        else:
            result = "FAIL"

        students[roll] = {
            "name": name,
            "marks": marks,
            "total": total,
            "average": average,
            "grade": grade,
            "result": result
        }

        print("Student Added Successfully!")

    # 2. Display Student Result
    elif choice == "2":

        roll = input("Enter Roll Number: ")

        if roll in students:
            s = students[roll]

            print("\nStudent Name:", s["name"])

            for i in range(len(subjects)):
                print(subjects[i], ":", s["marks"][i])

            print("Total:", s["total"])
            print("Average:", s["average"])
            print("Grade:", s["grade"])
            print("Result:", s["result"])

        else:
            print("Student Not Found!")

    # 3. Display All Students
    elif choice == "3":

        if not students:
            print("No Student Records Found!")
        else:
            for roll, s in students.items():
                print("\nRoll Number:", roll)
                print("Name:", s["name"])
                print("Total:", s["total"])
                print("Average:", s["average"])
                print("Grade:", s["grade"])
                print("Result:", s["result"])

    # 4. Update Student Marks
    elif choice == "4":

        roll = input("Enter Roll Number: ")

        if roll in students:

            marks = []

            for subject in subjects:
                mark = int(input("Enter New " + subject + " Marks: "))
                marks.append(mark)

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

            students[roll]["marks"] = marks
            students[roll]["total"] = total
            students[roll]["average"] = average
            students[roll]["grade"] = grade
            students[roll]["result"] = result

            print("Marks Updated Successfully!")

        else:
            print("Student Not Found!")

    # 5. Delete Student
    elif choice == "5":

        roll = input("Enter Roll Number: ")

        if roll in students:
            del students[roll]
            print("Student Deleted Successfully!")
        else:
            print("Student Not Found!")

    # 6. Class Analysis
    elif choice == "6":

        if not students:
            print("No Records Available!")
        else:
            averages = [s["average"] for s in students.values()]

            passed = sum(1 for s in students.values() if s["result"] == "PASS")
            failed = len(students) - passed

            print("\n===== CLASS ANALYSIS =====")
            print("Total Students:", len(students))
            print("Class Average:", round(sum(averages) / len(averages), 2))
            print("Passed Students:", passed)
            print("Failed Students:", failed)

    # 7. Find Topper
    elif choice == "7":

        if not students:
            print("No Records Available!")
        else:
            topper = max(students, key=lambda roll: students[roll]["average"])

            print("\n===== CLASS TOPPER =====")
            print("Name:", students[topper]["name"])
            print("Roll Number:", topper)
            print("Average:", students[topper]["average"])

    # 8. Exit
    elif choice == "8":
        print("Thank You!")
        break

    else:
        print("Invalid Choice! Please Try Again.")