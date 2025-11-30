from functions.run_python_file import run_python_file

print("1.", run_python_file("calculator", "main.py"))
print("2.", run_python_file("calculator", "main.py", ["3 + 5"]))
print("3.", run_python_file("calculator", "tests.py"))
print("4.", run_python_file("calculator", "../main.py"))
print("5.", run_python_file("calculator", "nonexistent.py"))
print("6.", run_python_file("calculator", "lorem.txt"))
